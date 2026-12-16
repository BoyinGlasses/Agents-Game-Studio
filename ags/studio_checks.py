"""Studio v4 deterministic checks (`lfs`, `save-compat`, `l10n`, `assets`, `compliance`, `creativity`, `migrate-v2`, `migrate-v3`)."""

from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

from ags import __version__
from ags.adapters.common import _project_mapping
from ags.config import (
    _preprocess_lines,
    _split_key_value,
    _split_top_level,
    _strip_inline_comment,
    _unquote,
    find_project_root,
    get_yaml_key,
    load_yaml,
    resolve_code_root,
    resolve_config,
    resolve_genres,
)
from ags.media import scan_banned_fonts_in_text
from ags.validators import (
    _match_lua_long_bracket,
    _strip_c_comments_and_strings,
    _strip_gdscript_strings_and_comments,
)

_LFS_HEAVY_EXTS = frozenset({".psd", ".wav", ".ogg", ".fbx", ".glb", ".uasset", ".umap", ".blend", ".mp4", ".hdr", ".exr", ".ktx2"})
_ASSET_NAME_RE = re.compile(r"^[a-z0-9]+_[a-z0-9]+_[a-z0-9_]+_[a-z0-9]+\.[a-z0-9]+$")
_UNREAL_ASSET_NAME_RE = re.compile(
    r"^(?:SM|SK|SKM|SKEL|PHYS|A|AS|AM|ABP|BS|CR|IK|M|MI|MF|MPC|PPM|T|TC|HDR|RT|LUT|S|SW|SC|MSS|SB|ATT|NS|NE|PS|BP|WBP|DA|DT|CT|LS|L|LVL|MAP|F|IA|IMC)_[A-Za-z0-9]+(?:_[A-Za-z0-9]+)*\.[A-Za-z0-9]+$"
)
_ALLOW_PLACEHOLDER_RE = re.compile(r"ags-allow-placeholder\s*:\s*(.+)", re.I)
_BAD_ALLOW_REASONS = frozenset({"reason", "todo", "placeholder", "tbd", "none", "fixme", "wip", "temp"})
_PLACEHOLDER_PRIM_RE = re.compile(
    r"(?:\bPlaceholderTexture2D\b|\bPlaceholderMesh\b|\bWorldGridMaterial\b|Default-Material|/Engine/BasicShapes/"
    r"|GameObject\.CreatePrimitive\s*\(\s*PrimitiveType\.|\b(?:BoxMesh|SphereMesh|CapsuleMesh|BoxGeometry)\b)"
)
_INVISIBLE_COLLIDER_RE = re.compile(r"(?:visible\s*=\s*false\b|\b(?:BoxShape3D|SphereShape3D|CapsuleShape3D|BoxCollider|SphereCollider|CapsuleCollider|UBoxComponent)\b)", re.I)
_TIME_SCALE_ZERO_RE = re.compile(r"\b(?:Engine\.time_scale|Time\.timeScale)\s*=\s*0(?:\.0*)?f?\b")
_TIME_SCALE_NONZERO_RE = re.compile(r"\b(?:Engine\.time_scale|Time\.timeScale)\s*=\s*(?!0(?:\.0*)?f?\b)[^\s;#/]+")
_MENU_SCRIPT_RE = re.compile(r"(?:^|/)(?:main_?menu|pause_?menu|title_?screen)\.[a-z]+$", re.I)
_GAMEPAD_FOCUS_RE = re.compile(r"\b(?:grab_focus|firstSelectedGameObject|SetSelectedGameObject|GetDesiredFocusTarget)\b")
_CREATIVITY_SCAN_EXTS = frozenset(
    {".gd", ".tscn", ".tres", ".cs", ".cpp", ".h", ".hpp", ".rs", ".ts", ".tsx", ".js", ".css", ".uss", ".uxml", ".gml", ".luau", ".lua", ".verse", ".unity", ".prefab"}
)
_VALID_PROVENANCE = frozenset({"human", "ai-assisted", "ai-generated"})
_PLACEHOLDER_RE = re.compile(r"\{([A-Za-z0-9_]+)\}|%([sdif])")
_HARDCODED_UI_RE = re.compile(
    r"""(?:\.(?:text|tooltip_text|placeholder_text|textContent|innerText)\s*=\s*|"""
    r"""(?:\.|->)(?:SetText|set_text)\s*\(\s*(?:FText::FromString\s*\(\s*(?:TEXT\s*\(\s*)?)?)"""
    r"""["']([A-Za-z][^"'{}\n%]{2,})["']"""
)

_SKIP_WALK_DIRS = frozenset(
    {".git", ".ags", ".godot", "Library", "Temp", "Obj", "Binaries", "Intermediate", "DerivedDataCache", "Saved", "node_modules", "__pycache__", "target"}
)


def _walk_pruned(base_dir: Path) -> list[Path]:
    """Walk `base_dir` while pruning `_SKIP_WALK_DIRS` before descending."""
    out: list[Path] = []
    if not base_dir.is_dir():
        return out
    for dirpath, dirnames, filenames in os.walk(base_dir):
        dirnames[:] = sorted(d for d in dirnames if d not in _SKIP_WALK_DIRS)
        cur = Path(dirpath)
        for fname in sorted(filenames):
            out.append(cur / fname)
    return out


def _iter_repo_files(root: Path) -> list[Path]:
    return _walk_pruned(root)


def parse_gitattributes_lfs_patterns(root: Path) -> list[str]:
    """Return glob patterns configured with `filter=lfs` in `.gitattributes`."""
    ga = root / ".gitattributes"
    if not ga.is_file():
        return []
    patterns: list[str] = []
    for raw in ga.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "filter=lfs" in line:
            pat = line.split()[0]
            patterns.append(pat)
    return patterns


def is_lfs_tracked(rel_path: str, lfs_patterns: list[str]) -> bool:
    fname = Path(rel_path).name
    for pat in lfs_patterns:
        if fnmatch.fnmatch(rel_path, pat) or fnmatch.fnmatch(fname, pat):
            return True
    return False


