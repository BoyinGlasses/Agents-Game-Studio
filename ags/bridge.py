"""Opt-in local Engine Bridge (`ags bridge status|probe|install`) with safe default ports."""

from __future__ import annotations

import base64
import datetime as _dt
import json
import socket
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from ags import __version__
from ags.config import find_project_root, resolve_config

DEFAULT_BRIDGE_PORTS: dict[str, int] = {
    "godot": 6077,   # Avoids Godot 4's PlayMode Remote Debugger port 6007
    "unity": 6078,
    "unreal": 30010,  # Native UE Remote Control HTTP API
    "bevy": 15702,    # Native Bevy 0.15+ RemotePlugin (BRP JSON-RPC HTTP)
    "web": 9222,      # Chrome DevTools Protocol / Playwright endpoint
}

HEADLESS_ONLY_ENGINES: frozenset[str] = frozenset(
    {"love2d", "defold", "love2d-defold", "gamemaker", "custom", "roblox", "uefn", "ugc"}
)

_GODOT_PLUGIN_CFG = f"""\
[plugin]
name="AGS Bridge"
description="Opt-in local HTTP JSON-RPC inspector for Agents Game Studio v4 (127.0.0.1:6077)."
author="Agents Game Studio"
version="{__version__}"
script="ags_bridge.gd"
"""

_GODOT_BRIDGE_GD = """\
@tool
extends EditorPlugin

var _server := TCPServer.new()
const PORT := 6077

func _enter_tree() -> void:
\t_server.listen(PORT, "127.0.0.1")

func _exit_tree() -> void:
\tif _server.is_listening():
\t\t_server.stop()

func _process(_delta: float) -> void:
\tif not _server.is_connection_available():
\t\treturn
\tvar peer := _server.take_connection()
\tif peer == null:
\t\treturn
\tpeer.poll()
\tvar avail := peer.get_available_bytes()
\tif avail <= 0:
\t\tOS.delay_msec(5)
\t\tpeer.poll()
\t\tavail = peer.get_available_bytes()
\tvar req_txt := peer.get_utf8_string(avail) if avail > 0 else ""
\tif req_txt == "":
\t\tpeer.disconnect_from_host()
\t\treturn
\tvar action := "metrics"
\tvar parts := req_txt.split("\\r\\n\\r\\n", true, 1)
\tif parts.size() == 2 and parts[1].strip_edges() != "":
\t\tvar parsed: Variant = JSON.parse_string(parts[1])
\t\tif typeof(parsed) == TYPE_DICTIONARY and parsed.has("method"):
\t\t\taction = str(parsed["method"])
\tvar body_dict: Dictionary = {"ok": true, "engine": "godot"}
\tif action == "scene_tree":
\t\tvar root_node := EditorInterface.get_edited_scene_root()
\t\tif root_node != null:
\t\t\tvar kids: Array[String] = []
\t\t\tfor ch in root_node.get_children():
\t\t\t\tkids.append(ch.name)
\t\t\tbody_dict["root"] = root_node.name
\t\t\tbody_dict["children"] = kids
\t\telse:
\t\t\tbody_dict["root"] = null
\t\t\tbody_dict["children"] = []
\telif action == "screenshot":
\t\tvar vp := EditorInterface.get_base_control().get_viewport()
\t\tif vp != null and vp.get_texture() != null:
\t\t\tvar img := vp.get_texture().get_image()
\t\t\tif img != null:
\t\t\t\tbody_dict["png_base64"] = Marshalls.raw_to_base64(img.save_png_to_buffer())
\telse:
\t\tvar fps := Engine.get_frames_per_second()
\t\tbody_dict["fps"] = fps
\t\tbody_dict["frame_time_ms"] = 1000.0 / maxf(1.0, fps)
\tvar payload := JSON.stringify(body_dict)
\tvar body_buf := payload.to_utf8_buffer()
\tvar hdr := ("HTTP/1.1 200 OK\\r\\nContent-Type: application/json\\r\\nConnection: close\\r\\nContent-Length: %d\\r\\n\\r\\n" % body_buf.size()).to_utf8_buffer()
\tpeer.put_data(hdr + body_buf)
\tpeer.disconnect_from_host()
"""

