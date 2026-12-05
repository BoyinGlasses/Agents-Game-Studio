---
paths:
  - "src/save/**"
  - "Assets/Scripts/Save/**"
  - "Source/*/Save/**"
  - "**/*save*/**"
  - "**/*persist*/**"
---

# Save System, Migration & Serialization Security Rules

- **Mandatory schema versioning**: Every save payload MUST carry an integer `save_version` (`1, 2, ...`) with pure, monotonic step migrators (`migrate_v1_to_v2`) covered by golden fixtures in `tests/fixtures/saves/` (`ags check save-compat`).
- **Atomic write-temp-rename**: Write saves to `<slot>.tmp`, flush/fsync, optionally compute CRC32/SHA-256 integrity header, keep `.bak` of prior valid save, then atomically `os.replace` / rename — never truncate live save files in place.
- **Safe deserialization ONLY**: Parse untrusted saves strictly as data (`JSON`, `MessagePack`, `Protobuf`, binary reader with bounds checks). **FORBIDDEN**: `.NET BinaryFormatter`, Python `pickle`, or Godot `ResourceLoader.load()` on user-writable `.tres`/`.res` files (arbitrary GDScript execution vector).
- **Cloud & platform quotas**: Keep save payloads compact, compress delta chunks for open-world games, and handle corrupted/tampered slots gracefully by offering `.bak` recovery rather than crashing on boot.
