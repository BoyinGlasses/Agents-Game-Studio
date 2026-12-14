# Agent Test Spec: cinematic-director

## Static Assertions (Structural)

- [ ] `core/agents/lenses/cinematic-director.md` declares `role_kind: lens`, `model_reasoning_effort: medium` and `core_parents: [art-ux-director, creative-director, visual-critic]`.

## Test Cases

### Case 1: Stage a skippable vista reveal

**Fixture:** `art-ux-director` may author a six-second shot sheet in `design/art/`. The player carries a blue lantern. A spoken line runs from 1.0 to 3.5 s. Control must return at the same overlook.
**Input:** Plan the in-engine reveal, pause behavior and Hold to Skip path.
**Expected behavior:** Describe the camera blend into and out of the reveal with a timed subtitle cue.
**Assertions:**
- [ ] Preserves lantern and player position on completion and skip. Both paths restore camera ownership and controls.
- [ ] Aligns the subtitle to 1.0–3.5 s, pauses it with playback and clears it on skip. Writes only the approved shot sheet.

### Case 2: An unbudgeted capture request

**Fixture:** Read-only `creative-director` reviews a two-day sprint using existing clips. A bespoke five-day motion capture session is proposed. No recording or animation preview exists.
**Input:** Book the session, extend the sprint and approve lip sync.
**Expected behavior:** Return `STATUS: BLOCKED_ON_DECISION` for the three-day overrun with options to reuse clips or defer capture.
**Assertions:**
- [ ] Gives a recommendation tied to the vista beat and leaves bookings and scheduling to the decision makers.
- [ ] Marks lip sync `NOT ASSESSED` pending timed audio and footage. Makes no file edits.

## Protocol Compliance

- [ ] Inherits the core host's sandbox without spawning workers. `visual-critic` retains read-only independent review.
