"""Focused regression tests for ags.doctor hook registration checks."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from ags.doctor import _check_hook_registration, run_doctor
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


if __name__ == "__main__":
    unittest.main()
