# Skill Test Spec: ags-team

## Skill Summary

`ags-team combat` coordinates feature design, engine review, scoped implementation and QA. A design approval alone permits planning only.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-team`](../../../../core/skills/ags-team/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-team/references/team-combat.md) for the cases below.

## Test Cases

### Case 1: Happy Path — All agents succeed, full pipeline runs to completion

**Fixture:**
- The studio has a parry GDD with NPC reactions, Accepted ADR-0007, a current manifest and Godot 4.4 references.
- The parry story is approved and In Progress.
- The user accepts the engine plan.
- All named artifacts and test results are available.

**Input:** `ags-team combat parry and riposte system`

**Expected behavior:** Confirm the design, validate the architecture and verify execution authority. Delegate gameplay, NPC behavior, visual effects and sound independently. Collect results before integration, test boundary cases and compare performance with the budget.

**Assertions:**
- [ ] No implementation starts before the engine notes, Accepted ADR and approved scope are verified.
- [ ] Test cases exist under `production/qa/test-cases/`.
- [ ] The final report includes results, owners and a Checkpoint #2 handoff.
- [ ] No story is closed directly.
- [ ] The brief identifies the NPC reaction and the matching scope of the AI lens.
- [ ] The final summary links gameplay, effects, sound and validation results.

---

### Case 2: Blocked Agent — One subagent returns BLOCKED mid-pipeline

**Fixture:**
- The gameplay-coder using the ai-programmer lens returns `BLOCKED` on the NPC reaction contract.
- ADR-0009 is Proposed.
- Design work is available but no implementation approval exists.

**Input:** `ags-team combat parry and riposte system`

**Expected behavior:** Surface the unresolved contract and pause dependent work. Offer to narrow the plan, retry after resolution or stop for `ags-architect adr accept ADR-0009`.

**Assertions:**
- [ ] The partial report preserves completed design work and identifies the blocker.
- [ ] No code, inferred acceptance or integration occurs.
- [ ] The user sees the blocking ADR before the next dependent phase.
- [ ] Available recovery choices preserve the existing GDD.

---

### Case 3: No Argument — Clear usage guidance shown

**Fixture:**
- `team.size: small`.
- The user selects the combat sub-mode but supplies no combat feature.
- Existing project files contain several possible targets.

**Input:** `ags-team combat`

**Expected behavior:** Show the supported team modes and explain which combat feature is required. Include an example such as `ags-team combat parry and riposte system` and stop.

**Assertions:**
- [ ] No target is inferred from unrelated project files.
- [ ] No worker starts or file changes.
- [ ] The usage guidance names the selected sub-mode and its missing argument.
- [ ] Usage shows a concrete combat feature and stops before design work.

---

### Case 4: Parallel Phase Validation — Phase 3 agents run simultaneously

**Fixture:**
- A small team has completed Phase 2 for parry and riposte.
- The engine notes, Accepted ADR and approved In Progress story cover NPCs, visual effects and sound.
- The user authorizes Phase 3.

**Input:** `ags-team combat parry and riposte system`

**Expected behavior:** Start independent gameplay-coder work, ai-programmer consultation, tech-artist work and sound-designer consultation before waiting. Keep their scopes distinct.

**Assertions:**
- [ ] All four workstreams are represented.
- [ ] Integration waits for all required outputs.
- [ ] A missing artifact or blocked worker stops dependent work.
- [ ] Each worker receives independent inputs. No worker waits for a sibling output.
- [ ] Phase 4 cannot start on the first successful reply.

---

### Case 5: Architecture Phase Engine Routing — Engine specialist receives correct context

**Fixture:**
- `team.size: small`, `engine.name: godot`, pinned engine references and a draft parry GDD are available.
- No approved In Progress story exists.

**Input:** `ags-team combat parry and riposte system`

**Expected behavior:** Route architecture validation to `godot-specialist` with the actual node structure, interfaces and engine references. Retain engine notes and QA cases as planning artifacts.

**Assertions:**
- [ ] The notes cover idioms and deprecated APIs for the pinned version.
- [ ] No code edits or story closure occur.
- [ ] The handoff names the required decision and story approval.
- [ ] The specialist receives the GDD path, architecture sketch and pinned version.
- [ ] The Phase 2 summary includes verified engine advice.

---

## Protocol Compliance

- [ ] For valid targets, announce the resolved `team.size`, `modes.review_mode`, active roles, lenses and omissions before work begins.
- [ ] Use the active core parents for lenses. Check named outputs on disk before dependent phases. Keep reviewers read-only.
- [ ] Surface blockers immediately and retain partial findings. Obtain explicit approval for design changes and irreversible actions.
- [ ] Planning cannot authorize code edits. Execution requires Checkpoint #1. Hand off to `ags-verify` for Checkpoint #2.
