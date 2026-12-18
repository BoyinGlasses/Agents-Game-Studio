---
name: ags-team
description: "Use when orchestrating multi-discipline game development teams across audio, combat, level, live-ops, narrative, polish, qa, release, or ui domains. Do NOT use when executing single-story implementation -> ags-dev, verifying a single story or PR -> ags-verify, running standalone release checklists/notes/hotfixes -> ags-release, or rendering formal stage gate verdicts -> ags-gate."
---

# Team Orchestrator

Routes multi-discipline feature, content, QA, polish, UI, and release pipelines across studio roles while preventing silent team collapses or skipped checks.

## Contract
- **Inputs**: Domain sub-mode (`audio`, `combat`, `level`, `live-ops`, `narrative`, `polish`, `qa`, `release`, `ui`), target feature/area/sprint/version, `project.yaml`, and relevant `design/` or `production/` artifacts.
- **Roles**: `producer`, `creative-director`, `technical-director`, `qa-lead`, `code-reviewer`, `visual-critic`, `game-designer`, `art-ux-director`, `gameplay-coder`, `tech-artist`, `test-engineer`, plus the lenses and engine specialists selected by preflight.
- **Outputs**: Domain artifacts under `design/`, `docs/architecture/`, `production/`, or `docs/patch-notes/`, plus planned roster, actual calls and returns, skipped checks and final pipeline verdict.
- **Verification**: Every phase naming a concrete output file checks disk existence before advancing; run `python .ags/cli.py verify`, `python .ags/cli.py media check all` (for creative/visual/asset/audio domains), and `python .ags/cli.py check artifacts` after code or deliverable writes ([CONTRACT.md](CONTRACT.md)).
- **Next Skill**: `ags-design-review`, `ags-audio`, `ags-vfx`, `ags-world`, `ags-simulate`, `ags-dev`, `ags-verify`, `ags-gate`, `ags-localize`, `ags-gtm`, or `ags-release` per domain playbook.

## Preflight

Resolve `ags-team <domain> <target>` before Phase 1. Two domains allow an omitted target. For `qa`, infer the active sprint from `production/session-state/active.md` and `production/sprint-status.yaml`. For `release`, check session state and `production/milestones/` and confirm the inferred version with the user. If inference fails, ask for the target before dispatch.

Run preflight once from the project root with `"<domain> <target>"` as **one quoted argument**. Adapt one of these examples. Preflight plans the roster and never dispatches workers.

```bash
python .ags/cli.py preflight ags-team "ui HUD" --brief
python .ags/cli.py preflight ags-team "audio main menu --review lean" --brief
```

Keep `--review <mode>` or `--review=<mode>` inside the same argument. It overrides `modes.review_mode` for this run only. Use `roles.review_mode` (`full` | `lean` | `solo`) and `roles.team_size` (`individual` | `small` | `studio`) for dispatch. Check `values.automation`, `values["project.stage"]`, `engine.name` and `specialists` in the JSON.

For story-specific QA, pass the existing project story path, e.g. `"qa production/epics/menu/story-01.md --review=solo"`. Only the named story supplies type and handoff metadata. A sprint name alone cannot establish per-story sign-offs.

- **Persona Load**: Read the returned `preflight --brief` persona briefs (`roles.primary`, `roles.lenses`, `roles.engine`) before Phase 1, emit `Active Persona(s): <primary> [+ <lens/engine>]`, and pass `python .ags/cli.py brief ags-team --role <role>` to delegated workers. Neither disclosure proves a call occurred.

## Phases

### Phase 0: Sub-Mode Routing & Active-Set Announcement

1. Check `roles.domain` and `roles.protocol` first. A missing or unknown domain gives an empty preview. A missing required target can still list roles. On `Usage` / `Preview only`, show usage for the nine domains and **stop without spawning**, even on exit code 0.
2. Read the matching domain playbook completely. Use the resolved plan in `preflight.roles` for assignments and the playbook for phase order and deliverables.

