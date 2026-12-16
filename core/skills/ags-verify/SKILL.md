---
name: ags-verify
description: "Use when reviewing implemented code, auditing test/evidence quality, or running final Checkpoint #2 verification and closure on an approved story. Do NOT use when starting or implementing a story (-> ags-dev), running sprint QA suites (-> ags-qa), or advancing a project phase (-> ags-gate)."
---

# Code Review, Test Evidence Audit & Story Acceptance

Closes the Story Checkpoint Harness loop via read-only `code-reviewer` review (Game-Native Rubric), `python .ags/cli.py verify` static/engine verification receipts, deep test-evidence quality audit, and Checkpoint #2 game-maker acceptance. Only `ags-verify` may write `Status: Complete`.

## Contract
- **Inputs**: Approved story (`Status: In Progress`, `**Story Approval**`, `Type:`, `Handoff Class:`, `Verification Method:`, `## Test Evidence`), `production/session-state/active.md`, changed source files under code root, `tests/`, `production/qa/evidence/`, `design/art/style-bible.yaml`, `docs/architecture/{tr-registry.yaml,control-manifest.md,adr-*.md}`, `design/gdd/`, `project.yaml` / `project.local.yaml`
- **Roles**: The primary agent coordinates read-only decisions from `code-reviewer`, `visual-critic` and the independent `audio-director` lens. Consult `qa-lead`, `test-engineer`, `tech-artist`, `scout`, the `lead-programmer` and `security-engineer` lenses and configured engine specialists as needed.
- **Outputs**: Read-only review report, `.ags/state/receipt.json`, `.ags/state/media-receipt.json` when applicable, Checkpoint #2 Story Handoff report, accepted story with Story Review v1 and `## Completion Notes`, `production/sprint-status.yaml` (`done`), `production/session-state/active.md`, optional `production/qa/evidence-review-[date].md` and `docs/tech-debt-register.md`
- **Verification**: Bind independent gate approvals to the current story, run and full receipt hashes. Require separate game-maker acceptance for every story and confirmed play for `Player-facing` and `Mixed`.
- **Next Skill**: `ags-dev` (for next ready story or revised scope approval), `ags-qa` (sprint smoke/QA close-out), `ags-gate` (phase advance after `ags-qa` sign-off), `ags-arch-review` (if tech debt logged)

## Preflight

Run once at startup and hold the resolved config:

```bash
python .ags/cli.py preflight ags-verify [story-path-or-scope] --brief
```

- **Modes**:
  - `story` / default (`[story-path]`): runs internal `code-review` + `verify` receipt + `story-done` Checkpoint #2 closure in one flow.
  - `code-review [files] [story-path]`: strictly read-only Game-Native code review (`code-reviewer` + bounded specialists). Returns verdict to primary agent without routine user menu.
  - `evidence [story-path|sprint|system-name]`: deep test-file and manual-evidence quality review ([references/test-evidence-review.md](references/test-evidence-review.md)).
- **Overrides**: `--review [full|lean|solo]` overrides `modes.review_mode`. Resolve `workflow` per story via GDD filename stem (`workflow_overrides.system_overrides.<stem>`). Checkpoint #2 acceptance applies in **every** automation mode (`collaborative`, `guided`, `autonomous`).
- **Persona Load**: Read the active `preflight.roles` persona brief (`.ags/roles/<role>.md` plus relevant `lenses`/`engine` roles) before Phase 1, emit `Active Persona(s): ...`, and pass `python .ags/cli.py brief ags-verify --role <role>` when delegating read-only review roles via native harness subagents.

## Phases

