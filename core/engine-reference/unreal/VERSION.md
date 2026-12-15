# Unreal Engine — Version Reference

| Field | Value |
|-------|-------|
| **Engine Version** | Unreal Engine 5.7 |
| **Engine Version (unreal)** | 5.7 |
| **Installed at pin time** | NOT DETERMINED — `ags-settings` probes the installed editor and records the result here. |
| **Release Date** | November 2025 |
| **Project Pinned** | 2026-12-05 |
| **Last Docs Verified** | 2026-12-05 |
| **LLM Knowledge Cutoff** | May 2025 |

## Knowledge Gap & Installed-Version Warning
Models trained up to May 2025 lack UE 5.6–5.7 API updates and often misstate 5.4–5.5 APIs. Conversely, if the local `.uproject` targets an older editor (`5.4`/`5.5`), check `Installed at pin time` before emitting 5.7-only symbols.

## Post-5.3 Version Timeline (Verified Release Dates)
| Version | Release | Risk Level | Key Systems Introduced / Matured |
|---|---|---|---|
| **5.4** | Apr 2024 | MEDIUM | **Motion Matching** & **Choosers** production-ready, Modular Control Rig, Render Graph optimizations |
| **5.5** | Nov 2024 | HIGH | **MegaLights** (experimental), **Mover 2.0** (next-gen rollback-friendly movement), Zen Server streaming, StateTree improvements |
| **5.6** | Jun 2025 | HIGH | Fast Geometry Streaming, Hardware Ray Tracing / Lumen 60fps console optimizations, MetaHuman Animator in-engine |
| **5.7** | Nov 2025 | HIGH | **PCG** production-ready, **Substrate** production-ready opt-in, **Iris** replication maturation, **Mover 2.0** + **StateTree** + **MassEntity** gameplay integration |

## Key Architectural Selection Notes (UE 5.7)
- **Standard Materials vs Substrate**: Standard UE materials (`BaseColor/Metallic/Roughness`) remain fully supported and default; enable **Substrate** (`r.Substrate=1`) only when layered slab shading justifies shader/memory overhead on target hardware.
- **Character Movement**: `UCharacterMovementComponent` (`CMC`) remains battle-tested for standard client-server games; **Mover 2.0** (`UMoverComponent`) decouples kinematic/physics movement modes cleanly with network rollback/Chaos integration.
- **AI & Crowds**: Prefer **StateTree** + **Smart Objects** over legacy Behavior Trees for new AI state logic, and **MassEntity** for `1,000+` crowd/ambient entities.
- **Replication**: Classic `NetDriver` + **Push Model** is standard; **Iris** (`net.Iris.UseIrisReplication=1`) scales large-world / high-player-count replication.

## Verified Sources
- https://dev.epicgames.com/documentation/en-us/unreal-engine/whats-new
