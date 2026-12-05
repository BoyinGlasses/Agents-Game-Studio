# Bevy 0.15+ (Rust 2021/2024 Edition ECS) — Core Module Reference

**Last verified:** 2026-12-05

## ECS Queries, Observers & Native Bevy Remote Protocol (`15702`)
- Enable `RemotePlugin::default()` + `RemoteHttpPlugin::default()` in dev builds so `ags bridge probe` inspects live entities over `127.0.0.1:15702` with zero custom plugin code.
