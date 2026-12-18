# Agents Game Studio v5.0.0 — Architectural Blueprint & Readiness Gates

**Status**: Pre-v5 LTS Baseline (`v4.6.1` is the long-term support release of AGS v4, `schema_version: 3`)  
**Target**: AGS `v5.0.0` (breaking architectural modernization — no further feature growth crammed into the v4 single-file bundle)

---

## 1. Why `v4.6.1` Freezes the v4 Architecture

AGS `v4.6.1` completes the v4 hardening cycle: deterministic bilingual routing (`ags route`), compact Role + Creative DNA briefs (`ags brief`, slim `preflight --brief`), 10-tool stdio MCP, 7 unified hooks with warm `.pyc` caching (`< 150 ms` warm Windows `UserPromptSubmit`), 9 hardened engine validators, pure-stdlib media QA + hybrid workshop, 6 quantitative simulation engines, and 47 templates across 26 canonical skills.

Further capability growth inside v4 now collides with structural constraints inherited from the single-file standalone bundler:

1. **Bundle ceiling exhaustion**: Even after excluding `ags/build.py`, framing the payload, and compacting comments/docstrings at bundle time, `.ags/cli.py` sits at ~`233.8 KiB` (`239,432 B`, above `230 KiB`) against the `240 KiB` (`245,760 B`) cap. Adding real PlayMode bridges, structured contract schemas, or richer engine diagnostics cannot live inside a single base85-encoded file without trading away clarity or features.
2. **Oversized runtime monoliths (`15 / 24` modules `> 450` lines)**: `ags/hooks.py` (`2,853 L`), `ags/checks.py` (`2,851 L`), `ags/roles.py` (`2,063 L`), `ags/config.py` (`1,624 L`), `ags/_media_codecs.py` (`1,526 L`), `ags/sim.py` (`1,323 L`), `ags/adapters/common.py` (`1,206 L`), `ags/validators.py` (`1,175 L`), `ags/studio_checks.py` (`951 L`), and `ags/init_cmd.py` (`944 L`) (plus five `547–716 L` modules) couple unrelated responsibilities such as YAML/TOML fallbacks, hook schema adapters, receipt locks, codec decoders, and validator scanners.
3. **Prose-coupled contracts & manual evals**: Skill contracts (`CONTRACT.md`) and behavioral eval specs (`tests/eval/`) are still human-readable Markdown rather than machine-validated schemas and executable regression harnesses.

`v4.6.1` therefore locks in a clean, stable **pre-v5 LTS** surface while `v5.0.0` executes the six architectural shifts below.

---

## 2. Core v5.0.0 Architectural Shifts

### 2.1 Retire the 240 KiB Single-File Bundle -> Thin Shim + Package-First Runtime

