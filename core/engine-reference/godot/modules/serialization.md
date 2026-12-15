# Godot 4.6 — Serialization, Saves & `.uid` Sidecars

**Last verified:** 2026-12-05

## 1. Security Warning: NEVER Load Untrusted `.tres` / `.res` Saves

`ResourceLoader.load("user://save.tres")` executes embedded `GDScript` sub-resources on load — an arbitrary code execution (RCE) vulnerability when players share save files or mods!

- **Read-only bundled data (`res://`)**: Use custom `Resource` subclasses (`.tres`) with `@export` properties and typed `Dictionary[StringName, int]`.
- **Player saves & user-writable files (`user://`)**: Use `FileAccess` + `JSON.parse_string()` (or `FileAccess.store_buffer` binary schemas / `ConfigFile` for settings).

## 2. Versioned saves and interrupted replacement (`user://`)

Store each golden save as a separate JSON object. `ags check save-compat` checks integer `save_version` fields and adjacent migrator names in source or tests. Run the load test below to check the data.

`tests/fixtures/saves/v1.json`
```json
{"save_version":1,"player_health":73,"gold":9,"energy":37}
```

`tests/fixtures/saves/v2.json`
```json
{"save_version":2,"player_health":73,"gold":9,"stamina_max":37}
```

Use a single writer per slot. Godot parses JSON numbers as floats. Check for whole values before converting to `int` so the next export still has an integer version. In `src/save_manager.gd` use project-owned slot paths under `user://`.

```gdscript
class_name SaveManager
extends RefCounted

const CURRENT_SAVE_VERSION: int = 2

static func migrate_v1_to_v2(old: Dictionary) -> Dictionary:
    var out := old.duplicate(true)
    out["stamina_max"] = out["energy"]
    out.erase("energy")
    out["save_version"] = 2
    return out

static func _decode(raw: Variant) -> Dictionary:
    if not raw is Dictionary:
        return {}
    var version: Variant = raw.get("save_version")
    if not (version is int or version is float):
        return {}
    var data: Dictionary
    if version == 1 and raw.has("energy"):
        data = migrate_v1_to_v2(raw)
    else:
        data = raw.duplicate(true)
    if data.get("save_version") != CURRENT_SAVE_VERSION:
        return {}
    data["save_version"] = int(data["save_version"])
    for key in ["player_health", "gold", "stamina_max"]:
        var n: Variant = data.get(key)
        var limit := 2147483647 if key == "gold" else 9999
        if not (n is int or n is float) or not (n >= 0 and n <= limit) or n != int(n):
            return {}
        data[key] = int(n)
    return data

static func _read(path: String) -> Dictionary:
    if not FileAccess.file_exists(path):
        return {}
    var json := JSON.new()
    if json.parse(FileAccess.get_file_as_string(path)) != OK:
        return {}
    return _decode(json.data)

static func load_save(slot_path: String) -> Dictionary:
    var data := _read(slot_path)
    if data.is_empty():
        data = _read(slot_path + ".bak")
        if not data.is_empty():
            push_warning("Recovered backup for " + slot_path)
    return data

static func write_save(slot_path: String, payload: Dictionary) -> Error:
    var data := _decode(payload)
    if data.is_empty():
        return ERR_INVALID_DATA
    var text := JSON.stringify(data)
    var tmp_path := slot_path + ".tmp"
    var bak_path := slot_path + ".bak"
    var file := FileAccess.open(tmp_path, FileAccess.WRITE)
    if file == null:
        return FileAccess.get_open_error()
    var stored := file.store_string(text)
    file.flush()
    var err := file.get_error()
    file.close()
    if err != OK:
        return err
    if not stored or FileAccess.get_file_as_string(tmp_path) != text:
        return ERR_FILE_CANT_WRITE
    var rotate := FileAccess.file_exists(slot_path)
    if rotate:
        if _read(slot_path).is_empty():
            return ERR_FILE_CORRUPT  # Keep a good backup and the unreadable original.
        err = DirAccess.rename_absolute(slot_path, bak_path)
        if err != OK:
            return err
    err = DirAccess.rename_absolute(tmp_path, slot_path)
    if err != OK and rotate:
        var restored := DirAccess.rename_absolute(bak_path, slot_path)
        if restored != OK:
            push_error("Restore failed (%s). Keep %s for recovery." % [restored, bak_path])
    return err
```

The two renames leave a gap. On restart, try the live file first, then validate and migrate `.bak` if the live file is absent or unreadable. Ignore uncommitted `.tmp` files. An empty result means no usable save. Preserve unreadable or newer saves for inspection before authorizing a replacement. `flush()` and read-back alone cannot guarantee durability after power loss.

### Check migration, export, reload and recovery

Run `godot --headless --script tests/save_roundtrip.gd`. This test uses a scratch slot and exits with code 1 on failure.

```gdscript
extends SceneTree

const Saves = preload("res://src/save_manager.gd")

func _init() -> void:
    quit(0 if _check_save() else 1)

func _check_save() -> bool:
    var fixtures := "res://tests/fixtures/saves/"
    var slot := "user://roundtrip_%s.json" % OS.get_process_id()
    for path in [slot, slot + ".bak", slot + ".tmp"]:
        if FileAccess.file_exists(path):
            return false
    var old := Saves.load_save(fixtures + "v1.json")
    var expected: Variant = JSON.parse_string(FileAccess.get_file_as_string(fixtures + "v2.json"))
    if old.is_empty() or old != Saves.load_save(fixtures + "v2.json"):
        return false
    if Saves.write_save(slot, old) != OK or Saves.load_save(slot) != old:
        return false
    if JSON.parse_string(FileAccess.get_file_as_string(slot)) != expected:
        return false
    var pending := old.duplicate(true)
    pending["gold"] += 1
    if Saves.write_save(slot, pending) != OK or Saves.load_save(slot) != pending:
        return false
    # Recreate the gap after rotation, with the newer save still in .tmp.
    if DirAccess.rename_absolute(slot, slot + ".tmp") != OK or Saves.load_save(slot) != old:
        return false
    var broken := FileAccess.open(slot, FileAccess.WRITE)
    if broken == null:
        return false
    var stored := broken.store_string("{")
    broken.close()
    if not stored or Saves.load_save(slot) != old:
        return false
    if Saves.write_save(slot, pending) != ERR_FILE_CORRUPT or Saves.load_save(slot) != old:
        return false
    for path in [slot, slot + ".bak", slot + ".tmp"]:
        if DirAccess.remove_absolute(path) != OK:
            return false
    return true
```

## 3. Godot 4.4–4.6 `.uid` Sidecars & Typed Dictionaries

- **`.uid` Sidecars**: Godot 4.4+ generates `<script_or_shader>.uid` files alongside `.gd`, `.gdshader`, and raw assets so `uid://...` references survive file moves without breaking scenes. **Always commit `*.uid` files to git!**
- **Typed Dictionaries (4.4+)**: Prefer `var inventory: Dictionary[StringName, int] = {}` on `Resource` definitions for editor inspector safety and zero untyped `Variant` lookups.

**Sources:**
- https://docs.godotengine.org/en/stable/tutorials/io/saving_games.html
- https://docs.godotengine.org/en/4.6/classes/class_fileaccess.html
- https://docs.godotengine.org/en/4.6/classes/class_diraccess.html
- https://docs.godotengine.org/en/4.6/classes/class_json.html
