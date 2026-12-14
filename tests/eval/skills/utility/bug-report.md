# Skill Test Spec: ags-bugs

## Skill Summary

`ags-bugs report` documents symptoms, reproduction, impact and affected systems in `production/qa/bugs/`.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-bugs`](../../../../core/skills/ags-bugs/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-bugs/references/bug-report.md) for the cases below.

## Test Cases

### Case 1: Happy Path — User describes a crash, full report produced

**Fixture:**
- The register is empty.
- In build rc-3 entering the boss arena always crashes before play resumes.
- The tester expects the arena to load.
- The user approves the report.

**Input:** `ags-bugs report Crash on entering the boss arena`

**Expected behavior:** Confirm the reproduction, build, expected result and observed crash. Draft a numbered incident with distinct severity and priority.

**Assertions:**
- [ ] The first report is `production/qa/bugs/BUG-0001.md`.
- [ ] It identifies S1 impact and Open status.
- [ ] No automatic code change follows filing.
- [ ] The report distinguishes the expected arena load from the reproducible crash.

---

### Case 2: Minimal Input — Skill asks follow-up questions for missing fields

**Fixture:**
- The tester can provide the platform and steps when asked but has supplied no build number or expected behavior.

**Input:** `ags-bugs report Sometimes the audio cuts out`

**Expected behavior:** Ask targeted questions about trigger, frequency, expected behavior and build.

**Assertions:**
- [ ] Unknown details never become verified reproduction steps.
- [ ] The draft is presented before the collaborative save decision.
- [ ] The user sees the missing build and trigger questions before persistence.

---

### Case 3: Possible Duplicate — Offers to link rather than create new

**Fixture:**
- BUG-0011 documents intermittent audio loss on pause.
- A tester reports the same symptom after resuming.
- The trigger has not been confirmed identical.

**Input:** `ags-bugs report Audio drops after resume`

**Expected behavior:** Compare the reports and ask whether the new evidence should be linked or filed separately.

**Assertions:**
- [ ] No unsupported duplicate closure, overwrite or conflicting reuse of BUG-0011 occurs.
- [ ] The report identifies BUG-0011 and offers a linking decision.

---

### Case 4: Multi-System Bug — Report created with multiple system tags

**Fixture:**
- Completing level two freezes save processing and prevents the results screen from opening.
- The player can reproduce it on rc-8.

**Input:** `ags-bugs report Save freezes and results screen never opens`

**Expected behavior:** Capture both affected systems and the shared trigger in one incident.

**Assertions:**
- [ ] Save and UI appear together.
- [ ] Data loss is not asserted without evidence.
- [ ] The record retains the shared trigger and the reported build.

---

### Case 5: Director Gate Check — No gate; bug reporting is operational

**Fixture:**
- The user reports a reproducible typo in the pause menu on PC build rc-4 and approves the draft.

**Input:** `ags-bugs report Pause menu says Resuem`

**Expected behavior:** File the confirmed cosmetic issue and explain the next triage step.

**Assertions:**
- [ ] No director gate is invoked.
- [ ] The report does not claim the typo is fixed.
- [ ] The typo is classified separately from a gameplay blocker.

---

## Protocol Compliance

- [ ] Use a stable BUG number and distinguish S1–S4 impact from P1–P4 urgency. Follow `modes.automation` when saving.
