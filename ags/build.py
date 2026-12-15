"""Compile core/skills -> skills/, generate root hooks.json, and sync plugin manifests."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from ags import PACKAGE_NAME, __version__

_DISPLAY_NAME = "Agents Game Studio"
_SHORT_DESC = "Build games across Codex, Antigravity, OpenCode, and Claude Code"
_LONG_DESC = (
    "Universal end-to-end creative multi-harness game studio OS with 26 workflow skills, 12 genre cartridges, "
    "9 engine packs, pure-stdlib media QA & workshop, deterministic simulation lab, MCP server, director gates, and verification hooks."
)
_DEFAULT_PROMPT = "Initialize or advance a game project with Agents Game Studio."
_PLUGIN_LOGO = "assets/logo.png"
_CODEX_LOGO = "./assets/logo.png"
_CODEX_AUTHOR = "BoyinGlasses"
_BRAND_COLOR = "#38BDF8"


def _expected_root_hooks() -> dict[str, Any]:
    """Generate Antigravity plugin-root camelCase hooks.json (disabled globally; active per-project via .agents/hooks.json)."""

    def cmd(event: str) -> str:
        return f"python ags_cli.py hook --harness antigravity {event}"

    return {
        PACKAGE_NAME: {
            "enabled": False,
            "SessionStart": [
                {
                    "type": "command",
                    "command": cmd("SessionStart"),
                    "timeout": 10,
                }
            ],
            "PreToolUse": [
                {
                    "matcher": "run_command|edit_file|write_file|write_to_file|replace_file_content|multi_replace_file_content|delete_file|remove_file|move_file|rename_file|call_mcp_tool|mcp_call_tool|mcp_.*(?:apply_edits|run_checks)",
                    "hooks": [
                        {
                            "type": "command",
                            "command": cmd("PreToolUse"),
                            "timeout": 15,
                        }
                    ],
                }
            ],
            "PostToolUse": [
                {
                    "matcher": "edit_file|write_file|write_to_file|replace_file_content|multi_replace_file_content|delete_file|remove_file|move_file|rename_file|call_mcp_tool|mcp_call_tool|mcp_.*apply_edits",
                    "hooks": [
                        {
                            "type": "command",
                            "command": cmd("PostToolUse"),
                            "timeout": 10,
                        }
                    ],
                }
            ],
            "Stop": [
                {
                    "type": "command",
                    "command": cmd("Stop"),
                    "timeout": 10,
                }
            ],
        }
    }


def _updated_root_plugin(existing: dict[str, Any]) -> dict[str, Any]:
    data = dict(existing)
    data.setdefault("$schema", "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json")
    data["name"] = PACKAGE_NAME
    data["version"] = __version__
    data["description"] = (
        "Agents Game Studio (AGS v4): universal 11-engine (9 engine packs), 12-genre creative multi-harness game studio OS, "
        "pure-stdlib media QA & workshop, simulation lab, MCP server, specialist roles, project scaffold, and validation hooks."
    )
    data.setdefault("author", {"name": "BoyinGlasses"})
    data["repository"] = "https://github.com/BoyinGlasses/Agents-Game-Studio"
    data.setdefault("license", "MIT")
    data["keywords"] = [
        "agents-game-studio",
        "game-development",
        "codex",
        "antigravity",
        "opencode",
        "claude",
        "godot",
        "unity",
        "unreal",
        "skills",
    ]
    extensions = dict(data.get("extensions") or {})
    openai_ext = dict(extensions.get("com.openai") or {})
    iface = dict(openai_ext.get("interface") or {})
    iface.update(
        {
            "displayName": _DISPLAY_NAME,
            "shortDescription": _SHORT_DESC,
            "longDescription": _LONG_DESC,
            "developerName": iface.get("developerName") or "BoyinGlasses",
            "category": iface.get("category") or "Productivity",
            "capabilities": iface.get("capabilities") or ["Read", "Write"],
            "defaultPrompt": _DEFAULT_PROMPT,
            "brandColor": _BRAND_COLOR,
            "logo": _CODEX_LOGO,
            "composerIcon": _CODEX_LOGO,
        }
    )
    openai_ext["interface"] = iface
    extensions["com.openai"] = openai_ext
    data["extensions"] = extensions
    data["displayName"] = _DISPLAY_NAME
    data["logo"] = _PLUGIN_LOGO
    return data


def _updated_codex_plugin(existing: dict[str, Any]) -> dict[str, Any]:
    data = dict(existing)
    data["name"] = PACKAGE_NAME
    data["version"] = __version__
    data["description"] = (
        "Agents Game Studio (AGS v4): universal creative multi-harness game studio workflows and project template."
    )
    data.setdefault("author", {"name": _CODEX_AUTHOR})
    data["skills"] = "./skills/"
    iface = dict(data.get("interface") or {})
    iface.update(
        {
            "displayName": _DISPLAY_NAME,
            "shortDescription": _SHORT_DESC,
            "longDescription": _LONG_DESC,
            "developerName": iface.get("developerName") or _CODEX_AUTHOR,
            "category": iface.get("category") or "Productivity",
            "capabilities": iface.get("capabilities") or ["Read", "Write"],
            "defaultPrompt": _DEFAULT_PROMPT,
            "brandColor": _BRAND_COLOR,
            "logo": _CODEX_LOGO,
            "composerIcon": _CODEX_LOGO,
        }
    )
    data["interface"] = iface
    return data


def _updated_marketplace(existing: dict[str, Any]) -> dict[str, Any]:
    data = dict(existing)
    data["name"] = PACKAGE_NAME
    iface = dict(data.get("interface") or {})
    iface["displayName"] = _DISPLAY_NAME
    data["interface"] = iface
    plugins = list(data.get("plugins") or [])
    first = dict(plugins[0]) if plugins else {}
    first["name"] = PACKAGE_NAME
    first["source"] = {
        **dict(first.get("source") or {}),
        "source": "url",
        "url": "https://github.com/BoyinGlasses/Agents-Game-Studio.git",
        "ref": "main",
    }
    first["policy"] = {
        **dict(first.get("policy") or {}),
        "installation": "AVAILABLE",
        "authentication": "ON_INSTALL",
    }
    first["category"] = "Productivity"
    data["plugins"] = [first, *plugins[1:]]
    return data


def _read_json_or_empty(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        loaded = json.loads(path.read_text(encoding="utf-8-sig"))
        return loaded if isinstance(loaded, dict) else {}
    except (OSError, ValueError):
        return {}


def _snapshot_tree(root: Path, pattern: str = "*") -> dict[str, bytes]:
    if not root.is_dir():
        return {}
    out: dict[str, bytes] = {}
    for p in sorted(root.rglob(pattern)):
        rel_p = p.relative_to(root)
        if "__pycache__" in rel_p.parts or p.suffix == ".pyc" or p.name in (".DS_Store", "Thumbs.db"):
            continue
        if p.is_file():
            rel = str(rel_p).replace("\\", "/")
            out[rel] = p.read_bytes()
    return out


def _tree_drift(label: str, source: Mapping[str, bytes | str], actual: Mapping[str, bytes | str]) -> list[str]:
    drifts = []
    missing = sorted(source.keys() - actual.keys())
    extra = sorted(actual.keys() - source.keys())
    changed = sorted(k for k in source.keys() & actual.keys() if source[k] != actual[k])
    if missing:
        drifts.append(f"{label} missing {len(missing)} file(s): {', '.join(missing[:5])}")
    if extra:
        drifts.append(f"{label} has {len(extra)} stale file(s): {', '.join(extra[:5])}")
    if changed:
        drifts.append(f"{label} differs on {len(changed)} file(s): {', '.join(changed[:5])}")
    return drifts


def run_build(repo_root: Path | None = None, check: bool = False) -> tuple[int, str]:
    """Compile root skills/, root hooks.json, and plugin manifests; or verify sync with --check."""
    root = (repo_root or Path(__file__).resolve().parents[1]).resolve()
    core_skills = root / "core" / "skills"
    root_skills = root / "skills"

    if not core_skills.is_dir():
        return 1, f"ERROR: core/skills directory not found at {core_skills}\n"
    if not any(p.is_file() for p in core_skills.glob("*/SKILL.md")):
        return 1, "ERROR: core/skills contains no skill entry points\n"

    drifts: list[str] = []
    manifest_specs = []
    for rel, render in (
        ("hooks.json", None),
        ("plugin.json", _updated_root_plugin),
        (".codex-plugin/plugin.json", _updated_codex_plugin),
        (".agents/plugins/marketplace.json", _updated_marketplace),
    ):
        path = root / rel
        actual = _read_json_or_empty(path)
        try:
            expected = render(actual) if render else _expected_root_hooks()
        except (TypeError, ValueError) as exc:
            drifts.append(f"{rel}: invalid manifest structure ({exc})")
            continue
        manifest_specs.append((path, expected))
        if check:
            if not path.is_file():
                drifts.append(f"{rel}: file missing")
            # JSON distinguishes false from 0 and true from 1, unlike Python equality.
            elif json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
                drifts.append(f"{rel}: out of sync with build spec")

    if check:
        src_snap = _snapshot_tree(core_skills)
        drifts.extend(_tree_drift("skills/", src_snap, _snapshot_tree(root_skills)))
    if drifts:
        return 1, "OUT OF SYNC:\n" + "\n".join(f"  - {d}" for d in drifts) + "\n"
    if check:
        return 0, f"Build in sync ({len(src_snap)} skill files, {len(manifest_specs)} manifests).\n"

    # Perform build
    if root_skills.exists():
        shutil.rmtree(root_skills)
    shutil.copytree(
        core_skills,
        root_skills,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", "Thumbs.db"),
    )

    for mpath, obj in manifest_specs:
        mpath.parent.mkdir(parents=True, exist_ok=True)
        mpath.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")

    skill_count = sum(1 for d in root_skills.iterdir() if d.is_dir() and (d / "SKILL.md").is_file())
    return 0, f"Built {skill_count} root skills and synced hooks.json + 3 plugin manifests (v{__version__}).\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m ags.build", description="Build root skills and plugin manifests.")
    parser.add_argument("--check", action="store_true", help="Exit 0 only if generated files are in sync.")
    parser.add_argument("--root", default=None, help="Repository root path override.")
    args = parser.parse_args(argv)
    rc, msg = run_build(Path(args.root) if args.root else None, check=args.check)
    sys.stdout.write(msg)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
