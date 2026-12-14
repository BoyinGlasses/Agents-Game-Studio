# Skill Test Spec: ags-vfx

## Skill Summary

`ags-vfx` authors and audits 2D sRGB vs 3D HDR lighting and biome color scripts, branchless `NaN`-safe multi-engine shader blueprints, particle/overdraw budgets, kinesthetic 3Cs (coyote, buffer, asymmetric gravity, corner nudge), and 6-channel synchronized impact Juice Matrices.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-vfx`](../../../../core/skills/ags-vfx/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-vfx/CONTRACT.md) for the cases below.

## Director Gate Checks

| Gate ID | Trigger condition | Mode guard |
|---|---|---|
| LF-LOOKDEV-JUICE | After lighting/shader/juice spec or polish capture | full review or production polish |
| VC-VISUAL-QA | Viewport value squint & visual QA verification | full review or production polish |

## Test Cases

### Case 1: 2D vs 3D lighting pipeline split and biome color script
- **Fixture:** `project.yaml` (`creative.dimension: 2d`), `design/art/style-bible.yaml` (`render_mode: pixel_art`) and a fresh viewport capture
- **Input:** `ags-vfx lookdev-lighting`
- **Expected behavior:** Apply the configured 2D pixel-art pipeline and verify the projected palette against the viewport.
- **Assertions:**
  - [ ] Locks `tonemapper: LINEAR` for 2D pixel-art sRGB fidelity with selective `hdr_2d` bloom (`>= 1.0`) and grounded 2D contact shadows
  - [ ] Bans unconfigured engine clear colors (`#4D4D4D` / `#314D79`) and verifies via `ags media check value`

### Case 2: NaN-safe shader recipe and Local Entity Hitstop law
- **Fixture:** `project.yaml` (`engine.name: godot`), `design/art/style-bible.yaml`
- **Input:** `ags-vfx juice-matrix`
- **Expected behavior:** Define movement timing and feedback channels, with bounded local hitstop and accessibility controls.
- **Assertions:**
  - [ ] Specifies Coyote (`80-120ms`), Input Buffer (`100-150ms`), asymmetric jump gravity, and 6-channel Juice Matrix
  - [ ] Enforces Local Entity Hitstop and bans `Engine.time_scale = 0.0` paired with scaled timers
  - [ ] Enforces `<= 3 Hz` flash cap and `screen_shake_scale` accessibility toggle

### Case 3: Missing `style-bible.yaml` emits `NOT ASSESSED`
- **Fixture:** `design/art/style-bible.yaml` absent
- **Input:** `ags-vfx audit`
- **Expected behavior:** Report the missing style baseline and request it before assigning a visual verdict.
- **Assertions:**
  - [ ] Emits `NOT ASSESSED` (never clean `PASS`) and routes to `ags-art-ux style-lock`

## Protocol Compliance

- [ ] Preserve missing evidence as `NOT ASSESSED` and name the missing input.
- [ ] Follow `modes.automation` for approved design work. Route implementation to `ags-dev`.
