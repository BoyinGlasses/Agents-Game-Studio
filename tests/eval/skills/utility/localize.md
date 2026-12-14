# Skill Test Spec: ags-localize

## Skill Summary

`ags-localize` updates the English source table and reports target-locale gaps for translators. Validation and status checks are read-only.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-localize`](../../../../core/skills/ags-localize/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-localize/references/extraction-and-validation.md) for the cases below.

## Test Cases

### Case 1: New Language — String Extraction and Locale Skeleton Created

**Fixture:**
- A Godot menu introduces `menu.main.fish_button`.
- The English table exists.
- French is newly requested.
- The user approves the source diff.

**Input:** `ags-localize extract`

**Expected behavior:** Inspect the resolved code root and freeze state, then present the English diff and translator context. Identify French coverage as pending.

**Assertions:**
- [ ] Only approved source entries change in `assets/data/strings/strings-en.json`.
- [ ] No French translation is inserted.
- [ ] The proposed source entry includes scene, text limit and applicable placeholder meanings.

---

### Case 2: Existing Locale Diff — Additions, Removals, and Changes Listed

**Fixture:**
- The French table has an obsolete label, a stale greeting and no entry for a new action.
- Source keys and code references are available.

**Input:** `ags-localize validate`

**Expected behavior:** List missing, orphaned and stale keys by locale and severity.

**Assertions:**
- [ ] No translation or source is silently rewritten.
- [ ] Each finding is tied to a real key.
- [ ] The comparison distinguishes the new, obsolete and changed entries.

---

### Case 3: String Missing in One Locale — GAPS FOUND With Missing Key List

**Fixture:**
- English and German include `menu.main.play_button`.
- The French table omits that key.
- All tables are readable.

**Input:** `ags-localize status`

**Expected behavior:** Report coverage for each locale, naming the French gap.

**Assertions:**
- [ ] French coverage stays below 100%.
- [ ] No language is credited for missing entries.
- [ ] The report identifies the exact missing key and the French locale.

---

### Case 4: Translation File Has Syntax Error — Error With Line Reference

**Fixture:**
- The French table contains malformed JSON on line 7.
- The English source is valid.

**Input:** `ags-localize validate`

**Expected behavior:** Name the unreadable table and parsing location. Explain which checks could not run.

**Assertions:**
- [ ] No fabricated coverage or clean verdict for French.
- [ ] Other verified results remain separate.
- [ ] The diagnostic identifies the French file and the failing line.

---

### Case 5: Director Gate Check — No gate; localization is a pipeline utility

**Fixture:**
- The engine resolves to Godot and the source contains one hardcoded menu string.

**Input:** `ags-localize scan`

**Expected behavior:** Report the finding with a source location without editing the game.

**Assertions:**
- [ ] No director gate or locale write occurs during the scan.
- [ ] The result includes the actual file and line of the hardcoded text.

---

## Protocol Compliance

- [ ] Keep translated files read-only. Present the incremental source diff before authorization.
- [ ] Missing source tables or unresolved roots yield `NOT ASSESSED`.
