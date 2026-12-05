---
slug: rts-4x-sim
aliases: [rts, 4x, grand-strategy, colony-sim, factory, city-builder, strategy, management, tower-defense]
adr_invariants:
  - "Strict UPS (deterministic simulation tick) vs FPS (interpolated render) separation"
  - "Deterministic command-turn stream with periodic tick state-hash desync detection"
  - "Data-oriented spatial/chunk arrays for 10,000+ active units, belts, or agents"
gdd_extensions:
  world:
    - "Crowd Navigation & Map Topology"
  economy:
    - "Production Throughput & Resource DAG"
  ai:
    - "AI Scheduling & Diplomacy Rules"
  ui:
    - "Nested Tooltip & Map-Lens UX"
required_simulations: [throughput, economy, graph-solver]
recommended_lenses: [ai-programmer, economy-designer, balance-simulator, performance-analyst]
---

# Genre Cartridge: RTS / 4X / Colony-Sim / Factory (`rts-4x-sim`)

## Simulation & Lockstep Determinism
- Decouple simulation ticks (`UPS`, e.g., `20–60Hz`) from rendering (`FPS`). Lockstep multiplayer transmits player commands (`tick_id`, `player_id`, `cmd_payload`) rather than unit transforms; verify tick CRC hashes across peers.
- Cross-platform determinism requires integer/fixed-point math or software float rules, deterministic collection iteration order (never hash-pointer order), and seeded RNG per subsystem.

## Crowd Navigation & Logistics (`system_type: world` / `economy`)
- Use hierarchical pathfinding (**HPA\***) or **Flow Fields** + local RVO/boids separation for `1,000–10,000+` units; forbid per-unit full-map A\* on every tick.
- Factory/colony logistics must specify item-per-minute belt/pipe capacities, inserter/worker latency, backpressure behavior, and power brownout priority tiers (`ags simulate throughput`).

## AI Decision Architecture (`system_type: ai`)
- Bound AI frame slice (`<= 2ms/tick`) via time-sliced **Utility AI**, **GOAP/HTN**, or **AI Storyteller** threat-point budgets. Expose AI difficulty modifiers transparently (distinguish smart tactics from resource-cheat multipliers).

## High-Density Strategy UX (`system_type: ui`)
- Support lockable **nested tooltips** (hover-to-pin `0.4s` -> inspect hyperlinked sub-terms), **map lenses/overlays** (logistics, threat, fertility, diplomacy), and multi-unit selection control groups.
