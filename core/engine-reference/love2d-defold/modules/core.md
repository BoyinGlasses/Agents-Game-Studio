# LÖVE 11.5+ (LuaJIT) & Defold 1.9+ (LuaJIT / Lua 5.1) — Core Module Reference

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

## LÖVE 11.5+ `conf.lua` & Fixed-Step Core Pattern
```lua
-- conf.lua: disable unused modules for faster boot & smaller memory footprint
function love.conf(t)
    t.identity = "my_game"
    t.window.title = "My Game"
    t.window.width = 1280
    t.window.height = 720
    t.window.vsync = 1
    t.modules.physics = false   -- enable only if using Box2D love.physics
    t.modules.video = false
    t.modules.touch = false
end
```
```lua
-- main.lua: zero-allocation fixed timestep & pixel-art nearest filter
local FIXED_DT = 1 / 60
local acc = 0

function love.load()
    love.graphics.setDefaultFilter("nearest", "nearest")
end

function love.update(dt)
    acc = acc + math.min(dt, 0.05)
    while acc >= FIXED_DT do
        step_world(FIXED_DT)
        acc = acc - FIXED_DT
    end
end
```

## Defold 1.9+ Message-Driven & Pre-Hashed Pattern
```lua
-- Pre-compute all hashes once at module load (zero per-frame hashing)
local HASH_COLLISION = hash("collision_response")
local HASH_ENEMY     = hash("enemy")
local MSG_DAMAGE     = hash("apply_damage")

function init(self)
    self.hp = 100
end

-- Omit update(self, dt) entirely when actor only responds to messages/input!
function on_message(self, message_id, message, sender)
    if message_id == HASH_COLLISION and message.other_group == HASH_ENEMY then
        msg.post(sender, MSG_DAMAGE, { amount = 10 })
    end
end
```

## Budgets & Runtime Pitfalls
| Concern | LÖVE 11.5+ | Defold 1.9+ |
|---|---|---|
| Audio Memory | `"static"` for `< 2s` SFX; `"stream"` for `> 10s` BGM | Configure Sound component gain + group caps in `game.project` |
| Lua 5.1 Compatibility | LuaJIT 2.1 (0-based FFI only if desktop; avoid non-portable C FFI on web) | HTML5/console targets run vanilla Lua 5.1 — avoid LuaJIT-only `bit`/`ffi` in cross-platform gameplay |
| Draw Calls | Batch sprites via `SpriteBatch` (`<= 50–100` draw calls) | Keep sprites in shared `.atlas` + same Z/material to prevent batch splits |

## Common Mistakes & Gotchas
- Passing `0..255` RGB values to `love.graphics.setColor()` (everything renders solid white in LÖVE 11+).
- Calling `love.graphics.newFont()` or `love.graphics.newImage()` inside `love.draw()` (allocates GPU textures every frame and OOMs within seconds).
- Calling `msg.post` with raw string URLs or `hash(...)` inside Defold `update()` instead of cached `msg.url()` / `local HASH_*` constants.
- Mutating shared Lua module tables directly across multiple Defold script instances (put per-instance state strictly on `self`, never module-level mutable fields).

**Sources:** https://love2d.org/wiki/Main_Page | https://defold.com/manuals/
