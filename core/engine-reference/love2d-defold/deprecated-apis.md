# LÖVE 11.5+ (LuaJIT) & Defold 1.9+ (LuaJIT / Lua 5.1) — Deprecated APIs

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

| Anti-Pattern / Legacy API | Modern LÖVE 11.5+ / Defold 1.9+ Idiom |
|---|---|
| `love.graphics.setColor(255, 0, 0)` | `love.graphics.setColor(1.0, 0.0, 0.0, 1.0)` (`0..1` normalized) |
| `love.audio.newSource("sfx.wav")` (1 arg) | `love.audio.newSource("sfx.wav", "static")` (or `"stream"` for music) |
| `love.graphics.newPixelEffect(...)` | `love.graphics.newShader(...)` |
| `hash("hit")` inside Defold `update(self, dt)` | Pre-compute `local MSG_HIT = hash("hit")` at module load |
| Per-frame `{ x, y }` or `vmath.vector3()` in hot loops | Reuse pre-allocated tables / flat numeric arrays / scratch vectors |
| Defold legacy `attribute`/`varying`/`gl_FragColor` shaders | `#version 140` `in`/`out` + uniform blocks for SPIR-V cross-compilation |
| Empty `function update(self, dt) end` in Defold | Delete `update` completely on message-only scripts |
| Implicit global variables (`speed = 10`) | Explicit `local speed = 10` (enforce with `luacheck` / strict `_G` metatable) |
