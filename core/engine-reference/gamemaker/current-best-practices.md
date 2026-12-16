# GameMaker 2024.8+ LTS / Monthly Runtime (Modern GML) — Current Best Practices

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

## Strict Resource Cleanup & Surface Safety
- **Destroy Every Native Handle in `Clean Up`**: Structs and arrays are garbage-collected in modern GML, but `ds_list`, `ds_map`, `ds_grid`, `ds_priority`, `surface`, `buffer`, `part_system`, `vertex_buffer`, `audio_emitter`, and `time_source` are NOT — destroy EVERY handle inside the instance's `Clean Up` event (runs on `instance_destroy()`, room end, and game end).
- **Guard Surfaces Before Every Draw**: Surfaces live in volatile VRAM (lost on alt-tab, window resize, or mobile backgrounding). Always check `if (!surface_exists(surf)) { surf = surface_create(w, h); }` immediately before `surface_set_target(surf)`.
- **Separate Simulation (`Step`) from Rendering (`Draw` / `Draw GUI`)**: Never mutate gameplay HP, timers, or positions inside `Draw` events; lock HUD scaling independently with `display_set_gui_size(gui_w, gui_h)`.

## Texture Pages, Saves & Input
- **Texture Groups**: Partition sprites/fonts into per-biome or per-stage Texture Groups (`texturegroup_load` / `texturegroup_unload`) to prevent expensive texture-page swaps (`draw_flush`) mid-frame.
- **Versioned Async Saves**: Serialize a struct with `save_version: 1` via `json_stringify()` and write via `buffer_save_async()` — never use `game_save()` (breaks across builds/patches) or `ini_*` for nested inventory data.
- **Method-Based State Machines**: Bind state handlers once (`state = method(self, state_idle)`) and invoke `state()` inside `Step` instead of large `switch` + `script_execute` tables.
