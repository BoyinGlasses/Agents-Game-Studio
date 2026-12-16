"""Regression tests for source validation and project configuration during sync."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ags import init_cmd
from ags.adapters import common as _common
from ags.adapters.common import assemble_common, update_project_yaml
from ags.build import _snapshot_tree
from ags.config import load_yaml
from ags.init_cmd import find_core_dir, run_init, run_sync


CORE = Path(__file__).resolve().parents[1] / "core"
AMBIGUOUS_ENGINE = "engine: {path: C:/Users/O'Neil/bin, name: Godot, version: 4.4}"
# A custom 4.0.1 template could retain its own engine before the one appended by init.
DUPLICATE_ENGINE = "engine:\n  name: Web\n  version: 4.0\n\nengine:\n  name: Godot\n"


class TestSyncSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        inv = frozenset(_common._core_inventory())
        with tempfile.TemporaryDirectory() as td:
            cli = Path(td) / "cli.py"
            _common.bundle_standalone_cli(cli)
            cli_bytes = cli.read_bytes()

        def _fast_bundle(dest_cli: Path) -> None:
            dest_cli.parent.mkdir(parents=True, exist_ok=True)
            dest_cli.write_bytes(cli_bytes)

        for mod, attr, replacement in (
            (_common, "_core_inventory", lambda: set(inv)),
            (_common, "bundle_standalone_cli", _fast_bundle),
            (init_cmd, "bundle_standalone_cli", _fast_bundle),
        ):
            patcher = patch.object(mod, attr, replacement)
            patcher.start()
            cls.addClassCleanup(patcher.stop)

    def test_default_sync_rejects_partial_config_before_pruning_mounts(self) -> None:
        for filename, text in (
            ("project.yaml", "genres:\n- shooter\nengine:\n  name: Godot\n"),
            ("project.yaml", DUPLICATE_ENGINE),
            ("project.yaml", AMBIGUOUS_ENGINE + "\n"),
            ("project.yaml", "{" + AMBIGUOUS_ENGINE + ", genres: [shooter]}\n"),
            ("project.local.yaml", "mcp: {server: O'Neil, enabled: false}\n"),
            ("project.local.yaml", "mcp:\n  enabled: false\ninvalid line\n"),
        ):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as tmp:
                game = Path(tmp)
                run_init(game, engine="godot", genres="shooter", harnesses="all", enable_mcp=True)
                (game / filename).write_text(text, encoding="utf-8")
                before = _snapshot_tree(game)
                with self.assertRaisesRegex(ValueError, filename):
                    run_sync(game)
                self.assertEqual(_snapshot_tree(game), before)

    def test_direct_sync_persists_explicit_selections(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            game = Path(tmp)
            path = game / "project.yaml"
            original = (
                b"\xef\xbb\xbfengine:\r\n  name: Godot\r\n  version: '4.3' # pinned\r\n"
                b"genres: [shooter]\r\nmcp: {enabled: true, server: team}\r\n"
            )
            path.write_bytes(original)
            assemble_common(CORE, game, "unity", genres=["fighter"], explicit_mcp=False, sync_only=True)
            expected = original.replace(b"Godot", b"Unity").replace(b"shooter", b"fighting").replace(b"true", b"false")
            self.assertEqual(path.read_bytes(), expected)
            assemble_common(CORE, game, "none", genres=[], sync_only=True)
            self.assertEqual(path.read_bytes(), expected.replace(b"Unity", b"none").replace(b"[fighting]", b"[]"))

    def test_deferred_sync_only_creates_missing_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            game = Path(tmp)
            path = game / "project.yaml"
            assemble_common(CORE, game, "godot", genres=["rhythm"], sync_only=True, defer_config=True)
            data = load_yaml(path).data
            self.assertEqual(data["engine"]["name"], "Godot")
            self.assertEqual(data["genres"], ["rhythm"])
            before = path.read_bytes()
            assemble_common(CORE, game, "unity", genres=[], explicit_mcp=True, sync_only=True, defer_config=True)
            self.assertEqual(path.read_bytes(), before)
            self.assertTrue((game / ".ags/roles/unity-specialist.md").is_file())

    def test_unsupported_yaml_fails_before_sync_writes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            game = Path(tmp) / "game"
            run_init(game, engine="godot", genres="shooter")
            (game / "AGENTS.md").write_bytes(b"local rules\n")
            for text in (
                DUPLICATE_ENGINE,
                "'engine': {name: Web}\nengine: {name: Godot}\n",
                "engine: {name: Web}\n  engine: {name: Godot}\n",
                'engine: # selected\n    name: Web\n    "name": Godot\n',
                "engine:\n  name: Web\n    name: Godot\n",
                "engine: {name: Web, 'name': Godot}\n",
                '{engine: {name: Web}, "engine":{"name":"Godot"}}\n',
                '{"engine":{"name":"Web","name":"Godot"}}\n',
                AMBIGUOUS_ENGINE + "\n",
                "engine: {path: O'Neil, name: Godot, author: D'Arcy}\n",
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

    def test_flow_engine_edit_preserves_names_in_distinct_mappings(self) -> None:
        original = (
            '{engine:profile: local, "engine": {name:alias: demo, tools: {name: Export}, "name": Godot, version: 4.0}, '
            'project: {name: Studio, engine: {name: Web}}, notes: "engine: Web, name: Demo"}\n'
        )
        self.assertEqual(update_project_yaml(original, "none"), original.replace("Godot", "none"))

    def test_engine_edit_ignores_keys_in_block_text_and_sequences(self) -> None:
        original = (
            "example: |\n  engine: {name: Web}\nengine:\n  notes: >-\n    name: Demo\n"
            "  tools:\n    - name: Export\n    - name: Build\n  name: Godot\nproject:\n  name: Studio\n"
        )
        self.assertEqual(update_project_yaml(original, "none"), original.replace("Godot", "none"))

    def test_quoted_flow_path_preserves_engine_mapping_across_sync(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            game = Path(tmp)
            path = game / "project.yaml"
            original = b'''engine: {path: "C:/Users/O'Neil/bin", name: Godot, version: 4.4} # user's path\r\n'''
            path.write_bytes(original)
            run_sync(game, engine="unity")
            self.assertEqual(path.read_bytes(), original.replace(b"Godot", b"Unity"))
            self.assertEqual(load_yaml(path).data["engine"], {
                "path": "C:/Users/O'Neil/bin", "name": "Unity", "version": 4.4,
            })
            before = _snapshot_tree(game)
            self.assertEqual(run_sync(game)["engine"], "unity")
            self.assertEqual(_snapshot_tree(game), before)
            single = original.decode().replace('''"C:/Users/O'Neil/bin"''', "'C:/Users/O''Neil/bin'")
            self.assertEqual(update_project_yaml(single, "unity"), single.replace("Godot", "Unity"))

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
                for malformed in (
                    "schema_version: 3\nmalformed yaml line\n", "framework: [broken\n", "- item\n", DUPLICATE_ENGINE,
                ):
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

    def test_bundled_sync_allows_extra_files_but_requires_original_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = shutil.copytree(CORE, Path(tmp) / "core")
            game = Path(tmp) / "game"
            run_init(game, engine="godot")
            extra = source / "rules/studio.md"
            extra.write_bytes(b"# Studio rules\n")
            run_sync(game, core_dir=source)
            mounted = game / ".ags/rules/studio.md"
            self.assertEqual(mounted.read_bytes(), extra.read_bytes())

            def sync() -> subprocess.CompletedProcess[str]:
                return subprocess.run(
                    [sys.executable, "-I", "-B", ".ags/cli.py", "sync", ".", "--core", str(source), "--force"],
                    cwd=game, capture_output=True, text=True, timeout=30,
                )

            extra.write_bytes(b"# Updated studio rules\n")
            (source / "templates/extra.md").write_bytes(b"# Extra template\n")
            result = sync()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(mounted.read_bytes(), extra.read_bytes())
            self.assertEqual((game / ".ags/templates/extra.md").read_bytes(), b"# Extra template\n")
            before = _snapshot_tree(game)
            extra.unlink()
            (source / "templates/extra.md").unlink()
            required = source / "rules/engine-code.md"
            required.rename(source / "rules/renamed.md")
            for contents in (None, b" \n"):
                with self.subTest(contents=contents):
                    if contents is not None:
                        required.write_bytes(contents)
                    result = sync()
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn("rules/engine-code.md", result.stderr)
                    self.assertEqual(_snapshot_tree(game), before)

    def test_archive_bundle_keeps_the_release_inventory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp)
            shutil.copytree(CORE.parent / "ags", archive / "ags")
            shutil.copytree(CORE, archive / "core")
            subprocess.run(
                [sys.executable, "-B", "-S", "-m", "ags", "init", "game"],
                cwd=archive, check=True, capture_output=True, timeout=30,
            )
            extra = archive / "core/rules/studio.md"
            extra.write_bytes(b"# Studio rules\n")
            game = archive / "game"
            result = subprocess.run(
                [sys.executable, "-I", "-B", ".ags/cli.py", "sync", ".", "--core", "../core"],
                cwd=game, capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((game / ".ags/rules/studio.md").read_bytes(), extra.read_bytes())
