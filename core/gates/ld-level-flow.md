> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# LD-LEVEL-FLOW — Spatial Metrics, Sightlines, Kishotenketsu & Cutscene Safety Gate

Core role: `creative-director` | Lens role: `level-designer` | Model effort: `high` | Domain: Spatial metric kit, 3-tier landmarks, level pacing, onboarding FTUE, camera comfort, cutscene safety

**Trigger**: After `ags-world` level blockouts, camera specs, cutscene shotlists, or FTUE onboarding designs before full art dressing or Pre-Production/Production gate progression

**Context to pass**:
- `design/levels/metric-kit.md`, target `design/levels/<zone>-blockout.md`, `design/levels/camera-spec.md` (if present)
- Target `design/narrative/cutscenes/<scene>-shotlist.md` (if cutscenes exist)
- Governing movement/combat GDDs (`design/gdd/*.md`)

**Prompt**:
> "Review the spatial layout, pacing, camera, and cutscene specifications against the governing movement GDDs. Verify: (1) the `hero = 1u` Spatial Metric Kit locks jump/dash/mantle/cover bounds and keeps combat corridors `>= 2.5x` hero width with safe camera ceilings; (2) Macro/Meso/Micro landmarks and sightlines guide navigation without constant minimap reliance; (3) Kishotenketsu 6-beat pacing (`Safe Intro -> Teach -> Test -> Twist -> Climax -> Breather/Reward`) and zero-modal 60-180s FTUE teach core verbs through play; (4) gameplay camera uses framerate-independent exponential damping (`1 - exp(-lambda * dt)`), turnaround hysteresis, and platformer ground-latch Y; and (5) cutscenes enforce the Cutscene Sandbox Contract (enter invulnerability/cleanup + `0.6s` Hold-to-Skip + atomic snap + `finally` input/HUD restore). Return `APPROVE`, `CONCERNS`, `REJECT`, or `NOT ASSESSED`."

**Verdicts**: APPROVE / CONCERNS / REJECT / NOT ASSESSED *(precedence: `REJECT > CONCERNS > NOT ASSESSED > APPROVE`)*

**Special Handling**:
- Strictly read-only gate evaluation: never edit level docs or scenes; start line 1 with `LD-LEVEL-FLOW: <VERDICT>`.
- Emit `NOT ASSESSED` whenever spatial metric kits, target blockout/camera/cutscene specs, or movement GDD inputs are absent or unread.
