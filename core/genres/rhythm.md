---
slug: rhythm
aliases: [music, rhythm-action]
adr_invariants:
  - "Master song time driven strictly by hardware DSP audio clock, NEVER accumulated frame delta"
  - "Dedicated calibration scene storing separate Audio Offset (ms) and Video/Input Offset (ms)"
  - "Zero GC/allocation spikes or synchronous disk loads during active chart playback"
gdd_extensions:
  audio:
    - "DSP Master Clock & Latency Calibration"
  combat:
    - "Beatmap Schema & Sub-Frame Hit Windows"
required_simulations: [odds]
recommended_lenses: [audio-tech-designer, audio-director, combat-feel-designer]
---

# Genre Cartridge: Rhythm & Music Action (`rhythm`)

## DSP Clock Authority (`system_type: audio`)
- Track song position exclusively via smoothed DSP sample time (`AudioServer.get_time_since_last_mix() - get_output_latency()`, `AudioSettings.dspTime`, or FMOD/Wwise timeline callbacks). Using `delta` / `Time.deltaTime` summation is an automatic architectural `FAIL`.
- Provide an interactive two-pass calibration wizard: (1) audio-only clap sync (`audio_offset_ms`), and (2) visual receptor sync (`visual_offset_ms`), persisted in local player settings.

## Beatmap & Judgement Windows (`system_type: combat`)
- Charts MUST support dynamic BPM events, meter changes (`4/4`, `3/4`, `7/8`), scroll-speed (`SV`) keyframes, hold/release tails, and chord polyphony.
- Timestamp input events at OS polling resolution (or sub-frame interpolation) with explicit millisecond hit tiers (e.g., `Marvelous ±16.7ms`, `Perfect ±33.3ms`, `Great ±66.7ms`, `Good ±100ms`, `Miss >100ms`) and anti-mashing ghost-tap rules.

## Licensing & Accessibility
- Include a **Streamer / DMCA-Safe Audio Mode** replacing licensed tracks with cleared stems/originals, plus visual beat indicators (`<= 3Hz` flash cap) so deaf/HoH or muted players can read rhythm telegraphing.
