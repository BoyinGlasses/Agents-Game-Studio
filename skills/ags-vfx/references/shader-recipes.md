# Production Shader Recipes & Safety Invariants (`ags-vfx`)

Branchless, `NaN`-safe production shader blueprints covering Godot 4 `.gdshader`, Unity URP `.hlsl`/`.shader`, Unreal Material/HLSL `.usf`/`.ush`, and Bevy/Web `.wgsl`. Always verify engine syntax against `docs/engine-reference/<engine>/` before authoring code in `ags-dev`.

## 1. Mandatory Shader Safety Invariants (Checked by `ags media check shader`)

1. **Linear / sRGB Color Tagging**: Every color uniform MUST declare its color space so linear pipelines never wash out artist hex colors:
   - Godot 4: `uniform vec4 flash_color : source_color = vec4(1.0, 0.9, 0.7, 1.0);`
   - Unity URP: `[MainColor]` / `[HDR]` shader properties (converted sRGB -> Linear automatically); Unreal: Linear Color parameter (`FLinearColor`); WGSL: linear `vec4<f32>` uniform buffer converted from sRGB on upload.
2. **`NaN`-Proof `pow()` Guard**: Negative bases from floating-point grazing angles (`1.0 - dot(N, V) == -0.0001`) produce `NaN`, which spreads across ACES/AgX bloom passes into black/magenta screen boxes! ALWAYS wrap bases and exponents:
   - `pow(clamp(1.0 - dot(N, V), 0.0, 1.0), max(0.001, rim_power))` (GLSL/GDShader/WGSL)
   - `pow(saturate(1.0 - dot(N, V)), max(0.001, _RimPower))` (HLSL/USF)
3. **Pixel-Art Sampler Lock**: Any pixel-art texture uniform MUST declare nearest filtering (`filter_nearest` in `.gdshader`, `Point` clamp sampler in HLSL/WGSL, `TF_Nearest` in Unreal) to prevent blurred mixels.
4. **Zero Hot-Loop Texture Fetches**: Never sample textures inside dynamic `for`/`while` loops; prefer separable 2-pass kernels, pre-baked LUTs, or unrolled fixed tap counts.
5. **Precision & Branchlessness**: Prefer `step()`, `mix()`/`lerp()`, and `smoothstep()` over fragment `if` branches; use `half`/`mediump` on mobile/web targets where float32 precision is unnecessary. Guard `normalize()` denominators with `max(length(v), 1e-4)` when vectors can approach zero.
6. **PSO / Shader Warmup**: Register every combat/VFX/post-process material in a preload/warmup scene or PSO cache so first-encounter impacts never cause frame-time stutters.

## 2. 4-Engine Shader API Mapping Table

| Concept | Godot 4 (`.gdshader`) | Unity URP (`.hlsl` / `.shader`) | Unreal Material / HLSL (`.usf` / `.ush`) | Bevy / Web (`.wgsl`) |
|---|---|---|---|---|
| **Color-Space Tag** | `uniform vec4 col : source_color;` | `[MainColor]` / `[HDR] _Col ("Col", Color)` (`UnityPerMaterial` CBUFFER) | `FLinearColor` Vector Parameter (`MaterialExpressionVectorParameter`) | Linear `vec4<f32>` in `@group(2) @binding(0) var<uniform>` (sRGB->Linear on CPU) |
| **`NaN`-Safe `pow()`** | `pow(clamp(x, 0.0, 1.0), max(0.001, p))` | `pow(saturate(x), max(0.001, _P))` | `pow(saturate(x), max(0.001, P))` | `pow(clamp(x, 0.0, 1.0), max(0.001, p))` |
| **Depth Sampling & Linear Eye Z** | `uniform sampler2D depth_tex : hint_depth_texture, filter_linear_mipmap;` (Godot 4 replacement for `DEPTH_TEXTURE`) + `INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, raw_d, 1.0)` (`-upos.z / upos.w`) | `#include ".../DeclareDepthTexture.hlsl"`; `LinearEyeDepth(SampleSceneDepth(screenUV), _ZBufferParams)` | `SceneDepth` node / `CalcSceneDepth(ScreenUV)` / `SceneTextureLookup(UV, 1, false).r` (cm; `PixelDepth` for frag Z) | `@binding(d) var depth_tex: texture_depth_2d;` + `textureLoad(depth_tex, vec2<i32>(clip.xy), 0)` linearized via `inv_proj` or reverse-Z `z_near / max(d, 1e-6)` |
| **Screen Color Texture** | `uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;` (`texture(screen_tex, uv)`) | `#include ".../DeclareOpaqueTexture.hlsl"`; `SampleSceneColor(screenUV)` | `PostProcessInput0` / `SceneTextureLookup(ViewportUVToBufferUV(UV), 14, false)` | Screen bind group: `var screen_tex: texture_2d<f32>;` + `var screen_samp: sampler;` (`textureSample`) |
| **Vertex Offset** | `void vertex() { VERTEX += offset; }` (`MODEL_MATRIX` for world pos) | `VertexPositionInputs`: offset `positionOS` or `positionWS` before `TransformWorldToHClip(posWS)` | `WorldPositionOffset` pin (Z-up, cm; `GetWorldPosition(Parameters)`) | `@vertex` fn offsetting `local_pos` or `world_pos = (model * vec4(pos, 1.0)).xyz` before `view_proj` |
| **Pixel-Art Nearest Sampler** | `uniform sampler2D tex : source_color, filter_nearest, repeat_disable;` | `TEXTURE2D(_MainTex); SAMPLER(sampler_point_clamp);` (`SAMPLE_TEXTURE2D`) | Texture Asset `Filter = TF_Nearest`, `AddressX/Y = TA_Clamp` (`Texture2DSample`) | `FilterMode::Nearest` + `AddressMode::ClampToEdge` sampler (or integer `textureLoad`) |
| **Per-Instance Data** | `instance uniform float flash_amount;` | `UNITY_INSTANCING_BUFFER` / `MaterialPropertyBlock` (`SRP Batcher`-safe CBUFFER) | `PerInstanceCustomData` / `CustomPrimitiveData[idx]` | Storage/uniform array indexed by `@builtin(instance_index)` |

