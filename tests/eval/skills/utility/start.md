# Skill Test Spec: ags-start

## Skill Summary

`ags-start start` detects prior work, resolves the starting point and records chosen stage, rigor and automation in `project.yaml` before a user-selected handoff.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-start`](../../../../core/skills/ags-start/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-start/references/onboard-flow.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Fresh repo, no engine, full onboarding flow

**Fixture:**
- An initialized game has no engine, game brief, source, legacy stage file or selected modes.
- The user chooses “No idea yet”, a weekend prototype and guided automation.

**Input:** `ags-start start`

**Expected behavior:** Inspect project context, ask about the starting point, confirm Concept stage and record `modes.rigor: minimal` and `modes.automation: guided`. Show the minimal path and offer `ags-ideate brainstorm open`.

**Assertions:**
- [ ] Use the decisions to update `project.yaml` without per-file write prompts.
- [ ] No legacy stage file or explicit review-mode override is created.
- [ ] No follow-up skill runs automatically.
- [ ] The starting-point question precedes the rigor recommendation.
- [ ] The minimal path includes the brief and direct story planning.

---

### Case 2: Already Configured — Detects existing config, offers to skip or reconfigure

**Fixture:**
- A returning project has `engine.name: godot`, `modes.rigor: standard` and `design/gdd/game-concept.md`.
- No review override exists.

**Input:** `ags-start start`

**Expected behavior:** Recognize the existing setup. Show the engine, concept and derived lean review mode. Ask what the user wants to work on next.

**Assertions:**
- [ ] Skip fresh onboarding and preserve the existing configuration.
- [ ] No silent engine reconfiguration occurs.
- [ ] The summary names the engine, concept path and effective review depth.

---

### Case 3: Engine Choice — User picks Godot 4, routes to ags-settings godot

**Fixture:**
- A new user describes a single-loop fishing game, selects “Jump straight in”, specifies Godot 4 and confirms standard rigor and guided automation.

**Input:** `ags-start start`

**Expected behavior:** Offer engine setup with the selected engine. Keep version and project configuration decisions in `ags-settings engine`.

**Assertions:**
- [ ] The handoff preserves the Godot selection and identifies `ags-settings engine godot`.
- [ ] Onboarding does not invent a pinned engine version or execute setup.
- [ ] The next-step decision precedes the handoff to engine setup.

---

### Case 4: Interrupted Setup — Partial config detected, offers resume or restart

**Fixture:**
- A concept exists but the engine is unset.
- `modes.rigor: standard` is already saved.
- The user selects existing work and guided automation.

**Input:** `ags-start start`

**Expected behavior:** Show the partial state, retain rigor and ask only for missing decisions. Offer `ags-settings engine` followed by `ags-start stage`.

**Assertions:**
- [ ] The concept survives.
- [ ] No template reset or repeated rigor prompt occurs.
- [ ] Only missing settings are requested. Existing choices survive the resume.

---

### Case 5: Director Gate Check — No gate; start is a utility setup skill

**Fixture:**
- The existing work includes GDDs and two ADRs.
- The engine is unset.
- The user chooses existing work and confirms the onboarding settings.

**Input:** `ags-start start`

**Expected behavior:** Identify Technical Setup and propose stage detection and an adoption audit.

**Assertions:**
- [ ] No director gate, automatic migration or fabricated approval occurs.
- [ ] File presence alone never proves compliance.
- [ ] The first suggested step distinguishes inventory from format validation.

---

## Protocol Compliance

- [ ] Read project state before prompting. Mirror a legacy stage only when the file exists.
- [ ] Respect existing mode choices and leave review depth derived from rigor.
- [ ] Wait for the next-step decision.
