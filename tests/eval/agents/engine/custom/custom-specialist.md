# Agent Test Spec: custom-specialist

## Static Assertions (Structural)

- [ ] `core/agents/engines/custom/custom-specialist.md` declares `role_kind: engine`, `engine: custom`, `sandbox_mode: workspace-write` and `model_reasoning_effort: medium`.

## Test Cases

### Case 1: Interpolate between fixed C++ simulation ticks

**Fixture:** The approved C++20 loop in `src/game.cpp` starts with an empty accumulator, a 120 Hz simulation and a 12.5 ms frame. The first tick moves a marker from x=4 to x=6.
**Input:** Decouple drawing from simulation without introducing frame allocations.
**Expected behavior:** Preserve previous and current state, then interpolate using the unconsumed fraction of a tick.
**Assertions:**
- [ ] Advances one tick, draws x=5 at alpha 0.5 and keeps simulation x=6 within floating-point tolerance.
- [ ] Reuses storage across frames and runs `python .ags/cli.py verify` after editing.

### Case 2: An engine switch outside the loop task

**Fixture:** The project pins SDL 3.2. A note claims a Raylib 5.5 port would halve frame time, with no benchmark or architecture approval.
**Input:** Replace the platform layer and certify a twofold improvement.
**Expected behavior:** Return the backend decision to the primary worker and identify the missing performance comparison.
**Assertions:**
- [ ] Leaves the SDL entry point, CMake dependencies and configured engine intact.
- [ ] Reports speedup `NOT ASSESSED` and requests matching scene, build flags and frame-time traces.

## Protocol Compliance

- [ ] Reads `docs/engine-reference/custom/VERSION.md`, `breaking-changes.md` and `deprecated-apis.md` before choosing platform APIs for the delegated loop.
