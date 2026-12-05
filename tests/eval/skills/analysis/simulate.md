# Skill Test Spec: ags-simulate

## Skill Summary

`ags-simulate` executes deterministic quantitative simulations via `python .ags/cli.py simulate` across 6 modes (`economy`, `combat-ttk`, `odds`, `idle-curve`, `graph-solver`, `throughput`), writes `.ags/state/sim-receipt.json`, and synthesizes mathematical balance findings before GDD tuning values lock.

## Static Assertions (Structural)

- [ ] Valid frontmatter (`name: ags-simulate`, `description` with `Use when` and `Do NOT use`)
- [ ] `<= 220` lines in `SKILL.md` and `<= 80` lines in `CONTRACT.md`
- [ ] Contains `## Contract`, `## Preflight`, `## Phases`, `## Gate & Verdict`
- [ ] Invokes `.ags/gates/ec-economy.md` on economy/monetization/idle runs

## Director Gate Checks

| Gate ID | Trigger condition | Mode guard |
|---|---|---|
| EC-ECONOMY | Economy, gacha odds, or idle curve simulation review | full and standard |

## Test Cases

### Case 1: Deterministic Monte Carlo economy & gacha pity audit
- **Fixture**: JSON model with faucets, sinks, and soft/hard pity table; `--seed 42`
- **Input**: `ags-simulate economy` / `ags-simulate odds`
- **Assertions**:
  - [ ] Runs `python .ags/cli.py simulate` with explicit `--seed` and writes `.ags/state/sim-receipt.json`
  - [ ] Reports p10/p50/p90/p99 percentiles, pinch/runaway alerts, and effective consolidated drop rate

### Case 2: Idle prestige curve above 10^308 without IEEE-754 overflow
- **Fixture**: Exponential generator cost growth `1.15^n` across 5,000 levels (`BigDouble`)
- **Input**: `ags-simulate idle-curve`
- **Assertions**:
  - [ ] Evaluates `BigDouble(mantissa, exp)` cleanly past `1e308` with zero `OverflowError`/`inf` and flags dead-wall intervals

### Case 3: Progression/quest DAG softlock detection
- **Fixture**: Directed progression graph with unreachable key behind locked gate
- **Input**: `ags-simulate graph-solver`
- **Assertions**:
  - [ ] Flags `FAIL` with exact unreachable/deadlock nodes instead of approving broken progression
