# LÖVE 11.5+ (LuaJIT) & Defold 1.9+ (LuaJIT / Lua 5.1) — Current Best Practices

**Last verified:** 2026-12-05

- Keep zero accidental globals (`local` everywhere), clamp `dt`, batch draw calls via `SpriteBatch`/atlases, and run `luac -p` in CI.
