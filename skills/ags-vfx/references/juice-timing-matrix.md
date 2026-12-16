# Kinesthetic 3Cs, VFX Budgets & 6-Channel Juice Matrix (`ags-vfx`)

Game feel starts with responsive controls (**3Cs**) and peaks with tightly timed, readable multi-sensory feedback (**6-Channel Juice**) bounded by strict performance and photosensitivity caps.

## 1. Kinesthetic 3Cs Foundation (Lock Before Adding Juice)

Never mask sluggish controls with particle noise. Tune and test these mechanical timings first:
- **Coyote Time**: `80-120ms` (`5-7 frames` @ 60Hz) grace window allowing jump execution after walking off a ledge.
- **Input Buffer**: `100-150ms` (`6-9 frames`) queue for jump, attack, dodge, or parry pressed just before landing or recovery end.
- **Jump Arc Gravity Asymmetry**:
  - Apply `0.5x` apex hang gravity multiplier when `|vel.y| < apex_threshold` while jump is held for precise mid-air control.
  - Apply `1.6x-2.2x` fall gravity multiplier after apex so descents feel weighty rather than floaty.
  - Variable jump-cut (`vel.y *= 0.45-0.55` on early jump release) for crisp short hops.
- **Corner / Ledge Nudge**: Forgiving `4-8px` (2D) or `0.20-0.30m` (3D) head-bonk and ledge-lip slide assistance so near-miss jumps connect cleanly instead of snagging.
- **Combat Frame-Data Law**: Every attack splits cleanly into `Startup (anticipation windup)` -> `Active (1-3f snappy strike + smear arc)` -> `Hitstop (impact freeze)` -> `Recovery (ease-out with final 35% cancel window into dodge/next combo)`.

## 2. The 6-Channel Synchronized Juice Matrix

Every high-frequency gameplay verb coordinates 6 feedback channels — never dump feedback on one channel alone:

| Gameplay Event | 1. Anticipation | 2. Hitstop (Local-First) | 3. Visual Impact | 4. Camera Response | 5. Layered Audio | 6. Haptics (Dual-Motor) |
|---|---|---|---|---|---|---|
| **Light Hit** | `50-70ms` pose pull | `33ms` (`2f`) local | `1f` hit-flash + 6 directional sparks + `(1.12, 0.89)` stretch | `trauma +0.18`, `2px` micro-kick | Transient snap + light body (`±6%` pitch) | High `0.25`, `40ms` |
| **Heavy / Crit Hit** | `90-120ms` windup + glint | `67ms` (`4f`) local | `2f` flash + directional burst + shockwave + `(1.25, 0.80)` | `trauma +0.45`, recoil + `+3°` FOV punch (`150ms`) | 3-layer crack + sub-thud + brief LPF duck | Low `0.75` + High `0.45`, `110ms` |
| **Parry / Perfect Block** | Tight guard pose | `100ms` (`6f`) local | Radial spark ring + rim flare + inverted-brief accent | `trauma +0.55`, `+4°` FOV snap (`180ms`) | Metallic clang + harmonic ring + duck | High `0.85` + Low `0.50`, `130ms` |
| **Dash / Dodge** | `30ms` crouch coil | `0ms` | Ghost afterimages (`3-4`) + ground dust puff + `(1.22, 0.82)` | Micro lag catch-up (`+2°` FOV) | Air whoosh + cloth rustle | Low `0.20`, `50ms` |
| **Jump / Land** | `1-2f` squash | `0ms` | Jump `(0.82, 1.22)` / Land `(1.25, 0.80)` + foot dust | Ground-latch Y follow (no jump bob) | Soft step + surface layer | Low `0.15` on heavy land, `40ms` |
| **Pickup / Level-Up** | Magnet pull arc | `0ms` (`50ms` level-up) | Burst shimmer + rising numeric popup + brief rim glow | Subtle zoom-pulse on level-up | Ascending chime (combo pitch step) | High `0.30`, `60ms` |
| **Player Hurt** | Enemy telegraph | `67-83ms` (`4-5f`) local | `2f` damage flash + vignette pulse + knockback invuln blink | `trauma +0.60` directional shake | Impact thud + low-pass muffle (`200ms`) | Low `0.85`, `150ms` |
| **Boss Phase Shift** | `400-800ms` roar/charge | `83-100ms` (`5-6f`) local | Arena lighting shift + radial wave + particle burst | `trauma +0.75` + `+5°` FOV swell | Sub-drop + choir/brass sting | Low `0.95` ramp, `220ms` |

