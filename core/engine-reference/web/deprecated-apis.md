# Web Game Stack (TypeScript 5.7 + Vite 6 + Phaser 3.87/4 + PixiJS v8 + Three.js r172 WebGPU) — Deprecated APIs

**Last verified:** 2026-12-05

| Legacy API | Modern Web Replacement |
|---|---|
| `new PIXI.Application({ width })` / `app.view` | `await app.init({ width })` / `app.canvas` |
| `THREE.Geometry` / `sRGBEncoding` | `BufferGeometry` / `colorSpace = THREE.SRGBColorSpace` |
| Unclamped `requestAnimationFrame` `dt` | `const dt = Math.min((now - last) / 1000, 0.05)` |
| `ScriptProcessorNode` | `AudioWorkletNode` |
