# Skill Test Spec: ags-vfx

## Skill Summary

`ags-vfx` authors and audits 2D sRGB vs 3D HDR lighting and biome color scripts, branchless `NaN`-safe multi-engine shader blueprints, particle/overdraw budgets, kinesthetic 3Cs (coyote, buffer, asymmetric gravity, corner nudge), and 6-channel synchronized impact Juice Matrices.

## Static Assertions (Structural)

- [ ] Valid frontmatter (`name: ags-vfx`, `description` with `Use when` and `Do NOT use`)
- [ ] `<= 220` lines in `SKILL.md` and `<= 80` lines in `CONTRACT.md`
- [ ] Contains `## Contract`, `## Preflight`, `## Phases`, `## Gate & Verdict`
- [ ] Dispatches strictly read-only `visual-critic` for `.ags/gates/lf-lookdev-juice.md` (`LF-LOOKDEV-JUICE`) and `.ags/gates/vc-visual-qa.md` (`VC-VISUAL-QA`)

## Director Gate Checks

| Gate ID | Trigger condition | Mode guard |
|---|---|---|
| LF-LOOKDEV-JUICE | After lighting/shader/juice spec or polish capture | full review mode / strict_visual_gate active |
| VC-VISUAL-QA | Viewport value squint & visual QA verification | full review mode / strict_visual_gate active |

## Test Cases

### Case 1: 2D vs 3D lighting pipeline split and biome color script
- **Fixture**: `project.yaml` (`creative.dimension: 2d`), `design/art/style-bible.yaml` (`render_mode: pixel_art`)
- **Input**: `ags-vfx lookdev-lighting`
- **Assertions**:
  - [ ] Locks `tonemapper: LINEAR` for 2D pixel-art sRGB fidelity with selective `hdr_2d` bloom (`>= 1.0`) and grounded 2D contact shadows
  - [ ] Bans unconfigured engine clear colors (`#4D4D4D` / `#314D79`) and verifies via `ags media check value`

### Case 2: NaN-safe shader recipe and Local Entity Hitstop law
- **Fixture**: `project.yaml` (`engine.name: Godot`), `design/art/style-bible.yaml`
- **Input**: `ags-vfx juice-matrix`
- **Assertions**:
  - [ ] Specifies Coyote (`80-120ms`), Input Buffer (`100-150ms`), asymmetric jump gravity, and 6-channel Juice Matrix
  - [ ] Enforces Local Entity Hitstop and bans `Engine.time_scale = 0.0` paired with scaled timers
  - [ ] Enforces `<= 3 Hz` flash cap and `screen_shake_scale` accessibility toggle

### Case 3: Missing `style-bible.yaml` emits `NOT ASSESSED`
- **Fixture**: `design/art/style-bible.yaml` absent
- **Input**: `ags-vfx audit`
- **Assertions**:
  - [ ] Emits `NOT ASSESSED` (never clean `PASS`) and routes to `ags-art-ux style-lock`
