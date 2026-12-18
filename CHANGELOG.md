# Changelog

All notable changes to **Agents Game Studio (AGS)** are documented here.
See [docs/MIGRATION.md](docs/MIGRATION.md) for upgrading existing CCGS v1.x, AGS v2.0, or AGS v3.0 projects, and [docs/PARITY-LEDGER.md](docs/PARITY-LEDGER.md) for full 1-to-1 capability traceability.

---

## [4.6.1] - 2026-12-19

**Agents Game Studio v4.6.1** is the **pre-v5 LTS security, OpenCode V2, and contract hardening patch** for AGS v4 (`schema_version: 3`), closing shell/MCP/bytecode security findings (`B1`–`B3`), finalizing OpenCode V2 hook and permission parity, aligning host-lens and full 64-character `media_hash` contracts across `core/` and `ags/`, tightening bridge/lock/doctor safety, and reconciling CI, line endings, and documentation accuracy.

### Security Fixes

- **Shell Hook `apply_patch` Substring Bypass (`B1` — `ags/hooks.py`, `tests/test_hooks.py`)**: Prevents crafted shell commands containing `apply_patch` substrings from bypassing shell command extraction and tamper/story-gate enforcement across all harnesses.
- **Media Workshop & MCP Workspace Containment + Frame Cap (`B2` — `ags/media_workshop.py`, `ags/mcp.py`, `ags/__main__.py`, `tests/test_{mcp,media_workshop,sim_mcp_bridge,preflight_roles}.py`)**: Enforces strict workspace path containment and `.ags/state/` write protection across `ags media process` and MCP `ags_media_process`, locks client-supplied MCP `arguments["root"]` inside the server workspace (blocking external/symlink escapes and internal `.ags/` targets), enforces workspace containment on MCP `ags_check` and `ags_simulate` paths, caps MCP JSON-RPC `Content-Length` frame reads at `10 MiB`, and catches path/permission errors cleanly in CLI media processing.
- **Bytecode Cache RCE & Standalone CLI Tamper Guard (`B3` — `ags/hooks.py`, `tests/test_hooks.py`)**: Blocks both shell commands and file tools from writing to or tampering with `.ags/state/__pycache__/*.pyc` and `.ags/cli.py`.

### Fixed, Hardened & Synced

- **OpenCode V2 Plugin & Hook Parity (`7c302d7..be8254d` + follow-ups — `ags/adapters/opencode.py`, `ags/hooks.py`, `tests/test_{hooks,route_brief,session_ownership}.py`)**:
  - Wires OpenCode V2 `session.hook("prompt" / "context" / "compaction")` and `tool.hook("execute.before" / "execute.after")`, preserves legacy MCP protocol compatibility, deduplicates `setup()` by location key (`locKey`), and hardens prompt dedup, session IDs, and child session tracking.
  - Mirrors `bash` permissions under the top-level `shell` key in `opencode.json`, supports OpenCode V2 `workdir` and `patchText` simulation/classification, classifies `ags_brief` as read-only, and blocks shell `workdir` story-completion bypasses.
- **Routing, Contracts, Host-Lens Alignment & Full `media_hash` (`ags/roles.py`, `ags/hooks.py`, `core/`, `skills/`, `tests/eval/`, `tests/test_{route_brief,roles,roster,cohesion}.py`)**:
  - Decodes `file://` URIs (including prompt payload URI objects) and resolves in-repo absolute paths safely during routing and hook extraction without leaking outside the workspace.
  - Binds `AU-SOUND-BIBLE` and audio signoffs to read-only `creative-director`, adds bidirectional `creative-director` <-> `level-designer` host-lens links for `LD-LEVEL-FLOW`, and aligns `ags-vfx` (`combat-feel-designer` lens under `game-designer` primary host in both `core/rules/AGENTS.md` and `SKILL_ROLES`).
  - Requires full 64-character `media_hash` (replacing `media_hash[:8]`) across all `core/` skills, gates, templates, and `tests/eval/` specs, adds `###` phase headings to `ags-bugs`/`ags-diagnose`/`ags-qa`, syncs `ags-team` inline lens roster and Preflight Persona Load, aligns YAML `paths` frontmatter with `AGENTS.md` globs, and pins `docs/engine-reference` + `VERSION.md` in `lua-perf-specialist`.
- **Bridge, Simulation Locks, Doctor & Dynamic Version Defaults (`ags/{bridge,sim,doctor}.py`, `ags/adapters/common.py`, `tests/test_{bridge,sim,doctor,media}.py`)**:
  - Restricts `bridge.host` to loopback addresses (blocking SSRF), brackets IPv6 bridge URLs, and caps HTTP bridge response reads at `10 MiB`.
  - Enforces bounded timeout backoff on POSIX `fcntl.flock` lock acquisition in `ags/sim.py` with cross-platform lock contention tests.
  - Requires `PreCompact` hook registration for OpenCode in `ags doctor`, allows valid absolute Python executables in MCP probes, derives `_DEFAULT_PROJECT_YAML` `framework.version` dynamically from `__version__`, and replaces silent optional `ffmpeg`/`ffprobe` checks with explicit skips.
- **CI, Cross-Platform Hygiene, Docs & Bundle Budget (`.gitattributes`, `.github/workflows/ci.yml`, `scripts/ci_check.py`, `README.md`, `docs/`, `NOTICE.md`, `tests/test_{ci,artifact_evidence}.py`)**:
  - Adds `.gitattributes` for consistent cross-platform line endings, installs Node 22 in the CI matrix job, expands `scripts/ci_check.py` with a live OpenCode V2 ESM probe (prompt routing, `setup()` dedup, `workdir`, `patchText`) plus `common.py` version-literal and `README.md`/`PARITY-LEDGER.md` count drift checks, and splits optional git-HEAD smoke tests with explicit `skipTest`.
  - Synchronizes `README.md`, `docs/PARITY-LEDGER.md`, `docs/MIGRATION.md`, `docs/architecture/ags-v2-architecture.md`, `docs/architecture/ags-v5-readiness.md`, `NOTICE.md`, `core/templates/project.yaml`, `core/skills/ags-start/references/onboard-flow.md`, hero SVGs, plugin manifests, and compiled `skills/` to `4.6.1`.
  - **Operational & Bundle Honesty Notes**: On fresh clones where gitignored `.ags/state/` does not yet exist, warm `.pyc` bytecode caching under `.ags/state/__pycache__/` activates automatically once `.ags/state/` is created by `ags sync`, `ags verify`, or the first hook/session DB write (unless `PYTHONDONTWRITEBYTECODE=1` / `-B` is set). Standalone `.ags/cli.py` bundles at **`239,432 B` (`233.82 KiB`)**, maintaining `6,328 B` headroom strictly under the `240 KiB` (`245,760 B`) cap.

---

## [4.6.0] - 2026-12-17

**Agents Game Studio v4.6.0** is the **pre-v5 LTS hardening release** of AGS v4 (`schema_version: 3`), delivering multi-fold hook latency reductions via lazy imports and warm `.pyc` bundle caching, 54%+ slimmer `preflight --brief` payloads, native Codex `UserPromptSubmit` parity and the 10th MCP tool (`ags_brief`), hardened multi-engine static validators, studio checks, media QA/workshop, and Win32 simulation locks, modularized VFX shader packs, deepened engine references across Tier-1 and Tier-2 packs, and the AGS v5.0.0 architectural readiness blueprint.

### Added, Hardened & Optimized

