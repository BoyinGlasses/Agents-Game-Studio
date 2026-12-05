# Agents Game Studio v3.0 ("Max-Out") — Master Architecture & Design Specification

- **Date**: 2026-12-05
- **Target Version**: `3.0.0` (`schema_version: 2` in `project.yaml`, 100% backward-compatible with `v1.0` and `v2.0` `schema_version: 1`)
- **Runtime Constraint**: Python `>= 3.10` pure standard library (`dependencies = []` in `pyproject.toml`; standalone offline `.ags/cli.py` bundler preserved)
- **Status**: Approved via `/grill-me` + Builder-Reviewed (`12/12` decisions locked; ready for `/plan` / `/boost`)

---

## 1. Intent, Goals, Non-Goals & Anti-Goals

### Intent & Why
Agents Game Studio (AGS) v2.0 established a strong multi-harness closed-loop foundation (`O(1) Session Compass`, `Story Checkpoint Harness`, read-only reviewer sandboxes, and `FAIL > NOT ASSESSED > PASS` epistemic ranking), but remains structurally biased toward **single-player Action-RPGs across 3 engines (Godot/Unity/Unreal)**, has **zero live runtime/MCP perception**, **zero deterministic math/simulation runners**, and contains **9 classes of P0/P1 guardrail bypasses and schema drifts** that currently slip past `tests/test_cohesion.py`.

**AGS v3.0 ("Max-Out")** upgrades the framework into a **universal, genre-complete, 18-discipline, 9-engine AI Game Studio OS** where every creative, mathematical, architectural, visual, sonic, netcode, compliance, and commercial claim is backed by composable cartridges, live MCP perception, and deterministic receipts.

### Goals
1. **Zero Guardrail Escapes**: Close every `story_gate`, `pre_edit`, `apply_patch`, `git add . && commit`, and `ags-team` rogue-code bypass across all 4 harnesses + Universal mode.
2. **All-Genre Universality (12 Composable Genre Cartridges)**: Support any standalone or hybrid game genre (`genres: [...]`) via global ADR invariants + `system_type`-scoped GDD extensions without polluting unrelated GDDs.
3. **All-Discipline Coverage (18 Studio Domains)**: Cover 3Cs/Game-Feel, Quantitative Economy/Balance Math, Level/World Topology, PCG, Narrative/Cinematics, Art/Tech-Art/VFX/PSO, Animation/Rigging/Motion-Matching, Audio/FMOD/Wwise/DSP, UI/UX/A11y, Multi-Engine Static/Test Verification, Live Engine/DCC MCP, 4-Topology Netcode/Anti-Cheat, Save Migration, Modding/UGC, Bot/Soak QA, Git LFS/DevOps, Multi-Platform Cert/Legal/AI-Provenance, and Steam/Store GTM Funnel.
4. **Full Universal Engine Suite (3 Tier-1 Max + 6 Tier-2 Packs)**: First-class `--engine` support for `godot`, `unity`, `unreal`, `web`, `bevy`, `love2d-defold` (`love2d` / `defold`), `gamemaker`, `custom` (C++/SDL3/Raylib/CMake), and `ugc` (`roblox` Luau / `uefn` Verse) + `none`.
5. **Deterministic Math & Live Runtime Perception (Zero PyPI Deps)**: Ship pure-stdlib `ags simulate` (`ags/sim.py`) with seed-reproducible `sim-receipt.json` AND pure-stdlib JSON-RPC 2.0 `ags mcp` (`ags/mcp.py`) + opt-in `ags bridge` for live Editor/PlayMode inspection.

### Non-Goals
- Bundling third-party Python packages (`numpy`, `pyyaml`, `mcp` SDK, etc.) — `pyproject.toml` MUST keep `dependencies = []`.
- Auto-injecting C#/GDScript/C++ editor plugins into a game's source tree during `ags init` — runtime editor bridges install strictly on explicit `ags bridge install`.
- Turning all 36 domain lenses into standalone native subagents in `.codex/config.toml` / `.claude/agents/` — native subagents remain bounded to `12 Core + Active Engine Pack` (`12–17` agents max).

### Anti-Goals (Failure Conditions Even If Tests Pass)
- Bloating `AGENTS.md` past `110` lines or any `SKILL.md` past `220` lines.
- Destroying user-created roles, gates, skills, templates, or rules during `ags sync` (`shutil.rmtree` wipe anti-pattern).
- Emitting `verdict: "PASS"` (`FULL`) when compiler/test verification was skipped — uncompiled static-only passes MUST record `verification_tier: "STATIC_ONLY"`.
- Forcing Fighting Frame-Data or Rhythm Beatmap sections onto unrelated GDDs (e.g., Settings/Inventory) in hybrid-genre games.

---

## 2. Approaches Considered & Chosen Architecture

