# Production Shader Recipes & Safety Invariants (`ags-vfx`)

Branchless, `NaN`-safe production shader blueprints covering Godot `.gdshader`, Unity URP `.hlsl`/`.shader`, Unreal `.usf`/`.ush`/Material, and Bevy/Web `.wgsl`/`.glsl`. Always verify engine syntax against `docs/engine-reference/<engine>/` before authoring code in `ags-dev`.

## 1. Mandatory Shader Safety Invariants (Checked by `ags media check shader`)

1. **Linear / sRGB Color Tagging**: Every color uniform MUST declare its color space so linear pipelines never wash out artist hex colors:
   - Godot 4: `uniform vec4 flash_color : source_color = vec4(1.0, 0.9, 0.7, 1.0);`
   - Unity URP: `[MainColor]` / `GammaToLinear` via shader properties; Unreal: Linear Color parameter (`FLinearColor`).
2. **`NaN`-Proof `pow()` Guard**: Negative bases from floating-point grazing angles (`1.0 - dot(N, V) == -0.0001`) produce `NaN`, which spreads across ACES/AgX bloom passes into black/magenta screen boxes! ALWAYS wrap bases and exponents:
   - `pow(clamp(1.0 - dot(N, V), 0.0, 1.0), max(0.001, rim_power))` (GLSL/GDShader/WGSL)
   - `pow(saturate(1.0 - dot(N, V)), max(0.001, _RimPower))` (HLSL/USF)
3. **Pixel-Art Sampler Lock**: Any pixel-art texture uniform MUST declare nearest filtering (`filter_nearest` in `.gdshader`, `Point` clamp sampler in HLSL/WGSL) to prevent blurred mixels.
4. **Zero Hot-Loop Texture Fetches**: Never sample textures inside dynamic `for`/`while` loops; prefer separable 2-pass kernels, pre-baked LUTs, or unrolled fixed tap counts.
5. **Precision & Branchlessness**: Prefer `step()`, `mix()`/`lerp()`, and `smoothstep()` over fragment `if` branches; use `half`/`mediump` on mobile/web targets where float32 precision is unnecessary.
6. **PSO / Shader Warmup**: Register every combat/VFX/post-process material in a preload/warmup scene or PSO cache so first-encounter impacts never cause frame-time stutters.

## 2. Eleven Core Production Shader Blueprints

### Recipe 1: Hit-Flash & Rim Damage Tint
- **Purpose**: 1-2 frame readable hit confirmation without erasing silhouette.
- **Math**: `vec3 out_rgb = mix(albedo, flash_color.rgb * flash_emission, clamp(flash_amount, 0.0, 1.0));`
- **Engines**: Godot `canvas_item`/`spatial` `uniform float flash_amount : hint_range(0.0, 1.0)`; Unity URP `MaterialPropertyBlock` (`_FlashAmount`, preserves SRP Batcher); Unreal `CustomPrimitiveData` per-instance float; WGSL uniform struct field.

### Recipe 2: `NaN`-Safe Fresnel Edge Rim Highlight
- **Purpose**: Separate heroes/interactables from dark backgrounds and accent status buffs.
- **Math**:
  ```glsl
  float ndotv = clamp(dot(normalize(N), normalize(V)), 0.0, 1.0);
  float rim = pow(clamp(1.0 - ndotv, 0.0, 1.0), max(0.001, rim_power)) * rim_strength;
  emission += rim_color.rgb * rim;
  ```

### Recipe 3: Distance-Compensated Outline (2D & 3D)
- **2D**: 4-neighbor (cardinal) or 8-neighbor alpha max sample at `TEXTURE_PIXEL_SIZE * outline_px` (`filter_nearest` for pixel art); draw outline where `center_a < 0.5 && max_neighbor_a > 0.5`.
- **3D**: Inverted-hull second pass extruding along smoothed vertex normals scaled by `clamp(cam_dist * width_scale, min_w, max_w)`, OR screen-space depth + normal Sobel edge filter in post-process.

