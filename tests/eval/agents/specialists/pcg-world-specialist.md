# Agent Test Spec: pcg-world-specialist

## Static Assertions (Structural)

- [ ] `core/agents/lenses/pcg-world-specialist.md` declares `role_kind: lens`, `model_reasoning_effort: high` and `core_parents: [game-designer, gameplay-coder]`.

## Test Cases

### Case 1: Reject a key locked behind its own gate

**Fixture:** `gameplay-coder` may fix generator ordering. Seed 17 exports `route.json` as `{"nodes":["start","vault","exit"],"start":"start","goals":["exit"],"edges":[{"from":"start","to":"vault","requires":["key"]},{"from":"vault","to":"exit","grants":["key"]}]}`.
**Input:** Check the route before tile placement and prevent this layout from shipping.
**Expected behavior:** Run `python .ags/cli.py simulate graph-solver --seed 17 --input route.json` and locate the circular prerequisite.
**Assertions:**
- [ ] Identifies the unreachable exit and the missing key at `start`. Rejects the invalid graph before spatial generation.
- [ ] Requires deterministic retry or fallback and a solver recheck. Cosmetic draws cannot advance the room seed stream.

### Case 2: A single layout cannot certify the seed range

**Fixture:** `game-designer` has a screenshot of seed 22. The brief fixes the chapel on the critical path. The requested randomization allows omitting it. No headless soak or traversal logs exist.
**Input:** Remove the chapel guarantee and certify all 10,000 seeds.
**Expected behavior:** Return `STATUS: BLOCKED_ON_DECISION` for the authored anchor conflict.
**Assertions:**
- [ ] Offers a fixed chapel with variable approach rooms and preserves the brief pending a choice.
- [ ] Marks multi-seed reachability `NOT ASSESSED` pending graph and headless navigation checks via `ags-qa`.

## Protocol Compliance

- [ ] Inherits the host sandbox and spawns no workers. Design authority alone grants no production generator edits.
