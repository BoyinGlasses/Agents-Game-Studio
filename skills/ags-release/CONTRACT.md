# ags-release — Release Checklists, Patch Notes & Hotfix Contract

## Role in Pipeline
Executes pre-release and launch readiness verification across `platform.cert_targets`, generates git-verified changelogs and player patch notes, scopes day-one patches, and governs emergency `S1/S2` hotfixes.

## Inputs Required
| File / Artifact | Required Fields / Sections | Read-Only? |
|---|---|---|
| `project.yaml` | `platform.cert_targets`, `platform.cert_tier`, `engine.name`, `modes.rigor`, `modes.automation` | Yes |
| `production/gtm/compliance-report-*.md` | Rating, privacy, OSS/font & AI-provenance checks (`ags-gtm` / `check compliance`) | Yes |
| `.ags/state/receipt.json` & git history | Fresh `verify` receipt + verified game commit provenance | Yes |

## Preconditions
- `release-checklist`, `launch-checklist`, `day-one-patch`, and `hotfix` require explicit user invocation; `day-one-patch` and `hotfix` prompt collaboratively at every gate regardless of `modes.automation`.
- `hotfix` applies strictly to `S1/S2` live blockers (redirect `S3/S4` to `ags-bugs`) and manages `.ags/state/hotfix.lock` only during approved emergency code edits, removing the lock before closure.

## Outputs Produced
| File / Artifact | Guaranteed Fields / Sections | Notes |
|---|---|---|
| `production/releases/release-checklist-[version].md` | Scanned denominators, `check lfs/l10n/assets/compliance` results, `[?]` legend for `NOT ASSESSED`, `CERT-READINESS` status | `release-checklist` |
| `docs/CHANGELOG.md` & `docs/patch-notes/[version].md` | Verified `used [X] of [Y] commits` provenance | `changelog` / `patch-notes` |
| `production/hotfixes/hotfix-[date]-[slug].md` | Root cause, regression test, release + main backport verification | `hotfix` |

## Hard Constraints & Immutability
- Never report bare `0` hits or `[x]` over missing inputs (`[?]` + `NOT ASSESSED` mandatory).
- Never merge hotfixes, create release tags, or deploy without explicit user confirmation.

## Downstream
- `ags-gate` (`release`), `ags-gtm` (`compliance`), or post-launch monitoring (`production/releases/`).
