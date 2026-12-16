# 3D Lighting, Surface, Water & Foliage Shader Recipes (`ags-vfx`)

Modular pack for [shader-recipes.md](shader-recipes.md). Covers Recipes **2, 4, 5, 6, 7, and 12** across Godot 4 (`.gdshader`), Unity URP (`.hlsl`/`.shader`), Unreal Material/HLSL (`.usf`), and Bevy/Web (`.wgsl`). Always enforce the [Mandatory Shader Safety Invariants](shader-recipes.md#1-mandatory-shader-safety-invariants-checked-by-ags-media-check-shader).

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
  - **Godot 4 (`.gdshader`, Forward+/Mobile Reverse-Z `[0, 1]` and Compatibility OpenGL/WebGL `[-1, 1]`)**:
    ```glsl
    uniform sampler2D depth_tex : hint_depth_texture, filter_linear_mipmap;
    float raw_d = texture(depth_tex, SCREEN_UV).x;
    #if CURRENT_RENDERER == RENDERER_COMPATIBILITY
    float ndc_z = raw_d * 2.0 - 1.0; // OpenGL/WebGL Compatibility NDC Z in [-1, 1]
    #else
    float ndc_z = raw_d;             // Forward+/Mobile Reverse-Z NDC Z in [0, 1]
    #endif
    vec4 upos = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, ndc_z, 1.0);
    float safe_w = (upos.w >= 0.0) ? max(upos.w, 1e-4) : min(upos.w, -1e-4);
    float scene_z = -(upos.z / safe_w);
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
