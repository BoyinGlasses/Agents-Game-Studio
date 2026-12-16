"""Claude Code harness adapter (CLAUDE.md, .claude/agents/*.md, .claude/settings.json)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from ags.adapters.common import RoleSpec, build_hook_command, resolve_python_command

_CLAUDE_MD = """\
# Agents Game Studio — Claude Code Entry

@AGENTS.md

## Claude Adapter Notes
- Use `.ags/roles/*.md` definitions matching `.claude/agents/*.md`.
- Hooks in `.claude/settings.json` run via `.ags/cli.py hook --harness claude <event>`.
"""

_EFFORT_TO_CLAUDE_MODEL = {
    "low": "haiku",
    "medium": "inherit",
    "high": "inherit",
}


def _yaml_quote(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("\r", "").replace("\n", " ") + '"'


def _claude_hook_cmd(python_bin: str, event: str) -> str:
    return build_hook_command(python_bin, "claude", event, env_root_var="CLAUDE_PROJECT_DIR")


def apply_claude(target_dir: Path, roles: list[RoleSpec], enable_mcp: bool = False) -> list[Path]:
    """Write CLAUDE.md, .claude/agents/*.md, .claude/rules/*.md, and .claude/settings.json."""
    written: list[Path] = []
    claude_dir = target_dir / ".claude"
    agents_dir = claude_dir / "agents"
    rules_dir = claude_dir / "rules"
    agents_dir.mkdir(parents=True, exist_ok=True)
    rules_dir.mkdir(parents=True, exist_ok=True)

    claude_md = target_dir / "CLAUDE.md"
    claude_md.write_text(_CLAUDE_MD, encoding="utf-8")
    written.append(claude_md)

    subagent_roles = [r for r in roles if r.category in ("core", "engine")]
    for role in subagent_roles:
        is_ro = role.sandbox_mode == "read-only"
        tools = "Read, Grep, Glob" if is_ro else "Read, Write, Edit, Bash, Grep, Glob"
        model = _EFFORT_TO_CLAUDE_MODEL.get(role.model_reasoning_effort, "sonnet")
        md_text = (
            "---\n"
            f"name: {role.name}\n"
            f"description: {_yaml_quote(role.description)}\n"
            f"tools: {tools}\n"
            f"model: {model}\n"
            "---\n\n"
            f"{role.body}\n"
        )
        agent_path = agents_dir / f"{role.name}.md"
        agent_path.write_text(md_text, encoding="utf-8")
        written.append(agent_path)

    py_bin = resolve_python_command()

    def _entry(matcher: str, event: str, timeout: int = 15) -> dict:
        return {
            "matcher": matcher,
            "hooks": [
                {
                    "type": "command",
                    "command": _claude_hook_cmd(py_bin, event),
                    "timeout": timeout,
                }
            ],
        }

    settings = {
        "$schema": "https://json.schemastore.org/claude-code-settings.json",
        "permissions": {
            "defaultMode": "default",
            "allow": [
                "Bash(git status*)",
                "Bash(git diff*)",
                "Bash(git log*)",
                "Bash(python .ags/cli.py*)",
                "Bash(python3 .ags/cli.py*)",
                "Bash(py .ags/cli.py*)",
            ],
            "deny": [
                "Bash(rm -rf *)",
                "Bash(git push --force*)",
                "Bash(git reset --hard*)",
                "Read(**/.env*)",
            ],
        },
        "hooks": {
            "SessionStart": [_entry("", "SessionStart", timeout=10)],
            "UserPromptSubmit": [_entry("", "UserPromptSubmit", timeout=10)],
            "PreToolUse": [_entry("Bash|Edit|MultiEdit|Write|mcp__.*(?:apply_edits|run_checks)", "PreToolUse", timeout=15)],
            "PostToolUse": [_entry("Edit|MultiEdit|Write|mcp__.*apply_edits", "PostToolUse", timeout=10)],
            "PreCompact": [_entry("", "PreCompact", timeout=10)],
            "PostCompact": [_entry("", "PostCompact", timeout=10)],
            "Stop": [_entry("", "Stop", timeout=10)],
        },
    }
    settings_path = claude_dir / "settings.json"
    settings_path.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    written.append(settings_path)

    src_rules = target_dir / ".ags" / "rules"
    if src_rules.is_dir():
        for rfile in sorted(src_rules.glob("*.md")):
            out_r = rules_dir / f"ags-{rfile.name}"
            shutil.copy2(rfile, out_r)
            written.append(out_r)

    if enable_mcp:
        mcp_path = target_dir / ".mcp.json"
        mcp_payload = {
            "mcpServers": {
                "ags-studio": {
                    "command": py_bin.strip('"'),
                    "args": [".ags/cli.py", "mcp"],
                }
            }
        }
        mcp_path.write_text(json.dumps(mcp_payload, indent=2) + "\n", encoding="utf-8")
        written.append(mcp_path)

    return written
