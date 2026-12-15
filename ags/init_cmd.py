"""Implementation of `ags init` and `ags sync` commands."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from collections.abc import Callable
from contextvars import ContextVar
from pathlib import Path
from typing import Any

from ags.adapters import ENGINE_CHOICES, ENGINE_PACK_MAP, HARNESS_CHOICES
from ags.adapters.antigravity import apply_antigravity
from ags.adapters.claude import apply_claude
from ags.adapters.codex import apply_codex
from ags.adapters.common import (
    _project_mapping, _prune_empty_parents, assemble_common, bundle_standalone_cli, load_roles_from_mounted,
    update_project_yaml, validate_core_dir,
)
from ags.adapters.opencode import apply_opencode
from ags.config import GENRE_CHOICES, get_yaml_key, normalize_genre, parse_frontmatter, resolve_genres
from ags.doctor import _detect_enabled_harnesses
from ags.roles import CORE_ROLES, _ENGINE_DOMAIN_SPECIALISTS, _ENGINE_GENERALISTS

_ADAPTERS = {
    "codex": apply_codex,
    "antigravity": apply_antigravity,
    "opencode": apply_opencode,
    "claude": apply_claude,
}


_HARNESS_PREFIXES = {
    "codex": (".codex/",),
    "antigravity": (".agents/hooks.json", ".agents/rules/", ".agents/agents/"),
    "opencode": (".opencode/", "opencode.json"),
    "claude": (".claude/", "CLAUDE.md", ".mcp.json"),
}


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _norm_text(data: bytes) -> str:
    return data.decode("utf-8-sig", errors="replace").replace("\r\n", "\n")


def _all_hook_cmds_are_ags(obj: Any) -> bool:
    """Return True if all string `command`/`commandWindows` entries inside a hooks dict invoke `.ags/cli.py`."""
    cmds: list[str] = []

    def _walk(node: Any) -> None:
        if isinstance(node, dict):
            for k, v in node.items():
                if k in ("command", "commandWindows") and isinstance(v, str):
                    cmds.append(v)
                else:
                    _walk(v)
        elif isinstance(node, list):
            for item in node:
                _walk(item)

    _walk(obj)
    return bool(cmds) and all(".ags/cli.py" in c or ".ags\\cli.py" in c for c in cmds)


class _SyncConflict(ValueError):
    """A project file changed after sync observed it."""


_before_replace: ContextVar[Callable[[], None] | None] = ContextVar("before_replace", default=None)


def _atomic_write_bytes(dest: Path, data: bytes) -> None:
    """Write bytes atomically via sibling temp file + os.replace, honoring read-only file permissions."""
    if dest.is_file() and not os.access(dest, os.W_OK):
        raise PermissionError(f"Permission denied: '{dest}'")
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{dest.name}.", suffix=".tmp", dir=str(dest.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
        check = _before_replace.get()
        if check is not None:
            check()
        os.replace(tmp_path, dest)
    except BaseException:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _strip_toml_comment(line: str) -> str:
    """Strip a `# ...` TOML comment outside single- or double-quoted strings."""
    quote: str | None = None
    escaped = False
    for idx, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if quote == '"' and ch == "\\":
            escaped = True
            continue
        if quote is not None:
            if ch == quote:
                quote = None
            continue
        if ch in ('"', "'"):
            quote = ch
        elif ch == "#":
            return line[:idx].rstrip()
    return line.rstrip()


def _parse_simple_toml_sections(text: str) -> dict[str, list[str]]:
    """Parse non-empty, non-comment lines grouped by `[section]` header (root lines under `""`)."""
    sections: dict[str, list[str]] = {"": []}
    current = ""
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("["):
            hdr = _strip_toml_comment(line).strip()
            if hdr.endswith("]"):
                current = hdr[1:-1].strip()
                sections.setdefault(current, [])
                continue
        sections.setdefault(current, []).append(line)
    return sections


def _is_legacy_stock_opencode_agent(disk_entry: Any, staged_entry: Any) -> bool:
    """Return True iff `disk_entry` matches staged OpenCode agent or unmodified legacy v4.0.0 shape."""
    if disk_entry == staged_entry:
        return True
    if not isinstance(disk_entry, dict) or not isinstance(staged_entry, dict):
        return False
    if not (set(disk_entry.keys()) <= {"description", "mode", "tools", "permission"}):
        return False
    if disk_entry.get("description") != staged_entry.get("description") or disk_entry.get("mode") != "subagent":
        return False
    staged_perm = staged_entry.get("permission")
    if not isinstance(staged_perm, dict):
        return False
    if "permission" in disk_entry:
        dp = disk_entry["permission"]
        if not isinstance(dp, dict):
            return False
        if dp == staged_perm:
            return True
        legacy_perm = {"edit": staged_perm.get("edit"), "bash": staged_perm.get("bash")}
        return dp == legacy_perm
    if "tools" in disk_entry and isinstance(disk_entry["tools"], dict):
        expect_allow = staged_perm.get("edit") == "allow"
        return disk_entry["tools"] == {"write": expect_allow, "edit": expect_allow, "bash": expect_allow}
    return False


def _is_legacy_stock_harness_file(rel: str, disk_bytes: bytes, staged_bytes: bytes) -> bool:
    """Identify unmodified stock AGS harness files when migrating manifests lacking `harness_file_hashes`."""
    disk_norm = _norm_text(disk_bytes)
    staged_norm = _norm_text(staged_bytes)
    if disk_norm == staged_norm:
        return True

    if rel == "CLAUDE.md":
        return disk_norm.strip() == "@AGENTS.md"

    if rel.startswith(".agents/rules/ags-") and rel.endswith(".md"):
        disk_meta, disk_body = parse_frontmatter(disk_norm)
        _, staged_body = parse_frontmatter(staged_norm)
        return (
            disk_body.strip() == staged_body.strip()
            and set(disk_meta.keys()) <= {"trigger", "globs", "paths"}
        )

    if rel.startswith((".claude/rules/ags-", ".claude/agents/", ".agents/agents/")) and rel.endswith(".md"):
        disk_meta, disk_body = parse_frontmatter(disk_norm)
        staged_meta, staged_body = parse_frontmatter(staged_norm)
        return disk_meta == staged_meta and disk_body.strip() == staged_body.strip()

    if rel.startswith(".opencode/agents/") and rel.endswith(".md"):
        disk_meta, disk_body = parse_frontmatter(disk_norm)
        staged_meta, staged_body = parse_frontmatter(staged_norm)
        if disk_body.strip() != staged_body.strip():
            return False
        if not (set(disk_meta.keys()) <= {"description", "mode", "tools", "permission"}):
            return False
        if disk_meta.get("description") != staged_meta.get("description") or disk_meta.get("mode") != "subagent":
            return False
        staged_perm = staged_meta.get("permission")
        if "permission" in disk_meta:
            return disk_meta.get("permission") == staged_perm
        if "tools" in disk_meta and isinstance(disk_meta["tools"], dict) and isinstance(staged_perm, dict):
            expect_allow = staged_perm.get("edit") == "allow"
            expected_legacy_tools = {"write": expect_allow, "edit": expect_allow, "bash": expect_allow}
            return disk_meta["tools"] == expected_legacy_tools
        return False

    if rel.startswith(".codex/agents/") and rel.endswith(".toml"):
        return disk_norm == staged_norm

    if rel == ".codex/config.toml":
        if not disk_norm.lstrip().startswith("# Agents Game Studio"):
            return False
        disk_secs = _parse_simple_toml_sections(disk_norm)
        staged_secs = _parse_simple_toml_sections(staged_norm)
        # Reject any custom top-level Codex settings outside section headers
        if disk_secs.get(""):
            return False
        allowed_headers = set(staged_secs.keys()) | {"mcp_servers.ags-studio"}
        if not set(disk_secs.keys()) <= allowed_headers:
            return False
        if disk_secs.get("features") != ["multi_agent = true"]:
            return False
        for hdr, lines in disk_secs.items():
            if hdr in ("", "features"):
                continue
            if hdr == "mcp_servers.ags-studio":
                kv_keys = {ln.split("=", 1)[0].strip() for ln in lines if "=" in ln}
                if kv_keys != {"command", "args"} or not any(".ags/cli.py" in ln for ln in lines):
                    return False
            elif lines != staged_secs.get(hdr):
                return False
        return True

    if rel == ".agents/hooks.json":
        try:
            obj = json.loads(disk_norm)
        except ValueError:
            return False
        return isinstance(obj, dict) and set(obj.keys()) <= {"ags-hooks", "agents-game-studio"} and _all_hook_cmds_are_ags(obj)

    if rel == ".codex/hooks.json":
        try:
            obj = json.loads(disk_norm)
        except ValueError:
            return False
        return isinstance(obj, dict) and set(obj.keys()) <= {"description", "hooks"} and _all_hook_cmds_are_ags(obj)

    if rel == ".claude/settings.json":
        try:
            obj = json.loads(disk_norm)
            staged_obj = json.loads(staged_norm)
        except ValueError:
            return False
        if not isinstance(obj, dict) or not (set(obj.keys()) <= {"$schema", "permissions", "hooks"}):
            return False
        if "permissions" in obj and obj["permissions"] != staged_obj.get("permissions"):
            return False
        return _all_hook_cmds_are_ags(obj.get("hooks"))

    if rel == "opencode.json":
        try:
            obj = json.loads(disk_norm)
            staged_obj = json.loads(staged_norm)
        except ValueError:
            return False
        if not isinstance(obj, dict) or not (set(obj.keys()) <= {"$schema", "instructions", "permission", "agent", "mcp"}):
            return False
        if obj.get("instructions") != ["AGENTS.md"]:
            return False
        if "permission" in obj and obj["permission"] != staged_obj.get("permission"):
            return False
        mcp = obj.get("mcp")
        if mcp is not None and (not isinstance(mcp, dict) or not (set(mcp.keys()) <= {"ags-studio"})):
            return False
        disk_agents = obj.get("agent")
        staged_agents = staged_obj.get("agent")
        if not isinstance(disk_agents, dict) or not isinstance(staged_agents, dict):
            return False
        if set(disk_agents.keys()) != set(staged_agents.keys()):
            return False
        for rname, dval in disk_agents.items():
            if not _is_legacy_stock_opencode_agent(dval, staged_agents[rname]):
                return False
        return True

    if rel == ".opencode/plugins/ags-hooks.ts":
        imports = re.findall(r'(?m)^import\s+.*?from\s+["\']([^"\']+)["\']', disk_norm)
        return (
            "export const AgsHooksPlugin = async (" in disk_norm
            and "function runAgsHook(" in disk_norm
            and '".ags"' in disk_norm
            and '"cli.py"' in disk_norm
            and set(imports) <= {"node:child_process", "node:fs", "node:path"}
        )

    return False


def _file_bytes(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


class _SyncFiles:
    """Keep the first observation until sync itself changes a file."""

    def __init__(self) -> None:
        self.expected: dict[Path, bytes | None] = {}
        self.applied: list[tuple[Path, bytes | None]] = []
        self.created_dirs: set[Path] = set()

    def read(self, path: Path) -> bytes | None:
        if path not in self.expected:
            self.expected[path] = _file_bytes(path)
        return self.expected[path]

    def check(self, path: Path) -> None:
        if _file_bytes(path) != self.expected[path]:
            raise _SyncConflict(f"{path} changed during sync. Retry with stable project files.")

    def check_all(self) -> None:
        # Recheck the configuration and manifest last, just before committing the manifest.
        for path in reversed(self.expected):
            self.check(path)

    def replace(self, path: Path, data: bytes, *, final: bool = False) -> None:
        # Scope the final pre-replace check to this call of the shared atomic writer.
        token = _before_replace.set(self.check_all if final else lambda: self.check(path))
        try:
            _atomic_write_bytes(path, data)
        finally:
            _before_replace.reset(token)

    def write(self, path: Path, data: bytes | None) -> None:
        previous = self.expected[path]
        if previous == data:
            return
        if data is None:
            self.check(path)
            path.unlink()
        else:
            for parent in path.parents:
                if parent.exists():
                    break
                self.created_dirs.add(parent)
            self.replace(path, data)
        self.applied.append((path, previous))
        self.expected[path] = data

    def rollback(self) -> None:
        failures = []
        for path, previous in reversed(self.applied):
            try:
                if _file_bytes(path) != self.expected[path]:
                    continue
                if previous is None:
                    path.unlink(missing_ok=True)
                else:
                    self.replace(path, previous)
            except _SyncConflict:
                continue
            except OSError as exc:
                failures.append(f"{path}: {exc}")
        for directory in sorted(self.created_dirs, key=lambda p: len(p.parts), reverse=True):
            try:
                if not any(directory.iterdir()):
                    directory.rmdir()
            except FileNotFoundError:
                continue
            except OSError as exc:
                failures.append(f"{directory}: {exc}")
        if failures:
            raise OSError("Incomplete sync rollback: " + "; ".join(failures))


def _sync_mcp_json(
    mcp_path: Path,
    staged_bytes: bytes | None,
    enable_mcp: bool,
    force: bool,
    files: _SyncFiles,
) -> tuple[str, bool]:
    """Apply requested `ags-studio` MCP state to `.mcp.json` while preserving other servers and keys."""
    prev = files.read(mcp_path)
    if enable_mcp and staged_bytes is not None:
        ags_entry = json.loads(staged_bytes.decode("utf-8"))["mcpServers"]["ags-studio"]
        if prev is None:
            files.write(mcp_path, staged_bytes)
            return "written", True

        try:
            existing = json.loads(prev.decode("utf-8-sig"))
        except ValueError:
            existing = None
        if not isinstance(existing, dict) or (
            "mcpServers" in existing and not isinstance(existing["mcpServers"], dict)
        ):
            if force:
                files.write(mcp_path, staged_bytes)
                return "written", True
            return "preserved", False

        servers = existing.setdefault("mcpServers", {})
        entry = servers.setdefault("ags-studio", {})
        if isinstance(entry, dict):
            entry.update(ags_entry)
        elif force:
            servers["ags-studio"] = ags_entry
        else:
            return "preserved", False
        merged_bytes = (json.dumps(existing, indent=2) + "\n").encode("utf-8")
        files.write(mcp_path, merged_bytes)
        return "merged", True

    # Disable MCP: remove ONLY `ags-studio`, unlinking `.mcp.json` iff no other servers/keys remain.
    if prev is None:
        return "absent", False
    try:
        existing = json.loads(prev.decode("utf-8-sig"))
    except ValueError:
        return "preserved", False
    if not isinstance(existing, dict) or not isinstance(existing.get("mcpServers"), dict):
        return "preserved", False
    servers = existing["mcpServers"]
    if "ags-studio" not in servers:
        return "untouched", False
    servers.pop("ags-studio", None)
    has_other = bool(servers) or any(k != "mcpServers" for k in existing)
    if has_other:
        stripped_bytes = (json.dumps(existing, indent=2) + "\n").encode("utf-8")
        files.write(mcp_path, stripped_bytes)
        return "stripped", False
    files.write(mcp_path, None)
    return "unlinked", False


def _update_manifest_harness_files(
    target_path: Path,
    selected_harnesses: list[str],
    written_rels: list[str],
    prev_harness_files: list[str],
    prev_harness_hashes: dict[str, str] | None = None,
    preserved_rels: set[str] | None = None,
    files: _SyncFiles | None = None,
    manifest: dict[str, Any] | None = None,
) -> None:
    manifest_path = target_path / ".ags" / "manifest.json"
    if files is None:
        files = _SyncFiles()
    if manifest is None:
        original = files.read(manifest_path)
        if original is None:
            return
        try:
            manifest = json.loads(original.decode("utf-8-sig"))
        except ValueError:
            return
    prev_hashes = dict(prev_harness_hashes or manifest.get("harness_file_hashes") or {})
    preserved_set = set(preserved_rels or ())
    active_prefixes = tuple(
        pref for h in selected_harnesses for pref in _HARNESS_PREFIXES.get(h, ())
    )
    written_set = set(written_rels)
    kept_other: list[str] = []
    for old_rel in prev_harness_files:
        if any(old_rel == p or old_rel.startswith(p) for p in active_prefixes):
            if old_rel not in written_set:
                if old_rel == ".mcp.json":
                    prev_hashes.pop(old_rel, None)
                    continue
                if old_rel in preserved_set:
                    kept_other.append(old_rel)
                    continue
                files.write(target_path / old_rel, None)
                prev_hashes.pop(old_rel, None)
        else:
            kept_other.append(old_rel)

    new_hashes = dict(prev_hashes)
    for rel in sorted(written_set):
        if rel in preserved_set:
            continue
        content = files.read(target_path / rel)
        if content is not None:
            new_hashes[rel] = _sha256_bytes(content)

    all_tracked = sorted(written_set | set(kept_other))
    manifest["harness_files"] = all_tracked
    manifest["harness_file_hashes"] = {k: new_hashes[k] for k in all_tracked if k in new_hashes}
    files.replace(manifest_path, (json.dumps(manifest, indent=2) + "\n").encode("utf-8"), final=True)


def find_core_dir(explicit_core: Path | str | None = None) -> Path:
    """Locate the AGS `core/` template source tree."""
    if explicit_core is not None:
        if not str(explicit_core).strip():
            raise ValueError("Pass a non-empty AGS core directory to `--core`.")
        cand = Path(explicit_core).resolve()
        if not cand.is_dir():
            raise FileNotFoundError(f"core directory not found: {cand}")
        return validate_core_dir(cand)

    if not str(__file__).startswith("<ags-bundle:"):
        mod_file = Path(__file__).resolve()
        for cand in (mod_file.parent / "_core", mod_file.parents[1] / "core"):
            if cand.exists() or cand.is_symlink():
                return validate_core_dir(cand)

    home = Path.home()
    candidates = [
        Path.cwd() / "core",
        home / ".gemini" / "config" / "plugins" / "agents-game-studio" / "core",
        home / ".codex" / "plugins" / "agents-game-studio" / "core",
        home / ".agents" / "plugins" / "agents-game-studio" / "core",
    ]
    found = {cand.resolve() for cand in candidates if cand.exists() or cand.is_symlink()}
    if len(found) > 1:
        raise ValueError("Multiple AGS core candidates found. Pass `--core <path-to-ags/core>`.")
    if found:
        return validate_core_dir(found.pop())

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
    """Assemble a new AGS v4 game project into `target`."""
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


def _plan_mount_changes(
    target: Path,
    stage: Path,
    previous: dict[str, str],
    managed: dict[str, str],
    preserved: list[str],
    force: bool,
    files: _SyncFiles,
) -> dict[str, bytes | None]:
    """Compare the clean assembly with disk, keeping the last stock hash for local edits."""
    changes: dict[str, bytes | None] = {}
    for rel in sorted(previous.keys() | managed.keys()):
        disk = files.read(target / rel)
        disk_hash = _sha256_bytes(disk) if disk is not None else None
        if disk_hash == managed.get(rel):
            continue
        if not force and disk_hash is not None and disk_hash != previous.get(rel):
            preserved.append(rel)
            if rel in previous:
                managed[rel] = previous[rel]
            else:
                del managed[rel]
            continue
        changes[rel] = (stage / rel).read_bytes() if rel in managed else None
    return changes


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
    files = _SyncFiles()
    manifest_bytes = files.read(target_path / ".ags/manifest.json")
    project_yaml = files.read(target_path / "project.yaml")
    local_yaml = files.read(target_path / "project.local.yaml")
    py_data = _project_mapping(project_yaml.decode("utf-8-sig")) if project_yaml is not None else {}
    local_data = _project_mapping(local_yaml.decode("utf-8-sig"), "project.local.yaml") if local_yaml is not None else {}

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

    try:
        prev_manifest_data = json.loads((manifest_bytes or b"{}").decode("utf-8-sig"))
    except ValueError:
        prev_manifest_data = {}
    if not isinstance(prev_manifest_data, dict):
        prev_manifest_data = {}
    prev_managed = prev_manifest_data.get("managed_files") or {}
    prev_harness_files = list(prev_manifest_data.get("harness_files") or [])
    prev_harness_hashes = {
        str(k): str(v) for k, v in (prev_manifest_data.get("harness_file_hashes") or {}).items()
    }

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

    if core_path is None:
        # Offline fallback: verify already-mounted cartridges satisfy engine + genres
        mounted_roles = load_roles_from_mounted(target_path)
        # Preserved edits from old packs stay in the manifest but must not reactivate their agents.
        pack = ENGINE_PACK_MAP[eng]
        expected = {Path(rel).stem for rel in prev_managed if rel.startswith(".ags/roles/")}
        # The manifest tracks ownership, so an active role with a preexisting override may be absent.
        for registry in (_ENGINE_GENERALISTS, *_ENGINE_DOMAIN_SPECIALISTS.values()):
            for engine_name, names in registry.items():
                if ENGINE_PACK_MAP[engine_name] == pack:
                    expected.update(names)
                else:
                    expected.difference_update(names)
        roles = [
            role for role in mounted_roles
            if role.category != "engine"
            or (eng != "none" and ENGINE_PACK_MAP.get(str(role.meta.get("engine", "")).lower()) == pack)
        ]
        mounted = {role.name for role in roles if role.body}
        required = [target_path / ".ags" / "genres" / f"{g}.md" for g in selected_genres]
        required.extend(target_path / ".ags" / "rules" / Path(rel).name for rel in prev_managed if rel.startswith(".ags/rules/"))
        if eng != "none":
            required.append(target_path / "docs" / "engine-reference" / eng / "VERSION.md")
        if (
            prev_manifest_data.get("engine") != eng
            or not CORE_ROLES.union(expected).issubset(mounted)
            or (eng != "none" and not any(role.category == "engine" and role.body for role in roles))
            or any(not p.is_file() or not p.read_bytes().strip() for p in required)
        ):
            raise FileNotFoundError(
                "Offline sync requires a matching manifest, engine, roles, rules and genre cartridges. "
                "Pass `--core <path-to-ags/core>` to mount the required packs."
            )

    # Stage all adapter outputs off-target first so protected files are never clobbered on write/permission failure.
    files.read(target_path / ".ags/cli.py")
    if "claude" in selected_harnesses:
        files.read(target_path / ".mcp.json")
    for rel in prev_harness_files:
        files.read(target_path / rel)
    staged_files: dict[str, bytes] = {}
    to_write: dict[str, bytes | None] = {}
    with tempfile.TemporaryDirectory(prefix="ags-sync-stage-") as stage_tmp:
        stage_root = Path(stage_tmp)
        if core_path is not None:
            roles = assemble_common(
                core_path,
                stage_root,
                engine=eng,
                rigor=eff_rigor or None,
                genres=selected_genres,
                enable_mcp=mcp_active,
                explicit_mcp=enable_mcp,
                sync_only=True,
                force=force,
                defer_config=True,
            )
            manifest = json.loads((stage_root / ".ags/manifest.json").read_bytes())
            managed = manifest["managed_files"]
            to_write = _plan_mount_changes(target_path, stage_root, prev_managed, managed, preserved, force, files)
            manifest["managed_files"] = dict(sorted(managed.items()))
            for rel in ("project.yaml", ".gitignore", ".gitattributes"):
                if files.read(target_path / rel) is None:
                    to_write[rel] = (stage_root / rel).read_bytes()
        else:
            manifest = dict(prev_manifest_data)
            manifest["mcp_enabled"] = mcp_active
            manifest["genres"] = selected_genres
            managed = dict(prev_managed)
            keep_genres = set(selected_genres)
            for rel, prev_hash in list(prev_managed.items()):
                if rel.startswith(".ags/genres/") and Path(rel).stem not in keep_genres:
                    disk = files.read(target_path / rel)
                    if disk is None:
                        managed.pop(rel, None)
                    elif not force and _sha256_bytes(disk) != prev_hash:
                        preserved.append(rel)
                    else:
                        to_write[rel] = None
                        managed.pop(rel, None)
            manifest["managed_files"] = dict(sorted(managed.items()))
            bundle_standalone_cli(stage_root / ".ags/cli.py")
        to_write[".ags/cli.py"] = (stage_root / ".ags/cli.py").read_bytes()

        # Adapters consume the effective rules, including preserved and user-added Markdown.
        for rule in (target_path / ".ags/rules").glob("*.md"):
            rel = rule.relative_to(target_path).as_posix()
            if rel not in to_write:
                (stage_root / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(rule, stage_root / rel)
        for h in selected_harnesses:
            if h == "universal":
                continue
            adapter_fn = _ADAPTERS[h]
            for wpath in adapter_fn(stage_root, roles, enable_mcp=mcp_active):
                rel = str(wpath.relative_to(stage_root)).replace("\\", "/")
                staged_files[rel] = wpath.read_bytes()

    prev_set = set(prev_harness_files)
    written: list[str] = []
    preserved_harness: set[str] = set()

    for rel, staged_bytes in staged_files.items():
        if rel == ".mcp.json":
            continue
        disk_bytes = files.read(target_path / rel)
        if not force and disk_bytes is not None:
            if disk_bytes == staged_bytes:
                written.append(rel)
                continue
            if rel not in prev_set:
                is_protected = True
            elif rel in prev_harness_hashes:
                is_protected = _sha256_bytes(disk_bytes) != prev_harness_hashes[rel]
            else:
                is_protected = not _is_legacy_stock_harness_file(rel, disk_bytes, staged_bytes)
            if is_protected:
                preserved_harness.add(rel)
                if rel not in preserved:
                    preserved.append(rel)
                continue
        to_write[rel] = staged_bytes
        written.append(rel)

    # Protect stale files that were locally edited (or legacy-unhashed and still present) from unlinking.
    stale_protected: set[str] = set()
    if not force:
        staged_set = set(staged_files.keys())
        for old_rel in prev_harness_files:
            if old_rel == ".mcp.json" or old_rel in staged_set:
                continue
            old_bytes = files.read(target_path / old_rel)
            if old_bytes is not None:
                if old_rel not in prev_harness_hashes:
                    stale_protected.add(old_rel)
                elif _sha256_bytes(old_bytes) != prev_harness_hashes[old_rel]:
                    stale_protected.add(old_rel)

    if engine is not None or genres is not None or enable_mcp is not None:
        original = project_yaml if project_yaml is not None else to_write.get("project.yaml")
        if original is not None:
            to_write["project.yaml"] = update_project_yaml(
                original.decode("utf-8"), eng if engine is not None else None,
                selected_genres if genres is not None else None, enable_mcp,
            ).encode("utf-8")

    files.check_all()
    try:
        for rel, payload in to_write.items():
            files.write(target_path / rel, payload)

        if "claude" in selected_harnesses:
            mcp_action, track_mcp = _sync_mcp_json(
                target_path / ".mcp.json",
                staged_files.get(".mcp.json"),
                enable_mcp=mcp_active,
                force=force,
                files=files,
            )
            if track_mcp:
                written.append(".mcp.json")
            elif mcp_action == "preserved":
                preserved_harness.add(".mcp.json")
                if ".mcp.json" not in preserved:
                    preserved.append(".mcp.json")

        for rel, payload in to_write.items():
            if payload is None:
                _prune_empty_parents(target_path / rel, target_path)
        for rel_p in preserved:
            sys.stderr.write(f"[PRESERVED LOCAL EDIT] {rel_p} (pass --force to overwrite)\n")

        _update_manifest_harness_files(
            target_path,
            selected_harnesses,
            written,
            prev_harness_files,
            prev_harness_hashes=prev_harness_hashes,
            preserved_rels=preserved_harness | stale_protected,
            files=files,
            manifest=manifest,
        )
    except BaseException:
        files.rollback()
        raise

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
