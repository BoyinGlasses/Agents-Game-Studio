# Unreal Engine 5.7 — Networking & Iris Replication Reference

**Last verified:** 2026-12-05

## 1. Replicated Properties & Exact Lifetime Conditions
Every class with `UPROPERTY(Replicated)` or `UPROPERTY(ReplicatedUsing=OnRep_...)` MUST declare and implement `GetLifetimeReplicatedProps`:

```cpp
UPROPERTY(ReplicatedUsing = OnRep_Health)
float Health = 100.f;

void AHeroCharacter::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    FDoRepLifetimeParams Params;
    Params.bIsPushBased = true; // Push Model: call MARK_PROPERTY_DIRTY_FROM_NAME on write
    DOREPLIFETIME_WITH_PARAMS_FAST(AHeroCharacter, Health, Params);
}
```

- `COND_OwnerOnly`: Replicates ONLY to owning connection (inventory secrets, private cooldowns).
- `COND_SkipOwner`: Replicates to simulated proxies, skipping autonomous owner.
- `COND_InitialOnly`: Replicates **ONLY ONCE** in the initial spawn bunch (immutable spawn seed/team — **NEVER** use for dynamic scores or health, as subsequent updates will NEVER replicate!).

## 2. Server-Authoritative RPC Security (Anti-Cheat)
**NEVER** author `Server_TakeDamage(float Amount)` trusting client-supplied damage! Clients send **input intent**; the server validates fire rate, ammo, line-of-sight, and lag-rewound hitboxes:

```cpp
UFUNCTION(Server, Reliable, WithValidation)
void Server_RequestFire(FVector_NetQuantize MuzzleOrigin, FVector_NetQuantizeNormal AimDir);

bool AHeroCharacter::Server_RequestFire_Validate(FVector_NetQuantize MuzzleOrigin, FVector_NetQuantizeNormal AimDir)
{
    return !MuzzleOrigin.ContainsNaN() && !AimDir.ContainsNaN();
}

void AHeroCharacter::Server_RequestFire_Implementation(FVector_NetQuantize MuzzleOrigin, FVector_NetQuantizeNormal AimDir)
{
    if (!CanFireNow() || FVector::DistSquared(MuzzleOrigin, GetPawnViewLocation()) > FMath::Square(250.f))
    {
        return; // Reject desynced or spoofed origin
    }
    ConsumeAmmoAndPerformServerTrace(MuzzleOrigin, AimDir);
}
```
- Use **Unreliable** `NetMulticast` for cosmetic-only muzzle/impact bursts; enable **Iris** (`bUseIris`) when scaling open-world interest filtering (`WorldPartition` + high actor counts).

**Sources:** https://dev.epicgames.com/documentation/en-us/unreal-engine/networking-and-multiplayer-in-unreal-engine
