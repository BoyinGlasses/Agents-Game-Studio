# Epic: [System Name]

- **Epic Slug**: `[epic-slug]`
- **Layer**: `[Foundation | Core | Feature | Presentation]`
- **GDD**: `design/gdd/[system].md` *(or `design/game-brief.md` at `minimal`)*
- **Architecture Module**: `[Module name in docs/architecture/architecture.md, or N/A at minimal]`
- **Status**: `Ready`
- **Stories**: `Not yet created — run ags-plan stories [epic-slug]`

---

## Overview

[Concise summary of player/technical value delivered by this epic, scaled to `docs.density`.]

## Governing ADRs

| ADR ID | Title | Status | Key Constraint |
|---|---|---|---|
| `ADR-NNNN` | [Decision title] | `Accepted` | [One-line non-negotiable implementation rule] |

## GDD Requirements

| TR-ID | Requirement Summary | Target Story |
|---|---|---|
| `TR-[system]-001` | [Testable system requirement] | `TBD` |

## Stories

*Populated by `ags-plan stories [epic-slug]` (`# | Story | Type | Status | ADR`).*

## Definition of Done

- All child stories verified and accepted via `ags-verify` with fresh `.ags/state/receipt.json`.
- Required automated tests under `tests/` (or engine test root) and retained visual/play evidence under `production/qa/evidence/` complete per `qa.level` and `testing.strict`.
- Zero open S1/S2 defects blocking this system.

## Next Step

Run `ags-plan stories [epic-slug]` to decompose this epic into implementable story files.
