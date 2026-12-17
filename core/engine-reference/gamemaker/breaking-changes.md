# GameMaker 2024.8+ LTS / Monthly Runtime (Modern GML) — Breaking Changes

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

## Modern GML (2.3 -> 2024.8+ LTS / Monthly)
- **Structs, Constructors & Methods**: `function EnemyStats(_hp) constructor { hp = _hp; static take_hit = function(_dmg) { hp -= _dmg; }; }` replaces legacy `ds_map` object tables and `script_execute` state dispatch.
- **`time_source` Subsystem**: Frame- or second-based `time_source_create(time_source_game, ...)` replaces rigid 12-slot `alarm[0..11]` timers for gameplay cooldowns, hitstop recovery, and status effects; remember to call `time_source_destroy()` in `Clean Up`.
- **Feather Static Analyzer**: GameMaker's built-in Feather linter enforces JSDoc type annotations (`/// @param {Real} dmg`) and catches undefined variables/type mismatches at edit time.
- **`.yyp` / `.yy` Project Metadata**: Resource descriptors use trailing-comma relaxed JSON; avoid hand-editing UUID/order arrays when the IDE is open to prevent corrupting resource trees.
- **Audio Effects & Buses (2023–2024+)**: `audio_bus_create()` + `audio_emitter_bus()` + built-in DSP effects (`audio_effect_create(AudioEffectType.LPF2)`) replace manual pitch/gain-only mixing.
