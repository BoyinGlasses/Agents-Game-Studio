# Skill Test Spec: ags-start

## Skill Summary

`ags-start contributor` prepares a role-specific briefing from real project inputs and offers to save the reviewed draft.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-start`](../../../../core/skills/ags-start/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-start/references/contributor-onboard.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Configured project in Production stage with active sprint

**Fixture:**
- A Godot Production project has `AGENTS.md`, `project.yaml`, a gameplay-coder role, source tree, sprint-005 and recent commits.
- The user approves the draft.

**Input:** `ags-start contributor gameplay-coder`

**Expected behavior:** List found and absent inputs, then explain the code area, conventions, dependencies, active work and first tasks.

**Assertions:**
- [ ] The document identifies the actual sprint and engine.
- [ ] The agreed destination is `production/onboarding/onboard-gameplay-coder-<date>.md`.
- [ ] The briefing identifies active work and recent changes relevant to the role.

---

### Case 2: Fresh Project — No engine, no sprint, suggests ags-start

**Fixture:**
- A new project has a router and `project.yaml` but no engine, source or sprint.

**Input:** `ags-start contributor gameplay-coder`

**Expected behavior:** Flag missing area and sprint information and route to `ags-start` or `ags-settings engine`.

**Assertions:**
- [ ] Absent sections read `NOT ASSESSED — NO DATA`.
- [ ] No default source tree is invented.
- [ ] The next step addresses missing setup before assigning implementation work.

---

### Case 3: No AGENTS.md Found — Error with remediation

**Fixture:**
- There is no `AGENTS.md`, project configuration, role definition, area content or git history.

**Input:** `ags-start contributor producer`

**Expected behavior:** List missing inputs and stop with `NOT ASSESSED — NO DATA`.

**Assertions:**
- [ ] Provide onboarding remediation without manufacturing a complete briefing.
- [ ] The output names `AGENTS.md` and the missing project configuration.

---

### Case 4: Role-Specific Onboarding — User specifies "artist" role

**Fixture:**
- An artist joins a project with art bible, style lock, UI design and active visual tasks.
- The requested role is tech-artist.

**Input:** `ags-start contributor tech-artist`

**Expected behavior:** Use the role and art artifacts to explain production standards and initial visual work.

**Assertions:**
- [ ] The handoff is specific to art production and references the available sources.
- [ ] The draft includes the visual standards and relevant active sprint tasks.

---

### Case 5: Director Gate Check — No gate; onboard is read-only orientation

**Fixture:**
- The project has a QA area and a test-engineer role.
- The user requests an inline briefing only.

**Input:** `ags-start contributor test-engineer`

**Expected behavior:** Summarize the actual test and evidence paths in conversation.

**Assertions:**
- [ ] No gate, file creation or automatic role assignment occurs.
- [ ] The response identifies the QA area and actual evidence paths.

---

## Protocol Compliance

- [ ] List absent inputs explicitly. Follow the agreed destination and `modes.automation` for persistence.
