"""Unit & integration tests for ags.sim (6 engines + BigDouble), ags.mcp (JSON-RPC 2.0 stdio), and ags.bridge."""

from __future__ import annotations

import base64
import hashlib
import http.server
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import zlib
from pathlib import Path
from unittest.mock import patch

from ags import __version__
from ags._media_codecs import encode_png_rgba
from ags.bridge import bridge_install, bridge_probe, bridge_status
from ags.mcp import handle_mcp_request
from ags.sim import BigDouble, format_sim_markdown, load_sim_spec, run_simulation


ROOT = Path(__file__).resolve().parents[1]


class TestSimulationLab(unittest.TestCase):
    """Test all 6 deterministic simulation engines, seed reproducibility, and BigDouble >10^308."""

    def test_bigdouble_extreme_exponents_no_overflow(self) -> None:
        # 10^100000 far exceeds IEEE-754 float max (~1.8e308)
        huge = BigDouble.from_float(10.0).pow_int(100_000)
        self.assertEqual(huge.exp, 100_000)
        self.assertAlmostEqual(huge.mantissa, 1.0, places=6)
        doubled = huge.add(huge)
        self.assertAlmostEqual(doubled.mantissa, 2.0, places=6)
        self.assertEqual(doubled.exp, 100_000)
        ratio = doubled.div(huge)
        self.assertAlmostEqual(ratio.to_float_clamped(), 2.0, places=6)
        root_val = huge.pow_float(0.5)
        self.assertEqual(root_val.exp, 50_000)
        huge_int = BigDouble.from_number(10**500)
        self.assertEqual(huge_int.exp, 500)
        self.assertAlmostEqual(huge_int.mantissa, 1.0, places=5)
        with self.assertRaises(ValueError):
            BigDouble.from_number(float("inf"))

    def test_economy_seed_determinism_and_hyperinflation_alert(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            (proj / "project.yaml").write_text("schema_version: 2\n", encoding="utf-8")
            spec = {
                "days": 20,
                "max_inflation_rate": 0.3,
                "cohorts": [{"name": "whale", "count": 25, "daily_faucet": 500, "daily_sink": 50, "jitter": 0.2}],
            }
            r1 = run_simulation("economy", spec=spec, seed=1337, root=proj, write_receipt=True)
            r2 = run_simulation("economy", spec=spec, seed=1337, root=proj, write_receipt=False)
            self.assertEqual(r1["input_hash"], r2["input_hash"])
            self.assertEqual(r1["metrics"], r2["metrics"])
            self.assertEqual(r1["verdict"], "FAIL")
            self.assertTrue((proj / ".ags" / "state" / "sim-receipt.json").is_file())
            md = format_sim_markdown(r1)
            self.assertIn("AGS Simulation", md)
            self.assertIn("```text", md)

    def test_combat_ttk_ehp_zero_damage_and_one_shot_outliers(self) -> None:
        zero_dmg = run_simulation(
            "combat-ttk",
            spec={
                "attackers": [{"id": "pea", "base_damage": 5, "attack_rate": 2.0}],
                "defenders": [{"id": "tank", "hp": 500, "armor": 100, "flat_dr": 10}],
            },
            write_receipt=False,
        )
        self.assertEqual(zero_dmg["verdict"], "FAIL")
        self.assertIsNone(zero_dmg["metrics"]["matrix"][0]["ttk_seconds"])

        balanced = run_simulation(
            "combat-ttk",
            spec={
                "min_ttk_sec": 1.0,
                "max_ttk_sec": 30.0,
                "attackers": [{"id": "rifle", "base_damage": 25, "attack_rate": 4.0}],
                "defenders": [{"id": "soldier", "hp": 250, "armor": 25}],
            },
            write_receipt=False,
        )
        self.assertEqual(balanced["verdict"], "PASS")
        self.assertGreater(balanced["metrics"]["matrix"][0]["ehp"], 250.0)

    def test_odds_hypergeometric_and_markov_gacha_soft_pity_fifty_fifty(self) -> None:
        res = run_simulation(
            "odds",
            spec={
                "deck_size": 40,
                "successes_in_deck": 10,
                "hand_size": 5,
                "min_hits": 1,
                "base_rate": 0.006,
                "soft_pity_start": 74,
                "hard_pity": 90,
                "fifty_fifty": True,
                "trials": 5000,
            },
            seed=99,
            write_receipt=False,
        )
        self.assertEqual(res["verdict"], "PASS")
        hg = res["metrics"]["hypergeometric"]["prob_at_least_min_hits"]
        self.assertGreater(hg, 0.75)
        gm = res["metrics"]["gacha_markov"]
        # Genshin-style 0.6% + soft pity 74..90 + 50/50 -> expected featured ~93-95 pulls, max <= 180
        self.assertGreater(gm["expected_pulls"], 80.0)
        self.assertLessEqual(gm["p99_pulls"], 180)

    def test_idle_curve_past_ieee754_float_limit(self) -> None:
        res = run_simulation(
            "idle-curve",
            spec={"base_cost": 10, "cost_growth": 1.25, "levels": 4000, "production_growth": 1.20},
            write_receipt=False,
        )
        # 1.25^4000 ~ 10^387 > 1.8e308; must format cleanly as scientific notation without OverflowError
        self.assertIn(res["verdict"], ("PASS", "CONCERNS"))
        last_ms = res["metrics"]["milestones"][-1]
        self.assertEqual(last_ms["level"], 4000)
        self.assertIn("e+", last_ms["cost"])

    def test_graph_solver_lock_and_key_and_dead_end_softlock_detection(self) -> None:
        # 1) Valid Metroidvania lock-and-key progression
        valid_graph = run_simulation(
            "graph-solver",
            spec={
                "nodes": ["start", "shrine", "gate", "boss"],
                "start": "start",
                "goals": ["boss"],
                "node_grants": {"shrine": ["double_jump"]},
                "edges": [
                    {"from": "start", "to": "shrine"},
                    {"from": "shrine", "to": "start"},
                    {"from": "start", "to": "gate", "requires": ["double_jump"]},
                    {"from": "gate", "to": "boss"},
                ],
            },
            write_receipt=False,
        )
        self.assertEqual(valid_graph["verdict"], "PASS")
        self.assertEqual(valid_graph["metrics"]["softlock_nodes"], [])

        # 2) Irreversible 1-way pit trap -> FAIL with softlock node reported
        trap_graph = run_simulation(
            "graph-solver",
            spec={
                "nodes": ["start", "pit_trap", "boss"],
                "start": "start",
                "goals": ["boss"],
                "edges": [
                    {"from": "start", "to": "pit_trap"},
                    {"from": "start", "to": "boss"},
                ],
            },
            write_receipt=False,
        )
        self.assertEqual(trap_graph["verdict"], "FAIL")
        self.assertIn("pit_trap", trap_graph["metrics"]["softlock_nodes"])

    def test_throughput_bottleneck_and_spec_file_loader(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            spec_file = Path(tmp) / "factory.json"
            spec_file.write_text(
                json.dumps({
                    "external_supply": {"iron_ore": 15.0},
                    "targets": {"gear": 20.0},
                    "recipes": [
                        {"id": "smelt", "inputs": {"iron_ore": 1}, "outputs": {"plate": 1}, "craft_time_sec": 1.0, "machines": 1},
                        {"id": "gears", "inputs": {"plate": 2}, "outputs": {"gear": 1}, "craft_time_sec": 1.0, "machines": 1},
                    ],
                }),
                encoding="utf-8",
            )
            loaded = load_sim_spec(spec_file, inline_params='{"targets": {"gear": 25.0}}')
            res = run_simulation("throughput", spec=loaded, write_receipt=False)
            self.assertEqual(res["verdict"], "CONCERNS")
            self.assertIn("smelt", res["metrics"]["bottlenecks"])
            self.assertGreater(res["metrics"]["target_deficits"]["gear"], 0.0)

            yaml_spec = Path(tmp) / "fork.yaml"
            yaml_spec.write_text(
                "external_supply:\n  iron_plate: 10.0\n"
                "targets:\n  gear: 10.0\n  belt: 10.0\n"
                "recipes:\n"
                "  - id: gears\n    inputs: { iron_plate: 1 }\n    outputs: { gear: 1 }\n    craft_time_sec: 6.0\n    machines: 1\n"
                "  - id: belts\n    inputs: { iron_plate: 1 }\n    outputs: { belt: 1 }\n    craft_time_sec: 6.0\n    machines: 1\n",
                encoding="utf-8",
            )
            fork_res = run_simulation("throughput", spec=load_sim_spec(yaml_spec), write_receipt=False)
            self.assertEqual(fork_res["verdict"], "CONCERNS")
            self.assertAlmostEqual(fork_res["metrics"]["consumed_per_min"]["iron_plate"], 10.0, places=2)
            self.assertAlmostEqual(fork_res["metrics"]["net_items_per_min"]["gear"], 5.0, places=2)
            self.assertAlmostEqual(fork_res["metrics"]["net_items_per_min"]["belt"], 5.0, places=2)
            self.assertEqual(sorted(fork_res["metrics"]["bottlenecks"]), ["belts", "gears"])


class TestMcpStdioAndProtocol(unittest.TestCase):
    """Test pure-stdlib JSON-RPC 2.0 MCP server across all 6 tools and stdio framing."""

    def test_mcp_in_process_all_six_tools_and_error_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text(
                "schema_version: 2\nengine:\n  name: Godot\n  version: '4.6'\n",
                encoding="utf-8",
            )
            (root / "src").mkdir()

            init_resp = handle_mcp_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"}, default_root=root)
            self.assertEqual(init_resp["result"]["serverInfo"]["version"], __version__)

            # Notification (no id) returns None
            self.assertIsNone(handle_mcp_request({"jsonrpc": "2.0", "method": "notifications/initialized"}, default_root=root))

            tools_resp = handle_mcp_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, default_root=root)
            tool_names = {t["name"] for t in tools_resp["result"]["tools"]}
            self.assertEqual(
                tool_names,
                {
                    "ags_preflight", "ags_verify", "ags_check", "ags_simulate",
                    "ags_doctor", "ags_bridge_call", "ags_media_check", "ags_media_process",
                },
            )
            chk_tool = next(t for t in tools_resp["result"]["tools"] if t["name"] == "ags_check")
            chk_enum = chk_tool["inputSchema"]["properties"]["subcommand"]["enum"]
            self.assertIn("creativity", chk_enum)
            self.assertNotIn("migrate-v3", chk_enum)

            # Call ags_preflight & ags_simulate & ags_bridge_call
            pf_resp = handle_mcp_request(
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "ags_preflight", "arguments": {"skill": "ags-dev"}}},
                default_root=root,
            )
            self.assertFalse(pf_resp["result"]["isError"])
            pf_data = json.loads(pf_resp["result"]["content"][0]["text"])
            self.assertEqual(pf_data["skill"], "ags-dev")

            sim_resp = handle_mcp_request(
                {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "ags_simulate", "arguments": {"engine": "economy", "seed": 7}}},
                default_root=root,
            )
            self.assertIn("metrics", json.loads(sim_resp["result"]["content"][0]["text"]))

            br_resp = handle_mcp_request(
                {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "ags_bridge_call", "arguments": {"action": "status", "engine": "gamemaker"}}},
                default_root=root,
            )
            self.assertEqual(json.loads(br_resp["result"]["content"][0]["text"])["status"], "BRIDGE_HEADLESS_ONLY")

            # Call ags_check(creativity), ags_media_process(tools), and ags_media_check single-target receipt lock
            crt_resp = handle_mcp_request(
                {"jsonrpc": "2.0", "id": 51, "method": "tools/call", "params": {"name": "ags_check", "arguments": {"subcommand": "creativity"}}},
                default_root=root,
            )
            self.assertFalse(crt_resp["result"]["isError"])
            self.assertIn("CREATIVITY_CHECK:", json.loads(crt_resp["result"]["content"][0]["text"])["stdout"])

            mp_resp = handle_mcp_request(
                {"jsonrpc": "2.0", "id": 52, "method": "tools/call", "params": {"name": "ags_media_process", "arguments": {"operation": "tools"}}},
                default_root=root,
            )
            self.assertFalse(mp_resp["result"]["isError"])
            self.assertIn("available", json.loads(mp_resp["result"]["content"][0]["text"]))

            mc_resp = handle_mcp_request(
                {"jsonrpc": "2.0", "id": 53, "method": "tools/call", "params": {"name": "ags_media_check", "arguments": {"kind": "font", "write_receipt": True}}},
                default_root=root,
            )
            self.assertFalse(mc_resp["result"]["isError"])
            self.assertFalse((root / ".ags" / "state" / "media-receipt.json").exists())

            # ags_media_check schema exposes cell + allow_burst and passes them through without leaking receipts
            mc_tool = next(t for t in tools_resp["result"]["tools"] if t["name"] == "ags_media_check")
            mc_props = mc_tool["inputSchema"]["properties"]
            self.assertEqual(mc_props["cell"], {"type": "string"})
            self.assertEqual(mc_props["allow_burst"], {"type": "boolean"})

            burst_buf = bytearray(64 * 32 * 4)
            for y in range(20, 28):
                for x in range(12, 20):
                    burst_buf[(y * 64 + x) * 4 : (y * 64 + x) * 4 + 4] = bytes((220, 80, 40, 255))
            for y in range(4, 28):
                for x in range(36, 60):
                    burst_buf[(y * 64 + x) * 4 : (y * 64 + x) * 4 + 4] = bytes((220, 80, 40, 255))
            (root / "vfx_burst.png").write_bytes(encode_png_rgba(64, 32, burst_buf))

            mc_fail = handle_mcp_request(
                {"jsonrpc": "2.0", "id": 54, "method": "tools/call", "params": {"name": "ags_media_check", "arguments": {"kind": "sprite", "target": "vfx_burst.png", "cell": "32x32", "allow_burst": False}}},
                default_root=root,
            )
            self.assertTrue(mc_fail["result"]["isError"])
            mc_pass = handle_mcp_request(
                {"jsonrpc": "2.0", "id": 55, "method": "tools/call", "params": {"name": "ags_media_check", "arguments": {"kind": "sprite", "target": "vfx_burst.png", "cell": "32x32", "allow_burst": True, "write_receipt": True}}},
                default_root=root,
            )
            self.assertFalse(mc_pass["result"]["isError"], mc_pass)
            mc_pass_data = json.loads(mc_pass["result"]["content"][0]["text"])
            self.assertEqual((mc_pass_data["status"], mc_pass_data["metrics"]["cols"]), ("PASS", 2))
            self.assertFalse((root / ".ags" / "state" / "media-receipt.json").exists())

            for sweep_kind in ("shader", "audio"):
                sw_resp = handle_mcp_request(
                    {"jsonrpc": "2.0", "id": 56, "method": "tools/call", "params": {"name": "ags_media_check", "arguments": {"kind": sweep_kind, "write_receipt": True}}},
                    default_root=root,
                )
                self.assertFalse(sw_resp["result"]["isError"], sw_resp)
                self.assertEqual(json.loads(sw_resp["result"]["content"][0]["text"])["status"], "NOT_ASSESSED")
            self.assertFalse((root / ".ags" / "state" / "media-receipt.json").exists())

            all_no_wr = handle_mcp_request(
                {"jsonrpc": "2.0", "id": 57, "method": "tools/call", "params": {"name": "ags_media_check", "arguments": {"kind": "all", "write_receipt": False}}},
                default_root=root,
            )
            self.assertFalse(all_no_wr["result"]["isError"])
            self.assertFalse((root / ".ags" / "state" / "media-receipt.json").exists())
            all_wr = handle_mcp_request(
                {"jsonrpc": "2.0", "id": 58, "method": "tools/call", "params": {"name": "ags_media_check", "arguments": {"kind": "all", "write_receipt": True}}},
                default_root=root,
            )
            self.assertFalse(all_wr["result"]["isError"])
            self.assertTrue((root / ".ags" / "state" / "media-receipt.json").is_file())

            # Unknown tool -> JSON-RPC -32601
            unk = handle_mcp_request(
                {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "no_such_tool"}},
                default_root=root,
            )
            self.assertEqual(unk["error"]["code"], -32601)

    def test_mcp_stdio_content_length_and_line_delimited_framing(self) -> None:
        init_body = json.dumps({"jsonrpc": "2.0", "id": 10, "method": "initialize"}).encode("utf-8")
        framed_msg = f"Content-Length: {len(init_body)}\r\n\r\n".encode("ascii") + init_body
        ct_first_body = json.dumps({"jsonrpc": "2.0", "id": 12, "method": "ping"}).encode("utf-8")
        ct_first_msg = (
            f"Content-Type: application/vscode-jsonrpc; charset=utf-8\r\nContent-Length: {len(ct_first_body)}\r\n\r\n".encode("ascii")
            + ct_first_body
        )
        line_msg = json.dumps({"jsonrpc": "2.0", "id": 11, "method": "ping"}).encode("utf-8") + b"\n"
        bad_msg = b"{invalid_json\n"

        proc = subprocess.run(
            [sys.executable, "-B", "-m", "ags", "mcp"],
            cwd=ROOT,
            input=framed_msg + ct_first_msg + line_msg + bad_msg,
            capture_output=True,
            timeout=20,
            check=True,
        )
        out = proc.stdout
        self.assertIn(b"Content-Length:", out)
        self.assertIn(b'"id": 10', out)
        self.assertIn(b'"id": 12', out)
        self.assertIn(b'"id": 11', out)
        self.assertEqual(out.count(b"-32700"), 1)


