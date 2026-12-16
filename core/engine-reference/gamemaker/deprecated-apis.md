# GameMaker 2024.8+ LTS / Monthly Runtime (Modern GML) — Deprecated APIs

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

| Legacy GML API / Pattern | Modern GML 2024.8+ Replacement |
|---|---|
| `script_execute(state_script)` | Method variables (`state = method(self, state_idle); state();`) |
| `ds_map` for entity/item data | `function Item(_id) constructor { ... }` + `json_stringify`/`json_parse` |
| `game_save()` / `game_load()` | Versioned struct JSON via `buffer_save_async()` / `buffer_load_async()` |
| `ini_open` for complex nested save data | `json_stringify` / `json_parse` (keep `ini_*` only for tiny local settings if needed) |
| Legacy `alarm[0..11]` for dynamic timers | `time_source_create(time_source_game, ...)` (destroyed in `Clean Up`) |
| `surface_set_target(s)` without guard | `if (!surface_exists(s)) s = surface_create(w, h); surface_set_target(s);` |
| `audio_play_sound` with raw gain tweaks only | `audio_bus_create()` + `audio_emitter_bus()` bus hierarchy |
| Destroying handles only in `Destroy` event | Destroy all `ds_*`/surfaces/buffers/time sources in `Clean Up` event |
