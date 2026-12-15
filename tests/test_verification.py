"""Verification evidence, input stability, and the standalone story gate."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ags.checks import compute_tree_hash, verify_project
from ags.init_cmd import run_init


class VerificationTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.receipt = self.root / ".ags" / "state" / "receipt.json"

    def configure(self, **commands: str) -> None:
        with (self.root / "project.yaml").open("a", encoding="utf-8") as config:
            config.write("\ncommands:\n")
            for name, script in commands.items():
                (self.root / f"{name}.py").write_text(script, encoding="utf-8")
                command = f'"{sys.executable}" -B {name}.py'
                config.write(f"  {name}: {json.dumps(command, ensure_ascii=False)}\n")

    def test_verify_invalidates_when_commands_test_changes_tree(self) -> None:
        self.configure(test="from pathlib import Path\nPath('bad.json').write_text('{')")
        before = compute_tree_hash(self.root)
        result = verify_project(self.root)
        self.assertEqual((self.root / "bad.json").read_text(), "{")
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["verification_tier"], "STATIC_ONLY")
        self.assertTrue(result["invalidated"])
        self.assertIn("inputs changed", " ".join(result["errors"]))
        self.assertEqual(result["tree_hash"], before)
        self.assertNotEqual(result["tree_hash"], compute_tree_hash(self.root))
        self.assertEqual(result, json.loads(self.receipt.read_text(encoding="utf-8")))
        recheck = verify_project(self.root, fast=True, write_receipt=False)
        self.assertEqual(recheck["capabilities"]["static"], "FAIL")
        self.assertIn("bad.json", " ".join(recheck["errors"]))

    def test_creating_and_replacing_test_reports_keeps_receipt_fresh(self) -> None:
        junit = '<?xml version="1.0" encoding="utf-8"?><testsuites><testsuite tests="1"/></testsuites>'
        nunit = '<test-run passed="1" failed="0"/>'
        self.configure(test=(
            "from pathlib import Path\n"
            "report = Path('test-results/results.xml')\n"
            "report.parent.mkdir(exist_ok=True)\n"
            f"report.write_text({nunit!r} if report.exists() else {junit!r}, encoding='utf-8')"
        ))
        before = compute_tree_hash(self.root)
        for engine, xml in (("none", junit), ("unity", nunit)):
            with self.subTest(engine=engine):
                result = verify_project(self.root, engine_override=engine)
                self.assertEqual((self.root / "test-results/results.xml").read_text(encoding="utf-8"), xml)
                self.assertEqual(result["verdict"], "PASS", result["errors"])
                self.assertEqual(result["verification_tier"], "FULL")
                self.assertFalse(result["invalidated"])
                self.assertEqual(result["tree_hash"], before)
                self.assertEqual(result["tree_hash_after"], before)
                self.assertEqual(compute_tree_hash(self.root), before)

    def test_tree_hash_includes_project_inputs_near_test_reports(self) -> None:
        for rel, content in (
            ("test-results/game.cs", "class Game {}"),
            ("test-results/settings.xml", "<settings/>"),
            ("test-results/broken.xml", "<test-run>"),
            ("Assets/test-results/game.cs", "class Game {}"),
            ("Assets/test-results/results.xml", "<test-run/>"),
            ("test-results-old/results.xml", "<testsuites/>"),
        ):
            with self.subTest(path=rel):
                path = self.root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                before = compute_tree_hash(self.root)
                path.write_text(content, encoding="utf-8")
                self.assertNotEqual(compute_tree_hash(self.root), before)

    def test_compiler_mutation_invalidates_before_tests_can_restore_source(self) -> None:
        (self.root / "game.py").write_text("score = 1", encoding="utf-8")
        self.configure(
            build="from pathlib import Path\nPath('game.py').write_text('score = 2')",
            test="from pathlib import Path\nPath('game.py').write_text('score = 1')",
        )
        result = verify_project(self.root, engine_override="unity", write_receipt=False)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(result["invalidated"])
        self.assertEqual(result["capabilities"]["tests"], "NOT VERIFIED")
        self.assertEqual((self.root / "game.py").read_text(), "score = 2")
        self.assertFalse(self.receipt.exists())

    def test_test_only_full_does_not_claim_compilation_or_gameplay(self) -> None:
        self.configure(test="assert 1 + 1 == 2")
        result = verify_project(self.root)
        self.assertEqual(result["verdict"], "PASS", result["errors"])
        self.assertEqual(result["verification_tier"], "FULL")
        test = next(c for c in result["checks"] if c["name"] == "project_commands_test")
        self.assertEqual(test["tier"], "test")
        self.assertEqual(result["capabilities"], {
            "static": "PASS", "tests": "PASS", "compilation": "NOT VERIFIED",
            "game_run": "NOT VERIFIED", "playtest": "NOT VERIFIED",
        })

    def test_compiler_only_full_and_fast_static_only(self) -> None:
        self.configure(build="import py_compile\npy_compile.compile('build.py', doraise=True)")
        fast = verify_project(self.root, engine_override="unity", fast=True)
        self.assertEqual(fast["verification_tier"], "STATIC_ONLY")
        self.assertFalse((self.root / "__pycache__").exists())
        result = verify_project(self.root, engine_override="unity")
        self.assertEqual(result["verdict"], "PASS", result["errors"])
        self.assertEqual(result["verification_tier"], "FULL")
        self.assertEqual(result["capabilities"]["compilation"], "PASS")
        self.assertEqual(result["capabilities"]["tests"], "NOT VERIFIED")
        self.assertEqual(result["capabilities"]["game_run"], "NOT VERIFIED")
        self.assertEqual(result["capabilities"]["playtest"], "NOT VERIFIED")

    def test_static_only_without_configured_commands(self) -> None:
        empty = verify_project(self.root, write_receipt=False)
        self.assertEqual(empty["capabilities"]["static"], "NOT VERIFIED")
        (self.root / "data.json").write_text("{}", encoding="utf-8")
        result = verify_project(self.root)
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["verification_tier"], "STATIC_ONLY")
        self.assertEqual(result["capabilities"], {
            "static": "PASS", "tests": "NOT VERIFIED", "compilation": "NOT VERIFIED",
            "game_run": "NOT VERIFIED", "playtest": "NOT VERIFIED",
        })

    def test_test_failure_overrides_passing_compiler(self) -> None:
        self.configure(build="pass", test="raise SystemExit(7)")
        result = verify_project(self.root, engine_override="unity")
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["verification_tier"], "STATIC_ONLY")
        self.assertIn("exit 7", result["errors"])
        self.assertEqual(result["capabilities"]["compilation"], "PASS")
        self.assertEqual(result["capabilities"]["tests"], "FAIL")

    def test_timeout_records_failed_test(self) -> None:
        self.configure(test="pass")
        with mock.patch("subprocess.run", side_effect=subprocess.TimeoutExpired("test", 90)):
            result = verify_project(self.root)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("timed out", " ".join(result["errors"]))
        self.assertEqual(result["capabilities"]["tests"], "FAIL")
        self.assertEqual(result["capabilities"]["compilation"], "NOT VERIFIED")

    def test_compiler_timeout_replaces_previously_passing_receipt(self) -> None:
        (self.root / "main.lua").write_text("return 1", encoding="utf-8")
        self.assertEqual(verify_project(self.root, fast=True)["verdict"], "PASS")
        with mock.patch("shutil.which", return_value="luac"), mock.patch(
            "subprocess.run", side_effect=subprocess.TimeoutExpired("luac", 10)
        ):
            result = verify_project(self.root)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["capabilities"]["compilation"], "FAIL")
        self.assertEqual(json.loads(self.receipt.read_text(encoding="utf-8")), result)

    def test_atomic_write_failure_preserves_previous_receipt_and_cleans_temp(self) -> None:
        verify_project(self.root)
        previous = self.receipt.read_bytes()
        (self.root / "bad.json").write_text("{", encoding="utf-8")
        with mock.patch("os.replace", side_effect=PermissionError), self.assertRaises(PermissionError):
            verify_project(self.root)
        self.assertEqual(self.receipt.read_bytes(), previous)
        self.assertEqual(list(self.receipt.parent.iterdir()), [self.receipt])

    def test_embedded_verify_and_story_gate_reject_valid_source_mutation(self) -> None:
        run_init(self.root, harnesses="claude", rigor="full", enable_mcp=False)
        story = self.root / "production" / "stories" / "S-01.md"
        story.parent.mkdir(parents=True, exist_ok=True)
        story.write_text("# Logic\nStatus: In Progress\n", encoding="utf-8")
        edit = json.dumps({"tool_name": "Edit", "tool_input": {
            "file_path": "production/stories/S-01.md", "old_string": "Status: In Progress",
            "new_string": "Status: Complete",
        }})
        hook = ("hook", "--harness", "claude", "PreToolUse")

        def cli(*args: str, stdin: str = "", code: int = 0) -> subprocess.CompletedProcess:
            proc = subprocess.run(
                [sys.executable, "-I", "-B", ".ags/cli.py", *args], cwd=self.root, input=stdin,
                capture_output=True, text=True, encoding="utf-8", timeout=30,
            )
            self.assertEqual(proc.returncode, code, proc.stderr or proc.stdout)
            return proc

        source = self.root / "game.py"
        source.write_text("score = 1", encoding="utf-8")
        self.configure(test="from game import score\nassert score == 1")
        passed = json.loads(cli("verify", "--json").stdout)
        self.assertEqual(passed["verification_tier"], "FULL")
        cli(*hook, stdin=edit)

        (self.root / "test.py").write_text("from pathlib import Path\nPath('game.py').write_text('score = 2')", encoding="utf-8")
        fast = json.loads(cli("verify", "--fast", "--no-receipt", "--json").stdout)
        self.assertEqual(fast["verification_tier"], "STATIC_ONLY")
        self.assertEqual(source.read_text(), "score = 1")
        self.assertEqual(json.loads(self.receipt.read_text(encoding="utf-8")), passed)

        failed = json.loads(cli("verify", "--json", code=1).stdout)
        self.assertEqual(source.read_text(), "score = 2")
        self.assertEqual(failed["verdict"], "FAIL")
        self.assertEqual(json.loads(self.receipt.read_text(encoding="utf-8")), failed)
        self.assertIn("receipt verdict is FAIL", cli(*hook, stdin=edit, code=2).stderr)