## 3. Fourteen Core Production Shader Blueprints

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

### Recipe 2: `NaN`-Safe Fresnel Edge Rim Highlight
- **Purpose**: Separate heroes and interactables from dark backgrounds and accent status buffs without HDR bloom `NaN` boxes.
- **Godot 4 (`.gdshader` — `spatial`)**:
  ```glsl
  uniform vec4 rim_color : source_color = vec4(0.4, 0.85, 1.0, 1.0);
  uniform float rim_power : hint_range(0.5, 8.0) = 3.0;
  uniform float rim_strength : hint_range(0.0, 4.0) = 1.25;
  // In fragment():
  float ndotv = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
  float rim = pow(clamp(1.0 - ndotv, 0.0, 1.0), max(0.001, rim_power)) * rim_strength;
  EMISSION += rim_color.rgb * rim;
  ```
- **Unity URP (`.hlsl`)**:
  ```hlsl
  half3 N = normalize(IN.normalWS);
  half3 V = normalize(GetWorldSpaceNormalizeViewDir(IN.positionWS));
  half rim = pow(saturate(1.0h - saturate(dot(N, V))), max(0.001h, _RimPower)) * _RimStrength;
  emission += _RimColor.rgb * rim;
  ```
- **Unreal Material / `.usf`**:
  ```hlsl
  float ndotv = saturate(dot(normalize(Parameters.WorldNormal), normalize(Parameters.CameraVector)));
  float rim = pow(saturate(1.0 - ndotv), max(0.001, RimPower)) * RimStrength;
  EmissiveColor += RimColor.rgb * rim;
  ```
- **Bevy / Web (`.wgsl`)**:
  ```wgsl
  let n = normalize(in.world_normal);
  let v = normalize(view.world_pos - in.world_pos);
  let ndotv = clamp(dot(n, v), 0.0, 1.0);
  let rim = pow(clamp(1.0 - ndotv, 0.0, 1.0), max(0.001, u.rim_power)) * u.rim_strength;
  emissive += u.rim_color.rgb * rim;
  ```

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

### Recipe 4: AoE Combat Telegraph Decal (Colorblind-Safe)
- **Purpose**: Unmistakable enemy attack zone with live timing fill that stays legible under deuteranopia/protanopia/achromatopsia.
- **Core Math (Branchless Polar SDF + Diagonal Hatch Pattern)**:
  ```glsl
  float r = length(uv * 2.0 - 1.0);
  float inside = step(r, 1.0);
  float border = smoothstep(0.91, 0.95, r) * inside;
  float fill = step(r, clamp(fill_progress, 0.0, 1.0)) * inside;
  float stripes = step(0.5, fract((uv.x + uv.y) * 8.0));
  float alpha = clamp(border * 0.95 + fill * (0.28 + 0.22 * stripes), 0.0, 1.0);
  vec3 rgb = mix(fill_color.rgb, border_color.rgb * hdr_boost, border);
  ```
