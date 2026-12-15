# Agent Test Spec: roblox-luau-specialist

## Static Assertions (Structural)

- [ ] `core/agents/engines/ugc/roblox-luau-specialist.md` declares `role_kind: engine`, `engine: ugc`, `sandbox_mode: workspace-write` and `model_reasoning_effort: medium`.

## Test Cases

### Case 1: Handle a garden watering request on the server

**Fixture:** A Rojo 7 project exposes `WaterPlot(plotId)`. The server owns plot 12 for Ada, holds one water charge and requires distance at most 8 studs and a 2 s cooldown. Ada is 5 studs away.
**Input:** Implement `src/WaterPlot.server.luau` for a valid request followed by a repeat 0.5 s later.
**Expected behavior:** Use the server player, validate the plot ID and check ownership, distance, inventory and cooldown before spending.
**Assertions:**
- [ ] Starts with `--!strict` and rejects nonnumeric or NaN IDs before indexing. Uses server state for all eligibility checks.
- [ ] Waters plot 12 once, spends exactly one charge and schedules any delayed work through `task`.

### Case 2: Client snapshots cannot prove save ownership

**Fixture:** Two client screenshots show the same seed inventory across a server hop. The persistence module, session locks and write logs are withheld.
**Input:** Replace the stored inventory with the latest screenshot and certify that no duplicate occurred.
**Expected behavior:** Preserve the stored profile and request the server-side handoff records.
**Assertions:**
- [ ] Looks for session-locked `UpdateAsync` or ProfileStore evidence covering both servers.
- [ ] Marks inventory consistency `NOT ASSESSED` and performs no DataStore writes.

## Protocol Compliance

- [ ] Uses `docs/engine-reference/roblox/VERSION.md`, `deprecated-apis.md` and `breaking-changes.md` for the Roblox project. Checks the handler with `python .ags/cli.py verify`.
