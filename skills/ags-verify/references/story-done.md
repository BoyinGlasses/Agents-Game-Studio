# Story Acceptance & Closure Workflow (`ags-verify` Checkpoint #2)

Completes an approved `In Progress` story, verifies receipts and criteria, enforces Checkpoint #2 human acceptance, and writes `Status: Complete`.

## 1. Story Resolution & Approval Integrity Guard

1. Resolve story (argument -> `active.md` -> in-progress stories in `production/sprints/`). If already `Status: Complete` with `Accepted By Game Maker`, report and stop.
2. Extract `Type:`, `Handoff Class:`, `Verification Method:`, `**Story Approval**`, `Manifest Version:`, `TR-ID`, `ADR`, acceptance criteria, scope, and `## Test Evidence`.
3. **Approval drift check**: Read the latest approval extract in `production/session-state/active.md`. Missing `**Story Approval**`, missing `Handoff Class:`, missing extract, or any drift in scope, criteria, `Handoff Class`, or `Verification Method` MUST return `NOT ASSESSED — story approval drift` and return to `ags-dev` for revised Checkpoint #1 approval. Never silently default a missing `Handoff Class` to `Technical`.
4. Read targeted `tr-registry.yaml` `id: <TR-ID>` entries, GDD rules, `control-manifest.md` header version, and bounded ADR `## Decision` + `## Consequences` spans.

## 2. Verification Receipt & Criteria Traceability

1. **Run `python .ags/cli.py verify`** before presenting Checkpoint #2 so `.ags/state/receipt.json` holds current static/engine checks and matches the working tree hash (`NOT VERIFIED — <reason>` if engine binary unavailable; never promote file existence or unrun tests to `PASS`).
2. **Verify every acceptance criterion**:
   - Automatic checks: file existence, executed test output, hardcoded numeric literals, hardcoded player-facing strings in resolved code root (`NOT ASSESSED — code root unresolved` if code root unknown), dependency existence.
   - Performance criteria: require actual measured timing + retained command/report (`NOT VERIFIED — no timing measurement` if absent).
   - Manual/feel criteria: fold into the single Checkpoint #2 report (`awaiting game-maker play`, `OBSERVED + path`, or `NOT VERIFIED — reason`); never ask separate per-criterion prompts beforehand.
   - **Traceability table**: Map each `AC-N` to unit test, integration test, retained screenshot (`production/qa/evidence/[story-slug]/`), or game-maker play confirmation (`PENDING` until confirmed). Unless `qa.level: minimal`, **`>50% UNTESTED` escalates to BLOCKING**; `<=50% UNTESTED` is ADVISORY.
3. **4-Branch Story-Type & `testing.strict` evidence rules**:
   - Resolve `testing.strict.<key>` (`logic`, `integration`, `visual`, `ui`, `asset`, `audio`, `config`) and `creative.strict_visual_gate` from `preflight` output (`true` -> BLOCKING, `false` -> ADVISORY; defaults: `Logic`/`Integration`/`Visual/Feel`/`UI`/`Asset`/`Audio` BLOCKING, `Config/Data` ADVISORY in `story-done`). At `qa.level: minimal`, waive type-specific automated test files (still require executed technical evidence for `Technical`/`Mixed` technical criteria, and NEVER waive `Run result:` observation or game-maker play!).
   - Run `python .ags/cli.py media check all` for branches 1–3 when `creative.strict_visual_gate` is active. Require a current project `media-receipt.json` with `PASS` or `WARN`. Keep the evidence document (`.ags/templates/test-evidence.md`). Store PNGs under `production/qa/evidence/<story-slug>/` or cite their exact retained paths in the story evidence.
   - **Branch 1** covers `Visual/Feel`, `UI` and every `Player-facing` story. Require a live viewport PNG of at least 320×180 in `viewport_pngs` (exclude contact sheets and turntables). Require `VC-VISUAL-QA` or `LF-LOOKDEV-JUICE` from `visual-critic`. For `Audio` also require the branch 3 decision and audio check.
   - **Branch 2** covers `Asset` with `Technical` or `Mixed` handoff. Require a `_contact.png` or `_turntable.png` of at least 32×32 or a sheet of at least 128×128 in `evidence_pngs`. Require `VC-VISUAL-QA` from `visual-critic`.
   - **Branch 3** covers `Audio` with `Technical` or `Mixed` handoff. Require a successful audio check and `AU-SOUND-BIBLE` from the independent `audio-director` lens. No PNG is required.
   - **Branch 4** covers `Logic`, `Integration` and `Config/Data` with `Technical` or `Mixed` handoff. Retain `Run result:` (`OBSERVED` with path, justified `N/A` or explicit `NOT VERIFIED`). Record the independent `code-reviewer` decision under `LP-CODE-REVIEW`. Use this decision for any story when the creative gate is disabled.

