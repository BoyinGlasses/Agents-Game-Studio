"""Session isolation and writer handoff across native hook payloads."""

import json
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ags.adapters.common import bundle_standalone_cli
from ags.adapters.opencode import apply_opencode
from ags.hooks import evaluate_hook, run_hook_cli


UI = "src/ui/hud.gd"
STORY = "production/stories/story-hud.md"
OWNER = {"session_id": "dev", "task_id": "draw", "story_id": STORY}
EDIT = {"tool": "write", "input": {"filePath": UI, "content": "extends Node\n"}}


def project(root):
    (root / "project.yaml").write_text(
        "schema_version: 3\nengine:\n  name: Godot\nmodes:\n  rigor: full\n", encoding="utf-8",
    )
    story = root / STORY
    story.parent.mkdir(parents=True)
    story.write_text("Status: In Progress\n", encoding="utf-8")
    core = Path(__file__).resolve().parents[1] / "core"
    for folder, source in (("roles", "agents/lenses/ui-programmer.md"), ("rules", "rules/ui-code.md")):
        directory = root / ".ags" / folder
        directory.mkdir(parents=True)
        shutil.copy(core / source, directory)


class SessionOwnershipTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        project(self.root)

    def test_each_session_gets_one_ui_hint_per_harness_and_project(self):
        calls = {
            "codex": ("session_id", {"tool_name": "Write", "tool_input": {"file_path": UI}}),
            "claude": ("session_id", {"tool_name": "Edit", "tool_input": {"file_path": UI}}),
            "opencode": ("sessionID", {"tool": "edit", "input": {"filePath": UI}}),
            "antigravity": ("sessionId", {"toolCall": {"name": "write_file", "args": {"Path": UI}}}),
        }
        for harness, (key, call) in calls.items():
            for sid, first in (("a/b", True), ("a_b", True), ("a/b", False)):
                with self.subTest(harness=harness, session=sid):
                    identity = json.dumps({key: sid})
                    run_hook_cli(harness, "SessionStart", identity, root=self.root)
                    payload = json.dumps({key: sid, **call})
                    deferred = harness == "antigravity"
                    for attempt in range(2):
                        rc, out, err = run_hook_cli(harness, "PreToolUse", payload, root=self.root)
                        self.assertEqual(rc, 0, err)
                        expected_pre = 0 if deferred else int(first and not attempt)
                        self.assertEqual((out + err).count("ui-programmer.md"), expected_pre, out + err)
                        if harness in ("codex", "opencode"):
                            self.assertEqual((out + err).count("ui-code.md"), int(first and not attempt), out + err)
                    # PostToolUse shares session dedupe state with PreToolUse; Antigravity emits deferred persona here once.
                    for post_attempt in range(2):
                        rc, out, err = run_hook_cli(harness, "PostToolUse", payload, root=self.root)
                        self.assertEqual(rc, 0, err)
                        expected_post = int(first and not post_attempt) if deferred else 0
                        self.assertEqual((out + err).count("ui-programmer.md"), expected_post, out + err)
                    run_hook_cli(harness, "Stop", identity, root=self.root)

        self.assertFalse((self.root / ".ags/state/session-rules-seen.json").exists())
        # Direct PostToolUse without prior PreToolUse still emits once and dedupes within its session.
        direct_payload = json.dumps({"sessionID": "post-only", **calls["opencode"][1]})
        self.assertIn("ui-programmer.md", run_hook_cli("opencode", "PostToolUse", direct_payload, root=self.root)[1])
        self.assertNotIn("ui-programmer.md", run_hook_cli("opencode", "PostToolUse", direct_payload, root=self.root)[1])
        other = self.root / "other"
        other.mkdir()
        project(other)
        payload = json.dumps({"sessionID": "a/b", **calls["opencode"][1]})
        self.assertIn("ui-programmer.md", run_hook_cli("opencode", "PostToolUse", payload, root=other)[1])

    def hook(self, payload, event="PreToolUse", harness="opencode"):
        return evaluate_hook(harness, event, payload, root=self.root)[0]

    def test_hooks_carry_ids_and_normalized_paths_including_both_sides_of_move(self):
        payload = {
            "sessionId": "dev", "editedPaths": ["./src/ui/icon.gd", UI],
            "toolCall": {"name": "move_file", "taskId": "draw", "args": {
                "storyID": STORY, "source": str(self.root / UI), "destination": r"src\ui\new.gd",
            }},
        }
        for event in ("PreToolUse", "PostToolUse"):
            out = self.hook(payload, event, "antigravity")
            self.assertFalse(out.blocked, out.message)
            self.assertIsNotNone(getattr(out, "scope", None))
            scope = out.scope
            self.assertEqual((scope.harness, scope.session_id, scope.task_id, scope.story_id),
                             ("antigravity", "dev", "draw", STORY))
            self.assertCountEqual(scope.edited_paths, [UI, "src/ui/new.gd", "src/ui/icon.gd"])
        for path in (UI, "src/ui/new.gd", "src/ui/icon.gd"):
            self.assertTrue(self.hook({**OWNER, "task_id": "other", "tool": "edit", "input": {"path": path}}).blocked)

    def test_mcp_wrapper_scope_survives_argument_unwrapping(self):
        envelope = {"sessionID": "native", "tool_name": "call_mcp_tool", "tool_input": {
            **OWNER, "ToolName": "write_file", "Arguments": json.dumps({"path": UI}),
        }}
        out = self.hook(envelope)
        self.assertFalse(out.blocked, out.message)
        self.assertIn(STORY, self.hook({"sessionID": "native"}, "SessionStart").message)
        self.assertTrue(self.hook({**OWNER, **EDIT}).blocked)

    def test_one_writer_per_task_and_path_across_harnesses_with_native_denials(self):
        self.assertFalse(self.hook({**OWNER, **EDIT}).blocked)
        other = {**OWNER, "session_id": "other", "task_id": "icons"}
        self.assertFalse(self.hook({**other, "tool": "read", "input": {"filePath": UI}}).blocked)
        for harness in ("codex", "claude", "opencode", "antigravity"):
            with self.subTest(harness=harness):
                rc, out, err = run_hook_cli(harness, "PreToolUse", json.dumps({**other, **EDIT}), root=self.root)
                self.assertIn("conflict", out + err)
                self.assertIn("draw", out + err)
                self.assertIn(UI, out + err)
                if harness == "claude":
                    self.assertEqual(rc, 2)
                elif harness == "codex":
                    self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "deny")
                elif harness == "antigravity":
                    self.assertEqual(json.loads(out)["decision"], "deny")
                else:
                    self.assertTrue(json.loads(out)["blocked"])
        self.assertTrue(self.hook({**OWNER, **EDIT}, harness="claude").blocked)
        self.assertTrue(self.hook({**other, "tool": "write", "input": {"path": "src/ui/icon.gd"}, "task_id": "draw"}).blocked)
        self.assertFalse(self.hook({**other, "tool": "write", "input": {"path": "src/ui/icon.gd"}}).blocked)

    def test_failed_batch_does_not_claim_free_files_or_consume_reminders(self):
        self.assertFalse(self.hook({**OWNER, **EDIT}).blocked)
        other = {"session_id": "other", "task_id": "art"}
        batch = {**other, "tool": "apply_edits", "input": {"edits": [
            {"path": "src/ui/free.gd"}, {"path": "src/game/../ui/hud.gd"},
        ]}}
        self.assertTrue(self.hook(batch).blocked)
        free = {**other, "task_id": "free", "tool": "write", "input": {"path": "src/ui/free.gd"}}
        out = self.hook(free)
        self.assertFalse(out.blocked, out.message)
        self.assertIn("ui-code.md", out.message)

    def test_declared_writes_share_claims_with_native_edits_but_reads_do_not(self):
        reader = self.hook({**OWNER, "tool": "read", "input": {"filePath": UI}})
        self.assertFalse(reader.blocked)
        self.assertEqual(reader.scope.edited_paths, ())
        writer = {"session_id": "bulk", "story_id": STORY, "edited_paths": [UI],
                  "tool": "shell", "input": {"command": "format-ui"}}
        self.assertFalse(self.hook(writer).blocked)
        self.assertTrue(self.hook({**OWNER, **EDIT}).blocked)
        self.hook({"session_id": "bulk", "story_id": STORY}, "Stop")
        self.assertFalse(self.hook({**OWNER, **EDIT}).blocked)

    def test_extra_paths_reserve_files_without_inventing_empty_write_bodies(self):
        batch = {**OWNER, **EDIT, "edited_paths": ["data/ui.json"]}
        accepted = self.hook(batch)
        self.assertFalse(accepted.blocked, accepted.message)
        other = {"session_id": "bob", "task_id": "icons", "tool": "write",
                 "input": {"filePath": "data/ui.json", "content": "{}"}}
        self.assertTrue(self.hook(other).blocked)
        self.assertTrue(self.hook({**batch, "edited_paths": [".ags/state/receipt.json"]}).blocked)

    def test_scoped_edits_require_project_paths(self):
        for raw in ("../outside.md", str(self.root.parent / "outside.md"), "", "."):
            with self.subTest(path=raw):
                out = self.hook({**OWNER, "tool": "edit", "input": {"path": raw}})
                self.assertTrue(out.blocked, out)
        self.assertFalse(self.hook({**OWNER, **EDIT, "session_id": "other"}).blocked)

    def test_symlink_aliases_cannot_escape_project_or_split_ownership(self):
        (self.root / "src/ui").mkdir(parents=True)
        try:
            (self.root / "outside").symlink_to(self.root.parent, target_is_directory=True)
            (self.root / "alias").symlink_to(self.root / "src/ui", target_is_directory=True)
        except OSError as exc:
            self.skipTest(f"Cannot create symlinks: {exc}")
        self.assertTrue(self.hook({**OWNER, **EDIT, "edited_paths": ["outside/notes.md"]}).blocked)
        self.assertFalse(self.hook({**OWNER, **EDIT}).blocked)
        alias = {"tool": "edit", "input": {"path": "alias/hud.gd"}, "session_id": "B", "task_id": "other"}
        self.assertTrue(self.hook(alias).blocked)

    def test_compaction_and_interrupted_stop_keep_the_task_until_explicit_handoff(self):
        self.assertFalse(self.hook({**OWNER, **EDIT}).blocked)
        self.hook({**OWNER, "interrupted": True}, "Stop")
        for event in ("PreCompact", "PostCompact", "SessionStart"):
            summary = self.hook({"session_id": "dev"}, event).message
            self.assertIn("draw", summary)
            self.assertIn(UI, summary)
            self.assertNotIn(UI, self.hook({"session_id": "dev", "task_id": "other"}, event).message)
        other = {**OWNER, **EDIT, "session_id": "other"}
        self.assertTrue(self.hook(other).blocked)
        self.hook({**OWNER, "hookEventName": "Stop"}, "checkpoint_sync")
        self.assertFalse(self.hook(other).blocked)

    def test_denied_edits_never_reserve_paths_or_borrow_another_active_story(self):
        wrong = "production/stories/story-save.md"
        (self.root / wrong).write_text("Status: Ready\n<!--\nStatus: In Progress\n-->\n", encoding="utf-8")
        rejected = self.hook({**OWNER, **EDIT, "story_id": wrong})
        self.assertTrue(rejected.blocked)
        self.assertIn("code_root guard", rejected.message)
        combined = {**OWNER, **EDIT, "input": {**EDIT["input"], "verify": "rm .ags/state/receipt.json"}}
        self.assertTrue(self.hook(combined).blocked)
        valid = self.hook({**OWNER, **EDIT, "session_id": "other"})
        self.assertFalse(valid.blocked, valid.message)

    def test_simultaneous_writers_have_one_winner_and_one_session_hint(self):
        barrier = threading.Barrier(4)

        def compete(i):
            barrier.wait(timeout=10)
            return self.hook({**OWNER, **EDIT, "session_id": str(i), "task_id": str(i)})

        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(compete, range(4)))
            hints = list(pool.map(lambda _: self.hook({"session_id": "read", **EDIT}, "PostToolUse"), range(4)))
        self.assertEqual(sum(not out.blocked for out in results), 1, results)
        self.assertEqual(sum("conflict" in out.message for out in results), 3, results)
        self.assertEqual(sum("ui-programmer.md" in out.message for out in hints), 1)

    def test_interrupted_bundled_hook_resumes_and_only_owner_can_release(self):
        cli = self.root / ".ags/cli.py"
        bundle_standalone_cli(cli)
        state = self.root / "production/session-state/active.md"
        state.parent.mkdir(parents=True)
        decision = b"<!-- CHECKPOINT -->\nNext: play approved HUD\n<!-- /CHECKPOINT -->\n"
        state.write_bytes(decision)

        def run(event, payload):
            proc = subprocess.run([sys.executable, "-B", str(cli), "hook", "--harness", "opencode", event],
                                  input=json.dumps(payload), cwd=self.root, capture_output=True, text=True,
                                  encoding="utf-8", timeout=15)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            return json.loads(proc.stdout)

        self.assertIn("ui-code.md", run("PreToolUse", {**OWNER, **EDIT})["additionalContext"])
        # Process exits before PostToolUse or Stop. A new process must recover the same claim.
        competitor = {**OWNER, "session_id": "next"}
        self.assertTrue(run("PreToolUse", {**competitor, **EDIT})["blocked"])
        summary = run("SessionStart", {"session_id": "dev"})["additionalContext"]
        for item in ("draw", STORY, UI, "play approved HUD"):
            self.assertIn(item, summary)
        self.assertLessEqual(len(summary.splitlines()), 12)
        self.assertNotIn(UI, self.hook(competitor, "SessionStart").message)
        resumed = run("PreToolUse", {**OWNER, **EDIT})
        self.assertTrue(resumed["allow"], resumed)
        self.assertNotIn("ui-code.md", resumed["additionalContext"])
        self.hook(OWNER, "PreCompact")
        self.hook({**OWNER, "hook_event_name": "PostCompact"}, "checkpoint_sync")
        for wrong in ({}, {"session_id": "dev"}, competitor, {**OWNER, "task_id": "wrong"}, {**OWNER, "story_id": "wrong"}):
            self.hook(wrong, "Stop")
        self.hook(OWNER, "Stop", "claude")
        self.assertTrue(self.hook({**competitor, **EDIT}).blocked)
        run("Stop", OWNER)
        self.assertTrue(run("PreToolUse", {**competitor, **EDIT})["allow"])
        self.hook(OWNER, "Stop")  # A delayed duplicate must leave the new owner intact.
        self.assertTrue(self.hook({**OWNER, **EDIT}).blocked)
        self.assertEqual(state.read_bytes(), decision)

    def test_corrupt_state_blocks_scoped_writes_but_keeps_advisories_and_unscoped_edits(self):
        db = self.root / ".ags/state/hook-sessions.sqlite3"
        db.parent.mkdir(parents=True)
        db.write_bytes(b"damaged state")
        self.assertTrue(self.hook({**OWNER, **EDIT}).blocked)
        self.assertFalse(self.hook(EDIT).blocked)
        self.assertIn("ui-programmer.md", self.hook({**OWNER, **EDIT}, "PostToolUse").message)
        self.assertEqual(db.read_bytes(), b"damaged state")
        self.assertTrue(self.hook({"tool": "shell", "input": {"command": "rm .ags/state/hook-sessions.sqlite3"}}).blocked)

    @unittest.skipUnless(shutil.which("node"), "Node required for OpenCode plugin")
    def test_opencode_forwards_metadata_and_delivers_hints_through_both_plugin_apis(self):
        version = subprocess.check_output(["node", "-p", "process.versions.node"], text=True, encoding="utf-8")
        ver_tuple = tuple(map(int, version.split(".")[:2]))
        if ver_tuple < (22, 6):
            self.skipTest("TypeScript requires Node 22.6+")
        apply_opencode(self.root, [])
        bundle_standalone_cli(self.root / ".ags/cli.py")
        script = """
            import plugin from './.opencode/plugins/ags-hooks.ts';
            import assert from 'node:assert/strict';
            const hooks = {};
            const register = {hook: async (name, fn) => hooks[name] = fn};
            const cleanup = await plugin.setup({directory: process.cwd(), session: register, tool: register});
            const event = {sessionID: 'A', id: '1', taskID: 'draw', storyID: 'production/stories/story-hud.md',
                           editedPaths: ['notes.md'], tool: 'edit', input: {filePath: 'src/ui/hud.gd'}};
            await hooks['execute.before'](event);
            const next = {...event, sessionID: 'B', taskID: 'other', input: {filePath: 'notes.md'}};
            await assert.rejects(hooks['execute.before'](next), /conflict/);
            const context = {sessionID: 'A', system: []};
            await hooks.context(context);
            assert.match(context.system[0].text, /draw.*story-hud.md/);
            const after = {...event, result: {output: 'saved'}};
            await hooks['execute.after'](after);
            assert.match(after.result.output, /ui-programmer.md/);
            assert.match(after.result.output, /ui-code.md/);
            const v1 = await plugin.server({directory: process.cwd()});
            const result = {output: 'saved'};
            await v1['tool.execute.after']({sessionID: 'B', tool: 'edit', args: event.input}, result);
            assert.match(result.output, /ui-programmer.md/);
            await v1.event({event: {type: 'session.idle', properties: {sessionID: 'A'}}});
            await v1.event({event: {type: 'session.idle', properties: {...event, interrupted: true}}});
            await assert.rejects(v1['tool.execute.before'](next, {args: next.input}), /conflict/);
            await v1.event({event: {type: 'session.idle', properties: event}});
            await v1.event({event: {type: 'session.created', properties: {info: {id: 'B', parentID: 'A'}}}});
            await v1['tool.execute.before'](next, {args: next.input});
            await v1.event({event: {type: 'session.idle', properties: next}});
            await hooks['execute.before'](event);
            cleanup();
        """
        node_cmd = ["node"]
        if (22, 6) <= ver_tuple < (22, 18):
            node_cmd.append("--experimental-strip-types")
        node_cmd.extend(["--input-type=module", "-e", script])
        proc = subprocess.run(node_cmd, cwd=self.root, capture_output=True, text=True, encoding="utf-8", timeout=45)
        self.assertEqual(proc.returncode, 0, proc.stderr)
