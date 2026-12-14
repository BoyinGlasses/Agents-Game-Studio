"""Simulation history and project gate evidence through the Python, CLI and MCP entrypoints."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ags.sim import run_simulation


ROOT = Path(__file__).resolve().parents[1]
SPECS = {
    "graph-solver": {"nodes": ["a", "b"], "edges": [{"from": "a", "to": "b"}]},
    "throughput": {
        "recipes": [{"inputs": {"ore": 1}, "outputs": {"plate": 1}}],
        "external_supply": {"ore": 10}, "targets": {"plate": 5},
    },
    "combat-ttk": {"attackers": [{"base_damage": 10}], "defenders": [{"hp": 50}]},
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
