# Skill Test Spec: ags-start

## Skill Summary

`ags-start help` uses project state and artifact checks to recommend one primary next step.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-start`](../../../../core/skills/ags-start/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-start/references/help-flow.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Production stage with active sprint

**Fixture:**
- `project.stage: Production`.
- `production/sprint-status.yaml` identifies an active inventory story in sprint-004.

**Input:** `ags-start help`

**Expected behavior:** Read the current sprint state first and prioritize the active story over unrelated documentation.

**Assertions:**
- [ ] The recommendation names the story and gives a concrete `ags-dev` continuation.
- [ ] No project state changes.
- [ ] The response identifies Production and sprint-004 before the next action.

---

### Case 2: Concept Stage — Shows concept-to-systems-design workflow path

**Fixture:**
- `project.stage: Concept`, `modes.workflow: standard`.
- Engine setup is complete.
- The concept is missing.

**Input:** `ags-start help`

**Expected behavior:** Identify the concept gap and the next authoring step.

**Assertions:**
- [ ] Recommend `ags-ideate brainstorm` before system decomposition.
- [ ] No stage transition occurs.
- [ ] The recommendation follows the current Concept stage without jumping into implementation.

---

### Case 3: No stage.txt — Shows full workflow overview

**Fixture:**
- Neither configured stage nor legacy stage file exists.
- No design, sprint or source artifacts exist and the engine is unset.

**Input:** `ags-start help`

**Expected behavior:** Explain the inferred Concept starting point and offer one appropriate setup step.

**Assertions:**
- [ ] No missing artifact receives completion credit.
- [ ] No mode or stage file is created.
- [ ] The inferred stage is labeled and the next step accounts for the missing engine.

---

### Case 4: Context Query — User asks for help with testing

**Fixture:**
- An active Production story lacks a smoke result.
- The user asks which testing step follows implementation.

**Input:** `ags-start help testing`

**Expected behavior:** Use the active sprint and the stated context to identify the relevant QA follow-up.

**Assertions:**
- [ ] The answer identifies `ags-qa smoke-check` and avoids claims about unrun tests.
- [ ] Testing is the primary recommendation for the active story.

---

### Case 5: Director Gate Check — No gate; help is read-only navigation

**Fixture:**
- A minimal project has a completed brief, engine setup and no generated stories.

**Input:** `ags-start help`

**Expected behavior:** Recommend `ags-plan stories` from the brief.

**Assertions:**
- [ ] No optional GDD requirement, director call or file write appears.
- [ ] The recommendation follows directly from the minimal brief.

---

## Protocol Compliance

- [ ] Resolve the phase through preflight and artifact checks. Keep the guidance read-only.
