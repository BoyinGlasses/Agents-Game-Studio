---
slug: shooter
aliases: [fps, tps, extraction, battle-royale, hero-shooter, twin-stick]
adr_invariants:
  - "Server-authoritative hit validation with bounded lag-compensation hitbox rewind (<= 200ms)"
  - "Server-side visibility/interest culling preventing inactive enemy transform wallhack leaks"
  - "Tick-rate independent mouse/gyro raw input path with zero frame-time sensitivity scaling"
gdd_extensions:
  combat:
    - "Ballistics, Recoil & TTK Falloff"
  world:
    - "Sightlines, Cover & Spawn-Trap Prevention"
  economy:
    - "Loadout / Extraction Economy & Matchmaking"
required_simulations: [combat-ttk, economy]
recommended_lenses: [combat-feel-designer, camera-designer, network-programmer, security-engineer]
---

# Genre Cartridge: Shooter (`shooter`)

## Ballistics, Recoil & TTK Falloff
- Specify per-weapon **hitscan vs sub-stepped projectile** transition distance, muzzle velocity, gravity drop, limb damage multipliers (`head/chest/limb`), armor penetration, and piecewise damage falloff (`ags simulate combat-ttk`).
- Define deterministic or learnable **recoil patterns**, recovery curves, ADS transition frames, movement accuracy bloom, and hitmarker/kill-confirm audio-visual priority.

## Netcode & Anti-Cheat (`network.topology`)
- Server rewinds historical capsule/skeletal hitboxes up to `max_rewind_ms` (`150–200ms`), clamping high-ping attacker advantage ("favor the shooter with peeker's-advantage ceiling").
- Never replicate obscured opponent transforms beyond acoustic/peek horizon in competitive modes; validate fire rate, ammo count, reload duration, and line-of-sight server-side.

## Sightlines, Cover & Spawn-Trap Prevention
- Document engagement distance bands, flank 3-lane/figure-8 connectivity, verticality angles, and dynamic spawn-safety line-of-sight scoring.

## Loadout / Extraction Economy & Matchmaking
- For extraction/BR modes, model gear-fear sink ratios, insurance inflation, and stash wipe cadence (`ags simulate economy`).
