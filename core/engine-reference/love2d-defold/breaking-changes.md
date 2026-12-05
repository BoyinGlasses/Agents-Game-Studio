# LÖVE 11.5+ (LuaJIT) & Defold 1.9+ (LuaJIT / Lua 5.1) — Breaking Changes

**Last verified:** 2026-12-05

- **Love2D 11+ Normalized Colors**: `love.graphics.setColor(r, g, b, a)` expects `0.0..1.0` floats (values `> 1` clamp to pure white).
- **Defold 1.9+ Rive/Mesh/Box2D v3**: Updated physics & shader pipeline (`#version 140` SPIR-V cross-compilation required for multi-target shaders).