### Phase 1: Input & Approval-Drift Guard
1. Resolve target story (argument, else `production/session-state/active.md`, else `In Progress` stories in `production/sprints/`). If already `Status: Complete` with `Accepted By Game Maker`, report acceptance and stop.
2. Check **insufficient input**: list required inputs (`FOUND` / `ABSENT`). An absent input yields `NOT ASSESSED — NO DATA`; zero stories in `evidence` scope stops with `NOT ASSESSED — no stories in scope`.
3. **Approval integrity**: Verify `**Story Approval**`, `Handoff Class:`, `Verification Method:`, and the latest `active.md` approval extract. If missing or if scope, criteria, class, or method drifted, emit `NOT ASSESSED — story approval drift` and return to `ags-dev` for Checkpoint #1. Require unambiguous `Type:` and `Handoff Class:`. Never default to `Technical`.
4. Load targeted `tr-registry.yaml` `id: <TR-ID>` entries, GDD rules/criteria, `control-manifest.md` header version, and bounded ADR `## Status` + `## Decision` / `## Consequences` sections.

### Phase 2: Read-Only Code Review & Verification Receipt
1. **Run `code-reviewer`** (`sandbox_mode: read-only`) against [references/code-review.md](references/code-review.md) using the **Game-Native Engine-Idiomatic Rubric** (engine composition/signals/subsystems, data-driven tuning, cohesive units, zero hot-path allocations/`delta` discipline, testability seams, ADR/manifest compliance).
2. Consult `specialists.*` (`null` = UNSET) or `test-engineer` only for bounded questions; record skipped checks by name (`Engine validation: NOT ASSESSED — no engine configured` when unset). Independently verify every specialist claim (`VERIFIED` vs `UNVERIFIED — specialist claim`).
3. Fix in-scope `CHANGES REQUIRED` issues via `ags-dev` and rerun checks. Pause immediately if an unresolved ADR/scope/engine decision arises.
4. Run `python .ags/cli.py verify` after all input changes. Require a current `PASS` in `.ags/state/receipt.json`. Passing tests or compilation yield `FULL`. For `STATIC_ONLY` under `modes.rigor: full` or `testing.strict.logic: true`, rerun with `commands.test` or the engine compiler, or record `STATIC_ONLY: <reason>` or `NOT VERIFIED: <reason>` in `## Test Evidence` or `## Completion Notes`.

### Phase 3: Criteria, Deviations & Evidence Evaluation
1. Map each criterion to executed evidence or confirmed play. Mark outstanding play `PENDING` and unrun checks `NOT VERIFIED — <reason>`. Apply `qa.level` and `testing.strict.<key>`. Minimal QA still requires `Run result:`, evidence for technical criteria and any required play.
2. Check GDD rules, manifest staleness, ADR constraints, hardcoded values and scope per workflow tier.
3. With `creative.strict_visual_gate` active, run `python .ags/cli.py media check all` for rows 1–3. Require a current project `media-receipt.json` with `PASS` or `WARN` and matching checks. Keep PNGs under `production/qa/evidence/<story-slug>/` or cite their exact retained paths in the story evidence. With the gate disabled, use row 4 for every story.

| Story (first match) | Evidence | Required gate and reviewer role |
|---|---|---|
| `Visual/Feel`, `UI` or any `Player-facing` | Live viewport PNG ≥320×180 in `viewport_pngs`, excluding contact sheets and turntables | `VC-VISUAL-QA` or `LF-LOOKDEV-JUICE` by `visual-critic`. Player-facing audio also requires row 3. |
| `Asset` (`Technical` or `Mixed`) | `_contact.png` or `_turntable.png` ≥32×32, or sheet ≥128×128 in `evidence_pngs` | `VC-VISUAL-QA` by `visual-critic` |
| `Audio` | Successful audio check | `AU-SOUND-BIBLE` by `audio-director` |
| `Logic`, `Integration`, `Config/Data` (`Technical` or `Mixed`) | Engineering receipt and `Run result:` | `LP-CODE-REVIEW` by `code-reviewer` |

Use a standalone `WAIVED_VISUAL: <reason>` in either evidence section only after engineering passes without a strict `STATIC_ONLY` gap. It covers missing viewport capture or a current zero-media `NOT_ASSESSED` receipt. Require `LP-CODE-REVIEW` in place of visual approval. Preserve the gap, media hash, required audio check and approval, and human play.

