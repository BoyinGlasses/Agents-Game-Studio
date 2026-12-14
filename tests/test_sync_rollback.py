"""Regression tests for sync failures and offline engine selection."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ags import init_cmd
from ags.init_cmd import run_init, run_sync


def _snapshot(root: Path) -> dict[str, bytes | None]:
    return {
        p.relative_to(root).as_posix(): p.read_bytes() if p.is_file() else None
        for p in root.rglob("*")
    }


def _fail_replace(path: Path, error: type[Exception] = PermissionError):
    replace = os.replace

    def checked_replace(src, dst):
        if Path(dst) == path:
            raise error(f"failed to replace {path.name}")
        return replace(src, dst)

    return patch("os.replace", checked_replace)


class TestSyncRollback(unittest.TestCase):
    def assert_unchanged(self, root: Path, before: dict[str, bytes | None]) -> None:
        after = _snapshot(root)
        self.assertEqual(sorted(after.keys() ^ before.keys()), [])
        self.assertEqual([rel for rel in before if after[rel] != before[rel]], [])

    def test_failed_switch_restores_mounts_config_and_adapters(self) -> None:
        for locked in ("project.yaml", ".codex/config.toml", ".mcp.json", ".ags/manifest.json"):
            with self.subTest(locked=locked), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                run_init(root, engine="godot", harnesses="codex,claude", genres="rhythm", enable_mcp=True)
                (root / ".ags/cli.py").write_bytes(b"# previous bundle\r\n")
                (root / ".mcp.json").write_bytes(b'{"mcpServers":{"ags-studio":{},"local":{}}}\r\n')
                (root / "AGENTS.md").write_bytes(b"Team edits\r\n")
                before = _snapshot(root)

                with _fail_replace(root / locked), self.assertRaisesRegex(PermissionError, "failed to replace"):
                    run_sync(
                        root, engine="none", genres="shooter", enable_mcp=False,
                        force=locked == ".ags/manifest.json",
                    )
                self.assert_unchanged(root, before)

    def test_late_validation_failure_rolls_back_stale_agents_and_new_pack(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            run_init(root, engine="godot", harnesses="all")
            before = _snapshot(root)
            with _fail_replace(root / ".ags/manifest.json", ValueError), self.assertRaisesRegex(ValueError, "failed to replace"):
                run_sync(root, engine="unity", enable_mcp=True)
            self.assert_unchanged(root, before)

    def test_invalid_config_and_failed_adapter_staging_leave_mounts_intact(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_init(root, engine="godot", harnesses="codex")
            before = _snapshot(root)

            def fail_adapter(*args, **kwargs):
                raise ValueError("invalid adapter")

            with patch.dict(init_cmd._ADAPTERS, codex=fail_adapter), self.assertRaisesRegex(ValueError, "invalid adapter"):
                run_sync(root, engine="unity")
            self.assert_unchanged(root, before)

            (root / "project.yaml").write_bytes(b"engine: {name: Godot}\n# invalid byte \xff\n")
            before = _snapshot(root)
            with self.assertRaises(UnicodeDecodeError):
                run_sync(root, engine="none")
            self.assert_unchanged(root, before)

    def test_failed_first_sync_removes_only_new_files_and_directories(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / ".agents").mkdir()
            (root / "AGENTS.md").write_bytes(b"Team instructions\r\n")
            before = _snapshot(root)
            with _fail_replace(root / ".ags/manifest.json"), self.assertRaisesRegex(PermissionError, "failed to replace"):
                run_sync(root, engine="unity", harnesses="codex")
            self.assert_unchanged(root, before)

    def test_offline_failure_restores_previous_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            run_init(root, engine="godot", harnesses="codex", enable_mcp=False)
            (root / ".ags/cli.py").write_bytes(b"# previous bundle\r\n")
            before = _snapshot(root)
            with patch.object(init_cmd, "find_core_dir", side_effect=FileNotFoundError):
                with _fail_replace(root / ".codex/config.toml"), self.assertRaisesRegex(PermissionError, "failed to replace"):
                    run_sync(root, enable_mcp=True)
            self.assert_unchanged(root, before)


class TestOfflineEngineSelection(unittest.TestCase):
    def test_bundled_sync_keeps_edited_old_mount_but_only_emits_selected_pack(self) -> None:
        for engine in ("none", "unity", "roblox", "defold"):
            with self.subTest(engine=engine), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                run_init(root, engine="godot", harnesses="all")
                old_mount = root / ".ags/roles/godot-specialist.md"
                edited = old_mount.read_bytes() + b"\r\nTeam notes\r\n"
                old_mount.write_bytes(edited)
                switched = run_sync(root, engine=engine)
                self.assertIn(".ags/roles/godot-specialist.md", switched["preserved_local_edits"])
                adapters = (".codex/agents", ".claude/agents", ".opencode/agents", ".agents/agents")
                expected = {d: {p.name for p in (root / d).iterdir()} for d in adapters}
                self.assertNotIn("godot-specialist.toml", expected[".codex/agents"])

                env = dict(os.environ, HOME=tmp, USERPROFILE=tmp)
                env.pop("PYTHONPATH", None)
                result = subprocess.run(
                    [sys.executable, "-B", ".ags/cli.py", "sync", "."], cwd=root, env=env,
                    capture_output=True, text=True, encoding="utf-8", timeout=60,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                offline = json.loads(result.stdout)
                self.assertEqual(offline["mode"], "offline")
                self.assertEqual(offline["engine"], engine)
                self.assertEqual(old_mount.read_bytes(), edited)
                self.assertEqual(offline["roles_count"], switched["roles_count"])
                for directory, names in expected.items():
                    self.assertSetEqual({p.name for p in (root / directory).iterdir()}, names)
                self.assertNotIn(b"godot-specialist", (root / ".codex/config.toml").read_bytes())
                self.assertNotIn("godot-specialist", json.loads((root / "opencode.json").read_bytes())["agent"])

    def test_stale_engine_roles_cannot_satisfy_offline_pack_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_init(root, engine="godot", harnesses="codex")
            for role in (root / ".ags/roles").glob("godot-*.md"):
                role.write_bytes(role.read_bytes().replace(b"engine: godot", b"engine: unity"))
            before = _snapshot(root)
            with patch.object(init_cmd, "find_core_dir", side_effect=FileNotFoundError):
                with self.assertRaisesRegex(FileNotFoundError, "--core"):
                    run_sync(root)
            self.assertEqual(_snapshot(root), before)
