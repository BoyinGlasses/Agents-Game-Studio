"""Check the shipped engine references against the project checks that consume them."""

import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ags.adapters import ENGINE_CHOICES, ENGINE_PACK_MAP
from ags.checks import project_coherence
from ags.studio_checks import run_check_save_compat


REFERENCES = Path(__file__).resolve().parents[1] / "core" / "engine-reference"


class EngineReferenceTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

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

    def test_documented_golden_pairs_require_their_migrator(self) -> None:
        for engine, language, source in (
            ("godot", "gdscript", "src/save_manager.gd"),
            ("unity", "csharp", "Assets/SafeSaveStorage.cs"),
            ("unreal", "cpp", "Source/Save.cpp"),
        ):
            with self.subTest(engine=engine):
                doc = (REFERENCES / engine / "modules/serialization.md").read_text(encoding="utf-8")
                root = self.root / engine
                saves = root / "tests/fixtures/saves"
                saves.mkdir(parents=True)
                (root / "project.yaml").write_text(f"engine:\n  name: {engine}\n", encoding="utf-8")
                fixtures = re.findall(r"`tests/fixtures/saves/(v\d+\.json)`\n```json\n(.*?)\n```", doc, re.S)
                self.assertEqual([name for name, _ in fixtures], ["v1.json", "v2.json"])
                for version, (name, payload) in enumerate(fixtures, 1):
                    self.assertEqual(json.loads(payload)["save_version"], version)
                    (saves / name).write_text(payload, encoding="utf-8")
                rc, out = run_check_save_compat(root)
                self.assertEqual(rc, 1, out)
                self.assertIn("v1 -> v2", out)

                code = re.findall(rf"```{language}\n(.*?)\n```", doc, re.S)
                (root / source).parent.mkdir()
                (root / source).write_text("\n".join(code), encoding="utf-8")
                rc, out = run_check_save_compat(root)
                self.assertEqual(rc, 0, out)
                self.assertIn("status=PASS", out)
                self.assertIn("migrators=1 fixtures=2", out)
                self.assertIn("STATIC_ONLY", out)
                self.assertIn("NOT EXECUTED", out)

    def test_fixture_versions_must_be_positive_integers(self) -> None:
        saves = self.root / "tests/fixtures/saves"
        saves.mkdir(parents=True)
        fixture = saves / "save.json"
        for value in (True, False, 0, -1, 1.0, "1", None):
            with self.subTest(value=value):
                fixture.write_text(json.dumps({"save_version": value, "version": 1}), encoding="utf-8")
                rc, out = run_check_save_compat(self.root)
                self.assertEqual(rc, 1, out)
                self.assertIn("save.json", out)
                self.assertIn("positive integer", out)
        fixture.write_text('{"version": 1}', encoding="utf-8")
        self.assertEqual(run_check_save_compat(self.root)[0], 0)

    def test_only_adjacent_forward_steps_cover_a_migration(self) -> None:
        saves = self.root / "tests/fixtures/saves"
        saves.mkdir(parents=True)
        for version in (1, 3):
            (saves / f"v{version}.json").write_text(json.dumps({"save_version": version}), encoding="utf-8")
        code = self.root / "tests/save.py"
        code.write_text("def migrate_v1_to_v2(data): pass  # migrate_v2_to_v3 pending\n"
                        "def almost_migrate_v2_to_v3(data): pass", encoding="utf-8")
        rc, out = run_check_save_compat(self.root)
        self.assertEqual(rc, 1, out)
        self.assertIn("v2 -> v3", out)
        chain = "def migrate_v1_to_v2(data): pass\ndef migrate_v2_to_v3(data): pass\n"
        code.write_text(chain, encoding="utf-8")
        self.assertEqual(run_check_save_compat(self.root)[0], 0)
        for step in ("v1_to_v3", "v3_to_v2", "v2_to_v2", "v0_to_v1"):
            with self.subTest(step=step):
                code.write_text(chain + f"def migrate_{step}(data): pass", encoding="utf-8")
                rc, out = run_check_save_compat(self.root)
                self.assertEqual(rc, 1, out)
                self.assertIn(step.replace("_to_", " -> "), out)

    def test_commented_shortcuts_do_not_invalidate_real_migrators(self) -> None:
        tests = self.root / "tests"
        tests.mkdir()
        for name, source in (
            ("save.py", "# No migrate_v1_to_v3 shortcut.\ndef migrate_v1_to_v2(data): pass"),
            ("save.gd", "func migrate_v2_to_v3(d): return d  # migrate_v3_to_v1"),
            ("save.cs", "/* old\nmigrate_v1_to_v4 */ void migrate_v3_to_v4() {} // migrate_v0_to_v1"),
            ("save.lua", "--[[\nmigrate_v2_to_v5\n]]\nfunction migrate_v4_to_v5(d) end -- migrate_v5_to_v1"),
        ):
            (tests / name).write_text(source, encoding="utf-8")
        rc, out = run_check_save_compat(self.root)
        self.assertEqual(rc, 0, out)
        self.assertIn("migrators=4 ", out)
