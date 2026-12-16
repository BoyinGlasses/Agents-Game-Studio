# Web Game Stack (TypeScript 5.7 + Vite 6 + Phaser 3.87/4 + PixiJS v8 + Three.js r172 WebGPU) — Core Module Reference

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

## Core Loop, Frame-Delta Clamping & Asset Hygiene
- **Strict TypeScript & Bundling**: Keep `tsconfig.json` `"strict": true` (`noUncheckedIndexedAccess: true`), type-check in CI with `tsc --noEmit`, and keep all asset filenames lowercase-kebab (`spr_hero_idle_01.png`) so case-sensitive Linux/CDN hosts never return 404 after working locally on Windows/macOS.
- **Clamped Fixed-Timestep Simulation**: Never feed raw `requestAnimationFrame` elapsed time directly into physics/movement — tab switching or mobile backgrounding yields multi-second `dt` spikes that tunnel entities through walls. Clamp `dt <= 0.05` and step deterministic logic in a fixed accumulator (`1 / 60`).
```ts
const FIXED_DT = 1 / 60;
let lastMs = performance.now();
let accumulator = 0;

function tick(nowMs: number): void {
  const frameDt = Math.min(Math.max((nowMs - lastMs) / 1000, 0), 0.05);
  lastMs = nowMs;
  accumulator += frameDt;
  while (accumulator >= FIXED_DT) {
    stepSimulation(FIXED_DT);
    accumulator -= FIXED_DT;
  }
  renderFrame(accumulator / FIXED_DT);
  requestAnimationFrame(tick);
}
```

## WebAudio Unlock, Canvas DPR & Pooling
- **Autoplay Policy & Audio Unlock**: Browsers suspend `AudioContext` until a trusted user gesture (`pointerdown` / `keydown`). Resume `audioCtx.resume()` inside a one-shot gesture listener and gate SFX triggers until `audioCtx.state === "running"`. Replace deprecated `ScriptProcessorNode` with `AudioWorkletNode`.
- **HiDPI Cap & Context Loss**: Cap `devicePixelRatio` to `Math.min(window.devicePixelRatio || 1, 2)` on mobile GPUs to avoid 9x fill-rate blowups on 3x Retina screens, and listen to `webglcontextlost` / `webglcontextrestored` (or WebGPU `device.lost`) for graceful recovery.
- **Zero Hot-Loop GC**: Pre-allocate vector/matrix scratch objects (`THREE.Vector3`, particle pools) outside `tick()` so V8 minor GC pauses stay under `0.5ms`.

## CDP Port-Status Diagnostic Probe (`ags bridge`)
- `ags bridge status` performs a **port-status diagnostic probe only** against Chromium DevTools Protocol (`http://127.0.0.1:9222/json/version`) when Chromium/Chrome is launched with `--remote-debugging-port=9222`.
- **Scope Boundary**: `ags bridge` for `web` verifies CDP endpoint reachability and browser metadata — it does **not** execute live runtime `metrics`, `scene_tree`, or `screenshot` capture. Use Playwright, Puppeteer, or browser DevTools directly to capture viewport PNGs (`production/qa/evidence/`) and profile GPU/JS frame timelines.

## Common Mistakes & Gotchas
- Assuming `ags bridge probe` captures web viewport screenshots or FPS telemetry (CDP bridge is status-probe only; capture PNGs via Playwright/DevTools).
- Importing large un-compressed PNG/WAV assets directly into Vite inline base64 bundles (`assetsInlineLimit`) instead of streaming `.webp`/`.ktx2`/`.ogg` with explicit preload screens.
- Using `new PIXI.Application({ ... })` constructor options or `app.view` from PixiJS v7 tutorials instead of `await app.init(...)` and `app.canvas`.
- Shipping WebGPU-only shaders without verifying a WebGL2/Canvas fallback or graceful capability notice on unsupported browsers.

**Sources:** https://vite.dev/guide/ | https://pixijs.com/8.x/guides | https://threejs.org/docs/
