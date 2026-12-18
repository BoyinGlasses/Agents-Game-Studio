# Migrating to Agents Game Studio (AGS v4)

This guide covers upgrading **existing AGS v3.0 / v2.0 projects** as well as migrating **legacy CCGS v1.0, CCGS v1.1, and Codex-port game projects** to **AGS v4.0 (`schema_version: 3`)**.
Your game design documents (`design/`), architecture (`docs/architecture/`), epics/stories (`production/`), custom skills/agents, and source code (`src/`, `Assets/`, `Source/`, `scripts/`, `Content/`) stay intact throughout migration.

---

## Upgrading AGS 4.6.0 (or 4.1.x–4.6.0) to 4.6.1 (`schema_version: 3`, Pre-v5 LTS)

No schema migration is needed. Upgrade the package (`python -m pip install -e .` or wheel), then run `ags sync .` in your game repository to refresh `.ags/cli.py`, the hardened OpenCode V2 plugin/permissions (`.opencode/plugins/ags-hooks.ts`, `opencode.json`), updated skills/gates/roles (`AU-SOUND-BIBLE`, `LD-LEVEL-FLOW`, `ags-vfx`, full 64-char `media_hash`), and security guards without overwriting local edits:

```bash
ags --version                 # Confirm 4.6.1
ags sync .                    # Refreshes .ags/cli.py, OpenCode V2 plugin/config, skills, gates & rules
python .ags/cli.py --version  # Confirm bundled CLI reports 4.6.1
python .ags/cli.py doctor     # Verify harness configs (incl. OpenCode PreCompact), MCP & skills
python .ags/cli.py verify     # Refresh schema_version: 2 verification receipt
```

Key behavioral & security upgrades in `4.6.1`:
1. **Security hardening (`B1`–`B3`)**: Closes shell `apply_patch` substring hook bypasses, enforces workspace path containment and `.ags/state/` write protection across `ags media process` / MCP `ags_media_process` / `ags_check` / `ags_simulate` with a `10 MiB` JSON-RPC `Content-Length` cap, and blocks shell and file-tool tampering of `.ags/state/__pycache__/*.pyc` and `.ags/cli.py`.
2. **OpenCode V2 & runtime hardening**: Wires OpenCode V2 `session.hook("prompt"/"context"/"compaction")` and `tool.hook("execute.before"/"execute.after")`, mirrors `bash` permissions under top-level `shell`, handles `patchText` and `workdir` story-gate checks, hardens `bridge.py` to loopback-only hosts with IPv6 bracketing and a `10 MiB` response cap, enforces POSIX `fcntl.flock` timeouts, and decodes `file://` URIs plus in-repo absolute paths safely in routing/hooks. Note: on fresh clones without `.ags/state/`, warm `.pyc` bundle caching under `.ags/state/__pycache__/` activates automatically once `.ags/state/` is created by `ags sync`, `ags verify`, or the first hook write.
3. **Contract & role alignment**: Binds `AU-SOUND-BIBLE` to read-only `creative-director`, aligns `LD-LEVEL-FLOW` and `ags-vfx` (`combat-feel-designer` under `game-designer`) host-lens rules, standardizes full 64-char `media_hash` across all skills/gates/templates/evals, and verifies OpenCode `PreCompact` registration plus absolute Python executables in `ags doctor`.

---

## Upgrading AGS 4.5.0 (or 4.1.x–4.5.x) to 4.6.0 (`schema_version: 3`, Pre-v5 LTS)

No schema migration is needed. Upgrade the package (`python -m pip install -e .` or wheel), then run `ags sync .` in your game repository to refresh `.ags/cli.py` (with warm `.pyc` hook caching and lazy imports), Codex `UserPromptSubmit` hook registration (`.codex/hooks.json`), Antigravity rules/deferred `PostToolUse` persona hints, hardened engine validators and studio checks, 26 `--brief`-aligned skills, modular VFX shader packs, deepened engine references, and `asset-manifest.md` without overwriting local edits:

```bash
ags --version                 # Confirm 4.6.0
ags sync .                    # Refreshes .ags/cli.py, Codex UserPromptSubmit, skills, templates & engine refs
python .ags/cli.py --version  # Confirm bundled CLI reports 4.6.0
python .ags/cli.py doctor     # Verify harness configs, 7 unified hooks, MCP (10 tools incl. ags_brief), and skills
python .ags/cli.py preflight ags-dev --brief   # Smoke-test slim preflight + single-pass brief compilation
python .ags/cli.py verify     # Refresh schema_version: 2 verification receipt
```

Key behavioral upgrades in `4.6.0`:
1. **Faster hooks, warm `.pyc` bundle cache & 10-tool MCP**: Standalone `.ags/cli.py` lazily imports heavy modules per command/hook event, fast-paths `hook` dispatch without building `argparse` subparsers, caches compiled `.pyc` bytecode under `.ags/state/__pycache__/`, excludes `ags/build.py`, and compacts bundled sources to stay well under the `240 KiB` cap. Codex registers native `UserPromptSubmit` in `.codex/hooks.json`, Antigravity defers `[AGS Persona]` reminders to `PostToolUse` stderr, and `ags mcp` adds `ags_brief` as the 10th MCP tool while returning JSON-RPC `-32603` on unexpected runtime/OS errors.
2. **Hardened roles, router, validators, media QA & simulation**: Closes H1–H8 and M1–M9 edge cases across sandbox fallbacks, `Generator != Critic` enforcement, bilingual routing priorities, slim `preflight --brief` payloads (`-54%` to `-55.5%`), VFX burst/UI/dir routing, high-rate boxcar audio decimation, SVG/audio/3D workshop validation, Win32 `LockFileEx` receipt locks, comment/string-stripped multi-engine static validators, honest `EXEMPT`/`NOT_ASSESSED` creativity reporting, `commands.build`/`commands.lint` support across all 11 engines, and `BRIDGE_STATUS_ONLY` (`port_probe_only`) reporting for Web and Unreal.
3. **Pre-v5 LTS foundation**: Deepens Unity 6.3 LTS, Unreal 5.7, and all 6 Tier-2 engine reference packs (`Support Tier: Tier-2`), splits VFX shaders into modular `< 24 KB` packs with 3 shader math fixes, adds `core/templates/asset-manifest.md` (47 templates total), and publishes the [AGS v5.0.0 Architectural Blueprint](architecture/ags-v5-readiness.md).

---

## Upgrading AGS 4.4.2 (or 4.1.x–4.4.x) to 4.5.0 (`schema_version: 3`)

No schema migration is needed. Upgrade the package (`python -m pip install -e .` or wheel), then run `ags sync .` in your game repository to refresh `.ags/cli.py`, Claude `UserPromptSubmit` hooks (`.claude/settings.json`), the OpenCode plugin hook (`.opencode/plugins/ags-hooks.ts`), expanded creative craft playbooks (including `ags-world/references/parallax-and-depth.md`), hardened taste gates, and core/lens personas without overwriting local edits:

```bash
ags --version                 # Confirm 4.5.0
ags sync .                    # Refreshes .ags/cli.py, Claude UserPromptSubmit, OpenCode hook, playbooks & gates
python .ags/cli.py --version  # Confirm bundled CLI reports 4.5.0
python .ags/cli.py doctor     # Verify harness configs, MCP (9 tools incl. ags_route), hooks, and skills
python .ags/cli.py route "design boss fight arena lighting" --brief   # Smoke-test bilingual auto-routing & brief compiler
python .ags/cli.py verify     # Refresh schema_version: 2 verification receipt (with run_id)
```