### Phase 4: Independent Story Review v1
1. After refreshing receipts, request the applicable read-only decisions using [Story Review v1](references/story-done.md#story-review-v1). Pass `schema_version: 1`, `story_id` (exact repository-relative path with `/`), `author_id`, and the verification receipt's `run_id` (fallback `timestamp`) and full `tree_hash`. Set `evidence_hash` to the full 64-character `media_hash` when media applies, including waivers, or the full `tree_hash` otherwise. Short hashes are for display only.
2. Collect one `reviews` entry per applicable gate with `gate_id`, `reviewer_id` distinct from the author, exact `reviewer_role`, `independent: true`, `verdict` and `timestamp` at or after all applicable receipts. Use UTC `YYYY-MM-DDTHH:MM:SSZ` throughout. Reject future timestamps. Only `APPROVE` qualifies. Never infer a gate decision from a code-review report.
3. In `full` review, include the `lead-programmer` lens for `LP-CODE-REVIEW` and `qa-lead` for `QL-TEST-COVERAGE` (skip coverage for minimal QA or `Config/Data`). Keep additional panel results in the report. `lean` and `solo` skip only the extra panel. Obtain any required `LP-CODE-REVIEW` from the Phase 2 `code-reviewer` after verification.

### Phase 5: Checkpoint #2 — Game-Maker Acceptance & Closure
1. Present one **Story Handoff & Completion Report** with changes, each criterion's evidence or named gap, review verdicts, deviations and limitations. Include play steps and the Playtest & Game Feel Tuning Card for `Player-facing` and `Mixed` (`N/A — Technical` otherwise).
2. Wait for one explicit game-maker decision in every automation mode (`Accept` / `Request fixes` / `Wait for play or missing evidence` / `Explicitly accept named gap`). On fixes, wait or missing approval, keep `Status: In Progress` and record `Pending acceptance:` in `active.md`.
3. For `Player-facing` and `Mixed`, record separate `game_maker_acceptance` only after a human distinct from the author and all reviewers plays and accepts this run. Include `game_maker_id`, `human: true`, `played: true`, `accepted: true` and `timestamp` at or after the last review. Screenshots never prove play. For `Technical`, omit this object and still require explicit acceptance.
4. After acceptance and all required approvals, write `Status: Complete`, `Last Updated` and `## Completion Notes` with `Accepted By Game Maker`, play status and original gaps or deviations accepted. Write exactly one visible `Story Review: {…}` JSON line under `## Test Evidence` or `## Completion Notes`, outside comments and code fences. Replace prior decisions and retain past findings in the evidence log.
5. `PreToolUse` checks the proposal. If `PostToolUse` blocks the saved story, correct its status before proceeding. After successful closure, update `production/sprint-status.yaml` if present and `active.md`. Surface the next ready story or sprint close-out sequence.

## Gate & Verdict

- **Story Review v1** ranks `REJECT` > `CONCERNS` > `NOT ASSESSED` > `APPROVE`. No named gap overrides a failed, corrupt or stale receipt, a missing, malformed, duplicate or stale decision, a negative verdict or outstanding play.
- **Story closure** ranks `BLOCKED` > `NOT ASSESSED` > `COMPLETE WITH NOTES` > `COMPLETE`.
  - `BLOCKED` covers failing criteria, missing blocking evidence, `>50% UNTESTED` unless QA is minimal, `CHANGES REQUIRED`, `FAIL`, `REJECT`, `CONCERNS`, conflicting decisions or a `Proposed` ADR.
  - `NOT ASSESSED` covers approval drift, unevaluable criteria, unreadable evidence, missing governing GDD/ADR, missing or unassessed review, `NOT ASSESSED` evidence audit or required execution marked `NOT VERIFIED`.
  - Pending play prevents both completion verdicts. Resolve blockers and obtain fresh decisions before closure.
- **Verdict Precedence (`code-review` sub-mode)**: `CHANGES REQUIRED` > `NOT ASSESSED` > `APPROVED WITH SUGGESTIONS` > `APPROVED`.
- **Verdict Precedence (`evidence` sub-mode)**: `MISSING` / `INCOMPLETE` > `NOT ASSESSED` > `ADEQUATE`. Full contract in [CONTRACT.md](CONTRACT.md).
