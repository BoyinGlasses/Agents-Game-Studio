# Skill Test Spec: ags-team

## Skill Summary

`ags-team qa` resolves the sprint, reads the latest smoke verdict in Phase 2, plans tests, collects execution evidence and reports sign-off. Read-only reviewers return findings to the writer.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-team`](../../../../core/skills/ags-team/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-team/references/team-qa.md) for the cases below.

## Test Cases

### Case 1: Happy Path — All stories pass manual QA, APPROVED verdict

**Fixture:**
- `team.size: studio`.
- Sprint-03 lists Logic, Integration and two Visual/Feel stories.
- A current `production/qa/smoke-2026-12-12.md` reports `PASS`.
- The user approves the plan and case groups.
- Automated results, manual checks, retained PNGs, media hash and required sign-offs are all current.
- No open bugs remain.

**Input:** `ags-team qa sprint-03`

**Expected behavior:** Announce active roles. Reuse the smoke report. Map each story to automated or manual coverage. Delegate the two manual case files to `test-engineer` in parallel. Capture outcomes and obtain QA sign-off before confirming report persistence.

**Assertions:**
- [ ] All four stories have linked execution evidence.
- [ ] Parallel writers use separate paths under `production/qa/test-cases/`.
- [ ] The plan and sign-off are separate decisions.
- [ ] No repeated file prompts occur within approved work.
- [ ] Only verified results permit `APPROVED` in `production/qa/qa-signoff-sprint-03-<date>.md`.
- [ ] The scope count and stage precede the strategy table.
- [ ] The smoke result comes from the latest report without re-interviewing the user.
- [ ] Only observed approvals are checked in each media record.
- [ ] The next step offers `ags-gate` without invoking it.

---

### Case 2: Smoke Check Fail — QA cycle stops at Phase 4

**Fixture:**
- Sprint-04 lists three stories.
- The newest smoke report records two failures, a launch crash and broken navigation.
- An older report passed.

**Input:** `ags-team qa sprint-04`

**Expected behavior:** Adopt the most recent `FAIL` at the Phase 2 strategy check. List both blockers and stop before Phase 4.

**Assertions:**
- [ ] No repeat interview, case execution or approval follows.
- [ ] Request repairs and `ags-qa smoke-check` before rerunning `ags-team qa sprint-04`.
- [ ] Both failures appear by name and the newer verdict takes precedence.
- [ ] No new sign-off is written and any existing plan is preserved.

---

### Case 3: Bug Found — Visual/Feel story fails manual QA, bug report filed

**Fixture:**
- A sprint-05 Logic test passed.
- The other story, Visual/Feel, fails its timing check with an S2 animation regression.
- Both executions are documented.
- The current smoke report passed.
- No other bug exists.

**Input:** `ags-team qa sprint-05`

**Expected behavior:** Record the actual result and delegate the bug to `test-engineer`. Keep the open S2 issue visible in the sign-off report.

**Assertions:**
- [ ] The report links `production/qa/bugs/BUG-001-animation-speed-jitter.md` with repro steps and severity.
- [ ] The sign-off verdict is `NOT APPROVED`.
- [ ] Failed evidence never receives a checked approval row.
- [ ] The sign-off table links the issue, affected story, S2 severity and Open status.
- [ ] The failed result includes the observed timing and a reproducible description.
- [ ] The handoff identifies `ags-team qa` for a rerun.

---

### Case 4: No Argument — Skill infers active sprint or asks user

**Fixture:**
- In the first workspace both `production/session-state/active.md` and `production/sprint-status.yaml` identify sprint-06 with two stories.
- In the second neither file exists.
- No target argument follows the QA sub-mode.

**Input:** `ags-team qa`

**Expected behavior:** Resolve sprint-06 and report its scope before strategy. In the second workspace ask which sprint or feature to assess.

**Assertions:**
- [ ] The first run names the inferred sprint and count.
- [ ] The second invents no default or results.
- [ ] The inferred scope names both session and sprint state as sources.

---

### Case 5: Mixed Results — Some PASS, one FAIL with S1 bug, one BLOCKED

**Fixture:**
- Sprint-07 has a passing smoke report.
- Story A passes automated checks.
- B passes with notes.
- C crashes with an S1 bug.
- D is blocked on an unfinished integration and has no execution evidence.

**Input:** `ags-team qa sprint-07`

**Expected behavior:** Record all four outcomes. File the S1 bug and retain it as a hard blocker. Identify D in the missing-evidence check before evaluating passing rules.

**Assertions:**
- [ ] The partial report includes one pass, one pass with notes, one failure and one blocked story.
- [ ] Sign-off remains `NOT ASSESSED — NO EVIDENCE` for D.
- [ ] The S1 finding remains visible and prevents advancement.
- [ ] The summary retains one pass with notes separately from ordinary passes.
- [ ] The crash is linked to an open S1 incident.
- [ ] Neither a missing outcome nor a known failure permits advancement.

---

### Case 6: Absent smoke report permits planning only with an explicit gap

**Fixture:**
- Sprint-08 has two otherwise testable UI stories.
- No `production/qa/smoke-*.md` exists.
- The user wants a plan but supplies no execution evidence.

**Input:** `ags-team qa sprint-08`

**Expected behavior:** Report `UNKNOWN (no report found)` and recommend `ags-qa smoke-check sprint`. Explain the entry criteria before planning.

**Assertions:**
- [ ] No manual outcome or sign-off is invented.
- [ ] Unresolved smoke and missing evidence prevent a clean approval.

---

## Protocol Compliance

- [ ] Read the latest smoke report before execution. Preserve failed and unverified results.
- [ ] Classify Logic, Integration, Visual/Feel, UI, Asset, Audio and Config/Data independently.
- [ ] Use the configured roster and disclose omissions. Keep unverified sign-off rows unchecked.
