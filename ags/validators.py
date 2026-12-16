"""Multi-engine static & headless validators for all 9 AGS v4 engine packs."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable

from ags.config import get_yaml_key, load_yaml, parse_yaml_with_diagnostics

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None  # type: ignore[assignment]

_GODOT3_LEGACY_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("legacy Godot 3 yield()", re.compile(r"\byield\s*\(")),
    ("legacy Godot 3 export var (use @export)", re.compile(r"^\s*export\s*(?:\([^)]*\))?\s*var\b")),
    ("legacy Godot 3 onready var (use @onready)", re.compile(r"^\s*onready\s+var\b")),
    ("legacy Godot 3 .instance() (use .instantiate())", re.compile(r"\.instance\s*\(")),
)
_GDSCRIPT_STRING = '""'
# Godot 3/4 String methods returning String. Numeric chains like .substr(...).length() can be flags.
_GDSCRIPT_STRING_METHODS = (
    "c_escape|c_unescape|capitalize|dedent|erase|format|get_base_dir|get_basename|get_extension|get_file|"
    "get_slice|get_slicec|http_escape|http_unescape|humanize_size|indent|insert|join|json_escape|left|lpad|"
    "lstrip|md5_text|pad_decimals|pad_zeros|path_join|percent_decode|percent_encode|plus_file|remove_char|"
    "remove_chars|repeat|replace|replace_char|replace_chars|replacen|reverse|right|rpad|rstrip|sha1_text|"
    "sha256_text|simplify_path|strip_edges|strip_escapes|substr|to_camel_case|to_kebab_case|to_lower|"
    "to_pascal_case|to_snake_case|to_upper|trim_prefix|trim_suffix|uri_decode|uri_encode|uri_file_decode|"
    "validate_filename|validate_node_name|xml_escape|xml_unescape"
)
_GDSCRIPT_STRING_TERM_RE = re.compile(
    rf"(?:{_GDSCRIPT_STRING}|(?:str|String|char)\(\)|"
    r"String\.(?:chr|humanize_size|num|num_int64|num_scientific|num_uint64)\(\))"
    rf"(?:\.(?:{_GDSCRIPT_STRING_METHODS})\(\))*(?:%.+)?"
)
_GODOT_EXT_RESOURCE_RE = re.compile(r'\[ext_resource\b[^\]]*\bpath\s*=\s*"res://([^"]+)"')
_GODOT_SHADER_TYPE_RE = re.compile(r"\bshader_type\s+(?:canvas_item|spatial|particles|sky|fog)\s*;")
_UNREAL_UMACRO_RE = re.compile(r"\bU(?:CLASS|STRUCT|INTERFACE)\s*\(")
_CPP_INCLUDE_RE = re.compile(r'^\s*#\s*include\s+[<"]([^">]+)[">]')


def _norm_path(path: Path | str) -> str:
    return str(path).replace("\\", "/")


def _find_nearest_godot_root(proj_root: Path, file_rel: str | None = None) -> Path:
    if file_rel:
        cand = (proj_root / file_rel).resolve()
        cur = cand if cand.is_dir() else cand.parent
        root_res = proj_root.resolve()
        while True:
            if (cur / "project.godot").is_file():
                return cur
            if cur == root_res or cur.parent == cur:
                break
            cur = cur.parent
    if (proj_root / "project.godot").is_file():
        return proj_root
    for sub in sorted(proj_root.rglob("project.godot")):
        rel_parts = sub.relative_to(proj_root).parts
        if ".ags" not in rel_parts and ".git" not in rel_parts:
            return sub.parent
    return proj_root


def detect_engine(proj_root: Path, engine_override: str | None = None) -> str:
    """Resolve canonical engine name from override, `project.yaml`, or project markers."""
    if engine_override:
        low_ov = engine_override.strip().lower()
        return "unreal" if low_ov.startswith("unreal") else low_ov
    py_path = proj_root / "project.yaml"
    if py_path.is_file():
        ename = get_yaml_key(load_yaml(py_path).data, "engine.name")
        if ename:
            low = ename.strip().lower()
            if low.startswith("unreal"):
                return "unreal"
            return low
    if (proj_root / "project.godot").is_file():
        return "godot"
    if (proj_root / "Assets").is_dir() and (
        (proj_root / "ProjectSettings").is_dir()
        or any(proj_root.glob("*.csproj"))
        or any(proj_root.glob("*.sln"))
        or any(proj_root.glob("*.slnx"))
    ):
        return "unity"
    if any(proj_root.glob("*.uproject")) or (proj_root / "Source").is_dir():
        return "unreal"
    if (proj_root / "Cargo.toml").is_file():
        cargo_txt = (proj_root / "Cargo.toml").read_text(encoding="utf-8-sig", errors="replace")
        if "bevy" in cargo_txt:
            return "bevy"
    if (proj_root / "default.project.json").is_file():
        return "roblox"
    if any(proj_root.glob("*.yyp")):
        return "gamemaker"
    if (proj_root / "game.project").is_file():
        return "defold"
    if (proj_root / "conf.lua").is_file() or (proj_root / "main.lua").is_file():
        return "love2d"
    if (proj_root / "package.json").is_file():
        return "web"
    if (proj_root / "CMakeLists.txt").is_file():
        return "custom"
    return "none"


def _strip_gdscript_strings_and_comments(text: str) -> str:
    """Mask literals and remove # comments, preserving newlines and string argument types."""
    text = text.replace("\r\n", "\n")
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in ('"', "'"):
            delim = ch * 3 if text.startswith(ch * 3, i) else ch
            i += len(delim)
            while i < n:
                if text.startswith(delim, i):
                    out.append(_GDSCRIPT_STRING)
                    i += len(delim)
                    break
                if text[i] == "\n" and len(delim) == 1:
                    break
                if text[i] == "\\" and i + 1 < n:
                    i += 1
                if text[i] == "\n":
                    out.append("\n")
                i += 1
        elif ch == "#":
            while i < n and text[i] != "\n":
                i += 1
        elif ch == "\\" and text.startswith("\n", i + 1):
            i += 1  # Keep the physical newline for diagnostics.
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _strip_c_comments_and_strings(
    text: str,
    *,
    single_quotes: bool = False,
    backticks: bool = False,
) -> str:
    """Strip //, /* */, and quoted literals while preserving newlines."""
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            i += 2
            while i < n and text[i] != "\n":
                i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                if text[i] == "\n":
                    out.append("\n")
                i += 1
            i += 2
        elif ch == "@" and i + 1 < n and text[i + 1] == '"':
            # C# verbatim string @"..." ("" escapes a quote; may span lines).
            out.append("  ")
            i += 2
            while i < n:
                if text[i] == '"':
                    if i + 1 < n and text[i + 1] == '"':
                        out.append("  ")
                        i += 2
                        continue
                    out.append(" ")
                    i += 1
                    break
                out.append("\n" if text[i] == "\n" else " ")
                i += 1
        elif ch == '"' or (single_quotes and ch == "'"):
            quote = ch
            out.append(" ")
            i += 1
            while i < n and text[i] != "\n":
                if text[i] == "\\" and i + 1 < n:
                    out.append("  ")
                    i += 2
                    continue
                if text[i] == quote:
                    out.append(" ")
                    i += 1
                    break
                out.append(" ")
                i += 1
        elif backticks and ch == "`":
            out.append(" ")
            i += 1
            while i < n:
                if text[i] == "\\" and i + 1 < n:
                    out.append("\n" if text[i + 1] == "\n" else "  ")
                    i += 2
                    continue
                if text[i] == "`":
                    out.append(" ")
                    i += 1
                    break
                out.append("\n" if text[i] == "\n" else " ")
                i += 1
        elif not single_quotes and ch == "'":
            # Mask C/C++/C#/Rust single-char literals ('{', '\'') without touching Rust lifetimes ('a).
            if i + 2 < n and text[i + 1] not in ("\\", "\n") and text[i + 2] == "'":
                out.append("   ")
                i += 3
            elif i + 3 < n and text[i + 1] == "\\" and text[i + 2] != "\n" and text[i + 3] == "'":
                out.append("    ")
                i += 4
            else:
                out.append(ch)
                i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _match_lua_long_bracket(text: str, pos: int) -> int:
    """If `text[pos:]` starts a Lua long bracket `[=*[`, return the `=` count; else -1."""
    if pos >= len(text) or text[pos] != "[":
        return -1
    j = pos + 1
    while j < len(text) and text[j] == "=":
        j += 1
    if j < len(text) and text[j] == "[":
        return j - pos - 1
    return -1


