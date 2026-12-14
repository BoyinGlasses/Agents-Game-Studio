"""Deterministic pure-stdlib simulation lab (`ags simulate`) and BigDouble math."""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import math
import random
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ags.config import find_project_root, load_yaml

SIM_ENGINES: tuple[str, ...] = (
    "economy",
    "combat-ttk",
    "odds",
    "idle-curve",
    "graph-solver",
    "throughput",
)


@dataclass(frozen=True)
class BigDouble:
    """Arbitrary-exponent floating value `mantissa * 10**exp` immune to IEEE-754 OverflowError."""

    mantissa: float
    exp: int

    @staticmethod
    def from_number(val: BigDouble | float | int | str | dict[str, Any]) -> BigDouble:
        if isinstance(val, BigDouble):
            return val.normalize()
        if isinstance(val, dict):
            return BigDouble(float(val.get("mantissa", 0.0)), int(val.get("exp", 0))).normalize()
        if isinstance(val, str):
            s = val.strip().lower()
            if "e" in s:
                m_str, _, e_str = s.partition("e")
                return BigDouble(float(m_str), int(e_str)).normalize()
            return BigDouble.from_float(float(s))
        if isinstance(val, int) and not isinstance(val, bool):
            if val == 0:
                return BigDouble(0.0, 0)
            sign = -1.0 if val < 0 else 1.0
            aval = abs(val)
            exp = int(math.floor(math.log10(aval)))
            if exp <= 300:
                return BigDouble.from_float(float(val))
            top = aval // (10 ** (exp - 15))
            return BigDouble(sign * (float(top) / 1e15), exp).normalize()
        return BigDouble.from_float(float(val))

    @staticmethod
    def from_float(val: float) -> BigDouble:
        if val == 0.0 or math.isnan(val):
            return BigDouble(0.0, 0)
        if math.isinf(val):
            raise ValueError("BigDouble cannot convert float infinity; pass string scientific notation (e.g. '1e500')")
        sign = -1.0 if val < 0 else 1.0
        aval = abs(val)
        exp = int(math.floor(math.log10(aval)))
        mant = sign * (aval / (10.0**exp))
        return BigDouble(mant, exp).normalize()

    def normalize(self) -> BigDouble:
        if self.mantissa == 0.0:
            return BigDouble(0.0, 0)
        sign = -1.0 if self.mantissa < 0 else 1.0
        am = abs(self.mantissa)
        shift = int(math.floor(math.log10(am)))
        norm_m = sign * (am / (10.0**shift))
        if abs(norm_m) >= 10.0 - 1e-12:
            norm_m /= 10.0
            shift += 1
        return BigDouble(round(norm_m, 12), self.exp + shift)

    def mul(self, other: BigDouble) -> BigDouble:
        if self.mantissa == 0.0 or other.mantissa == 0.0:
            return BigDouble(0.0, 0)
        return BigDouble(self.mantissa * other.mantissa, self.exp + other.exp).normalize()

    def div(self, other: BigDouble) -> BigDouble:
        if other.mantissa == 0.0:
            raise ValueError("BigDouble division by zero")
        if self.mantissa == 0.0:
            return BigDouble(0.0, 0)
        return BigDouble(self.mantissa / other.mantissa, self.exp - other.exp).normalize()

    def add(self, other: BigDouble) -> BigDouble:
        if self.mantissa == 0.0:
            return other
        if other.mantissa == 0.0:
            return self
        if self.exp < other.exp:
            return other.add(self)
        diff = self.exp - other.exp
        if diff > 16:
            return self
        return BigDouble(self.mantissa + other.mantissa * (10.0 ** (-diff)), self.exp).normalize()

    def pow_int(self, power: int) -> BigDouble:
        if power < 0:
            return BigDouble(1.0, 0).div(self.pow_int(-power))
        if power == 0:
            return BigDouble(1.0, 0)
        if self.mantissa == 0.0:
            return BigDouble(0.0, 0)
        log10_val = (math.log10(abs(self.mantissa)) + self.exp) * power
        new_exp = int(math.floor(log10_val))
        frac = log10_val - new_exp
        sign = -1.0 if (self.mantissa < 0 and power % 2 == 1) else 1.0
        return BigDouble(sign * (10.0**frac), new_exp).normalize()

    def pow_float(self, power: float) -> BigDouble:
        if self.mantissa <= 0.0:
            return BigDouble(0.0, 0)
        log10_val = (math.log10(self.mantissa) + self.exp) * power
        new_exp = int(math.floor(log10_val))
        frac = log10_val - new_exp
        return BigDouble(10.0**frac, new_exp).normalize()

    def to_float_clamped(self) -> float:
        if self.mantissa == 0.0:
            return 0.0
        if self.exp > 300:
            return math.copysign(float("inf"), self.mantissa)
        if self.exp < -300:
            return 0.0
        return self.mantissa * (10.0**self.exp)

    def format(self, precision: int = 3) -> str:
        if self.mantissa == 0.0:
            return "0"
        if -3 <= self.exp < 6:
            return f"{self.mantissa * (10.0**self.exp):.{precision}f}".rstrip("0").rstrip(".")
        return f"{self.mantissa:.{precision}f}e+{self.exp}" if self.exp >= 0 else f"{self.mantissa:.{precision}f}e{self.exp}"

    def to_dict(self) -> dict[str, int | float | str]:
        return {"mantissa": round(self.mantissa, 8), "exp": self.exp, "formatted": self.format()}