| Approach | Summary | Trade-offs | Decision |
|---|---|---|---|
| **A. Selective Cartridge Mount + Manifest-Tracked Sync (CHOSEN)** | `core/` holds all 24 skills, 12 genre packs, 9 engine packs, 36 lenses, 35 gates, 20 rules, plus `ags/{sim,mcp,bridge}.py`. `ags init` / `ags sync` reads `project.yaml` (`engine`, `genres[]`, `network.topology`, `platform.cert_targets[]`) and mounts **only** matching engine & genre cartridges into `.ags/`, tracking framework-owned file hashes in `.ags/manifest.json` so custom user files are never deleted. | Slightly richer `init`/`sync` assembly logic (~120 LOC in `common.py`), but keeps game repos lean, preserves 100% of custom files, and allows mid-project genre/engine evolution via `project.yaml` + `ags sync`. | **SELECTED** |
| **B. Full Monolithic Copy + Preflight Filter** | Copy every engine, genre, and discipline file into `.ags/` on every `ags init` and filter via `preflight` JSON. | Pollutes every game repo with ~250 irrelevant files and tempts agents into reading wrong-engine/wrong-genre docs via glob/grep. | Rejected |
| **C. External Network Package Registry (`ags pack add`)** | Strip `core/` down to minimal kernel and fetch genres/engines over git/HTTP. | Breaks AGS's core offline zero-dependency guarantee and complicates version cohesion testing. | Rejected |

---

## 3. Locked Architectural Decisions (All 11 Branches)

### 3.1 `project.yaml` v3 (`schema_version: 2`) & Backward Compatibility
`ags/config.py` seamlessly resolves both `schema_version: 1` (v2.0) and `schema_version: 2` (v3.0), plus `ags check migrate-v1` / `migrate-v2`. New first-class keys in `project.yaml`:
- `genres: list[str]` — subset of the **12 canonical genre slugs** (`GENRE_CHOICES`, with automatic alias normalization):
  `fighting | rts-4x-sim | rhythm | shooter | open-world-survival | roguelike-arpg | racing-sports | puzzle-imsim | narrative-cozy | mobile-idle-gacha | coop-social-mmo | vr-spatial`
  *(Aliases such as `action-arpg`, `soulslike`, `metroidvania`, `deckbuilder`, `bullet-heaven` normalize to `roguelike-arpg`; `factory`, `colony-sim`, `4x`, `rts` -> `rts-4x-sim`; `vn`, `crpg`, `cozy`, `farming` -> `narrative-cozy`; `idle`, `gacha`, `mobile` -> `mobile-idle-gacha`).*
- `engine.name` — expanded enum (case-insensitive normalized):
  `godot | unity | unreal | web | bevy | love2d | defold | gamemaker | custom | roblox | uefn | none` (with `love2d-defold` and `ugc` pack groupings under `core/engine-reference/` and `core/agents/engines/`).
- `network.topology` — `offline | dedicated-server | listen-host-migration | lockstep | rollback | mmo-sharded`.
- `platform.cert_targets: list[str]` — multi-target array replacing scalar-only limitation (`steam`, `steam_deck`, `itch`, `ps5_trc`, `xbox_xr`, `switch_lotcheck`, `ios_appstore`, `google_play`, `meta_quest_vrc`, `web_instant`), while preserving legacy scalar `platform.cert_tier` compatibility.
- **Parser Fixes in `ags/config.py`**:
  1. Preserve string type ONLY on version-like keys or quoted strings — numeric floats ending in `0` (`frame_budget_ms: 16.50`, `2.0`) MUST parse as `float`, not `str` (fix `config.py:L283-284`).
  2. Reject malformed indented lines missing `:` inside mappings with an explicit `YamlDiagnostics` syntax error instead of concatenating onto the previous string scalar (fix `config.py:L528-L529`).
  3. Update `find_project_root()` (`config.py:L672-687`) to walk ancestor directories up to `(anc / "project.yaml").is_file() and (anc / ".ags").is_dir()` so running CLI commands from `src/` or `Source/Game/` always finds the true project root.

### 3.2 Non-Destructive Manifest-Tracked `ags init` & `ags sync`
- Write `.ags/manifest.json` recording `{ "framework_version": "3.0.0", "engine": "...", "genres": [...], "managed_files": { "<rel_path>": "<sha256>" } }`.
- **Two-Mode `sync` Cartridge Resolution (Keeping `.ags/cli.py` Lean ~150 KB)**:
  - `.ags/cli.py` continues embedding only `ags/**/*.py` (never bloating every game repo with a 1 MB `core/` archive).
  - When `ags sync` (or `python .ags/cli.py sync`) runs, `find_core_dir()` locates `core/` from `--core`, the framework repo, or installed plugin paths (`~/.gemini/config/plugins/agents-game-studio/core`, `~/.codex/plugins/...`, `~/.agents/plugins/...`) to mount newly added `genres` or switched `engine` packs.
  - If `core/` is unreachable offline and **no new unmounted cartridges** are requested, `.ags/cli.py sync` regenerates `.ags/cli.py` and harness adapter configs directly from the already-mounted `.ags/` files; if unmounted cartridges are requested offline without `core/`, it exits cleanly with an actionable message naming `--core <path>`.
- During `ags sync`:
  - Never call `shutil.rmtree()` on `.agents/skills/`, `.ags/roles/`, `.ags/gates/`, `.ags/templates/`, `.ags/rules/`, or `.ags/genres/`.
  - Overwrite managed files whose disk hash matches the previous manifest (or when `--force` is passed).
  - If a managed file was modified locally by the user, emit a `[PRESERVED LOCAL EDIT]` warning unless `--force` is set.
  - Remove obsolete framework-managed files (e.g., when switching `--engine` or removing a genre from `genres: [...]`) ONLY if their path is in `managed_files` and unmodified; **never touch user-created files** (such as custom `au-custom.md` gates or studio-specific skills/lenses).

