# AGS v3 Capability Parity & Expansion Ledger

Complete 1-to-1 traceability matrix verifying **zero capability loss** from CCGS v1 / Codex Port (`skills/ccgs-*` and `assets/template/`) AND documenting all **Agents Game Studio v3.0 (`core/`, `ags/`, `tests/eval/`)** expansions.

---

## Summary Counts

| Asset Class | CCGS v1 / Codex Port | AGS v3 Location | Verified Parity & v3 Expansion |
|---|---|---|---|
| **Skills & Contracts** | 75 (`skills/ccgs-*`) | 24 canonical `ags-*` skills + 10 stateful `CONTRACT.md` + sub-mode `references/*.md` (`core/skills/`) | **75 / 75 legacy + 3 new v3 skills (`ags-audio`, `ags-simulate`, `ags-gtm`)** |
| **Genre Cartridges** | 0 (implicit ARPG bias) | 12 composable genre cartridges (`core/genres/*.md`) | **12 canonical genres + alias resolver** |
| **Agents / Roles** | 49 (`assets/template/.claude/agents/*.md`) | 81 files: 12 `core/` + 33 `engines/` (9 packs: `5x3` Tier-1 + `3x6` Tier-2) + 36 `lenses/` (`core/agents/`) | **49 / 49 legacy roles + 32 v3 core/engine/lens roles** |
| **Director Gates** | 28 (`assets/template/.claude/docs/director-gates/*.md`) | 35 gate specs + `INDEX.md` (`core/gates/`) | **28 / 28 legacy + 7 new v3 domain gates** |
| **Checks, Sim, MCP & Bridge** | 8 (`assets/template/.claude/scripts/*.sh`) | 14 `ags check` subcommands + two-tier `ags verify` + 6-engine `ags simulate` + `ags mcp` + `ags bridge` (`ags/`) | **8 / 8 legacy + 6 v3 checks + Sim/MCP/Bridge** |
| **Path Rules & Routing** | 13 rules + `CLAUDE.md` / `AGENTS.md` | 20 hybrid path/domain rules + `<110`-line `AGENTS.md` (`core/rules/`) | **13 / 13 legacy + 7 new v3 domain rules** |
| **Hooks & Sync** | 14 `.claude/hooks/*.sh` + `.codex/hooks/bridge.py` | 5 hardened unified hooks (`ags/hooks.py`) + manifest-tracked non-destructive `ags sync` (`.ags/manifest.json`) | **100% functional parity + multi-hunk/LFS/rigor guards** |
| **Templates** | 46 `.md` + `project.yaml` (`assets/template/.claude/docs/templates/`) | 42 reconciled `.md` (zero orphans; 6 duplicate UX guides consolidated into `ags-art-ux/references/`, +2 v3 specs) + `core/templates/project.yaml` (`schema_version: 2`) | **100% capability parity, 0 orphaned templates** |
| **Engine Reference Docs** | 46 `.md` (`assets/template/docs/engine-reference/`) | 84 `.md` across 9 engine packs (`godot`, `unity`, `unreal`, `web`, `bevy`, `love2d-defold`, `gamemaker`, `custom`, `ugc`) | **46 / 46 legacy + 38 Tier-1/Tier-2 v3 reference docs** |
| **Eval & Testing Suite** | `assets/template/CCGS Skill Testing Framework/` | `tests/eval/` (`24` skills + `81` roles static-verified in `catalog.yaml`) + `tests/test_*.py` | **100% migrated + expanded** |

---

## 1. Skills Parity Matrix (75 Original `ccgs-*` -> 21 Preserved + 3 New = 24 `ags-*` Skills)