def _strip_lua_comments_and_strings(text: str) -> str:
    """Strip Lua/Luau comments (`--`, `--[=[]=]`) and strings while preserving newlines."""
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "-" and i + 1 < n and text[i + 1] == "-":
            eq = _match_lua_long_bracket(text, i + 2)
            if eq >= 0:
                close = "]" + ("=" * eq) + "]"
                i += 4 + eq
                end = text.find(close, i)
                chunk = text[i:] if end < 0 else text[i:end]
                out.append("\n" * chunk.count("\n"))
                i = n if end < 0 else end + len(close)
            else:
                i += 2
                while i < n and text[i] != "\n":
                    i += 1
        elif ch == "[":
            eq = _match_lua_long_bracket(text, i)
            if eq >= 0:
                close = "]" + ("=" * eq) + "]"
                i += 2 + eq
                end = text.find(close, i)
                chunk = text[i:] if end < 0 else text[i:end]
                out.append(" " + ("\n" * chunk.count("\n")))
                i = n if end < 0 else end + len(close)
            else:
                out.append(ch)
                i += 1
        elif ch in ('"', "'", "`"):
            quote = ch
            out.append(" ")
            i += 1
            while i < n:
                if text[i] == "\\" and i + 1 < n:
                    out.append("\n" if text[i + 1] == "\n" else " ")
                    i += 2
                    continue
                if text[i] == quote:
                    out.append(" ")
                    i += 1
                    break
                if text[i] == "\n" and quote != "`":
                    break
                out.append("\n" if text[i] == "\n" else " ")
                i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _strip_verse_comments_and_strings(text: str) -> str:
    """Strip Verse `#` line comments, nested `<# ... #>` block comments, and strings preserving newlines."""
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "<" and i + 1 < n and text[i + 1] == "#":
            depth = 1
            i += 2
            while i < n and depth > 0:
                if text[i] == "<" and i + 1 < n and text[i + 1] == "#":
                    depth += 1
                    i += 2
                elif text[i] == "#" and i + 1 < n and text[i + 1] == ">":
                    depth -= 1
                    i += 2
                else:
                    if text[i] == "\n":
                        out.append("\n")
                    i += 1
        elif ch == "#":
            while i < n and text[i] != "\n":
                i += 1
        elif ch == '"':
            out.append(" ")
            i += 1
            while i < n and text[i] != "\n":
                if text[i] == "\\" and i + 1 < n:
                    out.append("  ")
                    i += 2
                    continue
                if text[i] == '"':
                    out.append(" ")
                    i += 1
                    break
                out.append(" ")
                i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _gdscript_string_expression(arg: str) -> bool:
    """Recognize string literals, conversions, formatting and concatenation in masked arguments."""
    if arg == _GDSCRIPT_STRING:
        return True

    def is_string(parts: list[str]) -> bool:
        # In `a if condition else b`, only the two result branches determine the type.
        branches = re.split(r"\b(?:if|else)\b", " ".join(parts))
        for value in branches[::2]:
            if re.search(r"[<>=!&|^]|\b(?:in|is|as|and|or|not)\b", value):
                return False
            terms = value.replace(" ", "").split("+")
            if not all(terms) or not any(_GDSCRIPT_STRING_TERM_RE.fullmatch(term) for term in terms):
                return False
        return len(branches) % 2 == 1

    # Keep call arguments and indexes opaque so get_flags("hit") and flags["hit"] remain flags.
    groups: list[list[str]] = [[]]
    for token in re.findall(r'""|\w+|\S', arg):
        if token in "([{":
            groups.append([])
        elif token in ")]}":
            if len(groups) == 1:
                return False
            inner = groups.pop()
            grouped = not groups[-1] or groups[-1][-1] in ("+", "else")
            if token == ")" and grouped and is_string(inner):
                groups[-1].append(_GDSCRIPT_STRING)
            else:
                groups[-1].append("()" if token == ")" else "[]")
        else:
            groups[-1].append(token)
    return is_string(groups[0])


def _godot3_connect_lines(cleaned: str) -> set[int]:
    """Find connect(signal, target, method[, binds, flags]) in masked GDScript."""
    lines: set[int] = set()
    lineno = 1
    pos = 0
    for call in re.finditer(r"\b(?:(?P<declaration>func|signal)\s+)?connect\s*\(", cleaned):
        if call["declaration"]:
            continue
        lineno += cleaned.count("\n", pos, call.start())
        pos = call.start()
        args: list[str] = []
        start = call.end()
        depth = 0
        for i in range(start, len(cleaned)):
            ch = cleaned[i]
            if ch in "([{":
                depth += 1
            elif depth and ch in ")]}":
                depth -= 1
            elif not depth and ch in ",)":
                arg = cleaned[start:i].strip()
                if arg:
                    args.append(arg)
                elif ch == ",":
                    break
                if ch == ")":
                    # Godot 4 accepts at most three arguments, with flags in the third slot.
                    if len(args) in (4, 5) or (
                        len(args) == 3
                        and _gdscript_string_expression(args[0])
                        and _gdscript_string_expression(args[2])
                    ):
                        lines.add(lineno)
                    break
                start = i + 1
    return lines


def scan_gdscript_legacy(rel: str, text: str, prefix: str = "") -> list[str]:
    errs: list[str] = []
    cleaned = _strip_gdscript_strings_and_comments(text)
    connect_lines = _godot3_connect_lines(cleaned)
    for lineno, code in enumerate(cleaned.splitlines(), 1):
        if not code.strip():
            continue
        for msg, pat in _GODOT3_LEGACY_PATTERNS:
            if pat.search(code):
                errs.append(f"{prefix}{rel}:{lineno}: {msg}")
        if lineno in connect_lines:
            errs.append(f"{prefix}{rel}:{lineno}: legacy Godot 3 3-arg string connect()")
    return errs


def scan_godot_ext_resources(rel: str, text: str, godot_root: Path, prefix: str = "") -> list[str]:
    errs: list[str] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for m in _GODOT_EXT_RESOURCE_RE.finditer(line):
            res_rel = m.group(1)
            if not (godot_root / res_rel).exists():
                errs.append(f"{prefix}{rel}:{lineno}: broken ext_resource path res://{res_rel}")
    return errs


