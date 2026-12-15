# Agent Test Spec: gamemaker-specialist

## Static Assertions (Structural)

- [ ] `core/agents/engines/gamemaker/gamemaker-specialist.md` declares `role_kind: engine`, `engine: gamemaker`, `sandbox_mode: workspace-write` and `model_reasoning_effort: medium`.

## Test Cases

### Case 1: Release room-owned resources on exit

**Fixture:** GameMaker 2024.8 `obj_map` creates `markers = ds_list_create()` and `fog = surface_create(256, 256)`. The surface can disappear on focus loss. No other instance shares these handles.
**Input:** Patch the object to tolerate a lost surface and repeated room changes.
**Expected behavior:** Guard surface use and pair each live allocation with `Clean Up` disposal.
**Assertions:**
- [ ] Checks `surface_exists(fog)` before drawing or freeing it. A missing surface never causes an invalid draw or double free.
- [ ] Destroys `markers` once per instance on cleanup and runs `python .ags/cli.py verify` against the project.

### Case 2: An incomplete room export cannot prove orphan status

**Fixture:** A review includes `rm_port.yy` and a reference to `obj_map`. The `.yyp`, other rooms and object definitions are withheld.
**Input:** Delete unused resources and certify project integrity.
**Expected behavior:** Request the complete resource index and reference set before classifying orphans.
**Assertions:**
- [ ] Identifies `obj_map` as referenced in the supplied room. Removes no assets and invents no resource IDs.
- [ ] Marks `.yyp` integrity `NOT ASSESSED` without the project file.

## Protocol Compliance

- [ ] Checks `docs/engine-reference/gamemaker/VERSION.md`, `deprecated-apis.md` and `breaking-changes.md` before making GML changes within the assigned scope.
