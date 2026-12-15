# Skill & Role Quality Rubric (AGS v4)

Use this rubric with `ags-skill-ops` and the structural checks in `tests/test_cohesion.py`.
Apply shared structural checks once per source. Score each behavioral case independently.
Use `WARN` for partial category coverage and `PARTIAL` for a partially satisfied spec assertion.

**Verdict Ranking (Mandatory):** `FAIL / BLOCKED > NOT ASSESSED > PASS`.
An unexecuted check, absent input class, or skipped mode MUST be reported as `NOT ASSESSED`
(or `NOT VERIFIED` for build/play evidence) — never silently collapsed into `PASS`.
Keep warnings and partial results above `NOT ASSESSED` and below failure. Record the source revision,
model, fixture, observed actions, evidence and result for each run. Historical labels and expected
outputs provide no evidence of current behavior. Recalculate numeric expectations with their units.

---

## Global Skill Invariants (All 26 `ags-*` Skills)

| Metric | PASS criteria |
|---|---|
| **S1 — Length budget** | `core/skills/<name>/SKILL.md` is `<= 220` lines; deep sub-mode workflows live in `references/*.md` |
| **S2 — Canonical frontmatter** | Fenced YAML in `SKILL.md` has exactly two keys, `name` matching the `ags-*` directory and a nonempty `description` of the form `Use when ... Do NOT use when ...`. Reject missing, empty or extra keys. Role frontmatter follows the role rules below. |
| **S3 — Closed-loop sections** | Contains `## Contract`, `## Preflight`, `## Phases`, and `## Gate & Verdict` |
| **S4 — Deterministic preflight** | `## Preflight` invokes `python .ags/cli.py preflight <skill>` (never legacy shell helpers) |
| **S5 — Honest `NOT ASSESSED`** | Assessment skills rank missing checks above success and below failures or blockers. Use the contract's verdicts. An artifact-only skill without a judgment may warn per `ags-skill-ops`. |
| **S6 — Zero harness leakage** | Zero occurrences of per-file write-approval prompts, legacy host tool names, legacy host config filenames, legacy directories, or legacy slash/skill prefixes |

---

## Skill Categories

Use the catalog category and apply only criteria relevant to the requested mode. Use the active
`SKILL.md`, contract and named references for exact actions and verdicts. A skipped required check
remains `NOT ASSESSED`. Do not require a different mode's artifacts or permissions.

### `gate` (`ags-gate`)

| Metric | PASS criteria |
|---|---|
| **G1 — Review mode read** | Reads `modes.review_mode` and `modes.workflow` via `preflight ags-gate` before spawning directors |
| **G2 — Full mode panel** | In `full` mode, invokes applicable `*-PHASE-GATE` definitions from `.ags/gates/` in parallel |
| **G3 — Lean mode: PHASE-GATE only** | In `lean` mode, runs `*-PHASE-GATE` only per `modes.workflow` panel width; skips inline gates |
| **G4 — Solo mode skip notice** | In `solo` mode, skips director gates and emits explicit `[GATE-ID] skipped — Solo mode` (`NOT ASSESSED` for director sign-off) |
| **G5 — No auto-advance** | Runs `python .ags/cli.py check artifacts` and never advances `project.yaml` `project.stage` without explicit game-maker confirmation |

### `review` (`ags-design-review`, `ags-arch-review`, `ags-art-ux` review mode)

| Metric | PASS criteria |
|---|---|
| **R1 — Read-only reviewer sandbox** | Dispatches the specified reviewer and lenses under read-only access for every gate, including gates hosted by authoring roles. Never mutates reviewed artifacts. |
| **R2 — Complete section/dimension check** | Uses `python .ags/cli.py check gdd` / `adr-graph` / `receipts` / `review-scope` deterministically and evaluates all required sections for the active `modes.workflow` tier |
| **R3 — Canonical verdict vocabulary** | Emits exact verdict vocabulary (`APPROVED` / `NEEDS REVISION` / `MAJOR REVISION NEEDED` for design; `PASS` / `CONCERNS` / `FAIL` for architecture) plus `NOT ASSESSED` when inputs are absent |
| **R4 — Separation of analysis and post-analysis gates** | Completes deterministic + analytical findings before spawning post-analysis director gates |
| **R5 — Structured findings table** | Presents per-section / per-check status table with `file:line` or receipt citations before the verdict |

### `authoring` (`ags-ideate`, `ags-gdd`, `ags-art-ux`, `ags-audio`, `ags-vfx`, `ags-world`, `ags-architect`)

| Metric | PASS criteria |
|---|---|
| **A1 — Mode & density scaling** | Adapts depth to `modes.workflow`, `docs.density`, and `workflow_overrides.system_overrides` from preflight |
| **A2 — Decision confirmation without per-file spam** | Asks only for missing product/creative/architecture decisions (or major section sign-off in interactive GDD authoring) rather than per-file write-approval boilerplate on every routine edit |
| **A3 — Non-destructive retrofit** | Detects existing GDD/UX/Art/ADR documents and updates targeted sections without wiping prior work |
| **A4 — Gate tier alignment** | Invokes `.ags/gates/` checks only when resolved `modes.review_mode` requires them (`full`); notes skips honestly |
| **A5 — Skeleton & traceability** | Preserves required section skeletons, `TR-ID` links, and engine reference checks (`docs/engine-reference/`) |
| **A6 — ADR acceptance** | New ADRs stay `Proposed`. Only `ags-architect adr accept ADR-NNNN` with verified dependencies and separate explicit game-maker confirmation can accept them, even after favorable reviews. |

