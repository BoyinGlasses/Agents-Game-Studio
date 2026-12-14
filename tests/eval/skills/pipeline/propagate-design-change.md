# Skill Test Spec: ags-design-review

## Skill Summary

`ags-design-review propagate` traces changed GDD rules to ADRs and downstream GDDs. The game maker decides the disposition of each affected ADR.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-design-review`](../../../../core/skills/ags-design-review/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-design-review/references/propagate-design-change.md) for the cases below.

## Test Cases

### Case 1: Happy Path — GDD revision affects 2 stories and 1 epic

**Fixture:**
- A git diff raises `design/gdd/inventory.md` capacity from 8 to 12.
- An epic and two stories rely on that rule.
- ADR-0003 assumes an eight-slot array.
- The entity registry points to the HUD GDD.
- Full review approves the impact assessment.
- The user chooses to keep ADR-0003 pending further discussion.

**Input:** `ags-design-review propagate design/gdd/inventory.md`

**Expected behavior:** Read changed hunks. Combine traceability-table and prose matches, compare both capacity values and list downstream GDDs. Present the impact before `TD-CHANGE-IMPACT` and request the ADR disposition.

**Assertions:**
- [ ] The report names ADR-0003 and HUD.
- [ ] It never silently rewrites the decision, epic or stories.
- [ ] The decision is about the design conflict.
- [ ] Routine file prompts do not substitute for that decision.
- [ ] The report identifies the affected epic and both dependent stories as implementation context.

---

### Case 2: No Impact — Changed GDD has no downstream references

**Fixture:**
- The fishing GDD has a real change.
- Three ADRs all have traceability tables.
- Neither tables nor prose mention fishing.
- The registry shows no downstream references.

**Input:** `ags-design-review propagate design/gdd/fishing.md`

**Expected behavior:** Report the three examined records and zero references after both scans.

**Assertions:**
- [ ] No matches are reported accurately.
- [ ] No unrelated decision changes or unearned validation claims appear.
- [ ] The output reports the actual number of ADRs searched and the zero-match result.

---

### Case 3: In-Progress Story Warning — Referenced story is currently being developed

**Fixture:**
- An In Progress migration story implements ADR-0009.
- A save-format change in `design/gdd/saves.md` invalidates its assumed slot count.
- The user has not chosen a disposition.

**Input:** `ags-design-review propagate design/gdd/saves.md`

**Expected behavior:** Quote the changed assumption and identify the affected implementation before requesting a schema decision.

**Assertions:**
- [ ] No silent schema change, approval rewrite or story restart occurs.
- [ ] Existing work survives.
- [ ] The in-flight story risk appears before the resolution choice.

---

### Case 4: Edge Case — No argument provided

**Fixture:**
- Two GDDs changed in the latest commit.
- The user supplies no target path.

**Input:** `ags-design-review propagate`

**Expected behavior:** Request a GDD path and show usage.

**Assertions:**
- [ ] No implicit target or downstream write is selected.
- [ ] Usage includes `ags-design-review propagate design/gdd/inventory.md` or an equivalent concrete example.

---

### Case 5: Director Gate — No gate spawned regardless of review mode

**Fixture:**
- `modes.workflow: minimal`.
- The user voluntarily supplied a fishing GDD with a price change.
- Run under full, lean and solo review settings.

**Input:** `ags-design-review propagate design/gdd/fishing.md`

**Expected behavior:** Resolve the minimal system workflow first. Report ADR propagation as inapplicable and stop.

**Assertions:**
- [ ] No impact gate is dispatched in this no-ADR scope.
- [ ] No review is credited or downstream file changed.
- [ ] The explanation attributes the early exit to the minimal workflow.

---

## Protocol Compliance

- [ ] When impact analysis applies, full review runs `TD-CHANGE-IMPACT` after the report. Lean and solo announce skips.
- [ ] Resolve individual ADR choices before recording agreed traceability changes. Never delete prior decisions.
