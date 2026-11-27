# Unreal Engine 5.7 — Save & Serialization Module Reference

**Last verified:** 2026-11-27
**Engine target:** Unreal Engine 5.7 (C++20 & Blueprint `USaveGame`)

---

## Overview

Unreal Engine 5.7 persistence and serialization mechanisms:
- **`USaveGame` + `UGameplayStatics` Slot APIs** (RECOMMENDED for player saves): Async/sync slot serialization into `Saved/SaveGames/` (`AsyncSaveGameToSlot`, `AsyncLoadGameFromSlot`, `SaveGameToSlot`, `LoadGameFromSlot`).
- **`UPROPERTY(SaveGame)` + Proxy Archive**: Binary state snapshot of dynamic world/actor properties via `FMemoryWriter` / `FMemoryReader` and `FObjectAndNameAsStringProxyArchive` with `Ar.ArIsSaveGame = true`.
- **`FJsonSerializer` / `FJsonObjectConverter`**: Structured JSON config, cloud-save payloads, and cross-platform DTO exchange (`FJsonObjectConverter::JsonObjectStringToUStruct`).
- **`UDataAsset` / `UDataTable`**: Authoring-time read-only tuning assets under `/Content/Data/` — never mutate as runtime save state.

---

## Safe `USaveGame` & `FArchive` Pattern

```cpp
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "MySaveGame.generated.h"

UCLASS()
class UMySaveGame : public USaveGame
{
    GENERATED_BODY()

public:
    UPROPERTY(VisibleAnywhere, Category = "Save")
    int32 SaveSchemaVersion = 1;

    UPROPERTY(VisibleAnywhere, Category = "Save")
    int32 PlayerHealth = 100;

    void ValidateLoadedBounds()
    {
        PlayerHealth = FMath::Clamp(PlayerHealth, 0, 9999);
    }
};
```

### Safe Slot Sanitization & Async Load

```cpp
#include "Kismet/GameplayStatics.h"
#include "Misc/Paths.h"

static bool IsSafeSlotName(const FString& SlotName)
{
    if (SlotName.IsEmpty() || SlotName.Len() > 64)
    {
        return false;
    }
    if (SlotName.Contains(TEXT("..")) || SlotName.Contains(TEXT("/")) ||
        SlotName.Contains(TEXT("\\")) || SlotName.Contains(TEXT(":")))
    {
        return false;
    }
    return FPaths::ValidatePath(SlotName);
}
```

### Bounded Custom `FArchive` Deserialization

When overriding `Serialize(FArchive& Ar)` or reading `FMemoryReader` buffers:
- Check `Ar.IsError()` and remaining buffer length (`Ar.TotalSize() - Ar.Tell()`) BEFORE calling `TArray::SetNumUninitialized` or allocating buffers from serialized counts (prevents OOM crashes on corrupted or tampered save files).
- Version custom binary formats with `FCustomVersionRegistration` (`Ar.UsingCustomVersion(...)`) so older saves migrate cleanly.

---

## Security Audit Floor Patterns (`ags-diagnose security`)

Scan `Source/**/*.h` and `Source/**/*.cpp` for these sourced serialization entrypoints:
- **SaveGame APIs**: `USaveGame`, `SaveGameToSlot`, `AsyncSaveGameToSlot`, `LoadGameFromSlot`, `AsyncLoadGameFromSlot`, `SaveGameToMemory`, `LoadGameFromMemory`
- **Archive & Raw File I/O**: `FArchive`, `FMemoryReader`, `FMemoryWriter`, `FObjectAndNameAsStringProxyArchive`, `FFileHelper::LoadFileToArray`, `FFileHelper::LoadFileToString`, `FFileHelper::SaveArrayToFile`, `IPlatformFile`, `Serialize(`
- **JSON & Dynamic Class Loading**: `FJsonSerializer`, `FJsonObjectConverter`, `JsonObjectStringToUStruct`, `StaticLoadClass`, `StaticLoadObject`, `FSoftClassPath`

### Mandatory Security Checks
1. **Slot & path traversal guard**: Reject `..`, `/`, `\`, and drive colons in any user-facing `SlotName` or `FFileHelper` path before loading/saving.
2. **No arbitrary class instantiation**: Never pass unvalidated strings from save files or JSON directly into `StaticLoadClass` / `StaticLoadObject` without checking against an explicit asset/class allowlist.
3. **Allocation & stat bounds**: Cap serialized array lengths in `FArchive` reads before allocating, check `Ar.IsError()`, and clamp gameplay attributes (`ValidateLoadedBounds()`) after load.
4. **No plaintext credentials**: Never persist auth tokens, session tickets, or API keys in `USaveGame` or `GConfig` (`Saved/Config/`).

---

## Sources
- https://dev.epicgames.com/documentation/en-us/unreal-engine/saving-and-loading-your-game-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/serialization-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/json-in-unreal-engine