_UNITY_BRIDGE_CS = """\
#if UNITY_EDITOR
using System;
using System.IO;
using System.Net;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace AgsBridge
{
    [InitializeOnLoad]
    public static class AgsBridgeServer
    {
        private static HttpListener _listener;
        private static volatile bool _isPlaying;
        private static volatile string _sceneName = "";
        private static volatile string _rootNodesJson = "[]";
        private static volatile float _fps = 60f;

        static AgsBridgeServer()
        {
            EditorApplication.update += OnMainThreadUpdate;
            AssemblyReloadEvents.beforeAssemblyReload += Stop;
            EditorApplication.quitting += Stop;
            TryStart();
        }

        private static void OnMainThreadUpdate()
        {
            _isPlaying = EditorApplication.isPlaying;
            if (Time.unscaledDeltaTime > 0.0001f)
                _fps = 1f / Time.unscaledDeltaTime;
            var scene = SceneManager.GetActiveScene();
            _sceneName = scene.name ?? "";
            if (scene.IsValid() && scene.isLoaded)
            {
                var roots = scene.GetRootGameObjects();
                var sb = new StringBuilder("[");
                for (int i = 0; i < roots.Length; i++)
                {
                    if (i > 0) sb.Append(',');
                    sb.Append('"').Append(roots[i].name.Replace("\\"", "\\\\\\"")).Append('"');
                }
                sb.Append(']');
                _rootNodesJson = sb.ToString();
            }
        }

        private static void TryStart()
        {
            try
            {
                _listener = new HttpListener();
                _listener.Prefixes.Add("http://127.0.0.1:6078/");
                _listener.Start();
                _listener.BeginGetContext(OnRequest, null);
            }
            catch { /* Port busy or unsupported platform */ }
        }

        private static void OnRequest(IAsyncResult ar)
        {
            var listener = _listener;
            if (listener == null || !listener.IsListening) return;
            HttpListenerContext ctx = null;
            try
            {
                ctx = listener.EndGetContext(ar);
                string reqBody = "";
                if (ctx.Request.HasEntityBody)
                {
                    using (var sr = new StreamReader(ctx.Request.InputStream, Encoding.UTF8))
                        reqBody = sr.ReadToEnd();
                }
                string json;
                if (reqBody.Contains("\\"scene_tree\\""))
                {
                    json = "{\\"ok\\":true,\\"engine\\":\\"unity\\",\\"scene\\":\\"" + _sceneName.Replace("\\"", "\\\\\\"") + "\\",\\"roots\\":" + _rootNodesJson + "}";
                }
                else
                {
                    string fpsStr = _fps.ToString("0.##", System.Globalization.CultureInfo.InvariantCulture);
                    json = "{\\"ok\\":true,\\"engine\\":\\"unity\\",\\"isPlaying\\":" + (_isPlaying ? "true" : "false") + ",\\"fps\\":" + fpsStr + "}";
                }
                byte[] buf = Encoding.UTF8.GetBytes(json);
                ctx.Response.ContentType = "application/json";
                ctx.Response.ContentLength64 = buf.Length;
                ctx.Response.OutputStream.Write(buf, 0, buf.Length);
            }
            catch { /* Ignore aborted client socket */ }
            finally
            {
                try { ctx?.Response.Close(); } catch { }
                try { if (listener.IsListening) listener.BeginGetContext(OnRequest, null); } catch { }
            }
        }

        private static void Stop()
        {
            EditorApplication.update -= OnMainThreadUpdate;
            if (_listener != null && _listener.IsListening) _listener.Stop();
            _listener = null;
        }
    }
}
#endif
"""

_UNREAL_BRIDGE_PY = """\
\"\"\"Unreal Engine 5 Remote Control helper for Agents Game Studio v4 (port 30010).\"\"\"

# Enable plugin `RemoteControl` in your .uproject or run Editor with `-RCWebControlEnable`.
REMOTE_CONTROL_ENDPOINT = "http://127.0.0.1:30010/remote/info"
"""


