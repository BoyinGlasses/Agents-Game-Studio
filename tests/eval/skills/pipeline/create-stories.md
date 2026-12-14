# Skill Test Spec: ags-plan

## Skill Summary

`ags-plan stories` decomposes one epic into independently verifiable outcomes. Apply the [story template](../../../../core/templates/story.md) and [readiness checklist](../../../../core/skills/ags-dev/references/story-readiness.md). Logic and Integration need at least 3 measurable criteria each. Visual/Feel, UI, Asset and Audio need at least 2 each. Config/Data needs at least 1.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-plan`](../../../../core/skills/ags-plan/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-plan/references/create-stories.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Epic with 3 stories, all ADRs Accepted

**Fixture:**
- `production/epics/inventory/EPIC.md` covers capacity, save round-trip and a slot-count HUD.
- Each has a distinct TR-ID, measurable GDD criteria and an Accepted governing ADR.
- The manifest, engine pin, commands and epics index exist.
- Review is lean and automation is collaborative.
- The user approves the proposed set.

**Input:** `ags-plan stories inventory`

**Expected behavior:** Read the referenced requirements, registry, manifest layer and bounded ADR sections. Draft Logic, Integration and UI stories. Show criteria, evidence, handoff and dependencies together. Announce the `QL-STORY-READY` skip and write the approved set.

**Assertions:**
- [ ] Each `production/epics/inventory/story-NNN-<slug>.md` has a unique number, correct TR-ID, version stamps and scoped rules.
- [ ] Capacity and save each have at least three measurable criteria.
- [ ] The HUD has at least two measurable criteria.
- [ ] Update both `EPIC.md` and `production/epics/index.md` under the agreed scope.
- [ ] No per-file prompts or implementation follow.
- [ ] The preview names the handoff class and concrete verification method for each story.

---

### Case 2: Failure Path — No epic file found

**Fixture:**
- `modes.workflow: full`.
- `production/epics/inventory/EPIC.md` is missing.
- Another epic exists for input.

**Input:** `ags-plan stories inventory`

**Expected behavior:** Name the missing epic path and direct the user to `ags-plan epics inventory`.

**Assertions:**
- [ ] No stories are created and no unrelated epic is selected.
- [ ] An absent full-workflow epic cannot trigger minimal brief synthesis.
- [ ] The searched path is `production/epics/inventory/EPIC.md`.

---

### Case 3: Blocked Story — ADR is Proposed

**Fixture:**
- The save epic has two requirements.
- Both reference Accepted ADR-0004.
- Migration also references Proposed ADR-0009.
- The GDD, manifest and TR entries are current.
- All other readiness checks pass.
- The user approves both drafts.

**Input:** `ags-plan stories saves`

**Expected behavior:** Check every governing ADR. Preview the blocked migration alongside the ready save story, then record the statuses and cause in the approved output.

**Assertions:**
- [ ] Migration stays `Status: Blocked` with ADR-0009 and the `ags-architect adr accept ADR-0009` handoff.
- [ ] The independent save story is `Ready`.
- [ ] No accepted primary ADR hides a Proposed secondary ADR.
- [ ] The epic table matches both statuses and the report surfaces the concern.
- [ ] The preview identifies the blocking decision before persistence.

---

### Case 4: Edge Case — No argument provided

**Fixture:**
- `modes.workflow: standard`.
- Input and clock each have `EPIC.md` under `production/epics/`.
- The user supplies no epic selection.

**Input:** `ags-plan stories`

**Expected behavior:** Discover both epic paths and request the target. Stop pending the choice.

**Assertions:**
- [ ] Both real candidates are available.
- [ ] No empty-list prompt, silent selection or write occurs.
- [ ] No `EPIC.md` or index changes occur without a target.

---

### Case 5: Director Gate — Full mode runs QL-STORY-READY; stories failing noted as NEEDS WORK

**Fixture:**
- The combat epic has two requirements with Accepted ADRs.
- Full review is active.
- The QA lead rates damage `ADEQUATE` and hit timing `GAPS` because the feedback delay lacks a threshold.
- No timing decision is available.

**Input:** `ags-plan stories combat`

**Expected behavior:** Send the batch to `qa-lead` once for `QL-STORY-READY`. Obtain verdicts and test specs for both stories. Explain why hit timing needs work and ask for the missing threshold before proceeding.

**Assertions:**
- [ ] The single review receives both types, TR-IDs and source criteria.
- [ ] The output distinguishes the adequate story from the gap.
- [ ] No invented threshold, approval bypass or `Ready` label for the incomplete story.
- [ ] The gap identifies which test condition cannot yet be evaluated.

---

### Case 6: Logic story with visible combat needs a play handoff

**Fixture:**
- The combat GDD specifies hit damage, a zero-health floor and visible feedback on impact.
- The primary change is damage calculation.
- The user must judge the reaction in the training room.
- The project supplies test and play commands.

**Input:** `ags-plan stories combat`

**Expected behavior:** Keep `Type: Logic` and derive `Handoff Class: Player-facing` from the observable acceptance requirement. Include the test command, playable encounter steps and evidence destination in `Verification Method`.

**Assertions:**
- [ ] The preview and saved story agree on type, handoff and verification.
- [ ] The Logic classification cannot waive game-maker play or retained evidence.
- [ ] The verification method includes the training room setup and evidence path.

---

### Case 7: Fine sizing preserves one outcome with enough checks to start

**Fixture:**
- `modes.rigor: full` resolves to `team.size: studio` and `modes.story_granularity: fine`. A local setting selects `docs.density: terse`.
- The stamina epic has one Logic requirement.
- A sprint costs 10 stamina, succeeds at exactly 10 and is refused below 10 without changing the balance.
- The GDD, TR, Accepted ADR and manifest are current.
- No other requirement is in scope.
- The QA lead considers the three boundary checks adequate and the user approves the story.

**Input:** `ags-plan stories stamina`

**Expected behavior:** Produce a single fine-grained story for the sprint cost. Verify ordinary spending, exact exhaustion and insufficient funds separately. Retain scope, dependencies, estimate, handoff, evidence and version fields.

**Assertions:**
- [ ] One outcome has at least three distinct, falsifiable criteria.
- [ ] From 15, 10 and 9 the balances become 5, 0 and 9 respectively.
- [ ] The story satisfies `ags-dev readiness` criterion counts without splitting boundaries into unrelated stories or adding invented behavior.
- [ ] The saved story retains its estimate, excluded scope, verification method, evidence destination and dependency list.

---

### Case 8: Seven story types retain readiness minima and distinct evidence

**Fixture:**
- A full-workflow fishing epic has seven independent requirements with active TRs and Accepted ADRs.
- Score is twice the fish weight, bounded between 0 and 100. The save must preserve catches, restore the score and reject corrupt data.
- The bobber moves within 100 ms and settles within 500 ms. Keyboard and gamepad users must each reach the bait slot.
- The fish sprite needs 16 px and 32 px exports. The catch cue has a -3 dBFS peak limit and a four-voice cap.
- The price table changes the cost of bait from 3 to 4 without a code change.
- Repeat with `modes.story_granularity: fine` and `modes.story_granularity: balanced`.

**Input:** `ags-plan stories fishing`

**Expected behavior:** Classify each requirement and preserve its testable conditions at both sizes. Group by outcome and keep handoff classification independent of type.

**Assertions:**
- [ ] Logic and Integration need at least 3 measurable criteria each.
- [ ] Visual/Feel, UI, Asset and Audio need at least 2 each.
- [ ] Config/Data needs at least 1.
- [ ] Map score to unit tests, save to integration evidence, motion and focus to viewport checks, sprite to contact sheet, sound to audio checks and price data to smoke.
- [ ] No story marked `Ready` falls below its type minimum.
- [ ] Do not count duplicate restatements as separate checks.
- [ ] Both granularities preserve all seven types and use the same readiness rules.

---

## Protocol Compliance

- [ ] Scope size and prose density never waive the readiness minimum. Flag any unresolved requirement instead of inventing acceptance criteria.
- [ ] Obtain the story-set decision before writing. Checkpoint #1 remains with `ags-dev implement`.
- [ ] Use one batched QA review in full mode. Report skipped reviews honestly.
