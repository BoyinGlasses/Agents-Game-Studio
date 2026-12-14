# Test Evidence: [Story Title]

> **Story**: `[path to story file]`
> **Story Type**: [Visual/Feel | UI | Asset | Audio]
> **Verification Run**: [`run_id` or UTC `timestamp` and full `tree_hash` from `.ags/state/receipt.json`]
> **Media Receipt Hash**: [full `media_hash` from `.ags/state/media-receipt.json` (`scope: project`)]
> **Date**: [date]
> **Tester**: [who performed the test]
> **Build / Commit**: [version or git hash]

---

## What Was Tested

[One paragraph describing the feature or behaviour that was validated. Include
the acceptance criteria numbers from the story that this evidence covers.]

**Acceptance criteria covered**: [AC-1, AC-2, AC-3]

---

## Acceptance Criteria Results

| # | Criterion (from story) | Result | Notes |
|---|----------------------|--------|-------|
| AC-1 | [exact criterion text] | PASS / FAIL | [any observations] |
| AC-2 | [exact criterion text] | PASS / FAIL | |
| AC-3 | [exact criterion text] | PASS / FAIL | |

---

## Screenshots / Video

List all captured evidence below. Store files in the same directory as this
document or in `production/qa/evidence/[story-slug]/`.

**The file must actually be on disk.** Visual/Feel, UI, Asset, and Audio gates are BLOCKING by
default when `creative.strict_visual_gate` is active: `Visual/Feel` / `UI` / `Player-facing`
stories require at least one `>= 320x180` viewport screenshot in `viewport_pngs` (not only
`_contact.png`/`_turntable.png`), `Asset` stories accept `_contact.png`/`_turntable.png` in
`evidence_pngs`, and `Audio` stories require a successful audio check and `AU-SOUND-BIBLE`
approval. Player-facing audio also requires a viewport and visual approval.

| # | Filename | What It Shows | Acceptance Criterion |
|---|----------|--------------|----------------------|
| 1 | `[filename.png]` | [brief description of what is visible] | AC-1 |
| 2 | `[filename.png]` | | AC-2 |

*If video: note the timestamp and what it demonstrates.*

---

## Test Conditions

- **Game state at start**: [e.g., "fresh save, player at level 1, no items"]
- **Platform / hardware**: [e.g., "Windows 11, GTX 1080, 1080p"]
- **Framerate during test**: [e.g., "stable 60fps" or "~45fps — within budget"]
- **Any special setup required**: [e.g., "dev menu used to trigger specific state"]

---

## Observations

[Anything noteworthy that didn't cause a FAIL but should be recorded. Examples:
minor visual jitter, frame dip under load, behaviour that technically passes
but felt slightly off. These become candidates for polish work.]

- [Observation 1]
- [Observation 2]

If nothing notable: *No significant observations.*

---

## Sign-Off

All roles must sign off before the story can be marked COMPLETE via `ags-verify`.
Visual/Feel, UI, and Asset stories require independent read-only `visual-critic` sign-off
(`VC-VISUAL-QA` / `LF-LOOKDEV-JUICE`, never self-graded by `art-ux-director` or `tech-artist`).
Audio stories require `AU-SOUND-BIBLE` sign-off from the `audio-director` lens.

**Solo developers**: independent review can be performed via the read-only `visual-critic` role
after running `python .ags/cli.py media check all`.

| Role | Participant ID | UTC timestamp | Verdict and full evidence hash |
|------|----------------|---------------|--------------------------------|
| Developer (implemented) | | | [ ] Approved |
| Visual Critic / Audio Director | | | [gate ID, verdict, full `media_hash`, evidence paths] |
| QA Lead | | | [ ] Approved |

Keep the story `In Progress` for a deferred, missing, negative or conflicting decision.
Only an independent `APPROVE` qualifies. At Checkpoint #2 copy the decisions into a single
`Story Review: {…}` JSON line in the story using the v1 format in `ags-verify/references/story-done.md`.
For `Player-facing` and `Mixed` record the game maker's own play and acceptance separately
in `game_maker_acceptance` after review. A screenshot or a reviewer cannot confirm human play.

---

*Template: `.ags/templates/test-evidence.md`*
*Used for: Visual/Feel, UI, Asset, and Audio story type evidence records*
*Location: `production/qa/evidence/[story-slug]-evidence.md`*
