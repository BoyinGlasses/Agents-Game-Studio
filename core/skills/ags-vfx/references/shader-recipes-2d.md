# 2D, Sprite, Outline & Combat VFX Shader Recipes (`ags-vfx`)

Modular pack for [shader-recipes.md](shader-recipes.md). Covers Recipes **1, 3, 8, 9, and 13** across Godot 4 (`.gdshader`), Unity URP (`.hlsl`/`.shader`), Unreal Material/Paper2D (`.usf`), and Bevy/Web (`.wgsl`). Always enforce the [Mandatory Shader Safety Invariants](shader-recipes.md#1-mandatory-shader-safety-invariants-checked-by-ags-media-check-shader) (`: source_color`/`[MainColor]`, `NaN`-safe `pow()`, nearest filtering on pixel art, zero hot-loop texture fetches).

### Recipe 1: Hit-Flash & Rim Damage Tint
- **Purpose**: 1–2 frame readable hit confirmation without erasing silhouette.
- **Core Math**:
  ```glsl
  float t = clamp(flash_amount, 0.0, 1.0);
  vec3 out_rgb = mix(albedo, flash_color.rgb * flash_emission, t);
  ```
- **Multi-Engine Bindings**:
  - **Godot 4 (`.gdshader`)**: Declare `uniform vec4 flash_color : source_color = vec4(1.0, 0.92, 0.75, 1.0);` and `instance uniform float flash_amount : hint_range(0.0, 1.0) = 0.0;` — write `ALBEDO = mix(tex.rgb, flash_color.rgb, t); EMISSION += flash_color.rgb * flash_emission * t;` (or `COLOR.rgb` in `canvas_item`).
  - **Unity URP (`.hlsl`)**: Put `_FlashColor` (`[HDR]`), `_FlashAmount` inside `CBUFFER_START(UnityPerMaterial)` (or `UNITY_DEFINE_INSTANCED_PROP` / `MaterialPropertyBlock` via `UNITY_ACCESS_INSTANCED_PROP`) to keep SRP Batcher intact: `half3 col = lerp(albedo, _FlashColor.rgb, saturate(_FlashAmount));`.
  - **Unreal Material / `.usf`**: Read `CustomPrimitiveData[0]` (zero material instance clones per enemy) -> `Lerp(BaseColor, FlashColor.rgb, saturate(FlashAmount))` and drive `EmissiveColor = FlashColor.rgb * FlashEmission * saturate(FlashAmount)`.
  - **Bevy / Web (`.wgsl`)**: `struct HitFlash { color: vec4<f32>, amount: f32, emission: f32 };` -> `let t = clamp(u.amount, 0.0, 1.0); let rgb = mix(albedo.rgb, u.color.rgb * u.emission, t);`.

### Recipe 3: Distance-Compensated Outline (2D & 3D)
- **Purpose**: Crisp silhouette readability on pixel-art sprites (2D) and camera-distance-invariant ink outlines on characters/props (3D).
- **Part A — 2D Pixel-Art / Smooth Sprite Outline (Unrolled 4-Neighbor, Zero Loops)**:
  - **Godot 4 (`canvas_item`)**:
    ```glsl
    uniform sampler2D sprite_tex : source_color, filter_nearest, repeat_disable;
    uniform vec4 outline_color : source_color = vec4(0.06, 0.06, 0.1, 1.0);
    uniform float outline_px = 1.0;
    void fragment() {
        vec2 px = TEXTURE_PIXEL_SIZE * outline_px;
        vec4 c = texture(sprite_tex, UV);
        float a_max = max(max(texture(sprite_tex, UV + vec2(px.x, 0.0)).a, texture(sprite_tex, UV - vec2(px.x, 0.0)).a),
                          max(texture(sprite_tex, UV + vec2(0.0, px.y)).a, texture(sprite_tex, UV - vec2(0.0, px.y)).a));
        float edge = step(c.a, 0.5) * step(0.5, a_max);
        COLOR = mix(c, vec4(outline_color.rgb, outline_color.a * edge), edge);
    }
    ```
  - **Unity URP 2D (`.hlsl`)**: Replace `TEXTURE_PIXEL_SIZE` with `_MainTex_TexelSize.xy * _OutlinePx` and sample via `SAMPLE_TEXTURE2D(_MainTex, sampler_point_clamp, uv + offset).a`.
  - **Unreal Paper2D / UI Material**: Compute `Texel = OutlinePx / TextureSize` on a `TF_Nearest` texture, unroll 4 `Texture2DSample` taps, and blend via `lerp(Center, OutlineColor, step(Center.a, 0.5) * step(0.5, MaxA))`.
  - **Bevy / Web (`.wgsl`)**: `let px = vec2<f32>(u.outline_px) / vec2<f32>(textureDimensions(sprite_tex));` with a `FilterMode::Nearest` clamp sampler, unrolled 4 cardinal `textureSample` taps, and `select`/`mix` using `edge = step(c.a, 0.5) * step(0.5, a_max)`.
- **Part B — 3D Inverted-Hull Distance-Compensated Outline (or Depth+Normal Sobel)**:
  - Bake smoothed average vertex normals into `COLOR` (or `UV2`) so hard-edged meshes never split open at corners. Register both passes in the PSO warmup list.
  - **Godot 4 (`spatial`, `render_mode cull_front, unshaded;`)**:
    ```glsl
    void vertex() {
        vec3 wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
        float cam_dist = length(CAMERA_POSITION_WORLD - wpos);
        float w = clamp(cam_dist * width_scale, min_width, max_width);
        VERTEX += normalize(NORMAL) * w; // or unpack smoothed normal from COLOR.rgb * 2.0 - 1.0
    }
    ```
  - **Unity URP (`.shader` 2nd `Pass { Cull Front }`)**:
    ```hlsl
    float3 posWS = TransformObjectToWorld(IN.positionOS.xyz);
    float dist = distance(_WorldSpaceCameraPos, posWS);
    float w = clamp(dist * _WidthScale, _MinWidth, _MaxWidth);
    float3 nWS = TransformObjectToWorldNormal(normalize(IN.smoothNormalOS));
    OUT.positionHCS = TransformWorldToHClip(posWS + nWS * w);
    ```
  - **Unreal Material / `.usf`**: Either use an inverted-hull overlay mesh (`WorldPositionOffset = normalize(SmoothNormalWS) * clamp(distance(ResolvedView.WorldCameraOrigin, WPos) * WidthScale, MinWidthCm, MaxWidthCm)`) OR run a Post-Process Sobel edge detector sampling `SceneDepth` (`PPI_SceneDepth`) + `WorldNormal` (`PPI_WorldNormal`) at 4 unrolled texel offsets.
  - **Bevy / Web (`.wgsl`, `CullMode::Front` outline pipeline)**:
    ```wgsl
    let wpos = (model.world_from_local * vec4<f32>(in.pos, 1.0)).xyz;
    let cam_dist = length(view.world_pos - wpos);
    let w = clamp(cam_dist * u.width_scale, u.min_width, u.max_width);
    let n_ws = normalize((model.world_from_local * vec4<f32>(in.smooth_normal, 0.0)).xyz);
    out.clip_pos = view.clip_from_world * vec4<f32>(wpos + n_ws * w, 1.0);
    ```

### Recipe 8: 2D Normal-Map Dynamic Lighting & Palette-Swap LUT
- **Purpose**: Crisp dynamic 2D lighting and zero-VRAM-bloat faction/skin recolors on pixel art without bilinear off-palette pollution.
- **Core Math (Half-Texel-Safe Quantized LUT Lookup)**:
  ```glsl
  // Indexed key sprite stores palette index in R (0..255); palette LUT is 256 x num_palettes
  float key_idx = floor(clamp(key_r, 0.0, 1.0) * 255.0 + 0.5);
  float u_lut = (key_idx + 0.5) / 256.0;
  float v_lut = (palette_row + 0.5) / max(1.0, palette_count);
  ```
- **Multi-Engine Bindings**:
  - **Godot 4**: Bind diffuse + OpenGL `+Y` normal map via `CanvasTexture` (`texture_filter = NEAREST`), sample LUT with `uniform sampler2D lut_tex : source_color, filter_nearest, repeat_disable;` in `canvas_item` `fragment()`.
  - **Unity URP 2D**: Use URP 2D Renderer `Sprite-Lit-Default` / custom HLSL with `_NormalMap` secondary texture (`sRGB = false`, OpenGL `+Y`) and `SAMPLE_TEXTURE2D(_LutTex, sampler_point_clamp, float2(uLut, vLut))`.
  - **Unreal Paper2D**: Set both index sprite and LUT Texture2D to `Filter = TF_Nearest`, `MipGenSettings = TMGS_NoMipmaps`, `SRGB = false` on the index mask + normal map (`bFlipGreenChannel = true` on import if sheets use OpenGL `+Y`; do not flip again in shader), `SRGB = true` on the color LUT.
  - **Bevy / Web (`.wgsl`)**: Use exact integer `textureLoad(lut_tex, vec2<i32>(i32(round(key.r * 255.0)), u.palette_row), 0)` to eliminate UV rounding drift completely, and unpack OpenGL `+Y` tangent normals `n = normalize(n_tex.rgb * 2.0 - 1.0)`.

### Recipe 9: Motion-Synced Slash Arc Ribbon
- **Purpose**: Snappy 1–3 frame melee weapon smears driven by animation progress with selective HDR core bloom.
- **Core Math**:
  ```glsl
  float mask = texture(noise_tex, vec2(uv.x - progress * scroll_speed, uv.y)).r;
  float lead = smoothstep(0.0, 0.15, uv.x) * (1.0 - smoothstep(0.82, 1.0, uv.x));
  float body = smoothstep(erosion, erosion + 0.15, mask * lead * trail_alpha);
  float core = smoothstep(0.45, 0.75, 1.0 - abs(uv.y * 2.0 - 1.0)) * body;
  vec3 rgb = mix(outer_color.rgb, core_color.rgb * hdr_boost, core); // hdr_boost > 1.2 for selective bloom
  ```
- **Multi-Engine Bindings**:
  - **Godot 4**: `spatial` / `canvas_item` ribbon mesh (`render_mode unshaded, cull_disabled, blend_mix;` or `blend_add;`), drive `progress` and `erosion` from `AnimationPlayer` or `ShaderMaterial` tween.
  - **Unity URP**: `TrailRenderer` or custom arc mesh with `[HDR] _CoreColor`, `Blend SrcAlpha OneMinusSrcAlpha`, `ZWrite Off`, `Cull Off`.
  - **Unreal**: Niagara `RibbonRenderer` material (`Translucent` / `Additive`, `TwoSided = true`, `Unlit`) driving `Progress`/`Erosion` via `DynamicParameter`.
  - **Bevy / Web (`.wgsl`)**: Double-sided alpha-blended ribbon mesh reading `progress`, `erosion`, `hdr_boost` (> 1.2) from uniform buffer.

### Recipe 13: *Dead Cells* Multi-Pass 2D Sprite Material (Indexed Palette LUT + `_n.png` Normal + `_g.png` Glow + Contact Shadow)
- **Purpose**: Zero-AA pixel-art dynamic lighting & 50+ outfit swaps from 3 UV-locked sheets: Indexed Palette sheet (`.png` red channel -> `palette_lut` row), Tangent Normal sheet (`*_n.png`, Linear), and Selective HDR Glow mask (`*_g.png`) plus subtle foot contact-shadow grounding. Zero bilinear blur, zero hot-loop fetches.
- **Godot 4 (`.gdshader` — `canvas_item`)**:
  ```glsl
  shader_type canvas_item;
  uniform sampler2D index_tex : filter_nearest, repeat_disable;
  uniform sampler2D normal_tex : filter_nearest, repeat_disable;
  uniform sampler2D glow_tex : filter_nearest, repeat_disable;
  uniform sampler2D palette_lut : source_color, filter_nearest, repeat_disable;
  uniform vec4 ambient_color : source_color = vec4(0.24, 0.28, 0.42, 1.0);
  uniform vec4 key_light_color : source_color = vec4(1.0, 0.88, 0.72, 1.0);
  uniform vec4 glow_tint : source_color = vec4(1.0, 0.45, 0.15, 1.0);
  uniform vec3 light_dir = vec3(0.45, -0.55, 0.70);
  uniform float palette_row = 0.0;
  uniform float palette_count = 8.0;
  uniform float glow_hdr = 2.2;
  uniform float foot_shadow_strength : hint_range(0.0, 0.6) = 0.22;
  void fragment() {
      vec4 idx_s = texture(index_tex, UV);
      float idx = floor(clamp(idx_s.r, 0.0, 1.0) * 255.0 + 0.5);
      vec2 lut_uv = vec2((idx + 0.5) / 256.0, (palette_row + 0.5) / max(1.0, palette_count));
      vec3 base_rgb = texture(palette_lut, lut_uv).rgb;
      vec3 n = normalize(texture(normal_tex, UV).rgb * 2.0 - 1.0);
      vec3 l = light_dir / max(length(light_dir), 1e-4);
      float ndotl = clamp(dot(n, l), 0.0, 1.0);
      float foot_ao = 1.0 - smoothstep(0.84, 1.0, UV.y) * foot_shadow_strength;
      float glow_m = texture(glow_tex, UV).r;
      vec3 lit = base_rgb * (ambient_color.rgb + key_light_color.rgb * ndotl) * foot_ao;
      vec3 emissive = max(base_rgb, glow_tint.rgb) * glow_hdr * glow_m;
      COLOR = vec4(mix(lit, emissive, clamp(glow_m, 0.0, 1.0)), idx_s.a);
  }
  ```
- **Unity URP 2D (`.hlsl` — `sampler_point_clamp`, `[MainColor]` / `[HDR] _GlowTint`)**:
  ```hlsl
  half4 idxS = SAMPLE_TEXTURE2D(_IndexTex, sampler_point_clamp, IN.uv);
  half idx = floor(saturate(idxS.r) * 255.0h + 0.5h);
  half2 lutUV = half2((idx + 0.5h) / 256.0h, (_PaletteRow + 0.5h) / max(1.0h, _PaletteCount));
  half3 baseRgb = SAMPLE_TEXTURE2D(_PaletteLut, sampler_point_clamp, lutUV).rgb;
  half3 n = normalize(SAMPLE_TEXTURE2D(_NormalTex, sampler_point_clamp, IN.uv).rgb * 2.0h - 1.0h);
  half3 l = _LightDir.xyz / max(length(_LightDir.xyz), 1e-4h);
  half ndotl = saturate(dot(n, l));
  half footAo = 1.0h - smoothstep(0.84h, 1.0h, IN.uv.y) * _FootShadowStrength;
  half glowM = SAMPLE_TEXTURE2D(_GlowTex, sampler_point_clamp, IN.uv).r;
  half3 lit = baseRgb * (_AmbientColor.rgb + _KeyLightColor.rgb * ndotl) * footAo;
  half3 emissive = max(baseRgb, _GlowTint.rgb) * _GlowHdr * glowM;
  half4 outCol = half4(lerp(lit, emissive, saturate(glowM)), idxS.a);
  ```
- **Unreal Paper2D / `.usf` (`TF_Nearest`, `SRGB = false` on Index/Normal/Glow; `bFlipGreenChannel = true` on `_n.png`)**:
  ```hlsl
  float4 idxS = Texture2DSample(IndexTex, PointClampSampler, UV);
  float idx = floor(saturate(idxS.r) * 255.0 + 0.5);
  float2 lutUV = float2((idx + 0.5) / 256.0, (PaletteRow + 0.5) / max(1.0, PaletteCount));
  float3 baseRgb = Texture2DSample(PaletteLut, PointClampSampler, lutUV).rgb;
  // bFlipGreenChannel = true on the Texture2D asset already converts OpenGL +Y sheets to DirectX -Y;
  // do NOT negate nRaw.y again here (negate only if bFlipGreenChannel = false on import).
  float3 nRaw = Texture2DSample(NormalTex, PointClampSampler, UV).rgb * 2.0 - 1.0;
  float3 n = normalize(nRaw);
  float3 l = LightDir / max(length(LightDir), 1e-4);
  float ndotl = saturate(dot(n, l));
  float footAo = 1.0 - smoothstep(0.84, 1.0, UV.y) * FootShadowStrength;
  float glowM = Texture2DSample(GlowTex, PointClampSampler, UV).r;
  float3 lit = baseRgb * (AmbientColor.rgb + KeyLightColor.rgb * ndotl) * footAo;
  EmissiveColor = lerp(lit, max(baseRgb, GlowTint.rgb) * GlowHdr, saturate(glowM));
  Opacity = idxS.a;
  ```
- **Bevy / Web (`.wgsl` — Integer `textureLoad` LUT + `FilterMode::Nearest` Maps)**:
  ```wgsl
  let idx_s = textureSample(index_tex, nearest_samp, in.uv);
  let idx = i32(round(clamp(idx_s.r, 0.0, 1.0) * 255.0));
  let base_rgb = textureLoad(palette_lut, vec2<i32>(idx, u.palette_row), 0).rgb;
  let n = normalize(textureSample(normal_tex, nearest_samp, in.uv).rgb * 2.0 - 1.0);
  let l = u.light_dir / max(length(u.light_dir), 1e-4);
  let ndotl = clamp(dot(n, l), 0.0, 1.0);
  let foot_ao = 1.0 - smoothstep(0.84, 1.0, in.uv.y) * u.foot_shadow_strength;
  let glow_m = textureSample(glow_tex, nearest_samp, in.uv).r;
  let lit = base_rgb * (u.ambient_color.rgb + u.key_light_color.rgb * ndotl) * foot_ao;
  let emissive = max(base_rgb, u.glow_tint.rgb) * u.glow_hdr * glow_m;
  let out_col = vec4<f32>(mix(lit, emissive, clamp(glow_m, 0.0, 1.0)), idx_s.a);
  ```
