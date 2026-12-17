---
name: ags-simulate
description: "Use when running deterministic quantitative game simulations for economy inflation/sinks, combat TTK/EHP matrices, deck/gacha Markov odds, BigDouble idle curves, lock-and-key/dialogue graph reachability, or factory recipe throughput. Do NOT use when running engine unit/smoke test suites -> ags-qa or qualitative GDD prose review -> ags-design-review."
---

# Deterministic Quantitative Simulation Lab

Executes pure-stdlib, seed-reproducible mathematical simulations (`python .ags/cli.py simulate`) across 6 studio engines and writes `.ags/state/sim-receipt.json` so balance, progression, and topology claims are proven before coding.

## Contract
- **Inputs**: `project.yaml` (`genres`, `modes.rigor`, `modes.automation`), `design/gdd/*.md` (`## Formulas`, `## Tuning Knobs`), `design/registry/entities.yaml`, simulation spec JSON/YAML under `design/balance/` or inline CLI params
- **Roles**: `game-designer` (with `balance-simulator`, `economy-designer`, `systems-designer`, `pcg-world-specialist` lenses), `qa-lead` (review)
- **Outputs**: `.ags/state/sim-receipt.json`, optional `design/balance/sim-[engine]-[slug].json` spec and `design/balance/sim-report-[slug].md`
- **Verification**: `python .ags/cli.py simulate <engine> --seed <int>`, `.ags/gates/ec-economy.md` (`EC-ECONOMY`)
- **Next Skill**: `ags-gdd` (update Tuning Knobs), `ags-design-review` (`balance`), `ags-gate`, `ags-plan`

## Preflight

Run once at startup and hold resolved settings:

```bash
python .ags/cli.py preflight ags-simulate [engine] --brief
```

- **Simulation Engines (`6`)**:
  - `economy` — multi-day player cohort faucet/sink simulation (`inflation_rate`, `sink_coverage_ratio`, `gini_index`).
  - `combat-ttk` — apply armor, flat reduction and a zero floor separately to normal and critical hits. Weight `mitigated_normal_hit` and `mitigated_crit_hit` by their probabilities to get `mitigated_hit`. Multiply by attacks per second for `effective_dps`.
  - `odds` — hypergeometric deck-draw + exact Markov gacha soft-pity (`p50/p90/p99`) + Monte-Carlo loot table verifier.
  - `idle-curve` — `BigDouble(mantissa, exp)` exponential cost vs production & prestige wall detector (zero float overflow).
  - `graph-solver` — Metroidvania lock-and-key, crafting/tech DAG, and Ink/Yarn dialogue softlock/dead-end detector.
  - `throughput` — share limited inputs proportionally across recipes and check each item's per-minute balance against external supply plus current production. Targets measure the surplus after all recipe inputs have been consumed.
- **Persona Load**: Read the active `preflight.roles` persona brief (`.ags/roles/<role>.md` plus relevant `lenses`/`engine` roles) before Phase 1, emit `Active Persona(s): ...`, and pass `python .ags/cli.py brief ags-simulate --role <role>` when delegating read-only review roles via native harness subagents.

## Phases

### Phase 1: Extract Formulas & Build Deterministic Spec
1. Read target GDD `## Formulas` / `## Tuning Knobs` (and `design/registry/entities.yaml` if present). If required numeric inputs are missing or `[To be designed]`, stop and report `NOT ASSESSED — missing formula parameters` rather than inventing numbers silently.
2. Map GDD parameters to the matching engine schema in [references/sim-engines-guide.md](references/sim-engines-guide.md). Save reusable specs to `design/balance/sim-[engine]-[slug].json` (confirming per `modes.automation`).
3. Supply the actual model. For `economy`, provide cohorts with faucet and sink rates. For `combat-ttk`, provide attacker damage and defender HP. For `odds`, specify deck counts, a gacha base rate or weighted drops. For `idle-curve`, give a base cost or production value and its growth rate. For `graph-solver`, provide the graph. For `throughput`, supply recipes, `external_supply` (`{}` means zero) and `targets`.

### Phase 2: Execute `ags simulate` & Diagnose Outliers
1. Run the deterministic CLI runner with an explicit `--seed` (default `42`):
   ```bash
   python .ags/cli.py simulate <engine> --seed 42 --input design/balance/sim-<engine>-<slug>.json
   ```
2. Inspect `.ags/state/sim-receipt.json` (`input_hash`, `sample_input`, `metrics`, `warnings`, `verdict`) and the ASCII histogram.
   - All six engines mark missing or demo-only models with `sample_input: true` and `verdict: NOT_ASSESSED`. Never count sample results as production evidence. For multi-model `odds` runs, use only the models specified in the GDD.
   - `combat-ttk` uses `ttk_model: mean_damage_per_hit`. Estimate `hits_to_kill` as `ceil(hp / mitigated_hit)` and `ttk_seconds` as `(hits_to_kill - 1) / attack_rate`. The first hit lands at time zero. Random critical hits can make the expected time differ from this estimate. Zero mean damage yields `null` time and `FAIL`.
   - `throughput` reports `produced_per_min`, `consumed_per_min` and `net_items_per_min`. A converged run with `target_deficits` yields `CONCERNS`. If the solver cannot balance and converge within `len(recipes) + 256` iterations, it returns `FAIL` and `converged: false`. Rates and target shortfalls describe the last feasible plan. `resource_deficits` and `max_change_per_min` describe the final attempted iteration.
   - Flag one-shot/sponge TTK outliers, hyperinflation (`sink_coverage_ratio < 0.70`), idle progression walls, unreachable goals/softlocks (`graph-solver`), or starved factory recipes (`throughput`).
3. Propose concrete knob adjustments backed by a second comparative `simulate` run showing before/after metrics.

### Phase 3: Economy Gate & Handoff
1. For economy/monetization/odds runs under `review_mode: full`, dispatch `game-designer` with `.ags/roles/economy-designer.md` in read-only mode against `.ags/gates/ec-economy.md` (`EC-ECONOMY`).
2. Route updated tuning knobs back to `ags-gdd` or advance to `ags-gate` ([CONTRACT.md](CONTRACT.md)).

## Gate & Verdict

- **Verdict Precedence**: `FAIL` > `CONCERNS` > `NOT ASSESSED` > `PASS`.
- **`NOT ASSESSED`**: Emitted when GDD formulas/graphs are unauthored, placeholder-only, or `ags simulate` was not executed — never claim quantitative balance passed by prose inspection alone.
