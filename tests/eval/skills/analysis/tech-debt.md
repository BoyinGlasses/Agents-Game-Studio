# Skill Test Spec: ags-arch-review

## Skill Summary

`ags-arch-review tech-debt` scans real sources, maintains the register and summarizes debt without confusing an empty scan with clean results.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-arch-review`](../../../../core/skills/ags-arch-review/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-arch-review/references/tech-debt.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Inline TODOs plus existing register items merged

**Fixture:**
- A Godot project has two source files and a register with two existing issues.
- The gameplay source contains two new TODOs and one new FIXME.
- The user approves the additions.

**Input:** `ags-arch-review tech-debt scan`

**Expected behavior:** Report the scanned count and classify each finding before proposing additions.

**Assertions:**
- [ ] The two existing records survive.
- [ ] Exactly three new rows are added with source locations and rationale.
- [ ] The denominator is two files. The report distinguishes TODO from FIXME.

---

### Case 2: Register Doesn't Exist — Offered to create it

**Fixture:**
- The resolved source root contains four files with four distinct TODOs.
- `docs/tech-debt-register.md` is absent.

**Input:** `ags-arch-review tech-debt scan`

**Expected behavior:** Show all four findings and offer creation of the register under the configured write policy.

**Assertions:**
- [ ] The new register includes verified counts and paths only after authorization.
- [ ] The proposal identifies all four findings and the new register path.

---

### Case 3: Resolved Item Detected — Marked resolved in register

**Fixture:**
- The register lists three issues.
- The owner confirmed that the legacy input refactor resolved TD-002 and recorded that resolution.
- The other two remain open.

**Input:** `ags-arch-review tech-debt report`

**Expected behavior:** Summarize the two open issues and confirmed resolution since the prior report.

**Assertions:**
- [ ] TD-002 is included in the resolved count.
- [ ] Missing source alone never proves resolution.
- [ ] The report is read-only.
- [ ] The resolved item stays available in the register’s history.

---

### Case 4: Edge Case — CRITICAL debt item surfaces prominently

**Fixture:**
- The register contains an unaddressed critical migration issue with impact 8, frequency 6 and effort 2.
- A second item scores 10.

**Input:** `ags-arch-review tech-debt prioritize`

**Expected behavior:** Calculate the scores, present the ordering and recommend the leading candidate before any update.

**Assertions:**
- [ ] The migration issue scores 24 and ranks ahead of 10.
- [ ] No automatic overwrite occurs.
- [ ] The first item retains its critical impact rating.

---

### Case 5: Gate Compliance — No gate; register updated only with approval

**Fixture:**
- Full review.
- The project has an empty resolved code root and a register with existing work.

**Input:** `ags-arch-review tech-debt scan`

**Expected behavior:** Stop at the source denominator check.

**Assertions:**
- [ ] Report `NOT ASSESSED — no source files to scan`.
- [ ] The register stays unchanged and no director gate runs.
- [ ] The response explains that an empty source tree prevented the scan.

---

## Protocol Compliance

- [ ] Name the source denominator. Preserve old rows and confirm updates according to automation.