| Sub-mode | Playbook Reference | Core Lead Anchor |
|---|---|---|
| `audio` | `references/team-audio.md` | `tech-artist` |
| `combat` | `references/team-combat.md` | `gameplay-coder` |
| `level` | `references/team-level.md` | `game-designer` |
| `live-ops` | `references/team-live-ops.md` | `producer` |
| `narrative` | `references/team-narrative.md` | `game-designer` |
| `polish` | `references/team-polish.md` | `test-engineer` |
| `qa` | `references/team-qa.md` | `test-engineer` / `qa-lead` |
| `release` | `references/team-release.md` | `producer` |
| `ui` | `references/team-ui.md` | `gameplay-coder` / `art-ux-director` |

3. **Announce the planned active set before Phase 1 and before spawning any worker.** `roles.roster.requested` lists planned names before mount checks. `roles.roster.active` lists the mounted subset. Account for every playbook role and lens, including `roles.roster.skipped`. Use the following block verbatim, filling in the placeholders.

```markdown
Active set (team.size: <resolved>, review_mode: <resolved>): planned <mounted roles, lenses with core parents, engine specialists>.
Not spawned this run (skipped by team.size): <every size-excluded role/lens or "none"> — routed through <nearest active core role>. Raise team.size or modes.rigor to widen.
Skipped checks / engine status: <review-mode and feature exclusions with reasons, missing roles, engine checks or inputs as NOT ASSESSED, or "none">.
```

   - List `roles.roster.required_review` and `roles.phase_panel` separately. Keep every required name even when its file is missing. Report each `roles.missing` entry as `NOT ASSESSED`, recommend `ags sync` and rerun preflight after repair. Never substitute another vote.

4. **Respect each `.ags/roles/<role>.md` charter and `sandbox_mode`.** Apply a lens through one of its declared `core_parents`, including for a required lens vote. Lenses never run as standalone workers or grant extra permissions. Workers never delegate further.
   - `creative-director` (read-only) lenses: `art-director`, `audio-director`, `cinematic-director`, `level-designer`, `narrative-director`
   - `game-designer` lenses: `balance-simulator`, `camera-designer`, `combat-feel-designer`, `economy-designer`, `level-designer`, `narrative-director`, `pcg-world-specialist`, `systems-designer`, `world-builder`, `writer`
   - `prototyper` lenses: `combat-feel-designer`
   - `art-ux-director` lenses: `accessibility-specialist`, `art-director`, `asset-pipeline-artist`, `cinematic-director`, `lighting-artist`, `ux-designer`, `xr-specialist`
   - `visual-critic` (strictly read-only independent review) lenses: `art-director`, `asset-pipeline-artist`, `camera-designer`, `cinematic-director`, `lighting-artist`, `ux-designer`, `vfx-specialist`
   - `tech-artist` lenses: `asset-pipeline-artist`, `audio-director`, `audio-tech-designer`, `lighting-artist`, `sound-designer`, `tech-animator`, `vfx-specialist`
   - `gameplay-coder` lenses: `ai-programmer`, `analytics-engineer`, `audio-tech-designer`, `camera-designer`, `engine-programmer`, `modding-ugc-architect`, `network-programmer`, `pcg-world-specialist`, `tech-animator`, `tools-programmer`, `ui-programmer`, `xr-specialist`
   - `technical-director` (read-only) lenses: `devops-engineer`, `engine-programmer`, `lead-programmer`, `modding-ugc-architect`, `network-programmer`, `performance-analyst`, `platform-cert-engineer`, `security-engineer`, `xr-specialist`
   - `code-reviewer` (read-only) lenses: `lead-programmer`, `security-engineer`
   - `qa-lead` (read-only) lenses: `accessibility-specialist`, `balance-simulator`, `performance-analyst`, `platform-cert-engineer`
   - `test-engineer` lenses: `performance-analyst`
   - `producer` lenses: `analytics-engineer`, `community-manager`, `devops-engineer`, `live-ops-designer`, `localization-lead`, `platform-cert-engineer`, `release-manager`

### Phase 1-N: Execute Domain Playbook

Follow the phases, parallel steps, decision gates, and exact output paths defined in the loaded `references/team-<domain>.md` playbook.

