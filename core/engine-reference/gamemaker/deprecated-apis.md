# GameMaker 2024.8+ LTS / Monthly Runtime (Modern GML) — Deprecated APIs

**Last verified:** 2026-12-05

| Legacy GML | Modern GML 2024+ |
|---|---|
| `script_execute` state indices | Method variables (`state = method(self, state_idle)`) |
| `ds_map` for object structs | `function Item() constructor` + `json_stringify`/`json_parse` |
| `game_save()` / `ini_open` for complex saves | Versioned JSON via `buffer_save_async` |
