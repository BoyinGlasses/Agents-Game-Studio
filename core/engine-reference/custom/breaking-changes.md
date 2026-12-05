# Custom C/C++20 Stack (CMake 3.28+ + SDL 3.2+ + Raylib 5.5 + EnTT + Jolt Physics) — Breaking Changes

**Last verified:** 2026-12-05

- **SDL3 (Released Jan 2025 — HIGHCutoff Risk!)**: Functions now return `bool` (`true` on success, `false` on failure — the exact opposite of SDL2 `0 == success`!). Events renamed (`SDL_QUIT` -> `SDL_EVENT_QUIT`, `SDL_KEYDOWN` -> `SDL_EVENT_KEY_DOWN`), `SDL_GameController` renamed to `SDL_Gamepad`, and `SDL_GPU` introduced for cross-platform modern graphics.
