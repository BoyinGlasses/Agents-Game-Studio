# Procedural SFX Synthesis, Split Mastering & Anti-Clipping Audit (`ags-audio`)

Produces clean, studio-named gameplay and UI audio assets, enforces duration-aware mastering, prevents AoE polyphony clipping, and catches silent gameplay/UI verbs.

## 1. Zero-Dep Procedural SFX Synthesis (`ags media synth-sfx`)
- Synthesize clip-free `48000 Hz` 16-bit mono WAVs (`< 5ms` onset, `5ms` anti-click tail fade) with studio 4-segment naming `[category]_[context]_[name]_[variant].wav` so files pass `ags check assets` out of the box:
  ```bash
  python .ags/cli.py media synth-sfx ui_hover --out assets/audio/sfx_ui_hover_01.wav --variations 4
  ```
- **14 Built-in Presets**: `ui_hover`, `ui_confirm`, `ui_back`, `ui_deny`, `hit_light`, `hit_heavy`, `parry_clang`, `jump`, `land`, `footstep`, `laser`, `explosion`, `pickup`, `whoosh`.
- Run `python .ags/cli.py media check audio <file.wav>` automatically after synthesis to confirm peak headroom, RMS level, DC offset, sample rate, and `< 25ms` leading silence.

## 2. Duration-Aware Mastering (`ags media process master-audio`)
Never apply EBU R128 gated `loudnorm` to sub-second clicks, footsteps, or hit snaps — gated loudness meters distort short transients! Split mastering strictly by duration/kind:
- **Short One-Shot SFX (`< 1.5s` or `--kind sfx`)**:
  - Peak normalize to **`-3.0 dBFS`** (gameplay SFX) or **`-6.0 dBFS`** (UI hover/navigation).
  - Apply **`60 Hz` high-pass filter** (removes sub-bass mud/DC thump), `< 15ms` onset silence trim, and `5ms` anti-click tail fade.
- **Long Streams (`>= 1.5s`, `--kind music | vo | ambience`)**:
  - Apply EBU R128 integrated loudness normalization (**`-16.0 LUFS`** for music/VO, **`-22.0 LUFS`** for ambience beds so combat cues cut cleanly through) with **`-1.0 dBTP`** true-peak ceiling.
  - Apply seamless loop crossfade (`--loop-fade-ms`) on looping music/ambience beds, resample uniformly to **`48000 Hz`**, and export `.ogg` when `ffmpeg` is available (returning honest `TOOL_MISSING` if `ffmpeg` is absent).

## 3. Anti-Machine-Gun Polyphony & Voice-Stealing Priority Contract
Prevent 12 simultaneous AoE hits from phase-summing `+21.5 dB` into Master distortion or muting lethal enemy audio cues:
- **Per-Event Polyphony Cap**: `max_event_polyphony <= 4` simultaneous voices per gameplay event.
- **Retrigger Cooldown / AoE Stagger**: Enforce `min_retrigger_ms >= 40ms` per source, OR apply `0-15ms` randomized micro-stagger when a single AoE hits multiple enemies on the same frame.
- **Anti-Fatigue Variation**: Apply `±5-8%` random pitch shift and `±1.5 dB` gain jitter across `3-4` variant clips (`_01.._04`).
- **Voice-Stealing Priority Hierarchy**:
  1. **`Critical` (NEVER stolen)**: Dialogue/VO, Boss Attack Telegraph, Parry/Perfect Block, Player Hurt.
  2. **`High`**: Player Attack, Weapon Fire, UI Confirm/Deny.
  3. **`Normal`**: Enemy Hit, Pickups, Doors/Switches.
  4. **`Low` (steal quietest/oldest first)**: Footsteps, Debris, Ambient Folleys.

## 4. Waveform QA & Silent-Action Audit
1. Run `python .ags/cli.py media check audio <target>` (supports `8/16/24/32`-bit PCM + `32`-bit `IEEE_FLOAT` WAV and `.ogg` container validation) and `python .ags/cli.py media check all` (writes `.ags/state/media-receipt.json`).
2. **Silent-Action Audit**: Cross-check every core player verb (`move`, `jump`, `land`, `attack`, `hit`, `parry`, `hurt`, `die`, `interact`) and UI action (`hover`, `confirm`, `back`, `tab`, `deny`) against wired event bus calls — flag any silent verb as a defect before `AU-SOUND-BIBLE` sign-off.
