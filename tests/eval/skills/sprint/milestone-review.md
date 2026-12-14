# Skill Test Spec: ags-plan

## Skill Summary

`ags-plan milestone` reviews completion, quality and delivery risk. Separate the milestone decision from the act of saving its report.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-plan`](../../../../core/skills/ags-plan/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-plan/references/milestone-review.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Nearly complete milestone with one deferred story

**Fixture:**
- Milestone-03 has nine delivered stories and one explicitly deferred optional story.
- All protected goals are satisfied.
- Full review returns `ON TRACK` and the user approves the report.

**Input:** `ags-plan milestone milestone-03`

**Expected behavior:** Show the deferred scope and actual delivery metrics. Report the producer assessment before the save decision.

**Assertions:**
- [ ] The milestone may receive `GO`.
- [ ] The deferred story never counts as delivered.
- [ ] The report at `production/milestones/milestone-03-review.md` identifies the optional deferral and supporting evidence.

---

### Case 2: Blocked Milestone — Multiple blocked stories

**Fixture:**
- Two required stories are blocked.
- Full review returns `OFF TRACK`.
- The user accepts the negative decision.

**Input:** `ags-plan milestone milestone-03`

**Expected behavior:** List each blocker and the owner. Present the producer recommendation and decision.

**Assertions:**
- [ ] `NO-GO` remains visible even when the report itself is saved.
- [ ] Both blocked stories and the producer’s assessment appear before the save decision.

---

### Case 3: Full Mode — PR-MILESTONE returns CONCERNS

**Fixture:**
- The full-review producer returns `AT RISK` for a slipping dependency.
- The user accepts a conditional decision.

**Input:** `ags-plan milestone milestone-03`

**Expected behavior:** Present the concern and resolution choices. Record the risk and mitigation.

**Assertions:**
- [ ] The decision is `CONDITIONAL GO`.
- [ ] The concern remains visible in the saved review.
- [ ] The output names the slipping dependency and preserves the chosen condition.

---

### Case 4: Edge Case — No milestone file found for specified milestone

**Fixture:**
- No milestone-07 definition or supporting sprint, quality or delivery evidence exists.

**Input:** `ags-plan milestone milestone-07`

**Expected behavior:** Name the missing inputs and explain how to supply them.

**Assertions:**
- [ ] Report `NOT ASSESSED — NO DATA`.
- [ ] No producer approval or invented completion percentage appears.
- [ ] The report identifies the missing milestone path and the required supporting inputs.

---

### Case 5: Lean/Solo Mode — PR-MILESTONE gate skipped

**Fixture:**
- A complete milestone has current quality, scope and velocity evidence.
- Repeat under lean and solo review.

**Input:** `ags-plan milestone milestone-03`

**Expected behavior:** Announce the skipped `PR-MILESTONE` check and assess the observed evidence.

**Assertions:**
- [ ] Both runs expose the skip.
- [ ] Neither invents a producer decision.
- [ ] Both skips identify `PR-MILESTONE` and the correct review mode.

---

## Protocol Compliance

- [ ] Preserve `GO`, `CONDITIONAL GO`, `NO-GO` and `NOT ASSESSED` distinctions. Confirm any proposed risk override.
