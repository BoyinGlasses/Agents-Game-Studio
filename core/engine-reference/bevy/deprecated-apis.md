# Bevy 0.15+ (Rust 2021/2024 Edition ECS) — Deprecated APIs

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

| Deprecated Bevy API | Bevy 0.15+ Replacement |
|---|---|
| `commands.spawn_bundle(...)` | `commands.spawn((...))` |
| `SpriteBundle` | `(Sprite::from_image(tex), Transform::default())` (Required Components) |
| `Camera2dBundle` / `Camera3dBundle` | `Camera2d` / `Camera3d` |
| `NodeBundle` / `TextBundle` | `Node` / `Text::new("...")` + `TextFont` + `TextColor` |
| `PbrBundle` | `(Mesh3d(mesh), MeshMaterial3d(mat), Transform::default())` |
| `AudioBundle` | `(AudioPlayer::new(handle), PlaybackSettings::DESPAWN)` |
| `SpatialBundle` | `(Transform::default(), Visibility::default())` |
| `Query::get_single()` (panics / old style) | `Query::single()` / `Query::single_mut()` (check Bevy 0.15/0.16 Result signature) |
| External `bevy_mod_picking` for simple clicks | Built-in `bevy_picking` (`Pointer<Click>` Observer) |
