# Skill Test Spec: ags-release

## Skill Summary

`ags-release launch-checklist` checks launch operations, product readiness and external evidence without deploying.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-release`](../../../../core/skills/ags-release/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-release/references/launch-checklist.md) for the cases below.

## Test Cases

### Case 1: Happy Path — All Checklist Items Verified, LAUNCH READY

**Fixture:**
- The scheduled PC launch uses Steam.
- The candidate, CI logs, source tree, asset inventory, eight-hour soak and department sign-offs are current.
- All mandatory items have positive evidence.

**Input:** `ags-release launch-checklist 2026-12-20`

**Expected behavior:** Review the current build and all applicable departments. Present counts and any conditions before confirming the dated report.

**Assertions:**
- [ ] Declare `READY` only for verified scope.
- [ ] Save to `production/releases/launch-checklist-<date>.md` when approved.
- [ ] The summary includes QA, store, legal, operations and department sign-offs.

---

### Case 2: Platform Certification Not Submitted — LAUNCH BLOCKED

**Fixture:**
- The console certification track requires a submission.
- The producer confirms it has not been submitted.

**Input:** `ags-release launch-checklist 2026-12-20`

**Expected behavior:** Identify the unmet submission as a blocker.

**Assertions:**
- [ ] The launch is `NOT READY`.
- [ ] No inferred external approval occurs.
- [ ] The omitted console submission is identified as the blocking item.

---

### Case 3: Manual Check Required — CONCERNS Verdict

**Fixture:**
- The only outstanding check is an unconfirmed storefront install on a fresh account.
- No receipt exists.

**Input:** `ags-release launch-checklist 2026-12-20`

**Expected behavior:** Request confirmation and identify the missing evidence.

**Assertions:**
- [ ] Use `[?]` and `NOT ASSESSED`.
- [ ] A missing result is neither a verified failure nor a pass.
- [ ] The action describes how to verify the outstanding install.

---

### Case 4: Previous Checklist Exists — Delta Comparison

**Fixture:**
- An earlier report flagged untranslated labels.
- The new release evidence confirms the corrections but lacks current CI logs.

**Input:** `ags-release launch-checklist 2026-12-20`

**Expected behavior:** Show the confirmed change and missing CI evidence separately.

**Assertions:**
- [ ] A resolved item cannot clear the new evidence gap.
- [ ] No clean readiness claim appears.
- [ ] The previous locale issue and new CI gap appear separately.

---

### Case 5: Director Gate Check — No gate; launch-checklist is an audit utility

**Fixture:**
- The user requests a dry run for a configured PC game with a release plan and test results.

**Input:** `ags-release launch-checklist dry-run`

**Expected behavior:** Present the available evidence and remaining checks inline.

**Assertions:**
- [ ] No file, sign-off, stage transition or external action occurs.
- [ ] The inline report still identifies its checked scope and evidence.

---

## Protocol Compliance

- [ ] Never infer a clean certification result from an unset target. Distinguish `READY`, `NOT READY`, `CONDITIONAL` and `NOT ASSESSED`.