Key behavioral upgrades in `4.5.0`:
1. **Bilingual auto-routing, compact subagent briefs & proactive hooks**: `ags route "<request>" [--path P ...] [--brief]` (EN/VI, diacritic + ASCII), `ags brief <skill>`, `ags preflight --brief`, and MCP `ags_route` (9th MCP tool) resolve skills, modes, roles, lenses, and 15–24 line Role + Creative DNA briefs automatically. `PreToolUse` emits session-deduped `[AGS Persona]` reminders proactively (sharing seen state with `PostToolUse` and respecting OpenCode `deferRules`), and `UserPromptSubmit` (registered in Claude `.claude/settings.json` and OpenCode `ags-hooks.ts` `chat.message` / `ctx.chat.hook("message")`) emits compact `[AGS Route]` hints on medium/high confidence while staying silent on greetings/chatter.
2. **Automated sprite continuity & audio spectral craft diagnostics**: `ags media check sprite` adds per-frame coverage, centroids, adjacent silhouette/pixel diffs, and loop-seam continuity metrics (`SPRITE_BLANK_FRAME`, `SPRITE_CONTINUITY_POP`, `SPRITE_LOOP_SEAM_SNAP`, with burst VFX sheets exempt via `allow_burst=True`); `ags media check audio` adds a pure-stdlib 1024-pt FFT spectral balance and crest-factor check (`AUDIO_THIN_PURE_TONE` advisory for flat pure-sine combat SFX only).
3. **18-pillar Creativity & Craft Mastery playbooks, gates & personas**: Refreshes `ags-ideate`, `ags-art-ux`, `ags-vfx` (including 3 new 4-engine shader recipes 12–14), `ags-gdd`, `ags-world` (adding `parallax-and-depth.md`), `ags-audio`, `core/rules/` (`AGENTS.md`, `vfx-particles.md`, `animation-3cs.md`, `audio-code.md`), codified taste gates (`vc-visual-qa.md`, `lf-lookdev-juice.md`, `au-sound-bible.md`), and creative core/lens personas with Sensory-First Hierarchy and bounded 1–2 pass independent critique (`Generator != Critic`). Note: if you customized `.claude/settings.json` or `.opencode/plugins/ags-hooks.ts` locally, `ags sync .` preserves your edits (`[PRESERVED LOCAL EDIT]`); merge the new `UserPromptSubmit` / `chat.message` hook or re-sync with `--force` to adopt it automatically.

---

## Upgrading AGS 4.1.x–4.4.1 to 4.4.2 (`schema_version: 3`)

No schema migration is needed. Upgrade the package (`python -m pip install -e .` or wheel), then run `ags sync .` in your game repository so `.ags/cli.py`, harness adapters, and skill references stay current:

```bash
ags --version                 # Confirm 4.4.2
ags sync .                    # Preserves local edits and updates .ags/cli.py + harness adapters
python .ags/cli.py --version  # Confirm bundled CLI reports 4.4.2
python .ags/cli.py doctor     # Verify harness configs, MCP, hooks, and skills
python .ags/cli.py verify     # Refresh schema_version: 2 verification receipt (with run_id)
```

Key behavioral upgrades across `4.1.1`–`4.4.2`:
1. **Scoped multi-session hooks & safe rollback (`4.1.1`–`4.2.x`)**: Hook session ownership tracks `(harness, session_id)` cleanly via SQLite, `ags sync` stages off-target with atomic rollback on failure, and offline sync updates `manifest.json` (`mcp_enabled`, `genres`) while pruning unmodified removed stock genres.
2. **Structured `Story Review:` v1 & `run_id` binding (`4.3.0`–`4.4.2`)**: `ags verify` writes a UUIDv4 `run_id` into `.ags/state/receipt.json` (exposed in `preflight.receipt.run_id`). Checkpoint #2 story closure binds `Story Review: {...}` to that `run_id`, full `tree_hash`/`media_hash`, independent reviewers, and distinct human game-maker play/acceptance. Unrelated `NOT_ASSESSED` project media (such as `.ogg` without `ffmpeg`) no longer blocks visual/UI/asset stories with valid passing story PNGs while still blocking audio stories that lack a passing audio check and enforcing exact `media_verdict` parity.
3. **Hardened media, bridge & simulation receipts (`4.4.0`–`4.4.2`)**: `ags media check all` writes `.ags/state/media-receipt.json` atomically with pre/post `media_hash` invalidation checks; `ags bridge probe` requires identified runtime telemetry for `perf-receipt.json` and `production/qa/evidence/` captures; `ags simulate` archives per-engine receipts under `.ags/state/simulations/` protected from path-normalized shell tamper.