_RUN = {
    "engine": "godot", "source": "runtime", "runtime": True, "run_id": "run-73",
    "scene": "Level1", "build": "b251", "device": "test-pc",
}


class _MockBridgeHandler(http.server.BaseHTTPRequestHandler):
    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        req = json.loads(self.rfile.read(length).decode("utf-8"))
        method = req.get("method")
        if method == "screenshot":
            # 1x1 transparent PNG
            tiny_png = base64.b64encode(
                b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
            ).decode("ascii")
            payload = {**_RUN, "ok": True, "png_base64": tiny_png}
        elif method == "bevy/query" and req["params"]["data"]["option"]:
            payload = {"jsonrpc": "2.0", "id": req["id"], "result": [{"entity": 42, "components": {}}]}
        else:
            payload = {**_RUN, "ok": True, "fps": 120.0, "frame_time_ms": 8.33, "draw_calls": 140, "duration_ms": 5000}
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


class TestEngineBridge(unittest.TestCase):
    """Test Engine Bridge offline/headless fallbacks, live HTTP/JSON-RPC probe, and opt-in install."""

    def test_bridge_live_mock_server_metrics_screenshot_and_install(self) -> None:
        server = http.server.HTTPServer(("127.0.0.1", 0), _MockBridgeHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "project.yaml").write_text(
                    f"schema_version: 2\nengine:\n  name: Godot\nbridge:\n  port: {port}\n",
                    encoding="utf-8",
                )

                st = bridge_status(root=root)
                self.assertEqual(st["status"], "BRIDGE_ONLINE")
                self.assertTrue(st["online"])

                metrics = bridge_probe(action="metrics", root=root)
                self.assertTrue(metrics["ok"])
                self.assertEqual(metrics["response"]["fps"], 120.0)
                self.assertTrue((root / ".ags" / "state" / "perf-receipt.json").is_file())
                receipt = json.loads((root / metrics["perf_receipt"]).read_text(encoding="utf-8"))
                self.assertTrue(receipt["budget_eligible"])
                self.assertEqual((receipt["source"], receipt["runtime"]), ("runtime", True))
                self.assertEqual(receipt["response"]["run_id"], "run-73")

                shot = bridge_probe(action="screenshot", root=root)
                self.assertTrue(shot["ok"])
                self.assertTrue((root / shot["screenshot_path"]).is_file())
                self.assertTrue(shot["screenshot_path"].startswith("production/qa/evidence/"))
                png = root / shot["screenshot_path"]
                meta = json.loads(png.with_suffix(".json").read_text(encoding="utf-8"))
                self.assertEqual(meta["sha256"], hashlib.sha256(png.read_bytes()).hexdigest())
                self.assertEqual((meta["source"], meta["runtime"], meta["scene"]), ("runtime", True, "Level1"))

                entities = bridge_probe(action="scene_tree", root=root, engine_override="bevy")
                self.assertTrue(entities["ok"], entities)
                self.assertEqual(entities["response"]["result"][0]["entity"], 42)

                # Opt-in bridge_install writes Godot addon files cleanly and skips without --force
                inst1 = bridge_install(root=root, engine_override="godot")
                self.assertTrue(inst1["ok"])
                self.assertEqual(len(inst1["written"]), 2)
                inst2 = bridge_install(root=root, engine_override="godot", force=False)
                self.assertEqual(len(inst2["skipped"]), 2)

                # Unity bridge_install emits main-thread-safe server + .meta companions
                (root / "Assets").mkdir()
                u_inst = bridge_install(root=root, engine_override="unity")
                self.assertTrue(u_inst["ok"])
                self.assertEqual(len(u_inst["written"]), 4)
                u_cs = (root / "Assets" / "Editor" / "AgsBridge" / "AgsBridgeServer.cs").read_text(encoding="utf-8")
                self.assertIn("EditorApplication.update += OnMainThreadUpdate", u_cs)

                # Headless-only engine returns honest fallback
                hl = bridge_install(root=root, engine_override="love2d")
                self.assertFalse(hl["ok"])
                self.assertEqual(hl["status"], "BRIDGE_HEADLESS_ONLY")
        finally:
            server.shutdown()
            server.server_close()