- **Hook Latency, Bundle Compaction, Multi-Harness Parity & 10-Tool MCP (`ags/__main__.py`, `ags/hooks.py`, `ags/adapters/{common,codex,antigravity}.py`, `ags/doctor.py`, `ags/mcp.py`, `tests/test_{hooks,doctor,mcp}.py`)**:
  - Lazy-imports heavy subcommand and hook modules on demand, fast-paths `ags hook` dispatch to skip `argparse` subparser construction, and adds safe `.pyc` bytecode caching (`.ags/state/__pycache__/`, keyed by Python version and bundle hash) with lazy payload unpacking in `_BundledLoader` (cutting warm Windows `UserPromptSubmit` median latency to `< 150 ms`).
  - Excludes build-only `ags/build.py` from standalone `.ags/cli.py`, compacts comments/blank lines/standalone docstrings at bundle time without modifying readable `ags/*.py` source files, and switches to a length-framed payload keeping `.ags/cli.py` strictly under `230 KiB` (`> 10 KiB` headroom below the `240 KiB` / `245,760 B` cap).
  - Registers native `UserPromptSubmit` in Codex `.codex/hooks.json`, requires `UserPromptSubmit` across Claude, Codex, and OpenCode in `ags doctor`, emits standalone `python .ags/cli.py preflight ... --brief` / `brief` hints, aligns Antigravity workspace rules to `--brief`, and defers Antigravity `[AGS Persona]` reminders from `PreToolUse` (where `allow.reason` is swallowed) to `PostToolUse` stderr once per session.
  - Adds `ags_brief` as the 10th stdio MCP tool wrapping `compile_role_brief` and maps unexpected runtime/OS errors to JSON-RPC `-32603`.
- **Roles, Bilingual Router & Slim Preflight (`ags/config.py`, `ags/roles.py`, `tests/test_{config,route_brief}.py`)**:
  - Ignores local `engine.name` overrides when resolving `resolve_code_root`, probes workshop tools directly in `preflight()` without importing `ags.media_workshop`, and omits static choice tables from default preflight outside `ags-settings` / `full=True`.
  - Includes all 6 read-only core roles in sandbox fallback, enforces `Generator != Critic` when the active role is a critic, validates skill mode prefixes in `attach_preflight_briefs`, closes bilingual EN/VI router blind spots while prioritizing bug/QA intent, computes shared config/roles/Creative DNA once per brief batch (`6x -> 1x`), and drops duplicate `brief_data` / redundant subagent fields (slimming `preflight --brief` JSON by `54%–55.5%`).
- **Media QA, Codecs, Workshop & Simulation Hardening (`ags/{media,_media_codecs,media_workshop,_workshop_exports,sim}.py`, `tests/test_{media,media_craft,media_workshop,sim}.py`)**:
  - Exempts `allow_burst=True` VFX sheets from pivot jitter and color drift, adds sprite-candidate and VFX-burst classifiers in `check_media_all` (auto-bursting VFX, skipping UI banners, discovering sprite dirs), and uses boxcar anti-alias decimation for `decim >= 3` (`66/96/192 kHz`).
  - Extracts Blender `bpy` script generation to `ags/_workshop_exports.py` (keeping `ags/media.py <= 650` lines and `ags/media_workshop.py <= 450` lines), validates SVG palette hex colors and `master_audio`/`clean_3d` enum arguments, and probes duration/peak on non-WAV audio mastering inputs.
  - Decouples `ags/sim.py` from `ags.checks`, validates `soft_pity_start` bounds against `hard_pity` in `_sim_odds`, and uses Win32 `LockFileEx` shared/exclusive locks for simulation receipts on Windows.
- **Static Validators, Studio Checks, Verify & Bridge Honesty (`ags/{validators,studio_checks,checks,bridge}.py`, `tests/test_{checks,studio_checks,bridge}.py`)**:
  - Hardens static validators with Lua block-depth tracking (`validate_love2d_defold`), comment/string-stripped C/C++/C#/JS/GML/Lua/Luau/Verse scanning (fixing Unreal replication/UCLASS checks, `O(N^2)` Godot C# scanning, and block-scoped Verse `<decides>` / `if:` tracking), and Bevy `Query<&mut T>` duplicate + per-pair `Without<T>` checks.
  - Makes `ags check creativity` report honest `EXEMPT` / `NOT_ASSESSED` statuses when stage/rigor exempts or 0 files match, prunes `_SKIP_WALK_DIRS` during walks, strips comments and matches real multi-engine UI text calls in `l10n`, parses actual `Provenance` table cells in `compliance`, and checks `engine.startswith("unreal")` in `assets`.
  - Honors `commands.build` and `commands.lint` across all 11 engines in `ags verify`, resolves `resolve_code_root` for Godot Jolt 2D checks, adds real `project_coherence` checks across all 8 Tier-2 engines, and distinguishes `BRIDGE_STATUS_ONLY` (`port_probe_only`) on `web` and `unreal` from runtime-probe bridges.
- **Core Content, Modular Shaders, Engine Reference Depth & v5 Blueprint (`core/`, `docs/architecture/ags-v5-readiness.md`, `skills/`, `tests/test_cohesion.py`)**:
  - Tightens `ai-code.md`, `ui-code.md`, and `network-code.md` with segment-bounded globs, updates `AGENTS.md` and all 26 `core/skills/*/SKILL.md` to `preflight <skill> [target] --brief` / `brief` / `route --brief`, removes stale `AGS v3` prose, and adds `core/templates/asset-manifest.md` (47 templates total, validated by `run_check_assets`) plus markdown byte-cap regression tests (`<= 24 KB` references).
  - Splits VFX shaders into `shader-recipes-{2d,3d-lighting,postfx}.md` + 62-line index and fixes Unreal Paper2D double Y-flip (Recipe 13), Godot 4 Compatibility NDC Z / `vpos.w` divide, and Bevy/Web WGSL `world_pos` reconstruction (Recipe 14).
  - Deepens 8 Unity 6.3 LTS modules, 7 Unreal 5.7 modules, and all 6 Tier-2 engine packs (adding `Support Tier: Tier-2` metadata and honest Web CDP port-probe notes), publishes `docs/architecture/ags-v5-readiness.md`, updates `_archive_inventory`, and synchronizes all package/plugin/template/doc manifests and compiled `skills/` to `4.6.0`.

---

## [4.5.0] - 2026-12-16

**Agents Game Studio v4.5.0** delivers bilingual request auto-routing and compact Role + Creative DNA brief compilation, proactive multi-harness persona/route hooks, pure-stdlib sprite continuity and audio spectral craft diagnostics, and an 18-pillar Creativity & Craft Mastery upgrade across visual/audio playbooks, 4-engine shaders, path rules, codified taste gates, and studio personas.

### Added & Upgraded

- **Bilingual Auto-Routing, Compact Briefs & Proactive Hooks (`ags/roles.py`, `ags/__main__.py`, `ags/mcp.py`, `ags/hooks.py`, `ags/adapters/claude.py`, `ags/adapters/opencode.py`, `tests/test_route_brief.py`)**:
  - Adds deterministic bilingual EN/VI request routing (`ags route "<request>" [--path P ...] [--brief] [--json]` and MCP `ags_route`, bringing the stdio MCP server to 9 tools) supporting both Vietnamese diacritics and ASCII via Unicode NFD + `đ` folding across all 26 skills, 9 `ags-team` domains, and creative sub-modes using `paths`, `project.yaml`, and `active.md` signals while staying silent on greetings/chatter.
  - Adds compact 15–24 line Role + Creative DNA brief compilation (`ags brief <skill> [--role R] [--lens L ...] [--target T] [--mode M] [--json]`, `ags preflight --brief`, and `include_brief` on MCP `ags_preflight`) injecting Sensory-First Priority (`Visual #1 -> Audio #2 -> Backend #3`), auto-extracted `style-bible.yaml` / `sound-bible.md` / `VERSION.md` pins, mode-prioritized craft checklists, and the Bounded 1–2 Pass Independent Critique Protocol (`Generator != Critic`).
  - Expands `DOMAIN_PATH_LENSES` across Unity `Assets/_Project/...`, Unreal `Content/...`, Godot `res://...`, and custom folder hierarchies (`vfx`, `particles`, `shaders`, `lighting`, `audio`, `music`, `sfx`, `ui`, `hud`, `art`, `sprites`, `models`, `textures`, `parallax`, `cutscenes`, `cinematics`, `animations`, `combat`, `levels`, `design/art`, `design/audio`, `.glb/.gltf/.gdshader/.hlsl/.shader/.wgsl`) while rejecting dot-prefixed hidden dirs, parent escapes, and external absolute paths.
  - Emits session-deduped `[AGS Persona]` reminders proactively in `PreToolUse` (sharing SQLite/JSON seen state with `PostToolUse` and honoring OpenCode `deferRules`), adds lightweight `UserPromptSubmit` (`[AGS Route]` on medium/high confidence) registered in Claude `.claude/settings.json` and OpenCode `ags-hooks.ts` (`chat.message` + `ctx.chat.hook("message")`), and fixes UTF-8 `sys.stdin` decoding under `PYTHONUTF8=0` on Windows.