### 3.3 Hardened Lifecycle Hooks (`ags/hooks.py` & Adapters)
1. **Multi-Hunk & Patch Reconstruction**:
   - Update `_extract_edits()` and `_simulate_patched_text()` to parse:
     - Antigravity `edit_file` `Edits: [{"Target": ..., "Replacement": ...}]`
     - `replace_file_content` / `multi_replace_file_content` (`ReplacementChunks`)
     - Claude `Edit` / `MultiEdit` (`edits: [{"old_string": ..., "new_string": ...}]`)
     - Codex `apply_patch` (`*** Update File:` / `*** Add File:` — reconstruct full post-patch buffer against disk file so existing `.json`, `.yaml`, `.toml`, `.cs`, `.gd`, `.h` edits are validated BEFORE write, and `hook_story_gate` evaluates the true post-edit document rather than raw patch fragments!).
2. **Expand Tool Matchers**:
   - Antigravity `.agents/hooks.json` & root `hooks.json`: `"matcher": "run_command|edit_file|write_file|replace_file_content|multi_replace_file_content|mcp_.*apply_edits"`.
   - Claude `.claude/settings.json`: `"matcher": "Bash|Edit|MultiEdit|Write"`.
   - Include `.cs`, `.gdshader`, `.shader`, `.hlsl`, `.luau`, `.verse`, `.rs` in `hook_pre_edit` / `hook_post_edit` fast single-file validators.
   - Fix nested `project.godot` path resolution in `validate_file_content` (`checks.py:L2094`) by locating the nearest ancestor `project.godot` instead of assuming `proj_root`.
3. **Antigravity `PostToolUse` Non-Silent Block/Warning**:
   - Ensure `PreToolUse` catches 100% of `story_gate` and syntax violations pre-write; if `PostToolUse` detects a bypass on disk, emit structured warning/error context where supported.
4. **Rigor-Aware Mechanical `code_root` Guard (`hook_pre_edit`)**:
   - Physically reinforces `ags-team` & `ags-dev` Story Checkpoint #1 governance without breaking fast iteration:
     - **`modes.rigor == "full"` (`studio`)**: `hook_pre_edit` **blocks** edits inside `code_root` (`src/`, `Assets/`, `Source/`, etc.) when no story file under `production/` has `Status: In Progress` AND `.ags/state/hotfix.lock` is absent. Paths under `prototypes/**` and `tests/**` (`Assets/Tests/**`, `Source/*/Tests/**`) are always exempt.
     - **`modes.rigor == "standard"` (`indie`)**: emits an **advisory warning** (`ADVISORY: editing code_root without an In Progress story`) without blocking single-line developer fixes.
     - **`modes.rigor == "minimal"` (`jam`)**: zero `code_root` story restriction.
5. **Chained `git add` + `git commit` & Git-LFS-Safe Pre-Commit Guard**:
   - In `hook_pre_command`, when `git add .` / `-A` / `--all` or `git commit -a` / `-am` appears in a command segment, compute candidate staged files from `git status --porcelain -z` (untracked + modified) in addition to `git diff --cached`.
   - **Safe LFS Policy (Zero Breakage When `git-lfs` Binary Is Absent)**:
     - `common.py` keeps `.gitattributes` `*.png binary` (no unconditional `filter=lfs` unless `ags init --lfs` is passed or `git lfs version` is enabled by the user, preventing git smudge/clean failures in bare CI environments).
     - On `git commit`, `hook_pre_command` **hard-blocks** any staged file `> 5 MB` (configurable via `git.lfs_threshold_mb`) that is not tracked by `filter=lfs`. For files `<= 5 MB`, it blocks un-LFS'd binary extensions **only** if `.gitattributes` already uses `filter=lfs` (or `git.require_lfs: true`), and emits a non-blocking **advisory warning** on heavy source formats (`.psd`, `.blend`, `.fbx`, `.uasset`, `.umap`, `.wav > 1 MB`) when LFS is not yet configured.

### 3.4 24 Canonical Skills + 10 Machine-Checked `CONTRACT.md` Files
`AGENTS.md` stays `< 110` lines (~62 lines). All 24 `SKILL.md` files stay `<= 220` lines and obey `S1`–`S6`.

