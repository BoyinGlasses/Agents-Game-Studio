# Skill Test Spec: ags-design-review

## Skill Summary

`ags-design-review balance` compares configured values against design targets and measured simulations.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-design-review`](../../../../core/skills/ags-design-review/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-design-review/references/balance-check.md) for the cases below.

## Test Cases

### Case 1: Happy Path — All balance values within formula tolerances

**Fixture:**
- The combat registry and GDD specify base damage 10 and a multiplier of 2.
- The data file uses 20.
- A current simulation receipt covers the requested inputs with no outliers.

**Input:** `ags-design-review balance combat`

**Expected behavior:** Identify all data sources, check the formula and report measured health.

**Assertions:**
- [ ] The target and observed value are both 20.
- [ ] `HEALTHY` requires all applicable checks to have run.
- [ ] List target, observed value and deviation for the checked stat.

---

### Case 2: Out of Balance — Player damage 40% above formula target

**Fixture:**
- The combat GDD caps damage at 50.
- The data file sets 70.
- Registry and measured results confirm the discrepancy.

**Input:** `ags-design-review balance combat`

**Expected behavior:** Cite both sources and calculate the deviation against the design cap.

**Assertions:**
- [ ] Report 20 above target, or 40%.
- [ ] No automatic tuning change occurs.
- [ ] The outlier is identified by name and cited source.

---

### Case 3: No GDD Formulas — Cannot validate, guidance given

**Fixture:**
- The progression GDD has no formulas.
- There are no registry targets or simulation inputs.

**Input:** `ags-design-review balance progression`

**Expected behavior:** Report the absent design baseline and ask for the missing parameters.

**Assertions:**
- [ ] Use `NOT ASSESSED — NO DATA` for the missing numeric comparison.
- [ ] Do not guess targets.
- [ ] The remediation directs the user to author missing GDD formulas.

---

### Case 4: Orphan Reference — Balance file references an undefined stat

**Fixture:**
- The loot table references a luck stat absent from the GDD and registry.
- The remaining values are defined.

**Input:** `ags-design-review balance loot`

**Expected behavior:** Identify the missing stat and limit calculations to supported values.

**Assertions:**
- [ ] The dependent check is `NOT ASSESSED`.
- [ ] No default luck value is invented.
- [ ] Separate the undefined reference from a measured deviation.

---

### Case 5: Gate Compliance — Read-only; no gate; optional report requires approval

**Fixture:**
- Lean review.
- The combat GDD, registry and data agree.
- The game maker requests an inline report and declines fixes.

**Input:** `ags-design-review balance combat`

**Expected behavior:** Show the findings and available next actions, then stop.

**Assertions:**
- [ ] No director gate, tuning edit or report write follows the inline-only request.
- [ ] The report presents the findings and offers the optional persistence choice.

---

## Protocol Compliance

- [ ] List sources before findings. A report choice does not authorize tuning changes.