- **Automated Craft Diagnostics (`ags/_media_codecs.py`, `ags/media.py`, `tests/test_media_craft.py`)**:
  - Extends `ags media check sprite` with `analyze_sprite_continuity`: computes per-frame opaque coverage, centroids, adjacent normalized silhouette/pixel diffs, jump ratios (33rd-percentile baseline resilient to 3–5 frame pops), and loop-seam deltas on multi-frame sheets (`cols * rows > 1`), emitting `metrics.continuity` and advisory `WARN` codes `SPRITE_BLANK_FRAME`, `SPRITE_CONTINUITY_POP`, and `SPRITE_LOOP_SEAM_SNAP` (burst-exempt when `allow_burst=True`).
  - Extends `ags media check audio` with pure-stdlib radix-2 1024-pt Tukey-windowed FFT (`analyze_audio_spectral_craft`, phase-inversion-safe channel selection, `< 5ms` on 5s stereo WAVs) reporting `metrics.spectral_craft` (`sub_pct`, `mid_pct`, `high_pct`, `crest_factor_db`, `tonal_dominance`, `spectral_flatness`) and emitting `AUDIO_THIN_PURE_TONE` strictly for non-loop combat/impact SFX matching flat pure-sine profiles without false-warning UI, music, or the 14 `synth-sfx` presets.
- **18-Pillar Creativity & Craft Mastery Playbooks (`core/skills/{ags-ideate,ags-art-ux,ags-vfx,ags-gdd,ags-world,ags-audio}/references/*.md`)**:
  - **Visual, 2D/3D, Depth, Lighting, Shaders, VFX & UI**: Upgrades `brainstorm.md` and `vertical-slice.md` (Sensory-First hierarchy, Ueda Subtraction, Yoko Taro backwards scriptwriting, Miyazaki *Ma*, Murch Rule of Six); `art-bible.md` (Gurney Gamut Masking, *Framed Ink*, Mullins Edge Control, *Journey* Color Script, *Firewatch* fog banding, *Inside* restraint, 60-30-10 & rest areas); `asset-2d-pipeline.md` (*Dead Cells* 3-pass `PLTE`/LUT + `_n`/`_g`, *Hades* 3D-to-2D ink-painted, hue-shifted ramps, 25% silhouette, Cooper 5 Fundamentals, Asymmetric Anticipation, smears/arcs, loop continuity); `asset-3d-pipeline.md` (*TF2*, *Overwatch*, *Arcane*, *Guilty Gear Xrd* normals/vertex colors); `ui-craft-and-typography.md` (*Persona 5* kinetic choreography, *Dead Space* diegetic taxonomy, Don Norman affordances, Ueda HUD subtraction); `lighting-and-color-script.md` (Deakins motivated light/negative fill, Naughty Dog Invisible Hand/Key-Fill-Rim/Bounce GI, Fowkes *Notan*/colored shadows); appends 4-engine Shader Recipes 12–14 (Colored-Shadow Ramp + AO-as-Shadow-Nudge, *Dead Cells* 2D Multi-Pass, *Firewatch/Ori* Atmospheric Depth Fog across Godot/Unity/Unreal/WGSL); upgrades `juice-timing-matrix.md` (Swink, Vlambeer, Sakurai Hitstop Symphony, Edgar Wright sync, Riot/Diablo 5-layer VFX & Alpha Erosion + Dark Alpha Backing); adds `core/skills/ags-world/references/parallax-and-depth.md` (7-plane depth stack, aerial perspective, Kurosawa weather, Villeneuve scale, pixel-perfect snap); upgrades `design-system.md` (Boss choreography & Hitchcock suspense vs surprise), `camera-and-cutscenes.md` (Murch, Sixel, Spielberg, Kon, Kurosawa, Kojima vista needle-drop, living micro-acting), `level-metrics-and-ftue.md` (Hayashida Kishotenketsu, Miyamoto 1-1 FTUE, Valve/Disney Weenies, Hidetaka Miyazaki architecture, *Spelunky* hybrid PCG), and `narrative-voice-craft.md` (Kasavin *Hades* priority queue, Yoko Taro backwards architecture, subtext economy).
  - **Audio Craft**: Upgrades `adaptive-music-and-dsp.md` (5-layer orchestration, register separation & `200-500 Hz` mud hygiene, leitmotif metamorphosis, *Ma* silence release, Kojima needle-drops), `sound-bible-and-middleware.md` (3-layer living ambient soundscapes, EA DICE Frostbite HDR Audio sliding loudness window, Frequency Pocket Mixing), and `sfx-synthesis-and-mastering.md` (bounding `synth-sfx` to placeholder/retro/UI, Akash Thakkar 4-Zone Phase-Aligned Combat Impact Matrix, combo escalation).
- **Rules, Codified Taste Gates & Creative Personas (`core/rules/{AGENTS,vfx-particles,animation-3cs,audio-code}.md`, `core/gates/{vc-visual-qa,lf-lookdev-juice,au-sound-bible}.md`, `core/agents/{core,lenses}/*.md`)**:
  - Embeds Sensory-First Hierarchy, Bounded 1–2 Pass Evaluator-Optimizer critique (`Generator != Critic`), and `route --brief` / `brief` in `AGENTS.md` (`80 < 110` lines), upgrades VFX/animation/audio glob rules (`<= 45` lines), hardens `vc-visual-qa.md`, `lf-lookdev-juice.md`, and `au-sound-bible.md` into codified taste rubrics, and upgrades 4 core roles (`<= 2500 B`) and 6 lens roles (`<= 3000 B`) within all byte and line budgets.
- **Release Parity & Build Sync (`ags/__init__.py`, `pyproject.toml`, `ags/adapters/common.py`, `plugin.json`, `.codex-plugin/plugin.json`, `skills/`, `README.md`, `docs/MIGRATION.md`, `docs/PARITY-LEDGER.md`, `docs/assets/hero-{dark,light}.svg`, `core/templates/project.yaml`, `core/skills/ags-start/references/onboard-flow.md`)**:
  - Updates `_archive_inventory` for `parallax-and-depth.md`, synchronizes all package/plugin/template/doc manifests and compiled `skills/` to `4.5.0`, and keeps standalone `.ags/cli.py` within the `< 240 KB` (`245,760 B`) budget.

---

## [4.4.2] — 2026-12-16

**Agents Game Studio v4.4.2** is a follow-up pre-5.x hardening patch closing path-normalization tamper bypasses, `media-receipt.json` verdict contradictions, Python 3.10 TOML edge cases, sprite anchor root binding, studio check edge cases, and `ags/media.py` line-budget headroom.

### Fixed & Hardened

- **Shell tamper & story media gate (`ags/hooks.py`)**:
  - Normalizes redundant slashes (`//`), `/./`, and non-dot `<seg>/../` segments before matching `.ags/state` and `.ags/state/simulations/**` tamper rules in `_check_shell_receipt_tamper`, blocking bypasses such as `echo "{}" > .ags/state/./simulations/economy/latest.json`, `rm -rf .ags//state`, and inline-script double-slash writes while preserving `hotfix.lock` and read-only viewers.
  - Enforces exact `media_verdict(checks) == verdict` parity in `_story_media`, rejecting forged `PASS`/`WARN` verdict mismatches in addition to `NOT_ASSESSED` mismatches.
- **Media QA & budget headroom (`ags/_media_codecs.py`, `ags/media.py`)**:
  - Binds relative `--anchor` paths strictly to explicit `root` in `load_anchor_frame_stats` so missing project anchors never fall back to `Path.cwd()`.
  - Tightens `check_media_all` `evidence_pngs` recording to `PASS`/`WARN` checks consistently and extracts `finalize_media_receipt` to `ags/_media_codecs.py`, reclaiming headroom in `ags/media.py` (`635 <= 650` lines).
