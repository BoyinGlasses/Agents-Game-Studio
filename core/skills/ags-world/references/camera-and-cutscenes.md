# Gameplay Camera Feel & In-Engine Cutscene Direction (`ags-world`)

Eliminates camera nausea, jump-bobbing, mid-cutscene player deaths, and post-skip input softlocks across 2D, 2.5D, and 3D games.

## 1. Gameplay Camera Feel (Anti-Nausea & Anti-Whip)

### Mandatory Smoothing Math
- **Framerate-Independent Exponential Damping**: ALWAYS smooth camera position/rotation via:
  `t = 1.0 - exp(-lambda * dt)` -> `pos = lerp(pos, target, t)`
- **Banned Pattern**: NEVER use raw `lerp(pos, target, k * dt)` — it behaves differently at 30/60/144/240 Hz and explodes on lag spikes (`k * dt > 1.0`).

### Anti-Whip Look-Ahead, Itay Keren Side-Scroller Grammar & Vertical Stability
- **Camera Window Dead-Zone (Itay Keren — GDC *"Scroll Back"*)**: Surround the hero with an authored horizontal/vertical camera window so tiny pacing micro-steps never jitter the screen; scroll only when the player pushes past the window boundary.
- **Velocity / Aim Look-Ahead with Turnaround Hysteresis**: Bias the camera `15-25%` ahead of movement/aim direction, gated by a **`0.18-0.30s` direction-reversal hysteresis timer** (or deadzone span) so rapid Left-Right micro-adjustments never whip the viewport back and forth.
- **Platformer Ground-Latch Y-Rule**: Lock the vertical camera target to the last grounded platform elevation while airborne. Only shift vertical target smoothly on (a) landing on a new floor, (b) breaching an upper/lower vertical deadzone (falling past a ledge), or (c) intentional look-up/look-down input — NEVER bob up and down with every jump apex.
- **Camera Anchor / Magnet Zones**: Author soft spatial camera-attraction volumes around vista overlooks, boss perches, and secret ledges that gently bias framing toward the storytelling landmark without stealing control.
- **Trauma² Perlin Shake**: Drive rotational/positional micro-shake from `trauma * trauma * max_offset * screen_shake_scale` sampled via continuous Perlin noise (zero frame-to-frame random jumps).
- **3D Occlusion & Collision**: Attach 3D follow cameras to a damped `SpringArm` / sphere-cast collision pull-in (fast pull-in `lambda = 25`, slow ease-out `lambda = 4`), and dither/alpha-fade thin foreground foliage or pillars between camera and hero instead of snapping zoom wildly.
- **Combat Dual-Framing & Room Clamps**: In locked-on or boss arenas, weight target framing between player (`65-75%`) and primary threat (`25-35%`) while keeping both inside title-safe margins; in 2D/Metroidvania rooms, clamp camera bounds strictly to authored room rectangles with smooth room-transition blends (pair with [references/parallax-and-depth.md](references/parallax-and-depth.md)).

## 2. In-Engine Cutscene Direction

### Shot Grammar & Blending
- **Seamless Gameplay Handoff**: Blend smoothly over **`0.4-0.8s`** (`ease-in-out`) from the active gameplay camera into Shot 1 and back from the final shot into gameplay — ban jarring `0ms` camera snaps unless intentionally executing a hard narrative match-cut.
- **Classical Coverage**: Sequence key scenes `Establishing (spatial layout) -> Medium (character relationship) -> Close-Up (emotional beat)`. Lock the **180-degree axis** across dialogue cuts (Shot-Reverse-Shot) so characters never flip screen sides unpredictably; anchor subjects on Rule-of-Thirds intersections.
### Boss Intro Stinger & Cinematic Direction Craft
- **Boss Intro Stinger Pattern**:
  1. `0.5s` smooth camera swoop from player to boss focal point.
  2. `1.2-2.0s` boss signature pose + stylized themed nameplate + dedicated audio sting (`sfx_boss_intro_01`).
  3. `0.5s` snap-glide back behind player into ready combat stance (total runtime `<= 4.0s`, skippable).
- **Walter Murch — Rule of Six, Eye-Trace & J-Cut / L-Cut**:
  - **Rule of Six ("Sacrifice Upward")**: Prioritize cuts by **Emotion (`51%`) > Story (`23%`) > Rhythm (`10%`) > Eye-Trace (`7%`) > 2D Screen Plane (`5%`) > 3D Continuity (`4%`)**. Cut on emotional turns rather than robotic timer intervals.
  - **Eye-Trace Continuity**: Place the incoming shot's focal subject near the screen coordinates where the viewer's eyes rested at the end of the outgoing shot so attention glides effortlessly across edits.
  - **J-Cut & L-Cut Audio Leads (`0.2–0.5s`)**: Start incoming scene sound, ambience, or dialogue **`0.2–0.5s` before the visual cut (J-Cut)** or let outgoing audio trail briefly across the incoming frame (**L-Cut**) to dissolve abrupt hard-cut seams.
- **Margaret Sixel — Crosshair / Center-Frame Action Editing (*Mad Max: Fury Road*)**: In high-velocity combat cutscenes, finishers, or rapid-cut set-pieces, pin the kinetic focal point to the **same screen crosshair coordinates (center-frame)** across cuts so eyes never waste frames searching for the action.
- **Steven Spielberg — 3-Plane Depth Staging in Continuous Shots**: Compose **Foreground** (blurred framing silhouette/shoulder) + **Midground** (primary human exchange) + **Background** (approaching danger or living narrative detail) inside one continuous camera move; shift actors across depth planes to pivot dramatic power without choppy shot-reverse-shot coverage.
- **Satoshi Kon — Graphic & Motion Match Cuts**: Transition between gameplay, cutscenes, and flashbacks using matching silhouettes, shapes, or kinetic vectors (a sword arc completing into a doorway swing, a falling leaf matching a map zoom) instead of lazy `fade-to-black` cuts.
- **Akira Kurosawa — Composing Movement**: Keep motivated environmental motion (wind-whipped cloth, falling rain/ash, drifting smoke, swaying banners, foreground haze) alive through every beat — never stage dialogue in sterile, frozen rooms.
- **Hideo Kojima — Musical Needle-Drop at Vista Reveal**: Synchronize an automatic camera widen/tilt across a ridge crest or grand archway with a **timed musical theme entrance** on the exact reveal frame, turning traversal into an unforgettable cinematic peak.
- **Living Micro-Acting (STRICT BAN on Frozen Statues)**: Never park characters in rigid default idle loops or frozen poses during cutscenes. Every speaking and listening actor MUST run layered micro-acting: visible breathing cadence, subtle weight shifts, motivated eye-line and head turns toward speakers/threats, secondary cloth/hair sway, and posture shifts keyed to subtext beats.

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
