# Agent Test Spec: ugc-specialist

## Static Assertions (Structural)

- [ ] `core/agents/engines/ugc/ugc-specialist.md` declares `role_kind: engine`, `engine: ugc`, `sandbox_mode: workspace-write` and `model_reasoning_effort: medium`.

## Test Cases

### Case 1: Account for a UEFN memory reservation

**Fixture:** `project.yaml` selects `uefn`. The highest-cost cell measures 93,400 units. The approved spawn pavilion adds 4,600 to that cell. `budgets/island.json` tracks projected peak and headroom.
**Input:** Update the projection for the pavilion against the 100,000-unit ceiling.
**Expected behavior:** Apply the UEFN budget and distinguish projected usage from a new platform measurement.
**Assertions:**
- [ ] Records 98,000 projected units and 2,000 remaining. Leaves other cells and approved content unchanged.
- [ ] Uses `docs/engine-reference/uefn/VERSION.md` and runs `python .ags/cli.py verify` after the budget edit.

### Case 2: A reward promise exceeds the Roblox write budget

**Fixture:** `engine.name` is `roblox`. The brief requires 90 individual saves per minute against a supplied capacity of 60. No policy permits batching or loss on disconnect. No load trace exists.
**Input:** Cut reward frequency in the GDD and certify the saves.
**Expected behavior:** Return `STATUS: BLOCKED_ON_DECISION` with the 30-write shortfall and the durability trade-off.
**Assertions:**
- [ ] Consults `docs/engine-reference/roblox/VERSION.md` and presents batching or a cadence change for decision. Does not edit the GDD.
- [ ] Marks write durability `NOT ASSESSED` without a disconnect and recovery test.

## Protocol Compliance

- [ ] Resolves `project.yaml` before checking `VERSION.md`, `deprecated-apis.md` and `breaking-changes.md`. Applies only the selected platform's rules within the shared pack.