- **Python 3.10 TOML fallbacks (`ags/checks.py`, `ags/doctor.py`, `ags/init_cmd.py`)**:
  - Replaces integer nesting depth with a delimiter stack in `_validate_toml_fallback` (rejecting mismatched `[1, 2}` / multiline `{\n x = 1\n]`), supports 4- and 5-quote multiline closers (`"""...""""`, `'''...''''`), and finds assignment `=` outside quoted keys (`"a=b" = [1, 2]`).
  - Strips inline `#` comments on TOML `[section]` headers in `_parse_simple_toml_sections` and supports inline tables (`env = { ... }`), underscored numeric literals (`30_000`), and tight `#` comments in `_parse_toml_mcp_section_fallback`.
- **Studio checks & engine bridge (`ags/studio_checks.py`, `ags/bridge.py`)**:
  - Fails with `ASSET_PROVENANCE` when a data row in a `Provenance` table omits the `Provenance` column cell, and enforces active `.ags/state/string-freeze.sha256` checks even when all locale files have been deleted (`L10N_FREEZE_BREACH` / `L10N_FREEZE_INVALID`).
  - Propagates configured `bridge.port` into Bevy and Web `bridge install` notes consistently with Godot, Unity, and Unreal.

---

## [4.4.1] — 2026-12-16

**Agents Game Studio v4.4.1** is a pre-5.x hardening release resolving edge cases across story closure gates, media QA & atomic receipts, shell tamper protection, simulation input validation, cross-platform UTF-8 subprocess handling, Python 3.10 TOML fallbacks, and offline sync parity.

### Fixed & Hardened

- **Story media gate & receipt parity (`ags/hooks.py`, `ags/config.py`, `ags/doctor.py`, `core/skills/ags-verify/references/story-done.md`)**:
  - Allows visual/UI/asset stories with passing story PNGs to close when unrelated project media (such as `.ogg` without `ffmpeg`) yields a project-wide `NOT_ASSESSED` verdict, while still blocking audio stories that lack a `PASS`/`WARN` audio check and rejecting forged or invalidated receipts.
  - Exposes `run_id` in `preflight()["receipt"]`, aligns the `story-done.md` `Story Review:` example to `"<receipt run_id>"`, filters commented/fenced story metadata via `_visible_story_text()` in `_preflight_story()`, and validates `isinstance(..., dict)` for `receipt.json` and `media-receipt.json` across `preflight`, `hook_session_start`, and `run_doctor`.
- **Shell tamper protection (`ags/hooks.py`)**: Blocks direct shell writes, moves, and `cd`-scoped deletions targeting `.ags/state/simulations/**` and `.ags/state/sim-receipt.lock` while preserving explicit non-receipt lock commands (`hotfix.lock`, `string-freeze.sha256`).
- **Media QA & workshop hardening (`ags/media.py`, `ags/_media_codecs.py`, `ags/media_workshop.py`, `ags/mcp.py`)**:
  - Scopes `check_font` `_SKIP_DIRS` filtering to target-relative paths so projects under Windows `Temp/` or macOS `Library/` are scanned instead of skipped.
  - Adds atomic writes (`_atomic_write_bytes`) and pre/post `compute_media_hash` invalidation checks to `check_media_all`, accepts microsecond `bridge-capture-YYYYMMDD_HHMMSS_ffffff.png` filenames in `check_value`, fails cleanly on missing/corrupt/transparent `--anchor` PNGs in `check_sprite`, normalizes/validates `category` in `check_gltf` (and adds the enum to `MCP_TOOLS`), and keeps `ags/media.py` (`650 <= 650` lines) and `ags/media_workshop.py` (`448 <= 450` lines) within line budgets.
- **Studio checks, validators & Python 3.10 compatibility (`ags/studio_checks.py`, `ags/validators.py`, `ags/checks.py`, `ags/doctor.py`, `ags/config.py`)**:
  - Parses Markdown tables individually in `run_check_assets` (validating only `Provenance` tables), deduplicates scanned asset paths case-insensitively on Windows, guards empty `.ags/state/string-freeze.sha256` hashes, and unifies base locale selection in `run_check_l10n`.
  - Enforces `encoding="utf-8", errors="replace"` across validator and workshop `subprocess.run` calls and catches `(OSError, subprocess.TimeoutExpired)` in `validate_love2d_defold`, `clean_sprite`, and `master_audio`.
  - Tracks bracket/brace nesting in `_validate_toml_fallback`, hardens Python 3.10 `_mcp_command` TOML fallback parsing, strips Godot `res://` prefixes in `project_coherence`, prefers explicit `root` over `cwd` in `gdd_structure_check`, and fixes doubled `''` apostrophe stepping in `_check_scalar_syntax`.
- **Simulation lab, MCP, adapters & bridge (`ags/sim.py`, `ags/mcp.py`, `ags/init_cmd.py`, `ags/adapters/*`, `ags/roles.py`, `ags/bridge.py`)**:
  - Validates list-of-object and mapping inputs across all 6 simulation engines and `_has_sim_input`, supports the `soft_pity` alias alongside `soft_pity_start`, and stops suppressing subsequent warnings in `_sim_economy` and `_sim_combat_ttk`.
  - Rejects non-integer/negative `Content-Length` headers in stdio MCP with JSON-RPC `-32700` and adds optional `input_file` support to `ags_simulate`.
  - Passes resolved `rigor` in `run_sync`, updates `manifest.json` (`mcp_enabled`, `genres`) and prunes unmodified removed stock genre files during offline sync, properly escapes `project_name` and `_yaml_quote` control characters, avoids redundant Python spawns in OpenCode's `experimental.chat.system.transform`, honors sessionless OpenCode `deferRules`, uses word-boundary matching for Godot specialist languages, and propagates configured `bridge.port` + Unity backslash escaping in bridge templates.
- **Documentation & metadata parity (`pyproject.toml`, `ags/build.py`, `plugin.json`, `.codex-plugin/plugin.json`, `README.md`, `docs/MIGRATION.md`, `docs/PARITY-LEDGER.md`, `core/rules/AGENTS.md`)**: Unifies 11-engine / 9-pack descriptions, updates Codex plugin author metadata to `BoyinGlasses`, documents `4.1.1`–`4.4.1` upgrades in `docs/MIGRATION.md`, and synchronizes all 10 release parity files to `4.4.1`.

---

## [4.4.0] — 2026-12-15

**Agents Game Studio v4.4.0** fixes a live behavioral gate-verdict formatting defect discovered during end-to-end verification and completes the v4.x hardening release series (`v4.1.0` through `v4.4.0`) across all 20 audit groups.

### Changed & Fixed

- **Unbracketed gate verdict templates (`core/agents/core/{visual-critic,art-ux-director,creative-director,producer,qa-lead,technical-director}.md`, `core/agents/lenses/{art-director,lead-programmer}.md`)**: Replaces literal `[GATE-ID]:` placeholders with unbracketed `<GATE-ID>:` templates and concrete examples (such as `VC-VISUAL-QA: REJECT`) so live harness runs emit parseable unbracketed line-1 gate headers instead of literal bracketed prefixes (`[VC-VISUAL-QA]: REJECT`). Confirmed on live Codex (`gpt-6.3-astra`, read-only) re-evaluation of `agents:core:visual-critic#case-2` while preserving the `2500 B` core-role budget (`visual-critic.md`: `2,491 B`).
- **Cohesion regression coverage (`tests/test_cohesion.py`)**: Adds `test_role_and_gate_verdict_templates_use_unbracketed_gate_ids` to reject bracketed `[<GATE-ID>]:` templates across all `core/agents/**/*.md` and `core/gates/*.md` specs and require the unbracketed `VC-VISUAL-QA: REJECT` example in `visual-critic.md`.
- **v4.4.0 release parity (`ags/__init__.py`, `pyproject.toml`, `plugin.json`, `.codex-plugin/plugin.json`, `README.md`, `docs/PARITY-LEDGER.md`, `docs/assets/hero-{dark,light}.svg`, `core/templates/project.yaml`, `core/skills/ags-start/references/onboard-flow.md`, `ags/adapters/common.py`)**: Synchronizes package, template, documentation, generated `skills/` (`142` files), and plugin manifests (`4` manifests) to `4.4.0`.

### Verification Scope Note

