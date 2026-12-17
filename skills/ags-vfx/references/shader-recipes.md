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
5. **Precision & Branchlessness**: Prefer `step()`, `mix()`/`lerp()`, and `smoothstep()` over fragment `if` branches; use `half`/`mediump` on mobile/web targets where float32 precision is unnecessary. Guard `normalize()` denominators with `max(length(v), 1e-4)` and perspective divides with sign-preserving clamps (`w >= 0.0 ? max(w, 1e-4) : min(w, -1e-4)`).
6. **PSO / Shader Warmup**: Register every combat/VFX/post-process material in a preload/warmup scene or PSO cache so first-encounter impacts never cause frame-time stutters.

## 2. 4-Engine Shader API Mapping Table

| Concept | Godot 4 (`.gdshader`) | Unity URP (`.hlsl` / `.shader`) | Unreal Material / HLSL (`.usf` / `.ush`) | Bevy / Web (`.wgsl`) |
|---|---|---|---|---|
| **Color-Space Tag** | `uniform vec4 col : source_color;` | `[MainColor]` / `[HDR] _Col ("Col", Color)` (`UnityPerMaterial` CBUFFER) | `FLinearColor` Vector Parameter (`MaterialExpressionVectorParameter`) | Linear `vec4<f32>` in `@group(2) @binding(0) var<uniform>` (sRGB->Linear on CPU) |
| **`NaN`-Safe `pow()`** | `pow(clamp(x, 0.0, 1.0), max(0.001, p))` | `pow(saturate(x), max(0.001, _P))` | `pow(saturate(x), max(0.001, P))` | `pow(clamp(x, 0.0, 1.0), max(0.001, p))` |
| **Depth Sampling & Linear Eye Z** | `uniform sampler2D depth_tex : hint_depth_texture, filter_linear_mipmap;` + `ndc_z = raw_d * 2.0 - 1.0` on Compatibility (`raw_d` on Forward+/Mobile Reverse-Z) + sign-safe `INV_PROJECTION_MATRIX` divide | `#include ".../DeclareDepthTexture.hlsl"`; `LinearEyeDepth(SampleSceneDepth(screenUV), _ZBufferParams)` | `SceneDepth` node / `CalcSceneDepth(ScreenUV)` / `SceneTextureLookup(UV, 1, false).r` (cm; `PixelDepth` for frag Z) | `@binding(d) var depth_tex: texture_depth_2d;` + `textureLoad` -> `view.world_from_clip` (Reverse-Z NDC `[0, 1]`) or `z_near / max(d, 1e-6)` |
| **Screen Color Texture** | `uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;` (`texture(screen_tex, uv)`) | `#include ".../DeclareOpaqueTexture.hlsl"`; `SampleSceneColor(screenUV)` | `PostProcessInput0` / `SceneTextureLookup(ViewportUVToBufferUV(UV), 14, false)` | Screen bind group: `var screen_tex: texture_2d<f32>;` + `var screen_samp: sampler;` (`textureSample`) |
| **Vertex Offset** | `void vertex() { VERTEX += offset; }` (`MODEL_MATRIX` for world pos) | `VertexPositionInputs`: offset `positionOS` or `positionWS` before `TransformWorldToHClip(posWS)` | `WorldPositionOffset` pin (Z-up, cm; `GetWorldPosition(Parameters)`) | `@vertex` fn offsetting `local_pos` or `world_pos = (model * vec4(pos, 1.0)).xyz` before `view_proj` |
| **Pixel-Art Nearest Sampler** | `uniform sampler2D tex : source_color, filter_nearest, repeat_disable;` | `TEXTURE2D(_MainTex); SAMPLER(sampler_point_clamp);` (`SAMPLE_TEXTURE2D`) | Texture Asset `Filter = TF_Nearest`, `AddressX/Y = TA_Clamp` (`Texture2DSample`) | `FilterMode::Nearest` + `AddressMode::ClampToEdge` sampler (or integer `textureLoad`) |
| **Per-Instance Data** | `instance uniform float flash_amount;` | `UNITY_INSTANCING_BUFFER` / `MaterialPropertyBlock` (`SRP Batcher`-safe CBUFFER) | `PerInstanceCustomData` / `CustomPrimitiveData[idx]` | Storage/uniform array indexed by `@builtin(instance_index)` |

## 3. Modular Recipe Pack Index (14 Production Shaders)

Load **only** the pack matching the target visual task to keep context lean:

### Pack A — 2D, Sprites, Outlines & Combat VFX ([shader-recipes-2d.md](shader-recipes-2d.md))
| # | Recipe | Primary Use Case |
|---|---|---|
| 1 | Hit-Flash & Rim Damage Tint | 1–2 frame damage confirmation without losing silhouette |
| 3 | Distance-Compensated Outline (2D & 3D) | Unrolled 4-tap pixel-art outline + 3D inverted-hull / Sobel ink |
| 8 | 2D Normal-Map Dynamic Lighting & Palette-Swap LUT | Zero-VRAM faction recolors + OpenGL/DX normal-map parity |
| 9 | Motion-Synced Slash Arc Ribbon | 1–3 frame animated melee smear with selective HDR core |
| 13 | *Dead Cells* Multi-Pass 2D Sprite Material | Indexed Palette LUT + `_n.png` Normal (single Y-convention) + `_g.png` Glow + Contact Shadow |

### Pack B — 3D Lighting, Surfaces, Water & Foliage ([shader-recipes-3d-lighting.md](shader-recipes-3d-lighting.md))
| # | Recipe | Primary Use Case |
|---|---|---|
| 2 | `NaN`-Safe Fresnel Edge Rim Highlight | Hero/interactable silhouette separation without HDR `NaN` bloom boxes |
| 4 | AoE Combat Telegraph Decal (Colorblind-Safe) | Branchless polar SDF + diagonal hatch fill |
| 5 | Noise + Emissive Edge Dissolve | Spawn/death burn rim vanishing cleanly at `dissolve_t == 0.0` |
| 6 | Stylized Water & Depth Intersection Foam | Beer-Lambert shoreline fade + cross-renderer depth delta |
| 7 | World-Space Phase Wind Foliage | Coherent rolling gusts anchored by vertex-red root mask |
| 12 | Stylized Colored-Shadow Ramp + AO-as-Shadow-Nudge | *BotW / Guilty Gear Xrd* hue-shifted shadows (bans grey post-AO) |

### Pack C — Post-Processing, Color Grading & Depth Fog ([shader-recipes-postfx.md](shader-recipes-postfx.md))
| # | Recipe | Primary Use Case |
|---|---|---|
| 10 | Radial Distortion Shockwave | Aspect-corrected bounded shockwave ring (`max_radius <= 0.35`) |
| 11 | Color-Grading LUT & Pixel-Perfect Sub-Pixel Snap | Half-texel strip-LUT grading + overscan `+2px` sub-pixel blit |
| 14 | *Firewatch / Ori* Atmospheric Depth Fog | 3-band aerial perspective + height falloff + sun Mie shaft (Reverse-Z & Compatibility safe) |

## 4. Validation

Run `python .ags/cli.py media check shader [target]` on a single shader file (`.gdshader`, `.shader`, `.hlsl`, `.usf`, `.ush`, `.wgsl`, `.glsl`) or omit `[target]` (or pass a directory) for a project-wide shader sweep; resolve every `NaN` `pow()`, missing `source_color`, or hot-loop texture fetch, then run `python .ags/cli.py media check all` to write `.ags/state/media-receipt.json` before `ags-verify`.
