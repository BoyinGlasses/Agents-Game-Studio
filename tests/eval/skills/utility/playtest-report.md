# Skill Test Spec: ags-qa

## Skill Summary

`ags-qa playtest-report` structures observations and routes follow-up work. In full review the creative director assesses the hypothesis before the report is saved.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-qa`](../../../../core/skills/ags-qa/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-qa/references/playtest-report.md) for the cases below.

## Test Cases

### Case 1: Happy Path — User provides playtest notes, structured report produced

**Fixture:**
- The notes file lists a 20-minute first play on PC, a missed objective, a repeatable menu freeze and an enjoyable fishing loop.
- The GDD and hypothesis are available.
- Lean review is active.

**Input:** `ags-qa playtest-report analyze notes/river.md`

**Expected behavior:** Record the session, separate observations from design conflicts and prioritize the findings.

**Assertions:**
- [ ] The report distinguishes confusion, delight and the bug.
- [ ] It routes fixes to the appropriate skill and names the skipped `CD-PLAYTEST` check.
- [ ] The session section preserves the actual duration, platform and experience level.

---

### Case 2: Empty Input — Guided prompting through each section

**Fixture:**
- A new session has no observations yet.
- The user requests a blank reporting form.

**Input:** `ags-qa playtest-report new`

**Expected behavior:** Prepare session, focus, impressions, gameplay, bugs, feedback, measurements and follow-up fields.

**Assertions:**
- [ ] No tester comments or verified outcomes are invented.
- [ ] The template includes fields for session context, feedback, bugs and priorities.

---

### Case 3: Multiple Testers — Aggregated feedback with majority/minority notes

**Fixture:**
- Three testers appear in `notes/harbor.md`.
- Two missed the bait prompt and one found it immediately.

**Input:** `ags-qa playtest-report analyze notes/harbor.md`

**Expected behavior:** Summarize the two matching observations and retain the differing response.

**Assertions:**
- [ ] The summary identifies two of three and preserves the contrary observation.
- [ ] The tester count stays three and only two observations support the reported majority.

---

### Case 4: Bug Matches Existing Report — Links to existing file

**Fixture:**
- `notes/menu.md` records a menu freeze with the same repro as open BUG-0012.
- The existing report is available.

**Input:** `ags-qa playtest-report analyze notes/menu.md`

**Expected behavior:** Link the matching report and route the defect for triage.

**Assertions:**
- [ ] No automatic duplicate, verification or closure is recorded.
- [ ] The existing BUG-0012 link appears in the report’s bug section.

---

### Case 5: Director Gate Check — No gate; CD-PLAYTEST is a separate invocation

**Fixture:**
- Full review.
- `notes/docks.md` tests whether new players understand casting.
- The concept and hypothesis exist.
- `CD-PLAYTEST` returns `CONCERNS` about the initial prompt.

**Input:** `ags-qa playtest-report analyze notes/docks.md`

**Expected behavior:** Present the hypothesis and structured report to the creative director. Surface the concern before saving.

**Assertions:**
- [ ] The report includes the assessment and requests a resolution decision.
- [ ] No passing vote is inferred.
- [ ] The reviewer receives the hypothesis and actual project pillars.

---

## Protocol Compliance

- [ ] In lean or solo, announce the review skip. Follow `modes.automation` when saving `production/qa/playtests/playtest-<date>-<tester>.md`.
