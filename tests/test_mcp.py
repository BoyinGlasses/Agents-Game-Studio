"""Focused regression tests for ags.mcp (10 tools including ags_brief and JSON-RPC error codes)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ags.mcp import MCP_TOOLS, handle_mcp_request


class TestMcpBriefAndErrorCodes(unittest.TestCase):
    """Verify ags_brief tool registration/execution and strict -32602 vs -32603 semantics."""

    def test_tools_list_exposes_ten_tools_including_ags_brief(self) -> None:
        resp = handle_mcp_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        self.assertIsNotNone(resp)
        tools = resp["result"]["tools"]
        names = {t["name"] for t in tools}
        self.assertEqual(len(tools), 10)
        self.assertEqual(
            names,
            {
                "ags_preflight",
                "ags_route",
                "ags_brief",
                "ags_verify",
                "ags_check",
                "ags_simulate",
                "ags_doctor",
                "ags_bridge_call",
                "ags_media_check",
                "ags_media_process",
            },
        )
        brief_spec = next(t for t in MCP_TOOLS if t["name"] == "ags_brief")
        self.assertEqual(brief_spec["inputSchema"]["required"], ["skill"])

    def test_ags_brief_compiles_role_brief_with_optional_overrides(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text(
                "schema_version: 3\nproject:\n  name: BriefDemo\nengine:\n  name: Godot\n",
                encoding="utf-8",
            )
            resp = handle_mcp_request(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "ags_brief",
                        "arguments": {
                            "skill": "ags-vfx",
                            "role": "tech-artist",
                            "lenses": ["lighting-artist"],
                            "target": "combat",
                            "mode": "shader-recipe",
                        },
                    },
                },
                default_root=root,
            )
            self.assertIsNotNone(resp)
            self.assertFalse(resp["result"]["isError"])
            payload = json.loads(resp["result"]["content"][0]["text"])
            self.assertEqual(payload["skill"], "ags-vfx")
            self.assertEqual(payload["role"], "tech-artist")
            self.assertEqual(payload["mode"], "shader-recipe")
            self.assertIn("lighting-artist", payload["lenses"])
            self.assertIn("# AGS Brief: ags-vfx/shader-recipe", payload["brief"])
            self.assertIn("creative_dna", payload)
            self.assertIn("craft_checklist", payload)

    def test_json_rpc_error_codes_distinguish_unknown_invalid_and_internal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text("schema_version: 3\nengine:\n  name: Godot\n", encoding="utf-8")

            # -32601 for unknown tool
            unk = handle_mcp_request(
                {"jsonrpc": "2.0", "id": 10, "method": "tools/call", "params": {"name": "ags_nonexistent"}},
                default_root=root,
            )
            self.assertEqual(unk["error"]["code"], -32601)

            # -32602 strictly for ValueError / TypeError / invalid params
            bad_cases = [
                {"name": "ags_brief", "arguments": {"skill": ""}},
                {"name": "ags_brief", "arguments": {"skill": "ags-dev", "lenses": "vfx-specialist"}},
                {"name": "ags_brief", "arguments": {"skill": "ags-dev", "role": 123}},
                {"name": "ags_brief", "arguments": "not-an-object"},
                {"name": "ags_check", "arguments": {"subcommand": "bogus-check"}},
            ]
            for idx, params in enumerate(bad_cases, start=20):
                with self.subTest(params=params):
                    resp = handle_mcp_request(
                        {"jsonrpc": "2.0", "id": idx, "method": "tools/call", "params": params},
                        default_root=root,
                    )
                    self.assertEqual(resp["error"]["code"], -32602, resp)

            # -32603 for unexpected runtime / OS / internal exceptions
            for idx, (target_fn, exc) in enumerate(
                [
                    ("ags.mcp.compile_role_brief", OSError("disk read failure")),
                    ("ags.mcp.run_doctor", RuntimeError("unexpected crash")),
                    ("ags.mcp.route_request", PermissionError("access denied")),
                    ("ags.mcp.preflight", KeyError("internal missing key")),
                ],
                start=40,
            ):
                tool = (
                    "ags_brief"
                    if "compile_role_brief" in target_fn
                    else ("ags_doctor" if "run_doctor" in target_fn else ("ags_route" if "route_request" in target_fn else "ags_preflight"))
                )
                args = {"skill": "ags-dev"} if tool in ("ags_brief", "ags_preflight") else ({"request": "test"} if tool == "ags_route" else {})
                with self.subTest(exc=type(exc).__name__), patch(target_fn, side_effect=exc):
                    resp = handle_mcp_request(
                        {"jsonrpc": "2.0", "id": idx, "method": "tools/call", "params": {"name": tool, "arguments": args}},
                        default_root=root,
                    )
                    self.assertEqual(resp["error"]["code"], -32603, resp)

    def test_mcp_root_argument_cannot_escape_workspace_or_target_ags_internal_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            proj = base / "proj"
            proj.mkdir()
            (proj / "project.yaml").write_text("schema_version: 3\nengine:\n  name: Godot\n", encoding="utf-8")
            (proj / ".ags" / "state").mkdir(parents=True)

            outside = base / "outside"
            outside.mkdir()
            (outside / "secret.yaml").write_text("steps: 10\n", encoding="utf-8")

            # Sibling external root (absolute & relative) + internal .ags dir must all fail with -32602
            bad_calls = [
                ("media_abs_outside", "ags_media_process", {
                    "operation": "svg-icon", "root": str(outside), "params": {"kind": "badge", "out": "pwned.svg"},
                }),
                ("media_rel_outside", "ags_media_process", {
                    "operation": "svg-icon", "root": "../outside", "params": {"kind": "badge", "out": "pwned2.svg"},
                }),
                ("media_dot_ags_state", "ags_media_process", {
                    "operation": "svg-icon", "root": ".ags/state", "params": {"kind": "badge", "out": "receipt.json"},
                }),
                ("sim_abs_outside", "ags_simulate", {
                    "engine": "economy", "root": str(outside), "input_file": "secret.yaml", "write_receipt": False,
                }),
                ("check_abs_outside", "ags_check", {
                    "subcommand": "adr-graph", "root": str(outside), "target": ".",
                }),
                ("non_string_root", "ags_preflight", {"skill": "ags-dev", "root": 123}),
            ]
            for idx, (label, tool_name, arguments) in enumerate(bad_calls, start=100):
                with self.subTest(case=label):
                    resp = handle_mcp_request(
                        {"jsonrpc": "2.0", "id": idx, "method": "tools/call", "params": {"name": tool_name, "arguments": arguments}},
                        default_root=proj,
                    )
                    self.assertIsNotNone(resp)
                    self.assertIn("error", resp, resp)
                    self.assertEqual(resp["error"]["code"], -32602, resp)
            self.assertFalse((outside / "pwned.svg").exists())
            self.assertFalse((outside / "pwned2.svg").exists())
            self.assertFalse((proj / ".ags" / "state" / "receipt.json").exists())

            # Nested sub-project inside workspace remains allowed
            nested = proj / "sub" / "nested_game"
            nested.mkdir(parents=True)
            (nested / "project.yaml").write_text("schema_version: 3\nengine:\n  name: Unity\n", encoding="utf-8")
            ok_resp = handle_mcp_request(
                {"jsonrpc": "2.0", "id": 200, "method": "tools/call", "params": {
                    "name": "ags_preflight", "arguments": {"skill": "ags-dev", "root": "sub/nested_game"},
                }},
                default_root=proj,
            )
            self.assertIsNotNone(ok_resp)
            self.assertFalse(ok_resp["result"]["isError"], ok_resp)
            payload = json.loads(ok_resp["result"]["content"][0]["text"])
            self.assertEqual(payload["project_root"], nested.resolve().as_posix())


if __name__ == "__main__":
    unittest.main()
