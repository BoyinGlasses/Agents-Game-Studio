---
paths:
  - "src/audio/**"
  - "Assets/Scripts/Audio/**"
  - "Source/*/Audio/**"
  - "design/audio/**"
  - "**/*audio*/**"
---

# Audio, FMOD/Wwise & DSP Clock Rules

- **Bus hierarchy, DICE HDR Audio & frequency pocketing**: Route every voice through typed buses (`Master <- Music | SFX_Gameplay | SFX_UI | VO | Ambience`, `-14` to `-16 LUFS`, `-1.0 dBTP` ceiling) using an **HDR sliding loudness window** (peak combat/crit/VO events smoothly duck `Ambience`/`Music` `-4..-9 dB` fast and release `250–600ms`) plus explicit frequency pocketing (carve `200–500 Hz` mud; protect `1–4 kHz` VO/telegraphs).
- **3-layer living ambient soundscape**: Never ship a single static wind loop — layer (1) seamless `-22 LUFS` base room-tone bed, (2) 3D world-anchored spatial emitters with attenuation/occlusion, and (3) probabilistic `4–18s` detail one-shots, bridged by `1.5–3s` zone reverb crossfades.
- **4-zone phase-aligned combat SFX**: Author production impacts with **Transient** (`0–10ms`, `2–8 kHz`), **`Weapon × Material` Body** (`100 Hz–2 kHz`), phase-aligned **Sub** (`20–80/150 Hz` on heavies/crits), and **Tail** + micro-duck; bound `ags media synth-sfx` presets to placeholder/retro/UI.
- **Zero raw clip paths in gameplay logic**: Trigger semantic audio events (`audio_bus.post("sfx_combat_parry")`, FMOD `EventReference`, Wwise `AK::SoundEngine::PostEvent`, Unreal `MetaSoundSource`) with pitch/volume randomization and voice-stealing caps (`max_event_polyphony <= 4`, `>= 40ms` cooldown).
- **Streaming vs memory**: Stream long music/ambience (`>10s` `.ogg`/`.opus` disk stream); preload short latency-critical SFX (`<2s` PCM/ADPCM) in memory.
- **Rhythm & beat-synced timing**: Drive beat-synced mechanics exclusively from the hardware **DSP audio clock** (`get_time_since_last_mix() - get_output_latency()`, `AudioSettings.dspTime`, or middleware timeline callbacks) — never accumulate `delta`.
- **Spatial & accessibility**: Configure attenuation curves, acoustic occlusion, Streamer/DMCA mode, and visual sound-radar/closed-caption hooks (`design/accessibility-requirements.md`).
