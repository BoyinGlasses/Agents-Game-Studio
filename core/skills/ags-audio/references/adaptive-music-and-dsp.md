# Adaptive Music & Hardware DSP Rhythm Clock (`ags-audio`)

## 1. Adaptive Music Topologies
- **Vertical Stem Layering**: Synchronized stems (`drums`, `bass`, `melody`, `combat_perc`) crossfaded via `combat_intensity` (`0.0..1.0`) with zero beat phase drift.
- **Horizontal Re-Sequencing**: Bar/beat-quantized transition matrices (`Explore_A -> Bridge_Stinger -> Boss_Phase1`) quantized to `1 bar` or `2 beats` so transitions never cut mid-phrase.

## 2. DSP Clock Authority (Mandatory for `rhythm` & Beat-Synced Action)
- **Never accumulate `delta` / `Time.deltaTime`** to track beat position — frame hitches and OS audio buffer jitter cause progressive desync.
- Query the engine's hardware audio clock:
  - **Godot 4**: `AudioServer.get_time_since_last_mix() - AudioServer.get_output_latency()` + `AudioStreamPlayer.get_playback_position()` smoothed with monotonic monotonic clamp.
  - **Unity 6**: `AudioSettings.dspTime` + `AudioSource.PlayScheduled(dspStart)`.
  - **Unreal 5.7**: **Quartz Subsystem** (`UQuartzClockHandle`) + `UMetaSoundSource` sample-accurate triggers.
  - **Web**: `AudioContext.currentTime`.
- Specify a dedicated **AV Latency Calibration** flow storing `audio_offset_ms` and `visual_offset_ms` in local player preferences.
