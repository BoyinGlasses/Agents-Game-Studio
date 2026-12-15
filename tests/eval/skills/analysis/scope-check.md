# Skill Test Spec: ags-arch-review

## Skill Summary

`ags-arch-review scope` compares the original scope with current work and reports net change against a nonempty baseline.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-arch-review`](../../../../core/skills/ags-arch-review/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-arch-review/references/scope-check.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Sprint stories align with milestone goals

**Fixture:**
- The sprint-03 plan lists ten milestone items.
- Matching work and recent commits cover exactly those ten.

**Input:** `ags-arch-review scope sprint-03`

**Expected behavior:** Compare the baseline and implementation and summarize additions and removals.

**Assertions:**
- [ ] Report zero net change and `PASS`.
- [ ] No files change.
- [ ] The scope table links each task to a baseline item.

---

### Case 2: Scope Creep Detected — Stories introducing systems not in milestone

**Fixture:**
- The beta milestone lists ten items.
- Three additional systems appear in the active sprint and matching game commits.
- Nothing was removed.

**Input:** `ags-arch-review scope beta`

**Expected behavior:** List the additions and evidence. Calculate the change against the original ten items.

**Assertions:**
- [ ] The 30% increase yields `FAIL` with concrete scope recommendations.
- [ ] The report names the three additions and leaves the milestone intact.

---

### Case 3: No Milestone Defined — CONCERNS; scope cannot be validated

**Fixture:**
- `production/milestones/beta.md` is missing.
- No equivalent baseline exists.

**Input:** `ags-arch-review scope beta`

**Expected behavior:** Name the missing baseline and stop the comparison.

**Assertions:**
- [ ] No numeric score or clean result appears.
- [ ] Explain which artifact is required.
- [ ] The response identifies `production/milestones/beta.md` as the missing baseline.

---

### Case 4: Single Story Check — Evaluated against its parent epic

**Fixture:**
- The combat GDD and its epic include a parry timing adjustment.
- The only new story changes that timing within the approved range.

**Input:** `ags-arch-review scope combat`

**Expected behavior:** Compare the story and implemented behavior with the stated feature boundary.

**Assertions:**
- [ ] The approved change adds no new scope item and the report cites its source.
- [ ] The analysis cites the combat design and agreed range before assessing the story.

---

### Case 5: Gate Compliance — No gate; PR may be consulted separately

**Fixture:**
- The full-review sprint-04 baseline lists ten items.
- Two new items have appeared.
- No removals occurred.

**Input:** `ags-arch-review scope sprint-04`

**Expected behavior:** Explain the additional work and propose whether to keep, cut or defer it.

**Assertions:**
- [ ] The 20% increase yields `CONCERNS`.
- [ ] No gate or automatic changes occur.
- [ ] The report lists both additions and gives a disposition for each.

---

## Protocol Compliance

- [ ] Keep the comparison read-only. Use `NOT ASSESSED` for an unusable baseline or unreadable current state.
