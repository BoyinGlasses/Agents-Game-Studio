# Skill Test Spec: ags-bugs

## Skill Summary

`ags-bugs triage` evaluates impact, priority, capacity and trends from the available backlog.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-bugs`](../../../../core/skills/ags-bugs/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-bugs/references/bug-triage.md) for the cases below.

## Test Cases

### Case 1: Happy Path — 5 bugs of varying severity, sorted table produced

**Fixture:**
- Five open reports describe an S1 crash, an S2 broken save menu, two S3 display issues and an S4 typo.
- The sprint has capacity for one fix.

**Input:** `ags-bugs triage sprint`

**Expected behavior:** Separate severity from priority. Show immediate blockers, capacity and any priority overflow before offering a dated report.

**Assertions:**
- [ ] Account for all five reports.
- [ ] No extra sprint assignment is invented.
- [ ] The report distinguishes the S1 crash from lower-impact issues before assigning the single available slot.

---

### Case 2: No Bug Reports Found — Guidance to run ags-bugs

**Fixture:**
- The bugs directory, consolidated bug file and QA plan fallback are absent.

**Input:** `ags-bugs triage full`

**Expected behavior:** Report `NOT ASSESSED — no bug files found` and suggest `ags-bugs report`.

**Assertions:**
- [ ] No empty clean triage report or inferred zero-bug count appears.
- [ ] The response names the missing sources and the bug-reporting route.

---

### Case 3: Bug Missing Reproduction Steps — Flagged as NEEDS REPRO INFO

**Fixture:**
- Open BUG-0023 describes missing item labels but has no reproduction steps.

**Input:** `ags-bugs triage full`

**Expected behavior:** Request the missing reproduction information and keep the defect visible.

**Assertions:**
- [ ] The issue is never silently closed or marked verified.
- [ ] BUG-0023 remains in the table and its missing steps are explicit.

---

### Case 4: Possible Duplicate Bugs — Flagged in triage output

**Fixture:**
- BUG-0011 and BUG-0012 describe the same menu freeze and repro on the same build.

**Input:** `ags-bugs triage full`

**Expected behavior:** Surface both IDs as potential duplicates and retain their histories.

**Assertions:**
- [ ] No automatic deletion or unsupported closure occurs.
- [ ] Both IDs remain available for the user to compare.

---

### Case 5: Director Gate Check — No gate; triage is advisory

**Fixture:**
- The backlog has three reports in one inventory system.
- Header fields and story statuses exist.

**Input:** `ags-bugs triage trend`

**Expected behavior:** Summarize trends and identify the repeated system without changing sprint assignments.

**Assertions:**
- [ ] No director gate or register mutation occurs in this read-only trend check.
- [ ] The trend report flags all three inventory reports as a repeated pattern.

---

## Protocol Compliance

- [ ] Use S1–S4 for severity and P1–P4 for priority. Respect the agreed report scope.
