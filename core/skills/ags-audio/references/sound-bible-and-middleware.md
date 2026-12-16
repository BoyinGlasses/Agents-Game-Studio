# Sound Bible, Living Soundscapes & HDR Mix Architecture (`ags-audio`)

A production soundscape is **spatial, living, and dynamically prioritized** — never a flat stereo loop fighting combat cues for headroom. Combine a clear Sound Bible, 3-layer environmental architecture, DICE HDR Audio dynamic mixing, and disciplined frequency pocketing.

---

## 1. Mandatory `design/audio/sound-bible.md` Sections
Use `.ags/templates/sound-bible.md` and cover:
1. **Sonic Pillars & Emotional Palette**: Acoustic vs synthetic ratio, dynamic range philosophy, *Ma* silence discipline, and 2–3 reference touchstones.
2. **Bus Hierarchy & Sidechain Ducking**:
   - `Master` (`-1.0 dBTP` true-peak limiter, no brickwall crushing)
   - `VO / Dialogue` (ducks `Music` by `-4 dB` and `Ambience` by `-3 dB` with smooth `50ms` attack / `300ms` release)
   - `SFX_Gameplay` (high-priority telegraphs: parry, low-HP heartbeat, footsteps, enemy windup)
   - `SFX_UI` (unpaused menu/HUD feedback)
   - `Music` (`-16 LUFS` integrated target, Streamer/DMCA-safe toggle)
   - `Ambience` (`-22 LUFS` base beds + spatial emitters + probabilistic details)
3. **Middleware Schema (`native` | `FMOD` | `Wwise` | `MetaSounds`)**:
   - Event path convention (`event:/sfx/combat/sword_hit`), RTPC parameters (`intensity`, `surface_id`, `wetness`, `indoor_ratio`), SoundBank split per level/biome, and voice virtualization (`max_instances`, `steal_quietest` vs `steal_oldest`).
4. **Asset Naming, Compression & Provenance**:
   - Strict `[category]_[context]_[name]_[variant].[ext]` (`sfx_combat_parry_01.ogg`, `mus_boss_phase2_loop.ogg`, `amb_crypt_bed_01.ogg`).
   - Preload `< 2s` latency-critical SFX in memory; stream `> 10s` music/ambience from disk. Record `Provenance: human | ai-assisted | ai-generated` in `design/assets/asset-manifest.md`.
5. **Accessibility**: Independent sliders (`Master`, `Music`, `SFX`, `VO`, `UI`), mono downmix option, tinnitus/harsh-frequency reduction where applicable, and closed-caption / directional sound-radar tags for every gameplay-critical cue.

---

## 2. 3-Layer Living Environmental Soundscape
Never drop a single looping wind or hum track and call a biome "finished." Build every playable space from **three distinct environmental layers** plus continuous acoustic framing:

1. **Layer 1 — Base Bed / Room Tone (`-22 LUFS`, Seamless Zero-Seam Loop)**:
   - Diffuse stereo/quad atmospheric floor (air pressure, distant wind, soft rainfall, subterranean resonance) with zero recognizable repeating landmarks (`>= 30–60s` or crossfaded wrap) so players never hear a loop seam.
   - Keep mid-presence (`1–4 kHz`) subdued so gameplay cues and VO sit effortlessly on top.
2. **Layer 2 — Localized Spatial Emitters (World-Anchored 3D Sources)**:
   - Diegetic point/area emitters pinned to visible world objects (torches, waterfalls, creaking cranes, generators, sacred braziers).
   - Configure distance attenuation roll-off, high-frequency air absorption over distance, and **acoustic occlusion/obstruction** (low-pass filter + gain drop behind walls/doors) so sound teaches spatial layout.
