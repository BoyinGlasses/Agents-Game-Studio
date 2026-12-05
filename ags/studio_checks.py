"""Studio v3 deterministic checks (`lfs`, `save-compat`, `l10n`, `assets`, `compliance`, `migrate-v2`)."""

from __future__ import annotations

import fnmatch
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from ags.config import (
    find_project_root,
    get_yaml_key,
    load_yaml,
    resolve_code_root,
    resolve_config,
    resolve_genres,
)

_LFS_HEAVY_EXTS = frozenset({".psd", ".wav", ".ogg", ".fbx", ".glb", ".uasset", ".umap", ".blend", ".mp4"})
_ASSET_NAME_RE = re.compile(r"^[a-z0-9]+_[a-z0-9]+_[a-z0-9_]+_[a-z0-9]+\.[a-z0-9]+$")
_VALID_PROVENANCE = frozenset({"human", "ai-assisted", "ai-generated"})
_PLACEHOLDER_RE = re.compile(r"\{([A-Za-z0-9_]+)\}|%([sdif])")
_HARDCODED_UI_RE = re.compile(
    r"""(?:\.text|\.SetText|Label\.new\(\)|Button\.new\(\))\s*(?:=|\()\s*"([A-Za-z][^"{}%]{2,})" """.strip()
)

_SKIP_WALK_DIRS = frozenset(
    {".git", ".ags", ".godot", "Library", "Temp", "Obj", "Binaries", "Intermediate", "DerivedDataCache", "Saved", "node_modules", "__pycache__", "target"}
)


def _iter_repo_files(root: Path) -> list[Path]:
    out: list[Path] = []
    if not root.is_dir():
        return out
    for p in sorted(root.rglob("*")):
        if any(part in _SKIP_WALK_DIRS for part in p.relative_to(root).parts):
            continue
        if p.is_file():
            out.append(p)
    return out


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
    """Verify monotonic save_version migrators (`v1 -> v2 -> ...`) and golden save fixtures."""
    proj_root = find_project_root(root)
    fixtures_dir = proj_root / "tests" / "fixtures" / "saves"
    code_root, _ = resolve_code_root(proj_root)

    migrator_edges: set[tuple[int, int]] = set()
    mig_re = re.compile(r"migrate_v?(\d+)_to_v?(\d+)", re.I)

    scan_dirs = [proj_root / code_root] if code_root and (proj_root / code_root).is_dir() else []
    if (proj_root / "tests").is_dir():
        scan_dirs.append(proj_root / "tests")

    for sdir in scan_dirs:
        for fpath in sdir.rglob("*"):
            if fpath.is_file() and fpath.suffix.lower() in (".gd", ".cs", ".cpp", ".h", ".rs", ".ts", ".lua", ".py", ".gml"):
                txt = fpath.read_text(encoding="utf-8-sig", errors="replace")
                for m in mig_re.finditer(txt):
                    migrator_edges.add((int(m.group(1)), int(m.group(2))))

    fixture_versions: list[int] = []
    errors: list[str] = []
    if fixtures_dir.is_dir():
        for fp in sorted(fixtures_dir.glob("*.json")):
            rel = str(fp.relative_to(proj_root)).replace("\\", "/")
            try:
                data = json.loads(fp.read_text(encoding="utf-8-sig"))
                ver = data.get("save_version", data.get("version"))
                if isinstance(ver, int):
                    fixture_versions.append(ver)
                else:
                    errors.append(f"{rel}: missing integer `save_version` field")
            except Exception as exc:
                errors.append(f"{rel}: invalid JSON save fixture ({exc})")

    if not migrator_edges and not fixture_versions and not errors:
        return 0, "SAVE_COMPAT: NOT ASSESSED (no save migrators or tests/fixtures/saves/*.json found)\n"

    all_vers = sorted(set(fixture_versions) | {v for edge in migrator_edges for v in edge})
    if len(all_vers) >= 2:
        min_v, max_v = min(all_vers), max(all_vers)
        for v in range(min_v, max_v):
            if (v, v + 1) not in migrator_edges:
                errors.append(f"SAVE_COMPAT: missing monotonic migrator step v{v} -> v{v + 1}")

    status = "FAIL" if errors else "PASS"
    lines = [
        f"SAVE_COMPAT: status={status} versions={all_vers} migrators={len(migrator_edges)} fixtures={len(fixture_versions)}"
    ]
    lines.extend(errors)
    return (1 if errors else 0), "\n".join(lines) + "\n"


