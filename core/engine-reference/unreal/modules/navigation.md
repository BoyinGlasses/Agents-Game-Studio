# Unreal Engine 5.7 — Navigation, StateTree & MassEntity AI Reference

**Last verified:** 2026-12-05

## StateTree, Smart Objects & MassEntity
- **StateTree (`UStateTreeComponent`)**: Preferred hierarchical, data-driven AI brain in UE 5.4–5.7 (lighter memory footprint and cleaner evaluator/condition transitions than legacy Behavior Trees). Pair with **Environment Query System (`EQS`)** and **Smart Objects** for world interactions.
- **World Partition NavMesh & MassEntity**: Use dynamic/chunked `ARecastNavMesh` data layers for open worlds, and **MassEntity** (`FMassFragment`, `UMassProcessor`, ZoneGraph) when simulating `1,000–10,000+` ambient pedestrians, swarm enemies, or RTS units.

**Sources:** https://dev.epicgames.com/documentation/en-us/unreal-engine/statetree-in-unreal-engine