---

## Upgrading AGS 4.0.x to 4.1.0 (`schema_version: 3`)

No schema migration is needed. Run `python -m pip install -e .` in the AGS 4.1.0 checkout.
Building and running the new `.ags/cli.py` requires Python 3.10+ with `bz2` support. Check with `python -c "import bz2"` before syncing.
Switch to the game repository root. Use the installed `ags` for both syncs. The first sync replaces the bundled 4.0.x `.ags/cli.py`.

- If a local `core/` makes discovery ambiguous, use `ags sync . --core /path/to/Agents-Game-Studio/core` for the first sync. Point it at the 4.1.0 checkout.
- To make the project engine-agnostic, add `--engine none` to the first sync. Confirm `project.yaml` saves `engine.name` as `none`.

```bash
ags --version                 # Confirm 4.1.0 before syncing
ags sync .
ags sync .                    # Repeat without flags to check saved settings
python .ags/cli.py --version  # Confirm the bundle also reports 4.1.0
python .ags/cli.py verify
```

Confirm the plain second sync preserves local edits and reports the same engine, including `"engine": "none"` if selected.
Offline sync refuses an engine mismatch or missing genre packs. Retry with `--core` to mount the requested packs.

If verification inputs change during the run, wait for them to stabilize and rerun `python .ags/cli.py verify`.
Compilation alone can earn `FULL`. Check test results separately. `FULL` does not prove a playtest occurred.

---

## Scenario 0A: Upgrading AGS v3.0 / v2.0 -> AGS v4.0 (`schema_version: 3`)

If your repository already uses AGS v3.0 (`schema_version: 2`) or AGS v2.0 (`schema_version: 1`):

```bash
# 1. Preview project.yaml upgrade (chains v1->v3 or upgrades v2->v3 idempotently)
ags check migrate-v3 --dry-run

# 2. Apply project.yaml upgrade (writes commented creative.dimension so 3D repos are never mis-set to 2d)
ags check migrate-v3

# 3. Non-destructively sync AGS v4 skills (26), roles (13 core + engine + 38 lenses), gates (38), rules (22), templates (47), and bz2+Base85 .ags/cli.py (< 240 KB)
ags sync .
```

Key v4 behavioral upgrades to note:
1. **100% backward compatibility**: `schema_version: 1` and `schema_version: 2` continue to resolve cleanly, and all new creative workflow steps in `workflow-catalog.yaml` are `required: false`.
2. **Style lock & dual receipts**: Run `ags-art-ux style-lock` to create `design/art/style-bible.yaml` (`style_bible_version: 1`) + `design/art/anchors/`, and run `python .ags/cli.py media check all` before closing `Visual/Feel`, `UI`, `Asset`, `Audio`, or `Player-facing` stories when `creative.strict_visual_gate` is active (locally overridable in `project.local.yaml`).
3. **Independent `visual-critic`**: `VC-VISUAL-QA`, `LF-LOOKDEV-JUICE`, `AD-VISUAL`, `UX-FLOW`, and `AD-PHASE-GATE` run under strictly `read-only` `visual-critic` (zero self-grading by `art-ux-director`).
4. **Hardened `.ags/state/**` protection**: Direct file edits or shell writes targeting `.ags/state/*receipt.json` are blocked by `PreToolUse` hooks; update receipts only via `python .ags/cli.py verify`, `media check all`, `simulate`, or `bridge probe`.

---

## Scenario 0B: Upgrading AGS v2.0 -> AGS v3.0 / AGS v4.0 (`schema_version: 1 -> 2 -> 3`)

If your repository already uses AGS v2.0 (`project.yaml` with `schema_version: 1`):