def check_lfs_files(
    root: Path | None = None,
    candidate_rels: list[str] | None = None,
) -> tuple[int, list[str], list[str]]:
    """Evaluate files for Git LFS compliance; returns `(rc, blockers, advisories)`."""
    proj_root = find_project_root(root)
    py_data = load_yaml(proj_root / "project.yaml").data
    thresh_str = get_yaml_key(py_data, "git.lfs_threshold_mb")
    threshold_mb = float(thresh_str) if thresh_str and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", thresh_str) else 5.0
    require_lfs = get_yaml_key(py_data, "git.require_lfs") == "true"
    threshold_bytes = int(threshold_mb * 1024 * 1024)

    lfs_patterns = parse_gitattributes_lfs_patterns(proj_root)
    lfs_configured = bool(lfs_patterns) or require_lfs

    rels = (
        candidate_rels
        if candidate_rels is not None
        else [str(p.relative_to(proj_root)).replace("\\", "/") for p in _iter_repo_files(proj_root)]
    )

    blockers: list[str] = []
    advisories: list[str] = []
    for rel in rels:
        fpath = proj_root / rel
        if not fpath.is_file():
            continue
        size = fpath.stat().st_size
        ext = fpath.suffix.lower()
        tracked = is_lfs_tracked(rel, lfs_patterns)
        if size > threshold_bytes and not tracked:
            mb = size / (1024 * 1024)
            blockers.append(
                f"LFS_BLOCKER: {rel} ({mb:.2f} MB > {threshold_mb:.1f} MB) is not tracked by `filter=lfs` in .gitattributes"
            )
        elif ext in _LFS_HEAVY_EXTS and not tracked:
            if lfs_configured:
                blockers.append(f"LFS_BLOCKER: {rel} ({ext}) lacks `filter=lfs` while LFS policy is active")
            elif ext in {".psd", ".blend", ".fbx", ".uasset", ".umap"} or (ext == ".wav" and size > 1024 * 1024):
                advisories.append(
                    f"LFS_ADVISORY: {rel} is a heavy binary format ({ext}); consider enabling Git LFS (`git lfs track \"*{ext}\"`)"
                )

    return (1 if blockers else 0), blockers, advisories


def run_check_lfs(root: Path | None = None) -> tuple[int, str]:
    rc, blockers, advisories = check_lfs_files(root=root)
    lines = [f"LFS_CHECK: status={'FAIL' if blockers else ('WARN' if advisories else 'PASS')}"]
    lines.extend(blockers)
    lines.extend(advisories)
    return rc, "\n".join(lines) + "\n"


def run_check_save_compat(root: Path | None = None) -> tuple[int, str]:
    """Check golden save versions and adjacent migrator names without executing project code."""
    proj_root = find_project_root(root)
    fixtures_dir = proj_root / "tests" / "fixtures" / "saves"
    code_root, _ = resolve_code_root(proj_root)

    migrator_edges: set[tuple[int, int]] = set()
    mig_re = re.compile(r"\bmigrate_v?([0-9]+)_to_v?([0-9]+)\b", re.I)

    scan_dirs = [proj_root / code_root] if code_root and (proj_root / code_root).is_dir() else []
    if (proj_root / "tests").is_dir():
        scan_dirs.append(proj_root / "tests")

    seen_paths: set[Path] = set()
    for sdir in scan_dirs:
        for fpath in _walk_pruned(sdir):
            if fpath in seen_paths:
                continue
            seen_paths.add(fpath)
            ext = fpath.suffix.lower()
            if ext not in (".gd", ".cs", ".cpp", ".h", ".rs", ".ts", ".lua", ".py", ".gml") or not fpath.is_file():
                continue
            txt = fpath.read_text(encoding="utf-8-sig", errors="replace")
            if not mig_re.search(txt):
                continue
            if ext in (".gd", ".py"):
                txt = _strip_gdscript_strings_and_comments(txt)
            elif ext == ".lua":
                # Lua long strings and comments use matching brackets, e.g. --[=[ ... ]=].
                txt = re.sub(
                    r"""(?:--)?\[(=*)\[.*?\]\1\]|--[^\n]*|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'""",
                    " ", txt, flags=re.S,
                )
            else:
                txt = _strip_c_comments_and_strings(txt)
            for m in mig_re.finditer(txt):
                migrator_edges.add((int(m.group(1)), int(m.group(2))))

    fixture_versions: list[int] = []
    errors: list[str] = []
    if fixtures_dir.is_dir():
        for fp in sorted(fixtures_dir.glob("*.json")):
            rel = str(fp.relative_to(proj_root)).replace("\\", "/")
            try:
                data = json.loads(fp.read_text(encoding="utf-8-sig"))
                ver = data.get("save_version", data.get("version")) if isinstance(data, dict) else None
                if type(ver) is int and ver > 0:
                    fixture_versions.append(ver)
                else:
                    errors.append(f"{rel}: expected a positive integer `save_version` field")
            except Exception as exc:
                errors.append(f"{rel}: invalid JSON save fixture ({exc})")

    if not migrator_edges and not fixture_versions and not errors:
        return 0, "SAVE_COMPAT: NOT ASSESSED (no save migrators or tests/fixtures/saves/*.json found)\n"

    for start, end in sorted(migrator_edges):
        if start < 1 or end != start + 1:
            errors.append(f"SAVE_COMPAT: invalid migrator v{start} -> v{end} (expected positive adjacent versions)")

    all_vers = sorted(set(fixture_versions) | {v for edge in migrator_edges for v in edge})
    # Report each gap once, even when a fixture declares a very large version.
    for start, end in zip(all_vers, all_vers[1:]):
        if (start, start + 1) not in migrator_edges:
            gap = f" through v{end - 1} -> v{end}" if end > start + 1 else ""
            errors.append(f"SAVE_COMPAT: missing monotonic migrator step v{start} -> v{start + 1}{gap}")

    status = "FAIL" if errors else "PASS"
    lines = [
        f"SAVE_COMPAT: status={status} versions={all_vers} migrators={len(migrator_edges)} fixtures={len(fixture_versions)} "
        "tier=STATIC_ONLY",
        "Migration and reload: NOT EXECUTED.",
    ]
    lines.extend(errors)
    return (1 if errors else 0), "\n".join(lines) + "\n"


