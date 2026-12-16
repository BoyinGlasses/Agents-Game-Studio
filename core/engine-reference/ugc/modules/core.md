# UGC Platforms — Roblox (Luau `--!strict` + Rojo 7) & UEFN (Fortnite Verse) — Core Module Reference

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

## Roblox Server-Authoritative `OnServerEvent` Validation Pattern
```lua
--!strict
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local purchaseRemote = ReplicatedStorage.Remotes.RequestPurchase :: RemoteEvent

local COOLDOWN_S = 0.5
local lastCall: { [Player]: number } = {}
local ITEM_PRICES: { [string]: number } = { health_potion = 50, iron_sword = 200 }

purchaseRemote.OnServerEvent:Connect(function(player: Player, rawItemId: unknown, rawQty: unknown)
    local now = os.clock()
    if lastCall[player] and (now - lastCall[player]) < COOLDOWN_S then
        return
    end
    lastCall[player] = now

    if typeof(rawItemId) ~= "string" or typeof(rawQty) ~= "number" then
        return
    end
    -- Reject NaN, Infinity, floats, and out-of-range quantities
    if rawQty ~= rawQty or rawQty == math.huge or rawQty < 1 or rawQty > 99 or rawQty % 1 ~= 0 then
        return
    end
    local price = ITEM_PRICES[rawItemId]
    if not price then
        return
    end
    processAuthoritativePurchase(player, rawItemId, rawQty, price * rawQty)
end)
```

## UEFN Verse `<suspends>` & `<decides>` Safe Device Pattern
```verse
using { /Fortnite.com/Devices }
using { /Verse.org/Simulation }

wave_controller := class(creative_device):
    var CurrentWave : int = 0
    var IsRunning : logic = false

    OnBegin<override>()<suspends> : void =
        set IsRunning = true
        RunWaveLoop()

    RunWaveLoop()<suspends> : void =
        loop:
            if (not IsRunning?):
                break
            set CurrentWave += 1
            SpawnWave(CurrentWave)
            # Mandatory yield prevents Verse runtime watchdog abort
            Sleep(0.0)
            WaitForWaveClear()

    TryGetLeadPlayer()<decides><transacts> : player =
        Players := GetPlayspace().GetPlayers()
        Players[0]
```

## Platform Limits & Common Mistakes
| Platform | Hard Budget / Constraint | Common Mistake |
|---|---|---|
| **Roblox** | `RemoteEvent` bandwidth (`~50 KB/s` target per client); DataStore budget (`60 + 10*N` req/min) | Passing `NaN` (`0/0`) or negative prices/quantities through unvalidated `OnServerEvent` handlers |
| **Roblox** | Client scripts in `StarterPlayerScripts` can be inspected/spoofed by exploiters | Putting secret keys, hit validation, or currency awards in `LocalScript` |
| **UEFN** | Island memory thermometer `<= 100,000` (streaming cells + total) | High-poly imported meshes/4K textures blowing the 100k limit before gameplay finishes |
| **UEFN** | Verse `<decides>` rollback semantics (`<transacts>`) | Calling mutating side effects inside failable expressions or omitting `Sleep()` in loops |

**Sources:** https://create.roblox.com/docs/luau | https://dev.epicgames.com/documentation/en-us/uefn/verse-language-reference
