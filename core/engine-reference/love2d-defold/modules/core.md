# LÖVE 11.5+ (LuaJIT) & Defold 1.9+ (LuaJIT / Lua 5.1) — Core Module Reference

**Last verified:** 2026-12-05

## Love2D `conf.lua` & Defold `game.project` Essentials
- Disable unused physics/joystick modules in `conf.lua` for fast boot; in Defold, omit `function update(self, dt)` on event-only scripts to save engine dispatch cost.
