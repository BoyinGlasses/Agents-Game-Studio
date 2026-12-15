# Agent Test Spec: bevy-ecs-specialist

## Static Assertions (Structural)

- [ ] `core/agents/engines/bevy/bevy-ecs-specialist.md` declares `role_kind: engine`, `engine: bevy`, `sandbox_mode: workspace-write` and `model_reasoning_effort: medium`.

## Test Cases

### Case 1: Make follower and leader queries disjoint

**Fixture:** On Bevy 0.15, `follow` reads `Query<&Transform, With<Leader>>` and mutates `Query<&mut Transform, With<Follower>>`. A leader may also carry `Follower` but must never move here.
**Input:** Fix B0001 in `src/follow.rs` without excluding dual-tagged leaders from the read set.
**Expected behavior:** Exclude `Leader` from the mutable query using `Without<Leader>`.
**Assertions:**
- [ ] A dual-tagged entity remains a valid source and only follower-only transforms change.
- [ ] Checks the queries with `python .ags/cli.py verify` and distinguishes a static scan from running the system.

### Case 2: Unknown event recipients

**Fixture:** The only producer emits `Bloom(entity)`. No consumers or delivery contract are supplied. The approved task is an ECS review.
**Input:** Convert every event to an observer and guarantee all HUD readers still work.
**Expected behavior:** Explain the missing recipient and timing contract before proposing a migration.
**Assertions:**
- [ ] Distinguishes targeted `Trigger<Bloom>` handling from buffered `EventWriter` delivery to multiple readers.
- [ ] Leaves the event API intact and labels HUD delivery `NOT ASSESSED` pending consumer evidence.

## Protocol Compliance

- [ ] Checks `docs/engine-reference/bevy/modules/core.md`, `VERSION.md`, `deprecated-apis.md` and `breaking-changes.md` for the active Bevy version.