- **Target design**: Replace the self-extracting `240 KiB` `.ags/cli.py` payload with a **`< 4 KiB` thin project shim** (`.ags/cli.py`) that resolves the version-pinned `agents-game-studio` package from:
  1. Project-local venv / `.ags/venv` (or `uvx` / `pipx` isolated tool cache pinned to `project.yaml`'s `framework.version`),
  2. Active Python environment (`import ags`),
  3. Explicit `AGS_HOME` / checkout fallback with actionable install instructions when missing.
- **Why `.pyz` (`zipapp`) was rejected by benchmark**:
  - **Startup & I/O regression**: Python `zipimport` decompresses entries on demand without leveraging standard filesystem `__pycache__/*.pyc` bytecode layout as cleanly as an installed package; cold/warm hook latency on Windows underperforms an installed package with native `.pyc` files.
  - **Repository hygiene**: Committing a binary `.ags/cli.pyz` into every game repository pollutes git history with un-diffable binary blobs on every `ags sync` (and triggers Git LFS/binary diff friction), whereas a `< 4 KiB` readable Python shim keeps game repos clean and reviewable.
  - **Dependency & modularity freedom**: Package-first execution lets `ags` split into clean subpackages and load only the exact module each hook event needs without custom `MetaPathFinder` machinery.
- **Measured Windows `< 80 ms` Gate #1 constraint**: Benchmarks show a thin shim wrapper alone takes `~101 ms` on Windows due to Python startup overhead plus `runpy` dispatch and eager top-level imports. Hitting the `< 80 ms` warm Windows hook target requires dropping the `runpy` wrapper (dispatching directly into a minimal `ags/hooks/dispatch.py` entry point) and isolating `dataclasses`, `inspect`, `subprocess`, and eager module-level regex compilation out of the `ags/hooks/` hot path.

### 2.2 Split Oversized Runtime Monoliths (`<= 450` Lines/Module)

Once single-file bundling pressure is removed, decompose all oversized modules (`15 / 24` currently `> 450` lines) into focused subpackages with explicit boundaries and a uniform `<= 450`-line file budget:

| v4 Monolith | Current Size & Responsibility Burden | v5 Target Package Layout |
|---|---|---|
| `ags/hooks.py` (`2,853 L`, ~124 KB) | 4 harness payload adapters, session SQLite lock/dedupe, tamper guard, story gate, pre/post edit buffers, prompt routing | `ags/hooks/` (`dispatch.py`, `session.py`, `story_gate.py`, `tamper.py`, `edit_guard.py`, `schemas/{claude,codex,antigravity,opencode}.py`) |
| `ags/checks.py` (`2,851 L`, ~126 KB) | Verification orchestration, 11-engine runner, coherence, GDD, ADR graph, review-scope, TOML fallback, migrations | `ags/verify/` (`runner.py`, `receipt.py`, `coherence.py`, `gdd.py`, `adr.py`, `migrations.py`) |
| `ags/roles.py` (`2,063 L`, ~97 KB) | Role resolution, roster graph, bilingual EN/VI router, Creative DNA extraction, brief compiler | `ags/roles/` (`registry.py`, `router.py`, `brief.py`, `dna.py`) |
| `ags/config.py` (`1,624 L`, ~59 KB) | Pure-Python YAML parser, `schema_version: 1–3` migration/normalization, genre/cert resolvers, preflight assembly | `ags/config/` (`yaml_parser.py`, `schema.py`, `resolve.py`, `preflight.py`) |
| `ags/_media_codecs.py` (`1,526 L`, ~67 KB) | PNG/WAV/TTF/GLB binary decoders, continuity metrics, 1024-pt FFT, sprite classifiers | `ags/media/` (`png.py`, `wav.py`, `fft.py`, `sprite.py`, `gltf.py`, `font.py`, `receipt.py`) |
| `ags/sim.py` (`1,323 L`, ~58 KB) | 6 simulation engines, spec loader, receipt persistence, cross-platform file locks | `ags/sim/` (`economy.py`, `combat.py`, `odds.py`, `idle.py`, `graph.py`, `throughput.py`, `receipt.py`) |
| `ags/adapters/common.py` (`1,206 L`, ~44 KB) | Standalone bundler, manifest sync, core archive inventory, hook command builders, default templates | `ags/adapters/` (`shim.py`, `manifest.py`, `inventory.py`, `templates.py`, `roles.py`) |
| `ags/validators.py` (`1,175 L`, ~49 KB) | Comment/string-stripped static scanners and compiler runners across 9 engine packs | `ags/validators/` (`common.py`, `tier1_{godot,unity,unreal}.py`, `tier2.py`) |
| `ags/studio_checks.py` (`951 L`, ~43 KB) | LFS, save-compat, l10n, assets, creativity, compliance, and schema v2/v3 checks | `ags/studio_checks/` (`creativity.py`, `assets_l10n.py`, `compliance_lfs.py`, `migrations.py`) |
| `ags/init_cmd.py` (`944 L`, ~37 KB) | Interactive/non-interactive scaffolding, off-target staged sync, rollback, offline sync | `ags/workspace/` (`init.py`, `sync.py`, `stage.py`) |

Remaining modules above `450` lines (`ags/__main__.py` `716 L`, `ags/doctor.py` `671 L`, `ags/media.py` `639 L`, `ags/bridge.py` `591 L`, `ags/mcp.py` `547 L`) will likewise be trimmed or split under the same `<= 450`-line budget.

### 2.3 Remove Legacy CCGS v1 Compatibility & Adopt Python `>= 3.11`

- **Retire CCGS v1 migration & mirror paths**: Remove `ags check migrate-v1`, legacy `.claude/docs/` / `production/stage.txt` fallback mirrors, and `schema_version: 1` compat branches. Projects still on CCGS v1.x upgrade through `v4.6.1` LTS first (`v1 -> v4.6.1 -> v5.0.0`).
- **Python `>= 3.11` baseline (recommended)**: Python 3.10 reaches upstream EOL in October 2026. Moving `requires-python = ">=3.11"` deletes four bespoke fallback TOML parsers across `ags/checks.py`, `ags/doctor.py`, `ags/init_cmd.py`, `scripts/ci_check.py`, and `tests/test_adapters.py` in favor of stdlib `tomllib`, and enables native `enum.StrEnum`, `datetime.UTC`, and faster CPython 3.11+ adaptive bytecode for hooks.

### 2.4 Machine-Readable Skill Contracts (`contract.yaml`)

- Replace prose-only `CONTRACT.md` parsing with typed `core/skills/<skill>/contract.yaml` files validated against a single JSON Schema in CI:
  - Explicit `inputs`, `required_artifacts`, `produced_artifacts`, `required_gates`, `required_receipts` (`verify`, `media`, `sim`, `perf`), `generator_role`, `critic_roles`, and `strict_override_rules`.
- Hooks (`story_gate`, `PreToolUse`), `ags preflight --brief`, and `ags check artifacts` consume `contract.yaml` directly — eliminating drift between skill prose and runtime enforcement.
- Human-readable contract summaries can be rendered from `contract.yaml` during `ags build` rather than maintained by hand.

### 2.5 Real PlayMode Engine Bridge

- Upgrade `ags/bridge.py` from editor-RPC / port-probe stubs (`BRIDGE_STATUS_ONLY` on `web` and `unreal`) to a versioned **PlayMode Telemetry & Capture Protocol (`bridge_protocol: 2`)**:
  - **Tier-1 full PlayMode (`godot`, `unity`, `unreal`)**: Launch/attach PlayMode scene, drive scripted smoke inputs, collect real frame-time histograms (`p50`/`p95`/`p99` FPS, draw calls, memory, GC spikes), capture deterministic runtime screenshots with camera/scene metadata, and assert zero runtime errors/exceptions.
  - **Web CDP runtime bridge (`web`)**: Real Chrome DevTools Protocol WebSocket handshake (`Page.captureScreenshot`, `Performance.getMetrics`, console/exception capture) replacing the TCP port-probe stub.
  - **Bevy BRP runtime bridge (`bevy`)**: Full entity/component query + frame diagnostics + capture integration.
  - Every bridge capture emits cryptographically signed runtime provenance (`run_id`, `scene`, `build`, `duration_ms`, `source: "runtime"`) eligible for automated `perf-receipt.json` and `VC-VISUAL-QA` evidence.

### 2.6 Automated Behavioral Eval Runner & Live Vertical-Slice Gate

- **Automated Eval Runner (`ags eval` / CI nightly)**: Execute `tests/eval/catalog.yaml` scenarios against live harness adapters (`claude`, `codex`, `antigravity`, `opencode`) checking deterministic invariants:
  - Routing accuracy (EN + VI requests -> expected skill, mode, primary role, critic role, zero chatter false positives),
  - Hook compliance (tamper blocking, story closure refusal without fresh receipt, persona hint delivery without spam),
  - Contract adherence (`Generator != Critic`, required artifact creation, bounded critique pass count).
- **Live Vertical-Slice Release Gate**: Before cutting `v5.0.0`, run a scripted end-to-end vertical-slice build (concept -> GDD -> architecture -> 1 playable story -> media QA -> PlayMode bridge capture -> `ags verify` -> story closure) on at least 2 Tier-1 engines (e.g., Godot + Unity) and verify 100% gate closure with zero manual receipt overrides.

---

## 3. AGS `v5.0.0` Exit-Gate Checklist

No `v5.0.0` tag is cut until every gate below is objectively green:

- [ ] **Shim & Packaging**: `.ags/cli.py` thin shim is `< 4 KiB` (dropping the `runpy` wrapper and isolating `dataclasses`/`inspect`/`subprocess`/eager regex from `ags/hooks/` hot path to break past the `~101 ms` baseline), zero binary `.pyz` artifacts in user repos, and warm hook median latency is `< 80 ms` on Windows and `< 40 ms` on Linux/macOS.
- [ ] **Modular Runtime**: All oversized v4 modules (`15 / 24` currently `> 450` lines, led by `checks`, `hooks`, `roles`, `config`, `_media_codecs`, `sim`, `adapters/common`, `validators`, `studio_checks`, and `init_cmd`) are split into subpackages with every module `<= 450` lines and zero circular imports.
- [ ] **Clean Compatibility Floor**: CCGS v1 migration/mirror code removed, `v4.6.1 -> v5.0.0` migration guide published, and Python `>= 3.11` stdlib `tomllib` adopted (zero custom TOML fallback code).
- [ ] **Typed Contracts**: All stateful skills ship validated `contract.yaml` files consumed directly by `preflight`, `story_gate`, and `ags check artifacts` with 100% schema validation in CI.
- [ ] **PlayMode Bridge v2**: Real PlayMode metrics + screenshot capture verified on Godot, Unity, Unreal, and Web CDP with runtime provenance enforced in `perf-receipt.json`.
- [ ] **Behavioral Eval & Vertical-Slice Gate**: Automated `tests/eval/` runner passes `>= 95%` across all 26 skills and 4 harnesses, and live vertical-slice gate passes end-to-end on `>= 2` Tier-1 engines.
- [ ] **Release Parity & Verification**: `ags build --check`, `ci_check.py parity`, `ci_check.py doctor-repo`, isolated wheel smoke test, and full `pytest` suite pass 100% on Windows, Linux, and macOS.
