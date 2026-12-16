# Adaptive Music, 5-Layer Orchestration & Hardware DSP Clock (`ags-audio`)

Adaptive game music is a **living ensemble**, not a flat background loop. Combine disciplined multi-layer orchestration, register/timbral separation, emotional pacing, and sample-accurate hardware DSP clocking so music responds to gameplay without mud, clipping, or ear fatigue.

---

## 1. Full Musical Orchestration — 5 Independent Functional Layers
*(Touchstones: Gareth Coker — Ori, Darren Korb — Hades/Bastion, Christopher Larkin — Hollow Knight, Austin Wintory — Journey/ABZÛ, Mick Gordon — DOOM, Winifred Phillips)*

Reject sparse, disconnected 1–2-instrument sketches that expose repetitive loops. Structure adaptive cues around **five functionally distinct, toggleable musical layers**:

| Layer | Role & Musical Job | Typical Instrumentation & Craft Rules |
|---|---|---|
| **1. Lead Melody** | Emotional identity & narrative voice; must cut cleanly above active SFX without shouting. | Vocalic, focused timbres: solo woodwind, solo string, signature regional/world instrument, or stylized synth lead. Leave phrase rests (*Ma*) so combat telegraphs and VO breathe. |
| **2. Counter-Melody** | Emotional dialogue, harmonic counterpoint & additive tension stem. | Answers or weaves beneath Lead phrases in contrasting rhythm (e.g., legato cello answering plucked lute). Never double Lead in unison octaves when toggling stems — counterpoint creates depth. |
| **3. Harmonic Bed / Open Voicing** | Atmospheric glue & tonal gravity for long-duration play. | **Open voicings** (open 5ths, `sus2`/`sus4`, `add9`, modal pedal tones, wide string/pad/harp spreads). **Avoid rigid closed V–I cadences** at loop seams so 10-minute exploration loops never feel caged or fatiguing. |
| **4. Bass Foundation** | Root stability, harmonic weight & physical pulse. | Clean sub/low-bass root (contrabass, cello pizz, analog bass, taiko sub). High-pass non-bass layers (`>= 100–140 Hz`) and carve room below `80 Hz` when heavy combat impacts trigger. |
| **5. Ostinato / Rhythmic Engine** | Momentum switch driving traversal -> approach -> full combat energy. | Short rhythmic figures (marimba, muted guitar, spiccato strings, frame drums, industrial percussion). Serves as the primary vertical energy throttle without altering the core harmonic center. |

---

## 2. Register Separation, Timbral Contrast & Vertical Mix Hygiene
Any arbitrary subset of active vertical stems (`L3+L4`, `L1+L3+L4`, `L2+L3+L4+L5`, or full 5-layer tutti) MUST stay transparent and balanced:

- **Assign Exclusive Pitch Registers**:
  - `Bass Foundation`: `40–160 Hz` (clean fundamental; avoid muddy 3rds below `C2`).
  - `Harmonic Bed`: `180–900 Hz` — actively carve **`200–500 Hz` low-mid mud** (`-2` to `-4 dB` dynamic/static bell) so pads never swallow voices, footsteps, or guitar/string bodies.
  - `Counter-Melody`: `450 Hz–1.8 kHz` (warm mid-range dialogue pocket).
  - `Lead Melody`: `1.0–4.0 kHz` (presence pocket — sidechain-ducked `-3` to `-4 dB` by `VO` and critical combat telegraphs).
  - `Ostinato / Percussion`: tight transient attack (`2–8 kHz`) + rhythmic midrange pulse; keep low-end kick/tom tight so it does not smear Bass Foundation.
- **Pair Contrasting Timbres**: Combine distinct envelope/spectral families across adjacent layers (e.g., *breathy woodwind* + *plucked string* + *warm bowed pad* + *dry organic percussion*). Identical timbres in the same octave smear into undifferentiated mush.
- **Consistent Dynamic Range Across Stem Combos**: Gain-stage stems so adding Layers 2 and 5 lifts *perceived energy and density* without blowing past the `-16 LUFS` target or causing a `> +3 dB` loudness spike when combat ignites. Keep `-1.0 dBTP` headroom on the `Music` bus.

---