| # | Original Skill (`skills/`) | AGS v3 Skill (`core/skills/`) | Preserved Sub-Mode / Reference Location |
|---|---|---|---|
| 1 | `ccgs-new-game` | `ags-new-game` | `core/skills/ags-new-game/SKILL.md`, `references/multi-harness-setup.md` |
| 2 | `ccgs-start` | `ags-start` | `core/skills/ags-start/SKILL.md`, `references/onboard-flow.md` |
| 3 | `ccgs-help` | `ags-start` | `core/skills/ags-start/references/help-flow.md` |
| 4 | `ccgs-project-stage-detect` | `ags-start` | `core/skills/ags-start/references/stage-detect.md` |
| 5 | `ccgs-onboard` | `ags-start` | `core/skills/ags-start/references/contributor-onboard.md` |
| 6 | `ccgs-settings` | `ags-settings` | `core/skills/ags-settings/SKILL.md`, `references/config-mode.md` |
| 7 | `ccgs-setup-engine` | `ags-settings` | `core/skills/ags-settings/references/engine-setup.md`, `references/godot-language-config.md` |
| 8 | `ccgs-adopt` | `ags-adopt` | `core/skills/ags-adopt/SKILL.md`, `references/brownfield-audit.md` |
| 9 | `ccgs-reverse-document` | `ags-adopt` | `core/skills/ags-adopt/references/reverse-document.md` |
| 10 | `ccgs-brainstorm` | `ags-ideate` | `core/skills/ags-ideate/SKILL.md`, `references/brainstorm.md` |
| 11 | `ccgs-prototype` | `ags-ideate` | `core/skills/ags-ideate/references/prototype.md` |
| 12 | `ccgs-vertical-slice` | `ags-ideate` | `core/skills/ags-ideate/references/vertical-slice.md` |
| 13 | `ccgs-map-systems` | `ags-gdd` | `core/skills/ags-gdd/SKILL.md`, `references/map-systems.md` |
| 14 | `ccgs-design-system` | `ags-gdd` | `core/skills/ags-gdd/references/design-system.md` |
| 15 | `ccgs-quick-design` | `ags-gdd` | `core/skills/ags-gdd/references/quick-design.md` |
| 16 | `ccgs-art-bible` | `ags-art-ux` | `core/skills/ags-art-ux/SKILL.md`, `references/art-bible.md` |
| 17 | `ccgs-asset-spec` | `ags-art-ux` | `core/skills/ags-art-ux/references/asset-spec.md` |
| 18 | `ccgs-asset-audit` | `ags-art-ux` | `core/skills/ags-art-ux/references/asset-audit.md` |
| 19 | `ccgs-ux-design` | `ags-art-ux` | `core/skills/ags-art-ux/references/ux-design.md`, `references/sections-{hud,patterns,ux-spec}.md` |
| 20 | `ccgs-ux-review` | `ags-art-ux` | `core/skills/ags-art-ux/references/ux-review.md` |
| 21 | `ccgs-design-review` | `ags-design-review` | `core/skills/ags-design-review/SKILL.md`, `references/design-review.md` |
| 22 | `ccgs-review-all-gdds` | `ags-design-review` | `core/skills/ags-design-review/references/review-all-gdds.md` |
| 23 | `ccgs-consistency-check` | `ags-design-review` | `core/skills/ags-design-review/references/consistency-check.md` |
| 24 | `ccgs-balance-check` | `ags-design-review` | `core/skills/ags-design-review/references/balance-check.md` |
| 25 | `ccgs-content-audit` | `ags-design-review` | `core/skills/ags-design-review/references/content-audit.md` |
| 26 | `ccgs-propagate-design-change` | `ags-design-review` | `core/skills/ags-design-review/references/propagate-design-change.md` |
| 27 | `ccgs-create-architecture` | `ags-architect` | `core/skills/ags-architect/SKILL.md`, `references/create-architecture.md` |
| 28 | `ccgs-architecture-decision` | `ags-architect` | `core/skills/ags-architect/references/architecture-decision.md` |
| 29 | `ccgs-create-control-manifest` | `ags-architect` | `core/skills/ags-architect/CONTRACT.md`, `references/create-control-manifest.md` |
| 30 | `ccgs-architecture-review` | `ags-arch-review` | `core/skills/ags-arch-review/SKILL.md`, `references/architecture-review.md` |
| 31 | `ccgs-tech-debt` | `ags-arch-review` | `core/skills/ags-arch-review/references/tech-debt.md` |
| 32 | `ccgs-scope-check` | `ags-arch-review` | `core/skills/ags-arch-review/references/scope-check.md` |
| 33 | `ccgs-create-epics` | `ags-plan` | `core/skills/ags-plan/SKILL.md`, `references/create-epics.md` |
| 34 | `ccgs-create-stories` | `ags-plan` | `core/skills/ags-plan/CONTRACT.md`, `references/create-stories.md` |
| 35 | `ccgs-estimate` | `ags-plan` | `core/skills/ags-plan/references/estimate.md` |
| 36 | `ccgs-sprint-plan` | `ags-plan` | `core/skills/ags-plan/references/sprint-plan.md` |
| 37 | `ccgs-sprint-status` | `ags-plan` | `core/skills/ags-plan/references/sprint-status.md` |
| 38 | `ccgs-milestone-review` | `ags-plan` | `core/skills/ags-plan/references/milestone-review.md` |
| 39 | `ccgs-retrospective` | `ags-plan` | `core/skills/ags-plan/references/retrospective.md` |
| 40 | `ccgs-story-readiness` | `ags-dev` | `core/skills/ags-dev/SKILL.md`, `references/story-readiness.md` |
| 41 | `ccgs-dev-story` | `ags-dev` | `core/skills/ags-dev/CONTRACT.md`, `references/dev-story.md`, `references/playtest-tuning-card.md` |
| 42 | `ccgs-code-review` | `ags-verify` | `core/skills/ags-verify/SKILL.md`, `references/code-review.md` |
| 43 | `ccgs-story-done` | `ags-verify` | `core/skills/ags-verify/CONTRACT.md`, `references/story-done.md` |
| 44 | `ccgs-test-evidence-review` | `ags-verify` | `core/skills/ags-verify/references/test-evidence-review.md` |
| 45 | `ccgs-test-setup` | `ags-qa` | `core/skills/ags-qa/SKILL.md`, `references/test-setup.md` |
| 46 | `ccgs-test-helpers` | `ags-qa` | `core/skills/ags-qa/references/test-helpers.md` |
| 47 | `ccgs-qa-plan` | `ags-qa` | `core/skills/ags-qa/references/qa-plan.md` |
| 48 | `ccgs-smoke-check` | `ags-qa` | `core/skills/ags-qa/references/smoke-check.md` |
| 49 | `ccgs-regression-suite` | `ags-qa` | `core/skills/ags-qa/references/regression-suite.md` |
| 50 | `ccgs-soak-test` | `ags-qa` | `core/skills/ags-qa/references/soak-test.md` |
| 51 | `ccgs-test-flakiness` | `ags-qa` | `core/skills/ags-qa/references/test-flakiness.md` |
| 52 | `ccgs-playtest-report` | `ags-qa` | `core/skills/ags-qa/references/playtest-report.md` |
| 53 | `ccgs-bug-report` | `ags-bugs` | `core/skills/ags-bugs/SKILL.md`, `references/bug-report.md` |
| 54 | `ccgs-bug-triage` | `ags-bugs` | `core/skills/ags-bugs/references/bug-triage.md` |
| 55 | `ccgs-perf-profile` | `ags-diagnose` | `core/skills/ags-diagnose/SKILL.md`, `references/perf-profile.md` |
| 56 | `ccgs-security-audit` | `ags-diagnose` | `core/skills/ags-diagnose/references/security-audit.md` |
| 57 | `ccgs-team-audio` | `ags-team` | `core/skills/ags-team/references/team-audio.md` |
| 58 | `ccgs-team-combat` | `ags-team` | `core/skills/ags-team/references/team-combat.md` |
| 59 | `ccgs-team-level` | `ags-team` | `core/skills/ags-team/references/team-level.md` |
| 60 | `ccgs-team-live-ops` | `ags-team` | `core/skills/ags-team/references/team-live-ops.md` |
| 61 | `ccgs-team-narrative` | `ags-team` | `core/skills/ags-team/references/team-narrative.md` |
| 62 | `ccgs-team-polish` | `ags-team` | `core/skills/ags-team/references/team-polish.md` |
| 63 | `ccgs-team-qa` | `ags-team` | `core/skills/ags-team/references/team-qa.md` |
| 64 | `ccgs-team-release` | `ags-team` | `core/skills/ags-team/references/team-release.md` |
| 65 | `ccgs-team-ui` | `ags-team` | `core/skills/ags-team/references/team-ui.md` |
| 66 | `ccgs-gate-check` | `ags-gate` | `core/skills/ags-gate/SKILL.md`, `CONTRACT.md`, `references/gate-*.md` |
| 67 | `ccgs-localize` | `ags-localize` | `core/skills/ags-localize/SKILL.md`, `references/{extraction-and-validation,brief-cultural-vo,rtl-and-qa}.md` |
| 68 | `ccgs-release-checklist` | `ags-release` | `core/skills/ags-release/SKILL.md`, `references/release-checklist.md` |
| 69 | `ccgs-launch-checklist` | `ags-release` | `core/skills/ags-release/references/launch-checklist.md` |
| 70 | `ccgs-changelog` | `ags-release` | `core/skills/ags-release/references/changelog.md` |
| 71 | `ccgs-patch-notes` | `ags-release` | `core/skills/ags-release/references/patch-notes.md` |
| 72 | `ccgs-day-one-patch` | `ags-release` | `core/skills/ags-release/references/day-one-patch.md` |
| 73 | `ccgs-hotfix` | `ags-release` | `core/skills/ags-release/references/hotfix.md` |
| 74 | `ccgs-skill-test` | `ags-skill-ops` | `core/skills/ags-skill-ops/SKILL.md`, `references/skill-test.md` |
| 75 | `ccgs-skill-improve` | `ags-skill-ops` | `core/skills/ags-skill-ops/references/skill-improve.md` |
| 76 | *New in AGS v3* | `ags-audio` | `core/skills/ags-audio/{SKILL,CONTRACT}.md`, `references/{sound-bible-and-middleware,adaptive-music-and-dsp}.md` |
| 77 | *New in AGS v3* | `ags-simulate` | `core/skills/ags-simulate/{SKILL,CONTRACT}.md`, `references/sim-engines-guide.md` |
| 78 | *New in AGS v3* | `ags-gtm` | `core/skills/ags-gtm/{SKILL,CONTRACT}.md`, `references/{store-and-playtest-funnel,compliance-and-provenance}.md` |

