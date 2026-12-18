"""Pure-stdlib JSON-RPC 2.0 MCP server (`ags mcp`) exposing deterministic studio tools."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

from ags import PACKAGE_NAME, __version__
from ags.bridge import bridge_probe, bridge_status
from ags.checks import (
    adr_dep_graph,
    artifact_check,
    assets_check,
    compliance_check,
    creativity_check,
    gdd_structure_check,
    l10n_check,
    lfs_check,
    project_coherence,
    review_scope,
    save_compat_check,
    verify_project,
)
from ags.config import find_project_root, preflight
from ags.doctor import run_doctor
from ags.media import MEDIA_CHECK_KINDS, run_media_check
from ags.media_workshop import WORKSHOP_OPERATIONS, run_media_process
from ags.roles import attach_preflight_briefs, compile_role_brief, route_request
from ags.sim import SIM_ENGINES, load_sim_spec, run_simulation

MCP_PROTOCOL_VERSION = "2024-11-05"
MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MiB stdio frame cap

MCP_TOOLS: list[dict[str, Any]] = [
    {
        "name": "ags_preflight",
        "description": "Resolve AGS project.yaml + local overrides, genres, engine, and receipt status for a skill.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "skill": {"type": "string", "description": "Skill name (e.g., ags-dev, ags-gdd)."},
                "target": {"type": "string", "description": "Optional system slug or target."},
                "include_brief": {"type": "boolean", "description": "Include compiled role brief and subagent briefs."},
                "root": {"type": "string", "description": "Optional project root directory."},
            },
            "required": ["skill"],
        },
    },
    {
        "name": "ags_route",
        "description": "Deterministically route a bilingual (EN/VI) request to canonical AGS skill, mode, domain, roles, lenses, and optional compact briefs.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "request": {"type": "string", "description": "User prompt or task description (English or Vietnamese)."},
                "paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional workspace-relative file paths for path-lens signals.",
                },
                "include_brief": {"type": "boolean", "description": "Include compiled role brief and subagent briefs."},
                "root": {"type": "string", "description": "Optional project root directory."},
            },
            "required": ["request"],
        },
    },
    {
        "name": "ags_brief",
        "description": "Compile a compact role + Creative DNA + Mastercraft checklist brief for a canonical AGS skill.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "skill": {"type": "string", "description": "Canonical skill name (e.g., ags-vfx, ags-audio, ags-dev)."},
                "role": {"type": "string", "description": "Optional explicit role override (e.g., tech-artist, visual-critic)."},
                "lenses": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional extra lens role(s) to apply.",
                },
                "target": {"type": "string", "description": "Optional target system, domain, or file."},
                "mode": {"type": "string", "description": "Optional skill sub-mode (e.g., shader-recipe, adaptive-dsp)."},
                "root": {"type": "string", "description": "Optional project root directory."},
            },
            "required": ["skill"],
        },
    },
    {
        "name": "ags_verify",
        "description": "Run universal + active engine static/compiler checks and write two-tier .ags/state/receipt.json.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "engine": {"type": "string"},
                "fast": {"type": "boolean"},
                "write_receipt": {"type": "boolean"},
                "root": {"type": "string"},
            },
        },
    },
    {
        "name": "ags_check",
        "description": "Run read-only deterministic studio observation checks (adr-graph, gdd, artifacts, coherence, review-scope, lfs, save-compat, l10n, assets, compliance, creativity).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "subcommand": {
                    "type": "string",
                    "enum": [
                        "adr-graph",
                        "gdd",
                        "artifacts",
                        "coherence",
                        "review-scope",
                        "lfs",
                        "save-compat",
                        "l10n",
                        "assets",
                        "compliance",
                        "creativity",
                    ],
                },
                "target": {"type": "string"},
                "phase": {"type": "string"},
                "root": {"type": "string"},
            },
            "required": ["subcommand"],
        },
    },
    {
        "name": "ags_simulate",
        "description": "Run deterministic simulation engine (economy, combat-ttk, odds, idle-curve, graph-solver, throughput) and write sim-receipt.json.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "engine": {"type": "string", "enum": list(SIM_ENGINES)},
                "seed": {"type": "integer"},
                "input_file": {"type": "string"},
                "spec": {"type": "object"},
                "write_receipt": {"type": "boolean"},
                "root": {"type": "string"},
            },
            "required": ["engine"],
        },
    },
    {
        "name": "ags_doctor",
        "description": "Run workspace health diagnostics across harnesses, hooks, engine CLIs, MCP, and skills.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "root": {"type": "string"},
            },
        },
    },
    {
        "name": "ags_bridge_call",
        "description": "Query live Engine Bridge (status, metrics, scene_tree, screenshot) or return honest BRIDGE_OFFLINE / BRIDGE_HEADLESS_ONLY fallback.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["status", "metrics", "scene_tree", "screenshot"]},
                "params": {"type": "object"},
                "engine": {"type": "string"},
                "root": {"type": "string"},
            },
        },
    },
    {
        "name": "ags_media_check",
        "description": "Run pure-stdlib deterministic media QA (sprite, value, gltf, audio, font, shader, or whole-project all). Only kind='all' may write media-receipt.json.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "kind": {"type": "string", "enum": list(MEDIA_CHECK_KINDS)},
                "target": {"type": "string"},
                "anchor": {"type": "string"},
                "cols": {"type": "integer"},
                "rows": {"type": "integer"},
                "cell": {"type": "string"},
                "category": {"type": "string", "enum": ["hero", "prop", "env"]},
                "loop": {"type": "boolean"},
                "allow_burst": {"type": "boolean"},
                "write_receipt": {"type": "boolean"},
                "root": {"type": "string"},
            },
            "required": ["kind"],
        },
    },
    {
        "name": "ags_media_process",
        "description": "Run hybrid Tier-A/Tier-B media workshop operations (tools, synth-sfx, svg-icon, contact-sheet, clean-sprite, master-audio, clean-3d).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "operation": {"type": "string", "enum": list(WORKSHOP_OPERATIONS)},
                "params": {"type": "object"},
                "root": {"type": "string"},
            },
            "required": ["operation"],
        },
    },
]


class _UnknownToolError(KeyError):
    """Raised when `tools/call` references an unregistered MCP tool name."""


def _resolve_root_arg(args: dict[str, Any], default_root: Path | None) -> Path:
    base = find_project_root(default_root).resolve()
    raw = args.get("root")
    if raw is None:
        return base
    if not isinstance(raw, str):
        raise TypeError("MCP 'root' argument must be a string")
    raw_str = raw.strip()
    if not raw_str:
        return base
    cand = _resolve_within_root(raw_str, base)
    if cand is None or any(part.lower() == ".ags" for part in cand.relative_to(base).parts):
        raise ValueError(f"root escapes MCP workspace: {raw}")
    resolved = find_project_root(cand).resolve()
    if not resolved.is_relative_to(base):
        raise ValueError(f"root escapes MCP workspace: {raw}")
    return resolved


def _resolve_within_root(raw_path: str | Path, root: Path) -> Path | None:
    """Resolve `raw_path` relative to `root` and return it only if contained within `root`."""
    root_res = root.resolve()
    p = Path(raw_path)
    resolved = (p if p.is_absolute() else (root_res / p)).resolve()
    return resolved if resolved.is_relative_to(root_res) else None


def _call_tool(name: str, args: dict[str, Any], default_root: Path | None = None) -> tuple[bool, Any]:
    root = _resolve_root_arg(args, default_root)

    if name == "ags_preflight":
        skill = str(args.get("skill") or "ags-start")
        target = str(args["target"]) if args.get("target") else None
        payload = preflight(skill, target=target, root=root)
        if bool(args.get("include_brief", False)):
            payload = attach_preflight_briefs(payload, root=root)
        return False, payload

    if name == "ags_route":
        req_text = str(args.get("request") or "")
        raw_paths = args.get("paths")
        path_list = [str(p) for p in raw_paths if isinstance(p, str)] if isinstance(raw_paths, list) else None
        inc_brief = bool(args.get("include_brief", False))
        return False, route_request(req_text, paths=path_list, root=root, include_brief=inc_brief)

    if name == "ags_brief":
        raw_skill = args.get("skill")
        if not isinstance(raw_skill, str) or not raw_skill.strip():
            raise ValueError("ags_brief requires a non-empty 'skill' string")
        raw_role = args.get("role")
        if raw_role is not None and not isinstance(raw_role, str):
            raise TypeError("ags_brief 'role' must be a string")
        raw_target = args.get("target")
        if raw_target is not None and not isinstance(raw_target, str):
            raise TypeError("ags_brief 'target' must be a string")
        raw_mode = args.get("mode")
        if raw_mode is not None and not isinstance(raw_mode, str):
            raise TypeError("ags_brief 'mode' must be a string")
        raw_lenses = args.get("lenses")
        if raw_lenses is not None:
            if not isinstance(raw_lenses, list) or not all(isinstance(x, str) for x in raw_lenses):
                raise TypeError("ags_brief 'lenses' must be a list of strings")
            lens_list: list[str] | None = [x.strip() for x in raw_lenses if x.strip()]
        else:
            lens_list = None
        return False, compile_role_brief(
            root,
            raw_skill.strip(),
            role=raw_role.strip() if raw_role and raw_role.strip() else None,
            lenses=lens_list,
            target=raw_target.strip() if raw_target and raw_target.strip() else None,
            mode=raw_mode.strip() if raw_mode and raw_mode.strip() else None,
        )

    if name == "ags_verify":
        eng = str(args["engine"]) if args.get("engine") else None
        fast = bool(args.get("fast", False))
        wr = bool(args.get("write_receipt", True))
        rec = verify_project(root=root, engine_override=eng, write_receipt=wr, fast=fast)
        return rec["verdict"] != "PASS", rec

    if name == "ags_check":
        sub = str(args.get("subcommand") or "")
        tgt = args.get("target")
        if sub == "adr-graph":
            if tgt:
                adr_target = _resolve_within_root(str(tgt), root)
                if adr_target is None:
                    msg = f"Target path escapes project root: {tgt}"
                    return True, {"subcommand": sub, "returncode": 1, "stdout": "", "stderr": msg, "error": msg}
            else:
                adr_target = root / "docs" / "architecture"
            res = adr_dep_graph(adr_dir=adr_target)
        elif sub == "gdd":
            if tgt:
                gdd_target = _resolve_within_root(str(tgt), root)
                if gdd_target is None:
                    msg = f"Target path escapes project root: {tgt}"
                    return True, {"subcommand": sub, "returncode": 1, "stdout": "", "stderr": msg, "error": msg}
                res = gdd_structure_check(target=gdd_target, root=root)
            else:
                res = gdd_structure_check(target=None, root=root)
        elif sub == "artifacts":
            res = artifact_check(phase=args.get("phase"), root=root)
        elif sub == "coherence":
            res = project_coherence(root=root)
        elif sub == "review-scope":
            res = review_scope(root=root)
        elif sub == "lfs":
            res = lfs_check(root=root)
        elif sub == "save-compat":
            res = save_compat_check(root=root)
        elif sub == "l10n":
            res = l10n_check(root=root)
        elif sub == "assets":
            res = assets_check(root=root)
        elif sub == "compliance":
            res = compliance_check(root=root)
        elif sub == "creativity":
            res = creativity_check(root=root)
        else:
            raise ValueError(f"Unknown ags_check subcommand: {sub}")
        return res.returncode != 0, {
            "subcommand": sub,
            "returncode": res.returncode,
            "stdout": res.stdout,
            "stderr": res.stderr,
        }

    if name == "ags_simulate":
        eng = str(args.get("engine") or "")
        seed = int(args.get("seed", 42))
        spec = args.get("spec") if isinstance(args.get("spec"), dict) else {}
        wr = bool(args.get("write_receipt", True))
        raw_in = args.get("input_file")
        if isinstance(raw_in, str) and raw_in.strip():
            in_path = _resolve_within_root(raw_in.strip(), root)
            if in_path is None:
                return True, {"engine": eng, "verdict": "FAIL", "error": f"input_file escapes project root: {raw_in}"}
            base_spec = load_sim_spec(input_path=in_path)
            rec = run_simulation(
                eng, spec=base_spec, seed=seed, root=root, write_receipt=wr,
                source_spec=in_path, overrides=spec or None,
            )
        else:
            rec = run_simulation(eng, spec=spec, seed=seed, root=root, write_receipt=wr)
        return rec["verdict"] == "FAIL", rec

    if name == "ags_doctor":
        rep = run_doctor(root)
        return not rep["ok"], rep

    if name == "ags_bridge_call":
        action = str(args.get("action") or "status")
        eng = str(args["engine"]) if args.get("engine") else None
        if action == "status":
            return False, bridge_status(root=root, engine_override=eng)
        params = args.get("params") if isinstance(args.get("params"), dict) else None
        probe = bridge_probe(action=action, params=params, root=root, engine_override=eng)
        return not probe["ok"], probe

    if name == "ags_media_check":
        kind = str(args.get("kind") or "").strip().lower()
        # Security invariant: single-target checks NEVER write .ags/state/media-receipt.json
        wr = bool(args.get("write_receipt", True)) if kind == "all" else False
        res = run_media_check(
            kind=kind,
            target=args.get("target"),
            root=root,
            anchor=args.get("anchor"),
            cols=int(args["cols"]) if args.get("cols") is not None else None,
            rows=int(args["rows"]) if args.get("rows") is not None else None,
            cell=str(args["cell"]) if args.get("cell") else None,
            category=str(args["category"]) if args.get("category") else None,
            loop=bool(args.get("loop", False)),
            allow_burst=bool(args.get("allow_burst", False)),
            write_receipt=wr,
        )
        verdict = res.get("verdict") or res.get("status")
        return verdict == "FAIL", res

    if name == "ags_media_process":
        op = str(args.get("operation") or "").strip().lower()
        params = args.get("params") if isinstance(args.get("params"), dict) else {}
        res = run_media_process(op, params=params, root=root)
        return res.get("status") == "FAIL", res

    raise _UnknownToolError(f"Unknown MCP tool: {name}")


def handle_mcp_request(req: dict[str, Any], default_root: Path | None = None) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 request and return a response dict (or None for notifications)."""
    method = str(req.get("method") or "")
    has_id = "id" in req
    req_id = req.get("id")

    if not has_id or method.startswith("notifications/"):
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": PACKAGE_NAME, "version": __version__},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS}}

    if method == "tools/call":
        params = req.get("params") if isinstance(req.get("params"), dict) else {}
        tname = str(params.get("name") or "")
        raw_args = params.get("arguments")
        if raw_args is not None and not isinstance(raw_args, dict):
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "tools/call 'arguments' must be a JSON object"},
            }
        targs = raw_args if isinstance(raw_args, dict) else {}
        try:
            is_err, payload = _call_tool(tname, targs, default_root=default_root)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload, indent=2)}],
                    "isError": is_err,
                },
            }
        except _UnknownToolError as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": str(exc)},
            }
        except (ValueError, TypeError) as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": str(exc)},
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32603, "message": str(exc)},
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_mcp_stdio(default_root: Path | None = None) -> int:
    """Run stdio JSON-RPC 2.0 loop supporting both line-delimited JSON and Content-Length framing."""
    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer

    while True:
        first_line = stdin.readline()
        if not first_line:
            return 0
        stripped = first_line.strip()
        if not stripped:
            continue

        use_framing = False
        if not stripped.startswith((b"{", b"[")) and re.match(rb"^[A-Za-z][A-Za-z0-9-]*\s*:", stripped):
            headers: dict[bytes, bytes] = {}
            k0, _, v0 = stripped.partition(b":")
            headers[k0.strip().lower()] = v0.strip()
            while True:
                hdr = stdin.readline()
                if not hdr or hdr in (b"\r\n", b"\n"):
                    break
                if b":" in hdr:
                    hk, _, hv = hdr.strip().partition(b":")
                    headers[hk.strip().lower()] = hv.strip()
            if b"content-length" in headers:
                use_framing = True
                try:
                    length = int(headers[b"content-length"].strip())
                    if length < 0:
                        raise ValueError("Invalid Content-Length header")
                    if length > MAX_CONTENT_LENGTH:
                        raise ValueError(f"Content-Length exceeds {MAX_CONTENT_LENGTH} byte limit")
                except ValueError as exc:
                    msg = str(exc) if "exceeds" in str(exc) else "Invalid Content-Length header"
                    encoded = json.dumps(
                        {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": msg}}
                    ).encode("utf-8")
                    stdout.write(f"Content-Length: {len(encoded)}\r\n\r\n".encode("ascii") + encoded)
                    stdout.flush()
                    continue
                chunks: list[bytes] = []
                rem = length
                while rem > 0:
                    piece = stdin.read(min(rem, 65536))
                    if not piece:
                        break
                    chunks.append(piece)
                    rem -= len(piece)
                body = b"".join(chunks)
            else:
                body = stripped
        else:
            body = stripped

        try:
            req = json.loads(body.decode("utf-8", errors="replace"))
        except ValueError:
            resp: dict[str, Any] | None = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": "Parse error"},
            }
        else:
            resp = handle_mcp_request(req, default_root=default_root) if isinstance(req, dict) else None

        if resp is not None:
            encoded = json.dumps(resp).encode("utf-8")
            if use_framing:
                stdout.write(f"Content-Length: {len(encoded)}\r\n\r\n".encode("ascii") + encoded)
            else:
                stdout.write(encoded + b"\n")
            stdout.flush()
