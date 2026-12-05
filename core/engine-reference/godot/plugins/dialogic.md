# Godot Plugin Reference — Dialogic 2 (`addons/dialogic`)

**Last verified:** 2026-12-05

## Integration Contract
- Author branching dialogue in `.dtl` text timelines and `.dch` character resources; never embed raw story prose inside `.gd` combat/UI scripts.
- Connect gameplay triggers cleanly via `Dialogic.signal_event`:
  ```gdscript
  func _ready() -> void:
      Dialogic.signal_event.connect(_on_dialogic_signal)

  func start_npc_conversation(timeline_id: String) -> void:
      Dialogic.start(timeline_id)

  func _on_dialogic_signal(argument: Variant) -> void:
      if argument == "grant_quest_key":
          QuestManager.unlock(&"crypt_key")
  ```
- Export CSV translation tables through Dialogic's Localization tab (`ags check l10n`) and verify branching flag reachability via `python .ags/cli.py simulate graph-solver`.

**Sources:** https://docs.dialogic.coppolaemilio.com/
