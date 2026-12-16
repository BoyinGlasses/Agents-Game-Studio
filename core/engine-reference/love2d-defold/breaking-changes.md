# LÖVE 11.5+ (LuaJIT) & Defold 1.9+ (LuaJIT / Lua 5.1) — Breaking Changes

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

## LÖVE 11.5+ (Breaking from 0.10.x Tutorials)
- **Normalized `[0.0, 1.0]` Colors**: `love.graphics.setColor(r, g, b, a)` and `love.graphics.clear(r, g, b, a)` require `0.0..1.0` floats — legacy `0..255` integer arguments silently clamp to pure white `(1, 1, 1, 1)`.
- **Removed `love.graphics.setScissor` / Pixel Effect Names**: Use `love.graphics.newShader(...)` (GLSL with `vec4 effect(vec4 color, Image tex, vec2 uv, vec2 screen_coords)`), NOT legacy `newPixelEffect`; `love.audio.newSource(path, "static" | "stream")` requires the explicit second `SourceType` argument.
- **LÖVE 12 Preview Caution**: Do not mix unreleased LÖVE 12 APIs (`love.graphics.newTexture` flags) into 11.5 projects unless `VERSION.md` explicitly pins 12.x.

## Defold 1.9+ (SPIR-V Shaders & Box2D v3)
- **Modern `#version 140` Shaders**: Defold 1.9+ cross-compiles shaders through SPIR-V (`glslang`/`SPIRV-Cross`) across OpenGL, Vulkan, Metal, and WebGPU — legacy `attribute`/`varying`/`gl_FragColor` syntax is deprecated in favor of `in`/`out`, uniform blocks (`uniform fs_uniforms { ... };`), and explicit `layout` bindings.
- **Physics & 64-bit / Rive**: Defold 1.9+ ships updated Box2D v3 options and stricter WebAssembly / iOS / Android bundle budgets; always check `game.project` physics scale (`physics.scale`).
