# UGC Platforms — Roblox (Luau `--!strict` + Rojo 7) & UEFN (Fortnite Verse) — Version Reference

| Field | Value |
|-------|-------|
| **Engine Pack** | UGC Platforms — Roblox (Luau `--!strict` + Rojo 7) & UEFN (Fortnite Verse) |
| **Support Tier** | Tier-2 |
| **Engine Version (roblox)** | UNPINNED |
| **Engine Version (uefn)** | UNPINNED |
| **Installed at pin time** | NOT DETERMINED — `ags-settings` probes installed toolchain. |
| **Last verified** | 2026-12-05 |
| **Risk Level** | HIGH (verify post-cutoff APIs below before emitting code) |

## Summary
`UNPINNED` means this Tier-2 pack targets continuously-updated live UGC platforms (Roblox Engine / Luau + Rojo 7 toolchain; UEFN / Fortnite Verse) with no frozen major version series. Record a verified date or toolchain pin in the row matching `engine.name` (`roblox` or `uefn`).

## Tier-2 Pack Scope & Verification
- **Static checks**: `ags verify` scans Luau (`--!strict`, `task.wait`/`task.spawn`, server-side `OnServerEvent` argument validation) and Verse (`var` + `set` mutation rules, `<decides>` failure contexts, `Sleep(0.0)` yield hygiene inside `<suspends>` loops).
- **Headless / Bridge**: Both UGC platforms run headless-verification-first (`ags bridge` does not attach to Studio/UEFN); wire `selene` / `luau-lsp` / `rojo build` into `commands.lint` & `commands.build`.

Cross-reference `breaking-changes.md`, `current-best-practices.md`, `deprecated-apis.md`, and `modules/core.md` before writing engine code.
