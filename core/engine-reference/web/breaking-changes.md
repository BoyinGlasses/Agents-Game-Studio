# Web Game Stack (TypeScript 5.7 + Vite 6 + Phaser 3.87/4 + PixiJS v8 + Three.js r172 WebGPU) — Breaking Changes

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

## PixiJS v8 (Breaking from v7)
- **Async Initialization Mandatory**: `new Application({ width, height })` constructor options were removed; call `const app = new Application(); await app.init({ resizeTo: window, preference: "webgpu" });`.
- **Canvas Property Rename**: `app.view` is removed — mount `app.canvas` into the DOM.
- **Leaf Containers & Graphics**: `Sprite` and `Graphics` are leaf nodes (cannot host children — attach children to a `Container`), and `Graphics` uses method-chaining (`g.rect(0, 0, 32, 32).fill(0xffaa00)` instead of `beginFill`/`endFill`).

## Three.js r165–r172 (WebGPU & Color Management)
- **WebGPU & TSL**: `THREE.WebGPURenderer` (async `await renderer.init()`) and Three.js Shading Language (`TSL`) node materials replace legacy raw WebGL custom `onBeforeCompile` shader hooks for WebGPU portability.
- **Color Management Default**: `ColorManagement.enabled = true` and `renderer.outputColorSpace = THREE.SRGBColorSpace` are active by default; legacy `outputEncoding` / `sRGBEncoding` are removed.
- **Geometry Removal**: `THREE.Geometry` is removed; use `THREE.BufferGeometry` and indexed `Float32Array` attributes exclusively.

## Phaser 3.87+ / 4 & Vite 6
- **Phaser 4 Beta / 3.87+**: Prefer explicit WebGL/Canvas texture filtering (`pixelArt: true` for nearest pixel-art lock) and scene-lifecycle cleanup (`scene.events.off(...)` in `shutdown`) to prevent listener leaks across restarts.
- **Vite 6 ESM / Assets**: Serve runtime-fetched assets from `public/` (stable URLs) and keep asset filenames strictly lowercase-kebab; avoid inlining megabyte textures via `import` data URIs.
