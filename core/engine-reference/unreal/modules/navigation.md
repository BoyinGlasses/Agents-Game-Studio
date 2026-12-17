# Unreal Engine 5.7 — Navigation, StateTree & MassEntity AI Reference

**Last verified:** 2026-12-05 | **Engine:** Unreal Engine 5.7

## StateTree, Smart Objects & MassEntity Architecture
- **StateTree (`UStateTreeComponent`, `UStateTreeAIComponent`)**: Preferred hierarchical, data-driven AI brain in UE 5.4–5.7. Combines state-machine transitions with behavior-tree hierarchical state selection, typed property bindings, `FStateTreeTaskCommonBase` C++ structs, and significantly lower per-agent memory/CPU overhead than legacy `UBehaviorTree` + `UBlackboardComponent`.
- **Smart Objects (`USmartObjectComponent`, `USmartObjectSubsystem`)**: Decouple world interactions (cover spots, benches, doors, patrol stations) from agent AI logic; agents query available slots via Gameplay Tags and claim them atomically (`MarkSlotAsClaimed`) so two NPCs never sit in the same cover spot.
- **Environment Query System (`EQS`)**: Use `UEnvQuery` for tactical flanking, line-of-sight cover, and ranged positioning, invoked asynchronously from StateTree tasks with budgeted item counts (`<= 16–32` grid points).
- **MassEntity & ZoneGraph**: Use **MassEntity** (`FMassFragment`, `UMassProcessor`, `UMassRepresentationSubsystem`) + **ZoneGraph** lane networks when simulating `1,000–10,000+` ambient pedestrians, swarm enemies, or RTS units with automatic LOD switching from lightweight ISM instances to full `AActor`s near the player.

## Current API Patterns

### Lean C++ StateTree Task & Async Navigation Move
```cpp
USTRUCT()
struct FAttackTelegraphTaskInstanceData
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere, Category = "Input")
    TObjectPtr<AActor> TargetActor = nullptr;

    UPROPERTY(EditAnywhere, Category = "Parameter")
    float TelegraphDuration = 0.45f;

    float Elapsed = 0.f;
};

USTRUCT(meta = (DisplayName = "Attack Telegraph"))
struct FAttackTelegraphTask : public FStateTreeTaskCommonBase
{
    GENERATED_BODY()
    using FInstanceDataType = FAttackTelegraphTaskInstanceData;

    virtual const UStruct* GetInstanceDataType() const override { return FInstanceDataType::StaticStruct(); }

    virtual EStateTreeRunStatus EnterState(FStateTreeExecutionContext& Ctx, const FStateTreeTransitionResult&) const override
    {
        Ctx.GetInstanceData(*this).Elapsed = 0.f;
        return EStateTreeRunStatus::Running;
    }

    virtual EStateTreeRunStatus Tick(FStateTreeExecutionContext& Ctx, const float DeltaTime) const override
    {
        auto& Data = Ctx.GetInstanceData(*this);
        Data.Elapsed += DeltaTime;
        return Data.Elapsed >= Data.TelegraphDuration ? EStateTreeRunStatus::Succeeded : EStateTreeRunStatus::Running;
    }
};
```

## World Partition NavMesh & Frame Budgets
| Subsystem | Production Standard | Gotcha |
|---|---|---|
| NavMesh Generation | `Navigation Invokers` (`UNavigationInvokerComponent`) or World Partition Data Layer chunked `ARecastNavMesh` | Building a single monolithic runtime-dynamic NavMesh on a large open world blows memory & hitch budgets |
| AI Frame Budget | `<= 2.0 ms` total AI tick; stagger `UAIPerceptionComponent` senses & EQS queries (`0.2–0.5s`) | Synchronous `UNavigationSystemV1::FindPathSync` inside `Tick()` stalls the Game Thread |
| Crowd Avoidance | `UCrowdFollowingComponent` (Detour Crowd) for `<= 60` tactical actors; MassEntity `UMassAvoidanceProcessor` for `100+` swarms | Mixing RVO avoidance and Detour Crowd on the same pawn causes oscillating path loops |
| `StateTree` Binding | Prefer `FStateTreeStructRef` / C++ Tasks over heavy Blueprint StateTree tasks on `50+` active enemies | Blueprint StateTree tasks incur VM overhead when ticking every frame across crowds |

## Common Mistakes & Gotchas
- Calling synchronous `FindPathSync` in `Tick()` instead of `FindPathAsync` or `AAIController::MoveToLocation` (creates unpredictable spike hitches).
- Leaving `Runtime Generation = Dynamic` on static levels where `Dynamic Modifiers Only` suffices (rebuilds full recast tiles unnecessarily when doors/crates move).
- Forgetting to release claimed `FSmartObjectClaimHandle` on NPC death/abort (`Release(ClaimHandle)`), permanently locking cover spots.
- Putting `1,000+` full `ACharacter` actors with `UCharacterMovementComponent` + `AAIController` in one level instead of `MassEntity` + LOD representation.

**Sources:** https://dev.epicgames.com/documentation/en-us/unreal-engine/statetree-in-unreal-engine