| Group | Skills (24 Total) | Key v3 Upgrades |
|---|---|---|
| **Setup & Config (4)** | `ags-new-game`, `ags-start`, `ags-settings`, `ags-adopt` | Genre pack picker, 9-engine setup, `schema_version: 2`, `migrate-v2`, MCP/bridge status in `doctor`. |
| **Design, Media & Sim (6)** | `ags-ideate`, `ags-gdd`, `ags-art-ux`, **`ags-audio`** *(NEW)*, **`ags-simulate`** *(NEW)*, `ags-design-review` | `ags-ideate`: generates standalone `game-pillars.md` + `pitch-document.md` hook test. `ags-gdd`: adds `3cs`, `pcg`, `world-graph`, and genre `system_type` sections. `ags-art-ux`: reconciles 9-section `art-bible.md`, adds `animation-spec`, `vfx-pso-spec`, `cinematics-spec`, `player-journey.md`, and AI-provenance manifest. **`ags-audio`**: authors `design/audio/sound-bible.md`, FMOD/Wwise/MetaSounds schemas, adaptive music/stems, DSP rhythm clock, LUFS/voice-pool audit. **`ags-simulate`**: drives `ags simulate` (`economy`, `combat-ttk`, `odds`, `idle-curve`, `graph-solver`, `throughput`) -> `.ags/state/sim-receipt.json`. |
| **Architecture & Planning (3)** | `ags-architect`, `ags-arch-review`, `ags-plan` | `ags-architect`: adds `save-migration`, `netcode-topology` (all 4 + MMO), and `modding-ugc` ADR playbooks. `ags-plan`: reconciles `story.md` template 1:1 with `CONTRACT.md`, wires `milestone-definition.md` & `risk-register-entry.md`. |
| **Build, QA & Diagnose (5)** | `ags-dev`, `ags-verify`, `ags-qa`, `ags-bugs`, `ags-diagnose` | `ags-dev`/`ags-verify`: integrates `ags mcp` / `ags bridge` runtime capture + `FULL` vs `STATIC_ONLY` receipts. `ags-qa`: adds `pcg-soak` (10k-seed), `net-soak` (`150ms/5% loss`), `save-compat`, and chaos/monkey bot playtest specs; adds `smoke-check` to `workflow-catalog.yaml`. `ags-diagnose`: adds PSO/shader-stutter profiling, modding sandbox security, and Godot serialization security. |
| **Teams, Gates, GTM & Ship (6)** | `ags-team`, `ags-gate`, `ags-localize`, **`ags-gtm`** *(NEW)*, `ags-release`, `ags-skill-ops` | `ags-team`: **strictly governed** — Planning mode outputs GDD/ADR/Story artifacts; Execution mode requires approved Story Checkpoint #1 and closes via `ags-verify` Checkpoint #2 (zero rogue code edits); adds `ethics-policy.md` authoring in `team-live-ops`. **`ags-gtm`**: Concept-to-Launch commercial funnel (Steam capsule/tags/hook, Next Fest / Public Playtest build + F8 feedback/crash telemetry, presskit, trailer beat-sheet, IARC/PEGI/ESRB trigger scan, GDPR/COPPA, OSS/Font/AI-Provenance compliance). |

- **10 Stateful Pipeline `CONTRACT.md` Files (`<= 80` lines each, validated in `test_cohesion.py`)**:
  `ags-architect`, `ags-plan`, `ags-dev`, `ags-verify`, `ags-gate` (fix `stage.txt` contradiction!), `ags-team`, `ags-simulate`, `ags-audio`, `ags-gtm`, `ags-release`.
- **Template Cleanup**: Delete aspirational dead sections in `SKILL-CONTRACT-TEMPLATE.md` (replace with crisp `<=80`-line v3 contract template), remove the 6 duplicate `core/templates/guidance/*.md` files superseded by `ags-art-ux/references/`, unify studio-wide asset naming (`[category]_[context]_[name]_[variant].[ext]`), and ensure **0 orphaned templates** (every template in `core/templates/` is referenced by at least 1 skill and tested in `test_cohesion.py`).