### Recipe 4: AoE Combat Telegraph Decal (Colorblind-Safe)
- **Purpose**: Unmistakable enemy attack zone with live timing fill.
- **Math**: Polar `r = length(uv * 2.0 - 1.0)`; outer border `smoothstep(0.92, 0.96, r) * step(r, 1.0)`; inner progress fill `step(r, fill_progress)`; overlay diagonal stripe mask `step(0.5, fract((uv.x + uv.y) * 8.0))` so danger remains legible without color perception.

### Recipe 5: Noise + Emissive Edge Dissolve
- **Purpose**: Death, spawn, and teleport transitions.
- **Math**: Sample tileable grayscale noise `n`; discard (or alpha-clip) where `n < dissolve_t`; boost HDR edge emission where `smoothstep(dissolve_t, dissolve_t + edge_width, n) < 1.0` multiplied by `edge_color * hdr_intensity`.

### Recipe 6: Stylized Water & Depth Intersection Foam
- **Purpose**: Readable shoreline/actor intersection without muddy transparency.
- **Math**: Dual scrolling normal/noise UVs (`uv + time * vec2(0.03, 0.02)` + counter-scroll); compute linear depth delta `scene_depth - frag_depth`; blend shallow -> deep gradient via `exp(-depth_delta * density)`; crisp animated foam band where `depth_delta < foam_width + noise * 0.15`.

### Recipe 7: World-Space Phase Wind Foliage
- **Purpose**: Living grass/trees with zero CPU update cost.
- **Math (Vertex)**: Mask root stability via vertex color `COLOR.r` or `1.0 - uv.y`; offset `VERTEX.xz += wind_dir * sin(TIME * wind_speed + dot(world_pos.xz, vec2(0.7, 0.5))) * sway_amp * mask`.

### Recipe 8: 2D Normal-Map Dynamic Lighting & Palette-Swap LUT
- **Purpose**: Crisp dynamic lighting and faction/skin recolors on pixel art.
- **Rule**: Keep `filter_nearest` on both diffuse sprite and 1D/2D palette LUT (`256xN`); index palette via exact quantized key channel (`round(key * 255.0) / 255.0`) so bilinear interpolation never invents off-palette colors.

### Recipe 9: Motion-Synced Slash Arc Ribbon
- **Purpose**: Snappy 1-3 frame melee weapon smears.
- **Math**: Scroll noise along ribbon `uv.x - progress`; mask soft leading edge + sharp eroded tail using `smoothstep(erosion, erosion + 0.15, mask * trail_alpha)`; boost core with HDR `> 1.2` for selective bloom.

### Recipe 10: Radial Distortion Shockwave
- **Purpose**: Heavy hit / parry / explosion spatial punch.
- **Math**: Compute screen-space ring `ring = smoothstep(radius - thickness, radius, d) * (1.0 - smoothstep(radius, radius + thickness, d))`; offset screen texture UV by `normalize(delta) * ring * strength` clamped inside `[0.0, 1.0]` with bounded max radius (`<= 0.35` screen).

### Recipe 11: Color-Grading LUT & Pixel-Perfect Sub-Pixel Snap
- **LUT**: 3D/strip `16x16x16` or `32x32x32` color-grading texture sampled in post-process for instant biome color-script consistency.
- **Sub-Pixel Snap**: Snap 2D camera/sprite world coordinates to integer texel increments (`round(pos * ppu) / ppu`) or render at native pixel resolution and integer-upscale with sub-pixel smooth camera offset in the display shader.

## 3. Validation
Run `python .ags/cli.py media check shader` on all `.gdshader`, `.shader`, `.hlsl`, `.usf`, `.ush`, `.wgsl`, and `.glsl` files and resolve every `NaN` `pow()`, missing `source_color`, or hot-loop texture fetch before `ags-verify`.
