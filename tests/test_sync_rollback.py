"""Regression tests for sync failures and offline engine selection."""

from __future__ import annotations

import json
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
from ags.init_cmd import run_init, run_sync

_CACHED_BUNDLE_BYTES: bytes | None = None
_CACHED_INVENTORY: frozenset[str] | None = None


def _install_immutable_bundle_cache(cls: type[unittest.TestCase]) -> None:
    """Cache immutable standalone CLI bytes and core inventory across non-mutating tests."""
    global _CACHED_BUNDLE_BYTES, _CACHED_INVENTORY
    if _CACHED_INVENTORY is None:
        _CACHED_INVENTORY = frozenset(_common._core_inventory())
    if _CACHED_BUNDLE_BYTES is None:
        with tempfile.TemporaryDirectory() as td:
            cli = Path(td) / "cli.py"
            _common.bundle_standalone_cli(cli)
            _CACHED_BUNDLE_BYTES = cli.read_bytes()

    inv = _CACHED_INVENTORY
    cli_bytes = _CACHED_BUNDLE_BYTES

    def _fast_bundle(dest_cli: Path) -> None:
        dest_cli.parent.mkdir(parents=True, exist_ok=True)
        dest_cli.write_bytes(cli_bytes)

    for target, replacement in (
        ((_common, "_core_inventory"), lambda: set(inv)),
        ((_common, "bundle_standalone_cli"), _fast_bundle),
        ((init_cmd, "bundle_standalone_cli"), _fast_bundle),
    ):
        patcher = patch.object(target[0], target[1], replacement)
        patcher.start()
        cls.addClassCleanup(patcher.stop)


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
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        _install_immutable_bundle_cache(cls)

    def assert_unchanged(self, root: Path, before: dict[str, bytes | None]) -> None:
        after = _snapshot(root)
        self.assertEqual(sorted(after.keys() ^ before.keys()), [])
        self.assertEqual([rel for rel in before if after[rel] != before[rel]], [])

    def test_staging_cannot_overwrite_new_edits_or_delete_changed_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = shutil.copytree(Path(__file__).resolve().parents[1] / "core", Path(tmp) / "core")
            (source / "rules/AGENTS.md").write_bytes(b"Updated stock instructions\n")
            for rel, force in (
                ("AGENTS.md", False), (".ags/roles/godot-specialist.md", False),
                (".ags/roles/unity-specialist.md", False), (".ags/cli.py", False),
                ("project.yaml", True), ("project.local.yaml", False), (".ags/manifest.json", False),
                (".codex/agents/godot-specialist.toml", True), (".mcp.json", True),
            ):
                with self.subTest(rel=rel), tempfile.TemporaryDirectory() as game:
                    root = Path(game).resolve()
                    run_init(root, engine="godot", harnesses="codex,claude", enable_mcp=True)
                    before = _snapshot(root)
                    edit = b"# Saved during adapter staging\r\n"

                    def save_during_staging(*args, **kwargs):
                        (root / rel).write_bytes(edit)
                        return init_cmd.apply_codex(*args, **kwargs)

                    with patch.dict(init_cmd._ADAPTERS, codex=save_during_staging):
                        with self.assertRaisesRegex(ValueError, "changed during sync") as caught:
                            run_sync(root, engine="unity", core_dir=source, enable_mcp=False, force=force)
                    self.assertIn(Path(rel).name, str(caught.exception))
                    self.assert_unchanged(root, before | {rel: edit})

    def test_implicit_config_and_manifest_drift_before_assembly_abort_sync(self) -> None:
        for rel in ("project.yaml", "project.local.yaml", ".ags/manifest.json"):
            with self.subTest(rel=rel), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                run_init(root, engine="godot")
                (root / "project.local.yaml").write_bytes(b"mcp: {enabled: true}\n")
                before = _snapshot(root)
                find_core = init_cmd.find_core_dir

                def remove_input(core_dir):
                    (root / rel).unlink()
                    return find_core(core_dir)

                with patch.object(init_cmd, "find_core_dir", remove_input):
                    with self.assertRaisesRegex(ValueError, "changed during sync"):
                        run_sync(root)
                del before[rel]
                self.assert_unchanged(root, before)

    def test_late_save_before_adapter_write_or_stale_delete_aborts_and_rolls_back(self) -> None:
        for rel in (".codex/config.toml", ".codex/agents/godot-specialist.toml", ".ags/manifest.json"):
            with self.subTest(rel=rel), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                run_init(root, engine="godot", harnesses="codex")
                before = _snapshot(root)
                replace = os.replace
                edit = b"# Saved during apply\r\n"

                def save_after_config(src, dst):
                    replace(src, dst)
                    if Path(dst) == root / "project.yaml":
                        (root / rel).write_bytes(edit)

                with patch("os.replace", save_after_config), self.assertRaisesRegex(ValueError, "changed during sync"):
                    run_sync(root, engine="unity")
                self.assert_unchanged(root, before | {rel: edit})

    def test_rollback_keeps_edits_to_files_sync_created_replaced_or_removed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            run_init(root, engine="godot", harnesses="codex,claude", enable_mcp=True)
            before = _snapshot(root)
            replace = os.replace
            edits = {rel: b"Saved before rollback\r\n" for rel in (
                "project.yaml", "docs/engine-reference/unity/VERSION.md", ".ags/roles/godot-specialist.md",
                ".codex/agents/godot-specialist.toml", ".mcp.json",
            )}

            def fail_after_saves(src, dst):
                if Path(dst) == root / ".ags/manifest.json":
                    for rel, edit in edits.items():
                        (root / rel).write_bytes(edit)
                    raise PermissionError("manifest locked")
                return replace(src, dst)

            with patch("os.replace", fail_after_saves), self.assertRaisesRegex(PermissionError, "manifest locked"):
                run_sync(root, engine="unity", enable_mcp=False)
            self.assert_unchanged(root, before | edits | {"docs/engine-reference/unity": None})

    def test_saves_during_temp_file_writes_survive_apply_and_rollback(self) -> None:
        for save_on in (1, 2):
            with self.subTest(save_on=save_on), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                run_init(root, engine="godot", harnesses="codex")
                before = _snapshot(root)
                edit = b"# Saved while preparing replacement\r\n"
                mkstemp = tempfile.mkstemp
                writes = 0

                def save_before_replace(*args, **kwargs):
                    nonlocal writes
                    if kwargs.get("prefix") == ".project.yaml." and Path(kwargs["dir"]) == root:
                        writes += 1
                        if writes == save_on:
                            (root / "project.yaml").write_bytes(edit)
                    return mkstemp(*args, **kwargs)

                error = ValueError if save_on == 1 else PermissionError
                with patch("tempfile.mkstemp", save_before_replace), _fail_replace(root / ".ags/manifest.json"):
                    with self.assertRaises(error):
                        run_sync(root, engine="unity")
                self.assert_unchanged(root, before | {"project.yaml": edit})

    def test_new_local_config_during_manifest_write_invalidates_sync(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            run_init(root, engine="godot", harnesses="codex")
            before = _snapshot(root)
            edit = b"mcp: {enabled: true}\n"
            mkstemp = tempfile.mkstemp

            def save_local(*args, **kwargs):
                if kwargs.get("prefix") == ".manifest.json." and Path(kwargs["dir"]) == root / ".ags":
                    (root / "project.local.yaml").write_bytes(edit)
                return mkstemp(*args, **kwargs)

            with patch("tempfile.mkstemp", save_local), self.assertRaisesRegex(ValueError, "project.local.yaml"):
                run_sync(root, engine="unity")
            self.assert_unchanged(root, before | {"project.local.yaml": edit})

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
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        _install_immutable_bundle_cache(cls)

    def test_bundled_sync_allows_removing_preserved_roles_only_from_inactive_packs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_init(root, engine="godot", harnesses="codex", genres="rhythm")
            old_roles = [root / ".ags/roles" / name for name in ("godot-specialist.md", "godot-shader-specialist.md")]
            for path in old_roles:
                path.write_bytes(path.read_bytes() + b"\nTeam notes\n")
            # An override present before the switch is required by Unity but has no managed hash.
            override = root / ".ags/roles/unity-ui-specialist.md"
            source = Path(__file__).resolve().parents[1] / "core/agents/engines/unity" / override.name
            override.write_bytes(source.read_bytes() + b"\nTeam notes\n")
            switched = run_sync(root, engine="unity")
            self.assertIn(override.relative_to(root).as_posix(), switched["preserved_local_edits"])
            for path in old_roles:
                self.assertIn(path.relative_to(root).as_posix(), switched["preserved_local_edits"])
                path.unlink()

            def offline_sync():
                return subprocess.run(
                    [sys.executable, "-I", "-B", ".ags/cli.py", "sync", "."], cwd=root,
                    env=dict(os.environ, HOME=tmp, USERPROFILE=tmp), capture_output=True,
                    text=True, encoding="utf-8", timeout=60,
                )

            result = offline_sync()
            self.assertEqual(result.returncode, 0, result.stderr)
            offline = json.loads(result.stdout)
            self.assertEqual(offline["mode"], "offline")
            self.assertEqual(offline["engine"], "unity")
            self.assertEqual(offline["roles_count"], switched["roles_count"])
            self.assertFalse(any(p.exists() for p in old_roles))
            self.assertNotIn(b"godot-", (root / ".codex/config.toml").read_bytes())

            for rel in (
                ".ags/roles/unity-specialist.md", ".ags/roles/unity-ui-specialist.md", ".ags/roles/scout.md",
                ".ags/roles/accessibility-specialist.md", ".ags/rules/engine-code.md", ".ags/genres/rhythm.md",
                "docs/engine-reference/unity/VERSION.md",
            ):
                with self.subTest(rel=rel):
                    path = root / rel
                    original = path.read_bytes()
                    path.unlink()
                    before = _snapshot(root)
                    result = offline_sync()
                    self.assertEqual(result.returncode, 2, result.stdout)
                    self.assertIn("--core", result.stderr)
                    self.assertEqual(_snapshot(root), before)
                    path.write_bytes(original)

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
            specialist = root / ".ags/roles/godot-specialist.md"
            specialist.write_bytes(specialist.read_bytes().replace(b"engine: godot", b"engine: unity"))
            before = _snapshot(root)
            with patch.object(init_cmd, "find_core_dir", side_effect=FileNotFoundError):
                with self.assertRaisesRegex(FileNotFoundError, "--core"):
                    run_sync(root)
            self.assertEqual(_snapshot(root), before)

            for role in (root / ".ags/roles").glob("godot-*.md"):
                role.write_bytes(role.read_bytes().replace(b"engine: godot", b"engine: unity"))
            before = _snapshot(root)
            with patch.object(init_cmd, "find_core_dir", side_effect=FileNotFoundError):
                with self.assertRaisesRegex(FileNotFoundError, "--core"):
                    run_sync(root)
            self.assertEqual(_snapshot(root), before)
