# Team Playbook: Combat (`ags-team combat`)

Orchestrates design, engine-validated architecture, parallel implementation, integration, QA validation, and sign-off for a combat feature.

## Argument & Role Mapping

- **Argument check**: Requires `[combat feature description]` (e.g., `melee parry system`, `ranged weapon spread`). If omitted, output usage (`ags-team combat <combat feature description>`) and stop immediately without reading project files or spawning roles.
- **Decision Points**: Follow `modes.automation` (`collaborative` asks at every gate; `guided` advances unless BLOCKED; `autonomous` records each skipped gate to `production/session-logs/decision-log.md`, still prompting for `modes.automation_always_ask` categories).

### Active-Set (`team.size`) & Role Mapping

- **`individual`** (default): `gameplay-coder` runs the pipeline; escalate `ai-programmer` lens only if the feature requires enemy/NPC AI behavior. All other roles consulted through `gameplay-coder`.
- **`small`**: Full Team Composition pipeline below.
- **`studio`**: Full pipeline + engine sub-specialists + adversarial review pass (`code-reviewer`, `visual-critic`).
- **Role map**:
  - `game-designer` -> `.ags/roles/game-designer.md`
  - `gameplay-coder` -> `.ags/roles/gameplay-coder.md`
  - `ai-programmer` lens -> `gameplay-coder` (`.ags/roles/ai-programmer.md`)
  - `tech-artist` -> `.ags/roles/tech-artist.md` (lenses: `vfx-specialist.md`, `lighting-artist.md`, `asset-pipeline-artist.md`)
  - `visual-critic` -> `.ags/roles/visual-critic.md` (read-only `LF-LOOKDEV-JUICE` / `VC-VISUAL-QA` on combat feel/VFX)
  - `sound-designer` lens -> `tech-artist` (`.ags/roles/sound-designer.md`)
  - Engine specialist -> `.ags/roles/<engine>-specialist.md`
  - `test-engineer` -> `.ags/roles/test-engineer.md`

Announce the active roster, unspawned roles routed through `gameplay-coder`, and engine status before Phase 1.

## Concrete Artifact Paths

| Phase / Role | Writes To | Notes |
|---|---|---|
| Phase 1 `game-designer` | `design/gdd/[feature].md` | GDD convention (requires user confirmation before `design/` write) |
| Phase 2 `technical-director` / `gameplay-coder` | `docs/architecture/adr-NNNN-[feature].md` | Governing ADR (`Accepted` via `ags-architect adr accept` before Execution Mode at `standard`/`full`) |
| Phase 2 `<engine>-specialist` | `docs/architecture/[feature]-engine-notes.md` | Engine-idiomatic structure & API notes |
| Phase 5 `test-engineer` (cases) | `production/qa/test-cases/[feature]-cases.md` | Consumed by `ags-team qa` |
| Phase 5 `test-engineer` (bugs) | `production/qa/bugs/BUG-[NNN]-[slug].md` | Consumed by `ags-bugs` / `ags-team qa` |

Phase 6 outputs a summary report directly (no separate artifact path).

## Pipeline

### Phase 1: Design (`game-designer`)

Delegate to `game-designer` to author or update `design/gdd/[feature].md` covering:
- Mechanic overview and player fantasy
- Detailed rules
- Formulas with variable definitions
- Edge cases and dependencies
- Tuning knobs with safe ranges
- Acceptance criteria

### Phase 2: Architecture & ADR Governance (`gameplay-coder` + `<engine>-specialist`)

1. Verify or draft the governing Architecture Decision Record (`docs/architecture/adr-NNNN-[feature].md` via `ags-architect adr`, reviewed by `technical-director` / `gameplay-coder` with `ai-programmer` if NPC/enemy AI is involved) covering class/node/component structures, interfaces, data flow, and system integration points. At `standard`/`full` rigor, implementation requires an `Accepted` ADR (`ags-architect adr accept ADR-NNNN`) and up-to-date `docs/architecture/control-manifest.md`.
2. Delegate to `<engine>-specialist` (from `engine.name` in `project.yaml`, referencing `docs/engine-reference/<engine>/`):
   - Validate whether class/node/component structure is idiomatic (Godot node hierarchy, Unity MonoBehaviour vs DOTS, Unreal Actor/Component/GAS).
   - Identify engine-native systems to prefer over custom code.
   - Check deprecated/changed APIs in the pinned engine version.
   - Write `docs/architecture/[feature]-engine-notes.md` and incorporate notes before Phase 3.
   - If `engine.name` is unset or `null`, skip specialist spawn and record `Engine validation: NOT ASSESSED — no engine configured (engine.name unset in project.yaml)`.
