"""Regression tests for source validation and project configuration during sync."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ags.build import _snapshot_tree
from ags.init_cmd import find_core_dir, run_init, run_sync


CORE = Path(__file__).resolve().parents[1] / "core"


class TestSyncSource(unittest.TestCase):
    def test_force_init_rejects_malformed_project_templates_before_writes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = shutil.copytree(CORE, Path(tmp) / "core")
            game = Path(tmp) / "game"
            run_init(game, engine="godot")
            (game / "AGENTS.md").write_bytes(b"local rules\n")
            before = _snapshot_tree(game)
            for rel in ("project.yaml", "templates/project.yaml"):
                path = source / rel
                for malformed in ("schema_version: 3\nmalformed yaml line\n", "framework: [broken\n", "- item\n"):
                    with self.subTest(rel=rel, malformed=malformed):
                        path.write_text(malformed, encoding="utf-8")
                        with self.assertRaisesRegex(ValueError, "project.yaml"):
                            run_init(game, core_dir=source, force=True)
                        self.assertEqual(_snapshot_tree(game), before)
                path.unlink()

    def test_incomplete_core_cannot_prune_mounted_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = shutil.copytree(CORE, Path(tmp) / "core")
            game = Path(tmp) / "game"
            run_init(game, engine="godot")
            before = _snapshot_tree(game)
            for rel in (
                "rules/engine-code.md", "templates/epic.md", "gates/cd-pillars.md",
                "agents/lenses/accessibility-specialist.md", "agents/engines/godot/godot-specialist.md",
                "skills/ags-start/references/onboard-flow.md", "engine-reference/godot/modules/serialization.md",
            ):
                with self.subTest(rel=rel):
                    path = source / rel
                    substitute = path.rename(path.with_name("substitute.md"))
                    try:
                        with self.assertRaisesRegex(ValueError, "core"):
                            run_sync(game, core_dir=source, force=True)
                        self.assertEqual(_snapshot_tree(game), before)
                        path.write_bytes(b" \n")
                        with self.assertRaisesRegex(ValueError, "core"):
                            find_core_dir(source)
                    finally:
                        substitute.replace(path)
            (source / "rules/engine-code.md").rename(source / "rules/ENGINE-CODE.md")
            with self.assertRaisesRegex(ValueError, "core"):
                find_core_dir(source)

    def test_standalone_sync_rejects_incomplete_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = shutil.copytree(CORE, Path(tmp) / "core")
            game = Path(tmp) / "game"
            run_init(game)

            def sync() -> subprocess.CompletedProcess[str]:
                return subprocess.run(
                    [sys.executable, "-I", "-B", ".ags/cli.py", "sync", ".", "--core", str(source)],
                    cwd=game, capture_output=True, text=True, timeout=30,
                )

            result = sync()
            self.assertEqual(result.returncode, 0, result.stderr)
            before = _snapshot_tree(game)
            (source / "templates/epic.md").unlink()
            result = sync()
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("core", result.stderr)
            self.assertEqual(_snapshot_tree(game), before)