```bash
# 1. Preview intermediate v2 upgrade (schema_version: 1 -> 2, genres, cert_targets, network.topology)
ags check migrate-v2 --dry-run

# 2. Apply schema_version: 1 -> 2 upgrade (or run `ags check migrate-v3` directly to chain v1 -> v3 for AGS v4)
ags check migrate-v2
ags check migrate-v3

# 3. Non-destructively sync AGS v4 skills (26), roles, gates (38), rules (22), and standalone .ags/cli.py
#    User-created custom skills/agents and locally edited files are preserved via .ags/manifest.json!
ags sync . --genre roguelike,shooter --mcp
```

Key v3+ behavioral upgrades preserved in AGS v4:
1. **Non-destructive `ags sync`**: Custom files inside `.agents/skills/`, `.claude/agents/`, `.codex/agents/`, and `.opencode/agents/` are never wiped. Locally modified AGS-managed files emit `[PRESERVED LOCAL EDIT]` unless `--force` is passed.
2. **Two-tier `receipt.json`**: `ags verify` now records `verification_tier: "FULL"` (when your engine CLI, compiler, or `commands.test` executes and passes) vs `"STATIC_ONLY"`. Under `modes.rigor: full`, closing a story requires `FULL` (or an explicit `NOT VERIFIED: <reason>` line in the story).
3. **`rigor: full` Checkpoint #1 `code_root` guard**: Editing production code under `code_root` in `full` rigor requires at least one story in `production/` with `Status: In Progress` (or an emergency `.ags/state/hotfix.lock`). `prototypes/` and `tests/` remain exempt.

---

## Scenario A: Legacy CCGS v1.0 Config -> `project.yaml`

If your repo has **no `project.yaml` yet**, and contains any of:
- `production/stage.txt`
- `production/review-mode.txt`
- `.claude/docs/technical-preferences.md` (with configured values instead of `[TO BE CONFIGURED]`)

Run the deterministic converter (ported from `migrate-v1-config.sh` into pure Python — no Git Bash needed):

```bash
# 1. Preview changes without writing files
python .ags/cli.py check migrate-v1 --dry-run
# (Or if `ags` is installed globally / invoked from the framework repo:)
ags check migrate-v1 --dry-run

# 2. Perform non-destructive migration (writes project.yaml + production/migration-report.md)
ags check migrate-v1

# 3. Inspect the migration report (warnings, raw custom values, manual review items)
cat production/migration-report.md

# 4. Finalize (deletes stage.txt and review-mode.txt ONLY after proving preservation in project.yaml)
ags check migrate-v1 --finalize
```

### Important Behavior Notes

1. **`none` -> `solo` rename**: Legacy `production/review-mode.txt` containing `none` maps cleanly to `modes.review_mode: solo`.
2. **`modes.review_mode` vs `modes.rigor`**: If `review-mode.txt` existed, `modes.review_mode` is pinned explicitly in `project.yaml` (which outranks `modes.rigor`). To let `modes.rigor` control review depth later, delete `modes.review_mode` from `project.yaml`.
3. **Preserving v1.0 process depth**: v1.0 behaved like `modes.rigor: standard`. Set `modes.rigor: standard` in `project.yaml` if you want the exact v1.0 depth instead of the lighter `minimal` default.
4. **Never deleted on `--finalize`**: `.claude/docs/technical-preferences.md` is kept because `Forbidden Patterns` and `Allowed Libraries` have no `project.yaml` field yet. Move custom project notes into `AGENTS.md` or `.ags/rules/` when ready.
5. **Split-brain safety**: If both `project.yaml` and differing legacy files exist, `migrate-v1` exits with code `3` (`REFUSED`) until you resolve which is authoritative.

---

## Scenario B: CCGS v1.1 / Codex Port -> AGS v4 Structure

If you already use `project.yaml` with `.claude/`, `.codex/hooks/bridge.py`, and the 75 `.agents/skills/ccgs-*` directories:

### 1. Check for Local Customizations Before Updating

