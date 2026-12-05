# Unreal Engine 5.7 — CommonUI, UMG & MVVM Reference

**Last verified:** 2026-12-05

## CommonUI Activatable Stacks & MVVM
- Build multi-platform menus and HUDs on **CommonUI** (`UCommonActivatableWidget`, `UCommonButtonBase`, `UCommonInputSubsystem`) so KBM and Gamepad focus restoration + controller glyph switching work out of the box.
- **Ban UMG Property Poll Bindings**: Never bind widget properties (`TextDelegate`, `PercentDelegate`) that execute every render frame — push state changes through **UMG Viewmodel (`UMVVMViewModelBase`, `UE_MVVM_SET_PROPERTY_VALUE`)** or C++ delegates, and wrap all player-visible strings in `FText` (`LOCTEXT` / String Tables).

**Sources:** https://dev.epicgames.com/documentation/en-us/unreal-engine/common-ui-plugin-for-unreal-engine
