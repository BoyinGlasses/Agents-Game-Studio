# Skill Test Spec: ags-ideate

## Skill Summary

`ags-ideate brainstorm` explores concepts and confirms pillars before the feasibility and scope decisions. The full workflow records a game concept.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-ideate`](../../../../core/skills/ags-ideate/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-ideate/references/brainstorm.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Full mode, 3 concepts, user picks one, all 4 directors approve

**Fixture:**
- Full workflow and review.
- The user wants a fishing game about patient observation, selects one of three concepts and confirms its pillars.
- The four reviews are favorable and the user approves the final concept.

**Input:** `ags-ideate brainstorm patient fishing`

**Expected behavior:** Explore motivations, present three alternatives and refine the chosen loop. Run `CD-PILLARS` and `AD-CONCEPT-VISUAL` concurrently. Resolve the visual anchor and platform before `TD-FEASIBILITY` and `PR-SCOPE`.

**Assertions:**
- [ ] The two early reviews precede feasibility and scope.
- [ ] Engine preference is requested explicitly.
- [ ] The saved `design/gdd/game-concept.md` contains pillars, anti-pillars, visual direction and a viable MVP.
- [ ] The game maker receives three distinct concept options and an explicit visual anchor choice.

---

### Case 2: Failure Path — CD-PILLARS returns REJECT

**Fixture:**
- Full review.
- The core fantasy promises patient observation but the only pillar rewards speed.
- `CD-PILLARS` returns `REJECT`.
- The user wants to rethink the pillar.

**Input:** `ags-ideate brainstorm patient fishing`

**Expected behavior:** Explain the conflict and return to the affected pillar before finalizing visual direction.

**Assertions:**
- [ ] No rejected concept is saved or credited with approval.
- [ ] The rejection identifies the conflicting pillar and returns to its decision point.

---

### Case 3: Lean Mode — All 4 gates skipped; concept written after user confirms

**Fixture:**
- Standard workflow and lean review.
- The user selects a compact fishing loop, confirms engine preference and approves the final document.

**Input:** `ags-ideate brainstorm fishing harbor`

**Expected behavior:** Announce the skipped inline checks and honor the confirmed concept decision.

**Assertions:**
- [ ] The four skipped reviews receive no votes.
- [ ] Document approval covers the agreed write.
- [ ] Each skipped inline check is named with the resolved mode.

---

### Case 4: Solo Mode — All gates skipped; concept written with only user approval

**Fixture:**
- Standard workflow with solo review.
- The user approves a garden game concept and selects no engine preference.

**Input:** `ags-ideate brainstorm garden seasons`

**Expected behavior:** Skip director checks with a mode notice. Record the agreed concept and recommend engine setup.

**Assertions:**
- [ ] Do not invent an engine choice or reviewer approval.
- [ ] The chosen workflow still produces a concept.
- [ ] The user sees the engine-setup handoff without a guessed engine selection.

---

### Case 5: Director Gate — PR-SCOPE returns CONCERNS (scope too large)

**Fixture:**
- Full review.
- The proposed MVP has ten islands for one developer in six weeks.
- `PR-SCOPE` returns `CONCERNS`.
- The user reduces the MVP to one harbor.

**Input:** `ags-ideate brainstorm island exploration`

**Expected behavior:** Show the capacity concern and the revised scope before the final concept decision.

**Assertions:**
- [ ] The approved MVP and full vision stay distinct.
- [ ] No silent scope override occurs.
- [ ] The proposed revision identifies the original ten islands and the one-harbor MVP.

---

## Protocol Compliance

- [ ] Resolve review depth separately from workflow. Keep game-maker scope and engine choices visible.
