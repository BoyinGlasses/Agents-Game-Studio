# Web Game Stack (TypeScript 5.7 + Vite 6 + Phaser 3.87/4 + PixiJS v8 + Three.js r172 WebGPU) — Deprecated APIs

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

| Legacy / Deprecated Web API | Modern Replacement |
|---|---|
| `new PIXI.Application({ width })` / `app.view` | `const app = new Application(); await app.init({ width })` / `app.canvas` |
| `graphics.beginFill(c).drawRect(...).endFill()` (PixiJS v7) | `graphics.rect(...).fill(c)` (PixiJS v8) |
| `sprite.addChild(child)` (PixiJS v7) | Parent both under a `new Container()` (PixiJS v8 leaf nodes) |
| `THREE.Geometry` / `sRGBEncoding` / `outputEncoding` | `THREE.BufferGeometry` / `colorSpace = THREE.SRGBColorSpace` |
| `THREE.WebGLRenderer` `onBeforeCompile` string patches | `THREE.WebGPURenderer` + TSL node materials (when targeting WebGPU) |
| Unclamped `requestAnimationFrame` `dt` | `const dt = Math.min((now - last) / 1000, 0.05)` + fixed accumulator |
| `ScriptProcessorNode` (WebAudio) | `AudioWorkletNode` |
| `KeyboardEvent.keyCode` / `.which` | `KeyboardEvent.code` (physical key for movement) / `.key` (text/UI) |
| `window.onresize` without DPR clamp | `ResizeObserver` + `Math.min(window.devicePixelRatio || 1, 2)` |
