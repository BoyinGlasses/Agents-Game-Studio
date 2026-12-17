# Custom C/C++20 Stack (CMake 3.28+ + SDL 3.2+ + Raylib 5.5 + EnTT + Jolt Physics) — Version Reference

| Field | Value |
|-------|-------|
| **Engine Pack** | Custom C/C++20 Stack (CMake 3.28+ + SDL 3.2+ + Raylib 5.5 + EnTT + Jolt Physics) |
| **Support Tier** | Tier-2 |
| **Engine Version (custom)** | UNPINNED |
| **Installed at pin time** | NOT DETERMINED — `ags-settings` probes installed toolchain. |
| **Last verified** | 2026-12-05 |
| **Risk Level** | HIGH (verify post-cutoff APIs below before emitting code) |

## Summary
`UNPINNED` means this Tier-2 pack documents component libraries (`SDL 3.2+`, `Raylib 5.5`, `EnTT`, `Jolt Physics`, `CMake 3.28+`) rather than one monolithic editor release. Set the `Engine Version (custom)` row if your studio maintains an internal versioned engine series.

## Tier-2 Pack Scope & Verification
- **Static & build checks**: `ags verify` scans for SDL2->SDL3 API traps (`SDL_QUIT`, `SDL_Init(...) < 0`, `SDL_WINDOW_SHOWN`) and executes configured `commands.build` / `commands.test` (`cmake --build` / `ctest`).
- **Headless / Bridge**: Custom engines are headless-verification-first (`ags bridge` does not inject a generic editor plugin); export frame telemetry and viewport PNGs from your own `--headless-smoke` CLI harness.

Cross-reference `breaking-changes.md`, `current-best-practices.md`, `deprecated-apis.md`, and `modules/core.md` before writing engine code.
