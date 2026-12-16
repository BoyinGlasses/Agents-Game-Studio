# UGC Platforms — Roblox (Luau `--!strict` + Rojo 7) & UEFN (Fortnite Verse) — Deprecated APIs

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

| Deprecated / Unsafe Pattern | Modern Roblox Luau / UEFN Verse |
|---|---|
| Roblox `wait()` / `spawn()` / `delay()` | `task.wait()` / `task.spawn()` / `task.delay()` / `task.defer()` |
| Roblox unvalidated `OnServerEvent` args | Strict `typeof(val)` + `val == val` (NaN guard) + finite range + cooldown checks |
| Roblox `DataStore:SetAsync()` for player saves | `DataStore:UpdateAsync()` with session lock (`ProfileStore`) + `BindToClose` |
| Roblox `RemoteEvent` for high-frequency VFX/pos | `UnreliableRemoteEvent` |
| Roblox `Instance.new("Part", parent)` (2-arg form) | Set all properties first, then assign `part.Parent = parent` last |
| Verse bare `Players[0]` outside failure context | `if (FirstPlayer := Players[0]):` (`<decides>` context) |
| Verse `X = 10` mutation | `var X : int = 0` then `set X = 10` |
| Verse tight `loop:` inside `<suspends>` without yield | Include `Sleep(0.0)` (or event `Await()`) on every iteration |
