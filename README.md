<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/hero-light.svg">
  <img alt="Agents Game Studio v4.6.1, an end-to-end creative multi-harness AI game studio across 11 engines and 12 genres" src="docs/assets/hero-dark.svg" width="100%">
</picture>

<br/>

[![CI](https://github.com/BoyinGlasses/Agents-Game-Studio/actions/workflows/ci.yml/badge.svg)](https://github.com/BoyinGlasses/Agents-Game-Studio/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-0284C7?style=flat-square)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B_zero_deps-059669?style=flat-square)](pyproject.toml)
[![26 Skills](https://img.shields.io/badge/skills-26_canonical-0D9488?style=flat-square)](core/skills/)
[![84 Roles](https://img.shields.io/badge/roles-13_core_%2B_33_engine_%2B_38_lenses-6366F1?style=flat-square)](core/agents/)
[![12 Genres](https://img.shields.io/badge/genres-12_cartridges-EC4899?style=flat-square)](core/genres/)
[![38 Gates](https://img.shields.io/badge/gates-38_director_gates-D97706?style=flat-square)](core/gates/)
[![11 Engines](https://img.shields.io/badge/engines-11_targets-334155?style=flat-square)](core/engine-reference/)

<p>
  <strong>Agents Game Studio v4.6.1</strong> turns a game repository into an end-to-end creative, verifiable studio workspace for AI coding agents.<br/>
  One canonical studio core and a zero-dependency Python 3.10+ runtime for <strong>Codex</strong>, <strong>Antigravity</strong>, <strong>OpenCode</strong>, <strong>Claude Code</strong>, and <strong><code>AGENTS.md</code></strong> agents.
</p>

<p>
  <a href="#quick-start">Quick start</a> &nbsp;&middot;&nbsp;
  <a href="#why-ags-v4">Why AGS v4</a> &nbsp;&middot;&nbsp;
  <a href="#how-the-loop-works">Architecture</a> &nbsp;&middot;&nbsp;
  <a href="#engines-genres-and-rigor">Engines &amp; genres</a> &nbsp;&middot;&nbsp;
  <a href="#media-qa-simulation-lab-mcp-and-engine-bridge">Media, Sim &amp; MCP</a> &nbsp;&middot;&nbsp;
  <a href="#supported-harnesses">Harnesses</a> &nbsp;&middot;&nbsp;
  <a href="#skills-and-studio-layout">26 skills</a> &nbsp;&middot;&nbsp;
  <a href="#cli-reference">CLI</a> &nbsp;&middot;&nbsp;
  <a href="#documentation-and-tests">Docs</a>
</p>

</div>

## Quick start

You need **Python 3.10+** with the standard library `bz2` module to build and run `.ags/cli.py`. No PyPI packages are required. Git and your target game engine are optional.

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

Open `../my-game` in your coding harness and invoke **`ags-start`** (or `$ags-start` in Codex). AGS reads `project.yaml` (`schema_version: 3`, backward-compatible with `v1`/`v2`), detects your production stage, mounts the active engine and genre cartridges, and walks through the studio pipeline:

```text
ags-ideate -> ags-gdd / ags-art-ux / ags-audio / ags-vfx / ags-world / ags-simulate -> ags-architect -> ags-plan -> ags-dev -> ags-verify -> ags-qa -> ags-gtm -> ags-release
```

> [!TIP]
> Every initialized game repo gets a self-contained `.ags/cli.py` (`bz2+Base85`, `< 240 KB`) and `.ags/manifest.json`. Hooks, bilingual routing & role briefs, preflight, media QA & workshop, simulations, 10 MCP stdio tools, offline `ags sync`, and static validators all run locally with zero external dependencies.

## Why AGS v4

Engineering governance alone still lets AI agents ship greybox `ColorRect`/cube placeholders, drifting sprite sheets, 100x-scaled 3D meshes, SaaS-slop menus, `NaN` shaders, and infinite-freeze hitstops. AGS v4 adds deterministic creative QA, independent visual critique, and anti-forgery dual receipts:

| Failure mode | How AGS v4 handles it |
|---|---|
| Lazy greybox primitives, default clear-color voids, SaaS-slop fonts, and `time_scale = 0` hitstop deadlocks | Context-aware `ags check creativity` and `PreToolUse` hooks flag visible gameplay placeholders (exempting post-process `ColorRect` shaders and colliders), property-scoped banned default fonts, and `time_scale = 0` + scaled-timer deadlocks in production while exempting `prototypes/`, `tests/`, and `jam` rigor. |
| 2D sprite drift, mixels, 3D cm/m scale bugs, non-Linear PBR maps, and clipping audio | `design/art/style-bible.yaml` (`style_bible_version: 1`) + immutable Master Anchors lock look-dev; pure-stdlib `ags media check` validates PNG 3-band color/scale/pivot/CIE Lab drift, Rule-of-Thirds grayscale squint, `.glb`/`.gltf` world AABB/UVs/4K texture caps, PCM+`IEEE_FLOAT` WAV/OGG, fonts, and `NaN`-safe shaders, emitting `.ags/state/media-receipt.json`. |
| Authors self-grading their own art/UI or forging receipts on disk | Strictly `read-only` core persona `visual-critic` hosts `VC-VISUAL-QA`, `LF-LOOKDEV-JUICE`, `AD-VISUAL`, `UX-FLOW`, and `AD-PHASE-GATE`. `hook_pre_edit` and `hook_pre_command` block tampering with `.ags/state/*receipt.json`, and `story_gate` enforces a 4-branch taxonomy (`Visual/Feel | UI`, `Asset`, `Audio`, `Logic/Integration/Config`) with `media_hash[:8]` proof. |
| Design decisions drift after compaction and balance numbers are invented by hand | Bounded `<=12`-line session recovery in `production/session-state/active.md` plus pure-stdlib `ags simulate` writing seed-reproducible metrics to `.ags/state/sim-receipt.json`. |
| Syncing framework upgrades wipes custom studio gates, roles, or skills | `.ags/manifest.json` records SHA-256 hashes of framework-owned files. `ags sync` never runs `rmtree`: it updates untouched framework files, preserves user-authored files, and warns on local edits (`[PRESERVED LOCAL EDIT]`). |

## How the loop works

```mermaid
flowchart LR
    H["1. Lifecycle hooks<br/>ags/hooks.py<br/>patch + creativity + tamper guard"]
    R["2. Thin router<br/>AGENTS.md (&lt;110L)<br/>+ 22 glob rules"]
    S["3. 26 skills + 12 genres<br/>ags-*/SKILL.md<br/>+ 13 CONTRACT.md"]
    A["4. Studio roles<br/>.ags/roles/<br/>13 core + engine + 38 lenses"]
    V["5. Dual receipts, Media &amp; MCP<br/>receipt.json + media-receipt.json<br/>+ sim-receipt + 10 MCP tools"]

    H --> R --> S --> A --> V
    V -->|"dual-receipt story_gate + checkpoint_sync"| H
```

1. **Hooks** inject a compact session compass at start, block broken syntax/creativity/LFS/unapproved `code_root` writes and `.ags/state/**` receipt tampering before disk mutation, and archive `active.md` checkpoints before compaction.
2. **Router and rules** keep `AGENTS.md` under 110 lines and attach 22 domain rules by file path and extension (including `lighting-postprocess.md`, `ui-typography-motion.md`, and `NaN`-safe `shader-code.md`).
3. **Skills and genre cartridges** load only the active sub-mode reference (`references/*.md`) across 26 canonical skills (adding `ags-vfx` and `ags-world`, plus deep upgrades to `ags-art-ux` and `ags-audio`).
4. **Roles and gates** separate 6 strictly `read-only` reviewers (`scout`, `creative-director`, `technical-director`, `qa-lead`, `code-reviewer`, `visual-critic`) from 7 `workspace-write` executors, backed by 38 zero-escalation domain lenses and 38 director gates that rank `FAIL > NOT ASSESSED > PASS`.
5. **Proof** closes the loop: `ags verify` + `ags media check all` emit dual tamper-guarded receipts (`receipt.json` + `media-receipt.json`), `ags media` synthesizes/processes assets, `ags simulate` proves quantitative balance, and `ags mcp` / `ags bridge` expose 10 tools directly to the harness.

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

## Media QA, simulation lab, MCP, and engine bridge

### Pure-stdlib media QA & hybrid workshop (`ags media`)

Deterministically inspect 2D/3D/audio/font/shader craft with zero PyPI dependencies, and auto-detect optional local tools (`Pillow`/`ImageMagick`, `FFmpeg`, `Blender`) for heavy post-processing (honestly reporting `TOOL_MISSING` when absent):

```bash
python .ags/cli.py media tools
python .ags/cli.py media check all
python .ags/cli.py media synth-sfx ui_hover --out assets/audio/sfx_ui_hover_01.wav --variations 4
python .ags/cli.py media process contact-sheet --input assets/art/spr_hero_walk_01.png --out production/qa/evidence/hero_contact.png
```

### Deterministic simulation lab (`ags simulate`)

Run quantitative balance and reachability checks from JSON/YAML specs or CLI flags. Every run uses an explicit `--seed` and writes `.ags/state/sim-receipt.json` plus a Markdown/ASCII summary:

```bash
python .ags/cli.py simulate economy --seed 42 --input design/balance/economy.yaml
python .ags/cli.py simulate combat-ttk --input design/balance/weapons.json
python .ags/cli.py simulate odds --params '{"mode":"gacha","base_rate":0.006,"soft_pity_start":74,"hard_pity":90}'
python .ags/cli.py simulate idle-curve --params '{"base_cost":"1e12","cost_growth":1.15,"levels":500}'
python .ags/cli.py simulate graph-solver --input design/levels/world-graph.json
python .ags/cli.py simulate throughput --input design/balance/factory-recipes.json
```

`idle-curve` uses pure-Python `BigDouble(mantissa, exp)` arithmetic so numbers past `10^308` never hit `OverflowError`. `throughput` enforces conservation of mass across shared recipe inputs.

### Zero-dependency MCP server (`ags mcp`) and opt-in engine bridge (`ags bridge`)

`python .ags/cli.py mcp` runs a pure-stdlib JSON-RPC 2.0 stdio server exposing 10 tools: `ags_preflight`, `ags_route`, `ags_brief`, `ags_verify`, `ags_check`, `ags_simulate`, `ags_doctor`, `ags_bridge_call`, `ags_media_check`, and `ags_media_process`. In `indie` and `studio` rigor (or whenever `--mcp` is passed), `ags init` and `ags sync` register `ags-studio` automatically in Codex, Claude Code, and OpenCode configs.

For live editor inspection, `ags bridge` connects over localhost without injecting plugins during `ags init`:

```bash
python .ags/cli.py bridge status
python .ags/cli.py bridge install           # Opt-in: writes editor bridge script only when asked
python .ags/cli.py bridge probe --action metrics      # Godot or Unity
python .ags/cli.py bridge probe --action screenshot   # Godot
```

Runtime evidence requires `source: runtime`, a matching `engine`, and meaningful `run_id`, `scene`, `build`, and `device` values. Editor and synthetic samples do not qualify. The bridge rejects placeholders and nonfinite numbers.

- **Metrics** write `.ags/state/perf-receipt.json` only for eligible runs with positive `duration_ms` and positive `fps` or `frame_time_ms`. The bundled editor plugins return diagnostics only, even in Unity Play Mode.
- **Screenshots** save `bridge-capture-*.png` and matching `.json` metadata under `production/qa/evidence/` for eligible runs. Editor and other diagnostic captures go under `.ags/state/`.

Default ports are chosen to avoid editor debugger collisions: `godot` `6077` (avoiding Godot 4's debugger port `6007`), `unity` `6078`, `unreal` `30010` (native Remote Control), `bevy` `15702` (native BRP), and `web` `9222` (CDP). Other Tier-2 engines report `BRIDGE_HEADLESS_ONLY`.

## Supported harnesses

| Harness | `--harness` | Generated files | Integration details |
|---|---|---|---|
| Codex | `codex` | `.codex/config.toml`, `.codex/agents/*.toml`, `.codex/hooks.json` | Native subagents (`<=2.5KB`), `multi_agent = true`, session-deduped path-rule reminders, `[mcp_servers.ags-studio]`. |
| Antigravity | `antigravity` | `.agents/agents/*.md`, `.agents/hooks.json`, `.agents/rules/ags-*.md` | Native core/engine subagents, multi-edit/MCP hook matchers, advisory `[AGS Persona]` lens hints, and 22 `trigger: glob` workspace rules. |
| OpenCode | `opencode` | `opencode.json`, `.opencode/agents/*.md`, `.opencode/plugins/ags-hooks.ts` | Per-role tool permissions (`deny` edit/bash on 6 read-only roles incl. `visual-critic`), TypeScript hook plugin, `mcp.ags-studio`. |
| Claude Code | `claude` | `CLAUDE.md`, `.claude/agents/*.md`, `.claude/rules/ags-*.md`, `.claude/settings.json`, `.mcp.json` | Exit-`2` policy hooks (`Bash\|Edit\|MultiEdit\|Write\|mcp__.*`), 22 `paths:` frontmatter rules, `.mcp.json`. |
| Universal | `universal` | `AGENTS.md`, `project.yaml`, `.agents/skills/ags-*/`, `.ags/` | Standard `AGENTS.md` + Agent Skills layout for any compliant coding agent. |

## Skills and studio layout

### 26 canonical skills

| Stage / domain | Skills |
|---|---|
| Setup & discovery | `ags-new-game` (scaffold) · `ags-start` (orient & stage detect) · `ags-settings` (engine/rigor/genre/creative config) · `ags-adopt` (brownfield audit, v1/v2/v3 migration, reverse-doc) |
| Design, creative, audio & sim | `ags-ideate` (pillars, spikes, vertical slice) · `ags-gdd` (systems map, 3Cs, PCG, genre GDDs) · `ags-art-ux` (Art Bible, `style-bible.yaml` lock & Master Anchors, 2D/3D pipelines, anti-slop UI/typography, a11y) · `ags-audio` (Sound Bible, procedural `synth-sfx`, split mastering, polyphony, adaptive music, DSP) · `ags-vfx` (2D/3D lighting & color script, `NaN`-safe shader recipes, VFX budgets, 3Cs & 6-channel Juice Matrix) · `ags-world` (anti-whip cameras, Cutscene Sandbox Contract, `hero=1u` metrics, Kishotenketsu/FTUE, narrative voice) · `ags-simulate` (6 quantitative math engines) · `ags-design-review` (review, consistency, balance, change cascade) |
| Architecture & planning | `ags-architect` (blueprint, save/netcode/modding ADRs, control manifest) · `ags-arch-review` (traceability, conflicts, tech debt, scope) · `ags-plan` (epics, stories incl. `Asset`/`Audio`, estimates, sprints, milestones, retros) |
| Build & QA | `ags-dev` (story readiness & Checkpoint #1) · `ags-verify` (code review, dual receipts + `visual-critic`, Checkpoint #2) · `ags-qa` (test setup, helpers, smoke, regression, PCG/net/bot soak, playtests) · `ags-bugs` (reports & triage) · `ags-diagnose` (perf/PSO profiling & security/anti-cheat audit) |
| Teams, gates, GTM & ship | `ags-team` (9 domain playbooks governed by Story Checkpoints) · `ags-gate` (7-stage phase gates with `visual-critic`) · `ags-localize` (string extraction, placeholder parity, string freeze) · `ags-gtm` (store page, playtest/Next Fest, presskit, console/mobile cert, ratings, privacy) · `ags-release` (checklists, changelogs, patch notes, day-one, hotfix) · `ags-skill-ops` (lint & eval studio skills) |

### Inside `core/`

| Component | Count | Source | Hard budget / invariant |
|---|---:|---|---|
| Workflow skills | 26 | [`core/skills/`](core/skills/) -> [`skills/`](skills/) | `SKILL.md <= 220` lines + 13 stateful `CONTRACT.md <= 80` lines |
| Genre cartridges | 12 | [`core/genres/`](core/genres/) | YAML frontmatter with `adr_invariants`, `gdd_extensions`, `recommended_lenses` |
| Core studio roles | 13 | [`core/agents/core/`](core/agents/core/) | `<= 2.5KB` each; 6 `read-only` reviewers (incl. `visual-critic`) + 7 `workspace-write` executors |
| Engine specialists | 33 | [`core/agents/engines/`](core/agents/engines/) | `<= 2.5KB` each; 15 Tier-1 (`5x3`) + 18 Tier-2 (`3x6`) |
| Domain lenses | 38 | [`core/agents/lenses/`](core/agents/lenses/) | `<= 3.0KB` each; `role_kind: lens` (no sandbox escalation), 100% bidirectional parent sync |
| Director & lead gates | 38 | [`core/gates/`](core/gates/) | `NOT ASSESSED` ranking + `Special Handling`, zero orphaned gates |
| Path & domain rules | 23 | [`core/rules/`](core/rules/) | `<110`-line `AGENTS.md` + 22 glob rules (`<= 45` lines each) |
| Document templates | 47 + `project.yaml` | [`core/templates/`](core/templates/) | Zero orphaned templates, `schema_version: 3` (`style_bible_version: 1`) |
| Engine reference docs | 84 | [`core/engine-reference/`](core/engine-reference/) | 9 engine packs, all `modules/*.md <= 180` lines |

## CLI reference

Inside an initialized game project, run `python .ags/cli.py` instead of `ags`.

| Command | Purpose |
|---|---|
| `ags init [dir] --engine <e> [--genre <g>] [--harness <h>] [--rigor <r>] [--lfs] [--mcp\|--no-mcp]` | Assemble a new AGS v4 game workspace from `core/` (`bz2+Base85` `.ags/cli.py < 240 KB`) |
| `ags sync [dir] [--engine <e>] [--genre <g>] [--mcp\|--no-mcp] [--force]` | Non-destructively sync managed files via `.ags/manifest.json` (supports offline mode) |
| `ags verify [dir] [--engine <e>] [--fast] [--json]` | Run universal, static, test, and compiler checks; write two-tier `receipt.json` |
| `ags media <tools\|check\|synth-sfx\|process> ...` | Run zero-dep media QA (`media-receipt.json`), procedural SFX synthesis, SVG icons, contact sheets, and optional Pillow/FFmpeg/Blender cleanup |
| `ags simulate <engine> [--input <file>] [--params <json>] [--seed N] [--json]` | Run one of 6 deterministic simulation engines and write `sim-receipt.json` |
| `ags bridge <status\|probe\|install> [--action metrics\|scene_tree\|screenshot]` | Inspect or install an opt-in localhost Editor/PlayMode bridge |
| `ags mcp [--root <dir>]` | Start the JSON-RPC 2.0 stdio MCP server exposing 10 studio tools |
| `ags doctor [dir] [--json]` | Check harness configs, hook execution, 11 engine CLIs, creative workshop tools, MCP/bridge, and skills |
| `ags route "<request>" [--path P ...] [--brief] [--json]` | Deterministically route a bilingual (EN/VI) request to canonical skill, mode, domain, roles, lenses, and optional compiled briefs |
| `ags brief <skill> [--role R] [--lens L ...] [--target T] [--mode M] [--json]` | Compile a compact 15–24 line Role + Creative DNA brief with project pins and bounded independent critique protocol |
| `ags preflight <skill> [target] [--brief]` | Emit resolved `schema_version: 3` settings, deterministic persona `roles` (`primary`/`review`/`active_review`/`engine`/`lenses`/`consult`/`roster`), optional compiled briefs, creative summary, genres, cert targets, and receipt status |
| `ags hook --harness <h> <event>` | Execute lifecycle hooks for `codex`, `antigravity`, `opencode`, or `claude` |
| `ags build [--check]` | Maintainer command: compile `core/skills/` -> `skills/` and sync `4.6.1` manifests |

<details>
<summary><strong>All 16 deterministic studio checks (<code>ags check &lt;subcommand&gt;</code>)</strong></summary>

| Subcommand | What it checks |
|---|---|
| `ags check adr-graph [adr-dir]` | Builds the ADR dependency graph and detects cycles |
| `ags check gdd [target]` | Checks tier headings, `system_type:` genre headings, `## Summary`, and `TODO` / `[To be designed]` placeholders |
| `ags check artifacts [--phase <id>]` | Evaluates `.ags/workflow-catalog.yaml` artifact requirements across all 7 stages |
| `ags check coherence` | Compares `project.yaml` against `docs/engine-reference/` and actual engine project files |
| `ags check receipts <hash\|check\|sections-hash\|sections-check> ...` | Computes file and section hashes for review logs |
| `ags check review-scope` | Computes incremental cross-GDD review scope from git history and dependencies |
| `ags check rotate-state [--dry-run]` | Archives narrative notes in `production/session-state/active.md` while keeping the checkpoint header |
| `ags check lfs` | Flags `>5MB` files or heavy binary formats (incl. `.hdr`/`.exr`/`.ktx2`) missing `filter=lfs` in `.gitattributes` |
| `ags check save-compat` | Verifies monotonic `migrate_vN_to_vN+1` migrators and `tests/fixtures/saves/*.json` |
| `ags check l10n` | Scans hardcoded UI strings, missing locale keys, `{placeholder}` mismatches, and string-freeze hashes |
| `ags check assets` | Checks `[category]_[context]_[name]_[variant].[ext]` (and Unreal `Content/` prefixes) plus `asset-manifest.md` AI provenance |
| `ags check creativity [root]` | Context-aware scan for gameplay placeholders, scoped banned default fonts, `time_scale=0` hitstop deadlocks, and menu gamepad focus |
| `ags check compliance` | Checks GDDs, genres, and manifests for gacha odds disclosure, simulated gambling, privacy, and Steam AI triggers |
| `ags check migrate-v1 [--dry-run \| --finalize]` | Converts legacy CCGS v1.0 config files into `project.yaml` |
| `ags check migrate-v2 [--dry-run]` | Upgrades AGS v2 `schema_version: 1` `project.yaml` to v3 `schema_version: 2` |
| `ags check migrate-v3 [--dry-run]` | Upgrades `schema_version: 1` or `2` `project.yaml` to AGS v4 `schema_version: 3` (`creative.*`) |

</details>

## Documentation and tests

| Document | Contents |
|---|---|
| [Architecture guide](docs/architecture/ags-v2-architecture.md) | Closed-loop hook pipeline and harness adapter matrix |
| [v5.0.0 readiness blueprint](docs/architecture/ags-v5-readiness.md) | Pre-v5 LTS posture, package-first shim plan, monolith split, and v5 exit gates |
| [Parity and expansion ledger](docs/PARITY-LEDGER.md) | 1-to-1 mapping from 75 legacy `ccgs-*` skills and 49 agents plus v3/v4 expansions |
| [Migration guide](docs/MIGRATION.md) | Upgrading CCGS v1.x, AGS v2.0, and AGS v3.0 repos (`migrate-v1`, `migrate-v2`, `migrate-v3`) |
| [Eval suite guide](tests/eval/README.md) | Eval catalog (`26` skills, `84` roles) and quality rubric |
| [Changelog](CHANGELOG.md) | Release history for v4.6.1, v4.6.0, v4.5.0, v4.4.2, v4.4.1, v4.4.0, v4.3.1, v4.3.0, v4.2.1, v4.2.0, v4.1.1, v4.1.0, v4.0.1, v4.0.0, v3.0.0, and v2.0.0 |

Run the test suite, build sync check, and diagnostics locally:

```bash
python -m unittest discover -s tests -v
python -m ags.build --check
python ags_cli.py doctor --json
```

## Credits and license

Agents Game Studio v4.6.1 builds on [Codex-Game-Studio](https://github.com/BoyinGlasses/Codex-Game-Studio) and adapts [Claude Code Game Studios](https://github.com/Donchitos/Claude-Code-Game-Studios) by Donchitos.

Licensed under MIT. See [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md).