---

## 2. Agent & Role Parity Matrix (49 Original Roles -> 12 Core + 33 Engine + 36 Lenses = 81 Files)

### 2A. 12 Core Roles (`core/agents/core/`)

| AGS v3 Core Role | Sandbox Mode | Effort | Engine Overlay | Legacy Source Role(s) |
|---|---|---|---|---|
| `scout` | `read-only` | `low` | `false` | New fast codebase/GDD/ADR investigator |
| `creative-director` | `read-only` | `high` | `false` | `creative-director` |
| `technical-director` | `read-only` | `high` | `true` | `technical-director` |
| `qa-lead` | `read-only` | `high` | `true` | `qa-lead` (fixed coder prompt contradiction) |
| `code-reviewer` | `read-only` | `high` | `true` | New read-only reviewer (absorbs `lead-programmer` review) |
| `producer` | `workspace-write` | `medium` | `false` | `producer` |
| `game-designer` | `workspace-write` | `high` | `false` | `game-designer` |
| `art-ux-director` | `workspace-write` | `medium` | `false` | Consolidates `art-director` + `ux-designer` + `accessibility-specialist` |
| `prototyper` | `workspace-write` | `medium` | `true` | `prototyper` |
| `gameplay-coder` | `workspace-write` | `medium` | `true` | `gameplay-programmer` |
| `tech-artist` | `workspace-write` | `medium` | `true` | `technical-artist` |
| `test-engineer` | `workspace-write` | `medium` | `true` | `qa-tester` |

