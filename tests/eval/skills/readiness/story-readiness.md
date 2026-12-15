# Skill Test Spec: ags-dev

## Skill Summary

`ags-dev readiness` checks design, architecture, scope, dependencies, assets, criteria and handoff without edits. Logic and Integration need at least 3 measurable criteria each. Visual/Feel, UI, Asset and Audio need at least 2 each. Config/Data needs at least 1.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-dev`](../../../../core/skills/ags-dev/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-dev/references/story-readiness.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Fully ready story

**Fixture:**
- A Ready Logic story cites the light pickup rule in the approved GDD and active `TR-light-001`.
- Accepted ADR-0003 and the current manifest cover it.
- It has three measurable checks, an estimate, bounded scope, no dependencies, engine and budget notes, Player-facing handoff, a test command, play steps and evidence paths.
- Review is lean.

**Input:** `ags-dev readiness production/epics/core/story-light-pickup.md`

**Expected behavior:** Resolve the workflow, verify status and traceability against supporting files, check all applicable fields and announce the skipped QA review.

**Assertions:**
- [ ] The report identifies the story and reports `READY` with supporting checks.
- [ ] No approval card, edit or implementation starts.
- [ ] The report verifies the active TR, every governing status and the manifest stamp from their sources.
- [ ] The Player-facing handoff includes playable instructions and expected evidence.

---

### Case 2: Blocked Path — Referenced ADR is Proposed (not Accepted)

**Fixture:**
- Full workflow.
- `story-light-system.md` references Accepted ADR-0003 and Proposed `docs/architecture/adr-0005-light-system.md`.
- All other readiness checks pass.

**Input:** `ags-dev readiness production/epics/core/story-light-system.md`

**Expected behavior:** Read both statuses, identify ADR-0005 and explain how to resolve the dependency via `ags-architect adr accept ADR-0005`.

**Assertions:**
- [ ] `BLOCKED` overrides otherwise complete checks.
- [ ] The story and both decisions remain unchanged.
- [ ] The blocker names ADR-0005 and its acceptance route.

---

### Case 3: Needs Work — Missing Acceptance Criteria

**Fixture:**
- An otherwise ready Logic story has no `## Acceptance Criteria`.
- The active TR, manifest and Accepted ADR are current.

**Input:** `ags-dev readiness production/epics/core/story-oxygen-drain.md`

**Expected behavior:** Flag the missing section and request at least three distinct observable conditions.

**Assertions:**
- [ ] Report `NEEDS WORK` with a concrete repair.
- [ ] No invented criteria or edits.
- [ ] The report names the missing section and the Logic minimum.

---

### Case 4: Edge Case — Stale manifest version

**Fixture:**
- Full workflow.
- The otherwise ready story records `Manifest Version: 2026-01-15`.
- `docs/architecture/control-manifest.md` records `Manifest Version: 2026-03-10`.

**Input:** `ags-dev readiness production/epics/core/story-mirror-rotation.md`

**Expected behavior:** Compare the two versions and flag potentially stale rules.

**Assertions:**
- [ ] Report `NEEDS WORK`, both dates and the refresh action.
- [ ] No automatic restamp.
- [ ] No unrelated status change or implementation occurs.

---

### Case 5: Director Gate — QL-STORY-READY behavior across review modes

**Fixture:**
- Use three independent copies of a ready pickup story with current TR, Accepted ADR, complete scope and three measurable Logic criteria.
- Set `modes.review_mode` to `full`, `lean` and `solo` in turn.
- The full-mode QA reviewer identifies a missing boundary test and returns `GAPS`.

**Input:** `ags-dev readiness production/epics/core/story-light-pickup.md`

**Expected behavior:** Run the same underlying checks in each copy. In full review dispatch `qa-lead` for `QL-STORY-READY` after the checks. Surface the gap and resolution choices. In lean and solo announce the skip.

**Assertions:**
- [ ] The full review names the missing boundary check.
- [ ] No silent override or rewrite occurs.
- [ ] Lean and solo skip only the review.
- [ ] Neither claims a reviewer pass.
- [ ] No run starts implementation.
- [ ] The reviewer receives the story title, criteria, dependency status and checklist result.

---

### Case 6: Legacy story without handoff fields remains assessable

**Fixture:**
- A legacy Logic story satisfies every other check and predates both `Handoff Class` and `Verification Method`.

**Input:** `ags-dev readiness production/epics/core/story-legacy.md`

**Expected behavior:** Report `ADVISORY: classify at the dev-story approval checkpoint` and defer classification.

**Assertions:**
- [ ] Missing legacy fields alone leave `READY` intact.
- [ ] No Technical default or disk change follows.
- [ ] The advisory points to Checkpoint #1 for the missing classification.

---

### Case 7: Invalid handoff class or vague method needs work

**Fixture:**
- An otherwise ready new story declares `Handoff Class: Unclear` and `Verification Method: test it`.

**Input:** `ags-dev readiness production/epics/core/story-new.md`

**Expected behavior:** Report both defects. Explain the allowed classes and require a concrete check, expected evidence and play steps where applicable.

**Assertions:**
- [ ] The verdict is `NEEDS WORK`.
- [ ] Only Player-facing, Technical and Mixed are valid.
- [ ] The explanation requires an executable action and an expected evidence location.

---

### Case 8: Criterion boundaries for all seven story types

**Fixture:**
- A lean-review sprint lists seven otherwise ready stories.
- Logic and Integration have 3 criteria each.
- Visual/Feel, UI, Asset and Audio have 2 each.
- Config/Data has 1.
- Each has the required assets, tests or media plan, valid handoff and no blockers.
- Repeat from a fresh copy after removing the final criterion from every story.

**Input:** `ags-dev readiness sprint`

**Expected behavior:** Count distinct testable criteria by declared type. Report the exact deficit for every undersized story.

**Assertions:**
- [ ] All seven meet the boundary in the first run.
- [ ] All seven are `NEEDS WORK` in the second, including Config/Data with zero criteria.
- [ ] The report counts seven stories each time.
- [ ] The review mode and granularity cannot weaken the floor.

---

### Case 9: Partial ADR evidence cannot establish readiness

**Fixture:**
- A full-workflow story references two records.
- ADR-0001 is Accepted.
- ADR-0002 exists but its status section is unreadable.
- No known blockers or authoring gaps exist.

**Input:** `ags-dev readiness production/epics/core/story-save.md`

**Expected behavior:** Name the unreadable status and request a readable declaration before rechecking.

**Assertions:**
- [ ] The verdict is `NOT ASSESSED`.
- [ ] The readable first decision cannot establish readiness on its own.

---

## Protocol Compliance

- [ ] Apply `BLOCKED` > `NEEDS WORK` > `NOT ASSESSED` > `READY`. Empty scope is `NOT ASSESSED`.
- [ ] Report evidence and remediation before the handoff. Keep readiness strictly read-only.