def _ascii_bar(value: float, max_val: float, width: int = 20) -> str:
    if max_val <= 0 or value <= 0:
        return "." * width
    filled = min(width, max(1, int(round((value / max_val) * width))))
    return "#" * filled + "." * (width - filled)


def _gini(values: list[float]) -> float:
    clean = sorted(max(0.0, float(v)) for v in values)
    n = len(clean)
    total = sum(clean)
    if n <= 1 or total <= 0.0:
        return 0.0
    weighted = sum((i + 1) * val for i, val in enumerate(clean))
    return round(max(0.0, min(1.0, (2.0 * weighted) / (n * total) - (n + 1.0) / n)), 4)


def _sim_economy(spec: dict[str, Any], seed: int) -> tuple[dict[str, Any], str, list[str]]:
    rng = random.Random(seed)
    days = max(1, int(spec.get("days", 30)))
    initial_balance = float(spec.get("initial_balance", 100.0))
    max_inflation = float(spec.get("max_inflation_rate", 0.5))
    min_sink_ratio = float(spec.get("min_sink_ratio", 0.70))
    max_gini = float(spec.get("max_gini", 0.65))

    cohorts = spec.get("cohorts") or [
        {"name": "casual", "count": 60, "daily_faucet": 120.0, "daily_sink": 95.0, "jitter": 0.15},
        {"name": "core", "count": 30, "daily_faucet": 300.0, "daily_sink": 250.0, "jitter": 0.12},
        {"name": "hardcore", "count": 10, "daily_faucet": 700.0, "daily_sink": 580.0, "jitter": 0.10},
    ]

    agents: list[dict[str, Any]] = []
    for cohort in cohorts:
        cnt = max(1, int(cohort.get("count", 10)))
        for _ in range(cnt):
            agents.append(
                {
                    "cohort": str(cohort.get("name", "player")),
                    "balance": float(cohort.get("initial_balance", initial_balance)),
                    "faucet": float(cohort.get("daily_faucet", spec.get("daily_faucet", 100.0))),
                    "sink": float(cohort.get("daily_sink", spec.get("daily_sink", 85.0))),
                    "jitter": max(0.0, float(cohort.get("jitter", 0.1))),
                }
            )

    total_faucet = 0.0
    total_sink = 0.0
    daily_means: list[float] = []
    start_mean = sum(a["balance"] for a in agents) / max(1, len(agents))

    for _ in range(days):
        for a in agents:
            j_f = 1.0 + rng.uniform(-a["jitter"], a["jitter"])
            j_s = 1.0 + rng.uniform(-a["jitter"], a["jitter"])
            earned = max(0.0, a["faucet"] * j_f)
            avail = a["balance"] + earned
            spent = min(avail, max(0.0, a["sink"] * j_s))
            a["balance"] = avail - spent
            total_faucet += earned
            total_sink += spent
        daily_means.append(round(sum(a["balance"] for a in agents) / max(1, len(agents)), 2))

    end_balances = [a["balance"] for a in agents]
    end_mean = sum(end_balances) / max(1, len(end_balances))
    inflation_rate = round((end_mean - start_mean) / max(1.0, start_mean), 4)
    sink_ratio = round(total_sink / max(1e-9, total_faucet), 4)
    gini = _gini(end_balances)

    warnings: list[str] = []
    verdict = "PASS"
    if sink_ratio < min_sink_ratio:
        warnings.append(f"sink_coverage_ratio {sink_ratio:.2f} < min_sink_ratio {min_sink_ratio:.2f} (hyperinflation risk)")
        verdict = "CONCERNS"
    if inflation_rate > max_inflation * 2:
        warnings.append(f"inflation_rate {inflation_rate:.2f} exceeds 2x threshold ({max_inflation * 2:.2f})")
        verdict = "FAIL"
    elif inflation_rate > max_inflation and verdict == "PASS":
        warnings.append(f"inflation_rate {inflation_rate:.2f} > max_inflation_rate {max_inflation:.2f}")
        verdict = "CONCERNS"
    if gini > max_gini and verdict == "PASS":
        warnings.append(f"gini_index {gini:.2f} > max_gini {max_gini:.2f} (wealth concentration)")
        verdict = "CONCERNS"

    peak = max(daily_means) if daily_means else 1.0
    stride = max(1, len(daily_means) // 6)
    hist = [
        f"Day {idx + 1:>3}: {_ascii_bar(val, peak)} {val:.1f}"
        for idx, val in enumerate(daily_means)
        if idx % stride == 0 or idx == len(daily_means) - 1
    ]
    metrics = {
        "days": days,
        "agents_count": len(agents),
        "initial_mean_balance": round(start_mean, 2),
        "final_mean_balance": round(end_mean, 2),
        "total_faucet": round(total_faucet, 2),
        "total_sink": round(total_sink, 2),
        "sink_coverage_ratio": sink_ratio,
        "inflation_rate": inflation_rate,
        "gini_index": gini,
        "histogram": hist,
    }
    return metrics, verdict, warnings


def _sim_combat_ttk(spec: dict[str, Any], _seed: int) -> tuple[dict[str, Any], str, list[str]]:
    armor_k = max(1.0, float(spec.get("armor_constant", 100.0)))
    min_ttk = float(spec.get("min_ttk_sec", 0.5))
    max_ttk = float(spec.get("max_ttk_sec", 60.0))

    attackers = spec.get("attackers") or [
        {"id": "warrior_slash", "base_damage": 25.0, "attack_rate": 1.5, "additive_bonus": 0.2, "mult_bonus": 1.1, "crit_chance": 0.15, "crit_mult": 1.5}
    ]
    defenders = spec.get("defenders") or [
        {"id": "grunt", "hp": 150.0, "armor": 25.0, "flat_dr": 0.0}
    ]

    matrix: list[dict[str, Any]] = []
    warnings: list[str] = []
    verdict = "PASS"

    for atk in attackers:
        base = float(atk.get("base_damage", 10.0))
        rate = max(0.01, float(atk.get("attack_rate", 1.0)))
        add_b = 1.0 + float(atk.get("additive_bonus", 0.0))
        mul_b = float(atk.get("mult_bonus", 1.0))
        cc = min(1.0, max(0.0, float(atk.get("crit_chance", 0.0))))
        cm = max(1.0, float(atk.get("crit_mult", 1.5)))
        raw_hit = base * add_b * mul_b * (1.0 + cc * (cm - 1.0))

        for dfn in defenders:
            hp = max(1.0, float(dfn.get("hp", 100.0)))
            armor = float(dfn.get("armor", 0.0))
            flat_dr = float(dfn.get("flat_dr", 0.0))
            mitigation = armor_k / (armor_k + max(0.0, armor)) if armor >= 0 else (2.0 - armor_k / (armor_k - armor))
            mitigated_hit = max(0.0, raw_hit * mitigation - flat_dr)
            ehp = round(hp / max(1e-6, mitigation), 2)
            if mitigated_hit <= 0.0:
                hits = None
                ttk = float("inf")
                dps = 0.0
                verdict = "FAIL"
                warnings.append(f"{atk.get('id')}->{dfn.get('id')}: zero damage after mitigation (infinite TTK)")
            else:
                hits = int(math.ceil(hp / mitigated_hit))
                ttk = round((hits - 1) / rate, 3) if hits > 1 else 0.0
                dps = round(mitigated_hit * rate, 2)
                if ttk < min_ttk and verdict != "FAIL":
                    verdict = "CONCERNS"
                    warnings.append(f"{atk.get('id')}->{dfn.get('id')}: TTK {ttk}s < min_ttk_sec {min_ttk}s (one-shot outlier)")
                elif ttk > max_ttk and verdict != "FAIL":
                    verdict = "CONCERNS"
                    warnings.append(f"{atk.get('id')}->{dfn.get('id')}: TTK {ttk}s > max_ttk_sec {max_ttk}s (sponge outlier)")

            matrix.append(
                {
                    "attacker": str(atk.get("id", "atk")),
                    "defender": str(dfn.get("id", "def")),
                    "mitigated_hit": round(mitigated_hit, 2),
                    "effective_dps": dps,
                    "ehp": ehp,
                    "hits_to_kill": hits,
                    "ttk_seconds": None if math.isinf(ttk) else ttk,
                }
            )

    finite_ttks = [m["ttk_seconds"] for m in matrix if isinstance(m["ttk_seconds"], (int, float))]
    peak_ttk = max(finite_ttks) if finite_ttks else 1.0
    hist = [
        f"{m['attacker']}->{m['defender']}: {_ascii_bar(float(m['ttk_seconds'] or 0.0), peak_ttk)} {m['ttk_seconds']}s ({m['hits_to_kill']} hits)"
        for m in matrix[:10]
    ]
    return {"pair_count": len(matrix), "matrix": matrix, "histogram": hist}, verdict, warnings


def _hypergeom_pmf(N: int, K: int, n: int, k: int) -> float:
    if k < 0 or k > min(n, K) or (n - k) > (N - K) or N <= 0:
        return 0.0
    return (math.comb(K, k) * math.comb(N - K, n - k)) / math.comb(N, n)


def _sim_odds(spec: dict[str, Any], seed: int) -> tuple[dict[str, Any], str, list[str]]:
    rng = random.Random(seed)
    warnings: list[str] = []
    verdict = "PASS"
    metrics: dict[str, Any] = {}

    # 1. Hypergeometric deck draw
    deck_n = int(spec.get("deck_size", 40))
    succ_k = int(spec.get("successes_in_deck", 8))
    hand_n = int(spec.get("hand_size", 5))
    min_hits = int(spec.get("min_hits", 1))
    if 0 < deck_n and 0 <= succ_k <= deck_n and 0 <= hand_n <= deck_n:
        p_at_least = sum(_hypergeom_pmf(deck_n, succ_k, hand_n, k) for k in range(min_hits, min(hand_n, succ_k) + 1))
        metrics["hypergeometric"] = {
            "deck_size": deck_n,
            "successes_in_deck": succ_k,
            "hand_size": hand_n,
            "min_hits": min_hits,
            "prob_at_least_min_hits": round(p_at_least, 6),
        }

    # 2. Markov Gacha Soft-Pity & 50/50
    base_rate = float(spec.get("base_rate", 0.006))
    soft_start = int(spec.get("soft_pity_start", 74))
    hard_pity = max(1, int(spec.get("hard_pity", 90)))
    step_rate = float(spec.get("step_rate", (1.0 - base_rate) / max(1, hard_pity - soft_start + 1)))
    fifty_fifty = bool(spec.get("fifty_fifty", False))

    surv = 1.0
    pmf: list[float] = []
    for pull in range(1, hard_pity + 1):
        if pull >= hard_pity:
            p_hit = 1.0
        elif pull >= soft_start:
            p_hit = min(1.0, base_rate + step_rate * (pull - soft_start + 1))
        else:
            p_hit = min(1.0, max(0.0, base_rate))
        prob = surv * p_hit
        pmf.append(prob)
        surv *= 1.0 - p_hit

    if fifty_fifty:
        # Featured unit requires either winning 50/50 on first 5* or hitting guaranteed second 5*
        feat_pmf = [0.0] * (2 * hard_pity)
        for i, p1 in enumerate(pmf):
            feat_pmf[i] += 0.5 * p1
            for j, p2 in enumerate(pmf):
                feat_pmf[i + j + 1] += 0.5 * p1 * p2
        active_pmf = feat_pmf
    else:
        active_pmf = pmf

    cdf = 0.0
    p50 = p90 = p99 = len(active_pmf)
    got50 = got90 = got99 = False
    exp_pulls = 0.0
    for idx, prob in enumerate(active_pmf, 1):
        cdf += prob
        exp_pulls += idx * prob
        if not got50 and cdf >= 0.50:
            p50, got50 = idx, True
        if not got90 and cdf >= 0.90:
            p90, got90 = idx, True
        if not got99 and cdf >= 0.99:
            p99, got99 = idx, True

    metrics["gacha_markov"] = {
        "base_rate": base_rate,
        "soft_pity_start": soft_start,
        "hard_pity": hard_pity,
        "fifty_fifty": fifty_fifty,
        "expected_pulls": round(exp_pulls, 2),
        "consolidated_rate": round(1.0 / max(1e-9, exp_pulls), 6),
        "p50_pulls": p50,
        "p90_pulls": p90,
        "p99_pulls": p99,
    }

    # 3. Monte-Carlo Loot Drop Table
    drops = spec.get("drops") or [
        {"id": "common", "weight": 70.0},
        {"id": "rare", "weight": 25.0},
        {"id": "legendary", "weight": 5.0},
    ]
    trials = max(100, min(200_000, int(spec.get("trials", 10_000))))
    total_w = sum(max(0.0, float(d.get("weight", 0.0))) for d in drops)
    if total_w <= 0:
        verdict = "FAIL"
        warnings.append("drops table has zero total weight")
    else:
        counts = {str(d.get("id")): 0 for d in drops}
        cum: list[tuple[float, str]] = []
        acc = 0.0
        for d in drops:
            acc += max(0.0, float(d.get("weight", 0.0))) / total_w
            cum.append((acc, str(d.get("id"))))
        for _ in range(trials):
            r = rng.random()
            chosen = cum[-1][1]
            for thresh, did in cum:
                if r <= thresh:
                    chosen = did
                    break
            counts[chosen] += 1
        metrics["loot_monte_carlo"] = {
            "trials": trials,
            "observed_rates": {k: round(v / trials, 4) for k, v in counts.items()},
        }

    metrics["histogram"] = [
        f"Gacha p50={p50} pulls | p90={p90} pulls | p99={p99} pulls | E[N]={exp_pulls:.2f}"
    ]
    return metrics, verdict, warnings


def _sim_idle_curve(spec: dict[str, Any], _seed: int) -> tuple[dict[str, Any], str, list[str]]:
    base_cost = BigDouble.from_number(spec.get("base_cost", 10.0))
    cost_growth = float(spec.get("cost_growth", 1.15))
    base_prod = BigDouble.from_number(spec.get("base_production", 1.0))
    prod_growth = float(spec.get("production_growth", 1.05))
    levels = max(1, min(10_000, int(spec.get("levels", 100))))
    prestige_exp = float(spec.get("prestige_exponent", 0.5))
    max_wall_sec = float(spec.get("max_wall_seconds", 3600.0))

    milestones: list[dict[str, Any]] = []
    warnings: list[str] = []
    verdict = "PASS"
    worst_wall_sec = 0.0
    cumulative_earned = BigDouble(0.0, 0)
    growth_bd = BigDouble.from_float(cost_growth)
    prod_bd = BigDouble.from_float(prod_growth)

    sample_step = max(1, levels // 10)
    for lvl in range(1, levels + 1):
        cost_lvl = base_cost.mul(growth_bd.pow_int(lvl - 1))
        # Total production at level `lvl`: lvl * base_prod * (prod_growth ** ((lvl - 1) // 25))
        milestone_boost = prod_bd.pow_int(max(0, lvl - 1))
        rate_lvl = base_prod.mul(BigDouble.from_float(float(lvl))).mul(milestone_boost)
        wait_bd = cost_lvl.div(rate_lvl)
        wait_sec = wait_bd.to_float_clamped()
        worst_wall_sec = max(worst_wall_sec, wait_sec)
        cumulative_earned = cumulative_earned.add(cost_lvl)

        if lvl == 1 or lvl % sample_step == 0 or lvl == levels:
            prestige_currency = cumulative_earned.pow_float(prestige_exp)
            milestones.append(
                {
                    "level": lvl,
                    "cost": cost_lvl.format(),
                    "production_per_sec": rate_lvl.format(),
                    "step_wait_seconds": wait_bd.format(),
                    "prestige_gain": prestige_currency.format(),
                }
            )

    if math.isinf(worst_wall_sec):
        verdict = "CONCERNS"
        warnings.append("unlock wait time exceeds 10^300 seconds without prestige reset")
    elif worst_wall_sec > max_wall_sec:
        verdict = "CONCERNS"
        warnings.append(f"peak step wait {worst_wall_sec:.1f}s exceeds max_wall_seconds ({max_wall_sec:.1f}s)")

    hist = [f"Lv {m['level']:>4}: cost={m['cost']} | prod={m['production_per_sec']}/s | wait={m['step_wait_seconds']}s" for m in milestones]
    metrics = {
        "levels_simulated": levels,
        "cost_growth": cost_growth,
        "production_growth": prod_growth,
        "peak_step_wait_seconds": "inf" if math.isinf(worst_wall_sec) else round(worst_wall_sec, 3),
        "milestones": milestones,
        "histogram": hist,
    }
    return metrics, verdict, warnings


def _sim_graph_solver(spec: dict[str, Any], _seed: int) -> tuple[dict[str, Any], str, list[str]]:
    state_cap = 100_000
    max_states = spec.get("max_states", state_cap)
    if type(max_states) is not int or not 1 <= max_states <= state_cap:
        raise ValueError(f"max_states must be an integer between 1 and {state_cap}")

    raw_nodes = [str(n) for n in (spec.get("nodes") or [])]
    edges = spec.get("edges") or []
    if not any(k in spec for k in ("nodes", "edges", "start", "goals", "node_grants")):
        raw_nodes = ["start", "hub", "boss"]
        edges = [
            {"from": "start", "to": "hub", "grants": ["key_a"]},
            {"from": "hub", "to": "start"},
            {"from": "hub", "to": "boss", "requires": ["key_a"]},
        ]
    start = str(spec.get("start") or (raw_nodes[0] if raw_nodes else "start"))
    goals = [str(g) for g in (spec.get("goals") or [raw_nodes[-1] if raw_nodes else "boss"])]
    init_flags = frozenset(str(f) for f in (spec.get("initial_flags") or []))

    all_nodes: set[str] = set(raw_nodes) | {start} | set(goals)
    node_grants: dict[str, set[str]] = {}
    if isinstance(spec.get("node_grants"), dict):
        for node, grants in spec["node_grants"].items():
            node_grants[str(node)] = {str(x) for x in (grants or [])}

    adj: dict[str, list[tuple[int, str, set[str], set[str]]]] = {}
    for index, e in enumerate(edges):
        u = str(e.get("from", ""))
        v = str(e.get("to", ""))
        if not u or not v:
            continue
        all_nodes.update((u, v))
        requires = {str(r) for r in (e.get("requires") or [])}
        grants = {str(g) for g in (e.get("grants") or [])} | node_grants.get(v, set())
        adj.setdefault(u, []).append((index, v, requires, grants))

    # First arrivals give shortest witnesses. Keep every incoming transition for the reverse search.
    State = tuple[str, frozenset[str]]
    initial = (start, init_flags | node_grants.get(start, set()))
    parents: dict[State, tuple[State, int] | None] = {initial: None}
    incoming: dict[State, list[State]] = {initial: []}
    queue = deque([initial])
    limited = False
    while queue and not limited:
        state = queue.popleft()
        node, flags = state
        for index, target, requires, grants in adj.get(node, []):
            if not requires.issubset(flags):
                continue
            nxt = (target, flags | grants)
            if nxt not in parents:
                if len(parents) == max_states:
                    limited = True
                    break
                parents[nxt] = (state, index)
                incoming[nxt] = []
                queue.append(nxt)
            incoming[nxt].append(state)

    def path_to(state: State) -> tuple[list[str], list[int]]:
        nodes = [state[0]]
        indices = []
        while (parent := parents[state]) is not None:
            state, index = parent
            nodes.append(state[0])
            indices.append(index)
        return nodes[::-1], indices[::-1]

    visited_nodes = {node for node, _ in parents}
    goal_set = set(goals)
    goal_states = [state for state in parents if state[0] in goal_set]
    goal_paths: dict[str, list[str]] = {}
    goal_edge_paths: dict[str, list[int]] = {}
    for state in goal_states:
        goal = state[0]
        if goal not in goal_paths:
            goal_paths[goal], goal_edge_paths[goal] = path_to(state)

    unreached_goals = [g for g in goals if g not in goal_paths]
    unreachable = None
    softlocks = None
    softlock_witness = None
    if not limited:
        # A reachable state is safe if any continuation, including future grants, reaches a goal.
        safe = set(goal_states)
        queue = deque(goal_states)
        while queue:
            for prev in incoming[queue.popleft()]:
                if prev not in safe:
                    safe.add(prev)
                    queue.append(prev)
        unreachable = sorted(all_nodes - visited_nodes)
        trapped = [state for state in parents if state not in safe]
        softlocks = sorted({node for node, _ in trapped})
        if trapped:
            node, flags = trapped[0]
            path, indices = path_to(trapped[0])
            softlock_witness = {"node": node, "flags": sorted(flags), "path": path, "edge_indices": indices}

    warnings: list[str] = []
    verdict = "PASS"
    if limited:
        verdict = "FAIL"
        warnings.append(f"graph search inconclusive (LIMIT_REACHED) after {max_states} states")
    elif unreached_goals or softlocks:
        verdict = "FAIL"
        if unreached_goals:
            warnings.append(f"unreachable goals: {', '.join(unreached_goals)}")
        if softlocks:
            warnings.append(f"softlock / dead-end states detected: {', '.join(softlocks)}")
    elif unreachable:
        verdict = "CONCERNS"
        warnings.append(f"unreachable optional nodes: {', '.join(unreachable)}")

    metrics = {
        "search_status": "LIMIT_REACHED" if limited else "COMPLETE",
        "states_visited": len(parents),
        "max_states": max_states,
        "total_nodes": len(all_nodes),
        "reachable_nodes": sorted(visited_nodes),
        "unreachable_nodes": unreachable,
        "goals": goals,
        "goal_paths": goal_paths,
        "goal_edge_paths": goal_edge_paths,
        "unreached_goals": unreached_goals,
        "softlock_nodes": softlocks,
        "softlock_witness": softlock_witness,
        "acquired_flags": sorted(max(parents, key=lambda state: len(state[1]))[1]),
        "histogram": [
            f"Reachable: {len(visited_nodes)}/{len(all_nodes)} nodes | States: {len(parents)}/{max_states}"
            f" | Softlocks: {len(softlocks) if softlocks is not None else 'unknown'} | Unreached goals: {len(unreached_goals)}"
        ],
    }
    return metrics, verdict, warnings


def _sim_throughput(spec: dict[str, Any], _seed: int) -> tuple[dict[str, Any], str, list[str]]:
    recipes = spec.get("recipes") or [
        {"id": "smelt_iron", "inputs": {"iron_ore": 1}, "outputs": {"iron_plate": 1}, "craft_time_sec": 2.0, "machines": 2},
        {"id": "craft_gear", "inputs": {"iron_plate": 2}, "outputs": {"gear": 1}, "craft_time_sec": 1.0, "machines": 1},
    ]
    supply = {str(k): float(v) for k, v in (spec.get("external_supply") or {"iron_ore": 60.0}).items()}
    targets = {str(k): float(v) for k, v in (spec.get("targets") or {"gear": 30.0}).items()}

    prod_cap: dict[str, float] = dict(supply)
    cons_cap: dict[str, float] = {}
    recipe_stats: list[dict[str, Any]] = []

    # Iterative mass-conserving flow solver across multi-pass DAG steps and shared inputs
    produced: dict[str, float] = {}
    pool: dict[str, float] = dict(supply)
    for _ in range(max(2, len(recipes) + 2)):
        pool = dict(supply)
        for item, qty in produced.items():
            pool[item] = pool.get(item, 0.0) + qty

        parsed_recipes: list[tuple[str, float, dict[str, float], dict[str, float], float, str | None]] = []
        eff_demand: dict[str, float] = {}
        for rec in recipes:
            rid = str(rec.get("id", "recipe"))
            ctime = max(0.001, float(rec.get("craft_time_sec", 1.0)))
            machines = max(0.0, float(rec.get("machines", 1.0)))
            max_crafts = (60.0 / ctime) * machines
            inputs = {str(k): float(v) for k, v in (rec.get("inputs") or {}).items()}
            outputs = {str(k): float(v) for k, v in (rec.get("outputs") or {}).items()}

            solo_throttle = 1.0
            solo_starved: str | None = None
            for item, qty in inputs.items():
                req = qty * max_crafts
                if req > 0:
                    ratio = min(1.0, pool.get(item, 0.0) / req)
                    if ratio < solo_throttle:
                        solo_throttle = ratio
                        solo_starved = item
            capped_crafts = max_crafts * solo_throttle
            for item, qty in inputs.items():
                if qty > 0 and capped_crafts > 0:
                    eff_demand[item] = eff_demand.get(item, 0.0) + qty * capped_crafts
            parsed_recipes.append((rid, max_crafts, inputs, outputs, solo_throttle, solo_starved))

        item_share = {
            item: min(1.0, pool.get(item, 0.0) / req_total)
            for item, req_total in eff_demand.items()
            if req_total > 0
        }

        next_produced: dict[str, float] = {}
        recipe_stats = []
        cons_cap = {}
        for rid, max_crafts, inputs, outputs, solo_throttle, solo_starved in parsed_recipes:
            throttle = solo_throttle
            starved_by = solo_starved
            for item, qty in inputs.items():
                if qty * max_crafts > 0:
                    contended_ratio = solo_throttle * item_share.get(item, 1.0)
                    if contended_ratio + 1e-9 < throttle:
                        throttle = contended_ratio
                        starved_by = item
                    elif item_share.get(item, 1.0) < 1.0 - 1e-9 and starved_by is None:
                        throttle = contended_ratio
                        starved_by = item

            actual_crafts = max_crafts * throttle
            for item, qty in inputs.items():
                used = qty * actual_crafts
                cons_cap[item] = cons_cap.get(item, 0.0) + used
            for item, qty in outputs.items():
                made = qty * actual_crafts
                next_produced[item] = next_produced.get(item, 0.0) + made

            recipe_stats.append(
                {
                    "id": rid,
                    "utilization": round(throttle, 4),
                    "crafts_per_min": round(actual_crafts, 2),
                    "starved_by": starved_by,
                }
            )
        produced = next_produced

    final_pool = dict(supply)
    for item, qty in produced.items():
        final_pool[item] = final_pool.get(item, 0.0) + qty
    prod_cap = {
        k: round(max(0.0, final_pool.get(k, 0.0) - cons_cap.get(k, 0.0)), 3)
        for k in sorted(set(final_pool) | set(cons_cap))
    }

    deficits: dict[str, float] = {}
    for item, goal_rate in targets.items():
        net = prod_cap.get(item, 0.0)
        if net + 1e-6 < goal_rate:
            deficits[item] = round(goal_rate - net, 3)

    bottlenecks = [r["id"] for r in recipe_stats if r["starved_by"] is not None]
    warnings: list[str] = []
    verdict = "PASS"
    if deficits:
        verdict = "CONCERNS"
        for item, short in deficits.items():
            warnings.append(f"target '{item}' short by {short}/min (net={prod_cap.get(item, 0.0)}/min, target={targets[item]}/min)")

    hist = [
        f"{r['id']}: {_ascii_bar(r['utilization'], 1.0)} util={r['utilization']*100:.0f}%"
        + (f" (starved by {r['starved_by']})" if r["starved_by"] else "")
        for r in recipe_stats
    ]
    metrics = {
        "net_items_per_min": prod_cap,
        "consumed_per_min": {k: round(v, 3) for k, v in cons_cap.items()},
        "recipes": recipe_stats,
        "bottlenecks": bottlenecks,
        "target_deficits": deficits,
        "histogram": hist,
    }
    return metrics, verdict, warnings


def load_sim_spec(input_path: Path | str | None = None, inline_params: str | None = None) -> dict[str, Any]:
    """Load simulation input dictionary from JSON/YAML file and/or inline JSON string."""
    spec: dict[str, Any] = {}
    if input_path:
        p = Path(input_path)
        if not p.is_file():
            raise FileNotFoundError(f"Simulation input file not found: {p}")
        raw = p.read_text(encoding="utf-8-sig")
        if p.suffix.lower() == ".json":
            loaded = json.loads(raw)
            if isinstance(loaded, dict):
                spec.update(loaded)
        else:
            spec.update(load_yaml(p).data)
    if inline_params:
        loaded_inline = json.loads(inline_params)
        if isinstance(loaded_inline, dict):
            spec.update(loaded_inline)
    return spec


def run_simulation(
    engine: str,
    spec: dict[str, Any] | None = None,
    seed: int = 42,
    root: Path | None = None,
    write_receipt: bool = True,
) -> dict[str, Any]:
    """Execute one deterministic simulation engine and optionally write `.ags/state/sim-receipt.json`."""
    eng = engine.strip().lower()
    if eng not in SIM_ENGINES:
        raise ValueError(f"Unknown simulation engine '{engine}'. Expected one of: {', '.join(SIM_ENGINES)}")

    clean_spec = dict(spec or {})
    canonical_input = json.dumps({"engine": eng, "seed": seed, "spec": clean_spec}, sort_keys=True)
    input_hash = hashlib.sha256(canonical_input.encode("utf-8")).hexdigest()

    runners = {
        "economy": _sim_economy,
        "combat-ttk": _sim_combat_ttk,
        "odds": _sim_odds,
        "idle-curve": _sim_idle_curve,
        "graph-solver": _sim_graph_solver,
        "throughput": _sim_throughput,
    }
    metrics, verdict, warnings = runners[eng](clean_spec, seed)

    receipt: dict[str, Any] = {
        "engine": eng,
        "seed": seed,
        "input_hash": input_hash,
        "verdict": verdict,
        "warnings": warnings,
        "metrics": metrics,
        "timestamp": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }

    if write_receipt:
        proj_root = find_project_root(root)
        if (proj_root / "project.yaml").is_file() or (proj_root / ".ags").is_dir() or root is not None:
            out_path = proj_root / ".ags" / "state" / "sim-receipt.json"
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")

    return receipt


def format_sim_markdown(receipt: dict[str, Any]) -> str:
    """Format simulation receipt as concise Markdown summary + ASCII histogram."""
    lines = [
        f"## AGS Simulation — `{receipt['engine']}` (seed={receipt['seed']})",
        f"- **Verdict**: `{receipt['verdict']}` | **Input Hash**: `{receipt['input_hash'][:12]}`",
    ]
    for w in receipt.get("warnings") or []:
        lines.append(f"- **Warning**: {w}")
    hist = (receipt.get("metrics") or {}).get("histogram") or []
    if hist:
        lines.append("\n```text")
        lines.extend(str(h) for h in hist)
        lines.append("```")
    return "\n".join(lines) + "\n"
