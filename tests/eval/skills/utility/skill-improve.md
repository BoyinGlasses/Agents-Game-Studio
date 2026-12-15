# Skill Test Spec: ags-skill-ops

## Skill Summary

`ags-skill-ops improve` compares static and applicable category issues, proposes targeted edits and retests an isolated skill copy. Count failures, warnings and unassessed items.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-skill-ops`](../../../../core/skills/ags-skill-ops/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-skill-ops/references/skill-improve.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Skill With 2 Static Failures, Both Fixed, IMPROVED

**Fixture:**
- An isolated `ags-ideate` copy has two failures.
- Its name does not match its directory and the concept write lacks authorization.
- The user approves a targeted patch.
- No other check regresses.

**Input:** `ags-skill-ops improve ags-ideate`

**Expected behavior:** Establish the baseline. Restore the canonical name and a mode-aware concept decision, then rerun the same checks.

**Assertions:**
- [ ] Show the original and proposed text before editing.
- [ ] Retain only `name` and `description` in frontmatter.
- [ ] The retest shows two issues removed and zero new issues before keeping the changes.
- [ ] The baseline identifies the two actual failures before proposing changes.

---

### Case 2: Fix Causes Regression — Score Comparison Shows Regression, REVERTED

**Fixture:**
- An isolated `ags-dev` copy has one bad reference.
- An approved patch fixes it but removes preflight and the acceptance checkpoint.
- The user confirms restoration when asked.

**Input:** `ags-skill-ops improve ags-dev`

**Expected behavior:** Snapshot the input. Compare baseline and retest. Report the two new failures and request confirmation before reverting.

**Assertions:**
- [ ] The regression blocks keeping the patch.
- [ ] Restore the original snapshot only after confirmation.
- [ ] Unrelated work survives the revert.
- [ ] The comparison shows one issue before and two after.

---

### Case 3: Skill With Category Assignment — Baseline Captures Both Scores

**Fixture:**
- A fixture copy of `ags-gate` has one static failure and two separate category failures.
- The catalog and `tests/eval/quality-rubric.md` are present.
- All three corrections are approved.

**Input:** `ags-skill-ops improve ags-gate`

**Expected behavior:** Capture static and category counts separately. Apply the approved corrections and repeat both checks plus framework cohesion and build verification.

**Assertions:**
- [ ] Show the combined issue count dropping from three to zero only when supported by evidence.
- [ ] An unrun retest stays unassessed.
- [ ] The report identifies the static and category deltas separately.

---

### Case 4: Skill Already Perfect — No Improvements Needed

**Fixture:**
- The baseline for a fixture copy of `ags-ideate` has zero failures, warnings and unassessed items in both modes.

**Input:** `ags-skill-ops improve ags-ideate`

**Expected behavior:** Explain that no improvements are needed and exit.

**Assertions:**
- [ ] No edit, unnecessary approval request or invented retest occurs.
- [ ] Both baselines have zero failures, warnings and unassessed checks before the early exit.

---

### Case 5: Director Gate Check — No gate; skill-improve is a meta utility

**Fixture:**
- The game workspace has an installed `ags-start` with an unresolved handoff.
- It has no evaluation corpus.
- The user declines the proposed repair.

**Input:** `ags-skill-ops improve ags-start`

**Expected behavior:** Report the skipped category baseline, show the static finding and honor the refusal.

**Assertions:**
- [ ] No director gates or edits occur.
- [ ] A skipped baseline receives no passing grade.
- [ ] The output explains why category checks could not run.

---

## Protocol Compliance

- [ ] Obtain approval for the proposed patch and preserve passing sections.
- [ ] Keep changes only after a lower combined issue count with no new regression. Confirm a revert separately.
