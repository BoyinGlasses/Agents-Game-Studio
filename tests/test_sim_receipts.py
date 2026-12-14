"""Simulation history and project gate evidence through the Python, CLI and MCP entrypoints."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ags.config import preflight
from ags.sim import run_simulation


ROOT = Path(__file__).resolve().parents[1]
SPECS = {
    "graph-solver": {"nodes": ["a", "b"], "edges": [{"from": "a", "to": "b"}]},
    "throughput": {
        "recipes": [{"inputs": {"ore": 1}, "outputs": {"plate": 1}}],
        "external_supply": {"ore": 10}, "targets": {"plate": 5},
    },
    "combat-ttk": {"attackers": [{"base_damage": 10}], "defenders": [{"hp": 50}]},
    "economy": {"cohorts": [{"daily_faucet": 10, "daily_sink": 10, "jitter": 0}]},
    "idle-curve": {"base_cost": 2, "cost_growth": 1.05, "levels": 10},
    "odds": {"base_rate": 0.02, "trials": 100},
}


class TestSimulationReceipts(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.project = self.root / "project.yaml"
        self.project.write_text("genres: [puzzle-imsim]\n", encoding="utf-8")
        self.state = self.root / ".ags/state"

    def cli(self, *args: str) -> dict:
        result = subprocess.run(
            [sys.executable, "-B", "-m", "ags", *args, "--root", str(self.root), "--json"],
            cwd=ROOT, capture_output=True, timeout=20, check=True,
        )
        return json.loads(result.stdout)

    def summary(self) -> dict:
        return preflight("ags-gate", root=self.root)["simulations"]

    def test_history_survives_engine_changes_and_repeated_inputs(self) -> None:
        graph = run_simulation("graph-solver", SPECS["graph-solver"], seed=0, root=self.root)
        flow = run_simulation("throughput", SPECS["throughput"], root=self.root)
        again = run_simulation("graph-solver", SPECS["graph-solver"], seed=0, root=self.root)
        skipped = run_simulation("throughput", root=self.root, write_receipt=False)
        self.assertEqual(graph["input_hash"], again["input_hash"])
        self.assertEqual(graph["seed"], 0)
        self.assertEqual(graph["source_spec"], "inline")
        self.assertEqual(len({r["run_id"] for r in (graph, flow, again)}), 3)
        for run in (graph, flow, again):
            archive = self.state / "simulations" / run["engine"] / run["run_id"] / "receipt.json"
            self.assertEqual(json.loads(archive.read_bytes()), run)
        self.assertFalse((self.state / "simulations/throughput" / skipped["run_id"]).exists())
        self.assertEqual(json.loads((self.state / "sim-receipt.json").read_bytes()), again)

    def test_cli_records_project_relative_source_and_hash_of_effective_inputs(self) -> None:
        source = self.root / "combat.yaml"
        source.write_text("attackers:\n  - base_damage: 10\ndefenders:\n  - hp: 100\n", encoding="utf-8")
        receipt = self.cli("simulate", "combat-ttk", "--input", str(source), "--params", '{"defenders":[{"hp":50}]}')
        inline = run_simulation("combat-ttk", SPECS["combat-ttk"], write_receipt=False)
        self.assertEqual(receipt["source_spec"], "combat.yaml")
        self.assertEqual(receipt["verdict"], "PASS")
        self.assertEqual(receipt["input_hash"], inline["input_hash"])
        self.assertEqual(receipt["metrics"], inline["metrics"])

    def test_cli_and_mcp_gate_preflight_for_four_active_genres(self) -> None:
        for genre, required in {
            "puzzle-imsim": ["graph-solver", "throughput"],
            "shooter": ["combat-ttk", "economy"],
            "mobile-idle-gacha": ["idle-curve", "odds", "economy"],
            "fighting": ["combat-ttk"],
        }.items():
            with self.subTest(genre=genre):
                self.root = self.project.parent / genre
                self.root.mkdir()
                (self.root / "project.yaml").write_text(f"genres: [{genre}]\nmodes:\n  rigor: full\n", encoding="utf-8")
                initial = self.cli("preflight", "ags-gate")["simulations"]
                self.assertEqual(initial["required_simulations"], required)
                self.assertEqual(initial["unmet"], required)
                self.assertEqual(initial["verdict"], "NOT_ASSESSED")
                first = self.cli("simulate", required[0], "--params", json.dumps(SPECS[required[0]]), "--seed", "0")
                calls = [("ags_preflight", {"skill": "ags-gate"})]
                calls.extend(("ags_simulate", {"engine": eng, "spec": SPECS[eng], "seed": 7}) for eng in required)
                calls.append(("ags_preflight", {"skill": "ags-gate"}))
                requests = [json.dumps({
                    "jsonrpc": "2.0", "method": "tools/call", "id": i,
                    "params": {"name": name, "arguments": args},
                }) for i, (name, args) in enumerate(calls, 1)]
                mcp = subprocess.run(
                    [sys.executable, "-B", "-m", "ags", "mcp", "--root", str(self.root)],
                    input=("\n".join(requests) + "\n").encode(), cwd=ROOT, capture_output=True, timeout=20, check=True,
                )
                results = [json.loads(line)["result"] for line in mcp.stdout.splitlines()]
                self.assertEqual(len(results), len(requests))
                self.assertFalse(any(result["isError"] for result in results))
                before, *receipts, after = [json.loads(r["content"][0]["text"]) for r in results]
                self.assertEqual(before["sim_receipt"]["run_id"], first["run_id"])
                self.assertEqual(before["simulations"]["missing"], required[1:])
                self.assertEqual(before["simulations"]["verdict"], "NOT_ASSESSED" if required[1:] else "PASS")
                gate = self.cli("preflight", "ags-gate")
                self.assertEqual(gate["simulations"], after["simulations"])
                self.assertEqual(gate["simulations"]["verdict"], "PASS")
                self.assertEqual(gate["simulations"]["unmet"], [])
                for eng, receipt in zip(required, receipts):
                    summary = gate["simulations"]["by_engine"][eng]
                    for key in ("engine", "seed", "run_id", "input_hash", "source_spec", "verdict", "sample_input"):
                        self.assertEqual(summary[key], receipt[key])
                self.assertEqual(gate["sim_receipt"], summary)

    def test_file_inputs_are_rechecked_even_when_overridden_or_not_the_last_run(self) -> None:
        source = self.root / "graph.json"
        original = SPECS["graph-solver"]
        source.write_text(json.dumps(original), encoding="utf-8")
        self.cli("simulate", "graph-solver", "--input", str(source), "--params", '{"nodes":["a","b"]}')
        run_simulation("throughput", SPECS["throughput"], root=self.root)
        source.write_text(json.dumps(original, indent=4), encoding="utf-8")
        self.assertEqual(self.summary()["verdict"], "PASS")
        for content in (dict(original, nodes=["x", "y"]), dict(original, edges=[]), None):
            with self.subTest(content=content):
                if content is None:
                    source.unlink()
                else:
                    source.write_text(json.dumps(content), encoding="utf-8")
                gate = self.summary()
                self.assertEqual(gate["by_engine"]["graph-solver"]["verdict"], "STALE")
                self.assertEqual(gate["unmet"], ["graph-solver"])
                self.assertEqual(gate["verdict"], "NOT_ASSESSED")

    def test_yaml_source_named_inline_still_requires_a_valid_current_file(self) -> None:
        self.project.write_text("genres: [fighting]\n", encoding="utf-8")
        source = self.root / "inline"
        text = "attackers: [{base_damage: 10}]\ndefenders: [{hp: 50}]\n"
        source.write_text(text, encoding="utf-8")
        self.cli("simulate", "combat-ttk", "--input", str(source))
        self.assertEqual(self.summary()["verdict"], "PASS")
        source.write_text(text + "invalid yaml\n", encoding="utf-8")
        pf = preflight("ags-gate", root=self.root)
        self.assertEqual(pf["sim_receipt"]["verdict"], "INVALID")
        self.assertEqual(pf["simulations"]["unmet"], ["combat-ttk"])

    def test_latest_sample_failure_and_concerns_cannot_reuse_an_earlier_pass(self) -> None:
        for engine in ("graph-solver", "throughput"):
            run_simulation(engine, SPECS[engine], root=self.root)
        self.assertEqual(self.summary()["verdict"], "PASS")
        sample = run_simulation("graph-solver", {}, root=self.root)
        gate = self.summary()
        self.assertEqual(gate["verdict"], "NOT_ASSESSED")
        self.assertEqual(gate["unmet"], ["graph-solver"])
        self.assertEqual(gate["by_engine"]["graph-solver"]["run_id"], sample["run_id"])
        run_simulation("throughput", dict(SPECS["throughput"], targets={"plate": 100}), root=self.root)
        self.assertEqual(self.summary()["verdict"], "CONCERNS")
        run_simulation("graph-solver", {"nodes": ["a", "b"]}, root=self.root)
        run_simulation("combat-ttk", SPECS["combat-ttk"], root=self.root)
        self.assertEqual(self.summary()["verdict"], "FAIL")

    def test_missing_or_corrupt_history_never_falls_back_to_an_older_pass_or_latest_copy(self) -> None:
        self.project.write_text("genres: [fighting]\n", encoding="utf-8")
        for _ in range(2):
            run = run_simulation("combat-ttk", SPECS["combat-ttk"], root=self.root)
        folder = self.state / "simulations/combat-ttk"
        archive = folder / run["run_id"] / "receipt.json"
        for bad in ("{", "[]", json.dumps(dict(run, seed=7)), json.dumps(dict(run, sample_input=True))):
            with self.subTest(bad=bad):
                archive.write_text(bad, encoding="utf-8")
                gate = self.summary()
                self.assertEqual(gate["by_engine"]["combat-ttk"]["verdict"], "INVALID")
                self.assertEqual(gate["verdict"], "NOT_ASSESSED")
        archive.unlink()
        self.assertEqual(self.summary()["unmet"], ["combat-ttk"])
        (folder / "latest.json").write_text('{"run_id":"../other"}', encoding="utf-8")
        self.assertEqual(self.summary()["verdict"], "NOT_ASSESSED")

    def test_conflicting_latest_receipt_cannot_reuse_a_pass_for_the_same_engine(self) -> None:
        self.project.write_text("genres: [fighting]\n", encoding="utf-8")
        run_simulation("combat-ttk", SPECS["combat-ttk"], root=self.root)
        latest = self.state / "sim-receipt.json"
        latest.write_text('{"engine":"combat-ttk","verdict":"NOT_ASSESSED","sample_input":true}', encoding="utf-8")
        self.assertEqual(self.summary()["unmet"], ["combat-ttk"])