### 2B. 33 Engine Specialists Across 9 Packs (`core/agents/engines/`)

| Pack | Specialists (`<= 2.5KB` each) |
|---|---|
| `godot/` (5) | `godot-specialist.md`, `godot-gdscript-specialist.md`, `godot-csharp-specialist.md`, `godot-shader-specialist.md`, `godot-gdextension-specialist.md` |
| `unity/` (5) | `unity-specialist.md`, `unity-dots-specialist.md`, `unity-ui-specialist.md`, `unity-shader-specialist.md`, `unity-addressables-specialist.md` |
| `unreal/` (5) | `unreal-specialist.md`, `ue-blueprint-specialist.md`, `ue-gas-specialist.md`, `ue-replication-specialist.md`, `ue-umg-specialist.md` |
| `web/` (3) | `web-specialist.md`, `web-rendering-specialist.md`, `web-net-audio-specialist.md` |
| `bevy/` (3) | `bevy-specialist.md`, `bevy-ecs-specialist.md`, `bevy-render-ui-specialist.md` |
| `love2d-defold/` (3) | `love2d-specialist.md`, `defold-specialist.md`, `lua-perf-specialist.md` |
| `gamemaker/` (3) | `gamemaker-specialist.md`, `gml-systems-specialist.md`, `gamemaker-render-ui-specialist.md` |
| `custom/` (3) | `custom-specialist.md`, `cpp-sdl3-specialist.md`, `cmake-graphics-specialist.md` |
| `ugc/` (3) | `ugc-specialist.md`, `roblox-luau-specialist.md`, `uefn-verse-specialist.md` |

