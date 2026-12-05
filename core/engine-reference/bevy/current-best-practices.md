# Bevy 0.15+ (Rust 2021/2024 Edition ECS) — Current Best Practices

**Last verified:** 2026-12-05

- Separate deterministic simulation in `FixedUpdate` from rendering/input in `Update`; use `Without<T>` to keep multi-`Query` systems disjoint.
