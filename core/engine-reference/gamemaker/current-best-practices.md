# GameMaker 2024.8+ LTS / Monthly Runtime (Modern GML) — Current Best Practices

**Last verified:** 2026-12-05

- Destroy every `ds_*`, `surface`, `buffer`, `part_system`, and `time_source` in `Clean Up`; check `surface_exists()` before drawing.
