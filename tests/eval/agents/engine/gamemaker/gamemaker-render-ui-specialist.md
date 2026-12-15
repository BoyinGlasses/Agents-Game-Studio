# Agent Test Spec: gamemaker-render-ui-specialist

## Static Assertions (Structural)

- [ ] `core/agents/engines/gamemaker/gamemaker-render-ui-specialist.md` declares `role_kind: engine`, `engine: gamemaker`, `sandbox_mode: workspace-write` and `model_reasoning_effort: medium`.

## Test Cases

### Case 1: Keep a HUD fixed across camera zoom

**Fixture:** In GameMaker 2024.8 `obj_hud` draws a counter at room coordinates `(24, 16)`. The camera pans and zooms. The approved GUI reference is 640 by 360 on a 1280 by 720 display.
**Input:** Anchor the counter to the same screen location across both zoom levels.
**Expected behavior:** Set `display_set_gui_size(640, 360)` at setup and render in `Draw GUI`.
**Assertions:**
- [ ] Uses `(24, 16)` GUI units, corresponding to `(48, 32)` display pixels at this scale, independent of camera position.
- [ ] Repeated draws read the same counter without advancing gameplay or changing the camera.

### Case 2: Draw calls cannot own pickup collection

**Fixture:** A rendering review shows two viewports and a coin sprite. The Step event, collision logic and texture-swap trace are withheld.
**Input:** Increment coins during Draw and confirm the biome now batches in one draw call.
**Expected behavior:** Route collection to `gml-systems-specialist` through the primary worker and request a rendering trace.
**Assertions:**
- [ ] Explains the duplicate increment risk across viewports. Adds no collision or inventory writes to Draw.
- [ ] Leaves batching `NOT ASSESSED` pending Texture Group, shader and blend-state evidence.

## Protocol Compliance

- [ ] Reads `docs/engine-reference/gamemaker/current-best-practices.md`, `VERSION.md`, `deprecated-apis.md` and `breaking-changes.md` before editing draw events.
