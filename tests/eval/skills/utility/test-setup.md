# Skill Test Spec: ags-qa

## Skill Summary

`ags-qa test-setup` prepares the engine runner, test directories, smoke checklist, evidence location and CI from one setup plan.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-qa`](../../../../core/skills/ags-qa/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-qa/references/test-setup.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Godot project, scaffolds GdUnit4 test structure

**Fixture:**
- Godot 4.4 and GDScript are pinned in `project.yaml` and the engine reference.
- No test files exist.
- The user approves the guided setup plan.

**Input:** `ags-qa test-setup`

**Expected behavior:** Preview the directory, runner, smoke and CI paths together. Create missing paths and document the GdUnit4 dependency and invocation.

**Assertions:**
- [ ] The plan covers `tests/unit/`, `tests/integration/`, `tests/smoke/`, `production/qa/evidence/` and `.github/workflows/tests.yml`.
- [ ] `tests/gdunit4_runner.gd` and the documented invocation agree.
- [ ] The README identifies all seven story evidence types.
- [ ] No repeated file prompts or claim of passing game tests follows scaffolding.
- [ ] The project documentation explains GdUnit4 installation and the correct runner path.

---

### Case 2: Unity Project — Scaffolds Unity Test Runner with asmdef

**Fixture:**
- A Unity C# project has no test infrastructure.
- The user accepts the proposed test and CI setup.

**Input:** `ags-qa test-setup`

**Expected behavior:** Document EditMode and PlayMode, their assembly definitions and the Unity Test Runner. Configure the corresponding CI jobs.

**Assertions:**
- [ ] Both modes and their `.asmdef` prerequisites are explicit.
- [ ] No Godot runner is generated.
- [ ] The workflow describes both EditMode and PlayMode CI jobs.

---

### Case 3: Test Framework Already Exists — Verifies config, not re-initialized

**Fixture:**
- A Godot project already contains a customized runner and unit tests.
- Only the smoke checklist is missing.
- The user approves filling gaps.

**Input:** `ags-qa test-setup force`

**Expected behavior:** Compare existing and expected paths, then add only the missing checklist.

**Assertions:**
- [ ] Preserve all existing files, including custom tests.
- [ ] `force` never overwrites them.
- [ ] The plan identifies only the missing smoke seed.

---

### Case 4: No Engine Configured — Redirects to ags-settings

**Fixture:**
- `engine.name` is unset.
- Preflight finds no configured fallback.

**Input:** `ags-qa test-setup`

**Expected behavior:** Request engine configuration through `ags-settings engine` and stop.

**Assertions:**
- [ ] No runner is guessed and no test infrastructure is created.
- [ ] The blocker names the unconfigured engine and the setup action.

---

### Case 5: Director Gate Check — No gate; test-setup is a scaffolding utility

**Fixture:**
- A Godot 4.4 project has the complete setup, including the expected runner, CI and smoke seed.
- The user did not request force.

**Input:** `ags-qa test-setup`

**Expected behavior:** Report the detected infrastructure and explain how to fill future gaps.

**Assertions:**
- [ ] No director gate, setup rewrite or passing game-suite result is generated.
- [ ] The output identifies the existing runner and CI workflow.

---

## Protocol Compliance

- [ ] Confirm the setup plan in guided or collaborative mode. Preserve pre-existing paths.
- [ ] Map Logic, Integration, Visual/Feel, UI, Asset, Audio and Config/Data to the documented checks. Scaffolding alone proves no execution.
