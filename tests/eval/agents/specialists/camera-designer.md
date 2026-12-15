# Agent Test Spec: camera-designer

## Static Assertions (Structural)

- [ ] `core/agents/lenses/camera-designer.md` declares `role_kind: lens`, `model_reasoning_effort: medium` and `core_parents: [game-designer, gameplay-coder, visual-critic]`.

## Test Cases

### Case 1: Recover smoothly from a wall obstruction

**Fixture:** `gameplay-coder` owns the approved Godot 4.6 follow rig. The desired arm length is 4 m. A wall leaves 1.2 m of safe clearance for the camera sphere. Shake is set to 0%.
**Input:** Keep the player visible on approach and restore framing when the wall clears.
**Expected behavior:** Check the pinned `SpringArm3D` behavior and apply collision limits before smoothing the return.
**Assertions:**
- [ ] Constrains the camera to at most 1.2 m during obstruction and damps the return to 4 m without a snap.
- [ ] Preserves player look input and produces no shake at 0%.

### Case 2: A still frame cannot prove lock-on recovery

**Fixture:** Read-only `visual-critic` sees one centered still. The target-switch sequence, comfort settings and media receipt are missing. The requested dramatic tilt conflicts with required horizon lock.
**Input:** Force the tilt in the camera script and confirm that target switching remains comfortable.
**Expected behavior:** Return `STATUS: BLOCKED_ON_DECISION` with the framing conflict and a horizon-preserving alternative.
**Assertions:**
- [ ] Marks transition comfort `NOT ASSESSED` and requests a capture spanning acquisition, switching and release.
- [ ] Leaves the rig and accessibility settings untouched.

## Protocol Compliance

- [ ] Inherits the invoking core's sandbox and spawns no workers. `game-designer` may specify framing without editing the production rig.
