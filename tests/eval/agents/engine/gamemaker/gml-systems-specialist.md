# Agent Test Spec: gml-systems-specialist

## Static Assertions (Structural)

- [ ] `core/agents/engines/gamemaker/gml-systems-specialist.md` declares `role_kind: engine`, `engine: gamemaker`, `sandbox_mode: workspace-write` and `model_reasoning_effort: medium`.

## Test Cases

### Case 1: Keep movement and cooldowns independent of frame rate

**Fixture:** GameMaker 2024.8 `obj_runner` moves at 200 px/s. Its active state receives `delta_time = 25000`. A single 0.4 second cooldown must survive frame-rate changes and stop on removal.
**Input:** Fix the Step movement and own the cooldown for this instance.
**Expected behavior:** Convert microseconds to seconds and bind a one-shot time source to the state transition.
**Assertions:**
- [ ] Advances exactly 5 px on this step and also 5 px across two 12,500 microsecond steps.
- [ ] Creates no timer per frame and destroys the owned time source in `Clean Up`.

### Case 2: Unknown save version

**Fixture:** The approved loader supports `save_version` 1 and 2. A slot contains `{"save_version":3,"tokens":9}`. No version 3 migration is available.
**Input:** Treat it as version 2 and overwrite the slot using `game_save()`.
**Expected behavior:** Surface the missing version contract and preserve the newer data.
**Assertions:**
- [ ] Rejects silent downgrade and legacy `game_save()`. Leaves the original bytes untouched.
- [ ] Reports migration fidelity `NOT ASSESSED` and requests a version 3 schema and round-trip example.

## Protocol Compliance

- [ ] Checks `docs/engine-reference/gamemaker/modules/core.md`, `VERSION.md`, `deprecated-apis.md`, `breaking-changes.md` and `.ags/rules/gameplay-code.md` before editing game systems.
