# Cutscene Shotlist & Sandbox Contract: [Scene Name]

- **Status**: `Draft | In Review | Approved`
- **Owner**: `art-ux-director` (`cinematic-director`) + `game-designer`
- **Review Gates**: `LD-LEVEL-FLOW` (`creative-director`), `VC-VISUAL-QA` (`visual-critic`)
- **Total Duration**: `[e.g., 3.5s boss intro stinger | 18s story beat]`
- **Camera Blend In / Out**: `[0.5s ease-in-out in / 0.5s ease-in-out out]`

---

## 1. Cutscene Sandbox Contract (Mandatory — Zero Mid-Cutscene Death / Softlock)
- [ ] **Enter**: Player set `invulnerable = true`; active hostile projectiles, AoE telegraphs, and DoT ticks paused or cleared; player velocity zeroed; non-diegetic HUD faded cleanly (`150-220ms`).
- [ ] **Playback**: Pauseable timeline & audio; localized timed subtitles (`<= 2` lines, readable high-contrast backplate, inside letterbox safe-area `>= 5%` inset); `Hold-to-Skip` (`0.6s` radial progress ring).
- [ ] **Exit / Skip (`finally` Cleanup Guard)**: Atomic snap of all actors, doors, triggers, and quest flags to exact end state; `0.5s` post-cutscene grace invulnerability; guaranteed HUD, camera, audio ducking, and player input restore inside cleanup/`finally` block.

## 2. Shot Breakdown (180-Degree Axis Locked)
| Shot # | Timecode | Framing | Camera Move | Subject / Action | Lighting / VFX Cue | Audio / Subtitle (`<= 2` lines) |
|---|---|---|---|---|---|---|
| `01` | `0.0-0.6s` | Establishing | Blend from gameplay cam | `[Arena silhouette + focal landmark]` | `[Key flare + dust]` | `[Ambience swell]` |
| `02` | `0.6-2.4s` | Medium | Slow push-in (Rule of Thirds) | `[Boss / NPC signature pose]` | `[Rim highlight]` | `[sfx_boss_intro_01 + nameplate]` |
| `03` | `2.4-3.0s` | Gameplay | `0.5s` ease-out behind hero | `[Control handoff + 0.5s grace]` | `[HUD fade in]` | `[Combat music entry]` |

## 3. Post-Cutscene End State (Atomic Skip Target)
- **Player Transform**: `[World coordinates / facing]`
- **Boss / NPC Transform & State**: `[Idle combat ready / exact phase]`
- **World Triggers & Flags**: `[Arena gate locked, quest flag set]`
