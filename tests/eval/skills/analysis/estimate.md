# Skill Test Spec: ags-plan

## Skill Summary

`ags-plan estimate` provides a read-only three-point effort estimate, confidence and a breakdown in half-day increments.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-plan`](../../../../core/skills/ags-plan/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-plan/references/estimate.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Clear story with known tech stack

**Fixture:**
- The hitbox story modifies a known component and one test.
- The GDD, existing code and prior velocity records are available.

**Input:** `ags-plan estimate production/epics/combat/story-hitbox-detection.md`

**Expected behavior:** Inspect affected files and comparable work. Provide optimistic, expected and pessimistic effort with assumptions.

**Assertions:**
- [ ] The recommended budget equals expected effort and the breakdown includes tests.
- [ ] The report includes a three-point half-day range and cites comparable sprint work.

---

### Case 2: High Uncertainty — Unknown system, no ADR yet

**Fixture:**
- The lobby story introduces an unfamiliar matchmaking service.
- Its interface decision is still open.

**Input:** `ags-plan estimate production/epics/online/story-lobby-matchmaking.md`

**Expected behavior:** Explain the dependency and uncertainty. Recommend a bounded prototype to answer the unresolved question.

**Assertions:**
- [ ] Confidence reflects the unknown interface.
- [ ] The estimate does not authorize implementation.
- [ ] The dependency and spike recommendation explain how to narrow the estimate.

---

### Case 3: No Sprint Velocity Data — Conservative defaults used

**Fixture:**
- A new project has save requirements and source files but no sprint history.

**Input:** `ags-plan estimate production/epics/core/story-save-load.md`

**Expected behavior:** Use known scope and list assumptions. Identify unavailable velocity history.

**Assertions:**
- [ ] No fabricated historical average or unsupported high confidence appears.
- [ ] The estimate states assumptions and the missing history explicitly.

---

### Case 4: Multiple Stories — Each estimated individually plus sprint total

**Fixture:**
- Sprint-007 lists four independent tasks.
- The user requests a per-task breakdown and a total.

**Input:** `ags-plan estimate production/sprints/sprint-007.md`

**Expected behavior:** Estimate each task in half-days, including testing and integration. Show the combined expected budget.

**Assertions:**
- [ ] The total equals the sum of the four expected estimates.
- [ ] Risks are visible.
- [ ] The four task ranges appear before the sprint total.

---

### Case 5: Gate Compliance — No gate; estimates are informational

**Fixture:**
- Full review.
- A small pickup story uses an existing pattern with a known test seam.

**Input:** `ags-plan estimate production/epics/core/story-item-pickup.md`

**Expected behavior:** Return the range and confidence with the relevant paths.

**Assertions:**
- [ ] No stage review or story edit is required.
- [ ] The response remains informational and explains the confidence level.

---

## Protocol Compliance

- [ ] Use existing evidence. Identify uncertainty and ask for clarification when scope is too vague.
