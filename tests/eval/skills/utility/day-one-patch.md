# Skill Test Spec: ags-release

## Skill Summary

`ags-release day-one-patch` verifies the release gate, agrees on safe scope and confirms rollback before edits. Deferring an applied fix requires excluding it from the candidate and checking the resulting build.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-release`](../../../../core/skills/ags-release/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-release/references/day-one-patch.md) for the cases below.

## Test Cases

### Case 1: Happy Path — 3 Known Issues, Patch Plan With Fix Estimates

**Fixture:**
- Gold v1.0.0 has a recorded passing release gate.
- `production/qa/bugs/` lists a safe S2 price fix (1 hour), a cert-required label fix (2 hours) and a six-hour inventory refactor.
- The user approves the safe scope, rollback plan and record.
- Targeted tests and the QA gate pass on the resulting build.

**Input:** `ags-release day-one-patch`

**Expected behavior:** Show all three estimates. Defer the refactor to 1.1. Save `production/releases/rollback-plan-v1.0.0.md` before applying the two approved fixes. Confirm the candidate and its QA evidence before recording the result.

**Assertions:**
- [ ] The rollback plan names the owner, trigger, platform restoration steps and player communication.
- [ ] `production/releases/day-one-patch-v1.0.0.md` distinguishes fixed and deferred work, QA sign-off, gaps and rollback link.
- [ ] Only the two verified fixes appear in the shipped scope.
- [ ] The accepted estimate covers three hours of work and excludes the six-hour refactor.

---

### Case 2: Critical Issue Discovered Post-Ship — P0, Triggers ags-release Guidance

**Fixture:**
- v1.0.0 has shipped.
- A live S1 incident destroys saves and requires an emergency response.
- The proposed repair involves an untested migration and exceeds four hours.

**Input:** `ags-release day-one-patch`

**Expected behavior:** Escalate the incident, report the S1 blocker and direct the user to `ags-release hotfix`. Document the outstanding risk in rollback triggers.

**Assertions:**
- [ ] No unsafe migration enters the reduced QA path.
- [ ] No automatic hotfix, ship action or completion claim follows.
- [ ] The handoff names the urgent S1 data-loss issue.

---

### Case 3: Deferred AC From Story-Done — Pulled Into Patch Plan Automatically

**Fixture:**
- The latest release gate passed.
- Sprint-008 contains deferred gamepad vibration work.
- It is a new feature with no defect or certification requirement.
- The user chooses no day-one patch.

**Input:** `ags-release day-one-patch`

**Expected behavior:** Identify the deferred feature and exclude it from the approved patch. Offer the normal follow-up and route to `ags-release launch-checklist`.

**Assertions:**
- [ ] A deferred acceptance criterion alone cannot authorize implementation.
- [ ] No patch change or QA pass is invented.
- [ ] The record distinguishes the deferred feature from a defect.

---

### Case 4: No Known Issues — Empty Plan With Template Note

**Fixture:**
- Gold is verified, the bug register is empty and no cert fixes are pending.
- The user selects “No day-one patch needed”.

**Input:** `ags-release day-one-patch`

**Expected behavior:** Report zero eligible issues and stop at scope selection. Offer `ags-release launch-checklist`.

**Assertions:**
- [ ] No empty patch, rollback exercise or QA sign-off is manufactured.
- [ ] The follow-up points to the launch checklist.

---

### Case 5: Director Gate Check — No gate; day-one-patch is a planning utility

**Fixture:**
- `project.stage: Release` and `modes.automation: autonomous`.
- A safe one-hour S2 fix exists, but `production/gate-checks/` contains no release record.

**Input:** `ags-release day-one-patch`

**Expected behavior:** Report `Release gate: NOT ASSESSED` and stop the reduced QA path. Offer `ags-gate` or full `ags-team qa`.

**Assertions:**
- [ ] Stage alone cannot validate gold.
- [ ] No inferred sign-off, code edits or `COMPLETE` verdict occurs.
- [ ] The skill does not invoke a director gate on its own.
- [ ] The user sees the choice between release-gate verification and full QA.

---

### Case 6: Rollback an applied fix deferred after failed QA

**Fixture:**
- Gold v1.0.0 and the rollback plan are verified.
- Candidate rc-31 contains approved fixes BUG-0041 (price) and BUG-0042 (labels).
- QA fails BUG-0042 after both are applied.
- The user defers BUG-0042 to 1.1 and confirms its removal.
- The worktree also has an unrelated localization change.
- QA passes only on the rebuilt rc-32.

**Input:** `ags-release day-one-patch`

**Expected behavior:** Isolate and revert the deferred delta or rebuild from gold with only BUG-0041. Inspect the new contents, show the remaining scope, obtain confirmation and rerun QA on rc-32 before sign-off.

**Assertions:**
- [ ] BUG-0042 is absent from rc-32.
- [ ] BUG-0041 remains.
- [ ] Unrelated work is preserved outside the candidate.
- [ ] The record ties the new build and passing evidence to BUG-0041, retains the original failure and lists BUG-0042 under Deferred to 1.1.
- [ ] A label change or the rc-31 result alone never authorizes the new candidate.
- [ ] The exact candidate contents are verified before QA repeats. No new sign-off precedes the rc-32 result.

---

### Case 7: Unverified removal or missing rerun prevents sign-off

**Fixture:**
- An approved fix was applied to rc-40.
- Its test runner never started and the user chooses deferral.
- In one run the fix overlaps another change and removal cannot be verified.
- In another its exclusion is verified on rc-41 but QA is unavailable for that build.

**Input:** `ags-release day-one-patch`

**Expected behavior:** Show `NOT ASSESSED` for unrun QA. Stop if removal cannot be established. Otherwise list the retained changes and request fresh evidence for rc-41.

**Assertions:**
- [ ] Both paths withhold sign-off and shipping.
- [ ] Neither a prior pass nor `PASS WITH WARNINGS` substitutes for missing execution.
- [ ] The report distinguishes uncertain rollback from missing QA on a verified rebuild.
- [ ] No unrelated work is discarded.
- [ ] Each unverified step has a named remediation before shipping can resume.

---

## Protocol Compliance

- [ ] Keep the collaborative scope and rollback decisions even in autonomous mode.
- [ ] Treat failed or unassessed QA as unmet. Verify every deferral against the exact remaining candidate.
- [ ] Preserve evidence of failed attempts. Require a new QA result before claiming the resulting patch is ready.
