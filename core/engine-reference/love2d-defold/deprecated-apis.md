# LÖVE 11.5+ (LuaJIT) & Defold 1.9+ (LuaJIT / Lua 5.1) — Deprecated APIs

**Last verified:** 2026-12-05

| Anti-Pattern / Legacy | Modern Love2D / Defold Idiom |
|---|---|
| `love.graphics.setColor(255, 0, 0)` | `love.graphics.setColor(1.0, 0.0, 0.0, 1.0)` |
| `hash("hit")` inside `update(self, dt)` | Pre-compute `local MSG_HIT = hash("hit")` at module load |
| Per-frame `{x, y}` table creation in `update`/`draw` | Reuse flat numeric arrays or pre-allocated state tables |
