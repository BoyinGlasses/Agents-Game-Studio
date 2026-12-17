# Web Game Stack (TypeScript 5.7 + Vite 6 + Phaser 3.87/4 + PixiJS v8 + Three.js r172 WebGPU) — Current Best Practices

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

## Simulation, Memory & Audio Discipline
- **Clamped Fixed Timestep**: Clamp `requestAnimationFrame` deltas to `<= 0.05s` and step gameplay in a fixed accumulator (`1/60s`) so tab switches never cause physics tunneling.
- **Zero Per-Frame Allocations**: Reuse scratch vectors/matrices, pool projectiles/particles/sprites, and avoid array `.map`/`.filter`/object-spread inside hot `update()` loops to prevent V8 GC frame spikes.
- **Audio Autoplay Compliance**: Construct `AudioContext` lazily or call `ctx.resume()` inside the first `pointerdown`/`keydown` user gesture; use `AudioWorkletNode` for custom DSP (never `ScriptProcessorNode`).
- **Gamepad & Keyboard Parity**: Poll `navigator.getGamepads()` per frame with explicit radial deadzones (`0.15`), prevent page scrolling on `Arrow*`/`Space` keys (`e.preventDefault()`), and support full keyboard navigation in menus.

## Asset & Bundle Budgets
- **Initial Payload (`< 5–10 MB` for instant-play web)**: Compress textures to `.webp` or `.ktx2` (Basis Universal), audio to `.ogg`/`.opus` with `.mp3`/`.m4a` Safari fallback, and lazy-load level bundles after the playable first screen loads.
- **Strict Type Safety**: Enforce `"strict": true` in `tsconfig.json` and run `npx tsc --noEmit` inside `commands.build` / `ags verify`.
- **Responsive DPR & Visibility**: Cap `devicePixelRatio <= 2`, listen for `document.visibilitychange` to auto-pause audio/timers on background tabs, and handle `webglcontextlost` cleanly.
