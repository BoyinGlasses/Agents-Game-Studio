"""Regression tests for source validation and project configuration during sync."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ags.adapters.common import update_project_yaml
from ags.build import _snapshot_tree
from ags.init_cmd import find_core_dir, run_init, run_sync


CORE = Path(__file__).resolve().parents[1] / "core"


class TestSyncSource(unittest.TestCase):
    def test_unsupported_yaml_fails_before_sync_writes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            game = Path(tmp) / "game"
            run_init(game, engine="godot", genres="shooter")
            (game / "AGENTS.md").write_bytes(b"local rules\n")
            for text in (
                "engine: &settings\n  name: Godot\n  version: 4.3.9\nsaved: *settings\n",
                "genres:\n- shooter\n- fighting\nengine: {name: Godot, version: 4.3.9}\n",
                "project:\n  genres: # keep\n  - shooter\n  name: Demo\n",
                "mcp: &settings\n  enabled: true\n  server: extra\nsaved: *settings\n",
                "genres:\n  - &old shooter\nsaved: *old\n",
                "engine:\n  name: {name: Godot, version: 4.3.9}\n",
            ):
                with self.subTest(text=text):
                    (game / "project.yaml").write_text(text, encoding="utf-8")
                    before = _snapshot_tree(game)
                    with self.assertRaisesRegex(ValueError, "project.yaml"):
                        run_sync(game, engine="none", genres="rhythm", enable_mcp=False, force=True)
                    self.assertEqual(_snapshot_tree(game), before)
                    with self.assertRaisesRegex(ValueError, "project.yaml"):
                        update_project_yaml(text, "none", ["rhythm"], False)

    def test_offline_sync_validates_yaml_before_refreshing_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            game = Path(tmp) / "game"
            run_init(game, genres="rhythm")
            (game / "project.yaml").write_bytes(b"genres:\n- shooter\n- rhythm\n")
            cli = game / ".ags/cli.py"
            cli.write_bytes(cli.read_bytes() + b"\n# prior bundle\n")
            before = _snapshot_tree(game)
            result = subprocess.run(
                [sys.executable, "-I", "-B", ".ags/cli.py", "sync", ".", "--genre", "rhythm"],
                cwd=game, env=dict(os.environ, HOME=tmp, USERPROFILE=tmp), capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("project.yaml", result.stderr)
            self.assertEqual(_snapshot_tree(game), before)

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
