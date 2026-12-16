# UGC Platforms — Roblox (Luau `--!strict` + Rojo 7) & UEFN (Fortnite Verse) — Current Best Practices

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

## Roblox Luau Security & Persistence
- **Hostile-Client Assumption**: Treat 100% of `RemoteEvent.OnServerEvent` and `RemoteFunction.OnServerInvoke` parameters as attacker-crafted. Validate `typeof(arg)`, check `arg == arg` (rejects `NaN`!) and finite numeric bounds, enforce per-player rate limits, and verify server-owned inventory/cooldowns before mutating state.
- **Session-Locked DataStores**: Wrap `DataStoreService` reads/writes with retry/backoff, `UpdateAsync` (never blind `SetAsync`), `BindToClose` graceful flush, and session locking (e.g., `ProfileStore` / `ProfileService`) to prevent item duplication across server hops.
- **Rojo 7 Source-of-Truth**: Keep all `.luau` scripts under Git (`src/server/`, `src/client/`, `src/shared/`) synced via `default.project.json` and linted with `selene` + `stylua` + `luau-lsp`.

## UEFN Verse Architecture & Island Budgets
- **Memory Thermometer (`<= 100,000` Units)**: Budget streaming cells (`World Partition` HLODs) and reuse instanced props/materials early — islands exceeding `100,000` memory cannot publish!
- **Persistence (`weak_map(player, my_data)`)**: Store player progression in `<persistable>` structs/classes with forward-compatible defaults; never mutate fields destructively without versioning.
- **Zero Unhandled `<decides>`**: Keep failure scopes tight (`if (Player := Players[0], Agent := agent[Player]):`) and clean up subscriptions when players leave (`GetPlayspace().PlayerRemovedEvent()`).
