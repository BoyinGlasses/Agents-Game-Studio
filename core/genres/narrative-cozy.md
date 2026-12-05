---
slug: narrative-cozy
aliases: [vn, visual-novel, interactive-fiction, crpg, cozy, farming, life-sim, adventure, point-and-click]
adr_invariants:
  - "Externalized localization-ready dialogue scripts (Ink/Yarn/JSON) with stable line IDs — zero hardcoded prose in code"
  - "Static state-flag / dialogue DAG validation ensuring zero unreachable endings or broken quest states"
  - "Deterministic calendar/season/relationship save state with versioned schema migration"
gdd_extensions:
  narrative:
    - "Branching State Graph &VN/Dialogue UX"
  world:
    - "Calendar, NPC Schedules & Cozy Loop"
required_simulations: [graph-solver, economy]
recommended_lenses: [narrative-director, writer, localization-lead, ux-designer]
---

# Genre Cartridge: Visual Novel, CRPG, Cozy & Life-Sim (`narrative-cozy`)

## Branching Dialogue & VN Standard UX (`system_type: narrative`)
- Verify quest and dialogue flag graphs via `ags simulate graph-solver` so mutually exclusive flags never orphan main-story progression. CRPG skill checks must state fail-forward branches (failure opens an alternate complication rather than a reload wall).
- Mandatory **VN / Dialogue UX Baseline**: scrollable dialogue backlog with voice replay, state rollback (VN), skip-read-only vs skip-all toggle, auto-advance speed slider, text-box hide key, and persistent seen-line tracking across saves.

## Cozy Calendar, Farming & Relationship Matrix (`system_type: world`)
- Specify day/time tick rate, stamina/bedtime soft vs hard pass-out rules, crop/crafting season profitability (`ags simulate economy`), NPC daily schedule state tables, and gift/heart milestone triggers.
