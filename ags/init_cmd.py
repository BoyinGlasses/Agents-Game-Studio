"""Implementation of `ags init` and `ags sync` commands."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from ags.adapters import ENGINE_CHOICES, HARNESS_CHOICES
from ags.adapters.antigravity import apply_antigravity
from ags.adapters.claude import apply_claude
from ags.adapters.codex import apply_codex
from ags.adapters.common import assemble_common, bundle_standalone_cli, load_roles_from_mounted
from ags.adapters.opencode import apply_opencode
from ags.config import GENRE_CHOICES, get_yaml_key, load_yaml, normalize_genre, resolve_genres
from ags.doctor import _detect_enabled_harnesses

_ADAPTERS = {
    "codex": apply_codex,
    "antigravity": apply_antigravity,
    "opencode": apply_opencode,
    "claude": apply_claude,
}


_HARNESS_PREFIXES = {
    "codex": (".codex/",),
    "antigravity": (".agents/hooks.json", ".agents/rules/"),
    "opencode": (".opencode/", "opencode.json"),
    "claude": (".claude/", "CLAUDE.md", ".mcp.json"),
}


def _update_manifest_harness_files(
    target_path: Path,
    selected_harnesses: list[str],
    written_rels: list[str],
    prev_harness_files: list[str],
) -> None:
    manifest_path = target_path / ".ags" / "manifest.json"
    if not manifest_path.is_file():
        return
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    except ValueError:
        return
    active_prefixes = tuple(
        pref for h in selected_harnesses for pref in _HARNESS_PREFIXES.get(h, ())
    )
    written_set = set(written_rels)
    kept_other: list[str] = []
    for old_rel in prev_harness_files:
        if any(old_rel == p or old_rel.startswith(p) for p in active_prefixes):
            if old_rel not in written_set:
                stale = target_path / old_rel
                if stale.is_file():
                    stale.unlink()
        else:
            kept_other.append(old_rel)
    manifest["harness_files"] = sorted(written_set | set(kept_other))
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def find_core_dir(explicit_core: Path | str | None = None) -> Path:
    """Locate the AGS `core/` template source tree."""
    if explicit_core is not None:
        cand = Path(explicit_core).resolve()
        if cand.is_dir():
            return cand
        raise FileNotFoundError(f"core directory not found: {cand}")

    candidates: list[Path] = []
    if not str(__file__).startswith("<ags-bundle:"):
        mod_file = Path(__file__).resolve()
        candidates.append(mod_file.parents[1] / "core")
        candidates.append(mod_file.parent / "_core")

    candidates.append(Path.cwd().resolve() / "core")
    home = Path.home()
    candidates.extend(
        [
            home / ".gemini" / "config" / "plugins" / "agents-game-studio" / "core",
            home / ".codex" / "plugins" / "agents-game-studio" / "core",
            home / ".agents" / "plugins" / "agents-game-studio" / "core",
        ]
    )

    for cand in candidates:
        if cand.is_dir():
            return cand

    raise FileNotFoundError(
        "Unable to locate AGS `core/` directory. Pass `--core <path>` when running outside the AGS repo."
    )


def parse_harnesses(raw: str | list[str] | tuple[str, ...] | None) -> list[str]:
    """Normalize `--harness` comma-separated values or list into validated harness names."""
    if raw is None:
        return ["universal"]
    tokens: list[str] = []
    items = [raw] if isinstance(raw, str) else list(raw)
    for item in items:
        for part in str(item).split(","):
            p = part.strip().lower()
            if p:
                tokens.append(p)
    if not tokens:
        return ["universal"]
    if "all" in tokens:
        return ["codex", "antigravity", "opencode", "claude"]
    seen: list[str] = []
    for tok in tokens:
        if tok not in HARNESS_CHOICES:
            raise ValueError(
                f"Unknown harness '{tok}'. Expected one of: {', '.join(HARNESS_CHOICES)}, all"
            )
        if tok not in seen:
            seen.append(tok)
    return seen


def parse_genres(raw: str | list[str] | tuple[str, ...] | None) -> list[str]:
    """Normalize `--genre` comma-separated values into canonical slugs."""
    if raw is None:
        return []
    items = [raw] if isinstance(raw, str) else list(raw)
    out: list[str] = []
    for item in items:
        for part in str(item).split(","):
            p = part.strip()
            if not p:
                continue
            norm = normalize_genre(p)
            if not norm:
                raise ValueError(
                    f"Unknown genre '{p}'. Expected one of: {', '.join(GENRE_CHOICES)}"
                )
            if norm not in out:
                out.append(norm)
    return out


def run_init(
    target: Path | str,
    engine: str = "none",
    harnesses: str | list[str] | tuple[str, ...] | None = "universal",
    rigor: str | None = None,
    name: str | None = None,
    genres: str | list[str] | tuple[str, ...] | None = None,
    lfs: bool = False,
    enable_mcp: bool | None = None,
    core_dir: Path | str | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Assemble a new AGS v3 game project into `target`."""
    eng = engine.strip().lower()
    if eng not in ENGINE_CHOICES:
        raise ValueError(f"Unknown engine '{engine}'. Expected: {', '.join(ENGINE_CHOICES)}")

    selected_harnesses = parse_harnesses(harnesses)
    selected_genres = parse_genres(genres)
    core_path = find_core_dir(core_dir)
    target_path = Path(target).resolve()
    mcp_active = (
        bool(enable_mcp)
        if enable_mcp is not None
        else ((rigor or "").strip().lower() in ("indie", "standard", "studio", "full"))
    )

    if target_path.exists() and not force:
        if not target_path.is_dir():
            raise ValueError(f"Target path exists and is not a directory: {target_path}")
        existing_entries = [p.name for p in target_path.iterdir() if p.name != ".git"]
        if (target_path / "project.yaml").is_file() or existing_entries:
            raise ValueError(
                f"Target directory already exists and is not empty: {target_path}. "
                "Use `ags sync` to update an existing project, or pass `--force` to overwrite."
            )

    roles = assemble_common(
        core_path,
        target_path,
        engine=eng,
        rigor=rigor,
        project_name=name,
        genres=selected_genres,
        lfs=lfs,
        enable_mcp=mcp_active,
        explicit_mcp=enable_mcp,
        sync_only=False,
        force=force,
    )

    written: list[str] = []
    for h in selected_harnesses:
        if h == "universal":
            continue
        adapter_fn = _ADAPTERS[h]
        for wpath in adapter_fn(target_path, roles, enable_mcp=mcp_active):
            written.append(str(wpath.relative_to(target_path)).replace("\\", "/"))
    _update_manifest_harness_files(target_path, selected_harnesses, written, [])

    return {
        "target": str(target_path).replace("\\", "/"),
        "engine": eng,
        "genres": selected_genres,
        "harnesses": selected_harnesses,
        "mcp_enabled": mcp_active,
        "roles_count": len(roles),
        "harness_files_written": len(written),
    }


