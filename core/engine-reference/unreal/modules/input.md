# Unreal Engine 5.7 — Enhanced Input Reference

**Last verified:** 2026-12-05

## Input Actions & Mapping Contexts
- Legacy `Project Settings -> Input` axis/action bindings are deprecated; bind exclusively via `UInputAction` (`IA_Move`, `IA_Jump`, `IA_Parry`) and prioritized `UInputMappingContext` (`IMC_Default`, `IMC_Vehicle`, `IMC_Menu`) on `UEnhancedInputLocalPlayerSubsystem`.
- Configure deadzone, scalar, and chorded-action `UInputModifier` / `UInputTrigger` assets directly on the `InputAction`/`IMC`, and persist player rebinds via `UEnhancedPlayerMappableKeyProfile`.

**Sources:** https://dev.epicgames.com/documentation/en-us/unreal-engine/enhanced-input-in-unreal-engine
