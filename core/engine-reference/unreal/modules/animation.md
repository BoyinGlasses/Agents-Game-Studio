# Unreal Engine 5.7 — Animation, Motion Matching & Choosers Reference

**Last verified:** 2026-12-05 | **Engine:** Unreal Engine 5.7

## Thread-Safe AnimBP, Motion Matching & Choosers
- **Zero Main-Thread Blueprint Anim Graph**: Override `NativeThreadSafeUpdateAnimation(float DeltaSeconds)` in a C++ `UAnimInstance` base class (or use `BlueprintThreadSafeUpdateAnimation` + **Property Access** nodes in AnimBP). NEVER call `TryGetPawnOwner()` -> `Cast To BP_Hero` inside `Event BlueprintUpdateAnimation` — doing so forces evaluation back onto the Game Thread and breaks multi-threaded animation scaling.
- **Motion Matching (`PoseSearch`) + `ChooserTable`**: Select contextual locomotion `UPoseSearchDatabase` assets cleanly via **Chooser Tables** (`UChooserTable`) keyed on stance, weapon tag, and movement mode instead of massive nested state machines. Pair with **Inertialization** (`<= 0.15s`) for snappy 3Cs transitions.
- **Modular Control Rig & Full-Body IK (`FBIK`)**: Author procedural foot locking, terrain slope alignment, and weapon recoil directly in Control Rig graphs rather than deprecated AnimNode hacks.

## Current API Patterns

### Thread-Safe C++ `UAnimInstance` Pattern
```cpp
UCLASS()
class MYGAME_API UMyCharacterAnimInstance : public UAnimInstance
{
    GENERATED_BODY()
protected:
    UPROPERTY(BlueprintReadOnly, Category = "Locomotion")
    float GroundSpeed = 0.f;

    UPROPERTY(BlueprintReadOnly, Category = "Locomotion")
    bool bIsFalling = false;

    // Runs on animation worker thread — read cached snapshots only, never mutate UObjects
    virtual void NativeThreadSafeUpdateAnimation(float DeltaSeconds) override
    {
        Super::NativeThreadSafeUpdateAnimation(DeltaSeconds);
        if (const APawn* Pawn = TryGetPawnOwner())
        {
            const FVector Vel = Pawn->GetVelocity();
            GroundSpeed = Vel.Size2D();
            if (const UMovementComponent* Move = Pawn->GetMovementComponent())
            {
                bIsFalling = Move->IsFalling();
            }
        }
    }
};
```
- **Combat Hitbox Authority**: Never gate authoritative multiplayer damage, parry frames, or ammo consumption exclusively on `UAnimNotify` / `UAnimNotifyState` callbacks (dedicated servers with `VisibilityBasedAnimTickOption = OnlyTickPoseWhenRendered` skip bone updates!). Drive authoritative windows from GAS `UAbilityTask_WaitDelay` / server simulation timers; keep `AnimNotify` for local cosmetic VFX/SFX.

## Culling, Compression & Budgets
| Setting / Subsystem | Production Default | Why |
|---|---|---|
| `VisibilityBasedAnimTickOption` | `OnlyTickPoseWhenRendered` (or `OnlyTickMontagesWhenNotRendered` for server root-motion montages) | Prevents off-screen AI from burning worker threads |
| Update Rate Optimization (`bEnableUpdateRateOptimizations`) | Enabled on crowds/distant enemies (`URO`) | Steps distant skeletal meshes down to `30/15 Hz` with interpolation |
| Bone Compression | `ACL` (`Animation Compression Library` plugin) over legacy curve codecs | 2–3x smaller memory footprint and faster decompression |
| Motion Matching Database | Scope `UPoseSearchDatabase` per stance via `ChooserTable` (`<= 20–40` clips per table) | Keeps per-character search cost `< 0.05ms` |

## Common Mistakes & Gotchas
- Leaving `Event BlueprintUpdateAnimation` filled with Blueprint `Cast` nodes — disables Fast Path and worker-thread animation evaluation (`Anim Graph` warning icons appear when Fast Path breaks).
- Using `Montage_Play()` for multiplayer combat without GAS `UAbilityTask_PlayMontageAndWait` (causes prediction/desync bugs on laggy clients).
- Forgetting to set `Inertialization` node downstream of `Motion Matching` or `Layered Blend per Bone` (causes abrupt 1-frame pose pops on state switches).
- Evaluating heavy `Control Rig` FBIK on distant LOD2/LOD3 enemies — set `LOD Threshold` on IK nodes (`<= 1`) so far actors skip IK completely.

**Sources:** https://dev.epicgames.com/documentation/en-us/unreal-engine/motion-matching-in-unreal-engine
