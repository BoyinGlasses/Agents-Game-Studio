# Gameplay Camera Feel & In-Engine Cutscene Direction (`ags-world`)

Eliminates camera nausea, jump-bobbing, mid-cutscene player deaths, and post-skip input softlocks across 2D, 2.5D, and 3D games.

## 1. Gameplay Camera Feel (Anti-Nausea & Anti-Whip)

### Mandatory Smoothing Math
- **Framerate-Independent Exponential Damping**: ALWAYS smooth camera position/rotation via:
  `t = 1.0 - exp(-lambda * dt)` -> `pos = lerp(pos, target, t)`
- **Banned Pattern**: NEVER use raw `lerp(pos, target, k * dt)` — it behaves differently at 30/60/144/240 Hz and explodes on lag spikes (`k * dt > 1.0`).

### Anti-Whip Look-Ahead & Vertical Stability
- **Velocity / Aim Look-Ahead with Turnaround Hysteresis**: Bias the camera `15-25%` ahead of movement/aim direction, gated by a **`0.18-0.30s` direction-reversal hysteresis timer** (or deadzone span) so rapid Left-Right micro-adjustments never whip the viewport back and forth.
- **Platformer Ground-Latch Y-Rule**: Lock the vertical camera target to the last grounded platform elevation while airborne. Only shift vertical target smoothly on (a) landing on a new floor, (b) breaching an upper/lower vertical deadzone (falling past a ledge), or (c) intentional look-up/look-down input — NEVER bob up and down with every jump apex.
- **Trauma² Perlin Shake**: Drive rotational/positional micro-shake from `trauma * trauma * max_offset * screen_shake_scale` sampled via continuous Perlin noise (zero frame-to-frame random jumps).
- **3D Occlusion & Collision**: Attach 3D follow cameras to a damped `SpringArm` / sphere-cast collision pull-in (fast pull-in `lambda = 25`, slow ease-out `lambda = 4`), and dither/alpha-fade thin foreground foliage or pillars between camera and hero instead of snapping zoom wildly.
- **Combat Dual-Framing & Room Clamps**: In locked-on or boss arenas, weight target framing between player (`65-75%`) and primary threat (`25-35%`) while keeping both inside title-safe margins; in 2D/Metroidvania rooms, clamp camera bounds strictly to authored room rectangles with smooth room-transition blends.

## 2. In-Engine Cutscene Direction

### Shot Grammar & Blending
- **Seamless Gameplay Handoff**: Blend smoothly over **`0.4-0.8s`** (`ease-in-out`) from the active gameplay camera into Shot 1 and back from the final shot into gameplay — ban jarring `0ms` camera snaps unless intentionally executing a hard narrative match-cut.
- **Classical Coverage**: Sequence key scenes `Establishing (spatial layout) -> Medium (character relationship) -> Close-Up (emotional beat)`. Lock the **180-degree axis** across dialogue cuts (Shot-Reverse-Shot) so characters never flip screen sides unpredictably; anchor subjects on Rule-of-Thirds intersections.
- **Boss Intro Stinger Pattern**:
  1. `0.5s` smooth camera swoop from player to boss focal point.
  2. `1.2-2.0s` boss signature pose + stylized themed nameplate + dedicated audio sting (`sfx_boss_intro_01`).
  3. `0.5s` snap-glide back behind player into ready combat stance (total runtime `<= 4.0s`, skippable).

### The Cutscene Sandbox Contract (Zero Mid-Cutscene Death / Softlock)
Every in-engine cutscene controller MUST enforce this exact lifecycle contract:
1. **On Enter**:
   - Set player state to `invulnerable = true` (immune to stray projectiles, hazards, and environmental damage).
   - Pause or clear all active hostile projectiles, pending AoE telegraphs, and active DoT status ticks.
   - Zero player locomotion velocity and disable gameplay input context cleanly (preserving `Pause` and `Skip`).
   - Fade non-diegetic HUD elements cleanly (`150-220ms`); apply letterbox bars strictly outside subtitle safe-area (`>= 5%` bottom inset).
2. **During Playback**:
   - Support **Pause** (freezes cutscene timeline, animation, and audio cleanly).
   - Display localized timed subtitles (`<= 2` lines, readable high-contrast backplate, speaker attribution).
   - Provide **`Hold-to-Skip` (`0.6s` radial progress ring)** on `Cancel`/`Start`/`Space` so accidental taps never skip story beats while replays skip cleanly.
3. **On Exit OR Skip (Mandatory `finally` / Cleanup Guard)**:
   - Atomically snap all participating actors, doors, triggers, and quest flags to their exact **post-cutscene end state** (never leave a boss half-walked or a door shut after skipping!).
   - Grant **`0.5s` post-cutscene grace invulnerability** so enemies cannot frame-1 hit the player on control return.
   - Restore gameplay camera, HUD visibility, audio bus ducking, and player input context inside a guaranteed cleanup/`finally` block so input can **NEVER** stay permanently locked even if the scene aborts or errors.
