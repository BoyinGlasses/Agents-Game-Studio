"""Command-line entrypoint for Agents Game Studio (`ags` / `python ags_cli.py` / `python .ags/cli.py`)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from ags import PACKAGE_NAME, __version__

_ENGINE_CHOICES = (
    "godot",
    "unity",
    "unreal",
    "web",
    "bevy",
    "love2d",
    "defold",
    "gamemaker",
    "custom",
    "roblox",
    "uefn",
    "none",
)
_HARNESSES = ("codex", "antigravity", "opencode", "claude")
_MEDIA_CHECK_KINDS = ("sprite", "value", "gltf", "audio", "font", "shader", "all")
_SFX_PRESETS = (
    "ui_hover",
    "ui_confirm",
    "ui_back",
    "ui_deny",
    "hit_light",
    "hit_heavy",
    "parry_clang",
    "jump",
    "land",
    "footstep",
    "laser",
    "explosion",
    "pickup",
    "whoosh",
)
_SIM_ENGINES = ("economy", "combat-ttk", "odds", "idle-curve", "graph-solver", "throughput")


def _ensure_utf8_stdio() -> None:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except Exception:
            pass


def _emit_check_result(res: Any) -> int:
    if res.stdout:
        sys.stdout.write(res.stdout)
    if res.stderr:
        sys.stderr.write(res.stderr)
    return res.returncode


def _build_parser() -> Any:
    import argparse

    parser = argparse.ArgumentParser(
        prog="ags",
        description=f"{PACKAGE_NAME} v{__version__} — Multi-harness game studio runtime CLI.",
    )
    parser.add_argument("--version", action="version", version=f"{PACKAGE_NAME} {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    # init
    p_init = sub.add_parser("init", help="Initialize a new AGS v4 game project from core/.")
    p_init.add_argument("target", nargs="?", default=".", help="Target game project directory (default: .)")
    p_init.add_argument("--engine", default="none", choices=list(_ENGINE_CHOICES), help="Target game engine pack.")
    p_init.add_argument(
        "--harness",
        action="append",
        default=None,
        help="Comma-separated harnesses: codex,antigravity,opencode,claude,universal,all",
    )
    p_init.add_argument("--genre", action="append", default=None, help="Comma-separated genre slugs or aliases.")
    p_init.add_argument("--rigor", default=None, choices=["minimal", "standard", "full", "jam", "indie", "studio"])
    p_init.add_argument("--name", default=None, help="Game project name.")
    p_init.add_argument("--lfs", action="store_true", help="Enable Git LFS filter=lfs rules in .gitattributes.")
    p_init.add_argument(
        "--mcp",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Enable/disable ags-studio MCP server registration (default: enabled for indie/studio rigor).",
    )
    p_init.add_argument("--core", default=None, help="Explicit path to AGS core/ directory.")
    p_init.add_argument("--force", action="store_true", help="Allow initializing into a non-empty directory.")

    # sync
    p_sync = sub.add_parser("sync", help="Sync existing game project with core/ non-destructively and rebuild .ags/cli.py.")
    p_sync.add_argument("target", nargs="?", default=".", help="Target game project directory (default: .)")
    p_sync.add_argument("--engine", default=None, choices=list(_ENGINE_CHOICES))
    p_sync.add_argument("--genre", action="append", default=None, help="Update mounted genre cartridges.")
    p_sync.add_argument("--harness", action="append", default=None, help="Harnesses to regenerate.")
    p_sync.add_argument(
        "--mcp",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Enable/disable ags-studio MCP server registration in harness configs.",
    )
    p_sync.add_argument("--force", action="store_true", help="Overwrite locally modified framework-managed files.")
    p_sync.add_argument("--core", default=None, help="Explicit path to AGS core/ directory.")

    # doctor
    p_doc = sub.add_parser("doctor", help="Run health checks on harnesses, hooks, engine CLIs, MCP, and skills.")
    p_doc.add_argument("target", nargs="?", default=None, help="Project directory (default: auto-detect).")
    p_doc.add_argument("--root", default=None, help="Explicit project root directory.")
    p_doc.add_argument("--json", action="store_true", help="Emit JSON output.")

    # verify
    p_ver = sub.add_parser("verify", help="Run universal & engine-aware checks and write two-tier .ags/state/receipt.json.")
    p_ver.add_argument("target", nargs="?", default=None, help="Project directory (default: auto-detect).")
    p_ver.add_argument("--root", default=None, help="Explicit project root directory.")
    p_ver.add_argument("--engine", default=None, choices=list(_ENGINE_CHOICES))
    p_ver.add_argument("--fast", action="store_true", help="Skip commands.test and compiler CLI checks (STATIC_ONLY).")
    p_ver.add_argument("--no-receipt", action="store_true", help="Run checks without writing .ags/state/receipt.json.")
    p_ver.add_argument("--json", action="store_true", help="Emit full JSON receipt to stdout.")

    # preflight
    p_pre = sub.add_parser("preflight", help="Emit resolved config + session/receipt context as JSON for a skill.")
    p_pre.add_argument("skill", help="Skill name (e.g. ags-dev, ags-gdd).")
    p_pre.add_argument("target", nargs="?", default=None, help="Optional system name or project root directory.")
    p_pre.add_argument("--root", default=None, help="Explicit project root directory.")
    p_pre.add_argument("--brief", action="store_true", help="Attach compiled role brief and subagent briefs.")
    p_pre.add_argument("--json", action="store_true", help="Emit JSON output (default).")

    # route
    p_rte = sub.add_parser("route", help="Route a bilingual EN/VI request to canonical AGS skill, mode, domain, and roles.")
    p_rte.add_argument("request", nargs="+", help="User request text (English or Vietnamese).")
    p_rte.add_argument("--path", dest="paths", action="append", default=None, help="Optional file path(s) for path-lens signals.")
    p_rte.add_argument("--brief", action="store_true", help="Include compiled role brief and subagent briefs.")
    p_rte.add_argument("--root", default=None, help="Explicit project root directory.")
    p_rte.add_argument("--json", action="store_true", help="Emit JSON output.")

    # brief
    p_brf = sub.add_parser("brief", help="Compile a compact role + Creative DNA + Mastercraft checklist brief.")
    p_brf.add_argument("skill", help="Canonical skill name (e.g. ags-vfx, ags-audio).")
    p_brf.add_argument("--role", default=None, help="Explicit role override (e.g. tech-artist, visual-critic).")
    p_brf.add_argument("--lens", dest="lenses", action="append", default=None, help="Extra lens role(s) to apply.")
    p_brf.add_argument("--target", default=None, help="Optional target system, domain, or file.")
    p_brf.add_argument("--mode", default=None, help="Optional skill sub-mode (e.g. shader-recipe, adaptive-dsp).")
    p_brf.add_argument("--root", default=None, help="Explicit project root directory.")
    p_brf.add_argument("--json", action="store_true", help="Emit JSON output.")

    # check
    p_chk = sub.add_parser("check", help="Run ported deterministic studio observation checks.")
    p_chk.add_argument("--root", default=None, help="Explicit project root directory.")
    chk_sub = p_chk.add_subparsers(dest="check_cmd", required=True)

    p_adr = chk_sub.add_parser("adr-graph", help="Build ADR dependency graph and detect cycles.")
    p_adr.add_argument("adr_dir", nargs="?", default=None, help="ADR directory (default: docs/architecture).")

    p_gdd = chk_sub.add_parser("gdd", help="Check system GDD section presence.")
    p_gdd.add_argument("target", nargs="?", default=None, help="Optional GDD file or directory.")

    p_art = chk_sub.add_parser("artifacts", help="Evaluate workflow-catalog.yaml artifact specs on disk.")
    p_art.add_argument("--phase", default=None, help="Restrict check to a single phase ID.")
    p_art.add_argument("project_root", nargs="?", default=None, help="Optional project root directory.")

    p_coh = chk_sub.add_parser("coherence", help="Compare project.yaml declarations against real engine artifacts.")
    p_coh.add_argument("project_root", nargs="?", default=None, help="Optional project root directory.")

    p_rec = chk_sub.add_parser("receipts", help="Content-hash and per-section delta checks for review receipts.")
    p_rec.add_argument("receipt_args", nargs=argparse.REMAINDER, help="hash|check|sections-hash|sections-check args.")

    p_scp = chk_sub.add_parser("review-scope", help="Compute incremental cross-GDD review scope.")
    p_scp.add_argument("project_root", nargs="?", default=None, help="Optional project root directory.")

    p_rot = chk_sub.add_parser("rotate-state", help="Rotate active.md narrative below checkpoint to session logs.")
    p_rot.add_argument("--dry-run", action="store_true", help="Preview rotation without modifying files.")
    p_rot.add_argument("project_root", nargs="?", default=None, help="Optional project root directory.")

    p_mig = chk_sub.add_parser("migrate-v1", help="Migrate CCGS v1.0 legacy files to project.yaml.")
    p_mig.add_argument("--dry-run", action="store_true", help="Preview migration without writing.")
    p_mig.add_argument("--finalize", action="store_true", help="Delete legacy .txt mirrors after verifying preservation.")
    p_mig.add_argument("project_root", nargs="?", default=None, help="Optional project root directory.")

    p_mig2 = chk_sub.add_parser("migrate-v2", help="Upgrade project.yaml from schema_version: 1 to schema_version: 2.")
    p_mig2.add_argument("--dry-run", action="store_true", help="Preview migration without writing.")
    p_mig2.add_argument("project_root", nargs="?", default=None, help="Optional project root directory.")

    p_mig3 = chk_sub.add_parser("migrate-v3", help=f"Upgrade project.yaml idempotently to schema_version: 3 (AGS v{__version__}).")
    p_mig3.add_argument("--dry-run", action="store_true", help="Preview migration without writing.")
    p_mig3.add_argument("project_root", nargs="?", default=None, help="Optional project root directory.")

    p_crt = chk_sub.add_parser("creativity", help="Scan code/UI/scenes for placeholders, scoped slop fonts, and hitstop deadlocks.")
    p_crt.add_argument("project_root", nargs="?", default=None)

    p_lfs = chk_sub.add_parser("lfs", help="Check large/binary files against Git LFS rules in .gitattributes.")
    p_lfs.add_argument("project_root", nargs="?", default=None)

    p_sav = chk_sub.add_parser("save-compat", help="Verify monotonic save_version migrators and golden fixtures.")
    p_sav.add_argument("project_root", nargs="?", default=None)

    p_l10n = chk_sub.add_parser("l10n", help="Check hardcoded UI strings, locale key parity, placeholders, and freeze.")
    p_l10n.add_argument("project_root", nargs="?", default=None)

    p_ast = chk_sub.add_parser("assets", help="Validate studio asset naming and AI provenance manifest.")
    p_ast.add_argument("project_root", nargs="?", default=None)

    p_cmp = chk_sub.add_parser("compliance", help="Scan GDDs, config, and manifests for rating/privacy/AI triggers.")
    p_cmp.add_argument("project_root", nargs="?", default=None)

    for _cp in (p_adr, p_gdd, p_art, p_coh, p_rec, p_scp, p_rot, p_mig, p_mig2, p_mig3, p_crt, p_lfs, p_sav, p_l10n, p_ast, p_cmp):
        _cp.add_argument("--root", default=argparse.SUPPRESS, help="Explicit project root directory.")

    # media
    p_med = sub.add_parser("media", help="Pure-stdlib media QA and hybrid Tier-A/Tier-B creative workshop.")
    med_sub = p_med.add_subparsers(dest="media_cmd", required=True)

    p_mt = med_sub.add_parser("tools", help="Detect installed optional local media tools (Pillow/ImageMagick/FFmpeg/Blender).")
    p_mt.add_argument("--json", action="store_true", help="Emit JSON output.")

    p_mc = med_sub.add_parser("check", help="Run deterministic media QA checks (`all` writes media-receipt.json).")
    p_mc.add_argument("kind", choices=list(_MEDIA_CHECK_KINDS))
    p_mc.add_argument("target", nargs="?", default=None, help="Target file or directory.")
    p_mc.add_argument("--anchor", default=None, help="Reference Master Anchor PNG for sprite checks.")
    p_mc.add_argument("--cols", type=int, default=None)
    p_mc.add_argument("--rows", type=int, default=None)
    p_mc.add_argument("--cell", default=None, help="Sprite cell size WxH (e.g. 64x64).")
    p_mc.add_argument("--category", default=None, choices=["hero", "prop", "env"])
    p_mc.add_argument("--loop", action="store_true", help="Verify seamless audio loop seam.")
    p_mc.add_argument("--allow-burst", action="store_true", help="Exempt VFX bursts from sprite scale-drift failures.")
    p_mc.add_argument("--no-receipt", action="store_true", help="Skip writing .ags/state/media-receipt.json for `all`.")
    p_mc.add_argument("--root", default=None)
    p_mc.add_argument("--json", action="store_true")

    p_ms = med_sub.add_parser("synth-sfx", help="Synthesize 48kHz clip-free WAV SFX presets with pure stdlib.")
    p_ms.add_argument("preset", choices=list(_SFX_PRESETS))
    p_ms.add_argument("--out", required=True, help="Output WAV path (e.g. assets/audio/sfx_ui_hover_01.wav).")
    p_ms.add_argument("--variations", type=int, default=1)
    p_ms.add_argument("--seed", type=int, default=42)
    p_ms.add_argument("--duration", type=float, default=None)
    p_ms.add_argument("--root", default=None)
    p_ms.add_argument("--json", action="store_true")

    p_mp = med_sub.add_parser("process", help="Run Tier-A (contact-sheet, svg-icon) or Tier-B (clean-sprite, master-audio, clean-3d) workshop ops.")
    p_mp.add_argument("operation", choices=["contact-sheet", "svg-icon", "clean-sprite", "master-audio", "clean-3d"])
    p_mp.add_argument("--input", dest="inputs", action="append", default=None, help="Input file path(s).")
    p_mp.add_argument("--out", default=None, help="Output file path.")
    p_mp.add_argument("--kind", default=None, help="SVG icon kind or audio mastering kind (sfx|ui|music|vo|ambience|auto).")
    p_mp.add_argument("--cols", type=int, default=4)
    p_mp.add_argument("--pad", type=int, default=4)
    p_mp.add_argument("--size", type=int, default=64)
    p_mp.add_argument("--gutter", type=int, default=2)
    p_mp.add_argument("--loop-fade-ms", type=int, default=0)
    p_mp.add_argument("--category", default="prop", choices=["hero", "prop", "env"])
    p_mp.add_argument("--no-lods", action="store_true")
    p_mp.add_argument("--root", default=None)
    p_mp.add_argument("--json", action="store_true")

    # simulate
    p_sim = sub.add_parser("simulate", help="Run deterministic pure-stdlib simulation engines and write sim-receipt.json.")
    p_sim.add_argument("sim_engine", choices=list(_SIM_ENGINES), help="Simulation engine name.")
    p_sim.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed (default: 42).")
    p_sim.add_argument("--input", dest="input_file", default=None, help="JSON or YAML simulation spec file.")
    p_sim.add_argument("--params", default=None, help="Inline JSON overrides.")
    p_sim.add_argument("--no-receipt", action="store_true", help="Skip writing .ags/state/sim-receipt.json.")
    p_sim.add_argument("--json", action="store_true", help="Emit JSON output to stdout.")
    p_sim.add_argument("--root", default=None, help="Optional project root directory.")

    # mcp
    p_mcp = sub.add_parser("mcp", help="Run pure-stdlib JSON-RPC 2.0 stdio MCP server.")
    p_mcp.add_argument("--root", default=None, help="Optional project root override.")

    # bridge
    p_brg = sub.add_parser("bridge", help="Manage or probe the opt-in live Engine Bridge.")
    p_brg.add_argument("bridge_cmd", choices=["status", "probe", "install"], help="Bridge action.")
    p_brg.add_argument("--action", default="metrics", choices=["metrics", "scene_tree", "screenshot"])
    p_brg.add_argument("--engine", default=None, choices=list(_ENGINE_CHOICES))
    p_brg.add_argument("--force", action="store_true", help="Overwrite existing bridge plugin scripts on install.")
    p_brg.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_brg.add_argument("--root", default=None, help="Optional project root directory.")

    # hook
    p_hook = sub.add_parser("hook", help="Execute a unified AGS lifecycle hook for a specific harness.")
    p_hook.add_argument("--harness", required=True, choices=list(_HARNESSES), help="Harness schema adapter.")
    p_hook.add_argument("event", help="Hook event name (e.g. SessionStart, PreToolUse, PostToolUse, story_gate, Stop).")
    p_hook.add_argument("--root", default=None, help="Optional project root override.")

    # build (repo-only maintainer command; hidden in standalone bundled .ags/cli.py)
    import ags as _ags_pkg

    if not (getattr(_ags_pkg, "_EMBEDDED_MODULES", None) or getattr(_ags_pkg, "_IS_BUNDLED", False)):
        p_bld = sub.add_parser("build", help="Compile core/skills -> skills/, root hooks.json, and plugin manifests.")
        p_bld.add_argument("--check", action="store_true", help="Exit 0 only if all build outputs match core/.")
        p_bld.add_argument("--root", default=None, help="Optional repository root override.")

    return parser


def _parse_hook_fast(raw_argv: list[str]) -> tuple[str, str, str | None] | None:
    """Fast-path `ags hook --harness <h> [--root <r>] <event>` to skip building 30 subparsers."""
    if not raw_argv or raw_argv[0] != "hook":
        return None
    harness = root = event = None
    i = 1
    n = len(raw_argv)
    while i < n:
        tok = raw_argv[i]
        if tok in ("-h", "--help"):
            return None
        if tok == "--harness" and i + 1 < n:
            harness = raw_argv[i + 1]
            i += 2
        elif tok.startswith("--harness="):
            harness = tok.split("=", 1)[1]
            i += 1
        elif tok == "--root" and i + 1 < n:
            root = raw_argv[i + 1]
            i += 2
        elif tok.startswith("--root="):
            root = tok.split("=", 1)[1]
            i += 1
        elif tok.startswith("-"):
            return None
        elif event is None:
            event = tok
            i += 1
        else:
            return None
    return (harness, event, root) if harness in _HARNESSES and event else None


def main(argv: list[str] | None = None) -> int:
    _ensure_utf8_stdio()
    fast_hook = _parse_hook_fast(sys.argv[1:] if argv is None else list(argv))
    if fast_hook is not None:
        from ags.hooks import run_hook_cli

        h_name, h_event, h_root = fast_hook
        if h_root:
            from ags.config import find_project_root

            root = find_project_root(h_root)
        else:
            root = None
        rc, out, err = run_hook_cli(h_name, h_event, root=root)
        if out:
            sys.stdout.write(out)
        if err:
            sys.stderr.write(err)
        return rc

    parser = _build_parser()
    args = parser.parse_args(argv)

    cmd = args.command
    if cmd == "init":
        from ags.init_cmd import run_init

        try:
            res = run_init(
                target=args.target,
                engine=args.engine,
                harnesses=args.harness,
                rigor=args.rigor,
                name=args.name,
                genres=args.genre,
                lfs=args.lfs,
                enable_mcp=args.mcp,
                core_dir=args.core,
                force=args.force,
            )
        except (ValueError, FileNotFoundError) as exc:
            sys.stderr.write(f"ags init error: {exc}\n")
            return 2
        sys.stdout.write(json.dumps(res, indent=2) + "\n")
        return 0

    if cmd == "sync":
        from ags.init_cmd import run_sync

        try:
            res = run_sync(
                target=args.target,
                engine=args.engine,
                harnesses=args.harness,
                genres=args.genre,
                enable_mcp=args.mcp,
                force=args.force,
                core_dir=args.core,
            )
        except (ValueError, FileNotFoundError) as exc:
            sys.stderr.write(f"ags sync error: {exc}\n")
            return 2
        sys.stdout.write(json.dumps(res, indent=2) + "\n")
        return 0

    if cmd == "doctor":
        from ags.doctor import format_doctor_report, run_doctor

        root_arg = args.root or args.target
        root = Path(root_arg) if root_arg else None
        rep = run_doctor(root)
        if args.json:
            sys.stdout.write(json.dumps(rep, indent=2) + "\n")
        else:
            sys.stdout.write(format_doctor_report(rep))
        return 0 if rep["ok"] else 1

    if cmd == "verify":
        from ags.checks import verify_project

        root_arg = args.root or args.target
        root = Path(root_arg) if root_arg else None
        receipt = verify_project(
            root=root,
            engine_override=args.engine,
            write_receipt=not args.no_receipt,
            fast=args.fast,
        )
        if args.json:
            sys.stdout.write(json.dumps(receipt, indent=2) + "\n")
        else:
            sys.stdout.write(
                f"AGS Verify [{receipt['engine']}] verdict={receipt['verdict']} "
                f"tier={receipt['verification_tier']} tree_hash={receipt['tree_hash'][:12]}\n"
            )
            for chk in receipt["checks"]:
                sys.stdout.write(f"  [{chk['status']}] {chk['name']}\n")
            for err in receipt["errors"]:
                sys.stdout.write(f"  ERROR: {err}\n")
            for warn in receipt["warnings"]:
                sys.stdout.write(f"  WARN: {warn}\n")
        return 0 if receipt["verdict"] == "PASS" else 1

    if cmd == "preflight":
        from ags.config import preflight

        root = Path(args.root) if args.root else None
        payload = preflight(args.skill, target=args.target, root=root)
        if args.brief:
            from ags.roles import attach_preflight_briefs

            payload = attach_preflight_briefs(payload, root=root)
        sys.stdout.write(json.dumps(payload, indent=2) + "\n")
        return 0

    if cmd == "route":
        from ags.roles import route_request

        root = Path(args.root) if args.root else None
        res = route_request(" ".join(args.request), paths=args.paths, root=root, include_brief=args.brief)
        if args.json:
            sys.stdout.write(json.dumps(res, indent=2) + "\n")
        elif not res["matched"]:
            sys.stdout.write("AGS Route: unmatched (confidence=low)\n")
        else:
            mode_s = f"/{res['mode']}" if res["mode"] else ""
            dom_s = f" domain={res['domain']}" if res["domain"] else ""
            sys.stdout.write(
                f"AGS Route: {res['skill']}{mode_s}{dom_s} (confidence={res['confidence']})\n"
                f"  Lenses: {', '.join(res['lenses']) or 'none'} | Engine: {', '.join(res['engine_role']) or 'none'}\n"
                f"  Next: {res['next_command']}\n"
            )
            if args.brief and res.get("brief"):
                sys.stdout.write("\n" + res["brief"] + "\n")
        return 0

    if cmd == "brief":
        from ags.roles import compile_role_brief

        root = Path(args.root) if args.root else Path.cwd()
        res = compile_role_brief(
            root,
            args.skill,
            role=args.role,
            lenses=args.lenses,
            target=args.target,
            mode=args.mode,
        )
        if args.json:
            sys.stdout.write(json.dumps(res, indent=2) + "\n")
        else:
            sys.stdout.write(res["brief"] + "\n")
        return 0

    if cmd == "check":
        from ags.checks import (
            adr_dep_graph,
            artifact_check,
            assets_check,
            compliance_check,
            creativity_check,
            gdd_structure_check,
            l10n_check,
            lfs_check,
            migrate_v1_config,
            migrate_v2_check,
            migrate_v3_check,
            project_coherence,
            review_receipts,
            review_scope,
            rotate_session_state,
            save_compat_check,
        )

        ccmd = args.check_cmd
        root_flag = getattr(args, "root", None)
        if ccmd == "adr-graph":
            return _emit_check_result(adr_dep_graph(args.adr_dir, root=Path(root_flag) if root_flag else None))
        if ccmd == "gdd":
            return _emit_check_result(gdd_structure_check(args.target, root=Path(root_flag) if root_flag else None))
        if ccmd == "receipts":
            rec_args: list[str] = []
            rec_root = root_flag
            raw_rec = list(args.receipt_args)
            idx = 0
            while idx < len(raw_rec):
                tok = raw_rec[idx]
                if tok == "--root":
                    if idx + 1 >= len(raw_rec):
                        sys.stderr.write("error: argument --root: expected one argument\n")
                        return 2
                    rec_root = raw_rec[idx + 1]
                    idx += 2
                elif tok.startswith("--root="):
                    rec_root = tok.split("=", 1)[1]
                    idx += 1
                else:
                    rec_args.append(tok)
                    idx += 1
            return _emit_check_result(review_receipts(rec_args, root=Path(rec_root) if rec_root else None))
        root_val = root_flag or getattr(args, "project_root", None)
        root = Path(root_val) if root_val else None
        if ccmd == "artifacts":
            return _emit_check_result(artifact_check(phase=args.phase, root=root))
        if ccmd == "coherence":
            return _emit_check_result(project_coherence(root=root))
        if ccmd == "review-scope":
            return _emit_check_result(review_scope(root=root))
        if ccmd == "rotate-state":
            return _emit_check_result(rotate_session_state(dry_run=args.dry_run, root=root))
        if ccmd == "migrate-v1":
            return _emit_check_result(
                migrate_v1_config(dry_run=args.dry_run, finalize=args.finalize, root=root)
            )
        if ccmd == "migrate-v2":
            return _emit_check_result(migrate_v2_check(dry_run=args.dry_run, root=root))
        if ccmd == "migrate-v3":
            return _emit_check_result(migrate_v3_check(dry_run=args.dry_run, root=root))
        if ccmd == "creativity":
            return _emit_check_result(creativity_check(root=root))
        if ccmd == "lfs":
            return _emit_check_result(lfs_check(root=root))
        if ccmd == "save-compat":
            return _emit_check_result(save_compat_check(root=root))
        if ccmd == "l10n":
            return _emit_check_result(l10n_check(root=root))
        if ccmd == "assets":
            return _emit_check_result(assets_check(root=root))
        if ccmd == "compliance":
            return _emit_check_result(compliance_check(root=root))

    if cmd == "media":
        mcmd = args.media_cmd
        if mcmd == "tools":
            from ags.media_workshop import detect_workshop_tools

            rep = detect_workshop_tools()
            sys.stdout.write(json.dumps(rep, indent=2) + "\n")
            return 0
        if mcmd == "check":
            from ags.media import run_media_check

            root = Path(args.root) if args.root else None
            try:
                res = run_media_check(
                    kind=args.kind,
                    target=args.target,
                    root=root,
                    anchor=args.anchor,
                    cols=args.cols,
                    rows=args.rows,
                    cell=args.cell,
                    category=args.category,
                    loop=args.loop,
                    allow_burst=args.allow_burst,
                    write_receipt=(args.kind == "all" and not args.no_receipt),
                )
            except (ValueError, FileNotFoundError) as exc:
                sys.stderr.write(f"ags media check error: {exc}\n")
                return 2
            sys.stdout.write(json.dumps(res, indent=2) + "\n")
            verdict = res.get("verdict") or res.get("status")
            return 1 if verdict == "FAIL" else 0
        if mcmd == "synth-sfx":
            from ags.media_workshop import synth_sfx

            root = Path(args.root) if args.root else None
            try:
                res = synth_sfx(
                    args.preset,
                    args.out,
                    variations=args.variations,
                    seed=args.seed,
                    duration=args.duration,
                    root=root,
                )
            except (ValueError, FileNotFoundError, IsADirectoryError, PermissionError) as exc:
                if args.json:
                    sys.stdout.write(json.dumps({"status": "FAIL", "operation": "synth-sfx", "error": str(exc)}, indent=2) + "\n")
                sys.stderr.write(f"ags media synth-sfx error: {exc}\n")
                return 1
            sys.stdout.write(json.dumps(res, indent=2) + "\n")
            return 0 if res.get("status") != "FAIL" else 1
        if mcmd == "process":
            from ags.media_workshop import run_media_process

            root = Path(args.root) if args.root else None
            in_list = list(args.inputs or [])
            params = {
                "inputs": in_list,
                "input": in_list[0] if in_list else "",
                "out": args.out,
                "kind": args.kind,
                "cols": args.cols,
                "pad": args.pad,
                "size": args.size,
                "gutter": args.gutter,
                "loop_fade_ms": args.loop_fade_ms,
                "category": args.category,
                "make_lods": not args.no_lods,
            }
            try:
                res = run_media_process(args.operation, params=params, root=root)
            except (ValueError, FileNotFoundError, IsADirectoryError, PermissionError) as exc:
                if args.json:
                    sys.stdout.write(json.dumps({"status": "FAIL", "operation": args.operation, "error": str(exc)}, indent=2) + "\n")
                sys.stderr.write(f"ags media process error: {exc}\n")
                return 1
            sys.stdout.write(json.dumps(res, indent=2) + "\n")
            return 0 if res.get("status") not in ("FAIL",) else 1

    if cmd == "simulate":
        from ags.sim import format_sim_markdown, load_sim_spec, run_simulation

        try:
            spec = load_sim_spec(args.input_file)
            root = Path(args.root) if args.root else None
            rec = run_simulation(
                args.sim_engine,
                spec=spec,
                seed=args.seed,
                root=root,
                write_receipt=not args.no_receipt,
                source_spec=Path(args.input_file).resolve() if args.input_file else None,
                overrides=load_sim_spec(inline_params=args.params),
            )
        except (ValueError, FileNotFoundError) as exc:
            sys.stderr.write(f"ags simulate error: {exc}\n")
            return 2
        if args.json:
            sys.stdout.write(json.dumps(rec, indent=2) + "\n")
        else:
            sys.stdout.write(format_sim_markdown(rec))
        return 1 if rec["verdict"] == "FAIL" else 0

    if cmd == "mcp":
        from ags.mcp import serve_mcp_stdio

        return serve_mcp_stdio(Path(args.root) if args.root else None)

    if cmd == "bridge":
        from ags.bridge import bridge_install, bridge_probe, bridge_status

        root = Path(args.root) if args.root else None
        if args.bridge_cmd == "status":
            res = bridge_status(root=root, engine_override=args.engine)
            sys.stdout.write(json.dumps(res, indent=2) + "\n")
            return 0
        if args.bridge_cmd == "probe":
            res = bridge_probe(action=args.action, root=root, engine_override=args.engine)
            sys.stdout.write(json.dumps(res, indent=2) + "\n")
            return 0 if res.get("ok") else 1
        if args.bridge_cmd == "install":
            res = bridge_install(root=root, engine_override=args.engine, force=args.force)
            sys.stdout.write(json.dumps(res, indent=2) + "\n")
            return 0 if res.get("ok") else 1

    if cmd == "hook":
        from ags.hooks import run_hook_cli

        if args.root:
            from ags.config import find_project_root

            root = find_project_root(args.root)
        else:
            root = None
        rc, out, err = run_hook_cli(args.harness, args.event, root=root)
        if out:
            sys.stdout.write(out)
        if err:
            sys.stderr.write(err)
        return rc

    if cmd == "build":
        from ags.build import run_build

        rc, msg = run_build(Path(args.root) if args.root else None, check=args.check)
        sys.stdout.write(msg)
        return rc

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