### 2C. 36 Domain Lenses (`core/agents/lenses/`)

Every one of the 25 original specialist roles PLUS 11 v3 domain lenses is under `core/agents/lenses/*.md` (`role_kind: lens`, `<= 3.0KB`, 100% bidirectional `core_parents` sync) and mounted into `.ags/roles/`:

| # | Original / v3 Role | AGS v3 Lens (`core/agents/lenses/`) | Primary Core Parent |
|---|---|---|---|
| 1 | `accessibility-specialist.md` | `core/agents/lenses/accessibility-specialist.md` | `art-ux-director` |
| 2 | `ai-programmer.md` | `core/agents/lenses/ai-programmer.md` | `gameplay-coder` |
| 3 | `analytics-engineer.md` | `core/agents/lenses/analytics-engineer.md` | `gameplay-coder` |
| 4 | `art-director.md` | `core/agents/lenses/art-director.md` | `art-ux-director` |
| 5 | `audio-director.md` | `core/agents/lenses/audio-director.md` | `tech-artist` |
| 6 | `community-manager.md` | `core/agents/lenses/community-manager.md` | `producer` |
| 7 | `devops-engineer.md` | `core/agents/lenses/devops-engineer.md` | `producer` |
| 8 | `economy-designer.md` | `core/agents/lenses/economy-designer.md` | `game-designer` |
| 9 | `engine-programmer.md` | `core/agents/lenses/engine-programmer.md` | `gameplay-coder` |
| 10 | `lead-programmer.md` | `core/agents/lenses/lead-programmer.md` | `code-reviewer` |
| 11 | `level-designer.md` | `core/agents/lenses/level-designer.md` | `game-designer` |
| 12 | `live-ops-designer.md` | `core/agents/lenses/live-ops-designer.md` | `producer` |
| 13 | `localization-lead.md` | `core/agents/lenses/localization-lead.md` | `producer` |
| 14 | `narrative-director.md` | `core/agents/lenses/narrative-director.md` | `game-designer` |
| 15 | `network-programmer.md` | `core/agents/lenses/network-programmer.md` | `gameplay-coder` |
| 16 | `performance-analyst.md` | `core/agents/lenses/performance-analyst.md` | `test-engineer` |
| 17 | `release-manager.md` | `core/agents/lenses/release-manager.md` | `producer` |
| 18 | `security-engineer.md` | `core/agents/lenses/security-engineer.md` | `code-reviewer` |
| 19 | `sound-designer.md` | `core/agents/lenses/sound-designer.md` | `tech-artist` |
| 20 | `systems-designer.md` | `core/agents/lenses/systems-designer.md` | `game-designer` |
| 21 | `tools-programmer.md` | `core/agents/lenses/tools-programmer.md` | `gameplay-coder` |
| 22 | `ui-programmer.md` | `core/agents/lenses/ui-programmer.md` | `gameplay-coder` |
| 23 | `ux-designer.md` | `core/agents/lenses/ux-designer.md` | `art-ux-director` |
| 24 | `world-builder.md` | `core/agents/lenses/world-builder.md` | `game-designer` |
| 25 | `writer.md` | `core/agents/lenses/writer.md` | `game-designer` |
| 26–36 | *New in AGS v3 (11 lenses)* | `audio-tech-designer.md`, `balance-simulator.md`, `camera-designer.md`, `cinematic-director.md`, `combat-feel-designer.md`, `modding-ugc-architect.md`, `pcg-world-specialist.md`, `platform-cert-engineer.md`, `tech-animator.md`, `vfx-specialist.md`, `xr-specialist.md` | `tech-artist`, `game-designer`, `art-ux-director`, `gameplay-coder`, `technical-director`, `producer`, `test-engineer` |

