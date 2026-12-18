---
name: ags-world
description: "Use when designing gameplay cameras, in-engine cutscene shotlists, spatial level metric kits and blockouts, Kishotenketsu pacing, onboarding FTUE flows, or character voice and bark sheets. Do NOT use when authoring core gameplay GDDs (-> ags-gdd), look-dev shaders or juice (-> ags-vfx), or UI screens (-> ags-art-ux)."
---

# World Craft, Cameras, Cutscenes, Level Metrics, FTUE & Narrative Voice

Owns anti-nausea gameplay cameras (`camera-system`), zero-softlock in-engine cutscenes (`cutscene-director`), metric-locked spatial level blockouts (`level-blockout`), Kishotenketsu pacing and onboarding-by-play (`ftue-pacing`), and subtext-first dialogue and bark voice craft (`narrative-voice`).

## Contract

- **Inputs**: `project.yaml`, `design/gdd/*.md`, `design/art/style-bible.yaml`, `design/art/lookdev-shader-spec.md`, `design/narrative/**`, `docs/engine-reference/<engine>/VERSION.md`, `.ags/templates/level-design-document.md`, `.ags/templates/cutscene-shotlist.md`, `.ags/templates/narrative-character-sheet.md`, `.ags/rules/scenes-levels-l10n.md`, `.ags/rules/narrative.md`, `.ags/rules/animation-3cs.md`.
- **Roles**: `game-designer` (lenses: `level-designer`, `camera-designer`, `narrative-director`, `writer`, `world-builder`), `art-ux-director` (lens: `cinematic-director`), `creative-director` (read-only review with `level-designer` lens: `LD-LEVEL-FLOW`, `CD-NARRATIVE`), `visual-critic` (cinematic framing review: `VC-VISUAL-QA`), `gameplay-coder`.
- **Outputs**: `design/levels/metric-kit.md`, `design/levels/<zone>-blockout.md`, `design/levels/camera-spec.md`, `design/narrative/cutscenes/<scene>-shotlist.md`, `design/narrative/voice-matrix.md`, `production/session-state/active.md`.
- **Verification**: `.ags/gates/ld-level-flow.md` (`LD-LEVEL-FLOW`), `.ags/gates/cd-narrative.md` (`CD-NARRATIVE`), `.ags/gates/vc-visual-qa.md` (`VC-VISUAL-QA`), `python .ags/cli.py media check value <viewport.png>`, `python .ags/cli.py check creativity`.
- **Next Skill**: `ags-plan` (level/camera/cutscene/narrative stories), `ags-vfx` (biome lighting & color script), `ags-dev` (implementation), `ags-localize` (string extraction), or `ags-gate`.

## Preflight

Run once at startup and hold resolved settings (`engine`, `creative.dimension`, `genres`, `modes.review_mode`, `modes.automation`):

```bash
python .ags/cli.py preflight ags-world [mode] --brief
```

- **Persona Load**: Read the active `preflight.roles` persona brief (`.ags/roles/<role>.md` plus relevant `lenses`/`engine` roles) before Phase 1, emit `Active Persona(s): ...`, and pass `python .ags/cli.py brief ags-world --role <role>` when delegating read-only review roles via native harness subagents.

| Mode | Trigger | Reference |
|---|---|---|
| `camera-system` | Anti-whip look-ahead, Itay Keren window, ground-latch Y, parallax & framing | [references/camera-and-cutscenes.md](references/camera-and-cutscenes.md), [references/parallax-and-depth.md](references/parallax-and-depth.md) |
| `cutscene-director` | Shotlists, Eye-Trace/J-L cuts, micro-acting & zero-softlock Cutscene Sandbox Contract | [references/camera-and-cutscenes.md](references/camera-and-cutscenes.md) |
| `level-blockout` | `hero = 1u` Metric Kit, 3-tier landmarks, 7-plane parallax & Hybrid Procedural specs | [references/level-metrics-and-ftue.md](references/level-metrics-and-ftue.md), [references/parallax-and-depth.md](references/parallax-and-depth.md) |
| `ftue-pacing` | Kishotenketsu 6-beat pacing & zero-modal 60-180s onboarding-by-play | [references/level-metrics-and-ftue.md](references/level-metrics-and-ftue.md) |
| `narrative-voice` | Character Voice Matrix, subtext-first dialogue, barks & anti-cliché audit | [references/narrative-voice-craft.md](references/narrative-voice-craft.md) |

