# Combat SFX Craft, Procedural Synthesis, Split Mastering & Anti-Clipping Audit (`ags-audio`)

Produces tactile, studio-named gameplay and UI audio assets, enforces the 4-zone combat impact standard, applies duration-aware mastering, prevents AoE polyphony clipping, and catches silent gameplay/UI verbs.

---

## 1. Zero-Dep Procedural SFX Synthesis (`ags media synth-sfx`) — Explicit Scope Boundary
- **Scope Boundary (CRITICAL)**: Built-in `ags media synth-sfx` presets are for **placeholder / greybox prototyping, minimalist retro/chiptune styles, and clean UI ticks**. **Never ship bare, thin pure-sine or single-oscillator presets as production combat impacts** unless `design/audio/sound-bible.md` explicitly mandates minimalist retro synthesis — production combat SFX MUST follow the **4-Zone Phase-Aligned Combat Impact Matrix** (§2) using layered Foley, contact-mic textures, and sculpted sub/transient processing.
- Synthesize clip-free `48000 Hz` 16-bit mono WAVs (`< 5ms` onset, `5ms` anti-click tail fade) with studio 4-segment naming `[category]_[context]_[name]_[variant].wav` so files pass `ags check assets` out of the box:
  ```bash
  python .ags/cli.py media synth-sfx ui_hover --out assets/audio/sfx_ui_hover_01.wav --variations 4
  ```
- **14 Built-in Presets**: `ui_hover`, `ui_confirm`, `ui_back`, `ui_deny`, `hit_light`, `hit_heavy`, `parry_clang`, `jump`, `land`, `footstep`, `laser`, `explosion`, `pickup`, `whoosh`.
- Run `python .ags/cli.py media check audio <file.wav>` automatically after synthesis to verify peak headroom, RMS level, DC offset, sample rate, `< 25ms` leading silence, spectral band balance, and crest factor.

---

## 2. 4-Zone Phase-Aligned Combat Impact Matrix *(Akash Thakkar / AAA Standard)*
Every production combat impact must stack **four phase-aligned spectral/temporal zones** so hits register cleanly on frame 1 and convey unmistakable physical material:

| Zone | Time / Band | Craft Job & Authoring Method |
|---|---|---|
| **1. Transient** | `0–10ms` · `2–8 kHz` | Crisp snap, click, or crack locked to the exact impact/hitstop frame (`< 5ms` onset, zero soft fade-in). Anchors perceived responsiveness even in dense mixes. |
| **2. Body** | `10–180ms` · `100 Hz–2 kHz` | Carries **`Weapon × Material` identity** (`blade / blunt / pierce / energy` × `flesh / steel / bone / stone / wood / magic`). Layer recorded Foley, contact-mic scrapes/knocks, and pitched organic textures — never bare sine waves. |
| **3. Sub** | `15–160ms` · `20–80/150 Hz` | Phase-aligned chest weight pitch-drop (e.g., `120 Hz -> 42 Hz`) with subtle `tanh` soft-saturation harmonics so weight translates on small laptop/mobile speakers. Reserve full sub weight for heavy hits, crits, guard breaks, and boss blows; verify phase polarity against Body so low frequencies reinforce instead of canceling. |
| **4. Tail** | `80ms–1.2s` · Full / Spatial | Room/reverb bloom, metallic ring, armor clatter, bone crunch, or debris settle that grounds the hit in the world. Pair heavy crits and parries with a brief **HDR micro-duck (`-2` to `-4 dB`, `80–150ms`)** on `Music`/`Ambience` so the impact blooms cleanly. |

