---
name: ags-vfx
description: "Use when authoring lighting color scripts, look-dev shader recipes, particle VFX budgets, kinesthetic 3Cs and 6-channel juice timing matrices, or auditing shaders and post-processing. Do NOT use when authoring art bibles or UI specs (-> ags-art-ux), designing cameras or levels (-> ags-world), or authoring audio bibles (-> ags-audio)."
---

# Look-Dev, Shaders, Lighting, VFX & Game Feel

Owns 2D/3D lighting and biome color scripts (`lookdev-lighting`), branchless `NaN`-safe production shaders (`shader-recipe`), particle and overdraw budgets (`vfx-particles`), kinesthetic 3Cs + 6-channel synchronized impact polish (`juice-matrix`), and static/visual look-dev audits (`audit`).

## Contract

- **Inputs**: `project.yaml`, `design/art/style-bible.yaml`, `design/art/art-bible.md`, `design/gdd/*.md`, `docs/engine-reference/<engine>/VERSION.md`, `.ags/templates/lookdev-shader-spec.md`, `.ags/templates/juice-matrix.md`, `.ags/rules/shader-code.md`, `.ags/rules/lighting-postprocess.md`, `.ags/rules/vfx-particles.md`, `.ags/rules/animation-3cs.md`.
- **Roles**: `tech-artist` (lenses: `vfx-specialist`, `lighting-artist`, `tech-animator`), `game-designer` (lens: `combat-feel-designer`), `art-ux-director` (color script alignment), `visual-critic` (independent review: `LF-LOOKDEV-JUICE`, `VC-VISUAL-QA`).
- **Outputs**: `design/art/lookdev-shader-spec.md`, `design/art/juice-matrix.md`, `design/art/color-script.md`, read-only Look-Dev & Shader Audit Report, `production/qa/evidence/<slug>/*.png`, `production/session-state/active.md`.
- **Verification**: `python .ags/cli.py media check shader [target]` (single file or project sweep), `python .ags/cli.py media check value <viewport.png>`, `python .ags/cli.py check creativity`, `python .ags/cli.py media check all` (writes `.ags/state/media-receipt.json`), and independent `visual-critic` verdicts on `.ags/gates/lf-lookdev-juice.md` (`LF-LOOKDEV-JUICE`) and `.ags/gates/vc-visual-qa.md` (`VC-VISUAL-QA`).
- **Next Skill**: `ags-plan` (Visual/Feel stories), `ags-dev` (shader/VFX/3Cs implementation), `ags-verify` (evidence review), `ags-world` (camera/cutscene framing), or `ags-gate`.

## Preflight

Run once at startup and hold resolved settings (`engine`, `creative.dimension`, `modes.review_mode`, `modes.automation`):

```bash
python .ags/cli.py preflight ags-vfx [mode] --brief
```

- **Persona Load**: Read the active `preflight.roles` persona brief (`.ags/roles/<role>.md` plus relevant `lenses`/`engine` roles) before Phase 1, emit `Active Persona(s): ...`, and pass `python .ags/cli.py brief ags-vfx --role <role>` when delegating read-only review roles via native harness subagents.

| Mode | Trigger | Reference |
|---|---|---|
| `lookdev-lighting` | Act/biome color script, Deakins/Fowkes lighting, 2D/3D HDR & depth fog (`ags-world` `parallax-and-depth.md`) | [references/lighting-and-color-script.md](references/lighting-and-color-script.md) |
| `shader-recipe` | 14 multi-engine `NaN`-safe shader recipes (Colored-Shadow LUT, *Dead Cells* 2D, Depth Fog) | [references/shader-recipes.md](references/shader-recipes.md) |
| `vfx-particles` | Riot VFX craft, Alpha Erosion, 5-layer impacts, pooling & `<= 3 Hz` flash caps | [references/juice-timing-matrix.md](references/juice-timing-matrix.md) |
| `juice-matrix` | Kinesthetic 3Cs (coyote/buffer/gravity/nudge) + 6-channel impact matrix | [references/juice-timing-matrix.md](references/juice-timing-matrix.md) |
| `audit` | Read-only shader safety, value squint, clear-color, hitstop & flash audit | [references/lighting-and-color-script.md](references/lighting-and-color-script.md) |

## Phases

