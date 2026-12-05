<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/hero-light.svg">
  <img alt="Agents Game Studio v3.0: Multi-harness closed-loop AI game studio across 11 engines and 12 game genres" src="docs/assets/hero-dark.svg" width="100%">
</picture>

<br/>

[![License: MIT](https://img.shields.io/badge/license-MIT-0284C7?style=flat-square)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B_zero_deps-059669?style=flat-square)](pyproject.toml)
[![24 Skills](https://img.shields.io/badge/skills-24_unified-0D9488?style=flat-square)](core/skills/)
[![81 Roles](https://img.shields.io/badge/roles-12_core_%2B_33_engine_%2B_36_lenses-6366F1?style=flat-square)](core/agents/)
[![12 Genres](https://img.shields.io/badge/genre_cartridges-12-EC4899?style=flat-square)](core/genres/)
[![35 Gates](https://img.shields.io/badge/director_gates-35-D97706?style=flat-square)](core/gates/)
[![11 Engines](https://img.shields.io/badge/engines-Godot_%7C_Unity_%7C_Unreal_%7C_Bevy_%7C_Web_%7C_Lua_%7C_GML_%7C_SDL3_%7C_UGC-334155?style=flat-square)](core/engine-reference/)

<p>
  <strong>Multi-harness, engine-aware, genre-composable AI game studio framework (v3.0).</strong><br/>
  One canonical studio core and a zero-dependency Python stdlib runtime for <strong>Codex</strong>, <strong>Antigravity</strong>, <strong>OpenCode</strong>, <strong>Claude Code</strong>, and <strong>Universal <code>AGENTS.md</code></strong> agents.
</p>

<p>
  <a href="#quick-start">Quick Start</a> &nbsp;&middot;&nbsp;
  <a href="#why-ags-v3">Why AGS v3</a> &nbsp;&middot;&nbsp;
  <a href="#closed-loop-architecture">Architecture</a> &nbsp;&middot;&nbsp;
  <a href="#engines-genres-and-rigor">Engines &amp; Genres</a> &nbsp;&middot;&nbsp;
  <a href="#supported-harnesses">Harnesses</a> &nbsp;&middot;&nbsp;
  <a href="#24-cohesive-skills">24 Skills</a> &nbsp;&middot;&nbsp;
  <a href="#cli-reference">CLI &amp; MCP</a> &nbsp;&middot;&nbsp;
  <a href="#documentation-and-testing">Docs</a>
</p>

</div>

## Quick Start

Requires **Python 3.10+** (pure stdlib, zero third-party packages) and optionally Git plus your game engine.

### 1. Install the CLI and initialize your game repo

```bash
git clone https://github.com/BoyinGlasses/Agents-Game-Studio.git
cd Agents-Game-Studio
pip install -e .

# Pick an engine, composable genre cartridges, harnesses, and process rigor (jam | indie | studio)
ags init ../my-game --engine godot --genre roguelike,shooter --harness codex,antigravity --rigor indie --lfs --mcp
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

Open `../my-game` in your AI coding harness and run **`ags-start`** (or `$ags-start` in Codex). AGS reads `project.yaml` (`schema_version: 2`), checks your current production stage, loads active genre cartridges, and guides you through the studio loop:

```text
ags-ideate -> ags-gdd / ags-audio / ags-simulate -> ags-architect -> ags-plan -> ags-dev -> ags-verify -> ags-qa -> ags-gtm -> ags-release
```

> [!TIP]
> Every initialized game project gets a standalone, self-contained `.ags/cli.py` plus `.ags/manifest.json`. Hooks, preflight, simulations, MCP stdio tools, non-destructive `ags sync`, and static validators run offline inside your game repo with zero runtime dependency on this framework repository.

## Why AGS v3?

| What breaks with plain AI game coding | How AGS v3 solves it |
|---|---|
| Design decisions vanish & balance numbers are guessed | **O(1) Dynamic Compass + Deterministic Simulation Lab (`ags simulate`)**: bounded `<=12`-line session recovery plus pure-stdlib Monte Carlo economy, TTK/EHP, Markov gacha soft-pity, `BigDouble` (`>10^308`) idle curves, lock-and-key graph softlock solver, and factory throughput checks. |
| Agents edit production code unapproved or fake test passes | **Hardened Story Checkpoint Harness + Two-Tier Receipts**: under `rigor: full`, `code_root` edits require an `In Progress` story (or `.ags/state/hotfix.lock`), and `ags verify` stamps `verification_tier: FULL` vs `STATIC_ONLY` into `.ags/state/receipt.json`. |
| Multi-hunk edits, `git add . && git commit`, or `>5MB` binaries slip past hooks | **Full Post-Patch Reconstruction + Git-LFS Guard**: `PreToolUse` reconstructs multi-hunk `Edits`/`MultiEdit`/`apply_patch` payloads before disk write and blocks untracked `>5MB` binary commits lacking `filter=lfs`. |
| Syncing framework updates wipes custom project skills/agents | **Manifest-Tracked Non-Destructive `ags sync`**: `.ags/manifest.json` tracks SHA-256 hashes of AGS-managed files, preserving user-created skills/subagents and local edits (`[PRESERVED LOCAL EDIT]`). |
| Models emit stale engine APIs or ignore genre invariants | **11 Engine Targets + 12 Composable Genre Cartridges**: mounts only your engine's specialists (`<=2.5KB` each) and `system_type:`-scoped genre rules (rollback fighting, DSP rhythm clock, server-rewound shooter, asymmetric MMO packet filtering, 90Hz VR comfort). |

## Closed-Loop Architecture

```mermaid
flowchart LR
    H["1. Hardened Hooks<br/>ags/hooks.py<br/>multi-hunk + LFS + rigor"]
    R["2. Thin Router<br/>AGENTS.md (&lt;110L)<br/>+ 20 hybrid rules"]
    S["3. 24 Skills + 12 Genres<br/>ags-*/SKILL.md<br/>+ 10 CONTRACT.md"]
    A["4. Studio Roles<br/>.ags/roles/<br/>12 core + engine + 36 lenses"]
    V["5. Two-Tier Verify + Sim + Bridge<br/>receipt.json (FULL/STATIC_ONLY)<br/>+ sim-receipt + MCP"]

    H --> R --> S --> A --> V
    V -->|"story_gate + checkpoint_sync"| H
```

## Engines, Genres, and Rigor

### 11 Supported Engines (`--engine`, 3 Tier-1 Max + 6 Tier-2 Packs)

| Tier | Flag(s) | Pinned Target | Specialists | Built-in Static & Compiler Validators (`ags verify`) |
|---|---|---|---:|---|
| **Tier-1 Max** | `godot` | **Godot 4.6** | 5 | Legacy Godot 3 syntax, `.gdshader` `shader_type`, C# `partial`, nearest `project.godot` `ext_resource`/UID check, `godot --headless --check-only` |
| **Tier-1 Max** | `unity` | **Unity 6.3 LTS** | 5 | Missing/orphaned `.meta`, duplicate `.meta` GUIDs, `.asmdef` cycle DFS, `Update()` allocs, legacy `rb.velocity` vs `linearVelocity`, `dotnet build` |
| **Tier-1 Max** | `unreal` | **Unreal 5.7** | 5 | `.generated.h` last-include order, raw `UObject*` GC hazard check, `UPROPERTY(Replicated)` `GetLifetimeReplicatedProps`, `.Build.cs` |
| **Tier-2** | `web` | **Phaser 3.87 / Pixi 8 / Three r172** | 3 | Unclamped `requestAnimationFrame` delta warning, `tsconfig.json` `tsc --noEmit` |
| **Tier-2** | `bevy` | **Bevy 0.15+ (Rust ECS)** | 3 | Conflicting `Query<&mut T>` + `Query<&T>` without `Without<T>`, deprecated `.spawn_bundle()`, `cargo check` |
| **Tier-2** | `love2d`, `defold` | **LÖVE 11.5 / Defold 1.9** | 3 | Hot-loop per-frame Lua table allocation check, `luac -p` syntax compiler |
| **Tier-2** | `gamemaker` | **GameMaker 2024 LTS+** | 3 | Trailing-comma `.yyp` JSON validation, unfreed `ds_*_create` / `surface_create` leak audit |
| **Tier-2** | `custom` | **C/C++20 + SDL3 / Raylib 5.5** | 3 | Header include-guard check, legacy SDL2 `SDL_QUIT` inside SDL3 `CMakeLists.txt` projects |
| **Tier-2** | `roblox`, `uefn` | **Roblox Luau / UEFN Verse** | 3 | Luau `OnServerEvent` missing `typeof()` anti-exploit blocker, `--!strict` check, unguarded Verse `<decides>` indexing |
| **Agnostic** | `none` | **Engine-agnostic** | 0 | Universal JSON, YAML, and TOML validation |

### 12 Composable Genre Cartridges (`--genre`)

Mount one or more genre cartridges (with ergonomic aliases like `--genre fps,metroidvania,gacha`) into `.ags/genres/`:
`fighting` · `rts-4x-sim` · `rhythm` · `shooter` · `open-world-survival` · `roguelike-arpg` · `racing-sports` · `puzzle-imsim` · `narrative-cozy` · `mobile-idle-gacha` · `coop-social-mmo` · `vr-spatial`

### Three Rigor Presets (`--rigor`)

| Preset | Alias | Workflow & Docs | Code Root Guard | Story Closure (`story_gate`) |
|---|---|---|---|---|
| `jam` | `minimal` | Terse docs, coarse stories | Exempt | Fresh `PASS` receipt (`STATIC_ONLY` or `FULL`) |
| `indie` | `standard` | Balanced docs & QA | Advisory warning | Fresh `PASS` receipt (`STATIC_ONLY` or `FULL`) |
| `studio` | `full` | Thorough docs, full QA | Blocks `code_root` without `In Progress` story or `hotfix.lock` | Requires `verification_tier: FULL` (or explicit `NOT VERIFIED` rationale) |

## Supported Harnesses

| Harness | Flag | Generated Files | v3 Integration Highlights |
|---|---|---|---|
| **Codex** | `codex` | `.codex/config.toml`, `.codex/agents/*.toml`, `.codex/hooks.json` | Native subagents (`<=2.5KB`), `multi_agent = true`, 1-time path-rule injection, `[mcp_servers.ags-studio]` (default in `indie`/`studio`). |
| **Antigravity** | `antigravity` | `.agents/hooks.json`, `.agents/rules/ags-*.md` | Expanded multi-edit hook matchers + 20 `trigger: glob` workspace rules. |
| **OpenCode** | `opencode` | `opencode.json`, `.opencode/agents/*.md`, `.opencode/plugins/ags-hooks.ts` | Role tool permissions, TypeScript hook bridge, `mcp.ags-studio` (default in `indie`/`studio`). |
| **Claude Code** | `claude` | `CLAUDE.md`, `.claude/agents/*.md`, `.claude/rules/ags-*.md`, `.claude/settings.json` | Exit-`2` policy hooks, 20 `paths:` frontmatter rules, `.mcp.json` (default in `indie`/`studio`). |
| **Universal** | `universal` | `AGENTS.md`, `project.yaml`, `.agents/skills/ags-*/`, `.ags/` | Zero-lock-in layout for any agent supporting `AGENTS.md` + Agent Skills. |

## 24 Cohesive Skills

| Stage / Domain | Skills & Purpose |
|---|---|
| **Setup & Discovery** | `ags-new-game` (scaffold) · `ags-start` (orient & stage detect) · `ags-settings` (engine/rigor/genre config) · `ags-adopt` (brownfield audit, v1/v2 migration, reverse-doc) |
| **Design, Art, Audio & Sim** | `ags-ideate` (pillars, spikes, vertical slice) · `ags-gdd` (systems index & genre-aware GDDs) · `ags-art-ux` (Art Bible, AI provenance, HUD/UX, a11y) · **`ags-audio`** (Sound Bible, adaptive music, spatial SFX, VO sheets) · **`ags-simulate`** (Monte Carlo economy, TTK, odds, `BigDouble` idle, graph solver, throughput) · `ags-design-review` (balance, consistency, change impact) |
| **Architecture & Planning** | `ags-architect` (master architecture, ADRs, control manifest) · `ags-arch-review` (traceability, conflicts, tech debt) · `ags-plan` (epics, stories, estimates, sprints, retros) |
| **Build & Verification** | `ags-dev` (story readiness & Checkpoint #1 implementation) · `ags-verify` (code review, two-tier receipt audit, Checkpoint #2) · `ags-qa` (test infra, smoke, regression, soak, playtests) · `ags-bugs` (bug reports & triage) · `ags-diagnose` (perf/PSO profiling & anti-cheat/security audit) |
| **Teams, Gates, GTM & Ship** | `ags-team` (multi-discipline domain teams) · `ags-gate` (7-stage phase-gate verdicts across 35 director gates) · `ags-localize` (i18n extraction, `{placeholder}` parity, string freeze) · **`ags-gtm`** (Steam/store pages, console/Deck cert TRCs/XRs, ratings, monetization ethics, live-ops) · `ags-release` (checklists, changelogs, day-one, hotfix) · `ags-skill-ops` (lint & eval studio skills) |

### What's Inside `core/`

| Component | Count | Source | Budget / Contract |
|---|---:|---|---|
| Unified workflow skills | 24 | [`core/skills/`](core/skills/) -> [`skills/`](skills/) | `SKILL.md <= 220` lines + 10 stateful `CONTRACT.md <= 80` lines |
| Composable genre cartridges | 12 | [`core/genres/`](core/genres/) | `system_type:`-scoped GDD extensions, ADR invariants, sim bindings |
| Core studio roles | 12 | [`core/agents/core/`](core/agents/core/) | `<= 2.5KB` each; 5 `read-only` reviewers + 7 `workspace-write` executors |
| Engine specialist packs | 33 | [`core/agents/engines/`](core/agents/engines/) | `<= 2.5KB` each; 15 Tier-1 (`5x3`) + 18 Tier-2 (`3x6`) |
| Domain lenses | 36 | [`core/agents/lenses/`](core/agents/lenses/) | `<= 3.0KB` each; `role_kind: lens` (zero sandbox escalation), 100% bidirectional sync |
| Director & lead gates | 35 | [`core/gates/`](core/gates/) | `NOT ASSESSED` ranking + `Special Handling`, zero orphaned gates |
| Hybrid path/domain rules | 21 | [`core/rules/`](core/rules/) | `<110`-line `AGENTS.md` + 20 domain/extension rules (`<= 45` lines each) |
| Document templates | 42 + `project.yaml` | [`core/templates/`](core/templates/) | Zero orphaned templates; reconciled `schema_version: 2` |
| Engine reference docs | 84 | [`core/engine-reference/`](core/engine-reference/) | All 9 engine packs (`modules/*.md <= 180` lines) |

## CLI Reference

Inside an initialized game project, replace `ags` with `python .ags/cli.py`.

| Command | What it does |
|---|---|
| `ags init [dir] --engine <e> [--genre <g>] [--harness <h>] [--rigor <r>] [--lfs] [--mcp\|--no-mcp]` | Assemble a new AGS v3 game project from `core/` (MCP enabled by default in `indie`/`studio`) |
| `ags sync [dir] [--engine <e>] [--genre <g>] [--mcp\|--no-mcp] [--force]` | Non-destructively sync managed files via `.ags/manifest.json` (with offline fallback) |
| `ags simulate <economy\|combat-ttk\|odds\|idle-curve\|graph-solver\|throughput> [--seed N] [--json]` | Run deterministic quantitative simulations and write `.ags/state/sim-receipt.json` |
| `ags verify [dir] [--engine <e>] [--fast] [--json]` | Run universal, static, and optional compiler/test checks; stamp two-tier `receipt.json` |
| `ags bridge <status\|probe\|install> [--action metrics\|scene_tree\|screenshot]` | Query opt-in live Editor/PlayMode bridge or emit honest `BRIDGE_OFFLINE` / `BRIDGE_HEADLESS_ONLY` |
| `ags mcp [--root <dir>]` | Start pure-stdlib JSON-RPC 2.0 stdio MCP server exposing 6 deterministic studio tools |
| `ags doctor [dir] [--json]` | Validate harness configs, hooks, engine CLIs, Git LFS, MCP, and skills |
| `ags preflight <skill> [target]` | Emit resolved `schema_version: 2` config, genres, cert targets, and receipts as JSON |
| `ags hook --harness <h> <event>` | Execute lifecycle hooks across `codex`, `antigravity`, `opencode`, and `claude` |
| `ags build [--check]` | Maintainer tool: compile `core/skills/` -> `skills/` and sync root `3.0.0` manifests |

<details>
<summary><strong>All 14 deterministic studio checks (<code>ags check &lt;subcommand&gt;</code>)</strong></summary>

| Subcommand | Purpose |
|---|---|
| `ags check adr-graph [adr-dir]` | Build ADR dependency graph and detect cycles deterministically |
| `ags check gdd [target]` | Check canonical + `system_type:` genre GDD headings and flag `TODO`/`[To be designed]` placeholders |
| `ags check artifacts [--phase <id>]` | Evaluate `.ags/workflow-catalog.yaml` artifact specs across all 7 stages |
| `ags check coherence` | Reconcile `project.yaml` against `docs/engine-reference/` and real engine manifests |
| `ags check receipts <hash\|check\|sections-hash\|sections-check> ...` | Compute content hashes and section-level diffs for review receipts |
| `ags check review-scope` | Compute incremental cross-GDD review scope from git history and dependencies |
| `ags check rotate-state [--dry-run]` | Archive narrative notes in `production/session-state/active.md` while keeping the bounded checkpoint |
| `ags check lfs` | Detect `>5MB` or heavy binary assets missing `filter=lfs` in `.gitattributes` |
| `ags check save-compat` | Verify monotonic `migrate_vN_to_vN+1` save migrators and `tests/fixtures/saves/*.json` |
| `ags check l10n` | Audit hardcoded UI strings, locale key parity, `{placeholder}` safety, and string freeze |
| `ags check assets` | Audit `[category]_[context]_[name]_[variant].[ext]` naming and `asset-manifest.md` AI provenance |
| `ags check compliance` | Scan GDDs/config for gacha odds disclosure, simulated gambling, privacy, and Steam AI disclosure |
| `ags check migrate-v1 [--dry-run \| --finalize]` | Convert legacy CCGS v1.0 `.txt`/markdown config files into `project.yaml` |
| `ags check migrate-v2 [--dry-run]` | Upgrade AGS v2 `schema_version: 1` `project.yaml` to v3 `schema_version: 2` |

</details>

## Documentation and Testing

| Guide | What you will find |
|---|---|
| [AGS v3 Max-Out Design Spec](docs/superpowers/specs/2026-12-05-ags-v3-max-out-design.md) | Architectural invariants, 12 locked decisions, budgets, and wave design |
| [Architecture Deep Dive](docs/architecture/ags-v2-architecture.md) | Closed-loop hook design and adapter translation matrix |
| [Zero-Loss Parity Ledger](docs/PARITY-LEDGER.md) | Complete 1-to-1 mapping from 75 legacy `ccgs-*` skills and 49 agents |
| [Migration Guide](docs/MIGRATION.md) | Upgrading CCGS v1.x and AGS v2.0 repos (`migrate-v1` & `migrate-v2`) |
| [Eval Rubric & Specs](tests/eval/README.md) | Behavioral eval catalog (`24` skills, `81` roles) and scoring rubric |
| [Changelog](CHANGELOG.md) | Release notes for v3.0.0 and v2.0.0 |

Run the full framework test suite and build sync verification locally:

```bash
python -m unittest discover -s tests -v
python -m ags.build --check
python ags_cli.py doctor --json
```

## Credits and License

**Agents Game Studio v3.0** builds on [Codex-Game-Studio](https://github.com/BoyinGlasses/Codex-Game-Studio) and adapts [Claude Code Game Studios](https://github.com/Donchitos/Claude-Code-Game-Studios) by Donchitos.

Licensed under **MIT**. See [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md).
