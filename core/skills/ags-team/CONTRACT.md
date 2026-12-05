# ags-team — Multi-Discipline Team Governance Contract

## Role in Pipeline
Coordinates multi-discipline domain workflows (`audio`, `combat`, `level`, `live-ops`, `narrative`, `polish`, `qa`, `release`, `ui`) under strict **Planning vs Execution** Story Checkpoint governance so multi-agent runs never bypass story approval or verification receipts.

## Inputs Required
| File / Artifact | Required Fields / Sections | Read-Only? |
|---|---|---|
| `project.yaml` (+ `project.local.yaml`) | `team.size`, `modes.rigor`, `modes.review_mode`, `modes.automation`, `engine.name`, `genres` | Yes |
| `design/` & `docs/architecture/` | Governing GDDs, ADRs, `control-manifest.md`, `ethics-policy.md` (`live-ops`) | Planning updates require confirmation |
| `production/epics/**/story-*.md` | Approved `Status: In Progress` story required before any `code_root` edits in Execution mode | Updated via `ags-dev` / `ags-verify` |

## Preconditions
- **Active-Set Disclosure**: Every run emits the verbatim `Active set` / `Not spawned` / `Skipped checks` block before Phase 1.
- **Two-Mode Code Governance**:
  - **Planning Mode** (default when no approved `In Progress` story exists): outputs design, architecture, QA, live-ops, or story artifacts ONLY — zero edits inside `code_root` (`src/`, `Assets/`, `Source/`).
  - **Execution Mode** (coding inside `code_root`): requires an approved Story Checkpoint #1 (`Status: In Progress`) and closes exclusively via `ags-verify` Checkpoint #2 (`python .ags/cli.py verify` receipt).

## Outputs Produced
| File / Artifact | Guaranteed Fields / Sections | Notes |
|---|---|---|
| Domain deliverables (`design/`, `production/`, `docs/`) | Verified disk presence before advancing past each phase (`Trigger 0`) | User confirmation before `design/` writes |

## Hard Constraints & Immutability
- Never spawn `"null"` when `specialists.*` or `engine.name` is unset — record `NOT ASSESSED`.
- Never write production gameplay code inside `code_root` without an approved `In Progress` story (`hook_pre_edit` enforces this mechanically at `rigor: full`).

## Downstream
- `ags-dev` / `ags-verify`: executes and closes stories planned by `ags-team`.
- `ags-design-review` / `ags-localize` / `ags-release`: consumes domain design, narrative, and release artifacts.
