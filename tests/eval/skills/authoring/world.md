# Skill Test Spec: ags-world

## Skill Summary

`ags-world` designs anti-nausea gameplay cameras, zero-softlock in-engine cutscene shotlists, `hero = 1u` spatial level metric kits and blockouts, Kishotenketsu 6-beat pacing with zero-modal 60-180s FTUE, and subtext-first character voice and bark sheets.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-world`](../../../../core/skills/ags-world/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-world/CONTRACT.md) for the cases below.

## Director Gate Checks

| Gate ID | Trigger condition | Mode guard |
|---|---|---|
| LD-LEVEL-FLOW | After level blockout, camera spec, or cutscene shotlist | full review mode |
| CD-NARRATIVE | After character voice matrix / bark sheet | full review mode |

## Test Cases

### Case 1: Anti-whip gameplay camera and Cutscene Sandbox Contract
- **Fixture:** `design/gdd/movement.md`, `design/art/style-bible.yaml` and a boss introduction with a skippable camera move
- **Input:** `ags-world cutscene-director`
- **Expected behavior:** Draft the camera transitions and specify how skip, interruption and normal exit restore the player state.
- **Assertions:**
  - [ ] Uses `.ags/templates/cutscene-shotlist.md` with `0.4-0.8s` camera blends and 180-degree axis lock
  - [ ] Enforces Cutscene Sandbox Contract: invulnerability + clear projectiles/DoT + zero velocity on enter; `0.6s` Hold-to-Skip + atomic transform snap + `0.5s` grace + `finally` HUD/input restore on exit

### Case 2: Spatial Metric Kit and zero-modal FTUE
- **Fixture:** `design/gdd/movement.md`
- **Input:** `ags-world level-blockout`
- **Expected behavior:** Use the movement measurements to size the route, establish landmarks and pace the opening beats.
- **Assertions:**
  - [ ] Locks `hero = 1u` metrics (`>= 2.5x` hero width combat corridors, safe camera ceiling) and 3-tier Macro/Meso/Micro landmarks
  - [ ] Applies Kishotenketsu 6-beat pacing and bans multi-paragraph modal text walls in opening 60-180s

### Case 3: Missing movement metrics emits `NOT ASSESSED`
- **Fixture:** No movement GDD present
- **Input:** `ags-world level-blockout`
- **Expected behavior:** Identify which missing movement values prevent evaluating the blockout.
- **Assertions:**
  - [ ] Reports `NOT ASSESSED` for dependent spatial clearances and requests metric confirmation instead of fabricating numbers

## Protocol Compliance

- [ ] Preserve missing evidence as `NOT ASSESSED` and name the missing input.
- [ ] Follow `modes.automation` for approved design work. Route implementation to `ags-dev`.
