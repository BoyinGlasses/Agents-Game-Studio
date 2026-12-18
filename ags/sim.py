"""Deterministic pure-stdlib simulation lab (`ags simulate`) and BigDouble math."""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import math
import random
import re
import sys
import uuid
from collections import deque
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any, BinaryIO

from ags.config import (
    _parse_block,
    _preprocess_lines,
    _strip_inline_comment,
    find_project_root,
    parse_frontmatter,
    parse_yaml_with_diagnostics,
)

_GDD_PLACEHOLDER_RE = re.compile(r"\[To be designed\]|\bTODO\b|\bTBD\b", re.I)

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
        if isinstance(val, (bool, list, tuple, set)) or val is None:
            raise ValueError(f"BigDouble expects a numeric value, got {type(val).__name__}")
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


def _require_dict_list(value: Any, field: str) -> list[dict[str, Any]]:
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise ValueError(f"Simulation '{field}' must be a list of objects")
    return value


def _require_dict(value: Any, field: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"Simulation '{field}' must be an object")
    return value


def _require_list(value: Any, field: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(f"Simulation '{field}' must be a list")
    return value


def _sim_economy(spec: dict[str, Any], seed: int) -> tuple[dict[str, Any], str, list[str]]:
    rng = random.Random(seed)
    days = max(1, int(spec.get("days", 30)))
    initial_balance = float(spec.get("initial_balance", 100.0))
    max_inflation = float(spec.get("max_inflation_rate", 0.5))
    min_sink_ratio = float(spec.get("min_sink_ratio", 0.70))
    max_gini = float(spec.get("max_gini", 0.65))

    raw_cohorts = spec.get("cohorts")
    cohorts = (
        _require_dict_list(raw_cohorts, "cohorts")
        if raw_cohorts is not None and raw_cohorts != []
        else [
            {"name": "casual", "count": 60, "daily_faucet": 120.0, "daily_sink": 95.0, "jitter": 0.15},
            {"name": "core", "count": 30, "daily_faucet": 300.0, "daily_sink": 250.0, "jitter": 0.12},
            {"name": "hardcore", "count": 10, "daily_faucet": 700.0, "daily_sink": 580.0, "jitter": 0.10},
        ]
    )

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
    elif inflation_rate > max_inflation:
        warnings.append(f"inflation_rate {inflation_rate:.2f} > max_inflation_rate {max_inflation:.2f}")
        if verdict == "PASS":
            verdict = "CONCERNS"
    if gini > max_gini:
        warnings.append(f"gini_index {gini:.2f} > max_gini {max_gini:.2f} (wealth concentration)")
        if verdict == "PASS":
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


def _fraction(value: int | float | str) -> Fraction:
    """Preserve decimal input at zero, cancellation and whole-hit boundaries."""
    return Fraction(str(value))


def _sim_combat_ttk(spec: dict[str, Any], _seed: int) -> tuple[dict[str, Any], str, list[str]]:
    armor_k = max(1, _fraction(spec.get("armor_constant", 100)))
    min_ttk = float(spec.get("min_ttk_sec", 0.5))
    max_ttk = float(spec.get("max_ttk_sec", 60.0))

    raw_attackers = spec.get("attackers")
    attackers = (
        _require_dict_list(raw_attackers, "attackers")
        if raw_attackers is not None and raw_attackers != []
        else [{"id": "warrior_slash", "base_damage": 25.0, "attack_rate": 1.5, "additive_bonus": 0.2, "mult_bonus": 1.1, "crit_chance": 0.15, "crit_mult": 1.5}]
    )
    raw_defenders = spec.get("defenders")
    defenders = (
        _require_dict_list(raw_defenders, "defenders")
        if raw_defenders is not None and raw_defenders != []
        else [{"id": "grunt", "hp": 150.0, "armor": 25.0, "flat_dr": 0.0}]
    )

    matrix: list[dict[str, Any]] = []
    warnings: list[str] = []
    verdict = "PASS"

    for atk in attackers:
        base = _fraction(atk.get("base_damage", 10))
        rate = max(0.01, float(atk.get("attack_rate", 1.0)))
        add_b = 1 + _fraction(atk.get("additive_bonus", 0))
        mul_b = _fraction(atk.get("mult_bonus", 1))
        cc = min(1, max(0, _fraction(atk.get("crit_chance", 0))))
        cm = max(1, _fraction(atk.get("crit_mult", 1.5)))
        raw_hit = base * add_b * mul_b

        for dfn in defenders:
            hp = max(1, _fraction(dfn.get("hp", 100)))
            armor = _fraction(dfn.get("armor", 0))
            flat_dr = _fraction(dfn.get("flat_dr", 0))
            mitigation = armor_k / (armor_k + armor) if armor >= 0 else 2 - armor_k / (armor_k - armor)
            normal_hit = max(0, raw_hit * mitigation - flat_dr)
            crit_hit = max(0, raw_hit * cm * mitigation - flat_dr)
            mitigated_hit = normal_hit + cc * (crit_hit - normal_hit)
            ehp = round(float(hp / max(1e-6, mitigation)), 2)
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
                if ttk < min_ttk:
                    if verdict != "FAIL":
                        verdict = "CONCERNS"
                    warnings.append(f"{atk.get('id')}->{dfn.get('id')}: TTK {ttk}s < min_ttk_sec {min_ttk}s (one-shot outlier)")
                elif ttk > max_ttk:
                    if verdict != "FAIL":
                        verdict = "CONCERNS"
                    warnings.append(f"{atk.get('id')}->{dfn.get('id')}: TTK {ttk}s > max_ttk_sec {max_ttk}s (sponge outlier)")

            matrix.append(
                {
                    "attacker": str(atk.get("id", "atk")),
                    "defender": str(dfn.get("id", "def")),
                    "mitigated_normal_hit": round(float(normal_hit), 2),
                    "mitigated_crit_hit": round(float(crit_hit), 2),
                    "mitigated_hit": round(float(mitigated_hit), 2),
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
    return {"pair_count": len(matrix), "matrix": matrix, "ttk_model": "mean_damage_per_hit", "histogram": hist}, verdict, warnings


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
    hard_pity = max(1, int(spec.get("hard_pity", 90)))
    raw_soft = spec.get("soft_pity_start")
    if raw_soft is None:
        raw_soft = spec.get("soft_pity")
    if raw_soft is not None:
        if isinstance(raw_soft, bool):
            raise ValueError("Simulation 'soft_pity_start' must be an integer")
        soft_start = int(raw_soft)
        if not (1 <= soft_start <= hard_pity):
            raise ValueError(
                f"Simulation 'soft_pity_start' ({soft_start}) must satisfy 1 <= soft_pity_start <= hard_pity ({hard_pity})"
            )
    else:
        soft_start = min(74, hard_pity)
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
    raw_drops = spec.get("drops")
    drops = (
        _require_dict_list(raw_drops, "drops")
        if raw_drops is not None and raw_drops != []
        else [
            {"id": "common", "weight": 70.0},
            {"id": "rare", "weight": 25.0},
            {"id": "legendary", "weight": 5.0},
        ]
    )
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
        # Total production at level `lvl`: lvl * base_prod * (prod_growth ** (lvl - 1))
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

    raw_nodes_in = spec.get("nodes")
    raw_nodes = [str(n) for n in _require_list(raw_nodes_in, "nodes")] if raw_nodes_in is not None else []
    raw_edges_in = spec.get("edges")
    edges = _require_dict_list(raw_edges_in, "edges") if raw_edges_in is not None else []
    if not any(k in spec for k in ("nodes", "edges", "start", "goals", "node_grants")):
        raw_nodes = ["start", "hub", "boss"]
        edges = [
            {"from": "start", "to": "hub", "grants": ["key_a"]},
            {"from": "hub", "to": "start"},
            {"from": "hub", "to": "boss", "requires": ["key_a"]},
        ]
    start = str(spec.get("start") or (raw_nodes[0] if raw_nodes else "start"))
    raw_goals_in = spec.get("goals")
    goals = [str(g) for g in (_require_list(raw_goals_in, "goals") if raw_goals_in is not None and raw_goals_in != [] else [raw_nodes[-1] if raw_nodes else "boss"])]
    raw_flags_in = spec.get("initial_flags")
    init_flags = frozenset(str(f) for f in (_require_list(raw_flags_in, "initial_flags") if raw_flags_in is not None else []))

    all_nodes: set[str] = set(raw_nodes) | {start} | set(goals)
    node_grants: dict[str, set[str]] = {}
    if spec.get("node_grants") is not None:
        for node, grants in _require_dict(spec["node_grants"], "node_grants").items():
            node_grants[str(node)] = {str(x) for x in (_require_list(grants, f"node_grants.{node}") if grants is not None else [])}

    adj: dict[str, list[tuple[int, str, set[str], set[str]]]] = {}
    for index, e in enumerate(edges):
        u = str(e.get("from", ""))
        v = str(e.get("to", ""))
        if not u or not v:
            continue
        all_nodes.update((u, v))
        req_in = e.get("requires")
        grt_in = e.get("grants")
        requires = {str(r) for r in (_require_list(req_in, "edges[].requires") if req_in is not None else [])}
        grants = {str(g) for g in (_require_list(grt_in, "edges[].grants") if grt_in is not None else [])} | node_grants.get(v, set())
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
    raw_recipes = spec.get("recipes")
    recipes = (
        _require_dict_list(raw_recipes, "recipes")
        if raw_recipes is not None and raw_recipes != []
        else [
            {"id": "smelt_iron", "inputs": {"iron_ore": 1}, "outputs": {"iron_plate": 1}, "craft_time_sec": 2.0, "machines": 2},
            {"id": "craft_gear", "inputs": {"iron_plate": 2}, "outputs": {"gear": 1}, "craft_time_sec": 1.0, "machines": 1},
        ]
    )

    def quantity(value: int | float | str) -> Fraction:
        number = float(value)
        if not math.isfinite(number) or number < 0:
            raise ValueError("Throughput quantities must be finite and non-negative")
        return _fraction(value) if number else Fraction(0)

    def quantities(values: Any, field: str) -> dict[str, Fraction]:
        return {str(k): quantity(v) for k, v in _require_dict(values, field).items()}

    raw_supply = spec.get("external_supply", {"iron_ore": 60.0})
    raw_targets = spec.get("targets", {"gear": 30.0})
    supply = quantities({} if raw_supply is None else raw_supply, "external_supply")
    targets = quantities({} if raw_targets is None else raw_targets, "targets")
    parsed_recipes = []
    for rec in recipes:
        rid = str(rec.get("id", "recipe"))
        try:
            ctime = quantity(rec.get("craft_time_sec", 1))
            machines = quantity(rec.get("machines", 1))
            capacity = 60 * machines / ctime
        except (ValueError, ZeroDivisionError) as exc:
            raise ValueError(f"Invalid craft time or machine count for recipe '{rid}'") from exc
        inputs = quantities({} if rec.get("inputs") is None else rec.get("inputs"), f"recipes[{rid}].inputs")
        outputs = quantities({} if rec.get("outputs") is None else rec.get("outputs"), f"recipes[{rid}].outputs")
        if capacity > sys.float_info.max:
            raise ValueError(f"Non-finite capacity for recipe '{rid}'")
        parsed_recipes.append((rid, capacity, inputs, outputs))

    # Use a stable summation order, including when recipe IDs are omitted or repeated.
    order = sorted(range(len(recipes)), key=lambda i: json.dumps(recipes[i], sort_keys=True))

    # Iterative mass-conserving flow solver across multi-pass DAG steps and shared inputs
    produced: dict[str, Fraction] = {}
    first_output: dict[str, Fraction] = {}
    candidate: dict[str, Fraction] | None = None
    tried_candidate = False
    last_net: dict[str, Fraction] = {}
    converged = False
    iteration_limit = len(recipes) + 256
    # Bound denominator growth in feedback loops while retaining even subnormal decimal inputs.
    max_denominator = 10**324
    for iteration in range(1, iteration_limit + 1):
        pool = dict(supply)
        for item, qty in (candidate if candidate is not None else produced).items():
            pool[item] = pool.get(item, 0) + qty

        pending = []
        for i in order:
            _, capacity, inputs, _ = parsed_recipes[i]
            crafts = capacity
            starved_by = None
            for item, qty in inputs.items():
                if qty > 0 and pool.get(item, 0) < qty * crafts:
                    crafts = pool.get(item, 0) / qty
                    starved_by = item
            pending.append((i, crafts, starved_by))

        next_produced: dict[str, Fraction] = {}
        consumed: dict[str, Fraction] = {}
        stats = [{} for _ in recipes]
        while pending:
            # Settle users of the tightest input first. Others can share what they leave behind.
            demand: dict[str, Fraction] = {}
            for i, crafts, _ in pending:
                for item, qty in parsed_recipes[i][2].items():
                    demand[item] = demand.get(item, 0) + qty * crafts
            share, limit = min(
                (((pool.get(k, 0) - consumed.get(k, 0)) / req, k) for k, req in demand.items() if req > 0),
                default=(1, None),
            )
            deferred = []
            for i, crafts, starved_by in pending:
                rid, capacity, inputs, outputs = parsed_recipes[i]
                if share < 1:
                    if not inputs.get(limit):
                        deferred.append((i, crafts, starved_by))
                        continue
                    starved_by = limit
                # A rounded proportional share can overspend the last fraction of an input.
                actual_crafts = crafts * min(1, share)
                for item, qty in inputs.items():
                    consumed[item] = consumed.get(item, 0) + qty * actual_crafts
                for item, qty in outputs.items():
                    next_produced[item] = next_produced.get(item, 0) + qty * actual_crafts

                stats[i] = {
                    "id": rid,
                    "utilization": round(float(actual_crafts / capacity), 4) if capacity else 0.0,
                    "crafts_per_min": float(actual_crafts),
                    "starved_by": starved_by,
                }
            pending = deferred

        if candidate is not None:
            if next_produced != candidate:
                # Resume the unrounded iteration if the allocation disproves the proposed split.
                candidate = None
                continue
            produced = candidate

        # The prior pool sets demand. Only this iteration's output can cover its consumption.
        net = {}
        for item in sorted(supply.keys() | next_produced.keys() | consumed.keys()):
            available = supply.get(item, 0) + next_produced.get(item, 0)
            used = consumed.get(item, 0)
            if available > sys.float_info.max or used > sys.float_info.max:
                raise ValueError(f"Non-finite throughput for '{item}'")
            net[item] = available - used
        resource_deficits = {item: float(-rate) for item, rate in net.items() if rate < 0}
        changes = {k: abs(v - produced.get(k, 0)) for k, v in next_produced.items()}
        max_change = float(max(changes.values(), default=0))
        for k, v in next_produced.items():
            if v:
                first_output.setdefault(k, v)
        if not resource_deficits:
            # The first plan spends only external supply and is always feasible.
            feasible = net, next_produced, consumed, stats
        if all(changes[k] * 10**14 <= v for k, v in next_produced.items()):
            if resource_deficits:
                # Alternating roundoff can overdraw different intermediates on consecutive passes.
                next_produced = {k: min(v, produced.get(k, 0)) for k, v in next_produced.items()}
            # Resolve changes relative to the target gap, which can be far smaller than the rate.
            elif next_produced == produced or all(
                abs(net.get(k, 0) - last_net.get(k, 0)) * (1 << sys.float_info.mant_dig) <= abs(goal - net.get(k, 0))
                for k, goal in targets.items()
            ):
                converged = True
                break
            elif not tried_candidate and iteration < iteration_limit:
                # Reconstruct simple ratios, preserving the exact input scale. Verify next pass.
                tried_candidate = True
                candidate = dict(next_produced)
                for k, v in next_produced.items():
                    if changes[k]:
                        rate = (v / first_output[k]).limit_denominator() * first_output[k]
                        if abs(rate - v) <= changes[k] * iteration_limit:
                            candidate[k] = rate
        last_net = net
        produced = {k: v.limit_denominator(max_denominator) for k, v in next_produced.items()}

    net, produced, consumed, recipe_stats = feasible
    deficits: dict[str, float] = {}
    for item, goal_rate in targets.items():
        rate = net.get(item, 0)
        # Allow summation roundoff without hiding whole units at large scales.
        if goal_rate > rate:
            deficits[item] = float(goal_rate - rate)

    bottlenecks = [r["id"] for r in recipe_stats if r["starved_by"] is not None]
    warnings: list[str] = []
    verdict = "CONCERNS" if deficits else "PASS"
    if not converged:
        verdict = "FAIL"
        warnings.append(f"Throughput did not converge after {iteration} iterations (change={max_change:g}/min). Showing last feasible rates.")
    for item, short in resource_deficits.items():
        warnings.append(f"Final iteration consumed {short:g}/min more '{item}' than available")
    for item, short in deficits.items():
        warnings.append(
            f"target '{item}' short by {short:g}/min (net={float(net.get(item, 0)):g}/min, target={float(targets[item]):g}/min)"
        )

    hist = [
        f"{r['id']}: {_ascii_bar(r['utilization'], 1.0)} util={r['utilization']*100:.0f}%"
        + (f" (starved by {r['starved_by']})" if r["starved_by"] else "")
        for r in recipe_stats
    ]
    metrics = {
        "converged": converged,
        "iterations": iteration,
        "max_change_per_min": max_change,
        "resource_deficits": resource_deficits,
        "net_items_per_min": {k: float(v) for k, v in net.items()},
        "produced_per_min": {k: float(v) for k, v in produced.items()},
        "consumed_per_min": {k: float(v) for k, v in consumed.items()},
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
        else:
            lines, tabs = _preprocess_lines(raw)
            if tabs:
                raise ValueError(f"line {tabs[0]}: YAML forbids tabs for indentation")
            for pos, marker in ((0, "---"), (-1, "...")):
                if lines and lines[pos][1] == 0 and _strip_inline_comment(lines[pos][2]) == marker:
                    lines.pop(pos)
            errors: list[str] = []
            inline = _strip_inline_comment(lines[0][2]) if len(lines) == 1 else ""
            if inline.startswith("{") and inline.endswith("}"):
                parsed = parse_yaml_with_diagnostics(inline)
                loaded, errors = parsed.data, parsed.errors
            else:
                # The config reader accepts partial mappings. Simulation hashes require the whole document.
                loaded, end = _parse_block(lines, 0, lines[0][1] if lines else 0, raw.splitlines(), errors)
                if end < len(lines):
                    errors.append(f"line {lines[end][0]}: unparsed YAML input; indent list items under their key")
            if errors:
                raise ValueError("; ".join(errors))
        if not isinstance(loaded, dict):
            raise ValueError("Simulation input must be an object")
        spec.update(loaded)
    if inline_params:
        loaded_inline = json.loads(inline_params)
        if not isinstance(loaded_inline, dict):
            raise ValueError("Simulation params must be an object")
        spec.update(loaded_inline)
    return spec


def _has_sim_placeholder(value: Any) -> bool:
    if isinstance(value, dict):
        return any(_has_sim_placeholder(k) or _has_sim_placeholder(v) for k, v in value.items())
    if isinstance(value, (list, tuple)):
        return any(_has_sim_placeholder(item) for item in value)
    # YAML parses [To be designed] as a sequence containing the bare phrase.
    return isinstance(value, str) and (
        value.strip().casefold() == "to be designed" or _GDD_PLACEHOLDER_RE.search(value) is not None
    )


def _has_sim_input(engine: str, spec: dict[str, Any], metrics: dict[str, Any]) -> bool:
    """Distinguish authored model data from settings that only tune the built-in demo."""
    if engine == "economy":
        cohorts = spec.get("cohorts")
        return isinstance(cohorts, list) and bool(cohorts) and all(
            isinstance(cohort, dict) and all(key in cohort or key in spec for key in ("daily_faucet", "daily_sink"))
            for cohort in cohorts
        )
    if engine == "combat-ttk":
        return all(
            isinstance(spec.get(group), list) and bool(spec[group])
            and all(isinstance(row, dict) and key in row for row in spec[group])
            for group, key in (("attackers", "base_damage"), ("defenders", "hp"))
        )
    if engine == "odds":
        deck = {"deck_size", "successes_in_deck", "hand_size"} <= spec.keys() and "hypergeometric" in metrics
        drops = spec.get("drops")
        loot = isinstance(drops, list) and bool(drops) and all(isinstance(drop, dict) and "weight" in drop for drop in drops)
        return "base_rate" in spec or deck or loot
    if engine == "idle-curve":
        return {"base_cost", "cost_growth"} <= spec.keys() or {"base_production", "production_growth"} <= spec.keys()
    if engine == "graph-solver":
        return bool(spec.get("nodes") or spec.get("edges") or (spec.get("start") and spec.get("goals")))
    recipes = spec.get("recipes")
    return (
        isinstance(spec.get("external_supply"), dict) and isinstance(spec.get("targets"), dict) and bool(spec.get("targets"))
        and isinstance(recipes, list) and bool(recipes)
        and all(isinstance(row, dict) and isinstance(row.get("outputs"), dict) and bool(row["outputs"]) for row in recipes)
    )


def _sim_input_hash(engine: str, seed: int, spec: dict[str, Any]) -> str:
    canonical = json.dumps({"engine": engine, "seed": seed, "spec": spec}, sort_keys=True, allow_nan=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _read_sim_json(path: Path) -> tuple[dict[str, Any], bytes]:
    try:
        raw = path.read_bytes()
        data = json.loads(raw)
        if isinstance(data, dict):
            return data, raw
    except (FileNotFoundError, ValueError, RecursionError):
        pass
    return {}, b""


_WIN32_LOCK_API: tuple[Any, Any] | None = None


def _lock_sim_receipts(lock: BinaryIO, timeout: float = 10.0) -> None:
    """Lock a stable file across receipt replacements. Closing it or exiting releases the lock."""
    if sys.platform == "win32":
        global _WIN32_LOCK_API
        import ctypes
        import msvcrt
        import time

        if _WIN32_LOCK_API is None:
            from ctypes import wintypes

            class _Overlapped(ctypes.Structure):
                _fields_ = [
                    ("Internal", ctypes.c_void_p),
                    ("InternalHigh", ctypes.c_void_p),
                    ("Offset", wintypes.DWORD),
                    ("OffsetHigh", wintypes.DWORD),
                    ("hEvent", wintypes.HANDLE),
                ]

            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            fn = k32.LockFileEx
            fn.argtypes = [
                wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD,
                wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(_Overlapped),
            ]
            fn.restype = wintypes.BOOL
            _WIN32_LOCK_API = (fn, _Overlapped)

        lock_fn, overlapped_cls = _WIN32_LOCK_API
        handle = msvcrt.get_osfhandle(lock.fileno())
        # Shared lock (0) for read-only callers like simulation_preflight; exclusive (0x2) for writers.
        flags = 0x1 | (0x2 if lock.writable() else 0x0)
        deadline = time.monotonic() + max(0.0, float(timeout))
        delay = 0.005
        while True:
            ov = overlapped_cls()
            if lock_fn(handle, flags, 0, 1, 0, ctypes.byref(ov)):
                return
            err = ctypes.get_last_error()
            if err != 33 or time.monotonic() >= deadline:
                raise ctypes.WinError(err)
            time.sleep(min(delay, max(0.0, deadline - time.monotonic())))
            delay = min(0.05, delay * 1.5)
    else:
        import errno
        import fcntl
        import time

        op = (fcntl.LOCK_EX if lock.writable() else fcntl.LOCK_SH) | fcntl.LOCK_NB
        deadline = time.monotonic() + max(0.0, float(timeout))
        delay = 0.005
        while True:
            try:
                fcntl.flock(lock, op)
                return
            except OSError as exc:
                if exc.errno not in (errno.EAGAIN, errno.EACCES, errno.EWOULDBLOCK):
                    raise
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError(f"Timed out waiting for sim-receipt lock after {timeout}s") from exc
                time.sleep(min(delay, remaining))
                delay = min(0.05, delay * 1.5)


def _save_sim_receipt(root: Path, receipt: dict[str, Any]) -> None:
    from ags.init_cmd import _atomic_write_bytes

    state = root / ".ags/state"
    folder = state / "simulations" / receipt["engine"]
    data = (json.dumps(receipt, indent=2, allow_nan=False) + "\n").encode("utf-8")
    latest = {"run_id": receipt["run_id"], "sha256": hashlib.sha256(data).hexdigest()}
    global_path = state / "sim-receipt.json"
    state.mkdir(parents=True, exist_ok=True)
    with (state / "sim-receipt.lock").open("a+b") as lock:
        _lock_sim_receipts(lock)
        # A process exit releases the lock. Leave this marker until all three writes succeed.
        folder.mkdir(parents=True, exist_ok=True)
        pending = folder / ".pending"
        pending.touch()
        previous, raw = _read_sim_json(global_path)
        engine = previous.get("engine")
        if engine in SIM_ENGINES and engine != receipt["engine"]:
            # Preserve a legacy writer's conflict before replacing the only copy of its run.
            pointer = state / "simulations" / engine / "latest.json"
            index, _ = _read_sim_json(pointer)
            if (index and not (pointer.parent / ".pending").exists()
                    and index.get("sha256") != hashlib.sha256(raw).hexdigest()):
                index["superseded"] = True
                _atomic_write_bytes(pointer, json.dumps(index).encode("utf-8"))
        _atomic_write_bytes(folder / receipt["run_id"] / "receipt.json", data)
        _atomic_write_bytes(folder / "latest.json", json.dumps(latest).encode("utf-8"))
        _atomic_write_bytes(global_path, data)
        pending.unlink()


def _required_simulations(root: Path, genres: list[str]) -> tuple[list[str], list[str]]:
    required: list[str] = []
    unresolved: list[str] = []
    for genre in genres:
        path = root / ".ags/genres" / f"{genre}.md"
        try:
            if not path.exists():
                from ags.init_cmd import find_core_dir

                path = find_core_dir() / "genres" / path.name
            meta, _ = parse_frontmatter(path.read_text(encoding="utf-8-sig"), strict=True)
            engines = meta.get("required_simulations")
            if meta.get("slug", genre) != genre or not isinstance(engines, list) or not engines:
                raise ValueError("Invalid simulation requirements")
            if any(engine not in SIM_ENGINES for engine in engines):
                raise ValueError("Unknown simulation engine")
            for engine in engines:
                if engine not in required:
                    required.append(engine)
        except (OSError, ValueError, RecursionError):
            unresolved.append(genre)
    return required, unresolved


def _sim_receipt_info(root: Path, engine: str) -> tuple[dict[str, Any], bytes | None]:
    """Read only the indexed run. Never search past a newer incomplete or failing run."""
    folder = root / ".ags/state/simulations" / engine
    latest = folder / "latest.json"
    if (folder / ".pending").exists():
        return {"exists": True, "engine": engine, "verdict": "INVALID"}, None
    if not latest.is_file():
        return {"exists": False, "engine": engine, "verdict": "MISSING"}, None
    try:
        index = json.loads(latest.read_bytes())
        run_id = index["run_id"]
        if not re.fullmatch(r"[0-9a-f]{32}", run_id):
            raise ValueError("Invalid simulation run ID")
        raw = (folder / run_id / "receipt.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != index["sha256"]:
            raise ValueError("Simulation receipt digest mismatch")
        run = json.loads(raw)
        seed, source, params = run["seed"], run["source_spec"], run["params"]
        if (
            run["engine"] != engine or run["run_id"] != run_id or type(seed) is not int
            or not isinstance(source, str) or not source.strip() or not isinstance(params, dict)
            or not re.fullmatch(r"[0-9a-f]{64}", run["input_hash"])
            or type(run["sample_input"]) is not bool or not isinstance(run["metrics"], dict) or not run["metrics"]
            or run["verdict"] not in ("PASS", "CONCERNS", "FAIL", "NOT_ASSESSED")
        ):
            raise ValueError("Invalid simulation receipt")
        fields = ("engine", "run_id", "seed", "input_hash", "source_spec", "sample_input", "verdict")
        info = {key: run[key] for key in fields}
        info["exists"] = True
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return {"exists": True, "engine": engine, "verdict": "INVALID"}, None

    try:
        spec = {} if source == "inline" else load_sim_spec(root / source)
        if source != "inline" and params and _sim_input_hash(engine, seed, spec) != run["source_hash"]:
            return {**info, "verdict": "STALE"}, raw
        spec.update(params)
        if _sim_input_hash(engine, seed, spec) != run["input_hash"]:
            info["verdict"] = "INVALID" if source == "inline" else "STALE"
        elif run["sample_input"] or _has_sim_placeholder(spec) or not _has_sim_input(engine, spec, run["metrics"]):
            info.update(sample_input=True, verdict="NOT_ASSESSED")
        elif index.get("superseded") and info["verdict"] == "PASS":
            info["verdict"] = "INVALID"
    except FileNotFoundError:
        info["verdict"] = "STALE"
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        info["verdict"] = "INVALID"
    return info, raw


def simulation_preflight(root: Path, genres: list[str]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Keep the latest-run view separate from coverage of active genre requirements."""
    required, unresolved = _required_simulations(root, genres)
    lock_path = root / ".ags/state/sim-receipt.lock"
    if not lock_path.is_file():
        # Keep preflight read-only. Retry under the lock if the first writer started during this read.
        snapshot = _simulation_snapshot(root, required, unresolved)
        if not lock_path.is_file():
            return snapshot
    with lock_path.open("rb") as lock:
        _lock_sim_receipts(lock)
        return _simulation_snapshot(root, required, unresolved)


def _simulation_snapshot(
    root: Path, required: list[str], unresolved: list[str],
) -> tuple[dict[str, Any], dict[str, Any]]:
    by_engine = {}
    latest: dict[str, Any] = {"exists": False, "verdict": None}
    latest_path = root / ".ags/state/sim-receipt.json"
    if latest_path.is_file():
        latest = {"exists": True, "verdict": "INVALID"}
        try:
            data, raw = _read_sim_json(latest_path)
            if data:
                latest.update({key: data.get(key) for key in ("engine", "seed", "input_hash")})
            engine = latest.get("engine")
            if engine in SIM_ENGINES:
                info, archived = _sim_receipt_info(root, engine)
                if raw == archived:
                    latest = info
                elif info["verdict"] == "PASS":
                    # A legacy writer may have replaced the latest run without updating the archive.
                    info = {**info, "verdict": "INVALID"}
                if engine in required:
                    by_engine[engine] = info
        except OSError:
            pass
    for engine in required:
        if engine not in by_engine:
            by_engine[engine], _ = _sim_receipt_info(root, engine)
    verdicts = {eng: by_engine[eng]["verdict"] for eng in required}
    unmet = [eng for eng, verdict in verdicts.items() if verdict != "PASS"]
    verdict = "NOT_ASSESSED" if not required or unresolved or unmet else "PASS"
    if "FAIL" in verdicts.values():
        verdict = "FAIL"
    elif "CONCERNS" in verdicts.values():
        verdict = "CONCERNS"
    return latest, {
        "required_simulations": required,
        "unresolved_genres": unresolved,
        "by_engine": by_engine,
        "missing": [eng for eng, status in verdicts.items() if status == "MISSING"],
        "unmet": unmet,
        "verdict": verdict,
    }


def run_simulation(
    engine: str,
    spec: dict[str, Any] | None = None,
    seed: int = 42,
    root: Path | None = None,
    write_receipt: bool = True,
    *,
    source_spec: Path | str | None = None,
    overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run a model and optionally archive its receipt and update the latest-run views."""
    eng = engine.strip().lower()
    if eng not in SIM_ENGINES:
        raise ValueError(f"Unknown simulation engine '{engine}'. Expected one of: {', '.join(SIM_ENGINES)}")

    proj_root = find_project_root(root).resolve()
    source = "inline"
    if source_spec is not None:
        path = (proj_root / source_spec).resolve()
        source = path.relative_to(proj_root).as_posix() if path.is_relative_to(proj_root) else path.as_posix()
        if source == "inline":
            source = "./inline"
    clean_spec = {**(spec or {}), **(overrides or {})}
    input_hash = _sim_input_hash(eng, seed, clean_spec)

    runners = {
        "economy": _sim_economy,
        "combat-ttk": _sim_combat_ttk,
        "odds": _sim_odds,
        "idle-curve": _sim_idle_curve,
        "graph-solver": _sim_graph_solver,
        "throughput": _sim_throughput,
    }
    sample_input = _has_sim_placeholder(clean_spec)
    if sample_input:
        metrics, warnings = {"input_status": "PLACEHOLDER"}, []
    else:
        metrics, verdict, warnings = runners[eng](clean_spec, seed)
        sample_input = not _has_sim_input(eng, clean_spec, metrics)
    if sample_input:
        warnings.insert(0, "Sample input only. Supply a concrete GDD spec for production evidence.")
        verdict = "NOT_ASSESSED"

    receipt: dict[str, Any] = {
        "run_id": uuid.uuid4().hex,
        "engine": eng,
        "seed": seed,
        "input_hash": input_hash,
        "source_spec": source,
        "params": (overrides or {}) if source_spec is not None else clean_spec,
        "sample_input": sample_input,
        "verdict": verdict,
        "warnings": warnings,
        "metrics": metrics,
        "timestamp": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    if source_spec is not None and overrides:
        receipt["source_hash"] = _sim_input_hash(eng, seed, spec or {})

    if write_receipt:
        if (proj_root / "project.yaml").is_file() or (proj_root / ".ags").is_dir() or root is not None:
            try:
                _save_sim_receipt(proj_root, receipt)
            except OSError as exc:
                raise ValueError(f"Could not publish {eng} receipt: {exc}") from exc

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
