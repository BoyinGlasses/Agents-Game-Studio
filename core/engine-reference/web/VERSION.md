# Web Game Stack (TypeScript 5.7 + Vite 6 + Phaser 3.87/4 + PixiJS v8 + Three.js r172 WebGPU) — Version Reference

| Field | Value |
|-------|-------|
| **Engine Pack** | Web Game Stack (TypeScript 5.7 + Vite 6 + Phaser 3.87/4 + PixiJS v8 + Three.js r172 WebGPU) |
| **Support Tier** | Tier-2 |
| **Engine Version (web)** | UNPINNED |
| **Installed at pin time** | NOT DETERMINED — `ags-settings` probes installed toolchain. |
| **Last verified** | 2026-12-05 |
| **Risk Level** | HIGH (verify post-cutoff APIs below before emitting code) |

## Summary
`UNPINNED` means this Tier-2 pack covers multiple TypeScript/WebGL2/WebGPU game frameworks (Phaser, PixiJS v8, Three.js, custom Canvas/WebGPU). Record the verified release series of the active framework in the `Engine Version (web)` row above once locked in `package.json`.

## Tier-2 Pack Scope & Verification
- **Static checks**: `ags verify` runs TypeScript (`tsc --noEmit`) when configured and scans web anti-patterns (unclamped `requestAnimationFrame` delta, `ScriptProcessorNode`, PixiJS v7 `app.view`).
- **Bridge scope**: `ags bridge status` probes Chromium DevTools Protocol (`/json/version` on `127.0.0.1:9222`) for port reachability only; capture runtime viewport screenshots via Playwright or browser DevTools.

Cross-reference `breaking-changes.md`, `current-best-practices.md`, `deprecated-apis.md`, and `modules/core.md` before writing engine code.
