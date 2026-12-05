# Unreal Engine 5.7 — MetaSounds & Audio Modulation Reference

**Last verified:** 2026-12-05

## MetaSounds, Soundscape & Audio Modulation
- Author procedural/interactive SFX and adaptive music stems in **MetaSounds** (`UMetaSoundSource`, replacing legacy Sound Cues for new production) with sample-accurate quartz/DSP clock triggers (**Quartz Subsystem** `UQuartzClockHandle` for rhythm/beat-synced gameplay!).
- Route all audio through **Audio Modulation** (`USoundControlBus`, `USoundControlBusMix`) for pause/combat ducking, `-14` to `-16 LUFS` loudness compliance, and per-category accessibility volume sliders.

**Sources:** https://dev.epicgames.com/documentation/en-us/unreal-engine/metasounds-in-unreal-engine
