<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/hero-light.svg">
  <img alt="Agents Game Studio v2.0: Multi-harness closed-loop AI game studio for Godot 4, Unity 6, and Unreal Engine 5" src="docs/assets/hero-dark.svg" width="100%">
</picture>

<br/>

[![License: MIT](https://img.shields.io/badge/license-MIT-0284C7?style=flat-square)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B_zero_deps-059669?style=flat-square)](pyproject.toml)
[![21 Skills](https://img.shields.io/badge/skills-21_unified-0D9488?style=flat-square)](core/skills/)
[![52 Roles](https://img.shields.io/badge/roles-12_core_%2B_15_engine_%2B_25_lenses-6366F1?style=flat-square)](core/agents/)
[![28 Gates](https://img.shields.io/badge/director_gates-28-D97706?style=flat-square)](core/gates/)
[![Engines](https://img.shields.io/badge/engines-Godot_4.6_%7C_Unity_6.3_%7C_Unreal_5.7-334155?style=flat-square)](core/engine-reference/)

<p>
  <strong>Multi-harness, engine-aware AI game studio framework.</strong><br/>
  One canonical studio core and a zero-dependency Python runtime for <strong>Codex</strong>, <strong>Antigravity</strong>, <strong>OpenCode</strong>, <strong>Claude Code</strong>, and <strong>Universal <code>AGENTS.md</code></strong> agents.
</p>

<p>
  <a href="#quick-start">Quick Start</a> &nbsp;&middot;&nbsp;
  <a href="#why-ags-v2">Why AGS v2</a> &nbsp;&middot;&nbsp;
  <a href="#closed-loop-architecture">Architecture</a> &nbsp;&middot;&nbsp;
  <a href="#engines-and-rigor">Engines &amp; Rigor</a> &nbsp;&middot;&nbsp;
  <a href="#supported-harnesses">Harnesses</a> &nbsp;&middot;&nbsp;
  <a href="#21-cohesive-skills">21 Skills</a> &nbsp;&middot;&nbsp;
  <a href="#cli-reference">CLI</a> &nbsp;&middot;&nbsp;
  <a href="#documentation-and-testing">Docs</a>
</p>

</div>

## Quick Start

Requires **Python 3.10+** (pure stdlib, zero third-party packages) and optionally Git plus your game engine (**Godot 4**, **Unity 6**, or **Unreal Engine 5**).

### 1. Install the CLI and initialize your game repo

```bash
git clone https://github.com/BoyinGlasses/Agents-Game-Studio.git
cd Agents-Game-Studio
pip install -e .

# Pick one engine, one or more AI harnesses, and your process rigor (jam | indie | studio)
ags init ../my-game --engine godot --harness codex,antigravity --rigor indie
```

Prefer running without `pip install`? Replace `ags` with `python ags_cli.py`.

<details>
<summary><strong>Using Codex Plugin Marketplace instead?</strong></summary>

```bash
codex plugin marketplace add BoyinGlasses/Agents-Game-Studio
codex plugin add agents-game-studio@agents-game-studio
```

</details>

### 2. Open your game folder and invoke `ags-start`

Open `../my-game` in your AI coding harness and run **`ags-start`** (or `$ags-start` in Codex). AGS reads `project.yaml`, checks your current production stage, configures engine paths with `ags-settings`, and guides you through the production loop:

```text
ags-ideate -> ags-gdd -> ags-architect -> ags-plan -> ags-dev -> ags-verify -> ags-qa -> ags-release
```

> [!TIP]
> Every initialized game project gets a standalone, self-contained `.ags/cli.py`. Hooks, preflight checks, and static validators run offline inside your game repo with no runtime dependency on this framework repository. `tests/eval/` stays in the framework repo and is never copied into your game.

## Why AGS v2?

Building a real game with an AI assistant tends to break down in five predictable ways. AGS v2 replaces loose prompt guidelines with enforceable workspace hooks, engine isolation, and verification receipts.

| What breaks with plain AI coding | How AGS v2 solves it |
|---|---|
| Design decisions vanish into old chat threads | **File-backed memory + O(1) Dynamic Compass**: `session_start` reads `project.yaml` and a bounded checkpoint (`<= 12` lines) in `production/session-state/active.md`. |
| Agents ask permission before every routine file edit | **Story Checkpoint Harness**: approve goal, scope, and acceptance criteria once (**Checkpoint 1**), let implementation run uninterrupted in scope, then confirm evidence and playtest before closing (**Checkpoint 2**). |
| Reviewers edit code under audit or rubber-stamp untested work | **Read-only reviewer sandboxes + anti-hallucination receipts**: all 5 reviewer roles run `sandbox_mode: read-only`, and `story_gate` blocks `Status: Complete` unless `.ags/state/receipt.json` matches the workspace `tree_hash` (or logs an explicit `NOT VERIFIED` rationale). |
| Models emit stale Godot 3, Unity 2022, or UE 5.3 APIs | **Single-engine isolation + version-pinned docs**: `ags init --engine <e>` installs only your engine's 5 specialists, post-cutoff API references (Godot 4.6, Unity 6.3 LTS, Unreal 5.7), and static validators. |
| Locked into one AI tool or fragile Bash scripts on Windows | **1 Core, 5 Harnesses + Pure Python**: a single `core/` tree compiles into Codex, Antigravity, OpenCode, Claude Code, and universal `AGENTS.md` layouts, backed by a pure-Python 3.10+ stdlib CLI. |

## Closed-Loop Architecture

Every session runs inside a five-stage deterministic loop where files hold state, routing stays under 110 lines, and completion requires verified evidence on disk.

```mermaid
flowchart LR
    H["1. Hooks<br/>ags/hooks.py<br/>O(1) compass + guards"]
    R["2. Thin Router<br/>AGENTS.md (under 110L)<br/>+ 13 path rules"]
    S["3. 21 Skills<br/>ags-*/SKILL.md<br/>lazy-loaded refs"]
    A["4. Studio Roles<br/>.ags/roles/<br/>RO review + engine pack"]
    V["5. Verify + Receipt<br/>receipt.json<br/>tree_hash + static checks"]

    H --> R --> S --> A --> V
    V -->|"story_gate + checkpoint_sync"| H
```

- **Honest `NOT ASSESSED` ranking**: every skill, gate, and rubric enforces `FAIL / BLOCKED > NOT ASSESSED > PASS`. Skipped checks or missing files never silently collapse to `PASS`.
- **Game-Native coding rubric**: favors engine-idiomatic composition (Godot nodes/signals, Unity `ScriptableObject`/Jobs, Unreal `UActorComponent`/Subsystems/GAS), zero hot-path allocations, and data-driven tuning over generic enterprise boilerplate.

## Engines and Rigor

### Single-Engine Isolation (`--engine`)

Only the engine you choose gets installed into your game repository, keeping role lists and docs focused.

| Flag | Pinned Target | Installed Specialists (5) | Ref Docs | Built-in Static Checks (`ags verify`) |
|---|---|---|---:|---|
| `--engine godot` | **Godot 4.6** | `godot-specialist`, GDScript, C#, GDExtension, Shader | 12 | Legacy Godot 3 GDScript scanner, broken `.tscn`/`.tres` `ext_resource` paths, optional `godot --headless --check-only` |
| `--engine unity` | **Unity 6.3 LTS** | `unity-specialist`, DOTS, Addressables, Shader, UI | 17 | Missing/orphaned `.meta` pair checks, `FindObjectOfType`/`GetComponent` inside `Update()`, optional `dotnet build` |
| `--engine unreal` | **Unreal 5.7** | `unreal-specialist`, Blueprint, GAS, Replication, UMG | 18 | `.generated.h` include ordering validation on `UCLASS`/`USTRUCT` headers |
| `--engine none` | **Engine-agnostic** | 12 core roles + 25 lenses only | 1 | Universal JSON, YAML, and TOML syntax checks |

### Three Rigor Presets (`--rigor`)

Scale process depth to match your project instead of fighting studio bureaucracy during a 48-hour jam.

| Preset | Alias | Workflow & Docs | Stories & QA | Review Depth | Best For |
|---|---|---|---|---|---|
| `jam` | `minimal` | Minimal, terse docs | Coarse stories, minimal QA | `solo` | Game jams, fast prototypes, solo experiments |
| `indie` | `standard` | Standard, balanced docs | Balanced stories & QA | `lean` | Indie titles, solo or small-team production |
| `studio` | `full` | Full, thorough docs | Fine-grained stories, full QA | `full` | Multi-discipline teams, milestone gates, cert prep |

> [!NOTE]
> Changing `modes.rigor` in `project.yaml` moves all six underlying knobs together unless you pin a specific override. Personal developer preferences go in `project.local.yaml` (gitignored by default).

## Supported Harnesses

Mix and match adapters with `--harness codex,antigravity`, `--harness all`, or keep it minimal with `--harness universal`.

| Harness | Flag | Generated Files | Integration Details |
|---|---|---|---|
| **Codex** | `codex` | `.codex/config.toml`, `.codex/agents/*.toml`, `.codex/hooks.json` | Native multi-agent roles with enforced `sandbox_mode` (`read-only` for reviewers) and `model_reasoning_effort`. Trust hooks via `/hooks` on first open; invoke with `$ags-start` or `ags-start`. |
| **Antigravity** | `antigravity` | `.agents/hooks.json`, `.agents/rules/ags-rules.md`, `.agents/skills/ags-*/` | CamelCase protojson hooks (`SessionStart`, `PreToolUse`, `PostToolUse`, `Stop`) and scoped workspace rules. |
| **OpenCode** | `opencode` | `opencode.json`, `.opencode/agents/*.md`, `.opencode/plugins/ags-hooks.ts` | Tool permissions, agent modes, and a thin TypeScript hook plugin forwarding events to `python .ags/cli.py hook --harness opencode`. |
| **Claude Code** | `claude` | `CLAUDE.md` (`@AGENTS.md`), `.claude/agents/*.md`, `.claude/settings.json` | Routes hooks through `.ags/cli.py hook --harness claude` using exit code `2` on policy blocks. |
| **Universal** | `universal` | `AGENTS.md`, `project.yaml`, `.agents/skills/ags-*/`, `.ags/` | Works out of the box with any coding agent reading `AGENTS.md` and the Agent Skills directory layout. |

## Inside an Initialized Game Project

Running `ags init ../starbound --engine godot --harness codex,antigravity --rigor indie` produces a clean workspace ready to commit:

```text
starbound/
├── AGENTS.md                  # <110-line routing table + Story Checkpoint rules
├── project.yaml               # Single source of truth for engine, rigor & overrides
├── .agents/skills/ags-*/      # 21 unified workflow skills (+ lazy references)
├── .ags/
│   ├── cli.py                 # Standalone zero-dependency runtime CLI
│   ├── roles/                 # 12 core + 5 active engine specialists + 25 lenses (42 total)
│   ├── gates/                 # 28 director & lead gate checklists
│   ├── rules/                 # 13 path-scoped Game-Native rules
│   └── templates/             # 48 production & design templates
├── .codex/                    # Codex multi-agent config, role TOMLs, hooks
├── docs/engine-reference/     # Only Godot 4.6 API docs (Unity/Unreal omitted)
├── design/  production/  src/  assets/
```

Verify your workspace and generate a fresh tree-hash receipt at any time:

```text
$ python .ags/cli.py verify
AGS Verify [godot] verdict=PASS tree_hash=68545c85d83a
  [PASS] universal_syntax
  [PASS] godot_gdscript_syntax
  [PASS] godot_ext_resource_paths
  [SKIPPED] godot_headless_check

$ python .ags/cli.py doctor
AGS Doctor (./starbound) — OK
  [PASS] config_resolution
  [PASS] enabled_harnesses
  [PASS] hook_execution
  [WARN] engine_cli_availability
  [PASS] duplicate_skills
```

## 21 Cohesive Skills

AGS v2 consolidates all 75 legacy `ccgs-*` workflows into 21 intent-scoped skills (`SKILL.md <= 220` lines each, with specialized sub-modes lazy-loaded from `references/*.md`). See the complete 75-to-21 mapping in [`docs/PARITY-LEDGER.md`](docs/PARITY-LEDGER.md).

| Stage / Domain | Skills & Purpose |
|---|---|
| **Setup & Discovery** | `ags-new-game` (scaffold) · `ags-start` (orient & stage detect) · `ags-settings` (engine/rigor config) · `ags-adopt` (brownfield audit & reverse-doc) |
| **Design & Art/UX** | `ags-ideate` (pillars, spikes, vertical slice) · `ags-gdd` (systems index & GDDs) · `ags-art-ux` (Art Bible, asset specs, HUD/UX, a11y) · `ags-design-review` (balance, consistency, change impact) |
| **Architecture & Planning** | `ags-architect` (master architecture, ADRs, control manifest) · `ags-arch-review` (traceability, conflicts, tech debt) · `ags-plan` (epics, stories, estimates, sprints, retros) |
| **Build & Verification** | `ags-dev` (story readiness & implementation) · `ags-verify` (code review, evidence audit, story closure) · `ags-qa` (test infra, smoke, regression, soak, playtests) · `ags-bugs` (bug reports & triage) · `ags-diagnose` (perf profiling & security audit) |
| **Teams, Gates & Release** | `ags-team` (multi-discipline domain teams) · `ags-gate` (7-stage phase-gate verdicts) · `ags-localize` (i18n extraction, RTL/CJK, freeze) · `ags-release` (checklists, changelogs, day-one, hotfix) · `ags-skill-ops` (lint & eval studio skills) |

### What's Inside `core/`

| Component | Count | Source | Role |
|---|---:|---|---|
| Unified workflow skills | 21 | [`core/skills/`](core/skills/) -> [`skills/`](skills/) | Intent-scoped `SKILL.md` + lazy-loaded sub-mode references |
| Core studio roles | 12 | [`core/agents/core/`](core/agents/core/) | 5 strictly `read-only` reviewers + 7 `workspace-write` executors |
| Engine specialist packs | 15 | [`core/agents/engines/`](core/agents/engines/) | 5 Godot + 5 Unity + 5 Unreal specialists (isolated per project) |
| Domain lenses | 25 | [`core/agents/lenses/`](core/agents/lenses/) | Specialized checklists (AI, networking, audio, narrative, economy, security, l10n) |
| Director & lead gates | 28 | [`core/gates/`](core/gates/) | Structured gate prompts indexed in [`core/gates/INDEX.md`](core/gates/INDEX.md) |
| Path-scoped rules & router | 14 | [`core/rules/`](core/rules/) | `<110`-line `AGENTS.md` router + 13 Game-Native rules across `src/`, `Assets/`, `Source/` |
| Document templates | 48 + `project.yaml` | [`core/templates/`](core/templates/) | GDDs, ADRs, art/sound bibles, UX specs, epics, stories, test plans, session state |
| Engine reference docs | 48 | [`core/engine-reference/`](core/engine-reference/) | Version-pinned Godot 4.6, Unity 6.3 LTS, and Unreal Engine 5.7 docs |

<details>
<summary><strong>Browse all 52 Studio Roles (12 Core + 15 Engine Specialists + 25 Domain Lenses)</strong></summary>

#### 5 Strictly Read-Only Core Reviewers (`sandbox_mode: read-only`)
| Role | Effort | Responsibility |
|---|---|---|
| `scout` | `low` | Fast codebase, GDD, ADR, and session-state reconnaissance with `file:line` citations |
| `creative-director` | `high` | Game pillars, core fantasy, MDA aesthetics, scope arbitration, creative gates |
| `technical-director` | `high` | Master technical design, ADRs, performance/memory budgets, engine version risk |
| `qa-lead` | `high` | Shift-left testability readiness, story-type evidence gates, bug triage, release QA |
| `code-reviewer` | `high` | Game-Native rubric, ADR compliance, testability, and game security audits |

#### 7 Workspace-Write Core Executors (`sandbox_mode: workspace-write`)
`producer` · `game-designer` · `art-ux-director` · `prototyper` · `gameplay-coder` · `tech-artist` · `test-engineer`

#### 15 Engine Specialists (5 installed per `--engine`)
- **Godot 4.6**: `godot-specialist`, `godot-gdscript-specialist`, `godot-csharp-specialist`, `godot-gdextension-specialist`, `godot-shader-specialist`
- **Unity 6.3 LTS**: `unity-specialist`, `unity-dots-specialist`, `unity-addressables-specialist`, `unity-shader-specialist`, `unity-ui-specialist`
- **Unreal 5.7**: `unreal-specialist`, `ue-blueprint-specialist`, `ue-gas-specialist`, `ue-replication-specialist`, `ue-umg-specialist`

#### 25 Domain Lenses
`accessibility-specialist` · `ai-programmer` · `analytics-engineer` · `art-director` · `audio-director` · `community-manager` · `devops-engineer` · `economy-designer` · `engine-programmer` · `lead-programmer` · `level-designer` · `live-ops-designer` · `localization-lead` · `narrative-director` · `network-programmer` · `performance-analyst` · `release-manager` · `security-engineer` · `sound-designer` · `systems-designer` · `tools-programmer` · `ui-programmer` · `ux-designer` · `world-builder` · `writer`

</details>

## CLI Reference

Inside an initialized game project, replace `ags` with `python .ags/cli.py`.

| Command | What it does |
|---|---|
| `ags init [dir] --engine <e> --harness <h> [--rigor <r>]` | Assemble a new game project from `core/` for your engine, harnesses, and rigor preset |
| `ags sync [dir]` | Refresh `.ags/cli.py`, skills, roles, templates, and harness configs in an existing AGS v2 repo |
| `ags doctor [dir] [--json]` | Validate harness JSON/TOML configs, smoke-test hooks, probe engine CLIs, flag legacy `ccgs-*` duplicates |
| `ags verify [dir] [--engine <e>] [--json]` | Run syntax and engine static validators and write `.ags/state/receipt.json` stamped with `tree_hash` |
| `ags preflight <skill> [target]` | Emit resolved config precedence (`project.local.yaml` -> `project.yaml` -> rigor -> defaults) plus receipt context as JSON |
| `ags hook --harness <h> <event>` | Run one of the 5 lifecycle hooks (`session_start`, `pre_command`, `post_edit`, `story_gate`, `checkpoint_sync`) |
| `ags build [--check]` | Maintainer tool: compile `core/skills/` -> `skills/`, root `hooks.json`, and plugin manifests (`--check` exits 0 when clean) |

<details>
<summary><strong>All 8 deterministic studio checks (<code>ags check &lt;subcommand&gt;</code>)</strong></summary>

| Subcommand | Purpose |
|---|---|
| `ags check adr-graph [adr-dir]` | Build ADR dependency graph and detect cycles deterministically |
| `ags check gdd [target]` | Check required section presence across system GDDs |
| `ags check artifacts [--phase <id>]` | Evaluate `.ags/workflow-catalog.yaml` artifact specs against files on disk |
| `ags check coherence` | Reconcile `project.yaml` declarations against `docs/engine-reference/` and real engine files |
| `ags check receipts <hash\|check\|sections-hash\|sections-check> ...` | Compute content hashes and section-level diffs for review receipts |
| `ags check review-scope` | Compute incremental cross-GDD review scope from git history and dependencies |
| `ags check rotate-state [--dry-run]` | Archive narrative notes in `production/session-state/active.md` while preserving the bounded checkpoint |
| `ags check migrate-v1 [--dry-run \| --finalize]` | Convert legacy CCGS v1.0 `.txt`/markdown config files into `project.yaml` safely |

</details>

## Documentation and Testing

| Guide | What you will find |
|---|---|
| [Architecture Deep Dive](docs/architecture/ags-v2-architecture.md) | Closed-loop hook design, adapter translation matrix, and design decisions |
| [Zero-Loss Parity Ledger](docs/PARITY-LEDGER.md) | Complete 1-to-1 mapping from 75 legacy `ccgs-*` skills and 49 agents to AGS v2 |
| [Migration Guide](docs/MIGRATION.md) | Upgrading CCGS v1.0, v1.1, and Codex-port game repos without losing design or code |
| [Eval Rubric & Specs](tests/eval/README.md) | Behavioral eval catalog, scoring rubric, and repo-only test harness |
| [Changelog](CHANGELOG.md) | Version history and v2.0.0 release summary |

Run the full framework test suite and build sync verification locally:

```bash
python -m unittest discover -s tests -v
python -m ags.build --check
python ags_cli.py doctor --json
```

## Credits and License

**Agents Game Studio v2.0** builds on [Codex-Game-Studio](https://github.com/BoyinGlasses/Codex-Game-Studio) and adapts [Claude Code Game Studios](https://github.com/Donchitos/Claude-Code-Game-Studios) by Donchitos.

Licensed under **MIT**. See [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md).
