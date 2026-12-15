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

`ags check save-compat` scans JSON fixtures and adjacent migrator names in source or tests. Export each fixture as a JSON object with an integer `save_version`. Keep native property names stable for existing binary slots. Map `SaveSchemaVersion` explicitly at the JSON boundary.

`tests/fixtures/saves/v1.json`
```json
{"save_version":1,"player_health":73,"gold":9,"energy":37}
```

`tests/fixtures/saves/v2.json`
```json
{"save_version":2,"player_health":73,"gold":9,"stamina_max":37}
```

In `MySaveGame.h`, keep the generated header last.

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
    int32 SaveSchemaVersion = 2;

    UPROPERTY(VisibleAnywhere, Category = "Save")
    int32 PlayerHealth = 100;
    UPROPERTY() int32 Gold = 0;
    UPROPERTY() int32 StaminaMax = 0;

    void ValidateLoadedBounds()
    {
        PlayerHealth = FMath::Clamp(PlayerHealth, 0, 9999);
        Gold = FMath::Max(Gold, 0);
        StaminaMax = FMath::Clamp(StaminaMax, 0, 9999);
    }
};
```

### Check migration, native reload and JSON export

Add `Json` to the module dependencies. In a `.cpp` under `Source/`, call `TestSaveRoundTrip` from an Automation Test with the absolute fixture directory. Fail the test on `false`. The compact writer and golden file use the same field order so the comparison also checks integer spelling.

```cpp
#include "MySaveGame.h"
#include "Dom/JsonObject.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Policies/CondensedJsonPrintPolicy.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

static TSharedPtr<FJsonObject> migrate_v1_to_v2(const FJsonObject& Old)
{
    if (!Old.HasTypedField<EJson::Number>(TEXT("energy"))) return nullptr;
    auto Next = MakeShared<FJsonObject>();
    Next->Values = Old.Values;
    Next->SetNumberField(TEXT("stamina_max"), Old.GetNumberField(TEXT("energy")));
    Next->RemoveField(TEXT("energy"));
    Next->SetNumberField(TEXT("save_version"), 2);
    return Next;
}

static UMySaveGame* LoadFixture(const FString& Text)
{
    TSharedPtr<FJsonObject> Data;
    if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Data) || !Data ||
        !Data->HasTypedField<EJson::Number>(TEXT("save_version"))) return nullptr;
    if (Data->GetNumberField(TEXT("save_version")) == 1) Data = migrate_v1_to_v2(*Data);
    if (!Data || Data->GetNumberField(TEXT("save_version")) != 2) return nullptr;
    auto ReadInt = [&](const TCHAR* Key, int32& Out) {
        if (!Data->HasTypedField<EJson::Number>(Key)) return false;
        const double N = Data->GetNumberField(Key);
        if (!(N >= MIN_int32 && N <= MAX_int32) || N != int32(N)) return false;
        Out = int32(N);
        return true;
    };
    auto* Save = NewObject<UMySaveGame>();
    if (!ReadInt(TEXT("save_version"), Save->SaveSchemaVersion) ||
        !ReadInt(TEXT("player_health"), Save->PlayerHealth) || !ReadInt(TEXT("gold"), Save->Gold) ||
        !ReadInt(TEXT("stamina_max"), Save->StaminaMax)) return nullptr;
    Save->ValidateLoadedBounds();
    return Save;
}

static bool TestSaveRoundTrip(const FString& Dir)
{
    FString Old, Expected, Exported;
    if (!FFileHelper::LoadFileToString(Old, *(Dir / TEXT("v1.json"))) ||
        !FFileHelper::LoadFileToString(Expected, *(Dir / TEXT("v2.json")))) return false;
    UMySaveGame* Save = LoadFixture(Old);
    TArray<uint8> Bytes;
    if (!Save || !UGameplayStatics::SaveGameToMemory(Save, Bytes)) return false;
    auto* Loaded = Cast<UMySaveGame>(UGameplayStatics::LoadGameFromMemory(Bytes));
    if (!Loaded || Loaded->SaveSchemaVersion != 2) return false;
    Loaded->ValidateLoadedBounds();
    auto Writer = TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Exported);
    Writer->WriteObjectStart();
    Writer->WriteValue(TEXT("save_version"), Loaded->SaveSchemaVersion);
    Writer->WriteValue(TEXT("player_health"), Loaded->PlayerHealth);
    Writer->WriteValue(TEXT("gold"), Loaded->Gold);
    Writer->WriteValue(TEXT("stamina_max"), Loaded->StaminaMax);
    Writer->WriteObjectEnd();
    return Writer->Close() && Exported == Expected.TrimStartAndEnd();
}
```

### Safe slot names and interrupted saves

Keep the last verified slot while writing an alternate slot. Check the completion result, reload, cast and validate before committing the new generation. Test a failed write and a corrupt candidate. Both must recover the previous generation. Test historical `.sav` files separately with their native migrators. The JSON test exercises only the current binary layout.

```cpp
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
- https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/UGameplayStatics?application_version=5.7
