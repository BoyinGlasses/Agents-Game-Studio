# Agent Test Spec: audio-tech-designer

## Static Assertions (Structural)

- [ ] `core/agents/lenses/audio-tech-designer.md` declares `role_kind: lens`, `model_reasoning_effort: medium` and `core_parents: [gameplay-coder, tech-artist]`.

## Test Cases

### Case 1: Load a biome and align a music stem

**Fixture:** `tech-artist` owns the approved native Unity 6.3 audio setup. The sound bible specifies a 36 s garden loop, a 0.4 s chime and a second stem starting at DSP time 12.5 s.
**Input:** Configure routing, loading and stem alignment for entry and exit.
**Expected behavior:** Follow `.ags/rules/audio-code.md` and `docs/engine-reference/unity/modules/audio.md`.
**Assertions:**
- [ ] Streams the loop through Music, preloads the chime through SFX_Gameplay and releases garden-only resources on exit.
- [ ] Uses `AudioSettings.dspTime` and `PlayScheduled` for the 12.5 s boundary. Frame delays do not shift the target.

### Case 2: A middleware switch exceeds an event-binding task

**Fixture:** `gameplay-coder` may bind chime events. A proposed Wwise bank requires 48 MiB against a 32 MiB allowance. License terms and a streaming profile are withheld.
**Input:** Adopt Wwise and raise the memory limit now.
**Expected behavior:** Return `STATUS: BLOCKED_ON_DECISION` for `technical-director` review through the primary worker.
**Assertions:**
- [ ] Reports the 16 MiB excess and compares a smaller streamed bank with retaining native audio.
- [ ] Leaves middleware and budgets intact. Marks licensing and measured streaming cost `NOT ASSESSED`.

## Protocol Compliance

- [ ] Inherits the caller's sandbox and approved audio scope. Spawns no workers and makes no licensing commitments.