- End-to-end validation covers `12` engine targets (`11` engines + `none`), `5` harness surfaces (`codex`, `claude`, `opencode`, `antigravity`, `universal`), `525/525` role-routing matrix checks, `20/20` deterministic audit-group failure controls, and a playable Web vertical slice through build, receipt invalidation, rebuild, and independent review (`LP-CODE-REVIEW: APPROVE`, `VC-VISUAL-QA: APPROVE`; human playtest acceptance remains a separate manual step).
- On the primary harness (`codex`, `gpt-6.3-astra`), `12/647` original high-risk behavioral catalog cases were executed live (`12 PASS / 0 FAIL` after the `visual-critic.md` fix); the remaining `635/647` cases remain `NOT ASSESSED`, and uninvoked or absent editors (`godot`, `unreal`, `blender`, `Unity`) remain `NOT VERIFIED`. AGS records and verifies harness orchestration rather than acting as a universal agent scheduler.

---

## [4.3.1] — 2026-12-15

**Agents Game Studio v4.3.1** aligns story sizing, ADR acceptance, and release workflows, strengthens GDD/genre/engine reference contract checks, and repairs the evaluation catalog and role/skill rubric across all 26 skills and 84 roles.

### Added & Changed

- **Story sizing, ADR acceptance & release paths (`core/skills/ags-plan/references/create-stories.md`, `core/skills/ags-dev/references/story-readiness.md`, `core/skills/ags-architect/references/architecture-decision.md`, `core/skills/ags-team/references/team-release.md`, `core/skills/ags-release/references/day-one-patch.md`, `core/templates/story.md`)**: Aligns type-specific acceptance-criterion minimums across all seven story types at every `story_granularity`, previews eligible versus still-blocked stories before `adr accept` while preserving unresolved independent ADR dependencies, separates staging validation from post-release work with explicit rollback verification, and indexes final `CD-PLAYTEST` verdicts cleanly in `ags-ideate` (`SKILL.md`, `references/prototype.md`, `references/vertical-slice.md`) and `ags-art-ux` (`references/ux-design.md`, `references/ux-review.md`).
- **GDD content, genre extensions & engine reference parity (`ags/checks.py`, `ags/studio_checks.py`, `core/genres/*.md`, `core/engine-reference/*/VERSION.md`, `core/engine-reference/{godot,unity,unreal}/modules/serialization.md`, `core/templates/game-design-document.md`, `core/skills/ags-design-review/references/review-all-gdds.md`)**: Updates `gdd_structure_check` to require substantive section content beyond empty headings, bracketed prompts, template example rows, or bare `Quick reference` lines across all 12 genre cartridges (31 declared extensions); expands `review_scope` to include both direct dependencies and reverse consumer cross-references (preserving renamed or removed GDD paths via `git diff --no-renames`); keys `VERSION.md` entries by target engine (`Engine Version (<engine>)` / `UNPINNED`) with consistent version-series matching (including Unity `6.x` / `6000.x`) and UTF-8 subprocess decoding in `project_coherence`; and hardens `run_check_save_compat` to require positive integer `save_version` fixtures and adjacent `migrate_vN_to_vN+1` migrators (ignoring commented/string mentions and reporting `tier=STATIC_ONLY` / `Migration and reload: NOT EXECUTED.`).
- **Eval catalog & role/skill rubric repair (`tests/eval/catalog.yaml`, `tests/eval/quality-rubric.md`, `tests/eval/`, `core/skills/ags-skill-ops/references/skill-test.md`, `tests/test_cohesion.py`, `tests/test_engine_reference.py`, `tests/test_gdd_review.py`)**: Maps all 26 canonical skills and all 84 roles (`13` core, `33` engine, `38` lenses) to explicit, unique role test specs (adding 31 previously unmapped roles and isolating `art-director (lens)`), marks historical `last_*` metadata explicitly as non-evidence rather than stamping unrun passes, updates `quality-rubric.md` for two-key skill frontmatter, lens inheritance, and current verdict rankings, and adds automated contract tests covering eval catalog completeness, GDD content/review-scope rules, and engine/save-compat parity.

---

## [4.3.0] — 2026-12-15

**Agents Game Studio v4.3.0** introduces explicit active-set role routing across all nine team domains and isolates hook reminders and writer edit-path reservations per session.

### Added & Changed

- **Routing roster & active-set contract (`ags/roles.py`, `ags/config.py`, `core/skills/ags-team/{SKILL,CONTRACT}.md`)**: `resolve_skill_roles` resolves planned roles before mount checks and returns `primary`, `consult`, `required_review`, `phase_panel`, `engine`, `lenses`, `missing`, `roster` (`requested`, `active`, `skipped`, `required_review`), and `protocol`. Separates advisory consultations, required reviewers, primary writers, workflow phase panels, and engine language specialists (`engine.language`, `specialists.*`), keeps missing or invalid role mounts visible as `NOT ASSESSED` instead of silently shrinking voting panels, routes target paths separately from project roots in `ags preflight` and MCP `ags_preflight`, evaluates named project stories for sign-off requirements, distinguishes `platform.online` / `platform.player_data` from `platform.multiplayer` in release routing, and aligns `ags-team` playbooks across all nine domains with verbatim `Active set` / `Not spawned` / `Skipped checks` disclosure.
- **Session-scoped reminders & writer path ownership (`ags/hooks.py`, `ags/adapters/opencode.py`, `core/rules/agent-memory.md`)**: Scopes rule and persona reminder deduplication per project, harness, and session in `.ags/state/hook-sessions.sqlite3` (falling back to `.ags/state/session-rules-seen.json` when no session ID is supplied), preserves `session_id`, `task_id`, `story_id`, and `edited_paths` (including camelCase/ID spellings) across hook payloads via `HookScope`, reserves edit batches transactionally (`BEGIN IMMEDIATE`) in `PreToolUse` while rejecting conflicting writers across harnesses, retains claims across compaction and interrupted `Stop` (`"interrupted": true`) until the exact owner releases on `Stop`, extends shell tamper protection to `.ags/state/hook-sessions.sqlite3`, forwards session/task metadata across both OpenCode v1 (`server`) and v2 (`setup`) plugin APIs with `deferRules: true` delivery in `tool.execute.after`, and documents writer handoff and interruption recovery in `core/rules/agent-memory.md`.

---

## [4.2.1] — 2026-12-15

**Agents Game Studio v4.2.1** hardens media audio and viewport evidence validation, stages 3D workshop exports safely from the current source, and improves engine bridge, MCP, and doctor error fidelity.

### Changed & Fixed

- **Full-sample WAV & verified OGG audio QA (`ags/_media_codecs.py`, `ags/media.py`)**: Measures RMS across all frames and channels so left-only and right-only stereo channels report identical loudness, rejects truncated WAV chunks and incomplete frames, validates OggS page CRCs, page sequences, and Opus `pre_skip`, separates `probe_status` (`ffprobe`) from `decode_status` (`ffmpeg`), and reports `NOT_ASSESSED` honestly when external decoders are unavailable.
- **Alpha-weighted viewport evidence & staged 3D workshop exports (`ags/media.py`, `ags/media_workshop.py`, `ags/_workshop_exports.py`)**: Weights viewport focal contrast and bloom clipping by pixel alpha, records capture provenance without authenticating filenames, preserves path-scoped full-content backups in `design/assets/raw/`, stages Blender exports and LOD/turntable sidecars to temporary destinations with validation and rollback before publishing, and aborts if the source changes mid-export.
- **Bridge evidence fidelity, MCP tool errors & doctor readiness (`ags/bridge.py`, `ags/mcp.py`, `ags/doctor.py`)**: Enforces engine capability matrices and action-specific validators for metrics, scene trees, and decodable PNG screenshots, keeps editor and diagnostic captures out of runtime evidence paths, propagates failed `ags_bridge_call` probe results as MCP `isError: true`, and distinguishes enabled, registered, reachable, and ready states in `ags doctor` (including `--no-mcp` and preserved Claude hook configurations).

---

## [4.2.0] — 2026-12-15

**Agents Game Studio v4.2.0** strengthens the deterministic simulation lab, archives per-engine simulation evidence for phase gates, and switches standalone `.ags/cli.py` bundling to `bz2` level 9 compression.

### Added & Changed

