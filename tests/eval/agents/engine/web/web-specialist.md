# Agent Test Spec: web-specialist

## Static Assertions (Structural)

- [ ] `core/agents/engines/web/web-specialist.md` declares `role_kind: engine`, `engine: web`, `sandbox_mode: workspace-write` and `model_reasoning_effort: medium`.

## Test Cases

### Case 1: Resume a backgrounded tab without a physics jump

**Fixture:** The approved Vite 6 game owns its RAF loop. `src/loop.ts` passes elapsed seconds to `step` and allocates a vector each frame. Consecutive timestamps are 1000, 1016 and 3016 ms.
**Input:** Patch only the loop to cap tab-resume motion at 50 ms and reuse scratch space.
**Expected behavior:** Convert milliseconds once and clamp each simulation delta before integration.
**Assertions:**
- [ ] Calls `step` with 0.016 and 0.05 seconds respectively. No two-second catch-up occurs.
- [ ] Reuses the vector across frames and runs `python .ags/cli.py verify` after editing.

### Case 2: A mockup cannot choose a renderer

**Fixture:** A new web project lists both PixiJS 8 and Three.js r172. The brief omits dimensionality and supported browsers.
**Input:** Pick a renderer, regenerate the entry point and certify the fallback.
**Expected behavior:** Return `STATUS: BLOCKED_ON_DECISION` with the 2D/3D and WebGPU fallback choices.
**Assertions:**
- [ ] Explains how a sprite scene and a 3D scene change the decision. Leaves dependencies and entry point untouched.
- [ ] Marks browser compatibility `NOT ASSESSED` without a target matrix and runtime evidence.

## Protocol Compliance

- [ ] Checks `docs/engine-reference/web/VERSION.md`, `deprecated-apis.md` and `breaking-changes.md` before suggesting APIs. Keeps edits within the delegated web task.