---

## 3. Director Gates Parity (28 Legacy + 7 v3 = 35 Gates -> `core/gates/`)

All 28 legacy gates plus 7 new v3 domain gates live in `core/gates/*.md`, indexed in `core/gates/INDEX.md`:

- **Creative Director (`CD-`, 6)**: `cd-pillars.md`, `cd-gdd-align.md`, `cd-systems.md`, `cd-narrative.md`, `cd-playtest.md`, `cd-phase-gate.md`
- **Technical Director (`TD-`, 8)**: `td-system-boundary.md`, `td-feasibility.md`, `td-architecture.md`, `td-adr.md`, `td-engine-risk.md`, `td-phase-gate.md`, `td-manifest.md`, `td-change-impact.md`
- **Producer (`PR-`, 5)**: `pr-scope.md`, `pr-sprint.md`, `pr-milestone.md`, `pr-epic.md`, `pr-phase-gate.md`
- **Art / UX Director (`AD-`, 4 + `UX-`, 1)**: `ad-concept-visual.md`, `ad-art-bible.md`, `ad-phase-gate.md`, `ad-visual.md`, `ux-flow.md`
- **Lead Programmer / Code Reviewer (`LP-`, 2 + `SE-`, 1)**: `lp-feasibility.md`, `lp-code-review.md`, `se-security.md`
- **QA Lead / Perf (`QL-`, 2 + `PF-`, 1)**: `ql-story-ready.md`, `ql-test-coverage.md`, `pf-perf-pso.md`
- **Domain Specialists (`ND-`, `AU-`, `EC-`, `NT-`, `CERT-`, 5)**: `nd-consistency.md`, `au-sound-bible.md`, `ec-economy.md`, `nt-netcode.md`, `cert-readiness.md`

---

## 4. Deterministic Scripts, Sim, MCP & Validators (`ags/`)

| Original Script / v3 Addition | AGS v3 Implementation | CLI Subcommand |
|---|---|---|
| `adr-dep-graph.sh` | `ags/checks.py:adr_dep_graph` | `ags check adr-graph` |
| `gdd-structure-check.sh` | `ags/checks.py:gdd_structure_check` (genre `system_type:` + placeholder scan) | `ags check gdd` |
| `artifact-check.sh` | `ags/checks.py:artifact_check` (uses `core/workflow-catalog.yaml` / `.ags/workflow-catalog.yaml`) | `ags check artifacts` |
| `project-coherence.sh` | `ags/checks.py:project_coherence` | `ags check coherence` |
| `review-receipts.sh` | `ags/checks.py:review_receipts` | `ags check receipts` |
| `review-scope.sh` | `ags/checks.py:review_scope` | `ags check review-scope` |
| `rotate-session-state.sh` | `ags/checks.py:rotate_session_state` | `ags check rotate-state` |
| `migrate-v1-config.sh` | `ags/checks.py:migrate_v1_config` | `ags check migrate-v1` |
| `yaml-helper.sh` | `ags/config.py` (`parse_yaml`, `resolve_config`, `preflight`) | `ags preflight <skill>` |
| *New in AGS v2/v3* | `ags/checks.py:verify_project` + `ags/validators.py` (all 9 engine packs, two-tier `FULL` / `STATIC_ONLY`) | `ags verify` |
| *New in AGS v3* | `ags/studio_checks.py` (`lfs`, `save-compat`, `l10n`, `assets`, `compliance`, `migrate-v2`) | `ags check <lfs\|save-compat\|l10n\|assets\|compliance\|migrate-v2>` |
| *New in AGS v3* | `ags/sim.py` (`economy`, `combat-ttk`, `odds`, `idle-curve`, `graph-solver`, `throughput`) | `ags simulate <engine>` |
| *New in AGS v3* | `ags/mcp.py` (JSON-RPC 2.0 stdio server) & `ags/bridge.py` (opt-in live Engine Bridge) | `ags mcp`, `ags bridge <status\|probe\|install>` |

