# LÖVE 11.5+ (LuaJIT) & Defold 1.9+ (LuaJIT / Lua 5.1) — Version Reference

| Field | Value |
|-------|-------|
| **Engine Pack** | LÖVE 11.5+ (LuaJIT) & Defold 1.9+ (LuaJIT / Lua 5.1) |
| **Support Tier** | Tier-2 |
| **Engine Version (love2d)** | 11.5 |
| **Engine Version (defold)** | 1.9 |
| **Installed at pin time** | NOT DETERMINED — `ags-settings` probes installed toolchain. |
| **Last verified** | 2026-12-05 |
| **Risk Level** | HIGH (verify post-cutoff APIs below before emitting code) |

## Summary
Each target row records the reference series (`love2d` 11.5+, `defold` 1.9+). Update only the row matching `engine.name` in `project.yaml`. Both runtimes target LuaJIT (Lua 5.1 semantics on desktop/mobile; Lua 5.1 on HTML5/consoles in Defold).

## Tier-2 Pack Scope & Verification
- **Static checks**: `ags verify` runs `luac -p` syntax validation (when available) and scans hot loops (`love.update`, `love.draw`, Defold `update`) for 0–255 color mistakes, per-frame `hash(...)` / table allocations, and accidental globals.
- **Headless / Bridge**: Both engines run headless-first (`ags bridge` has no injected editor plugin); run automated Busted / Defold test scripts via `commands.test`.

Cross-reference `breaking-changes.md`, `current-best-practices.md`, `deprecated-apis.md`, and `modules/core.md` before writing engine code.
