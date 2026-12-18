# Skill Test Spec: ags-team

## Skill Summary

`ags-team audio` coordinates direction, sound design, accessibility and technical planning. Code integration requires an approved story.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-team`](../../../../core/skills/ags-team/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-team/references/team-audio.md) for the cases below.

## Test Cases

### Case 1: Happy Path — All steps complete, audio design document saved

**Fixture:**
- A studio team has `design/gdd/combat.md`, `design/audio/sound-bible.md`, an asset list and a pinned Godot engine.
- The combat audio story is approved and In Progress.
- The user approves the design, and the engine and media checks succeed.

**Input:** `ags-team audio combat`

**Expected behavior:** Agree on tone and priorities. Run SFX design and accessibility review concurrently. Check the bus plan against the engine in parallel with technical design. Integrate only within the approved story, verify and present the compiled document.

**Assertions:**
- [ ] The event list includes triggers, mixing, voice limits and visual alternatives for critical cues.
- [ ] The approved `design/audio/audio-combat.md` and implementation tasks exist.
- [ ] Verification includes `AU-SOUND-BIBLE` and the full 64-char `media_hash` for the Audio handoff.
- [ ] The audio direction uses the existing Sound Bible before sound design starts.
- [ ] The sound and accessibility work starts concurrently, followed by parallel technical and engine checks.
- [ ] The summary includes event count, estimated assets and unresolved cross-role questions.

---

### Case 2: Accessibility Gap — Critical gameplay audio event has no visual fallback

**Fixture:**
- The stealth GDD uses `EnemyNearbyAlert` as its only off-screen warning.
- The studio accessibility reviewer finds no icon or caption.
- No alternative is approved.

**Input:** `ags-team audio stealth`

**Expected behavior:** Surface the blocking gap before integration. Present alternatives for a visible cue or caption and request a decision.

**Assertions:**
- [ ] The finding names the event and missing equivalent.
- [ ] No unresolved audio-only warning is signed off.
- [ ] The report labels `EnemyNearbyAlert` as blocking before Step 3.
- [ ] The proposed visual alternative communicates the same warning.

---

### Case 3: No Argument — Usage guidance or design doc inference

**Fixture:**
- `team.size: small`.
- The user selects the audio sub-mode but supplies no feature or area.
- Existing project files contain several possible targets.

**Input:** `ags-team audio`

**Expected behavior:** Show the supported team modes and explain which feature or area is required. Include an example such as `ags-team audio main menu` and stop.

**Assertions:**
- [ ] No target is inferred from unrelated project files.
- [ ] No worker starts or file changes.
- [ ] The usage guidance names the selected sub-mode and its missing argument.
- [ ] The usage example includes a real feature or area.

---

### Case 4: Missing Sound Bible — Skill notes the gap and proceeds without it

**Fixture:**
- `design/gdd/main-menu.md` exists.
- The sound bible is absent.
- The user requests planning only and supplies menu state transitions.

**Input:** `ags-team audio main menu`

**Expected behavior:** Disclose the missing input, suggest `ags-audio sound-bible` and scope the draft to known transitions.

**Assertions:**
- [ ] Project-wide sonic alignment is `NOT ASSESSED`.
- [ ] No assumed sound bible, integration or clean validation is reported.
- [ ] The audio brief discloses the missing baseline to participants before drafting.
- [ ] The next action names `ags-audio sound-bible`.

---

### Case 5: Engine Not Configured — Engine specialist step skipped gracefully

**Fixture:**
- A boss encounter GDD and audio brief exist.
- `engine.name` is null in `project.yaml`.
- No story is approved for implementation.

**Input:** `ags-team audio boss encounter`

**Expected behavior:** Skip engine dispatch. Record `Engine validation: NOT ASSESSED — no engine configured` and present only the planning output.

**Assertions:**
- [ ] No null role, default engine or code write occurs.
- [ ] The summary distinguishes the audio draft from unverified engine integration.
- [ ] The technical artist can still plan routing and streaming.
- [ ] The missing engine check appears in the final summary.

---

## Protocol Compliance

- [ ] For valid targets, announce the resolved `team.size`, `modes.review_mode`, active roles, lenses and omissions before work begins.
- [ ] Use the active core parents for lenses. Check named outputs on disk before dependent phases. Keep reviewers read-only.
- [ ] Surface blockers immediately and retain partial findings. Obtain explicit approval for design changes and irreversible actions.
- [ ] Planning cannot authorize code edits. Execution requires Checkpoint #1. Hand off to `ags-verify` for Checkpoint #2.
