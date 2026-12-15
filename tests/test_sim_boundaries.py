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

    def test_shared_ore_equilibrium_distinguishes_iteration_error_from_real_shortfalls(self) -> None:
        # At equilibrium the ore split is 50:10. Just below 60 supply it scales as 5:1.
        for ore, target, deficits in (
            (60, 10, {}),
            (60, math.nextafter(10, 0), {}),
            (60, math.nextafter(10, math.inf), {"part": 2e-15}),
            (math.nextafter(60, 0), 10, {"part": 1e-14 / 6}),
            ("59." + "9" * 40, 10, {"part": 1 / (6 * 10**40)}),
        ):
            with self.subTest(ore=ore, target=target):
                spec = {
                    "external_supply": {"ore": ore}, "targets": {"part": target},
                    "recipes": [
                        {"inputs": {"ore": 1}, "outputs": {"plate": 6}},
                        {"inputs": {"ore": 1, "plate": 25}, "outputs": {"part": 1}},
                    ],
                }
                run = run_simulation("throughput", spec, write_receipt=False)
                metrics = run["metrics"]
                self.assertTrue(metrics["converged"])
                self.assertEqual(metrics["target_deficits"], deficits)
                self.assertEqual(run["verdict"], "CONCERNS" if deficits else "PASS")
                self.assertEqual(metrics["consumed_per_min"]["ore"], float(ore))
                self.assertEqual(metrics["net_items_per_min"]["ore"], 0)
                self.assertEqual(metrics["max_change_per_min"], 0)
                if ore == 60:
                    self.assertEqual([r["crafts_per_min"] for r in metrics["recipes"]], [50, 10])
                    self.assertEqual(metrics["net_items_per_min"], {"ore": 0, "plate": 50, "part": 10})

    def test_nearby_shared_ore_ratios_must_satisfy_the_actual_recipe(self) -> None:
        for yield_rate, verdict in (
            (math.nextafter(6, 0), "CONCERNS"), (math.nextafter(6, math.inf), "PASS"),
            ("5." + "9" * 40, "CONCERNS"), ("6." + "0" * 39 + "1", "PASS"),
        ):
            with self.subTest(yield_rate=yield_rate):
                spec = {
                    "external_supply": {"ore": 60}, "targets": {"part": 10},
                    "recipes": [
                        {"inputs": {"ore": 1}, "outputs": {"plate": yield_rate}},
                        {"inputs": {"ore": 1, "plate": 25}, "outputs": {"part": 1}},
                    ],
                }
                run = run_simulation("throughput", spec, write_receipt=False)
                self.assertEqual(run["verdict"], verdict)
                if verdict == "CONCERNS":
                    self.assertGreater(run["metrics"]["target_deficits"]["part"], 0)

    def test_recycling_can_settle_within_the_existing_iteration_budget(self) -> None:
        for recycled, target, production in ((0.8, 5, 5), (0.887, 1, 1000 / 113)):
            with self.subTest(recycled=recycled):
                spec = {
                    "external_supply": {"ore": 1}, "targets": {"part": target},
                    "recipes": [{"inputs": {"ore": 1}, "outputs": {"ore": recycled, "part": 1}}],
                }
                run = run_simulation("throughput", spec, write_receipt=False)
                self.assertEqual(run["verdict"], "PASS")
                self.assertTrue(run["metrics"]["converged"])
                self.assertLessEqual(run["metrics"]["iterations"], 257)
                self.assertEqual(run["metrics"]["net_items_per_min"], {"ore": 0, "part": production})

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

    def test_malformed_spec_entries_raise_value_error_not_attribute_error(self) -> None:
        from ags.sim import _has_sim_input

        cases = (
            ("economy", {"cohorts": ["not-a-dict"]}),
            ("economy", {"cohorts": "bad"}),
            ("combat-ttk", {"attackers": ["not-a-dict"]}),
            ("combat-ttk", {"defenders": [123]}),
            ("odds", {"drops": ["not-a-dict"]}),
            ("idle-curve", {"base_cost": [10]}),
            ("graph-solver", {"edges": ["not-a-dict"]}),
            ("graph-solver", {"nodes": "not-a-list"}),
            ("graph-solver", {"edges": [{"from": "a", "to": "b", "requires": "key_a"}]}),
            ("throughput", {"recipes": ["not-a-dict"]}),
            ("throughput", {"external_supply": ["ore"]}),
            ("throughput", {"recipes": [{"inputs": ["ore"], "outputs": {"plate": 1}}]}),
        )
        for engine, spec in cases:
            with self.subTest(engine=engine, spec=spec):
                with self.assertRaises(ValueError):
                    run_simulation(engine, spec, write_receipt=False)
                self.assertIsInstance(_has_sim_input(engine, spec, {}), bool)

    def test_soft_pity_alias_and_unsuppressed_economy_and_ttk_warnings(self) -> None:
        r_alias = run_simulation("odds", {"base_rate": 0.006, "soft_pity": 50, "hard_pity": 90}, write_receipt=False)
        r_canon = run_simulation("odds", {"base_rate": 0.006, "soft_pity_start": 50, "hard_pity": 90}, write_receipt=False)
        self.assertEqual(r_alias["metrics"]["gacha_markov"], r_canon["metrics"]["gacha_markov"])
        self.assertEqual(r_alias["metrics"]["gacha_markov"]["soft_pity_start"], 50)

        # Economy: sink_ratio, moderate inflation_rate (elif), and gini warnings all emitted together
        econ = run_simulation(
            "economy",
            {
                "days": 10,
                "initial_balance": 100.0,
                "min_sink_ratio": 0.80,
                "max_inflation_rate": 150.0,
                "max_gini": 0.20,
                "cohorts": [
                    {"name": "poor", "count": 50, "initial_balance": 0.0, "daily_faucet": 1.0, "daily_sink": 1.0, "jitter": 0.0},
                    {"name": "whale", "count": 5, "initial_balance": 100.0, "daily_faucet": 2000.0, "daily_sink": 0.0, "jitter": 0.0},
                ],
            },
            write_receipt=False,
        )
        self.assertEqual(econ["verdict"], "CONCERNS", econ)
        joined = " | ".join(econ["warnings"])
        self.assertIn("sink_coverage_ratio", joined)
        self.assertIn("> max_inflation_rate", joined)
        self.assertIn("gini_index", joined)

        # Combat TTK: zero-damage FAIL does not suppress subsequent one-shot or sponge warnings
        ttk = run_simulation(
            "combat-ttk",
            {
                "min_ttk_sec": 1.0,
                "max_ttk_sec": 10.0,
                "attackers": [
                    {"id": "peashooter", "base_damage": 1.0, "attack_rate": 1.0},
                    {"id": "nuke", "base_damage": 500.0, "attack_rate": 1.0},
                    {"id": "poke", "base_damage": 10.0, "attack_rate": 1.0},
                ],
                "defenders": [{"id": "tank", "hp": 200.0, "armor": 0.0, "flat_dr": 5.0}],
            },
            write_receipt=False,
        )
        self.assertEqual(ttk["verdict"], "FAIL", ttk)
        ttk_warn = " | ".join(ttk["warnings"])
        self.assertIn("zero damage", ttk_warn)
        self.assertIn("one-shot outlier", ttk_warn)
        self.assertIn("sponge outlier", ttk_warn)
