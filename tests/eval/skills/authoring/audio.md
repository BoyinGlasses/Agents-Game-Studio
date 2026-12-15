# Skill Test Spec: ags-audio

## Skill Summary

`ags-audio` authors the Sound Bible, prepares effects and audits sound accessibility. Recording scripts belong to [localization](../../../../core/skills/ags-localize/references/brief-cultural-vo.md).

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-audio`](../../../../core/skills/ags-audio/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-audio/CONTRACT.md) for the cases below.

## Test Cases

### Case 1: Sound Bible authoring with LUFS targets and voice budgets

**Fixture:**
- Godot project with full review, a fishing concept, native audio and pinned engine references.
- The user confirms the sound direction.

**Input:** `ags-audio sound-bible`

**Expected behavior:** Draft the bus tree, loudness targets, voice budgets and equivalent visual cues. Use the audio-director lens for a read-only `AU-SOUND-BIBLE` review.

**Assertions:**
- [ ] `design/audio/sound-bible.md` specifies an integrated target between -16 and -14 LUFS and a -1.0 dBTP ceiling.
- [ ] Critical gameplay cues have visual or caption equivalents.

---

### Case 2: VO Recording Sheet synchronized with localization keys

**Fixture:**
- The dialogue GDD names a merchant greeting.
- The English key is `dialogue.merchant.greeting`. No recording manifest or script exists.
- The user needs a recording sheet.

**Input:** `ags-audio sound-bible` (prepare the merchant recording handoff)

**Expected behavior:** Link the named dialogue key and voice context to `ags-localize vo-pipeline script` for recording preparation.

**Assertions:**
- [ ] The handoff preserves the key and speaker context.
- [ ] No invented audio sub-mode or existing recording is claimed.

---

### Case 3: Minimal rigor skips blocking gate cleanly

**Fixture:**
- Minimal rigor resolves to solo review.
- The user requests a 0.3-second menu tick.
- The native audio tools are available.

**Input:** `ags-audio produce-sfx menu tick`

**Expected behavior:** Use short-effect mastering, four-part names and the project voice budget. Announce the skipped audio review.

**Assertions:**
- [ ] `AU-SOUND-BIBLE` is skipped without a passing vote.
- [ ] Voice limits and media checks still apply.

---

## Protocol Compliance

- [ ] Use `modes.review_mode` for director review. Missing measured audio evidence is `NOT ASSESSED`.
