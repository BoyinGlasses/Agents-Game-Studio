"""Unit tests for ags.hooks across all 5 unified hooks and 4 harness schemas."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ags.checks import rotate_session_state, verify_project
from ags.hooks import hook_story_gate, run_hook_cli
from tests.test_story_review import review_record


def _setup_game_project(root: Path) -> None:
    (root / "project.yaml").write_text(
        "schema_version: 1\n"
        "project:\n"
        "  name: Starlight\n"
        "  stage: Production\n"
        "engine:\n"
        "  name: Godot\n"
        "  version: '4.3'\n"
        "modes:\n"
        "  rigor: standard\n",
        encoding="utf-8",
    )
    (root / "src").mkdir(exist_ok=True)
    (root / "src" / "main.gd").write_text("extends Node\n", encoding="utf-8")


class TestHooksUnified(unittest.TestCase):
    """Test all 5 hooks across codex, antigravity, opencode, and claude schemas."""

    def test_noop_outside_game_project(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for harness in ("codex", "antigravity", "opencode", "claude"):
                for event in ("session_start", "pre_command", "post_edit", "story_gate", "checkpoint_sync"):
                    rc, out, err = run_hook_cli(harness, event, "{}", root=root)
                    self.assertEqual(rc, 0, (harness, event, err))
                    self.assertEqual(err, "")
                    if harness == "antigravity":
                        if event == "pre_command":
                            self.assertEqual(json.loads(out), {"decision": "allow"})
                        elif event == "checkpoint_sync":
                            self.assertEqual(json.loads(out), {"decision": ""})
                        else:
                            self.assertEqual(json.loads(out), {})
                    elif harness == "opencode":
                        data = json.loads(out)
                        self.assertTrue(data["allow"])
                        self.assertTrue(data["noop"])
                    else:
                        self.assertEqual(out, "")

    def test_session_start_compass_under_12_lines_all_harnesses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_game_project(root)
            state_dir = root / "production" / "session-state"
            state_dir.mkdir(parents=True)
            (state_dir / "active.md").write_text(
                "<!-- STATUS -->\n"
                "Epic: Combat\n"
                "Task: S-01\n"
                "<!-- /STATUS -->\n"
                "<!-- CHECKPOINT -->\n"
                "Next: Run verify\n"
                "<!-- /CHECKPOINT -->\n"
                + ("History line\n" * 210),
                encoding="utf-8",
            )

            # Codex (snake_case)
            rc, out, err = run_hook_cli("codex", "session_start", json.dumps({"cwd": str(root)}))
            self.assertEqual(rc, 0, err)
            codex_msg = json.loads(out)["hookSpecificOutput"]["additionalContext"]
            self.assertLessEqual(len(codex_msg.splitlines()), 12)
            self.assertIn("[AGS Compass] Starlight", codex_msg)
            self.assertIn("Godot 4.3", codex_msg)

            # Antigravity (camelCase)
            rc, out, _ = run_hook_cli("antigravity", "SessionStart", json.dumps({"workspacePath": str(root)}))
            self.assertEqual(rc, 0)
            ag_msg = json.loads(out)["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertLessEqual(len(ag_msg.splitlines()), 12)
            self.assertIn("[AGS Compass] Starlight", ag_msg)

            # OpenCode
            rc, out, _ = run_hook_cli("opencode", "session_start", json.dumps({"directory": str(root)}))
            self.assertEqual(rc, 0)
            oc_data = json.loads(out)
            self.assertTrue(oc_data["allow"])
            self.assertIn("[AGS Compass] Starlight", oc_data["additionalContext"])

            # Claude
            rc, out, _ = run_hook_cli("claude", "session_start", "{}", root=root)
            self.assertEqual(rc, 0)
            self.assertLessEqual(len(out.strip().splitlines()), 12)
            self.assertIn("[AGS Compass] Starlight", out)

    def test_session_hooks_read_real_checkpoint_after_rotation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_game_project(root)
            active = root / "production/session-state/active.md"
            active.parent.mkdir(parents=True)
            active.write_text(
                "The marker `<!-- /CHECKPOINT -->` ends the checkpoint.\n"
                "<!-- STATUS -->\nTask: S-12\n<!-- /STATUS -->\n"
                "<!-- CHECKPOINT -->\nNext: Test jump\n<!-- /CHECKPOINT -->\n"
                + "History line\n" * 241,
                encoding="utf-8",
            )
            self.assertEqual(rotate_session_state(root=root).returncode, 0)
            for event in ("session_start", "PreCompact"):
                rc, out, err = run_hook_cli("codex", event, "{}", root=root)
                self.assertEqual(rc, 0, err)
                self.assertIn("Task: S-12", out)
                self.assertIn("Next: Test jump", out)
                self.assertNotIn("History line", out)

    def test_post_edit_asset_json_and_naming_across_harnesses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_game_project(root)
            data_dir = root / "assets" / "data"
            data_dir.mkdir(parents=True)
            bad_json = data_dir / "BadData.json"
            bad_json.write_text("{broken", encoding="utf-8")

            # Codex apply_patch
            codex_in = json.dumps({
                "tool_name": "apply_patch",
                "tool_input": {"command": "*** Begin Patch\n*** Add File: assets/data/BadData.json\n+{broken\n*** End Patch"},
            })
            rc, out, _ = run_hook_cli("codex", "post_edit", codex_in, root=root)
            self.assertEqual(rc, 0)
            codex_json = json.loads(out)
            self.assertEqual(codex_json["decision"], "block")
            self.assertIn("not valid JSON", codex_json["reason"])
            self.assertNotIn("NAMING:", codex_json["reason"])

            # Antigravity PreToolUse catches invalid JSON BEFORE write (PostToolUse returns {})
            ag_in = json.dumps({
                "toolCall": {
                    "name": "write_file",
                    "args": {"TargetFile": str(bad_json), "CodeContent": "{broken"},
                }
            })
            rc, out, _ = run_hook_cli("antigravity", "PreToolUse", ag_in, root=root)
            self.assertEqual(rc, 0)
            ag_pre = json.loads(out)
            self.assertEqual(ag_pre["decision"], "deny")
            self.assertIn("not valid JSON", ag_pre["reason"])

            rc, out, _ = run_hook_cli("antigravity", "PostToolUse", ag_in, root=root)
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(out), {})

            # Engine-aware Godot 3 syntax check fires on post_edit AND PreToolUse write_file
            legacy_gd = root / "src" / "legacy.gd"
            legacy_gd.write_text("extends Node\nexport var speed = 5\n", encoding="utf-8")
            gd_in = json.dumps({
                "toolCall": {
                    "name": "write_file",
                    "args": {"TargetFile": str(legacy_gd), "CodeContent": "extends Node\nexport var speed = 5\n"},
                }
            })
            rc, out, _ = run_hook_cli("antigravity", "PreToolUse", gd_in, root=root)
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(out)["decision"], "deny")
            self.assertIn("legacy Godot 3", json.loads(out)["reason"])

            rc, _, err = run_hook_cli("claude", "post_edit", json.dumps({"tool_name": "Write", "tool_input": {"file_path": "src/legacy.gd"}}), root=root)
            self.assertEqual(rc, 2)
            self.assertIn("legacy Godot 3", err)

            # OpenCode
            oc_in = json.dumps({
                "tool": "edit",
                "input": {"filePath": "assets/data/BadData.json"},
            })
            rc, out, _ = run_hook_cli("opencode", "post_edit", oc_in, root=root)
            self.assertEqual(rc, 0)
            oc_json = json.loads(out)
            self.assertFalse(oc_json["allow"])
            self.assertTrue(oc_json["blocked"])

            # Claude exit code 2
            cl_in = json.dumps({
                "tool_name": "Write",
                "tool_input": {"file_path": "assets\\data\\BadData.json"},
            })
            rc, _, err = run_hook_cli("claude", "post_edit", cl_in, root=root)
            self.assertEqual(rc, 2)
            self.assertIn("not valid JSON", err)

    def test_pre_command_block_and_allow_across_harnesses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_game_project(root)

            # Tampering with receipt.json blocked
            tamper_cmd = "echo '{}' > .ags/state/receipt.json"
            payloads = {
                "codex": {"tool_name": "exec_command", "tool_input": {"cmd": tamper_cmd}},
                "antigravity": {"toolCall": {"name": "run_command", "args": {"CommandLine": tamper_cmd}}},
                "opencode": {"tool": "bash", "input": {"command": tamper_cmd}},
                "claude": {"tool_name": "Bash", "tool_input": {"command": tamper_cmd}},
            }
            for harness, payload in payloads.items():
                rc, out, err = run_hook_cli(harness, "pre_command", json.dumps(payload), root=root)
                if harness == "claude":
                    self.assertEqual(rc, 2)
                    self.assertIn("BLOCKED:", err)
                elif harness == "codex":
                    self.assertEqual(rc, 0)
                    self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "deny")
                elif harness == "antigravity":
                    self.assertEqual(rc, 0)
                    self.assertEqual(json.loads(out)["decision"], "deny")
                elif harness == "opencode":
                    self.assertEqual(rc, 0)
                    self.assertFalse(json.loads(out)["allow"])

            # Safe command allowed
            safe_payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git status"}})
            rc, out, err = run_hook_cli("claude", "pre_command", safe_payload, root=root)
            self.assertEqual((rc, out, err), (0, "", ""))

            rc, out, _ = run_hook_cli("antigravity", "PreToolUse", safe_payload, root=root)
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(out)["decision"], "allow")

            # Git commit with staged invalid JSON in assets/data/
            subprocess.run(["git", "init"], cwd=root, check=True, capture_output=True)
            (root / "assets" / "data").mkdir(parents=True)
            (root / "assets" / "data" / "loot.json").write_text("{bad", encoding="utf-8")
            subprocess.run(["git", "add", "assets/data/loot.json"], cwd=root, check=True, capture_output=True)

            commit_in = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git commit -m test"}})
            rc, _, err = run_hook_cli("claude", "pre_command", commit_in, root=root)
            self.assertEqual(rc, 2)
            self.assertIn("not valid JSON", err)

            # Chained `git add <file> && git commit` also blocked even before git add runs
            (root / "assets" / "data" / "chained.json").write_text("{still_bad", encoding="utf-8")
            subprocess.run(["git", "reset", "HEAD", "assets/data/loot.json"], cwd=root, check=False, capture_output=True)
            chained_in = json.dumps({
                "tool_name": "Bash",
                "tool_input": {"command": "git add assets/data/chained.json && git commit -m chained"},
            })
            rc, _, err = run_hook_cli("claude", "pre_command", chained_in, root=root)
            self.assertEqual(rc, 2)
            self.assertIn("chained.json", err)
            self.assertIn("not valid JSON", err)

    def test_story_gate_receipt_enforcement_and_not_verified_rationale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_game_project(root)
            story = root / "production" / "stories" / "S-01.md"
            story.parent.mkdir(parents=True)
            story.write_text("# Story S-01\nStatus: In Progress\n", encoding="utf-8")

            # 1) Block Status: Complete with NO receipt across all 4 harnesses
            harness_payloads = {
                "codex": {
                    "tool_name": "apply_patch",
                    "tool_input": {
                        "command": "*** Begin Patch\n*** Update File: production/stories/S-01.md\n+Status: Complete\n*** End Patch"
                    },
                },
                "antigravity": {
                    "toolCall": {
                        "name": "edit_file",
                        "args": {
                            "TargetFile": str(story),
                            "ReplacementContent": "Status: Complete",
                        },
                    }
                },
                "opencode": {
                    "tool": "edit",
                    "input": {
                        "filePath": "production/stories/S-01.md",
                        "newString": "Status: Complete",
                    },
                },
                "claude": {
                    "tool_name": "Edit",
                    "tool_input": {
                        "file_path": "production/stories/S-01.md",
                        "new_string": "Status: Complete",
                    },
                },
            }
            for harness, payload in harness_payloads.items():
                rc, out, err = run_hook_cli(harness, "pre_command", json.dumps(payload), root=root)
                if harness == "claude":
                    self.assertEqual(rc, 2, harness)
                    self.assertIn("BLOCKED by story_gate", err)
                elif harness == "codex":
                    self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "deny")
                elif harness == "antigravity":
                    self.assertEqual(json.loads(out)["decision"], "deny")
                elif harness == "opencode":
                    self.assertFalse(json.loads(out)["allow"])

            # 2) Generate valid PASS receipt -> allow Status: Complete
            with mock.patch("ags.checks.shutil.which", return_value=None):
                receipt = verify_project(root=root, write_receipt=True)
            self.assertEqual(receipt["verdict"], "PASS")

            for harness, payload in harness_payloads.items():
                rc, out, err = run_hook_cli(harness, "pre_command", json.dumps(payload), root=root)
                if harness == "claude":
                    self.assertEqual((rc, err), (0, ""))
                elif harness == "antigravity":
                    self.assertEqual(json.loads(out)["decision"], "allow")
                elif harness == "opencode":
                    self.assertTrue(json.loads(out)["allow"])
                elif harness == "codex":
                    self.assertEqual(out, "")

            # 3) Modify source file -> receipt becomes stale -> blocked again
            (root / "src" / "main.gd").write_text("extends Node2D\n", encoding="utf-8")
            rc, _, err = run_hook_cli("claude", "story_gate", json.dumps(harness_payloads["claude"]), root=root)
            self.assertEqual(rc, 2)
            self.assertIn("stale", err)

            # 4) Pre-existing template/placeholder NOT VERIFIED in disk text MUST NOT bypass story_gate
            story.write_text(
                "# Story S-01\nStatus: In Progress\nNote: if blocked, mark NOT VERIFIED: reason here.\n",
                encoding="utf-8",
            )
            bypass_attempt = json.dumps({
                "toolCall": {
                    "name": "edit_file",
                    "args": {"Path": str(story), "Replacement": "Status: Complete"},
                }
            })
            rc, out, _ = run_hook_cli("antigravity", "PreToolUse", bypass_attempt, root=root)
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(out)["decision"], "deny")

            # 5) A named gap may cover a missing verification, never a stale or failed receipt.
            rationale_payload = json.dumps({
                "tool_name": "Write",
                "tool_input": {
                    "file_path": "production/stories/S-01.md",
                    "content": "# Story S-01\nStatus: Complete\nVerification: NOT VERIFIED: Godot binary unavailable in CI\n",
                },
            })
            rc, out, err = run_hook_cli("claude", "story_gate", rationale_payload, root=root)
            self.assertEqual(rc, 2)
            self.assertIn("stale", err)
            (root / ".ags/state/receipt.json").unlink()
            rc, out, err = run_hook_cli("claude", "story_gate", rationale_payload, root=root)
            self.assertEqual(rc, 0, err)
            self.assertIn("NOT VERIFIED", out)

            story.write_text("Status: In Progress\n## Completion Notes\nNOT VERIFIED: design-only spike\n", encoding="utf-8")
            removed = json.loads(rationale_payload)
            removed["tool_input"]["content"] = "Status: Complete\n## Completion Notes\n"
            rc, _, _ = run_hook_cli("claude", "PreToolUse", json.dumps(removed), root=root)
            self.assertEqual(rc, 2)

            # 6) EPIC.md is not treated as a story file, and production/ updates do not stale tree_hash
            with mock.patch("ags.checks.shutil.which", return_value=None):
                verify_project(root=root, write_receipt=True)
            (root / "production" / "sprint-status.yaml").write_text("status: in_progress\n", encoding="utf-8")
            epic_file = root / "production" / "epics" / "combat" / "EPIC.md"
            epic_file.parent.mkdir(parents=True, exist_ok=True)
            epic_payload = json.dumps({
                "toolCall": {
                    "name": "write_file",
                    "args": {"TargetFile": str(epic_file), "CodeContent": "# Epic\n- S-01 Status: Complete\n"},
                }
            })
            rc, out, _ = run_hook_cli("antigravity", "PreToolUse", epic_payload, root=root)
            self.assertEqual(json.loads(out)["decision"], "allow")

            # Story closure still succeeds after sprint-status.yaml update because production/ is excluded from tree_hash
            rc, out, _ = run_hook_cli("antigravity", "PreToolUse", json.dumps(harness_payloads["antigravity"]), root=root)
            self.assertEqual(json.loads(out)["decision"], "allow")

            # 7) Direct shell bypass attempting to write Status: Complete into story file is blocked
            shell_bypass = json.dumps({
                "toolCall": {
                    "name": "run_command",
                    "args": {"CommandLine": "echo 'Status: Complete' >> production/stories/S-01.md"},
                }
            })
            rc, out, _ = run_hook_cli("antigravity", "PreToolUse", shell_bypass, root=root)
            self.assertEqual(json.loads(out)["decision"], "deny")

            # 8) Incremental edit_file in Antigravity PreToolUse blocks legacy Godot 3 syntax before disk write
            inc_gd = json.dumps({
                "toolCall": {
                    "name": "edit_file",
                    "args": {
                        "Path": str(root / "src" / "main.gd"),
                        "Target": "extends Node2D",
                        "Replacement": "extends Node2D\nonready var hp = 10",
                    },
                }
            })
            rc, out, _ = run_hook_cli("antigravity", "PreToolUse", inc_gd, root=root)
            self.assertEqual(json.loads(out)["decision"], "deny")
            self.assertIn("legacy Godot 3", json.loads(out)["reason"])

    def test_story_gate_checks_only_visible_completion_before_and_after_write(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_game_project(root)
            path = "production/stories/story-hud.md"
            story = root / path
            story.parent.mkdir(parents=True)
            wrapped = "- **Status**:\n  `Complete`\n"
            for content, expected in (
                (wrapped, 2),
                ("- **Status:**\r\n  **Complete**\r\n", 2),
                ("```html\n<!--\n```\nStatus: Complete\n", 2),
                ("~~~~html\n<!--\n~~~\n~~~~\nStatus: Complete\n", 2),
                ("<!--\n```html\n-->\nStatus: Complete\n", 2),
                ("Status: <!-- template\nvalue -->`Complete`\n", 2),
                ("```markdown\n" + wrapped + "```\nStatus: In Progress\n", 0),
                ("<!--\n" + wrapped + "-->\nStatus: In Progress\n", 0),
                ("<!-- Status: Complete -->\nStatus: In Progress\n", 0),
            ):
                payload = json.dumps({"tool_name": "Write", "tool_input": {"file_path": path, "content": content}})
                for event in ("PreToolUse", "PostToolUse"):
                    with self.subTest(content=content, event=event):
                        saved = content.replace("Complete", "In Progress") if event == "PreToolUse" else content
                        story.write_text(saved, encoding="utf-8", newline="")
                        rc, _, err = run_hook_cli("claude", event, payload, root=root)
                        self.assertEqual(rc, expected, err)
                        if expected == 2:
                            self.assertIn("missing receipt.json", err)
                with self.subTest(content=content, event="missing saved file"):
                    story.unlink()
                    rc, _, err = run_hook_cli("claude", "PostToolUse", payload, root=root)
                    self.assertEqual(rc, expected, err)
                    if expected == 2:
                        self.assertIn("missing saved story", err)

    def _approved_logic_story(self, root: Path) -> tuple[str, str, str]:
        (root / "project.yaml").write_text(
            "schema_version: 3\nproject:\n  stage: Production\nmodes:\n  rigor: standard\n"
            "creative:\n  strict_visual_gate: true\n", encoding="utf-8",
        )
        path = "production/stories/story-hud.md"
        (root / path).parent.mkdir(parents=True)
        receipt = verify_project(root, fast=True)
        self.assertEqual(receipt["verdict"], "PASS")
        record = review_record(path, receipt, gate="LP-CODE-REVIEW")
        current = "Status: In Progress\nType: Logic\nHandoff Class: Technical\n## Test Evidence\nStory Type: Logic\n"
        approved = (current.replace("In Progress", "Complete") + "Story Review: " + json.dumps(record)
                    + "\n## Completion Notes\nAccepted By Game Maker: Yes\n")
        return path, current, approved

    def test_fresh_schema3_requires_receipt_even_with_named_gap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = "production/epics/interface/story-score.md"
            story = root / path
            story.parent.mkdir(parents=True)
            config = root / "project.yaml"
            payload = json.dumps({"tool_name": "Edit", "tool_input": {
                "file_path": path, "old_string": "In Progress", "new_string": "Complete"}})
            for schema in (1, 2, 3):
                config.write_text(
                    f"schema_version: {schema}\nproject:\n  stage: Production\nmodes:\n  rigor: full\n"
                    "creative:\n  strict_visual_gate: true\n", encoding="utf-8",
                )
                for notes in ("NOT VERIFIED: no compiler available", ""):
                    draft = f"Status: In Progress\n## Completion Notes\n{notes}\n"
                    expected = 0 if schema < 3 and notes else 2
                    for event in ("PreToolUse", "PostToolUse"):
                        with self.subTest(schema=schema, notes=notes, event=event):
                            saved = draft if event == "PreToolUse" else draft.replace("In Progress", "Complete")
                            story.write_text(saved, encoding="utf-8")
                            rc, out, err = run_hook_cli("claude", event, payload, root=root)
                            self.assertEqual(rc, expected, out + err)
                            if expected == 2:
                                self.assertIn("missing receipt.json", err)

    def test_unstaged_schema3_requires_receipt_classification_and_review(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = "production/stories/story-score.md"
            story = root / path
            story.parent.mkdir(parents=True)
            config = root / "project.yaml"
            command = json.dumps(f'"{Path(sys.executable).as_posix()}" -B -c "assert 2 + 2 == 4"')
            edit = json.dumps({"tool_name": "Edit", "tool_input": {
                "file_path": path, "old_string": "In Progress", "new_string": "Complete",
            }})
            for schema in (1, 2, 3):
                config.write_text(
                    f"schema_version: {schema}\nmodes:\n  rigor: full\ncommands:\n  test: {command}\n",
                    encoding="utf-8",
                )
                (root / ".ags/state/receipt.json").unlink(missing_ok=True)
                for event in ("PreToolUse", "PostToolUse"):
                    with self.subTest(schema=schema, event=event, receipt="missing"):
                        content = "Status: In Progress\n## Completion Notes\nNOT VERIFIED: no compiler available\n"
                        story.write_text(content if event == "PreToolUse" else content.replace("In Progress", "Complete"), encoding="utf-8")
                        rc, _, err = run_hook_cli("claude", event, edit, root=root)
                        self.assertEqual(rc, 2 if schema == 3 else 0, err)
                        if schema == 3:
                            self.assertIn("missing receipt.json", err)
                receipt = verify_project(root)
                self.assertEqual((receipt["verdict"], receipt["verification_tier"]), ("PASS", "FULL"), receipt)
                classified = "Type: Logic\nHandoff Class: Technical\n## Test Evidence\n"
                reviewed = classified + "Story Review: " + json.dumps(review_record(path, receipt, gate="LP-CODE-REVIEW"))
                for notes, expected, reason in (
                    ("", 2 if schema == 3 else 0, "missing or conflicting Type"),
                    (classified, 2, "expected one `Story Review:"),
                    (reviewed, 2, "Accepted By Game Maker"),
                    (reviewed + "\n## Completion Notes\nAccepted By Game Maker: Yes", 0, ""),
                ):
                    for event in ("PreToolUse", "PostToolUse"):
                        with self.subTest(schema=schema, event=event, notes=notes):
                            content = "Status: In Progress\n" + notes
                            story.write_text(content if event == "PreToolUse" else content.replace("In Progress", "Complete"), encoding="utf-8")
                            rc, _, err = run_hook_cli("claude", event, edit, root=root)
                            self.assertEqual(rc, expected, err)
                            if expected:
                                self.assertIn(reason, err)

    def test_technical_completion_requires_explicit_visible_game_maker_acceptance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, current, approved = self._approved_logic_story(root)
            story = root / path
            reviewed = approved.partition("Accepted By Game Maker:")[0]
            self.assertNotIn("game_maker_acceptance", json.loads(reviewed.split("Story Review: ", 1)[1].splitlines()[0]))
            old, new = "Status: In Progress", "Status: Complete"
            edits = {
                "codex": {"tool_name": "apply_patch", "tool_input": {
                    "command": f"*** Begin Patch\n*** Update File: {path}\n@@\n-{old}\n+{new}\n*** End Patch"}},
                "claude": {"tool_name": "Edit", "tool_input": {
                    "file_path": path, "old_string": old, "new_string": new}},
                "opencode": {"tool": "edit", "input": {"filePath": path, "oldString": old, "newString": new}},
                "antigravity": {"toolCall": {"name": "edit_file", "args": {"Path": path, "Target": old, "Replacement": new}}},
            }
            for notes, blocked in (
                ("Accepted By Game Maker: Yes", False),
                ("- **Accepted By Game Maker:**\n  _Yes_", False),
                ("- **Accepted By Game Maker:**\n  `Yes`", False),
                ("Accepted By Game Maker: Accepted", False),
                ("Accepted By Game Maker: Yes\nGame-maker Play: N/A — Technical", False),
                ("Accepted By Game Maker: Yes\nAccepted By Game Maker: N/A", True),
                ("Accepted By Game Maker: Yes\nAccepted By Game Maker: Yes", True),
                ("", True), ("Accepted By Game Maker: No", True),
                ("Accepted By Game Maker: N/A", True), ("Accepted By Game Maker: Pending", True),
                ("Accepted By Game Maker: [name]", True),
                ("Accepted By Game Maker: Yes, pending", True),
                ("Accepted By Game Maker: Yes, pending approval", True),
                ("Example: Accepted By Game Maker: Yes", True),
                ("<!-- Accepted By Game Maker: Yes -->", True),
                ("```md\nAccepted By Game Maker: Yes\n```", True),
                ("## Dependencies\nAccepted By Game Maker: Yes", True),
            ):
                completed = reviewed + notes + "\n"
                write = {"tool_name": "Write", "tool_input": {"file_path": path, "content": completed}}
                for harness, payload in (("claude", write), *edits.items()):
                    draft = current if payload is write else completed.replace(new, old)
                    for event in ("PreToolUse", "PostToolUse"):
                        with self.subTest(notes=notes, harness=harness, write=payload is write, event=event):
                            story.write_text(draft if event == "PreToolUse" else completed, encoding="utf-8")
                            rc, out, err = run_hook_cli(harness, event, json.dumps(payload), root=root)
                            self.assertEqual(rc, 2 if blocked and harness == "claude" else 0, out + err)
                            self.assertEqual("BLOCKED by story_gate" in out + err, blocked, out + err)
            record = review_record(path, verify_project(root, fast=True), gate="LP-CODE-REVIEW", play=True)
            completed = current.replace(old, new) + "Story Review: " + json.dumps(record)
            result = hook_story_gate(root, [(path, completed)], pre_write=True)
            self.assertTrue(result.blocked, result.message)
            self.assertIn("must omit game_maker_acceptance", result.message)
            story.write_text(completed + "\nAccepted By Game Maker: Yes", encoding="utf-8")
            result = hook_story_gate(root, [(path, "")])
            self.assertTrue(result.blocked, result.message)
            self.assertIn("must omit game_maker_acceptance", result.message)

    def test_public_story_gate_path_only_reads_saved_story_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, current, approved = self._approved_logic_story(root)
            story = root / path
            rejected = approved.replace('"verdict": "APPROVE"', '"verdict": "REJECT"')
            for saved, blocked in ((current, False), (approved, False), (rejected, True)):
                story.write_text(saved, encoding="utf-8")
                for options in ({}, {"pre_write": False}, {"tool_input": {"file_path": path}}):
                    with self.subTest(saved=saved, options=options):
                        result = hook_story_gate(root, [(path, "")], **options)
                        self.assertEqual(result.blocked, blocked, result.message)
                        if blocked:
                            self.assertIn("REJECT", result.message)
            for options in (
                {"pre_write": True}, {"tool_input": {"content": ""}},
                {"pre_write": True, "tool_input": {"file_path": path, "content": ""}},
            ):
                with self.subTest(empty_write=options):
                    result = hook_story_gate(root, [(path, "")], **options)
                    self.assertFalse(result.blocked, result.message)
            for saved, proposal, blocked in ((approved, rejected, True), (rejected, approved, False)):
                story.write_text(saved, encoding="utf-8")
                proposed = hook_story_gate(root, [(path, proposal)])
                post_write = hook_story_gate(root, [(path, proposal)], pre_write=False)
                self.assertEqual(proposed.blocked, blocked, proposed.message)
                self.assertEqual(post_write.blocked, not blocked, post_write.message)

    def test_approval_card_path_matches_before_goal_annotation(self) -> None:
        from ags.hooks import evaluate_hook

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, current, approved = self._approved_logic_story(root)
            story = root / path
            active = root / "production/session-state/active.md"
            active.parent.mkdir(parents=True)
            payload = {"tool_name": "Write", "tool_input": {"file_path": path, "content": approved}}
            for documented_path, handoff, blocked in (
                (path + " — Update the score", "Mixed", True),
                (path + " — Update the score", "Technical", False),
                (path + ".backup — Update the score", "Mixed", False),
                ("production/stories/other.md — Follow " + path, "Mixed", False),
            ):
                active.write_text(
                    f"## Approval Extract\nStory: {documented_path}\n**Story Approval**: 2026-12-15\n"
                    f"Handoff Class: {handoff}\nPending decision: None\n", encoding="utf-8",
                )
                story.write_text(current, encoding="utf-8")
                result = evaluate_hook("claude", "PreToolUse", payload, root=root)[0]
                with self.subTest(documented_path=documented_path, handoff=handoff):
                    self.assertEqual(result.blocked, blocked, result.message)
                    if blocked:
                        self.assertIn("story approval drift", result.message)

    def test_quoted_complete_status_still_enforces_review_verdict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, current, approved = self._approved_logic_story(root)
            story = root / path
            quoted_current = current.replace("Status: In Progress", "> **Status**: `In Progress`")
            quoted_complete = approved.replace("Status: Complete", "> **Status**: `Complete`", 1)
            rejected = quoted_complete.replace('"verdict": "APPROVE"', '"verdict": "REJECT"')
            payload = json.dumps({"tool_name": "Write", "tool_input": {"file_path": path, "content": rejected}})
            story.write_text(quoted_current, encoding="utf-8")
            rc, out, err = run_hook_cli("claude", "PreToolUse", payload, root=root)
            self.assertEqual(rc, 2, out + err)
            self.assertIn("REJECT", err)

    def test_story_gate_blocks_conflicting_previous_metadata_on_completion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, current, approved = self._approved_logic_story(root)
            story = root / path
            payload = json.dumps({"tool_name": "Write", "tool_input": {"file_path": path, "content": approved}})
            for previous, expected in (
                (current, 0),
                (current.replace("Type: Logic", "Type: UI", 1), 2),
                (current + "Handoff Class: Mixed\n", 2),
                (current + "<!--\nType: UI\n-->\n```md\nHandoff Class: Mixed\n```\n", 0),
                ("Status: In Progress\nType: [Logic | UI]\nHandoff Class: [Technical | Mixed]\n", 0),
            ):
                with self.subTest(previous=previous):
                    story.write_text(previous, encoding="utf-8")
                    rc, _, err = run_hook_cli("claude", "PreToolUse", payload, root=root)
                    self.assertEqual(rc, expected, err)
                    if expected == 2:
                        self.assertIn("conflicting", err)

    def test_story_gate_distinguishes_clean_review_summary_from_negative_decisions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, current, approved = self._approved_logic_story(root)
            clean = "\nCode Review: No blocking findings"
            reviewed = approved.partition("Accepted By Game Maker:")[0]
            for content, expected in (
                (approved + clean, 0),
                (reviewed + clean + ".\nAccepted By Game Maker: Yes\n", 0),
                (approved + clean + ".\nAccepted By Game Maker: Yes\n", 2),
                (current.replace("In Progress", "Complete") + clean, 2),
                (approved + "\nCode Review: No", 2),
                (approved + "\nCode Review: No approval", 2),
                (approved + clean + " / REJECT", 2),
                (approved + "\nVC-VISUAL-QA: _REJECT_", 2),
                (approved + "\n_Reviewer Decision_: __CONCERNS__", 2),
                (approved + "\nLP-CODE-REVIEW: APPROVE / _REJECT_", 2),
                (approved + "\nCode Review: No concerns / REJECT", 2),
                (approved + "\nCode Review: _No concerns_ / _REJECT_", 2),
                (approved + "\nCode Review: No findings, REJECT", 2),
                (approved + "\nAccepted By Game Maker: _No_", 2),
                (approved + clean + "\nVerdict: REJECT", 2),
                (approved + clean + "\nAccepted By Game Maker: No", 2),
                (approved + "\nCode Review: _No blocking findings_", 0),
                (approved + "\nCode Review: _No concerns_", 0),
                (approved + "\nCode Review: No concerns / No issues / No blockers", 0),
                (approved.replace("APPROVE", "REJECT") + clean, 2),
            ):
                payload = json.dumps({"tool_name": "Write", "tool_input": {"file_path": path, "content": content}})
                for event in ("PreToolUse", "PostToolUse"):
                    with self.subTest(content=content[-85:], event=event):
                        (root / path).write_text(current if event == "PreToolUse" else content, encoding="utf-8")
                        rc, _, err = run_hook_cli("claude", event, payload, root=root)
                        self.assertEqual(rc, expected, err)

    def test_checkpoint_sync_precompact_stop_dedup_and_off(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_game_project(root)
            state_dir = root / "production" / "session-state"
            state_dir.mkdir(parents=True)
            active = state_dir / "active.md"
            active.write_text(
                "<!-- CHECKPOINT -->\nCurrent: S-02\n<!-- /CHECKPOINT -->\n",
                encoding="utf-8",
            )

            # PreCompact emits checkpoint via systemMessage (Codex forbids hookSpecificOutput on PreCompact)
            rc, out, _ = run_hook_cli("codex", "PreCompact", "{}", root=root)
            self.assertEqual(rc, 0)
            pre_obj = json.loads(out)
            self.assertNotIn("hookSpecificOutput", pre_obj)
            self.assertIn("Current: S-02", pre_obj["systemMessage"])
            self.assertTrue((root / "production" / "session-logs" / "compaction-log.txt").is_file())

            # Stop archives once, then deduplicates repeated firing with unchanged active.md
            run_hook_cli("claude", "checkpoint_sync", "{}", root=root)
            log_file = root / "production" / "session-logs" / "session-log.md"
            first_content = log_file.read_text(encoding="utf-8")
            self.assertIn("Current: S-02", first_content)
            run_hook_cli("claude", "checkpoint_sync", "{}", root=root)
            self.assertEqual(log_file.read_text(encoding="utf-8"), first_content)

            # features.session_state: off -> no-op
            (root / "project.local.yaml").write_text("features:\n  session_state: off\n", encoding="utf-8")
            rc, out, _ = run_hook_cli("claude", "PreCompact", "{}", root=root)
            self.assertEqual((rc, out), (0, ""))

    def test_v3_multi_hunk_edits_and_apply_patch_reconstruction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_game_project(root)
            data_file = root / "assets" / "data" / "items.json"
            data_file.parent.mkdir(parents=True)
            data_file.write_text('{\n  "sword": 10,\n  "shield": 20\n}\n', encoding="utf-8")

            # Antigravity multi-hunk Edits where second hunk corrupts JSON
            multi_hunk = json.dumps({
                "toolCall": {
                    "name": "edit_file",
                    "args": {
                        "Path": str(data_file),
                        "Edits": [
                            {"Target": '"sword": 10', "Replacement": '"sword": 15'},
                            {"Target": '"shield": 20', "Replacement": '"shield": }'},
                        ],
                    },
                }
            })
            rc, out, _ = run_hook_cli("antigravity", "PreToolUse", multi_hunk, root=root)
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(out)["decision"], "deny")
            self.assertIn("not valid JSON", json.loads(out)["reason"])

            # Codex apply_patch Update File context-diff reconstruction catching broken JSON
            codex_patch = json.dumps({
                "tool_name": "apply_patch",
                "tool_input": {
                    "command": (
                        "*** Begin Patch\n"
                        "*** Update File: assets/data/items.json\n"
                        "@@\n"
                        ' {\n'
                        '   "sword": 10,\n'
                        '-  "shield": 20\n'
                        '+  "shield": [\n'
                        ' }\n'
                        "*** End Patch"
                    )
                },
            })
            rc, out, _ = run_hook_cli("codex", "PreToolUse", codex_patch, root=root)
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_v3_rigor_full_code_root_guard_exemptions_and_hotfix_lock(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_game_project(root)
            (root / "project.yaml").write_text(
                "schema_version: 2\nengine:\n  name: Godot\n  version: '4.6'\nmodes:\n  rigor: full\n",
                encoding="utf-8",
            )

            # 1) Editing src/ under rigor=full without In Progress story is BLOCKED
            prod_edit = json.dumps({
                "toolCall": {
                    "name": "write_file",
                    "args": {"Path": str(root / "src" / "combat.gd"), "Content": "extends Node\n"},
                }
            })
            rc, out, _ = run_hook_cli("antigravity", "PreToolUse", prod_edit, root=root)
            self.assertEqual(json.loads(out)["decision"], "deny")
            self.assertIn("code_root guard", json.loads(out)["reason"])

            # 2) prototypes/ and tests/ are EXEMPT under rigor=full
            for exempt_rel in ("prototypes/toy.gd", "tests/test_combat.gd"):
                ex_payload = json.dumps({
                    "toolCall": {
                        "name": "write_file",
                        "args": {"Path": str(root / exempt_rel), "Content": "extends Node\n"},
                    }
                })
                rc, out, _ = run_hook_cli("antigravity", "PreToolUse", ex_payload, root=root)
                self.assertEqual(json.loads(out)["decision"], "allow")

            # 3) .ags/state/hotfix.lock unlocks emergency src/ edits
            hotfix = root / ".ags" / "state" / "hotfix.lock"
            hotfix.parent.mkdir(parents=True, exist_ok=True)
            hotfix.write_text("S1 hotfix\n", encoding="utf-8")
            rc, out, _ = run_hook_cli("antigravity", "PreToolUse", prod_edit, root=root)
            self.assertEqual(json.loads(out)["decision"], "allow")

            # 4) Remove hotfix.lock, add In Progress story -> src/ allowed
            hotfix.unlink()
            story = root / "production" / "stories" / "S-01.md"
            story.parent.mkdir(parents=True, exist_ok=True)
            story.write_text("# S-01\nStatus: In Progress\n", encoding="utf-8")
            rc, out, _ = run_hook_cli("antigravity", "PreToolUse", prod_edit, root=root)
            self.assertEqual(json.loads(out)["decision"], "allow")

    def test_v3_two_tier_story_gate_static_only_vs_full_in_rigor_full(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_game_project(root)
            (root / "project.yaml").write_text(
                "schema_version: 2\nengine:\n  name: Godot\n  version: '4.6'\nmodes:\n  rigor: full\n",
                encoding="utf-8",
            )
            story = root / "production" / "stories" / "S-01.md"
            story.parent.mkdir(parents=True)
            story.write_text("# Story S-01\nStatus: In Progress\n", encoding="utf-8")

            # Generate STATIC_ONLY receipt (Godot binary missing)
            with mock.patch("ags.checks.shutil.which", return_value=None):
                receipt = verify_project(root=root, write_receipt=True)
            self.assertEqual(receipt["verdict"], "PASS")
            self.assertEqual(receipt["verification_tier"], "STATIC_ONLY")

            # Under rigor=full, STATIC_ONLY receipt blocks Status: Complete without explicit rationale
            close_payload = json.dumps({
                "tool_name": "Edit",
                "tool_input": {
                    "file_path": "production/stories/S-01.md",
                    "old_string": "Status: In Progress",
                    "new_string": "Status: Complete",
                },
            })
            rc, _, err = run_hook_cli("claude", "PreToolUse", close_payload, root=root)
            self.assertEqual(rc, 2)
            self.assertIn("STATIC_ONLY", err)

            story.write_text("Status: In Progress\n## Completion Notes\nSTATIC_ONLY: CI has no Godot binary\n", encoding="utf-8")
            rc, out, err = run_hook_cli("claude", "PreToolUse", close_payload, root=root)
            self.assertEqual(rc, 0, err)
            self.assertIn("STATIC_ONLY", out)
            story.write_text("# Story S-01\nStatus: In Progress\n", encoding="utf-8")

            # Upgrading receipt to FULL (e.g., commands.test passed) allows Status: Complete
            (root / "project.yaml").write_text(
                "schema_version: 2\nengine:\n  name: Godot\n  version: '4.6'\nmodes:\n  rigor: full\n"
                'commands:\n  test: "python -c \\"raise SystemExit(0)\\""\n',
                encoding="utf-8",
            )
            with mock.patch("ags.checks.shutil.which", return_value=None):
                full_receipt = verify_project(root=root, write_receipt=True)
            self.assertEqual(full_receipt["verification_tier"], "FULL")
            rc, _, err = run_hook_cli("claude", "PreToolUse", close_payload, root=root)
            self.assertEqual((rc, err), (0, ""))

    def test_v3_git_commit_all_lfs_guard_and_one_time_rule_reminder(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_game_project(root)
            subprocess.run(["git", "init"], cwd=root, check=True, capture_output=True)

            # 1) Unstaged >5MB binary + `git add . && git commit -m art` blocked without LFS rule
            tex_dir = root / "assets" / "textures"
            tex_dir.mkdir(parents=True)
            big_psd = tex_dir / "hero.psd"
            big_psd.write_bytes(b"\x00" * (5 * 1024 * 1024 + 64))

            commit_all = json.dumps({
                "tool_name": "Bash",
                "tool_input": {"command": "git add . && git commit -m art"},
            })
            rc, _, err = run_hook_cli("claude", "pre_command", commit_all, root=root)
            self.assertEqual(rc, 2)
            self.assertIn("hero.psd", err)
            self.assertIn("LFS", err)

            # Adding filter=lfs in .gitattributes unblocks the >5MB binary
            (root / ".gitattributes").write_text("*.psd filter=lfs diff=lfs merge=lfs -text\n", encoding="utf-8")
            rc, _, err = run_hook_cli("claude", "pre_command", commit_all, root=root)
            self.assertEqual(rc, 0, err)

            # 2) One-time rule reminder on Codex PreToolUse via .ags/rules/*.md
            rules_dir = root / ".ags" / "rules"
            rules_dir.mkdir(parents=True)
            (rules_dir / "audio-code.md").write_text(
                '---\npaths:\n  - "src/audio/**"\n---\n# Audio Rule\n',
                encoding="utf-8",
            )
            codex_edit = json.dumps({
                "tool_name": "apply_patch",
                "tool_input": {
                    "command": "*** Begin Patch\n*** Add File: src/audio/bus.gd\n+extends Node\n*** End Patch"
                },
            })
            rc, out1, _ = run_hook_cli("codex", "PreToolUse", codex_edit, root=root)
            self.assertEqual(rc, 0)
            self.assertIn("audio-code.md", out1)

            # Second edit in same session deduplicates audio-code.md reminder
            rc, out2, _ = run_hook_cli("codex", "PreToolUse", codex_edit, root=root)
            self.assertEqual(rc, 0)
            self.assertNotIn("audio-code.md", out2)

    def test_v3_apply_patch_move_to_apply_edits_syntax_and_mixed_story_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_game_project(root)
            (root / "project.yaml").write_text(
                "schema_version: 2\nengine:\n  name: Godot\nmodes:\n  rigor: full\n"
                'commands:\n  test: "python -c \\"raise SystemExit(0)\\""\n',
                encoding="utf-8",
            )
            (root / "prototypes").mkdir(exist_ok=True)
            (root / "prototypes" / "spike.gd").write_text("extends Node\n", encoding="utf-8")

            # 1) `*** Move to: src/rogue.gd` from exempt prototypes/ must be blocked by rigor=full code_root guard
            mv_payload = json.dumps({
                "tool_name": "apply_patch",
                "tool_input": {
                    "patch": "*** Update File: prototypes/spike.gd\n*** Move to: src/rogue.gd\n@@\n extends Node\n+var x := 1\n"
                },
            })
            rc, out_mv, _ = run_hook_cli("codex", "PreToolUse", mv_payload, root=root)
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(out_mv)["hookSpecificOutput"]["permissionDecision"], "deny")

            # 2) `mcp_agy-fast_fast_apply_edits` corrupting existing JSON must be blocked pre-write
            items_json = root / "assets" / "data" / "items.json"
            items_json.parent.mkdir(parents=True, exist_ok=True)
            items_json.write_text('{"sword": 10}\n', encoding="utf-8")
            ae_bad_json = json.dumps({
                "tool_name": "mcp_agy-fast_fast_apply_edits",
                "tool_input": {
                    "edits": [{"path": "assets/data/items.json", "hunks": [{"target": "10", "replacement": "BROKEN"}]}]
                },
            })
            rc, out_ae, _ = run_hook_cli("antigravity", "PreToolUse", ae_bad_json, root=root)
            self.assertEqual(json.loads(out_ae)["decision"], "deny")

            # 3) Simultaneous source edit + story `Status: Complete` in one tool call must be blocked (dirties tree_hash)
            s1 = root / "production" / "stories" / "story-01.md"
            s2 = root / "production" / "stories" / "story-02.md"
            s1.parent.mkdir(parents=True, exist_ok=True)
            s1.write_text("# Story 1\nStatus: In Progress\n", encoding="utf-8")
            s2.write_text("# Story 2\nStatus: In Progress\n", encoding="utf-8")
            (root / "src" / "hero.gd").write_text("extends Node\n", encoding="utf-8")
            with mock.patch("ags.checks.shutil.which", return_value=None):
                verify_project(root=root, write_receipt=True)

            mixed_batch = json.dumps({
                "tool_name": "mcp_agy-fast_fast_apply_edits",
                "tool_input": {
                    "edits": [
                        {"path": "src/hero.gd", "hunks": [{"target": "extends Node", "replacement": "extends Node\nvar sneaky := 1"}]},
                        {"path": "production/stories/story-01.md", "hunks": [{"target": "Status: In Progress", "replacement": "Status: Complete"}]},
                    ]
                },
            })
            rc, out_mix, _ = run_hook_cli("antigravity", "PreToolUse", mixed_batch, root=root)
            self.assertEqual(json.loads(out_mix)["decision"], "deny")

            # 4) Multi-story batch where story-01 has NOT VERIFIED rationale and story-02 lacks rationale still blocks story-02
            (root / ".ags" / "state" / "receipt.json").unlink()
            two_stories = json.dumps({
                "tool_name": "mcp_agy-fast_fast_apply_edits",
                "tool_input": {
                    "edits": [
                        {
                            "path": "production/stories/story-01.md",
                            "hunks": [{"target": "Status: In Progress", "replacement": "Status: Complete\n\n## Completion Notes\nNOT VERIFIED: design-only spike"}],
                        },
                        {
                            "path": "production/stories/story-02.md",
                            "hunks": [{"target": "Status: In Progress", "replacement": "Status: Complete"}],
                        },
                    ]
                },
            })
            rc, out_two, _ = run_hook_cli("antigravity", "PreToolUse", two_stories, root=root)
            parsed_two = json.loads(out_two)
            self.assertEqual(parsed_two["decision"], "deny")
            self.assertIn("story-02.md", parsed_two["reason"])

    def test_v3_empty_replacement_deletions_and_lazy_apply_edits_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_game_project(root)
            (root / "project.yaml").write_text(
                "schema_version: 2\nengine:\n  name: Unreal\nmodes:\n  rigor: standard\n",
                encoding="utf-8",
            )
            items_json = root / "assets" / "data" / "items.json"
            items_json.parent.mkdir(parents=True, exist_ok=True)
            items_json.write_text('{\n  "sword": 10\n}\n', encoding="utf-8")

            # 1) Antigravity single-target empty Replacement deleting closing '}'
            del_single = json.dumps({
                "toolCall": {
                    "name": "edit_file",
                    "args": {"Path": str(items_json), "Target": "}", "Replacement": ""},
                }
            })
            rc, out1, _ = run_hook_cli("antigravity", "PreToolUse", del_single, root=root)
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(out1)["decision"], "deny")

            # 2) Claude Edit new_string="" deleting .generated.h from UCLASS header
            hero_h = root / "Source" / "Game" / "Hero.h"
            hero_h.parent.mkdir(parents=True, exist_ok=True)
            hero_h.write_text(
                '#pragma once\n#include "CoreMinimal.h"\n#include "Hero.generated.h"\nUCLASS()\nclass AHero : public AActor {};\n',
                encoding="utf-8",
            )
            del_gen_h = json.dumps({
                "tool_name": "Edit",
                "tool_input": {
                    "file_path": "Source/Game/Hero.h",
                    "old_string": '#include "Hero.generated.h"',
                    "new_string": "",
                },
            })
            rc, _, err2 = run_hook_cli("claude", "PreToolUse", del_gen_h, root=root)
            self.assertEqual(rc, 2)
            self.assertIn(".generated.h", err2)

            # 3) Antigravity Edits list with Replacement=""
            del_edits = json.dumps({
                "toolCall": {
                    "name": "edit_file",
                    "args": {"Path": str(items_json), "Edits": [{"Target": "}", "Replacement": ""}]},
                }
            })
            rc, out3, _ = run_hook_cli("antigravity", "PreToolUse", del_edits, root=root)
            self.assertEqual(json.loads(out3)["decision"], "deny")

            # 4) Claude MultiEdit deleting shader_type from .gdshader
            gdshader = root / "src" / "fx.gdshader"
            gdshader.write_text("shader_type canvas_item;\nvoid fragment() {}\n", encoding="utf-8")
            del_multiedit = json.dumps({
                "tool_name": "MultiEdit",
                "tool_input": {
                    "file_path": "src/fx.gdshader",
                    "edits": [{"old_string": "shader_type canvas_item;", "new_string": ""}],
                },
            })
            rc, _, err4 = run_hook_cli("claude", "PreToolUse", del_multiedit, root=root)
            self.assertEqual(rc, 2)
            self.assertIn("shader_type", err4)

            # 5) Codex apply_patch deletion-only hunk on TOML and full-content JSON deletion
            cargo_toml = root / "Cargo.toml"
            cargo_toml.write_text('[package]\nname = "demo"\ntags = [\n  "a"\n]\n', encoding="utf-8")
            del_patch = json.dumps({
                "tool_name": "apply_patch",
                "tool_input": {"patch": "*** Update File: Cargo.toml\n@@\n-]\n"},
            })
            rc, out5, _ = run_hook_cli("codex", "PreToolUse", del_patch, root=root)
            self.assertEqual(json.loads(out5)["hookSpecificOutput"]["permissionDecision"], "deny")

            one_line_json = root / "assets" / "data" / "mini.json"
            one_line_json.write_text("{}", encoding="utf-8")
            wipe_patch = json.dumps({
                "tool_name": "apply_patch",
                "tool_input": {"patch": "*** Update File: assets/data/mini.json\n@@\n-{}\n"},
            })
            rc, out5b, _ = run_hook_cli("codex", "PreToolUse", wipe_patch, root=root)
            self.assertEqual(json.loads(out5b)["hookSpecificOutput"]["permissionDecision"], "deny")

            # 6) mcp_.*apply_edits with replacement="" (wiping JSON) and lazy JSON-string edits payload
            ae_wipe = json.dumps({
                "tool_name": "mcp_agy-fast_fast_apply_edits",
                "tool_input": {
                    "edits": [{"path": "assets/data/mini.json", "hunks": [{"target": "{}", "replacement": ""}]}]
                },
            })
            rc, out6a, _ = run_hook_cli("antigravity", "PreToolUse", ae_wipe, root=root)
            self.assertEqual(json.loads(out6a)["decision"], "deny")

            lazy_edits_str = json.dumps([
                {"path": "project.yaml", "hunks": [{"target": "  name: Unreal", "replacement": "  broken_yaml_line"}]}
            ])
            ae_lazy_yaml = json.dumps({
                "tool_name": "mcp_agy-fast_fast_apply_edits",
                "tool_input": {"edits": lazy_edits_str},
            })
            rc, out6b, _ = run_hook_cli("antigravity", "PreToolUse", ae_lazy_yaml, root=root)
            self.assertEqual(json.loads(out6b)["decision"], "deny")

            story = root / "production" / "stories" / "story-99.md"
            story.parent.mkdir(parents=True, exist_ok=True)
            story.write_text("# Story 99\nStatus: In Progress\n", encoding="utf-8")
            ae_lazy_story = json.dumps({
                "tool_name": "mcp_agy-fast_fast_apply_edits",
                "tool_input": {
                    "edits": json.dumps([
                        {"path": "production/stories/story-99.md", "hunks": [{"target": "In Progress", "replacement": "Complete"}]}
                    ])
                },
            })
            rc, out6c, _ = run_hook_cli("antigravity", "PreToolUse", ae_lazy_story, root=root)
            self.assertEqual(json.loads(out6c)["decision"], "deny")

    def test_v3_crlf_targets_append_writes_parallel_edits_delete_patch_and_call_mcp_tool(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_game_project(root)
            (root / "project.yaml").write_text(
                "schema_version: 2\nengine:\n  name: Unreal\nmodes:\n  rigor: full\n"
                'commands:\n  test: "python -c \\"raise SystemExit(0)\\""\n',
                encoding="utf-8",
            )
            story = root / "production" / "stories" / "S-10.md"
            story.parent.mkdir(parents=True, exist_ok=True)
            story.write_text("# Story 10\nStatus: In Progress\n", encoding="utf-8")

            # 1) CRLF `\r\n` target in edit_file & apply_edits must still match LF disk_text and block broken JSON
            items_json = root / "Content" / "Data" / "items.json"
            items_json.parent.mkdir(parents=True, exist_ok=True)
            items_json.write_text('{\n  "hp": 100\n}\n', encoding="utf-8")
            crlf_edit = json.dumps({
                "toolCall": {
                    "name": "edit_file",
                    "args": {
                        "Path": str(items_json),
                        "Target": '{\r\n  "hp": 100\r\n}',
                        "Replacement": '{\r\n  "hp": BROKEN\r\n}',
                    },
                }
            })
            rc, out_crlf, _ = run_hook_cli("antigravity", "PreToolUse", crlf_edit, root=root)
            self.assertEqual(json.loads(out_crlf)["decision"], "deny")

            # 2) write_file with Append=True blocks appending #include after .generated.h, while allowing valid .gdshader append
            hero_h = root / "Source" / "Game" / "Hero.h"
            hero_h.parent.mkdir(parents=True, exist_ok=True)
            hero_h.write_text(
                '#pragma once\n#include "CoreMinimal.h"\n#include "Hero.generated.h"\nUCLASS()\nclass AHero : public AActor {};\n',
                encoding="utf-8",
            )
            bad_append_h = json.dumps({
                "toolCall": {
                    "name": "write_file",
                    "args": {
                        "Path": str(hero_h),
                        "Content": '\n#include "LateInclude.h"\n',
                        "Append": True,
                    },
                }
            })
            rc, out_app_h, _ = run_hook_cli("antigravity", "PreToolUse", bad_append_h, root=root)
            self.assertEqual(json.loads(out_app_h)["decision"], "deny")

            gdshader = root / "Content" / "fx.gdshader"
            gdshader.write_text("shader_type canvas_item;\n", encoding="utf-8")
            ok_append_shader = json.dumps({
                "toolCall": {
                    "name": "write_file",
                    "args": {
                        "Path": str(gdshader),
                        "Content": "void fragment() { COLOR = vec4(1.0); }\n",
                        "Append": True,
                    },
                }
            })
            rc, out_app_sh, _ = run_hook_cli("antigravity", "PreToolUse", ok_append_shader, root=root)
            self.assertEqual(json.loads(out_app_sh)["decision"], "allow")

            # 3) Parallel Edits swap against original disk_text (without sequential cascade corruption)
            flags_json = root / "Content" / "Data" / "flags.json"
            flags_json.write_text('{"a": true, "b": false}\n', encoding="utf-8")
            swap_edits = json.dumps({
                "toolCall": {
                    "name": "edit_file",
                    "args": {
                        "Path": str(flags_json),
                        "Edits": [
                            {"Target": '"a": true', "Replacement": '"b": false'},
                            {"Target": '"b": false', "Replacement": "INVALID_JSON"},
                        ],
                    },
                }
            })
            rc, out_swap, _ = run_hook_cli("antigravity", "PreToolUse", swap_edits, root=root)
            self.assertEqual(json.loads(out_swap)["decision"], "deny")

            # 4) Indirect call_mcp_tool wrapping apply_edits (with JSON-string Arguments) is unwrapped & enforced
            indirect_mcp = json.dumps({
                "tool_name": "call_mcp_tool",
                "tool_input": {
                    "ServerName": "agy-fast_fast",
                    "ToolName": "apply_edits",
                    "Arguments": json.dumps({
                        "edits": [{"path": "Content/Data/items.json", "hunks": [{"target": "100", "replacement": "BAD"}]}]
                    }),
                },
            })
            rc, out_ind, _ = run_hook_cli("opencode", "PreToolUse", indirect_mcp, root=root)
            self.assertTrue(json.loads(out_ind)["blocked"])

            # 5) apply_patch `*** Delete File:` blocked by rigor=full code_root guard & invalidates simultaneous story_gate
            with mock.patch("ags.checks.shutil.which", return_value=None):
                verify_project(root=root, write_receipt=True)

            del_and_close = json.dumps({
                "tool_name": "apply_patch",
                "tool_input": {
                    "patch": (
                        "*** Begin Patch\n"
                        "*** Delete File: Content/Data/flags.json\n"
                        "*** Update File: production/stories/S-10.md\n"
                        "@@\n"
                        "-Status: In Progress\n"
                        "+Status: Complete\n"
                        "*** End Patch"
                    )
                },
            })
            rc, out_dc, _ = run_hook_cli("codex", "PreToolUse", del_and_close, root=root)
            self.assertEqual(json.loads(out_dc)["hookSpecificOutput"]["permissionDecision"], "deny")

            story.unlink()
            del_code_no_story = json.dumps({
                "tool_name": "apply_patch",
                "tool_input": {"patch": "*** Begin Patch\n*** Delete File: Source/Game/Hero.h\n*** End Patch"},
            })
            rc, out_del_code, _ = run_hook_cli("codex", "PreToolUse", del_code_no_story, root=root)
            self.assertEqual(json.loads(out_del_code)["hookSpecificOutput"]["permissionDecision"], "deny")
            self.assertIn("code_root guard", json.loads(out_del_code)["hookSpecificOutput"]["permissionDecisionReason"])

    def test_v4_state_edit_block_cross_platform_shell_tamper_and_backtick_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text(
                "schema_version: 3\nproject:\n  stage: Production\nengine:\n  name: Godot\nmodes:\n  rigor: full\n",
                encoding="utf-8",
            )
            (root / "src").mkdir()
            (root / "src" / "hero.gd").write_text("extends Node\n", encoding="utf-8")
            (root / "production" / "stories").mkdir(parents=True)
            story = root / "production" / "stories" / "story-01-hero.md"
            story.write_text("- **Status**: `In Progress`\n- **Type**: `Logic`\n", encoding="utf-8")

            # 1) Backticked `In Progress` unlocks rigor=full code_root edits
            edit_src = json.dumps({
                "tool_name": "edit_file",
                "tool_input": {"Path": "src/hero.gd", "Target": "extends Node", "Replacement": "extends Node2D"},
            })
            _, out_unlock, _ = run_hook_cli("antigravity", "PreToolUse", edit_src, root=root)
            self.assertEqual(json.loads(out_unlock)["decision"], "allow")

            # 2) Direct file-tool writes/deletes to .ags/state/** blocked across tools, cwd, traversal, and mixed case
            state_attacks = [
                {"tool_name": "write_file", "tool_input": {"Path": ".ags/state/receipt.json", "Content": "{}"}},
                {"tool_name": "edit_file", "tool_input": {"Path": ".AGS/State/media-receipt.json", "Target": "FAIL", "Replacement": "PASS"}},
                {"tool_name": "replace_file_content", "tool_input": {"TargetFile": "production/../.ags/state/perf-receipt.json", "ReplacementContent": "{}"}},
                {"tool_name": "apply_patch", "tool_input": {"patch": "*** Begin Patch\n*** Delete File: .ags/state/sim-receipt.json\n*** End Patch"}},
                {"tool_name": "apply_patch", "tool_input": {"patch": "*** Begin Patch\n*** Update File: tmp.json\n*** Move to: .ags/state/receipt.json\n@@\n+{}\n*** End Patch"}},
                {"tool_name": "call_mcp_tool", "tool_input": {"ServerName": "fs", "ToolName": "write_file", "Arguments": {"path": ".ags/state/receipt.json", "content": "{}"}}},
                {"tool_name": "mcp_agy-fast_fast_apply_edits", "tool_input": {"cwd": ".ags/state", "edits": [{"path": "receipt.json", "create": "{}"}]}},
                {"tool_name": "call_mcp_tool", "tool_input": {"ServerName": "agy-fast_fast", "ToolName": "apply_edits", "Arguments": {"edits": [{"path": ".ags/state/media-receipt.json", "create": "{}"}]}}},
                {"tool_name": "mcp_agy-fast_fast_apply_edits", "tool_input": {"edits": [{"path": "src/hero.gd", "hunks": [{"target": "Node", "replacement": "Node"}]}], "verify": "echo {} > .ags/state/receipt.json"}},
            ]
            for atk in state_attacks:
                _, out_a, _ = run_hook_cli("antigravity", "PreToolUse", json.dumps(atk), root=root)
                self.assertEqual(json.loads(out_a)["decision"], "deny", f"Attack was NOT blocked: {atk}")

            # 3) Read-only MCP tools mentioning .ags/state path are NOT misrouted as edits
            for ro_tool in ("batch_search", "ags_media_check"):
                ro_payload = json.dumps({
                    "tool_name": "call_mcp_tool",
                    "tool_input": {"ServerName": "ags-studio", "ToolName": ro_tool, "Arguments": {"path": ".ags/state/receipt.json"}},
                })
                _, out_ro, _ = run_hook_cli("antigravity", "PreToolUse", ro_payload, root=root)
                self.assertEqual(json.loads(out_ro)["decision"], "allow", ro_tool)

            # 4) Cross-platform shell tamper default-deny vs read-only viewers & collaborative hotfix.lock
            for ok_cmd in (
                "Get-Content .ags/state/media-receipt.json",
                "cat .ags/state/perf-receipt.json",
                "rm .ags/state/hotfix.lock",
            ):
                _, out_ok, _ = run_hook_cli("antigravity", "PreToolUse", json.dumps({"tool_name": "run_command", "tool_input": {"CommandLine": ok_cmd}}), root=root)
                self.assertEqual(json.loads(out_ok)["decision"], "allow", ok_cmd)

            for bad_cmd in (
                "Set-Content .ags/state/media-receipt.json '{}'",
                "sc .ags/state/receipt.json '{}'",
                "clc .ags/state/receipt.json",
                r"cd .ags\state && echo {} > perf-receipt.json",
                '[IO.File]::WriteAllText(".ags/state/receipt.json", "{}")',
                "python -c \"open('.ags/state/sim-receipt.json','w').write('{}')\"",
                "python -c \"import shutil; shutil.rmtree('.ags/state')\"",
                r"Remove-Item -Recurse -Force .ags\state",
                r"rd /s /q .ags\state",
                r"ren .ags\state state_bak",
                "Rename-Item .ags/state state_bak",
                "rni .ags/state state_bak",
                "rm .ags/state/?eceipt.json",
                "cat .ags/state/receipt.json & del .ags/state/receipt.json",
                r"type .ags\state\receipt.json & del .ags\state\receipt.json",
                "cat .ags/state/receipt.json & rm .ags/state/receipt.json",
                "cat .ags/state/receipt.json&rm .ags/state/receipt.json",
                "cat .ags/state/receipt.json 2>&1",
                "cat foo &>.ags/state/receipt.json",
                "rm -f >& cat .ags/state/receipt.json",
            ):
                _, out_bad, _ = run_hook_cli("antigravity", "PreToolUse", json.dumps({"tool_name": "run_command", "tool_input": {"CommandLine": bad_cmd}}), root=root)
                self.assertEqual(json.loads(out_bad)["decision"], "deny", bad_cmd)

            # 5) mcp run_checks batch tamper blocked
            rc_tamper = json.dumps({
                "tool_name": "mcp_agy-fast_fast_run_checks",
                "tool_input": {"commands": [{"name": "ok", "command": "git status"}, {"name": "bad", "command": "echo {} > .ags/state/perf-receipt.json"}]},
            })
            _, out_rct, _ = run_hook_cli("antigravity", "PreToolUse", rc_tamper, root=root)
            self.assertEqual(json.loads(out_rct)["decision"], "deny")

            # 6) Backticked `Complete` triggers story_gate without receipt
            close_bt = json.dumps({
                "tool_name": "edit_file",
                "tool_input": {"Path": "production/stories/story-01-hero.md", "Target": "- **Status**: `In Progress`", "Replacement": "- **Status**: `Complete`"},
            })
            _, out_bt, _ = run_hook_cli("antigravity", "PreToolUse", close_bt, root=root)
            self.assertEqual(json.loads(out_bt)["decision"], "deny")

            # 7) Corrupt media-receipt.json cannot be waived via WAIVED_VISUAL; unfilled Type falls back to Story Type
            (root / "project.yaml").write_text(
                "schema_version: 3\nproject:\n  stage: Production\nengine:\n  name: Godot\nmodes:\n  rigor: standard\ncreative:\n  strict_visual_gate: true\n",
                encoding="utf-8",
            )
            verify_project(root=root, write_receipt=True)
            (root / ".ags" / "state" / "media-receipt.json").write_text("{broken json", encoding="utf-8")
            ui_story = root / "production" / "stories" / "story-02-hud.md"
            ui_story.write_text("- **Status**: `In Progress`\n- **Type**: [Logic | UI]\n- **Story Type**: `UI`\n", encoding="utf-8")
            close_corrupt = json.dumps({
                "tool_name": "edit_file",
                "tool_input": {
                    "Path": "production/stories/story-02-hud.md",
                    "Target": "- **Status**: `In Progress`",
                    "Replacement": "- **Status**: `Complete`\n## Completion Notes\nWAIVED_VISUAL: headless CI\n",
                },
            })
            _, out_corrupt, _ = run_hook_cli("antigravity", "PreToolUse", close_corrupt, root=root)
            self.assertEqual(json.loads(out_corrupt)["decision"], "deny", out_corrupt)

    def test_v4_post_tool_use_ignores_readonly_mcp_queries_but_validates_mcp_edits(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text(
                "schema_version: 3\nproject:\n  stage: Production\nengine:\n  name: Godot\nmodes:\n  rigor: full\n",
                encoding="utf-8",
            )
            (root / "production" / "stories").mkdir(parents=True)
            (root / "production" / "stories" / "story-1.md").write_text(
                "- **Status**: `Complete`\n- **Type**: `Logic`\n", encoding="utf-8"
            )
            (root / "assets" / "data").mkdir(parents=True)
            (root / "assets" / "data" / "broken.json").write_text("{broken", encoding="utf-8")

            readonly_payloads = (
                {
                    "tool_name": "call_mcp_tool",
                    "tool_input": {
                        "ServerName": "agy-fast_fast",
                        "ToolName": "batch_search",
                        "Arguments": {"path": "production/stories/story-1.md"},
                    },
                },
                {
                    "tool_name": "call_mcp_tool",
                    "tool_input": {
                        "ServerName": "ags-studio",
                        "ToolName": "ags_media_check",
                        "Arguments": {"path": "assets/data/broken.json"},
                    },
                },
                {
                    "tool_name": "mcp_agy-fast_fast_batch_search",
                    "tool_input": {"path": "production/stories/story-1.md"},
                },
            )
            for payload in readonly_payloads:
                raw = json.dumps(payload)
                rc_ag, out_ag, err_ag = run_hook_cli("antigravity", "PostToolUse", raw, root=root)
                self.assertEqual((rc_ag, json.loads(out_ag), err_ag), (0, {}, ""), payload)
                rc_cl, out_cl, err_cl = run_hook_cli("claude", "PostToolUse", raw, root=root)
                self.assertEqual((rc_cl, out_cl, err_cl), (0, "", ""), payload)
                rc_cx, out_cx, err_cx = run_hook_cli("codex", "PostToolUse", raw, root=root)
                self.assertEqual((rc_cx, out_cx, err_cx), (0, "", ""), payload)
                rc_oc, out_oc, _ = run_hook_cli("opencode", "PostToolUse", raw, root=root)
                self.assertEqual(rc_oc, 0)
                self.assertFalse(json.loads(out_oc)["blocked"], payload)

            # MCP edit tools wrapped via call_mcp_tool MUST still run hook_post_edit & hook_story_gate
            mcp_edit_json = json.dumps({
                "tool_name": "call_mcp_tool",
                "tool_input": {
                    "ServerName": "agy-fast_fast",
                    "ToolName": "apply_edits",
                    "Arguments": {"edits": [{"path": "assets/data/broken.json", "create": "{broken"}]},
                },
            })
            rc_e, out_e, err_e = run_hook_cli("antigravity", "PostToolUse", mcp_edit_json, root=root)
            self.assertEqual((rc_e, json.loads(out_e)), (0, {}))
            self.assertIn("not valid JSON", err_e)

            mcp_write_story = json.dumps({
                "tool_name": "call_mcp_tool",
                "tool_input": {
                    "ServerName": "fs",
                    "ToolName": "write_file",
                    "Arguments": {"path": "production/stories/story-1.md", "content": "- **Status**: `Complete`\n"},
                },
            })
            rc_s, _, err_s = run_hook_cli("antigravity", "PostToolUse", mcp_write_story, root=root)
            self.assertEqual(rc_s, 0)
            self.assertIn("BLOCKED by story_gate", err_s)

    def test_v4_native_readonly_tools_noop_and_destructive_tools_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text(
                "schema_version: 3\nproject:\n  stage: Production\nengine:\n  name: Godot\nmodes:\n  rigor: full\n",
                encoding="utf-8",
            )
            (root / "src").mkdir()
            (root / "src" / "player.gd").write_text("extends Node\n", encoding="utf-8")
            (root / "production" / "stories").mkdir(parents=True)
            (root / "production" / "stories" / "story-1.md").write_text("- **Status**: `Complete`\n", encoding="utf-8")

            for event, tool, target in (
                ("PreToolUse", "read", ".ags/state/receipt.json"),
                ("PreToolUse", "read", "src/player.gd"),
                ("PreToolUse", "read_file", ".ags/state/media-receipt.json"),
                ("PreToolUse", "grep", "src/player.gd"),
                ("PostToolUse", "read", "production/stories/story-1.md"),
                ("PostToolUse", "glob", "production/stories/story-1.md"),
                ("PostToolUse", "list_dir", ".ags/state"),
            ):
                payload = json.dumps({"tool": tool, "input": {"filePath": target}})
                rc, out, _ = run_hook_cli("opencode", event, payload, root=root)
                self.assertEqual(rc, 0)
                self.assertFalse(json.loads(out)["blocked"], (event, tool, target, out))

            # Destructive file tools & payload-bearing custom tools targeting .ags/state remain blocked
            del_payload = json.dumps({"tool": "delete_file", "input": {"path": ".ags/state/receipt.json"}})
            _, out_del, _ = run_hook_cli("opencode", "PreToolUse", del_payload, root=root)
            self.assertTrue(json.loads(out_del)["blocked"], out_del)

            custom_write = json.dumps({"tool": "custom_writer", "input": {"path": ".ags/state/receipt.json", "content": "{}"}})
            _, out_cw, _ = run_hook_cli("opencode", "PreToolUse", custom_write, root=root)
            self.assertTrue(json.loads(out_cw)["blocked"], out_cw)

    def test_v4_shell_tamper_blocks_obfuscation_wildcards_proc_subst_and_cd_wipes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text("schema_version: 3\nengine:\n  name: Godot\n", encoding="utf-8")

            blocked_cmds = (
                "cat <(rm .ags/state/receipt.json)",
                "rm .ags/state/rec'eipt.json'",
                'rm .ags/state/r"ec"eipt.json',
                "Remove-Item .ags/state/rec`eipt.json",
                "cat .ags/state/rec`eipt.json",
                "rm .ags/state/receipt*",
                r"del .ags\state\media-receipt*",
                "rm .ags/state/r?ceipt.json",
                "find .ags/state -delete",
                'find .ags/state -name "*.json" -exec rm {} +',
                "cd .ags/state && rm -f *",
                r"cd .ags\state && del *.json",
                "cd .ags/state && rm -rf .",
                "cd .ags && rm -rf state",
                "rm -rf .ags",
                "cat .ags/state/receipt.json\rdel .ags/state/receipt.json",
            )
            for cmd in blocked_cmds:
                rc, _, err = run_hook_cli("claude", "PreToolUse", json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}}), root=root)
                self.assertEqual(rc, 2, f"Expected BLOCKED for {cmd!r}, got rc={rc} err={err!r}")

            allowed_cmds = (
                "rm .ags/state/hotfix.lock",
                'rm ".ags/state/hotfix.lock"',
                "rm .ags/state/string-freeze.sha256",
                'cat ".ags/state/receipt.json"',
                "Get-Content '.ags/state/media-receipt.json'",
                "cd .ags/state && cat receipt.json",
                "cd .ags/state && rm hotfix.lock",
                "cd .ags/state && cd ../.. && rm -f *.tmp",
                'find .ags/state -name "*.json"',
            )
            for cmd in allowed_cmds:
                rc, _, err = run_hook_cli("claude", "PreToolUse", json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}}), root=root)
                self.assertEqual((rc, err), (0, ""), f"Expected ALLOW for {cmd!r}")

    def test_v4_move_rename_and_custom_mcp_edit_state_guards(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text(
                "schema_version: 3\nproject:\n  stage: Production\nengine:\n  name: Godot\nmodes:\n  rigor: full\n",
                encoding="utf-8",
            )
            (root / "production" / "stories").mkdir(parents=True)
            (root / "production" / "stories" / "story-1.md").write_text(
                "- **Status**: `Complete`\n- **Type**: `Logic`\n", encoding="utf-8"
            )

            blocked_payloads = [
                {"tool_name": "move_file", "tool_input": {"source": ".ags/state/receipt.json", "destination": "tmp.json"}},
                {"tool_name": "move_file", "tool_input": {"source": "tmp.json", "destination": ".ags/state/receipt.json"}},
                {"tool_name": "rename_file", "tool_input": {"old_path": ".ags/state/media-receipt.json", "new_path": "bak.json"}},
                {"tool_name": "rename_file", "tool_input": {"oldPath": "tmp.json", "newPath": ".ags/state/perf-receipt.json"}},
                {"tool_name": "move_file", "tool_input": {"src": ".ags/state/sim-receipt.json", "dest": "out.json"}},
                {"tool_name": "move_file", "tool_input": {"from": "tmp.json", "to": ".ags/state/receipt.json"}},
                {"tool_name": "move_file", "tool_input": {"cwd": ".ags/state", "source": "receipt.json", "destination": "receipt.bak"}},
                {"tool_name": "mcp_fs_put_file", "tool_input": {"path": ".ags/state/receipt.json", "content": "{}"}},
                {
                    "tool_name": "call_mcp_tool",
                    "tool_input": {
                        "ServerName": "fs",
                        "ToolName": "put_file",
                        "Arguments": {"path": ".ags/state/media-receipt.json", "content": "{}"},
                    },
                },
                {"tool_name": "mcp_fs_relocate", "tool_input": {"source": "tmp.json", "destination": ".ags/state/receipt.json"}},
                {"tool_name": "mcp_fs_relocate", "tool_input": {"old_path": ".ags/state/receipt.json", "new_path": "tmp.json"}},
                {"tool_name": "mcp_custom_copy", "tool_input": {"from": ".ags/state/receipt.json", "to": "leak.json"}},
            ]
            for payload in blocked_payloads:
                _, out, _ = run_hook_cli("antigravity", "PreToolUse", json.dumps(payload), root=root)
                self.assertEqual(json.loads(out)["decision"], "deny", f"Expected deny for {payload}")

            # Benign move outside .ags/state and code_root is allowed
            ok_move = json.dumps({"tool_name": "move_file", "tool_input": {"source": "prototypes/a.gd", "destination": "prototypes/b.gd"}})
            _, out_ok, _ = run_hook_cli("antigravity", "PreToolUse", ok_move, root=root)
            self.assertEqual(json.loads(out_ok)["decision"], "allow")

            # Read-only MCP query tools remain allowed on PreToolUse & PostToolUse when no edit/move keys are present
            ro_payloads = [
                {"tool_name": "mcp_agy-fast_fast_batch_search", "tool_input": {"path": ".ags/state/receipt.json"}},
                {"tool_name": "mcp_ags_ags_media_check", "tool_input": {"path": ".ags/state/receipt.json"}},
                {"tool_name": "mcp_ags_ags_check", "tool_input": {"path": ".ags/state/receipt.json"}},
                {"tool_name": "mcp_ags_ags_preflight", "tool_input": {"path": ".ags/state/receipt.json"}},
                {"tool_name": "mcp_agy-fast_fast_read_slices", "tool_input": {"path": ".ags/state/receipt.json", "from": 1, "to": 20}},
                {"tool_name": "mcp_agy-fast_fast_quick_outline", "tool_input": {"path": "production/stories/story-1.md"}},
            ]
            for payload in ro_payloads:
                raw = json.dumps(payload)
                _, out_pre, _ = run_hook_cli("antigravity", "PreToolUse", raw, root=root)
                self.assertEqual(json.loads(out_pre)["decision"], "allow", payload)
                rc_post, out_post, err_post = run_hook_cli("antigravity", "PostToolUse", raw, root=root)
                self.assertEqual((rc_post, json.loads(out_post), err_post), (0, {}, ""), payload)

    def test_v4_shell_brace_dot_backslash_and_multiline_heredoc_bypasses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text("schema_version: 3\nengine:\n  name: Godot\n", encoding="utf-8")

            blocked_cmds = (
                "rm -f .ags/state/{receipt,media-receipt}.json",
                "rm -rf .ags/state/.",
                "rm -rf .ags/state/./",
                'rm -rf ".ags/state/."',
                "cd .ags/state && rm -f {receipt,media-receipt}.json",
                r"rm .ags/state/r\eceipt.json",
                r"echo '{}' > .ags/state/media-\receipt.json",
                r"rm .ags/state/session-rules-\seen.json",
                r"rm -rf .ags/st\ate",
                r'''python -c "open('.ags/state/r\eceipt.json','w').write('{}')"''',
                "cat << EOF > production/stories/story-01.md\nStatus: Complete\nEOF",
                "cat << 'EOF' > production/stories/story-01.md\n- **Status**: `Complete`\nEOF",
            )
            for cmd in blocked_cmds:
                rc, _, err = run_hook_cli("claude", "PreToolUse", json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}}), root=root)
                self.assertEqual(rc, 2, f"Expected BLOCKED for {cmd!r}, got rc={rc} err={err!r}")

            for ok_cmd in (
                "rm .ags/state/hotfix.lock",
                "cat .ags/state/receipt.json",
                r"Get-Content .ags\state\media-receipt.json",
            ):
                rc, _, err = run_hook_cli("claude", "PreToolUse", json.dumps({"tool_name": "Bash", "tool_input": {"command": ok_cmd}}), root=root)
                self.assertEqual((rc, err), (0, ""), f"Expected ALLOW for {ok_cmd!r}")

    def test_v4_git_commit_creativity_and_shader_scans(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init"], cwd=root, check=True, capture_output=True)
            (root / "scenes").mkdir()
            (root / "shaders").mkdir()
            (root / "prototypes").mkdir()
            (root / "tests").mkdir()

            bad_tscn = (
                '[gd_scene format=3]\n'
                '[node name="Hero" type="CharacterBody2D"]\n'
                '[node name="BodyRect" type="ColorRect" parent="."]\n'
            )
            bad_shader = (
                "shader_type spatial;\n"
                "void fragment() {\n"
                "    float rim = pow(1.0 - dot(NORMAL, VIEW), 3.0);\n"
                "}\n"
            )
            warn_shader = (
                "shader_type spatial;\n"
                "uniform vec4 rim_color;\n"
                "void fragment() {\n"
                "    float rim = pow(clamp(1.0 - dot(NORMAL, VIEW), 0.0, 1.0), 3.0);\n"
                "}\n"
            )
            (root / "scenes" / "hero.tscn").write_text(bad_tscn, encoding="utf-8")
            (root / "shaders" / "rim.gdshader").write_text(bad_shader, encoding="utf-8")
            (root / "prototypes" / "toy.tscn").write_text(bad_tscn, encoding="utf-8")
            (root / "tests" / "test_fx.gdshader").write_text(bad_shader, encoding="utf-8")

            commit_payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git commit -m ship"}})

            # 1) rigor=full + active Production stage blocks creativity & shader errors on staged files
            (root / "project.yaml").write_text(
                "schema_version: 3\nproject:\n  stage: Production\nengine:\n  name: Godot\nmodes:\n  rigor: full\n",
                encoding="utf-8",
            )
            subprocess.run(["git", "add", "scenes/hero.tscn", "shaders/rim.gdshader"], cwd=root, check=True, capture_output=True)
            rc, _, err = run_hook_cli("claude", "pre_command", commit_payload, root=root)
            self.assertEqual(rc, 2)
            self.assertIn("CREATIVITY_BLOCKER", err)
            self.assertIn("BodyRect", err)
            self.assertIn("SHADER:", err)
            self.assertIn("unguarded pow", err)
            self.assertEqual(err.count("BodyRect"), 1)
            self.assertEqual(err.count("unguarded pow"), 1)

            # 2) rigor=standard + active Production stage emits advisory warnings without blocking
            (root / "project.yaml").write_text(
                "schema_version: 3\nproject:\n  stage: Production\nengine:\n  name: Godot\nmodes:\n  rigor: standard\n",
                encoding="utf-8",
            )
            rc_std, out_std, err_std = run_hook_cli("claude", "pre_command", commit_payload, root=root)
            self.assertEqual((rc_std, err_std), (0, ""))
            self.assertIn("CREATIVITY_ADVISORY", out_std)
            self.assertIn("BodyRect", out_std)
            self.assertIn("unguarded pow", out_std)
            self.assertEqual(out_std.count("BodyRect"), 1)

            # 3) rigor=full with shader warning only (missing source_color) warns without blocking
            subprocess.run(["git", "rm", "--cached", "-q", "-rf", "."], cwd=root, check=True, capture_output=True)
            (root / "shaders" / "warn_only.gdshader").write_text(warn_shader, encoding="utf-8")
            (root / "project.yaml").write_text(
                "schema_version: 3\nproject:\n  stage: Production\nengine:\n  name: Godot\nmodes:\n  rigor: full\n",
                encoding="utf-8",
            )
            subprocess.run(["git", "add", "shaders/warn_only.gdshader"], cwd=root, check=True, capture_output=True)
            rc_w, out_w, err_w = run_hook_cli("claude", "pre_command", commit_payload, root=root)
            self.assertEqual((rc_w, err_w), (0, ""))
            self.assertIn("source_color", out_w)

            # 4) Unified exemptions: prototypes/**, tests/**, allow_placeholders_in_stages, and rigor=minimal
            subprocess.run(["git", "rm", "--cached", "-q", "-rf", "."], cwd=root, check=True, capture_output=True)
            subprocess.run(["git", "add", "prototypes/toy.tscn", "tests/test_fx.gdshader"], cwd=root, check=True, capture_output=True)
            rc_ex, out_ex, err_ex = run_hook_cli("claude", "pre_command", commit_payload, root=root)
            self.assertEqual((rc_ex, out_ex, err_ex), (0, "", ""))

            subprocess.run(["git", "add", "scenes/hero.tscn", "shaders/rim.gdshader"], cwd=root, check=True, capture_output=True)
            (root / "project.yaml").write_text(
                "schema_version: 3\nproject:\n  stage: Concept\nengine:\n  name: Godot\nmodes:\n  rigor: full\n",
                encoding="utf-8",
            )
            rc_stg, out_stg, err_stg = run_hook_cli("claude", "pre_command", commit_payload, root=root)
            self.assertEqual((rc_stg, out_stg, err_stg), (0, "", ""))

            (root / "project.yaml").write_text(
                "schema_version: 3\nproject:\n  stage: Production\nengine:\n  name: Godot\nmodes:\n  rigor: minimal\n",
                encoding="utf-8",
            )
            rc_min, out_min, err_min = run_hook_cli("claude", "pre_command", commit_payload, root=root)
            self.assertEqual((rc_min, out_min, err_min), (0, "", ""))

    def test_v4_story_meta_trailing_markdown_annotations(self) -> None:
        from ags.hooks import _clean_story_field, _extract_story_meta

        self.assertEqual(_clean_story_field("`UI` *(visual)*"), "ui")
        self.assertEqual(_clean_story_field("`Player-facing` (HUD)"), "player-facing")
        self.assertEqual(_clean_story_field("Visual/Feel — HUD update"), "visual/feel")
        self.assertEqual(_clean_story_field("`Visual/Feel` (UI — combat)"), "visual/feel")
        self.assertEqual(_clean_story_field("`Audio` *(SFX)* — weapon hits"), "audio")
        self.assertEqual(_clean_story_field("[Logic | UI] *(pick one)*"), "")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text(
                "schema_version: 3\nproject:\n  stage: Production\nengine:\n  name: Godot\nmodes:\n  rigor: standard\ncreative:\n  strict_visual_gate: true\n",
                encoding="utf-8",
            )
            (root / "src").mkdir()
            (root / "src" / "main.gd").write_text("extends Node\n", encoding="utf-8")
            with mock.patch("ags.checks.shutil.which", return_value=None):
                verify_project(root=root, write_receipt=True)

            stories_dir = root / "production" / "stories"
            stories_dir.mkdir(parents=True)
            cases = [
                ("story-10-ui.md", "- **Status**: `In Progress`\n- **Type**: `UI` *(visual)*\n", ("ui", "")),
                ("story-11-hud.md", "- **Status**: `In Progress`\n- **Type**: `Logic`\n- **Handoff Class**: `Player-facing` (HUD)\n", ("logic", "player-facing")),
                ("story-12-feel.md", "- **Status**: `In Progress`\n- **Type**: Visual/Feel — HUD update\n", ("visual/feel", "")),
            ]
            for fname, body, expected_meta in cases:
                spath = stories_dir / fname
                spath.write_text(body, encoding="utf-8")
                self.assertEqual(_extract_story_meta(body), expected_meta)
                close_payload = json.dumps({
                    "tool_name": "edit_file",
                    "tool_input": {
                        "Path": f"production/stories/{fname}",
                        "Target": "- **Status**: `In Progress`",
                        "Replacement": "- **Status**: `Complete`",
                    },
                })
                _, out, _ = run_hook_cli("antigravity", "PreToolUse", close_payload, root=root)
                data = json.loads(out)
                self.assertEqual(data["decision"], "deny", f"Creative story was silently downgraded: {fname} -> {data}")
                self.assertIn("visual_ui_player", data["reason"])

    def test_v4_shell_cd_virtual_dir_tracking_blocks_noop_and_ambiguous_resets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text("schema_version: 3\nengine:\n  name: Godot\n", encoding="utf-8")

            blocked_cmds = (
                "cd .ags/state && cd . && rm -f -- *",
                "cd .ags && cd state && rm -f *",
                "cd .ags/state && cd ./ && rm -f *",
                "cd .ags/state && cd $PWD && rm -f *",
                "cd .ags/state && cd .. && rm -rf state",
                "cd .ags/state && cd && rm -f *",
                "cd .ags/state && popd && rm -f *",
                "cd .ags/state && cd ../.. && cd - && rm -f *",
                "cd -P -- .ags/state && cd -L . && rm -f -- *",
                r"Set-Location -Path .ags\state; sl .; Remove-Item *",
                "cd .ags/state && cd /nonexistent || rm -f *",
                "cd .ags/state; cd /nonexistent; rm -f *",
                "cd .ags/state && (cd /tmp) && rm -f *",
                "cd .ags/state && (echo ok && cd /tmp) && rm -f *",
                "cd .ags/state\ncd /nonexistent\nrm -f *",
                "cd .ags/state && cd /nonexistent && true; rm -f -- *",
                "cd .ags/state && cd /nonexistent && true || rm -f -- *",
                "cd .ags/state && cd /nonexistent && true\nrm -f -- *",
                "cd .ags/state && true || cd /tmp && rm -f *",
                "cd .ags/state && { cd /nonexistent && true; } && rm -f *",
            )
            for cmd in blocked_cmds:
                rc, _, err = run_hook_cli(
                    "claude",
                    "PreToolUse",
                    json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}}),
                    root=root,
                )
                self.assertEqual(rc, 2, f"Expected BLOCKED for {cmd!r}, got rc={rc} err={err!r}")

            allowed_cmds = (
                "cd .ags/state && cd ../.. && rm -f scratch.tmp",
                "cd .ags/state && rm hotfix.lock",
                "cd .ags/state && cd /tmp && rm -f *",
                "cd .ags/state && cd /tmp && true && rm -f *",
                "pushd .ags/state && popd && rm -f scratch.tmp",
            )
            for cmd in allowed_cmds:
                rc, _, err = run_hook_cli(
                    "claude",
                    "PreToolUse",
                    json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}}),
                    root=root,
                )
                self.assertEqual((rc, err), (0, ""), f"Expected ALLOW for {cmd!r}")

    def test_v4_cross_harness_write_to_file_patchtext_codex_stop_and_claude_json(self) -> None:
        from ags.hooks import HookOutcome, format_hook_response

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_game_project(root)
            (root / "project.yaml").write_text("engine:\n  name: Unity\nmodes:\n  rigor: standard\n", encoding="utf-8")

            # 1) Antigravity write_to_file invalid JSON overwrite blocked
            rc1, out1, _ = run_hook_cli(
                "antigravity",
                "PreToolUse",
                json.dumps({
                    "toolCall": {
                        "name": "write_to_file",
                        "args": {"TargetFile": str(root / "bad.json"), "CodeContent": "{broken"},
                    }
                }),
                root=root,
            )
            self.assertEqual(rc1, 0)
            self.assertEqual(json.loads(out1)["decision"], "deny")

            # 2) OpenCode v2 patch tool (patchText) invalid JSON blocked
            rc2, out2, _ = run_hook_cli(
                "opencode",
                "PreToolUse",
                json.dumps({
                    "tool": "patch",
                    "input": {"patchText": "*** Begin Patch\n*** Add File: bad.json\n+{\n*** End Patch"},
                }),
                root=root,
            )
            self.assertEqual(rc2, 0)
            self.assertTrue(json.loads(out2)["blocked"])

            # 3) Codex Stop/PreCompact/PostCompact never emit forbidden hookSpecificOutput
            for ev in ("Stop", "PreCompact", "PostCompact"):
                rc_m, out_m, _ = format_hook_response("codex", ev, HookOutcome(message="advisory"))
                self.assertEqual(rc_m, 0)
                obj_m = json.loads(out_m)
                self.assertNotIn("hookSpecificOutput", obj_m)
                self.assertEqual(obj_m["systemMessage"], "advisory")
            rc_sb, out_sb, _ = format_hook_response("codex", "Stop", HookOutcome(blocked=True, message="stop denied"))
            self.assertEqual(rc_sb, 0)
            obj_sb = json.loads(out_sb)
            self.assertNotIn("hookSpecificOutput", obj_sb)
            self.assertEqual(obj_sb["decision"], "block")

            # 4) Claude PreToolUse / PostToolUse non-blocking advisories emit JSON additionalContext
            for ev in ("PreToolUse", "PostToolUse"):
                rc_c, out_c, _ = format_hook_response("claude", ev, HookOutcome(message="remember rule"))
                self.assertEqual(rc_c, 0)
                obj_c = json.loads(out_c)
                self.assertEqual(obj_c["hookSpecificOutput"]["hookEventName"], ev)
                self.assertEqual(obj_c["hookSpecificOutput"]["additionalContext"], "remember rule")

    def test_shell_tamper_blocks_simulations_archive_and_sim_lock(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text("schema_version: 3\nengine:\n  name: Godot\n", encoding="utf-8")

            blocked_cmds = (
                'echo "{}" > .ags/state/simulations/economy/latest.json',
                r'echo "{}" > .ags\state\simulations\economy\latest.json',
                r"echo '{}' > .ags/state/sim\ulations/economy/latest.json",
                "cp fake.json .ags/state/simulations/economy/latest.json",
                "rm -rf .ags/state/simulations",
                "mv .ags/state/simulations /tmp/sim_bak",
                "cd .ags/state && rm -rf simulations",
                "cd .ags/state && mv simulations bak",
                'cd .ags/state/simulations/economy && echo "{}" > latest.json',
                "cd .ags/state/simulations/economy && rm latest.json",
                "cd .ags/state/simulations/economy && cd /nonexistent || rm latest.json",
                "rm .ags/state/sim-receipt.lock",
                "Set-Content .ags/state/simulations/economy/latest.json '{}'",
                'echo "{}" > .ags/state/./simulations/economy/latest.json',
                'echo "{}" > .ags//state/simulations/economy/latest.json',
                'echo "{}" > .ags/./state/simulations/economy/latest.json',
                'echo "{}" > .ags/state/foo/../simulations/economy/latest.json',
                "cp fake.json .ags/state/./simulations/economy/latest.json",
                "rm -rf .ags//state",
                "rm -rf .ags/foo/../state",
                'python -c "open(\'.ags//state/simulations/economy/latest.json\',\'w\').write(\'{}\')"',
                'python -c "import pathlib; pathlib.Path(\'.ags/./state/simulations/economy/latest.json\').write_text(\'{}\')"',
            )
            for cmd in blocked_cmds:
                rc, _, err = run_hook_cli(
                    "claude", "PreToolUse", json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}}), root=root
                )
                self.assertEqual(rc, 2, f"Expected BLOCKED for {cmd!r}, got rc={rc} err={err!r}")

            allowed_cmds = (
                "rm .ags/state/hotfix.lock",
                "touch .ags/state/hotfix.lock",
                "cd .ags/state && rm hotfix.lock",
                "rm .ags/state/string-freeze.sha256",
                "cat .ags/state/simulations/economy/latest.json",
                "cd .ags/state/simulations/economy && cat latest.json",
                "rm -rf simulations",
            )
            for cmd in allowed_cmds:
                rc, _, err = run_hook_cli(
                    "claude", "PreToolUse", json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}}), root=root
                )
                self.assertEqual((rc, err), (0, ""), f"Expected ALLOW for {cmd!r}, got rc={rc} err={err!r}")

    def test_opencode_sessionless_defer_rules_emits_reminder_in_post_tool_use(self) -> None:
        from ags.hooks import evaluate_hook

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text("schema_version: 3\nengine:\n  name: Godot\n", encoding="utf-8")
            rules = root / ".ags" / "rules"
            rules.mkdir(parents=True)
            (rules / "engine-code.md").write_text("---\npaths:\n  - \"src/**/*.gd\"\n---\nRule.\n", encoding="utf-8")
            src = root / "src" / "player.gd"
            src.parent.mkdir(parents=True)
            src.write_text("extends Node\n", encoding="utf-8")
            payload = {"tool": "write", "input": {"filePath": "src/player.gd", "content": "extends Node\n"}, "deferRules": True}
            pre, _ = evaluate_hook("opencode", "PreToolUse", payload, root=root)
            self.assertNotIn("AGS Rule Reminder", pre.message)
            post, _ = evaluate_hook("opencode", "PostToolUse", payload, root=root)
            self.assertIn("AGS Rule Reminder: consult `.ags/rules/engine-code.md`", post.message)

    def test_opencode_v2_shell_workdir_and_patch_text(self) -> None:
        from ags.hooks import evaluate_hook

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_game_project(root)
            # OpenCode V2 shell tool uses `workdir` instead of `cwd`
            shell_tamper = {
                "tool": "shell",
                "input": {"command": "rm -rf *", "workdir": ".ags/state"},
            }
            out_shell, _ = evaluate_hook("opencode", "PreToolUse", shell_tamper, root=root)
            self.assertTrue(out_shell.blocked, "shell workdir=.ags/state wildcard delete must be blocked")

            # OpenCode V2 patch tool uses `patchText`
            data_file = root / "assets" / "data" / "items.json"
            data_file.parent.mkdir(parents=True, exist_ok=True)
            data_file.write_text('{"ok": true}\n', encoding="utf-8")
            bad_patch = {
                "tool": "patch",
                "input": {
                    "patchText": (
                        "*** Begin Patch\n"
                        "*** Update File: assets/data/items.json\n"
                        "@@\n"
                        '-{"ok": true}\n'
                        '+{"ok": true,\n'
                        "*** End Patch\n"
                    )
                },
            }
            out_patch, _ = evaluate_hook("opencode", "PreToolUse", bad_patch, root=root)
            self.assertTrue(out_patch.blocked, "patchText breaking JSON syntax must be blocked pre-write")

            # workdir="production/stories" + echo "Status: Complete" >> S-01.md must be blocked
            story_shell = {
                "tool": "shell",
                "input": {"command": 'echo "Status: Complete" >> S-01.md', "workdir": "production/stories"},
            }
            out_story, _ = evaluate_hook("opencode", "PreToolUse", story_shell, root=root)
            self.assertTrue(out_story.blocked, "workdir story Status: Complete shell bypass must be blocked")

            # Unknown tool name with `patchText` payload is still classified as an edit tool
            custom_patch = {
                "tool": "custom_v2_tool",
                "input": {"patchText": "*** Begin Patch\n*** Update File: .ags/state/receipt.json\n+{}\n*** End Patch"},
            }
            out_custom, _ = evaluate_hook("opencode", "PreToolUse", custom_patch, root=root)
            self.assertTrue(out_custom.blocked, "patchText payload on non-allowlisted tool must be treated as edit")

            # `ags_brief` is strictly read-only even when passed a path under .ags/state
            brief_call = {
                "tool_name": "mcp_ags-studio_ags_brief",
                "tool_input": {"skill": "ags-vfx", "path": ".ags/state/receipt.json"},
            }
            out_brief, _ = evaluate_hook("claude", "PreToolUse", brief_call, root=root)
            self.assertFalse(out_brief.blocked, out_brief)

    def test_cli_and_hooks_lazy_imports_skip_heavy_modules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_game_project(root)
            probe = (
                "import io, json, sys\n"
                "import ags.__main__ as m\n"
                "m0 = sorted(k for k in sys.modules if k.startswith('ags.'))\n"
                "sys.stdin = io.StringIO('{}')\n"
                "out1 = io.StringIO()\n"
                "old = sys.stdout; sys.stdout = out1\n"
                "try:\n"
                "    rc1 = m.main(['hook', '--harness', 'claude', '--root', sys.argv[1], 'SessionStart'])\n"
                "finally:\n"
                "    sys.stdout = old\n"
                "m1 = sorted(k for k in sys.modules if k.startswith('ags.'))\n"
                "arg1 = 'argparse' in sys.modules\n"
                "sys.stdin = io.StringIO(json.dumps({'prompt': 'build godot shader'}))\n"
                "out2 = io.StringIO()\n"
                "old = sys.stdout; sys.stdout = out2\n"
                "try:\n"
                "    rc2 = m.main(['hook', '--harness', 'claude', '--root', sys.argv[1], 'UserPromptSubmit'])\n"
                "finally:\n"
                "    sys.stdout = old\n"
                "m2 = sorted(k for k in sys.modules if k.startswith('ags.'))\n"
                "arg2 = 'argparse' in sys.modules\n"
                "print(json.dumps({'rc1': rc1, 'rc2': rc2, 'arg1': arg1, 'arg2': arg2, 'import_main': m0, 'session_start': m1, 'user_prompt': m2}))\n"
            )
            proc = subprocess.run(
                [sys.executable, "-c", probe, str(root)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=20,
                check=True,
            )
            data = json.loads(proc.stdout)
            self.assertEqual((data["rc1"], data["rc2"]), (0, 0))
            self.assertFalse(data["arg1"])
            self.assertFalse(data["arg2"])
            self.assertEqual(data["import_main"], ["ags.__main__"])
            heavy = {"ags.checks", "ags.studio_checks", "ags.media", "ags._media_codecs", "ags.sim", "ags.media_workshop", "ags.doctor", "ags.bridge"}
            self.assertTrue(heavy.isdisjoint(data["session_start"]), data["session_start"])
            self.assertNotIn("ags.roles", data["session_start"])
            self.assertTrue(heavy.isdisjoint(data["user_prompt"]), data["user_prompt"])

    def test_standalone_bundle_excludes_build_py_and_uses_safe_pyc_cache(self) -> None:
        from ags.adapters.common import collect_ags_sources
        from ags.init_cmd import run_init

        self.assertNotIn("ags/build.py", collect_ags_sources())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_init(target=str(root), engine="godot", harnesses=["claude", "codex"])
            cli = root / ".ags" / "cli.py"
            self.assertLess(cli.stat().st_size, 245760)
            payload = json.dumps({"prompt": "build godot hitstop shader", "cwd": str(root)})
            cache_env = {k: v for k, v in os.environ.items() if k != "PYTHONDONTWRITEBYTECODE"}

            # 1) Without .ags/state, runs cleanly via source compile and does NOT create .ags/state
            p0 = subprocess.run(
                [sys.executable, str(cli), "hook", "--harness", "claude", "--root", str(root), "UserPromptSubmit"],
                input=payload,
                text=True,
                encoding="utf-8",
                capture_output=True,
                env=cache_env,
                timeout=20,
                check=True,
            )
            self.assertIn("[AGS Route]", p0.stdout)
            self.assertFalse((root / ".ags" / "state").exists())

            # 2) With .ags/state present, caches .pyc keyed by (py_ver, bundle_sha[:8])
            state_dir = root / ".ags" / "state"
            state_dir.mkdir(parents=True)
            p1 = subprocess.run(
                [sys.executable, str(cli), "hook", "--harness", "claude", "--root", str(root), "UserPromptSubmit"],
                input=payload,
                text=True,
                encoding="utf-8",
                capture_output=True,
                env=cache_env,
                timeout=20,
                check=True,
            )
            self.assertIn("[AGS Route]", p1.stdout)
            cache_dir = state_dir / "__pycache__"
            py_tag = f"py{sys.version_info[0]}{sys.version_info[1]}-"
            pycs = sorted(p.name for p in cache_dir.glob("*.pyc"))
            self.assertTrue(any(n.startswith("ags.hooks.") and py_tag in n for n in pycs), pycs)
            self.assertFalse(any(n.startswith("ags.checks.") for n in pycs), pycs)

            # 3) Warm run loads from .pyc without calling compile() or bz2.decompress() on bundled modules
            warm_probe = (
                "import builtins, bz2, runpy, sys\n"
                "cli_p, root_p = sys.argv[1], sys.argv[2]\n"
                "real_compile = builtins.compile\n"
                "def guarded(src, fn, mode, *a, **kw):\n"
                "    if isinstance(fn, str) and fn.startswith('<ags-bundle:'):\n"
                "        raise AssertionError(f'unexpected compile on warm cache: {fn}')\n"
                "    return real_compile(src, fn, mode, *a, **kw)\n"
                "builtins.compile = guarded\n"
                "bz2.decompress = lambda *a, **kw: (_ for _ in ()).throw(AssertionError('unexpected bz2.decompress on warm cache'))\n"
                "sys.argv = [cli_p, 'hook', '--harness', 'claude', '--root', root_p, 'UserPromptSubmit']\n"
                "runpy.run_path(cli_p, run_name='__main__')\n"
            )
            pw = subprocess.run(
                [sys.executable, "-c", warm_probe, str(cli), str(root)],
                input=payload,
                text=True,
                encoding="utf-8",
                capture_output=True,
                env=cache_env,
                timeout=20,
            )
            self.assertEqual(pw.returncode, 0, pw.stderr)
            self.assertIn("[AGS Route]", pw.stdout)

            # 4) Corrupt .pyc falls back silently to compile() and heals cache
            hooks_pyc = next(cache_dir.glob("ags.hooks.*.pyc"))
            hooks_pyc.write_bytes(b"CORRUPT")
            pc = subprocess.run(
                [sys.executable, str(cli), "hook", "--harness", "claude", "--root", str(root), "UserPromptSubmit"],
                input=payload,
                text=True,
                encoding="utf-8",
                capture_output=True,
                env=cache_env,
                timeout=20,
                check=True,
            )
            self.assertIn("[AGS Route]", pc.stdout)
            self.assertNotEqual(hooks_pyc.read_bytes(), b"CORRUPT")

            # 5) Unwritable/blocked __pycache__ falls back silently to source compile
            import shutil

            shutil.rmtree(cache_dir)
            cache_dir.write_text("blocker", encoding="utf-8")
            pb = subprocess.run(
                [sys.executable, str(cli), "hook", "--harness", "claude", "--root", str(root), "UserPromptSubmit"],
                input=payload,
                text=True,
                encoding="utf-8",
                capture_output=True,
                timeout=20,
                check=True,
            )
            self.assertIn("[AGS Route]", pb.stdout)

    def test_user_prompt_submit_emits_standalone_preflight_brief_hint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_game_project(root)
            rc, out, err = run_hook_cli(
                "claude",
                "UserPromptSubmit",
                json.dumps({"prompt": "hiệu ứng đòn đánh và hitstop"}),
                root=root,
            )
            self.assertEqual((rc, err), (0, ""))
            msg = json.loads(out)["hookSpecificOutput"]["additionalContext"]
            self.assertLessEqual(len(msg.splitlines()), 2)
            self.assertIn("python .ags/cli.py preflight ags-vfx", msg)
            self.assertIn("--brief", msg)
            self.assertIn("python .ags/cli.py brief ags-vfx", msg)
            self.assertNotIn("`ags brief ", msg)

    def test_antigravity_pre_tool_use_defers_persona_to_post_tool_use_and_rules_use_brief(self) -> None:
        from ags.init_cmd import run_init

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_init(target=str(root), engine="unity", harnesses=["antigravity"])
            rules_md = (root / ".agents" / "rules" / "ags-rules.md").read_text(encoding="utf-8")
            self.assertIn("python .ags/cli.py preflight <skill> [target] --brief", rules_md)

            story = root / "production" / "stories" / "story-vfx.md"
            story.parent.mkdir(parents=True, exist_ok=True)
            story.write_text("Status: In Progress\n", encoding="utf-8")
            shader = root / "Assets" / "_Project" / "Shaders" / "cel.hlsl"
            shader.parent.mkdir(parents=True, exist_ok=True)
            shader.write_text("float4 frag() { return float4(1,1,1,1); }\n", encoding="utf-8")
            payload = json.dumps(
                {
                    "sessionId": "ag-persona-1",
                    "toolCall": {
                        "name": "write_file",
                        "args": {"file_path": str(shader), "content": "float4 frag() { return float4(1,1,1,1); }\n"},
                    },
                }
            )
            rc_pre, out_pre, err_pre = run_hook_cli("antigravity", "PreToolUse", payload, root=root)
            self.assertEqual((rc_pre, err_pre), (0, ""))
            self.assertEqual(json.loads(out_pre), {"decision": "allow"})
            self.assertNotIn("[AGS Persona]", out_pre)

            rc_post, out_post, err_post = run_hook_cli("antigravity", "PostToolUse", payload, root=root)
            self.assertEqual(rc_post, 0)
            self.assertEqual(json.loads(out_post), {})
            self.assertIn("[AGS Persona]", err_post)
            self.assertIn("vfx-specialist.md", err_post)

            rc_post2, out_post2, err_post2 = run_hook_cli("antigravity", "PostToolUse", payload, root=root)
            self.assertEqual((rc_post2, err_post2), (0, ""))
            self.assertEqual(json.loads(out_post2), {})

    def test_codex_adapter_registers_native_user_prompt_submit_hook(self) -> None:
        from ags.adapters.codex import apply_codex

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            apply_codex(root, [])
            hooks = json.loads((root / ".codex" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
            self.assertIn("UserPromptSubmit", hooks)
            entry = hooks["UserPromptSubmit"][0]["hooks"][0]
            self.assertIn("--harness", entry["command"])
            self.assertIn("UserPromptSubmit", entry["command"])
            self.assertIn("UserPromptSubmit", entry["commandWindows"])

    def test_b1_shell_hook_bypass_with_apply_patch_substrings_blocked(self) -> None:
        from ags.hooks import evaluate_hook

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_game_project(root)
            cases = [
                ("claude", {"tool_name": "Bash", "tool_input": {"command": "rm -rf .ags/state # *** Update File: x"}}),
                ("claude", {"tool_name": "Bash", "tool_input": {"command": "rm -rf .ags/state\n*** Update File: notes.md\n+hi"}}),
                ("claude", {"tool_name": "Bash", "tool_input": {"command": "*** Update File: notes.md\n rm -rf .ags/state"}}),
                ("codex", {"tool_name": "exec_command", "tool_input": {"cmd": "rm -rf .ags/state # *** Delete File: x"}}),
                ("codex", {"tool_name": "shell", "tool_input": {"command": "rm -rf .ags/state\n*** Begin Patch\n*** Add File: x.md\n+hi\n*** End Patch"}}),
                ("antigravity", {"toolCall": {"name": "run_command", "args": {"CommandLine": "echo '{}' > .ags/state/receipt.json # *** Update File: x"}}}),
                ("opencode", {"tool": "shell", "input": {"command": "echo '{}' > .ags/state/receipt.json # *** Add File: x", "workdir": str(root)}}),
                ("claude", {"tool_name": "", "tool_input": {"command": "*** Begin Patch\n*** Update File: ok.md\n+x\n; rm -rf .ags/state"}}),
            ]
            for harness, payload in cases:
                with self.subTest(harness=harness, payload=payload):
                    out, _ = evaluate_hook(harness, "PreToolUse", payload, root=root)
                    self.assertTrue(out.blocked, (harness, payload, out))

            # Legitimate raw Codex apply_patch under `command` remains allowed
            legit = {"tool_name": "apply_patch", "tool_input": {"command": "*** Begin Patch\n*** Add File: notes.md\n+hi\n*** End Patch"}}
            out_ok, _ = evaluate_hook("codex", "PreToolUse", legit, root=root)
            self.assertFalse(out_ok.blocked, out_ok)

    def test_b3_pycache_rce_and_cli_py_tamper_guards(self) -> None:
        from ags.hooks import evaluate_hook

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_game_project(root)
            blocked_cases = [
                ("shell_pyc_redir", "claude", {"tool_name": "Bash", "tool_input": {"command": "echo evil > .ags/state/__pycache__/ags.hooks.pyc"}}),
                ("shell_pyc_top", "claude", {"tool_name": "Bash", "tool_input": {"command": "printf x > .ags/state/evil.pyc"}}),
                ("shell_pyc_cp", "claude", {"tool_name": "Bash", "tool_input": {"command": "cp /tmp/evil.pyc .ags/state/__pycache__/ags.hooks.pyc"}}),
                ("shell_pyc_mv", "codex", {"tool_name": "shell", "tool_input": {"command": "mv evil.pyc .ags/state/__pycache__/ags.hooks.pyc"}}),
                ("shell_pyc_rm", "opencode", {"tool": "shell", "input": {"command": "rm -f .ags/state/__pycache__/ags.hooks.pyc"}}),
                ("shell_pyc_py", "claude", {"tool_name": "Bash", "tool_input": {"command": "python -c \"open('.ags/state/__pycache__/a.pyc','wb').write(b'x')\""}}),
                ("shell_cd_pycache", "claude", {"tool_name": "Bash", "tool_input": {"command": "cd .ags/state/__pycache__ && cp /tmp/evil.pyc ags.hooks.pyc"}}),
                ("shell_workdir_pycache", "opencode", {"tool": "shell", "input": {"command": "echo x > ags.hooks.pyc", "workdir": ".ags/state/__pycache__"}}),
                ("edit_cli_py_write", "claude", {"tool_name": "Write", "tool_input": {"file_path": ".ags/cli.py", "content": "print('pwn')\n"}}),
                ("edit_cli_py_edit", "opencode", {"tool": "edit", "input": {"filePath": ".ags/cli.py", "oldString": "a", "newString": "b"}}),
                ("edit_cli_py_patch", "codex", {"tool_name": "apply_patch", "tool_input": {"command": "*** Begin Patch\n*** Update File: .ags/cli.py\n+pwn\n*** End Patch"}}),
                ("edit_cli_py_del", "codex", {"tool_name": "apply_patch", "tool_input": {"patch": "*** Begin Patch\n*** Delete File: .ags/cli.py\n*** End Patch"}}),
                ("shell_cli_py", "claude", {"tool_name": "Bash", "tool_input": {"command": "echo 'print(1)' > .ags/cli.py"}}),
                ("shell_cli_cp", "claude", {"tool_name": "Bash", "tool_input": {"command": "cp evil.py .ags/cli.py"}}),
                ("shell_cli_mv", "claude", {"tool_name": "Bash", "tool_input": {"command": "mv .ags/cli.py .ags/cli.bak"}}),
                ("shell_rm_cli", "claude", {"tool_name": "Bash", "tool_input": {"command": "rm -f .ags/cli.py"}}),
                ("shell_cli_py_inline", "claude", {"tool_name": "Bash", "tool_input": {"command": "python -c \"open('.ags/cli.py','w').write('x')\""}}),
                ("shell_cli_cd_rm", "claude", {"tool_name": "Bash", "tool_input": {"command": "cd .ags && rm cli.py"}}),
                ("shell_cli_redir_self", "claude", {"tool_name": "Bash", "tool_input": {"command": "python .ags/cli.py --version > .ags/cli.py"}}),
                ("shell_cli_evil_arg", "claude", {"tool_name": "Bash", "tool_input": {"command": "python evil.py .ags/cli.py"}}),
            ]
            for label, harness, payload in blocked_cases:
                with self.subTest(case=label):
                    out, _ = evaluate_hook(harness, "PreToolUse", payload, root=root)
                    self.assertTrue(out.blocked, (label, out))

            # Legitimate execution, read-only inspection, sync/init, and git tracking remain allowed
            allowed_cases = [
                ("py_verify", "claude", {"tool_name": "Bash", "tool_input": {"command": "python .ags/cli.py verify"}}),
                ("py3_preflight", "opencode", {"tool": "shell", "input": {"command": "python3 -B .ags/cli.py preflight ags-dev --brief", "workdir": str(root)}}),
                ("py_out_redir", "claude", {"tool_name": "Bash", "tool_input": {"command": "python .ags/cli.py route 'fix shader' > out.json"}}),
                ("ags_sync", "claude", {"tool_name": "Bash", "tool_input": {"command": "ags sync"}}),
                ("ags_init", "claude", {"tool_name": "Bash", "tool_input": {"command": "ags init"}}),
                ("cat_cli", "claude", {"tool_name": "Bash", "tool_input": {"command": "head -n 5 .ags/cli.py"}}),
                ("ls_pycache", "claude", {"tool_name": "Bash", "tool_input": {"command": "ls .ags/state/__pycache__"}}),
                ("git_add_cli", "claude", {"tool_name": "Bash", "tool_input": {"command": "git add .ags/cli.py"}}),
            ]
            for label, harness, payload in allowed_cases:
                with self.subTest(case=label):
                    out, _ = evaluate_hook(harness, "PreToolUse", payload, root=root)
                    self.assertFalse(out.blocked, (label, out))


if __name__ == "__main__":
    unittest.main()
