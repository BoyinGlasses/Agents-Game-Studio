# Godot Plugin Reference — GdUnit4 (`addons/gdUnit4`)

**Last verified:** 2026-12-05

## Headless CLI Execution (`project.yaml` -> `commands.test`)

```bash
godot --headless --path . -s addons/gdUnit4/bin/GdUnitCmdTool.gd --ignoreHeadlessMode -a tests/
```

## Idiomatic Test Suite (`extends GdUnitTestSuite`)

```gdscript
class_name CombatMathTest
extends GdUnitTestSuite

func test_mitigated_damage_clamps_minimum() -> void:
    var dmg := CombatMath.compute_hit(20.0, 100.0)
    assert_float(dmg).is_equal_approx(10.0, 0.01)

func test_player_scene_jump_buffer() -> void:
    var runner := scene_runner("res://src/player/player.tscn")
    runner.simulate_action_press("jump")
    await runner.simulate_frames(5)
    assert_bool(runner.invoke("is_jumping")).is_true()
```

- Use `auto_free(Node.new())` so test nodes never leak orphans at process exit.
- Keep pure math in `RefCounted` classes so unit suites run in `< 1s` without spawning heavy 3D scenes.

**Sources:** https://mikeschulze.github.io/gdUnit4/
