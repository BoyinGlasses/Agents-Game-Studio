# Godot Plugin Reference — LimboAI (`BTPlayer` & `LimboHSM`)

**Last verified:** 2026-12-05

## Overview
LimboAI is a C++ GDExtension providing high-performance **Behavior Trees** (`BTPlayer`) and **Hierarchical State Machines** (`LimboHSM`) shared via a typed `Blackboard`.

## Usage Rules
- **Blackboard Keys**: Declare all `BlackboardPlan` keys (`target_node`, `aggro_range`, `cooldown_ready`) explicitly in the editor plan resource rather than untyped ad-hoc strings.
- **Custom `BTAction` / `BTCondition`**:
  ```gdscript
  @tool
  extends BTAction

  @export var move_speed: float = 6.0

  func _tick(delta: float) -> Status:
      var target: Node3D = blackboard.get_var(&"target", null)
      if target == null:
          return FAILURE
      agent.velocity = agent.global_position.direction_to(target.global_position) * move_speed
      agent.move_and_slide()
      return RUNNING
  ```
- Keep `_tick(delta)` allocation-free; combine high-level `LimboHSM` states (`Patrol`, `Combat`, `Stunned`) with modular `BTState` subtrees.

**Sources:** https://limboai.readthedocs.io/