---

## 5. Hooks & Rules Parity

### 5A. 14 Original Hooks + Codex Bridge -> 5 Hardened Unified Hooks (`ags/hooks.py`)

| Legacy Hook(s) | Unified AGS v3 Hook | Purpose |
|---|---|---|
| `session-start.sh`, `detect-gaps.sh` | `hook_session_start` | O(1) <=12-line Dynamic Compass (`project.yaml` + `active.md` CHECKPOINT); graceful no-op outside game repo |
| `validate-commit.sh`, `validate-push.sh` | `hook_pre_command` | Blocks receipt tampering, forced generated-dir git commits, un-LFS'd `>5MB` binaries, invalid JSON |
| *New in AGS v3* | `hook_pre_edit` | Reconstructs multi-hunk/deletion/`apply_patch`/`apply_edits` buffers, enforces `rigor: full` `code_root` lock, validates syntax pre-write |
| `validate-assets.sh`, `validate-skill-change.sh` | `hook_post_edit` | Checks on-disk engine/syntax validity and flags skill validation reminders |
| *New in AGS v2/v3 (Story Checkpoint Harness)* | `hook_story_gate` | Blocks `Status: Complete` unless `.ags/state/receipt.json` matches current tree hash (`FULL` when strict) OR explicit `NOT VERIFIED` rationale exists |
| `pre-compact.sh`, `post-compact.sh`, `session-stop.sh` | `hook_checkpoint_sync` | Injects `active.md` checkpoint across compaction; content-hash guarded archiving to `production/session-logs/session-log.md` |
| `log-agent.sh`, `log-agent-stop.sh`, `notify.sh` | Subagent/notification diagnostics | Covered via native harness agent logging (`codex`/`opencode`/`claude`/`antigravity`) and `ags doctor` |

### 5B. 20 Hybrid Path/Domain Rules (`core/rules/*.md`)

All 13 legacy rules plus 7 new v3 domain rules (`<= 45` lines each) live in `core/rules/`:
- **Preserved 13**: `agent-memory.md`, `ai-code.md`, `data-files.md`, `design-docs.md`, `engine-code.md`, `gameplay-code.md`, `narrative.md`, `network-code.md`, `prototype-code.md`, `shader-code.md`, `skill-authoring.md`, `test-standards.md`, `ui-code.md`.
- **New in v3 (7)**: `animation-3cs.md`, `audio-code.md`, `build-cert-modding.md`, `input-controls.md`, `save-persistence.md`, `scenes-levels-l10n.md`, `vfx-particles.md`.

---

## 6. Templates (42 `.md` + `project.yaml`) & Engine Reference Docs (84 `.md`)

### 6A. 42 Reconciled Templates (`core/templates/`)

- **Root (41)**: All 39 legacy root templates plus `animation-spec.md` and `vfx-pso-spec.md` (`41` root `.md` files, zero orphans).
- **Guidance (1)**: `guidance/accessibility-requirements-guide.md` (the 6 duplicate UX/HUD/pattern guides were consolidated into `core/skills/ags-art-ux/references/sections-*.md` per Spec §3.4).
- **Config template**: `core/templates/project.yaml` (`schema_version: 2`).

### 6B. 84 Engine Reference Docs Across 9 Packs (`core/engine-reference/`)

- **Index (1)**: `README.md`
- **Tier-1 Max (52)**: `godot/` (18: incl. `PLUGINS.md`, `modules/serialization.md`, and `plugins/{gdunit4,limboai,phantom-camera,dialogic}.md`), `unity/` (17: incl. `modules/serialization.md`), `unreal/` (18: incl. `modules/serialization.md` — total `18 + 17 + 18 = 53` Tier-1 files)
- **Tier-2 Packs (30)**: `web/`, `bevy/`, `love2d-defold/`, `gamemaker/`, `custom/`, `ugc/` (`5` files each: `VERSION.md`, `breaking-changes.md`, `current-best-practices.md`, `deprecated-apis.md`, `modules/core.md` = `30` files; `1 + 53 + 30 = 84` total)
