# Custom C/C++20 Stack (CMake 3.28+ + SDL 3.2+ + Raylib 5.5 + EnTT + Jolt Physics) — Deprecated APIs

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

| Legacy SDL2 / C++ Pattern | Modern SDL3 / C++20 Replacement |
|---|---|
| `if (SDL_Init(SDL_INIT_VIDEO) < 0)` | `if (!SDL_Init(SDL_INIT_VIDEO))` (`bool` return!) |
| `SDL_QUIT` / `SDL_KEYDOWN` / `SDL_KEYUP` | `SDL_EVENT_QUIT` / `SDL_EVENT_KEY_DOWN` / `SDL_EVENT_KEY_UP` |
| `SDL_WINDOW_SHOWN` | Omit flag (visible by default; pass `SDL_WINDOW_HIDDEN` to hide) |
| `SDL_CreateWindow(title, x, y, w, h, flags)` | `SDL_CreateWindow(title, w, h, flags)` (4 args) |
| `SDL_GameController` / `SDL_GameControllerOpen` | `SDL_Gamepad` / `SDL_OpenGamepad` |
| `SDL_OpenAudioDevice` raw callback | `SDL_OpenAudioDeviceStream` + `SDL_PutAudioStreamData` |
| `SDL_GetTicks()` (32-bit wrap after 49 days) | `SDL_GetTicksNS()` (`Uint64` nanoseconds) |
| Raw `new`/`delete` in entity systems | `std::unique_ptr`, `entt::registry`, or fixed-block pool / arena |
| Global CMake `include_directories()` | `target_include_directories(my_target PRIVATE ...)` |
