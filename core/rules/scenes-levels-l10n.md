---
paths:
  - "**/*.tscn"
  - "**/*.unity"
  - "**/*.prefab"
  - "**/*.umap"
  - "locales/**"
  - "localization/**"
---

# Scenes, Prefabs, Levels & Localization Hygiene Rules

- **Sub-scene / nested-prefab granularity**: Break world levels, HUDs, and characters into modular sub-scenes/prefabs/One-File-Per-Actor chunks so two branches never collide on one monolithic scene file.
- **UID / GUID stability**: Commit Godot `.uid` and Unity `.meta` files alongside their assets; never regenerate or hand-edit GUIDs on referenced assets, and coordinate binary `.umap`/`.uasset` edits via Git LFS file locking (`git lfs lock`).
- **Zero hardcoded UI strings**: Every player-visible label in scenes, prefabs, and scripts MUST bind a stable localization key (`UI_MENU_PLAY`) with ICU plural/gender parameters (`{count}`) and `+30–40%` German/Russian text-expansion layout headroom (`ags check l10n`).
- **Font & RTL readiness**: Bundle fallback CJK/Cyrillic/Arabic glyph atlases for target locales and respect `string-freeze.sha256` once localization freeze begins.