### 3.5 Composable 12 Genre Cartridges (`core/genres/<slug>.md` + Schema Metadata)
Mounted into `.ags/genres/` based on `project.yaml` `genres: [...]`. Each cartridge contains YAML frontmatter (`slug`, `aliases`, `adr_invariants`, `gdd_extensions` keyed by `system_type`, `required_simulations`, `recommended_lenses`) + concise Markdown design/edge-case rules:
1. **`fighting`**: Frame-data table (`startup/active/recovery/hitstun/blockstun/on_hit/on_block/cancel_routes/proration`), hitbox/hurtbox/pushbox/throw-invuln spec, SOCD & input-buffer parser, Fixed-Point Deterministic Rollback (`<0.5ms` state serialize/checksum).
2. **`rts-4x-sim`** *(aliases: `rts`, `4x`, `grand-strategy`, `colony-sim`, `factory`)*: Deterministic UPS/FPS split & lockstep command stream, HPA\*/Flow-Field crowd nav (`10k+` units), Utility-AI/GOAP/HTN/AI-Storyteller scheduling, production throughput/belt math, tech/diplomacy DAG, nested tooltip-in-tooltip & map-lens UX.
3. **`rhythm`**: DSP audio-clock master time (forbids `delta` drift), AV hardware latency calibration flow, beatmap/chart schema (BPM/meter changes), sub-frame hit windows (`±16ms/±33ms`), streamer/DMCA music toggle.
4. **`shooter`** *(aliases: `fps`, `tps`, `extraction`, `battle-royale`)*: Gunplay/ballistics (hitscan vs projectile, recoil/recovery, bloom, TTK distance falloff), server-side lag-compensated hitbox rewind, anti-wallhack visibility culling, sightline/spawn-trap audit, MMR/matchmaking & extraction wipe economy.
5. **`open-world-survival`** *(aliases: `open-world`, `survival`, `crafting`, `sandbox`, `voxel`)*: World Partition / HLOD / 64-bit origin-rebasing, chunk/delta terrain serialization, biome/ecology/weather simulation, snap-grid structural building, crafting recipe DAG.
6. **`roguelike-arpg`** *(aliases: `roguelike`, `roguelite`, `deckbuilder`, `bullet-heaven`, `arpg`, `soulslike`, `metroidvania`)*: Synergy/tag combinatorics matrix, hypergeometric draw/relic math, additive-vs-multiplicative damage buckets & EHP curves, Metroidvania lock-and-key graph reachability, bullet-heaven spatial-hash/GPU-instancing (`10k+` entities).
7. **`racing-sports`** *(aliases: `racing`, `vehicle`, `flight`, `sports`)*: Substepped vehicle physics (`120–500Hz`), Pacejka tire/grip & suspension/aero curves, spline track/sector-delta/ghost telemetry, DirectInput FFB/HOTAS curves, referee rulebook state machine & rubber-banding ethics.
8. **`puzzle-imsim`** *(aliases: `puzzle`, `zachtronics`, `immersive-sim`)*: Puzzle Dependency Chart (PDC), automated solver & Pareto scoring (`cost/cycles/footprint`), Immersive-Sim systemic chemistry/stimulus matrix (`fire/water/electricity/sound/sight` — zero bespoke script hacks).
9. **`narrative-cozy`** *(aliases: `vn`, `visual-novel`, `interactive-fiction`, `crpg`, `cozy`, `farming`, `life-sim`)*: Ink/Yarn/state-flag graph verification (zero dead-ends), CRPG skill-check probability curves, VN UX standard (backlog, rollback, skip-unread, CG gallery, auto-advance), cozy calendar/season/NPC-schedule/relationship matrix.
10. **`mobile-idle-gacha`** *(aliases: `mobile`, `idle`, `incremental`, `gacha`, `f2p`)*: `BigDouble` (`mantissa * 10^exp`) & offline catch-up math, prestige polynomial-vs-exponential wall modeling, gacha soft-pity/50-50 Markov odds & legal disclosure, mobile thermal/battery (`30/60fps`), safe-area/thumb-zone UX, server IAP receipt verification.
11. **`coop-social-mmo`** *(aliases: `coop`, `party`, `social-deduction`, `mmo`)*: Asymmetric client state hiding (zero traitor/fog leak in packets), proximity VoIP + acoustic occlusion, drop-in/drop-out host migration, couch+online split-screen input routing, MMO interest management & ACID economy ledger.
12. **`vr-spatial`** *(aliases: `vr`, `mr`, `ar`, `openxr`)*: Hard `8.3–11.1ms` (`90/120Hz`) stereo frame budget, comfort locomotion tiers (vignette, snap-turn, teleport, horizon lock), 6DoF physics-hand/grab-pose interaction, diegetic `0.5m–3m` UI zone (bans screen-corner HUDs), Quest VRC / PSVR2 cert rules.

- **Enhanced `ags check gdd` (`ags/checks.py`)**: Reads `project.yaml` `modes.workflow` + `genres[]` + each GDD's frontmatter `system_type:` (e.g., `combat`, `economy`, `world`, `narrative`, `vehicle`, `ui`), verifies `## Summary`, required tier headings, genre-injected headings for that `system_type`, and flags `[To be designed]` / `TODO` placeholder sections!

### 3.6 Roles (12 Core + Engine Pack Subagents `<=2.5KB` + 36 Lenses) & 35 Standardized Gates
1. **Native Subagents (`<= 2.5KB` strict cap enforced in `test_cohesion.py`)**:
   - **12 Core Roles** (`5 read-only`: `scout`, `creative-director`, `technical-director`, `qa-lead`, `code-reviewer`; `7 workspace-write`: `producer`, `game-designer`, `art-ux-director`, `prototyper`, `gameplay-coder`, `tech-artist`, `test-engineer`).
   - **Active Engine Pack Specialists** (`3–5` specialists for the selected `--engine`, trimmed to `<= 2.5KB` crisp behavioral contracts; move verbose API tutorials from `godot-*.md` / `unity-*.md` into `core/engine-reference/<engine>/`!).
   - **Sandbox Invariant**: Lenses carry **no `sandbox_mode` escalation** (`role_kind: lens`); a `read-only` core reviewer consulting a lens remains strictly `read-only`. Fix bidirectional `core.lenses <-> lens.core_parents` list validation in `test_cohesion.py`.
2. **36 Composable Domain Lenses (`core/agents/lenses/*.md`, `<= 3.0KB` crisp checklists)**:
   - Existing 25 lenses (cleaned & updated: e.g., upgrade `audio-director` & `sound-designer`, allow deterministic simulation scripts) + **11 New Lenses**:
     `combat-feel-designer`, `camera-designer`, `tech-animator`, `vfx-specialist`, `cinematic-director`, `audio-tech-designer` (FMOD/Wwise/MetaSounds), `pcg-world-specialist`, `balance-simulator`, `modding-ugc-architect`, `platform-cert-engineer`, `xr-specialist`.
