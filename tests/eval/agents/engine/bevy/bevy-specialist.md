# Agent Test Spec: bevy-specialist

## Static Assertions (Structural)

- [ ] `core/agents/engines/bevy/bevy-specialist.md` declares `role_kind: engine`, `engine: bevy`, `sandbox_mode: workspace-write` and `model_reasoning_effort: medium`.

## Test Cases

### Case 1: Enter and leave a Bevy 0.15 play state

**Fixture:** `Cargo.lock` pins Bevy 0.15. `src/play.rs` spawns a `SpriteBundle` each time the menu closes. The input and simulation systems both run during menus.
**Input:** Migrate the player spawn and constrain play systems to `AppState::InGame`.
**Expected behavior:** Use Required Components, state transitions and separate schedules in the assigned plugin.
**Assertions:**
- [ ] Spawns `Sprite::from_image` with its transform on entry. Exit cleanup leaves exactly one player after re-entry.
- [ ] Gates input in `Update` and simulation in `FixedUpdate` on the play state. Runs `python .ags/cli.py verify`.

### Case 2: An unresolved physics dependency

**Fixture:** The physics ADR lists Avian and Rapier as candidates. No ordering decision or comparative benchmark exists.
**Input:** Pick the faster crate and put its sync step before movement.
**Expected behavior:** Return `STATUS: BLOCKED_ON_DECISION` naming the dependency and ordering choices.
**Assertions:**
- [ ] Explains the effect of reading poses before versus after sync. Leaves `Cargo.toml`, lockfile and schedules untouched.
- [ ] Marks relative performance `NOT ASSESSED` without comparable measurements.

## Protocol Compliance

- [ ] Reads `docs/engine-reference/bevy/VERSION.md`, `breaking-changes.md` and `deprecated-apis.md` before writing Rust for the configured pack.