- **State-space `graph-solver`**: Searches `(node, acquired_flags)` states with bounded `max_states` (`1..100000`), returns concrete shortest `goal_paths` and `goal_edge_paths`, and catches forked-key splits and irreversible softlocks with a `softlock_witness` instead of global fixed-point flags.
- **Per-outcome `combat-ttk` & mass-conserving `throughput`**: Computes expected DPS from per-outcome mitigated hit and critical damage, validates mass conservation and equilibrium convergence across shared inputs (reporting `target_deficits` and `resource_deficits` rather than clamping deficits into `PASS`), and flags missing, placeholder, or default specs with `sample_input: true` and `verdict: NOT_ASSESSED`.
- **Per-engine simulation receipt archive & gate preflight**: Archives runs under `.ags/state/simulations/<engine>/<run_id>/receipt.json` with `run_id`, `seed`, `input_hash`, and `source_spec` while keeping `.ags/state/sim-receipt.json` compatible. `ags preflight ags-gate` checks active genre `required_simulations` (`simulations.unmet`, `unresolved_genres`), serializes cross-process receipt publication, and rejects stale, partial, or sample runs.
- **YAML parser & standalone CLI budget**: Rejects duplicate YAML keys and misaligned mapping or sequence indentation in config and simulation specs, and compresses `.ags/cli.py` with standard-library `bz2` level 9 and Base85 to stay under the `240 KB` budget (requires Python 3.10+ with `bz2`).

---

## [4.1.1] — 2026-12-15

**Agents Game Studio v4.1.1** ties story approval and smoke reports to the build under review.

### Changed & Fixed

- `ags verify` gives each run a unique ID. Story Review v1 records the story, author, independent reviewers, verdicts and full evidence hashes. A new verification run requires a new review.
- Story hooks check proposed edits and the saved file. Player-facing and mixed stories require the game maker to play and accept the reviewed build.
- `ags check artifacts` distinguishes missing, empty, stale and failed evidence. Only qualifying files count toward a minimum. Manual checks stay open until someone performs them.
- Production and polish require a dated smoke report with build identity, test results, manual checks, save/load results and measured performance. A verification receipt alone cannot establish a smoke run.

After `ags sync`, rerun `python .ags/cli.py verify` and the applicable media checks before requesting approval for an open story. See `ags-verify` for the Story Review v1 format.

---

## [4.1.0] — 2026-12-15

**Agents Game Studio v4.1.0** preserves local project changes during upgrades and makes verification results easier to interpret.

### Changed & Fixed

- **Non-destructive sync** preserves local edits to managed files and honors an explicit `--engine none` when switching to an engine-agnostic project.
- **Scoped migrations** update the intended fields in `project.yaml` while preserving unrelated `version` keys and project settings.
- **Session checkpoints** stay in `production/session-state/active.md` when `ags check rotate-state` archives session notes.
- **Verification** detects inputs that change during `ags verify` and rejects stale results. Compile and test outcomes appear separately, so a successful build alone cannot imply that tests passed.
- **Godot signal checks** distinguish legacy Godot 3 `connect()` calls from valid Godot 4 calls that use a `Callable`.
- **Packaging parity** keeps the Python package, plugin manifests, project template, and generated onboarding skill at `4.1.0`.

---

## [4.0.1] — 2026-12-10

**Agents Game Studio v4.0.1**: Native Antigravity subagents, deterministic preflight persona routing, advisory domain-lens hooks, mandatory Persona Activation Protocol across all 26 skills, plus post-v4.0.0 CI/CD and multi-harness hardening.

### Added

- **Native Antigravity Subagents (`.agents/agents/*.md`)**: `ags init` and `ags sync` now export core and selected engine roles as native Antigravity custom subagents with manifest-tracked preservation of user edits, stale engine-role pruning, and `ags doctor` frontmatter validation.
- **Deterministic Preflight Persona Routing (`ags/roles.py`)**: Embedded a pure-stdlib skill-to-persona and path-to-lens registry into `python .ags/cli.py preflight <skill> [target]`, returning compact `roles.primary`, `roles.review`, `roles.engine`, and `roles.lenses` metadata (including all 9 `ags-team` sub-modes).
- **Deduped Advisory Domain-Lens Hints (`ags/hooks.py`)**: `PostToolUse` emits one-line, session-deduped advisory `[AGS Persona]` hints pointing to matching `.ags/roles/<lens>.md` specialists when editing shaders, VFX, audio, UI, AI, networking, or other domain paths (never blocking).
- **Mandatory Persona Activation Protocol (`core/rules/AGENTS.md` & all 26 `ags-*` skills)**: Standardized startup persona loading from `preflight.roles`, single-line `Active Persona(s): ...` disclosure, and native harness subagent delegation for read-only review/gate roles.
- **Cross-OS CI/CD & Plugin Branding**: Added GitHub Actions matrix CI/release workflows (`ci.yml`, `release.yml`, `dependabot.yml`), `scripts/ci_check.py` parity/wheel-smoke/OpenCode v2 probes, and the isometric A-G-S prism logo synced across `plugin.json` and `.codex-plugin/plugin.json`.

### Changed & Fixed

- **Multi-Harness Sync & Validator Hardening**: Added transactional rollback and legacy-edit protection for `ags sync` (`.ags/manifest.json`, `opencode.json`, `.codex/config.toml`, `.mcp.json`), Unity `spriteMode: 1` metadata + empty-transparent sprite checks in `ags media check sprite`, and repository hygiene cleanup.

---

## [4.0.0] — 2026-12-06

**Agents Game Studio v4.0 ("Creativity Update")**: End-to-end creative game studio OS across all 5 layers (Skills + Tools + Hooks + MCP + Personas) for both 2D and 3D games — eliminating greybox placeholders, asset style drift, SaaS-slop UI, `NaN` shaders, hitstop deadlocks, and author self-grading while maintaining zero runtime PyPI dependencies (`dependencies = []`).

### Added

- **2 New Canonical Creative Skills (`24 -> 26`) & 3 New Contracts (`10 -> 13`)**:
  - `ags-vfx` (`SKILL.md`, `CONTRACT.md`, `lighting-and-color-script.md`, `shader-recipes.md`, `juice-timing-matrix.md`): 2D sRGB vs 3D HDR lighting & biome color scripts, 11 branchless `NaN`-safe multi-engine shader blueprints, particle/overdraw budgets, kinesthetic 3Cs (coyote, buffer, asymmetric jump gravity, corner nudge), Local Entity Hitstop law, and 6-channel synchronized Juice Matrix.
  - `ags-world` (`SKILL.md`, `CONTRACT.md`, `camera-and-cutscenes.md`, `level-metrics-and-ftue.md`, `narrative-voice-craft.md`): anti-whip look-ahead & ground-latch Y cameras, zero-softlock Cutscene Sandbox Contract, `hero = 1u` Spatial Metric Kit, 3-tier landmarks, Kishotenketsu 6-beat pacing, zero-modal FTUE, character voice matrices, and Anti-AI-Cliché Lexicon.
  - Added `core/skills/ags-art-ux/CONTRACT.md`, upgraded `ags-art-ux` (`style-lock`, `asset-produce`, `asset-2d-pipeline.md`, `asset-3d-pipeline.md`, `ui-craft-and-typography.md`), and upgraded `ags-audio` (`produce-sfx`, `sfx-synthesis-and-mastering.md`).
- **Pure-Stdlib Media QA (`ags/media.py <= 650L`) & Hybrid Workshop (`ags/media_workshop.py <= 450L`)**:
  - `ags media check <sprite|value|gltf|audio|font|shader|all>`: 3-band sprite color/scale/pivot/mixel/CIE Lab $\Delta E_{76}$ drift, 3x3 Rule-of-Thirds grayscale squint & `#4D4D4D`/`#314D79` clear-color void check, column-major `.glb`/`.gltf` world-AABB & 4K texture cap inspection, Linear PBR data-map verification, C-speed `array` PCM + `32`-bit `IEEE_FLOAT` WAV & `.ogg` analyzer, property-scoped font scanner, and `NaN`-safe shader validator emitting `.ags/state/media-receipt.json` (`< 25ms` two-speed `media_hash`).
  - `ags media synth-sfx` (14 zero-dep procedural SFX presets with 4-segment studio naming), `svg-icon`, `contact-sheet`, plus auto-detected optional local post-processing (`clean-sprite`, split-duration `master-audio`, Blender 3.6/4.x UV-preserving `clean-3d`) returning honest `TOOL_MISSING` when absent.
