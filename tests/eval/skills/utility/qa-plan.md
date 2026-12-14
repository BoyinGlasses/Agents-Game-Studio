# Skill Test Spec: ags-qa

## Skill Summary

`ags-qa qa-plan` maps stories to tests, manual checks, evidence and smoke scope using the [test plan](../../../../core/templates/test-plan.md). Resolve `qa.level` separately from the system workflow.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-qa`](../../../../core/skills/ags-qa/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-qa/references/qa-plan.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Sprint with 4 stories generates full test plan

**Fixture:**
- The latest sprint is sprint-003.
- Its status file and plan list a Logic formula, Integration save round-trip, Visual/Feel impact timing and UI focus navigation.
- All four have matching GDD criteria.
- QA is standard.
- The user approves the plan only.

**Input:** `ags-qa qa-plan sprint`

**Expected behavior:** Keep declared types. Map formula bounds to unit tests, save to integration checks and both visible stories to manual checks with retained viewport PNGs and independent visual review. Preview the plan before saving.

**Assertions:**
- [ ] All four stories appear in coverage, with concrete paths and pass conditions.
- [ ] Write `production/qa/qa-plan-sprint-003-<date>.md` and the session extract.
- [ ] Leave the optional story backfill untouched.
- [ ] Each of the four classifications agrees with the existing story header.

---

### Case 2: Story With No Acceptance Criteria — Flagged as UNTESTABLE

**Fixture:**
- The latest sprint lists three stories.
- One has no `## Acceptance Criteria` heading.
- The two others have measurable criteria.

**Input:** `ags-qa qa-plan sprint`

**Expected behavior:** Read the affected story in full. Identify the missing criteria as a QA finding and plan tests for the other two.

**Assertions:**
- [ ] The denominator remains three.
- [ ] The untestable story is named and receives no invented checks or execution credit.
- [ ] The plan requests measurable criteria for the affected story before implementation.

---

### Case 3: Existing Test Plan Found — Offers update rather than replace

**Fixture:**
- The latest sprint-003 plan adds two stories to a previous dated QA plan with existing hand-written notes.
- The user requests a refreshed plan and declines backfill.

**Input:** `ags-qa qa-plan sprint`

**Expected behavior:** Preview coverage including both additions. Confirm the dated output and preserve the earlier notes.

**Assertions:**
- [ ] The updated plan includes both additions.
- [ ] The earlier report and story files remain intact.
- [ ] Only the chosen plan-refresh action proceeds.

---

### Case 4: No Stories Found for Sprint — Error with guidance

**Fixture:**
- `production/sprints/` is empty and `production/sprint-status.yaml` is absent.
- Repeat with an empty sprint plan containing no story references.

**Input:** `ags-qa qa-plan sprint`

**Expected behavior:** Stop with `NOT ASSESSED — no stories in scope`. Distinguish the missing plan from an empty story list.

**Assertions:**
- [ ] Route the missing plan to `ags-plan sprint` and the empty list to `ags-plan stories`.
- [ ] Neither run produces an empty plan or coverage percentage.
- [ ] The response names the exact missing or empty sprint scope.

---

### Case 5: Director Gate Check — No gate; QA planning is a utility

**Fixture:**
- The current sprint has one Config/Data story changing an existing spawn value from 3 to 4.
- `qa.level: minimal` and `modes.review_mode: full`.

**Input:** `ags-qa qa-plan sprint`

**Expected behavior:** Plan the smoke and acceptance checks at minimal QA depth. Leave the automated column blank and omit the automated-tests section.

**Assertions:**
- [ ] No director gate or execution sign-off is claimed.
- [ ] The plan still identifies what must be verified.
- [ ] Minimal QA keeps an explicit check of the agreed spawn value.

---

### Case 6: Media, data and automated evidence across seven types

**Fixture:**
- The current sprint has seven stories with measurable GDD criteria.
- Six declare Logic (cost clamp), Integration (save), Visual/Feel (timing), UI (focus), Asset (sprite sheet) and Audio (cue).
- One edits only a price table and has no Type field.
- `qa.level: full`.

**Input:** `ags-qa qa-plan sprint`

**Expected behavior:** Keep the six declarations and flag inferred `Config/Data` for confirmation. Include per-system coverage targets and distinct verification methods for all seven.

**Assertions:**
- [ ] Logic and Integration get concrete automated paths.
- [ ] Config/Data gets smoke coverage.
- [ ] Visual/Feel and UI need viewport evidence.
- [ ] Asset needs a contact sheet or turntable.
- [ ] Include `visual-critic` review for these three.
- [ ] Audio needs a media receipt and `AU-SOUND-BIBLE` tied to the current media hash.
- [ ] A screenshot cannot prove audio quality.

---

## Protocol Compliance

- [ ] Plan all resolved stories. Flag absent criteria and inferred types.
- [ ] Keep evidence obligations separate from actual execution results and approvals.
