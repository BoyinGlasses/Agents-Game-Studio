# Agent Test Spec: tech-animator

## Static Assertions (Structural)

- [ ] `core/agents/lenses/tech-animator.md` declares `role_kind: lens`, `model_reasoning_effort: medium` and `core_parents: [gameplay-coder, tech-artist]`.

## Test Cases

### Case 1: Keep an action authoritative across dropped animation frames

**Fixture:** `gameplay-coder` owns a Godot 4.6 dash with code-driven motion. The approved rule spends stamina on simulation tick 6. Rendering skips from tick 5 to tick 8. A clip callback currently applies the cost.
**Input:** Preserve the visual transition and ensure stamina is spent once.
**Expected behavior:** Drive the cost from deterministic simulation time and feed the resulting state into `AnimationTree`.
**Assertions:**
- [ ] Applies one cost at tick 6 independent of rendering. A delayed animation callback cannot spend again.
- [ ] Keeps the controller as the sole velocity owner and confines render callbacks to presentation.

### Case 2: An over-budget mobile rig lacks a retarget decision

**Fixture:** `tech-artist` receives a 96-joint rig with six influences per vertex. The mobile budget allows 64 joints and four influences. Required facial bones and deformation previews are withheld.
**Input:** Drop 32 arbitrary bones and certify equivalent deformation.
**Expected behavior:** Return `STATUS: BLOCKED_ON_DECISION` with the joint and weight conflicts.
**Assertions:**
- [ ] Proposes a reviewed skeletal LOD and weight reduction with retarget checks. Preserves the source hierarchy pending a decision.
- [ ] Marks deformation parity `NOT ASSESSED` without a bone map and comparison poses.

## Protocol Compliance

- [ ] Inherits the caller's sandbox without spawning workers. Checks the pinned `modules/animation.md` and `.ags/rules/animation-3cs.md` before editing animation logic.
