# Skill Test Spec: ags-simulate

## Skill Summary

`ags-simulate` evaluates concrete inputs using the deterministic CLI and `.ags/state/sim-receipt.json`.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-simulate`](../../../../core/skills/ags-simulate/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-simulate/references/sim-engines-guide.md) for the cases below.

## Test Cases

### Case 1: Deterministic Monte Carlo economy & gacha pity audit

**Fixture:**
- For 30 days, a ten-player cohort has daily faucet 100, sink 60 and zero jitter.
- A separate gacha model has base rate 0.006, soft pity 74, hard pity 90 and no 50/50.
- Use seed 42 for each run.

**Input:** `ags-simulate economy`

**Input:** `ags-simulate odds` (run separately with the gacha model)

**Expected behavior:** Run both simulations separately with the stated seed. Record the first receipt before the second run replaces it. Inspect the economy warning and pity distribution.

**Assertions:**
- [ ] Both outputs identify engine, seed and input hash.
- [ ] The sink coverage ratio is 0.60.
- [ ] The reported pity percentiles stay at or below 90 pulls.
- [ ] No prose-only estimate receives execution credit.
- [ ] The recorded results preserve the first engine’s metrics before the second run.

---

### Case 2: Idle prestige curve above 10^308 without IEEE-754 overflow

**Fixture:**
- An idle curve has starting cost 10, growth 1.15, production 1 growing by 1.06 and 5,100 levels.
- The wall threshold is 3,600 seconds.

**Input:** `ags-simulate idle-curve`

**Expected behavior:** Evaluate the large costs using `BigDouble` and report where waiting times exceed the configured limit.

**Assertions:**
- [ ] The model exceeds 1e308 without overflow or infinite metrics.
- [ ] The receipt identifies the wall warning.
- [ ] No wall claim is based solely on inspecting the formula.

---

### Case 3: Progression/quest DAG softlock detection

**Fixture:**
- The graph starts in the courtyard with no flags.
- Its only edge to the vault requires a key granted only inside the vault.
- The vault is the goal.

**Input:** `ags-simulate graph-solver`

**Expected behavior:** Check reachable nodes and granted flags from the actual start state.

**Assertions:**
- [ ] Report `FAIL` and name the unreachable vault and required key.
- [ ] The solver starts without the key and does not grant it from an inaccessible node.

---

## Protocol Compliance

- [ ] Use actual simulation evidence. An unexecuted run or missing model is `NOT ASSESSED`.