### 1. Style Lock & Engine Pipeline Pinning
- Read `design/art/style-bible.yaml` (`dimension`, `palette`, `lighting.*`) and `docs/engine-reference/<engine>/VERSION.md`. If `style-bible.yaml` is missing, announce the gap and recommend `ags-art-ux style-lock` before locking shader or lighting values.
- Split pipeline architecture strictly by `creative.dimension`:
  - **2D (`2d`)**: Lock `tonemapper: LINEAR` on pixel art to preserve exact sRGB swatches; enable selective `hdr_2d` bloom (`bloom_threshold >= 1.0`) only for emissives (`modulate > 1.0`); require grounded 2D contact shadows under actors.
  - **3D / 2.5D (`3d` / `2.5d`)**: Use linear HDR workflow with `AgX`/`ACES`, warm-key/cool-fill polarity, bounded auto-exposure (`<= 2.0 EV` span), `bloom_threshold >= 1.0`, reflection probes, GI/lightmaps, and shadow cascade tuning.
- Ban unconfigured engine clear colors (`#4D4D4D` Godot grey, `#314D79` Unity blue) on every production viewport.

### 2. Authoring Look-Dev, Shaders, VFX & Juice Artifacts
- **`lookdev-lighting`**: Follow [references/lighting-and-color-script.md](references/lighting-and-color-script.md) (and pair 2D/2.5D depth layering with `ags-world` `parallax-and-depth.md`). Author biome color script and populate `.ags/templates/lookdev-shader-spec.md` -> `design/art/lookdev-shader-spec.md` with 60-30-10 value hierarchy, key/fill Kelvin temperatures, motivated Deakins/Fowkes shadow craft, fog density, exposure bounds, and `dark_mood` rules.
- **`shader-recipe`**: Follow [references/shader-recipes.md](references/shader-recipes.md). Author multi-engine shader specifications (`.gdshader`, `.hlsl`/`.shader`, `.usf`/`.ush`, `.wgsl`/`.glsl`) enforcing `: source_color`/`[MainColor]` linear tags, `clamp`/`saturate` before every `pow()`, `filter_nearest` on pixel-art samplers, zero texture fetches in hot loops, and PSO warmup lists.
- **`vfx-particles` / `juice-matrix`**: Follow [references/juice-timing-matrix.md](references/juice-timing-matrix.md) and `.ags/templates/juice-matrix.md` -> `design/art/juice-matrix.md`. Lock kinesthetic 3Cs (Coyote `80-120ms`, Input Buffer `100-150ms`, asymmetric jump gravity, corner nudge) before layering the 6-channel Juice Matrix (Anticipation, Local-First Hitstop, Visual Impact, Trauma² Camera, Layered Audio, Dual-Motor Haptics). Ban `time_scale = 0` paired with scaled timers; cap allied VFX alpha and `<= 3 Hz` screen flash with a `screen_shake_scale` accessibility toggle.
- Confirm file writes per `modes.automation` (`collaborative` confirms structure first; `guided`/`autonomous` writes design specs and summarizes). Never write engine gameplay source code inside `ags-vfx` — hand implementation off to `ags-dev`.

### 3. Read-Only Audit & Independent Visual Critique
- **`audit`** (strictly read-only): Run `python .ags/cli.py media check shader [target]` (single file or project sweep), `python .ags/cli.py media check value <viewport.png>`, `python .ags/cli.py media check all --no-receipt` (run `media check all` without `--no-receipt` to write `media-receipt.json`), and `python .ags/cli.py check creativity`. Never invent measurements for absent shaders or screenshots — report `NOT ASSESSED`.
- **Independent Gate**: In `full` review mode (or `production`+ polish), dispatch `visual-critic` (strictly `read-only`, never self-graded by `tech-artist` or `art-ux-director`) against `.ags/gates/lf-lookdev-juice.md` (`LF-LOOKDEV-JUICE`) and `.ags/gates/vc-visual-qa.md` (`VC-VISUAL-QA`) with fresh viewport captures and `media-receipt.json` full `media_hash`.
- Update `production/session-state/active.md` and route to `ags-plan` or `ags-dev` ([CONTRACT.md](CONTRACT.md)).

## Gate & Verdict

- **Verdict Precedence**: `FAIL` (`REJECT`) > `CONCERNS` > `NOT ASSESSED` > `PASS` (`APPROVE`).
- **`NOT ASSESSED`**: Emitted whenever `style-bible.yaml`, viewport screenshots, shader files, or `visual-critic` sign-off are absent or unmeasured — outranks `PASS`/`APPROVE` and ranks below `CONCERNS`/`FAIL`.
- **`FAIL` / `REJECT`**: Any `NaN`-prone `pow()`, unconfigured engine clear-color void, clipped bloom whitewash, `time_scale = 0` hitstop deadlock, `> 3 Hz` flash hazard, or failed `media check value`/`shader` check blocks progression.
