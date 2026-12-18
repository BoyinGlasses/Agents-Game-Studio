# Agents Game Studio (AGS v4) — Architecture

Agents Game Studio v4.6 (pre-v5 LTS hardening of AGS v4) is a cross-harness, engine-aware, genre-composable creative studio OS for building games with AI coding agents. It unifies one canonical studio core (`core/`) and a zero-dependency Python 3.10+ runtime (`ags/`) across **Codex**, **Antigravity**, **OpenCode**, **Claude Code**, and **Universal (`AGENTS.md` + `.agents/skills/`)** workspaces.

---

## 1. Closed-Loop Harness

Every game session operates as a five-stage deterministic loop that keeps memory in files, keeps routing thin, and gates completion on verifiable evidence:

```text
  [1. Hardened Hooks (ags/hooks.py — 7 unified hooks)]
      session_start  -> O(1) Dynamic Compass (project.yaml + active.md CHECKPOINT)
      prompt_route   -> UserPromptSubmit deterministic bilingual routing & persona-brief hints
      pre_command    -> blocks receipt tampering (receipt/media/sim/perf), forced cache commits, & un-LFS'd >5MB binaries
      pre_edit       -> blocks direct `.ags/state/**` edits, reconstructs multi-hunk/deletion/apply_patch/apply_edits buffers,
                        enforces rigor=full code_root story lock, & validates syntax/shader/creativity rules pre-write
      post_edit      -> validates on-disk syntax/engine invariants & triggers story_gate
      story_gate     -> blocks Status: Complete without fresh PASS receipt + 4-branch media-receipt.json & visual-critic proof
      checkpoint_sync-> preserves active.md checkpoint across compaction & turn stops
           │
           ▼
  [2. Thin Router (AGENTS.md + .ags/rules/*.md)]
      Intent -> Skill -> Primary/Review Roles table (<110 lines) + 22 hybrid path/glob rules
           │
           ▼
  [3. Canonical Skills & Genre Cartridges (.agents/skills/ags-*/ + .ags/genres/*.md)]
      26 skills (<=220 lines each) + 13 stateful CONTRACT.md (<=80 lines each)
      + 12 composable genre cartridges (system_type-scoped GDD extensions & ADR invariants)
           │
           ▼
  [4. Core + Engine + Lens Roles (.ags/roles/*.md)]
      13 core roles (6 strictly read-only reviewers incl. visual-critic, 7 workspace-write executors; <=2.5KB each)
      + active engine specialists (5 Tier-1 or 3 Tier-2 across 9 packs; <=2.5KB each)
      + 38 composable domain lenses (role_kind: lens, zero sandbox escalation; <=3.0KB each)
           │
           ▼
  [5. Deterministic Verify, Media QA/Workshop, Sim Lab & MCP/Bridge (ags/{checks,media,media_workshop,sim,mcp,bridge}.py)]
      ags verify   -> two-tier .ags/state/receipt.json (FULL vs STATIC_ONLY + tree_hash)
      ags media    -> pure-stdlib media QA (.ags/state/media-receipt.json) + hybrid Tier-A/Tier-B workshop
      ags simulate -> deterministic .ags/state/sim-receipt.json (6 quantitative engines)
      ags mcp      -> pure-stdlib JSON-RPC 2.0 stdio server (10 tools incl. ags_route & ags_brief) + opt-in live Engine Bridge
```

### Why Closed-Loop Replaces Prose-Only Guardrails

1. **O(1) Session Compass (`hook_session_start`)**: Instead of dumping large markdown docs into session context, `session_start` reads `project.yaml` and the bounded `<!-- STATUS -->` / `<!-- CHECKPOINT -->` region of `production/session-state/active.md` (<= 12 lines), gracefully becoming a no-op outside a game project (`project.yaml` absent).
2. **Deterministic Preflight (`python .ags/cli.py preflight <skill> [target] --brief`)**: Replaces Bash `yaml-helper.sh` preprocessing with pure Python (`ags/config.py` + `ags/roles.py`) emitting resolved JSON, compiled persona briefs, and key provenance (`project.local.yaml` -> `project.yaml` -> legacy mirrors -> `modes.rigor` expansion -> `workflow_overrides.system_overrides` -> terminal defaults).
3. **Anti-Hallucination Story Gate (`hook_story_gate`)**: Story files cannot be transitioned to `Status: Complete` unless `.ags/state/receipt.json` carries a passing verification receipt matching the current workspace tree hash (`compute_tree_hash`), along with structured `Story Review:` proof (and matching `media-receipt.json` for Visual/UI/Asset/Audio stories). Missing-receipt `NOT VERIFIED: <rationale>` fallback applies only to legacy `schema_version < 3` projects.

---

## 2. Architecture: 1 Core + 4 Harness Adapters + Universal Standard

### Canonical Source (`core/`)

`core/` is the single source of truth in the framework repository:

| Directory | Contents | Destination in Game Project |
|---|---|---|
| `core/skills/` | 26 consolidated `ags-*` skills (`SKILL.md` <=220 lines + `references/*.md` + 13 `CONTRACT.md` <=80 lines) | `.agents/skills/ags-*/` (compiled to root `skills/` via `ags build`) |
| `core/genres/` | 12 composable genre cartridges (`fighting`, `rts-4x-sim`, `rhythm`, `shooter`, `open-world-survival`, `roguelike-arpg`, `racing-sports`, `puzzle-imsim`, `narrative-cozy`, `mobile-idle-gacha`, `coop-social-mmo`, `vr-spatial`) | `.ags/genres/*.md` (only selected `--genre` slugs!) |
| `core/agents/core/` | 13 core studio roles (6 `read-only` incl. `visual-critic` + 7 `workspace-write`, `<= 2.5KB` each) | `.ags/roles/*.md` |
| `core/agents/engines/<pack>/` | 9 engine packs (`33` specialists total: `5x3` Tier-1 `godot`/`unity`/`unreal` + `3x6` Tier-2 `web`/`bevy`/`love2d-defold`/`gamemaker`/`custom`/`ugc`, `<= 2.5KB` each) | `.ags/roles/*.md` (only selected `--engine` pack!) |
| `core/agents/lenses/` | 38 composable domain lenses (`role_kind: lens`, `<= 3.0KB` each, 100% bidirectional parent sync) | `.ags/roles/*.md` |
| `core/gates/` | 38 director/lead gate definitions + `INDEX.md` (`NOT ASSESSED` + `Special Handling`) | `.ags/gates/*.md` |
| `core/templates/` | 47 Markdown document templates (zero orphans, incl. `asset-manifest.md`) + `project.yaml` (`schema_version: 3`) | `.ags/templates/` (`project.yaml` at root) |
| `core/rules/` | `AGENTS.md` (`<110` lines) + 22 hybrid path/domain/extension rules (`<= 45` lines each) | `AGENTS.md` (root) + `.ags/rules/*.md` |
| `core/engine-reference/<pack>/` | 84 version-pinned API reference docs across all 9 engine packs (`modules/*.md <= 180` lines) | `docs/engine-reference/<engine>/` (only selected `--engine`!) |
| `core/workflow-catalog.yaml` | Deterministic phase/step/artifact catalog across all 7 stages | `.ags/workflow-catalog.yaml` |

> **Repo-only eval suite (`tests/eval/`)**: Behavioral specs, `catalog.yaml`, and `quality-rubric.md` live under `tests/eval/` in the framework repo and are **never copied** into user game projects during `ags init`.

### Pure-Python Stdlib Runtime (`ags/` -> `.ags/cli.py`)

`ags/` uses strictly Python 3.10+ stdlib (zero PyPI dependencies, UTF-8 enforced):

- `ags/config.py`: pure-Python YAML parser (`schema_version: 1`, `2`, & `3`), `creative.*` + `testing.strict.{asset,audio}`, genre/cert-target/network resolvers, ancestor `find_project_root`, and `preflight` JSON builder.
- `ags/roles.py`: deterministic bilingual EN/VI request router (`ags route`), role/lens graph resolver (`resolve_skill_roles`), Creative DNA extractor, and compact Role Brief compiler (`ags brief`, `preflight --brief`).
- `ags/checks.py`, `ags/validators.py`, & `ags/studio_checks.py`: 16 deterministic `ags check` subcommands (`adr-graph`, `gdd`, `artifacts`, `coherence`, `receipts`, `review-scope`, `rotate-state`, `lfs`, `save-compat`, `l10n`, `assets`, `compliance`, `creativity`, `migrate-v1`, `migrate-v2`, `migrate-v3`) plus 9-pack static/compiler validators producing two-tier `.ags/state/receipt.json` (`FULL` vs `STATIC_ONLY`).
- `ags/media.py`, `ags/media_workshop.py`, `ags/_media_codecs.py`, & `ags/_workshop_exports.py`: pure-stdlib deterministic media QA (`sprite`, `value`, `gltf`, `audio`, `font`, `shader`, `all` -> `.ags/state/media-receipt.json`) plus hybrid Tier-A/Tier-B workshop and procedural exporters (`synth-sfx`, `svg-icon`, `contact-sheet`, `clean-sprite`, `master-audio`, `clean-3d`).
- `ags/sim.py`: deterministic pure-stdlib quantitative simulation lab (`economy`, `combat-ttk`, `odds`, `idle-curve`, `graph-solver`, `throughput`) emitting `.ags/state/sim-receipt.json`.
- `ags/mcp.py` & `ags/bridge.py`: pure-stdlib JSON-RPC 2.0 stdio MCP server (`ags mcp`, 10 tools including `ags_route`, `ags_brief`, `ags_media_check`, and `ags_media_process`, enabled by default in `indie`/`studio` rigor or `--mcp`) + opt-in live Engine Bridge (`ags bridge status|probe|install`).
- `ags/hooks.py`: 7 unified hooks (`session_start`, `user_prompt_submit`, `pre_command`, `pre_edit`, `post_edit`, `story_gate`, `checkpoint_sync`) with `.ags/state/**` tamper blocking, 4-branch dual-receipt `story_gate`, context-aware placeholder/font/hitstop scanning, rigor-aware `code_root` lock, and Git-LFS guard.
- `ags/doctor.py`: validates harness configs, executes hook smoke probes, checks 11 engine CLIs, Git LFS, MCP/bridge readiness, creative workshop tools & bundle size (`< 240 KB`), and skill health.
- `ags/adapters/{common,codex,antigravity,opencode,claude}.py` + `ags/init_cmd.py` handle manifest-tracked, non-destructive `ags init` and `ags sync` (`.ags/manifest.json` + offline fallback). The standalone `.ags/cli.py` bundler uses standard library `bz2` at level 9 and Base85 (`< 240 KB`). Offline sync regenerates the same bytes from the embedded sources.
- `ags/build.py`: compiles `core/skills/` -> root `skills/`, generates plugin-root `hooks.json`, and checks/syncs `plugin.json`, `.codex-plugin/plugin.json`, and `.agents/plugins/marketplace.json`.

### 4 Harness Adapters + Universal Standard

| Target | Files Emitted | Hook, Rule & MCP Translation |
|---|---|---|
| **Universal** (always) | `AGENTS.md`, `project.yaml`, `.agents/skills/ags-*/`, `.ags/{cli.py,manifest.json,roles/,genres/,gates/,templates/,rules/,workflow-catalog.yaml}`, `docs/engine-reference/<engine>/` | Standard `AGENTS.md` + Agent Skills layout readable by any compliant coding agent |
| **Codex** (`--harness codex`) | `.codex/config.toml` (`multi_agent = true`, `[mcp_servers.ags-studio]`), `.codex/agents/*.toml`, `.codex/hooks.json` | Snake_case payloads, native `UserPromptSubmit` routing, 1-time path-rule/persona dedup via primary `.ags/state/hook-sessions.sqlite3`, `hookSpecificOutput` JSON responses |
| **Antigravity** (`--harness antigravity`) | `.agents/agents/*.md`, `.agents/hooks.json`, `.agents/rules/ags-*.md` | Native core/engine subagents, expanded multi-edit/MCP matchers (`edit_file\|write_file\|replace_file_content\|multi_replace_file_content\|call_mcp_tool\|mcp_.*(?:apply_edits\|run_checks)`) + 22 `trigger: glob` rules |
| **OpenCode** (`--harness opencode`) | `opencode.json` (incl. `mcp.ags-studio`), `.opencode/agents/*.md`, `.opencode/plugins/ags-hooks.ts` | Role tool permissions (`bash`/`edit` `deny` on read-only reviewers incl. `visual-critic`) + TypeScript hook plugin bridging to `.ags/cli.py hook` |
| **Claude Code** (`--harness claude`) | `CLAUDE.md` (`@AGENTS.md`), `.claude/agents/*.md`, `.claude/rules/ags-*.md`, `.claude/settings.json`, `.mcp.json` | Exit-`2` policy hooks (`Bash\|Edit\|MultiEdit\|Write\|mcp__.*(?:apply_edits\|run_checks)`) + 22 `paths:` frontmatter rules + `ags-studio` MCP |

---

## 3. Key Design Decisions

1. **75 -> 26 Canonical Skills (`<= 220` Lines) + 13 `CONTRACT.md` (`<= 80` Lines)**: Consolidates all 75 legacy commands plus `ags-audio`, `ags-vfx`, `ags-world`, `ags-simulate`, and `ags-gtm` into 26 crisp skills with machine-checked pipeline contracts.
2. **Selective Cartridge Mount (`84` Total Roles -> `13–18` Active Subagents)**: `core/agents/` holds 13 core roles, 33 engine specialists across 9 packs, and 38 composable lenses, while `ags init` mounts ONLY the chosen engine's specialists (`<=2.5KB` each) and active `--genre` cartridges, keeping subagent registries lean and preserving custom user files in `ags sync`.
3. **Read-Only Reviewer Sandboxes (Zero Self-Grading)**: `scout`, `creative-director`, `technical-director`, `qa-lead`, `code-reviewer`, and `visual-critic` enforce `sandbox_mode: read-only`. This fixes both the upstream `qa-lead` contradiction and art-author self-grading (`AD-VISUAL`, `UX-FLOW`, `AD-PHASE-GATE`, `VC-VISUAL-QA`, `LF-LOOKDEV-JUICE`), ensuring reviewers cannot mutate files under inspection.
4. **Story Checkpoint Harness (Replacing `"May I write"` Spam)**: Routine edits inside an approved story run uninterrupted between **Checkpoint 1** (pre-implementation goal/scope/AC/verification approval) and **Checkpoint 2** (receipt + evidence + play confirmation for Player-facing/Mixed stories). Only scope, AC, governing ADR, or engine changes pause mid-story (`STATUS: BLOCKED_ON_DECISION`).
5. **Honest `NOT ASSESSED` / `NOT VERIFIED` Precedence**: Every skill and gate enforces `FAIL / BLOCKED > NOT ASSESSED > PASS`. Missing receipts, absent playtests, or unconfigured directories are explicitly surfaced rather than collapsed to `PASS`.
6. **Game-Native Engine-Idiomatic Rubric**: Replaced Java-enterprise dogma (`cyclomatic complexity <= 10`, `40-line method caps`, mandatory DI interfaces everywhere) with engine-idiomatic composition (Godot nodes/signals, Unity ScriptableObjects/Burst/events, Unreal `UActorComponent`/Subsystems/GAS), zero hot-path tick allocations, and data-driven tuning.
7. **Zero-Bash Windows-Safe Tooling**: Replacing `.claude/scripts/*.sh` + `yaml-helper.sh` + `bridge.py` with pure Python `ags/checks.py` and `ags/config.py` eliminates Git Bash path/quoting breakage and external runtime dependencies.
