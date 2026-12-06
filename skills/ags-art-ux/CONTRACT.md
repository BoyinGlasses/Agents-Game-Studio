# ags-art-ux — Art Direction, Style Lock, Asset Pipeline & UX Contract

## Role in Pipeline
Authors visual identity (`art-bible.md`), locks machine-readable `design/art/style-bible.yaml` + Master Anchors (`style-lock`), specifies and post-processes 2D/3D assets (`asset-spec`, `asset-produce`), designs game UI/HUD/accessibility specs (`ux-design`), and coordinates independent read-only audits (`asset-audit`, `ux-review`).

## Inputs Required
| File / Artifact | Required Fields / Sections | Read-Only? |
|---|---|---|
| `project.yaml` (+ `project.local.yaml`) | `engine`, `creative.dimension`, `platform.*`, `modes.review_mode`, `modes.automation` via `preflight ags-art-ux` | Yes |
| `design/gdd/game-concept.md` & `design/gdd/*.md` | Visual pillars, UI/Audio/Visual Requirements | Yes |
| `design/art/style-bible.yaml` | `style_bible_version: 1`, `palette`, `typography`, `lighting`, `sprites_2d`, `assets_3d` (post `style-lock`) | Owned by `style-lock` |

## Preconditions
- Mass 2D animation or 3D mesh production requires locked `design/art/style-bible.yaml` + `design/art/anchors/*` approved via `VC-VISUAL-QA`.
- Any external image/3D generation API call unconditionally prompts the user regardless of `modes.automation`.
- `asset-audit` and `ux-review` are strictly read-only and emit `NOT ASSESSED` whenever required inputs or measurements are absent.

## Outputs Produced
| File / Artifact | Guaranteed Fields / Sections | Notes |
|---|---|---|
| `design/art/art-bible.md` & `design/art/style-bible.yaml` | 9 visual sections + executable `style_bible_version: 1` contract + `design/art/anchors/*` | From `.ags/templates/style-bible-template.md` |
| `design/assets/{entity-inventory,asset-manifest}.md` & `specs/*.md` | Global `ASSET-NNN`, studio naming, AI provenance (`human | ai-assisted | ai-generated`), raw backups in `design/assets/raw/` | Confirmed per `modes.automation` |
| `design/ux/*.md` & `design/accessibility-requirements.md` | Non-slop game UI, curated + fallback fonts, gamepad focus, safe areas, WCAG tier | Accessibility writes strictly to `design/accessibility-requirements.md` |
| Read-only Audit / UX Review Reports | `ags media check all` metrics, `NOT ASSESSED` gaps, verdicts | Never mutates project files |

## Hard Constraints & Immutability
- Never mutate `design/gdd/**`, `docs/architecture/adr-*.md`, or `.ags/state/*receipt.json`.
- Never self-grade production visuals: `AD-VISUAL`, `UX-FLOW`, `VC-VISUAL-QA`, and `AD-PHASE-GATE` MUST run under strictly read-only `visual-critic`.
- Never store `_raw` mesh/sprite backups inside runtime `assets/`/`Assets/`/`Content/` (stage raw inputs in `design/assets/raw/`).

## Downstream
- `ags-vfx`: consumes `style-bible.yaml` lighting/palette/dimension locks for shaders and color scripts.
- `ags-plan` / `ags-dev` / `ags-verify`: turns asset/UI specs into `Asset` and `UI` stories verified by `ags media check all` + `visual-critic`.
