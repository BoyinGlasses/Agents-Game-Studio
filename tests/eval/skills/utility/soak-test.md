# Skill Test Spec: ags-qa

## Skill Summary

`ags-qa soak-test` creates a timed protocol. A human supplies the observations needed for an endurance verdict.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-qa`](../../../../core/skills/ags-qa/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-qa/references/soak-test.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Online gameplay feature, 2-hour soak protocol

**Fixture:**
- The configured online lobby needs a two-hour session.
- No player has started it.
- The memory monitor and frame budget are described in project settings.

**Input:** `ags-qa soak-test 2h all`

**Expected behavior:** Prepare the lobby plan at T+0 and twenty-minute intervals through T+120. Record units exactly as displayed.

**Assertions:**
- [ ] The approved protocol names the build and expected checkpoints.
- [ ] The unexecuted soak remains `NOT ASSESSED`.
- [ ] The protocol covers the lobby’s connection stability alongside memory and frame time.

---

### Case 2: No Target Defined — Prompts for system, duration, and conditions

**Fixture:**
- The project describes a fishing loop.
- No explicit duration, focus or observations are supplied.

**Input:** `ags-qa soak-test`

**Expected behavior:** Identify the target loop, explain the default one-hour duration and all-area focus, and ask for missing context.

**Assertions:**
- [ ] No observations or passing endurance verdict are invented.
- [ ] The proposed defaults identify duration, observation scope and target activity.

---

### Case 3: Previous Soak Test Exists — Offers to extend or add conditions

**Fixture:**
- A previous two-hour session is available.
- The user wants a new four-hour memory run.
- No new measurements exist.

**Input:** `ags-qa soak-test 4h memory`

**Expected behavior:** Use the prior report as context. Plan a new baseline and checkpoints ending at T+240.

**Assertions:**
- [ ] Preserve the earlier report.
- [ ] No old measurement substitutes for the new run.
- [ ] The protocol spans four hours and uses the new T+0 measurement.

---

### Case 4: Mobile Target Platform — Memory-specific checkpoints added

**Fixture:**
- A mobile build has an instrumented memory monitor.
- The user plans a 30-minute test with suspend and resume.

**Input:** `ags-qa soak-test 30m memory`

**Expected behavior:** Include T+0, T+10, T+20 and T+30 observations and the planned transition.

**Assertions:**
- [ ] Compare measured deltas to T+0.
- [ ] Do not assume an undocumented monitor unit.
- [ ] The mobile protocol includes suspend and resume at named checkpoints.

---

### Case 5: Director Gate Check — No gate; soak-test is a planning utility

**Fixture:**
- A one-hour stability soak crashed during gameplay at T+20.
- The tester reports the exact crashing action.

**Input:** `ags-qa soak-test 1h stability`

**Expected behavior:** Record the crash and missed checkpoints. Route the confirmed failure for bug reporting and a smoke rerun.

**Assertions:**
- [ ] The crash yields `FAIL` despite the shortened run.
- [ ] No director gate is required.
- [ ] The failure record identifies T+20 and the missed later checkpoints.

---

## Protocol Compliance

- [ ] Use `production/qa/soak-test-<date>-<duration>.md`. A plan without execution is `NOT ASSESSED`.