def resolve_bridge_endpoint(root: Path | None = None, engine_override: str | None = None) -> dict[str, Any]:
    """Resolve active engine, host, port, and bridge capability mode."""
    proj_root = find_project_root(root)
    cfg = resolve_config(proj_root)
    raw_eng = (engine_override or cfg["engine"].get("name") or "none").strip().lower()
    if raw_eng.startswith("unreal"):
        eng = "unreal"
    else:
        eng = raw_eng

    host = str((cfg.get("bridge") or {}).get("host") or "127.0.0.1")
    explicit_port = (cfg.get("bridge") or {}).get("port")

    if eng in HEADLESS_ONLY_ENGINES:
        return {
            "project_root": str(proj_root).replace("\\", "/"),
            "engine": eng,
            "mode": "BRIDGE_HEADLESS_ONLY",
            "host": host,
            "port": explicit_port,
        }
    if eng not in DEFAULT_BRIDGE_PORTS and not explicit_port:
        return {
            "project_root": str(proj_root).replace("\\", "/"),
            "engine": eng,
            "mode": "BRIDGE_UNCONFIGURED",
            "host": host,
            "port": None,
        }
    port = int(explicit_port) if explicit_port else DEFAULT_BRIDGE_PORTS[eng]
    return {
        "project_root": str(proj_root).replace("\\", "/"),
        "engine": eng,
        "mode": "BRIDGE_SUPPORTED",
        "host": host,
        "port": port,
    }


def _tcp_reachable(host: str, port: int, timeout: float = 0.6) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def bridge_status(root: Path | None = None, engine_override: str | None = None, timeout: float = 0.6) -> dict[str, Any]:
    """Check whether the live engine bridge is reachable on localhost."""
    ep = resolve_bridge_endpoint(root=root, engine_override=engine_override)
    mode = ep["mode"]
    if mode in ("BRIDGE_HEADLESS_ONLY", "BRIDGE_UNCONFIGURED") or not ep["port"]:
        return {**ep, "status": mode, "online": False}

    reachable = _tcp_reachable(ep["host"], int(ep["port"]), timeout=timeout)
    return {
        **ep,
        "status": "BRIDGE_ONLINE" if reachable else "BRIDGE_OFFLINE",
        "online": reachable,
    }


def bridge_probe(
    action: str = "metrics",
    params: dict[str, Any] | None = None,
    root: Path | None = None,
    engine_override: str | None = None,
    timeout: float = 1.5,
) -> dict[str, Any]:
    """Query a running engine bridge via HTTP/JSON-RPC and persist perf/screenshot artifacts."""
    proj_root = find_project_root(root)
    ep = resolve_bridge_endpoint(root=proj_root, engine_override=engine_override)
    if ep["mode"] in ("BRIDGE_HEADLESS_ONLY", "BRIDGE_UNCONFIGURED") or not ep["port"]:
        return {
            "ok": False,
            "status": ep["mode"],
            "engine": ep["engine"],
            "host": ep["host"],
            "port": ep["port"],
            "action": action,
            "message": (
                f"Engine '{ep['engine']}' uses CLI headless verification only (no live socket bridge)."
                if ep["mode"] == "BRIDGE_HEADLESS_ONLY"
                else "Bridge endpoint unconfigured — set `engine.name` or `bridge.port` in project.yaml."
            ),
        }

    host, port, eng = ep["host"], int(ep["port"]), ep["engine"]
    req_payload: dict[str, Any]
    path = "/"
    method = "POST"

    if eng == "bevy":
        bevy_method = "bevy/list" if action == "scene_tree" else "bevy/query"
        req_payload = {"jsonrpc": "2.0", "id": 1, "method": bevy_method, "params": params or {}}
    elif eng == "unreal":
        path = "/remote/info"
        method = "GET"
        req_payload = {}
    elif eng == "web":
        path = "/json/version"
        method = "GET"
        req_payload = {}
    else:
        req_payload = {"jsonrpc": "2.0", "id": 1, "method": action, "params": params or {}}

    url = f"http://{host}:{port}{path}"
    try:
        if method == "GET":
            req = urllib.request.Request(url, method="GET")
        else:
            body_bytes = json.dumps(req_payload).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=body_bytes,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw_text = resp.read().decode("utf-8", errors="replace")
            try:
                data = json.loads(raw_text)
            except ValueError:
                data = {"raw": raw_text}
    except urllib.error.HTTPError as exc:
        return {
            "ok": False,
            "status": "BRIDGE_ERROR",
            "engine": eng,
            "host": host,
            "port": port,
            "action": action,
            "message": str(exc),
        }
    except (urllib.error.URLError, OSError, TimeoutError):
        return {
            "ok": False,
            "status": "BRIDGE_OFFLINE",
            "engine": eng,
            "host": host,
            "port": port,
            "action": action,
            "message": f"Bridge offline at {host}:{port} — start Editor/PlayMode or run `ags bridge install`.",
        }

    result: dict[str, Any] = {
        "ok": True,
        "status": "BRIDGE_ONLINE",
        "engine": eng,
        "host": host,
        "port": port,
        "action": action,
        "response": data,
        "timestamp": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }

    if action == "metrics" and ((proj_root / "project.yaml").is_file() or (proj_root / ".ags").is_dir()):
        perf_path = proj_root / ".ags" / "state" / "perf-receipt.json"
        perf_path.parent.mkdir(parents=True, exist_ok=True)
        perf_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        result["perf_receipt"] = ".ags/state/perf-receipt.json"

    if action == "screenshot" and isinstance(data, dict) and isinstance(data.get("png_base64"), str):
        ev_dir = proj_root / "production" / "qa" / "evidence"
        ev_dir.mkdir(parents=True, exist_ok=True)
        stamp = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%d_%H%M%S")
        img_path = ev_dir / f"bridge-capture-{stamp}.png"
        img_path.write_bytes(base64.b64decode(data["png_base64"]))
        result["screenshot_path"] = str(img_path.relative_to(proj_root)).replace("\\", "/")

    return result


