"""Focused regression tests for ags.bridge diagnostic capability honesty (M9)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ags.bridge import bridge_probe, bridge_status, resolve_bridge_endpoint


class TestBridgeHonestyM9(unittest.TestCase):
    """Verify web/unreal port-probe-only bridges are clearly distinguished from runtime probes."""

    def test_web_bridge_status_reports_port_probe_only_honestly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text("schema_version: 3\nengine:\n  name: Web\n", encoding="utf-8")

            with patch("ags.bridge._tcp_reachable", return_value=True):
                online = bridge_status(root=root, engine_override="web")
            self.assertEqual(online["status"], "BRIDGE_ONLINE")
            self.assertTrue(online["online"])
            self.assertEqual(online["mode"], "BRIDGE_STATUS_ONLY")
            self.assertEqual(online["capability_level"], "port_probe_only")
            self.assertEqual(online["supported_actions"], ["status"])
            self.assertEqual(
                online["capabilities"],
                {"status": True, "metrics": False, "scene_tree": False, "screenshot": False},
            )
            self.assertIn("Port-probe diagnostic only", online["note"])
            self.assertIn("metrics", online["note"])
            self.assertIn("screenshot", online["note"])

            with patch("ags.bridge._tcp_reachable", return_value=False):
                offline = bridge_status(root=root, engine_override="web")
            self.assertEqual(offline["status"], "BRIDGE_OFFLINE")
            self.assertFalse(offline["online"])
            self.assertEqual(offline["mode"], "BRIDGE_STATUS_ONLY")
            self.assertEqual(offline["capability_level"], "port_probe_only")

            for action in ("metrics", "screenshot", "scene_tree"):
                with self.subTest(action=action):
                    res = bridge_probe(action=action, root=root, engine_override="web")
                    self.assertFalse(res["ok"])
                    self.assertEqual(res["status"], "BRIDGE_UNSUPPORTED_ACTION")
                    self.assertEqual(res["mode"], "BRIDGE_STATUS_ONLY")
                    self.assertEqual(res["supported_actions"], ["status"])

    def test_bridge_capability_tiers_across_engines(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text("schema_version: 3\nengine:\n  name: Godot\n", encoding="utf-8")

            gd = resolve_bridge_endpoint(root=root, engine_override="godot")
            self.assertEqual((gd["mode"], gd["capability_level"]), ("BRIDGE_SUPPORTED", "runtime_probe"))
            self.assertEqual(gd["capabilities"], {"status": True, "metrics": True, "scene_tree": True, "screenshot": True})
            self.assertNotIn("note", gd)

            un = resolve_bridge_endpoint(root=root, engine_override="unity")
            self.assertEqual((un["mode"], un["capability_level"]), ("BRIDGE_SUPPORTED", "runtime_probe"))
            self.assertEqual(un["capabilities"], {"status": True, "metrics": True, "scene_tree": True, "screenshot": False})

            bv = resolve_bridge_endpoint(root=root, engine_override="bevy")
            self.assertEqual((bv["mode"], bv["capability_level"]), ("BRIDGE_SUPPORTED", "runtime_probe"))
            self.assertEqual(bv["capabilities"], {"status": True, "metrics": False, "scene_tree": True, "screenshot": False})

            ue = resolve_bridge_endpoint(root=root, engine_override="Unreal Engine 5")
            self.assertEqual((ue["mode"], ue["capability_level"]), ("BRIDGE_STATUS_ONLY", "port_probe_only"))
            self.assertEqual(ue["capabilities"], {"status": True, "metrics": False, "scene_tree": False, "screenshot": False})
            self.assertIn("Port-probe diagnostic only", ue["note"])

            hl = bridge_status(root=root, engine_override="love2d")
            self.assertEqual((hl["mode"], hl["capability_level"], hl["status"]), ("BRIDGE_HEADLESS_ONLY", "headless_only", "BRIDGE_HEADLESS_ONLY"))
            self.assertEqual(hl["capabilities"], {"status": False, "metrics": False, "scene_tree": False, "screenshot": False})

            uc = bridge_status(root=root, engine_override="none")
            self.assertEqual((uc["mode"], uc["capability_level"], uc["status"]), ("BRIDGE_UNCONFIGURED", "unconfigured", "BRIDGE_UNCONFIGURED"))
            self.assertEqual(uc["capabilities"], {"status": False, "metrics": False, "scene_tree": False, "screenshot": False})

    def test_bridge_blocks_non_loopback_hosts_and_brackets_ipv6_urls(self) -> None:
        import io
        import json

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for bad_host in ("169.254.169.254", "10.0.0.1", "0.0.0.0", "::", "evil.example.com"):
                with self.subTest(bad_host=bad_host):
                    (root / "project.yaml").write_text(
                        f"schema_version: 3\nengine:\n  name: Godot\nbridge:\n  host: '{bad_host}'\n",
                        encoding="utf-8",
                    )
                    ep = resolve_bridge_endpoint(root=root)
                    self.assertEqual(ep["mode"], "BRIDGE_UNSUPPORTED_HOST")
                    self.assertEqual(ep["supported_actions"], [])
                    self.assertEqual(
                        ep["capabilities"],
                        {"status": False, "metrics": False, "scene_tree": False, "screenshot": False},
                    )
                    with patch("ags.bridge._tcp_reachable", side_effect=AssertionError("SSRF TCP connect")) as tcp_mock:
                        st = bridge_status(root=root)
                    self.assertEqual(st["status"], "BRIDGE_UNSUPPORTED_HOST")
                    self.assertFalse(st["online"])
                    tcp_mock.assert_not_called()

                    with patch("ags.bridge.urllib.request.urlopen", side_effect=AssertionError("SSRF HTTP request")) as http_mock:
                        pr = bridge_probe(action="metrics", root=root)
                    self.assertFalse(pr["ok"])
                    self.assertEqual(pr["status"], "BRIDGE_UNSUPPORTED_HOST")
                    http_mock.assert_not_called()

            for good_host, expected_url in (
                ("localhost", "http://localhost:6077/"),
                ("127.0.0.1", "http://127.0.0.1:6077/"),
                ("127.0.0.2", "http://127.0.0.2:6077/"),
                ("::1", "http://[::1]:6077/"),
                ("[::1]", "http://[::1]:6077/"),
            ):
                with self.subTest(good_host=good_host):
                    (root / "project.yaml").write_text(
                        f"schema_version: 3\nengine:\n  name: Godot\nbridge:\n  host: '{good_host}'\n",
                        encoding="utf-8",
                    )
                    ep = resolve_bridge_endpoint(root=root)
                    self.assertEqual(ep["mode"], "BRIDGE_SUPPORTED")
                    seen_urls: list[str] = []

                    def _fake_open(req, timeout=1.5):
                        seen_urls.append(req.full_url)
                        return io.BytesIO(json.dumps({"ok": True, "engine": "godot", "fps": 60}).encode("utf-8"))

                    with patch("ags.bridge.urllib.request.urlopen", side_effect=_fake_open):
                        pr = bridge_probe(action="metrics", root=root)
                    self.assertTrue(pr["ok"], pr)
                    self.assertEqual(seen_urls, [expected_url])


if __name__ == "__main__":
    unittest.main()
