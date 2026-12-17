# Unreal Engine 5.7 — Rendering, Lumen, MegaLights & PSO Precaching

**Last verified:** 2026-12-05 | **Engine:** Unreal Engine 5.7

## Nanite, VSM, Lumen, MegaLights & Substrate Architecture
- **Nanite + Virtual Shadow Maps (VSM)**: Enable Nanite on opaque/masked static, modular, and supported skeletal/foliage meshes (`>= 500` tris). Watch VSM cache invalidation from animated **World Position Offset (`WPO`)** — ALWAYS set `WorldPositionOffsetDisableDistance` (e.g., `2500–4000 cm`) and tight `MaxWPOExtent` on foliage materials so wind does not invalidate VSM shadow pages across the whole map every frame!
- **Lumen GI & Reflections (UE 5.6–5.7 60fps Budgets)**: Prefer Software Lumen (Signed Distance Fields) for broad PC/console compatibility or Hardware Ray Tracing (`HWRT`) on higher tiers; fall back to Forward Shading + Baked Lightmaps (`GPU Lightmass`) on VR (`90Hz`) and mobile.
- **MegaLights (UE 5.5–5.7)**: Evaluate **MegaLights** (`r.MegaLights.Enable=1`) when scenes require dozens of dynamic shadowed area/spot lights with textured light functions; budget denoiser cost on target hardware before enabling globally.
- **Standard Materials vs Substrate**: Standard UE materials (`BaseColor`/`Metallic`/`Roughness`) remain default and fully supported; opt into **Substrate** (`r.Substrate=1`, production-ready opt-in in UE 5.7) ONLY when multi-lobe layered shading (clear-coat + cloth + subsurface) justifies GBuffer memory and shader permutation overhead.
- **Fast Geometry Streaming (UE 5.6+)**: Pair World Partition HLODs with Fast Geometry Streaming for hitch-free open-world traversal.

## PSO Precaching & Shader Warmup (Mandatory for Shipping)
```ini
; Config/DefaultEngine.ini — eliminate DX12 / Vulkan first-hit combat shader hitches
[/Script/Engine.RendererSettings]
r.PSOPrecaching=1
r.PSOPrecache.ProxyCreationWhenPSOReady=1
r.ShaderPipelineCache.Enabled=1
r.ShaderPipelineCache.StartupMode=3
```
- Combine UE 5.3–5.7 automated **PSO Precaching** (`r.PSOPrecaching=1`) with a bundled `.upipelinecache` collected during automated smoke/flythrough runs, and guard Niagara/combat materials with `r.PSOPrecache.Validation` in dev builds.
- Use **Custom Primitive Data (`CustomPrimitiveData[idx]`)** for per-enemy hit-flash/dissolve floats instead of spawning `UMaterialInstanceDynamic` per actor (preserves auto-instancing and avoids draw-call explosion).

## Color Pipeline, Auto-Exposure & Post-Process Guardrails
- **Texture Color Spaces**: Keep `sRGB = true` on Albedo/Emissive/LUT textures; strictly set `sRGB = false` (`TC_Masks` or `TC_Normalmap`) on ORM (Occlusion/Roughness/Metallic), masks, and tangent normal maps (`bFlipGreenChannel = true` only when importing OpenGL `+Y` normal sheets — never flip twice in shader!).
- **Bounded Auto-Exposure (`<= 2.0 EV` Span)**: Clamp `PostProcessVolume` `Min EV100` / `Max EV100` (or lock `Manual` exposure per biome) so dark interiors never wash out into noisy grey fog and tunnel exits never flashbang.
- **ACES Filmic & Selective Bloom**: Keep bloom threshold `>= 1.0` so only deliberate emissive/HDR accents bloom; avoid driving `EmissiveColor` past `20+` unless intended as a light-bloom flare.
- **Dynamic Resolution UV Parity**: Always wrap screen UV reads inside custom `.usf` post-process materials with `ViewportUVToBufferUV()` so TSR / dynamic resolution scaling never misaligns distortion or outline passes.

## Platform Rendering & Profiling Budgets
| Target | Upscaling / AA | Lighting & Shadow Stack | Profiling Commands |
|---|---|---|---|
| PC / Current-Gen Console (`60fps`) | TSR (`r.ScreenPercentage=66..75`) or DLSS/FSR | Nanite + VSM + Software/HW Lumen | `stat unit`, `stat gpu`, `profilegpu`, Unreal Insights |
| Steam Deck / Handheld (`40–60fps`) | TSR (`55–67%`) or FSR | Nanite (or LODs) + CSM/VSM Low + Screen-Space GI | `r.VSM.Visualize`, `stat RHI` |
| VR (`90Hz`) / Mobile | MSAA 4x + Forward Shading | Baked Lightmaps + 1 Stationary CSM Key | `stat scenerendering` (`<= 300–500` draw calls) |

## Common Mistakes & Gotchas
- Leaving WPO wind active at infinite distance on Nanite foliage (forces full VSM page invalidation every frame, costing `4–10 ms` GPU time).
- Shipping DX12/Vulkan PC builds with `r.PSOPrecaching=0` and no `.upipelinecache` (causes severe 100–400ms traversal and combat stutters on player machines).
- Using translucent materials with heavy overdraw (`> 4x` screen-space stack) or leaving `MaterialExpressionSceneTexture` post-process shaders without `ViewportUVToBufferUV()` when TSR dynamic resolution is active (shifts screen effects off-center!).
- Setting `r.Substrate=1` mid-production without profiling memory/permutation impact across all existing Master Materials.

**Sources:** https://dev.epicgames.com/documentation/en-us/unreal-engine/rendering-and-graphics-in-unreal-engine
