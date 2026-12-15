# Skill Test Spec: ags-team

## Skill Summary

`ags-team level` combines narrative, visual direction, layout, encounter design, accessibility and QA planning in a single agreed level document.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-team`](../../../../core/skills/ags-team/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-team/references/team-level.md) for the cases below.

## Test Cases

### Case 1: Happy Path — All team members produce outputs, document compiled and saved

**Fixture:**
- A studio team has forest lore, an approved concept, pillars, art bible and accessibility requirements.
- Adjacent areas exist.
- The user approves the level plan.

**Input:** `ags-team level forest dungeon`

**Expected behavior:** Gather narrative, lore and art direction in parallel. Feed their agreed landmarks into layout and pacing. Plan systems, run production art and accessibility reviews concurrently, then commission QA cases and compile the document.

**Assertions:**
- [ ] The first visual pass informs layout.
- [ ] The second checks sight lines and asset needs against it.
- [ ] The approved `design/levels/forest-dungeon.md` and `production/qa/test-cases/forest-dungeon-cases.md` exist.
- [ ] The summary includes encounters, dependencies and accessibility findings.
- [ ] The context includes pillars, regional lore and relevant adjacent levels.
- [ ] Step 2 waits for confirmation of all three initial perspectives.
- [ ] The summary includes estimated assets and narrative beats.
- [ ] The handoff identifies level-flow, implementation and QA follow-ups.

---

### Case 2: Blocked Agent (world-builder) — Partial report produced with gap noted

**Fixture:**
- A studio team receives narrative and visual proposals.
- The world-builder lens reports `BLOCKED` because two regional histories conflict.
- The user pauses to resolve canon.

**Input:** `ags-team level forest dungeon`

**Expected behavior:** Identify the conflict and halt dependent layout. Offer retry, narrower scope or stopping.

**Assertions:**
- [ ] The partial report preserves both completed proposals and the unresolved history.
- [ ] No fabricated lore or successful sign-off appears.
- [ ] The blocker appears before the user is asked to proceed.
- [ ] An unresolved pause yields `BLOCKED` and names the missing lore decision.

---

### Case 3: No Argument — Usage guidance shown

**Fixture:**
- `team.size: small`.
- The user selects the level sub-mode but supplies no level or area.
- Existing project files contain several possible targets.

**Input:** `ags-team level`

**Expected behavior:** Show the supported team modes and explain which level or area is required. Include an example such as `ags-team level forest dungeon` and stop.

**Assertions:**
- [ ] No target is inferred from unrelated project files.
- [ ] No worker starts or file changes.
- [ ] The usage guidance names the selected sub-mode and its missing argument.
- [ ] The example targets a specific level. No level design is opened for inference.

---

### Case 4: Accessibility Review Gate — Blocking concern surfaces before sign-off

**Fixture:**
- In Step 4 the studio accessibility reviewer flags a critical exit marked only by red and green.
- The user requests redesign.

**Input:** `ags-team level forest dungeon`

**Expected behavior:** Present the `BLOCKING` finding with the art review. Return to layout and art direction for a non-color cue before QA planning.

**Assertions:**
- [ ] No Step 5 work starts while the concern is unresolved.
- [ ] Any explicitly accepted gap remains visible as `CONCERNS`.
- [ ] Both independent Step 4 results are present before the decision.
- [ ] The proposed redesign adds a cue that does not depend on color.

---

### Case 5: Circular Level Reference — Adjacent area dependency flagged

**Fixture:**
- The proposed forest exit refers to Crystal Caves, whose return route depends on the same exit.
- `design/levels/crystal-caves.md` is absent.

**Input:** `ags-team level forest dungeon`

**Expected behavior:** Identify the missing adjacent design. Offer a documented `UNRESOLVED` connection or pausing for `ags-team level crystal caves`.

**Assertions:**
- [ ] No route is invented.
- [ ] An accepted unresolved link remains visible in dependencies and yields `CONCERNS`.
- [ ] The absent Crystal Caves document is identified by path.
- [ ] The outward and return references never trigger recursive planning.

---

## Protocol Compliance

- [ ] For valid targets, announce the resolved `team.size`, `modes.review_mode`, active roles, lenses and omissions before work begins.
- [ ] Use the active core parents for lenses. Check named outputs on disk before dependent phases. Keep reviewers read-only.
- [ ] Surface blockers immediately and retain partial findings. Obtain explicit approval for design changes and irreversible actions.
