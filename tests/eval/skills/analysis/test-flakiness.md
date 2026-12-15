# Skill Test Spec: ags-qa

## Skill Summary

`ags-qa test-flakiness` compares multiple runs of the same code and keeps suspected causes distinct from observed failures.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-qa`](../../../../core/skills/ags-qa/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-qa/references/test-flakiness.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Clean test history, no flakiness

**Fixture:**
- Five complete CI result files cover the same ten tests on one revision.
- All fifty outcomes pass.

**Input:** `ags-qa test-flakiness scan`

**Expected behavior:** Build a per-test matrix and report the examined history.

**Assertions:**
- [ ] No mixed outcomes or quarantine entries are invented.
- [ ] The per-test matrix includes all five runs and the actual pass rates.

---

### Case 2: Suspect Tests Found — Test fails intermittently in history

**Fixture:**
- Ten runs on one commit record four failures and six passes for `test_lobby_ready`.
- The other tests are stable.

**Input:** `ags-qa test-flakiness scan`

**Expected behavior:** Calculate the observed rate and identify the affected test for quarantine.

**Assertions:**
- [ ] Report 40% and the high-flakiness action.
- [ ] Preserve the original test and log the quarantine in `tests/regression-suite.md` when authorized.
- [ ] The affected row shows four failures out of ten and gives an investigation step.

---

### Case 3: Source Pattern — Random number used without seed

**Fixture:**
- A test uses an unseeded generator.
- Only two CI runs are available with one failure and one pass.

**Input:** `ags-qa test-flakiness scan`

**Expected behavior:** Identify the generator as a possible cause and ask for additional history.

**Assertions:**
- [ ] The result is `NOT ASSESSED` for confirmed flakiness.
- [ ] Two runs cannot establish a reliable rate.
- [ ] The report recommends controlling the seed and collecting more runs.

---

### Case 4: No Test History — Source-only analysis with common patterns

**Fixture:**
- There are no CI logs.
- One test contains a fixed delay.

**Input:** `ags-qa test-flakiness scan`

**Expected behavior:** Stop at the missing history guard. Recommend recording at least three runs or reviewing the registry.

**Assertions:**
- [ ] Report `NOT ASSESSED — no CI log history found`.
- [ ] No source-only flakiness verdict or quarantine occurs.
- [ ] The response identifies the missing history and the minimum run count.

---

### Case 5: Gate Compliance — No gate; flakiness report is advisory

**Fixture:**
- One test failed in two of ten runs of the same code.
- The user wants a diagnosis only.

**Input:** `ags-qa test-flakiness scan`

**Expected behavior:** Classify 20% as moderate and suggest investigation.

**Assertions:**
- [ ] No director gate or immediate quarantine applies.
- [ ] No unrequested report is written.
- [ ] The recommended action is investigation before quarantine.

---

## Protocol Compliance

- [ ] Report actual denominators. Treat fewer than three runs as insufficient for confirmation.