3. **35 Standardized Director Gates (`core/gates/*.md`)**:
   - Fix all 28 existing gates: add mandatory `NOT ASSESSED` ranking, `Special Handling` section, unify verdict tokens with Core Role specs (`qa-lead`, `producer`, `art-ux-director` — add `REJECT` to `ad-concept-visual.md`), and wire the 3 previously orphaned gates (`AD-VISUAL`, `ND-CONSISTENCY`, `TD-ENGINE-RISK`) into `ags-art-ux`, `ags-team narrative`, and `ags-settings`/`ags-architect`.
   - Add **7 New High-Leverage Gates**:
     `AU-SOUND-BIBLE` (`audio-director`), `UX-FLOW` (`ux-designer`), `EC-ECONOMY` (`economy-designer`), `NT-NETCODE` (`network-programmer`), `PF-PERF-PSO` (`performance-analyst`), `SE-SECURITY` (`security-engineer`), `CERT-READINESS` (`platform-cert-engineer`).

### 3.7 20 Hybrid Path/Domain Rules (`core/rules/*.md`)
- Keep all rules `<= 45` lines, fix `engine-code.md` (`OverlapSphereNonAlloc` -> Unity 6 modern non-alloc / `Awaitable` / `linearVelocity`) and `skill-authoring.md` (`platform.online`).
- Match **both** classic folders, **feature-sliced globs** (`**/*combat*/**`, `**/*save*/**`, `**/*net*/**`, `**/*ui*/**`), and **engine file extensions** (`*.gdshader`, `*.shader`, `*.hlsl`, `*.inputactions`, `*.tscn`, `*.unity`, `*.umap`, `*.Build.cs`, `*.Target.cs`).
- Add **7 Consolidated New Rule Files** (`13 -> 20` total rules covering all 9 missing domains cleanly):
  1. `audio-code.md` (buses, FMOD/Wwise events, LUFS, streaming, DSP clock)
  2. `animation-3cs.md` (3Cs buffering/coyote, state machines, root motion, IK, server-safe notifies)
  3. `vfx-particles.md` (Niagara/VFX-Graph/GPUParticles caps, culling, overdraw, `<=3Hz` flash safety)
  4. `save-persistence.md` (versioned migrators, atomic write-rename, checksums, ban `BinaryFormatter` & untrusted Godot `.tres` `ResourceLoader`)
  5. `input-controls.md` (simultaneous KBM+gamepad glyph switch, deadzones, rebind persistence, haptics)
  6. `scenes-levels-l10n.md` (scene/prefab granularity, UID/GUID safety, binary lock hygiene, ICU localization keys, zero hardcoded UI strings)
  7. `build-cert-modding.md` (`export_presets.cfg`/`Build.cs`, PSO cache warmup, console suspend/resume, sandboxed Lua/WASM mod VFS)
- **Adapter Mounting**:
  - `antigravity.py`: emits `.agents/rules/ags-<rule>.md` with Antigravity `trigger: glob` + `globs:` frontmatter!
  - `claude.py`: emits `.claude/rules/ags-<rule>.md` with Claude `paths:` frontmatter!
  - `codex.py` & `opencode.py` (via `hooks.py`): `PreToolUse` checks edited path against `.ags/rules/*.md` globs and injects a 1-time-per-session rule reminder (tracked in `.ags/state/session-rules-seen.json`).

### 3.8 Full Universal Engine Suite (9 Packs) & Two-Tier `ags verify`
1. **Fix & Deepen Tier-1 Packs (`godot`, `unity`, `unreal`)**:
   - **Godot 4.6**: Add `core/engine-reference/godot/modules/serialization.md` (fixing the `CLEAR TO SHIP` deadlock!), `PLUGINS.md`, and `plugins/{gdunit4,limboai,phantom-camera,dialogic}.md`; document `.uid` sidecars & typed `Dictionary[K, V]`; add `.uid` resolution, `.gdshader` uniform/syntax check, and Godot C# `partial` / `[Signal] EventHandler` checks in `_validate_godot`.
   - **Unity 6.3 LTS**: Fix `Rigidbody.linearVelocity` (`physics.md`, `deprecated-apis.md`), `Awaitable` (`breaking-changes.md`), `FindFirstObjectByType` / `FindObjectsByType`, remove false deprecation of UGUI/Shuriken; trim module docs to `<= 180` lines (update README budget to `<= 180L` and enforce in `test_cohesion.py`); add duplicate `.meta` GUID check, `.asmdef` cycle check, `Rigidbody.velocity` / legacy `UnityEngine.Input` warning, and `MonoBehaviour` filename==classname check in `_validate_unity`.
   - **Unreal 5.7**: Fix `COND_InitialOnly` bug & unvalidated `Server_TakeDamage` security bug in `unreal/modules/networking.md`; fix UE 5.4–5.7 release dates in `VERSION.md`; reconcile Substrate vs standard materials; add Mover 2.0, StateTree, Motion Matching / Choosers, MassEntity, and Iris notes; upgrade `_validate_unreal` to scan raw `UObject*`/`AActor*` member pointers missing `UPROPERTY()`/`TObjectPtr<>`, `UPROPERTY(Replicated)` missing `GetLifetimeReplicatedProps`, and `*.Build.cs` syntax/module checks.