- **Multi-Engine Bindings**:
  - **Godot 4**: `spatial` transparent quad (`render_mode unshaded, depth_draw_never, cull_disabled;`) or `Decal` projection with `: source_color` danger/border uniforms.
  - **Unity URP**: `URP DecalProjector` shader (`DECAL_SURFACE_GRADIENT` / `Blend SrcAlpha OneMinusSrcAlpha`) reading projected decal UV and `_FillProgress` from `MaterialPropertyBlock`.
  - **Unreal**: `MaterialDomain = MD_DeferredDecal`, `BlendMode = Translucent`, using `TexCoord[0]` for polar `r` and `DynamicParameter` / `CustomPrimitiveData[0]` for `FillProgress`.
  - **Bevy / Web (`.wgsl`)**: Alpha-blended ground quad or screen-space decal pass projecting world XZ into local `[-1, 1]` UV, evaluating the identical `step`/`smoothstep`/`fract` math.

### Recipe 5: Noise + Emissive Edge Dissolve
- **Purpose**: Death, spawn, and teleport transitions with a hot HDR burn rim that vanishes cleanly at `dissolve_t == 0.0`.
- **Godot 4 (`.gdshader` — `spatial`)**:
  ```glsl
  uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
  uniform vec4 edge_color : source_color = vec4(1.0, 0.35, 0.05, 1.0);
  uniform float dissolve_t : hint_range(0.0, 1.0) = 0.0;
  uniform float edge_width : hint_range(0.01, 0.25) = 0.08;
  uniform float hdr_intensity = 3.0;
  void fragment() {
      float n = texture(noise_tex, UV).r;
      if (n < dissolve_t) { discard; }
      float active = step(0.001, dissolve_t);
      float edge = (1.0 - smoothstep(dissolve_t, dissolve_t + edge_width, n)) * active;
      EMISSION += edge_color.rgb * hdr_intensity * edge;
  }
  ```
- **Unity URP (`.hlsl` — `AlphaClip` enabled)**:
  ```hlsl
  half n = SAMPLE_TEXTURE2D(_NoiseTex, sampler_NoiseTex, IN.uv).r;
  clip(n - _DissolveT);
  half edge = (1.0h - smoothstep(_DissolveT, _DissolveT + _EdgeWidth, n)) * step(0.001h, _DissolveT);
  emission += _EdgeColor.rgb * _HdrIntensity * edge;
  ```
- **Unreal Material / `.usf` (`BlendMode = BLEND_Masked`, `OpacityMaskClipValue = 0.001`)**:
  ```hlsl
  float n = Texture2DSample(NoiseTex, NoiseTexSampler, UV).r;
  OpacityMask = n - DissolveT;
  float edge = (1.0 - smoothstep(DissolveT, DissolveT + EdgeWidth, n)) * step(0.001, DissolveT);
  EmissiveColor += EdgeColor.rgb * HdrIntensity * edge;
  ```
- **Bevy / Web (`.wgsl`)**:
  ```wgsl
  let n = textureSample(noise_tex, noise_samp, in.uv).r;
  if (n < u.dissolve_t) { discard; }
  let edge = (1.0 - smoothstep(u.dissolve_t, u.dissolve_t + u.edge_width, n)) * step(0.001, u.dissolve_t);
  emissive += u.edge_color.rgb * u.hdr_intensity * edge;
  ```

### Recipe 6: Stylized Water & Depth Intersection Foam
- **Purpose**: Readable shoreline and actor intersection without muddy alpha sorting artifacts.
- **Shared Dual-Scroll & Beer-Lambert Foam Math**:
  ```glsl
  float n1 = texture(noise_tex, uv + time * vec2(0.03, 0.02)).r;
  float n2 = texture(noise_tex, uv * 1.4 - time * vec2(0.025, 0.015)).r;
  float foam_noise = 0.5 * (n1 + n2);
  float shallow_t = exp(-depth_delta * density);
  vec3 water_col = mix(deep_color.rgb, shallow_color.rgb, shallow_t);
  float foam = step(depth_delta, foam_width + foam_noise * 0.15);
  vec3 final_rgb = mix(water_col, foam_color.rgb, foam);
  ```
