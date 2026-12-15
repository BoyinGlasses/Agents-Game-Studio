# Skill Test Spec: ags-diagnose

## Skill Summary

`ags-diagnose perf` compares measured results to actual project budgets. A missing measurement cannot establish performance.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-diagnose`](../../../../core/skills/ags-diagnose/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-diagnose/references/perf-profile.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Frame data provided, draw call spike found

**Fixture:**
- A Godot combat capture has 14 ms average frame time and 22 ms spikes when draw calls reach 650.
- `project.yaml` sets a 16.67 ms frame budget, 500 draw calls and `performance.enforce: warn`.
- The source and capture identify the effect.

**Input:** `ags-diagnose perf combat`

**Expected behavior:** Separate the average from the spike and cite the affected frame and source path.

**Assertions:**
- [ ] The average has 2.67 ms headroom.
- [ ] The peak exceeds budget by 5.33 ms and 150 draw calls.
- [ ] Surface both warnings.
- [ ] The finding names the measured spike, the code location and a proposed optimization.

---

### Case 2: No Profiler Data — Manual checklist output

**Fixture:**
- The project has a frame target but no runtime capture or measured timings.

**Input:** `ags-diagnose perf full`

**Expected behavior:** Offer a measurement checklist and distinguish source observations from runtime evidence.

**Assertions:**
- [ ] The runtime section is `NOT ASSESSED`.
- [ ] No inferred pass or fabricated timings appear.
- [ ] The checklist names the capture needed for the next comparison.

---

### Case 3: Over Budget — Frame budget exceeded for target platform

**Fixture:**
- The target platform budget is 16.67 ms with `performance.enforce: block`.
- The measured inventory frame time is 20 ms on the target device.

**Input:** `ags-diagnose perf inventory`

**Expected behavior:** Cite the budget and capture and calculate the excess.

**Assertions:**
- [ ] The 3.33 ms breach yields `BLOCKED` under this configuration.
- [ ] Both the measured 20 ms and the configured 16.67 ms limit appear with a source.

---

### Case 4: Previous Perf Report Exists — Delta comparison

**Fixture:**
- The previous report measured 18 ms in the docks.
- The new comparable run measures 15 ms on the same device and settings.
- Budget is 16.67 ms.

**Input:** `ags-diagnose perf docks`

**Expected behavior:** Compare the two captures and report the measured improvement.

**Assertions:**
- [ ] The new result is 3 ms faster and 1.67 ms below the limit.
- [ ] No unsupported platform extrapolation occurs.
- [ ] The comparison identifies both captures and their common device.

---

### Case 5: Gate Compliance — No gate; performance-analyst separate

**Fixture:**
- Full review.
- The project has a `performance.frame_budget_ms` placeholder but no committed replacement.
- A profile exists.

**Input:** `ags-diagnose perf full`

**Expected behavior:** Request the missing target and report the observed measurement separately.

**Assertions:**
- [ ] Budget compliance remains `NOT ASSESSED`.
- [ ] No stage gate or default limit is invented.
- [ ] The report explicitly names the unresolved frame budget.

---

## Protocol Compliance

- [ ] Identify missing inputs before recommending changes. Follow automation when saving the dated report under `production/polish/`.
