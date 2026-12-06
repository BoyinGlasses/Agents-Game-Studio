# ags-world — World Craft, Cameras, Cutscenes & Narrative Contract

## Role in Pipeline
Authors and verifies gameplay camera systems, zero-softlock cutscene shotlists, metric-locked level blockouts, Kishotenketsu/FTUE onboarding flows, and distinct character voice/bark matrices before `ags-plan` story breakdown and `ags-dev` implementation.

## Inputs Required
| File / Artifact | Required Fields / Sections | Read-Only? |
|---|---|---|
| `project.yaml` (+ `project.local.yaml`) | `engine`, `creative.dimension`, `genres`, `modes.review_mode`, `modes.automation` via `preflight ags-world` | Yes |
| `design/gdd/*.md` | Movement metrics, core combat verbs, pacing targets | Yes |
| `design/art/style-bible.yaml` | `style_bible_version: 1`, `dimension`, `lighting.*` | Yes |
| `docs/engine-reference/<engine>/VERSION.md` | Camera/animation/cutscene engine API pins | Yes |

## Preconditions
- Movement dimensions (`hero = 1u` metric kit) must be sourced from GDDs or explicitly confirmed before finalizing level blockouts; absent metrics emit `NOT ASSESSED`.
- All cutscene specs must include the **Cutscene Sandbox Contract** (enter invulnerability/cleanup + `finally` skip/exit input restore).

## Outputs Produced
| File / Artifact | Guaranteed Fields / Sections | Notes |
|---|---|---|
| `design/levels/metric-kit.md` & `<zone>-blockout.md` | Spatial Metric Kit (`>= 2.5x` corridor width), 3-tier landmarks, Kishotenketsu 6-beat map, zero-modal FTUE plan | From `.ags/templates/level-design-document.md` |
| `design/levels/camera-spec.md` | Exponential smoothing formula, turnaround hysteresis, ground-latch Y, occlusion dither, room bounds | Confirmed per `modes.automation` |
| `design/narrative/cutscenes/<scene>-shotlist.md` | Shot table, 180° axis lock, `0.4-0.8s` blend timings, Cutscene Sandbox Contract, subtitle/safe-area cues | From `.ags/templates/cutscene-shotlist.md` |
| `design/narrative/voice-matrix.md` | Per-character voice constraints, `<= 2`-line bark table, cooldown/priority rules, cliché audit | From `.ags/templates/narrative-character-sheet.md` |

## Hard Constraints & Immutability
- Never mutate `design/gdd/**`, `design/art/style-bible.yaml`, `docs/architecture/adr-*.md`, or `.ags/state/*receipt.json`.
- Never write production gameplay/cutscene scripts inside `ags-world`; delegate implementation to `ags-dev`.
- Never approve a cutscene without `Hold-to-Skip` + `finally` input/HUD restoration or a tutorial that locks movement behind multi-paragraph modal text walls.

## Downstream
- `ags-plan`: converts camera, cutscene, blockout, and FTUE specs into `Visual/Feel` and `Logic` stories.
- `ags-vfx`: aligns biome lighting breadcrumbs and Trauma² shake with camera framing and sightlines.
- `ags-localize`: extracts dialogue, barks, and timed cutscene subtitles into localization tables.