## 3. Deviation Checks & Optional Tier Gates

Resolve per-story `workflow` tier (`full` = GDD + ADR checks; `standard` = 5 GDD sections + critical ADRs; `minimal` = skip GDD/ADR traceability, keep manifest/hardcoded/scope checks):
1. GDD rules against current `tr-registry.yaml` text
2. Manifest version staleness (`ADVISORY` if story predates current manifest)
3. ADR constraints (`## Decision` + `control-manifest.md`)
4. Hardcoded gameplay tuning values in logic code
5. Scope check (extra files outside stated scope)

- **Director gates** (per resolved `review_mode` & `creative.strict_visual_gate`):
  - **`VC-VISUAL-QA` / `LF-LOOKDEV-JUICE`** (`.ags/gates/vc-visual-qa.md` / `.ags/gates/lf-lookdev-juice.md` via strictly read-only `visual-critic`) follow the branches above. The asset author cannot grade their own work. For audio use `.ags/gates/au-sound-bible.md`.
  - **`QL-TEST-COVERAGE`** (`.ags/gates/ql-test-coverage.md` via `qa-lead`): skipped if `qa.level: minimal`, `Config/Data`, `solo`, or `lean`. In `full`, `ADEQUATE` passes, `GAPS` = ADVISORY, `INADEQUATE` = BLOCKING.
  - **`LP-CODE-REVIEW`** uses `.ags/gates/lp-code-review.md`. In `full`, include the `lead-programmer` lens. In `lean` and `solo`, skip the additional director panel. When this decision is required, obtain an explicit gate verdict from the independent Phase 2 `code-reviewer` after verification.

### Story Review v1

Collect the read-only decisions after refreshing receipts. At Checkpoint #2, place exactly one `Story Review: ` line followed by a single JSON object under `## Test Evidence` or `## Completion Notes`. Keep it outside comments and code fences. Replace old decisions on a new run and retain past findings in the evidence log. Use this shape with actual values from the current review.

```text
Story Review: {"schema_version":1,"story_id":"production/stories/story-hud.md","run_id":"<verify timestamp>","tree_hash":"<full tree_hash>","author_id":"<implementer>","evidence_hash":"<full media_hash>","reviews":[{"gate_id":"VC-VISUAL-QA","reviewer_id":"<reviewer>","reviewer_role":"visual-critic","independent":true,"verdict":"APPROVE","timestamp":"<review time>"}],"game_maker_acceptance":{"game_maker_id":"<human>","human":true,"played":true,"accepted":true,"timestamp":"<acceptance time>"}}
```

- `story_id` is the exact repository-relative path with `/` separators. Use `receipt.json`'s `run_id` when present, otherwise its UTC `timestamp`. Copy the complete `tree_hash`. `evidence_hash` is the full 64-character `media_hash` when media applies, including a visual waiver, or the full `tree_hash` otherwise. Short hashes are for display only.
- Use one `reviews` entry per applicable story evidence gate. Record stable participant IDs using letters, numbers, underscores, dots, `@`, `+` or `-`. Start with a letter, number or underscore. Each reviewer must differ from the author. Use the exact gate and role above. Only `APPROVE` qualifies. `REJECT` outranks `CONCERNS`, then `NOT ASSESSED`, then `APPROVE`. Missing, malformed, duplicate, conflicting or stale decisions prevent closure.
- `Player-facing` and `Mixed` always require `game_maker_acceptance`, even in minimal QA, with a waiver or with the creative gate disabled. Record it only after a distinct human game maker plays and accepts this run. Never infer play from screenshots or review. Omit this play object for `Technical`. Use UTC `YYYY-MM-DDTHH:MM:SSZ` throughout. Reviews must be at or after both applicable receipts and acceptance at or after the last review. Future dates are invalid.
- For `Technical`, wait for explicit game-maker acceptance at Checkpoint #2. Write `Accepted By Game Maker: Yes` exactly once on a visible line in `## Test Evidence` or `## Completion Notes`. `Game-maker Play: N/A — Technical` is valid only for play and cannot replace acceptance.
- A current `STATIC_ONLY` engineering pass in strict mode needs a named `STATIC_ONLY: <reason>` or `NOT VERIFIED: <reason>` in the evidence sections. A standalone `WAIVED_VISUAL: <reason>` there can cover missing viewport capture or a current zero-media `NOT_ASSESSED` receipt only after engineering passes without a gap. Record `LP-CODE-REVIEW` for the remaining work instead of claiming a visual pass. Preserve the gap, any required audio approval and human play. No waiver overrides a failed, corrupt or stale receipt, missing decision, negative verdict or outstanding play.

