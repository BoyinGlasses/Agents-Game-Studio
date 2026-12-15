---
slug: roguelike-arpg
aliases: [action-arpg, action-rpg, roguelike, roguelite, deckbuilder, bullet-heaven, arpg, soulslike, metroidvania, hack-and-slash]
adr_invariants:
  - "Seeded per-stream PRNG (map, loot, combat, shop) so seeds replay deterministically without save-scum drift"
  - "Tag-driven modifier pipeline separating Base, AdditiveSum, MultiplicativeProduct, and FlatPost buckets"
  - "Object pooling / spatial-hash / GPU instancing when active projectiles or swarm enemies exceed 500"
gdd_extensions:
  combat:
    - "Damage Buckets, Synergy Matrix & Telegraph Cadence"
  world:
    - "Run Topology / Lock-and-Key Graph"
  economy:
    - "Drop Odds, Pity & Meta-Progression Curve"
required_simulations: [combat-ttk, odds, graph-solver]
recommended_lenses: [systems-designer, combat-feel-designer, balance-simulator, pcg-world-specialist]
---

# Genre Cartridge: Roguelike, Deckbuilder, Soulslike, Metroidvania & ARPG (`roguelike-arpg`)

## Damage Buckets, Synergy Matrix & Telegraph Cadence
- Explicitly assign every buff, relic, card, or affix to a named math bucket (`Base * (1 + sum(Additive)) * prod(Multiplicative) + Flat`) with hard caps on cooldown reduction, dodge, and proc-chain recursion depth (preventing infinite proc-on-proc crashes).
- Soulslike/ARPG combat must specify stamina costs, commitment recovery, i-frame windows, poise/stagger thresholds, and clear silhouette/audio boss telegraphs.

## Run Topology / Lock-and-Key Graph
- Deckbuilders & roguelites MUST isolate RNG streams (`map_rng`, `reward_rng`, `combat_rng`) and verify draw/drop curves via `ags simulate odds`.
- Metroidvanias MUST model ability gates (`double_jump`, `dash`, `grapple`) as a directed state-flag graph verified softlock-free via `ags simulate graph-solver`.

## Drop Odds, Pity & Meta-Progression Curve
- Record drop weights, pity thresholds and reset rules. Compare expected rewards per run with permanent upgrade costs and verify the curve with `ags simulate odds`.