## 3. Leitmotif Metamorphosis, 4-State Emotional Arc & Needle-Drops
1. **Leitmotif Metamorphosis**: Anchor the game with **1–3 concise, recognizable motifs** (`3–7` notes or an iconic interval/rhythm). Transform them across biomes, character reveals, and bosses via modal shift (major/dorian/phrygian), rhythmic augmentation (slow mournful echo) or diminution (urgent boss ostinato), and instrumentation swap — uniting the score without repeating identical tracks.
2. **4-State Emotional Pacing Arc** *(Hayao Miyazaki Ma + Darren Korb / Gareth Coker pacing)*:
   - **State 1 — Calm / Explore (Breathing *Ma*)**: Sparse open harmony (`L3`), gentle bass anchor (`L4`), and intermittent solo motif (`L1`) interleaved with **intentional silence and ambient breathing room** so ears reset and world ambience carries weight.
   - **State 2 — Tension / Approach**: Lock in rhythmic ostinato (`L5`) + subtle sub-drone + unsettled counter-melody (`L2`); narrow harmonic space to signal imminent threat before combat even starts.
   - **State 3 — Relentless Combat & Boss Phase 2**: Full 5-layer drive — energetic percussion/ostinato, tight bass pulse, active counter-melody, and higher-register/aggressive lead timbre. On **Boss Phase 2**, execute a bar-quantized harmonic modulation, tempo/meter shift, or choir/distortion timbre escalation rather than merely raising volume.
   - **State 4 — Silence Beat + Emotional Release**: Insert a deliberate **`0.3–0.6s` silence / decay beat** (killing percussion and dense mids while letting a single reverb tail hang) immediately before the victory/defeat/revelation cadence — amplifying triumphant or melancholic payoff tenfold.
3. **Kojima Musical Needle-Drops at Vista Reveals**: Script high-impact solo/vocal/lead theme entries right as the player crests a ridge, opens a sanctuary gate, or triggers a wide environmental reveal. Crossfade ambient wind/reverb downward smoothly (`1.5–2.5s`) under the entrance so traversal becomes an iconic cinematic memory.

---

## 4. Hybrid Adaptive Topologies (Vertical + Horizontal)
Combine both topologies rather than relying on one alone:

- **Vertical Stem Layering**: Play sample-locked synchronized stems (`base_harmony`, `bass`, `ostinato`, `counter_melody`, `lead`, `combat_perc`) driven by RTPCs (`combat_intensity 0.0..1.0`, `health_ratio`, `stealth_alert`) with **zero beat phase drift**. Use equal-power crossfades timed to musical subdivisions (`1/2 bar` or `1–2 bars`) rather than abrupt linear snaps.
- **Horizontal Re-Sequencing**: Author bar/beat-quantized transition matrices (`Explore_A -> Bridge_Stinger -> Boss_Phase1 -> Phase2_Break -> Victory_Outro`) quantized to `1 bar` or `2 beats` so phrases never shear mid-bar. Preserve **exit-cue reverb/instrument tails** across transition boundaries (`pre-entry` + `post-exit` tail overhang) to hide edits completely.
- **Loop Seam Hygiene**: Export seamless loops with burned-in tail wrap (render 2 passes, take pass 2) so bar 1 starts with the natural decay of the final bar — zero abrupt silence or click at loop wrap.

---

## 5. DSP Clock Authority (Mandatory for `rhythm` & Beat-Synced Action)
- **Never accumulate `delta` / `Time.deltaTime`** to track beat position — frame hitches and OS audio buffer jitter cause progressive desync.
- Query the engine's hardware audio clock:
  - **Godot 4**: `AudioServer.get_time_since_last_mix() - AudioServer.get_output_latency()` + `AudioStreamPlayer.get_playback_position()` smoothed with a monotonic clamp.
  - **Unity 6**: `AudioSettings.dspTime` + `AudioSource.PlayScheduled(dspStart)`.
  - **Unreal 5.7**: **Quartz Subsystem** (`UQuartzClockHandle`) + `UMetaSoundSource` sample-accurate triggers.
  - **Web**: `AudioContext.currentTime`.
- Specify a dedicated **AV Latency Calibration** flow storing `audio_offset_ms` and `visual_offset_ms` in local player preferences.
