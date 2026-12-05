# Unreal Engine 5.7 — Animation, Motion Matching & Choosers Reference

**Last verified:** 2026-12-05

## Motion Matching, Choosers & Thread-Safe AnimBP
- **Thread-Safe `BlueprintThreadSafeUpdateAnimation`**: Compute velocity, ground angle, and gameplay tags on worker threads via **Property Access** nodes — NEVER call `TryGetPawnOwner()` -> `Cast To BP_Hero` inside `Event BlueprintUpdateAnimation` (disables multi-threaded animation evaluation!).
- **Motion Matching (`PoseSearch`) + `ChooserTable`**: Select locomotion `PoseSearchDatabase` assets contextually via **Chooser Tables** (stance, weapon tag, gait) with **Inertialization** blends (`<= 0.15s`) for responsive 3Cs transitions.
- **Modular Control Rig & IK**: Use `RigLogic` / Full-Body IK (`FBIK`) for foot/hand placement; gate authoritative melee hitboxes on server simulation sweeps/timers rather than client-only `AnimNotify` frames.

**Sources:** https://dev.epicgames.com/documentation/en-us/unreal-engine/motion-matching-in-unreal-engine
