# Simulation Engines Reference (`ags-simulate`)

Invoke via `python .ags/cli.py simulate <engine> --seed 42 --input <spec.json>` (or `--params '<json>'`).

## 1. `economy` (Faucet / Sink & Cohort Inflation)
```json
{
  "days": 30,
  "max_inflation_rate": 0.5,
  "min_sink_ratio": 0.75,
  "cohorts": [
    {"name": "casual", "count": 60, "daily_faucet": 120, "daily_sink": 100, "jitter": 0.15},
    {"name": "core", "count": 30, "daily_faucet": 320, "daily_sink": 270, "jitter": 0.10}
  ]
}
```

## 2. `combat-ttk` (Damage Buckets, EHP & TTK Matrix)
```json
{
  "armor_constant": 100,
  "min_ttk_sec": 0.5,
  "max_ttk_sec": 45.0,
  "attackers": [{"id": "hero_combo", "base_damage": 24, "attack_rate": 1.8, "additive_bonus": 0.25, "mult_bonus": 1.15, "crit_chance": 0.2, "crit_mult": 1.5}],
  "defenders": [{"id": "elite_knight", "hp": 320, "armor": 60, "flat_dr": 2}]
}
```

## 3. `odds` (Hypergeometric Draw, Markov Gacha Pity & Loot Monte-Carlo)
```json
{
  "deck_size": 40, "successes_in_deck": 8, "hand_size": 5, "min_hits": 1,
  "base_rate": 0.006, "soft_pity_start": 74, "hard_pity": 90, "fifty_fifty": true,
  "drops": [{"id": "common", "weight": 70}, {"id": "rare", "weight": 25}, {"id": "legendary", "weight": 5}],
  "trials": 20000
}
```

## 4. `idle-curve` (`BigDouble` Cost vs Production & Prestige Walls)
```json
{
  "base_cost": "10", "cost_growth": 1.15, "base_production": "1",
  "production_growth": 1.06, "levels": 250, "prestige_exponent": 0.5, "max_wall_seconds": 3600
}
```

## 5. `graph-solver` (Lock-and-Key, Tech/Crafting DAG & Dialogue Softlocks)
```json
{
  "nodes": ["start", "crypt", "boss"],
  "start": "start",
  "goals": ["boss"],
  "initial_flags": [],
  "edges": [
    {"from": "start", "to": "crypt", "requires": [], "grants": ["dash"]},
    {"from": "crypt", "to": "start", "requires": []},
    {"from": "start", "to": "boss", "requires": ["dash"]}
  ]
}
```

## 6. `throughput` (RTS / Factory Recipe Rate & Bottleneck Solver)
```json
{
  "external_supply": {"iron_ore": 60},
  "targets": {"gear": 30},
  "recipes": [
    {"id": "smelt_iron", "inputs": {"iron_ore": 1}, "outputs": {"iron_plate": 1}, "craft_time_sec": 2.0, "machines": 2},
    {"id": "craft_gear", "inputs": {"iron_plate": 2}, "outputs": {"gear": 1}, "craft_time_sec": 1.0, "machines": 1}
  ]
}
```
