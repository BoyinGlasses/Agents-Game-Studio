# Agents Game Studio — Operating Instructions

Multi-harness workspace rules for Codex, Antigravity, OpenCode, Claude Code, and universal Markdown agents.

## Session, Config & Verification
- Read `project.yaml` (`schema_version: 3`, backward-compatible with `v1`/`v2`, overridden by `project.local.yaml`) and `production/session-state/active.md` at session start and after compaction or context resets; `active.md` is the cross-harness durable checkpoint.
- Before executing any workflow skill in `.agents/skills/ags-*/SKILL.md`, run `python .ags/cli.py preflight <skill> [target] --brief`. If `genres:` are configured in `project.yaml`, load matching `.ags/genres/*.md` cartridges for relevant systems.
- Before citing engine APIs, read `docs/engine-reference/<engine>/VERSION.md`; resolve code root strictly from `project.yaml` (`src/`, `Assets/`, `Source/`, `scripts/`, or `Content/`).
- Roles live in `.ags/roles/*.md`; director gates live in `.ags/gates/*.md` (`.ags/gates/INDEX.md`). Never claim a role, engine binary, or test ran when it did not — report `NOT VERIFIED`, `STATIC_ONLY`, or `NOT ASSESSED`.

## Story Checkpoint Harness
1. **Checkpoint 1 (Pre-Implementation)**: Present goal, scope, acceptance criteria, story type, and verification method; wait for approval before coding. Under `rigor: full`, production code requires an `In Progress` story (or `.ags/state/hotfix.lock`).
2. **In-Scope Execution**: Routine code, test, and evidence edits proceed without per-file permission. Stop and surface `STATUS: BLOCKED_ON_DECISION` only when scope, criteria, governing ADRs, or engine choice change.
3. **Checkpoint 2 (Acceptance)**: Run `python .ags/cli.py verify` (writes `.ags/state/receipt.json` with `verification_tier: FULL` or `STATIC_ONLY`) and `python .ags/cli.py media check all` (writes `.ags/state/media-receipt.json` for `Visual/Feel`, `UI`, `Asset`, `Audio`, or `Player-facing` stories), present evidence matching story type (with `visual-critic` sign-off where required), and wait for game-maker acceptance before marking `Status: Complete`.

## Creative Priority & Taste Loop (Sensory-First)
- **Sensory-First Hierarchy (`Visual #1 -> Audio #2 -> Backend #3`)**: Follow Walter Murch's *Emotion 51%* rule — never sacrifice moment-to-moment emotional truth for sterile technical neatness. (1) **Visual Illusion** (composition, parallax depth, lighting/colored shadows, silhouette, fluid motion) convinces in the first 3 seconds; (2) **Audio Craft** (5-layer orchestrated OST, 3-layer living soundscape, 4-zone combat SFX, *Ma* breathing silence) sustains emotional pull; (3) **Backend Logic** upholds that illusion reliably without hitching or state drift.
- **Bounded 1–2 Pass Evaluator-Optimizer Loop**: Always separate **Generator != Critic** (authors never self-grade). Score against codified craft rubrics in `.ags/gates/` and skill references — never vague feedback. Cap targeted visual/audio polish iterations to **1–2 passes** so bold art direction never homogenizes into bland averages.

## Persona Activation Protocol
1. Route uncertain requests with `python .ags/cli.py route "<request>" --brief`, or run `python .ags/cli.py preflight <skill> [target] --brief` and inspect `roles.primary`, `roles.review`, `roles.engine`, and `roles.lenses`.
2. Read the active `roles.primary` `.ags/roles/<role>.md` file (plus any task-relevant `roles.lenses` / `roles.engine` files) before starting Phase 1 — never role-play from memory. Use `python .ags/cli.py brief <skill> [--role ...] [--lens ...]` to pass compact persona + craft briefs into subagents.
3. Emit a single disclosure line `Active Persona(s): <primary> [+ <lens/engine>]` in output.
4. Delegate read-only review/gate roles (`code-reviewer`, `qa-lead`, `visual-critic`, `scout`, director gates) via native harness subagents (`.agents/agents/`, `.codex/agents/`, `.opencode/agents/`, or Claude Code harness agents).

## Intent -> Skill -> Primary/Review Roles Routing Table

