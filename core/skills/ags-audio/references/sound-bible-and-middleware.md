# Sound Bible & Middleware Architecture (`ags-audio`)

## 1. Mandatory `design/audio/sound-bible.md` Sections
Use `.ags/templates/sound-bible.md` and cover:
1. **Sonic Pillars & Emotional Palette**: Acoustic vs synthetic ratio, dynamic range philosophy, and reference touchstones.
2. **Bus Hierarchy & Sidechain Ducking**:
   - `Master` (`-1.0 dBTP` true-peak limiter)
   - `VO / Dialogue` (ducks `Music` by `-4dB` and `Ambience` by `-3dB`)
   - `SFX_Gameplay` (high-priority telegraphs: parry, low-HP heartbeat, footsteps, enemy windup)
   - `SFX_UI` (unpaused menu/HUD feedback)
   - `Music` (`-16 LUFS` integrated target, Streamer/DMCA-safe toggle)
   - `Ambience` (looping beds + randomized 3D emitters)
3. **Middleware Schema (`native` | `FMOD` | `Wwise` | `MetaSounds`)**:
   - Event path convention (`event:/sfx/combat/sword_hit`), RTPC parameters (`intensity`, `surface_id`, `wetness`), SoundBank split per level/biome, and voice virtualization (`max_instances`, `steal_quietest` vs `steal_oldest`).
4. **Asset Naming, Compression & Provenance**:
   - Strict `[category]_[context]_[name]_[variant].[ext]` (`sfx_combat_parry_01.ogg`, `mus_boss_phase2_loop.ogg`).
   - Preload `< 2s` latency-critical SFX in memory; stream `> 10s` music/ambience from disk. Record `Provenance: human | ai-assisted | ai-generated` in `design/assets/asset-manifest.md`.
5. **Accessibility**: Independent sliders (`Master`, `Music`, `SFX`, `VO`, `UI`), mono downmix option, and closed-caption / directional sound-radar tags for every gameplay-critical cue.
