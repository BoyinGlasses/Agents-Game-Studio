"""Regression tests for sync failures and offline engine selection."""

from __future__ import annotations

import os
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
