# Skill Test Spec: ags-ideate

## Skill Summary

`ags-ideate prototype` checks one falsifiable assumption with a throwaway build. A spike answers a bounded technical question.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-ideate`](../../../../core/skills/ags-ideate/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-ideate/references/prototype.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Mechanic concept prototyped, findings documented

**Fixture:**
- A grapple hook concept tests whether players can cross a gap by the third attempt.
- The user approves an engine prototype.
- Four of five testers succeed and explain the controls unaided.

**Input:** `ags-ideate prototype grapple-hook`

**Expected behavior:** Record the hypothesis, narrow scope and observed results. Confirm the report in the prototype directory and update the index.

**Assertions:**
- [ ] The report cites the observed four of five result.
- [ ] No production imports or automatic stage advance occur.
- [ ] The prototype index links to the experiment’s `REPORT.md`.

---

### Case 2: Prototype Already Exists — Offers Extend, Replace, or Archive

**Fixture:**
- `prototypes/grapple-hook-concept/` has an earlier report and `PIVOT-NOTE.md` about release timing.
- No replacement is approved.

**Input:** `ags-ideate prototype grapple-hook`

**Expected behavior:** Review the prior hypothesis and proposed timing change. Ask how to proceed while preserving existing work.

**Assertions:**
- [ ] The new hypothesis reflects the pivot.
- [ ] No silent overwrite occurs.
- [ ] The existing pivot note and earlier report remain available.

---

### Case 3: Prototype Validates Mechanic — Recommends Proceeding to Production

**Fixture:**
- Five testers independently complete the intended grapple crossing within the agreed three attempts.
- The user confirms the debrief and report.

**Input:** `ags-ideate prototype grapple-hook`

**Expected behavior:** Record evidence for `PROCEED` and offer the design and review handoff.

**Assertions:**
- [ ] No prototype code is promoted into production.
- [ ] The result identifies the verified hypothesis.
- [ ] The follow-up routes the confirmed mechanic to design review and GDD planning.

---

### Case 4: Prototype Reveals Mechanic is Unworkable — PROTOTYPE ABANDONED

**Fixture:**
- The procedural dialogue concept remains confusing after three pivots and requires developer explanation.
- No tester retries.
- The user confirms termination.

**Input:** `ags-ideate prototype procedural-dialogue`

**Expected behavior:** Run the termination checklist and document the observed reasons before recording the outcome.

**Assertions:**
- [ ] The decision is `KILL`.
- [ ] Record lessons in `prototypes/GRAVEYARD.md` after confirmation.
- [ ] The report explains the failed assumption and what to try next.

---

### Case 5: Director Gate Check — No gate; prototypes are validation artifacts

**Fixture:**
- An approved four-hour spike tests whether wall-jump input can be buffered for 100 ms.
- The engine demonstration confirms that timing.

**Input:** `ags-ideate prototype --spike wall-jump`

**Expected behavior:** Record the technical question, result and next action in the spike note.

**Assertions:**
- [ ] No `CD-PLAYTEST` or concept verdict applies to the spike.
- [ ] The result stays separate from production approval.
- [ ] The technical question and measured result appear in `SPIKE-NOTE.md`.

---

### Case 6: Vertical slice — proposed KILL falls short of confirmation

**Fixture:** The debrief or director proposes `KILL`. Only one checklist item applies. The user chooses `PIVOT`.

**Input:** `ags-ideate vertical-slice`

**Assertions:**
- [ ] No unconfirmed `KILL` reaches `REPORT.md`, `prototypes/index.md` or `prototypes/GRAVEYARD.md`.
- [ ] The confirmed report recommendation and its single index row both say `PIVOT`. Follow the pivot branch.
- [ ] On a later correction, update the same report and row before following the revised branch.

---

## Protocol Compliance

- [ ] An unplayed concept prototype remains `NOT ASSESSED`. Preserve observed evidence and keep prototype work isolated.
