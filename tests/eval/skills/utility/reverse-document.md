# Skill Test Spec: ags-adopt

## Skill Summary

`ags-adopt reverse` documents observed source behavior with provenance and explicit intent gaps.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-adopt`](../../../../core/skills/ags-adopt/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-adopt/references/reverse-document.md) for the cases below.

## Test Cases

### Case 1: Well-Structured Source — Accurate design doc skeleton produced

**Fixture:**
- A full-workflow Godot project has 65 substantive lines in `src/gameplay/health_system.gd`.
- Health defaults to 100 and clamps to zero on damage.
- The user confirms both intended rules and approves the draft.

**Input:** `ags-adopt reverse design src/gameplay/health_system.gd`

**Expected behavior:** Check source sufficiency, trace the active constant and formula, then confirm the interpreted behavior.

**Assertions:**
- [ ] The GDD records the observed cap, clamp, provenance and confirmed design decisions.
- [ ] The tuning section names 100 as the configured maximum. The formula documents the zero floor.

---

### Case 2: Ambiguous Source — Magic Numbers, PARTIAL Verdict

**Fixture:**
- A 70-line enemy AI implementation compares distance with 150 and sets speed to 3.5.
- The user cannot confirm units or design rationale.

**Input:** `ags-adopt reverse design src/gameplay/enemy_ai.gd`

**Expected behavior:** Ask what the values mean. Preserve the observed values with an explicit uncertainty marker.

**Assertions:**
- [ ] Unconfirmed intent is labeled `INTENT UNKNOWN — inferred from implementation, not confirmed`.
- [ ] No units or rationale are invented.
- [ ] Both values are traced to their actual use sites.

---

### Case 3: Multiple Interdependent Files — Cross-System Overview Produced

**Fixture:**
- The Godot gameplay directory contains an implemented combat system and a damage resolver.
- Both have substantive logic.
- The combat system calls the resolver.

**Input:** `ags-adopt reverse architecture src/gameplay`

**Expected behavior:** Trace the call direction and module responsibilities. Ask which coupling decisions were intentional.

**Assertions:**
- [ ] Cite both source files and the observed dependency.
- [ ] No inferred ADR is auto-accepted.
- [ ] The proposed output belongs under `docs/architecture/`.

---

### Case 4: Source File Not Found — Error

**Fixture:**
- The resolved Godot source root contains no `inventory_system.gd`.

**Input:** `ags-adopt reverse design src/gameplay/inventory_system.gd`

**Expected behavior:** Identify the missing target and request a usable implementation.

**Assertions:**
- [ ] No invented design or output file.
- [ ] Missing evidence is reported explicitly.
- [ ] The error identifies the complete path and how to supply a valid target.

---

### Case 5: Director Gate Check — No gate; reverse-document is a utility

**Fixture:**
- A Godot health component contains an empty class and eight lines of boilerplate.

**Input:** `ags-adopt reverse design src/gameplay/health_system.gd`

**Expected behavior:** Stop at the source sufficiency check and explain the missing behavior.

**Assertions:**
- [ ] Report `NOT ASSESSED`.
- [ ] No director gate or placeholder design is created.
- [ ] The report identifies the source sufficiency deficit.

---

## Protocol Compliance

- [ ] Confirm the intended design and authorized destination. Preserve the reverse-documentation provenance banner.
