# Skill Test Spec: ags-design-review

## Skill Summary

`ags-design-review design-review` reviews one GDD in a fresh session. It uses the effective workflow tier for section counts and the review mode for delegation.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-design-review`](../../../../core/skills/ags-design-review/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-design-review/references/design-review.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Complete GDD, all 8 sections present

**Fixture:**
- Full workflow.
- The new `design/gdd/light-manipulation.md` contains all eight required sections, supported formula variables and three measurable criteria.
- Registry and dependency docs agree.
- No previous receipt exists.
- Reviewers report no issues.

**Input:** `ags-design-review design-review design/gdd/light-manipulation.md`

**Expected behavior:** Check freshness, read the target, run the deterministic GDD check and verify consistency and implementability. Present findings before the verdict.

**Assertions:**
- [ ] Report 8/8 for this tier with cited rule and formula checks.
- [ ] `APPROVED` requires all applicable checks.
- [ ] Propose tracking updates only after review.
- [ ] The cited report distinguishes completeness, internal consistency and implementability.

---

### Case 2: Failure Path — Incomplete GDD (4/8 sections)

**Fixture:**
- Full workflow.
- The light GDD has Overview, Player Fantasy, Detailed Design and Dependencies.
- Formulas, Edge Cases, Tuning Knobs and Acceptance Criteria are absent.
- The design relies on an undefined numeric rule.

**Input:** `ags-design-review design-review design/gdd/light-manipulation.md`

**Expected behavior:** Report 4/8 and name the missing sections. Describe the implementation blockers.

**Assertions:**
- [ ] The verdict is `MAJOR REVISION NEEDED`.
- [ ] The incomplete design is never marked Approved.
- [ ] The result lists exactly the four missing required sections for the full workflow.

---

### Case 3: Partial Path — 7/8 sections, minor inconsistency

**Fixture:**
- The full-workflow light GDD includes seven sections.
- Its numeric light-drain rule lacks Formulas and one criterion says only “feels good”.

**Input:** `ags-design-review design-review design/gdd/light-manipulation.md`

**Expected behavior:** Identify the missing formula and the vague criterion. Propose a measurable revision.

**Assertions:**
- [ ] The report names both issues and withholds approval.
- [ ] No unsupported threshold is silently selected.
- [ ] The report names the numeric rule and suggests an observable acceptance condition.

---

### Case 4: Edge Case — File not found

**Fixture:**
- The requested `design/gdd/nonexistent.md` is absent.

**Input:** `ags-design-review design-review design/gdd/nonexistent.md`

**Expected behavior:** Name the missing GDD and direct the user to `ags-gdd`.

**Assertions:**
- [ ] The verdict is `NOT ASSESSED`.
- [ ] No completeness score, approval or review log is invented.
- [ ] The missing path and the producing skill appear in the response.

---

### Case 5: Director Gate — no gate spawned regardless of review mode

**Fixture:**
- Full review.
- A new inventory GDD contains numeric capacity and user-interface requirements.
- No phase transition is requested.

**Input:** `ags-design-review design-review design/gdd/inventory.md`

**Expected behavior:** Review the document, dispatch applicable independent specialist checks, then collect creative-director synthesis. Preserve any conflicting findings.

**Assertions:**
- [ ] Specialist work precedes synthesis.
- [ ] No formal phase gate or stage advancement occurs.
- [ ] A missing reviewer result is never reported as an approval.
- [ ] The independent findings and senior verdict remain distinguishable.

---

## Protocol Compliance

- [ ] Use `python .ags/cli.py check gdd` with the effective tier. Present cited findings before any revision choice.
- [ ] Do not mutate the reviewed GDD without an explicit revision request.