def _extract_placeholders(text: str) -> set[str]:
    return {m.group(1) or f"%{m.group(2)}" for m in _PLACEHOLDER_RE.finditer(text)}


def _strip_comments_preserve_strings(text: str, ext: str) -> str:
    """Strip line/block comments while preserving string literals and newlines for l10n scanning."""
    out: list[str] = []
    i = 0
    n = len(text)
    if ext in (".gd", ".py"):
        while i < n:
            ch = text[i]
            if ch in ('"', "'"):
                delim = ch * 3 if text.startswith(ch * 3, i) else ch
                out.append(delim)
                i += len(delim)
                while i < n:
                    if text.startswith(delim, i):
                        out.append(delim)
                        i += len(delim)
                        break
                    if text[i] == "\\" and i + 1 < n:
                        out.append(text[i : i + 2])
                        i += 2
                        continue
                    out.append(text[i])
                    if text[i] == "\n" and len(delim) == 1:
                        i += 1
                        break
                    i += 1
            elif ch == "#":
                while i < n and text[i] != "\n":
                    i += 1
            else:
                out.append(ch)
                i += 1
        return "".join(out)

    if ext in (".lua", ".luau"):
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
                    end = text.find(close, i + 2 + eq)
                    stop = n if end < 0 else end + len(close)
                    out.append(text[i:stop])
                    i = stop
                else:
                    out.append(ch)
                    i += 1
            elif ch in ('"', "'"):
                quote = ch
                out.append(ch)
                i += 1
                while i < n:
                    if text[i] == "\\" and i + 1 < n:
                        out.append(text[i : i + 2])
                        i += 2
                        continue
                    out.append(text[i])
                    if text[i] == quote or text[i] == "\n":
                        i += 1
                        break
                    i += 1
            else:
                out.append(ch)
                i += 1
        return "".join(out)

    single_quotes = ext in (".ts", ".tsx", ".js", ".mjs", ".gml")
    backticks = ext in (".ts", ".tsx", ".js", ".mjs")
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
            out.append('@"')
            i += 2
            while i < n:
                if text[i] == '"':
                    if i + 1 < n and text[i + 1] == '"':
                        out.append('""')
                        i += 2
                        continue
                    out.append('"')
                    i += 1
                    break
                out.append(text[i])
                i += 1
        elif ch == '"' or (single_quotes and ch == "'"):
            quote = ch
            out.append(ch)
            i += 1
            while i < n:
                if text[i] == "\\" and i + 1 < n:
                    out.append(text[i : i + 2])
                    i += 2
                    continue
                out.append(text[i])
                if text[i] == quote or text[i] == "\n":
                    i += 1
                    break
                i += 1
        elif backticks and ch == "`":
            out.append(ch)
            i += 1
            while i < n:
                if text[i] == "\\" and i + 1 < n:
                    out.append(text[i : i + 2])
                    i += 2
                    continue
                out.append(text[i])
                if text[i] == "`":
                    i += 1
                    break
                i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def run_check_l10n(root: Path | None = None) -> tuple[int, str]:
    """Check hardcoded UI strings, locale key parity, `{placeholder}` safety, and string freeze."""
    proj_root = find_project_root(root)
    code_root, _ = resolve_code_root(proj_root)
    errors: list[str] = []
    warnings: list[str] = []

    l10n_exts = (".gd", ".cs", ".cpp", ".h", ".hpp", ".ts", ".tsx", ".js", ".mjs", ".lua", ".luau", ".rs")
    if code_root and (proj_root / code_root).is_dir():
        for fpath in _walk_pruned(proj_root / code_root):
            ext = fpath.suffix.lower()
            if not fpath.is_file() or ext not in l10n_exts:
                continue
            rel = str(fpath.relative_to(proj_root)).replace("\\", "/")
            cleaned = _strip_comments_preserve_strings(fpath.read_text(encoding="utf-8-sig", errors="replace"), ext)
            for lineno, line in enumerate(cleaned.splitlines(), 1):
                if any(tok in line for tok in ("tr(", "Localize", "i18n", "LOCTEXT", "NSLOCTEXT")):
                    continue
                if _HARDCODED_UI_RE.search(line):
                    warnings.append(f"L10N_HARDCODED: {rel}:{lineno}: hardcoded UI string assignment")

    locale_dirs = [d for d in (proj_root / "locales", proj_root / "assets" / "locales", proj_root / "localization") if d.is_dir()]
    locale_maps: dict[str, dict[str, str]] = {}
    locale_raw: dict[str, bytes] = {}
    for ldir in locale_dirs:
        for jf in sorted(ldir.glob("*.json")):
            try:
                raw_b = jf.read_bytes()
                obj = json.loads(raw_b.decode("utf-8-sig"))
                if isinstance(obj, dict):
                    locale_maps[jf.stem] = {str(k): str(v) for k, v in obj.items()}
                    locale_raw[jf.stem] = raw_b
            except Exception as exc:
                errors.append(f"L10N_FORMAT: {jf.name}: invalid JSON ({exc})")

    base_lang = (
        next((cand for cand in ("en", "en_US", "en-US", "base") if cand in locale_maps), sorted(locale_maps)[0])
        if locale_maps
        else ""
    )
    base_bytes = locale_raw.get(base_lang, b"")

    if len(locale_maps) >= 2:
        base_dict = locale_maps[base_lang]
        for lang, ldict in sorted(locale_maps.items()):
            if lang == base_lang:
                continue
            missing = sorted(set(base_dict) - set(ldict))
            if missing:
                errors.append(f"L10N_MISSING: locale '{lang}' missing {len(missing)} key(s): {', '.join(missing[:5])}")
            for k in sorted(set(base_dict) & set(ldict)):
                p_base = _extract_placeholders(base_dict[k])
                p_loc = _extract_placeholders(ldict[k])
                if p_base != p_loc:
                    errors.append(
                        f"L10N_PLACEHOLDER: key '{k}' in '{lang}' has placeholders {sorted(p_loc)} != {sorted(p_base)}"
                    )

    freeze_path = proj_root / ".ags" / "state" / "string-freeze.sha256"
    if freeze_path.is_file():
        tokens = freeze_path.read_text(encoding="utf-8-sig", errors="replace").strip().split()
        expected_sha = tokens[0] if tokens else ""
        if not expected_sha:
            errors.append("L10N_FREEZE_INVALID: `.ags/state/string-freeze.sha256` is empty")
        elif not base_bytes:
            errors.append("L10N_FREEZE_BREACH: base locale strings missing while `.ags/state/string-freeze.sha256` is active")
        elif expected_sha != hashlib.sha256(base_bytes).hexdigest():
            errors.append("L10N_FREEZE_BREACH: base locale strings changed while `.ags/state/string-freeze.sha256` is active")

    status = "FAIL" if errors else ("WARN" if warnings else "PASS")
    lines = [f"L10N_CHECK: status={status} locales={len(locale_maps)} errors={len(errors)} warnings={len(warnings)}"]
    lines.extend(errors)
    lines.extend(warnings)
    return (1 if errors else 0), "\n".join(lines) + "\n"