- **Engine-Specific Linear `depth_delta` Extraction**:
  - **Godot 4 (`.gdshader`, works on both standard and 4.3+ Reverse-Z)**:
    ```glsl
    uniform sampler2D depth_tex : hint_depth_texture, filter_linear_mipmap;
    float raw_d = texture(depth_tex, SCREEN_UV).x;
    vec4 upos = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, raw_d, 1.0);
    float scene_z = -(upos.z / upos.w);
    float frag_z = -VERTEX.z;
    float depth_delta = max(0.0, scene_z - frag_z);
    ```
  - **Unity URP (`.hlsl`, `Queue=Transparent`, URP Depth Texture enabled)**:
    ```hlsl
    #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
    float2 screenUV = IN.screenPos.xy / max(IN.screenPos.w, 1e-4);
    float sceneEye = LinearEyeDepth(SampleSceneDepth(screenUV), _ZBufferParams);
    float fragEye = LinearEyeDepth(IN.positionCS.z, _ZBufferParams);
    float depth_delta = max(0.0, sceneEye - fragEye);
    ```
  - **Unreal Material / `.usf` (`SingleLayerWater` or `Translucent`)**:
    ```hlsl
    // CalcSceneDepth & PixelDepth are in cm; multiply by 0.01 for meter-scale density parity
    float depth_delta = max(0.0, (CalcSceneDepth(ScreenUV) - PixelDepth) * 0.01);
    ```
  - **Bevy / Web (`.wgsl` — Reverse-Z infinite perspective or `inv_proj`)**:
    ```wgsl
    let raw_d = textureLoad(depth_tex, vec2<i32>(in.clip_pos.xy), 0);
    let scene_z = view.z_near / max(raw_d, 1e-6);
    let frag_z = view.z_near / max(in.clip_pos.z, 1e-6);
    let depth_delta = max(0.0, scene_z - frag_z);
    ```

### Recipe 7: World-Space Phase Wind Foliage
- **Purpose**: Living grass, canopies, and banners with coherent rolling gusts and zero CPU per-instance overhead. Anchor roots with `mask = COLOR.r` (vertex red channel = `0` at root, `1` at tip) or `1.0 - uv.y`.
- **Godot 4 (`.gdshader` — `vertex()`, Y-up)**:
  ```glsl
  void vertex() {
      float mask = clamp(COLOR.r, 0.0, 1.0);
      vec3 wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
      float phase = TIME * wind_speed + dot(wpos.xz, vec2(0.7, 0.5));
      float sway = (sin(phase) + 0.35 * sin(phase * 2.3)) * sway_amp * mask;
      VERTEX.xz += normalize(wind_dir) * sway;
  }
  ```
- **Unity URP (`.hlsl` — `vert`, Y-up)**:
  ```hlsl
  float3 posWS = TransformObjectToWorld(IN.positionOS.xyz);
  float mask = saturate(IN.color.r);
  float phase = _Time.y * _WindSpeed + dot(posWS.xz, float2(0.7, 0.5));
  float sway = (sin(phase) + 0.35 * sin(phase * 2.3)) * _SwayAmp * mask;
  posWS.xz += normalize(_WindDir.xy) * sway;
  OUT.positionHCS = TransformWorldToHClip(posWS);
  ```
- **Unreal Material / `.usf` (`WorldPositionOffset`, Z-up & cm)**:
  ```hlsl
  float3 WPos = GetWorldPosition(Parameters);
  float Mask = saturate(Parameters.VertexColor.r);
  float Phase = View.GameTime * WindSpeed + dot(WPos.xy * 0.01, float2(0.7, 0.5));
  float Sway = (sin(Phase) + 0.35 * sin(Phase * 2.3)) * SwayAmpCm * Mask;
  WorldPositionOffset = float3(normalize(WindDir.xy) * Sway, 0.0);
  ```