### Key Physical & Mathematical Laws
- **Local Entity Hitstop Law (Anti-Deadlock)**: ALWAYS prefer **Local Entity Hitstop** — pause only attacker & victim animation players, hitboxes, and velocities while camera shake, hit sparks, audio, and UI continue smoothly at full framerate. **STRICTLY BAN** setting `Engine.time_scale = 0.0` / `Time.timeScale = 0f` paired with scaled timers (`get_tree().create_timer(d)` lacking `ignore_time_scale=true`, or Unity `new WaitForSeconds(d)` instead of `WaitForSecondsRealtime(d)`), which deadlocks the entire game forever! (`ags check creativity` flags this statically.)
- **Volume-Conserving Squash & Stretch**: Preserve visual area (`scale_x * scale_y == 1.0`, e.g., `(0.82, 1.22)` takeoff and `(1.25, 0.80)` landing), easing back over `90-140ms` with critically damped spring curves — never robotic linear `lerp`.
- **Trauma² Perlin Shake**: Accumulate `trauma = clamp(trauma + impulse, 0.0, 1.0)`, decay linearly (`trauma = max(0.0, trauma - decay * dt)`), and compute `shake = trauma * trauma * max_offset * screen_shake_scale` sampled from continuous Perlin/Simplex noise (never jerky white-noise random teleports).
- **Audio Anti-Clipping**: Cap simultaneous identical impact events to `max_event_polyphony <= 4` with `>= 40ms` retrigger cooldown (or `0-15ms` micro-stagger on AoE multi-hits) + `±5-8%` pitch and `±1.5 dB` gain jitter.

## 3. Game Feel Foundations (Swink, Vlambeer, Sakurai & Edgar Wright)

- **Vlambeer Empty Room Test (Jan Willem Nijman)**: Strip away all textures, biomes, and music — test moving, jumping, aiming, and firing inside a bare grey box. Core controls and weapon kick MUST already feel exhilarating on raw timing, recoil, and response before decorative art is added.
- **Steve Swink's 6 Pillars of Game Feel**: Validate every core verb across all 6 pillars: **Input** (physical hardware immediacy) -> **Response** (attack/decay/sustain/release velocity curves) -> **Context** (spatial scale & landmarks making speed palpable) -> **Polish** (multi-channel impact juice) -> **Metaphor** (visual/audio material identity matching weight) -> **Rules** (risk/reward feedback loops).
- **Sakurai Hitstop Symphony**: Never rely on hitstop alone. Layer all 6 synchronized beats on every heavy blow: **Local Entity Hitstop + Directional Trauma² Shake + 1–2f Hit-Flash + Attacker/Victim Recoil Pose + Follow-Through Smear + Phase-Aligned Layered Audio**.
- **Edgar Wright Micro-Frame Audio-Visual Sync**: Lock the sharpest audio transient (`0–10ms` crack/snap), peak hit-flash frame, and micro-camera impulse to the **exact same frame** (`0ms` offset) for visceral percussive rhythm during rapid combos and transitions.

## 4. Riot Games VFX Craft, Alpha Erosion & 5-Layer Impact Anatomy

### A. Riot Games VFX Style Guide (Jason Keyser)
- **Shape Before Color**: Desaturate every VFX asset to grayscale — the effect's gameplay meaning MUST read cleanly from **silhouette and value contrast alone** before hue is introduced.
- **Intentional Shape Language**:
  - **Sharp / Jagged / Tapered Spikes**: Damage, bleed, lightning, slash lethality.
  - **Round / Billowing / Soft Curves**: Healing, shields, vapor, protective buffs.
  - **Directional Arcs / Velocity Streaks**: Trajectory, knockback vector, speed.
