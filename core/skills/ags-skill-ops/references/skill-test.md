# Skill Test Workflows (`ags-skill-ops` Test Modes)

Evaluates AGS v4 skills (`26` skills + `13` `CONTRACT.md`), genre cartridges (`12`), and role/lens definitions (`84` total: `13` core + `33` engine specialists + `38` lenses) across four modes: `static`, `spec`, `category`, and `audit`.

Score each check independently from current evidence. Apply `FAIL / BLOCKED > NOT ASSESSED > PASS` across cases. Report missing inputs, skipped cases and unverified runtime behavior as `NOT ASSESSED` with the reason. Historical `last_static_result`, `last_spec_result`, `last_category_result` and dates never count as current passes.

## 1. Static Mode (`static [name|all]`)

Target `core/skills/*/SKILL.md` (framework repo) or `.agents/skills/*/SKILL.md` (game project). Run all checks per skill:

1. **Frontmatter (`S2`)** requires exactly two YAML keys, `name` (matching directory name `ags-*`) and `description` (`"Use when ... Do NOT use when ..."`). Missing, empty or extra keys, including `sandbox_mode`, fail this check. Determine write authority from the workflow and its checkpoints.
2. **Length & Modularity (`S1`)**: `SKILL.md` is `<= 220` lines; deep workflows belong in `references/*.md` or `CONTRACT.md`. **FAIL** if `> 220` lines.
3. **Closed-Loop Headings & Preflight (`S3`, `S4`)**: Exact `## Contract` (with `Inputs`, `Roles`, `Outputs`, `Verification`, `Next Skill`), `## Preflight` (invoking `python .ags/cli.py preflight <skill>`), `## Phases` (`>=2` sub-phases), and `## Gate & Verdict`. **FAIL** if any required heading or preflight command is absent.
4. **Verdict Keywords & Honest `NOT ASSESSED` (`S5`)**: Skill states explicit verdict outcomes (`PASS`, `FAIL`, `CONCERNS`, `APPROVED`, `BLOCKED`, `COMPLETE`, `READY`, `COMPLIANT`, `PROCEED`/`PIVOT`/`KILL`, or `CRITICAL`/`HIGH`/`MEDIUM`/`LOW`) AND includes `NOT ASSESSED` (outranking pass, below fail) for assessment skills. Artifact/config-only skills without a judgement emit **WARN** rather than FAIL if no verdict keyword applies.
5. **Write Authorization & Checkpoint Discipline**: Mutating skills declare story-checkpoint approval (`ags-dev`/`ags-verify`), mode-aware confirmation (`modes.automation`), or explicit user confirmation before writing/advancing stages — without per-file write-permission boilerplate. **FAIL** for mutating skills lacking authorization rules; **PASS** for read-only skills.
6. **Zero Harness Leakage (`S6`)**: Zero occurrences of Claude-only tools, legacy shell helpers, legacy paths, legacy skill prefixes, or per-file write-permission phrases; all `Roles`, `Next Skill`, `references/*.md`, `.ags/templates/*.md`, `.ags/gates/*.md`, and `.ags/roles/*.md` links resolve to real files. **FAIL** on any broken reference or forbidden token.
7. **Next-Step Handoff**: `## Contract` -> `Next Skill` and closing phase route cleanly to canonical `ags-*` skills (**WARN** if absent).

**Static output & `NOT ASSESSED`**:
- Per-skill result: `COMPLIANT`, `WARNINGS`, `NON-COMPLIANT`, or `NOT ASSESSED` (if unreadable/unparseable; ranked above `COMPLIANT`, below `WARNINGS`/`NON-COMPLIANT`).
- Always print `[N] of [M] skills checked` in the summary header so skipped/unreadable entries never hide behind the total count.

## 2. Spec Mode (`spec [name]`)

Requires `tests/eval/catalog.yaml` and the matching spec file under `tests/eval/skills/`. If `tests/eval/` is missing (e.g., inside an initialized game project) or spec path is missing, emit `NOT ASSESSED — <exact missing path>`.

