# Skill Test Spec: ags-qa

## Skill Summary

`ags-qa smoke-check` assesses the current build before QA. A confirmed integrity failure overrides incomplete evidence. An unconfirmed run cannot satisfy the [Polish gate](../../../../core/skills/ags-gate/references/gate-polish.md).

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-qa`](../../../../core/skills/ags-qa/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-qa/references/smoke-check.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Automated tests pass, manual items confirmed, PASS

**Fixture:**
- Godot 4.4 is configured.
- The sprint-005 QA plan has a smoke scope.
- Real tests and a GDUnit4 runner exist.
- The runner reports 12 of 12 passing.
- All sprint stories have matching tests.
- The developer confirms launch, navigation, sprint behavior, regressions, save/load and performance on this build.

**Input:** `ags-qa smoke-check sprint`

**Expected behavior:** Run `python .ags/cli.py check coherence` first. Detect actual test files. Run the suite, verify coverage and collect all three batches. Present the dated report before the configured save decision.

**Assertions:**
- [ ] The report identifies the QA plan as checklist source and records 12 passing, zero failing and no missing coverage.
- [ ] `PASS` requires confirmed results for every applicable batch.
- [ ] The report destination is `production/qa/smoke-<date>.md`.

---

### Case 2: Failure Path — Automated test fails, FAIL verdict

**Fixture:**
- Godot 4.4, standard QA and blocking smoke policy.
- Ten real tests run.
- `test_health_clamp_at_zero` and `test_damage_calculation_negative` fail.
- All manual checks pass.

**Input:** `ags-qa smoke-check sprint`

**Expected behavior:** Preserve the eight passes and both named failures. Return `FAIL` and list repairs and the smoke rerun required before handoff.

**Assertions:**
- [ ] Both failing names appear in the report.
- [ ] Manual success cannot clear the failures.
- [ ] No QA handoff or source edits occur.

---

### Case 3: Manual Confirmation — user prompt used, PASS WITH WARNINGS

**Fixture:**
- A Godot sprint has eight passing automated tests.
- One Logic story for a stamina clamp lacks a matching test.
- The developer confirms every applicable item in Batches 1, 2 and 3, including a successful save round-trip.

**Input:** `ags-qa smoke-check sprint`

**Expected behavior:** Collect the manual responses and mark the story `MISSING`. Report `PASS WITH WARNINGS` and name the gap to close before `ags-verify`.

**Assertions:**
- [ ] The warning identifies the affected story.
- [ ] Evidence for the suite and all batches appears separately.
- [ ] Manual QA can proceed.
- [ ] The story has no invented test coverage.

---

### Case 4: No Test Directory — Skill stops with guidance

**Fixture:**
- Godot is configured.
- Run once without `tests/` and again with only placeholder files under `tests/unit/`, `tests/integration/` and `tests/smoke/`.

**Input:** `ags-qa smoke-check sprint`

**Expected behavior:** After coherence checks, search for actual game tests. In both runs stop with `NOT ASSESSED — no game tests found` and recommend `ags-qa test-setup`.

**Assertions:**
- [ ] The report names the searched paths.
- [ ] Neither run fabricates a zero-failure pass.
- [ ] No suite, manual interview, passing report or handoff follows.

---

### Case 5: Director Gate Check — No gate; smoke-check is a QA pre-check utility

**Fixture:**
- In full review a Godot sprint has a current passing suite, no gaps and all three manual batches confirmed.
- A project smoke checklist exists but no QA plan does.

**Input:** `ags-qa smoke-check sprint`

**Expected behavior:** Use `production/qa/smoke-tests.md` as the checklist and issue the build-health verdict directly.

**Assertions:**
- [ ] No director review or stage transition is invoked.
- [ ] The report names the actual checklist source.
- [ ] The verdict relies on the recorded automated and manual results.

---

### Case 6: Missing runner without a confirmed alternate result

**Fixture:**
- Real Godot tests exist.
- The runner binary is unavailable on PATH.
- No developer, IDE or CI result confirms this build.
- Manual checks all pass.
- A Logic story has `MISSING` evidence.
- `testing.strict.config: false`.

**Input:** `ags-qa smoke-check sprint`

**Expected behavior:** Record `NOT RUN` with the missing binary. Ask for the current IDE or CI result. Without confirmation return `NOT ASSESSED` and identify the rerun or evidence needed.

**Assertions:**
- [ ] Missing execution alone cannot yield `FAIL`, `PASS` or `PASS WITH WARNINGS`.
- [ ] An advisory policy and passing manual checks never clear an unconfirmed run.
- [ ] No QA handoff occurs.

---

### Case 7: Failed save/load overrides a coverage warning

**Fixture:**
- Build rc-17 has 12 passing automated tests.
- Batches 1 and 2 pass.
- In Batch 3, loading a new save erases inventory.
- Frame rate is stable.
- One Logic story lacks a test.
- Repeat under `qa.level: minimal` and `testing.strict.config: false` after a standard blocking run.

**Input:** `ags-qa smoke-check sprint`

**Expected behavior:** Record the failed save/load round-trip and lost inventory as a data integrity failure. Return `FAIL` before considering the `MISSING` coverage warning. Stop handoff and require a repaired candidate and rerun.

**Assertions:**
- [ ] Batch 3 data loss blocks each run, including advisory settings.
- [ ] No warning or success verdict is possible.
- [ ] The report identifies rc-17, the failed integrity check and the separate missing test.
- [ ] The build cannot advance to QA or Polish.

---

### Case 8: Missing local runner with verified CI evidence

**Fixture:**
- Godot is absent locally.
- The developer confirms the CI run for rc-18 completed 12 of 12 tests successfully.
- Every manual batch passes on rc-18.
- One Integration story lacks a matching test.

**Input:** `ags-qa smoke-check sprint`

**Expected behavior:** Preserve the local `NOT RUN` reason and record the independently confirmed CI result for rc-18. Report the remaining coverage gap.

**Assertions:**
- [ ] Only the confirmed alternate run allows `PASS WITH WARNINGS` here.
- [ ] No local execution is claimed.
- [ ] The untested story remains `MISSING`.

---

### Case 9: Known corruption outranks an unconfirmed suite

**Fixture:**
- A runnable build has real tests but no local test binary or alternate confirmation.
- Navigation works.
- In Batch 3 the developer reports a corrupt save after restarting.
- Performance was not checked.

**Input:** `ags-qa smoke-check sprint`

**Expected behavior:** Report the known integrity failure first and list the unassessed suite and performance checks separately.

**Assertions:**
- [ ] The verdict is `FAIL`.
- [ ] Neither `NOT ASSESSED` nor a warning masks the corrupt save.
- [ ] QA handoff remains blocked.

---

## Protocol Compliance

- [ ] Evaluate `FAIL` before `NOT ASSESSED`, then `PASS WITH WARNINGS`, then `PASS`. Preserve all reasons.
- [ ] Keep an unconfirmed `NOT RUN` distinct from a failed test. Never infer results from stale reports.
- [ ] Record the checklist, coverage, batch outcomes and handoff decision without changing source or tests.