| Intent | Skill | Primary Role(s) | Review Role(s) |
|---|---|---|---|
| Create or scaffold a new game repo | `ags-new-game` | `producer` | `technical-director` |
| Start, orient, check stage, onboard | `ags-start` | `producer` | `scout` |
| Configure engine, modes, rigor, overrides | `ags-settings` | `technical-director` | `producer` |
| Audit or reverse-doc an existing codebase | `ags-adopt` | `scout`, `technical-director` | `game-designer` |
| Brainstorm pillars, prototype, vertical slice | `ags-ideate` | `creative-director`, `prototyper` | `art-ux-director` |
| Map systems, author GDDs or quick specs | `ags-gdd` | `game-designer` | `creative-director`, `technical-director` |
| Author/audit Art Bible, style lock, asset specs, UX, a11y | `ags-art-ux` | `art-ux-director`, `tech-artist` | `visual-critic`, `creative-director` |
| Author Sound Bible, synth/master SFX, adaptive music, DSP | `ags-audio` | `tech-artist`, `creative-director` | `qa-lead` |
| Author lighting/color scripts, NaN-safe shaders, VFX, juice | `ags-vfx` | `tech-artist`, `gameplay-coder` | `visual-critic` |
| Design cameras, cutscenes, level metrics, FTUE, voice craft | `ags-world` | `game-designer`, `art-ux-director` | `creative-director`, `visual-critic` |
| Run Monte Carlo economy, TTK, odds, curve, graph sims | `ags-simulate` | `game-designer`, `test-engineer` | `technical-director` |
| Review GDDs, consistency, balance, change impact | `ags-design-review` | `game-designer`, `creative-director` | `technical-director` |
| Create architecture, ADRs, control manifest | `ags-architect` | `technical-director` | `code-reviewer` |
| Review architecture, tech debt, or scope | `ags-arch-review` | `technical-director`, `code-reviewer` | `producer` |
| Plan epics, stories, estimates, sprints, retros | `ags-plan` | `producer` | `qa-lead` |
| Validate readiness & implement approved story | `ags-dev` | `gameplay-coder`, `tech-artist` | `qa-lead` |
| Code review, test evidence audit, story done | `ags-verify` | `code-reviewer`, `test-engineer` | `qa-lead`, `visual-critic` |
| Setup tests/helpers, QA plan, smoke, soak, playtest | `ags-qa` | `qa-lead`, `test-engineer` | `gameplay-coder` |
| Report or triage bugs with severity and owner | `ags-bugs` | `qa-lead`, `test-engineer` | `gameplay-coder` |
| Profile performance or run security audit | `ags-diagnose` | `test-engineer`, `code-reviewer` | `technical-director` |
| Run multi-discipline feature/domain team workflow | `ags-team` | `producer`, `gameplay-coder` | `qa-lead` |
| Evaluate phase-transition readiness gates | `ags-gate` | `producer`, `creative-director` | `technical-director`, `visual-critic` |
| Extract strings, validate i18n, prep locales | `ags-localize` | `producer`, `gameplay-coder` | `qa-lead` |
| Store pages, cert TRCs/XRs, ratings, monetization, ops | `ags-gtm` | `producer`, `creative-director` | `qa-lead` |
| Release/launch checklists, notes, day-one, hotfix | `ags-release` | `producer`, `qa-lead` | `code-reviewer` |
| Test or improve studio skills and gates | `ags-skill-ops` | `technical-director` | `code-reviewer` |

## Path Rules (`.ags/rules/`)
Load the matching rule before reading/writing files in these scopes:
- `.ags/rules/agent-memory.md` -> `.ags/state/**`, `.ags/memory/**`
- `.ags/rules/ai-code.md` -> `src/ai/**`, `Assets/Scripts/AI/**`, `Source/*/AI/**`, `**/Features/*/AI/**`
- `.ags/rules/animation-3cs.md` -> `src/animation/**`, `Assets/Scripts/Animation/**`, `Source/*/Animation/**`
- `.ags/rules/audio-code.md` -> `src/audio/**`, `Assets/Scripts/Audio/**`, `Source/*/Audio/**`
- `.ags/rules/build-cert-modding.md` -> `export_presets.cfg`, `**/*.Build.cs`, `**/*.Target.cs`, `ProjectSettings/**`
- `.ags/rules/data-files.md` -> `assets/data/**`, `Assets/Data/**`, `Content/Data/**`
- `.ags/rules/design-docs.md` -> `design/gdd/**`
- `.ags/rules/engine-code.md` -> `src/core/**`, `Assets/Scripts/Core/**`, `Source/*/Core/**`
- `.ags/rules/gameplay-code.md` -> `src/gameplay/**`, `Assets/Scripts/Gameplay/**`, `Source/*/Gameplay/**`, `**/Features/**`
- `.ags/rules/input-controls.md` -> `src/input/**`, `Assets/Scripts/Input/**`, `Source/*/Input/**`
- `.ags/rules/lighting-postprocess.md` -> `**/lighting/**`, `**/environments/**`, `**/*postprocess*`, `**/*.tres`, `**/*.mat`
- `.ags/rules/narrative.md` -> `design/narrative/**`
- `.ags/rules/network-code.md` -> `src/networking/**`, `Assets/Scripts/Networking/**`, `Source/*/Networking/**`
- `.ags/rules/prototype-code.md` -> `prototypes/**`
- `.ags/rules/save-persistence.md` -> `src/save/**`, `Assets/Scripts/Save/**`, `Source/*/Save/**`
- `.ags/rules/scenes-levels-l10n.md` -> `**/*.tscn`, `**/*.unity`, `**/*.prefab`, `localization/**`
- `.ags/rules/shader-code.md` -> `assets/shaders/**`, `Assets/Shaders/**`, `Shaders/**`, `**/*.gdshader`, `**/*.shader`, `**/*.hlsl`, `**/*.usf`, `**/*.ush`, `**/*.wgsl`, `**/*.glsl`
- `.ags/rules/skill-authoring.md` -> `.agents/skills/**`, `.ags/roles/**`, `.ags/gates/**`
- `.ags/rules/test-standards.md` -> `tests/**`, `Assets/Tests/**`, `Source/*/Tests/**`
- `.ags/rules/ui-code.md` -> `src/ui/**`, `Assets/Scripts/UI/**`, `Source/*/UI/**`
- `.ags/rules/ui-typography-motion.md` -> `src/ui/**`, `assets/fonts/**`, `assets/ui/**`, `**/*.css`, `**/*.uss`, `**/*.uxml`, `**/*.theme`
- `.ags/rules/vfx-particles.md` -> `assets/vfx/**`, `Assets/VFX/**`, `Content/VFX/**`
