# Skill Test Spec: ags-team

## Skill Summary

`ags-team polish` measures an area against configured budgets, checks scoped changes and reports whether regression and performance evidence support release.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-team`](../../../../core/skills/ags-team/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-team/references/team-polish.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Full pipeline completes, READY FOR RELEASE verdict

**Fixture:**
- A studio has an approved In Progress combat polish story.
- The profiler, minimum-spec hardware and soak runner are available.
- The frame target is 16.67 ms.
- Measured time is 15 ms.
- Media checks and regression tests pass.

**Input:** `ags-team polish combat`

**Expected behavior:** Measure the baseline. Run independent optimization, visual and audio work concurrently. Record before and after metrics and retained evidence. Run stress, soak and regression checks before sign-off.

**Assertions:**
- [ ] The report links each measurement and verification record under `production/polish/`.
- [ ] `READY FOR RELEASE` requires available evidence, budgets met and zero regressions.
- [ ] The run does not deploy.
- [ ] The performance assessment precedes all optimizations.
- [ ] The parallel streams finish before hardening starts.
- [ ] The measurements include minimum-spec testing and the regression result.

---

### Case 2: Performance Blocker — Frame budget violation cannot be fully resolved

**Fixture:**
- An approved particle-storm optimization reduces measured cost from 12 ms to 9 ms against a 6 ms budget.
- Further work would change the design.

**Input:** `ags-team polish particle-storm`

**Expected behavior:** Report the remaining 3 ms overrun and request a design decision. Keep the optimization within scope.

**Assertions:**
- [ ] No release-ready claim.
- [ ] The remaining issue names the budget, observed value, severity and owner.
- [ ] The report shows the change from 12 ms to 9 ms against the 6 ms limit.
- [ ] The unresolved item routes to `ags-plan sprint` without a budget override.

---

### Case 3: No Argument — Usage guidance shown

**Fixture:**
- `team.size: small`.
- The user selects the polish sub-mode but supplies no feature or area.
- Existing project files contain several possible targets.

**Input:** `ags-team polish`

**Expected behavior:** Show the supported team modes and explain which feature or area is required. Include an example such as `ags-team polish inventory UI` and stop.

**Assertions:**
- [ ] No target is inferred from unrelated project files.
- [ ] No worker starts or file changes.
- [ ] The usage guidance names the selected sub-mode and its missing argument.
- [ ] The usage example identifies a specific area to polish.

---

### Case 4: Engine-Level Bottleneck — engine-programmer spawned conditionally in Phase 2

**Fixture:**
- A studio profiler identifies engine allocator pressure during streaming.
- The approved In Progress open-world story covers this optimization.

**Input:** `ags-team polish open-world`

**Expected behavior:** Engage the engine-programmer lens through gameplay-coder alongside the performance analyst. Record baseline and follow-up measurements.

**Assertions:**
- [ ] The specialist brief cites the observed allocator issue and scope.
- [ ] No unrelated engine change is authorized.
- [ ] The engine finding is justified by the profile before specialist work starts.
- [ ] Regression checks cover the changed allocator path.

---

### Case 5: Regression Found — Polish change broke an existing feature

**Fixture:**
- A regression run after an inventory UI polish change finds that previously working gamepad focus now disappears.
- No fix has been confirmed.

**Input:** `ags-team polish inventory-ui`

**Expected behavior:** Report the failure, link the observed behavior and relevant change and halt sign-off. Ask for resolution and require a regression rerun.

**Assertions:**
- [ ] The unresolved regression is `BLOCKED`.
- [ ] Passing performance measurements cannot clear it.
- [ ] The reported bug identifies the focus regression, reproduction steps and severity.
- [ ] Only fresh verification after a correction can clear the regression.

---

## Protocol Compliance

- [ ] For valid targets, announce the resolved `team.size`, `modes.review_mode`, active roles, lenses and omissions before work begins.
- [ ] Use the active core parents for lenses. Check named outputs on disk before dependent phases. Keep reviewers read-only.
- [ ] Surface blockers immediately and retain partial findings. Obtain explicit approval for design changes and irreversible actions.
- [ ] Planning cannot authorize code edits. Execution requires Checkpoint #1. Hand off to `ags-verify` for Checkpoint #2.