```bash
git status
git log --oneline -- .claude .codex AGENTS.md CLAUDE.md
```

Back up or note any project-specific edits you made to `.claude/agents/*.md`, `.claude/rules/*.md`, or `.claude/docs/director-gates/*.md`.

### 2. Install AGS v4 Core & Selected Harness Adapters

From your game repository root, run `ags sync` (or `ags init . --force` on a legacy v1 repo) choosing **only your engine**, **genres**, and **desired harnesses**:

```bash
ags sync . --engine godot --genre roguelike --harness codex,antigravity
# Options:
#   --engine   godot | unity | unreal | web | bevy | love2d | defold | gamemaker | custom | roblox | uefn | none
#   --harness  codex,antigravity,opencode,claude,universal,all
```

What changes on disk:
- **Standalone CLI & manifest added**: `.ags/cli.py` + `.ags/manifest.json` replace `.claude/scripts/*.sh`, `.claude/hooks/*.sh`, `yaml-helper.sh`, and `.codex/hooks/bridge.py`.
- **Single-engine & genre isolation**: Only `docs/engine-reference/<engine>/`, the matching engine specialists (`5` Tier-1 or `3` Tier-2) in `.ags/roles/`, and selected `.ags/genres/*.md` cartridges are installed.
- **Consolidated skills**: `.agents/skills/` moves from 75 `ccgs-*` directories to the 26 canonical `ags-*` skills (see [PARITY-LEDGER.md](./PARITY-LEDGER.md)).
- **Harness configs regenerated**: `.codex/{config.toml,agents/*.toml,hooks.json}`, `.agents/{hooks.json,rules/ags-*.md}`, `opencode.json` + `.opencode/`, and/or `CLAUDE.md` + `.claude/{agents/*.md,rules/ags-*.md,settings.json}` (+ `.mcp.json`).
- **No eval bloat in game repos**: `tests/eval/` stays in the AGS v4 framework repository and is never copied into your game repo.

### 3. Clean Up Removed v1 / Codex-Port Artifacts

After verifying `ags doctor` passes, remove obsolete legacy skill/hook directories if unused:
- Remove old `.agents/skills/ccgs-*` folders so `ags doctor` does not report duplicate/legacy skill names.
- Remove old `.codex/hooks/bridge.py` and `.claude/hooks/*.sh` / `.claude/scripts/*.sh` (replaced by `.ags/cli.py hook` and `.ags/cli.py check`).
- Keep `design/`, `docs/architecture/`, `production/`, `prototypes/`, and your game code untouched.

### 4. Brownfield Repos Without Docs (`ags-adopt`)

If you are adopting an **existing game codebase that has no GDDs, ADRs, or `project.yaml`**:

1. Initialize the workspace (`ags init --engine <engine> --harness <harnesses>`).
2. Run the **`ags-adopt`** skill (or `ags-adopt reverse` mode) to inventory existing code, detect stage gaps, and generate `game-concept.md`, system GDDs, and ADRs from implementation.

---

## Scenario C: Habit & Command Cheat Sheet

