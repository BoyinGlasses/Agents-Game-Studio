---
slug: fighting
aliases: [fighter, 2d-fighter, arena-fighter, platform-fighter, brawler]
adr_invariants:
  - "Fixed-point deterministic simulation (zero IEEE-754 float drift across x64/ARM)"
  - "State serialize + SHA/CRC checksum <= 0.5ms per frame for GGPO-style rollback"
  - "Deterministic 60Hz tick decoupled from variable render refresh rate"
gdd_extensions:
  combat:
    - "Frame Data & Cancel Routes"
    - "Collision Boxes & Priority"
  input:
    - "SOCD & Input Buffer Rules"
required_simulations: [combat-ttk]
recommended_lenses: [combat-feel-designer, network-programmer, tech-animator]
---

# Genre Cartridge: Fighting (`fighting`)

## Mandatory Frame-Data Schema (`system_type: combat`)
Every normal, command normal, special, super, and throw MUST declare integer 60Hz frames:
- `startup` | `active` | `recovery` | `hitstun` | `blockstun` | `on_hit` (+/- advantage) | `on_block` (+/- advantage) | `proration` (initial + combo scaling) | `chip_damage`.
- **Cancel Hierarchy**: Normal -> Command Normal -> Special -> Super -> Roman/Drive Cancel. Explicitly forbid infinite blockstrings and unintended 1-frame loops.

## Collision Boxes & Throw Invulnerability (`system_type: combat`)
- Separate **Pushbox** (body spacing), **Hurtbox** (vulnerable), **Hitbox** (strike), **Projectile Box**, and **Throw Box** per animation frame.
- Wake-up and blockstun exit states MUST specify throw-invulnerability frames (typically `5f`) to prevent inescapable tick-throw vortexes.

## Input Parser & SOCD (`system_type: input`)
- **SOCD Cleaning**: Default `Left + Right = Neutral`, `Down + Up = Up` (or tournament-legal neutral option), enforced identically for hitbox/leverless, pad, and arcade stick.
- **Buffer Window**: `3f–6f` reversal/link input buffer with negative-edge toggle and lenient cardinal-diagonal motion shortcuts documented explicitly.

## Rollback Netcode Invariants
- Simulation state (positions, velocities, RNG seed, timers, hitstop counters, particle gameplay spawns) MUST live in a flat copyable struct with zero heap allocations during rollback/resimulation (`<= 8` rollback frames).