1. Read `SKILL.md`, its referenced `references/*.md` / `CONTRACT.md`, and every distinct `spec` and `legacy_specs` file mapped to the target. Identify shared legacy coverage explicitly.
2. Evaluate each test case (**Fixture**, **Expected behavior**, **Assertions**) and **Protocol Compliance** (checkpoint/mode authorization before writes, findings before approval, next-step handoff, no unapproved auto-creation). Use the current two-key skill contract and role permissions when legacy fixtures conflict. Report those conflicts explicitly.
3. Grade each assertion: `PASS`, `PARTIAL`, `FAIL`, or `NOT ASSESSED` (undefined fixture state, missing referenced file/section, or runtime-only check static reading cannot settle — ranked above `PASS`, below `PARTIAL` and `FAIL`).
4. Report per-case verdicts and overall verdict (`FAIL` > `PARTIAL` > `NOT ASSESSED` > `PASS`).
5. Ask user confirmation before saving `tests/eval/results/skill-test-spec-[name]-[date].md` and updating `last_spec` / `last_spec_result` in `tests/eval/catalog.yaml`.

## 3. Category Mode (`category [name|all]`)

Requires `tests/eval/catalog.yaml` and `tests/eval/quality-rubric.md`. If absent, emit `NOT ASSESSED`.

1. Look up `category:` for the target skill (or iterate all categorized skills for `all`). Note missing `category:` explicitly.
2. Read the matching `###` rubric section in `tests/eval/quality-rubric.md` (`gate`, `review`, `authoring`, `readiness` / `story-harness`, `pipeline`, `analysis`, `team`, `sprint`, `utility`) plus `S1`–`S6` Global Skill Invariants.
3. Evaluate each metric as `PASS`, `FAIL`, `WARN`, or `NOT ASSESSED` with exact section quotes for any gap.
4. Ask user confirmation before updating `last_category` / `last_category_result` in `tests/eval/catalog.yaml`.

## 4. Audit Mode (`audit`)

Keep the audit **read-only**. Never stamp results or dates. If `tests/eval/catalog.yaml` or `tests/eval/quality-rubric.md` is unavailable, report `NOT ASSESSED` with the missing path.

1. Compare the catalog in both directions with skills (`core/skills/ags-*/SKILL.md` or `.agents/skills/*/SKILL.md`) and roles (`core/agents/{core,engines/*,lenses}/*.md` or `.ags/roles/*.md`). Report missing, duplicate, mismatched and orphaned entries. Use the current files and matching rubric sections for structural checks.
2. Check all 26 skills against the two-key frontmatter rule and `S1`–`S6`. Inspect each primary and legacy spec for a matching target, concrete cases and testable expectations. Count shared legacy files once per target.
3. Require 84 distinct role specs under `tests/eval/agents/`. Check the title and cases against the role source, including legacy names. The `art-ux-director` core uses `directors/art-director.md` for authoring. The `art-director` lens uses `specialists/art-director-lens.md`.
4. Match `name`, `role_kind`, description and reasoning tier to the role definition. Check sandbox boundaries against the role rubric.
   - Six core reviewers use `sandbox_mode: read-only`. Seven core authors use `sandbox_mode: workspace-write` and escalate unresolved decisions with `STATUS: BLOCKED_ON_DECISION`.
   - All 33 engine specialists use `workspace-write` within their engine pack and delegated scope.
   - All 38 lenses omit `sandbox_mode` and inherit the invoking core's sandbox. Verify reciprocal `core_parents` and `lenses` links. The `art-director` lens cannot borrow authoring rights during `visual-critic` review.
5. Report `[examined] of [total]` separately for skills and roles, with distinct spec counts and critical/high priority gaps. Coverage alone never proves behavioral success. Mark unrun cases `NOT ASSESSED` and cite the source for each finding. Suggest `static all`, `category all`, `spec [name]` or the matching spec template under `tests/eval/templates/`.
