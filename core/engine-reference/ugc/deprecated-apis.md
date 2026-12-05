# UGC Platforms — Roblox (Luau `--!strict` + Rojo 7) & UEFN (Fortnite Verse) — Deprecated APIs

**Last verified:** 2026-12-05

| Deprecated / Unsafe Pattern | Modern Roblox Luau / UEFN Verse |
|---|---|
| Roblox `wait()` / `spawn()` / `delay()` | `task.wait()` / `task.spawn()` / `task.delay()` |
| Roblox unvalidated `OnServerEvent` args | Strict `typeof(val)` + finite/range/cooldown checks on server |
| Verse bare `Players[0]` outside failure context | `if (FirstPlayer := Players[0]):` (`<decides>` context) |
| Verse `X = 10` mutation | `var X : int = 0` then `set X = 10` |