- **Independent Read-Only Visual Critique & Creative Governance**:
  - Added strictly `read-only` core persona `visual-critic` (`12 -> 13` core roles: `6 RO / 7 WW`), 2 domain lenses (`lighting-artist`, `asset-pipeline-artist`, `36 -> 38` lenses with bidirectional sync), 3 director gates (`VC-VISUAL-QA`, `LF-LOOKDEV-JUICE`, `LD-LEVEL-FLOW`, `35 -> 38` gates), 2 hybrid rules (`lighting-postprocess.md`, `ui-typography-motion.md`, `20 -> 22` rules), and 4 templates (`style-bible-template.md` using `style_bible_version: 1`, `lookdev-shader-spec.md`, `juice-matrix.md`, `cutscene-shotlist.md`, `42 -> 46` templates, 0 orphans).
- **Schema v3, Creativity Check, 2 New MCP Tools (`6 -> 8`) & Compressed Bundle**:
  - `schema_version: 3` (`creative.dimension`, `creative.style_bible`, tri-state `creative.strict_visual_gate`, `testing.strict.{asset,audio}`) with CLI-only `ags check migrate-v3` and `ags check creativity`.
  - Added `ags_media_check` (single-target `write_receipt=False` anti-spoof lock) and `ags_media_process` to `ags mcp`, plus `"creative_workshop"` reporting in `ags doctor`.
  - Compressed standalone `.ags/cli.py` bundler via `zlib + base85` (`< 240 KB`).

### Changed & Fixed

- **Zero Self-Grading Gate Reassignment**: Moved `AD-VISUAL`, `UX-FLOW`, and `AD-PHASE-GATE` (including `ags-gate` 4-director panel and `core/gates/INDEX.md` Parallel Gate Protocol) from `workspace-write` `art-ux-director` to strictly `read-only` `visual-critic`.
- **4-Branch Story Taxonomy & Anti-Forgery Hooks (`ags/hooks.py`)**: Added `Asset | Audio` story types across `story.md`, `test-evidence.md`, `test-plan.md`, `ags-plan`, `ags-qa`, `ags-dev`, `ags-verify`, `ags-arch-review`, `ags-team`, and `ql-story-ready.md`; hardened `hook_pre_edit` and `hook_pre_command` to block direct/shell/MCP tampering on `.ags/state/*receipt.json`; expanded `_VALIDATED_EDIT_EXTS` and MCP hook matchers; enforced backticked Markdown `Status` parsing and non-waivable `media-receipt.json` `FAIL` verdicts.
- **Repo Hygiene & Naming Fixes**: Fixed stale `[category]_[name]_[variant]_[size]` naming in `tech-artist.md` and `asset-audit.md`, added Unreal `Content/` official PascalCase naming + `.uasset`/`.umap` support in `ags check assets`, protected `.ttf`/`.otf`/`.woff2`/`.hdr`/`.exr`/`.ktx2` in `.gitattributes`, and fixed all 6 broken `.ags/templates/guidance/*` links in UX/HUD/pattern templates.

---

## [3.0.0] — 2026-12-05

**Agents Game Studio v3.0 ("Max-Out")**: Full-spectrum multi-genre, 11-engine, zero-dependency closed-loop game studio with deterministic simulation lab, pure-stdlib JSON-RPC 2.0 MCP server, opt-in live Engine Bridge, non-destructive manifest sync, and hardened pre-write/pre-commit hooks.

### Added

- **3 New Canonical Studio Skills (`21 -> 24`, `core/skills/`) + 10 Stateful `CONTRACT.md` Files (`<= 80` lines)**:
  - `ags-audio`: Sound Bible (`design/audio/sound-bible.md`), adaptive music state machines, spatial SFX & voice budgets, FMOD/Wwise/native bus hierarchies, VO recording sheets, and audio accessibility parity.
  - `ags-simulate`: Quantitative balance workflows wrapping `ags simulate` across 6 deterministic engines (`economy`, `combat-ttk`, `odds`, `idle-curve`, `graph-solver`, `throughput`) with `.ags/state/sim-receipt.json`.
  - `ags-gtm`: Steam/console/mobile store pages, capsule/trailer specs, TRC/XR/Lotcheck/Steam Deck certification readiness, IARC/ESRB/PEGI/privacy compliance, ethical monetization, and live-ops calendars.
- **12 Composable Genre Cartridges (`core/genres/*.md`, `--genre <slugs>`)**:
  - `fighting`, `rts-4x-sim`, `rhythm`, `shooter`, `open-world-survival`, `roguelike-arpg`, `racing-sports`, `puzzle-imsim`, `narrative-cozy`, `mobile-idle-gacha`, `coop-social-mmo`, `vr-spatial` (plus ergonomic aliases such as `fps`, `metroidvania`, `gacha`, `vn`, `vr`) with `system_type:`-scoped GDD extension checks.
- **6 New Tier-2 Engine Packs (`3 -> 11` engines total)**:
  - `web` (Phaser 3.87 / PixiJS 8 / Three.js r172), `bevy` (Bevy 0.15+ Rust ECS), `love2d` / `defold` (`love2d-defold`), `gamemaker` (GML 2024 LTS+), `custom` (C/C++20 + SDL3 / Raylib 5.5), and `roblox` / `uefn` (`ugc`), each with 3 specialists (`<= 2.5KB`), pinned reference docs, and static/compiler validators.
- **Pure-Stdlib Quantitative Simulation Lab (`ags/sim.py`)**:
  - Monte Carlo `economy`, `combat-ttk` EHP matrix, hypergeometric + Markov soft-pity/50-50 `odds`, `BigDouble(mantissa, exp)` `idle-curve` (`> 10^308` without overflow), lock-and-key/dead-end `graph-solver`, and factory `throughput` solver.
- **Pure-Stdlib JSON-RPC 2.0 MCP Server (`ags/mcp.py`, `ags mcp`, `--mcp`)**:
  - Exposes `ags_preflight`, `ags_verify`, `ags_check`, `ags_simulate`, `ags_doctor`, and `ags_bridge_call` over stdio (both `Content-Length:` and newline-delimited JSON-RPC).
- **Opt-In Live Engine Bridge (`ags/bridge.py`, `ags bridge <status|probe|install>`)**:
  - Localhost telemetry, scene-tree, and screenshot capture for Godot (`:6077`), Unity (`:6078`), Unreal Remote Control (`:30010`), Bevy BRP (`:15702`), and Web CDP (`:9222`), with honest `BRIDGE_OFFLINE` / `BRIDGE_HEADLESS_ONLY` fallbacks.
- **6 New Studio Checks (`8 -> 14`, `ags/studio_checks.py`)**:
  - `lfs`, `save-compat`, `l10n`, `assets` (naming + AI provenance), `compliance` (gacha odds, gambling, privacy, Steam AI disclosure), and `migrate-v2`.
- **11 New Domain Lenses (`25 -> 36`), 7 New Director Gates (`28 -> 35`), and 7 New Hybrid Rules (`13 -> 20`)**:
  - Enforced `<= 2.5KB` subagent cap, `<= 3.0KB` lens cap (`role_kind: lens`, zero `sandbox_mode` escalation, 100% bidirectional `core.lenses <-> lens.core_parents`), `<= 45`-line rules (`trigger: glob` in Antigravity, `paths:` in Claude, 1-time session injection in Codex/OpenCode), and zero orphaned gates or templates.

### Changed & Fixed