2. **Add 6 Tier-2 Engine Packs (`core/engine-reference/<pack>/` + `core/agents/engines/<pack>/` + `_validate_<pack>`)**:
   - **`web`** (Phaser 4 / PixiJS v8 / Three.js WebGPU + TypeScript/Vite; checks `package.json`, `tsconfig.json`, asset path casing, `requestAnimationFrame` delta clamping, optional `tsc --noEmit`).
   - **`bevy`** (Bevy 0.15+ Rust ECS: Required Components, Observers, Picking, States/Schedules; checks `Cargo.toml`, system query mutability conflicts/antipatterns, optional `cargo check`).
   - **`love2d-defold`** (`--engine love2d` or `--engine defold`: LuaJIT/Lua 5.1, `conf.lua` / `game.project`, global-leak scanner, per-frame table-alloc warning, `luac -p` / `luacheck` probe).
   - **`gamemaker`** (`--engine gamemaker`: GML 2024+, `.yyp` JSON integrity, struct/constructor patterns, memory-leak check on `ds_*` structures/surfaces without `destroy`/`free`).
   - **`custom`** (`--engine custom`: C/C++20 + SDL3 [post-Jan-2025 API changes!] + Raylib + EnTT/Jolt + CMake; checks `CMakeLists.txt`, SDL2-to-SDL3 deprecated calls when SDL3 pinned, header guards, optional `cmake --build`).
   - **`ugc`** (`--engine roblox` [Luau + Rojo `default.project.json`, `--!strict`, unvalidated `RemoteEvent.OnServerEvent` anti-exploit scanner!] and `--engine uefn` [Fortnite Verse `<decides><transacts>` failable expression rules, device reference patterns]).
3. **Two-Tier Honest `receipt.json` (`FULL` vs `STATIC_ONLY`) + `commands.test`**:
   - `ags verify` runs: (a) universal syntax, (b) active engine static validators, (c) `commands.test` from `project.yaml` if configured (unless `--fast` is passed), and (d) engine compiler/headless check if binary is available.
   - Emits `"verification_tier": "FULL"` when compiler/headless check (or `commands.test`) executed and passed; emits `"verification_tier": "STATIC_ONLY"` when only static checks ran (e.g., engine binary absent or `--fast`).
   - `hook_story_gate`: allows `FULL` `PASS` immediately; if receipt is `STATIC_ONLY` and `testing.strict.logic == "true"` (or `modes.rigor == "full"`), requires either running `commands.test` or recording explicit `STATIC_ONLY: <reason>` / `NOT VERIFIED: <reason>` in `## Completion Notes`.

### 3.9 Deterministic Simulation Lab (`ags/sim.py`) & 13 Studio Checks (`ags/checks.py`)
1. **`python .ags/cli.py simulate <engine> [options]` (`ags/sim.py`, pure Python stdlib)**:
   - Deterministic `--seed <int>` (default `42`), JSON spec input (`--input <file.json|yaml>` or inline CLI params), writes `.ags/state/sim-receipt.json` (`input_hash`, `seed`, `engine`, `metrics`, `verdict`) + Markdown summary/ASCII histogram:
     1. `economy`: multi-day faucet/sink simulation across player cohorts -> inflation rate, sink coverage ratio, Gini index.
     2. `combat-ttk`: attacker vs defender stat/bucket matrix -> TTK (seconds/hits), EHP, DPS, dominance outliers.
     3. `odds`: hypergeometric deck-draw calculator + Markov gacha soft-pity (`p50/p90/p99` pulls) + Monte-Carlo loot drop table verifier.
     4. `idle-curve`: `BigDouble(mantissa, exp)` cost vs production growth -> unlock wall durations & prestige gain curve (zero `OverflowError`).
     5. `graph-solver`: directed graph / state-flag reachability & softlock detector for Metroidvania lock-and-key maps, crafting/tech DAGs, and Ink/Yarn/JSON dialogue trees.
     6. `throughput`: recipe DAG input/output per-minute rate solver & bottleneck detector for RTS/Factory/Colony-Sim.
   - `ags-gate` checks `.ags/state/sim-receipt.json` at Systems Design / Polish gates when `modes.rigor` is `standard` or `full` and numeric/graph specs exist (`minimal`/`jam` exempt).
2. **5 New `ags check` Subcommands (`8 -> 13` total in `ags/checks.py`)**:
   - `ags check lfs`: scans repo/staged files for `>5MB` files or binary game assets (`.psd`, `.wav`, `.ogg`, `.fbx`, `.glb`, `.uasset`, `.umap`, `.blend`, `.mp4`) lacking `filter=lfs` in `.gitattributes`.
   - `ags check save-compat`: verifies monotonic `save_version` migrators (`v1->v2->...`) and executes registered migration test runner or golden fixture validation under `tests/fixtures/saves/`.
   - `ags check l10n`: detects hardcoded UI strings in scripts/scenes, missing keys across locale files, `{placeholder}` mismatches, and diffs against `.ags/state/string-freeze.sha256` when frozen.
   - `ags check assets`: validates studio asset naming convention, size caps, and `provenance: human | ai-assisted | ai-generated` completeness in `design/assets/asset-manifest.md`.
   - `ags check compliance`: scans GDDs, config, and manifest for IARC/ESRB/PEGI age-rating triggers (simulated gambling, lootboxes/gacha odds disclosure, chat/UGC), GDPR/COPPA flags, and OSS/Font/AI license entries.

