# Skill Test Spec: ags-plan

## Skill Summary

`ags-plan retro` summarizes actual delivery and follow-up actions with explicit data gaps.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-plan`](../../../../core/skills/ags-plan/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-plan/references/retrospective.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Sprint with mixed outcomes

**Fixture:**
- Sprint-005 planned five stories.
- The status file and history show three completed, one blocked and one carried over.
- The user approves the report.

**Input:** `ags-plan retro sprint-005`

**Expected behavior:** Compare planned and delivered work. Relate blockers and carryover to concrete next actions.

**Assertions:**
- [ ] The report identifies three completed of five and gives owners for agreed actions.
- [ ] The report covers successes, setbacks and an action tied to the blocker.

---

### Case 2: No Sprint Data — Manual input fallback

**Fixture:**
- Sprint-009 has no local data.
- The user declines manual entry.

**Input:** `ags-plan retro sprint-009`

**Expected behavior:** Identify the missing sources and offer manual entry. Respect the refusal.

**Assertions:**
- [ ] Return `NOT ASSESSED — NO DATA`.
- [ ] Do not manufacture velocity or achievements.
- [ ] The user is offered manual entry before the insufficient-input exit.

---

### Case 3: Prior Retrospective Exists — Offer to append or replace

**Fixture:**
- A dated sprint-005 retrospective exists.
- The user chooses a fresh report based on updated sprint evidence.

**Input:** `ags-plan retro sprint-005`

**Expected behavior:** Offer an update or a fresh document. Preserve the old file with a dated archive suffix before saving a replacement.

**Assertions:**
- [ ] The existing report is recoverable.
- [ ] No silent overwrite occurs.
- [ ] The archive step precedes the replacement write.

---

### Case 4: Edge Case — Unresolved action items from previous retrospective

**Fixture:**
- The previous retrospective lists two unfinished actions.
- Sprint-005 evidence resolves only one.

**Input:** `ags-plan retro sprint-005`

**Expected behavior:** Show both actions and distinguish completed from outstanding follow-up.

**Assertions:**
- [ ] Only the verified action is closed.
- [ ] The open item retains its owner.
- [ ] The uncompleted action is distinguishable from new actions.

---

### Case 5: Gate Compliance — No gate invoked in any mode

**Fixture:**
- Full review.
- The sprint and status file are readable but the code root is unresolved.

**Input:** `ags-plan retro sprint-005`

**Expected behavior:** Report available sprint data and mark code-health checks unassessed.

**Assertions:**
- [ ] No director gate or unsupported code-health finding appears.
- [ ] The source gap is `NOT ASSESSED`. Verified sprint observations remain available.

---

## Protocol Compliance

- [ ] Confirm retrospective scope and persistence. Give each unavailable section a reason.
