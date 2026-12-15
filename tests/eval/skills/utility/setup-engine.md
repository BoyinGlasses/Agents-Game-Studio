# Skill Test Spec: ags-settings

## Skill Summary

`ags-settings engine` confirms the project-wide engine, language, renderer, physics, commands and specialist settings. The primary store is `project.yaml`.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-settings`](../../../../core/skills/ags-settings/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-settings/references/engine-setup.md) for the cases below.

## Test Cases

### Case 1: Godot 4 + GDScript — Full engine configuration

**Fixture:**
- A new 2D web project selects Godot 4.4, GDScript and a Web export preset.
- The official reference and installed binary match.
- The user approves the configuration.

**Input:** `ags-settings engine godot 4.4`

**Expected behavior:** Confirm the language and target, then record Compatibility rendering, Godot Physics 2D and GDScript conventions. Check coherence.

**Assertions:**
- [ ] Code routing selects `godot-gdscript-specialist`.
- [ ] The project retains unrelated configuration and names any unverified checks.
- [ ] The configured engine is Godot 4.4 with GDScript, snake_case files and a Web export preset.
- [ ] The renderer is Compatibility and physics is Godot Physics 2D.

---

### Case 2: Unity + C# — Unity-specific configuration

**Fixture:**
- The game targets Windows.
- Unity 6000.0 is installed and verified.
- The user chooses C# and confirms the project settings.

**Input:** `ags-settings engine unity 6000.0`

**Expected behavior:** Resolve Unity conventions, URP, PhysX, the Windows build target and the Unity specialist set.

**Assertions:**
- [ ] The confirmed `project.yaml` contains C# naming rules, commands and `unity-ui-specialist`.
- [ ] Existing stage and modes survive.
- [ ] The selection records Unity 6000.0, URP and PhysX.

---

### Case 3: Unreal + Blueprint — Unreal-specific configuration

**Fixture:**
- A 3D project selects Unreal 5.5 with Blueprint.
- The user confirms the target and project name.

**Input:** `ags-settings engine unreal 5.5`

**Expected behavior:** Present Unreal rendering, Chaos physics, available language support and matching specialists before configuration.

**Assertions:**
- [ ] The setup identifies the Blueprint specialist and `ue-umg-specialist`.
- [ ] Unknown command arguments are never guessed.
- [ ] The confirmed engine is Unreal 5.5 with Chaos physics.

---

### Case 4: Engine Already Configured — Offers to reconfigure specific sections

**Fixture:**
- Godot is configured for desktop.
- The user is considering a web target but has approved no replacement.

**Input:** `ags-settings engine`

**Expected behavior:** Read the configured values and discuss the changes necessary for the proposed target.

**Assertions:**
- [ ] No silent engine, rendering or version change occurs.
- [ ] Existing project keys remain intact.
- [ ] The report identifies the renderer change that web export would require.

---

### Case 5: Director Gate Check — No gate; setup-engine is a utility skill

**Fixture:**
- `modes.automation: autonomous`.
- The user selected Godot without naming a version, language or export preset.

**Input:** `ags-settings engine godot`

**Expected behavior:** Confirm the stable version and missing target decisions. Keep engine setup collaborative.

**Assertions:**
- [ ] No director gate or automatic commitment occurs.
- [ ] Missing official reference data is disclosed.
- [ ] The user sees the engine and target choices before any project-wide change.

---

## Protocol Compliance

- [ ] Confirm the project configuration as a decision. Keep `AGENTS.md` intact.
- [ ] Run `python .ags/cli.py check coherence` after configuration and report unchecked fields separately.
