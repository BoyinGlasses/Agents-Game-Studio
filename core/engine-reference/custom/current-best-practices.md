# Custom C/C++20 Stack (CMake 3.28+ + SDL 3.2+ + Raylib 5.5 + EnTT + Jolt Physics) — Current Best Practices

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

## Build Hygiene & Memory Discipline
- **Modern Target-Scoped CMake**: Use `CMakePresets.json`, `target_include_directories`, `target_compile_features(... cxx_std_20)`, and `target_compile_options` (`-Wall -Wextra -Wpedantic` / `/W4`) — never global `include_directories()` or `add_compile_options()`.
- **Sanitizers in Debug CI**: Maintain an ASan + UBSan preset (`-fsanitize=address,undefined`) and run automated simulation/unit tests under it on every PR to catch out-of-bounds, use-after-free, and signed overflow immediately.
- **Explicit Ownership & Arena/Pool Allocators**: Ban owning raw `new`/`delete` in gameplay code; use value types, `std::unique_ptr`, flat `std::vector` / `entt::registry` pools, and per-frame linear scratch arenas so hot loops hit zero `malloc` calls.

## Simulation & Cross-Platform Determinism
- **Fixed-Timestep Accumulator**: Decouple simulation (`FIXED_DT = 1.0 / 60.0` or `1.0 / 120.0`) from render interpolation (`alpha = acc / FIXED_DT`), clamping incoming frame deltas (`<= 0.05s`) to prevent spiral-of-death stalls.
- **Zero Platform Path Assumptions**: Normalize asset paths via `std::filesystem::path` and resolve relative to `SDL_GetBasePath()` rather than current working directory (Finder/Steam launches often set CWD outside the executable folder).
- **Shader Cross-Compilation**: Author shaders once (HLSL/SLANG/GLSL) and compile ahead-of-time via `SDL_shadercross` / `glslang` / `dxc` into SPIR-V, DXIL, and MSL during the CMake build step.