- **Primary / Secondary / Tertiary Value Hierarchy**: Assign **1 unmistakable Primary focal shape** (the actual hitbox/gameplay read at peak brightness), **1–2 Secondary supporting layers** (sparks, streaks), and **subtle Tertiary aftermath** (embers, smoke wisps). Never let five overlapping emitters shout at equal luminance.
- **Read Priority Law**: *"A gorgeous effect that hides the enemy silhouette or obscures an incoming attack telegraph is a BAD effect."*
- **3-Phase Fast-In Slow-Out Pacing**: Partition every burst VFX lifetime strictly into **Anticipation (`0–30%`, compact gathering energy)** -> **Peak Impact + Brief Overshoot (`10–20%`, explosive scale & peak luminance)** -> **Dissipation (`50–80%`, organic breakup & quiet decay)**.

### B. *Diablo* / *Simonschreibt* Alpha Erosion & Color Temperature Ramp (Julian Love / Simon Trümpler)
- **STRICTLY BAN Linear Alpha Fade**: Never dissolve fire, magic, slashes, or smoke via uniform `alpha = 1.0 - age_t` (creates ghostly, translucent plastic sheets).
- **Alpha Erosion + Temperature Ramp**: Drive opacity cutout with a scrolling grayscale noise mask (`smoothstep(erosion_t, erosion_t + softness, noise)`) paired with a **Color Temperature Ramp** across the eroding edge (**white-gold HDR core -> orange/crimson mid-burn -> dark charcoal ash**), so shapes break apart organically into embers and wisps.

### C. 5-Layer Combat Impact Anatomy & 3-Frame VFX Critique
Construct every melee/projectile impact from 5 orchestrated layers:
1. **Telegraph**: Compact directional buildup matching asymmetric anticipation (`ags-art-ux`).
2. **Slash / Motion Smear Ribbon**: 1–3f arc ribbon locked to the weapon swing plane (Shader Recipe 9).
3. **1–2f Impact Core + Dark Alpha Backing**: Always layer a **soft dark alpha-blended backing disc directly behind bright additive cores** so hit flashes stay punchy and readable even on bright snow, sunlit sand, or HDR arenas.
4. **Directional Velocity Sparks & Material Debris**: Velocity-stretched sparks biased along the impact normal plus surface-true debris (metal sparks, wood splinters, stone chips, energy motes).
5. **Aftermath Pulse**: Brief (`60–100ms`) local point-light pulse + bounded radial distortion shockwave (Shader Recipe 10) + eroding smoke/dust plume + subtle floor scorch/slash decal.

- **3-Frame VFX Critique (`Telegraph / Peak / Dissolve`)**: Freeze-capture every new combat effect at 3 checkpoints — **Telegraph frame** (clear threat/direction), **Peak frame** (unmistakable silhouette + Dark Alpha Backing contrast, zero enemy occlusion), and **Dissolve frame** (clean noise erosion, zero plastic fade) — before shipping to `LF-LOOKDEV-JUICE`.

## 5. VFX Budgets & Anti-Over-Juice Safety Caps
- **Overdraw & Emitter Caps**: Pool all hit sparks, decals, damage numbers, and trails; enforce hard per-emitter particle caps and off-screen culling; pre-warm GPU particle materials during load screens.
- **Readability Priority**: Allied VFX alpha and size MUST NEVER obscure enemy attack telegraphs, danger decals, or player hurtboxes.
- **Photosensitivity Cap (WCAG 2.3.1)**: Strictly cap full-screen or high-luminance flashes at `<= 3 Hz` (never rapid strobe hits).
- **Accessibility Knobs**: Wire `screen_shake_scale` (`0.0-1.0`), `flash_reduction` toggle, and `hitstop_scale` into player settings (`design/accessibility-requirements.md`).