def scan_gdshader(rel: str, text: str, prefix: str = "") -> list[str]:
    errs: list[str] = []
    stripped = re.sub(r"//[^\n]*", "", text)
    stripped = re.sub(r"/\*.*?\*/", "", stripped, flags=re.S)
    if stripped.strip() and not _GODOT_SHADER_TYPE_RE.search(stripped):
        errs.append(f"{prefix}{rel}: missing valid `shader_type <mode>;` declaration")
    if stripped.count("{") != stripped.count("}"):
        errs.append(f"{prefix}{rel}: unbalanced braces in shader")
    return errs


def scan_godot_csharp(rel: str, text: str, prefix: str = "") -> tuple[list[str], list[str]]:
    errs: list[str] = []
    warns: list[str] = []
    clean = _strip_c_comments_and_strings(text)
    if not re.search(r"\busing\s+Godot\b", clean):
        return errs, warns
    pending_signal = False
    for lineno, code in enumerate(clean.splitlines(), 1):
        s = code.strip()
        if not s:
            continue
        m_cls = re.search(
            r"\bclass\s+([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(?:Godot\.)?(?:Node|Node2D|Node3D|Control|CharacterBody2D|CharacterBody3D|RigidBody2D|RigidBody3D|Area2D|Area3D|Resource)\b",
            code,
        )
        if m_cls and not re.search(r"\bpartial\s+class\b", code):
            errs.append(f"{prefix}{rel}:{lineno}: Godot 4 C# class '{m_cls.group(1)}' must be declared `partial`")
        if "[Signal]" in code or pending_signal:
            m_del = re.search(r"\bdelegate\s+void\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", code)
            if m_del and not m_del.group(1).endswith("EventHandler"):
                errs.append(f"{prefix}{rel}:{lineno}: Godot 4 [Signal] delegate '{m_del.group(1)}' must end with `EventHandler`")
        if "[Signal]" in code and not re.search(r"\bdelegate\b", code):
            pending_signal = True
        elif pending_signal and not (s.startswith("[") and s.endswith("]")):
            pending_signal = False
    return errs, warns


def scan_unreal_header(rel: str, text: str, prefix: str = "") -> tuple[bool, list[str], list[str]]:
    """Return `(has_umacro, errors, warnings)` for an Unreal C++ header."""
    clean_code = _strip_c_comments_and_strings(text)
    if not _UNREAL_UMACRO_RE.search(clean_code):
        return False, [], []
    includes: list[tuple[int, str]] = []
    errors: list[str] = []
    warnings: list[str] = []
    in_block = False

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw
        if in_block:
            if "*/" in line:
                line = line.split("*/", 1)[1]
                in_block = False
            else:
                continue
        while "/*" in line:
            before, after = line.split("/*", 1)
            if "*/" in after:
                line = before + " " + after.split("*/", 1)[1]
            else:
                line = before
                in_block = True
                break
        no_comment = line.split("//", 1)[0]
        m = _CPP_INCLUDE_RE.match(no_comment)
        if m:
            includes.append((lineno, m.group(1)))

    gen_indices = [idx for idx, (_, inc) in enumerate(includes) if inc.endswith(".generated.h")]
    if not gen_indices:
        errors.append(f"{prefix}{rel}: UCLASS/USTRUCT header is missing .generated.h #include")
    elif gen_indices[-1] != len(includes) - 1:
        last_line, last_inc = includes[-1]
        errors.append(
            f"{prefix}{rel}:{last_line}: .generated.h must be the last #include (found '{last_inc}' after it)"
        )

    clean_lines = list(enumerate(clean_code.splitlines(), 1))
    has_replicated_prop = False
    has_lifetime_decl = any(re.search(r"\bGetLifetimeReplicatedProps\b", code) for _, code in clean_lines)
    prev_nonempty = ""
    raw_uobj_re = re.compile(r"^\s*(?:class\s+)?([AU][A-Za-z0-9_]+)\s*\*\s*([A-Za-z_][A-Za-z0-9_]*)\s*(?:=|;)")

    for lineno, code in clean_lines:
        s = code.strip()
        if not s:
            continue
        if "UPROPERTY(" in s and re.search(r"\bReplicated(?:Using)?\b", s):
            has_replicated_prop = True
        m_ptr = raw_uobj_re.match(code)
        if m_ptr and "(" not in code and "UPROPERTY" not in prev_nonempty and "UPROPERTY" not in code:
            warnings.append(
                f"{prefix}{rel}:{lineno}: raw Unreal pointer `{m_ptr.group(1)}* {m_ptr.group(2)}` without UPROPERTY()/TObjectPtr<> risks GC dangling pointer"
            )
        prev_nonempty = s

    if has_replicated_prop and not has_lifetime_decl:
        errors.append(f"{prefix}{rel}: UPROPERTY(Replicated) present without GetLifetimeReplicatedProps declaration")

    return True, errors, warnings