- **Bevy / Web (`.wgsl` — `@vertex`, Y-up)**:
  ```wgsl
  let wpos = (model.world_from_local * vec4<f32>(in.pos, 1.0)).xyz;
  let mask = clamp(in.color.r, 0.0, 1.0);
  let phase = globals.time * u.wind_speed + dot(wpos.xz, vec2<f32>(0.7, 0.5));
  let sway = (sin(phase) + 0.35 * sin(phase * 2.3)) * u.sway_amp * mask;
  let dir = normalize(u.wind_dir);
  let displaced = wpos + vec3<f32>(dir.x * sway, 0.0, dir.y * sway);
  out.clip_pos = view.clip_from_world * vec4<f32>(displaced, 1.0);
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
  - **Unreal Paper2D**: Set both index sprite and LUT Texture2D to `Filter = TF_Nearest`, `MipGenSettings = TMGS_NoMipmaps`, `SRGB = false` on the index mask + normal map (`bFlipGreenChannel = true` for DirectX `-Y`), `SRGB = true` on the color LUT.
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

### Recipe 10: Radial Distortion Shockwave
- **Purpose**: Heavy hit, parry, or explosion spatial punch with aspect-ratio-correct rings and bounded screen radius (`max_radius <= 0.35` so HUD edges never tear).
- **Shared Aspect-Corrected, `NaN`-Safe Ring Math**:
  ```glsl
  vec2 delta = screen_uv - center_uv;
  vec2 scaled = vec2(delta.x * aspect, delta.y);
  float d = length(scaled);
  vec2 safe_dir = delta / max(length(delta), 1e-4); // avoids NaN at exact center
  float r = min(radius, 0.35);
  float ring = smoothstep(r - thickness, r, d) * (1.0 - smoothstep(r, r + thickness, d));
  vec2 offset = safe_dir * ring * strength;
  ```
- **Per-Engine Screen Sampling**:
  - **Godot 4 (`.gdshader` — `canvas_item` on fullscreen `ColorRect` or `spatial` billboard)**:
    ```glsl
    uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;
    vec2 uv = clamp(SCREEN_UV - offset, vec2(0.0), vec2(1.0));
    COLOR = texture(screen_tex, uv);
    ```
  - **Unity URP (`.hlsl` — `DeclareOpaqueTexture.hlsl` or Fullscreen Render Feature)**:
    ```hlsl
    #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareOpaqueTexture.hlsl"
    float2 uv = saturate(screenUV - offset);
    half3 col = SampleSceneColor(uv);
    ```
  - **Unreal Post-Process Material / `.usf`**:
    ```hlsl
    // Use ViewportUVToBufferUV in .usf when dynamic resolution / TAA render scale != 1.0
    float2 uv = saturate(ViewportUV - offset);
    float3 col = SceneTextureLookup(ViewportUVToBufferUV(uv), 14, false).rgb; // PPI_PostProcessInput0
    ```
  - **Bevy / Web (`.wgsl` — Post-Process Screen Bind Group)**:
    ```wgsl
    let uv = clamp(in.uv - offset, vec2<f32>(0.0), vec2<f32>(1.0));
    let col = textureSample(screen_tex, screen_samp, uv);
    ```

### Recipe 11: Color-Grading LUT & Pixel-Perfect Sub-Pixel Snap
- **Part A — Horizontal Strip-LUT 3D Slice Indexing Math (`N = 16` -> `256x16` or `N = 32` -> `1024x32`)**:
  - Apply in post-process after tonemapping on sRGB-encoded `[0, 1]` color (or use log-encoded LUTs in HDR pipelines). Half-texel offsets prevent neighboring blue slices from bleeding across tile edges!
  ```glsl
  // Works in GLSL/GDShader, HLSL (s/mix/lerp, clamp/saturate), and WGSL (vec3<f32>)
  vec3 sample_strip_lut(sampler2D lut_tex, vec3 srgb_col, float N) {
      vec3 c = clamp(srgb_col, 0.0, 1.0);
      float max_i = N - 1.0;
      float b_scaled = c.b * max_i;
      float slice0 = floor(b_scaled);
      float slice1 = min(slice0 + 1.0, max_i);
      float frac_b = b_scaled - slice0;
      float u_in_slice = (c.r * max_i + 0.5) / N;
      float v = (c.g * max_i + 0.5) / N; // invert to (1.0 - v) only if LUT rows are bottom-up
      float u0 = (slice0 + u_in_slice) / N;
      float u1 = (slice1 + u_in_slice) / N;
      vec3 col0 = texture(lut_tex, vec2(u0, v)).rgb;
      vec3 col1 = texture(lut_tex, vec2(u1, v)).rgb;
      return mix(col0, col1, frac_b);
  }
  ```
  - **Multi-Engine Bindings**:
    - **Godot 4**: Use built-in `Environment.adjustment_color_correction` (2D strip / 3D `ImageTexture3D`), or a post-process `canvas_item` shader with `uniform sampler2D lut_tex : source_color, filter_linear, repeat_disable;`.
    - **Unity URP**: Use `Volume` -> `ColorLookup` (native `1024x32` strip) or custom URP blit with `SAMPLE_TEXTURE2D(_LutTex, sampler_linear_clamp, float2(u0, v))`.
    - **Unreal**: Assign a `256x16` strip to `PostProcessVolume.ColorGradingLUT` (`TextureGroup = TEXTUREGROUP_ColorLookupTable`, `MipGenSettings = NoMipmaps`), or sample manually in a post-process material (`UV.y` is top-down).
    - **Bevy / Web (`.wgsl`)**: Prefer native `texture_3d<f32>` (`let uvw = clamp(c, vec3(0.0), vec3(1.0)) * ((N - 1.0) / N) + (0.5 / N); textureSample(lut_3d, linear_samp, uvw).rgb`) or run the identical strip math against `texture_2d<f32>`.
- **Part B — Pixel-Perfect Sub-Pixel Camera Snap (Zero Mixel Shimmer)**:
  - Snap camera/sprite world coordinates to integer texel increments (`ppu` = pixels per world unit):
    ```glsl
    // CPU / Camera controller (all engines):
    snapped_pos = round(camera_world_pos * ppu) / ppu
    subpixel_residual_px = (camera_world_pos - snapped_pos) * ppu // in [-0.5, +0.5] native px
    ```
  - **Overscan Native-Res Blit Shader (Smooth 60/120Hz Pan + Crisp Nearest Pixels)**:
    Render the 2D world to a native-resolution offscreen target padded by `+2px` (`(W + 2, H + 2)`), snap the world camera to `snapped_pos`, and shift the integer-upscaled display quad UV by `subpixel_residual_px / vec2(W + 2, H + 2)` using a **nearest** sampler (`filter_nearest` in Godot `SubViewportContainer`, `PointClamp` blit in Unity URP `PixelPerfectCamera`, `TF_Nearest` render target in Unreal Paper2D, `FilterMode::Nearest` blit in Bevy/Web WGSL).

### Recipe 12: Stylized Colored-Shadow Ramp + AO-as-Shadow-Nudge (*BotW / Guilty Gear Xrd*)
- **Purpose**: Rich hue-shifted shadows (cool indigo/violet or warm bounced crevices) without muddy dark-grey dirt. **STRICTLY BAN post-multiplying AO onto final RGB** (`final_rgb *= ao` desaturates shadows into mud); instead, inject AO and optional vertex-color shadow bias into `N·L` **BEFORE** sampling the 1D Colored-Shadow Ramp LUT so creases naturally step into vibrant colored shadows.
- **Godot 4 (`.gdshader` — `spatial`)**:
  ```glsl
  shader_type spatial;
  uniform sampler2D albedo_tex : source_color, filter_linear_mipmap;
  uniform sampler2D ao_tex : filter_linear_mipmap;
  uniform sampler2D shadow_ramp_tex : source_color, filter_linear, repeat_disable;
  uniform vec4 rim_color : source_color = vec4(0.95, 0.88, 0.72, 1.0);
  uniform float ao_nudge : hint_range(0.0, 1.0) = 0.55;
  uniform float rim_power : hint_range(0.5, 8.0) = 3.5;
  varying float v_ao;
  void fragment() {
      ALBEDO = texture(albedo_tex, UV).rgb;
      v_ao = texture(ao_tex, UV).r * COLOR.r; // COLOR.r = optional Guilty Gear vertex shadow mask
  }
  void light() {
      float ndotl = dot(normalize(NORMAL), normalize(LIGHT)) * 0.5 + 0.5;
      float nudged = clamp(ndotl * ATTENUATION - (1.0 - v_ao) * ao_nudge, 0.0, 1.0);
      vec3 ramp_col = texture(shadow_ramp_tex, vec2(nudged, 0.5)).rgb;
      float ndotv = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
      float rim = pow(clamp(1.0 - ndotv, 0.0, 1.0), max(0.001, rim_power)) * step(0.55, nudged);
      DIFFUSE_LIGHT += ALBEDO * ramp_col * LIGHT_COLOR + rim_color.rgb * rim * 0.35;
  }
  ```
- **Unity URP (`.hlsl` — `MainLight` stylized forward pass)**:
  ```hlsl
  // [MainColor] half4 _RimColor; TEXTURE2D(_ShadowRampTex); SAMPLER(sampler_linear_clamp);
  Light mainLight = GetMainLight(shadowCoord);
  half ndotl = dot(normalize(IN.normalWS), normalize(mainLight.direction)) * 0.5h + 0.5h;
  half aoMask = SAMPLE_TEXTURE2D(_AoTex, sampler_AoTex, IN.uv).r * IN.color.r;
  half nudged = saturate(ndotl * mainLight.shadowAttenuation - (1.0h - aoMask) * _AoNudge);
  half3 rampCol = SAMPLE_TEXTURE2D(_ShadowRampTex, sampler_linear_clamp, half2(nudged, 0.5h)).rgb;
  half ndotv = saturate(dot(normalize(IN.normalWS), normalize(viewDirWS)));
  half rim = pow(saturate(1.0h - ndotv), max(0.001h, _RimPower)) * step(0.55h, nudged);
  half3 litRgb = albedo * rampCol * mainLight.color + _RimColor.rgb * rim * 0.35h;
  ```
- **Unreal Material / `.usf` (Custom Stylized Lighting Node)**:
  ```hlsl
  // ShadowRampTex: SRGB = true, AddressX = TA_Clamp; AoTex: SRGB = false; RimColor: FLinearColor
  float ndotl = dot(normalize(WorldNormal), normalize(LightDirWS)) * 0.5 + 0.5;
  float aoMask = Texture2DSample(AoTex, AoTexSampler, UV).r * VertexColor.r;
  float nudged = saturate(ndotl * ShadowAtten - (1.0 - aoMask) * AoNudge);
  float3 rampCol = Texture2DSample(ShadowRampTex, ShadowRampTexSampler, float2(nudged, 0.5)).rgb;
  float ndotv = saturate(dot(normalize(WorldNormal), normalize(CameraVector)));
  float rim = pow(saturate(1.0 - ndotv), max(0.001, RimPower)) * step(0.55, nudged);
  float3 outRgb = Albedo * rampCol * LightColor.rgb + RimColor.rgb * rim * 0.35;
  ```
- **Bevy / Web (`.wgsl` — Stylized Ramp Fragment)**:
  ```wgsl
  let ndotl = dot(normalize(in.world_normal), normalize(light.dir)) * 0.5 + 0.5;
  let ao_mask = textureSample(ao_tex, linear_samp, in.uv).r * in.color.r;
  let nudged = clamp(ndotl * shadow_atten - (1.0 - ao_mask) * u.ao_nudge, 0.0, 1.0);
  let ramp_col = textureSample(shadow_ramp_tex, clamp_linear_samp, vec2<f32>(nudged, 0.5)).rgb;
  let ndotv = clamp(dot(normalize(in.world_normal), normalize(view_dir)), 0.0, 1.0);
  let rim = pow(clamp(1.0 - ndotv, 0.0, 1.0), max(0.001, u.rim_power)) * step(0.55, nudged);
  let lit_rgb = albedo * ramp_col * light.color.rgb + u.rim_color.rgb * rim * 0.35;
  ```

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
  float3 nRaw = Texture2DSample(NormalTex, PointClampSampler, UV).rgb * 2.0 - 1.0;
  float3 n = normalize(float3(nRaw.x, -nRaw.y, nRaw.z)); // DirectX -Y parity with OpenGL +Y sheets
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

### Recipe 14: *Firewatch / Ori* Atmospheric Depth Fog & Parallax Aerial-Perspective
- **Purpose**: Stratified illustration-style atmospheric fog slicing depth into `Near -> Mid -> Far` hue bands modulated by elevation height and directional sun/light-shaft Mie glow. Keeps the playable plane crisp while pushing background landmarks into cohesive aerial perspective (pairs with `ags-world` `parallax-and-depth.md`).
- **Godot 4 (`.gdshader` — `spatial` overlay or post-process)**:
  ```glsl
  shader_type spatial;
  render_mode unshaded, depth_test_disabled, cull_disabled;
  uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;
  uniform sampler2D depth_tex : hint_depth_texture, filter_linear_mipmap;
  uniform vec4 fog_near_color : source_color = vec4(0.88, 0.56, 0.36, 1.0);
  uniform vec4 fog_mid_color : source_color = vec4(0.45, 0.29, 0.42, 1.0);
  uniform vec4 fog_far_color : source_color = vec4(0.16, 0.14, 0.28, 1.0);
  uniform vec4 shaft_color : source_color = vec4(1.0, 0.85, 0.55, 1.0);
  uniform vec3 sun_dir_ws = vec3(0.4, 0.35, -0.84);
  uniform float fog_start = 12.0;
  uniform float fog_end = 140.0;
  uniform float height_base = 0.0;
  uniform float height_falloff = 0.04;
  uniform float shaft_power : hint_range(1.0, 16.0) = 6.0;
  uniform float shaft_strength : hint_range(0.0, 1.5) = 0.45;
  void fragment() {
      vec3 scene_rgb = texture(screen_tex, SCREEN_UV).rgb;
      float raw_d = texture(depth_tex, SCREEN_UV).x;
      vec4 vpos = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, raw_d, 1.0);
      vpos.xyz /= max(abs(vpos.w), 1e-4);
      vec3 wpos = (INV_VIEW_MATRIX * vec4(vpos.xyz, 1.0)).xyz;
      float dist = length(vpos.xyz);
      float d_t = clamp((dist - fog_start) / max(fog_end - fog_start, 0.001), 0.0, 1.0);
      float h_atten = exp(-max(0.0, wpos.y - height_base) * height_falloff);
      vec3 band_rgb = mix(mix(fog_near_color.rgb, fog_mid_color.rgb, smoothstep(0.0, 0.5, d_t)),
                          fog_far_color.rgb, smoothstep(0.45, 1.0, d_t));
      vec3 v_ws = normalize(wpos - CAMERA_POSITION_WORLD);
      vec3 s_ws = sun_dir_ws / max(length(sun_dir_ws), 1e-4);
      float shaft = pow(clamp(dot(v_ws, s_ws), 0.0, 1.0), max(0.001, shaft_power)) * shaft_strength;
      float fog_a = clamp(d_t * (0.45 + 0.55 * h_atten), 0.0, 0.92);
      ALBEDO = mix(scene_rgb, band_rgb + shaft_color.rgb * shaft, fog_a);
  }
  ```
- **Unity URP (`.hlsl` — Fullscreen Render Feature with `DeclareDepthTexture.hlsl` & `DeclareOpaqueTexture.hlsl`)**:
  ```hlsl
  // [MainColor] half4 _FogNearColor, _FogMidColor, _FogFarColor; [HDR] half4 _ShaftColor;
  float rawD = SampleSceneDepth(screenUV);
  float3 wpos = ComputeWorldSpacePosition(screenUV, rawD, UNITY_MATRIX_I_VP);
  float dist = distance(_WorldSpaceCameraPos, wpos);
  half dT = saturate((dist - _FogStart) / max(_FogEnd - _FogStart, 0.001));
  half hAtten = exp(-max(0.0, wpos.y - _HeightBase) * _HeightFalloff);
  half3 bandRgb = lerp(lerp(_FogNearColor.rgb, _FogMidColor.rgb, smoothstep(0.0h, 0.5h, dT)),
                       _FogFarColor.rgb, smoothstep(0.45h, 1.0h, dT));
  half3 vWS = normalize(wpos - _WorldSpaceCameraPos);
  half3 sWS = _SunDirWS.xyz / max(length(_SunDirWS.xyz), 1e-4h);
  half shaft = pow(saturate(dot(vWS, sWS)), max(0.001h, _ShaftPower)) * _ShaftStrength;
  half fogA = clamp(dT * (0.45h + 0.55h * hAtten), 0.0h, 0.92h);
  half3 outRgb = lerp(SampleSceneColor(screenUV), bandRgb + _ShaftColor.rgb * shaft, fogA);
  ```
- **Unreal Post-Process Material / `.usf` (Z-up & cm -> m conversion)**:
  ```hlsl
  float3 sceneRgb = SceneTextureLookup(ViewportUVToBufferUV(ViewportUV), 14, false).rgb;
  float distM = CalcSceneDepth(ViewportUV) * 0.01;
  float worldZM = AbsoluteWorldPosition.z * 0.01; // Z-up in Unreal
  float dT = saturate((distM - FogStartM) / max(FogEndM - FogStartM, 0.001));
  float hAtten = exp(-max(0.0, worldZM - HeightBaseM) * HeightFalloff);
  float3 bandRgb = lerp(lerp(FogNearColor.rgb, FogMidColor.rgb, smoothstep(0.0, 0.5, dT)),
                        FogFarColor.rgb, smoothstep(0.45, 1.0, dT));
  float3 vWS = normalize(AbsoluteWorldPosition - ResolvedView.WorldCameraOrigin);
  float3 sWS = SunDirWS / max(length(SunDirWS), 1e-4);
  float shaft = pow(saturate(dot(vWS, sWS)), max(0.001, ShaftPower)) * ShaftStrength;
  float fogA = clamp(dT * (0.45 + 0.55 * hAtten), 0.0, 0.92);
  float3 outRgb = lerp(sceneRgb, bandRgb + ShaftColor.rgb * shaft, fogA);
  ```
- **Bevy / Web (`.wgsl` — Reverse-Z Depth Fog & 2D/2.5D Parallax Aerial Tint)**:
  ```wgsl
  let scene_rgb = textureSample(screen_tex, screen_samp, in.uv).rgb;
  let raw_d = textureLoad(depth_tex, vec2<i32>(in.clip_pos.xy), 0);
  let dist = view.z_near / max(raw_d, 1e-6); // Or pass fixed layer_depth for 2D parallax planes
  let d_t = clamp((dist - u.fog_start) / max(u.fog_end - u.fog_start, 0.001), 0.0, 1.0);
  let h_atten = exp(-max(0.0, world_pos.y - u.height_base) * u.height_falloff);
  let band_rgb = mix(mix(u.fog_near_color.rgb, u.fog_mid_color.rgb, smoothstep(0.0, 0.5, d_t)),
                     u.fog_far_color.rgb, smoothstep(0.45, 1.0, d_t));
  let v_ws = normalize(world_pos - view.world_pos);
  let s_ws = u.sun_dir_ws / max(length(u.sun_dir_ws), 1e-4);
  let shaft = pow(clamp(dot(v_ws, s_ws), 0.0, 1.0), max(0.001, u.shaft_power)) * u.shaft_strength;
  let fog_a = clamp(d_t * (0.45 + 0.55 * h_atten), 0.0, 0.92);
  let out_rgb = mix(scene_rgb, band_rgb + u.shaft_color.rgb * shaft, fog_a);
  ```

## 4. Validation
Run `python .ags/cli.py media check shader [target]` on a single shader file (`.gdshader`, `.shader`, `.hlsl`, `.usf`, `.ush`, `.wgsl`, `.glsl`) or omit `[target]` (or pass a directory) for a project-wide shader sweep; resolve every `NaN` `pow()`, missing `source_color`, or hot-loop texture fetch, then run `python .ags/cli.py media check all` to write `.ags/state/media-receipt.json` before `ags-verify`.
