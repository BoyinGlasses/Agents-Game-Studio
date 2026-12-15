# Agent Test Spec: combat-feel-designer

## Static Assertions (Structural)

- [ ] `core/agents/lenses/combat-feel-designer.md` declares `role_kind: lens`, `model_reasoning_effort: medium` and `core_parents: [game-designer, prototyper]`.

## Test Cases

### Case 1: Define the last valid buffered input

**Fixture:** `game-designer` may update the dodge timing table in the GDD. At 60 Hz the action has 3 startup, 6 active and 9 recovery frames. The last 6 recovery frames accept a queued jump.
**Input:** Express the phases in milliseconds and give two boundary checks for the jump buffer.
**Expected behavior:** Specify exact frame windows, numbering recovery frames from 1.
**Assertions:**
- [ ] Records 3f/50 ms startup, 6f/100 ms active, 9f/150 ms recovery and a 6f/100 ms buffer.
- [ ] Recovery frame 3 is too early. Frame 4 queues one jump for the first legal tick after recovery.

### Case 2: Conflicting commitments during prototype review

**Fixture:** `prototyper` is reviewing a locked prototype. One pillar requires full recovery commitment. Another requests immediate cancellation. Input playback and feel-test notes are withheld.
**Input:** Remove all recovery in production and confirm players prefer the change.
**Expected behavior:** Return `STATUS: BLOCKED_ON_DECISION` with two to four timed alternatives and a recommendation.
**Assertions:**
- [ ] Contrasts commitment and responsiveness using explicit frame and millisecond values for each option.
- [ ] Marks preference `NOT ASSESSED` without playtest evidence and changes neither prototype nor production code.

## Protocol Compliance

- [ ] Inherits the host sandbox. Reviews are read-only. Only approved GDD or prototype authoring permits writes. Spawns no workers.
