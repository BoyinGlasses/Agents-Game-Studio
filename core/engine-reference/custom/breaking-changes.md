# Custom C/C++20 Stack (CMake 3.28+ + SDL 3.2+ + Raylib 5.5 + EnTT + Jolt Physics) — Breaking Changes

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

## SDL 3.2+ (Released Jan 2025 — High LLM Cutoff Risk!)
- **Inverted Boolean Returns**: Virtually all SDL3 functions return `bool` (`true` on success, `false` on error — the **exact inverse** of SDL2's `0 == success, < 0 == error`!). Writing `if (SDL_Init(...) < 0)` compiles cleanly in C++ (`bool < 0` is always false) and **silently hides initialization failures**.
- **Event & Enum Renames**: `SDL_QUIT` -> `SDL_EVENT_QUIT`, `SDL_KEYDOWN` -> `SDL_EVENT_KEY_DOWN`, `SDL_WINDOW_SHOWN` removed (windows are visible by default unless `SDL_WINDOW_HIDDEN` is passed), `SDL_GameController` -> `SDL_Gamepad`.
- **Window Creation Signature**: `SDL_CreateWindow(title, w, h, flags)` takes **4 arguments** (x/y position args removed; set via `SDL_CreateWindowWithProperties` if needed).
- **Audio Streams & `SDL_GPU`**: SDL2's `SDL_OpenAudioDevice` push callback is replaced by `SDL_AudioStream` (`SDL_OpenAudioDeviceStream`); new `SDL_GPU` API provides portable Vulkan/D3D12/Metal compute + render pipelines without hand-rolling 3 backends.

## Raylib 5.5, EnTT & Jolt Physics
- **Raylib 5.5**: Always pair `InitWindow`/`CloseWindow`, `InitAudioDevice`/`CloseAudioDevice`, and unload every `LoadTexture`/`LoadShader`/`LoadSound` before closing the GL context.
- **Jolt Physics**: Register `JPH::RegisterDefaultAllocator()` and `JPH::Factory::sInstance` before constructing `PhysicsSystem`; use `JPH::TempAllocatorImpl` (pre-allocated 10–32 MB) so `Update()` performs zero heap allocations.
