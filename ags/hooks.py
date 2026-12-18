"""Unified multi-harness hooks for AGS v4 (codex, antigravity, opencode, claude)."""

from __future__ import annotations

import datetime as _dt
import fnmatch
import hashlib
import json
import posixpath
import re
import shutil
import subprocess
import sys
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ags.config import (
    find_project_root,
    load_yaml,
    parse_frontmatter,
    resolve_config,
    session_state_enabled,
)

HARNESSES = ("codex", "antigravity", "opencode", "claude")

_EDIT_TOOL_NAMES = frozenset(
    {
        "edit",
        "multiedit",
        "write",
        "patch",
        "patch_file",
        "apply_patch",
        "create_file",
        "delete_file",
        "remove_file",
        "move_file",
        "rename_file",
        "edit_file",
        "write_file",
        "write_to_file",
        "replace_file_content",
        "multi_replace_file_content",
    }
)

_READONLY_TOOL_NAMES = frozenset(
    {
        "read",
        "read_file",
        "view_file",
        "view_file_outline",
        "view_code_item",
        "grep",
        "grep_search",
        "glob",
        "find",
        "find_by_name",
        "search",
        "list",
        "list_dir",
        "ls",
        "stat",
        "cat",
        "head",
        "tail",
        "todoread",
        "webfetch",
        "websearch",
        "batch_search",
        "ags_media_check",
        "ags_check",
        "ags_preflight",
        "ags_route",
        "ags_brief",
        "read_slices",
        "quick_outline",
    }
)

_MOVE_PAYLOAD_KEYS = frozenset({"destination", "dest", "new_path", "newPath", "to"})

_EDIT_PAYLOAD_KEYS = frozenset(
    {
        "content",
        "Content",
        "CodeContent",
        "codeContent",
        "new_string",
        "newString",
        "old_string",
        "oldString",
        "Target",
        "TargetContent",
        "targetContent",
        "Replacement",
        "ReplacementContent",
        "replacementContent",
        "replacement",
        "ReplacementChunks",
        "Edits",
        "edits",
        "patch",
        "patchText",
    }
)

_VALIDATED_EDIT_EXTS = frozenset(
    {
        ".json",
        ".yaml",
        ".yml",
        ".toml",
        ".gd",
        ".tscn",
        ".tres",
        ".gdshader",
        ".shader",
        ".hlsl",
        ".usf",
        ".ush",
        ".wgsl",
        ".glsl",
        ".cs",
        ".cpp",
        ".h",
        ".hpp",
        ".rs",
        ".ts",
        ".tsx",
        ".js",
        ".css",
        ".uss",
        ".uxml",
        ".gml",
        ".luau",
        ".lua",
        ".verse",
        ".unity",
        ".prefab",
    }
)

_GENERATED_COMMIT_PREFIXES = (
    ".ags/state/",
    "production/session-logs/",
    "production/session-state/",
    "Library/",
    "Temp/",
    "Obj/",
    "Logs/",
    "UserSettings/",
    "Binaries/",
    "DerivedDataCache/",
    "Intermediate/",
    "Saved/",
    "node_modules/",
    "target/",
    "dist/",
    ".vite/",
    ".urc/",
    "__pycache__/",
)

_STORY_PATH_RE = re.compile(
    r"(?:^|/)(?:production/stories/[^/]+\.md|production/epics/.+/story-[^/]+\.md|story-[^/]*\.md)$",
    re.I,
)
# Scalar fields may wrap once after the delimiter. JSON evidence and waivers stay line-bound.
_FIELD_WRAP = r"(?:[ \t`*]*\r?\n)?"
_FIELD_PREFIX = r"^[ \t]*(?:[-*][ \t]*)?(?:\*\*)?"
_STORY_STATUS = rf"{_FIELD_PREFIX}Status(?:\*\*)?[ \t]*:{_FIELD_WRAP}[ \t`*]*"
_STATUS_COMPLETE_RE = re.compile(_STORY_STATUS + r"Complete\b", re.I | re.M)
_STATUS_IN_PROGRESS_RE = re.compile(_STORY_STATUS + r"In Progress\b", re.I | re.M)
_RATIONALE_RE = re.compile(
    r"^\s*(?:[-*]\s+)?(?:\*\*)?(?:Verification(?:\*\*)?\s*:\s*)?"
    r"(NOT VERIFIED|STATIC_ONLY|WAIVED_VISUAL)(?:\*\*)?\s*(?:[:\-—(]|because|due to)\s*(.+)$", re.I,
)
_GIT_COMMIT_SEGMENT_RE = re.compile(
    r"(?:^|[;&|]\s*)git(?:\s+(?:-[A-Za-z]\s+\S+|--[a-z-]+=\S+))*\s+commit\b"
)
_GIT_PUSH_SEGMENT_RE = re.compile(
    r"(?:^|[;&|]\s*)git(?:\s+(?:-[A-Za-z]\s+\S+|--[a-z-]+=\S+))*\s+push\b"
)
_GIT_ADD_SEGMENT_RE = re.compile(
    r"(?:^|[;&|]\s*)git(?:\s+(?:-[A-Za-z]\s+\S+|--[a-z-]+=\S+))*\s+add\s+([^;&|\n]+)"
)
_RECEIPT_FILE_RE = re.compile(r"(?<![A-Za-z0-9_.-])(?:media-|sim-|perf-)?receipt\.json\b", re.I)
_SESSION_FILES_RE = re.compile(r"(?<![A-Za-z0-9_.-])(?:session-rules-seen\.json|hook-sessions\.sqlite3)\b", re.I)
_SIM_ARCHIVE_REF_RE = re.compile(r"\.ags/state/simulations(?:/|\b)", re.I)
_IN_STATE_SIM_REF_RE = re.compile(r"(?<![A-Za-z0-9_.-])simulations(?:/|\b)", re.I)
_SIM_LOCK_FILE_RE = re.compile(r"(?<![A-Za-z0-9_.-])sim-receipt\.lock\b", re.I)
_STATE_PYCACHE_REF_RE = re.compile(r"(?:\.ags/state/__pycache__(?:/|\b)|\.ags/state/[^\s\"'`;|&]*\.pyc\b)", re.I)
_IN_STATE_PYCACHE_REF_RE = re.compile(r"(?:(?<![A-Za-z0-9_.-])__pycache__(?:/|\b)|[^\s\"'`;|&]*\.pyc\b)", re.I)
_CLI_FILE_RE = re.compile(r"\.ags/cli\.py\b", re.I)
_IN_AGS_CLI_RE = re.compile(r"(?<![A-Za-z0-9_.-])cli\.py\b", re.I)
_CLI_REDIR_TARGET_RE = re.compile(r"(?:>>?|\|>)\s*[^\s;&|]*cli\.py\b", re.I)
_PY_EXEC_HEAD_RE = re.compile(r"^(?:python(?:\d+(?:\.\d+)*)?|py)$", re.I)
_SAFE_GIT_CLI_RE = re.compile(r"^git(?:\s+(?:-[A-Za-z]\s+\S+|--[a-z-]+=\S+))*\s+(?:status|diff|log|show|add)\b", re.I)
_DESTRUCTIVE_VERBS = r"(?:rm(?:\s+-[A-Za-z]+)*|rmdir|rd|remove-item|ri|del|erase|mv|move-item|mi|ren|rename-item|rni)"
_STATE_DIR_TAIL = r"(?:/?\s*$|/?\s+-[A-Za-z]|/?[\s\"'`;|&]|/\.{1,2}(?:/|\s|[\"'`;|&]|$)|/[^\s;&|]*[*?\[{])"
_STATE_DIR_WIPE_RE = re.compile(
    rf"(?:\b{_DESTRUCTIVE_VERBS}\b[^\n;&|]*\.ags(?:/state(?:{_STATE_DIR_TAIL}|$)|{_STATE_DIR_TAIL})"
    r"|\bfind\b[^\n;&|]*\.ags(?:/state)?(?:/|\b)[^\n;&|]*-(?:delete|exec|execdir)\b)",
    re.I,
)
_IN_STATE_WILDCARD_WIPE_RE = re.compile(
    rf"\b{_DESTRUCTIVE_VERBS}\b[^\n;&|]*(?:[*?\[{{]|(?:^|\s)\.(?:/|\s|$)|(?:^|\s)state(?:/|\s|$))",
    re.I,
)
_CD_VERBS = frozenset({"cd", "chdir", "pushd", "popd", "set-location", "sl"})
_CD_VALUE_FLAGS = frozenset({"-stackname"})
_CD_SKIP_FLAGS = frozenset({"-l", "-p", "-e", "-@", "-path", "-literalpath", "-lp", "-passthru"})
_SHELL_WORD_RE = re.compile(r"""(?:[^\s"']|"[^"]*(?:"|$)|'[^']*(?:'|$))+""")
_DRIVE_ABS_RE = re.compile(r"^[A-Za-z]:/")
_DRIVE_REL_RE = re.compile(r"^[A-Za-z]:(?!/|$)|^[A-Za-z]:$")
_AMBIGUOUS_CD_RE = re.compile(r"[$%~(*?\[{]|`[^`]+`")
_STATE_DIR_REF_RE = re.compile(r"\.ags/state(?:/|\b)", re.I)
_READONLY_VIEWERS = frozenset(
    {"cat", "type", "get-content", "gc", "select-string", "head", "tail", "less", "more", "jq", "test-path", "ls", "dir", "get-item", "stat"}
)
_INLINE_EVAL_RE = re.compile(
    r"(?:\b(?:python3?|py|node|perl|ruby|pwsh|powershell|bash|sh)\b[^\n]*\s-(?:c|e|ec|enc|command|encodedcommand)\b|writealltext|writeallbytes)",
    re.I,
)
_SEGMENT_UNSAFE_RE = re.compile(r"(?:>>?|\|>|[<$]\(|`|\b(?:out-file|set-content|add-content|clear-content|tee)\b)", re.I)
_STORY_SHELL_COMPLETE_RE = re.compile(
    r"Status(?:\*\*)?\s*:\s*(?:`|\*\*)?Complete\b(?:`|\*\*)?.*(?:story-[^\s'\"/]*\.md|production/stories(?:/|\b))"
    r"|(?:story-[^\s'\"/]*\.md|production/stories(?:/|\b)).*Status(?:\*\*)?\s*:\s*(?:`|\*\*)?Complete\b(?:`|\*\*)?",
    re.I | re.S,
)
_FORCE_GENERATED_ADD_RE = re.compile(
    r"\bgit\s+add\b[^\n]*(?:-f|--force)[^\n]*(?:\.godot/|Library/|Temp/|Binaries/|Intermediate/|Saved/|target/|dist/|\.ags/state/)",
    re.I,
)


@dataclass(frozen=True)
class HookScope:
    harness: str
    session_id: str
    task_id: str
    story_id: str
    edited_paths: tuple[str, ...]

    @property
    def session(self) -> tuple[str, str] | None:
        return (self.harness, self.session_id) if self.session_id else None


@dataclass
class HookOutcome:
    """Internal result of evaluating a unified hook."""

    blocked: bool = False
    error_feedback: bool = False
    message: str = ""
    noop: bool = False
    scope: HookScope | None = None


_DELETED_FILE_SENTINEL = "\x00__AGS_DELETED_FILE__\x00"
_DECLARED_PATH_SENTINEL = "\x00__AGS_DECLARED_PATH__\x00"
_SESSION_DB = ".ags/state/hook-sessions.sqlite3"


def _norm_path(path: str) -> str:
    return path.replace("\\\\", "/").replace("\\", "/")