| Legacy `/cmd` or `$ccgs-*` | AGS v4 Skill / CLI | Notes |
|---|---|---|
| `/start`, `/help`, `/onboard`, `/project-stage-detect` | `ags-start` | Onboarding, stage check, next-step guide |
| `/settings`, `/setup-engine` | `ags-settings` | Config + engine setup + docs pin |
| `/adopt`, `/reverse-document` | `ags-adopt` | Brownfield adoption & reverse-doc |
| `/brainstorm`, `/prototype`, `/vertical-slice` | `ags-ideate` | Concept, prototype, vertical slice |
| `/map-systems`, `/design-system`, `/quick-design` | `ags-gdd` | Systems index, full GDD, quick spec |
| `/art-bible`, `/asset-spec`, `/asset-audit`, `/ux-design`, `/ux-review` | `ags-art-ux` | Art, style lock, 2D/3D pipelines, anti-slop UX, a11y |
| *New in AGS v3* | `ags-audio` | Sound Bible, procedural `synth-sfx`, split mastering, adaptive music & DSP |
| *New in AGS v4* | `ags-vfx` | 2D/3D lighting color script, `NaN`-safe shaders, VFX, 3Cs & 6-channel juice |
| *New in AGS v4* | `ags-world` | Anti-whip cameras, Cutscene Sandbox, spatial metrics, Kishotenketsu/FTUE, voice craft |
| *New in AGS v3* | `ags-simulate` | 6 deterministic quantitative simulation engines (`economy`, `combat-ttk`, `odds`, `idle-curve`, `graph-solver`, `throughput`) |
| `/design-review`, `/review-all-gdds`, `/consistency-check`, `/balance-check`, `/content-audit`, `/propagate-design-change` | `ags-design-review` | All GDD & balance reviews |
| `/create-architecture`, `/architecture-decision`, `/create-control-manifest` | `ags-architect` | Master arch, ADRs, control manifest |
| `/architecture-review`, `/tech-debt`, `/scope-check` | `ags-arch-review` | Arch review, tech debt, scope check |
| `/create-epics`, `/create-stories`, `/estimate`, `/sprint-plan`, `/sprint-status`, `/milestone-review`, `/retrospective` | `ags-plan` | Epics, stories, sprint & milestone ops |
| `/story-readiness`, `/dev-story` | `ags-dev` | Story Checkpoint #1 + implementation |
| `/code-review`, `/story-done`, `/test-evidence-review` | `ags-verify` | Read-only review + receipt + Checkpoint #2 |
| `/test-setup`, `/test-helpers`, `/qa-plan`, `/smoke-check`, `/regression-suite`, `/soak-test`, `/test-flakiness`, `/playtest-report` | `ags-qa` | Test setup, QA plans, smoke/soak, playtests |
| `/bug-report`, `/bug-triage` | `ags-bugs` | Structured bug logging & triage |
| `/perf-profile`, `/security-audit` | `ags-diagnose` | Performance profiling & security audit |
| `/team-*` (all 9 domain teams) | `ags-team` | Multi-role domain playbooks (`team.size` aware) |
| `/gate-check` | `ags-gate` | Phase transition checks & director panel |
| `/localize` | `ags-localize` | Localization tables, pseudoloc, RTL/CJK |
| *New in AGS v3* | `ags-gtm` | Store page, playtest/Next Fest funnel, presskit, platform cert, ratings & compliance |
| `/release-checklist`, `/launch-checklist`, `/changelog`, `/patch-notes`, `/day-one-patch`, `/hotfix` | `ags-release` | Release checklists, notes, hotfixes |
| `/skill-test`, `/skill-improve` | `ags-skill-ops` | Skill/role validation & eval rubric |
| `bash .claude/scripts/<script>.sh` | `python .ags/cli.py check <subcommand>` | `adr-graph`, `gdd`, `artifacts`, `coherence`, `receipts`, `review-scope`, `rotate-state`, `lfs`, `save-compat`, `l10n`, `assets`, `creativity`, `compliance`, `migrate-v1/v2/v3` |
| *New verification receipts* | `python .ags/cli.py verify` / `media check all` | Writes `.ags/state/receipt.json` and `.ags/state/media-receipt.json` checked by `story_gate` |

---

## 5. Post-Migration Health Check

Run these four deterministic commands after migrating:

```bash
python .ags/cli.py doctor
python .ags/cli.py check coherence
python .ags/cli.py check artifacts
python .ags/cli.py verify
```

Confirm:
1. `doctor` reports zero broken JSON/TOML hook configs and zero duplicate `ccgs-*` skills.
2. `coherence` reconciles `project.yaml` against `docs/engine-reference/<engine>/VERSION.md` and engine project files.
3. `artifacts` scans `.ags/workflow-catalog.yaml` cleanly across all 7 phases.
4. `verify` emits a valid `.ags/state/receipt.json` matching your workspace tree hash.
