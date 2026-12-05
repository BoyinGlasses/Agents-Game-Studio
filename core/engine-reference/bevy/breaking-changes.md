# Bevy 0.15+ (Rust 2021/2024 Edition ECS) — Breaking Changes

**Last verified:** 2026-12-05

- **Required Components (Bevy 0.15)**: `*Bundle` structs (`SpriteBundle`, `NodeBundle`, `PbrBundle`, `Camera2dBundle`) are deprecated in favor of spawning top-level components (`Sprite`, `Node`, `Mesh3d` + `MeshMaterial3d`, `Camera2d`) which auto-insert `Transform`/`Visibility`.
- **Built-in `bevy_picking` & `RemotePlugin`**: Pointer picking and JSON-RPC inspection (`127.0.0.1:15702`) ship natively in Bevy 0.15.