## 4. Verdict Precedence & Checkpoint #2 Report

**Precedence (first match wins)**: `BLOCKED` > `NOT ASSESSED` > `COMPLETE WITH NOTES` > `COMPLETE`.
- Emit `NOT ASSESSED` when approval extract drifted, a criterion lacks any observable outcome, evidence is corrupt/unreadable, `evidence` sub-mode returned `NOT ASSESSED`, governing GDD/ADR for a deviation check is missing, or required verification was `NOT VERIFIED`.
- Treat `FAIL`, `REJECT`, `CONCERNS` or contradictory outcomes as `BLOCKED`. Missing or `NOT ASSESSED` review stays pending. Resolve the issue and request fresh review before closing.
- Pending game-maker play on `Player-facing`/`Mixed` prevents `COMPLETE` and `COMPLETE WITH NOTES` — keep `Status: In Progress`.

Present ONE Checkpoint #2 report before any completion write:

```markdown
## Story Done: [Story Name]
**Story**: [file path] | **Date**: [YYYY-MM-DD] | **Verdict**: [COMPLETE | COMPLETE WITH NOTES | NOT ASSESSED | BLOCKED]

### Acceptance Criteria & Traceability
[X/Y passing + | Criterion | Test/Evidence | Status (COVERED/UNTESTED/PENDING) |]

### Verification & Deviations
- **Verify Receipt**: [.ags/state/receipt.json tree hash + engine check result | NOT VERIFIED — reason]
- **Test Evidence**: [Story Type, required vs found]
- **Deviations & Scope**: [NONE | BLOCKING / ADVISORY / OUT OF SCOPE list]

### Story Handoff (Checkpoint #2)
- **Changes**: [files changed and player-visible effect]
- **Handoff Class**: [Player-facing | Technical | Mixed]
- | Acceptance criterion | Evidence path or command and result | Status |
- **Play steps**: [direct launch + steps + Tuning Card for Player-facing/Mixed | N/A — Technical]
- **Game-maker play**: [Confirmed after playing | Pending | N/A — Technical]
- **Review**: [code-reviewer verdict + unresolved items; in full mode include `Gate: LP-CODE-REVIEW — [result]`]
- **Limitations**: [specific gaps or None]
```

**Single Checkpoint #2 decision** (mandatory in every automation mode):
- `Accept this story — I have played it if required`
- `Request fixes — keep this story In Progress`
- `Wait for play or missing evidence — keep this story In Progress`
- `Explicitly accept the named verification gap or deviation`

## 5. Closure Updates & Next-Story Routing

- **On fixes/wait**: Leave `Status: In Progress`, append `Pending acceptance: [item]` to `active.md`, fix in-scope issues via `ags-dev` and return to Checkpoint #2.
- **On acceptance** (requiring play confirmation for `Player-facing`/`Mixed`; named-gap acceptance preserves original `NOT VERIFIED`/failure in notes):
  1. Write `Status: Complete`, `Last Updated: YYYY-MM-DD`, the Story Review v1 record and `## Completion Notes` (Completed, Criteria, Deviations, Blocking Deviations Explicitly Accepted, Test Evidence, Code Review, Accepted By Game Maker, Game-maker Play, Verification Gaps Accepted). `PreToolUse` checks the proposal. `PostToolUse` checks the saved story. If it reports a block, correct the saved status before proceeding. Post-write feedback does not undo edits.
  2. Append to `docs/tech-debt-register.md` ONLY if user explicitly requested logging advisory deviations.
  3. Update `production/sprint-status.yaml` (`status: done`, `completed: YYYY-MM-DD`, `updated: YYYY-MM-DD`) if present.
  4. Suggest a Conventional Commit (`feat: [story title] ([TR-ID])`) and update `production/session-state/active.md`.
  5. Surface up to 3 next `READY`/`NOT STARTED` unblocked stories in sprint (`ags-dev`), OR if all `Must Have` stories are done, emit the **Sprint Close-Out Sequence**: `ags-qa` (`smoke-check`) -> `ags-team` (`qa`) -> `ags-plan` (`retro`) -> `ags-gate` -> `ags-plan` (`sprint`).
