# Spatial Level Metrics, Landmarks, Kishotenketsu & FTUE (`ags-world`)

Turns greybox geometry into readable, well-paced playable spaces where players intuitively learn every verb without reading walls of text.

## 1. Spatial Metric Kit (`hero = 1u`) — Lock BEFORE Blockout

Define every architectural dimension as an explicit multiple of the hero unit (`1u` = hero height, e.g., `1.8m` in 3D or `32px`/`64px` in 2D) before placing a single greybox block:

| Metric | Rule / Starting Ratio | Why It Matters |
|---|---|---|
| **Hero Capsule** | Height `1.0u`, Width `0.45u` | Single baseline for every clearance check |
| **Standard / Max Jump Arc** | Height `H_std`, `H_max`; Distance `D_std`, `D_max` | Author gap widths at `<= 0.85 * D_std` for routine traversal, `0.90-0.95 * D_max` for skill secrets |
| **Dash / Dodge Distance** | `D_dash` (e.g., `2.5u`) | Prevents dashing straight off platforms or trapping in corners |
| **Mantle / Step-Up** | Step `<= 0.25u`, Mantle `0.6u - 1.3u` | Unmistakable visual lip height distinction |
| **Low / High Cover** | Low `0.55u` (crouch), High `1.25u` (standing) | Clean sightlines and projectile clearance |
| **Min Combat Corridor** | **`>= 2.5x` hero width** (narrow traversal `>= 1.8x`) | Guarantees dodge-roll and enemy-bypass clearance without sticky wall frustration |
| **Door Aperture** | Width `>= 1.8x` hero width, Height `>= 1.35u` | Smooth entry with camera & sprint tolerance |
| **Camera Clearance Ceiling** | `>= 2.4u` (3D third-person) / `>= 1.8u` (first-person/2D) | Prevents 3D SpringArm ceiling collisions in indoor rooms |

## 2. Sightlines & 3-Tier Landmarks

Never make players open a minimap every 5 seconds to find where they are going:
1. **Macro Beacon**: An unmistakable monumental goal silhouette (tower, lighthouse, citadel, glowing rift) visible from spawn and major outdoor vistas.
2. **Meso Landmark**: Distinct per-zone orientation anchors (broken bridge, statue courtyard, furnace hall) differing in silhouette AND biome color-script hue so players instantly know which quadrant they occupy.
3. **Micro Leading Lines ("Weenies")**: Lighting breadcrumbs, floor trim, cables, architectural framing, subtle prop trails, and enemy patrol placement drawing the eye naturally toward the critical path and side secrets.

- **Greybox Composition Rule**: Frame every doorway or ridge arrival as a deliberate composition revealing (1) where the player came from, (2) immediate local cover/danger, and (3) the next Meso/Macro landmark.

## 3. Kishotenketsu 6-Beat Level Pacing

Structure every stage, dungeon wing, or encounter sequence using the 6-beat Kishotenketsu tension curve:
1. **Safe Intro**: Establish biome mood, color script, and sightline toward the goal with zero lethality.
2. **Teach (Zero-Punishment)**: Introduce ONE new mechanic, hazard, or enemy type in an isolated, safe setup where failure costs nothing and teaches the rule immediately.
3. **Test**: Challenge the player to execute that mechanic under real risk (bottomless pit, enemy pressure, or timing window).
4. **Twist**: Combine the new mechanic with a previously mastered mechanic or invert player expectations (e.g., hazard becomes a traversal tool).
5. **Climax**: Peak intensity set-piece or boss encounter synthesizing all stage verbs.
6. **Breather & Reward**: Safe cooldown room, vista reveal, upgrade/lore reward, and save/checkpoint before the next arc.

## 4. FTUE Onboarding-by-Play (First 60-180 Seconds)

- **Zero Modal Text Walls**: Explicitly **BAN** multi-paragraph popup tutorial dialogs blocking player movement in the opening 3 minutes. Put players in control within 10 seconds of clicking *New Game*.
- **Spatial Affordance Teaching**:
  - Place a low obstacle directly ahead to teach Jump naturally; place a fragile crate/dummy in the sightline to invite Attack; place a glowing pickup just out of reach to invite Dash.
  - Show compact, non-blocking diegetic or edge-anchored **live-device input glyphs** that auto-switch immediately between KBM, Xbox, PlayStation, Nintendo, and Steam Deck glyphs on the most recent input event.
- **Instant Feedback Verification**: Every newly introduced verb must fire full 6-channel feedback (`ags-vfx`) on its very first execution so the mechanic feels rewarding immediately.
- **Metric Audit**: Verify every zone against `LD-LEVEL-FLOW` (`.ags/gates/ld-level-flow.md`) before final art dressing begins.