def _extract_placeholders(text: str) -> set[str]:
    return {m.group(1) or f"%{m.group(2)}" for m in _PLACEHOLDER_RE.finditer(text)}


def run_check_l10n(root: Path | None = None) -> tuple[int, str]:
    """Check hardcoded UI strings, locale key parity, `{placeholder}` safety, and string freeze."""
    proj_root = find_project_root(root)
    code_root, _ = resolve_code_root(proj_root)
    errors: list[str] = []
    warnings: list[str] = []

    if code_root and (proj_root / code_root).is_dir():
        for fpath in sorted((proj_root / code_root).rglob("*")):
            if not fpath.is_file() or fpath.suffix.lower() not in (".gd", ".cs", ".ts", ".tsx", ".lua", ".rs"):
                continue
            rel = str(fpath.relative_to(proj_root)).replace("\\", "/")
            for lineno, line in enumerate(fpath.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
                if "tr(" in line or "Localize" in line or "i18n" in line:
                    continue
                if _HARDCODED_UI_RE.search(line):
                    warnings.append(f"L10N_HARDCODED: {rel}:{lineno}: hardcoded UI string assignment")

    locale_dirs = [d for d in (proj_root / "locales", proj_root / "assets" / "locales", proj_root / "localization") if d.is_dir()]
    locale_maps: dict[str, dict[str, str]] = {}
    base_bytes = b""
    for ldir in locale_dirs:
        for jf in sorted(ldir.glob("*.json")):
            try:
                raw_b = jf.read_bytes()
                obj = json.loads(raw_b.decode("utf-8-sig"))
                if isinstance(obj, dict):
                    locale_maps[jf.stem] = {str(k): str(v) for k, v in obj.items()}
                    if jf.stem in ("en", "en_US", "en-US", "base") or not base_bytes:
                        base_bytes = raw_b
            except Exception as exc:
                errors.append(f"L10N_FORMAT: {jf.name}: invalid JSON ({exc})")

    if len(locale_maps) >= 2:
        base_lang = "en" if "en" in locale_maps else sorted(locale_maps)[0]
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
    if freeze_path.is_file() and base_bytes:
        expected_sha = freeze_path.read_text(encoding="utf-8").strip().split()[0]
        actual_sha = hashlib.sha256(base_bytes).hexdigest()
        if expected_sha != actual_sha:
            errors.append("L10N_FREEZE_BREACH: base locale strings changed while `.ags/state/string-freeze.sha256` is active")

    status = "FAIL" if errors else ("WARN" if warnings else "PASS")
    lines = [f"L10N_CHECK: status={status} locales={len(locale_maps)} errors={len(errors)} warnings={len(warnings)}"]
    lines.extend(errors)
    lines.extend(warnings)
    return (1 if errors else 0), "\n".join(lines) + "\n"


def run_check_assets(root: Path | None = None) -> tuple[int, str]:
    """Validate studio asset naming (`[category]_[context]_[name]_[variant].[ext]`) and AI provenance manifest."""
    proj_root = find_project_root(root)
    errors: list[str] = []
    warnings: list[str] = []

    manifest = proj_root / "design" / "assets" / "asset-manifest.md"
    if manifest.is_file():
        txt = manifest.read_text(encoding="utf-8-sig", errors="replace")
        rows = [ln for ln in txt.splitlines() if ln.strip().startswith("|") and not re.match(r"^\|\s*[-:]+", ln.strip())]
        if len(rows) > 1:
            header_low = rows[0].lower()
            has_prov_col = "provenance" in header_low
            if not has_prov_col:
                errors.append("ASSET_MANIFEST: design/assets/asset-manifest.md is missing mandatory `Provenance` column")
            else:
                cols = [c.strip().lower() for c in rows[0].strip("|").split("|")]
                prov_idx = next((i for i, c in enumerate(cols) if "provenance" in c), -1)
                for r_idx, row in enumerate(rows[1:], 2):
                    cells = [c.strip() for c in row.strip("|").split("|")]
                    if 0 <= prov_idx < len(cells):
                        pval = cells[prov_idx].lower().strip("`*")
                        if pval not in _VALID_PROVENANCE:
                            errors.append(
                                f"ASSET_PROVENANCE: row {r_idx} has invalid provenance '{cells[prov_idx]}' (expected: human | ai-assisted | ai-generated)"
                            )

    asset_dirs = [d for d in (proj_root / "assets", proj_root / "Assets" / "Art", proj_root / "Assets" / "Audio") if d.is_dir()]
    checked = 0
    media_exts = {".png", ".jpg", ".webp", ".ogg", ".wav", ".mp3", ".fbx", ".glb"}
    for adir in asset_dirs:
        for fpath in sorted(adir.rglob("*")):
            if not fpath.is_file() or fpath.suffix.lower() not in media_exts:
                continue
            checked += 1
            rel = str(fpath.relative_to(proj_root)).replace("\\", "/")
            if not _ASSET_NAME_RE.match(fpath.name):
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
        mtxt = manifest.read_text(encoding="utf-8-sig", errors="replace").lower()
        if ("ai-generated" in mtxt or "ai-assisted" in mtxt) and "steam" in cert_targets:
            triggers.append("Steam Valve AI Disclosure: Pre-Generated AI Content declaration required")

    status = "FAIL" if errors else ("WARN" if warnings else "PASS")
    lines = [f"COMPLIANCE_CHECK: status={status} triggers={len(triggers)} errors={len(errors)} warnings={len(warnings)}"]
    for t in triggers:
        lines.append(f"TRIGGER: {t}")
    lines.extend(errors)
    lines.extend(warnings)
    return (1 if errors else 0), "\n".join(lines) + "\n"


def migrate_v2_config(dry_run: bool = False, root: Path | None = None) -> tuple[int, str]:
    """Upgrade `project.yaml` from `schema_version: 1` (v2.0) to `schema_version: 2` (v3.0)."""
    proj_root = find_project_root(root)
    py_path = proj_root / "project.yaml"
    if not py_path.is_file():
        return 1, "MIGRATE_V2: project.yaml not found.\n"

    orig = py_path.read_text(encoding="utf-8-sig", errors="replace")
    diag = load_yaml(py_path)
    data = diag.data

    updated = re.sub(r"(?m)^schema_version:\s*1\s*$", "schema_version: 2", orig)
    updated = re.sub(r"(?m)^(\s*version:\s*)2\.0\.0\s*$", r"\g<1>3.0.0", updated)
    updated = updated.replace("AGS v2", "AGS v3")

    canonical_genres, _ = resolve_genres(data)
    if "genres:" not in updated:
        g_val = "[" + ", ".join(canonical_genres) + "]" if canonical_genres else "[]"
        updated = updated.rstrip() + f"\n\ngenres: {g_val}\n"

    ct = get_yaml_key(data, "platform.cert_tier")
    if ct in ("steam", "itch") and "cert_targets:" not in updated:
        if "platform:" in updated:
            updated = re.sub(r"(?m)^platform:\s*$", f"platform:\n  cert_targets: [{ct}]", updated, count=1)
        else:
            updated = updated.rstrip() + f"\nplatform:\n  cert_targets: [{ct}]\n"

    if get_yaml_key(data, "platform.online") == "true" and "network:" not in updated:
        updated = updated.rstrip() + "\nnetwork:\n  topology: dedicated-server\n"

    if dry_run:
        return 0, "DRY RUN — migrate-v2 preview:\n" + updated

    py_path.write_text(updated, encoding="utf-8")
    return 0, "MIGRATE_V2: upgraded project.yaml to schema_version: 2 (AGS v3.0.0).\n"
