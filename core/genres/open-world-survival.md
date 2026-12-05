---
slug: open-world-survival
aliases: [open-world, survival, crafting, sandbox, voxel]
adr_invariants:
  - "Chunked world streaming (World Partition / HLOD) + 64-bit coordinates or camera-relative origin rebasing"
  - "Delta-compressed chunk save serialization storing only player/system mutations over deterministic seed"
  - "Asynchronous background navmesh, foliage, and terrain collider generation with zero main-thread stalls"
gdd_extensions:
  world:
    - "World Streaming, Biomes & Systemic Ecology"
  economy:
    - "Crafting Recipe DAG & Structural Building"
required_simulations: [graph-solver, throughput, economy]
recommended_lenses: [pcg-world-specialist, world-builder, performance-analyst, systems-designer]
---

# Genre Cartridge: Open-World, Survival & Crafting (`open-world-survival`)

## Streaming, Precision & Persistence (`system_type: world`)
- Enforce cell budgets (draw calls, triangle count, active AI actors, physics bodies per cell) and seamless HLOD transitions; worlds exceeding `~8km` from origin MUST use 64-bit world coordinates (`double` / Large World Coordinates) or origin rebasing.
- Persist world state as **seed + per-chunk delta logs** (harvested nodes, placed structures, container inventories) with versioned chunk migrators (`ags check save-compat`).

## Survival Loop, Crafting & Building (`system_type: economy`)
- Model metabolic timers (hunger, hydration, temperature, stamina) so maintenance curves reward automation/mastery instead of repetitive late-game chore loops.
- Validate the full resource -> workbench -> tier unlock **Crafting DAG** via `ags simulate graph-solver` (zero circular tool deadlocks) and structural stability/snap-grid rules for player bases.