3. **Layer 3 — Probabilistic Living Details (Anti-Fatigue One-Shots)**:
   - Non-looping randomized environmental details (distant bird calls, dripping stone, timber settlement, gravel shift, far thunder, insect chirps) triggered at jittered **`4–18s` intervals** with randomized spatial azimuth, pitch (`±6%`), and gain (`±3 dB`).
   - Carve into gentle mid pockets and suppress or thin out automatically during high-intensity combat so they never impersonate enemy audio telegraphs.
4. **Zone Reverb & `1.5–3s` Acoustic Crossfades**:
   - Assign distinct reverb/early-reflection profiles per acoustic space (open ridge, stone cathedral, damp tunnel, narrow wood interior) driven by portal/volume transitions with **`1.5–3.0s` smooth crossfades** so walking indoors/outdoors feels physically seamless.
5. **Tactile Low-End Environmental Weight *(Denis Villeneuve Scale Principle)***:
   - Use restrained, felt-more-than-heard low-end architecture (`35–75 Hz` vast hall resonance, megastructure groan, shifting storm pressure) paired with generous silence to sell monumental scale — high-pass muddy sub-rumble during frantic combat so it never clouds impact subs.

---

## 3. EA DICE Frostbite HDR Audio Dynamic Mix Principle
> ***"Every sound is important — not at the same time."*** *(EA DICE Frostbite HDR Audio / Rob Bridgett)*

Static flat mixes either bury massive hits or stay relentlessly loud until player ear fatigue sets in. Drive the mix with a **sliding loudness window** (`~18–24 dB` active dynamic window):

- **Window Mechanics**: Track the highest-priority active loudness peak (boss roar, parry clang, heavy crit, explosion, critical VO). When a peak event fires, slide the dynamic ceiling upward — automatically pushing lower-priority layers (`Ambience`, background foley, dense `Music` mids) down by **`-4` to `-9 dB`** with fast attack (`10–30ms`), then letting the window **breathe back smoothly (`250–600ms` release)** as action subsides.
- **Native Engine Implementation (When FMOD/Wwise HDR Is Absent)**: Approximate HDR Audio via tiered bus sidechain duckers + a lightweight `AudioMixState` controller smoothing bus attenuations (`combat_peak`, `crit_micro_duck`, `quiet_explore`, `dialogue_focus`) using exponential smoothing (`1 - exp(-lambda * dt)`).
- **Anti-Fatigue Payoff**: Quiet exploration retains rich micro-detail (footsteps, cloth, wind leaves), while heavy combat impacts feel huge without pushing average loudness past `-16 LUFS`.

---

## 4. Frequency Pocket Mixing Matrix (Ambience × OST × SFX × VO)
Prevent bus masking by carving explicit spectral homes rather than escalating volume sliders:

| Band | Primary Owner(s) | Secondary / Ducking Rule |
|---|---|---|
| **Sub (`20–80 Hz`)** | Heavy/Crit/Boss `SFX_Gameplay` impacts + `Music` Bass Foundation | High-pass UI, footsteps, and most `Ambience` at `80–120 Hz`; micro-duck `Music` bass (`-3 dB`, `80–150ms`) on heavy impacts. |
| **Low-Mid (`150–500 Hz`)** | Warmth of `VO`, weapon `Body`, `Music` Bass/Bed | **Primary mud hazard** — apply `-2` to `-4 dB` cut on `Ambience` beds and `Music` harmonic pads so combat & dialogue stay punchy. |
| **Presence (`1–4 kHz`)** | `VO` intelligibility, enemy telegraphs, `SFX_Gameplay` snap, `Music` Lead | Highest priority battleground: sidechain-duck `Music` (`-3..-4 dB`) and `Ambience` (`-3..-6 dB`) whenever `VO` or `Critical` telegraphs fire. |
| **Air / Spark (`5–14 kHz`)** | Impact `Transient` clicks, metallic parry rings, `SFX_UI` crispness, soft `Ambience` shimmer | Keep `Ambience` shimmer soft (`-22 LUFS` floor) and roll off harsh `6–9 kHz` sibilance on looping textures to prevent ear fatigue. |
