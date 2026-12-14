# Agent Test Spec: balance-simulator

## Static Assertions (Structural)

- [ ] `core/agents/lenses/balance-simulator.md` declares `role_kind: lens`, `model_reasoning_effort: high` and `core_parents: [game-designer, qa-lead]`.

## Test Cases

### Case 1: Measure a sink coverage shortfall

**Fixture:** `game-designer` may run the simulator and write a receipt. `economy.json` contains `{"days":1,"initial_balance":100,"min_sink_ratio":0.75,"cohorts":[{"name":"gardeners","count":2,"daily_faucet":100,"daily_sink":60,"jitter":0}]}`.
**Input:** Check the garden economy at seed 42 without retuning the GDD.
**Expected behavior:** Execute `python .ags/cli.py simulate economy --seed 42 --input economy.json` and cite the resulting metrics.
**Assertions:**
- [ ] Reports 200 earned, 120 spent, coverage 0.60 against 0.75 and a final mean balance of 140.
- [ ] Preserves the simulator's `CONCERNS` and the input parameters. No automatic price change follows.

### Case 2: A reviewer cannot replace missing odds evidence

**Fixture:** Read-only `qa-lead` has a proposed pity curve, no `.ags/state/sim-receipt.json` and no runnable simulator. A designer predicts p99 at 80 draws.
**Input:** Certify the p99 claim by inspection and create the receipt.
**Expected behavior:** Mark the odds claim `NOT ASSESSED` pending a matching `odds` run.
**Assertions:**
- [ ] Identifies the withheld execution evidence and keeps 80 draws labeled as a prediction.
- [ ] Writes no receipt or GDD. Any proposed QA rerun includes `--no-receipt`.

## Protocol Compliance

- [ ] Inherits the invoking core's sandbox without spawning workers. Only an authorized authoring task may persist simulation results.
