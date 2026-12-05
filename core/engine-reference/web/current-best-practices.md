# Web Game Stack (TypeScript 5.7 + Vite 6 + Phaser 3.87/4 + PixiJS v8 + Three.js r172 WebGPU) — Current Best Practices

**Last verified:** 2026-12-05

- Clamp RAF `dt <= 0.05s`, pool math vectors, unlock `AudioContext` on first pointer event, and validate types via `tsc --noEmit`.