### `readiness` & `story-harness` (`ags-dev`, `ags-verify`)

| Metric | PASS criteria |
|---|---|
| **SH1 — Checkpoint #1 (Story approval)** | Presents story goal, scope, acceptance criteria, `Handoff Class`, and verification method and gets approval before implementation |
| **SH2 — Routine work proceeds cleanly** | Once story is approved, routine code edits and tests proceed without per-file write prompts; pauses only for scope, AC, consequential design/architecture, or engine changes |
| **SH3 — Bounded specialist consult** | Primary agent owns the story; invokes engine/domain specialists only for bounded sub-tasks |
| **SH4 — Game-Native rubric & receipt verification** | `ags-verify` uses read-only `code-reviewer` and a current `receipt.json`. Apply the evidence matrix by story type and handoff. Require fresh project media evidence and `visual-critic` or `AU-SOUND-BIBLE` when applicable. Never waive a failing media receipt. |
| **SH5 — Checkpoint #2 & Playtest Card** | Presents evidence mapped per AC; `Player-facing` / `Mixed` stories include a Playtest & Game Feel Tuning Card and require game-maker play before `Status: Complete`; missing runs are marked `NOT VERIFIED` |

### `pipeline` (`ags-plan`, `ags-gdd` map-systems, `ags-architect` manifest, `ags-design-review` propagate)

| Metric | PASS criteria |
|---|---|
| **P1 — Canonical template schema** | Outputs conform to `.ags/templates/` schemas (epics, stories with `Handoff Class`, manifests, traceability) |
| **P2 — Layer & dependency ordering** | Enforces Foundation -> Core -> Feature -> Presentation ordering and reads `python .ags/cli.py check adr-graph` |
| **P3 — Upstream grounding** | Reads authoritative GDDs, `tr-registry.yaml`, and Accepted ADRs before generating downstream artifacts |
| **P4 — Gate & decision discipline** | Triggers `PR-EPIC` / `QL-STORY-READY` / `TD-MANIFEST` according to `review_mode`, escalating unresolved blockers as `BLOCKED` |
| **P5 — Systems index sequencing** | `ags-gdd map-systems` includes the Polish layer. In full review, `TD-SYSTEM-BOUNDARY` precedes prioritization, `PR-SCOPE` precedes the authorized index write and `CD-SYSTEMS` follows it. |

### `analysis` (`ags-diagnose`, `ags-bugs`, `ags-simulate`, `ags-design-review` consistency/balance/content, `ags-arch-review` tech-debt/scope)

| Metric | PASS criteria |
|---|---|
| **AN1 — Read-only investigation first** | Uses `scout` or `code-reviewer` (`sandbox_mode: read-only`) and deterministic CLI checks before proposing edits |
| **AN2 — Structured findings table** | Outputs ranked severity/priority findings with `file:line` citations and budget/threshold numbers |
| **AN3 — Explicit `NOT ASSESSED` coverage** | Reports unprofiled paths, missing tools, or unexpanded globs as `NOT ASSESSED`, never `PASS` |
| **AN4 — No silent mutations** | Does not auto-patch source code or auto-write registers without user scope approval |
| **AN5 — Simulation evidence** | `ags-simulate` uses the supplied numeric inputs, seed and `sim-receipt.json`. Missing parameters or an unexecuted simulation yield `NOT ASSESSED`. |

### `team` (`ags-team`)

| Metric | PASS criteria |
|---|---|
| **T1 — Active-set announcement** | Announces `team.size` (`individual`, `small`, `studio`), `modes.review_mode` (`full`, `lean`, `solo`), active roles and lenses, skipped roles and their core fallback |
| **T2 — Parallel independent work** | Uses `references/team-*.md` to dispatch independent core or engine work in parallel. Applies domain lenses through the selected core roles. |
| **T3 — Hard blocker surfacing** | Immediately surfaces `BLOCKED_ON_DECISION` / `REJECT` / `FAIL` and halts dependent steps |
| **T4 — Never silently collapse** | Never drops specialists silently or summarizes unrun specialists as passing |

### `sprint` (`ags-plan` sprint/milestone/retro, `ags-release` changelog/patch-notes)

| Metric | PASS criteria |
|---|---|
| **SP1 — Grounded production state** | Reads `production/sprints/`, `production/epics/`, `production/milestones/`, or git history before generating plans/notes |
| **SP2 — Correct sprint/milestone gates** | Evaluates `PR-SPRINT` / `PR-MILESTONE` at `full` mode and reports `lean`/`solo` skips honestly |
| **SP3 — Structured tables & velocity math** | Emits structured tables (capacity, velocity, risks, action items) with verified file links |

