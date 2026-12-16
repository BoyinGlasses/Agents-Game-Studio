# Unreal Engine 5.7 — Chaos Physics & Mover 2.0 Reference

**Last verified:** 2026-12-05 | **Engine:** Unreal Engine 5.7

## Chaos Collision, Async Tick & Mover 2.0 Architecture
- **Explicit Trace & Object Channels**: Define dedicated channels (`ECC_GameTraceChannel1` = `WeaponTrace`, `ECC_GameTraceChannel2` = `Interactable`) and Collision Presets in `Config/DefaultEngine.ini` rather than tracing against `ECC_Visibility` everywhere (avoids foliage/VFX/UI volumes intercepting melee or projectile hits).
- **Character Locomotion (`CMC` vs `Mover 2.0`)**:
  - `UCharacterMovementComponent` (`CMC`): Battle-tested default for standard client-server bipedal shooters/action RPGs with built-in replication and prediction.
  - **Mover 2.0 (`UMoverComponent`, `UBaseMovementMode`, `FMoverSyncState`)**: UE 5.5–5.7 next-gen movement framework decoupling input production (`FCharacterDefaultInputs`), layered movement modes, rollback networking (`NetworkPrediction`), and Chaos physics coupling for non-humanoid, grappling, wall-run, or physics-platformer games.
- **Chaos Async Physics Tick (`bTickPhysicsAsync = true`)**: Enable fixed-rate physics stepping (`AsyncFixedTimeStepSize = 1/60s` or `1/120s`) for Chaos Vehicles, ragdolls, and deterministic rollback projectiles — never drive physics forces using variable Game Thread `DeltaSeconds`.

## Current API Patterns

### Dedicated-Channel Sweep & Async Physics Callback
```cpp
// Clean, zero-allocation single sweep on custom WeaponTrace channel (units are centimeters!)
bool SweepMeleeArc(UWorld* World, const FVector& Start, const FVector& End,
                   float RadiusCm, const AActor* IgnoreActor, FHitResult& OutHit)
{
    FCollisionQueryParams Params(SCENE_QUERY_STAT(MeleeSweep), /*bTraceComplex=*/false, IgnoreActor);
    const FCollisionShape Sphere = FCollisionShape::MakeSphere(RadiusCm);
    return World->SweepSingleByChannel(
        OutHit, Start, End, FQuat::Identity, ECC_GameTraceChannel1, Sphere, Params);
}
```
```cpp
// Fixed-timestep Chaos physics override on UPrimitiveComponent / AActor
// Enable: Project Settings -> Physics -> Tick Physics Async = true
void AMyPhysicsActor::AsyncPhysicsTickActor(float DeltaTime, float SimTime)
{
    Super::AsyncPhysicsTickActor(DeltaTime, SimTime);
    // Apply impulses/forces here on the Chaos fixed step (not in variable Tick!)
}
```

## Chaos Budgets, Units & Stability Rules
| Concern | Production Standard | Gotcha |
|---|---|---|
| Coordinate & Scale Units | **Z-up, Left-Handed, 1 unit = 1 cm** (`1 m = 100 uu`, default gravity `-980 cm/s^2`) | Porting meter-scale formulas (`9.81`, `0.5`) without `* 100` breaks impulses & sweep radii |
| Complex vs Simple Collision | Simple primitives (`Box`/`Sphere`/`Capsule`/Convex Hulls) for gameplay & sweeps; `bTraceComplex = false` default | Per-poly complex collision on Nanite/high-poly meshes destroys Chaos broadphase performance |
| Continuous Collision Detection (`bUseCCD`) | Enable ONLY on fast small projectiles/ragdoll roots | Enabling CCD globally slows solver islands significantly |
| Chaos Destruction (`UGeometryCollectionComponent`) | Cap active fractured clusters with `Strain` thresholds, sleep timers (`2–4s`), and max active debris budgets | Uncapped fracture pieces stall solver thread on explosions |

## Common Mistakes & Gotchas
- Leaving `Generate Overlap Events = true` on static environment/prop meshes (wastes broadphase overlap tracking on hundreds of rocks/walls).
- Modifying `FBodyInstance` or calling `AddImpulse` from variable-rate `Tick(DeltaSeconds)` without scaling or moving into `AsyncPhysicsTickActor` (jump heights and vehicle grip vary across 30/60/144 FPS!).
- Using `TraceComplex = true` on Nanite meshes expecting per-triangle accuracy (Nanite uses a simplified fallback mesh for collision!).
- Leaving `Physical Animation` or `Ragdoll` bodies awake indefinitely after enemy death instead of sleeping/freezing poses after `2–3s`.

**Sources:** https://dev.epicgames.com/documentation/en-us/unreal-engine/physics-in-unreal-engine
