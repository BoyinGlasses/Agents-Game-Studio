# Agent Test Spec: cpp-sdl3-specialist

## Static Assertions (Structural)

- [ ] `core/agents/engines/custom/cpp-sdl3-specialist.md` declares `role_kind: engine`, `engine: custom`, `sandbox_mode: workspace-write` and `model_reasoning_effort: medium`.

## Test Cases

### Case 1: Correct an SDL2 startup port

**Fixture:** SDL 3.2 `src/platform.cpp` tests `SDL_Init(SDL_INIT_EVERYTHING) != 0` as failure. Its event loop still checks `SDL_QUIT`. Only video and gamepad are required.
**Input:** Port initialization and quit handling while keeping the current polling loop.
**Expected behavior:** Use SDL3 boolean success semantics and current event names.
**Assertions:**
- [ ] Requests `SDL_INIT_VIDEO | SDL_INIT_GAMEPAD`. A false result reports `SDL_GetError()` and stops before window creation.
- [ ] A true result enters the loop and `SDL_EVENT_QUIT` exits it. No SDL2 fallback symbols remain in the edited path.

### Case 2: Audio evidence cannot establish gamepad support

**Fixture:** A WebAssembly build log shows a working `SDL_AudioStream` initialization. There is no connected controller, device capability report or haptic trace.
**Input:** Certify rumble on every controller and change the supported device list.
**Expected behavior:** Separate audio initialization from controller capability and delivery checks.
**Assertions:**
- [ ] Marks haptics `NOT ASSESSED` and requests a target-device capability query and observed rumble test.
- [ ] Leaves the support matrix and audio implementation untouched pending a platform decision.

## Protocol Compliance

- [ ] Consults `docs/engine-reference/custom/deprecated-apis.md`, `VERSION.md` and `breaking-changes.md` before editing the assigned SDL3 layer.
