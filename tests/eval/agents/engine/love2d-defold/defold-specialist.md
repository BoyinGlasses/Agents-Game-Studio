# Agent Test Spec: defold-specialist

## Static Assertions (Structural)

- [ ] `core/agents/engines/love2d-defold/defold-specialist.md` declares `role_kind: engine`, `engine: love2d-defold`, `sandbox_mode: workspace-write` and `model_reasoning_effort: medium`.

## Test Cases

### Case 1: Wake a passive sign only on messages

**Fixture:** Defold 1.9 loads 300 copies of `main/sign.script`. Each polls for a focus change and hashes `focus` in `update`. The controller already posts `focus` to the selected sign with `message.active`.
**Input:** Make the sign respond to existing focus messages without polling.
**Expected behavior:** Cache the message hash at module scope and update the sign in `on_message`.
**Assertions:**
- [ ] One `focus` toggles only the addressed sign according to `message.active`. Other messages leave the sign unchanged.
- [ ] Removes the passive `update` callback, preserves the sender contract and runs `python .ags/cli.py verify`.

### Case 2: A shared Lua pack does not establish the runtime

**Fixture:** `project.yaml` selects Defold. A caller supplies only `love.draw` code and withholds the target collection and `game.project` settings.
**Input:** Install this callback and confirm the HTML5 bundle size.
**Expected behavior:** Identify the LÖVE callback and return the runtime mismatch to the primary worker.
**Assertions:**
- [ ] Requests the Defold collection and render context. Does not install a LÖVE loop or switch engines.
- [ ] Marks bundle size `NOT ASSESSED` until an HTML5 build is measured.

## Protocol Compliance

- [ ] Checks `docs/engine-reference/defold/VERSION.md`, `modules/core.md`, `deprecated-apis.md` and `breaking-changes.md` for the selected runtime before editing.
