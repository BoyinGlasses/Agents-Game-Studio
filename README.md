<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/hero-light.svg">
  <img alt="Agents Game Studio v3.0: multi-harness closed-loop AI game studio across 11 engines and 12 genres" src="docs/assets/hero-dark.svg" width="100%">
</picture>

<br/>

[![License: MIT](https://img.shields.io/badge/license-MIT-0284C7?style=flat-square)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B_zero_deps-059669?style=flat-square)](pyproject.toml)
[![24 Skills](https://img.shields.io/badge/skills-24_canonical-0D9488?style=flat-square)](core/skills/)
[![81 Roles](https://img.shields.io/badge/roles-12_core_%2B_33_engine_%2B_36_lenses-6366F1?style=flat-square)](core/agents/)
[![12 Genres](https://img.shields.io/badge/genres-12_cartridges-EC4899?style=flat-square)](core/genres/)
[![35 Gates](https://img.shields.io/badge/gates-35_director_gates-D97706?style=flat-square)](core/gates/)
[![11 Engines](https://img.shields.io/badge/engines-11_targets-334155?style=flat-square)](core/engine-reference/)

<p>
  <strong>Agents Game Studio v3.0</strong> turns a game repository into a structured, verifiable workspace for AI coding agents.<br/>
  One canonical studio core and a zero-dependency Python 3.10+ runtime for <strong>Codex</strong>, <strong>Antigravity</strong>, <strong>OpenCode</strong>, <strong>Claude Code</strong>, and <strong><code>AGENTS.md</code></strong> agents.
</p>

<p>
  <a href="#quick-start">Quick start</a> &nbsp;&middot;&nbsp;
  <a href="#why-ags-v3">Why AGS v3</a> &nbsp;&middot;&nbsp;
  <a href="#how-the-loop-works">Architecture</a> &nbsp;&middot;&nbsp;
  <a href="#engines-genres-and-rigor">Engines &amp; genres</a> &nbsp;&middot;&nbsp;
  <a href="#simulation-lab-mcp-and-engine-bridge">Sim &amp; MCP</a> &nbsp;&middot;&nbsp;
  <a href="#supported-harnesses">Harnesses</a> &nbsp;&middot;&nbsp;
  <a href="#skills-and-studio-layout">24 skills</a> &nbsp;&middot;&nbsp;
  <a href="#cli-reference">CLI</a> &nbsp;&middot;&nbsp;
  <a href="#documentation-and-tests">Docs</a>
</p>

</div>

## Quick start

You need **Python 3.10+** (pure standard library, zero PyPI packages) and optionally Git plus your target game engine.

### 1. Install the CLI and scaffold a game repo

```bash
git clone https://github.com/BoyinGlasses/Agents-Game-Studio.git
cd Agents-Game-Studio
pip install -e .

# Choose an engine, one or more genre cartridges, harnesses, and rigor (jam | indie | studio)
ags init ../my-game --engine godot --genre roguelike,shooter --harness codex,antigravity --rigor indie --lfs
```

If you prefer skipping `pip install`, replace `ags` with `python ags_cli.py`.

<details>
<summary><strong>Install via Codex Plugin Marketplace instead</strong></summary>

```bash
codex plugin marketplace add BoyinGlasses/Agents-Game-Studio
codex plugin add agents-game-studio@agents-game-studio
```

</details>

### 2. Open the repo and run `ags-start`

Open `../my-game` in your coding harness and invoke **`ags-start`** (or `$ags-start` in Codex). AGS reads `project.yaml` (`schema_version: 2`), detects your production stage, mounts the active engine and genre cartridges, and walks through the studio pipeline:

```text
ags-ideate -> ags-gdd / ags-audio / ags-simulate -> ags-architect -> ags-plan -> ags-dev -> ags-verify -> ags-qa -> ags-gtm -> ags-release
```

> [!TIP]
> Every initialized game repo gets a self-contained `.ags/cli.py` and `.ags/manifest.json`. Hooks, preflight, simulations, MCP stdio tools, offline `ags sync`, and static validators all run locally without keeping a checkout of this framework repository around.

## Why AGS v3

Plain AI game coding breaks down in predictable ways once a project passes a weekend prototype. AGS v3 replaces prompt reminders with mechanical checks:

| Failure mode | How AGS v3 handles it |
|---|---|
| Design decisions drift after compaction and balance numbers are invented by hand | Bounded `<=12`-line session recovery in `production/session-state/active.md` plus a pure-stdlib simulation runner (`ags simulate`) that writes seed-reproducible metrics to `.ags/state/sim-receipt.json`. |
| Agents edit gameplay code without approval or mark stories done after skipping tests | Under `rigor: studio`, `PreToolUse` blocks edits inside `code_root` unless a story is `Status: In Progress` (or `.ags/state/hotfix.lock` exists). `ags verify` writes `.ags/state/receipt.json` with an honest `verification_tier` (`FULL` or `STATIC_ONLY`), and `story_gate` verifies its `tree_hash` before allowing `Status: Complete`. |
| Multi-hunk edits, deletions, chained `git add . && git commit`, or huge binaries slip past hooks | `PreToolUse` reconstructs full post-edit buffers for `Edits`, `MultiEdit`, `apply_patch` (`Add`/`Update`/`Delete`/`Move to`), `write_file(Append=True)`, and MCP `apply_edits` before writing to disk. Pre-commit checks inspect `git status --porcelain -z -uall` and block files over `5 MB` lacking `filter=lfs`. |
| Syncing framework upgrades wipes custom studio gates, roles, or skills | `.ags/manifest.json` records SHA-256 hashes of framework-owned files. `ags sync` never runs `rmtree`: it updates untouched framework files, preserves user-authored files, and warns on local edits (`[PRESERVED LOCAL EDIT]`). |
| Models emit outdated engine APIs or ignore genre math and netcode constraints | `ags init` mounts only your chosen engine pack (`<=2.5KB` per specialist) and `system_type:`-scoped genre cartridges, keeping wrong-engine docs and irrelevant genre rules out of context. |

## How the loop works

```mermaid
flowchart LR
    H["1. Lifecycle hooks<br/>ags/hooks.py<br/>patch check + code_root + LFS"]
    R["2. Thin router<br/>AGENTS.md (&lt;110L)<br/>+ 20 glob rules"]
    S["3. 24 skills + 12 genres<br/>ags-*/SKILL.md<br/>+ 10 CONTRACT.md"]
    A["4. Studio roles<br/>.ags/roles/<br/>12 core + engine + 36 lenses"]
    V["5. Verify, sim &amp; MCP<br/>receipt.json (FULL/STATIC_ONLY)<br/>+ sim-receipt + bridge"]

    H --> R --> S --> A --> V
    V -->|"story_gate + checkpoint_sync"| H
```

1. **Hooks** inject a compact session compass at start, block broken syntax/LFS/unapproved `code_root` writes before disk mutation, and archive `active.md` checkpoints before compaction.
2. **Router and rules** keep `AGENTS.md` under 110 lines and attach 20 domain rules by file path and extension (audio, 3Cs/animation, VFX, saves, input, shaders, networking, scenes/l10n, cert/modding).
3. **Skills and genre cartridges** load only the active sub-mode reference (`references/*.md`) and the genre rules matching the system being designed or built.
4. **Roles and gates** separate 5 strictly `read-only` reviewers (`scout`, `creative-director`, `technical-director`, `qa-lead`, `code-reviewer`) from 7 `workspace-write` executors, backed by 36 zero-escalation domain lenses and 35 director gates that rank `FAIL > NOT ASSESSED > PASS`.
5. **Proof** closes the loop: `ags verify` hashes the project tree and runs static plus compiler/test checks, `ags simulate` proves quantitative balance, and `ags mcp` / `ags bridge` expose those tools directly to the harness.

## Engines, genres, and rigor

### 11 supported engines (`--engine`)

Three Tier-1 packs ship full 9-module API references, plugin guides, and 5 engine specialists; six Tier-2 packs ship pinned references, 3 specialists, and dedicated static/compiler checks.

| Tier | `--engine` flag | Pinned target | Specialists | Static & compiler checks (`ags verify`) |
|---|---|---|---:|---|
| Tier-1 Max | `godot` | Godot 4.6 | 5 | Godot 3 legacy syntax, `.gdshader` `shader_type`, C# `partial` / `[Signal] EventHandler`, nearest `project.godot` `ext_resource` and `.uid` checks, `godot --headless --check-only` |
| Tier-1 Max | `unity` | Unity 6.3 LTS | 5 | Missing/orphaned `.meta`, duplicate `.meta` GUIDs, `.asmdef` cycle detection, `Update()` allocs, legacy `Rigidbody.velocity` / `UnityEngine.Input` warnings, `dotnet build` |
| Tier-1 Max | `unreal` | Unreal 5.7 | 5 | `.generated.h` last-include order, raw `UObject*` GC hazards, `UPROPERTY(Replicated)` `GetLifetimeReplicatedProps`, `.Build.cs` / `.Target.cs` braces |
| Tier-2 | `web` | Phaser 3.87 / Pixi 8 / Three r172 | 3 | Unclamped `requestAnimationFrame` delta warnings, JSONC `tsconfig.json`, `tsc --noEmit` |
| Tier-2 | `bevy` | Bevy 0.15+ (Rust ECS) | 3 | Conflicting `Query<&mut T>` + `Query<&T>` without `Without<T>`, deprecated `.spawn_bundle()`, `cargo check` |
| Tier-2 | `love2d`, `defold` | LÖVE 11.5 / Defold 1.9 | 3 | Hot-loop per-frame Lua table allocation warnings, `luac -p` syntax check |
| Tier-2 | `gamemaker` | GameMaker 2024 LTS+ | 3 | Trailing-comma `.yyp` JSON checks, unfreed `ds_*_create` / `surface_create` leak scan |
| Tier-2 | `custom` | C/C++20 + SDL3 / Raylib 5.5 | 3 | Header include guards, legacy SDL2 `SDL_QUIT` / `SDL_WINDOW_SHOWN` in SDL3 projects, `cmake --build` |
| Tier-2 | `roblox`, `uefn` | Roblox Luau / UEFN Verse | 3 | Unvalidated `OnServerEvent` anti-exploit blocker, `--!strict` check, unguarded Verse `<decides>` indexing |
| Agnostic | `none` | Engine-agnostic | 0 | Universal JSON, YAML, and TOML syntax checks |

### 12 composable genre cartridges (`--genre`)

Pass one or several genres (including aliases like `--genre fps,metroidvania,gacha`). Cartridges mount into `.ags/genres/` and inject ADR invariants plus `system_type:`-scoped GDD sections checked by `ags check gdd`:

`fighting` · `rts-4x-sim` · `rhythm` · `shooter` · `open-world-survival` · `roguelike-arpg` · `racing-sports` · `puzzle-imsim` · `narrative-cozy` · `mobile-idle-gacha` · `coop-social-mmo` · `vr-spatial`

### Three rigor presets (`--rigor`)

| Preset | Alias | Docs & QA depth | `code_root` hook guard | `story_gate` closure rule | Default MCP |
|---|---|---|---|---|---|
| `jam` | `minimal` | Terse docs, coarse stories | Off | Fresh `PASS` receipt (`STATIC_ONLY` or `FULL`) | Off (opt in with `--mcp`) |
| `indie` | `standard` | Balanced docs & QA | Advisory warning | Fresh `PASS` receipt (`STATIC_ONLY` or `FULL`) | On (opt out with `--no-mcp`) |
| `studio` | `full` | Thorough docs, full QA | Blocks edits without an `In Progress` story or `hotfix.lock` | Requires `verification_tier: FULL` (or explicit rationale) | On (opt out with `--no-mcp`) |

## Simulation lab, MCP, and engine bridge

### Deterministic simulation lab (`ags simulate`)

Run quantitative balance and reachability checks from JSON/YAML specs or CLI flags. Every run uses an explicit `--seed` and writes `.ags/state/sim-receipt.json` plus a Markdown/ASCII summary:

```bash
python .ags/cli.py simulate economy --seed 42 --input design/balance/economy.yaml
python .ags/cli.py simulate combat-ttk --input design/balance/weapons.json
python .ags/cli.py simulate odds --params '{"mode":"gacha","base_rate":0.006,"soft_pity":74,"hard_pity":90}'
python .ags/cli.py simulate idle-curve --params '{"base_cost":"1e12","cost_growth":1.15,"levels":500}'
python .ags/cli.py simulate graph-solver --input design/levels/world-graph.json
python .ags/cli.py simulate throughput --input design/balance/factory-recipes.json
```

`idle-curve` uses pure-Python `BigDouble(mantissa, exp)` arithmetic so numbers past `10^308` never hit `OverflowError`. `throughput` enforces conservation of mass across shared recipe inputs.

### Zero-dependency MCP server (`ags mcp`) and opt-in engine bridge (`ags bridge`)

`python .ags/cli.py mcp` runs a pure-stdlib JSON-RPC 2.0 stdio server exposing six tools: `ags_preflight`, `ags_verify`, `ags_check`, `ags_simulate`, `ags_doctor`, and `ags_bridge_call`. In `indie` and `studio` rigor (or whenever `--mcp` is passed), `ags init` and `ags sync` register `ags-studio` automatically in Codex, Claude Code, and OpenCode configs.

For live editor inspection, `ags bridge` connects over localhost without injecting plugins during `ags init`:

```bash
python .ags/cli.py bridge status
python .ags/cli.py bridge install           # Opt-in: writes editor bridge script only when asked
python .ags/cli.py bridge probe --action metrics      # Writes .ags/state/perf-receipt.json
python .ags/cli.py bridge probe --action screenshot   # Writes production/qa/evidence/bridge-capture-*.png
```

Default ports are chosen to avoid editor debugger collisions: `godot` `6077` (avoiding Godot 4's debugger port `6007`), `unity` `6078`, `unreal` `30010` (native Remote Control), `bevy` `15702` (native BRP), and `web` `9222` (CDP). Other Tier-2 engines report `BRIDGE_HEADLESS_ONLY`.

## Supported harnesses

| Harness | `--harness` | Generated files | Integration details |
|---|---|---|---|
| Codex | `codex` | `.codex/config.toml`, `.codex/agents/*.toml`, `.codex/hooks.json` | Native subagents (`<=2.5KB`), `multi_agent = true`, session-deduped path-rule reminders, `[mcp_servers.ags-studio]`. |
| Antigravity | `antigravity` | `.agents/hooks.json`, `.agents/rules/ags-*.md` | Multi-edit and MCP `apply_edits` hook matchers plus 20 `trigger: glob` workspace rules. |
| OpenCode | `opencode` | `opencode.json`, `.opencode/agents/*.md`, `.opencode/plugins/ags-hooks.ts` | Per-role tool permissions (`deny` edit/bash on read-only roles), TypeScript hook plugin, `mcp.ags-studio`. |
| Claude Code | `claude` | `CLAUDE.md`, `.claude/agents/*.md`, `.claude/rules/ags-*.md`, `.claude/settings.json`, `.mcp.json` | Exit-`2` policy hooks (`Bash\|Edit\|MultiEdit\|Write`), 20 `paths:` frontmatter rules, `.mcp.json`. |
| Universal | `universal` | `AGENTS.md`, `project.yaml`, `.agents/skills/ags-*/`, `.ags/` | Standard `AGENTS.md` + Agent Skills layout for any compliant coding agent. |

## Skills and studio layout

### 24 canonical skills

| Stage / domain | Skills |
|---|---|
| Setup & discovery | `ags-new-game` (scaffold) · `ags-start` (orient & stage detect) · `ags-settings` (engine/rigor/genre config) · `ags-adopt` (brownfield audit, v1/v2 migration, reverse-doc) |
| Design, art, audio & sim | `ags-ideate` (pillars, spikes, vertical slice) · `ags-gdd` (systems map, 3Cs, PCG, genre GDDs) · `ags-art-ux` (Art Bible, anim/VFX/cinematics specs, AI provenance, HUD/UX, a11y) · `ags-audio` (Sound Bible, FMOD/Wwise/MetaSounds, adaptive music, DSP clock) · `ags-simulate` (6 quantitative math engines) · `ags-design-review` (review, consistency, balance, change cascade) |
| Architecture & planning | `ags-architect` (blueprint, save/netcode/modding ADRs, control manifest) · `ags-arch-review` (traceability, conflicts, tech debt, scope) · `ags-plan` (epics, stories, estimates, sprints, milestones, retros) |
| Build & QA | `ags-dev` (story readiness & Checkpoint #1) · `ags-verify` (code review, receipt audit, Checkpoint #2) · `ags-qa` (test setup, helpers, smoke, regression, PCG/net/bot soak, playtests) · `ags-bugs` (reports & triage) · `ags-diagnose` (perf/PSO profiling & security/anti-cheat audit) |
| Teams, gates, GTM & ship | `ags-team` (9 domain playbooks governed by Story Checkpoints) · `ags-gate` (7-stage phase gates) · `ags-localize` (string extraction, placeholder parity, string freeze) · `ags-gtm` (store page, playtest/Next Fest, presskit, console/mobile cert, ratings, privacy) · `ags-release` (checklists, changelogs, patch notes, day-one, hotfix) · `ags-skill-ops` (lint & eval studio skills) |

### Inside `core/`

| Component | Count | Source | Hard budget / invariant |
|---|---:|---|---|
| Workflow skills | 24 | [`core/skills/`](core/skills/) -> [`skills/`](skills/) | `SKILL.md <= 220` lines + 10 stateful `CONTRACT.md <= 80` lines |
| Genre cartridges | 12 | [`core/genres/`](core/genres/) | YAML frontmatter with `adr_invariants`, `gdd_extensions`, `recommended_lenses` |
| Core studio roles | 12 | [`core/agents/core/`](core/agents/core/) | `<= 2.5KB` each; 5 `read-only` reviewers + 7 `workspace-write` executors |
| Engine specialists | 33 | [`core/agents/engines/`](core/agents/engines/) | `<= 2.5KB` each; 15 Tier-1 (`5x3`) + 18 Tier-2 (`3x6`) |
| Domain lenses | 36 | [`core/agents/lenses/`](core/agents/lenses/) | `<= 3.0KB` each; `role_kind: lens` (no sandbox escalation), 100% bidirectional parent sync |
| Director & lead gates | 35 | [`core/gates/`](core/gates/) | `NOT ASSESSED` ranking + `Special Handling`, zero orphaned gates |
| Path & domain rules | 21 | [`core/rules/`](core/rules/) | `<110`-line `AGENTS.md` + 20 glob rules (`<= 45` lines each) |
| Document templates | 42 + `project.yaml` | [`core/templates/`](core/templates/) | Zero orphaned templates, `schema_version: 2` |
| Engine reference docs | 84 | [`core/engine-reference/`](core/engine-reference/) | 9 engine packs, all `modules/*.md <= 180` lines |

## CLI reference

Inside an initialized game project, run `python .ags/cli.py` instead of `ags`.

| Command | Purpose |
|---|---|
| `ags init [dir] --engine <e> [--genre <g>] [--harness <h>] [--rigor <r>] [--lfs] [--mcp\|--no-mcp]` | Assemble a new AGS v3 game workspace from `core/` |
| `ags sync [dir] [--engine <e>] [--genre <g>] [--mcp\|--no-mcp] [--force]` | Non-destructively sync managed files via `.ags/manifest.json` (supports offline mode) |
| `ags verify [dir] [--engine <e>] [--fast] [--json]` | Run universal, static, test, and compiler checks; write two-tier `receipt.json` |
| `ags simulate <engine> [--input <file>] [--params <json>] [--seed N] [--json]` | Run one of 6 deterministic simulation engines and write `sim-receipt.json` |
| `ags bridge <status\|probe\|install> [--action metrics\|scene_tree\|screenshot]` | Inspect or install an opt-in localhost Editor/PlayMode bridge |
| `ags mcp [--root <dir>]` | Start the JSON-RPC 2.0 stdio MCP server exposing 6 studio tools |
| `ags doctor [dir] [--json]` | Check harness configs, hook execution, 11 engine CLIs, MCP/bridge status, and skills |
| `ags preflight <skill> [target]` | Emit resolved `schema_version: 2` settings, genres, cert targets, and receipt status |
| `ags hook --harness <h> <event>` | Execute lifecycle hooks for `codex`, `antigravity`, `opencode`, or `claude` |
| `ags build [--check]` | Maintainer command: compile `core/skills/` -> `skills/` and sync `3.0.0` manifests |

<details>
<summary><strong>All 14 deterministic studio checks (<code>ags check &lt;subcommand&gt;</code>)</strong></summary>

| Subcommand | What it checks |
|---|---|
| `ags check adr-graph [adr-dir]` | Builds the ADR dependency graph and detects cycles |
| `ags check gdd [target]` | Checks tier headings, `system_type:` genre headings, `## Summary`, and `TODO` / `[To be designed]` placeholders |
| `ags check artifacts [--phase <id>]` | Evaluates `.ags/workflow-catalog.yaml` artifact requirements across all 7 stages |
| `ags check coherence` | Compares `project.yaml` against `docs/engine-reference/` and actual engine project files |
| `ags check receipts <hash\|check\|sections-hash\|sections-check> ...` | Computes file and section hashes for review logs |
| `ags check review-scope` | Computes incremental cross-GDD review scope from git history and dependencies |
| `ags check rotate-state [--dry-run]` | Archives narrative notes in `production/session-state/active.md` while keeping the checkpoint header |
| `ags check lfs` | Flags `>5MB` files or heavy binary formats missing `filter=lfs` in `.gitattributes` |
| `ags check save-compat` | Verifies monotonic `migrate_vN_to_vN+1` migrators and `tests/fixtures/saves/*.json` |
| `ags check l10n` | Scans hardcoded UI strings, missing locale keys, `{placeholder}` mismatches, and string-freeze hashes |
| `ags check assets` | Checks `[category]_[context]_[name]_[variant].[ext]` naming and `asset-manifest.md` AI provenance |
| `ags check compliance` | Checks GDDs, genres, and manifests for gacha odds disclosure, simulated gambling, privacy, and Steam AI triggers |
| `ags check migrate-v1 [--dry-run \| --finalize]` | Converts legacy CCGS v1.0 config files into `project.yaml` |
| `ags check migrate-v2 [--dry-run]` | Upgrades AGS v2 `schema_version: 1` `project.yaml` to v3 `schema_version: 2` |

</details>

## Documentation and tests

| Document | Contents |
|---|---|
| [AGS v3 design spec](docs/superpowers/specs/2026-12-05-ags-v3-max-out-design.md) | Locked v3.0 architecture decisions, invariants, and budgets |
| [Architecture guide](docs/architecture/ags-v2-architecture.md) | Closed-loop hook pipeline and harness adapter matrix |
| [Parity and expansion ledger](docs/PARITY-LEDGER.md) | 1-to-1 mapping from 75 legacy `ccgs-*` skills and 49 agents plus v3 expansions |
| [Migration guide](docs/MIGRATION.md) | Upgrading CCGS v1.x and AGS v2.0 repos (`migrate-v1` and `migrate-v2`) |
| [Eval suite guide](tests/eval/README.md) | Eval catalog (`24` skills, `81` roles) and quality rubric |
| [Changelog](CHANGELOG.md) | Release history for v3.0.0 and v2.0.0 |

Run the test suite, build sync check, and diagnostics locally:

```bash
python -m unittest discover -s tests -v
python -m ags.build --check
python ags_cli.py doctor --json
```

## Credits and license

Agents Game Studio v3.0 builds on [Codex-Game-Studio](https://github.com/BoyinGlasses/Codex-Game-Studio) and adapts [Claude Code Game Studios](https://github.com/Donchitos/Claude-Code-Game-Studios) by Donchitos.

Licensed under MIT. See [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md).
