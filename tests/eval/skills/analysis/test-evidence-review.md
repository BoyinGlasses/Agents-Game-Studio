# Skill Test Spec: ags-verify

## Skill Summary

`ags-verify evidence` audits evidence linked from stories. It reads the acceptance criteria and evidence sections first and reports quality separately from story acceptance.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-verify`](../../../../core/skills/ags-verify/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-verify/references/test-evidence-review.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Tests follow all standards

**Fixture:**
- The only combat story is Logic.
- Its evidence points to `tests/unit/combat/health_system_take_damage_test.gd`.
- `test_damage_clamps_health` asserts ordinary, exact-zero and overkill outcomes and cites the GDD formula.
- The user wants an inline audit.

**Input:** `ags-verify evidence combat`

**Expected behavior:** Trace all three outcomes to distinct assertions. Check naming, boundaries and formula linkage.

**Assertions:**
- [ ] The story is `ADEQUATE`.
- [ ] No test, story or evidence document changes.
- [ ] The report traces the named test, three distinct assertions and formula boundaries.

---

### Case 2: Fail — Timing dependency detected

**Fixture:**
- A Logic story on HUD timing links to `tests/unit/ui/hud_update_test.gd`.
- The test waits one second and exits with zero assertions.

**Input:** `ags-verify evidence ui`

**Expected behavior:** Explain why the elapsed delay cannot establish the update condition. Recommend a deterministic signal check.

**Assertions:**
- [ ] Zero assertions produce a blocking `INCOMPLETE` finding.
- [ ] A successful process exit alone is insufficient.
- [ ] The finding names the fixed delay and suggests a deterministic completion signal.

---

### Case 3: Fail — Test calls external API directly

**Fixture:**
- A networking Integration story links to an authentication test.
- It calls a real external service and checks no returned state or failure outcome.
- There is no manual evidence.

**Input:** `ags-verify evidence networking`

**Expected behavior:** Identify the uncontrolled dependency and the absence of verifiable assertions without contacting the service.

**Assertions:**
- [ ] The finding names the test and reports `INCOMPLETE`.
- [ ] No live request or automatic rewrite occurs.
- [ ] The report identifies the unverified outcome and recommends an isolated test double.

---

### Case 4: Edge Case — No Test Files Found

**Fixture:**
- An Audio story exists under `production/epics/audio/`.
- Neither its evidence record nor a media receipt exists.
- No alternative evidence is present.

**Input:** `ags-verify evidence audio`

**Expected behavior:** Look for the Audio evidence and sign-off. Report the missing receipt and `AU-SOUND-BIBLE` review.

**Assertions:**
- [ ] The story is `MISSING`.
- [ ] No fabricated review or irrelevant unit-test requirement appears.
- [ ] The report names the missing media receipt and audio sign-off.

---

### Case 5: Gate Compliance — No gate; QL-TEST-COVERAGE is a separate skill

**Fixture:**
- In full review the only combat story links to a Logic test with one assertion.
- The GDD requires several damage boundaries.

**Input:** `ags-verify evidence combat`

**Expected behavior:** Identify thin assertion coverage and the absent boundaries. Keep closure gates separate.

**Assertions:**
- [ ] The report records an advisory gap and `INCOMPLETE`.
- [ ] No `QL-TEST-COVERAGE` vote or status mutation occurs.
- [ ] The report explains which boundary cases are still missing.

---

## Protocol Compliance

- [ ] Use `MISSING` / `INCOMPLETE` > `NOT ASSESSED` > `ADEQUATE`. Zero resolved stories are `NOT ASSESSED`.
- [ ] Obtain authorization before saving an optional audit report.
