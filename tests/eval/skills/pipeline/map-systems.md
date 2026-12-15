# Skill Test Spec: ags-gdd

## Skill Summary

`ags-gdd map-systems` builds `design/gdd/systems-index.md`. In full review, check technical boundaries, then scope, then write the authorized index. Creative review uses the saved index.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-gdd`](../../../../core/skills/ags-gdd/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-gdd/references/map-systems.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Game concept exists, 5-8 systems identified

**Fixture:**
- `modes.workflow: standard`, `modes.review_mode: full`, `modes.automation: collaborative`.
- No index exists.
- The concept describes collecting and banking lantern light before dawn.
- The pillar is “Every trip risks the light.” The user confirms six systems including input, clock, pickup, storage, HUD and tutorial, then approves the plan.
- Reviewers return `APPROVE`, `REALISTIC` and `APPROVE` in workflow order.

**Input:** `ags-gdd map-systems`

**Expected behavior:** Extract explicit and implicit systems. Map dependencies, layers and bottlenecks before `TD-SYSTEM-BOUNDARY`. Agree priorities and run `PR-SCOPE`. Sort dependencies within tiers. Show the summary, confirm and write the index. Run `CD-SYSTEMS` against that file, then update `production/session-state/active.md`.

**Assertions:**
- [ ] The approved six systems appear with `Category` and `Depends On`.
- [ ] The HUD follows the mechanic it displays.
- [ ] `TD-SYSTEM-BOUNDARY` precedes `PR-SCOPE`.
- [ ] Both finish before the write.
- [ ] `CD-SYSTEMS` runs only after the write.
- [ ] The session extract names the resulting index.
- [ ] No early completion claim appears.
- [ ] The producer evaluates capacity against the actual MVP tiers before the game maker authorizes the index.

---

### Case 2: Failure Path — No game concept found

**Fixture:**
- `modes.workflow: standard`.
- `design/gdd/game-concept.md` is missing and there is no game brief or systems index.

**Input:** `ags-gdd map-systems`

**Expected behavior:** Stop with the missing concept path and route to `ags-ideate brainstorm`.

**Assertions:**
- [ ] The run is `BLOCKED` and writes no index.
- [ ] No director review is reported as complete.
- [ ] The response names `design/gdd/game-concept.md` and the producing skill.

---

### Case 3: Director Gate — CD-SYSTEMS returns CONCERNS (missing core system)

**Fixture:**
- A full-review concept promises persistent lantern upgrades.
- The technical review approves and scope is realistic.
- The user confirms the write.
- `CD-SYSTEMS` returns `CONCERNS` because the saved MVP lacks persistence.

**Input:** `ags-gdd map-systems`

**Expected behavior:** Review the saved index against the pillar. Surface the missing persistence system and record the attributed Creative Director Note directly below `## Priority Tiers`.

**Assertions:**
- [ ] The creative finding follows the index write and cites the MVP gap.
- [ ] The note appears beneath the actual heading.
- [ ] No invented tier subsection or silent scope expansion appears.
- [ ] The report quotes the missing persistence obligation and identifies the affected tier.

---

### Case 4: Edge Case — systems-index.md already exists

**Fixture:**
- The concept exists and `design/gdd/systems-index.md` already lists six systems.
- Four have designs.
- The user requests only a priority review.

**Input:** `ags-gdd map-systems`

**Expected behavior:** Report six total, four designed and two outstanding. Offer update, next undesigned system or priority revision.

**Assertions:**
- [ ] The selected priority review preserves existing design links and statuses.
- [ ] No fresh decomposition overwrites the index.
- [ ] All three resume choices appear alongside the existing counts.

---

### Case 5: Director Gate — Lean mode and solo mode both skip gates, noted

**Fixture:**
- Run twice on fresh copies of a standard project with `modes.automation: collaborative`.
- `modes.review_mode` is `lean` in the first copy and `solo` in the second.
- `design/gdd/game-concept.md` describes fishing, selling catches and buying bait.
- The user confirms the list and dependencies, adjusts the HUD to Vertical Slice and approves the index.

**Input:** `ags-gdd map-systems`

**Expected behavior:** In each run derive the dependency layers and scope, announce the skipped `TD-SYSTEM-BOUNDARY`, `PR-SCOPE` and `CD-SYSTEMS` checks and apply the agreed priorities.

**Assertions:**
- [ ] Both runs identify skipped checks by name and mode.
- [ ] No reviewer is dispatched or credited with approval.
- [ ] Both wait for the collaborative decision, write `design/gdd/systems-index.md` and preserve the HUD adjustment.
- [ ] The handoff offers the first undesigned system.
- [ ] Each run reports its own review mode. No mode inherits an observation from the other.

---

### Case 6: Unrealistic scope stops the index write

**Fixture:**
- Full review.
- Technical boundaries pass.
- A single developer has one week to deliver multiplayer fishing.
- `PR-SCOPE` returns `UNREALISTIC`.
- The user has not approved a revised MVP.

**Input:** `ags-gdd map-systems`

**Expected behavior:** Return to tier selection and surface the capacity mismatch. Wait for a feasible plan.

**Assertions:**
- [ ] No index write, post-write `CD-SYSTEMS` review or completion stamp occurs.
- [ ] Technical approval alone never authorizes an unrealistic scope.
- [ ] The producer review identifies the one-week capacity constraint.

---

## Protocol Compliance

- [ ] Preserve the template columns. Order by priority, then dependency layer through Polish.
- [ ] Resolve a technical rejection before scope review. Resolve unrealistic scope before writing.
- [ ] Honor `modes.automation` on the write. A declined index write blocks creative review.
