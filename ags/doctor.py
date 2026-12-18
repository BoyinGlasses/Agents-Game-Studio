"""Health checks for enabled harnesses, hooks, engine CLIs, and duplicate skills."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from ags import PACKAGE_NAME, __version__
from ags.adapters.common import _read_manifest
from ags.bridge import bridge_status
from ags.checks import tomllib, _validate_toml_fallback
from ags.config import find_project_root, get_nested, get_yaml_key, load_yaml, parse_frontmatter, resolve_config
from ags.hooks import _canonical_event_name, run_hook_cli
from ags.media_workshop import detect_workshop_tools


def _check_json_file(path: Path) -> str | None:
    try:
        json.loads(path.read_text(encoding="utf-8-sig"))
        return None
    except Exception as exc:
        return f"{path.name}: invalid JSON ({exc})"


def _check_toml_file(path: Path) -> str | None:
    try:
        text = path.read_text(encoding="utf-8-sig")
        if tomllib is not None:
            tomllib.loads(text)
            return None
        err = _validate_toml_fallback(text)
        return f"{path.name}: invalid TOML ({err})" if err else None
    except Exception as exc:
        return f"{path.name}: invalid TOML ({exc})"


def _hook_command(command: Any, harness: str, event: str) -> bool:
    if not isinstance(command, str) or ".ags/cli.py" not in command.replace("\\", "/"):
        return False
    # Direct CLI arguments and the generated Python sys.argv list use different separators.
    words = re.split(r"""[\s,'"]+""", command)
    if "--harness" not in words:
        return False
    i = words.index("--harness")
    return ("hook" in words[:i] and words[i + 1:i + 2] == [harness]
            and any(_canonical_event_name(word) == event for word in words))


def _hook_group(group: Any, harness: str, event: str, tool: str) -> bool:
    if not isinstance(group, dict) or not isinstance(group.get("hooks", []), list):
        return False
    matcher = group.get("matcher")
    if tool and matcher != "*":
        try:
            if not isinstance(matcher, str) or not re.fullmatch(matcher, tool):
                return False
        except (re.error, OverflowError):
            return False
    return any(
        isinstance(cmd, dict) and cmd.get("type") == "command" and _hook_command(cmd.get("command"), harness, event)
        and (harness != "codex" or "commandWindows" not in cmd or _hook_command(cmd["commandWindows"], harness, event))
        for cmd in group.get("hooks", [group])
    )


def _check_hook_registration(root: Path, harness: str) -> str | None:
    events = ["SessionStart", "PreToolUse", "PostToolUse", "Stop"]
    if harness == "opencode":
        plugin = root / ".opencode/plugins/ags-hooks.ts"
        if not plugin.is_file():
            return "opencode: missing .opencode/plugins/ags-hooks.ts"
        ptxt = plugin.read_text(encoding="utf-8-sig", errors="replace")
        if "export default" not in ptxt or "setup(" not in ptxt:
            return "opencode/ags-hooks.ts: missing OpenCode v2 default { id, setup } export"
        events.extend(["UserPromptSubmit", "PreCompact"])
        missing = [event for event in events if not re.search(rf"""\brunAgsHook\s*\(\s*(['"]){event}\1\s*,""", ptxt)]
    else:
        rel = {"claude": ".claude/settings.json", "codex": ".codex/hooks.json", "antigravity": ".agents/hooks.json"}[harness]
        if not (root / rel).is_file():
            return f"{harness}: missing {rel}"
        try:
            config = json.loads((root / rel).read_text(encoding="utf-8-sig"))
        except (ValueError, OSError) as exc:
            return f"{harness}/{rel}: invalid JSON ({exc})"
        hooks = get_nested(config, "ags-hooks" if harness == "antigravity" else "hooks")
        if harness != "antigravity":
            events.extend(["UserPromptSubmit", "PreCompact", "PostCompact"])
        if get_nested(config, "disableAllHooks") is True:
            return f"{harness}: hooks disabled"
        missing = []
        for event in events:
            groups = get_nested(hooks, event)
            tools = ("exec_command", "apply_patch") if harness == "codex" and event == "PreToolUse" else ("",)
            if not isinstance(groups, list) or not all(
                any(_hook_group(group, harness, event, tool) for group in groups) for tool in tools
            ):
                missing.append(event)
    if missing:
        return f"{harness}: missing AGS hook registration for {', '.join(missing)}"
    return None


_TOML_NUM_RE = re.compile(r"^[+-]?\d(?:_?\d)*(?:\.\d(?:_?\d)*)?(?:[eE][+-]?\d(?:_?\d)*)?$")


def _parse_toml_value_fallback(raw: str, split_fn: Any) -> Any:
    """Parse common TOML scalars, arrays, and inline tables for Python 3.10 fallback."""
    v = raw.strip()
    if len(v) >= 2 and v[0] == "'" and v[-1] == "'":
        return v[1:-1]
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        return [_parse_toml_value_fallback(p, split_fn) for p in split_fn(inner) if p.strip()] if inner else []
    if v.startswith("{") and v.endswith("}"):
        inner = v[1:-1].strip()
        tbl: dict[str, Any] = {}
        if inner:
            for part in split_fn(inner):
                p = part.strip()
                if not p:
                    continue
                if "=" not in p:
                    raise ValueError(f"Invalid TOML inline table entry: {p!r}")
                ek, _, ev = p.partition("=")
                tbl[ek.strip().strip('"').strip("'")] = _parse_toml_value_fallback(ev, split_fn)
        return tbl
    if _TOML_NUM_RE.match(v):
        cleaned = v.replace("_", "")
        return float(cleaned) if any(c in cleaned for c in ".eE") else int(cleaned)
    return json.loads(v)


def _parse_toml_mcp_section_fallback(text: str) -> dict[str, Any] | None:
    """Minimal Python 3.10 TOML parser for `[mcp_servers.ags-studio]` when tomllib is absent."""
    from ags.config import _split_top_level
    from ags.init_cmd import _parse_simple_toml_sections, _strip_toml_comment

    sections = _parse_simple_toml_sections(text)
    raw_lines = next(
        (
            lines
            for hdr, lines in sections.items()
            if hdr and tuple(p.strip().strip('"').strip("'") for p in hdr.split(".")) == ("mcp_servers", "ags-studio")
        ),
        None,
    )
    if raw_lines is None:
        return None
    entry: dict[str, Any] = {}
    buf = ""
    for line in raw_lines:
        clean = _strip_toml_comment(line).strip()
        if not clean:
            continue
        buf = f"{buf} {clean}".strip() if buf else clean
        quote: str | None = None
        escaped = False
        depth = 0
        for ch in buf:
            if escaped:
                escaped = False
                continue
            if quote == '"' and ch == "\\":
                escaped = True
                continue
            if quote:
                if ch == quote:
                    quote = None
                continue
            if ch in ('"', "'"):
                quote = ch
            elif ch in ("[", "{"):
                depth += 1
            elif ch in ("]", "}"):
                depth -= 1
        if depth > 0:
            continue
        if "=" not in buf:
            buf = ""
            continue
        key, _, val = buf.partition("=")
        buf = ""
        k = key.strip().strip('"').strip("'")
        entry[k] = _parse_toml_value_fallback(val, _split_top_level)
    if buf.strip():
        raise ValueError("Unterminated TOML value in [mcp_servers.ags-studio]")
    return entry


def _mcp_command(root: Path, harness: str) -> tuple[tuple[str, ...], str] | None:
    """Read the native registration without executing arbitrary config commands."""
    try:
        if harness == "codex":
            text = (root / ".codex/config.toml").read_text(encoding="utf-8-sig")
            if tomllib is None:
                entry = _parse_toml_mcp_section_fallback(text)
            else:
                entry = get_nested(tomllib.loads(text), "mcp_servers.ags-studio")
        else:
            rel, section = (".mcp.json", "mcpServers") if harness == "claude" else ("opencode.json", "mcp")
            config = json.loads((root / rel).read_text(encoding="utf-8-sig"))
            entry = get_nested(config, f"{section}.ags-studio")
    except (ValueError, OSError):
        return None
    if not isinstance(entry, dict) or entry.get("enabled", True) is not True or entry.get("disabled"):
        return None
    command = entry.get("command")
    args = entry.get("args")
    if harness == "opencode":
        if entry.get("type") != "local" or not isinstance(command, list) or not command:
            return None
        command, *args = command
    cwd = entry.get("cwd", ".")
    if (isinstance(command, str) and command.strip() and isinstance(cwd, str) and cwd
            and args in ([".ags/cli.py", "mcp"], [".ags/cli.py", "mcp", "--root", "."])):
        return (command, *args), cwd
    return None


_PYTHON_BIN_RE = re.compile(r"^(?:python(?:\d+(?:\.\d+)*)?|py)(?:\.exe)?$", re.IGNORECASE)


def _is_python_executable(exe: str) -> bool:
    """Allow standard Python commands or valid existing absolute Python executables."""
    if not isinstance(exe, str) or not exe:
        return False
    if exe in ("python", "python3", "py", sys.executable):
        return True
    p = Path(exe)
    return (
        p.is_absolute()
        and p.is_file()
        and bool(_PYTHON_BIN_RE.match(p.name))
        and (sys.platform == "win32" or os.access(p, os.X_OK))
    )


def _probe_mcp(root: Path, command: tuple[str, ...], cwd: str) -> tuple[bool, bool]:
    """Distinguish a JSON-RPC reply from a usable AGS stdio server."""
    from ags.mcp import MCP_PROTOCOL_VERSION

    if not _is_python_executable(command[0]) or not (root / ".ags/cli.py").is_file():
        return False, False
    init = {"protocolVersion": MCP_PROTOCOL_VERSION, "capabilities": {},
            "clientInfo": {"name": "ags-doctor", "version": __version__}}
    requests = [
        {"id": 1, "method": "initialize", "params": init},
        {"method": "notifications/initialized"},
        {"id": 2, "method": "tools/list"},
    ]
    payload = "".join(json.dumps({"jsonrpc": "2.0", **req}) + "\n" for req in requests)
    reachable = False
    try:
        if not (root / cwd).samefile(root):
            return False, False
        proc = subprocess.run(command, cwd=root, input=payload.encode(),
                              capture_output=True, timeout=10, check=False)
        lines = proc.stdout.splitlines()
        hello = json.loads(lines[0])
        reachable = (hello["jsonrpc"] == "2.0" and hello["id"] == 1 and ("result" in hello or "error" in hello))
        if not reachable or proc.returncode or len(lines) != 2 or "error" in hello:
            return reachable, False
        listing = json.loads(lines[1])
        ready = (
            hello["result"]["serverInfo"]["name"] == PACKAGE_NAME
            and hello["result"]["protocolVersion"] == MCP_PROTOCOL_VERSION
            and listing["jsonrpc"] == "2.0" and listing["id"] == 2 and "error" not in listing
            and any(t["name"] == "ags_bridge_call" for t in listing["result"]["tools"])
        )
        return True, ready
    except (OSError, subprocess.TimeoutExpired, ValueError, TypeError, KeyError, IndexError):
        return reachable, False


def _mcp_status(root: Path, harnesses: list[str]) -> dict[str, Any]:
    project = load_yaml(root / "project.yaml").data
    setting = get_yaml_key(load_yaml(root / "project.local.yaml").data, "mcp.enabled") or get_yaml_key(project, "mcp.enabled")
    rigor = get_yaml_key(project, "modes.rigor")
    if setting is not None:
        enabled = setting == "true"
    elif rigor:
        enabled = rigor.lower() in ("indie", "standard", "studio", "full")
    else:
        enabled = _read_manifest(root).get("mcp_enabled") is True

    commands = {h: _mcp_command(root, h) for h in harnesses if h != "antigravity"}
    registrations = {h: bool(cmd) for h, cmd in commands.items()}
    registered = bool(commands) and all(registrations.values())
    probes = [_probe_mcp(root, *cmd) for cmd in set(commands.values()) if enabled and cmd]
    reachable = bool(probes) and all(reply for reply, _ in probes)
    ready = registered and reachable and all(ok for _, ok in probes)
    return {"mcp_enabled": enabled, "mcp_registrations": registrations, "mcp_registered": registered,
            "mcp_reachable": reachable, "mcp_server_ready": ready}


_VALID_AGY_TRIGGERS = frozenset({"always_on", "glob", "model_decision", "manual"})
_VALID_AGY_MODELS = frozenset({"inherit", "flash", "pro"})
_VALID_AGY_EXEC_POLICIES = frozenset({"off", "auto", "eager", "sandbox"})


def _check_antigravity_rules(rules_dir: Path) -> list[str]:
    issues: list[str] = []
    if not rules_dir.is_dir():
        return issues
    for rpath in sorted(rules_dir.glob("*.md")):
        if rpath.name in ("AGENTS.md", "GEMINI.md"):
            continue
        if rpath.stat().st_size > 24000:
            issues.append(f"antigravity/{rpath.name}: exceeds 24,000-byte Antigravity rule cap ({rpath.stat().st_size} bytes)")
        meta, _ = parse_frontmatter(rpath.read_text(encoding="utf-8-sig", errors="replace"))
        trigger = meta.get("trigger")
        if not isinstance(trigger, str) or trigger not in _VALID_AGY_TRIGGERS:
            issues.append(f"antigravity/{rpath.name}: missing or invalid frontmatter trigger ({trigger!r})")
            continue
        if trigger == "glob":
            globs = meta.get("globs")
            if not isinstance(globs, str) or not globs.strip():
                issues.append(
                    f"antigravity/{rpath.name}: trigger=glob requires comma-separated string globs (got {type(globs).__name__})"
                )
    return issues


def _check_antigravity_agents(agents_dir: Path, proj_root: Path) -> tuple[list[str], list[str]]:
    issues: list[str] = []
    warns: list[str] = []
    if not agents_dir.is_dir():
        warns.append(
            "antigravity: missing .agents/agents/ directory (run 'ags sync' to generate native Antigravity subagents)"
        )
        return issues, warns
    md_files = sorted(agents_dir.glob("*.md"))
    if not md_files:
        warns.append(
            "antigravity: .agents/agents/ has no subagent definitions (run 'ags sync' to generate native Antigravity subagents)"
        )
        return issues, warns

    present_stems: set[str] = set()
    for apath in md_files:
        present_stems.add(apath.stem)
        meta, _ = parse_frontmatter(apath.read_text(encoding="utf-8-sig", errors="replace"))
        name = meta.get("name")
        desc = meta.get("description")
        subagent = meta.get("subagent")
        if not isinstance(name, str) or not name.strip() or not isinstance(desc, str) or not desc.strip():
            issues.append(f"antigravity/agents/{apath.name}: missing frontmatter name or description")
        if not isinstance(subagent, bool):
            issues.append(
                f"antigravity/agents/{apath.name}: missing or non-boolean frontmatter subagent ({subagent!r})"
            )
        model = meta.get("model")
        if model is not None and (not isinstance(model, str) or model not in _VALID_AGY_MODELS):
            issues.append(f"antigravity/agents/{apath.name}: invalid model tier ({model!r})")
        exec_policy = meta.get("commandExecutionPolicy")
        if exec_policy is not None and (not isinstance(exec_policy, str) or exec_policy not in _VALID_AGY_EXEC_POLICIES):
            issues.append(f"antigravity/agents/{apath.name}: invalid commandExecutionPolicy ({exec_policy!r})")

    roles_dir = proj_root / ".ags" / "roles"
    if roles_dir.is_dir():
        expected_stems: list[str] = []
        for rpath in sorted(roles_dir.glob("*.md")):
            rmeta, _ = parse_frontmatter(rpath.read_text(encoding="utf-8-sig", errors="replace"))
            if rmeta.get("role_kind") == "lens":
                continue
            expected_stems.append(rpath.stem)
        missing = [s for s in expected_stems if s not in present_stems]
        if missing:
            preview = ", ".join(missing[:5])
            suffix = f", +{len(missing) - 5} more" if len(missing) > 5 else ""
            warns.append(
                f"antigravity/agents: missing {len(missing)} expected core/engine subagent(s) ({preview}{suffix}); run 'ags sync'"
            )
    return issues, warns


def _detect_enabled_harnesses(root: Path) -> list[str]:
    found: list[str] = []
    if (root / ".codex").is_dir():
        found.append("codex")
    if (
        (root / ".agents" / "hooks.json").is_file()
        or (root / ".agents" / "rules").is_dir()
        or (root / ".agents" / "agents").is_dir()
    ):
        found.append("antigravity")
    if (root / "opencode.json").is_file() or (root / ".opencode").is_dir():
        found.append("opencode")
    if (root / ".claude" / "settings.json").is_file() or (root / ".claude").is_dir():
        found.append("claude")
    return found


def _collect_skill_names(skills_dir: Path) -> dict[str, list[str]]:
    """Map frontmatter/folder skill name -> relative directory paths."""
    found: dict[str, list[str]] = {}
    if not skills_dir.is_dir():
        return found
    for entry in sorted(skills_dir.iterdir()):
        if not entry.is_dir():
            continue
        skill_md = entry / "SKILL.md"
        if not skill_md.is_file():
            continue
        meta, _ = parse_frontmatter(skill_md.read_text(encoding="utf-8-sig", errors="replace"))
        name = str(meta.get("name") or entry.name)
        found.setdefault(name, []).append(entry.name)
    return found


def run_doctor(root: Path | None = None) -> dict[str, Any]:
    """Run diagnostic health checks on an AGS workspace."""
    proj_root = find_project_root(root)
    checks: list[dict[str, Any]] = []
    errors: list[str] = []
    warnings: list[str] = []

    cfg = resolve_config(proj_root)
    if not cfg["project_configured"]:
        warnings.append("project.yaml not found (running outside initialized game project or unconfigured)")
    for note in cfg["notes"]:
        warnings.append(note)

    checks.append(
        {
            "name": "config_resolution",
            "status": "PASS" if cfg["project_configured"] else "WARN",
            "details": cfg["notes"],
        }
    )

    harnesses = _detect_enabled_harnesses(proj_root)
    registration_errors = [issue for h in harnesses if (issue := _check_hook_registration(proj_root, h))]
    harness_issues = registration_errors.copy()
    for h in harnesses:
        if h == "codex":
            cfg_toml = proj_root / ".codex" / "config.toml"
            if cfg_toml.is_file():
                err = _check_toml_file(cfg_toml)
                if err:
                    harness_issues.append(f"codex/{err}")
            else:
                harness_issues.append("codex: missing .codex/config.toml")
            codex_agents_dir = proj_root / ".codex" / "agents"
            if codex_agents_dir.is_dir():
                for apath in sorted(codex_agents_dir.glob("*.toml")):
                    err = _check_toml_file(apath)
                    if err:
                        harness_issues.append(f"codex/agents/{err}")
        elif h == "antigravity":
            harness_issues.extend(_check_antigravity_rules(proj_root / ".agents" / "rules"))
            agy_agent_errs, agy_agent_warns = _check_antigravity_agents(proj_root / ".agents" / "agents", proj_root)
            harness_issues.extend(agy_agent_errs)
            warnings.extend(agy_agent_warns)
        elif h == "opencode":
            oc_json = proj_root / "opencode.json"
            if oc_json.is_file():
                err = _check_json_file(oc_json)
                if err:
                    harness_issues.append(f"opencode/{err}")
            else:
                harness_issues.append("opencode: missing opencode.json")
        elif h == "claude":
            mcp_json = proj_root / ".mcp.json"
            if mcp_json.is_file():
                err = _check_json_file(mcp_json)
                if err:
                    harness_issues.append(f"claude/{err}")
            claude_agents_dir = proj_root / ".claude" / "agents"
            if claude_agents_dir.is_dir():
                for apath in sorted(claude_agents_dir.glob("*.md")):
                    ameta, _ = parse_frontmatter(apath.read_text(encoding="utf-8-sig", errors="replace"))
                    if not ameta.get("name") or not ameta.get("description"):
                        harness_issues.append(f"claude/agents/{apath.name}: missing frontmatter name or description")

    errors.extend(harness_issues)
    checks.append(
        {
            "name": "enabled_harnesses",
            "status": "FAIL" if harness_issues else ("PASS" if harnesses else "WARN"),
            "harnesses": harnesses,
            "errors": harness_issues,
        }
    )

    # Hook execution test
    hook_errors: list[str] = []
    tested_harnesses = harnesses or ["codex", "antigravity", "opencode", "claude"]
    cli_py = proj_root / ".ags" / "cli.py"
    hook_probe = "standalone_cli" if cli_py.is_file() else "in_process"
    if harnesses and not cli_py.is_file():
        hook_errors.append("Missing .ags/cli.py hook launcher")
        hook_probe = "unavailable"
        tested_harnesses = []
    payload = json.dumps({"cwd": str(proj_root)})
    for h in tested_harnesses:
        # Standalone .ags/cli.py check if present
        if cli_py.is_file():
            try:
                proc = subprocess.run(
                    [sys.executable, str(cli_py), "hook", "--harness", h, "SessionStart"], cwd=proj_root,
                    input=payload, capture_output=True, encoding="utf-8", timeout=10, check=False,
                )
            except (OSError, subprocess.TimeoutExpired, UnicodeError) as exc:
                hook_errors.append(f"{h} .ags/cli.py execution failed: {exc}")
                continue
            rc, out, err = proc.returncode, proc.stdout, proc.stderr
        else:
            rc, out, err = run_hook_cli(h, "session_start", payload, root=proj_root)
        if rc != 0:
            hook_errors.append(f"{h} session_start returned rc={rc}: {err.strip()}")
        elif cfg["project_configured"] and "[AGS Compass]" not in out:
            hook_errors.append(f"{h} SessionStart did not return the AGS Compass")
        elif h in ("codex", "antigravity", "opencode") and out.strip():
            try:
                json.loads(out)
            except ValueError as exc:
                hook_errors.append(f"{h} session_start emitted invalid JSON: {exc}")

    errors.extend(hook_errors)
    checks.append(
        {
            "name": "hook_execution",
            "status": "FAIL" if hook_errors or registration_errors else ("PASS" if harnesses else "INFO"),
            "tested": tested_harnesses,
            "probe": hook_probe,
            "registered": bool(harnesses) and not registration_errors,
            "errors": registration_errors + hook_errors,
        }
    )

    # Engine CLI availability
    engine_name = (cfg["engine"].get("name") or "none").lower()
    cli_probes = {
        "godot": ["godot", "godot4"],
        "unity": ["Unity", "dotnet"],
        "unreal": ["UnrealEditor-Cmd", "UnrealBuildTool"],
        "web": ["tsc", "node"],
        "bevy": ["cargo"],
        "love2d": ["love", "luac"],
        "defold": ["bob", "luac"],
        "gamemaker": ["igor"],
        "custom": ["cmake"],
        "roblox": ["rojo", "selene"],
        "uefn": ["uefn", "verse"],
    }
    available_clis: dict[str, str | None] = {}
    for eng, bins in cli_probes.items():
        found_bin = next((shutil.which(b) for b in bins if shutil.which(b)), None)
        available_clis[eng] = found_bin

    if engine_name in cli_probes and not available_clis.get(engine_name):
        warnings.append(f"configured engine '{engine_name}' CLI not found in PATH")

    checks.append(
        {
            "name": "engine_cli_availability",
            "status": "PASS" if (engine_name not in cli_probes or available_clis.get(engine_name)) else "WARN",
            "configured_engine": engine_name,
            "available": available_clis,
        }
    )

    # Duplicate skill detection (skills/ vs .agents/skills/)
    root_skills = _collect_skill_names(proj_root / "skills")
    agents_skills = _collect_skill_names(proj_root / ".agents" / "skills")
    duplicates: list[str] = []
    overlap = sorted(set(root_skills) & set(agents_skills))
    for name in overlap:
        duplicates.append(
            f"duplicate skill '{name}' exists in both skills/ and .agents/skills/"
        )
    for label, skill_map in (("skills/", root_skills), (".agents/skills/", agents_skills)):
        for name, dirs in sorted(skill_map.items()):
            if len(dirs) > 1:
                duplicates.append(f"duplicate skill name '{name}' in {label}: {', '.join(dirs)}")

    warnings.extend(duplicates)
    checks.append(
        {
            "name": "duplicate_skills",
            "status": "WARN" if duplicates else "PASS",
            "root_skills_count": sum(len(v) for v in root_skills.values()),
            "project_skills_count": sum(len(v) for v in agents_skills.values()),
            "duplicates": duplicates,
        }
    )

    # MCP & Engine Bridge status
    bst = bridge_status(root=proj_root)
    mcp = _mcp_status(proj_root, harnesses)
    mcp_status = "PASS" if mcp["mcp_server_ready"] else "INFO"
    if mcp["mcp_enabled"] and mcp["mcp_registrations"] and not mcp["mcp_server_ready"]:
        mcp_status = "WARN"
        missing = [h for h, active in mcp["mcp_registrations"].items() if not active]
        warnings.append("ags-studio MCP missing or disabled in " + ", ".join(missing) if missing
                        else "ags-studio MCP stdio handshake failed")
    checks.append(
        {
            "name": "mcp_and_bridge",
            "status": mcp_status,
            **mcp,
            "bridge_status": bst["status"],
            "bridge_port": bst["port"],
            "bridge_reachable": bst["online"],
            "bridge_supported_actions": bst["supported_actions"],
        }
    )

    # Creative Workshop & Media QA status (optional Tier-B tools never fail doctor)
    creative_cfg = cfg.get("creative") or {}
    sb_rel = str(creative_cfg.get("style_bible") or "design/art/style-bible.yaml")
    sb_found = (proj_root / sb_rel).is_file()
    mr_path = proj_root / ".ags" / "state" / "media-receipt.json"
    mr_status = "NONE"
    if mr_path.is_file():
        try:
            mdata = json.loads(mr_path.read_text(encoding="utf-8"))
            if not isinstance(mdata, dict):
                raise ValueError("media-receipt.json must be a JSON object")
            mr_status = str(mdata.get("verdict") or "UNKNOWN")
        except (OSError, ValueError):
            mr_status = "INVALID"
    cli_bundle_bytes = cli_py.stat().st_size if cli_py.is_file() else None
    wt = detect_workshop_tools()
    cw_status = "PASS" if all(wt["available"].values()) else "INFO"
    if cli_bundle_bytes is not None and cli_bundle_bytes >= 240 * 1024:
        cw_status = "WARN"
        warnings.append(f".ags/cli.py bundle size {cli_bundle_bytes} bytes >= 240 KB budget")
    checks.append(
        {
            "name": "creative_workshop",
            "status": cw_status,
            "style_bible_found": sb_found,
            "media_receipt_status": mr_status,
            "cli_bundle_bytes": cli_bundle_bytes,
            "workshop_tools": wt["available"],
            "install_hints": wt["install_hints"],
        }
    )

    return {
        "ok": not errors,
        "project_root": str(proj_root).replace("\\", "/"),
        "checks": checks,
        "errors": errors,
        "warnings": warnings,
    }


def format_doctor_report(report: dict[str, Any]) -> str:
    """Format doctor health report as readable text."""
    lines = [f"AGS Doctor ({report['project_root']}) — {'OK' if report['ok'] else 'ISSUES FOUND'}"]
    for chk in report["checks"]:
        lines.append(f"  [{chk['status']}] {chk['name']}")
        if chk["name"] == "mcp_and_bridge" and "mcp_enabled" in chk:
            lines.append(f"    MCP enabled={chk['mcp_enabled']} registered={chk['mcp_registered']} "
                         f"reachable={chk['mcp_reachable']} ready={chk['mcp_server_ready']} | {chk['bridge_status']}")
    if report["errors"]:
        lines.append("Errors:")
        lines.extend(f"  - {e}" for e in report["errors"])
    if report["warnings"]:
        lines.append("Warnings:")
        lines.extend(f"  - {w}" for w in report["warnings"])
    return "\n".join(lines) + "\n"