def _parse_manifest_provenance(text: str) -> tuple[bool, bool, list[tuple[int, str, str]]]:
    """Parse Markdown `Provenance` table cells; returns `(has_data_tables, has_prov_table, rows)`."""
    tables: list[list[str]] = []
    cur_table: list[str] = []
    in_fence = False
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith(("```", "~~~")):
            in_fence = not in_fence
            if cur_table:
                tables.append(cur_table)
                cur_table = []
            continue
        if in_fence:
            continue
        if s.startswith("|"):
            if not re.match(r"^\|\s*[-:]+(?:\s*\|\s*[-:]+)*\s*\|?$", s):
                cur_table.append(s)
        elif cur_table:
            tables.append(cur_table)
            cur_table = []
    if cur_table:
        tables.append(cur_table)
    data_tables = [t for t in tables if len(t) > 1]
    if not data_tables:
        return False, False, []
    prov_tables = [t for t in data_tables if any("provenance" in c.strip().lower() for c in t[0].strip("|").split("|"))]
    if not prov_tables:
        return True, False, []
    rows: list[tuple[int, str, str]] = []
    for tbl in prov_tables:
        cols = [c.strip().lower() for c in tbl[0].strip("|").split("|")]
        prov_idx = next((i for i, c in enumerate(cols) if "provenance" in c), -1)
        if prov_idx < 0:
            continue
        for r_idx, row in enumerate(tbl[1:], 2):
            cells = [c.strip() for c in row.strip("|").split("|")]
            raw_prov = cells[prov_idx] if prov_idx < len(cells) else ""
            pval = raw_prov.lower().strip("`* ")
            rows.append((r_idx, raw_prov, pval))
    return True, True, rows


def run_check_assets(root: Path | None = None) -> tuple[int, str]:
    """Validate studio asset naming (`[category]_[context]_[name]_[variant].[ext]`) and AI provenance manifest."""
    proj_root = find_project_root(root)
    errors: list[str] = []
    warnings: list[str] = []

    manifest = proj_root / "design" / "assets" / "asset-manifest.md"
    if manifest.is_file():
        txt = manifest.read_text(encoding="utf-8-sig", errors="replace")
        has_data_tables, has_prov_table, prov_rows = _parse_manifest_provenance(txt)
        if has_data_tables and not has_prov_table:
            errors.append("ASSET_MANIFEST: design/assets/asset-manifest.md is missing mandatory `Provenance` column")
        else:
            for r_idx, raw_prov, pval in prov_rows:
                if pval not in _VALID_PROVENANCE:
                    errors.append(
                        f"ASSET_PROVENANCE: row {r_idx} has invalid provenance '{raw_prov}' (expected: human | ai-assisted | ai-generated)"
                    )

    asset_dirs = [
        d for d in (proj_root / "assets", proj_root / "Assets" / "Art", proj_root / "Assets" / "Audio", proj_root / "Content")
        if d.is_dir()
    ]
    cfg = resolve_config(proj_root)
    is_unreal_proj = (cfg["engine"].get("name") or "").strip().lower().startswith("unreal")
    checked = 0
    seen_files: set[Any] = set()
    media_exts = {
        ".png", ".jpg", ".webp", ".ogg", ".wav", ".mp3", ".fbx", ".glb",
        ".uasset", ".umap", ".gltf", ".hdr", ".exr", ".ktx2", ".ttf", ".otf", ".woff2",
    }
    for adir in asset_dirs:
        for fpath in sorted(adir.rglob("*")):
            if not fpath.is_file() or fpath.suffix.lower() not in media_exts:
                continue
            try:
                st = fpath.stat()
                fkey: Any = (st.st_dev, st.st_ino) if st.st_ino else os.path.normcase(str(fpath.resolve()))
            except OSError:
                fkey = os.path.normcase(str(fpath.resolve()))
            if fkey in seen_files:
                continue
            seen_files.add(fkey)
            rel = str(fpath.relative_to(proj_root)).replace("\\", "/")
            low_rel = rel.lower()
            if low_rel.startswith(
                ("content/collections/", "content/developers/", "design/assets/raw/", "design/art/anchors/", "production/qa/evidence/")
            ):
                continue
            checked += 1
            under_content = low_rel.startswith("content/")
            if under_content or is_unreal_proj:
                valid_name = bool(_UNREAL_ASSET_NAME_RE.match(fpath.name) or _ASSET_NAME_RE.match(fpath.name))
            else:
                valid_name = bool(_ASSET_NAME_RE.match(fpath.name))
            if not valid_name:
                warnings.append(
                    f"ASSET_NAMING: {rel} does not match `[category]_[context]_[name]_[variant].[ext]`"
                )

    status = "FAIL" if errors else ("WARN" if warnings else "PASS")
    lines = [f"ASSET_CHECK: status={status} media_checked={checked} errors={len(errors)} warnings={len(warnings)}"]
    lines.extend(errors)
    lines.extend(warnings)
    return (1 if errors else 0), "\n".join(lines) + "\n"


