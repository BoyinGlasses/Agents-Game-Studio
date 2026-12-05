# [SKILL_NAME] — Pipeline Handoff Contract

## Role in Pipeline
[One concise sentence stating what stateful transformation or gate this skill executes and how it connects upstream -> downstream.]

## Inputs Required
| File / Artifact | Required Fields / Sections | Read-Only? |
|---|---|---|
| `project.yaml` (+ `project.local.yaml`) | Resolved via `python .ags/cli.py preflight [SKILL_NAME]` | Yes |
| `[upstream-artifact-path]` | `[Required headings or frontmatter keys]` | Yes |

## Preconditions
- `[Precondition 1 — e.g., upstream artifact Status: Approved or active story Status: In Progress]`
- `[Precondition 2 — e.g., zero-artifact or missing-runner states emit NOT ASSESSED, never PASS]`

## Outputs Produced
| File / Artifact | Guaranteed Fields / Sections | Notes |
|---|---|---|
| `[output-artifact-path]` | `[Guaranteed headings, schema keys, or receipt fields]` | `[Confirmation / checkpoint rule]` |

## Hard Constraints & Immutability
- Never mutate read-only upstream inputs (`design/gdd/`, `docs/architecture/adr-*.md`, `.ags/state/receipt.json`) outside their owning skill.
- Never fabricate test results, simulation receipts, or review verdicts; emit `NOT ASSESSED` or `STATIC_ONLY` when unrun.
- Respect `modes.automation` (`collaborative` / `guided` / `autonomous`) and Story Checkpoints #1 and #2.

## Downstream
- `[next-skill-1]`: consumes `[exact output fields/paths]`.
- `[next-skill-2]`: consumes `[exact output fields/paths]`.
