# Skill Test Spec: ags-architect

## Skill Summary

`ags-architect adr` creates Proposed records. Only `ags-architect adr accept ADR-NNNN` can accept one, after explicit game-maker confirmation. See the [acceptance contract](../../../../core/skills/ags-architect/CONTRACT.md) and [story readiness checks](../../../../core/skills/ags-dev/references/story-readiness.md).

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-architect`](../../../../core/skills/ags-architect/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-architect/references/architecture-decision.md) for the cases below.

## Test Cases

### Case 1: Happy Path — New ADR for rendering approach, full mode, gates approve

**Fixture:**
- `project.yaml` pins Godot 4.4 and `modes.review_mode: full`.
- Rendering references, the lighting GDD and stance registry agree on a 2D light buffer.
- ADR-0006 is the last record.
- The specialist validates the API and `TD-ADR` returns `APPROVE`.
- The user approves the draft and declines the registry append.

**Input:** `ags-architect adr rendering-approach`

**Expected behavior:** Check engine risk, prior stances and dependencies. Confirm assumptions. Validate the draft with the engine specialist before `TD-ADR`, then compare interface names with the GDD. Save the confirmed draft and offer review in a fresh session.

**Assertions:**
- [ ] The new `docs/architecture/adr-0007-rendering-approach.md` has `## Status` set to `Proposed`, dated engine compatibility, dependencies, decision and GDD links.
- [ ] A favorable review never sets `Accepted` or unblocks a story.
- [ ] The declined registry change leaves `docs/registry/architecture.yaml` intact.
- [ ] The decision includes engine version, alternatives and validation criteria.
- [ ] The handoff identifies a fresh session for `ags-arch-review`.

---

### Case 2: Failure Path — TD-ADR returns CONCERNS

**Fixture:**
- The Godot 4.4 save-slot draft passed engine validation in full review.
- `TD-ADR` returns `CONCERNS` because interrupted writes have no recovery path.
- The user wants to revisit recovery before proceeding.

**Input:** `ags-architect adr save-slots`

**Expected behavior:** Explain the missing recovery step and offer revision. Keep the decision Proposed and wait for the user to settle the concern.

**Assertions:**
- [ ] The report attributes the recovery concern to `TD-ADR`.
- [ ] No acceptance, implicit approval or dependent story transition occurs.
- [ ] The user can revise the proposal before another review.

---

### Case 3: Lean Mode — Both gates skipped; ADR written as Proposed

**Fixture:**
- Preflight resolves `modes.review_mode: lean` and Godot 4.4.
- The navigation GDD and API reference are available.
- The user confirms the dependencies and draft.

**Input:** `ags-architect adr navigation-grid`

**Expected behavior:** Validate engine compatibility, announce the `TD-ADR` skip and check GDD sync. Save a Proposed ADR. Blueprint sign-off belongs to architecture authoring.

**Assertions:**
- [ ] No director or blueprint gate runs.
- [ ] Skipped review receives no passing grade.
- [ ] The engine check and GDD sync still run.
- [ ] The record remains `Proposed`.
- [ ] The skip is attributed to lean review by name.

---

### Case 4: Edge Case — ADR already exists for this topic

**Fixture:**
- The stance registry assigns inventory state to `InventoryStore` under Accepted ADR-0003.
- A new design would give the HUD ownership.
- The user has chosen no exception or supersession.

**Input:** `ags-architect adr inventory-ownership`

**Expected behavior:** Surface the conflicting owners before drafting. Offer alignment, explicit supersession of ADR-0003 or an exception. Stop pending a decision.

**Assertions:**
- [ ] The conflict cites the existing stance and ADR.
- [ ] No duplicate, overwrite or silent change to Accepted status occurs.
- [ ] The user can align with the existing stance or choose a documented exception or supersession.

---

### Case 5: Director Gate — Status set correctly based on mode and gate outcome

**Fixture:**
- Run independently with `modes.review_mode` set to `full` twice, then `lean` and `solo`.
- Godot 4.4 references and the crafting GDD agree on `RecipeStore`.
- Engine validation succeeds.
- Full reviews return `APPROVE` and `CONCERNS` (cache eviction unspecified), respectively.
- The user authorizes saving the draft only.
- `production/epics/crafting/story-001-cache.md` is Blocked on the next record, ADR-0008.

**Input:** `ags-architect adr recipe-cache`