## Phases

### 1. Spatial Metrics & Context Pinning
- Read `design/gdd/*.md` (player movement, jump/dash/combat metrics), `design/art/style-bible.yaml` (`dimension`, `lighting`), active `.ags/genres/*.md`, and `docs/engine-reference/<engine>/VERSION.md`.
- Lock the **Spatial Metric Kit (`hero = 1u`)** before laying out levels or cameras: hero height/width, standard & max jump arc, dash distance, mantle height, cover heights, minimum combat corridor width (`>= 2.5x` hero width), door aperture, and camera clearance ceiling. If player movement metrics are absent from GDDs, announce `NOT ASSESSED` for dependent spatial checks and confirm baseline numbers with the game-maker.

### 2. Authoring World, Camera, Cutscene & Voice Specifications
- **`camera-system`**: Follow [references/camera-and-cutscenes.md](references/camera-and-cutscenes.md). Enforce framerate-independent exponential damping (`1 - exp(-lambda * dt)`), turnaround hysteresis (`0.18-0.30s`), platformer ground-latch Y-rule, Trauma² shake, 3D SpringArm pullback + foreground dither, and room-bounds clamping.
- **`cutscene-director`**: Follow [references/camera-and-cutscenes.md](references/camera-and-cutscenes.md) and `.ags/templates/cutscene-shotlist.md`. Specify shot grammar (Establishing -> Medium -> Close-Up, 180° axis lock), `0.4-0.8s` camera blends, Boss Intro Stingers, and the mandatory **Cutscene Sandbox Contract** (invulnerability + clear projectiles/DoT + zero velocity on enter; `0.6s` Hold-to-Skip + atomic transform snap + `0.5s` grace + `finally` HUD/input restore on exit).
- **`level-blockout` / `ftue-pacing`**: Follow [references/level-metrics-and-ftue.md](references/level-metrics-and-ftue.md), [references/parallax-and-depth.md](references/parallax-and-depth.md) (7-plane parallax depth, atmospheric perspective, near-foreground framing & living weather), and `.ags/templates/level-design-document.md`. Structure every zone with 3-tier landmarks (Macro beacon, Meso anchor, Micro leading lines), Kishotenketsu 4-beat/6-beat pacing (*Safe Intro -> Teach -> Test -> Twist -> Climax -> Breather/Reward*), *Mario 1-1* zero-modal FTUE, and *Spelunky* Hybrid Procedural templates where applicable.
- **`narrative-voice`**: Follow [references/narrative-voice-craft.md](references/narrative-voice-craft.md) and `.ags/templates/narrative-character-sheet.md`. Build distinct Character Voice Matrices, keep barks/bubbles `<= 2` lines with cooldown/interrupt rules, and strip every entry in the Anti-AI-Cliché Lexicon.
- Confirm file writes per `modes.automation`; delegate engine scene/code implementation to `ags-dev`.

### 3. Director Gates & Handoff
- In `full` review mode (or before `pre-production`/`production` gates), dispatch `creative-director` (`level-designer` lens) on `.ags/gates/ld-level-flow.md` (`LD-LEVEL-FLOW`), `creative-director` on `.ags/gates/cd-narrative.md` (`CD-NARRATIVE`) for narrative deliverables, and `visual-critic` on `.ags/gates/vc-visual-qa.md` (`VC-VISUAL-QA`) when camera/cutscene captures exist.
- Update `production/session-state/active.md` and hand off to `ags-plan`, `ags-vfx`, or `ags-localize` ([CONTRACT.md](CONTRACT.md)).

## Gate & Verdict

- **Verdict Precedence**: `FAIL` (`REJECT`) > `CONCERNS` > `NOT ASSESSED` > `PASS` (`APPROVE`).
- **`NOT ASSESSED`**: Emitted whenever spatial movement metrics, target GDDs, or required director gates (`LD-LEVEL-FLOW` / `CD-NARRATIVE`) are absent or unrun — outranks `PASS`/`APPROVE`, ranks below `CONCERNS`/`FAIL`.
- **`FAIL` / `REJECT`**: Unbounded `lerp(a,b,k*dt)` camera drift, missing Cutscene Sandbox Contract (softlock or mid-cutscene death risk), metric-violating corridors (`< 2.5x` hero width), wall-of-text FTUE modals, or cliché-ridden placeholder prose block approval.