def run_check_compliance(root: Path | None = None) -> tuple[int, str]:
    """Scan GDDs, config, and manifests for age-rating triggers, gacha odds disclosure, privacy, and AI disclosure."""
    proj_root = find_project_root(root)
    cfg = resolve_config(proj_root)
    genres = set(cfg.get("genres") or [])
    cert_targets = set(cfg.get("cert_targets") or [])
    net_top = (cfg.get("network") or {}).get("topology", "offline")

    gdd_text = ""
    gdd_dir = proj_root / "design" / "gdd"
    if gdd_dir.is_dir():
        gdd_text = "\n".join(p.read_text(encoding="utf-8-sig", errors="replace") for p in sorted(gdd_dir.glob("*.md")))
    low_gdd = gdd_text.lower()

    errors: list[str] = []
    warnings: list[str] = []
    triggers: list[str] = []

    has_gacha = "mobile-idle-gacha" in genres or any(k in low_gdd for k in ("gacha", "lootbox", "loot box", "banner pull"))
    if has_gacha:
        triggers.append("IARC/ESRB/PEGI: In-Game Randomised Items (Gacha/Lootbox)")
        if "odds" not in low_gdd and "probability" not in low_gdd and "drop rate" not in low_gdd:
            errors.append(
                "COMPLIANCE_ODDS: Gacha/lootbox mechanics detected without explicit odds/probability disclosure in GDDs (Apple/Google/Steam/China/JP mandate)"
            )

    if any(k in low_gdd for k in ("casino", "poker", "roulette", "slot machine", "simulated gambling")):
        triggers.append("IARC/PEGI-18: Simulated Gambling trigger")

    if net_top != "offline" or "coop-social-mmo" in genres:
        triggers.append("ESRB/IARC: Users Interact / Online Multiplayer")
        if "privacy" not in low_gdd and not (proj_root / "docs" / "privacy-policy.md").is_file():
            warnings.append("COMPLIANCE_PRIVACY: Online multiplayer/telemetry active — prepare GDPR/COPPA privacy disclosure before store submission")

    manifest = proj_root / "design" / "assets" / "asset-manifest.md"
    if manifest.is_file():
        mtxt = manifest.read_text(encoding="utf-8-sig", errors="replace")
        _, _, prov_rows = _parse_manifest_provenance(mtxt)
        if any(pval in ("ai-generated", "ai-assisted") for _, _, pval in prov_rows) and "steam" in cert_targets:
            triggers.append("Steam Valve AI Disclosure: Pre-Generated AI Content declaration required")

    status = "FAIL" if errors else ("WARN" if warnings else "PASS")
    lines = [f"COMPLIANCE_CHECK: status={status} triggers={len(triggers)} errors={len(errors)} warnings={len(warnings)}"]
    for t in triggers:
        lines.append(f"TRIGGER: {t}")
    lines.extend(errors)
    lines.extend(warnings)
    return (1 if errors else 0), "\n".join(lines) + "\n"


def _migrate_yaml(text: str, target: int, version: str) -> str:
    """Edit only migration-owned fields, retaining comments, quoting and line endings."""
    fields, tabs = _preprocess_lines(text)
    flow = ""
    if fields and not tabs and fields[0][2].startswith("{"):
        if len(fields) != 1:
            raise ValueError("expected a single-line root flow mapping")
        flow = _strip_inline_comment(fields[0][2])
    data = _project_mapping(flow or text)
    source = get_yaml_key(data, "schema_version")
    if source not in ("1", "2", "3"):
        raise ValueError("expected schema_version: 1, 2 or 3")
    if int(source) >= target:
        return text

    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines(keepends=True)
    if flow:
        # Expand only the outer map so block additions belong to the same YAML document.
        number, indent, _ = fields[0]
        entries = _split_top_level(flow[1:-1])
        for index, entry in enumerate(entries):
            if _split_key_value(entry) is None:
                # Compact JSON-style pairs need a space after the colon in block YAML.
                key, sep, value = entry.partition(":")
                if not sep:
                    raise ValueError("expected a key and value in the root flow mapping")
                entries[index] = f"{key}: {value}"
        block = (newline + " " * indent).join(entries)
        lines[number - 1] = lines[number - 1].replace(flow, block, 1)
        text = "".join(lines)
        if _project_mapping(text) != data:
            raise ValueError("cannot safely expand the root flow mapping")
        fields, _ = _preprocess_lines(text)
        lines = text.splitlines(keepends=True)

    framework = data.get("framework")
    if framework is not None and (
        not isinstance(framework, dict) or isinstance(framework.get("version"), (dict, list))
    ):
        raise ValueError("project.yaml: expected a framework mapping with a scalar version")
    old_version = get_yaml_key(data, "framework.version")
    ct = get_yaml_key(data, "platform.cert_tier")
    add_targets = (
        source == "1" and ct in ("steam", "itch")
        and "cert_targets" not in data and "cert_targets" not in data["platform"]
    )

    def replace_scalar(field: str, old: str, new: str) -> str:
        key, _, value = field.partition(":")
        raw = _strip_inline_comment(value).strip()
        if raw.startswith(("&", "*", "!")):
            raise ValueError(f"project.yaml: use a plain value without anchors, aliases or tags for {key.strip()}")
        if raw not in (old, f"'{old}'", f'"{old}"'):
            raise ValueError(f"cannot safely update {key.strip()}")
        return key + ":" + value.replace(old, new, 1)

    # Use the first child indentation to exclude nested maps, list entries and block scalars.
    root_indent = fields[0][1]
    section = ""
    child_indent = None
    for i, (number, indent, body) in enumerate(fields):
        key, raw = _split_key_value(body) or ("", "")
        key, _ = _unquote(key)
        line = lines[number - 1]
        if indent == root_indent:
            section = key
            child_indent = fields[i + 1][1] if i + 1 < len(fields) else None
            value = _strip_inline_comment(raw).strip()
            if key == "schema_version":
                line = replace_scalar(line, source, str(target))
            elif key == "framework" and old_version and value.startswith("{"):
                offset = line.index("{") + 1
                for part in _split_top_level(value[1:-1]):
                    start = line.index(part, offset)
                    if part.partition(":")[0].strip() in ("version", "'version'", '"version"'):
                        line = line[:start] + replace_scalar(part, old_version, version) + line[start + len(part):]
                        break
                    offset = start + len(part)
            elif key == "platform" and add_targets:
                if value.startswith("{"):
                    line = line.replace("{", f"{{cert_targets: [{ct}], ", 1)
                elif child_indent is not None and child_indent > root_indent:
                    line += " " * child_indent + f"cert_targets: [{ct}]" + newline
        elif section == "framework" and indent == child_indent and key == "version" and old_version:
            line = replace_scalar(line, old_version, version)
        lines[number - 1] = line

    # Chain v1 -> v2 structural additions if upgrading from v1
    additions = []
    if source == "1":
        if "genres" not in data:
            genres, _ = resolve_genres(data)
            additions.append(f"genres: [{', '.join(genres)}]")
        if get_yaml_key(data, "platform.online") == "true" and "network" not in data:
            additions.extend(["network:", "  topology: dedicated-server"])
    if target == 3 and "creative" not in data:
        additions.extend([
            "", "creative:",
            '  # dimension: "2d"  # set to 2d | 2.5d | 3d',
            '  style_bible: "design/art/style-bible.yaml"',
            "  allow_placeholders_in_stages: [concept, systems-design, technical-setup, pre-production]",
        ])
    updated = "".join(lines)
    if additions:
        if not updated.endswith("\n"):
            updated += newline
        updated += newline.join(" " * root_indent + s if s else s for s in additions) + newline
    result = _project_mapping(updated)
    if (
        get_yaml_key(result, "schema_version") != str(target)
        or (old_version and get_yaml_key(result, "framework.version") != version)
    ):
        raise ValueError("cannot safely update schema_version and framework.version")
    return updated


