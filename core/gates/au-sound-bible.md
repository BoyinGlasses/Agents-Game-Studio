> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# AU-SOUND-BIBLE — Sonic Identity & Audio Architecture Sign-Off

Core role: `tech-artist` | Lens role: `audio-director` | Model effort: `medium` | Domain: Sonic identity, bus/LUFS mix hierarchy, adaptive music, DSP clock

**Trigger**: After `design/audio/sound-bible.md` is authored or updated (`ags-audio` `sound-bible` mode) before production SFX/music asset creation, OR when closing `Type: Audio` stories (`ags-audio` `produce-sfx`/`audit`, `ags-dev`, `ags-verify`)

**Context to pass**:
- `design/audio/sound-bible.md` path
- `design/gdd/game-concept.md` or `design/gdd/game-pillars.md`
- Active `genres` and `engine` from `project.yaml`
- Fresh `.ags/state/media-receipt.json` (`scope: "project"`, `verdict`, full `media_hash`, audio waveform check entries — required for `Type: Audio` story closure)
- Generated/mastered `.wav`/`.ogg` audio files and wired event polyphony/voice-stealing configuration (for `Type: Audio` story closure or audio audit)

**Prompt**:
> "Audit `design/audio/sound-bible.md` against the game's pillars, active genres, and `.ags/rules/audio-code.md`. Verify: (1) a distinct sonic palette, `Master <- Music | SFX_Gameplay | SFX_UI | VO | Ambience` sidechain ducking hierarchy, `-14` to `-16 LUFS` integrated loudness targets (`-1.0 dBTP` true peak, split `<1.5s` Peak/HPF vs `>=1.5s` LUFS mastering), `[category]_[context]_[name]_[variant].[ext]` naming, Streamer/DMCA + closed-caption accessibility rules, and hardware DSP clock authority if `rhythm` is active; (2) for `Type: Audio` story closure or audio audit, verify `ags media check audio` / `ags media check all` waveform metrics in `.ags/state/media-receipt.json` (headroom, RMS, DC offset, sample rate, leading silence, loop seams), `max_event_polyphony <= 4`, `min_retrigger_ms >= 40ms` (or AoE micro-stagger), and voice-stealing priority (`Critical > High > Normal > Low`). On `Type: Audio` story closure cite the full current `media_hash`. Return `APPROVE`, `CONCERNS [gaps]`, `REJECT [blockers]`, or `NOT ASSESSED [missing inputs or media-receipt.json]`."

**Verdicts**: APPROVE / CONCERNS / REJECT / NOT ASSESSED *(precedence: `REJECT > CONCERNS > NOT ASSESSED > APPROVE`)*

**Special Handling**:
- Strictly read-only: never edit `sound-bible.md`, audio assets, or receipts during gate review; start line 1 with `AU-SOUND-BIBLE: <VERDICT>`.
- For story closure, return the Story Review v1 identity and `reviews` entry to `ags-verify` using `AU-SOUND-BIBLE` and the `audio-director` lens. Only an independent `APPROVE` bound to this story, verification run, full tree and media hashes qualifies. Record the reviewer ID and UTC decision time. Player-facing audio also requires visual review and separate human acceptance.
- Never waive a `FAIL` verdict in `.ags/state/media-receipt.json`; emit `NOT ASSESSED` (never `APPROVE`) if `design/audio/sound-bible.md`, pillar context, or (for `Type: Audio` story closure) `.ags/state/media-receipt.json` / wired audio evidence is missing or contains placeholder sections.
