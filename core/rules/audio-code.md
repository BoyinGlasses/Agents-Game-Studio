---
paths:
  - "src/audio/**"
  - "Assets/Scripts/Audio/**"
  - "Source/*/Audio/**"
  - "design/audio/**"
  - "**/*audio*/**"
---

# Audio, FMOD/Wwise & DSP Clock Rules

- **Bus hierarchy & loudness**: Route every voice through typed buses (`Master <- Music | SFX_Gameplay | SFX_UI | VO | Ambience`) with sidechain ducking so critical combat/VO cues always cut through (`-14` to `-16 LUFS` integrated target, `-1.0 dBTP` true-peak limiter).
- **Zero raw clip paths in gameplay logic**: Trigger semantic audio events (`audio_bus.post("sfx_combat_parry")`, FMOD `EventReference`, Wwise `AK::SoundEngine::PostEvent`, Unreal `MetaSoundSource`) with pitch/volume randomization and voice-stealing caps (`max_polyphony`).
- **Streaming vs memory**: Stream long music/ambience (`>10s` `.ogg`/`.opus` disk stream); preload short latency-critical SFX (`<2s` PCM/ADPCM) in memory.
- **Rhythm & beat-synced timing**: Drive beat-synced mechanics exclusively from the hardware **DSP audio clock** (`get_time_since_last_mix() - get_output_latency()`, `AudioSettings.dspTime`, or middleware timeline callbacks) — never accumulate `delta`.
- **Spatial & accessibility**: Configure attenuation curves, acoustic occlusion, and visual sound-radar/closed-caption hooks (`design/accessibility-requirements.md`).
