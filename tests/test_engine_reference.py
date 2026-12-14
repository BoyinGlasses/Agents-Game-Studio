"""Check the shipped engine references against the project checks that consume them."""

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ags.adapters import ENGINE_CHOICES, ENGINE_PACK_MAP
from ags.checks import project_coherence


REFERENCES = Path(__file__).resolve().parents[1] / "core" / "engine-reference"


class EngineReferenceTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def coherence(self, engine: str, version: str, rows: str) -> str:
        (self.root / "project.yaml").write_text(
            f"engine:\n  name: {engine}\n  version: '{version}'\n", encoding="utf-8"
        )
        reference = self.root / "docs" / "engine-reference" / engine.lower() / "VERSION.md"
        reference.parent.mkdir(parents=True, exist_ok=True)
        reference.write_text(rows, encoding="utf-8")
        with mock.patch("ags.checks.shutil.which", return_value=None):
            result = project_coherence(self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_shipped_target_versions(self) -> None:
        pinned = {
            "godot": "4.6.1", "unity": "6000.3.0f1", "unreal": "5.7",
            "bevy": "0.15.2", "love2d": "11.5", "defold": "1.9", "gamemaker": "2024.8",
        }
        unpinned = {"custom", "web", "roblox", "uefn"}
        self.assertEqual(set(ENGINE_CHOICES) - {"none"}, pinned.keys() | unpinned)
        for engine in sorted(pinned.keys() | unpinned):
            with self.subTest(engine=engine):
                rows = (REFERENCES / ENGINE_PACK_MAP[engine] / "VERSION.md").read_text(encoding="utf-8")
                if engine in unpinned:
                    out = self.coherence(engine, "99.9", rows)
                    self.assertRegex(out, r"\[NOT CHECKED\].*UNPINNED")
                    continue
                out = self.coherence(engine, pinned[engine], rows)
                self.assertRegex(out, r"\[MATCH\].*engine.version.*VERSION.md")
                wrong = {"love2d": "1.9", "defold": "11.5", "bevy": "0.1"}.get(engine, "99.9")
                out = self.coherence(engine, wrong, rows)
                self.assertRegex(out, r"\[DIFFERS\].*engine.version.*VERSION.md")

    def test_legacy_row_applies_only_without_keyed_rows(self) -> None:
        legacy = "| **Engine Version** | Unity 6.3 LTS |\n| **Installed at pin time** | NOT DETERMINED |\n"
        out = self.coherence("Unity", "6000.3.0f1", legacy)
        self.assertRegex(out, r"\[MATCH\].*VERSION.md")
        out = self.coherence("Unity", "6.3", legacy + "| **Engine Version (unity)** | 6.30 |\n")
        self.assertRegex(out, r"\[DIFFERS\].*pins '6.30'")
        out = self.coherence("Unity", "6.3", legacy + "| **Engine Version (other)** | 6.3 |\n")
        self.assertRegex(out, r"\[NOT CHECKED\].*Engine Version \(unity\)")

    def test_unity_binary_uses_the_same_series_as_the_reference(self) -> None:
        rows = "| **Engine Version (unity)** | 6.3 |\n| **Installed at pin time** | NOT DETERMINED |\n"
        self.coherence("Unity", "6.3", rows)
        probe = subprocess.CompletedProcess(["Unity", "-version"], 0, "6000.3.0f1\n", "")
        with mock.patch("ags.checks.shutil.which", return_value="Unity"), mock.patch(
            "ags.checks.subprocess.run", return_value=probe
        ):
            self.assertRegex(project_coherence(self.root).stdout, r"\[MATCH\].*installed binary.*6000\.3")
            probe.returncode, probe.stdout, probe.stderr = 1, "", "error: unknown option '-version'"
            self.assertRegex(project_coherence(self.root).stdout, r"\[NOT CHECKED\].*installed binary")
