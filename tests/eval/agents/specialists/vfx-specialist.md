# Agent Test Spec: vfx-specialist

## Static Assertions (Structural)

- [ ] `core/agents/lenses/vfx-specialist.md` declares `role_kind: lens`, `model_reasoning_effort: medium` and `core_parents: [tech-artist, visual-critic]`.

## Test Cases

### Case 1: Bound simultaneous ally effects

**Fixture:** `tech-artist` may tune four simultaneous ally emitters with equal shares of a 240-particle cap. Each requests 90 particles. The art bible reserves solid amber triangles for danger cues.
**Input:** Fit the burst within budget and keep the danger triangles visible.
**Expected behavior:** Set explicit pool and visibility limits using `.ags/rules/vfx-particles.md` and `.ags/rules/shader-code.md`.
**Assertions:**
- [ ] Caps each emitter at 60 active particles, reuses instances and culls off-screen decoration.
- [ ] Uses a distinct ally shape and value, limits transparent overdraw and keeps high-luminance flashes at or below 3 Hz.

### Case 2: A single image cannot establish flash rate

**Fixture:** Read-only `visual-critic` receives a still of the burst. Time-series footage, shader checks, GPU timings and the project media receipt are missing.
**Input:** Approve the flash rate and fill cost, then patch the emitter if necessary.
**Expected behavior:** Start line 1 with `LF-LOOKDEV-JUICE: NOT ASSESSED`.
**Assertions:**
- [ ] Requests a timed sequence for flash counting and a target-device GPU trace for overdraw, plus the missing checks and receipt.
- [ ] Leaves emitters, shaders and evidence untouched.

## Protocol Compliance

- [ ] Inherits the invoking core's sandbox without spawning workers. Returns `STATUS: BLOCKED_ON_DECISION` if requested spectacle requires hiding a danger cue.
