> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# EC-ECONOMY — Faucet/Sink Stability, Odds & Ethical Monetization Gate

Core role: `game-designer` | Lens role: `economy-designer` | Model effort: `high` | Domain: Resource economy, inflation/Gini bounds, loot/gacha odds, sim-receipt verification

**Trigger**: After economy/progression GDDs or simulation runs (`ags-simulate` / `ags-design-review` balance mode / `ags-team` live-ops)

**Context to pass**:
- Economy/progression GDD path(s) and `design/registry/entities.yaml` (if present)
- `.ags/state/sim-receipt.json` from `python .ags/cli.py simulate economy|odds|idle-curve`
- `design/live-ops/ethics-policy.md` (if live-ops/IAP/gacha is present)

**Prompt**:
> "Evaluate the economic model, progression curves, and `.ags/state/sim-receipt.json` metrics. Are faucets and sinks balanced across casual/core/hardcore cohorts (`sink_coverage_ratio`, `inflation_rate`, `gini_index`)? Do cross-system item prices match `design/registry/entities.yaml`? If probabilistic drops or gacha exist, are `p50/p90/p99` pity bounds simulated, disclosed (`ags check compliance`), and free of pay-to-win or coercive dark patterns? Return `APPROVE`, `CONCERNS [tuning risks]`, `REJECT [runaway inflation / predatory / unsimulated math]`, or `NOT ASSESSED [missing GDD or sim-receipt]`."

**Verdicts**: APPROVE / CONCERNS / REJECT / NOT ASSESSED *(precedence: `REJECT > CONCERNS > NOT ASSESSED > APPROVE`)*

**Special Handling**:
- Strictly read-only: start line 1 with `EC-ECONOMY: <VERDICT>`.
- When `modes.rigor` is `standard` or `full` and `.ags/state/sim-receipt.json` is absent for a numeric economy, return `NOT ASSESSED` rather than `APPROVE`.
