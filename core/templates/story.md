# Story [NNN]: [Concise Imperative Story Title]

- **Epic**: `production/epics/[epic-slug]/EPIC.md`
- **Layer**: `[Foundation | Core | Feature | Presentation]`
- **Type**: `[Logic | Integration | Visual/Feel | UI | Asset | Audio | Config/Data]`
- **Status**: `[Ready | Blocked]` *(lifecycle: `Draft | Blocked | Ready | In Progress` -> closed only by `ags-verify`)*
- **Handoff Class**: `[Player-facing | Technical | Mixed]`
- **Estimate**: `[S | M | L]`
- **Manifest Version**: `[YYYY-MM-DD | N/A]`
- **Last Updated**: `[YYYY-MM-DD]`

---

## Context

- **Goal**: [One-sentence outcome for the player or engine module.]
- **GDD**: `design/gdd/[system].md` *(or `design/game-brief.md` at `minimal`)*
- **Requirement**: `TR-[system]-[NNN]`
- **ADR Governing Implementation**: `[docs/architecture/adr-NNNN-slug.md | N/A — reason]` *(List every governing ADR, primary first.)*
- **ADR Decision Summary**: [Bounded summary from governing ADR `## Decision`, or `N/A`.]
- **ADR Version**: `[YYYY-MM-DD | unversioned | N/A]`
- **Control Manifest Rules**: [Applicable layer rules from `docs/architecture/control-manifest.md`, or `N/A`.]
- **Engine | Risk**: `[Engine Name + Version] | [LOW | MEDIUM | HIGH | NOT ASSESSED]`
- **Engine Notes**: [Post-cutoff API caveats from `docs/engine-reference/<engine>/VERSION.md`, or `none`.]

## Acceptance Criteria

*Use the `ags-dev readiness` minimums even for one `fine` objective (`Logic`/`Integration` >= 3, `Visual/Feel`/`UI`/`Asset`/`Audio` >= 2, `Config/Data` >= 1). Add or remove rows to match the distinct checks. Remove these instructions and unused placeholders.*

1. **[AC-1]**: [Given X, when Y, then Z within the stated threshold.]
2. **[AC-2]**: [Second independently testable condition.]
3. **[AC-3]**: [Third independently testable condition.]

## Implementation Notes

- **In-Scope Paths**: `[src/<system>/... | Assets/Scripts/<System>/... | Source/<Module>/<System>/...]`
- **Data / Config Assets**: `[assets/data/... | .tres | ScriptableObject | DataTable]`
- **Key Constraints**: `delta`-time independence, zero hot-path allocations, decoupled UI signals/events.

## Out of Scope

- [Explicitly excluded files, adjacent systems, or future stories — touching these requires pausing at Checkpoint #1.]

## QA Test Cases

- **[TC-1]** (`[Unit | Integration | Smoke | Manual]`): [Arrange / Act / Assert or Setup / Verify / Pass condition.]

## Test Evidence

- **Verification Method**: `[Exact build/test command + evidence path + playable launch steps for Player-facing/Mixed]`
- **Story Type**: `[Logic | Integration | Visual/Feel | UI | Asset | Audio | Config/Data]`
- **Required evidence**: `[Current receipt.json and independent Story Review v1. When the creative gate applies, include media-receipt.json and the full media_hash. Visual/Feel, UI or Player-facing requires viewport PNG (>=320x180) and VC-VISUAL-QA or LF-LOOKDEV-JUICE. Asset requires a sheet or turntable and VC-VISUAL-QA. Audio requires an audio check and AU-SOUND-BIBLE. Otherwise use LP-CODE-REVIEW.]`
- **Status**: `[Pending | Verified FULL | STATIC_ONLY]`
- **Automated Tests**: `[Pending — tests/unit/<system>/<slug>_test.<ext> | Waived at qa.level: minimal]`
- **Run & Visual Observation**: `[Pending — production/qa/evidence/<story-slug>/ | N/A — Technical]`

## Completion Notes

- `[Populated at Checkpoint #2: summary of delivered changes, receipt tree_hash, verification_tier, or explicit STATIC_ONLY / NOT VERIFIED rationale if applicable.]`

<!-- At acceptance, add one visible Story Review: {…} line using Story Review v1 in ags-verify/references/story-done.md.
     Copy story_id, run_id, tree_hash, author_id, evidence_hash and independent reviews for this run.
     For Player-facing or Mixed, add game_maker_acceptance only after the human confirms play and acceptance. -->

## Dependencies

- `[None | production/epics/<epic>/story-MMM-<slug>.md (Status: <current status>)]`
