# Web Game Stack (TypeScript 5.7 + Vite 6 + Phaser 3.87/4 + PixiJS v8 + Three.js r172 WebGPU) — Core Module Reference

**Last verified:** 2026-12-05

## Core Loop, Bundling & CDP Bridge
- Keep `tsconfig.json` `"strict": true` and asset paths lowercase-kebab so case-sensitive CDN hosts never 404.
- `ags bridge` connects to Chromium DevTools Protocol on `127.0.0.1:9222` when launched with `--remote-debugging-port=9222`.
