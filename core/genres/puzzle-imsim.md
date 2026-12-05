---
slug: puzzle-imsim
aliases: [puzzle, zachtronics, immersive-sim, imsim, sokoban, automation-puzzle]
adr_invariants:
  - "Data-driven systemic stimulus/element propagation matrix (zero per-level bespoke script hacks)"
  - "Command-pattern undo/redo stack or instant state-snapshot rewind for puzzle iteration"
  - "Automated headless puzzle/graph reachability verifier proving >=1 intended solution exists"
gdd_extensions:
  world:
    - "Puzzle Dependency Chart & Systemic Matrix"
  ui:
    - "Undo/Rewind & Pareto Histogram UX"
required_simulations: [graph-solver, throughput]
recommended_lenses: [level-designer, systems-designer, ai-programmer]
---

# Genre Cartridge: Puzzle, Zachtronics & Immersive Sim (`puzzle-imsim`)

## Puzzle Dependency Charts & Systemic Chemistry (`system_type: world`)
- Author a **Puzzle Dependency Chart (PDC)** mapping mechanics taught -> combined -> twisted, verified free of accidental sequence breaks or dead-ends via `ags simulate graph-solver`.
- Immersive Sims MUST define a universal **Stimulus/Surface Matrix** (`fire`, `water`, `electricity`, `ice`, `weight`, `sound_db`, `light_level`) evaluated identically across player, AI, and world props — ban hardcoding one-off room triggers that ignore systemic rules.

## Iteration Ergonomics & Open-Ended Scoring (`system_type: ui`)
- Discrete puzzles require `O(1)` **Undo / Reset** (preserving redo history across resets). Open-ended engineering puzzles optimize multi-axis Pareto metrics (e.g., `cost`, `cycles`, `footprint`) with friend/global percentile histograms.
