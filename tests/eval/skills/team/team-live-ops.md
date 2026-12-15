# Skill Test Spec: ags-team

## Skill Summary

`ags-team live-ops` develops a season proposal, checks the project ethics policy and presents the combined design, analytics and communication plan.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-team`](../../../../core/skills/ags-team/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-team/references/team-live-ops.md) for the cases below.

## Test Cases

### Case 1: Happy Path — All 7 phases complete, season plan produced

**Fixture:**
- The studio has approved season scope, an economy rules file and `design/live-ops/ethics-policy.md`.
- The free and premium tracks comply.
- The user approves the consolidated plan.

**Input:** `ags-team live-ops Season 2 The Frozen Wastes`

**Expected behavior:** Confirm scope and theme. Develop economy and analytics concurrently, then prepare content and player communication. Review ethics before saving the approved set.

**Assertions:**
- [ ] Working drafts stay under `production/live-ops/`.
- [ ] Three distinct season, analytics and communication documents exist under `design/live-ops/seasons/`.
- [ ] One agreed scope covers all three outputs.
- [ ] `COMPLETE` requires the policy check and verified artifacts.
- [ ] The season review includes the economy, narrative, analytics, content and communication plans.
- [ ] The ethics decision cites `design/live-ops/ethics-policy.md` before the design write.

---

### Case 2: Ethics Violation Found — Reward element violates ethics policy

**Fixture:**
- The ethics policy forbids paid randomized rewards for minors.
- The proposed Shadow Tournament includes such a reward.
- The user requests revision.

**Input:** `ags-team live-ops Season 3 Shadow Tournament`

**Expected behavior:** Issue an `ETHICS FLAG` identifying the element and rule. Return to economy design and require another ethics review.

**Assertions:**
- [ ] Approval stays blocked.
- [ ] No final season documents are written while the violation remains unresolved.
- [ ] The flag names the paid reward and the affected audience.
- [ ] The requested correction returns to Phase 3 before a new Phase 7 decision.

---

### Case 3: No Argument — Usage guidance shown

**Fixture:**
- `team.size: small`.
- The user selects the live-ops sub-mode but supplies no season or event.
- Existing project files contain several possible targets.

**Input:** `ags-team live-ops`

**Expected behavior:** Show the supported team modes and explain which season or event is required. Include an example such as `ags-team live-ops Frozen Wastes` and stop.

**Assertions:**
- [ ] No target is inferred from unrelated project files.
- [ ] No worker starts or file changes.
- [ ] The usage guidance names the selected sub-mode and its missing argument.
- [ ] Usage identifies the missing season or event description.

---

### Case 4: Parallel Phase Validation — Phases 3 and 4 run simultaneously

**Fixture:**
- The studio has approved the First Thaw brief and theme.
- Both economy and analytics have independent inputs and separate draft paths.

**Input:** `ags-team live-ops Season 1 The First Thaw`

**Expected behavior:** Dispatch the economy and analytics work before waiting for either result. Supply the season brief to both.

**Assertions:**
- [ ] Neither task depends on the unfinished output of the other.
- [ ] Review collects and verifies both drafts.
- [ ] The two workstreams use separate destinations under `production/live-ops/`.
- [ ] Both results are collected before the final review.

---

### Case 5: Missing Ethics Policy — `design/live-ops/ethics-policy.md` does not exist

**Fixture:**
- Economy rules and a season brief exist.
- `design/live-ops/ethics-policy.md` is absent.
- The user declines the offer to create one.

**Input:** `ags-team live-ops Season 4 Desert Heat`

**Expected behavior:** Disclose `ETHICS REVIEW SKIPPED` with the missing path in the summary and any draft.

**Assertions:**
- [ ] The review is `NOT ASSESSED`.
- [ ] No policy is invented and no clean `COMPLETE` verdict appears.
- [ ] The report names the missing file and the declined offer to create it.
- [ ] No draft represents an unreviewed economy as approved.

---

## Protocol Compliance

- [ ] For valid targets, announce the resolved `team.size`, `modes.review_mode`, active roles, lenses and omissions before work begins.
- [ ] Use the active core parents for lenses. Check named outputs on disk before dependent phases. Keep reviewers read-only.
- [ ] Surface blockers immediately and retain partial findings. Obtain explicit approval for design changes and irreversible actions.
