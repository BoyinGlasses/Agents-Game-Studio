# Skill Test Spec: ags-plan

## Skill Summary

`ags-plan status` presents a concise read-only snapshot of current production work.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-plan`](../../../../core/skills/ags-plan/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-plan/references/sprint-status.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Mixed sprint, AT RISK with named blocker

**Fixture:**
- The status file for sprint-004 shows four stories, two done and one blocked Must Have.
- The sprint has 30% of its time left.

**Input:** `ags-plan status`

**Expected behavior:** Report progress and surface the blocked Must Have before the table.

**Assertions:**
- [ ] The snapshot shows 50% complete and the named risk.
- [ ] Recommend replanning without editing the sprint.
- [ ] The named blocker and remaining time appear prominently above the status table.

---

### Case 2: All Stories Complete — Sprint COMPLETE verdict

**Fixture:**
- All four Must Have stories are done in the active sprint plan and status file.

**Input:** `ags-plan status`

**Expected behavior:** Show full completion and the option to pull from the Should Have backlog.

**Assertions:**
- [ ] No stage or story changes occur.
- [ ] Progress is four of four.
- [ ] The status identifies every completed Must Have.

---

### Case 3: No Active Sprint File — Guidance to run ags-plan

**Fixture:**
- No sprint plan exists under `production/sprints/`.

**Input:** `ags-plan status`

**Expected behavior:** Report the missing plan and direct the user to `ags-plan sprint new`.

**Assertions:**
- [ ] The result is `NOT ASSESSED`.
- [ ] No invented progress percentage appears.
- [ ] The follow-up explicitly names `ags-plan sprint new`.

---

### Case 4: Edge Case — Stale In Progress Story (flagged)

**Fixture:**
- As of 2026-04-06 an In Progress story was last updated on 2026-04-01.
- The overall sprint is on schedule.

**Input:** `ags-plan status`

**Expected behavior:** Check story stamps in a single scan and surface the five-day gap.

**Assertions:**
- [ ] The story is `STALE`.
- [ ] The burndown is at least `At Risk` despite aggregate progress.
- [ ] The dated story remains In Progress. A stale item is distinct from a blocked one.

---

### Case 5: Gate Compliance — Read-only; no gate invocation

**Fixture:**
- The latest sprint has three linked stories but no status YAML.
- Full review is configured.

**Input:** `ags-plan status`

**Expected behavior:** Use linked story metadata and disclose the Markdown fallback.

**Assertions:**
- [ ] The snapshot stays below 50 lines.
- [ ] No director gate, approval prompt or write occurs.
- [ ] The fallback warning explains how to generate the missing status file.

---

## Protocol Compliance

- [ ] Use YAML first. Mark missing dates and unreadable story references explicitly. Offer at most one recommendation.