### 3.10 Zero-Dep MCP Server (`ags/mcp.py`) & Opt-In Engine Bridge (`ags/bridge.py`)
1. **`python .ags/cli.py mcp` (`ags/mcp.py`)**:
   - Pure-Python stdlib JSON-RPC 2.0 stdio server (`initialize`, `tools/list`, `tools/call`), bundled automatically inside `.ags/cli.py`!
   - Exposes deterministic tools: `ags_preflight`, `ags_verify`, `ags_check`, `ags_simulate`, `ags_doctor`, and `ags_bridge_call` (forwards live commands to running Engine Bridge over `127.0.0.1` HTTP/TCP when active, or returns honest `BRIDGE_OFFLINE` fallback).
   - Adapters optionally register `ags-studio` MCP server in `.codex/config.toml`, `.claude/`, `opencode.json` when `--mcp` (or default in studio/indie) is enabled.
2. **`python .ags/cli.py bridge <status|install|probe>` (`ags/bridge.py`)**:
   - **Non-Conflicting Default Ports** (overridable via `bridge.port` in `project.yaml` / `project.local.yaml`):
     - `godot`: `127.0.0.1:6077` *(deliberately avoids Godot 4's PlayMode Remote Debugger port `6007`!)*
     - `unity`: `127.0.0.1:6078`
     - `unreal`: `127.0.0.1:30010` *(native UE Remote Control HTTP API)*
     - `bevy`: `127.0.0.1:15702` *(native Bevy 0.15+ `RemotePlugin` BRP JSON-RPC HTTP — zero custom plugin code needed!)*
     - `web`: `127.0.0.1:9222` *(Chrome DevTools Protocol / Playwright endpoint)*
     - `love2d`, `defold`, `gamemaker`, `custom`, `roblox`, `uefn`: report `BRIDGE_HEADLESS_ONLY` in `bridge status` and rely on CLI headless smoke/build runners in v3.0.
   - `status` / `probe`: pings active runtime port to query scene tree, FPS/frame-time/VRAM (`-> .ags/state/perf-receipt.json`), or capture viewport screenshot (`-> production/qa/evidence/`).
   - `install`: explicitly scaffolds lightweight local bridge listener script (`addons/ags_bridge/` on Godot, `Assets/Editor/AgsBridge/` on Unity, `Content/Python/ags_bridge.py` + Remote Control config hint on Unreal) ONLY when requested by the developer — never polluting `ags init` by default.

---

## 4. Parallel Execution Wave Architecture (Designed for `/boost`)

To enable `/boost` multi-agent execution with **zero merge conflicts**, the repository upgrade splits into **4 Disjoint Waves** (Waves 2, 3, and 4 can parallelize across independent worker shards once Wave 1's config/schema enums land):

```mermaid
flowchart TD
    W1["Wave 1: Runtime Kernel v3 (ags/*.py)<br/>config v2, manifest sync, hardened hooks,<br/>two-tier verify, 13 checks, sim.py, mcp.py, bridge.py"]
    W2A["Wave 2A: Skills, Contracts & Workflow Catalog<br/>24 skills (incl. ags-audio, ags-simulate, ags-gtm)<br/>+ 10 CONTRACT.md + workflow-catalog.yaml"]
    W2B["Wave 2B: Roles, Lenses, Gates & Rules<br/>12 core + 36 lenses + 35 gates + 20 hybrid rules<br/>(all size-capped & NOT ASSESSED compliant)"]
    W3["Wave 3: 12 Genre Cartridges & Clean Templates<br/>core/genres/*.md + reconciled core/templates/*.md<br/>(zero orphans, -900L dead bloat removed)"]
    W4A["Wave 4A: Tier-1 Engine Packs Max-Out<br/>Godot 4.6 + Unity 6.3 + Unreal 5.7<br/>(fix all C++/Unity6/serialization bugs)"]
    W4B["Wave 4B: 6 Tier-2 Engine Packs<br/>web, bevy, love2d-defold, gamemaker, custom, ugc<br/>(specialists + pinned refs + static validators)"]
    W5["Wave 5: Full Cohesion, Unit, Sim, MCP & Eval Gate<br/>tests/test_*.py + tests/eval/catalog.yaml (100% static pass)<br/>+ ags build + README/CHANGELOG/MIGRATION v3.0.0"]

    W1 --> W2A
    W1 --> W2B
    W1 --> W3
    W1 --> W4A
    W1 --> W4B
    W2A --> W5
    W2B --> W5
    W3 --> W5
    W4A --> W5
    W4B --> W5
```

---

## 5. What Is Left to the Builder (Implementation Latitude)

- Exact CLI flag ergonomics for `ags simulate` subcommands (`--json` vs `--spec`), as long as every subcommand supports deterministic `--seed`, JSON output, and `.ags/state/sim-receipt.json` emission.
- Exact split between `love2d` and `defold` (and `roblox` vs `uefn`) directory layout under `core/engine-reference/` and `core/agents/engines/`, provided `--engine love2d`, `--engine defold`, `--engine roblox`, and `--engine uefn` all work cleanly in `ags init`, `ags sync`, `ags verify`, and `ags preflight`.
- Internal helper decomposition if `ags/checks.py` (currently 2,158 lines) is split into clean submodules (`ags/validators.py`, `ags/sim.py`, `ags/mcp.py`, `ags/bridge.py`) — `collect_ags_sources()` in `ags/adapters/common.py` already bundles `ags/**/*.py` automatically!
