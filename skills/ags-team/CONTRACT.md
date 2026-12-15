# ags-team — Multi-Discipline Team Governance Contract

## Role in Pipeline
Coordinates multi-discipline domain workflows (`audio`, `combat`, `level`, `live-ops`, `narrative`, `polish`, `qa`, `release`, `ui`) under strict **Planning vs Execution** Story Checkpoint governance so multi-agent runs never bypass story approval or verification receipts.

## Inputs Required
| File / Artifact | Required Fields / Sections | Read-Only? |
|---|---|---|
| `project.yaml` (+ permitted `project.local.yaml` overrides) | `team.size`, `modes.rigor`, `modes.review_mode`, `modes.automation`, `engine.name`, `specialists`, `genres`, `project.stage`, `creative.strict_visual_gate`, `platform`, `network.topology` | Yes |
| `design/` & `docs/architecture/` | Governing GDDs, ADRs, `control-manifest.md`, `ethics-policy.md` (`live-ops`) | Planning updates require confirmation |
| `production/epics/**/story-*.md` | Approved `Status: In Progress` story required before any `code_root` edits in Execution mode | Updated via `ags-dev` / `ags-verify` |

## Preconditions
- Pass domain, target and any review override as one argument, e.g. `python .ags/cli.py preflight ags-team "audio main menu --review lean"`. Use the effective `roles.review_mode` for this run. Only `qa` and `release` allow target inference under the playbook. On a `roles.protocol` usage preview, show usage and stop without dispatch.
- **Disclose the active set before Phase 1 and any worker call.** Emit the verbatim `Active set` / `Not spawned` / `Skipped checks` block from [SKILL.md](SKILL.md). Use `roles.team_size` and distinguish the plan (`roles.roster.requested`), mounted names (`roles.roster.active`), exclusions (`roles.roster.skipped`) and missing mounts (`roles.missing`). Read the selected role files and emit `Active Persona(s):` for personas loaded.
- Collect `roles.roster.required_review` votes at the applicable gates. `roles.active_review` only describes mounted required reviewers. Convene the separate `roles.phase_panel` at user decision points only. `roles.consult` supplies advice through the primary. Missing roles or votes require `NOT ASSESSED` for the affected checks. Recommend `ags sync` for missing mounts.
- For `qa`, name the project story path to resolve type and handoff. When `creative.strict_visual_gate_effective` is true, `Visual/Feel`, `UI`, `Asset` or a `Player-facing` handoff requires `visual-critic`. `Audio` requires `tech-artist` under the same rule. Both sign-offs can apply even at `solo`. When false, these reviews are advisory.
- For `studio` release, online features, player data or multiplayer require `security-engineer`. Multiplayer also requires `network-programmer`. When `platform.multiplayer` is unset, only an explicit non-offline topology implies multiplayer. Online service alone does not.
- **Two-Mode Code Governance**:
  - **Planning Mode** (default when no approved `In Progress` story exists): outputs design, architecture, QA, live-ops, or story artifacts ONLY — zero edits inside `code_root` (`src/`, `Assets/`, `Source/`).
  - **Execution Mode** (coding inside `code_root`): requires an approved Story Checkpoint #1 (`Status: In Progress`) and closes exclusively via `ags-verify` Checkpoint #2 (`python .ags/cli.py verify` receipt).

## Outputs Produced
| File / Artifact | Guaranteed Fields / Sections | Notes |
|---|---|---|
| Domain deliverables (`design/`, `production/`, `docs/`) | Verified disk presence before advancing past each phase (`Trigger 0`) | User confirmation before `design/` writes |
| Run or partial report | Actual calls and returns by phase and role, lens parent, artifact or vote, skipped work and reasons | Scheduling, preflight and persona loading alone never prove execution. Missing required evidence prevents a clean pass. |

## Hard Constraints & Immutability
- Respect role sandboxes. Lenses operate through declared core parents. Delegate independent reviews and gates via native harness subagents without writes. Only authorized writers may persist outputs.
- Never spawn `"null"` when `specialists.*` or `engine.name` is unset. Use `roles.engine` and record unavailable required validation as `NOT ASSESSED`.
- Never write production gameplay code inside `code_root` without an approved `In Progress` story (`hook_pre_edit` enforces this mechanically at `rigor: full`).

## Downstream
- `ags-dev` / `ags-verify`: executes and closes stories planned by `ags-team`.
- `ags-design-review` / `ags-localize` / `ags-release`: consumes domain design, narrative, and release artifacts.
