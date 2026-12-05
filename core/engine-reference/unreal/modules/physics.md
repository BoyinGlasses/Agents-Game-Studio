# Unreal Engine 5.7 — Chaos Physics & Mover 2.0 Reference

**Last verified:** 2026-12-05

## Chaos Collision, Async Tick & Mover 2.0
- Define explicit **Collision Channels & Presets** (`ECC_GameTraceChannel1` = `WeaponTrace`, `Interaction`) in `DefaultEngine.ini` rather than tracing against `Visibility` everywhere.
- **Character Locomotion**: Use `UCharacterMovementComponent` for classic Pawn-based client prediction, or **Mover 2.0** (`UMoverComponent` + `FCharacterDefaultInputs` / `FMoverSyncState`) when building rollback-capable, non-Humanoid, or physics-coupled movement modes.
- Enable Chaos Async Physics Tick (`bTickPhysicsAsync`) when running deterministic fixed-rate vehicle (`ChaosVehicles`) or projectile simulations.

**Sources:** https://dev.epicgames.com/documentation/en-us/unreal-engine/physics-in-unreal-engine
