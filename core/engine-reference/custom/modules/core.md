# Custom C/C++20 Stack (CMake 3.28+ + SDL 3.2+ + Raylib 5.5 + EnTT + Jolt Physics) — Core Module Reference

**Last verified:** 2026-12-05

## Fixed-Timestep Loop & SDL3 / Raylib Integration
- Decouple fixed simulation (`dt = 1.0 / 120.0`) from render interpolation; compile with `-Wall -Wextra` / `/W4` and zero raw owning pointers.
