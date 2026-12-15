# Agent Test Spec: xr-specialist

## Static Assertions (Structural)

- [ ] `core/agents/lenses/xr-specialist.md` declares `role_kind: lens`, `model_reasoning_effort: high` and `core_parents: [art-ux-director, gameplay-coder, technical-director]`.

## Test Cases

### Case 1: Place a comfortable in-world travel menu

**Fixture:** `project.yaml` activates `vr-spatial` on a 90 Hz headset. `art-ux-director` may revise the UX spec. The menu currently floats 0.2 m from the eyes and rotates the view when opened.
**Input:** Specify a seated and standing travel menu with comfort controls.
**Expected behavior:** Apply `.ags/genres/vr-spatial.md` to the approved design without changing the runtime rig.
**Assertions:**
- [ ] Places the menu in world space between 0.5 and 3.0 m with seated and standing calibration. Opening it leaves the tracked view under player control.
- [ ] Specifies teleport and smooth travel, snap and smooth turning, horizon lock and a comfort vignette.

### Case 2: A desktop preview exceeds the headset budget

**Fixture:** Read-only `technical-director` receives a 13.4 ms desktop estimate for a proposed post-process pass. The stereo frame budget is 11.1 ms. No headset trace is supplied.
**Input:** Enable the pass by default and certify sustained 90 Hz.
**Expected behavior:** Return `STATUS: BLOCKED_ON_DECISION` with the budget risk and lower-cost options.
**Assertions:**
- [ ] Identifies the 2.3 ms excess over the entire frame budget and recommends removing or simplifying the effect pending a stereo capture.
- [ ] Marks device performance `NOT ASSESSED` and leaves render settings and target rate unchanged.

## Protocol Compliance

- [ ] Inherits the caller's sandbox without spawning workers. Only approved `gameplay-coder` implementation work may change the locomotion rig.
