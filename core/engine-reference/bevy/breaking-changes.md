# Bevy 0.15+ (Rust 2021/2024 Edition ECS) — Breaking Changes

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

## Required Components (Replaces `*Bundle` Structs — Bevy 0.15)
- **Spawning Without Bundles**: `SpriteBundle`, `Camera2dBundle`, `Camera3dBundle`, `NodeBundle`, `TextBundle`, `PbrBundle`, `AudioBundle`, and `SpatialBundle` are deprecated/replaced by **Required Components** (`#[require(Transform, Visibility)]`).
- Spawn bare marker/data components directly:
  - `commands.spawn(Camera2d);`
  - `commands.spawn((Sprite::from_image(tex), Transform::from_xyz(0.0, 0.0, 0.0)));`
  - `commands.spawn((Mesh3d(mesh), MeshMaterial3d(mat), Transform::default()));`
  - `commands.spawn((Node { width: Val::Px(120.0), ..default() }, BackgroundColor(Color::BLACK)));`

## Observers, Picking & Remote Protocol (Bevy 0.14–0.15)
- **Built-in `bevy_picking`**: Pointer picking (`Pointer<Click>`, `Pointer<Over>`, `Pointer<Out>`) ships natively in core Bevy 0.15 via `Observer` triggers — no external `bevy_mod_picking` crate needed for standard UI/sprite/mesh picking.
- **Native `RemotePlugin` (BRP)**: `bevy_remote` (`RemotePlugin` + `RemoteHttpPlugin`) exposes JSON-RPC entity/component queries over `127.0.0.1:15702` out of the box.
- **States & Scoped Entities**: `StateScoped(GameState::Playing)` auto-despawns entities on state exit; `app.init_state::<GameState>()` requires `bevy_state` (included in `DefaultPlugins`).
- **Audio (`AudioPlayer`)**: `AudioBundle` replaced by `(AudioPlayer::new(handle), PlaybackSettings::DESPAWN)`.
