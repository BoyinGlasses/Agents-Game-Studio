# GameMaker 2024.8+ LTS / Monthly Runtime (Modern GML) — Core Module Reference

**Last verified:** 2026-12-05

## Memory Safety, `Draw GUI` & Texture Groups
- Never mutate game state inside `Draw` events; isolate HUD scaling via `display_set_gui_size` and organize sprites into per-stage Texture Groups.
