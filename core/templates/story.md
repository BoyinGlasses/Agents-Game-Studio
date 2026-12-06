# Story [NNN]: [Concise Imperative Story Title]

- **Epic**: `production/epics/[epic-slug]/EPIC.md`
- **Layer**: `[Foundation | Core | Feature | Presentation]`
- **Type**: `[Logic | Integration | Visual/Feel | UI | Asset | Audio | Config/Data]`
- **Status**: `Ready` *(lifecycle: `Draft | Blocked | Ready | In Progress` -> closed only by `ags-verify`)*
- **Handoff Class**: `[Player-facing | Technical | Mixed]`
- **Estimate**: `[S | M | L]`
- **Manifest Version**: `[YYYY-MM-DD | N/A]`
- **Last Updated**: `[YYYY-MM-DD]`

---

## Context

- **Goal**: [One-sentence outcome for the player or engine module.]
- **GDD**: `design/gdd/[system].md` *(or `design/game-brief.md` at `minimal`)*
- **Requirement**: `TR-[system]-[NNN]`
- **ADR Governing Implementation**: `[docs/architecture/adr-NNNN-slug.md | N/A — reason]`
- **ADR Decision Summary**: [Bounded summary from governing ADR `## Decision`, or `N/A`.]
- **ADR Version**: `[YYYY-MM-DD | unversioned | N/A]`
- **Control Manifest Rules**: [Applicable layer rules from `docs/architecture/control-manifest.md`, or `N/A`.]
- **Engine | Risk**: `[Engine Name + Version] | [LOW | MEDIUM | HIGH | NOT ASSESSED]`
- **Engine Notes**: [Post-cutoff API caveats from `docs/engine-reference/<engine>/VERSION.md`, or `none`.]

## Acceptance Criteria

1. **[AC-1]**: [Binary, measurable pass/fail condition — e.g.,Given X, When Y, Then Z within threshold.]
2. **[AC-2]**: [Second measurable criterion.]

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
- **Required evidence**: `[Logic/Integration/Config: tests + receipt.json | Visual/Feel/UI/Player-facing: viewport PNG (>=320x180) + media-receipt.json + VC-VISUAL-QA/LF-LOOKDEV-JUICE + media_hash[:8] | Asset: _contact/_turntable PNG + media-receipt.json + VC-VISUAL-QA + media_hash[:8] | Audio: media-receipt.json + AU-SOUND-BIBLE + media_hash[:8]]`
- **Status**: `[Pending | Verified FULL | STATIC_ONLY]`
- **Automated Tests**: `[Pending — tests/unit/<system>/<slug>_test.<ext> | Waived at qa.level: minimal]`
- **Run & Visual Observation**: `[Pending — production/qa/evidence/<story-slug>/ | N/A — Technical]`

## Completion Notes

- `[Populated at Checkpoint #2: summary of delivered changes, receipt tree_hash, verification_tier, or explicit STATIC_ONLY / NOT VERIFIED rationale if applicable.]`

## Dependencies

- `[None | production/epics/<epic>/story-MMM-<slug>.md (Status: Ready/Done)]`
