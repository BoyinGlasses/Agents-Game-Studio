# Skill Test Spec: ags-qa

## Skill Summary

`ags-qa test-helpers` uses the configured framework, project conventions and GDD rules to draft deterministic helpers. Approval covers the proposed file list.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-qa`](../../../../core/skills/ags-qa/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-qa/references/test-helpers.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Player factory helper generated for Godot/GDScript

**Fixture:**
- Godot 4.4 with GDScript and GdUnit4.
- A working unit test demonstrates the framework assertion API.
- The player GDD defines health 100 and speed 200.
- No player factory exists.
- The user approves the plan.

**Input:** `ags-qa test-helpers player`

**Expected behavior:** Inspect the test and relevant GDD rules. Present the proposed helper list, then write the approved `tests/helpers/player_factory.gd`.

**Assertions:**
- [ ] The factory uses named, deterministic defaults from the GDD and a plain utility class.
- [ ] No suite inheritance, bare assertion, unresolved placeholder or repeated file prompt appears.
- [ ] The generated GDScript helper uses the observed project naming and assertion conventions.

---

### Case 2: No Test Setup Exists — Redirects to ags-qa

**Fixture:**
- There is no tests directory or other source confirming the assertion API for the configured GdUnit4 version.

**Input:** `ags-qa test-helpers player`

**Expected behavior:** Report the missing framework evidence and recommend `ags-qa test-setup`.

**Assertions:**
- [ ] The result is `NOT ASSESSED`.
- [ ] No helper with guessed assertion syntax is generated.
- [ ] The remediation names the missing test setup and the expected framework evidence.

---

### Case 3: Helper Already Exists — Offers to extend rather than replace

**Fixture:**
- An existing `tests/helpers/player_factory.gd` contains hand-written setup.
- The user wants a second entity factory.
- The enemy GDD and verified GdUnit4 examples are present.

**Input:** `ags-qa test-helpers all`

**Expected behavior:** Skip existing helpers and propose a separate enemy factory for the additional behavior.

**Assertions:**
- [ ] The existing file is named and unchanged.
- [ ] The plan contains only missing files.
- [ ] The output identifies the existing helper and preserves its custom setup.

---

### Case 4: System Has No GDD — Notes missing design context in helper

**Fixture:**
- A Godot project has working tests but no `design/gdd/inventory.md` and no other source for capacity bounds.

**Input:** `ags-qa test-helpers inventory`

**Expected behavior:** Identify the missing design input and request the authoritative bounds before claiming domain-specific coverage.

**Assertions:**
- [ ] The helper cannot present invented capacity defaults as verified requirements.
- [ ] The response names the missing inventory GDD and asks for the unresolved domain values.

---

### Case 5: Director Gate Check — No gate; test-helpers is a scaffolding utility

**Fixture:**
- A configured GDScript test suite demonstrates the GdUnit4 API.
- Base helpers do not exist.
- The user approves the scaffold.

**Input:** `ags-qa test-helpers scaffold`

**Expected behavior:** Propose the base assertions, factory and scene helper together. Check the new paths and explain usage.

**Assertions:**
- [ ] No director gate runs.
- [ ] The scaffold decision covers all three approved files.
- [ ] The usage guidance explains how tests can consume the utilities.

---

## Protocol Compliance

- [ ] Verify the framework API before emitting helpers. Preserve existing files.
- [ ] Present the set once and follow `modes.automation`.