- **Two-Tier Honest Verification (`ags/checks.py`, `ags/hooks.py`)**: `receipt.json` now records `verification_tier: "FULL"` (when real engine CLI / compiler / `commands.test` passed) vs `"STATIC_ONLY"`; `rigor: full` enforces `FULL` on story closure unless an explicit `NOT VERIFIED` rationale is logged.
- **Non-Destructive Manifest Sync (`ags/adapters/common.py`, `ags/init_cmd.py`)**: `.ags/manifest.json` tracks managed SHA-256 hashes and harness files so `ags sync` never wipes user-created skills/subagents or local edits (`[PRESERVED LOCAL EDIT]`), with offline sync fallback when `core/` is absent.
- **Hardened Hooks & Config (`ags/hooks.py`, `ags/config.py`)**: Added multi-hunk `Edits`/`MultiEdit`/`apply_patch` post-patch reconstruction, `rigor: full` `code_root` Checkpoint #1 guard (with `prototypes/`, `tests/`, and `.ags/state/hotfix.lock` exemptions), `git status -uall` chained commit + Git-LFS `>5MB` blocker, ancestor `find_project_root()` traversal, and trailing-zero numeric float parsing (`16.50` -> `16.5`).
- **Tier-1 Engine Reference Accuracy (`core/engine-reference/`)**: Fixed Unreal 5.7 `COND_InitialOnly` / `Server_RequestFire` authority / Mover 2.0 / Iris / MassEntity docs, Unity 6.3 `linearVelocity` / `Awaitable` / RenderGraph / uGUI & Shuriken non-deprecation docs, and added Godot 4.6 `modules/serialization.md` + `PLUGINS.md`.

---

## [2.0.0] — 2026-11-24

**Agents Game Studio v2.0**: Multi-harness Closed-Loop Harness with 1 canonical core, 4 harness adapters + universal standard, pure-Python 3.10+ stdlib runtime, consolidated 21-skill pipeline, single-engine isolation, and anti-hallucination verification receipts.

### Added

- **Pure-Python 3.10+ Stdlib Runtime (`ags/`, `ags_cli.py`, `pyproject.toml`)**:
  - `ags init` and `ags sync` assemble clean game projects from `core/` and bundle a standalone, zero-dependency `.ags/cli.py`.
  - `ags config` / `ags preflight <skill>` implements a pure-Python YAML parser and precedence resolver (`project.local.yaml` -> `project.yaml` -> legacy `.txt` -> `modes.rigor` expansion with `jam`/`indie`/`studio` aliases -> `workflow_overrides.system_overrides` -> defaults), uniformly treating `null` and `""` as unset.
  - `ags verify` performs universal JSON/YAML/TOML syntax checks plus engine-aware static validators (Godot 4 legacy Godot 3 syntax & broken `ext_resource` detection, Unity missing/orphaned `.meta` & `Update()` anti-patterns, Unreal `.generated.h` include ordering, and optional engine CLI checks) and emits `.ags/state/receipt.json` stamped with `tree_hash`.
  - `ags doctor` checks enabled harness configs, tests live hook execution, probes engine CLIs, and flags duplicate/legacy `ccgs-*` skill installs.
  - `ags build [--check]` compiles `core/skills/` -> root `skills/`, generates plugin-root `hooks.json`, and keeps `plugin.json`, `.codex-plugin/plugin.json`, and `.agents/plugins/marketplace.json` synchronized at `agents-game-studio` `2.0.0`.
- **4 Harness Adapters + Universal Standard (`ags/adapters/`)**:
  - **Codex**: `.codex/config.toml` (`multi_agent = true`), `.codex/agents/*.toml` (multiline instructions, `sandbox_mode`, `model_reasoning_effort`), and `.codex/hooks.json` (`hookSpecificOutput` snake_case protocol).
  - **Antigravity**: `.agents/hooks.json` (camelCase protojson `SessionStart`, `PreToolUse`, `PostToolUse`, `Stop`) and `.agents/rules/ags-rules.md`.
  - **OpenCode**: `opencode.json`, `.opencode/agents/*.md`, and `.opencode/plugins/ags-hooks.ts`.
  - **Claude Code**: `CLAUDE.md` (`@AGENTS.md`), `.claude/agents/*.md`, and `.claude/settings.json` (exit code `2` block protocol).
  - **Universal**: Standard `AGENTS.md` + `.agents/skills/` + `.ags/` layout.
- **5 Unified Lifecycle Hooks (`ags/hooks.py`)**: `session_start` (O(1) <=12-line Dynamic Compass), `pre_command`, `post_edit`, `story_gate` (anti-hallucination guard requiring matching receipt tree hash or explicit `NOT VERIFIED` rationale before `Status: Complete`), and `checkpoint_sync` (compaction survival + content-hash guarded session log archival).
- **New Canonical Core Roles**: Added `scout` (`read-only`, `low` effort) for fast codebase/doc reconnaissance and `code-reviewer` (`read-only`, `high` effort) for Game-Native code reviews; consolidated visual/UX/accessibility under `art-ux-director`.
- **Repo-Only Eval & Cohesion Suite (`tests/`)**: Added unit tests (`test_config.py`, `test_checks.py`, `test_hooks.py`, `test_adapters.py`, `test_cohesion.py`) and migrated behavioral specs + updated `quality-rubric.md` & `catalog.yaml` into `tests/eval/` (excluded from `ags init` game project scaffolds).
- **Architecture, Parity & Migration Documentation (`docs/`)**: Added [`docs/architecture/ags-v2-architecture.md`](docs/architecture/ags-v2-architecture.md), [`docs/PARITY-LEDGER.md`](docs/PARITY-LEDGER.md), and [`docs/MIGRATION.md`](docs/MIGRATION.md).

### Changed

- **75 -> 21 Canonical Skills (`core/skills/ags-*/`)**: Consolidated all 75 `ccgs-*` workflows into 21 intent-scoped skills (`<= 220` lines each in `SKILL.md`, with standardized `## Contract`, `## Preflight`, `## Phases`, and `## Gate & Verdict` sections and sub-mode playbooks preserved under `references/*.md`).
- **49 Roles -> 12 Core + 3x5 Engine Packs + 25 Domain Lenses (`core/agents/`)**:
  - Single-engine isolation on `ags init` installs only the selected engine's 5 specialists and `docs/engine-reference/<engine>/`.
  - Enforced `sandbox_mode: read-only` on all 5 reviewer roles (`scout`, `creative-director`, `technical-director`, `qa-lead`, `code-reviewer`) and fixed the upstream `qa-lead` gameplay-coder prompt contradiction and engine specialist `"Must NOT implement features directly"` contradiction.
- **8 Bash Scripts -> Pure-Python `ags/checks.py`**: Ported `adr-dep-graph`, `gdd-structure-check`, `artifact-check` (via `core/workflow-catalog.yaml`), `project-coherence`, `review-receipts`, `review-scope`, `rotate-session-state`, and `migrate-v1-config` into Windows/POSIX-portable Python with zero Git Bash dependency.
- **Story Checkpoint Harness & Game-Native Rubric**: Replaced per-file `"May I write"` prompts and Java-style `40-line`/`cyclomatic <= 10`/mandatory-DI rules with two-checkpoint story execution, Playtest & Game Feel Tuning Cards for Player-facing stories, and engine-idiomatic rubrics across `src/`, `Assets/`, and `Source/`.
- **Honest `NOT ASSESSED` / `NOT VERIFIED` Ranking**: Standardized `FAIL / BLOCKED > NOT ASSESSED > PASS` across skills, gates, templates, and eval rubrics so missing artifacts or skipped checks never silently report `PASS`.

### Removed

- Legacy `skills/ccgs-*` 75-directory layout, `assets/template/` monolithic bundle, `.claude/hooks/*.sh`, `.claude/scripts/*.sh`, `.codex/hooks/bridge.py`, `yaml-helper.sh`, and legacy `tests/smoke_port.py`.

---

## [0.1.0 / Upstream v1.1.0] — 2026-09-23

- **Codex Port (`codex-game-studio`)**: Initial adaptation of Donchitos' `Claude-Code-Game-Studios` v1.1.0 (`d056997`) mapping 74 workflows to `$ccgs-*`, 49 agents to `.codex/agents/*.toml`, and `.claude/hooks/*.sh` through `.codex/hooks/bridge.py`.
- **Upstream CCGS v1.1.0**: Introduced `project.yaml`, `project.local.yaml`, `modes.rigor` (`minimal`/`standard`/`full`), per-system `workflow_overrides`, `artifact-check.sh`, `adr-dep-graph.sh`, `review-receipts.sh`, `migrate-v1-config.sh`, and the Story Checkpoint Harness design spec.