### Attack Swing / Whoosh & Combo Escalation
- **Weight-Matched Swing / Whoosh**: Shape filtered noise / bandpass sweeps to match weapon mass and animation arc peak — fast dagger/katana (`80–160ms`, `1.2–5 kHz` air slice) vs heavy greataxe/hammer (`180–340ms`, `180–900 Hz` low-mid pitch arc + subtle leather/chain foley). Never reuse identical flat white-noise bursts across light and heavy weapons.
- **Combo Escalation (`1 -> 2 -> 3 -> Finisher`)**: Escalate harmonic brightness, transient bite, and subtle pitch contour (`+1` to `+3` semitones or upper-harmonic shimmer) across consecutive combo hits so players *hear* combo momentum without watching a UI counter. Cap chains with a distinct **Finisher / Kill-Confirm** signature (extra sub pitch-drop + crisp crystalline/metallic confirm chime + longer spatial tail).

---

## 3. Duration-Aware Mastering (`ags media process master-audio`)
Never apply EBU R128 gated `loudnorm` to sub-second clicks, footsteps, or hit snaps — gated loudness meters distort short transients! Split mastering strictly by duration/kind:
- **Short One-Shot SFX (`< 1.5s` or `--kind sfx`)**:
  - Peak normalize to **`-3.0 dBFS`** (gameplay SFX) or **`-6.0 dBFS`** (UI hover/navigation).
  - Apply **`60 Hz` high-pass filter** on standard/light/UI SFX (removes sub-bass mud and DC thump; use a sub-safe `30 Hz` HPF on intentional heavy/crit/boss sub-drops so Zone 3 weight survives), `< 15ms` onset silence trim, and `5ms` anti-click tail fade.
- **Long Streams (`>= 1.5s`, `--kind music | vo | ambience`)**:
  - Apply EBU R128 integrated loudness normalization (**`-16.0 LUFS`** for music/VO, **`-22.0 LUFS`** for ambience beds so combat cues cut cleanly through) with **`-1.0 dBTP`** true-peak ceiling.
  - Apply seamless loop crossfade (`--loop-fade-ms`) on looping music/ambience beds, resample uniformly to **`48000 Hz`**, and export `.ogg` when `ffmpeg` is available (returning honest `TOOL_MISSING` if `ffmpeg` is absent).

---

## 4. Anti-Machine-Gun Polyphony & Voice-Stealing Priority Contract
Prevent 12 simultaneous AoE hits from phase-summing `+21.5 dB` into Master distortion or muting lethal enemy audio cues:
- **Per-Event Polyphony Cap**: `max_event_polyphony <= 4` simultaneous voices per gameplay event.
- **Retrigger Cooldown / AoE Stagger**: Enforce `min_retrigger_ms >= 40ms` per source, OR apply `0–15ms` randomized micro-stagger when a single AoE hits multiple enemies on the same frame.
- **Anti-Fatigue Variation**: Apply `±5–8%` random pitch shift and `±1.5 dB` gain jitter across `3–4` variant clips (`_01.._04`).
- **Voice-Stealing Priority Hierarchy**:
  1. **`Critical` (NEVER stolen)**: Dialogue/VO, Boss Attack Telegraph, Parry/Perfect Block, Player Hurt.
  2. **`High`**: Player Attack, Weapon Fire, UI Confirm/Deny.
  3. **`Normal`**: Enemy Hit, Pickups, Doors/Switches.
  4. **`Low` (steal quietest/oldest first)**: Footsteps, Debris, Ambient Foleys.

---

## 5. Waveform QA & Silent-Action Audit
1. Run `python .ags/cli.py media check audio <target>` (supports `8/16/24/32`-bit PCM + `32`-bit `IEEE_FLOAT` WAV and `.ogg` container validation, plus spectral band balance & crest factor diagnostics) and `python .ags/cli.py media check all` (writes `.ags/state/media-receipt.json`).
2. **Silent-Action Audit**: Cross-check every core player verb (`move`, `jump`, `land`, `attack`, `hit`, `parry`, `hurt`, `die`, `interact`) and UI action (`hover`, `confirm`, `back`, `tab`, `deny`) against wired event bus calls — flag any silent verb as a defect before `AU-SOUND-BIBLE` sign-off.
