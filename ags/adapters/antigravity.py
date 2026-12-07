"""Antigravity harness adapter (.agents/hooks.json and .agents/rules/ags-rules.md)."""

from __future__ import annotations

import json
import re
from pathlib import Path

from ags.adapters.common import RoleSpec, build_hook_command, resolve_python_command
from ags.config import parse_frontmatter

_AGS_RULES_MD = """\
---
trigger: always_on
---

# Agents Game Studio — Antigravity Workspace Rules

Read `AGENTS.md` at the repository root and `project.yaml` before starting work.

## Core Execution Contract
- **Preflight**: Run `python .ags/cli.py preflight <skill>` before running any skill in `.agents/skills/ags-*/SKILL.md`.
- **Roles & Gates**: Role definitions live in `.ags/roles/*.md`; director gates live in `.ags/gates/*.md` (`.ags/gates/INDEX.md`). When delegating review gates (`CD-*`, `TD-*`, `QL-*`, `LP-*`, `PR-*`, `AD-*`, `ND-*`, `UX-*`, `AU-*`, `VC-*`, `LF-*`, `LD-*`), use the read-only `research` subagent so reviewers cannot mutate files under inspection.
- **Engine Reference**: Read `docs/engine-reference/<engine>/VERSION.md` before citing engine APIs.
- **Verification**: Run `python .ags/cli.py verify` (and `python .ags/cli.py media check all` for creative/UI/asset/audio stories) to refresh receipts before marking a story `Status: Complete`.
- **Session Recovery**: Keep `production/session-state/active.md` updated as the durable checkpoint.
"""


def _expand_glob_braces(pattern: str) -> list[str]:
    results = [pattern]
    while True:
        expanded: list[str] = []
        changed = False
        for item in results:
            match = re.search(r"\{([^{}]+)\}", item)
            if match and "," in match.group(1):
                changed = True
                for option in match.group(1).split(","):
                    expanded.append(item[: match.start()] + option.strip() + item[match.end() :])
            else:
                expanded.append(item)
        results = expanded
        if not changed:
            return results


def _format_agy_globs(paths: list[str]) -> str:
    """Format glob list as one comma-separated Antigravity glob string matched against full paths."""
    out: list[str] = []
    for raw in paths:
        cleaned = str(raw).strip().replace("\\", "/")
        for pat in _expand_glob_braces(cleaned):
            if not pat:
                continue
            if not pat.startswith(("**/", "/")):
                pat = f"**/{pat}"
            if pat not in out:
                out.append(pat)
    return ", ".join(out)


def _agy_hook_cmd(python_bin: str, event: str) -> str:
    fb_expr = (
        "{'decision':'allow'}"
        if event == "PreToolUse"
        else ("{'decision':''}" if event == "Stop" else "{}")
    )
    return build_hook_command(python_bin, "antigravity", event, fallback_expr=fb_expr)


def apply_antigravity(target_dir: Path, roles: list[RoleSpec], enable_mcp: bool = False) -> list[Path]:
    """Write Antigravity camelCase hooks.json and glob-triggered workspace rules."""
    del roles, enable_mcp  # Antigravity reads roles dynamically from .ags/roles/ via AGENTS.md
    written: list[Path] = []
    agents_dir = target_dir / ".agents"
    rules_dir = agents_dir / "rules"
    rules_dir.mkdir(parents=True, exist_ok=True)
    py_bin = resolve_python_command()

    hooks_payload = {
        "ags-hooks": {
            "SessionStart": [
                {
                    "type": "command",
                    "command": _agy_hook_cmd(py_bin, "SessionStart"),
                    "timeout": 10,
                }
            ],
            "PreToolUse": [
                {
                    "matcher": "run_command|edit_file|write_file|write_to_file|replace_file_content|multi_replace_file_content|delete_file|remove_file|move_file|rename_file|call_mcp_tool|mcp_call_tool|mcp_.*(?:apply_edits|run_checks)",
                    "hooks": [
                        {
                            "type": "command",
                            "command": _agy_hook_cmd(py_bin, "PreToolUse"),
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
                            "command": _agy_hook_cmd(py_bin, "PostToolUse"),
                            "timeout": 10,
                        }
                    ],
                }
            ],
            "Stop": [
                {
                    "type": "command",
                    "command": _agy_hook_cmd(py_bin, "Stop"),
                    "timeout": 10,
                }
            ],
        }
    }

    hooks_path = agents_dir / "hooks.json"
    hooks_path.write_text(json.dumps(hooks_payload, indent=2) + "\n", encoding="utf-8")
    written.append(hooks_path)

    rules_path = rules_dir / "ags-rules.md"
    rules_path.write_text(_AGS_RULES_MD, encoding="utf-8")
    written.append(rules_path)

    src_rules = target_dir / ".ags" / "rules"
    if src_rules.is_dir():
        for rfile in sorted(src_rules.glob("*.md")):
            meta, body = parse_frontmatter(rfile.read_text(encoding="utf-8-sig", errors="replace"))
            paths = meta.get("paths") or []
            if isinstance(paths, str):
                paths = [p.strip() for p in paths.split(",") if p.strip()]
            if isinstance(paths, list) and paths:
                globs_str = _format_agy_globs(paths).replace("\\", "\\\\").replace('"', '\\"')
                agy_rule = f'---\ntrigger: glob\nglobs: "{globs_str}"\n---\n\n{body.strip()}\n'
            else:
                agy_rule = f"---\ntrigger: always_on\n---\n\n{body.strip()}\n"
            out_r = rules_dir / f"ags-{rfile.name}"
            out_r.write_text(agy_rule, encoding="utf-8")
            written.append(out_r)

    return written
