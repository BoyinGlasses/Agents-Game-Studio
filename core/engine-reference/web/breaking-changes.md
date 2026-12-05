# Web Game Stack (TypeScript 5.7 + Vite 6 + Phaser 3.87/4 + PixiJS v8 + Three.js r172 WebGPU) — Breaking Changes

**Last verified:** 2026-12-05

- **PixiJS v8 Async Init**: `new Application({ ... })` options were removed; call `const app = new Application(); await app.init({ resizeTo: window });` and append `app.canvas` (renamed from `app.view`).
- **Three.js WebGPU & Color Management**: `THREE.WebGPURenderer` + TSL node materials matured in r165–r172; `SRGBColorSpace` is active by default.
