"""Common project assembly, manifest-tracked non-destructive sync, and `.ags/cli.py` bundler."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ags import __version__
from ags.adapters import ENGINE_PACK_MAP
from ags.config import normalize_genre, parse_frontmatter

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

_DEFAULT_PROJECT_YAML = """\
# Agents Game Studio (AGS v4) project configuration — single source of truth.
# Local personal overrides belong in `project.local.yaml` (gitignored).
# Run `python .ags/cli.py preflight ags-start` or `ags-settings` to inspect resolved config.

schema_version: 3

framework:
  version: 4.0.1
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
"""Standalone self-contained Agents Game Studio (AGS) v4 CLI."""

from __future__ import annotations

import base64
import importlib.abc
import importlib.util
import json
import sys
import zlib
from types import ModuleType

_BUNDLED_PAYLOAD: str = __MODULES_B85__
_BUNDLED_MODULES: dict[str, str] = json.loads(
    zlib.decompress(base64.b85decode(_BUNDLED_PAYLOAD.encode("ascii"))).decode("utf-8")
)


class _BundledLoader(importlib.abc.Loader):
    def __init__(self, fullname: str, source: str, is_pkg: bool) -> None:
        self.fullname = fullname
        self.source = source
        self.is_pkg = is_pkg

    def create_module(self, spec: importlib.machinery.ModuleSpec) -> ModuleType | None:
        return None

    def exec_module(self, module: ModuleType) -> None:
        module.__file__ = f"<ags-bundle:{self.fullname}>"
        if self.is_pkg:
            module.__path__ = [f"<ags-bundle:{self.fullname}>"]
            module.__package__ = self.fullname
        else:
            module.__package__ = self.fullname.rpartition(".")[0]
        exec(compile(self.source, module.__file__, "exec"), module.__dict__)


class _BundledFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname: str, path: object = None, target: object = None):
        if fullname != "ags" and not fullname.startswith("ags."):
            return None
        mod_rel = fullname.replace(".", "/")
        pkg_key = f"{mod_rel}/__init__.py"
        file_key = f"{mod_rel}.py"
        if pkg_key in _BUNDLED_MODULES:
            return importlib.util.spec_from_loader(
                fullname,
                _BundledLoader(fullname, _BUNDLED_MODULES[pkg_key], is_pkg=True),
                is_package=True,
            )
        if file_key in _BUNDLED_MODULES:
            return importlib.util.spec_from_loader(
                fullname,
                _BundledLoader(fullname, _BUNDLED_MODULES[file_key], is_pkg=False),
                is_package=False,
            )
        return None


def main() -> int:
    if not any(isinstance(f, _BundledFinder) for f in sys.meta_path):
        sys.meta_path.insert(0, _BundledFinder())
    import ags

    ags._EMBEDDED_MODULES = _BUNDLED_MODULES  # type: ignore[attr-defined]
    from ags.__main__ import main as cli_main

    return cli_main()


if __name__ == "__main__":
    raise SystemExit(main())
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
    if isinstance(embedded, dict) and embedded:
        return dict(embedded)

    ags_dir = Path(__file__).resolve().parents[1]
    sources: dict[str, str] = {}
    for py_file in sorted(ags_dir.rglob("*.py")):
        rel_py = py_file.relative_to(ags_dir)
        if "__pycache__" in rel_py.parts:
            continue
        rel = "ags/" + str(rel_py).replace("\\", "/")
        sources[rel] = py_file.read_text(encoding="utf-8")
    return sources