class TestBridgeEvidence(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "project.yaml").write_text("engine:\n  name: Godot\n", encoding="utf-8")
        self.receipt = self.root / ".ags/state/perf-receipt.json"

    def probe(self, engine: str, action: str, reply: object) -> dict:
        raw = reply if isinstance(reply, bytes) else json.dumps(reply).encode()
        with patch("ags.bridge.urllib.request.urlopen", return_value=io.BytesIO(raw)):
            return bridge_probe(action, root=self.root, engine_override=engine)

    def test_capabilities_reject_metadata_and_unsupported_actions(self) -> None:
        for engine, action, reply in (
            ("web", "metrics", {"Browser": "Chrome/130"}), ("web", "screenshot", {"Browser": "Chrome/130"}),
            ("unreal", "scene_tree", {"HttpRoutes": []}), ("unreal", "metrics", {"HttpRoutes": []}),
            ("unity", "screenshot", {"ok": True, "engine": "unity", "isPlaying": True, "fps": 60}),
            ("bevy", "metrics", {"jsonrpc": "2.0", "id": 1, "result": []}),
            ("godot", "unknown", {"ok": True}),
        ):
            with self.subTest(engine=engine, action=action):
                result = self.probe(engine, action, reply)
                self.assertFalse(result["ok"], result)
                self.assertNotIn(action, result["supported_actions"])
                self.assertFalse(self.receipt.exists())
        with patch("ags.bridge._tcp_reachable", return_value=True):
            self.assertIn("screenshot", bridge_status(self.root)["supported_actions"])
            self.assertEqual(bridge_status(self.root, "web")["supported_actions"], ["status"])
        self.assertFalse((self.root / "production").exists())

    def test_bad_metrics_and_protocol_errors_cannot_replace_a_receipt(self) -> None:
        self.receipt.parent.mkdir(parents=True)
        sample = {**_RUN, "ok": True, "fps": 60, "duration_ms": 2500}
        for data in (
            b"not json", None, [], {"Browser": "Chrome"}, {**sample, "ok": False}, {**sample, "success": False},
            {**sample, "status": "error"}, {**sample, "frame_time_ms": float("inf")},
            {**sample, "error": {"code": -32603}}, {**sample, "engine": "unity"},
            {**sample, "action": "screenshot"}, {**sample, "fps": True}, {**sample, "fps": "60"},
            {**sample, "fps": float("nan")}, {**sample, "fps": 0}, {**sample, "frame_time_ms": -2},
            {**sample, "placeholder": True}, {**sample, "duration_ms": float("nan")},
            {**sample, "draw_calls": float("inf")}, {"fps": 60, "duration_ms": float("-inf")},
            b'{"fps":60,"metrics":{"cpu_ms":1e999}}',
            {"jsonrpc": "2.0", "id": 1, "result": {**sample, "placeholder": True}},
            {"jsonrpc": "2.0", "id": 2, "result": sample}, {"jsonrpc": "2.0", "id": 1, "result": {"error": "no game"}},
        ):
            with self.subTest(data=data):
                self.receipt.write_bytes(b"previous")
                result = self.probe("godot", "metrics", data)
                self.assertFalse(result["ok"], result)
                self.assertNotIn("perf_receipt", result)
                self.assertEqual(self.receipt.read_bytes(), b"previous")
                json.dumps(result, allow_nan=False)

    def test_editor_and_unidentified_runtime_fps_never_qualify_for_budgets(self) -> None:
        sample = {**_RUN, "ok": True, "fps": 60, "duration_ms": 2000}
        for data in (
            {"engine": "godot", "ok": True, "fps": 60},
            {"engine": "unity", "ok": True, "isPlaying": False, "fps": 60},
            {**sample, "engine": "unity", "isPlaying": False}, {**sample, "source": "editor"},
            {**sample, "runtime": False}, {**sample, "duration_ms": 0}, {**sample, "duration_ms": True},
            {**sample, "synthetic": True}, {**sample, "device": "unknown"}, {**sample, "editor": True},
            {**sample, "engine": "unity", "isPlaying": True, "source": "editor"},
            *({k: v for k, v in sample.items() if k != field}
              for field in ("run_id", "scene", "build", "device", "duration_ms", "source")),
        ):
            with self.subTest(data=data):
                self.receipt.unlink(missing_ok=True)
                result = self.probe(data["engine"], "metrics", data)
                self.assertFalse(self.receipt.exists())
                self.assertFalse(result["budget_eligible"])
                self.assertNotIn("perf_receipt", result)
                if data.get("isPlaying") is False or data.get("source") == "editor" or data.get("editor"):
                    self.assertEqual(result["source"], "editor")
                    self.assertFalse(result["runtime"])
        valid = self.probe("unity", "metrics", {"jsonrpc": "2.0", "id": 1, "result": {**sample, "engine": "unity"}})
        self.assertTrue(valid["ok"], valid)
        self.assertTrue(self.receipt.is_file())

    def test_screenshot_requires_decodable_png_and_keeps_editor_out_of_evidence(self) -> None:
        png = encode_png_rgba(1, 1, b"\xff\x00\x00\xff")
        empty = b"IDAT" + zlib.compress(b"")
        no_pixels = png[:33] + (len(empty) - 4).to_bytes(4, "big") + empty + zlib.crc32(empty).to_bytes(4, "big") + png[-12:]
        for encoded in (None, "", "@@@@", "YWJj", base64.b64encode(png[:-12]).decode(),
                        base64.b64encode(no_pixels).decode(),
                        base64.b64encode(png[:-16] + bytes(4) + png[-12:]).decode(),
                        base64.b64encode(png[:41] + b"invalid" + png[48:]).decode()):
            with self.subTest(encoded=encoded):
                result = self.probe("godot", "screenshot", {**_RUN, "ok": True, "png_base64": encoded})
                self.assertFalse(result["ok"], result)
                self.assertNotIn("screenshot_path", result)
        self.assertFalse(list(self.root.rglob("*.png")))
        data = {"ok": True, "engine": "godot", "png_base64": base64.b64encode(png).decode()}
        shot = self.probe("godot", "screenshot", data)
        self.assertTrue(shot["ok"], shot)
        self.assertEqual((shot["source"], shot["runtime"]), ("editor", False))
        self.assertEqual((self.root / shot["screenshot_path"]).read_bytes(), png)
        self.assertFalse((self.root / "production/qa/evidence").exists())

    def test_failed_capture_preserves_previous_pair_without_orphans(self) -> None:
        png = encode_png_rgba(1, 1, b"\xff\x00\x00\xff")
        data = {**_RUN, "png_base64": base64.b64encode(png).decode()}
        folder = self.root / "production/qa/evidence"
        folder.mkdir(parents=True)
        previous = {"bridge-capture-old.png": png, "bridge-capture-old.json": b"{}"}
        for name, content in previous.items():
            (folder / name).write_bytes(content)
        replace = os.replace
        for failure in (".png", ".json", "placeholder"):
            def fail_write(src, dest):
                if dest.suffix == failure:
                    raise OSError("disk full")
                replace(src, dest)

            with self.subTest(failure=failure), patch("ags.init_cmd.os.replace", side_effect=fail_write):
                result = self.probe("godot", "screenshot", {**data, "placeholder": failure == "placeholder"})
                self.assertFalse(result["ok"], result)
                self.assertNotIn("screenshot_path", result)
                self.assertEqual({p.name: p.read_bytes() for p in folder.iterdir()}, previous)

    def test_json_rpc_errors_and_conflicting_provenance_override_nested_measurements(self) -> None:
        measurement = {**_RUN, "fps": 60, "duration_ms": 2500}
        for flags in ({"isError": True}, {"error": {"message": "failed"}}, {"ok": False}, {"placeholder": True},
                      {"source": "editor"}, {"runtime": False}, {"synthetic": True}, {"scene": "Different"}):
            with self.subTest(flags=flags):
                self.receipt.unlink(missing_ok=True)
                reply = {"jsonrpc": "2.0", "id": 1, "result": measurement, **flags}
                probe = self.probe("godot", "metrics", reply)
                self.assertFalse(probe["ok"], probe)
                self.assertFalse(self.receipt.exists())

    def test_bevy_respects_explicit_editor_provenance(self) -> None:
        reply = {"jsonrpc": "2.0", "id": 1, "result": [{"entity": 42, "components": {}}]}
        for flags in ({"source": "editor"}, {"runtime": False}, {"source": "runtime", "runtime": False}):
            with self.subTest(flags=flags):
                result = self.probe("bevy", "scene_tree", {**reply, **flags})
                self.assertEqual((result["ok"], result["source"], result["runtime"]), (True, "editor", False))

    def test_scene_tree_requires_engine_specific_nodes(self) -> None:
        for engine, good, bad in (
            ("godot", {"root": "Main", "children": ["Player"]}, {"root": None, "children": []}),
            ("unity", {"scene": "Main", "roots": ["Player"]}, {"scene": "Main", "roots": [1]}),
            ("bevy", {"jsonrpc": "2.0", "id": 1, "result": [{"entity": 42, "components": {}}]},
             {"jsonrpc": "2.0", "id": 1, "result": ["bevy_transform::Transform"]}),
        ):
            with self.subTest(engine=engine):
                for body, expected in ((bad, False), (good, True)):
                    reply = body if engine == "bevy" else {"ok": True, "engine": engine, **body}
                    result = self.probe(engine, "scene_tree", reply)
                    self.assertEqual(result["ok"], expected, result)
                    if expected:
                        self.assertEqual(result["source"], "runtime" if engine == "bevy" else "editor")

    def test_failed_probe_sets_mcp_tool_error_in_both_stdio_framings(self) -> None:
        request = {"jsonrpc": "2.0", "id": 71, "method": "tools/call", "params": {
            "name": "ags_bridge_call", "arguments": {"action": "metrics", "engine": "gamemaker"},
        }}
        body = json.dumps(request).encode()
        framed = f"Content-Length: {len(body)}\r\n\r\n".encode() + body
        proc = subprocess.run([sys.executable, "-B", "-m", "ags", "mcp", "--root", str(self.root)],
                              cwd=ROOT, input=framed + body + b"\n", capture_output=True, timeout=20, check=True)
        header, responses = proc.stdout.split(b"\r\n\r\n", 1)
        size = int(header.split(b":")[1])
        for message in (responses[:size], responses[size:]):
            result = json.loads(message)["result"]
            data = json.loads(result["content"][0]["text"])
            self.assertEqual(data["status"], "BRIDGE_HEADLESS_ONLY")
            self.assertFalse(data["ok"])
            self.assertTrue(result["isError"])


if __name__ == "__main__":
    unittest.main()
