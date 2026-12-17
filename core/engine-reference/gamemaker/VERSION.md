# GameMaker 2024.8+ LTS / Monthly Runtime (Modern GML) — Version Reference

| Field | Value |
|-------|-------|
| **Engine Pack** | GameMaker 2024.8+ LTS / Monthly Runtime (Modern GML) |
| **Support Tier** | Tier-2 |
| **Engine Version (gamemaker)** | 2024.8 |
| **Installed at pin time** | NOT DETERMINED — `ags-settings` probes installed toolchain. |
| **Last verified** | 2026-12-05 |
| **Risk Level** | HIGH (verify post-cutoff APIs below before emitting code) |

## Summary
The `gamemaker` row records the reference series (`2024.8+` LTS / Monthly GML runtime). Modern GML supports constructors, structs, static methods, `time_source`, and `try`/`catch` — verify IDE vs Runtime version parity in Preferences before authoring `.yyp` changes.

## Tier-2 Pack Scope & Verification
- **Static checks**: `ags verify` scans `.gml` files for unmanaged `ds_*`/surface/buffer leaks (missing `Clean Up` destruction), `Draw`-event state mutation, and deprecated `script_execute` / `game_save` calls.
- **Headless / Bridge**: GameMaker runs headless-first (`ags bridge` does not inject a live editor plugin); configure `commands.build` / `commands.test` via Igor CLI (`Igor.exe`) when available.

Cross-reference `breaking-changes.md`, `current-best-practices.md`, `deprecated-apis.md`, and `modules/core.md` before writing engine code.
