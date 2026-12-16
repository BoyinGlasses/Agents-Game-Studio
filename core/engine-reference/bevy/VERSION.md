# Bevy 0.15+ (Rust 2021/2024 Edition ECS) — Version Reference

| Field | Value |
|-------|-------|
| **Engine Pack** | Bevy 0.15+ (Rust 2021/2024 Edition ECS) |
| **Support Tier** | Tier-2 |
| **Engine Version (bevy)** | 0.15 |
| **Installed at pin time** | NOT DETERMINED — `ags-settings` probes installed toolchain. |
| **Last verified** | 2026-12-05 |
| **Risk Level** | HIGH (verify post-cutoff APIs below before emitting code) |

## Summary
The `bevy` row records the reference series (`0.15`, with `+` indicating forward-compatible 0.15.x/0.16 patterns). Bevy evolves rapidly between minor releases — verify `Cargo.toml` pinned crate versions before emitting ECS or render APIs.

## Tier-2 Pack Scope & Verification
- **Static & compiler checks**: `ags verify` runs `cargo check` (when configured) and static Rust ECS query conflict checks (detecting conflicting mutable/immutable `Query<&mut T>` + `Query<&T>` / `Query<&mut T>` without disjoint filters like `Without<...>`).
- **Live Bridge**: Enable `RemotePlugin::default()` + `RemoteHttpPlugin::default()` in dev builds for native Bevy Remote Protocol (`BRP`) `scene_tree` inspection on `127.0.0.1:15702`.

Cross-reference `breaking-changes.md`, `current-best-practices.md`, `deprecated-apis.md`, and `modules/core.md` before writing engine code.
