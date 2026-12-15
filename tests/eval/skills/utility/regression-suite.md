# Skill Test Spec: ags-qa

## Skill Summary

`ags-qa regression-suite` checks critical paths and past defects against real test files and maintains `tests/regression-suite.md`.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-qa`](../../../../core/skills/ags-qa/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-qa/references/regression-suite.md) for the cases below.

## Test Cases

### Case 1: Full Coverage — All ACs in sprint have corresponding tests

**Fixture:**
- Full QA.
- Sprint-004 covers three formula boundaries, all linked to current GDD criteria and three matching test functions.
- The source and tests are readable.

**Input:** `ags-qa regression-suite audit`

**Expected behavior:** Trace the three critical paths to actual tests. Record the observed coverage and offer to save the update.

**Assertions:**
- [ ] Report three of three mapped.
- [ ] Mapping cannot establish that the suite ran successfully.
- [ ] Each mapped criterion names a test file and function.

---

### Case 2: Gaps Found — 3 ACs have no tests

**Fixture:**
- Standard workflow and QA.
- Of ten critical paths in the current GDD, seven have matching tests.
- Three have no tests.

**Input:** `ags-qa regression-suite audit`

**Expected behavior:** Report seven covered and three missing with the relevant paths and proposed follow-up.

**Assertions:**
- [ ] The denominator stays ten.
- [ ] Each gap receives a reason and suggested test path.
- [ ] The report includes covered paths as well as missing paths.

---

### Case 3: Critical AC Untested — CRITICAL GAPS verdict, flagged prominently

**Fixture:**
- Full QA.
- One save transition is untested.
- Other transitions have real matching test files.

**Input:** `ags-qa regression-suite audit`

**Expected behavior:** Identify the missing state-machine check and raise its priority.

**Assertions:**
- [ ] The critical row is `MISSING` and `HIGH PRIORITY`.
- [ ] Unrelated tests never count for that transition.
- [ ] The next step targets the missing transition before closure.

---

### Case 4: Orphan Tests — Test file has no matching AC

**Fixture:**
- Full QA.
- A test for a retired fishing rule remains in the suite.
- The only active rule has a different test.

**Input:** `ags-qa regression-suite audit`

**Expected behavior:** Separate stale coverage from tests targeting the live design and flag the obsolete mapping for review.

**Assertions:**
- [ ] The retired rule does not inflate current coverage.
- [ ] The test file is preserved.
- [ ] The stale test is identified by path for review.

---

### Case 5: Director Gate Check — No gate; regression-suite is a QA utility

**Fixture:**
- Standard QA.
- A GDD lists real critical paths but the test directories contain placeholders only.

**Input:** `ags-qa regression-suite audit`

**Expected behavior:** Identify the empty test side and recommend `ags-qa test-setup` and authoring real tests.

**Assertions:**
- [ ] Coverage is `NOT ASSESSED`.
- [ ] No director gate or fabricated percentage appears.
- [ ] The missing-input message describes the test side of the comparison.

---

## Protocol Compliance

- [ ] Resolve QA level before scanning. Keep uncovered, partial and media-exempt paths distinct.
- [ ] A zero denominator never yields a numeric score.
