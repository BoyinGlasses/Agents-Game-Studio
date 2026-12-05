# Bevy 0.15+ (Rust 2021/2024 Edition ECS) — Deprecated APIs

**Last verified:** 2026-12-05

| Deprecated Bevy API | Bevy 0.15+ Replacement |
|---|---|
| `commands.spawn_bundle(...)` | `commands.spawn((...))` |
| `SpriteBundle` / `Camera2dBundle` / `NodeBundle` | `Sprite` / `Camera2d` / `Node` (Required Components) |
| `PbrBundle` | `(Mesh3d(mesh), MeshMaterial3d(mat), Transform::default())` |
