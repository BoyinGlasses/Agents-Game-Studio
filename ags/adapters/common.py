"""Common project assembly, manifest-tracked non-destructive sync, and `.ags/cli.py` bundler."""

from __future__ import annotations

import base64
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from functools import lru_cache
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path
from types import ModuleType
from typing import Any

from ags import PACKAGE_NAME, __version__
from ags.adapters import ENGINE_PACK_MAP
from ags.config import (
    _BLOCK_SCALAR_RE, _parse_block, _preprocess_lines, _split_key_value, _split_top_level, _strip_inline_comment,
    _unquote, get_nested, load_yaml, normalize_genre, parse_frontmatter, parse_yaml_with_diagnostics,
)
from ags.roles import CORE_ROLES

_ENGINE_DISPLAY = {
    "godot": "Godot",
    "unity": "Unity",
    "unreal": "Unreal",
    "web": "Web",
    "bevy": "Bevy",
    "love2d": "Love2D",
    "defold": "Defold",
    "gamemaker": "GameMaker",
    "custom": "Custom",
    "roblox": "Roblox",
    "uefn": "UEFN",
}

_ENGINE_CODE_ROOT = {
    "godot": "src",
    "unity": "Assets",
    "unreal": "Source",
    "web": "src",
    "bevy": "src",
    "love2d": "src",
    "defold": "main",
    "gamemaker": "scripts",
    "custom": "src",
    "roblox": "src",
    "uefn": "Content",
}

_DEFAULT_PROJECT_YAML = f"""\
# Agents Game Studio (AGS v4) project configuration — single source of truth.
# Local personal overrides belong in `project.local.yaml` (gitignored).
# Run `python .ags/cli.py preflight ags-start` or `ags-settings` to inspect resolved config.

schema_version: 3

framework:
  version: {__version__}
"""

_DEFAULT_GITIGNORE = """\
# === AGS Local & Ephemeral State ===
project.local.yaml
.ags/state/
production/session-logs/
production/session-state/
.scratch/
__pycache__/
*.pyc
.DS_Store
Thumbs.db
"""

_ENGINE_GITIGNORE: dict[str, str] = {
    "godot": (
        "\n# === Godot 4 ===\n"
        ".godot/*\n"
        "!.godot/global_script_class_cache.cfg\n"
        ".mono/\n"
        "*.translation\n"
    ),
    "unity": (
        "\n# === Unity ===\n"
        "[Ll]ibrary/\n"
        "[Tt]emp/\n"
        "[Oo]bj/\n"
        "[Bb]uild/\n"
        "[Bb]uilds/\n"
        "[Ll]ogs/\n"
        "[Uu]ser[Ss]ettings/\n"
        "[Mm]emoryCaptures/\n"
        ".vs/\n"
        "*.csproj\n"
        "*.sln\n"
        "*.unityproj\n"
    ),
    "unreal": (
        "\n# === Unreal Engine 5 ===\n"
        "Binaries/\n"
        "DerivedDataCache/\n"
        "Intermediate/\n"
        "Saved/\n"
        "Build/\n"
        ".vs/\n"
        "*.VC.db\n"
        "*.sln\n"
    ),
    "web": "\n# === Web / TypeScript ===\nnode_modules/\ndist/\n.vite/\n",
    "bevy": "\n# === Bevy / Rust ===\ntarget/\n",
    "love2d": "\n# === Love2D ===\n*.love\nbuild/\n",
    "defold": "\n# === Defold ===\nbuild/\n.internal/\n",
    "gamemaker": "\n# === GameMaker ===\n*.yyz\nCache/\n",
    "custom": "\n# === C/C++ CMake ===\nbuild/\ncmake-build-*/\nout/\n",
    "roblox": "\n# === Roblox Rojo ===\nsourcemap.json\n*.rbxlx.lock\n",
    "uefn": "\n# === UEFN Verse ===\n.urc/\nIntermediate/\n",
}

_DEFAULT_GITATTRIBUTES = """\
# Normalize text line endings and protect binary game assets from EOL corruption
* text=auto eol=lf
*.bat text eol=crlf
*.cmd text eol=crlf
*.png binary
*.jpg binary
*.webp binary
*.ogg binary
*.wav binary
*.mp3 binary
*.fbx binary
*.glb binary
*.uasset binary
*.umap binary
*.ttf binary
*.otf binary
*.woff2 binary
*.hdr binary
*.exr binary
*.ktx2 binary
"""

_LFS_GITATTRIBUTES = """\
# Git LFS rules enabled via `ags init --lfs`
* text=auto eol=lf
*.bat text eol=crlf
*.cmd text eol=crlf
*.png filter=lfs diff=lfs merge=lfs -text
*.jpg filter=lfs diff=lfs merge=lfs -text
*.webp filter=lfs diff=lfs merge=lfs -text
*.psd filter=lfs diff=lfs merge=lfs -text
*.blend filter=lfs diff=lfs merge=lfs -text
*.ogg filter=lfs diff=lfs merge=lfs -text
*.wav filter=lfs diff=lfs merge=lfs -text
*.mp3 filter=lfs diff=lfs merge=lfs -text
*.mp4 filter=lfs diff=lfs merge=lfs -text
*.fbx filter=lfs diff=lfs merge=lfs -text
*.glb filter=lfs diff=lfs merge=lfs -text
*.uasset filter=lfs diff=lfs merge=lfs -text
*.umap filter=lfs diff=lfs merge=lfs -text
*.hdr filter=lfs diff=lfs merge=lfs -text
*.exr filter=lfs diff=lfs merge=lfs -text
*.ktx2 filter=lfs diff=lfs merge=lfs -text
*.ttf binary
*.otf binary
*.woff2 binary
"""