def _norm_eol(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _unwrap_mcp_meta_call(tname: str, args: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if tname.lower() not in ("call_mcp_tool", "mcp_call_tool"):
        return tname, args
    inner_name = str(
        args.get("ToolName") or args.get("tool_name") or args.get("toolName") or args.get("name") or ""
    ).strip()
    if not inner_name:
        return tname, args
    raw_inner = args.get("Arguments") if "Arguments" in args else args.get("arguments", {})
    if isinstance(raw_inner, str) and raw_inner.lstrip().startswith("{"):
        try:
            loaded = json.loads(raw_inner)
            if isinstance(loaded, dict):
                raw_inner = loaded
        except ValueError:
            raw_inner = {}
    inner_args = raw_inner if isinstance(raw_inner, dict) else {}
    server = str(args.get("ServerName") or args.get("server_name") or args.get("serverName") or "mcp").strip()
    eff_name = inner_name if inner_name.lower().startswith("mcp_") else f"mcp_{server}_{inner_name}"
    return eff_name, inner_args


def _extract_tool_and_input(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tool_call = payload.get("toolCall")
    if isinstance(tool_call, dict):
        tname = str(tool_call.get("name") or "")
        args = tool_call.get("args")
        return tname, args if isinstance(args, dict) else {}
    tname = str(
        payload.get("tool_name")
        or payload.get("toolName")
        or payload.get("tool")
        or ""
    )
    tinput = (
        payload.get("tool_input")
        or payload.get("toolInput")
        or payload.get("input")
        or {}
    )
    if not isinstance(tinput, dict):
        tinput = {}
    return tname, tinput


def _extract_cwd(payload: dict[str, Any]) -> str | None:
    for key in ("cwd", "directory", "workspacePath"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    ws = payload.get("workspacePaths")
    if isinstance(ws, list) and ws and isinstance(ws[0], str) and ws[0].strip():
        return ws[0].strip()
    return None


def _prepend_cwd(cmd: str, cwd_val: Any) -> str:
    if isinstance(cwd_val, str) and cwd_val.strip():
        return f"cd {cwd_val.strip()} && {cmd}"
    return cmd


_APPLY_PATCH_BEGIN_RE = re.compile(r"^\*\*\* Begin Patch[ \t]*$")
_APPLY_PATCH_FILE_RE = re.compile(r"^\*\*\* (?:Add|Update|Delete) File: .+$")


def _is_raw_apply_patch_payload(val: str) -> bool:
    """Return True only when `val` starts as a raw apply_patch payload, never a shell command."""
    lines = _norm_eol(val).splitlines()
    first = next((ln for ln in lines if ln.strip()), "")
    if not first:
        return False
    if _APPLY_PATCH_BEGIN_RE.match(first):
        return any(_APPLY_PATCH_FILE_RE.match(ln) for ln in lines[1:])
    return bool(_APPLY_PATCH_FILE_RE.match(first))


def _extract_commands(tool_input: dict[str, Any], tool_name: str = "") -> list[str]:
    cmds: list[str] = []
    top_cwd = tool_input.get("cwd") or tool_input.get("workdir")
    t_low = tool_name.lower()
    allow_patch_skip = not t_low or t_low in _EDIT_TOOL_NAMES or t_low.endswith("_apply_patch")
    for key in ("command", "cmd", "commandLine", "CommandLine"):
        val = tool_input.get(key)
        if isinstance(val, str) and val.strip():
            # Skip raw apply_patch payloads passed under `command` (never shell commands containing patch text)
            if allow_patch_skip and _is_raw_apply_patch_payload(val):
                continue
            cmds.append(_prepend_cwd(val, top_cwd))
            break
    verify_val = tool_input.get("verify")
    if isinstance(verify_val, str) and verify_val.strip():
        cmds.append(_prepend_cwd(verify_val, top_cwd))
    batch_cmds = tool_input.get("commands")
    if isinstance(batch_cmds, list):
        for entry in batch_cmds:
            if isinstance(entry, str) and entry.strip():
                cmds.append(_prepend_cwd(entry, top_cwd))
            elif isinstance(entry, dict):
                cstr = entry.get("command") or entry.get("cmd")
                if isinstance(cstr, str) and cstr.strip():
                    cmds.append(_prepend_cwd(cstr, entry.get("cwd") or top_cwd))
    return cmds


def _extract_command(tool_input: dict[str, Any]) -> str:
    cmds = _extract_commands(tool_input)
    return "\n".join(cmds) if cmds else ""


def _reconstruct_apply_patch_hunks(disk_text: str, raw_patch_lines: list[str], mode: str) -> str:
    """Reconstruct post-patch text for Codex `apply_patch` against `disk_text`."""
    if mode == "Add" or not disk_text:
        out_add: list[str] = []
        for ln in raw_patch_lines:
            if ln.startswith("+") and not ln.startswith("+++"):
                out_add.append(ln[1:])
            elif ln.startswith(" "):
                out_add.append(ln[1:])
        return "\n".join(out_add)

    # Split into hunks separated by `@@` headers and apply sequentially against disk_text
    hunks: list[tuple[list[str], list[str]]] = []
    old_chunk: list[str] = []
    new_chunk: list[str] = []
    for ln in raw_patch_lines:
        if ln.startswith("@@"):
            if old_chunk or new_chunk:
                hunks.append((old_chunk, new_chunk))
                old_chunk, new_chunk = [], []
            continue
        if ln.startswith("***"):
            continue
        if ln.startswith("+") and not ln.startswith("+++"):
            new_chunk.append(ln[1:])
        elif ln.startswith("-") and not ln.startswith("---"):
            old_chunk.append(ln[1:])
        elif ln.startswith(" "):
            old_chunk.append(ln[1:])
            new_chunk.append(ln[1:])
    if old_chunk or new_chunk:
        hunks.append((old_chunk, new_chunk))

    merged = disk_text
    applied_any = False
    for old_lines, new_lines in hunks:
        old_block = "\n".join(old_lines)
        new_block = "\n".join(new_lines)
        if old_block and old_block in merged:
            merged = merged.replace(old_block, new_block, 1)
            applied_any = True
        elif not old_block and new_block:
            merged = (merged.rstrip("\n") + "\n" + new_block + "\n") if merged else new_block
            applied_any = True

    if applied_any:
        return merged
    # Fallback when patch has no context lines (e.g., minimal `+Status: Complete` snippet)
    added = [ln[1:] for ln in raw_patch_lines if ln.startswith("+") and not ln.startswith("+++")]
    return (disk_text.rstrip("\n") + "\n" + "\n".join(added) + "\n") if added else disk_text


def _parse_apply_patch(patch_text: str, root: Path | None = None) -> list[tuple[str, str]]:
    """Extract (file_path, reconstructed_text) pairs from Codex apply_patch format (including Move to)."""
    blocks: list[tuple[str, str, str, list[str]]] = []
    cur_mode = "Update"
    cur_src: str | None = None
    cur_dst: str | None = None
    cur_lines: list[str] = []
    for line in patch_text.splitlines():
        m_file = re.match(r"^\*\*\* (Add|Update|Delete) File: (.+)$", line)
        if m_file:
            if cur_src is not None:
                blocks.append((cur_mode, cur_src, cur_dst or cur_src, cur_lines))
            cur_mode = m_file.group(1)
            cur_src = _norm_path(m_file.group(2).strip())
            cur_dst = cur_src
            cur_lines = []
            continue
        if cur_src is not None:
            m_move = re.match(r"^\*\*\* Move to: (.+)$", line)
            if m_move:
                cur_dst = _norm_path(m_move.group(1).strip())
                continue
            cur_lines.append(line)
    if cur_src is not None:
        blocks.append((cur_mode, cur_src, cur_dst or cur_src, cur_lines))

    results: list[tuple[str, str]] = []
    for mode, src_str, dst_str, raw_lines in blocks:
        if mode == "Delete":
            results.append((src_str, _DELETED_FILE_SENTINEL))
            continue
        disk_txt = ""
        if root is not None and mode == "Update":
            cand = Path(src_str) if Path(src_str).is_absolute() else (root / src_str)
            if cand.is_file():
                try:
                    disk_txt = cand.read_text(encoding="utf-8-sig", errors="replace")
                except OSError:
                    disk_txt = ""
        if mode == "Update" and dst_str != src_str:
            results.append((src_str, _DELETED_FILE_SENTINEL))
        results.append((dst_str, _reconstruct_apply_patch_hunks(disk_txt, raw_lines, mode)))
    return results


def _resolve_mcp_edits_list(tool_input: dict[str, Any]) -> list[dict[str, Any]] | None:
    raw_edits = tool_input.get("edits")
    if isinstance(raw_edits, str) and raw_edits.lstrip().startswith("["):
        try:
            raw_edits = json.loads(raw_edits)
        except ValueError:
            raw_edits = None
    if isinstance(raw_edits, list) and any(
        isinstance(e, dict) and ("path" in e or "file_path" in e) for e in raw_edits
    ):
        return [e for e in raw_edits if isinstance(e, dict)]
    return None


def _join_with_tool_cwd(raw_path: str, tool_cwd: str | None) -> str:
    norm = _norm_path(raw_path)
    if tool_cwd and not Path(norm).is_absolute() and not re.match(r"^[A-Za-z]:/", norm):
        norm_cwd = _norm_path(tool_cwd).rstrip("/")
        return f"{norm_cwd}/{norm}" if norm_cwd else norm
    return norm


def _resolve_edit_base_dir(root: Path | None, tool_cwd: str | None) -> Path | None:
    if tool_cwd:
        cp = Path(_norm_path(tool_cwd))
        if cp.is_absolute():
            return cp
        return (root / cp) if root is not None else cp
    return root


def _extract_edits(tool_input: dict[str, Any], root: Path | None = None) -> list[tuple[str, str]]:
    """Extract [(normalized_path, proposed_or_reconstructed_text)] from any harness tool payload."""
    raw_cwd = tool_input.get("cwd") or tool_input.get("workdir")
    tool_cwd = raw_cwd.strip() if isinstance(raw_cwd, str) and raw_cwd.strip() else None
    base_dir = _resolve_edit_base_dir(root, tool_cwd)

    patch_str = ""
    for k in ("command", "patch", "patchText", "input"):
        v = tool_input.get(k)
        if isinstance(v, str) and _is_raw_apply_patch_payload(v):
            patch_str = v
            break
    if patch_str:
        parsed = _parse_apply_patch(patch_str, root=base_dir)
        if parsed:
            return [(_join_with_tool_cwd(p, tool_cwd), txt) for p, txt in parsed]

    # Multi-file MCP apply_edits (`edits: [{path, create?, hunks?: [{target, replacement}]}]` or lazy JSON string)
    mcp_edits = _resolve_mcp_edits_list(tool_input)
    if mcp_edits is not None:
        multi_out: list[tuple[str, str]] = []
        for entry in mcp_edits:
            raw_epath = _norm_path(str(entry.get("path") or entry.get("file_path") or "").strip())
            if not raw_epath:
                continue
            epath = _join_with_tool_cwd(raw_epath, tool_cwd)
            if isinstance(entry.get("create"), str):
                multi_out.append((epath, entry["create"]))
                continue
            disk_txt = ""
            if base_dir is not None:
                cand = Path(raw_epath) if Path(raw_epath).is_absolute() else (base_dir / raw_epath)
                if cand.is_file():
                    try:
                        disk_txt = cand.read_text(encoding="utf-8-sig", errors="replace")
                    except OSError:
                        disk_txt = ""
            merged = disk_txt
            applied_hunk = False
            rep_parts: list[str] = []
            for h in entry.get("hunks") or []:
                if isinstance(h, dict):
                    t_s = _norm_eol(h["target"]) if isinstance(h.get("target"), str) else None
                    raw_rep = h.get("replacement", "")
                    r_s = "" if raw_rep is None else _norm_eol(str(raw_rep))
                    rep_parts.append(r_s)
                    if t_s and merged and t_s in merged:
                        merged = merged.replace(t_s, r_s) if h.get("replaceAll") else merged.replace(t_s, r_s, 1)
                        applied_hunk = True
            multi_out.append(
                (epath, merged if (disk_txt and applied_hunk) else (disk_txt if disk_txt else "\n".join(rep_parts)))
            )
        if multi_out:
            return multi_out

    paths: list[str] = []
    seen_paths: set[str] = set()
    for k in (
        "file_path",
        "filePath",
        "path",
        "Path",
        "TargetFile",
        "targetFile",
        "target_file",
        "source",
        "src",
        "old_path",
        "oldPath",
        "from",
        "destination",
        "dest",
        "new_path",
        "newPath",
        "to",
    ):
        v = tool_input.get(k)
        if isinstance(v, str) and v.strip():
            joined = _join_with_tool_cwd(v.strip(), tool_cwd)
            if joined not in seen_paths:
                seen_paths.add(joined)
                paths.append(joined)

    content_val = ""
    if isinstance(tool_input.get("ReplacementChunks"), list) and tool_input["ReplacementChunks"]:
        chunks = [
            "" if c.get("ReplacementContent") is None else str(c.get("ReplacementContent"))
            for c in tool_input["ReplacementChunks"]
            if isinstance(c, dict)
        ]
        content_val = "\n".join(chunks)
    elif isinstance(tool_input.get("Edits"), list) and tool_input["Edits"]:
        chunks = [
            "" if c.get("Replacement") is None else str(c.get("Replacement"))
            for c in tool_input["Edits"]
            if isinstance(c, dict)
        ]
        content_val = "\n".join(chunks)
    elif isinstance(tool_input.get("edits"), list) and tool_input["edits"]:
        chunks = [
            ""
            if c.get("new_string", c.get("replacement")) is None
            else str(c.get("new_string", c.get("replacement")))
            for c in tool_input["edits"]
            if isinstance(c, dict)
        ]
        content_val = "\n".join(chunks)
    else:
        for k in (
            "content",
            "Content",
            "CodeContent",
            "codeContent",
            "new_string",
            "newString",
            "Replacement",
            "ReplacementContent",
            "replacementContent",
            "replacement",
        ):
            v = tool_input.get(k)
            if isinstance(v, str):
                content_val = v
                break

    if paths:
        return [(p, content_val) for p in paths]
    return []


def _extract_checkpoint_lines(active_path: Path) -> tuple[list[str], list[str], int]:
    """Return (status_lines, checkpoint_lines, total_lines) from active.md."""
    text = active_path.read_text(encoding="utf-8-sig", errors="replace")
    all_lines = text.splitlines()
    status_lines: list[str] = []
    cp_lines: list[str] = []
    in_status = False
    in_cp = False
    for line in all_lines:
        s = line.strip()
        if "<!-- STATUS -->" in s:
            in_status = True
            continue
        if "<!-- /STATUS -->" in s:
            in_status = False
            continue
        if "<!-- CHECKPOINT -->" in s:
            in_cp = True
            continue
        if "<!-- /CHECKPOINT -->" in s:
            in_cp = False
            continue
        if in_status and re.match(r"^(?:Epic|Feature|Task):\s*\S", s):
            status_lines.append(s)
        if in_cp and s:
            cp_lines.append(s)
    return status_lines, cp_lines, len(all_lines)


def _git_branch(root: Path) -> str:
    git_bin = shutil.which("git")
    if not git_bin or not (root / ".git").exists():
        return "n/a"
    try:
        proc = subprocess.run(
            [git_bin, "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        return proc.stdout.strip() or "n/a"
    except (OSError, subprocess.TimeoutExpired):
        return "n/a"


# ---------------------------------------------------------------------------
# 6 Unified Hooks
# ---------------------------------------------------------------------------

def hook_session_start(root: Path, scope: HookScope | None = None) -> HookOutcome:
    """O(1) <=12-line Dynamic Compass reading project.yaml + active.md."""
    cfg = resolve_config(root)
    vals = cfg["values"]
    eng = cfg["engine"]

    base_data = load_yaml(root / "project.yaml").data
    proj_name = None
    if isinstance(base_data.get("project"), dict):
        proj_name = base_data["project"].get("name")
    proj_label = str(proj_name) if proj_name else root.name

    eng_name = eng.get("name") or "none"
    eng_ver = f" {eng['version']}" if eng.get("version") else ""
    stage = vals.get("project.stage") or "unset"

    receipt_status = "NONE"
    receipt_path = root / ".ags" / "state" / "receipt.json"
    if receipt_path.is_file():
        try:
            rdata = json.loads(receipt_path.read_text(encoding="utf-8"))
            if not isinstance(rdata, dict):
                raise ValueError("receipt.json must be a JSON object")
            receipt_status = f"{rdata.get('verdict', 'UNKNOWN')} ({str(rdata.get('tree_hash', ''))[:8]})"
        except (OSError, ValueError):
            receipt_status = "INVALID"

    lines: list[str] = [
        f"[AGS Compass] {proj_label} | Engine: {eng_name}{eng_ver} | Stage: {stage}",
        (
            f"Modes: rigor={vals.get('rigor')} workflow={vals.get('workflow')} "
            f"review={vals.get('review_mode')} auto={vals.get('automation')}"
        ),
        f"Branch: {_git_branch(root)} | Verify Receipt: {receipt_status}",
    ]

    if cfg["notes"]:
        lines.append(f"Config Note: {'; '.join(cfg['notes'][:2])}")

    if scope and (resume := _writer_state(root, scope, "SessionStart")).message:
        lines.append(resume.message)

    active_path = root / "production" / "session-state" / "active.md"
    if session_state_enabled(root) and active_path.is_file():
        status_lines, cp_lines, total_lines = _extract_checkpoint_lines(active_path)
        lines.append(f"Session State: production/session-state/active.md ({total_lines} lines)")
        for sl in status_lines[:2]:
            lines.append(f"  {sl}")
        for cl in cp_lines[:4]:
            lines.append(f"  {cl}")
        if total_lines > 200:
            lines.append("  Note: >200 lines — run `python .ags/cli.py check rotate-state`")

    if len(lines) > 12:
        lines = lines[:11] + ["... (read production/session-state/active.md for full checkpoint)"]
    return HookOutcome(message="\n".join(lines), scope=scope)


def _is_readonly_protected_segment(segment: str) -> bool:
    """Default-deny allowlist check: permit ONLY pure read-only viewers with zero redirects or subshells."""
    seg = segment.strip()
    if not seg or _SEGMENT_UNSAFE_RE.search(seg):
        return False
    while True:
        m_env = re.match(r"^[A-Za-z_][A-Za-z0-9_]*=\S+\s+(.+)$", seg)
        if not m_env:
            break
        seg = m_env.group(1).strip()
    m_head = re.match(r"^([^\s;&|]+)(?:\s+(.*))?$", seg)
    if not m_head:
        return False
    head = m_head.group(1).strip("\"'").replace("\\", "/").rsplit("/", 1)[-1].lower()
    rest = (m_head.group(2) or "").lstrip()
    if rest.startswith("="):
        return False
    if head.endswith(".exe"):
        head = head[:-4]
    return head in _READONLY_VIEWERS


def _deobfuscate_shell(text: str) -> str:
    """Strip inline shell quotes and PowerShell backtick escapes for tamper target matching."""
    return text.replace('"', "").replace("'", "").replace("`", "")


def _normalize_shell_paths(text: str) -> str:
    """Collapse redundant slashes, `/./`, and non-dot `<seg>/../` segments for tamper target matching."""
    out = re.sub(r"/{2,}", "/", text)
    while True:
        nxt = re.sub(r"/(?:\./)+", "/", out)
        nxt = re.sub(r"(?:^|(?<=[\s\"'`;|&(=<>]))(?!\.{1,2}/)[^/\s\"'`;|&(=<>]+/\.\./", "", nxt)
        nxt = re.sub(r"/(?!\.{1,2}(?:/|$))[^/\s\"'`;|&(=<>]+/\.\.(?=/|\s|[\"'`;|&)]|$)", "", nxt)
        nxt = re.sub(r"/{2,}", "/", nxt)
        if nxt == out:
            return out
        out = nxt


def _is_protected_state_dir(vdir: str) -> bool:
    """Return True if normalized virtual directory is `.ags`, `.ags/state`, or inside `.ags/state/`."""
    norm = posixpath.normpath(vdir.replace("\\", "/").strip() or ".")
    p = norm.rstrip("/").lower()
    return (
        p in (".ags", ".ags/state")
        or p.endswith(("/.ags", "/.ags/state"))
        or "/.ags/state/" in p
        or p.startswith(".ags/state/")
    )


def _is_safe_cli_segment(segment: str) -> bool:
    """Permit ONLY read-only viewers, read-only/add git ops, or direct python execution of `.ags/cli.py`."""
    if _is_readonly_protected_segment(segment):
        return True
    seg = segment.strip()
    while True:
        m_env = re.match(r"^[A-Za-z_][A-Za-z0-9_]*=\S+\s+(.+)$", seg)
        if not m_env:
            break
        seg = m_env.group(1).strip()
    deobf = _deobfuscate_shell(seg)
    if (
        not seg
        or _INLINE_EVAL_RE.search(seg)
        or _INLINE_EVAL_RE.search(deobf)
        or _CLI_REDIR_TARGET_RE.search(deobf)
        or re.search(r"[<$]\(|`|\b(?:out-file|set-content|add-content|clear-content|tee)\b", seg, re.I)
    ):
        return False
    if _SAFE_GIT_CLI_RE.match(seg) and not _SEGMENT_UNSAFE_RE.search(seg):
        return True
    tokens = _SHELL_WORD_RE.findall(seg)
    if not tokens:
        return False
    head = _deobfuscate_shell(tokens[0]).replace("\\", "/").rsplit("/", 1)[-1].lower()
    if head.endswith(".exe"):
        head = head[:-4]
    if not _PY_EXEC_HEAD_RE.match(head):
        return False
    skip_next = False
    for tok in tokens[1:]:
        if skip_next:
            skip_next = False
            continue
        clean = _deobfuscate_shell(tok)
        if clean in ("-W", "-X"):
            skip_next = True
            continue
        if clean.startswith("-"):
            if clean in ("-c", "-m"):
                return False
            continue
        norm = clean.replace("\\", "/").lower()
        return norm in ("cli.py", ".ags/cli.py") or norm.endswith("/.ags/cli.py")
    return False


def _is_state_subdir(vdir: str | None, sub: str) -> bool:
    """Return True if normalized virtual directory is `.ags/state/<sub>` or inside it."""
    if not vdir:
        return False
    p = posixpath.normpath(vdir.replace("\\", "/").strip() or ".").rstrip("/").lower()
    t = f".ags/state/{sub}"
    return p == t or p.endswith(f"/{t}") or f"/{t}/" in p or p.startswith(f"{t}/")


def _is_ags_dir(vdir: str | None) -> bool:
    if not vdir:
        return False
    p = posixpath.normpath(vdir.replace("\\", "/").strip() or ".").rstrip("/").lower()
    return p == ".ags" or p.endswith("/.ags")


def _resolve_vdir(vdir: str, target: str) -> str:
    t = target.replace("\\", "/").strip()
    if t.startswith("/") or _DRIVE_ABS_RE.match(t):
        return posixpath.normpath(t)
    return posixpath.normpath(posixpath.join(vdir, t))


def _parse_cd_segment(seg: str) -> tuple[str, str | None, bool] | None:
    """Extract (verb, cleaned_target, is_ambiguous) from a shell cd/pushd/popd/Set-Location segment."""
    s = seg.strip().lstrip("({ \t")
    while True:
        m_pre = re.match(r"^(?:[A-Za-z_][A-Za-z0-9_]*=\S+|builtin|command)\s+(.+)$", s, re.I)
        if not m_pre:
            break
        s = m_pre.group(1).strip()
    tokens = _SHELL_WORD_RE.findall(s)
    if not tokens:
        return None
    verb = _deobfuscate_shell(tokens[0]).rstrip(")}").lower()
    if verb not in _CD_VERBS:
        return None
    if verb == "popd":
        amb = any(_deobfuscate_shell(t).lower().startswith("-stackname") for t in tokens[1:])
        return ("popd", None, amb)

    after_dd = False
    skip_next = False
    ambiguous = False
    raw_parts: list[str] = []
    clean_parts: list[str] = []
    args = tokens[1:]
    for i, raw_tok in enumerate(args):
        if skip_next:
            skip_next = False
            continue
        if re.search(r"[<>]\(", raw_tok):
            return (verb, None, True)
        if re.match(r"^\d*[<>]+&?\d*$", raw_tok):
            if raw_tok.endswith((">", "<")):
                skip_next = True
            continue
        if re.search(r"\d*[<>]", raw_tok) and not raw_tok.startswith(('"', "'")):
            continue
        tok_clean = _deobfuscate_shell(raw_tok)
        tok_low = tok_clean.lower()
        if not after_dd:
            if tok_clean == "--":
                after_dd = True
                continue
            if tok_low in _CD_VALUE_FLAGS:
                ambiguous = True
                skip_next = True
                continue
            if tok_low.startswith("-stackname:"):
                ambiguous = True
                continue
            if tok_low in _CD_SKIP_FLAGS:
                continue
            if tok_low.startswith(("-path:", "-literalpath:", "-lp:")):
                raw_tok = raw_tok.split(":", 1)[1]
                tok_clean = tok_clean.split(":", 1)[1]
            elif tok_low == "/d" and i + 1 < len(args) and not clean_parts:
                continue
            elif tok_clean.startswith("-") and len(tok_clean) > 1 and all(c in "lpe@" for c in tok_low[1:]):
                continue
        raw_parts.append(raw_tok)
        clean_parts.append(tok_clean)

    raw_target = " ".join(raw_parts)
    clean_target = " ".join(clean_parts)
    if "(" not in raw_target and "{" not in raw_target:
        raw_target = raw_target.rstrip(")}")
        clean_target = clean_target.rstrip(")}")
    if not clean_target:
        return (verb, None, True)
    if clean_target == "-":
        return (verb, "-", True)
    if _AMBIGUOUS_CD_RE.search(raw_target) or _DRIVE_REL_RE.match(clean_target):
        ambiguous = True
    return (verb, clean_target, ambiguous)


def _step_virtual_dir(
    vdir: str | None,
    stack: list[tuple[str | None, bool]],
    old_state: tuple[str | None, bool] | None,
    protected: bool,
    may_be_protected_on_fail: bool,
    seg: str,
    sep_before: str = "",
    sep_after: str = "&&",
    in_group: bool = False,
) -> tuple[str | None, list[tuple[str | None, bool]], tuple[str | None, bool] | None, bool, bool, bool]:
    """Advance normalized virtual directory state; restore protection when control flow merges outside `&&`."""
    if may_be_protected_on_fail and sep_before != "&&":
        protected = True
        vdir = None
    parsed = _parse_cd_segment(seg)
    if parsed is None:
        return vdir, stack, old_state, protected, may_be_protected_on_fail, False
    branch_or_sub = in_group or sep_before in ("||", "|", "&")
    if protected and branch_or_sub:
        return (None if sep_before in ("||", "|", "&") else vdir), stack, old_state, True, may_be_protected_on_fail, True
    cannot_clear = branch_or_sub or sep_after != "&&"
    verb, target, ambiguous = parsed
    if verb == "popd":
        if ambiguous or not stack:
            return (None if protected else vdir), stack, old_state, protected, may_be_protected_on_fail, True
        prev_vdir, prev_prot = stack[-1]
        if protected and cannot_clear:
            return None, stack, old_state, True, may_be_protected_on_fail, True
        stack.pop()
        next_fail = may_be_protected_on_fail or (protected and not prev_prot)
        return prev_vdir, stack, (vdir, protected), prev_prot, next_fail, True

    if target == "-":
        if old_state is not None and old_state[1]:
            return old_state[0], stack, (vdir, protected), True, may_be_protected_on_fail, True
        return (None if protected else vdir), stack, old_state, protected, may_be_protected_on_fail, True

    if target is None or ambiguous:
        if target and not protected:
            cand = _resolve_vdir(vdir or ".", target)
            if _is_protected_state_dir(cand):
                if verb == "pushd":
                    stack.append((vdir, protected))
                return cand, stack, (vdir, protected), True, may_be_protected_on_fail, True
        return None, stack, old_state, protected, may_be_protected_on_fail, True

    is_abs = target.startswith("/") or bool(_DRIVE_ABS_RE.match(target))
    if vdir is None and protected and not is_abs:
        return None, stack, old_state, True, may_be_protected_on_fail, True
    next_vdir = _resolve_vdir(vdir or ".", target)
    next_prot = _is_protected_state_dir(next_vdir)
    if protected and cannot_clear:
        return None, stack, old_state, True, may_be_protected_on_fail, True
    if verb == "pushd":
        stack.append((vdir, protected))
    next_fail = may_be_protected_on_fail or (protected and not next_prot)
    return next_vdir, stack, (vdir, protected), next_prot, next_fail, True


def _check_shell_receipt_tamper(cmd_norm: str, cmd_raw: str | None = None) -> str | None:
    """Block `.ags/state` wipes, `session-rules-seen.json` writes, and any non-readonly access to studio receipts."""
    norm = _norm_eol(cmd_norm)
    raw = _norm_eol(cmd_raw if cmd_raw is not None else cmd_norm)
    deobf = _deobfuscate_shell(norm)
    deobf_no_bs = _deobfuscate_shell(raw.replace("\\", ""))
    deobf_path = _normalize_shell_paths(deobf)
    deobf_no_bs_path = _normalize_shell_paths(deobf_no_bs)
    if any(_STATE_DIR_WIPE_RE.search(c) for c in (norm, deobf, deobf_no_bs, deobf_path, deobf_no_bs_path)):
        return (
            "BLOCKED: Deleting or moving the `.ags/state` directory is prohibited. "
            "Use explicit collaborative commands (e.g., `rm .ags/state/hotfix.lock`) for non-receipt locks."
        )
    if (
        _INLINE_EVAL_RE.search(norm) or _INLINE_EVAL_RE.search(deobf) or _INLINE_EVAL_RE.search(deobf_no_bs)
    ) and any(
        rx.search(cand)
        for rx in (_RECEIPT_FILE_RE, _SESSION_FILES_RE, _STATE_DIR_REF_RE, _SIM_LOCK_FILE_RE, _CLI_FILE_RE)
        for cand in (deobf, deobf_no_bs, deobf_path, deobf_no_bs_path)
    ):
        return (
            "BLOCKED: Inline script or API mutation of `.ags/state/` or `.ags/cli.py` is prohibited. "
            "Run AGS CLI (`verify`, `media check all`, `simulate`, `bridge probe`, `ags sync`) instead."
        )
    parts = re.split(r"(&&|\|\||(?<![<>])&(?!>)|[;|\n])", raw)
    seg_triples: list[tuple[str, str, str]] = []
    for idx in range(0, len(parts), 2):
        if parts[idx].strip():
            sep_before = parts[idx - 1] if idx > 0 else ""
            sep_after = parts[idx + 1] if idx + 1 < len(parts) else ""
            seg_triples.append((parts[idx], sep_before, sep_after))
    vdir_s: str | None = "."
    stack_s: list[tuple[str | None, bool]] = []
    old_s: tuple[str | None, bool] | None = None
    prot_s = False
    fail_s = False
    in_sim_s = sim_fail_s = in_pyc_s = pyc_fail_s = in_ags_s = ags_fail_s = False
    vdir_b: str | None = "."
    stack_b: list[tuple[str | None, bool]] = []
    old_b: tuple[str | None, bool] | None = None
    prot_b = False
    fail_b = False
    in_sim_b = sim_fail_b = in_pyc_b = pyc_fail_b = in_ags_b = ags_fail_b = False
    group_depth = 0
    for seg_raw, sep_before, sep_after in seg_triples:
        seg = seg_raw.replace("\\", "/")
        seg_bs = seg_raw.replace("\\", "")
        s_strip = seg.strip()
        s_unq = re.sub(r'"[^"]*"|\'[^\']*\'', "", s_strip)
        in_group = group_depth > 0 or s_unq.startswith(("(", "{"))
        seg_deobf = _deobfuscate_shell(seg).strip()
        seg_no_bs = _deobfuscate_shell(seg_bs).strip()
        seg_cands = (seg_deobf, seg_no_bs, _normalize_shell_paths(seg_deobf), _normalize_shell_paths(seg_no_bs))
        prev_sim_s, prev_sim_b = in_sim_s, in_sim_b
        prev_pyc_s, prev_pyc_b = in_pyc_s, in_pyc_b
        prev_ags_s, prev_ags_b = in_ags_s, in_ags_b
        vdir_s, stack_s, old_s, prot_s, fail_s, is_cd_s = _step_virtual_dir(
            vdir_s, stack_s, old_s, prot_s, fail_s, seg, sep_before=sep_before, sep_after=sep_after, in_group=in_group
        )
        vdir_b, stack_b, old_b, prot_b, fail_b, is_cd_b = _step_virtual_dir(
            vdir_b, stack_b, old_b, prot_b, fail_b, seg_bs, sep_before=sep_before, sep_after=sep_after, in_group=in_group
        )
        in_sim_s = _is_state_subdir(vdir_s, "simulations") or (prev_sim_s and prot_s and vdir_s is None)
        in_sim_b = _is_state_subdir(vdir_b, "simulations") or (prev_sim_b and prot_b and vdir_b is None)
        in_pyc_s = _is_state_subdir(vdir_s, "__pycache__") or (prev_pyc_s and prot_s and vdir_s is None)
        in_pyc_b = _is_state_subdir(vdir_b, "__pycache__") or (prev_pyc_b and prot_b and vdir_b is None)
        in_ags_s = _is_ags_dir(vdir_s) or (prev_ags_s and prot_s and vdir_s is None)
        in_ags_b = _is_ags_dir(vdir_b) or (prev_ags_b and prot_b and vdir_b is None)
        if sep_before != "&&":
            in_sim_s, in_sim_b = in_sim_s or sim_fail_s, in_sim_b or sim_fail_b
            in_pyc_s, in_pyc_b = in_pyc_s or pyc_fail_s, in_pyc_b or pyc_fail_b
            in_ags_s, in_ags_b = in_ags_s or ags_fail_s, in_ags_b or ags_fail_b
        sim_fail_s, sim_fail_b = sim_fail_s or (prev_sim_s and not in_sim_s), sim_fail_b or (prev_sim_b and not in_sim_b)
        pyc_fail_s, pyc_fail_b = pyc_fail_s or (prev_pyc_s and not in_pyc_s), pyc_fail_b or (prev_pyc_b and not in_pyc_b)
        ags_fail_s, ags_fail_b = ags_fail_s or (prev_ags_s and not in_ags_s), ags_fail_b or (prev_ags_b and not in_ags_b)
        group_depth = max(
            0, group_depth + s_unq.count("(") - s_unq.count(")") + s_unq.count("{") - s_unq.count("}")
        )
        in_state_dir = prot_s or prot_b
        in_sim_dir = in_sim_s or in_sim_b
        in_pyc_dir = in_pyc_s or in_pyc_b
        in_ags_dir = in_ags_s or in_ags_b
        if (is_cd_s or is_cd_b) and not _SEGMENT_UNSAFE_RE.search(seg):
            continue
        if in_state_dir and (
            _IN_STATE_WILDCARD_WIPE_RE.search(seg_deobf) or _IN_STATE_WILDCARD_WIPE_RE.search(seg_no_bs)
        ):
            return (
                "BLOCKED: Wildcard or directory deletion inside `.ags/state` is prohibited. "
                "Use explicit collaborative commands (e.g., `rm .ags/state/hotfix.lock`) for non-receipt locks."
            )
        if (
            in_pyc_dir
            or any(_STATE_PYCACHE_REF_RE.search(c) for c in seg_cands)
            or (in_state_dir and any(_IN_STATE_PYCACHE_REF_RE.search(c) for c in seg_cands))
        ) and not _is_readonly_protected_segment(seg):
            return (
                "BLOCKED: Direct shell write, copy, move, or deletion of `.ags/state/__pycache__` or `.pyc` files "
                "under `.ags/state/` is prohibited."
            )
        if (
            any(_CLI_FILE_RE.search(c) for c in seg_cands)
            or (in_ags_dir and any(_IN_AGS_CLI_RE.search(c) for c in seg_cands))
        ) and not _is_safe_cli_segment(seg):
            return (
                "BLOCKED: Direct shell modification or deletion of `.ags/cli.py` is prohibited. "
                "Use `python .ags/cli.py ...` to run or `ags sync` to update it."
            )
        if (
            in_sim_dir
            or any(_SIM_ARCHIVE_REF_RE.search(c) for c in seg_cands)
            or (in_state_dir and any(_IN_STATE_SIM_REF_RE.search(c) for c in seg_cands))
        ) and not _is_readonly_protected_segment(seg):
            return (
                "BLOCKED: Direct shell modification or deletion of `.ags/state/simulations/` is prohibited. "
                "Run `python .ags/cli.py simulate` to update simulation receipts."
            )
        if any(_SIM_LOCK_FILE_RE.search(c) for c in seg_cands) and not _is_readonly_protected_segment(seg):
            return (
                "BLOCKED: Direct shell modification or deletion of `.ags/state/sim-receipt.lock` is prohibited. "
                "Run `python .ags/cli.py simulate` to manage simulation receipts."
            )
        if any(_RECEIPT_FILE_RE.search(c) for c in seg_cands) and not _is_readonly_protected_segment(seg):
            return (
                "BLOCKED: Direct shell modification of `.ags/state/*receipt.json` "
                "(receipt.json, media-receipt.json, sim-receipt.json, perf-receipt.json) is prohibited. "
                "Run AGS CLI (`verify`, `media check all`, `simulate`, `bridge probe`) to generate verified receipts."
            )
        if any(_SESSION_FILES_RE.search(c) for c in seg_cands) and not _is_readonly_protected_segment(seg):
            return "BLOCKED: Direct shell modification of AGS session state is prohibited."
    return None


def hook_pre_command(root: Path, command: str) -> HookOutcome:
    """Block direct receipt/generated-dir tampering and invalid commit JSON."""
    cmd = command.strip()
    if not cmd:
        return HookOutcome()

    cmd_norm = cmd.replace("\\", "/")
    tamper_msg = _check_shell_receipt_tamper(cmd_norm, cmd_raw=cmd)
    if tamper_msg:
        return HookOutcome(blocked=True, message=tamper_msg)

    if _STORY_SHELL_COMPLETE_RE.search(cmd_norm):
        return HookOutcome(
            blocked=True,
            message=(
                "BLOCKED: Direct shell modification of story Status: Complete is prohibited. "
                "Use file edit tools after running 'python .ags/cli.py verify' so story_gate validates the receipt."
            ),
        )

    if _FORCE_GENERATED_ADD_RE.search(cmd_norm):
        return HookOutcome(
            blocked=True,
            message="BLOCKED: Force-staging generated engine/cache directories is prohibited.",
        )

    if _GIT_COMMIT_SEGMENT_RE.search(cmd):
        staged_set: set[str] = set()
        git_bin = shutil.which("git")
        if git_bin:
            proc = subprocess.run(
                [git_bin, "diff", "--cached", "--name-only", "-z"],
                cwd=str(root),
                capture_output=True,
                timeout=10,
                check=False,
            )
            for p in proc.stdout.decode("utf-8", errors="replace").split("\0"):
                if p:
                    staged_set.add(_norm_path(p))

        # Also inspect files passed to chained `git add <paths> && git commit ...` or `git commit -a` before git add runs.
        stage_all_untracked = False
        stage_tracked_modified = bool(re.search(r"\bgit\s+commit\b[^\n]*(?:\s-[A-Za-z]*a|\s--all\b)", cmd))

        for add_m in _GIT_ADD_SEGMENT_RE.finditer(cmd):
            for tok in add_m.group(1).split():
                tok_clean = tok.strip("\"'")
                if not tok_clean:
                    continue
                if tok_clean in (".", "-A", "--all"):
                    stage_all_untracked = True
                    continue
                if tok_clean in ("-u", "--update"):
                    stage_tracked_modified = True
                    continue
                if tok_clean.startswith("-"):
                    continue
                rel_tok = _rel_path_for_root(root, tok_clean)
                cand_path = root / rel_tok
                if cand_path.is_file():
                    staged_set.add(rel_tok)
                elif cand_path.is_dir():
                    for subf in cand_path.rglob("*"):
                        if subf.is_file() and ".git" not in subf.relative_to(root).parts:
                            staged_set.add(_norm_path(str(subf.relative_to(root))))

        if git_bin and (stage_all_untracked or stage_tracked_modified):
            s_proc = subprocess.run(
                [git_bin, "status", "--porcelain", "-z", "-uall"],
                cwd=str(root),
                capture_output=True,
                timeout=10,
                check=False,
            )
            for entry in s_proc.stdout.decode("utf-8", errors="replace").split("\0"):
                if len(entry) < 4:
                    continue
                xy = entry[:2]
                rel_p = _norm_path(entry[3:])
                if xy == "??" and not stage_all_untracked:
                    continue
                if "D" in xy:
                    continue
                if (root / rel_p).is_file():
                    staged_set.add(rel_p)

        staged = sorted(staged_set)
        if not staged:
            return HookOutcome()

        cfg = resolve_config(root)
        rigor = cfg["values"].get("rigor") or "minimal"
        raw_stage = cfg["values"].get("project.stage")
        norm_stage = str(raw_stage).strip().lower().replace("_", "-").replace(" ", "-") if raw_stage else ""
        creative_cfg = cfg.get("creative") or {}
        raw_allow = creative_cfg.get("allow_placeholders_in_stages")
        allow_stages = (
            {str(s).strip().lower().replace("_", "-").replace(" ", "-") for s in raw_allow}
            if isinstance(raw_allow, (list, tuple, set))
            else {"concept", "systems-design", "technical-setup", "pre-production"}
        )
        active_creative = bool(norm_stage) and rigor != "minimal" and norm_stage not in allow_stages

        blockers: list[str] = []
        creativity_warnings: list[str] = []
        creativity_exts: Any = ()
        shader_exts: Any = ()
        scan_creativity_content: Any = None
        check_shader_text: Any = None
        if active_creative and staged:
            from ags.media import SHADER_EXTS as shader_exts, check_shader_text
            from ags.studio_checks import _CREATIVITY_SCAN_EXTS as creativity_exts, scan_creativity_content
        for rel in staged:
            if any(rel.startswith(pref) or f"/{pref}" in rel for pref in _GENERATED_COMMIT_PREFIXES):
                blockers.append(f"BLOCKED: {rel} is in a generated/ephemeral directory and cannot be committed.")
            if rel.startswith(".godot/") and rel != ".godot/global_script_class_cache.cfg":
                blockers.append(f"BLOCKED: {rel} is generated .godot cache (only global_script_class_cache.cfg is tracked).")
            if re.match(r"^(?:assets/data|content/data)/.*\.json$", rel, re.I):
                fpath = root / rel
                if fpath.is_file():
                    try:
                        json.loads(fpath.read_text(encoding="utf-8-sig"))
                    except Exception:
                        blockers.append(f"BLOCKED: {rel} is not valid JSON.")
            if active_creative and not _is_exempt_code_path(rel):
                ext = Path(rel).suffix.lower()
                if ext in creativity_exts or ext in shader_exts:
                    fpath = root / rel
                    if fpath.is_file():
                        txt = fpath.read_text(encoding="utf-8-sig", errors="replace")
                        if ext in creativity_exts:
                            c_errs, c_warns = scan_creativity_content(rel, txt, root, cfg=cfg)
                            blockers.extend(c_errs)
                            creativity_warnings.extend(c_warns)
                        if ext in shader_exts:
                            sh_res = check_shader_text(rel, txt)
                            sh_errs = sh_res.get("errors") or []
                            sh_warns = sh_res.get("warnings") or []
                            if rigor == "full":
                                blockers.extend(sh_errs)
                                creativity_warnings.extend(sh_warns)
                            else:
                                creativity_warnings.extend(sh_errs)
                                creativity_warnings.extend(sh_warns)

        from ags.studio_checks import check_lfs_files

        _, lfs_blockers, lfs_advisories = check_lfs_files(root=root, candidate_rels=staged)
        blockers.extend(lfs_blockers)
        if blockers:
            return HookOutcome(blocked=True, message="\n".join(blockers))

        # Advisory commit checks
        workflow = cfg["values"].get("workflow") or "standard"
        code_root = cfg["engine"].get("code_root")
        warnings: list[str] = list(lfs_advisories) + creativity_warnings

        if workflow != "minimal":
            req_sections = (
                ["Overview", "Player Fantasy", "Detailed", "Formulas", "Edge Cases", "Dependencies", "Tuning Knobs", "Acceptance Criteria"]
                if workflow == "full"
                else ["Overview", "Detailed", "Edge Cases", "Dependencies", "Acceptance Criteria"]
            )
            for rel in staged:
                if rel.startswith("design/gdd/") and rel.endswith(".md"):
                    gpath = root / rel
                    if gpath.is_file():
                        body = gpath.read_text(encoding="utf-8-sig", errors="replace").lower()
                        for sec in req_sections:
                            if sec.lower() not in body:
                                warnings.append(f"DESIGN: {rel} missing section required at workflow={workflow}: {sec}")

        if code_root:
            hc_re = re.compile(r"\b(?:damage|health|speed|rate|chance|cost|duration)\s*[:=]\s*[0-9]+")
            todo_re = re.compile(r"(?:TODO|FIXME|HACK)[^(]")
            code_exts = (".gd", ".cs", ".cpp", ".cc", ".hpp", ".h", ".c", ".py", ".js", ".ts", ".rs")
            for rel in staged:
                if rel.startswith(f"{code_root}/"):
                    fpath = root / rel
                    if fpath.is_file():
                        txt = fpath.read_text(encoding="utf-8-sig", errors="replace")
                        if rel.endswith(code_exts) and hc_re.search(txt):
                            warnings.append(f"CODE: {rel} may contain hardcoded gameplay values. Use data files.")
                        if todo_re.search(txt):
                            warnings.append(f"STYLE: {rel} has TODO/FIXME without owner tag. Use TODO(name).")

        if warnings:
            return HookOutcome(message="\n".join(warnings))
        return HookOutcome()

    if _GIT_PUSH_SEGMENT_RE.search(cmd):
        branch = _git_branch(root)
        for protected in ("main", "master", "develop"):
            if branch == protected or re.search(rf"\s{protected}(?:\s|$)", cmd):
                return HookOutcome(
                    message=(
                        f"Push to protected branch '{protected}' detected. "
                        "Ensure `python .ags/cli.py verify` and tests pass."
                    )
                )

    return HookOutcome()


def _rel_path_for_root(root: Path, raw_path: str) -> str:
    norm = _norm_path(raw_path)
    p = Path(norm)
    root_res = root.resolve()
    if p.is_absolute():
        try:
            return _norm_path(str(p.resolve().relative_to(root_res)))
        except ValueError:
            return posixpath.normpath(norm)
    cand_root = (root_res / norm).resolve()
    try:
        rel_root = _norm_path(str(cand_root.relative_to(root_res)))
    except ValueError:
        rel_root = posixpath.normpath(norm)
    if not cand_root.exists() and ".." not in norm.split("/"):
        cwd_cand = (Path.cwd() / norm).resolve()
        try:
            rel_from_cwd = _norm_path(str(cwd_cand.relative_to(root_res)))
            if cwd_cand.exists() or (cwd_cand.parent.exists() and cwd_cand.parent != root_res):
                return rel_from_cwd
        except ValueError:
            pass
    return rel_root


def _has_rationale(text: str, *allowed: str) -> bool:
    """Only count explicit named gaps in the text being validated."""
    for line in text.splitlines():
        match = _RATIONALE_RE.match(line)
        if match and match[1].upper() in allowed:
            reason = match[2].strip(" \t`*_'\"()")
            if re.search(r"\w{2}", reason) and not re.match(r"<|\[|(?:reason|todo|placeholder|tbd|none|pending|n/a)\b", reason, re.I):
                return True
    return False


def _splice_parallel_chunks(disk_text: str, pairs: list[tuple[str, str, bool]]) -> str | None:
    spans: list[tuple[int, int, str]] = []
    for tgt, rep, rep_all in pairs:
        start = 0
        found = False
        while True:
            idx = disk_text.find(tgt, start)
            if idx < 0:
                break
            spans.append((idx, idx + len(tgt), rep))
            found = True
            if not rep_all:
                break
            start = idx + len(tgt)
        if not found:
            return None
    if not spans:
        return None
    spans.sort(key=lambda s: (s[0], s[1]))
    for i in range(1, len(spans)):
        if spans[i][0] < spans[i - 1][1]:
            return None
    out: list[str] = []
    pos = 0
    for s_start, s_end, rep in spans:
        out.append(disk_text[pos:s_start])
        out.append(rep)
        pos = s_end
    out.append(disk_text[pos:])
    return "".join(out)


def _simulate_patched_text(disk_text: str, proposed_text: str, tool_input: dict[str, Any] | None) -> str | None:
    """Reconstruct post-edit file content when target/old_string/multi-hunks are available in tool_input."""
    if not tool_input:
        return None
    for k in ("command", "patch", "patchText", "input"):
        v = tool_input.get(k)
        if isinstance(v, str) and ("*** Update File:" in v or "*** Add File:" in v):
            return proposed_text
    if _resolve_mcp_edits_list(tool_input) is not None:
        return proposed_text
    if tool_input.get("Append") is True or tool_input.get("append") is True:
        return disk_text + _norm_eol(proposed_text)
    if not disk_text:
        return None
    prop_norm = _norm_eol(proposed_text)
    for key in ("old_string", "oldString", "Target", "TargetContent", "targetContent"):
        raw_old = tool_input.get(key)
        old_val = _norm_eol(raw_old) if isinstance(raw_old, str) else ""
        if old_val and old_val in disk_text:
            replace_all = (
                key in ("Target", "TargetContent", "targetContent")
                or tool_input.get("replace_all") is True
                or tool_input.get("replaceAll") is True
            )
            return disk_text.replace(old_val, prop_norm) if replace_all else disk_text.replace(old_val, prop_norm, 1)
    for list_key, tgt_key, rep_key in (
        ("ReplacementChunks", "TargetContent", "ReplacementContent"),
        ("Edits", "Target", "Replacement"),
        ("edits", "old_string", "new_string"),
    ):
        if isinstance(tool_input.get(list_key), list):
            parsed_pairs: list[tuple[str, str, bool]] = []
            merged = disk_text
            applied = False
            for chunk in tool_input[list_key]:
                if isinstance(chunk, dict):
                    raw_tgt = chunk.get(tgt_key)
                    raw_rep = chunk.get(rep_key, "")
                    rep = "" if raw_rep is None else (_norm_eol(raw_rep) if isinstance(raw_rep, str) else None)
                    tgt = _norm_eol(raw_tgt) if isinstance(raw_tgt, str) else ""
                    if tgt and rep is not None:
                        rep_all = list_key == "Edits" or chunk.get("replace_all") is True or chunk.get("replaceAll") is True
                        parsed_pairs.append((tgt, rep, rep_all))
                        if tgt in merged:
                            merged = merged.replace(tgt, rep) if rep_all else merged.replace(tgt, rep, 1)
                            applied = True
            if list_key in ("Edits", "ReplacementChunks") and parsed_pairs:
                spliced = _splice_parallel_chunks(disk_text, parsed_pairs)
                if spliced is not None:
                    return spliced
            if applied:
                return merged
    return None


def _has_active_story_or_hotfix(root: Path, story_id: str = "") -> bool:
    if (root / ".ags" / "state" / "hotfix.lock").is_file():
        return True
    prod_dir = root / "production"
    if not prod_dir.is_dir():
        return False
    for md in prod_dir.rglob("*.md"):
        rel = _norm_path(str(md.relative_to(root)))
        if (story_id and rel != story_id) or not _STORY_PATH_RE.search(rel):
            continue
        try:
            txt = md.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        visible = _visible_story_text(txt)
        if _STATUS_IN_PROGRESS_RE.search(visible) and not _STATUS_COMPLETE_RE.search(visible):
            return True
    return False


def _is_exempt_code_path(rel: str) -> bool:
    low = rel.lower()
    if low.startswith("prototypes/") or low.startswith("tests/"):
        return True
    if "/tests/" in low or low.startswith("assets/tests/") or low.startswith("addons/ags_bridge/"):
        return True
    return False


def _session_db(root: Path) -> Any:
    import sqlite3

    path = root / _SESSION_DB
    path.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(path)


def _writer_state(root: Path, scope: HookScope, event: str) -> HookOutcome:
    """Reserve the whole edit batch, recover this session's claims, or release an exact owner."""
    if not scope.session or not (scope.task_id or scope.story_id or event == "SessionStart"):
        return HookOutcome()
    if event != "PreToolUse" and not (root / _SESSION_DB).exists():
        return HookOutcome()
    import sqlite3

    owner = (*scope.session, scope.task_id, scope.story_id)
    try:
        with closing(_session_db(root)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS writers (harness, session_id, task_id, story_id, path TEXT PRIMARY KEY)")
            if event == "SessionStart":
                rows = db.execute(
                    "SELECT task_id, story_id, path FROM writers WHERE harness=? AND session_id=? "
                    "AND (?='' OR task_id=?) AND (?='' OR story_id=?) ORDER BY task_id, path LIMIT 4",
                    (*scope.session, scope.task_id, scope.task_id, scope.story_id, scope.story_id),
                ).fetchall()
                if rows:
                    return HookOutcome(message="Resume writer (task, story, path): " + json.dumps(rows[:3]) + (" ..." if len(rows) > 3 else ""))
            elif event == "Stop":
                db.execute("DELETE FROM writers WHERE harness=? AND session_id=? AND task_id=? AND story_id=?", owner)
            else:
                resolved_root = root.resolve()
                paths = {Path(p) for p in scope.edited_paths}
                if not paths or any(p == Path(".") or not (resolved_root / p).resolve().is_relative_to(resolved_root) for p in paths):
                    raise ValueError("scoped writes require project-relative edit paths")
                # Serialize the overlap check and reservation across separate hook processes.
                db.execute("BEGIN IMMEDIATE")
                for row in db.execute("SELECT harness, session_id, task_id, story_id, path FROM writers"):
                    if row[:4] != owner and (Path(row[4]) in paths or (scope.task_id and row[2] == scope.task_id)):
                        raise ValueError(f"writer conflict at {row[4]!r} with {row[0]} session {row[1]!r}, "
                                         f"task {row[2]!r}, story {row[3]!r}. Resume or release that owner first.")
                db.executemany("INSERT OR IGNORE INTO writers VALUES (?,?,?,?,?)", ((*owner, p) for p in scope.edited_paths))
    except (OSError, sqlite3.Error, ValueError) as exc:
        return HookOutcome(blocked=True, error_feedback=True, message=f"BLOCKED by task ownership: {exc}")
    return HookOutcome()


def _unseen(root: Path, session: tuple[str, str] | None, keys: list[str]) -> list[str]:
    if not keys:
        return []
    if session:
        import sqlite3

        try:
            with closing(_session_db(root)) as db, db:
                db.execute("CREATE TABLE IF NOT EXISTS seen (harness, session_id, name, PRIMARY KEY(harness, session_id, name))")
                return [key for key in keys if db.execute(
                    "INSERT OR IGNORE INTO seen VALUES (?,?,?)", (*session, key)
                ).rowcount]
        except (OSError, sqlite3.Error):
            return keys  # Reminders are advisory even if scratch state is unavailable.

    # Hooks without a session ID share the original cross-harness JSON list.
    seen_path = root / ".ags" / "state" / "session-rules-seen.json"
    seen: set[str] = set()
    if seen_path.is_file():
        try:
            loaded = json.loads(seen_path.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                seen = {str(x) for x in loaded}
        except (OSError, ValueError):
            seen = set()

    new = [key for key in keys if key not in seen]
    if new:
        try:
            seen_path.parent.mkdir(parents=True, exist_ok=True)
            seen_path.write_text(json.dumps(sorted(seen.union(new))) + "\n", encoding="utf-8")
        except OSError:
            pass
    return new


def _collect_unseen_rule_reminders(root: Path, rel_paths: list[str], session: tuple[str, str] | None) -> list[str]:
    rules_dir = root / ".ags" / "rules"
    if not rules_dir.is_dir() or not rel_paths:
        return []
    matched: list[str] = []
    for rfile in sorted(rules_dir.glob("*.md")):
        meta, _ = parse_frontmatter(rfile.read_text(encoding="utf-8-sig", errors="replace"))
        globs = meta.get("paths") or []
        if not isinstance(globs, list):
            continue
        for rel in rel_paths:
            if any(fnmatch.fnmatch(rel, str(g)) or fnmatch.fnmatch(rel, str(g).replace("**/", "")) for g in globs):
                matched.append(rfile.name)
                break
    return [f"AGS Rule Reminder: consult `.ags/rules/{r}` for edited paths." for r in _unseen(root, session, matched)]


def _collect_unseen_persona_hints(
    root: Path,
    rel_paths: list[str],
    engine: str | None = None,
    session: tuple[str, str] | None = None,
) -> list[str]:
    """Emit advisory-only `[AGS Persona]` lens hints once per session."""
    if not rel_paths or not (root / ".ags" / "roles").is_dir():
        return []
    from ags.roles import suggest_lenses_for_paths

    suggested = suggest_lenses_for_paths(root, rel_paths, engine=engine)
    if not suggested:
        return []

    new = _unseen(root, session, [f"persona:{entry['name']}" for entry in suggested])
    by_domain: dict[str, list[dict[str, Any]]] = {}
    for entry in suggested:
        key = f"persona:{entry['name']}"
        if key not in new:
            continue
        dom = str(entry.get("domain") or "domain")
        by_domain.setdefault(dom, []).append(entry)

    hints: list[str] = []
    for dom, entries in by_domain.items():
        lead = entries[0]["path"]
        if len(entries) == 1:
            hints.append(f"[AGS Persona] Editing {dom} -> apply lens {lead}")
        else:
            extras = ", ".join(Path(e["path"]).name for e in entries[1:])
            hints.append(f"[AGS Persona] Editing {dom} -> apply lens {lead} ({extras})")
    return hints


def hook_pre_edit(
    root: Path,
    tool_name: str,
    edits: list[tuple[str, str]],
    tool_input: dict[str, Any] | None = None,
    harness: str | None = None,
    scope: HookScope | None = None,
    defer_advisories: bool = False,
) -> HookOutcome:
    """Block `.ags/state/**` edits/deletes, gate Story Status: Complete, guard code_root, and validate syntax."""
    for raw_path, _proposed in edits:
        rel_chk = _rel_path_for_root(root, raw_path)
        rel_low = rel_chk.lower()
        if rel_low == ".ags/state" or rel_low.startswith(".ags/state/"):
            return HookOutcome(
                blocked=True,
                error_feedback=True,
                message=(
                    f"BLOCKED: Direct file-tool write or deletion of '{rel_chk}' under `.ags/state/` is prohibited. "
                    "Use AGS CLI commands (`verify`, `media check all`, `simulate`, `bridge probe`) to manage state."
                ),
            )
        if rel_low == ".ags/cli.py":
            return HookOutcome(
                blocked=True,
                error_feedback=True,
                message=(
                    f"BLOCKED: Direct file-tool write or deletion of '{rel_chk}' is prohibited. "
                    "Use `ags sync` or `ags init` to update `.ags/cli.py`."
                ),
            )

    gate_out = hook_story_gate(root, edits, tool_input=tool_input, pre_write=True)
    if gate_out.blocked:
        return gate_out

    cfg = resolve_config(root)
    rigor = cfg["values"].get("rigor") or "minimal"
    code_root = cfg["engine"].get("code_root")

    t_low = tool_name.lower()
    is_append = isinstance(tool_input, dict) and (
        tool_input.get("Append") is True or tool_input.get("append") is True
    )
    is_full_write = t_low in ("write", "write_file", "write_to_file") and not is_append
    errors: list[str] = []
    warnings: list[str] = []
    rel_list: list[str] = []
    persona_rels: list[str] = []

    checked_story_lock = False
    has_active_story = False

    for raw_path, proposed_text in edits:
        rel = _rel_path_for_root(root, raw_path)
        rel_list.append(rel)
        if proposed_text != _DELETED_FILE_SENTINEL:
            persona_rels.append(rel)

        if code_root and (rel == code_root or rel.startswith(f"{code_root}/")) and not _is_exempt_code_path(rel):
            if rigor in ("full", "standard"):
                if not checked_story_lock:
                    has_active_story = _has_active_story_or_hotfix(root, scope.story_id if scope else "")
                    checked_story_lock = True
                if not has_active_story:
                    if rigor == "full":
                        return HookOutcome(
                            blocked=True,
                            error_feedback=True,
                            message=(
                                f"BLOCKED by code_root guard (rigor=full): cannot edit '{rel}' without an active "
                                "`Status: In Progress` story under `production/` (Checkpoint #1) or `.ags/state/hotfix.lock`."
                            ),
                        )
                    warnings.append(f"ADVISORY: editing code_root ({rel}) without an In Progress story")

        if proposed_text in (_DELETED_FILE_SENTINEL, _DECLARED_PATH_SENTINEL):
            continue

        ext = Path(rel).suffix.lower()
        if ext not in _VALIDATED_EDIT_EXTS:
            continue

        disk_path = Path(raw_path) if Path(raw_path).is_absolute() else (root / rel)
        disk_text = ""
        if not is_full_write and disk_path.is_file():
            try:
                disk_text = disk_path.read_text(encoding="utf-8-sig", errors="replace")
            except OSError:
                disk_text = ""

        candidate_text: str | None = None
        if is_full_write:
            has_write_body = bool(proposed_text) or (
                isinstance(tool_input, dict)
                and any(k in tool_input for k in ("content", "Content", "CodeContent", "codeContent"))
            )
            if has_write_body:
                candidate_text = proposed_text
        else:
            merged = _simulate_patched_text(disk_text, proposed_text, tool_input)
            if merged is not None:
                candidate_text = merged
            elif proposed_text:
                if ext not in (".json", ".yaml", ".yml", ".toml"):
                    candidate_text = proposed_text
                elif ext == ".json" and proposed_text.lstrip().startswith(("{", "[")) and not disk_text:
                    candidate_text = proposed_text

        if candidate_text is not None:
            from ags.checks import validate_file_content

            file_errs, file_warns = validate_file_content(rel, candidate_text, root)
            errors.extend(file_errs)
            warnings.extend(file_warns)

    if errors:
        combined = "\n".join(errors + warnings)
        return HookOutcome(blocked=True, error_feedback=True, message=combined)

    if scope:
        claim = _writer_state(root, scope, "PreToolUse")
        if claim.blocked:
            return claim

    if harness in ("codex", "opencode"):
        non_story_rels = [r for r in rel_list if not _STORY_PATH_RE.search(r)]
        warnings.extend(_collect_unseen_rule_reminders(root, non_story_rels, scope.session if scope else None))

    # Antigravity PreToolUse allow.reason is not surfaced to the model; defer persona hints to PostToolUse stderr.
    if (
        not defer_advisories
        and (harness or "").lower() != "antigravity"
        and persona_rels
        and (root / ".ags" / "roles").is_dir()
    ):
        warnings.extend(
            _collect_unseen_persona_hints(
                root,
                persona_rels,
                engine=cfg["engine"].get("name"),
                session=scope.session if scope else None,
            )
        )

    msgs = [m for m in (gate_out.message, *warnings) if m]
    if msgs:
        return HookOutcome(message="\n".join(msgs))
    return HookOutcome()


def hook_post_edit(root: Path, edits: list[tuple[str, str]], session: tuple[str, str] | None = None) -> HookOutcome:
    """Run engine-aware static checks on edited files, warn on skill modifications, and emit deduped lens advisories."""
    warnings: list[str] = []
    errors: list[str] = []
    edited_rels: list[str] = []

    for raw_path, proposed in edits:
        rel = _rel_path_for_root(root, raw_path)
        if proposed != _DELETED_FILE_SENTINEL:
            edited_rels.append(rel)
        fpath = Path(raw_path) if Path(raw_path).is_absolute() else (root / rel)
        ext = Path(rel).suffix.lower()
        if fpath.is_file() and ext in _VALIDATED_EDIT_EXTS:
            from ags.checks import validate_file_content

            try:
                content = fpath.read_text(encoding="utf-8-sig", errors="replace")
            except OSError:
                content = ""
            file_errs, file_warns = validate_file_content(rel, content, root)
            errors.extend(file_errs)
            warnings.extend(file_warns)
        if re.search(r"(^|/)\.agents/skills/", rel):
            m = re.search(r"\.agents/skills/([^/]+)", rel)
            sname = m.group(1) if m else rel
            warnings.append(
                f"Skill modified ({sname}): run `python .ags/cli.py doctor` and ags-skill-ops checks."
            )

    if errors:
        combined = "\n".join(errors + warnings)
        return HookOutcome(blocked=True, error_feedback=True, message=combined)

    if edited_rels and (root / ".ags" / "roles").is_dir():
        cfg = resolve_config(root)
        warnings.extend(
            _collect_unseen_persona_hints(root, edited_rels, engine=cfg["engine"].get("name"), session=session)
        )

    if warnings:
        return HookOutcome(message="\n".join(warnings))
    return HookOutcome()


hook_post_tool_use = hook_post_edit


def _batch_mutates_tree_hash(root: Path, edits: list[tuple[str, str]]) -> bool:
    """Return True if any edit in `edits` modifies a file included in `compute_tree_hash`."""
    from ags.checks import _is_tree_excluded_path

    for raw_path, proposed_text in edits:
        rel = _rel_path_for_root(root, raw_path)
        if _is_tree_excluded_path(rel):
            continue
        disk_path = Path(raw_path) if Path(raw_path).is_absolute() else (root / rel)
        if proposed_text == _DELETED_FILE_SENTINEL:
            if disk_path.is_file():
                return True
            continue
        if not disk_path.is_file():
            return True
        try:
            if proposed_text != disk_path.read_text(encoding="utf-8-sig", errors="replace"):
                return True
        except OSError:
            return True
    return False


def _batch_mutates_media_hash(root: Path, edits: list[tuple[str, str]]) -> bool:
    """Return True if any edit in `edits` modifies a file covered by `compute_media_hash` (incl. evidence PNGs)."""
    from ags.media import is_media_hash_path

    for raw_path, proposed_text in edits:
        rel = _rel_path_for_root(root, raw_path)
        if not is_media_hash_path(rel):
            continue
        disk_path = Path(raw_path) if Path(raw_path).is_absolute() else (root / rel)
        if proposed_text == _DELETED_FILE_SENTINEL:
            if disk_path.is_file():
                return True
            continue
        if not disk_path.is_file():
            return True
        try:
            if proposed_text != disk_path.read_text(encoding="utf-8-sig", errors="replace"):
                return True
        except OSError:
            return True
    return False


def _clean_story_field(raw: str) -> str:
    val = raw.strip()
    while True:
        prev = val
        val = re.sub(r"\s*<!--.*?-->\s*$", "", val).strip()
        val = re.sub(r"\s*[*_`]*\([^()]*\)[*_`]*\s*$", "", val).strip()
        val = re.sub(r"\s+(?:\*{1,2}[^*]+\*{1,2}|_{1,2}[^_]+_{1,2})\s*$", "", val).strip()
        val = re.sub(r"\s*(?:[—–]|--+|\s+-\s+)[^()]*$", "", val).strip()
        if val == prev:
            break
    val = re.sub(r"^([^(]*?)\s*(?:[—–]|--+|\s+-\s+).*$", r"\1", val).strip()
    if "|" in val:
        return ""
    return re.sub(r"^[`*_\[\]\"'\s]+|[`*_\[\]\"'\s]+$", "", val).strip().lower()


def _extract_story_meta(text: str) -> tuple[str, str]:
    """Return `(story_type, handoff_class)` stripped of Markdown formatting."""
    def field(name: str) -> str:
        label = rf"{_FIELD_PREFIX}{name}(?:\*\*)?[ \t]*:(?:\*\*)?"
        # An empty field must not consume the next label as its value.
        next_label = rf"{_FIELD_PREFIX}\w[\w -]*(?:\*\*)?[ \t]*:"
        matches = re.findall(rf"{label}{_FIELD_WRAP}(?!{next_label})(.*)$", text, re.I | re.M)
        values = {_clean_story_field(raw) for raw in matches} - {""}
        if len(values) > 1:
            return "conflicting"
        if values:
            return values.pop()
        return "ambiguous" if matches else ""

    return field(r"(?:Story\s+)?Type"), field(r"Handoff\s+Class")


def _creative_branch(story_type: str, handoff_class: str) -> tuple[int, str, bool]:
    """Map `(story_type, handoff_class)` to deterministic `(rank, branch_id, also_audio_gate)`."""
    st = story_type.lower()
    hc = handoff_class.lower()
    if st in ("visual/feel", "visual", "ui") or hc == "player-facing":
        return 3, "visual_ui_player", st == "audio"
    if st == "asset":
        return 2, "asset", False
    if st == "audio":
        return 1, "audio", False
    return 0, "non_creative", False


def _visible_story_text(text: str) -> str:
    """Ignore commented instructions and fenced examples when reading decisions."""
    fence = ""
    visible = []
    lines = iter(text.splitlines())
    for line in lines:
        # Blockquote markers are presentation syntax, not part of story fields.
        while True:
            quoted = re.match(r"^[ \t]*>[ \t]?", line)
            if not quoted:
                break
            line = line[quoted.end():]
        stripped = line.strip()
        if fence:
            if stripped.startswith(fence) and not stripped.strip(fence[0]):
                fence = ""
        elif opening := re.match(r"`{3,}|~{3,}", stripped):
            fence = opening[0]
            visible.append("")  # A field cannot continue across a fenced block.
        else:
            while "<!--" in line:
                before, _, after = line.partition("<!--")
                if "-->" not in after:
                    after = next((part for part in lines if "-->" in part), "")
                line = before + after.partition("-->")[2]
            visible.append(line)
    return "\n".join(visible)


def _approved_handoff(root: Path, rel: str) -> str:
    """Read the latest Checkpoint #1 handoff for this story, ignoring other cards and notes."""
    try:
        text = (root / "production/session-state/active.md").read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return ""
    text = _visible_story_text(text).replace("**", "")
    for section in reversed(re.split(r"(?=^##[ \t]+)", text, flags=re.M)):
        if section.startswith("##") and not re.match(r"##\s+(?:Story )?Approval\b", section, re.I):
            continue
        cards = re.split(r"^[ \t]*(?:[-*] +)?Story(?: Path)?[ \t]*:", section, flags=re.I | re.M)
        for card in reversed(cards[1:]):
            path, _, fields = card.partition("\n")
            documented_path = re.split(r"\s+(?:[—–]|--)(?:\s+|$)", path, maxsplit=1)[0]
            documented_path = _norm_path(documented_path.strip(" \t`[]'\"")).removeprefix("./")
            if documented_path != rel:
                continue
            fields = re.split(r"^[ \t]*(?:---$|(?:[-*] +)?Pending decision:)", fields, 1, flags=re.I | re.M)[0]
            handoff = _extract_story_meta(fields)[1]
            if handoff:
                return handoff
    return ""


def _extract_evidence_and_notes(text: str) -> str:
    """Extract `## Test Evidence` and `## Completion Notes` sections."""
    in_sec = False
    collected: list[str] = []
    for line in text.splitlines():
        if re.match(r"^#{1,2}\s", line):
            in_sec = bool(re.fullmatch(r"##\s+(?:Test Evidence|Completion Notes)\s*", line, re.I))
            continue
        if in_sec:
            collected.append(line)
    return "\n".join(collected)


_REVIEW_LINE = re.compile(r"^[ \t]*(?:[-*] +)?(?:\*\*)?Story Review(?:\*\*)?[ \t]*:(.*)$", re.I | re.M)
_GATE_ROLES = {
    "VC-VISUAL-QA": "visual-critic", "LF-LOOKDEV-JUICE": "visual-critic",
    "AU-SOUND-BIBLE": "audio-director", "LP-CODE-REVIEW": "code-reviewer",
}
_DECISION_LABELS = (
    *tuple(_GATE_ROLES),
    "Verdict",
    "Review(?:er)?(?: Decision)?",
    r"Game[- ]maker(?: (?:Play|Acceptance|Decision))?",
    r"Accepted By Game[- ]Maker",
)
_DECISION_LABEL_RE = re.compile(
    rf"(?<!\w)[*_`]*(?P<label>{'|'.join(_DECISION_LABELS)})[*_`]*[ \t]*"
    r"[:—–-][ \t*_`\[\]]*",
    re.I,
)
_NEGATIVE_DECISION_VALUE = re.compile(
    r"\b(?:REJECT(?:ED)?|FAIL(?:ED)?|BLOCKED|CONCERNS|NOT[ _]+ASSESSED|"
    r"CHANGES[ _]+REQUIRED|PENDING|WAIT(?:ING)?|NO|FALSE|DECLINED|"
    r"NOT[ _]+(?:ACCEPTED|APPROVED|CONFIRMED|PLAYED|VERIFIED|YET)|"
    r"REQUEST[ _]+FIXES)\b",
    re.I,
)
_NO_CONFLICT_VALUE = re.compile(
    r"\bNO[ \t]+(?:CONCERNS|ISSUES|BLOCKERS|FINDINGS|CHANGES[ \t]+REQUIRED|"
    r"BLOCKING[ \t]+FINDINGS)\b[.!]?",
    re.I,
)


def _unformat_decision_value(value: str) -> str:
    """Remove Markdown wrappers while preserving meaningful underscores in tokens."""
    return re.sub(r"(?<!\w)[*_`\[]+|[*_`\]]+(?!\w)", "", value)


def _conflicting_decision(text: str, needs_play: bool) -> str | None:
    """Return first visible negative or contradictory decision in named review fields."""
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if _REVIEW_LINE.match(line):
            continue  # Validate the JSON as structured evidence, including verdict precedence.
        matches = list(_DECISION_LABEL_RE.finditer(line))
        for match_index, match in enumerate(matches):
            end = matches[match_index + 1].start() if match_index + 1 < len(matches) else len(line)
            value = line[match.end():end]
            if end == len(line) and not _unformat_decision_value(value).strip() and index + 1 < len(lines):
                # A wrapped value ends at the next named decision, even without indentation.
                value = _DECISION_LABEL_RE.split(lines[index + 1], maxsplit=1)[0]
            normalized = _unformat_decision_value(value)
            conflict = _NEGATIVE_DECISION_VALUE.search(_NO_CONFLICT_VALUE.sub("", normalized))
            label = match.group("label").casefold().replace("-", " ")
            required = label == "accepted by game maker" or (needs_play and label == "game maker play")
            if required and re.search(r"\bN/A\b", normalized, re.I):
                return "N/A"
            if conflict:
                return conflict.group(0)
    return None


def _evidence_object(text: str) -> dict[str, Any]:
    """Reject duplicate keys rather than letting the last verdict win."""
    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("duplicate evidence fields")
        return result

    data = json.loads(text, object_pairs_hook=unique)
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    return data


def _evidence_time(value: Any) -> _dt.datetime:
    if not isinstance(value, str) or len(value) != 20:
        raise ValueError("missing or invalid UTC timestamp")
    return _dt.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=_dt.timezone.utc)


def _participant_id(value: Any) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[\w][\w.@+-]*", value) or value.lower() in (
        "unknown", "none", "pending", "tbd", "todo", "placeholder",
    ):
        raise ValueError("missing or invalid participant id")
    return value.casefold()


def _validate_story_review(
    evidence: str, rel: str, receipt: dict[str, Any], media: dict[str, Any] | None,
    required: list[tuple[str, ...]], needs_play: bool,
) -> None:
    """One envelope binds every decision, including play, to the same story and run."""
    lines = _REVIEW_LINE.findall(evidence)
    if len(lines) != 1:
        raise ValueError("NOT ASSESSED — expected one `Story Review: {…}` in Test Evidence or Completion Notes")
    record = _evidence_object(lines[0])
    if type(record.get("schema_version")) is not int or record["schema_version"] != 1:
        raise ValueError("unsupported Story Review schema_version")
    if record.keys() - {"schema_version", "story_id", "run_id", "tree_hash", "author_id", "evidence_hash", "reviews", "game_maker_acceptance"}:
        raise ValueError("unknown Story Review field")
    run_id = receipt.get("run_id", receipt["timestamp"])
    if not isinstance(run_id, str) or not run_id.strip() or record.get("run_id") != run_id or record.get("story_id") != rel:
        raise ValueError("Story Review story_id or run_id mismatch")
    earliest = _evidence_time(receipt["timestamp"])
    if media is not None:
        if media.get("run_id", run_id) != run_id or media.get("story_id", rel) != rel:
            raise ValueError("media receipt story_id or run_id mismatch")
        earliest = max(earliest, _evidence_time(media.get("generated_at")))
    expected_hash = media["media_hash"] if media is not None else receipt["tree_hash"]
    if record.get("tree_hash") != receipt["tree_hash"] or record.get("evidence_hash") != expected_hash:
        raise ValueError("stale Story Review tree_hash or evidence_hash")

    author = _participant_id(record.get("author_id"))
    reviews = record.get("reviews")
    if not isinstance(reviews, list) or not reviews or not all(isinstance(r, dict) for r in reviews):
        raise ValueError("NOT ASSESSED — missing independent review")
    verdicts = [r.get("verdict") for r in reviews]
    for verdict in ("REJECT", "FAIL", "BLOCKED", "CONCERNS", "NOT ASSESSED"):
        if verdict in verdicts:
            raise ValueError(f"review verdict is {verdict}")
    if any(v != "APPROVE" for v in verdicts):
        raise ValueError("NOT ASSESSED — missing or invalid review verdict")

    gates: set[str] = set()
    reviewers: set[str] = set()
    now = _dt.datetime.now(_dt.timezone.utc)
    last_review = earliest
    for review in reviews:
        if review.keys() != {"gate_id", "reviewer_id", "reviewer_role", "independent", "verdict", "timestamp"}:
            raise ValueError("missing or unknown reviewer fields")
        gate = review["gate_id"]
        if not isinstance(gate, str) or not any(gate in group for group in required) or gate in gates:
            raise ValueError("unexpected or duplicate review gate_id")
        reviewer = _participant_id(review["reviewer_id"])
        if review["reviewer_role"] != _GATE_ROLES[gate] or review["independent"] is not True or reviewer == author:
            raise ValueError(f"{gate} requires an independent {_GATE_ROLES[gate]} reviewer")
        reviewed = _evidence_time(review["timestamp"])
        if not earliest <= reviewed <= now:
            raise ValueError("stale or future review timestamp")
        last_review = max(last_review, reviewed)
        gates.add(gate)
        reviewers.add(reviewer)
    for group in required:
        if gates.isdisjoint(group):
            raise ValueError("missing approval for " + " or ".join(group))

    if needs_play:
        play = record.get("game_maker_acceptance")
        if (not isinstance(play, dict) or play.keys() != {"game_maker_id", "human", "played", "accepted", "timestamp"}
                or not all(play[field] is True for field in ("human", "played", "accepted"))
                or _participant_id(play["game_maker_id"]) in reviewers | {author}
                or not last_review <= _evidence_time(play["timestamp"]) <= now):
            raise ValueError("NOT ASSESSED — separate human game-maker play and acceptance required after review")
    else:
        if "game_maker_acceptance" in record:
            raise ValueError("Technical handoff must omit game_maker_acceptance")
        acceptance = re.findall(
            rf"{_FIELD_PREFIX}[*_`]*Accepted By Game[- ]Maker[*_`]*[ \t]*:[*_`]*{_FIELD_WRAP}(.*)$",
            evidence, re.I | re.M,
        )
        value = _unformat_decision_value(acceptance[0]).strip() if len(acceptance) == 1 else ""
        if value.removesuffix(".").casefold() not in ("yes", "accept", "accepted", "true"):
            raise ValueError("NOT ASSESSED — explicit affirmative Accepted By Game Maker required for Technical handoff")


def _find_matching_evidence_pngs(
    root: Path,
    story_rel: str,
    effective_text: str,
    recorded_pngs: list[str],
    require_viewport: bool,
) -> list[str]:
    slug = Path(story_rel).stem.lower()
    short_slug = slug[6:] if slug.startswith("story-") else slug
    cited = {m.group(0).replace("\\", "/").lower() for m in re.finditer(r"production/qa/evidence/[A-Za-z0-9_./-]+\.png", effective_text, re.I)}
    valid: list[str] = []
    for raw_rel in recorded_pngs:
        rel_p = str(raw_rel).replace("\\", "/")
        low_p = rel_p.lower()
        if not low_p.startswith("production/qa/evidence/") or ".." in rel_p.split("/") or not low_p.endswith(".png"):
            continue
        if require_viewport and (low_p.endswith("_contact.png") or low_p.endswith("_turntable.png")):
            continue
        in_slug_dir = (
            low_p.startswith(f"production/qa/evidence/{slug}/")
            or (short_slug and low_p.startswith(f"production/qa/evidence/{short_slug}/"))
        )
        if not in_slug_dir and low_p not in cited:
            continue
        fpath = root / rel_p
        if not fpath.is_file():
            continue
        from ags.media import read_png_dimensions

        dims = read_png_dimensions(fpath)
        if dims is None:
            continue
        is_contact_or_turntable = low_p.endswith("_contact.png") or low_p.endswith("_turntable.png")
        min_w, min_h = (320, 180) if require_viewport else ((32, 32) if is_contact_or_turntable else (128, 128))
        if dims[0] >= min_w and dims[1] >= min_h:
            valid.append(rel_p)
    return valid


def _story_media(
    root: Path, rel: str, evidence: str, branch: str, audio: bool, can_waive: bool,
) -> tuple[dict[str, Any], list[tuple[str, ...]], str]:
    """Check current project evidence before choosing the applicable review gates."""
    data = _evidence_object((root / ".ags/state/media-receipt.json").read_text(encoding="utf-8"))
    verdict = data.get("verdict")
    if verdict not in ("PASS", "WARN", "NOT_ASSESSED"):
        raise ValueError(f"non-waivable media-receipt.json verdict is {verdict}")
    if data.get("scope") != "project" or type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        raise ValueError("media-receipt.json must be a project receipt from `media check all`")
    if data.get("invalidated") or data.get("media_hash_after", data.get("media_hash")) != data.get("media_hash"):
        raise ValueError("media-receipt.json was invalidated during scan")
    from ags._media_codecs import media_verdict
    from ags.media import compute_media_hash

    if data.get("media_hash") != compute_media_hash(root):
        raise ValueError("media-receipt.json media_hash is stale")
    checks = data.get("checks")
    if (not isinstance(checks, list)
            or any(not isinstance(c, dict) or c.get("status") not in ("PASS", "WARN", "NOT_ASSESSED") for c in checks)
            or media_verdict(checks) != verdict):
        raise ValueError("missing or contradictory media checks")

    required: list[tuple[str, ...]] = []
    waived = ""
    if branch != "audio":
        viewport = branch == "visual_ui_player"
        key = "viewport_pngs" if viewport else "evidence_pngs"
        pngs = data.get(key)
        if not isinstance(pngs, list) or not all(isinstance(p, str) for p in pngs):
            raise ValueError(f"invalid {key} in media-receipt.json")
        matches = _find_matching_evidence_pngs(root, rel, evidence, pngs, require_viewport=viewport)
        if matches:
            if not any(c.get("target") in matches and c.get("status") in ("PASS", "WARN") for c in checks):
                raise ValueError("no passing media check for recorded PNG")
            required.append(("VC-VISUAL-QA", "LF-LOOKDEV-JUICE") if viewport else ("VC-VISUAL-QA",))
        elif can_waive and _has_rationale(evidence, "WAIVED_VISUAL") and (viewport or not checks):
            waived = "NOT_ASSESSED — zero media" if not checks else "missing viewport screenshot"
            required.append(("LP-CODE-REVIEW",))
        else:
            raise ValueError(f"missing valid story PNG in {key} ({verdict})")
    if audio:
        if not any(c.get("kind") == "audio" and c.get("status") in ("PASS", "WARN") for c in checks):
            raise ValueError("AU-SOUND-BIBLE requires a PASS/WARN audio check in media-receipt.json")
        required.append(("AU-SOUND-BIBLE",))
    return data, required, waived


def hook_story_gate(
    root: Path,
    edits: list[tuple[str, str]],
    tool_input: dict[str, Any] | None = None,
    pre_write: bool | None = None,
) -> HookOutcome:
    """Validate proposals before writes and saved stories for path-only calls or post-write events."""
    if pre_write is None:
        pre_write = (
            any(text for _, text in edits if text != _DECLARED_PATH_SENTINEL)
            or bool(_EDIT_PAYLOAD_KEYS.intersection(tool_input or {}))
        )
    cfg = resolve_config(root)
    strict_tier = cfg["values"].get("rigor") == "full" or cfg["testing_strict"].get("logic") == "true"
    strict_visual = bool((cfg.get("creative") or {}).get("strict_visual_gate_effective"))
    notes: list[str] = []
    batch_dirties_hash = _batch_mutates_tree_hash(root, edits) if (pre_write and len(edits) > 1) else False
    batch_dirties_media = _batch_mutates_media_hash(root, edits) if (pre_write and len(edits) > 1) else False

    for raw_path, proposed_text in edits:
        if proposed_text == _DELETED_FILE_SENTINEL or (pre_write and proposed_text == _DECLARED_PATH_SENTINEL):
            continue
        rel = _rel_path_for_root(root, raw_path)
        story_path = _STORY_PATH_RE.search(rel)
        if not story_path and not re.fullmatch(r"production/epics/[^/]+\.md", rel, re.I):
            continue

        disk_path = Path(raw_path) if Path(raw_path).is_absolute() else (root / rel)
        try:
            approved_handoff = _approved_handoff(root, rel)
            if not story_path and not approved_handoff:
                continue
            disk_text = disk_path.read_text(encoding="utf-8-sig")
        except FileNotFoundError:
            if not pre_write:
                visible = _visible_story_text(proposed_text)
                if _STATUS_COMPLETE_RE.search(visible) or re.search(r"^[ \t`*]*Complete[ \t`*]*$", visible, re.I | re.M):
                    return HookOutcome(blocked=True, error_feedback=True, message=f"BLOCKED by story_gate: missing saved story {rel}")
            disk_text = ""
        except (OSError, UnicodeError) as exc:
            return HookOutcome(blocked=True, error_feedback=True, message=f"BLOCKED by story_gate: cannot read {rel} ({exc})")
        effective_text = disk_text
        if pre_write:
            merged = _simulate_patched_text(disk_text, proposed_text, tool_input) if disk_text else None
            effective_text = merged if merged is not None else proposed_text
        effective_text = _visible_story_text(effective_text)
        if not _STATUS_COMPLETE_RE.search(effective_text):
            continue

        meta = _extract_story_meta(effective_text)
        disk_meta = _extract_story_meta(_visible_story_text(disk_text)) if pre_write else meta
        # Anti-downgrade: enforce stricter of (disk_text, effective_text) when transitioning to Complete
        rank, branch_id, _ = max(_creative_branch(*disk_meta), _creative_branch(*meta))
        needs_play = any(hc in ("player-facing", "mixed") for _, hc in (disk_meta, meta))
        needs_media = strict_visual and rank > 0
        evidence = _extract_evidence_and_notes(effective_text)
        # Schema 3 stories use classified reviews; schema 1/2 retain status-only compatibility.
        legacy = (not any(disk_meta + meta) and not _REVIEW_LINE.search(effective_text)
                  and cfg["schema_version"] < 3)

        # 1) Mandatory engineering receipt.json verification (never waivable by WAIVED_VISUAL)
        receipt_path = root / ".ags" / "state" / "receipt.json"
        try:
            if approved_handoff and approved_handoff != meta[1]:
                raise ValueError(f"NOT ASSESSED — story approval drift: approved Handoff Class is {approved_handoff}")
            if pre_write and "conflicting" in disk_meta:
                raise ValueError("NOT ASSESSED — conflicting Type or Handoff Class in saved story")
            if batch_dirties_hash or (needs_media and batch_dirties_media):
                raise ValueError("same tool call modifies verified inputs. Write changes first and refresh receipts")
            conflict = _conflicting_decision(effective_text, needs_play)
            if conflict:
                raise ValueError(f"conflicting decision: {conflict}")
            if not receipt_path.is_file():
                if legacy and _has_rationale(effective_text, "NOT VERIFIED"):
                    notes.append(f"Story gate: {rel} explicitly NOT VERIFIED (no receipt.json).")
                    continue
                raise ValueError("missing receipt.json. Run `python .ags/cli.py verify`")
            receipt = _evidence_object(receipt_path.read_text(encoding="utf-8"))
            if receipt.get("verdict") != "PASS":
                raise ValueError(f"receipt verdict is {receipt.get('verdict')}")
            if receipt.get("story_id", rel) != rel:
                raise ValueError("verification receipt story_id mismatch")
            if type(receipt.get("schema_version")) is not int or receipt["schema_version"] != 2:
                raise ValueError("unsupported verification receipt schema. Run `python .ags/cli.py verify`")
            from ags.checks import _verification_capabilities, compute_tree_hash

            if (receipt.get("invalidated") or receipt.get("errors") or receipt.get("tree_hash") != compute_tree_hash(root)
                    or receipt.get("tree_hash_after", receipt["tree_hash"]) != receipt["tree_hash"]):
                raise ValueError("receipt tree_hash is stale or invalidated. Run `python .ags/cli.py verify`")
            checks = receipt.get("checks")
            if (not isinstance(checks, list) or not checks
                    or any(not isinstance(c, dict) or not isinstance(c.get("name"), str) or c.get("errors")
                           or c.get("status") not in ("PASS", "WARN", "SKIPPED") for c in checks)):
                raise ValueError("missing or contradictory verification checks")
            capabilities = _verification_capabilities(checks)
            if receipt.get("capabilities", capabilities) != capabilities:
                raise ValueError("verification capabilities contradict the recorded checks")
            tier = receipt.get("verification_tier")
            full = any(capabilities.get(key) == "PASS" for key in ("tests", "compilation"))
            if tier != ("FULL" if full else "STATIC_ONLY"):
                raise ValueError("missing or contradictory receipt verification_tier")
            static_gap = strict_tier and tier == "STATIC_ONLY"
            if static_gap:
                if not _has_rationale(effective_text if legacy else evidence, "NOT VERIFIED", "STATIC_ONLY"):
                    raise ValueError("receipt is STATIC_ONLY. Run commands.test or document `STATIC_ONLY: <reason>`")
                notes.append(f"Story gate: {rel} explicitly STATIC_ONLY / NOT VERIFIED.")
            if legacy:
                continue
            if meta[0] not in ("logic", "integration", "config/data", "visual/feel", "visual", "ui", "audio", "asset"):
                raise ValueError("NOT ASSESSED — missing or conflicting Type")
            if meta[1] not in ("technical", "player-facing", "mixed"):
                raise ValueError("NOT ASSESSED — missing or conflicting Handoff Class")
            if not receipt.get("timestamp"):
                raise ValueError("missing receipt timestamp")
            if len(_REVIEW_LINE.findall(effective_text)) > 1 or _STATUS_IN_PROGRESS_RE.search(effective_text):
                raise ValueError("duplicate Story Review or conflicting story status")

            # 2) Deterministic 4-branch Creative Visual/Media Gate (when strict_visual_gate is active)
            media = None
            required = [("LP-CODE-REVIEW",)]
            if needs_media:
                audio = "audio" in (disk_meta[0], meta[0])
                media, required, waived = _story_media(root, rel, evidence, branch_id, audio, not static_gap)
                if waived:
                    notes.append(f"Story gate: {rel} explicitly WAIVED_VISUAL ({waived}).")
            _validate_story_review(evidence, rel, receipt, media, required, needs_play)
        except (OSError, ValueError, RecursionError) as exc:
            return HookOutcome(
                blocked=True, error_feedback=True,
                message=f"BLOCKED by story_gate (branch={branch_id}): cannot mark {rel} as Status: Complete ({exc}).",
            )

    return HookOutcome(message="\n".join(notes))


def _archive_active_state(log_dir: Path, state_path: Path) -> None:
    """Append active.md to session-log.md only when its content hash changed."""
    if not state_path.is_file():
        return
    log_dir.mkdir(parents=True, exist_ok=True)
    stamp = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    data = state_path.read_bytes()
    state_hash = hashlib.sha256(data).hexdigest()
    hash_file = log_dir / ".active-state.hash"
    prev_hash = hash_file.read_text(encoding="utf-8").strip() if hash_file.is_file() else ""
    if state_hash != prev_hash:
        with (log_dir / "session-log.md").open("a", encoding="utf-8") as fh:
            fh.write(f"## Archived Session State: {stamp}\n")
            fh.write(data.decode("utf-8-sig", errors="replace"))
            fh.write("\n---\n\n")
        hash_file.write_text(state_hash + "\n", encoding="utf-8")


def _render_compact_summary(state_path: Path) -> str:
    lines = ["=== SESSION STATE BEFORE COMPACTION ==="]
    if state_path.is_file():
        status_lines, cp_lines, _ = _extract_checkpoint_lines(state_path)
        lines.append("## Active Session State — checkpoint from production/session-state/active.md")
        lines.extend(status_lines)
        if cp_lines:
            lines.extend(cp_lines)
        else:
            lines.append("(no CHECKPOINT block — read production/session-state/active.md)")
    else:
        lines.append("No active session state at production/session-state/active.md")
    return "\n".join(lines)


def hook_checkpoint_sync(root: Path, event_name: str, payload: dict[str, Any], scope: HookScope | None = None) -> HookOutcome:
    """Handle PreCompact, PostCompact, Stop, and checkpoint_sync."""
    ev = event_name.lower()
    if ev == "checkpoint_sync":
        inner = str(payload.get("hook_event_name") or payload.get("hookEventName") or "").lower()
        if inner in ("precompact", "pre_compact", "postcompact", "post_compact", "stop"):
            ev = inner

    if scope and ev == "stop" and not payload.get("interrupted"):
        release = _writer_state(root, scope, "Stop")
        if release.blocked:
            return release
    if not session_state_enabled(root):
        return HookOutcome()

    log_dir = root / "production" / "session-logs"
    state_path = root / "production" / "session-state" / "active.md"

    resume = _writer_state(root, scope, "SessionStart").message if scope and ev != "stop" else ""
    if ev in ("precompact", "pre_compact"):
        summary = _render_compact_summary(state_path)
        log_dir.mkdir(parents=True, exist_ok=True)
        stamp = _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with (log_dir / "compaction-log.txt").open("a", encoding="utf-8") as fh:
            fh.write(f"Context compaction occurred at {stamp}.\n")
        return HookOutcome(message="\n".join(filter(None, (summary, resume))))

    if ev in ("postcompact", "post_compact"):
        summary = ""
        if state_path.is_file():
            total = len(state_path.read_text(encoding="utf-8-sig", errors="replace").splitlines())
            summary = f"Context restored. Read production/session-state/active.md ({total} lines) to resume."
        return HookOutcome(message="\n".join(filter(None, (summary, resume))))

    _archive_active_state(log_dir, state_path)
    if ev == "checkpoint_sync":
        return HookOutcome(message="\n".join(filter(None, (_render_compact_summary(state_path), resume))))
    return HookOutcome()


def _extract_prompt_and_paths(payload: dict[str, Any]) -> tuple[str, list[str]]:
    """Extract user prompt text and optional workspace paths from UserPromptSubmit hook payloads."""
    prompt = ""
    for key in ("prompt", "user_prompt", "userPrompt", "message", "text", "input"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            prompt = val.strip()
            break
        if isinstance(val, dict):
            for inner in ("prompt", "text", "content"):
                iv = val.get(inner)
                if isinstance(iv, str) and iv.strip():
                    prompt = iv.strip()
                    break
            if not prompt and isinstance(val.get("parts"), list):
                joined = "\n".join(
                    str(p.get("text") or "").strip()
                    for p in val["parts"]
                    if isinstance(p, dict) and isinstance(p.get("text"), str) and p.get("text").strip()
                ).strip()
                if joined:
                    prompt = joined
            if prompt:
                break
    if not prompt and isinstance(payload.get("parts"), list):
        prompt = "\n".join(
            str(p.get("text") or "").strip()
            for p in payload["parts"]
            if isinstance(p, dict) and isinstance(p.get("text"), str) and p.get("text").strip()
        ).strip()

    paths: list[str] = []
    path_sources: list[dict[str, Any]] = [payload]
    if isinstance(payload.get("prompt"), dict):
        path_sources.append(payload["prompt"])
    for src in path_sources:
        for pkey in ("paths", "files", "mentioned_paths", "mentionedPaths"):
            pval = src.get(pkey)
            if isinstance(pval, list):
                for item in pval:
                    if isinstance(item, str) and item.strip():
                        paths.append(item.strip())
                    elif isinstance(item, dict):
                        for ik in ("uri", "path", "filePath", "file_path"):
                            iv = item.get(ik)
                            if isinstance(iv, str) and iv.strip():
                                paths.append(iv.strip())
                                break
    return prompt, paths


def hook_user_prompt_submit(
    root: Path,
    prompt: str,
    paths: list[str] | None = None,
    scope: HookScope | None = None,
) -> HookOutcome:
    """Run lightweight bilingual route_request and emit a 1-2 line [AGS Route] hint on medium/high confidence."""
    if not str(prompt or "").strip() and not paths:
        return HookOutcome(scope=scope)
    from ags.roles import route_request

    routed = route_request(prompt, paths=paths, root=root, include_brief=False)
    if not routed.get("matched") or routed.get("confidence") not in ("high", "medium") or not routed.get("skill"):
        return HookOutcome(scope=scope)

    skill = routed["skill"]
    mode_s = f"/{routed['mode']}" if routed.get("mode") else ""
    dom_s = f" [{routed['domain']}]" if routed.get("domain") else ""
    roles_info = routed.get("roles") or {}
    prim = [r["name"] for r in (roles_info.get("primary") or [])] or [
        p["role"] for p in (routed.get("subagent_plan") or []) if p.get("kind") == "primary"
    ]
    lenses = (routed.get("lenses") or [])[:3]
    eng = (routed.get("engine_role") or [])[:2]
    meta_parts = [
        f"roles={','.join(prim)}" if prim else "",
        f"lenses={','.join(lenses)}" if lenses else "",
        f"engine={','.join(eng)}" if eng else "",
    ]
    meta_s = " | ".join(p for p in meta_parts if p)
    line1 = (
        f"[AGS Route] {skill}{mode_s}{dom_s} ({routed['confidence']}) | {meta_s}"
        if meta_s
        else f"[AGS Route] {skill}{mode_s}{dom_s} ({routed['confidence']})"
    )
    next_cmd = str(routed.get("next_command") or f"python .ags/cli.py preflight {skill}").strip()
    if "--brief" not in next_cmd.split():
        next_cmd = f"{next_cmd} --brief"
    brief_arg = (
        f" --mode {routed['mode']}"
        if routed.get("mode")
        else (f" --target {routed['domain']}" if routed.get("domain") else "")
    )
    line2 = f"Next: `{next_cmd}` | `python .ags/cli.py brief {skill}{brief_arg}`"
    return HookOutcome(message=f"{line1}\n{line2}", scope=scope)


# ---------------------------------------------------------------------------
# Dispatcher & Harness Formatter
# ---------------------------------------------------------------------------

def _canonical_event_name(event: str) -> str:
    mapping = {
        "session_start": "SessionStart",
        "sessionstart": "SessionStart",
        "userpromptsubmit": "UserPromptSubmit",
        "user_prompt_submit": "UserPromptSubmit",
        "prompt_submit": "UserPromptSubmit",
        "pre_command": "PreToolUse",
        "pretooluse": "PreToolUse",
        "post_edit": "PostToolUse",
        "posttooluse": "PostToolUse",
        "story_gate": "story_gate",
        "checkpoint_sync": "Stop",
        "precompact": "PreCompact",
        "postcompact": "PostCompact",
        "stop": "Stop",
    }
    return mapping.get(event.lower(), event)


def _resolve_hook_project_root(cwd_hint: str | None, explicit_root: Path | None) -> Path:
    if explicit_root is not None:
        return find_project_root(explicit_root)
    base = find_project_root(cwd_hint)
    if (base / "project.yaml").is_file():
        return base
    start = Path(cwd_hint).resolve() if cwd_hint else Path.cwd().resolve()
    for anc in start.parents:
        if (anc / "project.yaml").is_file() and (anc / ".ags").is_dir():
            return anc
    return base


def _is_edit_tool_call(
    t_low: str,
    edits: list[tuple[str, str]],
    cmds: list[str],
    tool_input: dict[str, Any] | None = None,
    declared: bool = False,
) -> bool:
    """Return True when tool call represents a file-edit invocation rather than a read-only native/MCP query."""
    is_edit_tool = (
        t_low in _EDIT_TOOL_NAMES
        or t_low.endswith("apply_edits")
        or any(t_low.endswith(f"_{n}") for n in _EDIT_TOOL_NAMES)
    )
    if is_edit_tool:
        return True
    if not edits and not declared:
        return False
    is_readonly = (
        t_low in _READONLY_TOOL_NAMES
        or any(t_low.endswith(f"_{n}") for n in _READONLY_TOOL_NAMES)
    )
    has_edit_payload = isinstance(tool_input, dict) and (
        any(k in tool_input for k in _EDIT_PAYLOAD_KEYS)
        or any(isinstance(tool_input.get(k), str) and tool_input[k].strip() for k in _MOVE_PAYLOAD_KEYS)
    )
    if (has_edit_payload or declared) and not is_readonly:
        return True
    if cmds or is_readonly or t_low.startswith("mcp_") or t_low in ("call_mcp_tool", "mcp_call_tool"):
        return False
    return not t_low


def _hook_id(name: str, *sources: dict[str, Any]) -> str:
    for source in sources:
        for suffix in ("_id", "Id", "ID"):
            value = source.get(name + suffix)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return ""


def evaluate_hook(harness: str, event: str, payload: dict[str, Any], root: Path | None = None) -> tuple[HookOutcome, str]:
    """Run the unified hook logic for `(harness, event)` and return `(HookOutcome, canonical_event)`."""
    cwd_hint = _extract_cwd(payload)
    proj_root = _resolve_hook_project_root(cwd_hint, root)
    canon_event = _canonical_event_name(event)

    # Graceful no-op outside a game project
    if not (proj_root / "project.yaml").is_file():
        return HookOutcome(noop=True), canon_event

    ev_low = event.lower()
    raw_name, raw_input = _extract_tool_and_input(payload)
    tool_name, tool_input = _unwrap_mcp_meta_call(raw_name, raw_input)
    t_low = tool_name.lower()
    call = payload.get("toolCall")
    sources = [payload, call, raw_input] if isinstance(call, dict) else [payload, raw_input]
    if tool_input is not raw_input:
        sources.append(tool_input)
    ids = tuple(_hook_id(name, *sources) for name in ("session", "task", "story"))
    edits = []
    cmds = []
    has_edits = False
    declared = [p for src in sources for key in ("edited_paths", "editedPaths", "edit_paths", "editPaths")
                if isinstance(src.get(key), list) for p in src[key] if isinstance(p, str) and p.strip()]
    if canon_event in ("PreToolUse", "PostToolUse", "story_gate"):
        edits = _extract_edits(tool_input, root=proj_root if canon_event != "PostToolUse" else None)
        cmds = _extract_commands(tool_input, tool_name=t_low)
        has_edits = canon_event == "story_gate" or _is_edit_tool_call(t_low, edits, cmds, tool_input, bool(declared))
        if not has_edits:
            edits = []
            declared = []
    scope = None
    if any(ids) or declared:
        paths = dict.fromkeys(_rel_path_for_root(proj_root, p) for p, _ in edits)
        for path in declared:
            rel = _rel_path_for_root(proj_root, path)
            if rel not in paths:
                paths[rel] = None
                edits.append((rel, _DECLARED_PATH_SENTINEL))
        scope = HookScope(harness.lower(), *ids, tuple(paths))
    # The OpenCode plugin can only display advisories in the tool result.
    defer_rules = harness.lower() == "opencode" and payload.get("deferRules") is True

    if ev_low in ("session_start", "sessionstart"):
        return hook_session_start(proj_root, scope), canon_event

    if canon_event == "UserPromptSubmit":
        prompt_text, prompt_paths = _extract_prompt_and_paths(payload)
        return hook_user_prompt_submit(proj_root, prompt_text, paths=prompt_paths, scope=scope), canon_event

    if ev_low == "story_gate":
        result = hook_story_gate(proj_root, edits, tool_input=tool_input)
        result.scope = scope
        return result, canon_event

    if ev_low in ("pre_command", "pretooluse"):
        cmd_outs = [hook_pre_command(proj_root, c) for c in cmds]
        blocked_cmd = next((co for co in cmd_outs if co.blocked), None)
        edit_out = (
            hook_pre_edit(proj_root, tool_name, edits, tool_input=tool_input,
                          harness=None if defer_rules else harness.lower(), scope=scope,
                          defer_advisories=defer_rules)
            if has_edits and not (scope and blocked_cmd)
            else HookOutcome()
        )
        if edit_out.blocked or blocked_cmd is not None:
            msgs = [m for m in (edit_out.message, *(co.message for co in cmd_outs if co.blocked)) if m]
            return HookOutcome(
                blocked=True,
                error_feedback=edit_out.error_feedback or (blocked_cmd.error_feedback if blocked_cmd else False),
                message="\n".join(msgs),
                scope=scope,
            ), canon_event
        msgs = [m for m in (edit_out.message, *(co.message for co in cmd_outs)) if m]
        return HookOutcome(message="\n".join(msgs), scope=scope), canon_event

    if ev_low in ("post_edit", "posttooluse"):
        if not has_edits:
            return HookOutcome(scope=scope), canon_event
        edit_out = hook_post_edit(proj_root, edits, session=scope.session if scope else None)
        gate_out = hook_story_gate(proj_root, edits, pre_write=False)
        if gate_out.blocked:
            msgs = [m for m in (gate_out.message, edit_out.message) if m]
            return HookOutcome(blocked=True, error_feedback=True, message="\n".join(msgs), scope=scope), canon_event
        if edit_out.blocked:
            edit_out.scope = scope
            return edit_out, canon_event
        msgs = [m for m in (edit_out.message, gate_out.message) if m]
        if defer_rules:
            edited_rels = scope.edited_paths if scope else tuple(dict.fromkeys(_rel_path_for_root(proj_root, p) for p, _ in edits))
            rels = [p for p in edited_rels if not _STORY_PATH_RE.search(p)]
            msgs.extend(_collect_unseen_rule_reminders(proj_root, rels, scope.session if scope else None))
        return HookOutcome(message="\n".join(msgs), scope=scope), canon_event

    if ev_low in ("checkpoint_sync", "precompact", "postcompact", "stop"):
        result = hook_checkpoint_sync(proj_root, event, payload, scope)
        result.scope = scope
        return result, canon_event

    return HookOutcome(noop=True), canon_event


def format_hook_response(harness: str, event: str, outcome: HookOutcome) -> tuple[int, str, str]:
    """Translate HookOutcome into `(exit_code, stdout, stderr)` for a specific harness."""
    h = harness.lower()
    canon_event = _canonical_event_name(event)

    if outcome.noop:
        if h == "antigravity":
            if canon_event == "PreToolUse":
                return 0, json.dumps({"decision": "allow"}), ""
            if canon_event == "Stop":
                return 0, json.dumps({"decision": ""}), ""
            return 0, json.dumps({}), ""
        if h == "opencode":
            return 0, json.dumps({"allow": True, "noop": True}), ""
        return 0, "", ""

    if h == "claude":
        if outcome.blocked or outcome.error_feedback:
            return 2, "", (outcome.message + "\n" if outcome.message else "")
        if outcome.message:
            if canon_event in ("PreToolUse", "PostToolUse", "UserPromptSubmit"):
                body = {
                    "hookSpecificOutput": {
                        "hookEventName": canon_event,
                        "additionalContext": outcome.message,
                    }
                }
                return 0, json.dumps(body), ""
            return 0, outcome.message + "\n", ""
        return 0, "", ""

    if h == "codex":
        if outcome.blocked:
            if canon_event == "PreToolUse":
                body = {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": "deny",
                        "permissionDecisionReason": outcome.message or "AGS hook blocked this tool call.",
                    }
                }
            elif canon_event == "PostToolUse":
                body = {
                    "decision": "block",
                    "reason": outcome.message or "AGS hook blocked this action.",
                    "hookSpecificOutput": {
                        "hookEventName": "PostToolUse",
                        "additionalContext": outcome.message or "AGS hook blocked this action.",
                    },
                }
            else:
                # Stop / PreCompact / PostCompact schemas forbid hookSpecificOutput (additionalProperties: false)
                body = {
                    "decision": "block",
                    "reason": outcome.message or "AGS hook blocked this action.",
                }
            return 0, json.dumps(body), ""
        if outcome.message:
            if canon_event in ("SessionStart", "PreToolUse", "PostToolUse", "UserPromptSubmit"):
                body = {
                    "hookSpecificOutput": {
                        "hookEventName": canon_event,
                        "additionalContext": outcome.message,
                    }
                }
            else:
                body = {"systemMessage": outcome.message}
            return 0, json.dumps(body), ""
        return 0, "", ""

    if h == "antigravity":
        if canon_event in ("SessionStart", "UserPromptSubmit"):
            if outcome.message:
                body = {"injectSteps": [{"systemMessage": {"systemMessage": outcome.message}}]}
                return 0, json.dumps(body), ""
            return 0, json.dumps({}), ""
        if canon_event == "PreToolUse":
            if outcome.blocked:
                return 0, json.dumps({"decision": "deny", "reason": outcome.message}), ""
            if outcome.message:
                return 0, json.dumps({"decision": "allow", "reason": outcome.message}), ""
            return 0, json.dumps({"decision": "allow"}), ""
        if canon_event == "Stop":
            if outcome.blocked:
                return 0, json.dumps({"decision": "continue", "reason": outcome.message}), ""
            return 0, json.dumps({"decision": ""}), ""
        # PostToolUse / PreCompact / PostCompact / story_gate (Antigravity PostToolUse stdout schema is {}; emit diagnostics on stderr)
        err_out = (outcome.message + "\n") if (outcome.blocked or outcome.message) else ""
        return 0, json.dumps({}), err_out

    if h == "opencode":
        body = {
            "allow": not outcome.blocked,
            "blocked": outcome.blocked,
            "reason": outcome.message if outcome.blocked else "",
            "additionalContext": outcome.message if not outcome.blocked else "",
        }
        return 0, json.dumps(body), ""

    return 0, outcome.message + "\n" if outcome.message else "", ""


def run_hook_cli(harness: str, event: str, stdin_text: str | None = None, root: Path | None = None) -> tuple[int, str, str]:
    """Read JSON from stdin (or provided string), run hook, and return (rc, stdout, stderr)."""
    raw = stdin_text
    if raw is None:
        if sys.stdin is not None and not sys.stdin.isatty():
            buf = getattr(sys.stdin, "buffer", None)
            raw = buf.read().decode("utf-8-sig", errors="replace") if buf is not None else sys.stdin.read()
        else:
            raw = ""
    payload: dict[str, Any] = {}
    if raw.strip():
        try:
            loaded = json.loads(raw)
            if isinstance(loaded, dict):
                payload = loaded
        except ValueError:
            payload = {}

    outcome, _ = evaluate_hook(harness, event, payload, root=root)
    return format_hook_response(harness, event, outcome)