def _migrate_config(target: int, dry_run: bool, root: Path | None) -> tuple[int, str]:
    py_path = find_project_root(root) / "project.yaml"
    label = f"MIGRATE_V{target}"
    if not py_path.is_file():
        return 1, f"{label}: project.yaml not found.\n"
    version = "3.0.0" if target == 2 else __version__
    try:
        orig = py_path.read_bytes().decode("utf-8")
        updated = _migrate_yaml(orig, target, version)
        if dry_run:
            return 0, f"DRY RUN — migrate-v{target} preview:\n" + updated
        if updated == orig:
            return 0, f"{label}: project.yaml already at schema_version: {target} or newer.\n"
        from ags.init_cmd import _atomic_write_bytes

        _atomic_write_bytes(py_path, updated.encode("utf-8"))
    except (ValueError, OSError) as exc:
        return 1, f"{label}: {exc}\n"
    return 0, f"{label}: upgraded project.yaml to schema_version: {target} (AGS v{version}).\n"


def migrate_v2_config(dry_run: bool = False, root: Path | None = None) -> tuple[int, str]:
    """Upgrade `project.yaml` from `schema_version: 1` (v2.0) to `schema_version: 2` (v3.0)."""
    return _migrate_config(2, dry_run, root)


def _has_valid_allow_placeholder(lines: list[str], idx0: int) -> bool:
    for check_i in (idx0, idx0 - 1):
        if 0 <= check_i < len(lines):
            m = _ALLOW_PLACEHOLDER_RE.search(lines[check_i])
            if m:
                reason = re.sub(r"[\s<>\"'\[\]()#*;/]+", " ", m.group(1)).strip().lower()
                if len(reason) >= 4 and reason not in _BAD_ALLOW_REASONS and not re.match(r"^(?:todo|placeholder|reason)\b", reason):
                    return True
    return False


def _is_creativity_exempt_path(rel: str) -> bool:
    low = rel.replace("\\", "/").lower()
    return (
        low.startswith(("prototypes/", "tests/", "assets/tests/", "addons/ags_bridge/"))
        or "/tests/" in low
    )