- Route `roles.consult` through the primary for advice only. `roles.review` includes candidates. Never count `roles.skipped_review` or a consultation as a vote.
- At each applicable gate, obtain explicit votes for `roles.roster.required_review`. `roles.active_review` and `roles.required_review` contain only mounted entries. Delegate independent reviews through native harness subagents without writes, even for a role that can write during authoring. A primary assignment alone supplies no vote.
- Convene `roles.phase_panel` only at phases ending in a user decision. For `audio` and `qa` outside `solo`, call `creative-director`, `technical-director` and `producer` there even if absent from `roles.roster.active`. Follow the playbook for other phase gates.
- Run independent work in parallel where supported. Whether scheduled in parallel or serially, record actual calls and returns in the final or partial report. For each call, identify the phase, role, lens or engine, call reference and returned artifact, verdict or error. Name each skipped assignment and reason. Missing delegation support, a missing return or a missing required vote leaves the affected check `NOT ASSESSED`.

**Shared Orchestration Rules (apply to every playbook):**
- **Distilled briefing**: Read shared inputs once and pass only the distilled lines each worker needs; pass file paths only for unread role-specific files.
- **Respect write permissions when returning results.** Authorized writers save full output to the concrete playbook path and return the path, up to five decision bullets and one-line `BLOCKED`/`CONCERNS` items. Read-only roles return findings and verdicts without edits. An authorized writer records them when the playbook requires a file.
- **Planning vs Execution Governance (Zero Rogue Code Edits)**: In **Planning Mode** (no approved `Status: In Progress` story), workers author design, ADR, QA, live-ops, or story specs ONLY and never mutate `code_root`. Any `code_root` implementation (**Execution Mode**) requires Story Checkpoint #1 approval (`Status: In Progress` via `ags-dev`) before coding and closes through `ags-verify` Checkpoint #2 (`receipt.json`). Delegated workers write directly only to newly named artifacts under `production/`, `docs/`, or `tests/` within a phase gated by a user decision point; request explicit user confirmation before writing under `design/` or running irreversible actions (tags, deploys, storefront updates).
- **Apply the resolved review mode.** At `solo`, skip routine director/lead gates. At `lean`, run applicable `PHASE-GATE` checks (`cd-phase-gate.md`, `td-phase-gate.md`, `pr-phase-gate.md`, `ad-phase-gate.md` under `.ags/gates/`) and skip per-step director gates. At `full`, run all applicable gates. Always retain explicit user approvals and required sign-offs, including strict QA and release votes in `solo`.
- **Use `roles.engine` for `audio`, `combat`, `polish` and `ui`.** Only `studio` adds domain sub-specialists. Treat `null` or `""` (including `specialists.ui: null`) as unset and honor any resolved fallback. Never spawn `"null"`. If validation requires an unset engine, record `Engine validation: NOT ASSESSED — no engine configured (engine.name unset in project.yaml)`.
- **Trigger 0 & Error Recovery**: Before advancing past any phase with a named output path, verify that file exists on disk; an absent artifact is a failed phase regardless of response prose—resume the worker citing the unmet contract. If any worker reports `BLOCKED` or errors, surface it immediately, halt dependent phases, offer retry/narrow/stop options, and emit a partial report.

## Gate & Verdict

Rank final outcomes strictly from highest severity to lowest:

| Verdict | Rank | Meaning & Required Disclosure |
|---|---|---|
| **BLOCKED / FAIL / NOT APPROVED** | 1 (Highest) | Unresolved dependency, failed smoke check, ethics violation, NO-GO call, or S1/S2 blocker halted the pipeline. Partial report emitted. |
| **CONCERNS / APPROVED WITH CONDITIONS** | 2 | Pipeline completed with non-blocking warnings, S3/S4 bugs, or accepted deviations documented for follow-up. |
| **NOT ASSESSED** | 3 | One or more required inputs or checks could not be evaluated (missing engine config, absent `design/accessibility-requirements.md`, absent `design/live-ops/ethics-policy.md`, missing `production/qa/smoke-*.md`, or unexecuted story evidence). Never downgrade to PASS/COMPLETE. |
| **COMPLETE / APPROVED / PASS** | 4 (Lowest) | All in-scope phases executed, disk artifacts verified, active/skipped roster disclosed, and zero unassessed mandatory preconditions remain. |
