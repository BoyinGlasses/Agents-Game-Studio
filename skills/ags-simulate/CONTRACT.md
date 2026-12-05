# ags-simulate — Quantitative Simulation Lab Contract

## Role in Pipeline
Translates GDD math, probability tables, progression curves, and progression/dialogue graphs into deterministic `ags simulate` runs producing `.ags/state/sim-receipt.json` consumed by `ags-design-review` and `ags-gate`.

## Inputs Required
| File / Artifact | Required Fields / Sections | Read-Only? |
|---|---|---|
| `project.yaml` | `genres`, `modes.rigor`, `modes.review_mode`, `modes.automation` | Yes |
| `design/gdd/[system].md` | `## Formulas`, `## Tuning Knobs` (or graph/recipe tables) | Yes |
| `design/registry/entities.yaml` | Cross-system item/stat values (if present) | Yes |

## Preconditions
- Target GDD or input spec contains concrete numeric/graph parameters (placeholder `[To be designed]` inputs return `NOT ASSESSED`).
- Pure-stdlib runner `python .ags/cli.py simulate <engine>` is invoked with deterministic `--seed`.

## Outputs Produced
| File / Artifact | Guaranteed Fields / Sections | Notes |
|---|---|---|
| `.ags/state/sim-receipt.json` | `engine`, `seed`, `input_hash`, `verdict`, `warnings`, `metrics`, `timestamp` | Written automatically by `ags simulate` |
| `design/balance/sim-[engine]-[slug].json` | Reproducible JSON simulation input spec | Optional persistent fixture |

## Hard Constraints & Immutability
- Never hand-forge `.ags/state/sim-receipt.json` or eyeball probability/TTK/inflation numbers without running `ags simulate`.
- Never mutate `design/gdd/*.md` formulas silently; surface before/after simulation deltas for user confirmation first.

## Downstream
- `ags-gate`: checks `.ags/state/sim-receipt.json` at Systems Design / Polish gates when `modes.rigor` is `standard` or `full`.
- `ags-design-review` (`balance`): consumes `sim-receipt.json` metrics and warnings.
