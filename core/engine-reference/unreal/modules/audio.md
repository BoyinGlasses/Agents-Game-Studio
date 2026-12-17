# Unreal Engine 5.7 — MetaSounds & Audio Modulation Reference

**Last verified:** 2026-12-05 | **Engine:** Unreal Engine 5.7

## MetaSounds, Soundscape & Audio Modulation Architecture
- **MetaSounds (`UMetaSoundSource`)**: Replaces legacy `USoundCue` for all new production SFX, procedural synthesis, layered impacts, and interactive music stems. MetaSounds run directly on the audio render thread with sample-accurate graph execution and zero Game Thread Blueprint overhead.
- **Audio Modulation (`USoundControlBus`, `USoundControlBusMix`)**: Route every `USoundClass` / `USoundSubmix` through explicit Control Buses (`CB_Master`, `CB_Music`, `CB_SFX_Gameplay`, `CB_SFX_UI`, `CB_VO`, `CB_Ambience`) driven by `UAudioModulationStatics::ActivateBusMix` for pause ducking, combat HDR focus, and accessibility volume sliders.
- **Quartz Subsystem (`UQuartzSubsystem`, `UQuartzClockHandle`)**: Mandatory for rhythm mechanics, beat-quantized stingers, and seamless bar-synced music transitions — schedules playback on the audio hardware DSP clock rather than drifting `Tick(DeltaSeconds)`.
- **Soundscape (`USoundscapeSubsystem`)**: Author 3-layer living ambient worlds (base room tone + world-anchored spatial palettes + probabilistic distance-culled detail one-shots) driven by Gameplay Tags.

## Current API Patterns

### Triggering MetaSound Parameters & Quantized Quartz Playback
```cpp
// Push typed parameters cleanly to an active MetaSound audio component
if (UAudioComponent* Comp = UGameplayStatics::SpawnSoundAtLocation(
        this, ImpactMetaSound, HitLocation))
{
    Comp->SetFloatParameter(FName("ImpactVelocity"), FMath::Clamp(SpeedNorm, 0.f, 1.f));
    Comp->SetIntParameter(FName("SurfaceMaterialId"), static_cast<int32>(SurfaceType));
    Comp->SetTriggerParameter(FName("OnHit"));
}

// Activate combat ducking bus mix smoothly via Audio Modulation
UAudioModulationStatics::ActivateBusMix(this, CombatDuckBusMix);
```
```cpp
// Beat-quantized audio scheduling via Quartz (zero frame-clock drift)
if (UQuartzSubsystem* Quartz = UQuartzSubsystem::Get(GetWorld()))
{
    FQuartzQuantizationBoundary Boundary(
        EQuartzCommandQuantization::Beat, 1.0f, EQuartzQuantizationReference::BarRelative);
    AudioComp->PlayQuantized(this, ClockHandle, Boundary, OnCommandEvent);
}
```

## Concurrency, Streaming & Loudness Budgets
| Subsystem | Production Standard | Why |
|---|---|---|
| `USoundConcurrency` | `MaxCount <= 4` per combat event, `ResolutionRule = StopQuietest` or `PreventNew`, `VolumeScaleMode` ducking | Prevents simultaneous melee/AoE bursts from clipping `Master` |
| Loudness & Ceiling | Master Submix Limiter at `-1.0 dBTP`; integrated mix `-14` to `-16 LUFS` | Meets console TRC/XR and Steam/PC ear-safety targets |
| Loading Strategy | `LoadingBehavior = RetainOnLoad` / `PrimeOnLoad` for `< 2s` combat SFX; `LoadOnDemand` (Stream Caching) for `> 10s` music/VO | Keeps Audio Stream Cache memory predictable (`au.streamcache.MaxMemoryMB`) |
| Spatial Attenuation | Shared `USoundAttenuation` assets with Distance + Occlusion (`ECC_Visibility` / custom audio trace) + Submix Reverb Send | Eliminates per-actor copy-pasted attenuation drift |

## Common Mistakes & Gotchas
- Creating new `USoundCue` assets in UE 5.7 instead of `UMetaSoundSource` (legacy Sound Cues lack sample-accurate triggers, DSP synthesis, and modern memory efficiency).
- Spawning looping world sounds without `USoundConcurrency` or `VirtualizationMode = PlayWhenSilent` (music loops restart from `0:00` when culled unless `PlayWhenSilent` is set!).
- Driving rhythm/beat timing from `GetWorld()->GetTimeSeconds()` instead of `UQuartzClockHandle` (desynchronizes noticeably within 15–30 seconds).
- Mixing raw `SetSoundMixClassOverride` legacy mixers alongside Audio Modulation `USoundControlBusMix` on the same Sound Classes (causes conflicting volume jumps).

**Sources:** https://dev.epicgames.com/documentation/en-us/unreal-engine/metasounds-in-unreal-engine