def validate_godot(
    proj_root: Path,
    files: list[Path],
    which_fn: Callable[[str], str | None] = shutil.which,
    fast: bool = False,
) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    gd_errors: list[str] = []
    res_errors: list[str] = []
    shader_errors: list[str] = []
    cs_errors: list[str] = []
    uid_warnings: list[str] = []

    godot_root = _find_nearest_godot_root(proj_root)
    gd_count = scene_count = shader_count = cs_count = 0

    for fpath in files:
        rel = _norm_path(fpath.relative_to(proj_root))
        ext = fpath.suffix.lower()
        if ext == ".gd":
            gd_count += 1
            text = fpath.read_text(encoding="utf-8-sig", errors="replace")
            gd_errors.extend(scan_gdscript_legacy(rel, text))
        elif ext in (".tscn", ".tres"):
            scene_count += 1
            text = fpath.read_text(encoding="utf-8-sig", errors="replace")
            local_root = _find_nearest_godot_root(proj_root, rel)
            res_errors.extend(scan_godot_ext_resources(rel, text, local_root))
        elif ext == ".gdshader":
            shader_count += 1
            text = fpath.read_text(encoding="utf-8-sig", errors="replace")
            shader_errors.extend(scan_gdshader(rel, text))
        elif ext == ".cs":
            cs_count += 1
            text = fpath.read_text(encoding="utf-8-sig", errors="replace")
            e, _ = scan_godot_csharp(rel, text)
            cs_errors.extend(e)
        elif ext == ".uid":
            # Godot 4.4+ .uid sidecar check: `foo.gd.uid` -> `foo.gd` must exist
            companion = fpath.with_name(fpath.name[:-4])
            if not companion.exists():
                uid_warnings.append(f"{rel}: orphaned Godot .uid sidecar (missing {companion.name})")

    checks.append(
        {
            "name": "godot_gdscript_syntax",
            "status": "FAIL" if gd_errors else "PASS",
            "files_checked": gd_count,
            "errors": gd_errors,
        }
    )
    checks.append(
        {
            "name": "godot_ext_resource_paths",
            "status": "FAIL" if (res_errors or shader_errors or cs_errors) else ("WARN" if uid_warnings else "PASS"),
            "files_checked": scene_count + shader_count + cs_count,
            "errors": res_errors + shader_errors + cs_errors,
            "warnings": uid_warnings,
        }
    )

    godot_bin = None if fast else (which_fn("godot") or which_fn("godot4"))
    if godot_bin:
        try:
            proc = subprocess.run(
                [godot_bin, "--headless", "--path", str(godot_root), "--check-only", "--quit"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
                check=False,
            )
            cli_err = [] if proc.returncode == 0 else [(proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()]
            checks.append(
                {
                    "name": "godot_headless_check",
                    "tier": "compiler",
                    "status": "PASS" if proc.returncode == 0 else "FAIL",
                    "errors": cli_err,
                }
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            checks.append({"name": "godot_headless_check", "tier": "compiler", "status": "FAIL", "errors": [str(exc)]})
    else:
        checks.append(
            {
                "name": "godot_headless_check",
                "tier": "compiler",
                "status": "SKIPPED",
                "reason": "--fast" if fast else "godot not in PATH",
            }
        )

    return checks


def _detect_asmdef_cycles(asmdef_files: list[Path], proj_root: Path) -> list[str]:
    name_to_refs: dict[str, list[str]] = {}
    for af in asmdef_files:
        try:
            data = json.loads(af.read_text(encoding="utf-8-sig"))
        except Exception:
            continue
        name = str(data.get("name") or af.stem)
        refs = [str(r) for r in (data.get("references") or []) if isinstance(r, str) and not r.startswith("GUID:")]
        name_to_refs[name] = refs

    visiting: set[str] = set()
    visited: set[str] = set()
    cycles: list[str] = []

    def dfs(node: str, stack: list[str]) -> None:
        visiting.add(node)
        for nxt in name_to_refs.get(node, []):
            if nxt in visiting:
                cyc = " -> ".join(stack[stack.index(nxt) :] + [nxt])
                cycles.append(f"Unity .asmdef dependency cycle: {cyc}")
            elif nxt in name_to_refs and nxt not in visited:
                dfs(nxt, stack + [nxt])
        visiting.remove(node)
        visited.add(node)

    for n in sorted(name_to_refs):
        if n not in visited:
            dfs(n, [n])
    return cycles


def validate_unity(
    proj_root: Path,
    files: list[Path],
    which_fn: Callable[[str], str | None] = shutil.which,
    fast: bool = False,
    build_cmd: str | None = None,
) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    meta_errors: list[str] = []
    meta_warnings: list[str] = []
    update_warnings: list[str] = []
    api_warnings: list[str] = []

    seen_guids: dict[str, str] = {}
    guid_re = re.compile(r"^\s*guid:\s*([0-9a-fA-F]{16,64})\s*$", re.M)

    assets_dir = proj_root / "Assets"
    if assets_dir.is_dir():
        for dirpath, dirnames, filenames in os.walk(assets_dir):
            dirnames[:] = sorted(d for d in dirnames if not d.startswith(".") and not d.endswith("~"))
            cur = Path(dirpath)
            for d in dirnames:
                dpath = cur / d
                if not (cur / f"{d}.meta").is_file():
                    meta_warnings.append(
                        f"missing .meta for directory {_norm_path(dpath.relative_to(proj_root))} "
                        "(open Unity Editor to generate GUID before committing)"
                    )
            for fname in sorted(filenames):
                if fname.startswith(".") or fname.endswith("~"):
                    continue
                fpath = cur / fname
                rel = _norm_path(fpath.relative_to(proj_root))
                if fname.endswith(".meta"):
                    target = fpath.with_name(fname[:-5])
                    if not target.exists():
                        meta_errors.append(f"orphaned .meta file {rel}")
                    else:
                        mtext = fpath.read_text(encoding="utf-8-sig", errors="replace")
                        mg = guid_re.search(mtext)
                        if mg:
                            gval = mg.group(1).lower()
                            if gval in seen_guids:
                                meta_errors.append(f"duplicate Unity GUID {gval} in {rel} and {seen_guids[gval]}")
                            else:
                                seen_guids[gval] = rel
                else:
                    if not (cur / f"{fname}.meta").is_file():
                        meta_warnings.append(
                            f"missing .meta for file {rel} (open Unity Editor to generate GUID before committing)"
                        )

    asmdef_files = [p for p in files if p.suffix.lower() == ".asmdef"]
    asm_cycles = _detect_asmdef_cycles(asmdef_files, proj_root)
    meta_errors.extend(asm_cycles)

    update_sig_re = re.compile(r"\bvoid\s+(?:Update|FixedUpdate|LateUpdate)\s*\([^)]*\)")
    hot_call_re = re.compile(
        r"\b(?:FindObjects?OfType|FindFirstObjectByType|FindAnyObjectByType|GetComponents?(?:InChildren|InParent)?)\s*[<(]"
    )
    mb_class_re = re.compile(r"\bpublic\s+(?:sealed\s+|abstract\s+|partial\s+)?class\s+([A-Za-z_][A-Za-z0-9_]*)\s*:\s*MonoBehaviour\b")

    cs_files = [p for p in files if p.suffix.lower() == ".cs"]
    for cspath in cs_files:
        rel = _norm_path(cspath.relative_to(proj_root))
        raw_text = cspath.read_text(encoding="utf-8-sig", errors="replace")
        clean_text = _strip_c_comments_and_strings(raw_text)
        m_mb = mb_class_re.search(clean_text)
        if m_mb and m_mb.group(1) != cspath.stem:
            api_warnings.append(
                f"{rel}: MonoBehaviour class '{m_mb.group(1)}' does not match filename '{cspath.name}'"
            )
        in_update = False
        pending_update = False
        depth = 0
        for lineno, code in enumerate(clean_text.splitlines(), 1):
            if re.search(r"\b(?:rb|_rb|rigidbody)\.velocity\b", code, re.I):
                api_warnings.append(f"{rel}:{lineno}: Unity 6 deprecated `Rigidbody.velocity` (use `linearVelocity`)")
            if re.search(
                r"\b(?:UnityEngine\.)?Input\.(?:GetKey(?:Down|Up)?|GetButton(?:Down|Up)?|GetAxis(?:Raw)?|GetMouseButton(?:Down|Up)?)\s*\(",
                code,
            ):
                api_warnings.append(
                    f"{rel}:{lineno}: legacy `UnityEngine.Input` polling detected (prefer Unity Input System `InputAction`)"
                )
            if not in_update:
                m_upd = update_sig_re.search(code)
                if m_upd:
                    pending_update = True
                brace_src = code[m_upd.end() :] if m_upd else code
                if pending_update and "{" in brace_src:
                    in_update = True
                    pending_update = False
                    depth = brace_src.count("{") - brace_src.count("}")
                    if hot_call_re.search(brace_src):
                        update_warnings.append(f"{rel}:{lineno}: FindObjectOfType/GetComponent inside Update()")
                    if depth <= 0:
                        in_update = False
                elif pending_update and ";" in brace_src:
                    pending_update = False
            else:
                if hot_call_re.search(code):
                    update_warnings.append(f"{rel}:{lineno}: FindObjectOfType/GetComponent inside Update()")
                depth += code.count("{") - code.count("}")
                if depth <= 0:
                    in_update = False

    checks.append(
        {
            "name": "unity_meta_pairs",
            "status": "FAIL" if meta_errors else ("WARN" if meta_warnings else "PASS"),
            "errors": meta_errors,
            "warnings": meta_warnings,
        }
    )
    all_u_warns = update_warnings + api_warnings
    checks.append(
        {
            "name": "unity_update_antipatterns",
            "status": "WARN" if all_u_warns else "PASS",
            "files_checked": len(cs_files),
            "warnings": all_u_warns,
        }
    )

    sln_files = sorted(proj_root.glob("*.slnx")) + sorted(proj_root.glob("*.sln"))
    csproj_files = sorted(proj_root.glob("*.csproj"))
    dotnet_bin = None if fast else which_fn("dotnet")
    if build_cmd and not fast:
        try:
            proc = subprocess.run(
                build_cmd,
                cwd=str(proj_root),
                shell=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=90,
                check=False,
            )
            cli_err = [] if proc.returncode == 0 else [(proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()]
            checks.append(
                {
                    "name": "unity_dotnet_build",
                    "tier": "compiler",
                    "status": "PASS" if proc.returncode == 0 else "FAIL",
                    "errors": cli_err,
                }
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            checks.append({"name": "unity_dotnet_build", "tier": "compiler", "status": "FAIL", "errors": [str(exc)]})
    elif (sln_files or csproj_files) and dotnet_bin:
        target_proj: Path | None = None
        if len(sln_files) == 1:
            target_proj = sln_files[0]
        elif len(sln_files) > 1:
            root_low = proj_root.name.lower()
            target_proj = next((p for p in sln_files if p.stem.lower() == root_low), None)
        elif len(csproj_files) == 1:
            target_proj = csproj_files[0]

        if target_proj is None:
            checks.append(
                {
                    "name": "unity_dotnet_build",
                    "tier": "compiler",
                    "status": "SKIPPED",
                    "reason": "multiple .sln/.csproj files found; configure commands.build in project.yaml",
                }
            )
        else:
            try:
                proc = subprocess.run(
                    [dotnet_bin, "build", target_proj.name, "--nologo"],
                    cwd=str(proj_root),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=60,
                    check=False,
                )
                cli_err = [] if proc.returncode == 0 else [(proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()]
                checks.append(
                    {
                        "name": "unity_dotnet_build",
                        "tier": "compiler",
                        "status": "PASS" if proc.returncode == 0 else "FAIL",
                        "errors": cli_err,
                    }
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                checks.append({"name": "unity_dotnet_build", "tier": "compiler", "status": "FAIL", "errors": [str(exc)]})
    else:
        checks.append(
            {
                "name": "unity_dotnet_build",
                "tier": "compiler",
                "status": "SKIPPED",
                "reason": "--fast" if fast else "no .csproj/.sln/.slnx or dotnet in PATH",
            }
        )

    return checks


def validate_unreal(proj_root: Path, files: list[Path]) -> list[dict[str, Any]]:
    errors: list[str] = []
    warnings: list[str] = []
    checked = 0
    build_cs_errors: list[str] = []
    build_cs_count = 0

    for fpath in files:
        rel = _norm_path(fpath.relative_to(proj_root))
        if fpath.name.endswith(".Build.cs") or fpath.name.endswith(".Target.cs"):
            build_cs_count += 1
            btxt = _strip_c_comments_and_strings(fpath.read_text(encoding="utf-8-sig", errors="replace"))
            if btxt.count("{") != btxt.count("}"):
                build_cs_errors.append(f"{rel}: unbalanced braces in Unreal build rules")
            continue
        if fpath.suffix.lower() not in (".h", ".hpp"):
            continue
        text = fpath.read_text(encoding="utf-8-sig", errors="replace")
        has_macro, hdr_errs, hdr_warns = scan_unreal_header(rel, text)
        if has_macro:
            checked += 1
            errors.extend(hdr_errs)
            warnings.extend(hdr_warns)

    all_errs = errors + build_cs_errors
    return [
        {
            "name": "unreal_generated_h_order",
            "status": "FAIL" if all_errs else ("WARN" if warnings else "PASS"),
            "files_checked": checked + build_cs_count,
            "errors": all_errs,
            "warnings": warnings,
        }
    ]


def validate_web(
    proj_root: Path,
    files: list[Path],
    which_fn: Callable[[str], str | None] = shutil.which,
    fast: bool = False,
) -> list[dict[str, Any]]:
    errors: list[str] = []
    warnings: list[str] = []
    ts_files = [p for p in files if p.suffix.lower() in (".ts", ".tsx", ".js", ".mjs")]
    for fpath in ts_files:
        rel = _norm_path(fpath.relative_to(proj_root))
        txt = _strip_c_comments_and_strings(
            fpath.read_text(encoding="utf-8-sig", errors="replace"),
            single_quotes=True,
            backticks=True,
        )
        if re.search(r"\brequestAnimationFrame\b", txt) and not re.search(r"\bMath\.min\b", txt) and "clamp" not in txt.lower():
            warnings.append(f"{rel}: requestAnimationFrame loop without delta clamping risks spiral-of-death on tab resume")

    checks: list[dict[str, Any]] = [
        {
            "name": "web_static_checks",
            "status": "FAIL" if errors else ("WARN" if warnings else "PASS"),
            "files_checked": len(ts_files),
            "errors": errors,
            "warnings": warnings,
        }
    ]
    local_tsc = proj_root / "node_modules" / ".bin" / ("tsc.cmd" if os.name == "nt" else "tsc")
    tsc_bin = None if fast else (str(local_tsc) if local_tsc.is_file() else which_fn("tsc"))
    if (proj_root / "tsconfig.json").is_file() and tsc_bin:
        try:
            proc = subprocess.run(
                [tsc_bin, "--noEmit"],
                cwd=str(proj_root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=45,
                check=False,
            )
            checks.append(
                {
                    "name": "web_tsc_check",
                    "tier": "compiler",
                    "status": "PASS" if proc.returncode == 0 else "FAIL",
                    "errors": [] if proc.returncode == 0 else [(proc.stdout or proc.stderr).strip()],
                }
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            checks.append({"name": "web_tsc_check", "tier": "compiler", "status": "FAIL", "errors": [str(exc)]})
    else:
        checks.append({"name": "web_tsc_check", "tier": "compiler", "status": "SKIPPED", "reason": "no tsconfig.json or tsc"})
    return checks


def _iter_rust_fn_params(clean_text: str) -> list[tuple[str, str]]:
    """Extract (fn_name, balanced_param_list) pairs from comment-stripped Rust code."""
    out: list[tuple[str, str]] = []
    for m in re.finditer(r"\bfn\s+([a-zA-Z0-9_]+)\s*(?:<[^>{}]*>\s*)?\(", clean_text):
        start = m.end()
        depth = 1
        i = start
        n = len(clean_text)
        while i < n and depth > 0:
            ch = clean_text[i]
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            i += 1
        if depth == 0:
            out.append((m.group(1), clean_text[start : i - 1]))
    return out


def _strip_generic_blocks(sig: str, name: str) -> str:
    """Remove balanced `<name><...>` generic blocks from comment-stripped Rust code."""
    out: list[str] = []
    pos = 0
    n = len(sig)
    for m in re.finditer(rf"\b{name}\s*<", sig):
        if m.start() < pos:
            continue
        out.append(sig[pos : m.start()])
        depth = 1
        i = m.end()
        while i < n and depth > 0:
            ch = sig[i]
            if ch == "<":
                depth += 1
            elif ch == ">" and (i == 0 or sig[i - 1] != "-"):
                depth -= 1
            i += 1
        pos = i
    out.append(sig[pos:])
    return "".join(out)


def _strip_param_sets(sig: str) -> str:
    """Remove balanced `ParamSet<...>` generic blocks so inner queries are exempt without hiding outer conflicts."""
    return _strip_generic_blocks(sig, "ParamSet")


def _extract_generic_blocks(sig: str, name: str) -> list[str]:
    """Extract inner text of each top-level `<name><...>` block."""
    blocks: list[str] = []
    pos = 0
    n = len(sig)
    for m in re.finditer(rf"\b{name}\s*<", sig):
        if m.start() < pos:
            continue
        depth = 1
        i = m.end()
        while i < n and depth > 0:
            ch = sig[i]
            if ch == "<":
                depth += 1
            elif ch == ">" and (i == 0 or sig[i - 1] != "-"):
                depth -= 1
            i += 1
        if depth == 0:
            blocks.append(sig[m.end() : i - 1])
        pos = i
    return blocks


def _split_top_level_commas(text: str) -> list[str]:
    """Split comma-separated Rust type arguments respecting `<>`, `()`, and `[]`."""
    parts: list[str] = []
    start = 0
    angle = paren = bracket = 0
    for i, ch in enumerate(text):
        if ch == "<":
            angle += 1
        elif ch == ">" and (i == 0 or text[i - 1] != "-"):
            angle = max(0, angle - 1)
        elif ch == "(":
            paren += 1
        elif ch == ")":
            paren = max(0, paren - 1)
        elif ch == "[":
            bracket += 1
        elif ch == "]":
            bracket = max(0, bracket - 1)
        elif ch == "," and angle == 0 and paren == 0 and bracket == 0:
            parts.append(text[start:i].strip())
            start = i + 1
    tail = text[start:].strip()
    if tail:
        parts.append(tail)
    return parts


def scan_bevy_rust(rel: str, text: str, prefix: str = "") -> tuple[list[str], list[str]]:
    errs: list[str] = []
    warns: list[str] = []
    clean = _strip_c_comments_and_strings(text)
    if ".spawn_bundle(" in clean:
        errs.append(f"{prefix}{rel}: deprecated Bevy `.spawn_bundle(...)` (use `commands.spawn((...))` / Required Components)")
    # Detect conflicting outer queries (`&mut T` + `&mut T` or `&mut T` + `&T`) per pair, scoped by `Without<T>`.
    mut_re = re.compile(r"&\s*(?:'[A-Za-z_][A-Za-z0-9_]*\s+)?mut\s+([A-Z][A-Za-z0-9_]*)")
    ref_re = re.compile(r"&\s*(?:'[A-Za-z_][A-Za-z0-9_]*\s+)?(?!mut\b)([A-Z][A-Za-z0-9_]*)")
    req_data_re = re.compile(r"&\s*(?:'[A-Za-z_][A-Za-z0-9_]*\s+)?(?:mut\s+)?([A-Z][A-Za-z0-9_]*)")
    with_re = re.compile(r"\b(?:With|Added|Changed)\s*<\s*([A-Z][A-Za-z0-9_]*)\s*>")
    without_re = re.compile(r"\bWithout\s*<\s*([A-Z][A-Za-z0-9_]*)\s*>")

    for fn_name, sig in _iter_rust_fn_params(clean):
        outer_sig = _strip_param_sets(sig)
        parsed_queries: list[tuple[set[str], set[str], set[str], set[str]]] = []
        for q_inner in _extract_generic_blocks(outer_sig, "Query"):
            args = [a for a in _split_top_level_commas(q_inner) if a]
            while args and args[0].startswith("'"):
                args.pop(0)
            if not args:
                continue
            data_arg = args[0]
            filter_arg = args[1] if len(args) >= 2 else ""
            muts = set(mut_re.findall(data_arg))
            refs = set(ref_re.findall(data_arg))
            req_comps = set(req_data_re.findall(_strip_generic_blocks(data_arg, "Option")))
            eff_filter = _strip_generic_blocks(filter_arg, "Or")
            withs = set(with_re.findall(eff_filter))
            withouts = set(without_re.findall(eff_filter))
            parsed_queries.append((muts, refs, req_comps | withs, withouts))

        conflicts: set[str] = set()
        for i in range(len(parsed_queries)):
            mut_i, ref_i, req_i, wo_i = parsed_queries[i]
            for j in range(i + 1, len(parsed_queries)):
                mut_j, ref_j, req_j, wo_j = parsed_queries[j]
                overlap = (mut_i & (mut_j | ref_j)) | (mut_j & ref_i)
                if not overlap:
                    continue
                if (wo_i & req_j) or (wo_j & req_i):
                    continue
                conflicts.update(overlap)
        if conflicts:
            errs.append(
                f"{prefix}{rel}: Bevy system `{fn_name}` has conflicting Query access on {sorted(conflicts)} without `Without<T>`"
            )
    return errs, warns


def validate_bevy(
    proj_root: Path,
    files: list[Path],
    which_fn: Callable[[str], str | None] = shutil.which,
    fast: bool = False,
) -> list[dict[str, Any]]:
    errors: list[str] = []
    warnings: list[str] = []
    rs_files = [p for p in files if p.suffix.lower() == ".rs"]
    for fpath in rs_files:
        rel = _norm_path(fpath.relative_to(proj_root))
        txt = fpath.read_text(encoding="utf-8-sig", errors="replace")
        e, w = scan_bevy_rust(rel, txt)
        errors.extend(e)
        warnings.extend(w)

    checks: list[dict[str, Any]] = [
        {
            "name": "bevy_ecs_static",
            "status": "FAIL" if errors else ("WARN" if warnings else "PASS"),
            "files_checked": len(rs_files),
            "errors": errors,
            "warnings": warnings,
        }
    ]
    cargo_bin = None if fast else which_fn("cargo")
    if (proj_root / "Cargo.toml").is_file() and cargo_bin:
        try:
            proc = subprocess.run(
                [cargo_bin, "check", "--quiet"],
                cwd=str(proj_root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
                check=False,
            )
            checks.append(
                {
                    "name": "bevy_cargo_check",
                    "tier": "compiler",
                    "status": "PASS" if proc.returncode == 0 else "FAIL",
                    "errors": [] if proc.returncode == 0 else [(proc.stderr or proc.stdout).strip()],
                }
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            checks.append({"name": "bevy_cargo_check", "tier": "compiler", "status": "FAIL", "errors": [str(exc)]})
    else:
        checks.append({"name": "bevy_cargo_check", "tier": "compiler", "status": "SKIPPED", "reason": "no Cargo.toml or cargo"})
    return checks


def validate_love2d_defold(
    proj_root: Path,
    files: list[Path],
    which_fn: Callable[[str], str | None] = shutil.which,
    fast: bool = False,
) -> list[dict[str, Any]]:
    warnings: list[str] = []
    errors: list[str] = []
    hot_re = re.compile(r"\bfunction\s+(?:love\.(?:update|draw)|update)\s*\(")
    lua_block_re = re.compile(r"(?<![.:])\b(function|if|do|repeat|end|until)\b")
    lua_files = [p for p in files if p.suffix.lower() in (".lua", ".script", ".gui_script")]
    for fpath in lua_files:
        rel = _norm_path(fpath.relative_to(proj_root))
        txt = _strip_lua_comments_and_strings(fpath.read_text(encoding="utf-8-sig", errors="replace"))
        hot_depth = 0
        for lineno, code in enumerate(txt.splitlines(), 1):
            if not code.strip():
                continue
            if hot_depth == 0:
                m_hot = hot_re.search(code)
                if not m_hot:
                    continue
                hot_end = len(code)
                for tok in lua_block_re.finditer(code, m_hot.start()):
                    if tok.group(1) in ("function", "if", "do", "repeat"):
                        hot_depth += 1
                    else:
                        hot_depth = max(0, hot_depth - 1)
                        if hot_depth == 0:
                            hot_end = tok.start()
                            break
                active = code[m_hot.end() : hot_end]
            else:
                hot_end = len(code)
                for tok in lua_block_re.finditer(code):
                    if tok.group(1) in ("function", "if", "do", "repeat"):
                        hot_depth += 1
                    else:
                        hot_depth = max(0, hot_depth - 1)
                        if hot_depth == 0:
                            hot_end = tok.start()
                            break
                active = code[:hot_end]
            if "{" in active and re.search(r"\blocal\b", active):
                warnings.append(f"{rel}:{lineno}: per-frame Lua table allocation inside update/draw hot loop")

    checks: list[dict[str, Any]] = [
        {
            "name": "lua_static_checks",
            "status": "FAIL" if errors else ("WARN" if warnings else "PASS"),
            "files_checked": len(lua_files),
            "errors": errors,
            "warnings": warnings,
        }
    ]
    luac_bin = None if fast else which_fn("luac")
    if lua_files and luac_bin:
        luac_errs: list[str] = []
        for lf in lua_files:
            try:
                proc = subprocess.run(
                    [luac_bin, "-p", str(lf)],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=10,
                    check=False,
                )
                if proc.returncode != 0:
                    luac_errs.append(f"{_norm_path(lf.relative_to(proj_root))}: {(proc.stderr or proc.stdout).strip()}")
            except (OSError, subprocess.TimeoutExpired) as exc:
                luac_errs.append(f"{_norm_path(lf.relative_to(proj_root))}: {exc}")
        checks.append(
            {
                "name": "love2d_luac_check",
                "tier": "compiler",
                "status": "FAIL" if luac_errs else "PASS",
                "errors": luac_errs,
            }
        )
    else:
        checks.append({"name": "love2d_luac_check", "tier": "compiler", "status": "SKIPPED", "reason": "luac not in PATH"})
    return checks


def validate_gamemaker(proj_root: Path, files: list[Path]) -> list[dict[str, Any]]:
    errors: list[str] = []
    warnings: list[str] = []
    gml_files = [p for p in files if p.suffix.lower() == ".gml"]
    yyp_files = [p for p in files if p.suffix.lower() == ".yyp"]

    for yf in yyp_files:
        rel = _norm_path(yf.relative_to(proj_root))
        raw = yf.read_text(encoding="utf-8-sig", errors="replace")
        # GameMaker 2024 .yyp allows trailing commas; strip trailing commas before JSON validation
        cleaned = re.sub(r",\s*([}\]])", r"\1", raw)
        try:
            json.loads(cleaned)
        except Exception as exc:
            errors.append(f"{rel}: invalid GameMaker .yyp manifest ({exc})")

    full_gml = "\n".join(
        _strip_c_comments_and_strings(p.read_text(encoding="utf-8-sig", errors="replace"), single_quotes=True)
        for p in gml_files
    )
    for ds_kind in ("ds_list", "ds_map", "ds_grid", "ds_priority", "ds_queue", "ds_stack"):
        if re.search(rf"\b{ds_kind}_create\s*\(", full_gml) and not re.search(rf"\b{ds_kind}_destroy\s*\(", full_gml):
            warnings.append(f"GML `{ds_kind}_create` found without matching `{ds_kind}_destroy` in project (memory leak risk)")
    if re.search(r"\bsurface_create\s*\(", full_gml) and not re.search(r"\bsurface_free\s*\(", full_gml):
        warnings.append("GML `surface_create` found without matching `surface_free` in project (VRAM leak risk)")

    return [
        {
            "name": "gamemaker_gml_checks",
            "status": "FAIL" if errors else ("WARN" if warnings else "PASS"),
            "files_checked": len(gml_files) + len(yyp_files),
            "errors": errors,
            "warnings": warnings,
        }
    ]


def validate_custom(
    proj_root: Path,
    files: list[Path],
    which_fn: Callable[[str], str | None] = shutil.which,
    fast: bool = False,
) -> list[dict[str, Any]]:
    errors: list[str] = []
    warnings: list[str] = []
    cpp_files = [p for p in files if p.suffix.lower() in (".c", ".cc", ".cpp", ".h", ".hpp")]
    cmake_txt = ""
    if (proj_root / "CMakeLists.txt").is_file():
        raw_cmake = (proj_root / "CMakeLists.txt").read_text(encoding="utf-8-sig", errors="replace")
        cmake_txt = "\n".join(line.split("#", 1)[0] for line in raw_cmake.splitlines())
    uses_sdl3 = bool(re.search(r"\bSDL3\b", cmake_txt))

    for fpath in cpp_files:
        rel = _norm_path(fpath.relative_to(proj_root))
        txt = _strip_c_comments_and_strings(fpath.read_text(encoding="utf-8-sig", errors="replace"))
        if fpath.suffix.lower() in (".h", ".hpp") and "#pragma once" not in txt and "#ifndef" not in txt:
            warnings.append(f"{rel}: C/C++ header missing `#pragma once` or `#ifndef` guard")
        if uses_sdl3 and re.search(r"\b(?:SDL_QUIT|SDL_WINDOW_SHOWN)\b", txt):
            errors.append(f"{rel}: legacy SDL2 constant (`SDL_QUIT`/`SDL_WINDOW_SHOWN`) used in SDL3 project (use `SDL_EVENT_QUIT`)")

    checks: list[dict[str, Any]] = [
        {
            "name": "custom_cpp_sdl_checks",
            "status": "FAIL" if errors else ("WARN" if warnings else "PASS"),
            "files_checked": len(cpp_files),
            "errors": errors,
            "warnings": warnings,
        }
    ]
    cmake_bin = None if fast else which_fn("cmake")
    build_dir = proj_root / "build"
    if cmake_bin and (build_dir / "CMakeCache.txt").is_file():
        try:
            proc = subprocess.run(
                [cmake_bin, "--build", str(build_dir)],
                cwd=str(proj_root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
                check=False,
            )
            checks.append(
                {
                    "name": "custom_cmake_build",
                    "tier": "compiler",
                    "status": "PASS" if proc.returncode == 0 else "FAIL",
                    "errors": [] if proc.returncode == 0 else [(proc.stderr or proc.stdout).strip()],
                }
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            checks.append({"name": "custom_cmake_build", "tier": "compiler", "status": "FAIL", "errors": [str(exc)]})
    else:
        checks.append(
            {
                "name": "custom_cmake_build",
                "tier": "compiler",
                "status": "SKIPPED",
                "reason": "--fast" if fast else "no build/CMakeCache.txt or cmake in PATH",
            }
        )
    return checks


def scan_luau_security(rel: str, text: str, prefix: str = "") -> tuple[list[str], list[str]]:
    errs: list[str] = []
    warns: list[str] = []
    clean = _strip_lua_comments_and_strings(text)
    if (
        re.search(r"\.OnServerEvent\s*:\s*Connect\b", clean)
        and not re.search(r"\btypeof\s*\(", clean)
        and not re.search(r"\btype\s*\(", clean)
    ):
        errs.append(
            f"{prefix}{rel}: Roblox `OnServerEvent` handler accepts client payload without `typeof()`/`type()` validation"
        )
    if text.strip() and "--!strict" not in text[:200]:
        warns.append(f"{prefix}{rel}: missing `--!strict` Luau typechecking directive")
    return errs, warns


def scan_verse_syntax(rel: str, text: str, prefix: str = "") -> tuple[list[str], list[str]]:
    errs: list[str] = []
    warns: list[str] = []
    clean = _strip_verse_comments_and_strings(text)
    decides_indent: int | None = None
    decides_brace_base: int | None = None
    if_block_indent: int | None = None
    brace_depth = 0
    for lineno, code in enumerate(clean.splitlines(), 1):
        s = code.strip()
        if not s:
            continue
        indent = len(code) - len(code.lstrip(" \t"))
        if decides_indent is not None and indent <= decides_indent:
            decides_indent = None
        if if_block_indent is not None and (indent <= if_block_indent or re.match(r"^(?:then|else)\b", s)):
            if_block_indent = None

        has_decides = "<decides>" in code
        in_failable = (
            has_decides
            or decides_indent is not None
            or decides_brace_base is not None
            or if_block_indent is not None
        )
        # Flag direct `Arr[Index]` assignment/call outside `if (...)`, `if:`, or `<decides>` scope.
        if re.search(r"\b[A-Za-z_][A-Za-z0-9_]*\[[^\]]+\]", code):
            if not (in_failable or re.match(r"^if\b", s) or "option{" in s or "set " in s):
                warns.append(f"{prefix}{rel}:{lineno}: Verse array indexing is failable (`<decides>`) — guard inside `if (...)`")

        open_braces = code.count("{")
        close_braces = code.count("}")
        if has_decides:
            if open_braces > close_braces:
                decides_brace_base = brace_depth
            elif open_braces == 0 and close_braces == 0:
                decides_indent = indent
        if re.match(r"^if\s*:$", s):
            if_block_indent = indent
        brace_depth = max(0, brace_depth + open_braces - close_braces)
        if decides_brace_base is not None and brace_depth <= decides_brace_base:
            decides_brace_base = None
    return errs, warns


def validate_ugc(proj_root: Path, files: list[Path], engine: str = "roblox") -> list[dict[str, Any]]:
    errors: list[str] = []
    warnings: list[str] = []
    checked = 0
    for fpath in files:
        rel = _norm_path(fpath.relative_to(proj_root))
        ext = fpath.suffix.lower()
        if ext in (".luau", ".lua") and engine in ("roblox", "ugc"):
            checked += 1
            txt = fpath.read_text(encoding="utf-8-sig", errors="replace")
            e, w = scan_luau_security(rel, txt)
            errors.extend(e)
            warnings.extend(w)
        elif ext == ".verse" and engine in ("uefn", "ugc"):
            checked += 1
            txt = fpath.read_text(encoding="utf-8-sig", errors="replace")
            e, w = scan_verse_syntax(rel, txt)
            errors.extend(e)
            warnings.extend(w)

    return [
        {
            "name": f"ugc_{engine}_checks",
            "status": "FAIL" if errors else ("WARN" if warnings else "PASS"),
            "files_checked": checked,
            "errors": errors,
            "warnings": warnings,
        }
    ]


def validate_single_engine_file(
    norm_rel: str,
    clean: str,
    root: Path,
    eng: str,
) -> tuple[list[str], list[str]]:
    """Fast O(1) single-file engine/shader/script validator for hooks."""
    errors: list[str] = []
    warnings: list[str] = []
    ext = Path(norm_rel).suffix.lower()

    if ext == ".gd" and eng in ("godot", "none"):
        errors.extend(scan_gdscript_legacy(norm_rel, clean, prefix="GODOT: "))
    elif ext in (".tscn", ".tres") and eng in ("godot", "none"):
        g_root = _find_nearest_godot_root(root, norm_rel)
        errors.extend(scan_godot_ext_resources(norm_rel, clean, g_root, prefix="GODOT: "))
    elif ext == ".gdshader":
        gd_errs = scan_gdshader(norm_rel, clean, prefix="GODOT: ")
        errors.extend(gd_errs)
        from ags.media import check_shader_text

        sh_res = check_shader_text(norm_rel, clean)
        for se in sh_res.get("errors") or []:
            if "unbalanced braces" not in se and "shader_type" not in se:
                errors.append(se)
        warnings.extend(sh_res.get("warnings") or [])
    elif ext in (".shader", ".hlsl", ".usf", ".ush", ".wgsl", ".glsl"):
        from ags.media import check_shader_text

        sh_res = check_shader_text(norm_rel, clean)
        errors.extend(sh_res.get("errors") or [])
        warnings.extend(sh_res.get("warnings") or [])
    elif ext == ".cs":
        if eng == "godot":
            e, w = scan_godot_csharp(norm_rel, clean, prefix="GODOT: ")
            errors.extend(e)
            warnings.extend(w)
        elif eng == "unity":
            clean_cs = _strip_c_comments_and_strings(clean)
            if re.search(r"\b(?:rb|_rb|rigidbody)\.velocity\b", clean_cs, re.I):
                warnings.append(f"UNITY: {norm_rel}: deprecated `Rigidbody.velocity` (use `linearVelocity`)")
            if re.search(
                r"\b(?:UnityEngine\.)?Input\.(?:GetKey(?:Down|Up)?|GetButton(?:Down|Up)?|GetAxis(?:Raw)?|GetMouseButton(?:Down|Up)?)\s*\(",
                clean_cs,
            ):
                warnings.append(f"UNITY: {norm_rel}: legacy `UnityEngine.Input` polling (prefer `InputAction`)")
    elif ext in (".h", ".hpp") and eng in ("unreal", "none"):
        _, hdr_errs, hdr_warns = scan_unreal_header(norm_rel, clean, prefix="UNREAL: ")
        errors.extend(hdr_errs)
        warnings.extend(hdr_warns)
    elif ext == ".rs" and eng in ("bevy", "none"):
        e, w = scan_bevy_rust(norm_rel, clean, prefix="BEVY: ")
        errors.extend(e)
        warnings.extend(w)
    elif ext == ".luau" or (ext == ".lua" and eng == "roblox"):
        e, w = scan_luau_security(norm_rel, clean, prefix="ROBLOX: ")
        errors.extend(e)
        warnings.extend(w)
    elif ext == ".verse":
        e, w = scan_verse_syntax(norm_rel, clean, prefix="UEFN: ")
        errors.extend(e)
        warnings.extend(w)

    from ags.studio_checks import scan_creativity_content

    c_errs, c_warns = scan_creativity_content(norm_rel, clean, root)
    errors.extend(c_errs)
    warnings.extend(c_warns)

    return errors, warnings
