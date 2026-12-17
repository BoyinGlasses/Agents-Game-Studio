# Bevy 0.15+ (Rust 2021/2024 Edition ECS) — Core Module Reference

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

## ECS Queries, Required Components & Observers
```rust
use bevy::prelude::*;

#[derive(Component)]
#[require(Transform, Visibility)]
struct Enemy { speed: f32 }

#[derive(Component)]
struct Player;

// Disjoint Without<Player> guarantees zero runtime B0001 aliasing panics
fn chase_player(
    time: Res<Time<Fixed>>,
    player_q: Query<&Transform, With<Player>>,
    mut enemies: Query<(&Enemy, &mut Transform), Without<Player>>,
) {
    let Ok(player_tf) = player_q.get_single() else { return; };
    let dt = time.delta_secs();
    for (enemy, mut tf) in &mut enemies {
        let dir = (player_tf.translation - tf.translation).normalize_or_zero();
        tf.translation += dir * enemy.speed * dt;
    }
}
```
- **Avoid `unwrap()` in Systems**: Always use `let Ok(...) = q.get_single() else { return; };` and `normalize_or_zero()` so zero-length vectors never introduce `NaN` into `Transform.translation` (which silently vanishes meshes or poisons physics).

## Native Bevy Remote Protocol (`ags bridge` on `127.0.0.1:15702`)
- Enable `bevy::remote::RemotePlugin::default()` + `bevy::remote::http::RemoteHttpPlugin::default()` behind `#[cfg(debug_assertions)]` (feature `bevy_remote` in `Cargo.toml`).
- `ags bridge probe` supports live `scene_tree` inspection over `127.0.0.1:15702` with zero custom plugin code; keep `bevy_remote` gated out of release builds so shipping binaries do not expose a local HTTP server.

## Rendering, WGSL & Physics Stack
- **WGSL Shaders**: Bevy uses Reverse-Z `[0, 1]` depth and Y-up NDC (`1.0 - uv.y` flips screen UV Y); wrap every `pow()` with `clamp(..., 0.0, 1.0)` and `max(0.001, exp)` (see `ags-vfx` `shader-recipes.md`).
- **Physics**: Standard community choices are `avian2d` / `avian3d` (native ECS physics) or `bevy_rapier2d` / `bevy_rapier3d`; always step physics in `FixedUpdate`.
- **Audio**: For complex DSP/bus ducking beyond built-in `AudioPlayer`, evaluate `bevy_kira_audio` or `bevy_seedling` (Firewheel).

## Common Mistakes & Gotchas
- Declaring two mutable `Query<&mut Transform>` parameters in the same system without `Without<...>` or `ParamSet` (compiles cleanly in Rust, then panics immediately at runtime!).
- Using `Res<Time>` inside `FixedUpdate` is fine (Bevy swaps generic `Time` to `Time<Fixed>`), but explicitly writing `Res<Time<Fixed>>` makes intent unmistakable and prevents accidental real-time drift.
- Calling `commands.entity(e).despawn_recursive()` twice in the same frame after an entity already died (use `try_despawn_recursive()` / check existence when multiple hitboxes strike on the same tick).
- Leaving `bevy/dynamic_linking` enabled in release builds or forgetting `opt-level = 3` for `[profile.dev.package."*"]` (unoptimized Bevy debug frames drop below 15 FPS).

**Sources:** https://bevyengine.org/learn/ | https://docs.rs/bevy/latest/bevy/
