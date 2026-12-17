# LÖVE 11.5+ (LuaJIT) & Defold 1.9+ (LuaJIT / Lua 5.1) — Current Best Practices

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

## LuaJIT Performance & Zero-Allocation Hot Loops
- **Zero Accidental Globals**: Declare every function, helper, and module variable `local` — globals incur hash-table lookups, break LuaJIT trace compilation, and cause cross-script state corruption in Defold.
- **Pre-Allocate Scratch Tables & Hashes**: Never construct `{ x = ..., y = ... }` tables, closures, or Defold `hash("hit")` / `vmath.vector3()` objects inside `love.update(dt)`, `love.draw()`, or Defold `update(self, dt)`. Hoist `local MSG_HIT = hash("hit")` to module top and mutate reusable tables or flat numeric arrays.
- **Clamp `dt` & Fixed Step**: Clamp incoming `dt = math.min(dt, 0.05)` and step deterministic movement/physics inside a fixed accumulator (`1 / 60`).

## Rendering & Architecture Hygiene
- **Batching**: Use `love.graphics.newSpriteBatch` + texture atlases in LÖVE (`love.graphics.setDefaultFilter("nearest", "nearest")` for pixel art), and pack sprites into `.atlas` files per screen/biome in Defold so draw calls stay minimal.
- **Omit Empty `update()` in Defold**: Every script defining `function update(self, dt)` gets invoked by the C++ engine every frame; omit `update` entirely on message/event-driven scripts (pickups, triggers, UI buttons).
- **Syntax & Static Checks**: Run `luac -p` (or `luacheck`) in `commands.lint` / CI so typos in branch-rare code paths never crash at runtime.