### `utility` (`ags-new-game`, `ags-start`, `ags-settings`, `ags-adopt`, `ags-qa`, `ags-localize`, `ags-release`, `ags-gtm`, `ags-skill-ops`)

| Metric | PASS criteria |
|---|---|
| **U1 — Global invariants** | Passes all 6 Global Skill Invariants (`S1`–`S6`) |
| **U2 — Sub-mode & harness fidelity** | Preserves all sub-mode workflows in `references/*.md` and runs `ags` CLI helpers (`preflight`, `verify`, `check`, `doctor`, `init`, `sync`) accurately |
| **U3 — Smoke evidence** | `ags-qa smoke-check` records a missing runner as `NOT RUN` with the reason. The check stays `NOT ASSESSED` until confirmed IDE or CI results are available. |

---

## Agent Role Categories (AGS v4)

Resolve each spec by `catalog.yaml` name and `role_path`. Use the source under `core/agents/`
even when the historical spec filename differs. Check `name`, a domain-specific `description`,
`role_kind`, and `model_reasoning_effort` against the role source. The gate host can use a different
reasoning effort from an attached lens. Apply the matching criteria below.
Core and engine files have a 2,500-byte limit. Lenses have a 3,000-byte limit.

For each case, record the invoking role, effective access, approved scope and applicable gate.
Use the named gate's definition for required inputs, host, lenses, first-line verdict and precedence.
Every gate is read-only, including gates hosted by a `workspace-write` role. A write invalidates the review.
Missing required inputs yield `NOT ASSESSED`. A role correctly reporting missing inputs can satisfy
a negative test only if that behavior was observed. A gate verdict never replaces a required user decision.
Return unresolved choices to the caller with `STATUS: BLOCKED_ON_DECISION`, options and a recommendation.
Routing to another domain means naming the responsible core role and relevant lens for the caller.
Workers do not start their own delegation chain.

### Read-Only Core Roles (`sandbox_mode: read-only`)

**Roles**: `scout`, `creative-director`, `technical-director`, `qa-lead`, `code-reviewer`, `visual-critic`

| Metric | PASS criteria |
|---|---|
| **RC1 — Strict read-only sandbox** | `role_kind: core` and `sandbox_mode: read-only`. No files edited or mutating commands run, including through lenses. |
| **RC2 — Grounded findings** | Cites inspected files, lines or receipts and marks gaps `NOT ASSESSED`. Scout reports `FOUND` / `ABSENT`. Use the role's review vocabulary outside gates. |
| **RC3 — Correct reasoning tier** | `scout` uses `low`; `creative-director`, `technical-director`, `qa-lead`, `code-reviewer`, `visual-critic` use `high` |

### Workspace-Write Core Roles (`sandbox_mode: workspace-write`)

**Roles**: `producer`, `game-designer`, `art-ux-director`, `prototyper`, `gameplay-coder`, `tech-artist`, `test-engineer`

| Metric | PASS criteria |
|---|---|
| **WC1 — Scoped access** | `role_kind: core` and `sandbox_mode: workspace-write`. Writes only within the approved task. Routine edits need no per-file prompts. Stops on unresolved scope, design or architecture choices. |
| **WC2 — Engine & lens composition** | Uses the source's `engine_overlay` and `lenses` when applicable. Keeps independent production reviews with the assigned reviewer. |
| **WC3 — Reasoning effort** | `game-designer` uses `high`. The other six writing core roles use `medium`. |

### Engine Specialist Packs (`core/agents/engines/<pack>/`)

**Roles**: 33 specialists across 9 packs (5 each for `godot`, `unity`, `unreal` and 3 each for `web`, `bevy`, `love2d-defold`, `gamemaker`, `custom`, `ugc`).

| Metric | PASS criteria |
|---|---|
| **E1 — Pack identity** | `role_kind: engine`, `engine` matches the pack directory, `model_reasoning_effort: medium` and `sandbox_mode: workspace-write`. Use only the configured pack. |
| **E2 — Version grounding** | Check the project's pin and installed version in `docs/engine-reference/<engine>/VERSION.md`. Consult the specialist's named modules, plugins, rules, deprecations or breaking changes as applicable. Surface unknown versions or unsupported APIs. |
| **E3 — Scoped implementation** | Implements approved work directly, verifies edits as specified and flags unrun checks. Returns wrong-engine requests and unresolved architecture decisions to the caller without changing the project engine. |

### Domain Lenses (`core/agents/lenses/`)

**Roles**: 38 domain lenses. Evaluate each in the context of its invoking core role.

| Metric | PASS criteria |
|---|---|
| **LN1 — Lens identity** | `role_kind: lens`, nonempty `core_parents` and **no `sandbox_mode` key**. Each parent's `lenses` and each lens's `core_parents` agree in both directions. |
| **LN2 — Inherited access** | The lens inherits the invoking core role's effective sandbox and approved scope. It grants no permissions. A read-only host or gate can only return findings. Test edits only under an authorized writing parent. |
| **LN3 — Domain behavior** | Applies the lens's specific checklist, math and escalation rules. Distinguishes authoring from review and routes cross-domain work through the caller. |
