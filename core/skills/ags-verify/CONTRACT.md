# ags-verify — Verification, Code Review & Closure Contract

## Role in Pipeline
Owns final quality verification (`code-review` via read-only `code-reviewer` + Game-Native Rubric, `python .ags/cli.py verify` static/engine receipts, deep `evidence` quality audits) and Checkpoint #2 game-maker story acceptance (`story-done`). Only `ags-verify` may write `Status: Complete` on story files.

## Inputs
- `In Progress` story file with `**Story Approval**: YYYY-MM-DD`, `Handoff Class:`, `Verification Method:`, `Type:`, acceptance criteria, scope, and `## Test Evidence`.
- `production/session-state/active.md` (must contain a matching approval extract with unchanged scope, criteria, `Handoff Class`, and `Verification Method`; drift yields `NOT ASSESSED — story approval drift` and routes back to `ags-dev`).
- Changed code under resolved code root, test files under `tests/`, retained evidence in `production/qa/evidence/`, `design/art/style-bible.yaml`, `docs/architecture/{tr-registry.yaml,control-manifest.md,adr-*.md}`, `design/gdd/`.
- Explicit game-maker acceptance at Checkpoint #2 in every automation mode. `Player-facing` and `Mixed` also require human play confirmation.

## Preconditions & Anti-Hallucination
- Every verdict vocabulary includes `NOT ASSESSED` ranking strictly **above** pass (`COMPLETE`/`APPROVED`/`ADEQUATE`) and **below** failure (`BLOCKED`/`CHANGES REQUIRED`/`MISSING`/`INCOMPLETE`).
- Require executed evidence for each technical criterion. Record unrun checks as `NOT VERIFIED — <reason>`. File existence never proves execution.
- Use `sandbox_mode: read-only` for reviews. Independently verify specialist claims against `path:line` or evidence (`VERIFIED` vs `UNVERIFIED — specialist claim`).
- Every story requires a current `receipt.json` (schema 2, `PASS`). Under `modes.rigor: full` or `testing.strict.logic: true`, a `STATIC_ONLY` pass needs `STATIC_ONLY: <reason>` or `NOT VERIFIED: <reason>` in `## Test Evidence` or `## Completion Notes`.

## Evidence and independent decisions
With `creative.strict_visual_gate` active, apply the first matching row. Rows 1–3 require a current `media-receipt.json` (schema 1, `scope: project`, `PASS` or `WARN`) with matching checks. With the gate disabled, use row 4 for all stories.

| Story | Required evidence | `gate_id` and `reviewer_role` |
|---|---|---|
| `Visual/Feel`, `UI` or any `Player-facing` | Live viewport PNG ≥320×180 in `viewport_pngs` | `VC-VISUAL-QA` or `LF-LOOKDEV-JUICE` by `visual-critic`. Player-facing audio also requires row 3. |
| `Asset` with `Technical` or `Mixed` handoff | `_contact.png` or `_turntable.png` ≥32×32, or sheet ≥128×128 in `evidence_pngs` | `VC-VISUAL-QA` by `visual-critic` |
| `Audio` | Successful audio check | `AU-SOUND-BIBLE` by the independent `audio-director` lens |
| `Logic`, `Integration` or `Config/Data` with `Technical` or `Mixed` handoff | Engineering receipt and `Run result:` | `LP-CODE-REVIEW` by `code-reviewer`, including in `lean` and `solo` |

A standalone `WAIVED_VISUAL: <reason>` in either evidence section covers only missing viewport capture or a current zero-media `NOT_ASSESSED` receipt after engineering passes without a strict `STATIC_ONLY` gap. Require `LP-CODE-REVIEW` in place of visual approval. Keep the media receipt, any required audio check and approval, and human play.

## Story Review v1
- At acceptance, write exactly one visible `Story Review: {…}` JSON line under `## Test Evidence` or `## Completion Notes`, outside comments and code fences. Follow the [v1 example](references/story-done.md#story-review-v1). Replace the previous run's record and retain earlier findings in the evidence log.
- Set `schema_version` to `1`, `story_id` to the exact repository-relative path with `/`, and `author_id` to the implementer. Copy `run_id` (fallback `timestamp`) and full `tree_hash` from `receipt.json`. Use the full 64-character `media_hash` as `evidence_hash` whenever media applies, including waivers (short `media_hash[:8]` prefixes are for human prose display only and are rejected in Story Review v1 JSON). Otherwise use the full `tree_hash`.
- In `reviews`, include each applicable `gate_id` once with its exact `reviewer_role`, a `reviewer_id` distinct from `author_id`, `independent: true`, `verdict` and `timestamp`. Only `APPROVE` qualifies. Gate precedence is `REJECT` > `CONCERNS` > `NOT ASSESSED` > `APPROVE`.
- `FAIL`, `REJECT`, `CONCERNS` or conflicting outcomes mean `BLOCKED`. Missing or `NOT ASSESSED` decisions stay pending. Named-gap acceptance cannot override failed, stale or corrupt receipts, missing, malformed, duplicate or stale decisions, negative verdicts or pending play.
- `Player-facing` and `Mixed` always require separate `game_maker_acceptance`, even under minimal QA, a waiver or a disabled creative gate. The human `game_maker_id` must differ from the author and every reviewer. Record `human: true`, `played: true`, `accepted: true` and `timestamp` only after they play and accept this run. Screenshots never prove play. Omit this object for `Technical`.
- Use UTC `YYYY-MM-DDTHH:MM:SSZ`. Reviews must be at or after all applicable receipts and acceptance at or after the last review. Reject future timestamps.

## Outputs & Immutability
| Artifact | Write Authority | Rule |
|---|---|---|
| Source & test code | **Read-only** in `ags-verify` | Return in-scope fix requests to primary agent (`ags-dev`); never modify code in `code-review` or `evidence` modes. |
| `.ags/state/receipt.json` & `.ags/state/media-receipt.json` | `python .ags/cli.py verify` / `python .ags/cli.py media check all` | Refresh applicable receipts after input changes and before gate decisions. Never edit directly. |
| Story file | Checkpoint #2 acceptance only | Present one handoff report and await a single decision. Keep `Status: In Progress` on fixes, wait or missing approvals. On acceptance write `Status: Complete`, `Last Updated`, Story Review v1 and `## Completion Notes` including `Accepted By Game Maker`, play status and original gaps or overrides. |
| `production/sprint-status.yaml` | Checkpoint #2 acceptance only | Set matching story `status: done`, `completed: YYYY-MM-DD`, `updated: YYYY-MM-DD` if file exists. |
| `production/session-state/active.md` | Always updated | Record review verdict, `Pending acceptance:` if unfinished, or final acceptance, play status, gaps, and next story. |
| `docs/tech-debt-register.md` / `production/qa/evidence-review-[date].md` | User-confirmed optional writes | Append advisory tech debt or persist deep evidence review only when explicitly requested/approved by user. |

`PreToolUse` checks the proposal. `PostToolUse` checks the saved story without undoing edits. If blocked, correct the saved status before updating sprint or session completion.

## Downstream
- Accepted story -> `ags-dev` for next ready story in sprint, or `ags-qa` (`smoke-check`) -> `ags-team` (`qa`) -> `ags-plan` (`retro`) -> `ags-gate` -> `ags-plan` (`sprint`) when all `Must Have` stories are done.
