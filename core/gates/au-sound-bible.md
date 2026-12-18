> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# AU-SOUND-BIBLE — Sonic Identity, Orchestration, Soundscape & Audio Mix Sign-Off

Core role: `creative-director` | Lens role: `audio-director` | Model effort: `medium` | Domain: Sonic identity, 5-layer adaptive music, 3-layer living ambience, 4-zone combat SFX, DICE HDR Audio mix, DSP clock

**Trigger**: After `design/audio/sound-bible.md` is authored or updated (`ags-audio` `sound-bible` mode) before production SFX/music asset creation, OR when closing `Type: Audio` stories (`ags-audio` `produce-sfx`/`audit`, `ags-dev`, `ags-verify`)

**Context to pass**:
- `design/audio/sound-bible.md` path
- `design/gdd/game-concept.md` or `design/gdd/game-pillars.md`
- Active `genres` and `engine` from `project.yaml`
- Fresh `.ags/state/media-receipt.json` (`scope: "project"`, `verdict`, full `media_hash`, audio waveform/spectral check entries — required for `Type: Audio` story closure)
- Generated/mastered `.wav`/`.ogg` audio files and wired event polyphony/voice-stealing configuration (for `Type: Audio` story closure or audio audit)

**Prompt**:
> "Audit `design/audio/sound-bible.md` and delivered audio evidence against the game's pillars, active genres, and `.ags/rules/audio-code.md` using this **Codified Audio Taste Rubric** (Generator != Critic). Verify and explicitly **REJECT** violations of: (1) **Sonic Architecture, HDR Mix & Frequency Pocketing** — distinct sonic palette, `Master <- Music | SFX_Gameplay | SFX_UI | VO | Ambience` hierarchy with **DICE HDR Audio sliding loudness window** (preventing ear fatigue while giving peak impacts/VO headroom) and frequency pocketing (`200–500 Hz` mud hygiene, protected `1–4 kHz` VO/telegraphs), `-14` to `-16 LUFS` integrated targets (`-1.0 dBTP` true peak, split `<1.5s` Peak/HPF vs `>=1.5s` LUFS mastering), `[category]_[context]_[name]_[variant].[ext]` naming, Streamer/DMCA + closed-caption accessibility rules, and hardware DSP clock authority if `rhythm` is active; (2) **5-Layer Orchestrated Adaptive Music** — **REJECT sparse un-orchestrated 1–2-instrument loops**; verify 5 functional layers (Lead, Counter-Melody, Open-Voicing Harmonic Bed, Bass Foundation, Ostinato), register/timbral separation, leitmotif 4-state emotional arc with *Ma* breathing silence beats, and bar-quantized transitions; (3) **3-Layer Living Ambient Soundscape** — **REJECT missing or flat single-loop ambience**; require `-22 LUFS` seamless base bed + 3D spatial emitters with occlusion + probabilistic `4–18s` living detail one-shots + `1.5–3s` zone reverb crossfades; (4) **4-Zone Phase-Aligned Combat SFX** — **REJECT thin pure-sine / single-oscillator `synth-sfx` presets shipped as production combat impacts** (bound `ags media synth-sfx` to placeholder/retro/UI unless Sound Bible specifies retro minimalism); verify `Transient / Body (Weapon × Material) / Sub / Tail` layering, weight-matched swing whooshes, and combo escalation; and (5) **Telemetry & Runtime Hygiene** (for `Type: Audio` story closure or audit) — verify `ags media check audio` / `ags media check all` metrics in `.ags/state/media-receipt.json` (headroom, RMS, DC offset, sample rate, leading silence, loop seams, spectral band balance, crest factor), Silent-Action Audit, `max_event_polyphony <= 4`, `min_retrigger_ms >= 40ms` (or AoE micro-stagger), and voice-stealing priority (`Critical > High > Normal > Low`). Cap targeted refinement to **1–2 passes** with concrete rubric findings. On `Type: Audio` story closure cite the full current `media_hash`. Return `APPROVE`, `CONCERNS [gaps]`, `REJECT [concrete rubric blockers]`, or `NOT ASSESSED [missing inputs or media-receipt.json]`."

**Verdicts**: APPROVE / CONCERNS / REJECT / NOT ASSESSED *(precedence: `REJECT > CONCERNS > NOT ASSESSED > APPROVE`)*

**Special Handling**:
- Strictly read-only: never edit `sound-bible.md`, audio assets, or receipts during gate review; start line 1 with `AU-SOUND-BIBLE: <VERDICT>`.
- **Bounded 1–2 Pass Taste Loop**: Issue actionable, rubric-cited fixes only; stop iterating once sonic craft, mix clarity, and telemetry clear the rubric without dulling signature identity.
- For story closure, return the Story Review v1 identity and `reviews` entry to `ags-verify` using `AU-SOUND-BIBLE` and the `audio-director` lens. Only an independent `APPROVE` bound to this story, verification run, full tree and media hashes qualifies. Record the reviewer ID and UTC decision time. Player-facing audio also requires visual review and separate human acceptance.
- Never waive a `FAIL` verdict in `.ags/state/media-receipt.json`; emit `NOT ASSESSED` (never `APPROVE`) if `design/audio/sound-bible.md`, pillar context, or (for `Type: Audio` story closure) `.ags/state/media-receipt.json` / wired audio evidence is missing or contains placeholder sections.