def _render_gitignore(engine: str) -> str:
    return _DEFAULT_GITIGNORE + _ENGINE_GITIGNORE.get(engine, "")


_BUNDLE_TEMPLATE = '''#!/usr/bin/env python3
"""Standalone Agents Game Studio (AGS) v4 CLI."""
import base64, importlib.abc, importlib.util, json, marshal, os, sys
from pathlib import Path
from types import CodeType
try:
    import bz2
except ImportError:
    raise SystemExit("Cannot run .ags/cli.py. Use a Python 3.10+ build with bz2 support.") from None

_SHA = __BUNDLE_SHA__
_KEYS = frozenset(__MODULE_KEYS__.split())
_BUNDLED_PAYLOAD = __MODULES_B85__
_BUNDLED_MODULES = _CORE_FILES = None
_MAG = importlib.util.MAGIC_NUMBER
_TAG = f"py{sys.version_info[0]}{sys.version_info[1]}-{_SHA}"

def _unpack():
    global _BUNDLED_MODULES, _CORE_FILES
    if _BUNDLED_MODULES is None:
        meta, _, blob = bz2.decompress(base64.b85decode(_BUNDLED_PAYLOAD.encode("ascii"))).partition(b"\\0")
        idx, _CORE_FILES = json.loads(meta.decode("utf-8"))
        _BUNDLED_MODULES, pos = {}, 0
        for k, n in idx:
            _BUNDLED_MODULES[k], pos = blob[pos : pos + n].decode("utf-8"), pos + n
    return _BUNDLED_MODULES, _CORE_FILES

def _cache_dir():
    try:
        d = Path(__file__).resolve().parent
        st = d / "state"
        if d.name != ".ags" or not st.is_dir():
            return None
        cd = st / "__pycache__"
        if not cd.is_dir():
            if sys.dont_write_bytecode:
                return None
            cd.mkdir(exist_ok=True)
        return cd
    except Exception:
        return None

_CDIR = _cache_dir()

class _BundledLoader(importlib.abc.Loader):
    def __init__(self, name, key, pkg):
        self.name, self.key, self.pkg = name, key, pkg
    def create_module(self, spec):
        return None
    def _code(self, fn):
        pyc = (_CDIR / f"{self.name}.{_TAG}.pyc") if _CDIR else None
        if pyc:
            try:
                raw = pyc.read_bytes()
                if len(raw) > 16 and raw[:4] == _MAG:
                    c = marshal.loads(raw[16:])
                    if isinstance(c, CodeType):
                        return c
            except (OSError, EOFError, ValueError, TypeError):
                pass
        c = compile(_unpack()[0][self.key], fn, "exec")
        if pyc and not sys.dont_write_bytecode:
            tmp = _CDIR / f".{self.name}.{_TAG}.{os.getpid()}.{id(self)}.tmp"
            try:
                tmp.write_bytes(_MAG + b"\\x00" * 12 + marshal.dumps(c))
                os.replace(tmp, pyc)
            except OSError:
                try:
                    tmp.unlink()
                except OSError:
                    pass
        return c
    def exec_module(self, mod):
        mod.__file__ = f"<ags-bundle:{self.name}>"
        if self.pkg:
            mod.__path__, mod.__package__ = [mod.__file__], self.name
        else:
            mod.__package__ = self.name.rpartition(".")[0]
        exec(self._code(mod.__file__), mod.__dict__)

class _BundledFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name != "ags" and not name.startswith("ags."):
            return None
        rel = name.replace(".", "/")[4:]
        for stem, pkg in ((f"{rel}/__init__" if rel else "__init__", True), (rel, False)):
            if stem and stem in _KEYS:
                return importlib.util.spec_from_loader(name, _BundledLoader(name, f"ags/{stem}.py", pkg), is_package=pkg)
        return None

def main():
    if not any(isinstance(f, _BundledFinder) for f in sys.meta_path):
        sys.meta_path.insert(0, _BundledFinder())
    import ags
    ags._IS_BUNDLED = True
    ags._EMBEDDED_LOADER = _unpack
    from ags.__main__ import main as cli_main
    return cli_main()

if __name__ == "__main__":
    raise SystemExit(main())
else:
    _unpack()
'''


@dataclass
class RoleSpec:
    """Normalized agent/lens definition loaded from core/agents/ or .ags/roles/."""

    name: str
    description: str
    sandbox_mode: str
    model_reasoning_effort: str
    body: str
    category: str  # "core" | "engine" | "lens"
    meta: dict[str, Any]


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _snapshot_tree(root: Path, pattern: str = "*") -> dict[str, bytes]:
    if not root.is_dir():
        return {}
    out: dict[str, bytes] = {}
    for p in sorted(root.rglob(pattern)):
        rel_p = p.relative_to(root)
        if "__pycache__" in rel_p.parts or p.suffix == ".pyc" or p.name in (".DS_Store", "Thumbs.db"):
            continue
        if p.is_file():
            out[str(rel_p).replace("\\", "/")] = p.read_bytes()
    return out


