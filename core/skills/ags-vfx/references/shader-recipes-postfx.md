# Post-Processing, Color Grading & Depth Fog Shader Recipes (`ags-vfx`)

Modular pack for [shader-recipes.md](shader-recipes.md). Covers Recipes **10, 11, and 14** across Godot 4 (`.gdshader`), Unity URP (`.hlsl`), Unreal Post-Process (`.usf`), and Bevy/Web (`.wgsl`). Always enforce the [Mandatory Shader Safety Invariants](shader-recipes.md#1-mandatory-shader-safety-invariants-checked-by-ags-media-check-shader).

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

### Recipe 14: *Firewatch / Ori* Atmospheric Depth Fog & Parallax Aerial-Perspective
- **Purpose**: Stratified illustration-style atmospheric fog slicing depth into `Near -> Mid -> Far` hue bands modulated by elevation height and directional sun/light-shaft Mie glow. Keeps the playable plane crisp while pushing background landmarks into cohesive aerial perspective (pairs with `ags-world` `parallax-and-depth.md`).
- **Godot 4 (`.gdshader` — `spatial` overlay or post-process)**:
  - **Renderer NDC Z convention**: Forward+/Mobile (Vulkan/D3D12/Metal, Godot 4.3+ Reverse-Z) store `ndc_z = raw_d` in `[0, 1]`; `Compatibility` (OpenGL/WebGL) stores NDC Z in `[-1, 1]` (`ndc_z = raw_d * 2.0 - 1.0`). Guard `vpos.w` with a sign-preserving clamp so negative `vpos.w` never flips view-space signs.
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
      #if CURRENT_RENDERER == RENDERER_COMPATIBILITY
      float ndc_z = raw_d * 2.0 - 1.0; // OpenGL/WebGL Compatibility NDC Z in [-1, 1]
      #else
      float ndc_z = raw_d;             // Forward+/Mobile Reverse-Z NDC Z in [0, 1]
      #endif
      vec4 vpos = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, ndc_z, 1.0);
      vpos.xyz /= (vpos.w >= 0.0 ? max(vpos.w, 1e-4) : min(vpos.w, -1e-4));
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
  // Reconstruct world_pos from Reverse-Z NDC ([0, 1] Z, Y-up) via inverse view-projection matrix
  let ndc = vec4<f32>(in.uv.x * 2.0 - 1.0, (1.0 - in.uv.y) * 2.0 - 1.0, raw_d, 1.0);
  let world_h = view.world_from_clip * ndc;
  let safe_w = select(min(world_h.w, -1e-4), max(world_h.w, 1e-4), world_h.w >= 0.0);
  let world_pos = world_h.xyz / safe_w;
  let dist = length(world_pos - view.world_pos); // Or pass fixed layer_depth for 2D parallax planes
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
