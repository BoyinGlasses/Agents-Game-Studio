# Custom C/C++20 Stack (CMake 3.28+ + SDL 3.2+ + Raylib 5.5 + EnTT + Jolt Physics) — Core Module Reference

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

## Fixed-Timestep Loop & SDL3 Integration
```cpp
#include <SDL3/SDL.h>
#include <algorithm>
#include <cstdint>

int run_main_loop() {
    if (!SDL_Init(SDL_INIT_VIDEO | SDL_INIT_AUDIO | SDL_INIT_GAMEPAD)) {
        SDL_LogError(SDL_LOG_CATEGORY_APPLICATION, "SDL_Init failed: %s", SDL_GetError());
        return 1;
    }
    SDL_Window* win = SDL_CreateWindow("Game", 1280, 720, SDL_WINDOW_RESIZABLE);
    if (!win) { SDL_Quit(); return 1; }

    constexpr double kFixedDt = 1.0 / 120.0;
    uint64_t prev_ns = SDL_GetTicksNS();
    double acc = 0.0;
    bool running = true;

    while (running) {
        SDL_Event ev;
        while (SDL_PollEvent(&ev)) {
            if (ev.type == SDL_EVENT_QUIT) running = false;
        }
        const uint64_t now_ns = SDL_GetTicksNS();
        const double frame_dt = std::min(static_cast<double>(now_ns - prev_ns) * 1e-9, 0.05);
        prev_ns = now_ns;
        acc += frame_dt;
        while (acc >= kFixedDt) {
            step_simulation(kFixedDt);
            acc -= kFixedDt;
        }
        render_interpolated(acc / kFixedDt);
    }

    SDL_DestroyWindow(win);
    SDL_Quit();
    return 0;
}
```

## Architecture & Subsystem Budgets
| Subsystem | Recommended Library / Pattern | Budget / Guardrail |
|---|---|---|
| ECS / Entity Storage | `EnTT` (`entt::registry`) or packed Structure-of-Arrays (`SoA`) | Avoid virtual dispatch inside `10,000+` entity tight loops |
| Physics | `Jolt Physics` (3D) or `Box2D v3` (2D, C99/SIMD) | Pre-allocated `TempAllocatorImpl`; fixed `60/120 Hz` tick |
| Audio | `SDL_AudioStream` (simple) or `miniaudio` / `SoLoud` / FMOD | Lock-free ring buffer between game thread and audio callback |
| Serialization | Versioned binary/JSON (`nlohmann::json` / `yyjson` / `FlatBuffers`) | Bounds-check every length/offset on load; never `memcpy` raw pointers |

## Common Mistakes & Gotchas
- Checking `SDL_Init(...) < 0` or `SDL_SetRenderDrawColor(...) != 0` in SDL3 — both return `bool` (`true` = OK), so `< 0` silently ignores real errors!
- Passing `SDL_WINDOW_SHOWN` or 6 arguments to `SDL_CreateWindow()` (removed in SDL3).
- Calling `std::mutex::lock()` or `malloc()` inside the realtime audio callback thread (causes audible pops and priority inversion).
- Assuming current working directory equals executable directory when opening `assets/...` files (resolve from `SDL_GetBasePath()`).

**Sources:** https://wiki.libsdl.org/SDL3/FrontPage | https://www.raylib.com/ | https://github.com/jrouwe/JoltPhysics