def resolve_python_command(for_windows: bool | None = None) -> str:
    """Resolve a runnable Python CLI command across Windows (python/py) and POSIX (python3/python)."""
    win = (os.name == "nt") if for_windows is None else for_windows
    if not win:
        if os.name != "nt":
            for cand in ("python3", "python"):
                if shutil.which(cand):
                    return cand
        return "python3"

    if os.name == "nt":
        for cand in ("python", "py", "python3"):
            resolved = shutil.which(cand)
            if not resolved:
                continue
            if "windowsapps" in resolved.lower():
                try:
                    probe = subprocess.run(
                        [cand, "-c", "import sys"],
                        capture_output=True,
                        timeout=3,
                        check=False,
                    )
                    if probe.returncode != 0:
                        continue
                except OSError:
                    continue
            return cand
        if sys.executable:
            return f'"{sys.executable}"' if " " in sys.executable else sys.executable
    return "python"


def build_hook_command(
    python_bin: str,
    harness: str,
    event: str,
    fallback_expr: str | None = None,
    env_root_var: str | None = None,
) -> str:
    """Build a CWD-preserving one-line Python hook command invoking `.ags/cli.py` with `--root`."""
    imports = "import json,os,runpy,sys;from pathlib import Path;" if fallback_expr else "import os,runpy,sys;from pathlib import Path;"
    if env_root_var:
        cands_stmt = (
            f"r=os.environ.get('{env_root_var}');"
            "cands=([Path(r)] if r else [])+[Path.cwd(),*Path.cwd().parents];"
            "p=next((d/'.ags/cli.py' for d in cands if (d/'.ags/cli.py').is_file()),None);"
        )
    else:
        cands_stmt = (
            "p=next((d/'.ags/cli.py' for d in (Path.cwd(),*Path.cwd().parents) if (d/'.ags/cli.py').is_file()),None);"
        )
    exec_tuple = (
        f"(setattr(sys,'argv',[str(p),'hook','--harness','{harness}','--root',str(p.parent.parent),'{event}']),"
        "runpy.run_path(str(p),run_name='__main__'))"
    )
    if fallback_expr:
        tail = f"sys.stdout.write(json.dumps({fallback_expr})) if p is None else {exec_tuple}"
    else:
        tail = f"p and {exec_tuple}"
    cmd = f'{python_bin} -c "{imports}{cands_stmt}{tail}"'
    if python_bin.startswith('"') and python_bin.endswith('"'):
        return f'"{cmd}"'
    return cmd


def collect_ags_sources() -> dict[str, str]:
    """Collect all Python source modules under `ags/` for standalone bundling."""
    import ags as ags_pkg

    embedded = getattr(ags_pkg, "_EMBEDDED_MODULES", None)
    if not embedded:
        loader = getattr(ags_pkg, "_EMBEDDED_LOADER", None)
        if callable(loader):
            embedded, core = loader()
            ags_pkg._EMBEDDED_MODULES = embedded
            ags_pkg._EMBEDDED_CORE = core
    if isinstance(embedded, dict) and embedded:
        return {k: v for k, v in embedded.items() if k != "ags/build.py"}

    ags_dir = Path(__file__).resolve().parents[1]
    sources: dict[str, str] = {}
    for py_file in sorted(ags_dir.rglob("*.py")):
        rel_py = py_file.relative_to(ags_dir)
        if "__pycache__" in rel_py.parts:
            continue
        rel = "ags/" + str(rel_py).replace("\\", "/")
        if rel == "ags/build.py":
            continue
        sources[rel] = py_file.read_text(encoding="utf-8")
    return sources


def _require_bz2() -> ModuleType:
    try:
        import bz2
    except ImportError:
        raise ValueError("Cannot build .ags/cli.py. Use a Python 3.10+ build with bz2 support.") from None
    return bz2


@lru_cache(maxsize=64)
def _compact_bundle_source(src: str) -> str:
    """Strip comments, non-code blank lines, and standalone docstrings for standalone CLI bundling."""
    import ast
    import io
    import tokenize

    try:
        tree = ast.parse(src)
        tokens = list(tokenize.generate_tokens(io.StringIO(src).readline))
    except (SyntaxError, tokenize.TokenError, IndentationError):
        return src

    skip = {
        tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE,
        tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER, tokenize.ENCODING,
    }
    comment_spans: dict[int, list[tuple[int, int]]] = {}
    keep_lines: set[int] = set()
    line_tokens: dict[int, list[tokenize.TokenInfo]] = {}
    for tok in tokens:
        if tok.type == tokenize.COMMENT:
            comment_spans.setdefault(tok.start[0], []).append((tok.start[1], tok.end[1]))
        elif tok.type not in skip:
            for row in range(tok.start[0], tok.end[0] + 1):
                keep_lines.add(row)
                line_tokens.setdefault(row, []).append(tok)

    doc_lines: set[int] = set()
    doc_replace: dict[int, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
                and (isinstance(node, ast.Module) or first.lineno > node.lineno)
            ):
                end_row = first.end_lineno or first.lineno
                if all(
                    all(t.type == tokenize.STRING for t in line_tokens.get(r, ()))
                    for r in range(first.lineno, end_row + 1)
                ):
                    if len(node.body) == 1 and not isinstance(node, ast.Module):
                        doc_replace[first.lineno] = (" " * first.col_offset) + "pass\n"
                        doc_lines.update(range(first.lineno + 1, end_row + 1))
                    else:
                        doc_lines.update(range(first.lineno, end_row + 1))

    out: list[str] = []
    for row, line in enumerate(src.splitlines(keepends=True), 1):
        if row in doc_replace:
            out.append(doc_replace[row])
            continue
        if row in doc_lines or row not in keep_lines:
            continue
        if row in comment_spans:
            nl = "\n" if line.endswith("\n") else ""
            body = line[:-1] if nl else line
            for scol, ecol in sorted(comment_spans[row], reverse=True):
                body = body[:scol] + body[ecol:]
            line = body.rstrip() + nl
        out.append(line)
    return "".join(out)