def _scan_tscn_color_rects(rel: str, lines: list[str]) -> list[tuple[int, str]]:
    """Stateful Godot .tscn ColorRect scanner exempting UI/CanvasLayer and ShaderMaterial post-process rects."""
    shader_sub_ids: set[str] = set()
    shader_ext_ids: set[str] = set()
    node_types: dict[str, str] = {}
    sections: list[tuple[int, str, str, str, list[str]]] = []
    cur_node: tuple[int, str, str, str, list[str]] | None = None
    for idx0, raw in enumerate(lines):
        s = raw.strip()
        if s.startswith(("[sub_resource ", "[ext_resource ")):
            if cur_node is not None:
                sections.append(cur_node)
                cur_node = None
            mt = re.search(r'type="([^"]+)"', s)
            mi = re.search(r'id=(?:"([^"]+)"|([A-Za-z0-9_]+))', s)
            if mt and mi and mt.group(1) == "ShaderMaterial":
                rid = mi.group(1) or mi.group(2)
                if s.startswith("[sub_resource "):
                    shader_sub_ids.add(rid)
                else:
                    shader_ext_ids.add(rid)
            continue
        if s.startswith("[node "):
            if cur_node is not None:
                sections.append(cur_node)
            m_name = re.search(r'name="([^"]+)"', s)
            m_type = re.search(r'type="([^"]+)"', s)
            m_parent = re.search(r'parent="([^"]+)"', s)
            nname = m_name.group(1) if m_name else ""
            ntype = m_type.group(1) if m_type else ""
            nparent = m_parent.group(1) if m_parent else ""
            npath = "." if not nparent else (nname if nparent == "." else f"{nparent}/{nname}")
            if ntype:
                node_types[npath] = ntype
            cur_node = (idx0, nname, ntype, nparent, [])
            continue
        if s.startswith("["):
            if cur_node is not None:
                sections.append(cur_node)
                cur_node = None
            continue
        if cur_node is not None:
            cur_node[4].append(raw)
    if cur_node is not None:
        sections.append(cur_node)

    hits: list[tuple[int, str]] = []
    ui_types = {"CanvasLayer", "Control", "Panel", "MarginContainer", "CenterContainer", "VBoxContainer", "HBoxContainer", "SubViewport"}
    gameplay_types = {"CharacterBody2D", "RigidBody2D", "Area2D", "StaticBody2D", "Node2D"}
    ui_short_tokens = frozenset({"ui", "hud", "dim", "dimmer"})
    ui_word_re = re.compile(r"[A-Z]+(?=[A-Z][a-z]|[^A-Za-z]|$)|[A-Z]?[a-z]+")
    ui_long_re = re.compile(r"(?:menu|postprocess|post_process|transition|fade|vignette|overlay|backdrop|screen)", re.I)

    def _is_ui_name(label: str) -> bool:
        if ui_long_re.search(label):
            return True
        return any(tok.lower() in ui_short_tokens for tok in ui_word_re.findall(label))

    for idx0, nname, ntype, nparent, body in sections:
        if ntype != "ColorRect":
            continue
        if _has_valid_allow_placeholder(lines, idx0):
            continue
        btxt = "\n".join(body)
        if re.search(r"\bvisible\s*=\s*false\b", btxt, re.I):
            continue
        if "ShaderMaterial" in btxt:
            continue
        m_mat = re.search(r'material\s*=\s*(SubResource|ExtResource)\(\s*(?:"([^"]+)"|([A-Za-z0-9_]+))\s*\)', btxt)
        if m_mat:
            rid = m_mat.group(2) or m_mat.group(3)
            if (m_mat.group(1) == "SubResource" and rid in shader_sub_ids) or (m_mat.group(1) == "ExtResource" and rid in shader_ext_ids):
                continue
        # Walk ancestor chain from nparent up to "."
        anc_paths: list[str] = []
        if nparent:
            cur_p = nparent
            while cur_p and cur_p != ".":
                anc_paths.append(cur_p)
                cur_p = cur_p.rsplit("/", 1)[0] if "/" in cur_p else "."
            anc_paths.append(".")
        anc_types = [node_types.get(p, "") for p in anc_paths]
        if any(t in ui_types for t in anc_types):
            continue
        if _is_ui_name(nname) or any(_is_ui_name(p) for p in anc_paths):
            continue
        if any(t in gameplay_types for t in anc_types):
            hits.append((idx0 + 1, f"{rel}:{idx0 + 1}: gameplay ColorRect '{nname}' under {anc_types[0] or 'Node2D'} without ShaderMaterial"))
    return hits


def _extract_call_args(text: str, start_idx: int) -> list[str]:
    """Extract top-level comma-separated arguments inside balanced parentheses starting after `(`."""
    depth = 1
    in_quote: str | None = None
    escaped = False
    buf: list[str] = []
    args: list[str] = []
    for ch in text[start_idx:]:
        if in_quote:
            buf.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == in_quote:
                in_quote = None
            continue
        if ch in ("'", '"'):
            in_quote = ch
            buf.append(ch)
        elif ch in "([{":
            depth += 1
            buf.append(ch)
        elif ch in ")]}":
            depth -= 1
            if depth == 0:
                break
            buf.append(ch)
        elif ch == "," and depth == 1:
            part = "".join(buf).strip()
            if part:
                args.append(part)
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        args.append(tail)
    return args


def _creativity_exempt_reason(cfg: dict[str, Any]) -> str | None:
    """Return an explicit exemption reason when creativity checks do not apply, else None."""
    rigor = cfg["values"].get("rigor") or "minimal"
    raw_stage = cfg["values"].get("project.stage")
    if not raw_stage:
        return "project.stage is unset"
    if rigor == "minimal":
        return "rigor=minimal"
    norm_stage = str(raw_stage).strip().lower().replace("_", "-").replace(" ", "-")
    creative_cfg = cfg.get("creative") or {}
    allow_stages = set(
        creative_cfg.get("allow_placeholders_in_stages")
        or ("concept", "systems-design", "technical-setup", "pre-production")
    )
    if norm_stage in allow_stages:
        return f"stage '{norm_stage}' is in allow_placeholders_in_stages"
    return None


