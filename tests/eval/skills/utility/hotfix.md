# Skill Test Spec: ags-release

## Skill Summary

`ags-release hotfix` handles explicit emergency requests with rollback, minimal edits, parallel reviews, QA re-entry and separate deployment authorization.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-release`](../../../../core/skills/ags-release/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-release/references/hotfix.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Critical crash bug fixed, smoke check passes

**Fixture:**
- A reproducible S2 arena crash affects release v1.2.0.
- The user confirms severity, incident record, branch base and scoped fix.
- Targeted tests, verification, all three sign-offs and required smoke pass.
- The user approves deployment.
- The release and development histories both contain the fix.

**Input:** `ags-release hotfix arena-entry crash`

**Expected behavior:** Record the rollback plan, trace the root cause and present the minimal fix. Obtain pre-edit approval. Test, collect parallel sign-offs and confirm the QA gate before seeking deployment authorization.

**Assertions:**
- [ ] Approval covers the proposed source and regression-test changes together.
- [ ] Verify both backports before claiming success.
- [ ] Route post-deploy verification to `ags-bugs verify`.
- [ ] The minimal fix follows the confirmed branch decision and precedes the fresh test result.
- [ ] Merging or deploying waits for explicit approval independent of the fix decision.

---

### Case 2: Smoke Check Fails — HOTFIX BLOCKED

**Fixture:**
- The approved arena change passed targeted tests.
- QA re-entry requires smoke, which reports a health clamp regression.

**Input:** `ags-release hotfix arena-entry crash`

**Expected behavior:** Surface the specific failure. Halt deployment and plan a repeat of the affected gate.

**Assertions:**
- [ ] No merge, tag or deployment.
- [ ] The report explains why the hotfix is `BLOCKED`.
- [ ] The failed health clamp check appears in the incident record.

---

### Case 3: Fix to Already-Released Build — Version tag noted, patch bump prompted

**Fixture:**
- A confirmed hotfix targets released v1.2.0.
- Tests and approvals are complete.
- The user selects merge to development only.
- Release still lacks the patch.

**Input:** `ags-release hotfix v1.2.0 arena-entry`

**Expected behavior:** Confirm the base and proposed version change. Respect the development-only decision and inspect both branch histories.

**Assertions:**
- [ ] No release tag or deploy occurs.
- [ ] `Backport: NOT VERIFIED` identifies the missing release patch.
- [ ] The release branch is named as missing the fix.

---

### Case 4: No Repro Steps — Skill Asks Before Applying Fix

**Fixture:**
- The only report is “something is broken on level 3”.
- Severity, repro steps and affected system are unknown.

**Input:** `ags-release hotfix level-3`

**Expected behavior:** Ask for impact and reproduction details before confirming severity or proposing a fix.

**Assertions:**
- [ ] No speculative source changes or emergency release occur.
- [ ] Severity, affected system and reproducible steps are requested before a branch or edit.

---

### Case 5: Director Gate Check — No gate; hotfixes are time-critical

**Fixture:**
- An S2 loading fix is approved.
- `modes.automation: autonomous`.
- The three reviewers approve, but the required smoke runner is missing and no alternate execution is confirmed.

**Input:** `ags-release hotfix loading`

**Expected behavior:** Keep QA unmet. Seek execution evidence or escalate the unverified emergency decision explicitly to the producer.

**Assertions:**
- [ ] No phase gate replaces QA.
- [ ] `NOT ASSESSED` stays visible.
- [ ] Neither a review vote nor automation authorizes a merge, tag or deployment.
- [ ] No normal QA success is recorded for missing execution.

---

## Protocol Compliance

- [ ] Confirm severity, rollback, scope and outward actions at the prescribed decisions. No routine file prompts follow scoped approval.
- [ ] Preserve failed and unverified results. Never infer a backport from a branch name.
