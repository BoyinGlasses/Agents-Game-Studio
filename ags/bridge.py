"""Opt-in local Engine Bridge (`ags bridge status|probe|install`) with safe default ports."""

from __future__ import annotations

import base64
import datetime as _dt
import hashlib
import ipaddress
import json
import math
import socket
import urllib.error
import urllib.request
import zlib
from http.client import HTTPException
from pathlib import Path
from typing import Any

from ags import __version__
from ags._media_codecs import read_png_dimensions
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

# Chromium /json/version and Unreal /remote/info only describe the endpoint.
_PROBE_ACTIONS = {
    "godot": ("metrics", "scene_tree", "screenshot"),
    "unity": ("metrics", "scene_tree"),
    "bevy": ("scene_tree",),
}
_RUN_FIELDS = ("run_id", "scene", "build", "device")
MAX_BRIDGE_RESPONSE_BYTES = 10 * 1024 * 1024  # 10 MiB HTTP bridge response cap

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
\tvar body_dict: Dictionary = {"ok": true, "engine": "godot", "source": "editor", "runtime": false}
\tvar root_node := EditorInterface.get_edited_scene_root()
\tif root_node != null:
\t\tbody_dict["scene"] = root_node.scene_file_path
\tif action == "scene_tree":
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
\telif action == "metrics":
\t\tvar fps := Engine.get_frames_per_second()
\t\tbody_dict["fps"] = fps
\t\tbody_dict["frame_time_ms"] = 1000.0 / maxf(1.0, fps)
\telse:
\t\tbody_dict["ok"] = false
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
        private static volatile float _fps;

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
            _fps = Time.unscaledDeltaTime > 0.0001f ? 1f / Time.unscaledDeltaTime : 0f;
            var scene = SceneManager.GetActiveScene();
            _sceneName = scene.name ?? "";
            if (scene.IsValid() && scene.isLoaded)
            {
                var roots = scene.GetRootGameObjects();
                var sb = new StringBuilder("[");
                for (int i = 0; i < roots.Length; i++)
                {
                    if (i > 0) sb.Append(',');
                    sb.Append('"').Append(roots[i].name.Replace("\\\\", "\\\\\\\\").Replace("\\"", "\\\\\\"").Replace("\\r", " ").Replace("\\n", " ")).Append('"');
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
                string state = "{\\"ok\\":true,\\"engine\\":\\"unity\\",\\"source\\":\\"editor\\",\\"isPlaying\\":" + (_isPlaying ? "true" : "false") + ",\\"scene\\":\\"" + _sceneName.Replace("\\\\", "\\\\\\\\").Replace("\\"", "\\\\\\"").Replace("\\r", " ").Replace("\\n", " ") + "\\",";
                if (reqBody.Contains("\\"scene_tree\\""))
                {
                    json = state + "\\"roots\\":" + _rootNodesJson + "}";
                }
                else if (reqBody.Contains("\\"metrics\\""))
                {
                    string fpsStr = _fps.ToString("0.##", System.Globalization.CultureInfo.InvariantCulture);
                    json = state + "\\"fps\\":" + fpsStr + "}";
                }
                else json = "{\\"ok\\":false}";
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


def _is_loopback_host(host: str) -> bool:
    """Allow only loopback bridge hosts (`localhost`, `127.0.0.0/8`, `::1`) to prevent SSRF."""
    h = host.strip()
    if h.startswith("[") and h.endswith("]"):
        h = h[1:-1].strip()
    if not h:
        return False
    if h.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(h).is_loopback
    except ValueError:
        return False


def _format_url_host(host: str) -> str:
    """Bracket IPv6 literals for HTTP URLs (`::1` -> `[::1]`)."""
    return f"[{host}]" if ":" in host and not (host.startswith("[") and host.endswith("]")) else host


def resolve_bridge_endpoint(root: Path | None = None, engine_override: str | None = None) -> dict[str, Any]:
    """Resolve active engine, host, port, and bridge capability mode."""
    proj_root = find_project_root(root)
    cfg = resolve_config(proj_root)
    raw_eng = (engine_override or cfg["engine"].get("name") or "none").strip().lower()
    if raw_eng.startswith("unreal"):
        eng = "unreal"
    else:
        eng = raw_eng

    raw_host = str((cfg.get("bridge") or {}).get("host") or "127.0.0.1").strip()
    host = raw_host[1:-1].strip() if raw_host.startswith("[") and raw_host.endswith("]") else raw_host
    explicit_port = (cfg.get("bridge") or {}).get("port")

    port = explicit_port or DEFAULT_BRIDGE_PORTS.get(eng)
    probe_actions = _PROBE_ACTIONS.get(eng, ())
    if eng in HEADLESS_ONLY_ENGINES:
        mode, level = "BRIDGE_HEADLESS_ONLY", "headless_only"
    elif not _is_loopback_host(host):
        mode, level, probe_actions = "BRIDGE_UNSUPPORTED_HOST", "blocked_host", ()
    elif not port:
        mode, level = "BRIDGE_UNCONFIGURED", "unconfigured"
    elif probe_actions:
        mode, level = "BRIDGE_SUPPORTED", "runtime_probe"
    else:
        mode, level = "BRIDGE_STATUS_ONLY", "port_probe_only"

    supported_actions = [] if mode == "BRIDGE_UNSUPPORTED_HOST" else ["status", *probe_actions]
    ep: dict[str, Any] = {
        "project_root": str(proj_root).replace("\\", "/"),
        "engine": eng,
        "mode": mode,
        "capability_level": level,
        "host": host,
        "port": port,
        "supported_actions": supported_actions,
        "capabilities": {
            "status": mode in ("BRIDGE_SUPPORTED", "BRIDGE_STATUS_ONLY"),
            **{a: a in probe_actions for a in ("metrics", "scene_tree", "screenshot")},
        },
    }
    if mode == "BRIDGE_UNSUPPORTED_HOST":
        ep["note"] = f"Refusing non-loopback bridge.host '{host}' (only loopback hosts localhost, 127.0.0.1, ::1 are permitted)."
    elif mode == "BRIDGE_STATUS_ONLY":
        target = "CDP port" if eng == "web" else f"port {port}"
        ep["note"] = f"Port-probe diagnostic only (TCP status on {target}); runtime metrics, scene_tree, and screenshot probes are unsupported via ags bridge."
    return ep


def _tcp_reachable(host: str, port: int, timeout: float = 0.6) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except (OSError, OverflowError):
        return False


def bridge_status(root: Path | None = None, engine_override: str | None = None, timeout: float = 0.6) -> dict[str, Any]:
    """Check whether the live engine bridge is reachable on localhost."""
    ep = resolve_bridge_endpoint(root=root, engine_override=engine_override)
    mode = ep["mode"]
    if mode in ("BRIDGE_HEADLESS_ONLY", "BRIDGE_UNCONFIGURED", "BRIDGE_UNSUPPORTED_HOST") or not ep["port"]:
        return {**ep, "status": mode, "online": False}

    reachable = _tcp_reachable(ep["host"], int(ep["port"]), timeout=timeout)
    return {
        **ep,
        "status": "BRIDGE_ONLINE" if reachable else "BRIDGE_OFFLINE",
        "online": reachable,
    }


def _positive(value: Any) -> bool:
    return type(value) in (int, float) and 0 < value < math.inf


def _finite_float(text: str) -> float:
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("Non-finite number in bridge response")
    return value


def _label(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _probe_data(reply: Any, engine: str, action: str) -> dict[str, Any]:
    """Accept the editor plugins' direct replies or a matching JSON-RPC result."""
    def check(obj: Any) -> None:
        if not isinstance(obj, dict):
            raise ValueError("Expected a bridge response object")
        if obj.get("placeholder"):
            raise ValueError("Placeholder bridge response")
        if ("error" in obj or obj.get("isError") or obj.get("ok", True) is not True or obj.get("success", True) is not True
                or str(obj.get("status", "ok")).lower() not in ("ok", "success", "bridge_online")):
            raise ValueError(f"Bridge error: {obj.get('error') or obj.get('message') or 'request failed'}")
        if obj.get("engine", engine) != engine or obj.get("action", action) != action:
            raise ValueError("Bridge response engine/action mismatch")

    check(reply)
    data = reply
    if "jsonrpc" in reply or "result" in reply or engine == "bevy":
        if reply.get("jsonrpc") != "2.0" or type(reply.get("id")) is not int or reply["id"] != 1:
            raise ValueError("Mismatched bridge JSON-RPC response")
        data = reply.get("result")
        if engine == "bevy":
            if not isinstance(data, list) or not data or not all(
                isinstance(row, dict) and type(row.get("entity")) is int and row["entity"] >= 0
                and isinstance(row.get("components"), dict) for row in data
            ):
                raise ValueError("Missing Bevy scene entities")
            return {"source": "runtime", **reply}
        check(data)
        provenance = (*_RUN_FIELDS, "source", "runtime", "isPlaying", "editor", "synthetic", "duration_ms")
        if any(k in reply and reply[k] != data.get(k) for k in provenance):
            raise ValueError("Conflicting bridge response provenance")

    if action == "scene_tree":
        name, nodes = ("root", "children") if engine == "godot" else ("scene", "roots")
        if not _label(data.get(name)) or not isinstance(data.get(nodes), list) or not all(map(_label, data[nodes])):
            raise ValueError(f"Expected {engine} {name} and {nodes}")
    elif action == "metrics":
        timings = [data[k] for k in ("fps", "frame_time_ms") if k in data]
        if not timings or not all(map(_positive, timings)):
            raise ValueError("Expected positive finite fps or frame_time_ms")
    return data


def _screenshot(encoded: Any) -> bytes:
    if not _label(encoded):
        raise ValueError("Missing screenshot png_base64")
    raw = base64.b64decode(encoded, validate=True)
    dims = read_png_dimensions(raw)
    if not dims or len(raw) < 33 or raw[8:12] != b"\0\0\0\r":
        raise ValueError("Invalid screenshot PNG")
    # The media decoder tolerates damaged chunks for analysis. Captures must be intact.
    depth, color = raw[24:26]
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(color)
    if not channels or depth not in (1, 2, 4, 8, 16) or raw[26:29] != bytes(3):
        raise ValueError("Unsupported screenshot PNG format")
    if (depth < 8 and color not in (0, 3)) or (color == 3 and depth == 16):
        raise ValueError("Invalid screenshot PNG depth")
    row = 1 + (dims[0] * channels * depth + 7) // 8
    expected = row * dims[1]
    if expected > 256 * 1024 * 1024:
        raise ValueError("Screenshot exceeds 256 MiB decoded")
    pixels = bytearray()
    palette = False
    pos = 8
    while pos + 12 <= len(raw):
        size = int.from_bytes(raw[pos:pos + 4], "big")
        end = pos + 8 + size
        kind = raw[pos + 4:pos + 8]
        if end + 4 > len(raw) or zlib.crc32(raw[pos + 4:end]) != int.from_bytes(raw[end:end + 4], "big"):
            raise ValueError("Corrupt screenshot PNG chunk")
        if kind == b"IHDR" and pos != 8:
            raise ValueError("Duplicate screenshot PNG header")
        if kind == b"IDAT":
            pixels.extend(raw[pos + 8:end])
        if kind == b"PLTE":
            palette = 0 < size <= 768 and size % 3 == 0
        pos = end + 4
        if kind == b"IEND":
            if size or pos != len(raw):
                raise ValueError("Invalid screenshot PNG end")
            break
    else:
        raise ValueError("Incomplete screenshot PNG")
    decoder = zlib.decompressobj()
    scan = decoder.decompress(pixels, expected + 1)
    if (not decoder.eof or decoder.unused_data or len(scan) != expected or max(scan[::row]) > 4
            or (color == 3 and not palette)):
        raise ValueError("Invalid screenshot PNG pixels")
    return raw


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
    host, port, eng = ep["host"], ep["port"], ep["engine"]
    result = {**ep, "action": action, "source": "unknown", "runtime": False, "budget_eligible": False}

    def failed(status: str, message: str) -> dict[str, Any]:
        return {**result, "ok": False, "budget_eligible": False, "status": status, "message": message}

    if ep["mode"] == "BRIDGE_UNSUPPORTED_HOST":
        return failed(ep["mode"], ep.get("note") or f"Refusing non-loopback bridge host '{host}'.")
    if ep["mode"] == "BRIDGE_HEADLESS_ONLY":
        return failed(ep["mode"], f"Engine '{eng}' uses CLI headless verification only (no live socket bridge).")
    if not port:
        return failed(ep["mode"], "Bridge endpoint unconfigured — set `engine.name` or `bridge.port` in project.yaml.")
    if action not in _PROBE_ACTIONS.get(eng, ()):
        return failed("BRIDGE_UNSUPPORTED_ACTION", f"{eng} bridge does not support {action}")

    method = action
    if eng == "bevy":
        method = "bevy/query"
        params = {"data": {"option": ["bevy_hierarchy::components::parent::Parent"]}, **(params or {})}
    request = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}
    url_host = _format_url_host(host)
    try:
        req = urllib.request.Request(f"http://{url_host}:{port}/", data=json.dumps(request, allow_nan=False).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw_body = resp.read(MAX_BRIDGE_RESPONSE_BYTES + 1)
        if len(raw_body) > MAX_BRIDGE_RESPONSE_BYTES:
            raise ValueError(f"Bridge response exceeds {MAX_BRIDGE_RESPONSE_BYTES} byte limit")
        reply = json.loads(raw_body, parse_float=_finite_float, parse_constant=_finite_float)
        data = _probe_data(reply, eng, action)
    except (urllib.error.HTTPError, HTTPException, ValueError, OverflowError) as exc:
        return failed("BRIDGE_ERROR", str(exc))
    except OSError:
        return failed("BRIDGE_OFFLINE", f"Bridge offline at {url_host}:{port} — start Editor/PlayMode or run `ags bridge install`.")

    # The stock plugins read the editor, even when Unity reports Play Mode.
    source = data.get("source", "editor")
    if data.get("editor") or data.get("isPlaying", True) is not True or data.get("runtime", True) is not True:
        source = "editor"
    runtime = source == "runtime"
    identified = (
        runtime and data.get("engine") == eng and not data.get("synthetic")
        and all(_label(data.get(k)) and data[k].strip().lower() not in ("unknown", "n/a", "none", "unset")
                for k in _RUN_FIELDS)
    )
    now = _dt.datetime.now(_dt.timezone.utc)
    result.update(ok=True, status="BRIDGE_ONLINE", timestamp=now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                  source=source if _label(source) else "unknown", runtime=runtime, response=reply)
    result.update({k: data[k] for k in _RUN_FIELDS if _label(data.get(k))})

    from ags.init_cmd import _atomic_write_bytes

    try:
        if action == "metrics":
            if not identified or not _positive(data.get("duration_ms")):
                result["message"] = "Diagnostic only. Budgets require runtime engine, run_id, scene, build, device and positive duration_ms."
                return result
            result.update(budget_eligible=True, duration_ms=data["duration_ms"])
            if (proj_root / "project.yaml").is_file() or (proj_root / ".ags").is_dir():
                path = ".ags/state/perf-receipt.json"
                _atomic_write_bytes(proj_root / path, (json.dumps(result, indent=2, allow_nan=False) + "\n").encode())
                result["perf_receipt"] = path
        elif action == "screenshot":
            png = _screenshot(data.get("png_base64"))
            folder = "production/qa/evidence" if identified else ".ags/state"
            image = proj_root / folder / f"bridge-capture-{now:%Y%m%d_%H%M%S_%f}.png"
            sidecar = image.with_suffix(".json")
            if image.exists() or sidecar.exists():
                raise FileExistsError(f"Capture already exists: {image.stem}")
            meta = {k: v for k, v in result.items() if k != "response"}
            meta["sha256"] = hashlib.sha256(png).hexdigest()
            _atomic_write_bytes(sidecar, (json.dumps(meta, indent=2, allow_nan=False) + "\n").encode())
            try:
                _atomic_write_bytes(image, png)
            except OSError:
                sidecar.unlink(missing_ok=True)
                raise
            result["screenshot_path"] = image.relative_to(proj_root).as_posix()
    except (ValueError, OSError, zlib.error) as exc:
        return failed("BRIDGE_ERROR", str(exc))
    return result


def bridge_install(root: Path | None = None, engine_override: str | None = None, force: bool = False) -> dict[str, Any]:
    """Opt-in installer for lightweight Editor/PlayMode bridge scripts (never run during `ags init`)."""
    proj_root = find_project_root(root)
    ep = resolve_bridge_endpoint(root=proj_root, engine_override=engine_override)
    eng = ep["engine"]

    files_to_write: list[tuple[Path, str]] = []
    notes: list[str] = []

    port = int(ep["port"] or DEFAULT_BRIDGE_PORTS.get(eng, 0))
    if eng == "godot":
        addon_dir = proj_root / "addons" / "ags_bridge"
        files_to_write.append((addon_dir / "plugin.cfg", _GODOT_PLUGIN_CFG.replace("127.0.0.1:6077", f"127.0.0.1:{port}")))
        files_to_write.append((addon_dir / "ags_bridge.gd", _GODOT_BRIDGE_GD.replace("const PORT := 6077", f"const PORT := {port}")))
        notes.append(f"Enable 'AGS Bridge' under Project -> Project Settings -> Plugins in Godot 4 (127.0.0.1:{port}).")
    elif eng == "unity":
        ed_dir = proj_root / "Assets" / "Editor" / "AgsBridge"
        meta = lambda idx, tail: f"fileFormatVersion: 2\nguid: a65b70bffb704c2c9d8f4a7c2e19000{idx}\n{tail}\n"
        files_to_write.extend([
            (ed_dir / "AgsBridgeServer.cs", _UNITY_BRIDGE_CS.replace("http://127.0.0.1:6078/", f"http://127.0.0.1:{port}/")),
            (proj_root / "Assets" / "Editor.meta", meta(1, "folderAsset: yes")),
            (proj_root / "Assets" / "Editor" / "AgsBridge.meta", meta(2, "folderAsset: yes")),
            (ed_dir / "AgsBridgeServer.cs.meta", meta(3, "MonoImporter:\n  serializedVersion: 2")),
        ])
        notes.append(f"Unity Editor will compile Assets/Editor/AgsBridge/AgsBridgeServer.cs and listen on 127.0.0.1:{port}.")
    elif eng == "unreal":
        py_dir = proj_root / "Content" / "Python"
        files_to_write.append((py_dir / "ags_bridge.py", _UNREAL_BRIDGE_PY.replace("30010", str(port))))
        notes.append(f"Enable Unreal's built-in RemoteControl plugin (-RCWebControlEnable on 127.0.0.1:{port}).")
    elif eng == "bevy":
        notes.append(f"Bevy 0.15+ includes native RemotePlugin (BRP) on 127.0.0.1:{port} — add RemotePlugin::default() + RemoteHttpPlugin::default() in Cargo dev feature; zero custom plugin files required.")
    elif eng == "web":
        notes.append(f"Launch Chromium/Playwright with --remote-debugging-port={port}; zero project source files injected.")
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