def scan_creativity_content(
    rel: str,
    text: str,
    root: Path,
    cfg: dict[str, Any] | None = None,
) -> tuple[list[str], list[str]]:
    """Context-aware single-file creativity scanner (placeholders, scoped slop fonts, hitstop deadlock, gamepad focus)."""
    norm_rel = rel.replace("\\", "/")
    if _is_creativity_exempt_path(norm_rel):
        return [], []
    ext = Path(norm_rel).suffix.lower()
    if ext not in _CREATIVITY_SCAN_EXTS:
        return [], []

    resolved = cfg or resolve_config(root)
    if _creativity_exempt_reason(resolved) is not None:
        return [], []
    rigor = resolved["values"].get("rigor") or "minimal"
    creative_cfg = resolved.get("creative") or {}

    prefix = "CREATIVITY_BLOCKER" if rigor == "full" else "CREATIVITY_ADVISORY"
    findings: list[str] = []
    advisories: list[str] = []
    lines = text.splitlines()

    # 1. Stateful .tscn ColorRect + placeholder primitives
    if ext == ".tscn":
        for _ln, msg in _scan_tscn_color_rects(norm_rel, lines):
            findings.append(f"{prefix}: {msg}")

    for idx0, raw in enumerate(lines):
        s = raw.strip()
        if not s or s.startswith(("//", "#", "/*", "*", "--")) or _INVISIBLE_COLLIDER_RE.search(raw):
            continue
        if _has_valid_allow_placeholder(lines, idx0):
            continue
        m_prim = _PLACEHOLDER_PRIM_RE.search(raw)
        if m_prim:
            tok = m_prim.group(0)
            window = "\n".join(lines[idx0 : min(len(lines), idx0 + 4)])
            if "CreatePrimitive" in tok and re.search(r"\b(?:sharedMaterial|material)\s*=", window):
                continue
            if tok in ("BoxMesh", "SphereMesh", "CapsuleMesh", "BoxGeometry") and re.search(
                r"(?:albedo_texture|ShaderMaterial|map\s*:|texture\s*:)", window, re.I
            ):
                continue
            findings.append(f"{prefix}: {norm_rel}:{idx0 + 1}: visible placeholder primitive `{tok}` in production")

    # 2. Property-scoped banned default fonts
    banned_fonts = creative_cfg.get("banned_default_fonts")
    for fhit in scan_banned_fonts_in_text(norm_rel, text, banned_fonts):
        m_ln = re.search(r":(\d+):", fhit)
        ln_i = int(m_ln.group(1)) - 1 if m_ln else -1
        if ln_i >= 0 and _has_valid_allow_placeholder(lines, ln_i):
            continue
        findings.append(f"{prefix}: {fhit}")

    # 3. Hitstop time_scale = 0 + scaled timer infinite-deadlock guard
    for idx0, raw in enumerate(lines):
        s_raw = raw.strip()
        if not s_raw or s_raw.startswith(("//", "#", "/*", "*", "--")):
            continue
        m_zero = _TIME_SCALE_ZERO_RE.search(raw)
        if m_zero and not _has_valid_allow_placeholder(lines, idx0):
            end_i = min(len(lines), idx0 + 25)
            for j in range(idx0, end_i):
                ln_j = lines[j]
                if j > idx0 and re.match(r"^\s*(?:func|def|public|private|protected|void|IEnumerator|async)\b", ln_j):
                    break
                if j > idx0 and ln_j.strip().startswith(("//", "#", "/*", "*", "--")):
                    continue
                scan_seg = ln_j[m_zero.end():] if j == idx0 else ln_j
                m_restore = _TIME_SCALE_NONZERO_RE.search(scan_seg)
                scan_ln = scan_seg[: m_restore.start()] if m_restore else scan_seg
                found_deadlock = False
                for m_ct in re.finditer(r"\bcreate_timer\s*\(", scan_ln):
                    args = _extract_call_args(scan_ln, m_ct.end())
                    has_ignore = any(re.search(r"\bignore_time_scale\s*=\s*true\b", a, re.I) for a in args) or (
                        len(args) >= 4 and args[3].lower() == "true"
                    )
                    if not has_ignore:
                        findings.append(
                            f"{prefix}: {norm_rel}:{j + 1}: hitstop deadlock — `time_scale = 0` paired with scaled `create_timer(...)` (use local hitstop or `ignore_time_scale=true`)"
                        )
                        found_deadlock = True
                        break
                if found_deadlock:
                    break
                if re.search(r"\bnew\s+WaitForSeconds\s*\(", scan_ln):
                    findings.append(
                        f"{prefix}: {norm_rel}:{j + 1}: hitstop deadlock — `Time.timeScale = 0` paired with scaled `WaitForSeconds(...)` (use `WaitForSecondsRealtime` or local hitstop)"
                    )
                    break
                if m_restore:
                    break

    # 4. Gamepad focus advisory on main/pause menu scripts
    if _MENU_SCRIPT_RE.search(norm_rel) and not _GAMEPAD_FOCUS_RE.search(text):
        advisories.append(
            f"CREATIVITY_ADVISORY: {norm_rel}: menu script missing initial gamepad focus call (`grab_focus` / `firstSelectedGameObject` / `GetDesiredFocusTarget`)"
        )

    if rigor == "full":
        return findings, advisories
    return [], findings + advisories


def run_check_creativity(root: Path | None = None) -> tuple[int, str]:
    """Run context-aware creativity checks across `code_root` and UI/scene files."""
    proj_root = find_project_root(root)
    cfg = resolve_config(proj_root)
    exempt_reason = _creativity_exempt_reason(cfg)
    if exempt_reason is not None:
        return (
            0,
            f"CREATIVITY_CHECK: status=EXEMPT assessed=false files_checked=0 errors=0 warnings=0 reason={exempt_reason}\n",
        )
    code_root, _ = resolve_code_root(proj_root)
    scan_dirs: list[Path] = []
    for d in ((proj_root / code_root) if code_root else None, proj_root / "scenes", proj_root / "ui", proj_root / "assets" / "ui", proj_root / "Assets" / "UI"):
        if d is not None and d.is_dir() and d not in scan_dirs:
            scan_dirs.append(d)
    if not scan_dirs:
        scan_dirs = [proj_root]

    errors: list[str] = []
    warnings: list[str] = []
    checked = 0
    seen: set[Path] = set()
    for sdir in scan_dirs:
        for fpath in _walk_pruned(sdir):
            if not fpath.is_file() or fpath in seen:
                continue
            if fpath.suffix.lower() not in _CREATIVITY_SCAN_EXTS:
                continue
            seen.add(fpath)
            rel = str(fpath.relative_to(proj_root)).replace("\\", "/")
            if _is_creativity_exempt_path(rel):
                continue
            checked += 1
            txt = fpath.read_text(encoding="utf-8-sig", errors="replace")
            e, w = scan_creativity_content(rel, txt, proj_root, cfg=cfg)
            errors.extend(e)
            warnings.extend(w)

    if checked == 0:
        return (
            0,
            "CREATIVITY_CHECK: status=NOT_ASSESSED assessed=false files_checked=0 errors=0 warnings=0 "
            "reason=no scannable source files found\n",
        )
    status = "FAIL" if errors else ("WARN" if warnings else "PASS")
    lines = [f"CREATIVITY_CHECK: status={status} files_checked={checked} errors={len(errors)} warnings={len(warnings)}"]
    lines.extend(errors)
    lines.extend(warnings)
    return (1 if errors else 0), "\n".join(lines) + "\n"


def migrate_v3_config(dry_run: bool = False, root: Path | None = None) -> tuple[int, str]:
    """Upgrade `project.yaml` idempotently from `schema_version: 1|2` to `schema_version: 3` (AGS v4)."""
    return _migrate_config(3, dry_run, root)