def bridge_install(root: Path | None = None, engine_override: str | None = None, force: bool = False) -> dict[str, Any]:
    """Opt-in installer for lightweight Editor/PlayMode bridge scripts (never run during `ags init`)."""
    proj_root = find_project_root(root)
    ep = resolve_bridge_endpoint(root=proj_root, engine_override=engine_override)
    eng = ep["engine"]

    files_to_write: list[tuple[Path, str]] = []
    notes: list[str] = []

    if eng == "godot":
        addon_dir = proj_root / "addons" / "ags_bridge"
        files_to_write.append((addon_dir / "plugin.cfg", _GODOT_PLUGIN_CFG))
        files_to_write.append((addon_dir / "ags_bridge.gd", _GODOT_BRIDGE_GD))
        notes.append("Enable 'AGS Bridge' under Project -> Project Settings -> Plugins in Godot 4.")
    elif eng == "unity":
        ed_dir = proj_root / "Assets" / "Editor" / "AgsBridge"
        files_to_write.append((ed_dir / "AgsBridgeServer.cs", _UNITY_BRIDGE_CS))
        files_to_write.append(
            (
                proj_root / "Assets" / "Editor.meta",
                "fileFormatVersion: 2\nguid: a65b70bffb704c2c9d8f4a7c2e190001\nfolderAsset: yes\n",
            )
        )
        files_to_write.append(
            (
                proj_root / "Assets" / "Editor" / "AgsBridge.meta",
                "fileFormatVersion: 2\nguid: a65b70bffb704c2c9d8f4a7c2e190002\nfolderAsset: yes\n",
            )
        )
        files_to_write.append(
            (
                ed_dir / "AgsBridgeServer.cs.meta",
                "fileFormatVersion: 2\nguid: a65b70bffb704c2c9d8f4a7c2e190003\nMonoImporter:\n  serializedVersion: 2\n",
            )
        )
        notes.append("Unity Editor will compile Assets/Editor/AgsBridge/AgsBridgeServer.cs and listen on 127.0.0.1:6078.")
    elif eng == "unreal":
        py_dir = proj_root / "Content" / "Python"
        files_to_write.append((py_dir / "ags_bridge.py", _UNREAL_BRIDGE_PY))
        notes.append("Enable Unreal's built-in RemoteControl plugin (-RCWebControlEnable on 127.0.0.1:30010).")
    elif eng == "bevy":
        notes.append("Bevy 0.15+ includes native RemotePlugin (BRP) on 127.0.0.1:15702 — add RemotePlugin::default() + RemoteHttpPlugin::default() in Cargo dev feature; zero custom plugin files required.")
    elif eng == "web":
        notes.append("Launch Chromium/Playwright with --remote-debugging-port=9222; zero project source files injected.")
    else:
        return {
            "ok": False,
            "engine": eng,
            "status": ep["mode"],
            "written": [],
            "notes": [f"Engine '{eng}' uses CLI headless runners only; no editor plugin installation applies."],
        }

    written: list[str] = []
    skipped: list[str] = []
    for fpath, content in files_to_write:
        rel = str(fpath.relative_to(proj_root)).replace("\\", "/")
        if fpath.is_file() and not force:
            skipped.append(rel)
            continue
        fpath.parent.mkdir(parents=True, exist_ok=True)
        fpath.write_text(content, encoding="utf-8")
        written.append(rel)

    return {
        "ok": True,
        "engine": eng,
        "port": ep["port"],
        "written": written,
        "skipped": skipped,
        "notes": notes,
    }
