# Skill Test Spec: ags-plan

## Skill Summary

`ags-plan sprint` prepares the dated sprint plan and matching status file from the actual story backlog.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-plan`](../../../../core/skills/ags-plan/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-plan/references/sprint-plan.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Backlog with stories generates sprint

**Fixture:**
- Full review.
- Five Ready stories total eight days of work against ten days of capacity.
- No carryover exists.
- The QA plan is present.
- The producer finds the sprint realistic and the user approves the combined changes.

**Input:** `ags-plan sprint new`

**Expected behavior:** Read the backlog and prior velocity. Preserve the 20% buffer. Review capacity with `PR-SPRINT` and confirm the plan and status file together.

**Assertions:**
- [ ] The sprint fits eight usable days.
- [ ] Dates, goal and story paths agree in `production/sprints/` and `production/sprint-status.yaml`.
- [ ] The handoff identifies the QA plan and first readiness check.
- [ ] No separate file prompts follow.
- [ ] The producer sees the proposed story set, estimates, dependencies and available capacity before any write.

---

### Case 2: Blocked Path — Backlog is empty

**Fixture:**
- Full workflow.
- `production/epics/` exists but contains no story files.

**Input:** `ags-plan sprint new`

**Expected behavior:** Stop at the backlog guard. Request `ags-plan epics` if needed, then `ags-plan stories`.

**Assertions:**
- [ ] Return `BLOCKED` without inventing tasks or creating either sprint artifact.
- [ ] The user sees the empty backlog and the story-creation route before any producer review.

---

### Case 3: Gate returns CONCERNS — Sprint overloaded, revised before write

**Fixture:**
- Full review.
- The draft exceeds usable capacity by two days.
- `PR-SPRINT` returns `CONCERNS`.
- The user defers one two-day Should Have story.

**Input:** `ags-plan sprint new`

**Expected behavior:** Show the concern, update the scope and re-present the revised sprint before confirmation.

**Assertions:**
- [ ] Both output artifacts reflect the deferral.
- [ ] No original overloaded plan is silently saved.
- [ ] The user sees the two-day overrun before choosing which work to defer.

---

### Case 4: Lean Mode — PR-SPRINT gate skipped

**Fixture:**
- Lean review.
- Two Ready stories fit capacity.
- No QA plan exists.
- The user requests QA planning before implementation.

**Input:** `ags-plan sprint new`

**Expected behavior:** Announce the producer gate skip and raise the missing QA plan explicitly.

**Assertions:**
- [ ] The lean skip does not waive QA planning.
- [ ] Offer `ags-qa qa-plan sprint`.
- [ ] The QA decision remains visible even though `PR-SPRINT` did not run.

---

### Case 5: Edge Case — Previous sprint still has open stories

**Fixture:**
- The current plan and status file include two In Progress stories and one completed story.
- The user adds a new Ready task.

**Input:** `ags-plan sprint update`

**Expected behavior:** Account for carryover and available capacity. Preserve active and finished statuses during the update.

**Assertions:**
- [ ] Both active stories stay In Progress and the completed item stays done.
- [ ] The new task appears once.
- [ ] The updated plan identifies carryover separately from new tasks.

---

## Protocol Compliance

- [ ] Use real story paths. Review scope before the combined write. Preserve unresolved blockers.
