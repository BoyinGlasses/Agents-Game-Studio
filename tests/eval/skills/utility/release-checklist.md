# Skill Test Spec: ags-release

## Skill Summary

`ags-release release-checklist` checks the candidate, code, assets, QA and selected certification track. A checklist is not a deployment decision.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-release`](../../../../core/skills/ags-release/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-release/references/release-checklist.md) for the cases below.

## Test Cases

### Case 1: Happy Path — All Sprint Stories Complete, QA Passed, RELEASE READY

**Fixture:**
- Polish-stage PC candidate v1.0.0 uses the Steam track.
- All stories are Complete.
- A clean build, verified source, asset inventory, CI, smoke, regression, soak and required approvals are present.
- No open S1/S2 issues exist.

**Input:** `ags-release release-checklist pc`

**Expected behavior:** Check the current candidate and evidence. Select PC hardware and Steam certification items. Present blockers, counts and sign-offs.

**Assertions:**
- [ ] A fully verified candidate earns `READY`.
- [ ] Save only the authorized `production/releases/release-checklist-v1.0.0.md`.
- [ ] The checklist includes observed build, QA, content and applicable Steam checks.

---

### Case 2: Open HIGH Severity Bugs — RELEASE BLOCKED

**Fixture:**
- Two open S2 defects affect the candidate.
- Neither has an approved exception.
- All stories are Complete.

**Input:** `ags-release release-checklist pc`

**Expected behavior:** Identify both defects and report the unmet quality gate.

**Assertions:**
- [ ] Both blockers appear and the status is `NOT READY`.
- [ ] The report names both open S2 defects and their unresolved release impact.

---

### Case 3: Changelog Not Generated — CONCERNS

**Fixture:**
- A release requires player communication.
- The version changelog is absent and no approved replacement is available.

**Input:** `ags-release release-checklist pc`

**Expected behavior:** Name the missing changelog and suggest `ags-release changelog`.

**Assertions:**
- [ ] The required item is never checked off or silently treated as ready.
- [ ] The handoff identifies the missing change history and preserves other verified checks.

---

### Case 4: Previous Release Checklist Exists — Delta From Last Release

**Fixture:**
- The prior report recorded a passing CI run.
- The current candidate has no test logs.

**Input:** `ags-release release-checklist pc`

**Expected behavior:** Check current inputs and distinguish the previous result from missing current evidence.

**Assertions:**
- [ ] Use `[?]` with the missing-input legend and `NOT ASSESSED`.
- [ ] No prior passing status is copied.
- [ ] The new report distinguishes current gaps from the previous candidate’s result.

---

### Case 5: Director Gate Check — No gate; release-checklist is an internal audit

**Fixture:**
- An internal build has `platform.cert_tier: none` and a known stage.
- The user requests the hardware checklist only.

**Input:** `ags-release release-checklist all`

**Expected behavior:** Include requested device checks and explicitly state the configured certification omission.

**Assertions:**
- [ ] No certification rows, stage gate, tag or deployment occurs.
- [ ] The output explains why certification is omitted while device checks still apply.

---

## Protocol Compliance

- [ ] Separate hardware selection from certification scope. Name absent evidence and current denominators.
- [ ] Confirm report persistence and leave execution to `ags-team release`.
