# UGC Platforms — Roblox (Luau `--!strict` + Rojo 7) & UEFN (Fortnite Verse) — Breaking Changes

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

## Roblox Luau (2024–2025+)
- **`task` Library Mandatory**: Legacy global `wait()`, `spawn()`, and `delay()` are deprecated (30 Hz throttled and silently delayed under load) — use `task.wait()`, `task.spawn()`, `task.defer()`, and `task.delay()`.
- **New Type Solver & `--!strict`**: Roblox's new Luau type solver enforces stricter type narrowing, explicit generic annotations, and read-only table types — add `--!strict` at the top of every `.luau` module and check with `luau-lsp analyze`.
- **Parallel Luau (`Actor`)**: `task.desynchronize()` / `task.synchronize()` allow multi-threaded simulation, but mutating DataModel properties while desynchronized throws runtime errors.
- **UnreliableRemoteEvent**: Use `UnreliableRemoteEvent` (not `RemoteEvent`) for high-frequency cosmetic/position updates to prevent reliable-channel congestion.

## UEFN / Fortnite Verse (2024–2025+)
- **Explicit Mutation & Failure Contexts**: All variables are immutable unless declared with `var` and mutated via `set X = ...`; failable array/map lookups (`Players[0]`) and `<decides>` functions MUST run inside `if (...):` or `option{...}`.
- **Structured Concurrency (`<suspends>`)**: `sync`, `race`, `rush`, and `branch` replace manual thread handles; long-running loops inside `<suspends>` functions MUST call `Sleep(0.0)` to avoid server timeout kills.
- **Scene Graph (Experimental/Evolving)**: Verify whether your island targets classic Creative Devices (`creative_device`) or Scene Graph entities before mixing APIs.