def run_sync(
    target: Path | str = ".",
    engine: str | None = None,
    harnesses: str | list[str] | tuple[str, ...] | None = None,
    genres: str | list[str] | tuple[str, ...] | None = None,
    enable_mcp: bool | None = None,
    force: bool = False,
    core_dir: Path | str | None = None,
) -> dict[str, Any]:
    """Sync an existing game project's `.ags/`, `.agents/skills/`, genres, and harness adapters."""
    target_path = Path(target).resolve()
    py_data = load_yaml(target_path / "project.yaml").data if (target_path / "project.yaml").is_file() else {}

    if engine:
        eng = engine.strip().lower()
    else:
        ename = (get_yaml_key(py_data, "engine.name") or "none").lower()
        eng = "unreal" if ename.startswith("unreal") else ename
    if eng not in ENGINE_CHOICES:
        raise ValueError(f"Unknown engine '{eng}'. Expected: {', '.join(ENGINE_CHOICES)}")

    if genres is not None:
        selected_genres = parse_genres(genres)
    else:
        selected_genres, _ = resolve_genres(py_data)

    local_data = (
        load_yaml(target_path / "project.local.yaml").data
        if (target_path / "project.local.yaml").is_file()
        else {}
    )
    prev_manifest_path = target_path / ".ags" / "manifest.json"
    prev_manifest_data: dict[str, Any] = {}
    prev_harness_files: list[str] = []
    if prev_manifest_path.is_file():
        try:
            prev_manifest_data = json.loads(prev_manifest_path.read_text(encoding="utf-8-sig"))
            prev_harness_files = list(prev_manifest_data.get("harness_files") or [])
        except ValueError:
            prev_harness_files = []

    yaml_mcp = get_yaml_key(local_data, "mcp.enabled") or get_yaml_key(py_data, "mcp.enabled")
    eff_rigor = (get_yaml_key(py_data, "modes.rigor") or "").strip().lower()
    if enable_mcp is not None:
        mcp_active = bool(enable_mcp)
    elif yaml_mcp in ("true", "false"):
        mcp_active = yaml_mcp == "true"
    elif eff_rigor:
        mcp_active = eff_rigor in ("indie", "standard", "studio", "full")
    elif "mcp_enabled" in prev_manifest_data:
        mcp_active = bool(prev_manifest_data.get("mcp_enabled"))
    else:
        mcp_active = False

    if harnesses is not None:
        selected_harnesses = parse_harnesses(harnesses)
    else:
        detected = _detect_enabled_harnesses(target_path)
        selected_harnesses = detected or ["universal"]

    preserved: list[str] = []

    try:
        core_path: Path | None = find_core_dir(core_dir)
    except FileNotFoundError:
        if core_dir is not None:
            raise
        core_path = None

    if core_path is not None:
        roles = assemble_common(
            core_path,
            target_path,
            engine=eng,
            genres=selected_genres,
            enable_mcp=mcp_active,
            explicit_mcp=enable_mcp,
            sync_only=True,
            force=force,
            preserved_out=preserved,
        )
    else:
        # Offline fallback: verify already-mounted cartridges satisfy engine + genres
        manifest_path = target_path / ".ags" / "manifest.json"
        manifest = {}
        if manifest_path.is_file():
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
            except ValueError:
                manifest = {}
        mounted_eng = str(manifest.get("engine") or eng)
        missing_genres = [
            g for g in selected_genres if not (target_path / ".ags" / "genres" / f"{g}.md").is_file()
        ]
        if (engine and eng != mounted_eng) or missing_genres or not (target_path / ".ags" / "roles").is_dir():
            raise FileNotFoundError(
                "Offline sync requires unmounted engine/genre cartridges from `core/`. "
                "Pass `--core <path-to-ags/core>` to mount new packs."
            )
        bundle_standalone_cli(target_path / ".ags" / "cli.py")
        roles = load_roles_from_mounted(target_path)

    for rel_p in preserved:
        sys.stderr.write(f"[PRESERVED LOCAL EDIT] {rel_p} (pass --force to overwrite)\n")

    written: list[str] = []
    for h in selected_harnesses:
        if h == "universal":
            continue
        adapter_fn = _ADAPTERS[h]
        for wpath in adapter_fn(target_path, roles, enable_mcp=mcp_active):
            written.append(str(wpath.relative_to(target_path)).replace("\\", "/"))
    _update_manifest_harness_files(target_path, selected_harnesses, written, prev_harness_files)

    return {
        "target": str(target_path).replace("\\", "/"),
        "mode": "core" if core_path is not None else "offline",
        "engine": eng,
        "genres": selected_genres,
        "harnesses": selected_harnesses,
        "roles_count": len(roles),
        "harness_files_written": len(written),
        "preserved_local_edits": preserved,
    }
