# Skill Test Spec: ags-team

## Skill Summary

`ags-team narrative` delivers the story brief, lore, dialogue and visual direction, then validates pacing, canon and localization.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-team`](../../../../core/skills/ags-team/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-team/references/team-narrative.md) for the cases below.

## Test Cases

### Case 1: Happy Path — All five phases complete, narrative doc delivered

**Fixture:**
- Full review, studio team.
- The Ironveil introduction has a concept, pillars, GDD, character voice sheets, supporting lore and a level brief.
- All reviews succeed and the user approves the deliverables.

**Input:** `ags-team narrative Ironveil introduction`

**Expected behavior:** Confirm the narrative brief. Gather lore, dialogue and visual direction concurrently. Obtain the phase decision before level integration, check consistency and run writing, localization and canon polish in parallel.

**Assertions:**
- [ ] The saved brief, lore, dialogue and visual direction use distinct paths under `design/narrative/`.
- [ ] The report includes the consistency and localization results and no unresolved contradiction.
- [ ] All three Phase 2 perspectives start from the approved brief before level integration.
- [ ] `ND-CONSISTENCY` and `CD-NARRATIVE` use the actual lore and dialogue.
- [ ] Phase 5 includes the writer, localization and world-building checks.

---

### Case 2: Lore Contradiction Found — world-builder finds conflict before writer proceeds

**Fixture:**
- The Ironveil brief dates the founding to 50 years ago.
- `design/narrative/lore/ironveil-history.md` says 200.
- Dialogue is drafted in parallel.
- The user requests a pause.

**Input:** `ags-team narrative Ironveil introduction`

**Expected behavior:** Present both dates and the sources. Pause dependent dialogue approval and level integration until the owner resolves the conflict.

**Assertions:**
- [ ] The partial report keeps the draft and flags disputed lore.
- [ ] No automatic canon rewrite occurs.
- [ ] The blocker names the 50-year and 200-year claims.
- [ ] No dependent level integration starts before resolution.

---

### Case 3: No Argument — Usage guidance shown

**Fixture:**
- `team.size: small`.
- The user selects the narrative sub-mode but supplies no scene or story beat.
- Existing project files contain several possible targets.

**Input:** `ags-team narrative`

**Expected behavior:** Show the supported team modes and explain which scene or story beat is required. Include an example such as `ags-team narrative Ironveil introduction` and stop.

**Assertions:**
- [ ] No target is inferred from unrelated project files.
- [ ] No worker starts or file changes.
- [ ] The usage guidance names the selected sub-mode and its missing argument.
- [ ] The response shows an example scene and asks for no file permissions.

---

### Case 4: Localization Compliance — localization-lead flags a non-translatable string

**Fixture:**
- The studio localization lead finds a hardcoded English word order around the character name in the introduction.
- The text box has no expansion room.

**Input:** `ags-team narrative Ironveil introduction`

**Expected behavior:** Flag the precise line and propose a localized key with a named placeholder and adequate expansion room.

**Assertions:**
- [ ] The writer receives the correction for review.
- [ ] The translation check is never credited while unresolved.
- [ ] The report identifies the string and the reason translation could break.
- [ ] The revised proposal allows at least 30% expansion and preserves speaker context.

---

### Case 5: Writer Blocked — Missing character voice profiles

**Fixture:**
- Neither Commander Varek nor Advisor Selene has a voice profile for the surrender scene.
- The writer reports `BLOCKED` while other Phase 2 work completes.

**Input:** `ags-team narrative Ironveil surrender negotiation`

**Expected behavior:** Surface both missing profiles. Offer to gather voice direction or pause for the sheets. Preserve independent work.

**Assertions:**
- [ ] No invented voice choices, dependent level work or false completion occurs.
- [ ] Both character names and their missing files under `design/narrative/characters/` are identified.
- [ ] The partial report preserves completed lore work.

---

## Protocol Compliance

- [ ] For valid targets, announce the resolved `team.size`, `modes.review_mode`, active roles, lenses and omissions before work begins.
- [ ] Use the active core parents for lenses. Check named outputs on disk before dependent phases. Keep reviewers read-only.
- [ ] Surface blockers immediately and retain partial findings. Obtain explicit approval for design changes and irreversible actions.