def bundle_standalone_cli(dest_cli: Path) -> None:
    """Write a self-contained zlib+base85-compressed `.ags/cli.py` (<240 KB) runnable with zero external deps."""
    sources = collect_ags_sources()
    dest_cli.parent.mkdir(parents=True, exist_ok=True)
    raw_json = json.dumps(sources, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    encoded = base64.b85encode(zlib.compress(raw_json, level=9)).decode("ascii")
    rendered = _BUNDLE_TEMPLATE.replace("__MODULES_B85__", repr(encoded))
    dest_cli.write_text(rendered, encoding="utf-8")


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
    roles_dir = target_dir / ".ags" / "roles"
    if not roles_dir.is_dir():
        return []
    core_names = {
        "scout", "creative-director", "technical-director", "qa-lead", "code-reviewer",
        "visual-critic", "producer", "game-designer", "art-ux-director", "prototyper",
        "gameplay-coder", "tech-artist", "test-engineer",
    }
    roles: list[RoleSpec] = []
    for md_path in sorted(roles_dir.glob("*.md")):
        meta, _ = parse_frontmatter(md_path.read_text(encoding="utf-8-sig", errors="replace"))
        rkind = str(meta.get("role_kind") or "")
        if not rkind:
            if md_path.stem in core_names:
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

    if genres:
        g_line = f"genres: [{', '.join(genres)}]"
        if re.search(r"^genres:\s*.*$", base_text, re.M):
            base_text = re.sub(r"^genres:\s*.*$", g_line, base_text, count=1, flags=re.M)
        else:
            base_text = base_text.rstrip() + f"\n\n{g_line}\n"

    lines = [base_text.rstrip()]
    if project_name:
        lines.extend(["", "project:", f'  name: "{project_name}"'])
    if engine and engine != "none":
        eng_disp = _ENGINE_DISPLAY.get(engine, engine.capitalize())
        lines.extend(["", "engine:", f"  name: {eng_disp}"])
    if rigor:
        lines.extend(["", "modes:", f"  rigor: {rigor}"])
    if explicit_mcp is not None:
        lines.extend(["", "mcp:", f"  enabled: {'true' if explicit_mcp else 'false'}"])
    return "\n".join(lines) + "\n"


def _sync_project_yaml_fields(
    py_path: Path,
    engine: str,
    genres: list[str] | None = None,
    enable_mcp: bool | None = None,
) -> None:
    if not py_path.is_file():
        return
    text = py_path.read_text(encoding="utf-8-sig", errors="replace")
    updated = text
    if engine and engine != "none":
        eng_disp = _ENGINE_DISPLAY.get(engine, engine.capitalize())
        if re.search(r"^engine:\s*$", updated, re.M):
            updated = re.sub(
                r"(^engine:\s*\n(?:\s+[^\n]+\n)*?\s+name:\s*).*$",
                rf"\1{eng_disp}",
                updated,
                flags=re.M,
            )
        elif "engine:" not in updated:
            updated = updated.rstrip() + f"\n\nengine:\n  name: {eng_disp}\n"
    if genres is not None:
        g_line = f"genres: [{', '.join(genres)}]"
        if re.search(r"^genres:\s*.*$", updated, re.M):
            updated = re.sub(r"^genres:\s*.*$", g_line, updated, count=1, flags=re.M)
        else:
            updated = updated.rstrip() + f"\n\n{g_line}\n"
    if enable_mcp is True:
        if re.search(r"^mcp:\s*$", updated, re.M):
            updated = re.sub(
                r"(^mcp:\s*\n(?:\s+[^\n]+\n)*?\s+enabled:\s*).+$",
                r"\1true",
                updated,
                count=1,
                flags=re.M,
            )
        elif "mcp:" not in updated:
            updated = updated.rstrip() + "\n\nmcp:\n  enabled: true\n"
    elif enable_mcp is False:
        if re.search(r"^mcp:\s*$", updated, re.M):
            updated = re.sub(
                r"(^mcp:\s*\n(?:\s+[^\n]+\n)*?\s+enabled:\s*).+$",
                r"\1false",
                updated,
                count=1,
                flags=re.M,
            )
        elif "mcp:" not in updated:
            updated = updated.rstrip() + "\n\nmcp:\n  enabled: false\n"
    if updated != text:
        py_path.write_text(updated, encoding="utf-8")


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
) -> list[RoleSpec]:
    """Assemble engine- and genre-filtered AGS files into `target_dir` non-destructively."""
    target_dir.mkdir(parents=True, exist_ok=True)
    norm_genres: list[str] = []
    for g in genres or []:
        ng = normalize_genre(g)
        if ng and ng not in norm_genres:
            norm_genres.append(ng)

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

    py_dest = target_dir / "project.yaml"
    if not sync_only or not py_dest.is_file():
        py_dest.write_text(
            _render_project_yaml(
                core_dir,
                engine,
                rigor=rigor,
                project_name=project_name,
                genres=norm_genres or None,
                explicit_mcp=explicit_mcp,
            ),
            encoding="utf-8",
        )
    else:
        _sync_project_yaml_fields(
            py_dest,
            engine,
            genres=norm_genres if genres is not None else None,
            enable_mcp=explicit_mcp,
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
