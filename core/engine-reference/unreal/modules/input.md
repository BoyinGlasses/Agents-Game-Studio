# Unreal Engine 5.7 — Enhanced Input Reference

**Last verified:** 2026-12-05 | **Engine:** Unreal Engine 5.7

## Enhanced Input Architecture (Legacy Input Deprecated)
- **Mandatory Enhanced Input**: Legacy `Project Settings -> Input` `BindAction`/`BindAxis` on `UInputComponent` is deprecated. Bind strictly via `UInputAction` (`IA_Move`, `IA_Jump`, `IA_Parry`, `IA_Look`) and prioritized `UInputMappingContext` (`IMC_Default`, `IMC_Combat`, `IMC_Vehicle`, `IMC_Menu`) registered on `UEnhancedInputLocalPlayerSubsystem`.
- **Context Priorities & Layering**: Push temporary contexts (`IMC_Vehicle` at priority `10`, `IMC_Menu` at priority `20`) above `IMC_Default` (`0`) and remove them on exit rather than scattering boolean `if (bInMenu)` checks across every action callback.
- **Data-Driven Modifiers & Triggers**: Configure `UInputModifierDeadZone` (radial `0.15..0.925`), `UInputModifierSwizzleAxis`, `UInputModifierNegate`, `UInputTriggerPressed`, `UInputTriggerHold`, and `UInputTriggerChordAction` directly on the asset — zero hand-coded deadzone math in Character C++.

## Current API Patterns

### Binding `UInputAction` & Pushing Mapping Contexts in C++
```cpp
void AMyPlayerController::SetupInputComponent()
{
    Super::SetupInputComponent();

    if (UEnhancedInputLocalPlayerSubsystem* Subsys =
            ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
    {
        Subsys->ClearAllMappings();
        Subsys->AddMappingContext(DefaultMappingContext, /*Priority=*/0);
    }

    if (UEnhancedInputComponent* EIC = Cast<UEnhancedInputComponent>(InputComponent))
    {
        EIC->BindAction(IA_Move, ETriggerEvent::Triggered, this, &AMyPlayerController::HandleMove);
        EIC->BindAction(IA_Parry, ETriggerEvent::Started, this, &AMyPlayerController::HandleParryPressed);
        EIC->BindAction(IA_Look, ETriggerEvent::Triggered, this, &AMyPlayerController::HandleLook);
    }
}

void AMyPlayerController::HandleMove(const FInputActionValue& Value)
{
    const FVector2D Axis = Value.Get<FVector2D>();
    if (APawn* P = GetPawn())
    {
        // Project input onto camera yaw basis
        const FRotator YawRot(0.f, GetControlRotation().Yaw, 0.f);
        P->AddMovementInput(FRotationMatrix(YawRot).GetUnitAxis(EAxis::X), Axis.Y);
        P->AddMovementInput(FRotationMatrix(YawRot).GetUnitAxis(EAxis::Y), Axis.X);
    }
}
```

### Runtime Player Key Remapping (`UEnhancedInputUserSettings`)
- Enable **User Settings** in Project Settings (`Enhanced Input -> Enable User Settings`) and mark player-rebindable mappings with `PlayerMappableKeySettings` (unique `MappingName`).
- Persist and mutate keybinds via `UEnhancedInputUserSettings::MapPlayerKey` / `UnMapPlayerKey` / `SaveSettings()` on `UEnhancedPlayerMappableKeyProfile` (replaces deprecated UE 5.1 `FPlayerMappableKeyOptions`).

## Triggers, Latency & Accessibility Budgets
| Concern | Recommended Setup | Gotcha |
|---|---|---|
| Single-Press Combat (`Jump`, `Parry`) | `ETriggerEvent::Started` (or `Triggered` with `UInputTriggerPressed`) | Binding `ETriggerEvent::Triggered` with default `Down` trigger fires EVERY frame held! |
| Mouse Look vs Stick Look | Separate `IA_LookMouse` (raw delta, no `DeltaSeconds`) and `IA_LookStick` (`ScaleByDeltaTime` modifier) | Scaling mouse delta by `DeltaSeconds` ruins aim feel across varying frame rates |
| Pause Menu Input | Enable `bTriggerWhenPaused = true` on `IA_Pause` only; pair with CommonUI `ECommonInputMode::Menu` | Without `bTriggerWhenPaused`, players cannot unpause with the same button |
| Input Buffering & GAS | Forward `UInputAction` tags to `UAbilitySystemComponent` via `AbilityInputTagPressed` / `Released` | Keep a `100–150ms` input buffer for attack/jump during hitstop or landing frames |

## Common Mistakes & Gotchas
- Binding combat actions to `ETriggerEvent::Triggered` without a `Pressed` trigger (fires continuously every tick while held).
- Adding `DefaultMappingContext` in `BeginPlay()` on a `Pawn` instead of `PawnClientRestart()` / `PlayerController` (breaks on server-owned pawns, respawn, and vehicle possession).
- Using deprecated `UPlayerMappableInputConfig` (`PMI`) instead of `UEnhancedInputUserSettings` + `UEnhancedPlayerMappableKeyProfile` (UE 5.3–5.7 standard).
- Ignoring `UCommonInputSubsystem::OnInputMethodChangedNative` — HUD button icons stay stuck on keyboard keys when the player picks up a controller.

**Sources:** https://dev.epicgames.com/documentation/en-us/unreal-engine/enhanced-input-in-unreal-engine
