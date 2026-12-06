# ags-vfx — Look-Dev, Shaders, Lighting & Juice Contract

## Role in Pipeline
Authors and audits executable lighting/color-script specs, `NaN`-safe shader blueprints, particle budgets, kinesthetic 3Cs, and 6-channel Juice Matrices before `ags-dev` Visual/Feel stories and independent `visual-critic` verification.

## Inputs Required
| File / Artifact | Required Fields / Sections | Read-Only? |
|---|---|---|
| `project.yaml` (+ `project.local.yaml`) | `engine`, `creative.dimension`, `modes.rigor`, `modes.review_mode`, `modes.automation` via `preflight ags-vfx` | Yes |
| `design/art/style-bible.yaml` | `style_bible_version: 1`, `dimension`, `palette`, `lighting.*` | Yes |
| `design/art/art-bible.md` | Mood, palette intent, visual pillars | Yes |
| `docs/engine-reference/<engine>/VERSION.md` | Render pipeline & shader API pins | Yes |

## Preconditions
- `design/art/style-bible.yaml` must exist before locking final shader colors, bloom thresholds, or exposure bounds; if absent, emit `NOT ASSESSED` for palette/lighting alignment and route to `ags-art-ux style-lock`.
- Every engine shader/lighting API claim must be pinned to `docs/engine-reference/<engine>/` or marked `NOT SOURCEABLE`.

## Outputs Produced
| File / Artifact | Guaranteed Fields / Sections | Notes |
|---|---|---|
| `design/art/lookdev-shader-spec.md` | 2D vs 3D pipeline lock, biome color script, tonemap/exposure/bloom bounds, shader safety table, PSO warmup manifest | From `.ags/templates/lookdev-shader-spec.md` |
| `design/art/juice-matrix.md` | 3Cs timing kit (coyote, buffer, gravity, nudge), 6-channel Juice Matrix, Local Hitstop law, `<= 3 Hz` photosensitivity & `screen_shake_scale` caps | From `.ags/templates/juice-matrix.md` |
| Read-only Audit Report (`audit` mode) | `media check shader`/`value` metrics, `check creativity` hitstop findings, `NOT ASSESSED` gaps | Strictly read-only |

## Hard Constraints & Immutability
- Never mutate `design/art/style-bible.yaml`, `design/gdd/**`, `docs/architecture/adr-*.md`, or `.ags/state/*receipt.json`.
- Never write production gameplay/shader code inside `ags-vfx`; delegate code changes to approved `ags-dev` stories.
- Never self-approve `LF-LOOKDEV-JUICE` or `VC-VISUAL-QA`; independent `read-only` `visual-critic` owns both gates.
- Never approve `time_scale = 0` paired with scaled timers, unguarded `pow()`, default clear-color voids, or `> 3 Hz` flashes.

## Downstream
- `ags-plan`: converts shader, lighting, VFX, and juice specs into `Type: Visual/Feel` stories.
- `ags-dev` / `ags-verify`: implements specs and verifies via `ags media check shader/value/all` + `visual-critic`.
- `ags-world`: aligns camera look-ahead, Trauma² shake, and cutscene lighting with the locked color script.
