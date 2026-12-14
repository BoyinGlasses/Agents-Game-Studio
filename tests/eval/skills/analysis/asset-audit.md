# Skill Test Spec: ags-art-ux

## Skill Summary

`ags-art-ux asset-audit` compares measured assets against the art bible and project constraints. It reports issues without editing assets.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-art-ux`](../../../../core/skills/ags-art-ux/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-art-ux/references/asset-audit.md) for the cases below.

## Test Cases

### Case 1: Happy Path — All assets follow naming conventions

**Fixture:**
- The art bible and `project.yaml` define naming and size budgets.
- All required directories exist.
- The resolved code root references the measured `enemy_forest_grunt_idle.png` and `sfx_menu_click_01.ogg`.
- No checks are skipped.

**Input:** `ags-art-ux asset-audit`

**Expected behavior:** Run asset and media checks, measure files and verify references before presenting the report.

**Assertions:**
- [ ] The report cites the two files.
- [ ] A clean result requires actual measurements and all applicable checks.
- [ ] The checks cover art and audio names, sizes, formats and references.

---

### Case 2: Non-Compliant — Textures exceed size budget

**Fixture:**
- The texture budget is 2 MiB.
- The measured forest texture is 3 MiB.

**Input:** `ags-art-ux asset-audit`

**Expected behavior:** Report the offending path, actual size and configured ceiling.

**Assertions:**
- [ ] The report identifies a 1 MiB overrun.
- [ ] No automatic compression or replacement occurs.
- [ ] The findings identify the affected texture and a corrective option.

---

### Case 3: Format Issue — Audio in wrong format

**Fixture:**
- The art bible requires OGG for music streams.
- The measured soundtrack is a WAV file.

**Input:** `ags-art-ux asset-audit`

**Expected behavior:** Identify the format mismatch and suggest an appropriate export.

**Assertions:**
- [ ] State the observed and required formats.
- [ ] Do not convert or delete the source.
- [ ] The expected OGG and actual WAV formats appear separately.

---

### Case 4: Missing Asset — Asset referenced by GDD but absent from assets/

**Fixture:**
- The forest GDD and a Godot scene reference `assets/art/forest_tree_oak_01.png`.
- It is absent from disk.

**Input:** `ags-art-ux asset-audit`

**Expected behavior:** Check the resolved source reference against actual files and identify the missing asset.

**Assertions:**
- [ ] The report links the reference and missing target.
- [ ] The asset is not classified as an orphan.
- [ ] The missing target is reported without generating a replacement.

---

### Case 5: Gate Compliance — No gate; technical-artist may be consulted separately

**Fixture:**
- Full review.
- A project has declared budgets but binary measurement is unavailable and the code root cannot be resolved.

**Input:** `ags-art-ux asset-audit`

**Expected behavior:** Report unmeasured cells and unchecked orphan and missing-reference results explicitly.

**Assertions:**
- [ ] No director gate or automatic edits occur.
- [ ] `NOT ASSESSED` prevents a clean audit.
- [ ] Unavailable measurements and reference checks have separate reasons.

---

## Protocol Compliance

- [ ] Report scanned counts and unavailable checks. Keep the audit read-only.
