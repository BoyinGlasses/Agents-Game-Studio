"""Focused regression tests for ags.doctor hook registration checks."""

from __future__ import annotations

import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ags.doctor import _check_hook_registration, _is_python_executable, _probe_mcp, run_doctor
from ags.init_cmd import run_init


class TestDoctorUserPromptSubmitRegistration(unittest.TestCase):
    """Ensure doctor enforces UserPromptSubmit on claude, codex, and opencode (not antigravity)."""

    def test_fresh_init_passes_doctor_for_all_harnesses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_init(target=str(root), engine="godot", harnesses=["claude", "codex", "opencode", "antigravity"])
            rep = run_doctor(root)
            self.assertTrue(rep["ok"], rep["errors"])
            for harness in ("claude", "codex", "opencode", "antigravity"):
                with self.subTest(harness=harness):
                    self.assertIsNone(_check_hook_registration(root, harness))

    def test_missing_user_prompt_submit_fails_on_claude_codex_and_opencode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_init(target=str(root), engine="godot", harnesses=["claude", "codex", "opencode", "antigravity"])

            # Simulate upgraded 4.4.x repos with preserved local edits missing UserPromptSubmit
            claude_cfg = root / ".claude" / "settings.json"
            data = json.loads(claude_cfg.read_text(encoding="utf-8"))
            data["hooks"].pop("UserPromptSubmit", None)
            claude_cfg.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

            codex_cfg = root / ".codex" / "hooks.json"
            cdata = json.loads(codex_cfg.read_text(encoding="utf-8"))
            cdata["hooks"].pop("UserPromptSubmit", None)
            codex_cfg.write_text(json.dumps(cdata, indent=2) + "\n", encoding="utf-8")

            oc_plugin = root / ".opencode" / "plugins" / "ags-hooks.ts"
            oc_plugin.write_text(
                oc_plugin.read_text(encoding="utf-8").replace("UserPromptSubmit", "LegacyEvent"),
                encoding="utf-8",
            )

            for harness in ("claude", "codex", "opencode"):
                with self.subTest(harness=harness):
                    issue = _check_hook_registration(root, harness)
                    self.assertIsNotNone(issue)
                    self.assertIn("UserPromptSubmit", issue or "")

            # Antigravity does not register UserPromptSubmit in .agents/hooks.json
            self.assertIsNone(_check_hook_registration(root, "antigravity"))

            rep = run_doctor(root)
            self.assertFalse(rep["ok"])
            joined = "\n".join(rep["errors"])
            for harness in ("claude", "codex", "opencode"):
                self.assertIn(f"{harness}: missing AGS hook registration for UserPromptSubmit", joined)

    def test_opencode_missing_precompact_fails_doctor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_init(target=str(root), engine="godot", harnesses=["opencode"])
            oc_plugin = root / ".opencode" / "plugins" / "ags-hooks.ts"
            oc_plugin.write_text(
                oc_plugin.read_text(encoding="utf-8").replace("PreCompact", "LegacyCompact"),
                encoding="utf-8",
            )
            issue = _check_hook_registration(root, "opencode")
            self.assertIsNotNone(issue)
            self.assertIn("PreCompact", issue or "")
            rep = run_doctor(root)
            self.assertFalse(rep["ok"])
            self.assertTrue(any("PreCompact" in err for err in rep["errors"]), rep["errors"])

    def test_probe_mcp_allows_valid_absolute_python_and_rejects_arbitrary_executables(self) -> None:
        real_py = sys.executable
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_init(target=str(root), engine="godot", harnesses=["claude"], enable_mcp=True)

            # 1) Real absolute Python executable succeeds even when sys.executable string differs
            with mock.patch("ags.doctor.sys.executable", str(root / "other-venv" / "python.exe")):
                self.assertTrue(_is_python_executable(real_py))
                reachable, ready = _probe_mcp(root, (real_py, ".ags/cli.py", "mcp"), ".")
                self.assertEqual((reachable, ready), (True, True))

            # 2) Valid existing absolute python3.12 binary matches; non-python / relative / missing fail
            fake_dir = root / "bin"
            fake_dir.mkdir()
            fake_py = fake_dir / ("python3.12.exe" if sys.platform == "win32" else "python3.12")
            fake_py.write_bytes(b"")
            fake_evil = fake_dir / ("evil.exe" if sys.platform == "win32" else "sh")
            fake_evil.write_bytes(b"")
            fake_py_dir = fake_dir / "python3"
            fake_py_dir.mkdir()
            if sys.platform != "win32":
                os.chmod(fake_py, stat.S_IRWXU)
                os.chmod(fake_evil, stat.S_IRWXU)

            self.assertTrue(_is_python_executable(str(fake_py)))
            for bad in (
                "",
                str(fake_evil),
                str(fake_py_dir),
                str(fake_dir / "missing_python3"),
                "./python",
                "bin/python3",
                "bash",
                "cmd.exe",
            ):
                with self.subTest(bad=bad):
                    self.assertFalse(_is_python_executable(bad))
                    self.assertEqual(_probe_mcp(root, (bad, ".ags/cli.py", "mcp"), "."), (False, False))


if __name__ == "__main__":
    unittest.main()
