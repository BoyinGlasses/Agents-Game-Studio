"""Exercise role routing through project preflight, the CLI and stdio MCP."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ags.adapters.common import bundle_standalone_cli
from ags.config import preflight
from tests.test_roles import REPO_ROOT, _setup_project


class TestPreflightRoles(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / "Test Game"
        self.root.mkdir()
        self.project = self.root / "project.yaml"
        self.local = self.root / "project.local.yaml"

    def test_cli_and_stdio_mcp_route_all_teams_and_explicit_root(self):
        _setup_project(self.root)
        bundle = self.root / ".ags/cli.py"
        bundle_standalone_cli(bundle)

        def both(skill, target, root=None):
            args = {"skill": skill, "target": target}
            cmd = [sys.executable, "-B", str(REPO_ROOT / "ags_cli.py"), "preflight", skill, target]
            if root:
                args["root"] = str(root)
                cmd.extend(["--root", str(root)])
            cli = json.loads(subprocess.check_output(cmd, cwd=self.root, timeout=20))
            request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                       "params": {"name": "ags_preflight", "arguments": args}}
            response = json.loads(subprocess.check_output(
                [sys.executable, "-B", str(bundle), "mcp"], cwd=self.root,
                input=(json.dumps(request) + "\n").encode(), timeout=20,
            ))
            self.assertFalse(response["result"]["isError"])
            self.assertEqual(cli, json.loads(response["result"]["content"][0]["text"]))
            self.assertEqual(cli["project_root"], (root or self.root).as_posix())
            self.assertEqual(cli["target"], target)
            return cli["roles"]

        for domain, member in (
            ("audio", "localization-lead"), ("combat", "code-reviewer"), ("level", "asset-pipeline-artist"),
            ("live-ops", "writer"), ("narrative", "level-designer"), ("polish", "lighting-artist"),
            ("qa", "qa-lead"), ("release", "technical-director"), ("ui", "unity-ui-specialist"),
        ):
            with self.subTest(domain=domain):
                roles = both("ags-team", f"{domain} src/ui/Hud.cs")
                self.assertEqual(roles["domain"], domain)
                self.assertEqual(roles["team_size"], "studio")
                self.assertIn(member, roles["roster"]["active"])

        other = self.root / "Other"
        other.mkdir()
        _setup_project(other, engine="Godot", rigor="minimal")
        dev = both("ags-dev", r"src\ui\Menu.cs", other)
        self.assertIn("godot-csharp-specialist", dev["roster"]["active"])
        gate = both("ags-gate", "Production --review=lean", other)
        self.assertEqual(gate["review_mode"], "lean")
        self.assertEqual(gate["phase_panel"], ["producer"])
        story = self.root / "production/stories/story-02.md"
        story.parent.mkdir(parents=True)
        story.write_text("Type: UI\n")
        verify = both("ags-verify", "production/stories/story-02.md")
        self.assertIn("visual-critic", verify["roster"]["required_review"])
        self.assertEqual(both("ags-verify", str(story), other)["roster"]["required_review"], [])

        # External sibling root outside the MCP server workspace is rejected with -32602
        outside = self.root.parent / "Outside"
        outside.mkdir()
        _setup_project(outside, engine="Godot", rigor="minimal")
        esc_req = {"jsonrpc": "2.0", "id": 9, "method": "tools/call",
                   "params": {"name": "ags_preflight", "arguments": {"skill": "ags-dev", "root": str(outside)}}}
        esc_resp = json.loads(subprocess.check_output(
            [sys.executable, "-B", str(bundle), "mcp"], cwd=self.root,
            input=(json.dumps(esc_req) + "\n").encode(), timeout=20,
        ))
        self.assertEqual(esc_resp["error"]["code"], -32602, esc_resp)

    def test_positional_project_and_effective_system_workflow(self):
        self.project.write_text("modes: {rigor: minimal}\nworkflow_overrides: {system_overrides: {ai: studio}}\n")
        self.local.write_text("modes: {review_mode: lean, workflow: standard}\nteam: {size: small}\n")
        legacy = preflight("gate", str(self.root))
        self.assertEqual(legacy["project_root"], self.root.as_posix())
        self.assertIsNone(legacy["system"])
        self.assertEqual(legacy["roles"]["team_size"], "small")
        self.assertEqual(legacy["roles"]["phase_panel"], ["producer"])
        gate = preflight("gate", "ai", self.root)
        self.assertEqual(gate["system"], "ai")
        self.assertEqual(gate["roles"]["review_mode"], "lean")
        self.assertEqual(gate["roles"]["phase_panel"],
                         ["creative-director", "technical-director", "producer", "visual-critic"])
        self.assertEqual(preflight("gate", "ai --review full", self.root)["effective_workflow"], "full")
        self.assertEqual(preflight("gate", "ai --review solo", self.root)["roles"]["phase_panel"], [])

    def test_language_specialists_and_file_extension(self):
        self.project.write_text("engine: {name: Godot, language: GDScript}\n")
        self.local.write_text("engine: {language: C#}\nspecialists: {code: godot-csharp-specialist}\n")
        dev = preflight("dev", root=self.root)["roles"]
        self.assertIn("godot-gdscript-specialist", dev["roster"]["requested"])
        self.assertNotIn("godot-csharp-specialist", dev["roster"]["requested"])
        self.project.write_text("engine: {name: Godot, language: GDScript}\nspecialists: {code: godot-gdextension-specialist}\n")
        self.assertIn("godot-gdextension-specialist", preflight("dev", root=self.root)["roles"]["missing"])
        file = preflight("dev", "src/Menu.cs", self.root)["roles"]
        self.assertIn("godot-csharp-specialist", file["missing"])
        self.assertNotIn("godot-gdextension-specialist", file["missing"])

    def test_only_named_project_story_controls_signoff_and_ownership(self):
        _setup_project(self.root, engine="Godot")
        self.local.write_text("modes: {review_mode: solo}\n")
        path = "production/epics/menu/story-01.md"
        story = self.root / path
        story.parent.mkdir(parents=True)
        text = "- **Type**: `Audio`\n- **Handoff Class**: `Player-facing`\n"
        story.write_text(text)
        outside = self.root.parent / "story-01.md"
        outside.write_text(text)
        (self.root / "notes.md").write_text(text)
        for target in (None, "story-01.md", "notes.md", "../story-01.md", str(outside)):
            with self.subTest(target=target):
                self.assertEqual(preflight("verify", target, self.root)["roles"]["required_review"], [])
        for skill, target in (("verify", path), ("verify", f"story {path} --review solo"),
                              ("verify", f'story "{story}"'), ("team", f"qa: {path}"),
                              ("team", f"qa {path}"), ("qa", str(story))):
            with self.subTest(skill=skill, target=target):
                roles = preflight(skill, target, self.root)["roles"]
                self.assertEqual(roles["roster"]["required_review"], ["visual-critic", "creative-director"])
        self.local.write_text("creative: {strict_visual_gate: false}\n")
        self.project.write_text(self.project.read_text() + "qa: {level: minimal}\n")
        verify = preflight("verify", path, self.root)["roles"]
        self.assertEqual(verify["roster"]["required_review"], ["code-reviewer"])
        self.assertIn("visual-critic", [role["name"] for role in verify["consult"]])
        story.write_text("Story Type: Config/Data\n")
        dev = preflight("dev", "implement " + path.replace("/", "\\"), self.root)["roles"]
        self.assertEqual(dev["engine"], [])
        self.assertEqual([role["name"] for role in dev["primary"]], ["gameplay-coder"])

    def test_release_distinguishes_online_services_from_multiplayer(self):
        security = {"security-engineer"}
        multiplayer = security | {"network-programmer"}
        self.local.write_text("platform: {online: true, multiplayer: true, player_data: true}\n")
        for config, expected in (
            ("platform: {online: false, multiplayer: false, player_data: false}", set()),
            ("platform: {online: true}", security), ("platform: {player_data: true}", security),
            ("platform: {multiplayer: true}", multiplayer), ("network: {topology: rollback}", multiplayer),
            ("platform: {multiplayer: false, online: true}\nnetwork: {topology: dedicated-server}", security),
            ("platform: {online: no, multiplayer: invalid, player_data: 'false'}", set()),
        ):
            with self.subTest(config=config):
                self.project.write_text(f"team: {{size: studio}}\n{config}\n")
                roles = preflight("team", "release", self.root)["roles"]
                self.assertEqual(set(roles["roster"]["required_review"]) & multiplayer, expected)