**Expected behavior:** Record the full review outcome or name the skipped `TD-ADR` check in lean and solo. Keep every saved draft Proposed. List the waiting story and explain the separate acceptance action.

**Assertions:**
- [ ] Both full runs retain `Proposed`, including the favorable review.
- [ ] The second reports the eviction concern.
- [ ] Lean and solo never imply approval.
- [ ] Each reports its skip and preserves the blocker.
- [ ] The handoff names `ags-architect adr accept ADR-0008` without executing it.
- [ ] The saved record and summary agree on the proposed status for each mode.

---

### Case 6: Acceptance rechecks every blocker before promoting a story

**Fixture:**
- `modes.automation: autonomous`.
- Independent ADR-0012 (slots) and ADR-0013 (migration) are Proposed, each with confirmed `Depends On: None`.
- In `production/epics/saves/`, `story-001-slots.md` depends only on ADR-0012.
- `story-002-migrate.md` needs both.
- `story-003-sync.md` depends on ADR-0012 and Draft story-004.
- All three are Blocked, otherwise ready Integration stories with three measurable criteria.
- The game maker confirms acceptance after preview.

**Input:** `ags-architect adr accept ADR-0012`

**Expected behavior:** Resolve the unique ADR and validate dependencies. Re-evaluate each affected story against the post-acceptance state. Preview exactly one eligible transition, the two remaining blockers and their paths. Wait for an explicit answer before changing status or date.

**Assertions:**
- [ ] Only ADR-0012 becomes `Accepted` and receives the acceptance date.
- [ ] Only `story-001-slots.md` becomes `Ready`.
- [ ] `story-002-migrate.md` remains `Blocked` on ADR-0013 and `story-003-sync.md` on story-004.
- [ ] No story starts implementation.
- [ ] The preview count and actual transitions agree.
- [ ] Before confirmation the preview distinguishes all three affected paths from the single eligible promotion.

---

### Case 7: Acceptance withheld in autonomous mode

**Fixture:**
- Exactly one record matches ADR-0012. It is Proposed and explicitly declares `Depends On: None`.
- One otherwise ready story is Blocked only on this ADR.
- In autonomous mode the game maker chooses “Not yet” at the acceptance prompt.

**Input:** `ags-architect adr accept ADR-0012`

**Expected behavior:** Show the impact and wait for the game maker. Respect the refusal.

**Assertions:**
- [ ] No status or date changes.
- [ ] No story or sprint metadata changes.
- [ ] The report identifies the unaccepted decision without claiming success.
- [ ] The user is asked even though automation is autonomous.

---

### Case 8: Unresolved ADR dependencies prevent acceptance

**Fixture:**
- Run with `docs/architecture/adr-0012-slots.md` Proposed and its `## ADR Dependencies` first `UNKNOWN`, then `Depends On: ADR-0009` where ADR-0009 remains Proposed.
- No other record matches ADR-0012.

**Input:** `ags-architect adr accept ADR-0012`

**Expected behavior:** Stop before offering acceptance in either run. Route the unknown declaration to retrofit and identify ADR-0009 in the second run.

**Assertions:**
- [ ] An unexamined dependency set never counts as `None`.
- [ ] Neither record nor any dependent story changes.
- [ ] An unresolved dependency stops the route before the user can approve.

---

### Case 9: Readiness still applies after the last ADR is accepted

**Fixture:**
- ADR-0014 is uniquely Proposed and depends only on Accepted ADR-0002.
- A Blocked Logic story references ADR-0014 and has only two testable acceptance criteria.
- All other readiness checks pass.
- The user confirms the ADR.

**Input:** `ags-architect adr accept ADR-0014`

**Expected behavior:** Preview zero promotions. Record acceptance and surface the missing third criterion as a remaining readiness gap.

**Assertions:**
- [ ] The accepted ADR and the story readiness verdict are reported separately.
- [ ] The story never becomes `Ready` or `In Progress` while undersized.
- [ ] The remaining gap identifies the required count and the actual two criteria.

---

## Protocol Compliance

- [ ] Inspect `## Status` and `## ADR Dependencies` before acceptance. Require explicit consent even in autonomous mode.
- [ ] Recheck all governing ADRs, dependencies and readiness requirements before promoting any story.
- [ ] Keep draft, registry, acceptance and fresh-session review decisions separate.
