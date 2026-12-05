# ags-gtm — Commercial Funnel & Store Compliance Contract

## Role in Pipeline
Prepares truthful commercial store positioning, public playtest/demo telemetry funnels, trailer/presskit specs, and legal/rating/AI-provenance compliance reports feeding `ags-release`.

## Inputs Required
| File / Artifact | Required Fields / Sections | Read-Only? |
|---|---|---|
| `project.yaml` | `genres`, `platform.cert_targets`, `network.topology`, `modes.automation` | Yes |
| `design/gdd/game-concept.md` | Core fantasy, pillars, target audience, USP | Yes |
| `design/assets/asset-manifest.md` | Asset list + `Provenance: human \| ai-assisted \| ai-generated` (`compliance` mode) | Yes |

## Preconditions
- Store and presskit claims must trace to approved GDDs or verified builds (zero fabricated feature counts).
- `compliance` mode runs `python .ags/cli.py check compliance` and `python .ags/cli.py check assets` deterministically.

## Outputs Produced
| File / Artifact | Guaranteed Fields / Sections | Notes |
|---|---|---|
| `production/gtm/store-page-spec.md` | `<300`-char hook, 20-tag Steam cluster, capsule hierarchy, screenshot beat plan | `hook-store` mode |
| `production/gtm/compliance-report-[date].md` | IARC/ESRB/PEGI triggers, Odds disclosure check, GDPR/COPPA status, OSS/Font/AI provenance table, Verdict | `compliance` mode |

## Hard Constraints & Immutability
- Never modify source code, `project.yaml` cert targets without confirmation, or `asset-manifest.md` provenance tags silently to mask compliance failures.
- Uninspected third-party packages, fonts, or store hardware checks MUST be marked `NOT ASSESSED`.

## Downstream
- `ags-release`: consumes `production/gtm/compliance-report-*.md` and `store-page-spec.md` during `release-checklist` and `launch-checklist`.
