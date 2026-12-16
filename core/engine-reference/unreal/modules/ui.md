# Unreal Engine 5.7 — CommonUI, UMG & MVVM Reference

**Last verified:** 2026-12-05 | **Engine:** Unreal Engine 5.7

## CommonUI Activatable Stacks & Gamepad Focus
- **CommonUI Plugin (`UCommonActivatableWidget`, `UCommonButtonBase`, `UCommonInputSubsystem`)**: Standard multi-platform UI architecture across PC, Steam Deck, PS5, Xbox, and Switch. Organize UI into explicit layered stacks (`UCommonActivatableWidgetStack`: `Game` -> `GameMenu` -> `Menu` -> `Modal`) so modal push/pop automatically restores prior gamepad focus and input routing (`GetDesiredInputConfig()`).
- **Mandatory Focus Target Override**: Every focusable `UCommonActivatableWidget` MUST override `NativeGetDesiredFocusTarget()` (or BP `BP_GetDesiredFocusTarget`) returning the initial button/tab widget so gamepad players are never trapped with invisible focus.
- **Automatic Controller Glyph Hot-Swap**: Configure `UCommonInputBaseControllerData` assets for KBM, DualSense, Xbox, and Switch Pro; `UCommonActionWidget` updates prompt icons live on `UCommonInputSubsystem::OnInputMethodChangedNative` with zero manual polling.

## Current API Patterns

### Push-Based UMG Viewmodel (`UMVVMViewModelBase`) — Ban Poll Bindings!
```cpp
UCLASS(BlueprintType)
class MYGAME_API UHudHealthViewModel : public UMVVMViewModelBase
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintPure, FieldNotify)
    float GetHealthPercent() const { return MaxHealth > 0.f ? FMath::Clamp(Health / MaxHealth, 0.f, 1.f) : 0.f; }

    void SetHealth(float NewHealth)
    {
        if (UE_MVVM_SET_PROPERTY_VALUE(Health, FMath::Clamp(NewHealth, 0.f, MaxHealth)))
        {
            UE_MVVM_BROADCAST_FIELD_VALUE_CHANGED(GetHealthPercent);
        }
    }

private:
    UPROPERTY(BlueprintReadOnly, FieldNotify, Getter, meta = (AllowPrivateAccess = "true"))
    float Health = 100.f;

    UPROPERTY(BlueprintReadOnly, FieldNotify, Getter, meta = (AllowPrivateAccess = "true"))
    float MaxHealth = 100.f;
};
```
- **Ban UMG Property Bindings (`TextDelegate`, `PercentDelegate`, `ColorDelegate`)**: Legacy UMG property functions execute EVERY Slate tick even when values never change — push state changes exclusively via **UMG Viewmodel (`UE_MVVM_SET_PROPERTY_VALUE`)** or C++ multicast delegates.
- **Localization (`FText`)**: Wrap 100% of player-visible strings in `LOCTEXT` / `NSLOCTEXT` or `FText::FromStringTable(...)` (NEVER `FString` -> `FText::FromString()` for authored copy) and replace Unreal's default `Roboto` font with a curated project font family covering target locale glyphs.

## Performance, Invalidation & Accessibility Budgets
| Concern | Production Standard | Gotcha |
|---|---|---|
| Widget Tick & Invalidation | Disable `bCanEverTick` on static widgets; wrap stable HUD clusters in `UInvalidationBox` / `URetainerBox` | Do NOT wrap rapidly animating bars inside `UInvalidationBox` (invalidating every frame is slower than normal Slate!) |
| Hit-Test Visibility | Set decorative images/text/containers to `ESlateVisibility::HitTestInvisible` or `SelfHitTestInvisible` | Default `Visible` blocks mouse/touch hover and inflates Slate hit-test grids |
| List Virtualization | Use `UListView` / `UTileView` (`IUserObjectListEntry`) for inventories/leaderboards (`> 20` items) | Spawning 200 `UUserWidget` rows inside a `UScrollBox` hitches frame time and leaks memory |
| Safe Zones & DPI Curve | Wrap root HUDs in `USafeZone` (`3.5–5%` overscan); verify DPI scaling curve across `16:9`, `16:10`, `21:9` | Hardcoded canvas offsets clip HUD corners on ultrawide and consoles |

## Common Mistakes & Gotchas
- Leaving UMG Blueprint property bindings (`GetPercent_0`, `GetText_0`) on HUD widgets (runs Blueprint VM every single render frame).
- Calling `SetInputMode(FInputModeUIOnly())` manually alongside CommonUI stacks (fights `FUIInputConfig` and breaks back-navigation focus restoration).
- Using `FText::FromString()` on English UI literals — invisible to Unreal's Localization Dashboard gather step.
- Shipping Unreal's default Slate `Roboto` font or unstyled grey buttons in production UI.

**Sources:** https://dev.epicgames.com/documentation/en-us/unreal-engine/common-ui-plugin-for-unreal-engine
