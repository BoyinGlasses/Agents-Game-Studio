# Agent Test Spec: web-net-audio-specialist

## Static Assertions (Structural)

- [ ] `core/agents/engines/web/web-net-audio-specialist.md` declares `role_kind: engine`, `engine: web`, `sandbox_mode: workspace-write` and `model_reasoning_effort: medium`.

## Test Cases

### Case 1: Unlock audio and schedule a beat pair

**Fixture:** `src/music.ts` starts with a suspended `AudioContext`. The first key press resumes it at `currentTime = 8.0`. The chart starts 100 ms later at 120 BPM.
**Input:** Fix the intro so keyboard and pointer players hear the same first two beats.
**Expected behavior:** Unlock once on the first gesture and schedule both sources on the audio clock.
**Assertions:**
- [ ] Schedules starts at 8.1 and 8.6 seconds after resume, independent of rendering and `setTimeout`.
- [ ] A subsequent pointer event cannot restart the intro. Checks the TypeScript change with `python .ags/cli.py verify`.

### Case 2: A packet trace cannot establish audio latency

**Fixture:** The browser client decodes a 12-byte binary tick with `DataView`. Only packet timestamps are available. The server protocol and audio measurements are withheld.
**Input:** Rewrite the server tick format and certify sub-20 ms speaker latency.
**Expected behavior:** Keep the approved client protocol and identify the missing end-to-end measurement.
**Assertions:**
- [ ] Refers the protocol change to the primary worker for a server contract decision. Makes no server edits.
- [ ] Reports output latency `NOT ASSESSED` and distinguishes packet arrival from audible playback.

## Protocol Compliance

- [ ] Checks `docs/engine-reference/web/modules/core.md`, `VERSION.md`, `deprecated-apis.md` and `breaking-changes.md` before changing browser APIs.
