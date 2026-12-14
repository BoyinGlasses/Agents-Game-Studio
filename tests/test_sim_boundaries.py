"""Regression tests for simulation verdicts at arithmetic and input boundaries."""

import itertools
import math
import unittest

from ags.sim import run_simulation


class TestSimulationBoundaries(unittest.TestCase):
    def test_flat_reduction_absorbs_even_the_critical_hit(self) -> None:
        spec = {
            "attackers": [{"base_damage": 29, "crit_chance": 0.5, "crit_mult": 1.5}],
            "defenders": [{"hp": 100, "armor": 45, "flat_dr": 30}],
        }
        run = run_simulation("combat-ttk", spec, write_receipt=False)
        pair = run["metrics"]["matrix"][0]
        self.assertEqual((pair["mitigated_crit_hit"], pair["mitigated_hit"], pair["effective_dps"]), (0, 0, 0))
        self.assertEqual((pair["hits_to_kill"], pair["ttk_seconds"], run["verdict"]), (None, None, "FAIL"))

    def test_mean_damage_exactly_equal_to_hp_takes_one_hit(self) -> None:
        for hp, hits, verdict in ((10, 1, "CONCERNS"), (math.nextafter(10, math.inf), 2, "PASS")):
            with self.subTest(hp=hp):
                spec = {
                    "attackers": [{"base_damage": 10, "crit_chance": 0.1, "crit_mult": 2}],
                    "defenders": [{"hp": hp, "armor": 10}],
                }
                run = run_simulation("combat-ttk", spec, write_receipt=False)
                pair = run["metrics"]["matrix"][0]
                self.assertEqual(pair["mitigated_hit"], 10)
                self.assertEqual((pair["hits_to_kill"], pair["ttk_seconds"], run["verdict"]), (hits, hits - 1, verdict))

    def test_shared_input_released_by_a_second_bottleneck_is_reallocated(self) -> None:
        recipes = [
            {"id": name, "inputs": dict.fromkeys(items, 1), "outputs": {name: 1}, "craft_time_sec": 1, "machines": 1}
            for name, items in (("A", "xy"), ("B", "x"), ("C", "y"))
        ]
        supply = {"x": 60, "y": 20}
        targets = {"A": 10, "B": 50, "C": 10}
        for order in itertools.permutations(recipes):
            with self.subTest(order=[r["id"] for r in order]):
                spec = {"external_supply": supply, "targets": targets, "recipes": list(order)}
                run = run_simulation("throughput", spec, write_receipt=False)
                metrics = run["metrics"]
                self.assertTrue(metrics["converged"])
                self.assertEqual(metrics["consumed_per_min"], supply)
                self.assertEqual(metrics["net_items_per_min"], {**targets, "x": 0, "y": 0})
                self.assertEqual((metrics["resource_deficits"], metrics["target_deficits"], run["verdict"]), ({}, {}, "PASS"))

    def test_net_target_preserves_small_shortfalls_but_ignores_cancellation(self) -> None:
        for ore, target, deficits in ((10.1, 0.1, {}), (10, 1e-16, {"ore": 1e-16})):
            with self.subTest(ore=ore, target=target):
                spec = {
                    "external_supply": {"ore": ore}, "targets": {"ore": target},
                    "recipes": [{"inputs": {"ore": 1}, "outputs": {"p": 1}, "craft_time_sec": 6}],
                }
                run = run_simulation("throughput", spec, write_receipt=False)
                self.assertEqual(run["metrics"]["target_deficits"], deficits)
                self.assertEqual(run["verdict"], "CONCERNS" if deficits else "PASS")

    def test_gdd_placeholders_are_sample_input(self) -> None:
        for engine, spec in {
            "graph-solver": {"nodes": ["[To be designed]"]},
            "economy": {"cohorts": [{"name": "TBD", "daily_faucet": 1, "daily_sink": 1}]},
            "combat-ttk": {"attackers": [{"id": "todo", "base_damage": 10}], "defenders": [{"hp": 50}]},
            "odds": {"drops": [{"id": "[to be designed]", "weight": 1}]},
            "idle-curve": {"base_cost": "TODO", "cost_growth": 1.05},
            "throughput": {"external_supply": {}, "recipes": [{"outputs": {"TBD": 1}}], "targets": {"TBD": 1}},
        }.items():
            with self.subTest(engine=engine):
                run = run_simulation(engine, spec, write_receipt=False)
                self.assertEqual((run["sample_input"], run["verdict"]), (True, "NOT_ASSESSED"))
