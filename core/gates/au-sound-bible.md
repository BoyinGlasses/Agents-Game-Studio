> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# AU-SOUND-BIBLE — Sonic Identity & Audio Architecture Sign-Off

Core role: `tech-artist` | Lens role: `audio-director` | Model effort: `medium` | Domain: Sonic identity, bus/LUFS mix hierarchy, adaptive music, DSP clock

**Trigger**: After `design/audio/sound-bible.md` is authored or updated (`ags-audio` sound-bible mode) before production SFX/music asset creation

**Context to pass**:
- `design/audio/sound-bible.md` path
- `design/gdd/game-concept.md` or `design/gdd/game-pillars.md`
- Active `genres` and `engine` from `project.yaml`

**Prompt**:
> "Audit `design/audio/sound-bible.md` against the game's pillars, active genres, and `.ags/rules/audio-code.md`. Does it define a distinct sonic palette, `Master <- Music | SFX_Gameplay | SFX_UI | VO | Ambience` sidechain ducking hierarchy, `-14` to `-16 LUFS` loudness targets, voice polyphony/stealing limits, `[category]_[context]_[name]_[variant].[ext]` naming, and Streamer/DMCA + closed-caption accessibility rules? If `rhythm` is active, is master song time locked to the hardware DSP clock? Return `APPROVE`, `CONCERNS [gaps]`, `REJECT [blockers]`, or `NOT ASSESSED [missing inputs]`."

**Verdicts**: APPROVE / CONCERNS / REJECT / NOT ASSESSED *(precedence: `REJECT > CONCERNS > NOT ASSESSED > APPROVE`)*

**Special Handling**:
- Strictly read-only: never edit `sound-bible.md` during gate review; start line 1 with `AU-SOUND-BIBLE: <VERDICT>`.
- Emit `NOT ASSESSED` (never `APPROVE`) if `design/audio/sound-bible.md` or pillar context is missing or contains placeholder sections.