3. **Planning vs Execution Gate (Story Checkpoint #1 Required for `code_root`)**:
   - Inspect `production/` for an approved `Status: In Progress` story (`**Story Approval**` set via `ags-dev`) covering `[feature]` (or `.ags/state/hotfix.lock` for emergency S1/S2 hotfixes).
   - **Planning Mode (no active `In Progress` story or ADR still `Proposed`)**: Do **NOT** edit `code_root` (`hook_pre_edit` hard-blocks unapproved `code_root` writes at `rigor: full`). Skip Phases 3–4 code writes, run Phase 5 test-case authoring (`production/qa/test-cases/[feature]-cases.md`), and hand off to `ags-architect adr` / `ags-plan stories` -> `ags-dev implement` for Checkpoint #1 approval.
   - **Execution Mode (`Accepted` ADR + approved `Status: In Progress` story)**: Present architecture + engine notes to confirm `[A] Proceed — run parallel implementation within approved story scope` / `[B] Revise architecture first` / `[C] Stop in Planning Mode`.

### Phase 3: Implementation (Parallel — Execution Mode Only)

Requires an approved `Status: In Progress` story (Checkpoint #1). Issue parallel delegations strictly within the story's approved file scope:
- **`gameplay-coder`**: Implement core combat mechanic code under `code_root`.
- **`ai-programmer`**: Implement AI behaviors (if the feature involves NPC reactions).
- **`tech-artist`**: Create VFX and shader effects.
- **`sound-designer`**: Define audio event list and mixing notes.

### Phase 4: Integration (Execution Mode Only)

- Wire together gameplay code, AI, VFX, and audio.
- Ensure all tuning knobs are exposed and data-driven (external config/data files, zero magic numbers).
- Verify compatibility with existing combat systems, run `python .ags/cli.py check creativity`, `python .ags/cli.py media check all`, and `python .ags/cli.py verify` so `.ags/state/receipt.json` and `.ags/state/media-receipt.json` are fresh (enforcing Local Entity Hitstop and `ags-vfx` 6-channel juice).

### Phase 5: Validation (`test-engineer`)

Delegate to `test-engineer` to:
- Write test cases derived from GDD acceptance criteria to `production/qa/test-cases/[feature]-cases.md`.
- Test all documented edge cases.
- Verify performance impact remains within frame/memory budgets.
- File bug reports under `production/qa/bugs/BUG-[NNN]-[slug].md` for any defects found.

### Phase 6: Sign-off & Checkpoint #2 Handoff

Collect results across all roles and report feature status (`COMPLETE` / `NEEDS WORK` / `NOT ASSESSED` / `BLOCKED`) with open issues, owners, active/skipped roster, mode (`Planning` vs `Execution`), and engine validation status. Never write `Status: Complete` on stories inside `ags-team` — route Execution Mode stories to `ags-verify` Checkpoint #2 for `.ags/state/receipt.json` verification and game-maker acceptance.

## Verdicts & Next Steps

- **COMPLETE**: Combat feature planned (Planning Mode artifacts verified on disk) or implemented, integrated, and validated (Execution Mode, ready for `ags-verify` Checkpoint #2).
- **NEEDS WORK / CONCERNS**: Implemented with non-blocking open defects or unverified optional polish.
- **NOT ASSESSED**: Engine validation skipped (`engine.name` unset) or validation tests could not execute.
- **BLOCKED**: Missing prerequisite GDD, `Proposed` ADR (`ags-architect adr`), missing approved `In Progress` story for code edits (`ags-plan stories` -> `ags-dev`), or unresolved ADR conflict.
- **Next Skills**:
  - `ags-dev` (`implement`) after Planning Mode to run Story Checkpoint #1, or `ags-verify` after Execution Mode for Checkpoint #2 story closure.
  - `ags-design-review balance` (or `ags-simulate combat-ttk`) to validate combat formulas and tuning knobs.
  - `ags-team polish` for VFX, audio, or performance hardening.
