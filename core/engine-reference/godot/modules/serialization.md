# Godot 4.6 — Serialization, Saves & `.uid` Sidecars

**Last verified:** 2026-12-05

## 1. Security Warning: NEVER Load Untrusted `.tres` / `.res` Saves

`ResourceLoader.load("user://save.tres")` executes embedded `GDScript` sub-resources on load — an arbitrary code execution (RCE) vulnerability when players share save files or mods!

- **Read-only bundled data (`res://`)**: Use custom `Resource` subclasses (`.tres`) with `@export` properties and typed `Dictionary[StringName, int]`.
- **Player saves & user-writable files (`user://`)**: Use `FileAccess` + `JSON.parse_string()` (or `FileAccess.store_buffer` binary schemas / `ConfigFile` for settings).

## 2. Atomic Versioned Save Pattern (`user://`)

```gdscript
class_name SaveManager
extends RefCounted

const CURRENT_SAVE_VERSION: int = 2

static func write_save_atomic(slot_path: String, payload: Dictionary) -> Error:
    payload["save_version"] = CURRENT_SAVE_VERSION
    var tmp_path := slot_path + ".tmp"
    var bak_path := slot_path + ".bak"
    var file := FileAccess.open(tmp_path, FileAccess.WRITE)
    if file == null:
        return FileAccess.get_open_error()
    file.store_string(JSON.stringify(payload, "\t"))
    file.flush()
    file.close()
    if FileAccess.file_exists(slot_path):
        DirAccess.rename_absolute(ProjectSettings.globalize_path(slot_path), ProjectSettings.globalize_path(bak_path))
    return DirAccess.rename_absolute(ProjectSettings.globalize_path(tmp_path), ProjectSettings.globalize_path(slot_path))

static func load_save(slot_path: String) -> Dictionary:
    if not FileAccess.file_exists(slot_path):
        return {}
    var raw := FileAccess.get_file_as_string(slot_path)
    var parsed: Variant = JSON.parse_string(raw)
    if typeof(parsed) != TYPE_DICTIONARY:
        return {}
    return _migrate(parsed as Dictionary)

static func _migrate(data: Dictionary) -> Dictionary:
    var ver := int(data.get("save_version", 1))
    if ver < 2:
        data = migrate_v1_to_v2(data)
    return data

static func migrate_v1_to_v2(old: Dictionary) -> Dictionary:
    var out := old.duplicate(true)
    out["stamina_max"] = int(out.get("energy", 100))
    out.erase("energy")
    out["save_version"] = 2
    return out
```

## 3. Godot 4.4–4.6 `.uid` Sidecars & Typed Dictionaries

- **`.uid` Sidecars**: Godot 4.4+ generates `<script_or_shader>.uid` files alongside `.gd`, `.gdshader`, and raw assets so `uid://...` references survive file moves without breaking scenes. **Always commit `*.uid` files to git!**
- **Typed Dictionaries (4.4+)**: Prefer `var inventory: Dictionary[StringName, int] = {}` on `Resource` definitions for editor inspector safety and zero untyped `Variant` lookups.

**Sources:**
- https://docs.godotengine.org/en/stable/tutorials/io/saving_games.html
