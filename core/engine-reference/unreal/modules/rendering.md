# Unreal Engine 5.7 — Rendering, Lumen, MegaLights & PSO Precaching

**Last verified:** 2026-12-05

## Lumen, Nanite, MegaLights & Substrate Selection
- **Nanite + Virtual Shadow Maps (VSM)**: Enable Nanite on opaque/masked static & modular meshes (`>= 500` tris); watch VSM page-invalidation costs from WPO (World Position Offset) wind/foliage (`MaxWPOExtent`).
- **Lumen & MegaLights**: Budget hardware/software Lumen for `60fps` console/PC targets; evaluate **MegaLights** when scenes require dozens of shadowed area/spot lights; fall back to Forward/Baked lighting on VR (`90Hz`) and mobile.
- **Materials**: Standard UE materials remain default; opt into **Substrate** (`r.Substrate=1`) only after profiling shader permutations and GBuffer bandwidth.
- **PSO Precaching (Mandatory)**: Enable UE 5.3–5.7 automated **PSO Precaching** (`r.PSOPrecaching=1`) + bundled `.upipelinecache` warmup so shipping DX12/Vulkan builds never suffer shader-compilation hitches.

**Sources:** https://dev.epicgames.com/documentation/en-us/unreal-engine/rendering-and-graphics-in-unreal-engine
