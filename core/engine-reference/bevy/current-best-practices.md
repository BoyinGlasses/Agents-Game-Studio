# Bevy 0.15+ (Rust 2021/2024 Edition ECS) — Current Best Practices

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

## Schedule Separation & Query Disjointness
- **Deterministic Simulation in `FixedUpdate`**: Place physics, combat cooldowns, AI ticks, and state timers in `FixedUpdate` (`Time<Fixed>`), keeping camera smoothing, input capture, and UI binding in `Update` (`Time<Virtual>`).
- **Prevent Runtime Query Panics (`B0001`)**: Any system taking overlapping mutable queries (`Query<&mut Transform, With<Player>>` and `Query<&Transform, With<Enemy>>`) MUST prove disjointness with `Without<Player>` / `Without<Enemy>` or combine into `ParamSet<(...)>`.
- **Use `SystemSet` Ordering Explicitly**: Group gameplay phases (`InputSet -> SimSet -> CombatSet -> AudioSet`) with `.chain()` instead of relying on implicit registration order.

## Performance, Compile Times & Asset Hygiene
- **Fast Dev Iteration**: Enable `opt-level = 1` for workspace crates and `opt-level = 3` for `[profile.dev.package."*"]` in `Cargo.toml`, plus dynamic linking (`--features bevy/dynamic_linking`) in dev only (never ship dynamic linking in release!).
- **Observers vs Buffered `EventReader`/`EventWriter`**: Use `EventWriter`/`EventReader` for high-frequency per-frame batch streams (damage ticks, collision contacts); use `Trigger` / `Observer` for sparse entity-targeted lifecycle reactions (`OnAdd`, `OnRemove`, `Pointer<Click>`).
- **Despawn Hygiene**: Tag state-owned entities with `StateScoped(AppState::InGame)` so scene transitions never leak orphan HUD or enemy entities.