def bundle_standalone_cli(dest_cli: Path) -> None:
    """Write a self-contained bz2+Base85-compressed `.ags/cli.py` (<240 KB) runnable with zero external deps."""
    bz2 = _require_bz2()
    sources = {k: _compact_bundle_source(v) for k, v in collect_ags_sources().items()}
    dest_cli.parent.mkdir(parents=True, exist_ok=True)
    # Store each directory once, using only release metadata, never the supplied --core tree.
    core: dict[str, list[str]] = {}
    for path in sorted(_core_inventory()):
        directory, slash, name = path.rpartition("/")
        core.setdefault(directory + slash, []).append(name)
    items = sorted(sources.items())
    blobs = [v.encode("utf-8") for _, v in items]
    meta = json.dumps(
        ([(k, len(b)) for (k, _), b in zip(items, blobs)], core),
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    raw_payload = meta + b"\0" + b"".join(blobs)
    bundle_sha = _sha256_bytes(raw_payload)[:8]
    encoded = base64.b85encode(bz2.compress(raw_payload, compresslevel=9)).decode("ascii")
    stems = [k.removeprefix("ags/").removesuffix(".py") for k, _ in items]
    rendered = (
        _BUNDLE_TEMPLATE
        .replace("__BUNDLE_SHA__", repr(bundle_sha))
        .replace("__MODULE_KEYS__", repr(" ".join(stems)))
        .replace("__MODULES_B85__", repr(encoded))
    )
    dest_cli.write_text(rendered, encoding="utf-8", newline="\n")


def _parse_role_file(md_path: Path, default_category: str = "lens") -> RoleSpec:
    text = md_path.read_text(encoding="utf-8-sig", errors="replace")
    meta, body = parse_frontmatter(text)
    name = str(meta.get("name") or md_path.stem)
    desc = str(meta.get("description") or f"{name} specialist role")
    kind = str(meta.get("role_kind") or default_category)
    if kind not in ("core", "engine", "lens"):
        kind = default_category
    sandbox = "read-only" if kind == "lens" else str(meta.get("sandbox_mode") or "workspace-write")
    effort = str(meta.get("model_reasoning_effort") or "medium")
    return RoleSpec(
        name=name,
        description=desc,
        sandbox_mode=sandbox,
        model_reasoning_effort=effort,
        body=body.strip(),
        category=kind,
        meta=meta,
    )


def _archive_inventory(files: dict[str, bytes]) -> set[str]:
    # Archives lack an index. Pin sorted paths only, allowing content edits.
    paths = files.keys() - {"project.yaml"}
    digest = _sha256_bytes("\n".join(sorted(paths)).encode())
    return paths if digest == "5cea417fc96c989d91eda4f532964a3213bf9e599f6a7c0e684258c16eb8c337" else set()


def _core_inventory() -> set[str]:
    """Use the release's tracked paths, independent of the supplied --core tree."""
    if __file__.startswith("<ags-bundle:"):
        import ags

        core = getattr(ags, "_EMBEDDED_CORE", None)
        if core is None:
            loader = getattr(ags, "_EMBEDDED_LOADER", None)
            if callable(loader):
                ags._EMBEDDED_MODULES, core = loader()
                ags._EMBEDDED_CORE = core
        return {prefix + name for prefix, names in (core or {}).items() for name in names}
    package = Path(__file__).resolve().parents[1]
    packaged = package / "_core"
    if packaged.is_dir():
        # metadata.files() filters out missing files on Python 3.12+.
        try:
            record = distribution(PACKAGE_NAME).read_text("RECORD") or ""
        except PackageNotFoundError:
            record = ""
        return {
            row[0].removeprefix("ags/_core/") for row in csv.reader(record.splitlines())
            if row and row[0].startswith("ags/_core/")
        } or _archive_inventory(_snapshot_tree(packaged))
    if (package.parent / ".git").exists() and shutil.which("git"):
        result = subprocess.run(
            ["git", "ls-tree", "-rz", "--name-only", "HEAD", "--", "core/"],
            cwd=package.parent, capture_output=True, timeout=10,
        )
        if result.returncode == 0:
            return {p.removeprefix("core/") for p in result.stdout.decode().split("\0") if p}
    return _archive_inventory(_snapshot_tree(package.parent / "core"))


def _mapping_pair(part: str) -> tuple[str, str]:
    """Match the reader's key splitting, including compact JSON-style flow pairs."""
    pair = _split_key_value(part)
    if pair is not None:
        return pair
    key, _, value = part.partition(":")
    return key, value.strip()


def _check_engine_keys(rows: list[tuple[int, int, str]], source: str) -> None:
    """The reader keeps the last occurrence, but the editor changes the first."""
    seen: set[str] = set()

    def check(number: int, field: str, key: str, value: str) -> None:
        if _unquote(key)[0] != field:
            return
        if field in seen:
            path = "engine.name" if field == "name" else "engine"
            raise ValueError(f"{source}: line {number}: duplicate {path} key")
        seen.add(field)
        if field == "engine" and value.startswith("{"):
            for part in _split_top_level(value[1:-1]):
                check(number, "name", *_mapping_pair(part))

    number, _, first = rows[0]
    if first.startswith("{"):
        for part in _split_top_level(_strip_inline_comment(first)[1:-1]):
            check(number, "engine", *_mapping_pair(part))
        return

    # Only an empty value or a block scalar starts a child block in the reader.
    child_indent = skip_indent = None
    for index, (number, level, raw) in enumerate(rows):
        if skip_indent is not None and level > skip_indent:
            continue
        skip_indent = None
        if child_indent is not None and level < child_indent:
            child_indent = None
        key, value = _mapping_pair(raw)
        value = _strip_inline_comment(value)
        check(number, "engine" if child_indent is None else "name", key, value)
        if index + 1 < len(rows) and rows[index + 1][1] > level:
            if child_indent is None and _unquote(key)[0] == "engine" and not value:
                child_indent = rows[index + 1][1]
            elif not value or _BLOCK_SCALAR_RE.match(value):
                skip_indent = level


def _project_mapping(text: str, source: str = "project.yaml") -> dict[str, Any]:
    """Reject YAML the reader cannot resolve before sync changes the project."""
    parsed = parse_yaml_with_diagnostics(text)
    if parsed.errors:
        raise ValueError(f"{source}: {parsed.errors[0]}")
    rows, _ = _preprocess_lines(text)
    if rows:
        # The reader stops silently at an indentless sequence, losing all following settings.
        _, indent, first = rows[0]
        end = 1 if first.startswith("{") else _parse_block(rows, 0, indent, text.splitlines())[1]
        if end != len(rows) or (not parsed.data and first.strip() != "{}"):
            raise ValueError(f"{source}: use a mapping and indent list items under their key")
        _check_engine_keys(rows, source)
        # The flow splitter treats quotes inside plain scalars as delimiters, hiding subsequent keys.
        for number, level, raw in rows:
            if level != indent:
                continue
            _, value = _split_key_value(raw) or ("", raw)
            if value.startswith(("{", "[")):
                plain = re.sub(r'''[{\[,:]\s*(?:'(?:''|[^'])*'|"(?:\\.|[^"\\])*")''', "", _strip_inline_comment(value))
                if "'" in plain or '"' in plain:
                    raise ValueError(f"{source}: line {number}: use quotes around the entire value in a flow collection")
    for section in ("engine", "project", "mcp"):
        value = parsed.data.get(section)
        if value is not None and not isinstance(value, dict):
            raise ValueError(f"{source}: use a mapping without anchors for {section}")
    for field in ("engine.name", "mcp.enabled", "genres", "project.genres"):
        value = get_nested(parsed.data, field)
        values = value if field.endswith("genres") and isinstance(value, list) else [value]
        if any(isinstance(v, (dict, list)) or str(v).startswith(("&", "*", "!")) for v in values):
            raise ValueError(f"{source}: use plain values without anchors, aliases or tags for {field}")
    return parsed.data


def validate_core_dir(core_dir: Path) -> Path:
    """Reject partial sources before their missing files can be treated as stale mounts."""
    hint = f"Invalid AGS core at {core_dir}. Pass `--core <path-to-ags/core>`"
    catalog = load_yaml(core_dir / "workflow-catalog.yaml")
    steps = get_nested(catalog.data, "phases.concept.steps")
    if catalog.errors or not isinstance(steps, list) or not steps:
        raise ValueError(f"{hint}. Missing or invalid workflow-catalog.yaml")

    try:
        files = _snapshot_tree(core_dir)
        required = _core_inventory() or _archive_inventory(files)
        if not required:
            raise ValueError(f"{hint}. Expected the complete AGS {__version__} layout")
        if (core_dir / "project.yaml").exists():
            required.add("project.yaml")
        for rel in sorted(required):
            text = files.get(rel, b"").decode("utf-8-sig")
            if not text.strip():
                raise ValueError(f"{hint}. Missing or empty {rel}")
            if rel in ("project.yaml", "templates/project.yaml") and not _project_mapping(text, f"{hint}. {rel}"):
                raise ValueError(f"{hint}. Invalid {rel}: expected a project mapping")
    except (OSError, UnicodeError, subprocess.TimeoutExpired) as exc:
        raise ValueError(f"{hint}. {exc}") from exc
    return core_dir


def load_roles(core_dir: Path, engine: str) -> list[RoleSpec]:
    """Load core agents, selected engine pack agents, and domain lenses."""
    agents_dir = core_dir / "agents"
    sources: list[tuple[str, Path]] = []

    core_agents = agents_dir / "core"
    if core_agents.is_dir():
        sources.extend(("core", p) for p in sorted(core_agents.glob("*.md")))

    pack = ENGINE_PACK_MAP.get(engine, engine)
    if pack and pack != "none":
        eng_agents = agents_dir / "engines" / pack
        if eng_agents.is_dir():
            sources.extend(("engine", p) for p in sorted(eng_agents.glob("*.md")))

    lens_agents = agents_dir / "lenses"
    if lens_agents.is_dir():
        sources.extend(("lens", p) for p in sorted(lens_agents.glob("*.md")))

    return [_parse_role_file(md_path, default_category=cat) for cat, md_path in sources]


def load_roles_from_mounted(target_dir: Path) -> list[RoleSpec]:
    """Load RoleSpecs directly from already-mounted `.ags/roles/*.md` for offline sync."""
    # Offline sync skips assemble_common and refreshes the CLI before editing project.yaml.
    project = target_dir / "project.yaml"
    if project.is_file():
        _project_mapping(project.read_bytes().decode("utf-8"))
    roles_dir = target_dir / ".ags" / "roles"
    if not roles_dir.is_dir():
        return []
    roles: list[RoleSpec] = []
    for md_path in sorted(roles_dir.glob("*.md")):
        meta, _ = parse_frontmatter(md_path.read_text(encoding="utf-8-sig", errors="replace"))
        rkind = str(meta.get("role_kind") or "")
        if not rkind:
            if md_path.stem in CORE_ROLES:
                rkind = "core"
            elif "core_parent" in meta or "core_parents" in meta:
                rkind = "lens"
            else:
                rkind = "engine"
        roles.append(_parse_role_file(md_path, default_category=rkind))
    return roles


def _render_project_yaml(
    core_dir: Path,
    engine: str,
    rigor: str | None = None,
    project_name: str | None = None,
    genres: list[str] | None = None,
    explicit_mcp: bool | None = None,
) -> str:
    template_candidates = [
        core_dir / "project.yaml",
        core_dir / "templates" / "project.yaml",
    ]
    base_text = _DEFAULT_PROJECT_YAML
    for cand in template_candidates:
        if cand.is_file():
            base_text = cand.read_text(encoding="utf-8-sig", errors="replace")
            break

    lines = [base_text.rstrip()]
    if project_name:
        escaped = (
            project_name.replace("\\", "\\\\")
            .replace('"', '\\"')
            .replace("\r", " ")
            .replace("\n", " ")
        )
        lines.extend(["", "project:", f'  name: "{escaped}"'])
    if rigor:
        lines.extend(["", "modes:", f"  rigor: {rigor}"])
    return update_project_yaml("\n".join(lines) + "\n", engine if engine != "none" else None, genres, explicit_mcp)


def _set_inline_field(mapping: str, path: tuple[str, ...], value: str) -> str:
    """Keep the other fields of a flow mapping, including nested collections."""
    if not path:
        return value
    parts = _split_top_level(mapping[1:-1]) if mapping.startswith("{") else []
    for index, part in enumerate(parts):
        name, old = _mapping_pair(part)
        if _unquote(name)[0] == path[0]:
            parts[index] = f"{name}: {_set_inline_field(old, path[1:], value)}"
            break
    else:
        parts.append(f"{path[0]}: {_set_inline_field('', path[1:], value)}")
    return "{" + ", ".join(parts) + "}"


def _set_yaml_field(text: str, section: str, key: str | None, value: str) -> str:
    """Edit one project field using the parser's indentation and source line numbers."""
    lines = text.splitlines(keepends=True)
    newline = "\r\n" if "\r\n" in text else "\n"
    rows, _ = _preprocess_lines(text)
    indent = rows[0][1] if rows else 0
    if rows and rows[0][2].startswith("{"):
        number, _, raw = rows[0]
        mapping = _strip_inline_comment(raw)
        path = (section, key) if key else (section,)
        lines[number - 1] = lines[number - 1].replace(mapping, _set_inline_field(mapping, path, value), 1)
        return "".join(lines)

    def matches(raw: str, name: str) -> bool:
        pair = _split_key_value(raw)
        return pair is not None and _unquote(pair[0])[0] == name

    for index, (number, level, raw) in enumerate(rows):
        if level == indent and matches(raw, section):
            break
    else:
        gap = "" if not text or text.endswith("\n") else newline
        child = newline + " " * (indent + 2) + key + ":" if key else ""
        return text + gap + " " * indent + section + ":" + child + " " + value + newline

    children = []
    for row in rows[index + 1:]:
        if row[1] <= indent:
            break
        children.append(row)

    if key:
        mapping = _strip_inline_comment(raw.partition(":")[2]).strip()
        if mapping:
            value = _set_inline_field(mapping, (key,), value)
        else:
            child_indent = children[0][1] if children else indent + 2
            for index, (child_number, level, child_raw) in enumerate(children):
                if level == child_indent and matches(child_raw, key):
                    number = child_number
                    indent = level
                    children = children[index + 1:]
                    break
            else:
                if not lines[number - 1].endswith("\n"):
                    lines[number - 1] += newline
                lines.insert(number, " " * child_indent + f"{key}: {value}" + newline)
                return "".join(lines)

    for child_number, level, _ in children:
        if level <= indent:
            break
        lines[child_number - 1] = ""

    prefix, _, rest = lines[number - 1].partition(":")
    suffix = rest[len(_strip_inline_comment(rest)):]
    lines[number - 1] = f"{prefix}: {value}{suffix}"
    return "".join(lines)


def update_project_yaml(
    text: str,
    engine: str | None,
    genres: list[str] | None = None,
    enable_mcp: bool | None = None,
) -> str:
    """Leave implicit selections and unrelated YAML exactly as written."""
    data = _project_mapping(text)
    if engine is not None:
        text = _set_yaml_field(text, "engine", "name", _ENGINE_DISPLAY.get(engine, engine))
    if genres is not None:
        value = f"[{', '.join(genres)}]"
        legacy = get_nested(data, "project.genres") is not None
        if not legacy or "genres" in data:
            text = _set_yaml_field(text, "genres", None, value)
        # An empty top-level list falls back to project.genres in resolve_genres.
        if legacy and ("genres" not in data or not genres):
            text = _set_yaml_field(text, "project", "genres", value)
    if enable_mcp is not None:
        text = _set_yaml_field(text, "mcp", "enabled", str(enable_mcp).lower())
    return text


def _read_manifest(target_dir: Path) -> dict[str, Any]:
    mpath = target_dir / ".ags" / "manifest.json"
    if not mpath.is_file():
        return {}
    try:
        data = json.loads(mpath.read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _sync_managed_bytes(
    target_dir: Path,
    rel_path: str,
    new_bytes: bytes,
    prev_managed: dict[str, str],
    new_managed: dict[str, str],
    preserved: list[str],
    sync_only: bool,
    force: bool,
) -> None:
    dst = target_dir / rel_path
    new_sha = _sha256_bytes(new_bytes)
    if dst.is_file() and sync_only and not force:
        disk_sha = _sha256_bytes(dst.read_bytes())
        if disk_sha == new_sha:
            new_managed[rel_path] = new_sha
            return
        if rel_path in prev_managed:
            if disk_sha != prev_managed[rel_path]:
                preserved.append(rel_path)
                new_managed[rel_path] = prev_managed[rel_path]
                return
        else:
            preserved.append(rel_path)
            return

    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(new_bytes)
    new_managed[rel_path] = new_sha


def _sync_dir_files(
    src_dir: Path,
    target_dir: Path,
    dst_rel_prefix: str,
    prev_managed: dict[str, str],
    new_managed: dict[str, str],
    preserved: list[str],
    sync_only: bool,
    force: bool,
    skip_dirs: frozenset[str] = frozenset(),
) -> None:
    if not src_dir.is_dir():
        return
    for p in sorted(src_dir.rglob("*")):
        if not p.is_file():
            continue
        rel_sub = p.relative_to(src_dir)
        if "__pycache__" in rel_sub.parts or p.name in (".DS_Store", "Thumbs.db") or p.suffix == ".pyc":
            continue
        if any(part in skip_dirs for part in rel_sub.parts):
            continue
        rel_path = f"{dst_rel_prefix.rstrip('/')}/{str(rel_sub).replace(chr(92), '/')}"
        _sync_managed_bytes(
            target_dir,
            rel_path,
            p.read_bytes(),
            prev_managed,
            new_managed,
            preserved,
            sync_only,
            force,
        )


def _prune_empty_parents(path: Path, stop_at: Path) -> None:
    cur = path.parent
    stop_res = stop_at.resolve()
    while cur.resolve() != stop_res and cur.is_dir():
        try:
            if any(cur.iterdir()):
                break
            cur.rmdir()
        except OSError:
            break
        cur = cur.parent


def assemble_common(
    core_dir: Path,
    target_dir: Path,
    engine: str,
    rigor: str | None = None,
    project_name: str | None = None,
    genres: list[str] | None = None,
    lfs: bool = False,
    enable_mcp: bool = False,
    explicit_mcp: bool | None = None,
    sync_only: bool = False,
    force: bool = False,
    preserved_out: list[str] | None = None,
    *,
    defer_config: bool = False,
) -> list[RoleSpec]:
    """Assemble engine- and genre-filtered AGS files into `target_dir` non-destructively."""
    validate_core_dir(core_dir)
    _require_bz2()  # Check the bundler before writing any project files.
    norm_genres: list[str] = []
    for g in genres or []:
        ng = normalize_genre(g)
        if ng and ng not in norm_genres:
            norm_genres.append(ng)

    py_dest = target_dir / "project.yaml"
    if sync_only and py_dest.is_file():
        original = py_dest.read_bytes().decode("utf-8")
        if defer_config:
            # run_sync owns explicit edits and rollback, but validation must precede mounting.
            _project_mapping(original)
        else:
            updated = update_project_yaml(original, engine, norm_genres if genres is not None else None, explicit_mcp)
            if updated != original:
                py_dest.write_bytes(updated.encode("utf-8"))
    else:
        rendered = _render_project_yaml(
            core_dir, engine, rigor=rigor, project_name=project_name,
            genres=norm_genres or None, explicit_mcp=explicit_mcp,
        )
        target_dir.mkdir(parents=True, exist_ok=True)
        py_dest.write_text(rendered, encoding="utf-8")

    prev_manifest = _read_manifest(target_dir)
    prev_managed: dict[str, str] = {
        str(k): str(v) for k, v in (prev_manifest.get("managed_files") or {}).items()
    }
    new_managed: dict[str, str] = {}
    preserved: list[str] = []

    agents_md_src = core_dir / "rules" / "AGENTS.md"
    if agents_md_src.is_file():
        _sync_managed_bytes(
            target_dir,
            "AGENTS.md",
            agents_md_src.read_bytes(),
            prev_managed,
            new_managed,
            preserved,
            sync_only,
            force,
        )

    gi_dest = target_dir / ".gitignore"
    if not gi_dest.is_file():
        gi_dest.write_text(_render_gitignore(engine), encoding="utf-8")
    ga_dest = target_dir / ".gitattributes"
    if not ga_dest.is_file() or lfs:
        ga_dest.write_text(_LFS_GITATTRIBUTES if lfs else _DEFAULT_GITATTRIBUTES, encoding="utf-8")

    _sync_dir_files(
        core_dir / "skills",
        target_dir,
        ".agents/skills",
        prev_managed,
        new_managed,
        preserved,
        sync_only,
        force,
    )

    pack = ENGINE_PACK_MAP.get(engine, engine)
    if engine and engine != "none":
        readme_src = core_dir / "engine-reference" / "README.md"
        if readme_src.is_file():
            _sync_managed_bytes(
                target_dir,
                "docs/engine-reference/README.md",
                readme_src.read_bytes(),
                prev_managed,
                new_managed,
                preserved,
                sync_only,
                force,
            )
        ref_src = core_dir / "engine-reference" / pack
        if ref_src.is_dir():
            _sync_dir_files(
                ref_src,
                target_dir,
                f"docs/engine-reference/{engine}",
                prev_managed,
                new_managed,
                preserved,
                sync_only,
                force,
            )

    roles = load_roles(core_dir, engine)
    (target_dir / ".ags" / "roles").mkdir(parents=True, exist_ok=True)
    agents_src = core_dir / "agents"
    role_dirs = [agents_src / "core", agents_src / "lenses"]
    if pack and pack != "none":
        role_dirs.append(agents_src / "engines" / pack)
    for src_dir in role_dirs:
        if src_dir.is_dir():
            for md_file in sorted(src_dir.glob("*.md")):
                _sync_managed_bytes(
                    target_dir,
                    f".ags/roles/{md_file.name}",
                    md_file.read_bytes(),
                    prev_managed,
                    new_managed,
                    preserved,
                    sync_only,
                    force,
                )

    genres_src = core_dir / "genres"
    if norm_genres and genres_src.is_dir():
        (target_dir / ".ags" / "genres").mkdir(parents=True, exist_ok=True)
        for gslug in norm_genres:
            gfile = genres_src / f"{gslug}.md"
            if gfile.is_file():
                _sync_managed_bytes(
                    target_dir,
                    f".ags/genres/{gfile.name}",
                    gfile.read_bytes(),
                    prev_managed,
                    new_managed,
                    preserved,
                    sync_only,
                    force,
                )

    _sync_dir_files(
        core_dir / "gates",
        target_dir,
        ".ags/gates",
        prev_managed,
        new_managed,
        preserved,
        sync_only,
        force,
    )
    skip_tpl = frozenset({"guidance"}) if rigor in ("minimal", "jam") else frozenset()
    _sync_dir_files(
        core_dir / "templates",
        target_dir,
        ".ags/templates",
        prev_managed,
        new_managed,
        preserved,
        sync_only,
        force,
        skip_dirs=skip_tpl,
    )

    rules_src = core_dir / "rules"
    if rules_src.is_dir():
        (target_dir / ".ags" / "rules").mkdir(parents=True, exist_ok=True)
        for rule_file in sorted(rules_src.glob("*.md")):
            if rule_file.name == "AGENTS.md":
                continue
            _sync_managed_bytes(
                target_dir,
                f".ags/rules/{rule_file.name}",
                rule_file.read_bytes(),
                prev_managed,
                new_managed,
                preserved,
                sync_only,
                force,
            )

    catalog_src = core_dir / "workflow-catalog.yaml"
    if catalog_src.is_file():
        _sync_managed_bytes(
            target_dir,
            ".ags/workflow-catalog.yaml",
            catalog_src.read_bytes(),
            prev_managed,
            new_managed,
            preserved,
            sync_only,
            force,
        )

    for old_rel, old_sha in sorted(prev_managed.items()):
        if old_rel in new_managed:
            continue
        old_path = target_dir / old_rel
        if not old_path.is_file():
            continue
        disk_sha = _sha256_bytes(old_path.read_bytes())
        if force or disk_sha == old_sha:
            old_path.unlink()
            _prune_empty_parents(old_path, target_dir)
        else:
            preserved.append(old_rel)
            new_managed[old_rel] = prev_managed[old_rel]

    manifest_path = target_dir / ".ags" / "manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_payload: dict[str, Any] = {
        "framework_version": __version__,
        "engine": engine,
        "genres": norm_genres,
        "mcp_enabled": bool(enable_mcp),
        "managed_files": dict(sorted(new_managed.items())),
    }
    if "harness_files" in prev_manifest:
        manifest_payload["harness_files"] = list(prev_manifest.get("harness_files") or [])
    if "harness_file_hashes" in prev_manifest:
        manifest_payload["harness_file_hashes"] = dict(prev_manifest.get("harness_file_hashes") or {})
    manifest_bytes = (json.dumps(manifest_payload, indent=2) + "\n").encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(prefix=".manifest.json.", suffix=".tmp", dir=str(manifest_path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(manifest_bytes)
            fh.flush()
        os.replace(tmp_path, manifest_path)
    except BaseException:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise

    if preserved_out is not None:
        preserved_out.extend(preserved)

    bundle_standalone_cli(target_dir / ".ags" / "cli.py")

    if not sync_only:
        (target_dir / "design" / "gdd").mkdir(parents=True, exist_ok=True)
        (target_dir / "docs" / "architecture").mkdir(parents=True, exist_ok=True)
        (target_dir / "production" / "session-state").mkdir(parents=True, exist_ok=True)
        code_root = _ENGINE_CODE_ROOT.get(engine)
        if code_root:
            (target_dir / code_root).mkdir(parents=True, exist_ok=True)
        if engine == "unreal":
            (target_dir / "Content" / "Data").mkdir(parents=True, exist_ok=True)
        elif engine != "unity":
            (target_dir / "assets" / "data").mkdir(parents=True, exist_ok=True)

    return roles
