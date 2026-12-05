# Custom C/C++20 Stack (CMake 3.28+ + SDL 3.2+ + Raylib 5.5 + EnTT + Jolt Physics) — Deprecated APIs

**Last verified:** 2026-12-05

| SDL2 Legacy API | SDL3 (2025+) Replacement |
|---|---|
| `if (SDL_Init(...) < 0)` | `if (!SDL_Init(...))` (`bool` return!) |
| `SDL_QUIT` / `SDL_KEYDOWN` | `SDL_EVENT_QUIT` / `SDL_EVENT_KEY_DOWN` |
| `SDL_CreateWindow(title, x, y, w, h, flags)` | `SDL_CreateWindow(title, w, h, flags)` (4 args!) |
| `SDL_GameController` | `SDL_Gamepad` |
