"""Ported CCGS studio checks, tree hashing, and engine-aware static validators."""

from __future__ import annotations

import datetime as _dt
import glob as _glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import uuid
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import zip_longest
from pathlib import Path
from typing import Any

from ags.config import (
    find_project_root,
    get_yaml_key,
    load_yaml,
    parse_frontmatter,
    parse_yaml_with_diagnostics,
    resolve_code_root,
    resolve_config,
)
from ags.studio_checks import (
    migrate_v2_config as _migrate_v2_impl,
    migrate_v3_config as _migrate_v3_impl,
    run_check_assets,
    run_check_compliance,
    run_check_creativity,
    run_check_l10n,
    run_check_lfs,
    run_check_save_compat,
)
from ags.validators import (
    detect_engine as _detect_engine,
    validate_bevy,
    validate_custom,
    validate_gamemaker,
    validate_godot,
    validate_love2d_defold,
    validate_single_engine_file,
    validate_ugc,
    validate_unity,
    validate_unreal,
    validate_web,
)

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover - Python 3.10 fallback
    tomllib = None  # type: ignore[assignment]


@dataclass
class CheckResult:
    """Result of running an observation or validation check."""

    returncode: int = 0
    stdout: str = ""
    stderr: str = ""


NOT_A_SYSTEM_GDD_EXACT = frozenset(
    {
        "game-concept.md",
        "systems-index.md",
        "game-pillars.md",
        "gameplay-tags.md",
        "fixture-swap-ledger.md",
        "entity-registry.md",
    }
)

IGNORED_DIRS = frozenset(
    {
        ".git",
        ".godot",
        ".vs",
        ".idea",
        ".internal",
        ".next",
        ".nuxt",
        "Library",
        "Temp",
        "Obj",
        "Logs",
        "UserSettings",
        "Binaries",
        "DerivedDataCache",
        "Intermediate",
        "Saved",
        "Cache",
        "node_modules",
        "target",
        "dist",
        ".vite",
        ".urc",
        "__pycache__",
        ".venv",
        "venv",
        ".mypy_cache",
        ".pytest_cache",
    }
)

ROOT_IGNORED_DIRS = frozenset({"Build", "Builds", "build", "out", "coverage"})

_POSIX_CLASSES: dict[str, str] = {
    "[:space:]": r" \t\n\r\f\v",
    "[:blank:]": r" \t",
    "[:digit:]": r"0-9",
    "[:alpha:]": r"A-Za-z",
    "[:alnum:]": r"A-Za-z0-9",
    "[:upper:]": r"A-Z",
    "[:lower:]": r"a-z",
    "[:word:]": r"A-Za-z0-9_",
    "[:punct:]": r"!\"#$%&'()*+,\-./:;<=>?@\[\]^_`{|}~\\",
}


def _posix_ere_to_python(pattern: str) -> re.Pattern[str]:
    converted = pattern
    for posix_cls, chars in _POSIX_CLASSES.items():
        converted = converted.replace(posix_cls, chars)
    return re.compile(converted)


def _is_system_gdd(path: Path) -> bool:
    name = path.name
    if name in NOT_A_SYSTEM_GDD_EXACT or name.startswith("gdd-cross-review-"):
        return False
    return True


def _norm_path(path: str | Path) -> str:
    return str(path).replace("\\", "/")


def _run_cmd(args: list[str], cwd: Path, stdin_bytes: bytes | None = None, timeout: int = 15) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        args,
        cwd=str(cwd),
        input=stdin_bytes,
        capture_output=True,
        timeout=timeout,
        check=False,
    )


def _git_blob_hash_file(path: Path) -> str:
    """Hash a file via `git hash-object`, falling back to pure-Python git blob SHA-1."""
    git_bin = shutil.which("git")
    if git_bin:
        try:
            proc = subprocess.run(
                [git_bin, "hash-object", "--", str(path)],
                capture_output=True,
                timeout=10,
                check=False,
            )
            if proc.returncode == 0:
                out = proc.stdout.decode("utf-8", errors="replace").strip()
                if out:
                    return out
        except OSError:
            pass
    data = path.read_bytes()
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def _git_blob_hash_bytes(data: bytes) -> str:
    """Hash raw bytes via `git hash-object --stdin`, falling back to git blob SHA-1."""
    git_bin = shutil.which("git")
    if git_bin:
        try:
            proc = subprocess.run(
                [git_bin, "hash-object", "--stdin"],
                input=data,
                capture_output=True,
                timeout=10,
                check=False,
            )
            if proc.returncode == 0:
                out = proc.stdout.decode("utf-8", errors="replace").strip()
                if out:
                    return out
        except OSError:
            pass
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


# ---------------------------------------------------------------------------
# 1. adr-dep-graph
# ---------------------------------------------------------------------------

def adr_dep_graph(adr_dir: Path | str | None = None, root: Path | None = None) -> CheckResult:
    """Build ADR dependency graph and detect cycles using Kahn's algorithm."""
    proj_root = find_project_root(root)
    target_dir = Path(adr_dir) if adr_dir is not None else (proj_root / "docs" / "architecture")

    if not target_dir.is_dir():
        adr_files: list[Path] = []
    else:
        adr_files = sorted(
            p for p in target_dir.iterdir()
            if p.is_file() and p.name.startswith("adr-") and p.name.endswith(".md")
        )

    if not adr_files:
        lines = [
            "ADRS: 0",
            "EDGES:",
            f"  (none — no ADRs in {_norm_path(target_dir)})",
        ]
        return CheckResult(0, "\n".join(lines) + "\n")

    edges: list[tuple[str, str]] = []
    no_deps: list[str] = []

    for fpath in adr_files:
        m_id = re.search(r"adr-[0-9]+", fpath.name, re.I)
        from_id = m_id.group(0).lower() if m_id else fpath.stem.lower()
        try:
            text = fpath.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            no_deps.append(from_id)
            continue

        in_sec = False
        deps_rows: list[str] = []
        for line in text.splitlines():
            if line.startswith("## "):
                in_sec = "## ADR Dependencies" in line
            elif in_sec and "**Depends On**" in line:
                deps_rows.append(line)

        if not deps_rows:
            no_deps.append(from_id)
            continue

        targets = sorted(
            {m.lower() for row in deps_rows for m in re.findall(r"adr-[0-9]+", row, re.I)}
        )
        for t in targets:
            if t != from_id:
                edges.append((from_id, t))

    out: list[str] = [f"ADRS: {len(adr_files)}", "EDGES:"]
    if not edges:
        out.append("  (none)")
    else:
        for a, b in edges:
            out.append(f"  {a} -> {b}")

    if no_deps:
        out.append("NO_DEPS_SECTION: " + ", ".join(no_deps))

    if edges:
        nodes: set[str] = set()
        out_deg: dict[str, int] = {}
        rev_adj: dict[str, list[str]] = {}
        fwd_adj: dict[str, list[str]] = {}
        for a, b in edges:
            nodes.add(a)
            nodes.add(b)
            out_deg[a] = out_deg.get(a, 0) + 1
            out_deg.setdefault(b, 0)
            rev_adj.setdefault(b, []).append(a)
            fwd_adj.setdefault(a, []).append(b)

        queue = sorted(n for n in nodes if out_deg.get(n, 0) == 0)
        removed: set[str] = set()
        while queue:
            cur = queue.pop(0)
            if cur in removed:
                continue
            removed.add(cur)
            for parent in rev_adj.get(cur, ()):
                out_deg[parent] -= 1
                if out_deg[parent] == 0:
                    queue.append(parent)

        remaining = sorted(n for n in nodes if n not in removed)
        for node in remaining:
            outs = "".join(f" -> {dst}" for dst in fwd_adj.get(node, ()))
            out.append(f"CYCLE: {node}{outs}")

    return CheckResult(0, "\n".join(out) + "\n")


# ---------------------------------------------------------------------------
# 2. gdd-structure-check
# ---------------------------------------------------------------------------

_GDD_HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(?:\d+(?:[.)][ \t]*|[ \t]+))?(.+)$")
_GDD_PLACEHOLDER_RE = re.compile(r"\[To be designed\]|\bTODO\b|\bTBD\b", re.I)
_GDD_STANDARD_REQUIRED = ("Overview", "Detailed Rules", "Edge Cases", "Dependencies", "Acceptance Criteria")
_GDD_FULL_REQUIRED = (
    "Overview",
    "Player Fantasy",
    "Detailed Rules",
    "Formulas",
    "Edge Cases",
    "Dependencies",
    "Tuning Knobs",
    "Acceptance Criteria",
)


def _gdd_sources(proj_root: Path) -> tuple[Path, ...]:
    module_dir = Path(__file__).parent
    return proj_root / ".ags", module_dir / "_core", module_dir.parent / "core"


def _gdd_template_lines(proj_root: Path) -> set[str]:
    """Exclude unchanged example rows and prose, even in partially filled drafts."""
    for source in _gdd_sources(proj_root):
        template = source / "templates" / "game-design-document.md"
        if template.is_file():
            return {line.strip() for line in template.read_text(encoding="utf-8-sig").splitlines()}
    return set()


def _gdd_sections(body: str, extensions: tuple[str, ...] = ()) -> dict[str, list[str]]:
    """Keep subsection content under its parent, bounded by peer or higher headings."""
    titles = (*_GDD_FULL_REQUIRED, "Detailed Design", "Summary", "Cross-References", *extensions)
    patterns = [(name, re.compile(re.escape(name) + r"(?!\w)", re.I)) for name in titles]
    sections: dict[str, list[str]] = {}
    active: list[tuple[int, str]] = []
    fence = ""
    for raw in re.sub(r"<!--.*?(?:-->|\Z)", "", body, flags=re.S).splitlines():
        line = raw.strip()
        if fence:
            if line.startswith(fence) and not line.strip(fence[0]):
                fence = ""
                continue
        elif line.startswith(("```", "~~~")):
            fence = line[:3]
            continue
        elif heading := _GDD_HEADING_RE.match(raw):
            depth = len(heading[1])
            while active and active[-1][0] >= depth:
                active.pop()
            if depth >= 2:
                for name, pattern in patterns:
                    if pattern.match(heading[2]):
                        label = "Detailed Rules" if name == "Detailed Design" else name
                        sections.setdefault(label, [])
                        active.append((depth, label))
                        break
            continue
        if active:
            # A nested required section owns its data. Ordinary subheadings keep the parent.
            label = active[-1][1]
            if label == "Summary" and re.match(r">\s*\*\*Quick reference\*\*", line, re.I):
                continue
            if not fence or label not in ("Dependencies", "Cross-References"):
                sections[label].append(line)
    return sections


def _gdd_example(line: str, template: set[str]) -> bool:
    return line in template or "[e.g." in line.casefold()


def _gdd_has_content(lines: list[str], template: set[str]) -> bool:
    # Bracketed author prompts can span multiple lines.
    lines = re.sub(r"^\[[^\[\]]*\]$", "", "\n".join(lines), flags=re.M).splitlines()
    for i, line in enumerate(lines):
        if not line or _gdd_example(line, template) or _GDD_PLACEHOLDER_RE.search(line):
            continue
        if "|" in line and i + 1 < len(lines) and re.fullmatch(r"[| :\t-]+", lines[i + 1]):
            continue  # A table header without data is still a skeleton.
        text = re.sub(r"\[[^\]]*\](?!\()", "", line)
        if re.search(r"[^\W_]", text):
            return True
    return False


def _load_genre_gdd_extensions(proj_root: Path, genres: list[str]) -> dict[str, list[str]]:
    """Map `system_type` -> required genre section titles from mounted `.ags/genres/` (or `core/genres/`)."""
    ext_map: dict[str, list[str]] = {}
    if not genres:
        return ext_map
    search_dirs = [source / "genres" for source in _gdd_sources(proj_root)]

    for slug in genres:
        gpath = next((d / f"{slug}.md" for d in search_dirs if (d / f"{slug}.md").is_file()), None)
        if gpath is None:
            continue
        meta, _ = parse_frontmatter(gpath.read_text(encoding="utf-8-sig", errors="replace"))
        gext = meta.get("gdd_extensions")
        if isinstance(gext, dict):
            for stype, headings in gext.items():
                key = str(stype).strip().lower()
                if isinstance(headings, list):
                    bucket = ext_map.setdefault(key, [])
                    for h in headings:
                        hs = str(h).strip()
                        if hs and hs not in bucket:
                            bucket.append(hs)
    return ext_map


def _check_single_gdd(
    fpath: Path,
    genre_exts: dict[str, list[str]],
    proj_root: Path,
    project_configured: bool,
    template: set[str],
) -> list[str]:
    try:
        content = fpath.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        content = ""
    meta, body = parse_frontmatter(content)
    stype = str(meta.get("system_type") or "").strip().lower()
    extensions = tuple(genre_exts.get(stype, ()))
    sections = _gdd_sections(body, extensions)
    filled = {name for name, rows in sections.items() if _gdd_has_content(rows, template)}
    present = [name for name in _GDD_FULL_REQUIRED if name in filled]
    absent = [name for name in _GDD_FULL_REQUIRED if name not in filled]
    lines = [f"{fpath.name} PRESENT: {','.join(present)}"]
    if absent:
        lines.append(f"{fpath.name} ABSENT:  {','.join(absent)}")

    if project_configured:
        eff_wf = resolve_config(proj_root, system=fpath.stem).get("effective_workflow") or "minimal"
        if eff_wf != "minimal" and "Summary" not in filled:
            reason = "empty or template-only" if "Summary" in sections else "missing"
            lines.append(f"{fpath.name} SUMMARY_ABSENT: {reason} ## Summary section")
        req_for_tier = (
            _GDD_FULL_REQUIRED
            if eff_wf == "full"
            else (_GDD_STANDARD_REQUIRED if eff_wf == "standard" else ())
        )
        tier_missing = [sec for sec in req_for_tier if sec in absent]
        if tier_missing:
            lines.append(f"{fpath.name} TIER_MISSING ({eff_wf}): {','.join(tier_missing)}")

    if extensions:
        g_pres = [name for name in extensions if name in filled]
        g_abs = [name for name in extensions if name not in filled]
        if g_pres:
            lines.append(f"{fpath.name} GENRE_EXT_PRESENT ({stype}): {','.join(g_pres)}")
        if g_abs:
            lines.append(f"{fpath.name} GENRE_EXT_ABSENT ({stype}):  {','.join(g_abs)}")

    empty = [name for name in sections if name not in filled]
    if empty:
        lines.append(f"{fpath.name} PLACEHOLDER: empty or template-only sections: {','.join(empty)}")
    if _GDD_PLACEHOLDER_RE.search(body):
        lines.append(f"{fpath.name} PLACEHOLDER: contains [To be designed] / TODO / TBD markers")
    return lines


def gdd_structure_check(target: Path | str | None = None, root: Path | None = None) -> CheckResult:
    """Report canonical GDD sections, workflow tier requirements, system_type genre extensions, and placeholders."""
    proj_root = find_project_root(root if root is not None else target)
    cfg = resolve_config(proj_root)
    is_cfg = bool(cfg.get("project_configured"))
    genre_exts = _load_genre_gdd_extensions(proj_root, list(cfg.get("genres") or []))
    template = _gdd_template_lines(proj_root)

    if target is not None:
        tpath = Path(target)
        if not tpath.is_absolute():
            if root is not None:
                tpath = (proj_root / tpath) if (proj_root / tpath).exists() else (Path.cwd() / tpath)
            else:
                tpath = (Path.cwd() / tpath) if (Path.cwd() / tpath).exists() else (proj_root / tpath)
        if tpath.is_file():
            return CheckResult(0, "\n".join(_check_single_gdd(tpath, genre_exts, proj_root, is_cfg, template)) + "\n")
        if not tpath.is_dir():
            return CheckResult(1, "", f"Not found: {target}\n")
        gdd_dir = tpath
    else:
        gdd_dir = proj_root / "design" / "gdd"

    if not gdd_dir.is_dir():
        return CheckResult(0, "No system GDDs found in design/gdd/.\n")

    files = sorted(
        p for p in gdd_dir.iterdir()
        if p.is_file() and p.suffix == ".md" and _is_system_gdd(p)
    )
    if not files:
        return CheckResult(0, "No system GDDs found in design/gdd/.\n")

    lines: list[str] = []
    for fpath in files:
        lines.extend(_check_single_gdd(fpath, genre_exts, proj_root, is_cfg, template))
    return CheckResult(0, "\n".join(lines) + "\n")


# ---------------------------------------------------------------------------
# 3. artifact-check
# ---------------------------------------------------------------------------

def _find_catalog(root: Path) -> Path | None:
    candidates = [
        root / ".ags" / "workflow-catalog.yaml",
        root / ".claude" / "docs" / "workflow-catalog.yaml",
        root / "core" / "workflow-catalog.yaml",
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def _match_files(root: Path, pat: str | None) -> list[Path]:
    if not pat:
        return []
    files = {root / name for name in _glob.iglob(pat, root_dir=root, recursive=True)}
    return sorted(path for path in files if path.is_file())


def _receipt_evidence(root: Path, path: Path, text: str, *, current_only: bool = False) -> tuple[str, str]:
    """Observe recorded results without running the producer or rewriting its receipt."""
    try:
        receipt = json.loads(text)
    except ValueError:
        return "NOT_ASSESSED", "invalid JSON receipt"
    if not isinstance(receipt, dict):
        return "NOT_ASSESSED", "invalid receipt"

    tree = receipt.get("tree_hash")
    verdict = receipt.get("verdict")
    checks = receipt.get("checks")
    checks = checks if isinstance(checks, list) else []
    statuses = [c.get("status") if isinstance(c, dict) else None for c in checks]
    capabilities = receipt.get("capabilities")
    capabilities = capabilities if isinstance(capabilities, dict) else {}
    if receipt.get("errors") or any(s in ("FAIL", "BLOCKED") for s in [verdict, *statuses, *capabilities.values()]):
        if current_only and tree and tree != compute_tree_hash(root):
            return "STALE", "failure belongs to an earlier build"
        return "FAIL", "failed receipt or check"
    if receipt.get("invalidated") or receipt.get("stale") or verdict == "STALE":
        return "STALE", "invalidated receipt"
    if verdict not in ("PASS", "WARN", "CONCERNS"):
        return "NOT_ASSESSED", "missing or unassessed receipt verdict"

    if path.name == "media-receipt.json":
        from ags.media import compute_media_hash

        if receipt.get("scope") != "project" or not receipt.get("media_hash"):
            return "NOT_ASSESSED", "missing project media evidence"
        if receipt["media_hash"] != compute_media_hash(root):
            return "STALE", "media_hash mismatch"
        if not statuses or any(s not in ("PASS", "WARN") for s in statuses):
            return "NOT_ASSESSED", "missing or unassessed media checks"
    elif path.name == "receipt.json":
        if tree and (receipt.get("tree_hash_after", tree) != tree or tree != compute_tree_hash(root)):
            return "STALE", "tree_hash mismatch"
        if receipt.get("verification_tier") == "STATIC_ONLY":
            return "NOT_ASSESSED", "STATIC_ONLY verification"
        if capabilities.get("tests") != "PASS":
            return "NOT_ASSESSED", "missing test runner evidence"
        if not tree:
            return "NOT_ASSESSED", "missing tree_hash"
    return "PRESENT", ""


_SMOKE_SUITES = {"AUTOMATED TESTS", "TESTS", "TEST SUITE", "SUITE", "CI TESTS", "CI RESULTS", "AUTOMATED TESTS (LOCAL)"}
_SMOKE_COUNTERS = {"TOTAL", "PASSED", "FAILED", "FAIL", "FAILURE", "FAILURES", "SKIPPED"}
_SMOKE_RUNNERS = {"RUNNER", "SUITE RUNNER", "CI JOB"}
_SMOKE_MANUAL = {"SAVE/LOAD", "BATCH 1", "BATCH 2", "BATCH 3", "PLATFORM CHECKS"}
_SMOKE_PERFORMANCE = {"PERFORMANCE", "FRAME TIME", "FPS"}
_SMOKE_LABELS = {
    "BUILD ID": "BUILD", "CI BUILD ID": "CI BUILD", "OVERALL VERDICT": "VERDICT", "LOCAL RUNNER": "RUNNER",
    "SAVE LOAD": "SAVE/LOAD", "SAVE-LOAD": "SAVE/LOAD", "DATA INTEGRITY": "SAVE/LOAD", "FAILED TESTS": "FAILED",
}
_SMOKE_MISSING = re.compile(r"^[\[<]|\b(?:N/A|NONE|MISSING|UNAVAILABLE|NOT CONFIGURED|NOT INSTALLED|NOT STARTED|PENDING|PLACEHOLDER|TBD|TODO)\b", re.I)


def _smoke_table(rows: list[list[str]]) -> Iterator[tuple[str, str]]:
    """Check each suite before comparing the combined run with reported totals."""
    columns = rows[0]
    if len(set(columns)) != len(columns):
        yield "TABLE", "INCOMPLETE"
    status_columns = {"STATUS", "RESULT", "RUNNER STATUS", "OUTCOME"}
    suite_columns = {"SUITE", "TEST SUITE", "NAME", "GROUP"}
    suite_index = next((i for i, column in enumerate(columns) if column in suite_columns), None)
    if suite_index is None:
        suite_index = next((i for i, column in enumerate(columns) if column not in _SMOKE_COUNTERS | status_columns | {
            "BUILD", "BUILD ID", "CI BUILD", "CI BUILD ID", "PLATFORM", "ENVIRONMENT", "TREE HASH", "COMMIT",
            "RUNNER", "LOG", "RESULTS",
        }), 0)
    passed = 0
    totals = []
    for cells in rows[1:]:
        if len(cells) != len(columns) or not cells or not cells[0]:
            yield "TABLE", "INCOMPLETE"
        counts = {}
        for index, (label, value) in enumerate(zip_longest(columns, cells, fillvalue="")):
            if index == suite_index:
                continue
            label = _SMOKE_LABELS.get(label, label)
            if label in _SMOKE_COUNTERS and not re.fullmatch(r"[0-9]{1,20}", value):
                yield "TABLE", "INCOMPLETE"
                yield "TABLE", value
            elif label in ("PASSED", "TOTAL"):
                counts[label] = int(value)
            elif label in _SMOKE_COUNTERS or label in ("EXIT", "EXIT CODE"):
                yield label, value
            elif label in status_columns:
                yield "RUNNER STATUS", value
            elif label in ("BUILD", "CI BUILD", "PLATFORM", "ENVIRONMENT", "TREE HASH", "COMMIT", "LOG", "RESULTS"):
                yield label, value
            elif label == "RUNNER":
                yield "SUITE RUNNER", value
            elif not label:
                yield "TABLE", value
        count = counts.get("PASSED", 0)
        if not count or counts.get("TOTAL", count) != count:
            yield "TABLE", "INCOMPLETE"
        elif suite_index < len(cells) and cells[suite_index].upper() == "TOTAL":
            totals.append(str(count))
        else:
            passed += count
    # Keep suite counts local. Only the combined run can corroborate a separate summary.
    yield "SECTION", columns[0]
    yield "PASSED", str(passed)
    for total in totals:
        yield "TOTAL", total


def _smoke_fields(text: str) -> Iterator[tuple[str, str]]:
    """Read Markdown fields and test-run counters without losing their source."""
    table: list[list[str]] = []
    for raw in text.splitlines() + [""]:
        line = raw.strip().lstrip("- >\t")
        if "|" in line and (table or line.startswith("|") or line.partition("|")[0].strip().upper() in _SMOKE_SUITES
                             or {cell.strip().upper().replace("_", " ") for cell in line.split("|")} >= {"PASSED", "FAILED"}):
            cells = [cell.strip() for cell in line.removeprefix("|").removesuffix("|").split("|")]
            if all(re.fullmatch(r":?-+:?", cell) for cell in cells):
                continue
            labels = [cell.upper().replace("_", " ") for cell in cells]
            if "PASSED" in labels and "FAILED" in labels and labels[0] not in _SMOKE_COUNTERS:
                if table:
                    yield from _smoke_table(table)
                table = [labels]
            elif table:
                table.append(cells)
            elif labels[0] in _SMOKE_COUNTERS and len(cells) % 2 == 0:
                yield from zip(labels[::2], cells[1::2])
            else:
                yield labels[0], " | ".join(cells[1:])
            continue
        if table:
            yield from _smoke_table(table)
            table = []
        if not line:
            continue
        if line.startswith("#"):
            line = line.lstrip("# ")
            if ":" not in line:
                yield "SECTION", line.upper()
                continue
        if line.startswith("<test-run"):
            try:
                run = ET.fromstring(line)
            except ET.ParseError:
                yield "AUTOMATED TESTS", "INCOMPLETE"
                continue
            if run.tag == "test-run":
                yield "SECTION", "AUTOMATED TESTS"
                if not {"passed", "failed"} <= run.attrib.keys():
                    yield "XML", "INCOMPLETE"
                for key in ("passed", "failed", "skipped", "total", "result"):
                    if key in run.attrib:
                        yield key.upper(), run.attrib[key]
            continue
        parts = re.split(r"[:=]", line, maxsplit=1)
        if len(parts) == 2:
            yield parts[0].strip().upper().replace("_", " "), parts[1].strip()
        else:
            yield "", line


def _smoke_summary(name: str, value: str) -> Iterator[tuple[str, str]]:
    """Only a runner's result field can contribute counts from prose."""
    count = r"(\d+|NO) (?:TESTS? )?(PASSED|FAILED|FAILURES?|SKIPPED)"
    for part in re.split(r"\s*[,;|]\s*", value.upper().rstrip(".")):
        # Read fractions first so the denominator in '0/12 passed' cannot count as a pass.
        fraction = re.fullmatch(r"(?:PASS(?:ED)? )?(\d+)\s*(?:/|OF)\s*(\d+)(?: (?:TESTS? )?PASSED)?", part)
        named = re.fullmatch(r"(TOTAL|PASSED|FAILED|FAILURES|SKIPPED)[:= ]+(\d+)", part)
        if fraction:
            yield "PASSED", fraction[1]
            yield "TOTAL", fraction[2]
        elif re.fullmatch(rf"{count}(?: +{count})*", part):
            for number, label in re.findall(count, part):
                yield label, "0" if number == "NO" else number
        elif named:
            yield named[1], named[2]
        else:
            yield name, part


def _smoke_records(text: str) -> Iterator[tuple[str, str]]:
    """Bind unlabelled counts to the current suite and job details to their CI job."""
    scope = ""
    for name, value in _smoke_fields(text):
        name = _SMOKE_LABELS.get(name, name)
        if name == "SECTION":
            scope = _SMOKE_LABELS.get(value, value)
            # A bare label such as "Failed tests" sets scope. Other titles can carry outcomes anywhere.
            if value not in _SMOKE_LABELS:
                yield name, value
            continue
        if name in _SMOKE_COUNTERS:
            if name not in ("TOTAL", "PASSED") or scope in _SMOKE_SUITES or scope in ("RUNNER", "CI JOB"):
                yield name, value
            continue
        if scope == "CI JOB" and name in ("BUILD", "RESULTS", "LOG"):
            name = "CI " + name
        if name and name not in ("CI BUILD", "CI LOG", "CI RESULTS"):
            scope = name
        if not name:
            if scope in _SMOKE_SUITES or (scope == "VERDICT" and re.match(r"PASS\b", value, re.I)):
                name = scope
            elif scope in ("RUNNER", "CI JOB"):
                name = "AUTOMATED TESTS"
        yield name, value


def _runner_matches_build(fields: dict[str, list[str]], needs_ci: bool) -> bool:
    runners = fields.keys() & {"RUNNER", "CI JOB"}
    if len(runners) != 1 or (needs_ci and "CI JOB" not in runners):
        return False
    job = fields["CI JOB" if "CI JOB" in runners else "RUNNER"][0]
    if re.match(r"PASS(?:ED)?\b", job, re.I):
        return False
    build_id = re.compile(r"\bBUILD(?: ID)?[ #:=]+([^\s,;)|]+)", re.I)
    builds = build_id.findall(job) + fields.get("CI BUILD", [])
    for key in _SMOKE_SUITES:
        for result in fields.get(key, []):
            builds.extend(build_id.findall(result))
    if any(candidate != fields["BUILD"][0] for candidate in builds):
        return False
    if "RUNNER" in runners:
        return True
    if any(not v.upper().startswith("NOT RUN") for v in fields.get("AUTOMATED TESTS (LOCAL)", [])):
        return False
    logs = [job, *fields.get("CI RESULTS", []), *fields.get("CI LOG", [])]
    if any(re.search(r"\b(?:UNVERIFIED|NOT (?:THE )?SAME|NO LOGS?|NOT AVAILABLE)\b", log, re.I) for log in logs):
        return False
    for key in ("PLATFORM", "ENVIRONMENT", "TREE HASH", "COMMIT"):
        if "CI " + key in fields and fields["CI " + key] != fields.get(key):
            return False
    if not builds and not re.search(r"\bSAME[ -]BUILD\b", job, re.I):
        return False
    return any(re.search(r"\.(?:LOG|XML|TRX|TXT|JSON|HTML)\b|<TEST-RUN\b|HTTPS?://", log, re.I) for log in logs)


def _measured_performance(value: str) -> bool:
    if _SMOKE_MISSING.search(value) or re.search(r"\b(?:UNMEASURED|NO MEASUREMENT|NOT MEASURED|NO CAPTURE)\b", value, re.I):
        return False
    for observation in re.split(r"[,;|]", value.upper()):
        if re.search(r"\b(?:TARGET|ESTIMATED?|BUDGET|GOAL)\b|[<>\[\]]", observation):
            continue
        if re.search(r"\b\d+(?:\.\d+)?\s*(?:FPS|MS)\b", observation):
            return True
    return False


def _smoke_result(key: str, value: str) -> str:
    """Classify a single observation. A failure takes priority over missing evidence."""
    if key == "SECTION":
        # Use a heading's context for contradictions without counting the heading as a completed check.
        for label in _SMOKE_MANUAL | _SMOKE_RUNNERS | _SMOKE_PERFORMANCE | _SMOKE_LABELS.keys():
            if value.startswith(label + " "):
                key = _SMOKE_LABELS.get(label, label)
                value = value[len(label):].lstrip(" —–-")
                break
    # Only discard completed zero counters, never a verdict like 'FAIL: 0 of 5 restored'.
    if key in _SMOKE_COUNTERS and value.isascii() and value.isdecimal():
        if key in ("TOTAL", "PASSED"):
            return "" if value.strip("0") else "NOT_ASSESSED"
        if not value.strip("0"):
            return ""
        return "NOT_ASSESSED" if key == "SKIPPED" else "FAIL"
    if key in _SMOKE_COUNTERS and key != "FAIL" and (not value or _SMOKE_MISSING.search(value)):
        return "NOT_ASSESSED"
    if key in ("EXIT", "EXIT CODE") and value.isdecimal():
        return "FAIL" if value.strip("0") else ""
    if key in _SMOKE_RUNNERS:
        # Only the wrapper is command syntax. Keep the command's reported outcome in the scan.
        value = re.sub(r"^TIMEOUT\s+\d+(?:\.\d+)?[SMHD]?\s+(?=\S)", "", value)
    result = f"{key}: {value}"
    result = re.sub(r"\b(?:0+|NO) (?:TESTS? )?(?:FAILED|FAILURES?|SKIPPED)(?=\s*(?:[,;|.)]|$))", "", result)
    if re.search(r"\b(?:(?<!-)FAIL(?! STATE)(?:ED|URES?)?|BLOCKED|(?<!-)TIMED? ?OUT|CRASHED|EXIT(?: CODE)?[: ]+124|"
                 r"NOT PASS(?:ED)?|(?<!NO )(?:(?:LOST|CORRUPTED) (?:SAVE|PROGRESS|DATA)|"
                 r"(?:SAVE(?:/LOAD)?|PROGRESS|DATA)[: |]+(?:LOST|CORRUPTED|LOSS)))\b", result):
        return "FAIL"
    if key in _SMOKE_MANUAL:
        for passed, total in re.findall(r"\b(\d+)\s*(?:/|OF)\s*(\d+)\b", value):
            if passed != total or not total.strip("0"):
                if key == "SAVE/LOAD" and "RESTORED" in value and total.strip("0"):
                    return "FAIL"
                return "NOT_ASSESSED"
        if key != "SAVE/LOAD" and (_SMOKE_MISSING.search(value) or re.match(r"0 (?:TESTS? )?PASSED\b", value)):
            return "NOT_ASSESSED"
    if re.search(r"\bSTALE\b", result):
        return "STALE"
    if key in ("TABLE", "SUITE RUNNER", "RUNNER") and value in ("TIMEOUT", "ERROR", "CRASHED"):
        return "FAIL"
    if key in ("RUNNER STATUS", "EXIT", "EXIT CODE"):
        if re.search(r"\b(?:TIMEOUT|ERROR|CRASHED)\b", value):
            return "FAIL"
        if key != "RUNNER STATUS" or not re.match(r"(?:PASS(?:ED)?|OK|SUCCESS(?:FUL)?|COMPLETED?)\b", value):
            return "NOT_ASSESSED"
    # Only the local automated run can be replaced. Preserve manual and platform gaps.
    if key in ("RUNNER", "AUTOMATED TESTS", "AUTOMATED TESTS (LOCAL)") and value.startswith("NOT RUN"):
        return "NOT_RUN"
    if key in _SMOKE_RUNNERS and (not value or _SMOKE_MISSING.search(value) or re.search(r"\bNOT\s", value)):
        return "NOT_ASSESSED"
    if key in _SMOKE_PERFORMANCE and (_SMOKE_MISSING.search(value) or re.search(r"\bNO (?:MEASUREMENT|CAPTURE)\b", value)):
        return "NOT_ASSESSED"
    if re.search(r"\b(?:NOT (?:ASSESSED|VERIFIED|RUN|CHECKED|MEASURED|CONFIRMED)|STATIC ONLY|QUICK|"
                 r"UNMEASURED|SKIPPED|INCOMPLETE|UNKNOWN|UNCONFIRMED|(?:MISSING|NO) (?:TEST )?RUNNER)\b", result):
        return "NOT_ASSESSED"
    return ""


def _smoke_evidence(root: Path, text: str) -> tuple[str, str]:
    """A claimed pass cannot override a failed batch or an unrun required check."""
    fields: dict[str, list[str]] = {}
    outcomes = set()
    for name, raw in _smoke_records(text):
        if name in _SMOKE_SUITES:
            fields.setdefault(name, []).append(raw)
        entries = _smoke_summary(name, raw) if name in _SMOKE_SUITES else [(name, raw)]
        for key, content in entries:
            status = _smoke_result(key, content.upper().replace("_", " "))
            if status == "FAIL":
                return "FAIL", "failed smoke check"
            if status:
                outcomes.add(status)
            elif key not in _SMOKE_SUITES:
                fields.setdefault(key, []).append(content)

    if "STALE" in outcomes:
        return "STALE", "stale smoke evidence"
    if "NOT_ASSESSED" in outcomes:
        return "NOT_ASSESSED", "incomplete smoke run"
    for key in ("BUILD", "PLATFORM", "ENVIRONMENT", "RUNNER", "CI JOB", "TREE HASH", "COMMIT"):
        values = fields.get(key, [])
        if len(set(values)) > 1 or (not values and key in ("BUILD", "PLATFORM", "ENVIRONMENT")):
            return "NOT_ASSESSED", "missing or ambiguous candidate or runner"
        if values and (not re.search(r"\w", values[0]) or _SMOKE_MISSING.search(values[0])):
            return "NOT_ASSESSED", "missing candidate or runner"
    needs_ci = "NOT_RUN" in outcomes or bool(fields.keys() & {"CI TESTS", "CI RESULTS", "CI BUILD", "CI LOG"})
    if not _runner_matches_build(fields, needs_ci):
        return "NOT_ASSESSED", "missing runner or unverified build"
    passed = fields.get("PASSED", [])
    if not passed or not passed[0].isdecimal() or len(set(passed + fields.get("TOTAL", []))) != 1:
        return "NOT_ASSESSED", "missing or incomplete test count"
    if not any(_measured_performance(v) for key in _SMOKE_PERFORMANCE for v in fields.get(key, [])):
        return "NOT_ASSESSED", "unmeasured performance"

    requested_platform = any(re.search(r"--platform(?:\s+|=)(?:pc|console|mobile|all)\b", value, re.I)
                             for value in fields.get("MODE", []))
    if requested_platform and not fields.get("PLATFORM CHECKS"):
        return "NOT_ASSESSED", "missing platform checks"
    # Save/load and measurements can document Batch 3 without a separate summary.
    for key in ("VERDICT", "BATCH 1", "BATCH 2", "SAVE/LOAD", "BATCH 3", "PLATFORM CHECKS"):
        for value in fields.get(key, [] if key in ("BATCH 3", "PLATFORM CHECKS") else [""]):
            if key == "SAVE/LOAD" and re.match(r"N/A\b", value, re.I):
                if re.search(r"\b(?:UNIMPLEMENTED|NOT IMPLEMENTED)\b", value, re.I) and "OUT OF SCOPE" in value.upper():
                    continue
            if not re.match(r"PASS\b", value, re.I):
                return "NOT_ASSESSED", f"unconfirmed {key.lower()}"

    tree = fields.get("TREE HASH", [""])[0]
    if tree and tree.lower() != compute_tree_hash(root):
        return "STALE", "tree_hash mismatch"
    commit = fields.get("COMMIT", [""])[0]
    if commit and not re.fullmatch(r"[A-Fa-f0-9]{7,64}", commit):
        return "NOT_ASSESSED", "invalid candidate commit"
    if commit and (root / ".git").exists() and shutil.which("git"):
        try:
            head = _run_cmd(["git", "rev-parse", "HEAD"], root)
        except (OSError, subprocess.TimeoutExpired):
            return "NOT_ASSESSED", "cannot read candidate commit"
        if head.returncode or not head.stdout.strip():
            return "NOT_ASSESSED", "cannot read candidate commit"
        if not head.stdout.upper().startswith(commit.upper().encode()):
            return "STALE", "commit mismatch"
        if not tree and ((root / ".git").is_file() or (root / ".git" / "index").is_file()):
            try:
                status = _run_cmd(["git", "status", "--porcelain", "-z", "--untracked-files=all"], root)
            except (OSError, subprocess.TimeoutExpired):
                return "NOT_ASSESSED", "cannot verify candidate worktree"
            if status.returncode:
                return "NOT_ASSESSED", "cannot verify candidate worktree"
            project = _restored_csproj(root)
            changed = []
            tokens = status.stdout.decode("utf-8", errors="replace").split("\0")
            i = 0
            while i < len(tokens):
                entry = tokens[i]
                i += 1
                if len(entry) < 4:
                    continue
                paths = [entry[3:]]
                if "R" in entry[:2] or "C" in entry[:2]:
                    if "R" in entry[:2] and i < len(tokens) and tokens[i]:
                        paths.append(tokens[i])
                    i += 1
                for path in paths:
                    if not _is_tree_excluded(root, path, project):
                        changed.append(path)
            if changed:
                return "STALE", "candidate worktree is dirty"
    elif not tree:
        return "NOT_ASSESSED", "unverified candidate commit"
    return "PRESENT", ""


def _artifact_content(root: Path, path: Path, pattern: re.Pattern[str] | None, evidence: str) -> tuple[str, str]:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        return "NOT_ASSESSED", "unreadable file"
    if not text.strip():
        return "NOT_ASSESSED", "empty file"
    if path.suffix.lower() == ".md":
        text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    if evidence == "media" or path.name.endswith("receipt.json"):
        status, reason = _receipt_evidence(root, path, text, current_only=evidence == "smoke")
        if status != "PRESENT":
            return status, reason
    elif evidence == "smoke":
        status, reason = _smoke_evidence(root, text.replace("*", "").replace("`", ""))
        if status != "PRESENT":
            return status, reason
        if not re.match(r"smoke-\d{4}-\d{2}-\d{2}\b", path.name):
            return "NOT_ASSESSED", "undated smoke report"
    elif path.suffix.lower() == ".md":
        plain = text.replace("*", "").replace("`", "")
        outcomes = re.findall(
            r"(?m)^[- >|#\t]*(?:(?:OVERALL +)?(?:VERDICT|STATUS)\s*[:|]\s*)?"
            r"(FAIL(?! STATE)(?:ED)?|BLOCKED|STALE|NOT[ _](?:ASSESSED|RUN|VERIFIED))(?=\s|[:|(.—-]|$)",
            plain.upper(),
        )
        if any(v in ("FAIL", "FAILED", "BLOCKED") for v in outcomes):
            return "FAIL", "failed artifact"
        if "STALE" in outcomes:
            return "STALE", "stale artifact"
        if outcomes:
            return "NOT_ASSESSED", "unassessed artifact"
        _, body = parse_frontmatter(plain)
        # Bundled CLIs can run without a templates directory. Check the unfilled title fields directly.
        title = body.strip().partition("\n")[0].strip()
        placeholder = re.match(r"# (?:Story \[NNN\]:|ADR-\[NNNN\]:|Sprint \[N\]|"
                               r"[^:]+: \[(?:Working Title|Game Title|Project Name|System Name|Concept Name|"
                               r"Screen / Flow Name|Game Name)\]$)", title)
        body = re.sub(r"(?im)^[ \t-]*(?:#.*|\[?(?:TODO|TBD|To be designed|placeholder)\]?(?::.*)?[ \t]*$)", "", body)
        if not re.search(r"\w", body) or placeholder:
            return "NOT_ASSESSED", "empty or placeholder content"
    if pattern and not pattern.search(text):
        return "PATTERN_MISS", "missing marker"
    return "PRESENT", ""


def _evaluate_artifact(root: Path, art: dict[str, Any] | None) -> tuple[str, str, dict[str, str]]:
    art = art or {}
    any_of = art.get("any_of")
    if any_of is not None:
        if not isinstance(any_of, list) or not any_of:
            return "NOT_ASSESSED", "any_of", {"reason": "invalid alternatives"}
        defaults = {k: art[k] for k in ("pattern", "min_count", "evidence") if k in art}
        priority = ("ABSENT", "NO_CHECK", "PATTERN_MISS", "SHORT", "NOT_ASSESSED", "STALE", "PRESENT", "FAIL")
        results = []
        for idx, alt in enumerate(any_of, 1):
            if not isinstance(alt, dict):
                return "NOT_ASSESSED", "any_of", {"reason": "invalid alternative"}
            status, _, details = _evaluate_artifact(root, defaults | alt)
            details.update(alt=str(idx), alts=str(len(any_of)))
            if status == "PRESENT":
                details["match"] = str(alt.get("glob"))
            results.append((status, "any_of", details))
        return max(results, key=lambda row: priority.index(row[0]))

    glob_pat = art.get("glob")
    if not glob_pat:
        details = {"reason": "MANUAL CHECK NEEDED"}
        if art.get("note"):
            details["note"] = str(art["note"])
        if art.get("scope") and not any(
            _artifact_content(root, path, None, "")[0] != "NOT_ASSESSED" for path in _match_files(root, art["scope"])
        ):
            details.update(reason="no stories in scope", scope=art["scope"])
        return "NO_CHECK", "none", details

    details = {"glob": str(glob_pat)}
    try:
        need = int(str(art.get("min_count", 1)))
        if need < 1:
            raise ValueError
        pattern = _posix_ere_to_python(str(art["pattern"])) if art.get("pattern") else None
    except (ValueError, re.error):
        return "NOT_ASSESSED", "glob", details | {"reason": "invalid pattern or min_count"}

    evidence = str(art.get("evidence", ""))
    files = _match_files(root, str(glob_pat))
    if evidence == "smoke":
        # Exclude the checklist. An older pass must never mask the latest run.
        reports = [p for p in files if p.name != "smoke-tests.md"]
        dated = [p for p in reports if re.match(r"smoke-\d{4}-\d{2}-\d{2}\b", p.name)]
        files = (dated or reports)[-1:]
        receipt = root / ".ags/state/receipt.json"
        if receipt.is_file():
            status, reason = _artifact_content(root, receipt, None, "smoke" if files else "")
            if status == "FAIL" or (not files and status != "PRESENT"):
                return status, "glob", details | {"reason": reason, "source": ".ags/state/receipt.json"}
    elif Path(details["glob"]).name in ("architecture-review-*.md", "gdd-cross-review-*.md"):
        dated = [p for p in files if re.match(r"(?:architecture-review|gdd-cross-review)-\d{4}-\d{2}-\d{2}\b", p.name)]
        files = dated[-1:] or files
    if not files:
        return "ABSENT", "glob", details

    results = [_artifact_content(root, path, pattern, evidence) for path in files]
    count = sum(status == "PRESENT" for status, _ in results)
    details.update(count=str(count), found=str(len(files)))
    if need > 1:
        details["min"] = str(need)
    for status, reason in results:
        if status == "FAIL":
            return status, "glob", details | {"reason": reason}
    if not count:
        priority = ("PATTERN_MISS", "NOT_ASSESSED", "STALE")
        status, reason = max(results, key=lambda result: priority.index(result[0]))
        return status, "glob", details | {"reason": reason}
    if count < need:
        return "SHORT", "glob", details
    return "PRESENT", "glob", details


def artifact_check(phase: str | None = None, root: Path | None = None) -> CheckResult:
    """Evaluate workflow-catalog.yaml step artifacts against files on disk."""
    proj_root = find_project_root(root)
    catalog_path = _find_catalog(proj_root)
    if catalog_path is None:
        return CheckResult(1, "", f"artifact-check: catalog not found under {_norm_path(proj_root)}\n")

    parsed = load_yaml(catalog_path).data
    raw_phases = parsed.get("phases")
    if not isinstance(raw_phases, dict):
        raw_phases = {}

    phases_list: list[tuple[str, list[dict[str, Any]]]] = []
    for pid, pinfo in raw_phases.items():
        steps = pinfo.get("steps") if isinstance(pinfo, dict) else []
        if not isinstance(steps, list):
            steps = []
        phases_list.append((str(pid), [s for s in steps if isinstance(s, dict)]))

    selected = [(pid, steps) for pid, steps in phases_list if not phase or pid == phase]
    if phase and not selected:
        known = ", ".join(pid for pid, _ in phases_list) or "(none parsed)"
        return CheckResult(2, "", f"artifact-check: unknown phase '{phase}' (known: {known})\n")

    total_steps = sum(len(steps) for _, steps in selected)
    no_check = 0
    rows: list[str] = []
    for pid, steps in selected:
        rows.append(f"PHASE: {pid}")
        for st in steps:
            art = st.get("artifact")
            art_dict = art if isinstance(art, dict) else None
            status, kind, det = _evaluate_artifact(proj_root, art_dict)
            if status == "NO_CHECK":
                no_check += 1
            if status in ("NO_CHECK", "NOT_ASSESSED"):
                det["assessment"] = "NOT ASSESSED"
            extra = "".join(f" {k}={v}" for k, v in sorted(det.items()) if v is not None)
            req = str(bool(st.get("required", False))).lower()
            rep = str(bool(st.get("repeatable", False))).lower()
            rows.append(f"  STEP: {st.get('id', '')} required={req} repeatable={rep} check={kind} status={status}{extra}")

    rel_cat = _norm_path(os.path.relpath(catalog_path, proj_root))
    header = [
        f"CATALOG: {rel_cat}",
        f"ROOT: {_norm_path(proj_root)}",
        f"PHASES: {len(selected)}",
        f"STEPS: {total_steps}",
        f"NO_CHECK: {no_check}",
    ]
    return CheckResult(0, "\n".join(header + rows) + "\n")


# ---------------------------------------------------------------------------
# 4. project-coherence
# ---------------------------------------------------------------------------

def project_coherence(root: Path | None = None) -> CheckResult:
    """Compare declared settings in project.yaml against engine files and binaries."""
    proj_root = find_project_root(root)
    checked = 0
    differs = 0
    skipped = 0
    out: list[str] = ["=== project coherence ==="]

    def match(msg: str) -> None:
        nonlocal checked
        checked += 1
        out.append(f"[MATCH]       {msg}")

    def diff(msg: str) -> None:
        nonlocal checked, differs
        checked += 1
        differs += 1
        out.append(f"[DIFFERS]     {msg}")

    def skip(msg: str) -> None:
        nonlocal skipped
        skipped += 1
        out.append(f"[NOT CHECKED] {msg}")

    def summarise() -> CheckResult:
        out.extend(
            [
                "",
                f"checked {checked} · differs {differs} · not checked {skipped}",
                "",
                "Observations only — no verdict. 'not checked' is not agreement:",
                "each line above names why that comparison could not be made.",
            ]
        )
        return CheckResult(0, "\n".join(out) + "\n")

    py_path = proj_root / "project.yaml"
    if not py_path.is_file():
        skip("everything — no project.yaml at the repo root. Run ags-start.")
        return summarise()

    data = load_yaml(py_path).data
    engine = get_yaml_key(data, "engine.name") or ""
    version = get_yaml_key(data, "engine.version") or ""
    rendering = get_yaml_key(data, "engine.rendering") or ""
    physics = get_yaml_key(data, "engine.physics") or ""

    if not engine or engine.lower() == "none":
        skip("every engine check — project.yaml has no engine.name. Run ags-settings.")
        return summarise()

    engine_lc = engine.lower()

    def version_series(value: str) -> str:
        number = re.search(r"[0-9]+\.[0-9]+", value)
        if not number:
            return ""
        series = number.group()
        return re.sub(r"^6000\.", "6.", series) if engine_lc == "unity" else series

    declared = version_series(version)
    verfile = proj_root / "docs" / "engine-reference" / engine_lc / "VERSION.md"
    verfile_rel = f"docs/engine-reference/{engine_lc}/VERSION.md"

    if not verfile.is_file():
        skip(f"pinned-reference checks — {verfile_rel} does not exist")
    else:
        vtext = verfile.read_text(encoding="utf-8-sig", errors="replace")
        fields: dict[str, str] = {}
        for line in vtext.splitlines():
            row = re.fullmatch(r"\|\s*\*\*([^*|]+)\*\*\s*\|([^|]*)\|", line.strip())
            if row:
                fields[row.group(1).lower()] = row.group(2).strip()

        pin_label = "Engine Version"
        if any(key.startswith("engine version (") for key in fields):
            pin_label += f" ({engine_lc})"
        pinned = fields.get(pin_label.lower(), "")
        installed_row = fields.get("installed at pin time", "")

        if not installed_row:
            diff(
                f"{verfile_rel} has no 'Installed at pin time' row. "
                "ags-settings is required to write one; its absence means the probe result was never recorded."
            )
        elif "NOT DETERMINED" in installed_row:
            skip(
                f"pinned-vs-installed — {verfile_rel} records '{installed_row}'. "
                "A probe that did not run has not established a match."
            )
        else:
            match(f"VERSION.md records the installed version at pin time: {installed_row}")

        if not pinned:
            skip(f"project.yaml version vs pinned reference — no {pin_label} row in {verfile_rel}")
        elif pinned.upper() == "UNPINNED":
            skip(f"project.yaml version vs pinned reference — {verfile_rel} marks {pin_label} as UNPINNED")
        elif not version:
            skip("project.yaml version vs pinned reference — project.yaml has no engine.version")
        elif version == pinned or (declared and declared == version_series(pinned)):
            match(f"engine.version ({version}) agrees with {verfile_rel} ({pinned})")
        else:
            diff(
                f"engine.version is '{version}' but {verfile_rel} pins '{pinned}'. "
                "Agents consult the reference file, so they will answer for a version the project does not declare."
            )

    probe = ""
    bin_map = {
        "godot": ("godot", ["--version"]),
        "unity": ("Unity", ["-version"]),
        "unreal": ("UnrealEditor-Cmd", ["-version"]),
    }
    if engine_lc in bin_map:
        bname, bargs = bin_map[engine_lc]
        exe = shutil.which(bname)
        if exe:
            try:
                res = subprocess.run(
                    [exe, *bargs], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10, check=False
                )
                if res.returncode == 0:
                    first = (res.stdout or res.stderr or "").splitlines()
                    probe = first[0].strip() if first else ""
            except (OSError, subprocess.TimeoutExpired):
                probe = ""

    installed = version_series(probe)
    if not installed:
        skip(f"declared version vs installed binary — could not determine the {engine} version on PATH.")
    elif not version:
        skip("declared version vs installed binary — project.yaml has no engine.version")
    elif declared == installed:
        match(f"engine.version {version} matches the installed binary ({probe})")
    else:
        diff(
            f"engine.version is '{version}' but the binary on PATH is '{probe}'. "
            "Build, test and smoke commands target the declared version."
        )

    godot_file = proj_root / "project.godot"
    if engine_lc == "godot":
        if not godot_file.is_file():
            skip("project-file checks — no project.godot in this repo")
        else:
            gtext = godot_file.read_text(encoding="utf-8-sig", errors="replace")
            rm_match = re.search(r'^renderer/rendering_method\s*=\s*"?([a-z_]+)"?', gtext, re.M)
            method = rm_match.group(1) if rm_match else ""
            if not method:
                skip("rendering — project.godot sets no renderer/rendering_method")
            elif not rendering:
                skip("rendering — project.yaml has no engine.rendering")
            else:
                rend_map = {
                    "compatibility": "gl_compatibility",
                    "gl compatibility": "gl_compatibility",
                    "forward+": "forward_plus",
                    "forward_plus": "forward_plus",
                    "forward plus": "forward_plus",
                    "mobile": "mobile",
                }
                want_m_str = rend_map.get(rendering.lower(), "")
                if not want_m_str:
                    skip(f"rendering — engine.rendering '{rendering}' is not mapped to a Godot rendering_method")
                elif want_m_str == method:
                    match(f"engine.rendering ({rendering}) agrees with project.godot ({method})")
                else:
                    diff(
                        f"engine.rendering is '{rendering}' (expects {want_m_str}) but project.godot runs '{method}'."
                    )

            if not physics:
                skip("physics — project.yaml has no engine.physics")
            elif "jolt" in physics.lower():
                node2d_re = re.compile(r"\b(Node2D|CharacterBody2D|RigidBody2D|Area2D|StaticBody2D)\b")
                found_2d = False
                code_root_rel, _ = resolve_code_root(proj_root, base_data=data)
                code_root_label = f"{code_root_rel.rstrip('/')}/" if code_root_rel and code_root_rel != "." else "./"
                src_dir = proj_root / code_root_rel if code_root_rel else proj_root
                if src_dir.is_dir():
                    for dirpath, dirnames, filenames in os.walk(src_dir):
                        dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_DIRS)
                        cur = Path(dirpath)
                        for fname in sorted(filenames):
                            p = cur / fname
                            if p.suffix in (".gd", ".tscn"):
                                try:
                                    if node2d_re.search(p.read_text(encoding="utf-8-sig", errors="replace")):
                                        found_2d = True
                                        break
                                except OSError:
                                    pass
                        if found_2d:
                            break
                if found_2d:
                    diff(
                        f"engine.physics is 'Jolt', but 2D nodes were found under {code_root_label}. "
                        "Jolt is Godot's 3D engine; 2D uses Godot Physics 2D."
                    )
                else:
                    match(f"engine.physics ({physics}) — no 2D nodes found under {code_root_label} to contradict it")
            else:
                match(f"engine.physics ({physics})")
    elif engine_lc == "unity":
        pv_file = proj_root / "ProjectSettings" / "ProjectVersion.txt"
        manifest_file = proj_root / "Packages" / "manifest.json"
        if not pv_file.is_file() and not manifest_file.is_file():
            skip("project-file checks — no ProjectSettings/ProjectVersion.txt or Packages/manifest.json in this repo")
        else:
            if pv_file.is_file() and version:
                pv_text = pv_file.read_text(encoding="utf-8-sig", errors="replace")
                m_ver = re.search(r"^m_EditorVersion:\s*(\S+)", pv_text, re.M)
                editor_ver = m_ver.group(1) if m_ver else ""
                if editor_ver:
                    if declared and declared == version_series(editor_ver):
                        match(f"engine.version ({version}) agrees with ProjectVersion.txt ({editor_ver})")
                    else:
                        diff(f"engine.version is '{version}' but ProjectVersion.txt sets '{editor_ver}'.")
            if manifest_file.is_file() and rendering:
                try:
                    deps = json.loads(manifest_file.read_text(encoding="utf-8-sig")).get("dependencies", {})
                except Exception:
                    deps = {}
                r_low = rendering.lower()
                if r_low == "urp":
                    if "com.unity.render-pipelines.universal" in deps:
                        match("engine.rendering (URP) agrees with Packages/manifest.json")
                    else:
                        diff("engine.rendering is 'URP' but com.unity.render-pipelines.universal is absent from manifest.json.")
                elif r_low == "hdrp":
                    if "com.unity.render-pipelines.high-definition" in deps:
                        match("engine.rendering (HDRP) agrees with Packages/manifest.json")
                    else:
                        diff("engine.rendering is 'HDRP' but com.unity.render-pipelines.high-definition is absent from manifest.json.")
    elif engine_lc.startswith("unreal"):
        uprojects = sorted(proj_root.glob("*.uproject"))
        if not uprojects:
            skip("project-file checks — no *.uproject in this repo")
        elif version:
            try:
                uproj_data = json.loads(uprojects[0].read_text(encoding="utf-8-sig"))
                assoc = str(uproj_data.get("EngineAssociation") or "").strip()
            except Exception:
                assoc = ""
            if not assoc:
                skip(f"project-file checks — {uprojects[0].name} has no EngineAssociation")
            else:
                if declared and declared == version_series(assoc):
                    match(f"engine.version ({version}) agrees with {uprojects[0].name} ({assoc})")
                elif assoc.startswith("{"):
                    skip(f"project-file checks — {uprojects[0].name} uses source-build GUID EngineAssociation")
                else:
                    diff(f"engine.version is '{version}' but {uprojects[0].name} EngineAssociation is '{assoc}'.")
    elif engine_lc == "bevy":
        cargo_file = proj_root / "Cargo.toml"
        if not cargo_file.is_file():
            skip("project-file checks — no Cargo.toml in this repo")
        else:
            cargo_txt = cargo_file.read_text(encoding="utf-8-sig", errors="replace")
            bevy_spec: Any = None
            cargo_err = False
            if tomllib is not None:
                try:
                    cdata = tomllib.loads(cargo_txt)
                    deps = cdata.get("dependencies") or {}
                    ws_deps = (cdata.get("workspace") or {}).get("dependencies") or {}
                    bevy_spec = deps.get("bevy", ws_deps.get("bevy"))
                except Exception:
                    cargo_err = True
            else:
                m_bv = re.search(r'^\s*bevy\s*=\s*(?:"([^"]+)"|\{[^}]*version\s*=\s*"([^"]+)")', cargo_txt, re.M)
                bevy_spec = (m_bv.group(1) or m_bv.group(2)) if m_bv else None
            if cargo_err:
                diff("Cargo.toml is not valid TOML.")
            elif bevy_spec is None:
                diff("engine.name is 'bevy' but Cargo.toml does not declare a `bevy` dependency.")
            else:
                bevy_ver = bevy_spec if isinstance(bevy_spec, str) else (
                    str(bevy_spec.get("version") or "") if isinstance(bevy_spec, dict) else ""
                )
                if version and bevy_ver:
                    if declared and declared == version_series(bevy_ver):
                        match(f"engine.version ({version}) agrees with Cargo.toml bevy ({bevy_ver})")
                    else:
                        diff(f"engine.version is '{version}' but Cargo.toml declares bevy '{bevy_ver}'.")
                else:
                    match("Cargo.toml declares a bevy dependency")
    elif engine_lc == "web":
        pkg_file = proj_root / "package.json"
        if not pkg_file.is_file():
            skip("project-file checks — no package.json in this repo")
        else:
            try:
                pkg = json.loads(pkg_file.read_text(encoding="utf-8-sig"))
            except Exception:
                pkg = None
            if not isinstance(pkg, dict):
                diff("package.json is not valid JSON.")
            else:
                match("package.json is valid JSON")
                all_deps = {
                    **(pkg.get("dependencies") if isinstance(pkg.get("dependencies"), dict) else {}),
                    **(pkg.get("devDependencies") if isinstance(pkg.get("devDependencies"), dict) else {}),
                }
                if "typescript" in all_deps:
                    if (proj_root / "tsconfig.json").is_file():
                        match("tsconfig.json exists for TypeScript dependency")
                    else:
                        diff("package.json declares typescript but tsconfig.json is missing.")
                bcmd = get_yaml_key(data, "commands.build") or ""
                m_script = re.search(r"\b(?:npm|pnpm|yarn|bun)\s+run\s+([A-Za-z0-9:_-]+)", bcmd)
                if m_script:
                    sname = m_script.group(1)
                    scripts = pkg.get("scripts") if isinstance(pkg.get("scripts"), dict) else {}
                    if sname in scripts:
                        match(f"commands.build script '{sname}' exists in package.json")
                    else:
                        diff(f"commands.build invokes script '{sname}' which is absent from package.json scripts.")
    elif engine_lc == "gamemaker":
        yyps = sorted(proj_root.glob("*.yyp"))
        if not yyps:
            skip("project-file checks — no *.yyp in this repo")
        else:
            yyp_raw = yyps[0].read_text(encoding="utf-8-sig", errors="replace")
            try:
                yyp_data = json.loads(re.sub(r",\s*([}\]])", r"\1", yyp_raw))
            except Exception:
                yyp_data = None
            if not isinstance(yyp_data, dict):
                diff(f"{yyps[0].name} is not valid GameMaker .yyp JSON.")
            else:
                ide_ver = str((yyp_data.get("MetaData") or {}).get("IDEVersion") or "").strip()
                if version and ide_ver:
                    if declared and declared == version_series(ide_ver):
                        match(f"engine.version ({version}) agrees with {yyps[0].name} IDEVersion ({ide_ver})")
                    else:
                        diff(f"engine.version is '{version}' but {yyps[0].name} IDEVersion is '{ide_ver}'.")
                else:
                    match(f"{yyps[0].name} is a valid GameMaker project manifest")
    elif engine_lc == "love2d" or (engine_lc == "love2d-defold" and not (proj_root / "game.project").is_file()):
        main_lua = proj_root / "main.lua"
        conf_lua = proj_root / "conf.lua"
        if not main_lua.is_file() and not conf_lua.is_file():
            skip("project-file checks — no main.lua or conf.lua in this repo")
        else:
            if main_lua.is_file():
                match("LOVE2D entry point main.lua exists")
            else:
                diff("conf.lua exists but LOVE2D entry point main.lua is missing.")
            if conf_lua.is_file() and version:
                conf_txt = conf_lua.read_text(encoding="utf-8-sig", errors="replace")
                m_lv = re.search(r"""\bt\.version\s*=\s*["']([0-9]+\.[0-9]+[^"']*)["']""", conf_txt)
                if m_lv:
                    cver = m_lv.group(1)
                    if declared and declared == version_series(cver):
                        match(f"engine.version ({version}) agrees with conf.lua ({cver})")
                    else:
                        diff(f"engine.version is '{version}' but conf.lua sets t.version = '{cver}'.")
    elif engine_lc in ("defold", "love2d-defold"):
        gp = proj_root / "game.project"
        if not gp.is_file():
            skip("project-file checks — no game.project in this repo")
        else:
            gp_txt = gp.read_text(encoding="utf-8-sig", errors="replace")
            m_mc = re.search(r"^\s*main_collection\s*=\s*(\S+)", gp_txt, re.M)
            if m_mc:
                mc_rel = m_mc.group(1).lstrip("/")
                mc_src = mc_rel[:-1] if mc_rel.endswith(".collectionc") else mc_rel
                if (proj_root / mc_src).is_file() or (proj_root / mc_rel).is_file():
                    match(f"game.project main_collection target exists ({mc_src})")
                else:
                    diff(f"game.project main_collection points to '{m_mc.group(1)}' but '{mc_src}' does not exist.")
            else:
                match("game.project manifest exists")
    elif engine_lc == "custom":
        found_manifest = next(
            (name for name in ("CMakeLists.txt", "Makefile", "meson.build", "build.zig") if (proj_root / name).is_file()),
            "",
        )
        if not found_manifest:
            skip("project-file checks — no CMakeLists.txt, Makefile, meson.build, or build.zig in this repo")
        else:
            match(f"custom engine build manifest exists ({found_manifest})")
            if found_manifest == "CMakeLists.txt":
                cmake_clean = "\n".join(
                    ln.split("#", 1)[0]
                    for ln in (proj_root / "CMakeLists.txt").read_text(encoding="utf-8-sig", errors="replace").splitlines()
                )
                if re.search(r"\bproject\s*\(", cmake_clean, re.I):
                    match("CMakeLists.txt declares project()")
                else:
                    diff("CMakeLists.txt is missing a project(...) declaration.")
    elif engine_lc == "roblox" or (engine_lc == "ugc" and (proj_root / "default.project.json").is_file()):
        rojo_file = proj_root / "default.project.json"
        if not rojo_file.is_file():
            skip("project-file checks — no default.project.json in this repo")
        else:
            try:
                rojo = json.loads(rojo_file.read_text(encoding="utf-8-sig"))
            except Exception:
                rojo = None
            if not isinstance(rojo, dict):
                diff("default.project.json is not valid JSON.")
            elif not isinstance(rojo.get("tree"), dict):
                diff("default.project.json is missing required `tree` mapping.")
            else:
                missing_paths: list[str] = []
                stack: list[Any] = [rojo["tree"]]
                while stack:
                    node = stack.pop()
                    if isinstance(node, dict):
                        p_val = node.get("$path")
                        if isinstance(p_val, str) and p_val.strip() and not (proj_root / p_val).exists():
                            missing_paths.append(p_val)
                        for v in node.values():
                            if isinstance(v, dict):
                                stack.append(v)
                if missing_paths:
                    diff(f"default.project.json $path '{missing_paths[0]}' does not exist.")
                else:
                    match("default.project.json tree and $path entries exist")
    elif engine_lc in ("uefn", "ugc"):
        uefn_projs = sorted(proj_root.glob("*.uefnproject"))
        content_dir = proj_root / "Content"
        if not uefn_projs and not content_dir.is_dir():
            skip("project-file checks — no *.uefnproject or Content/ directory in this repo")
        else:
            if uefn_projs:
                try:
                    u_data = json.loads(uefn_projs[0].read_text(encoding="utf-8-sig"))
                except Exception:
                    u_data = None
                if isinstance(u_data, dict):
                    match(f"{uefn_projs[0].name} is valid JSON")
                else:
                    diff(f"{uefn_projs[0].name} is not valid JSON.")
            if content_dir.is_dir():
                match("UEFN Content/ directory exists")
            elif uefn_projs:
                diff(f"{uefn_projs[0].name} exists but Content/ directory is missing.")
    else:
        skip(f"project-file checks — unsupported engine '{engine}'")

    build_cmd = get_yaml_key(data, "commands.build") or ""
    test_cmd = get_yaml_key(data, "commands.test") or ""
    if not build_cmd and not test_cmd:
        skip("command checks — project.yaml declares no commands.build or commands.test")
    else:
        if re.search(r"export-(debug|release|pack)", build_cmd):
            if (proj_root / "export_presets.cfg").is_file():
                match("commands.build names an export preset and export_presets.cfg exists")
            else:
                diff(f"commands.build is '{build_cmd}' but there is no export_presets.cfg.")
        runner_m = re.search(r"(?:res://)?([A-Za-z0-9_/.-]+\.(?:gd|cs|py|sh))", test_cmd)
        if runner_m:
            runner = runner_m.group(1).lstrip("/")
            if (proj_root / runner).is_file():
                match(f"commands.test runner exists ({runner})")
            else:
                diff(f"commands.test is '{test_cmd}' but '{runner}' does not exist.")

    return summarise()


# ---------------------------------------------------------------------------
# 5. review-receipts
# ---------------------------------------------------------------------------

def _is_unexpanded_glob(arg: str) -> bool:
    return any(ch in arg for ch in ("*", "?", "["))


def _section_spans(lines: list[bytes]) -> list[tuple[int, int, str]]:
    """Return 1-based inclusive (start, end, heading) spans split on ^## lines."""
    if not lines:
        return []
    spans: list[tuple[int, int, str]] = []
    seen: dict[str, int] = {}
    pre = True
    start: int | None = None
    heading = ""

    for idx, raw in enumerate(lines, 1):
        text_line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        if text_line.startswith("## "):
            if pre and idx > 1:
                spans.append((1, idx - 1, "__preamble__"))
            pre = False
            if start is not None:
                spans.append((start, idx - 1, heading))
            start = idx
            base = text_line[3:]
            cnt = seen.get(base, 0) + 1
            seen[base] = cnt
            heading = base if cnt == 1 else f"{base} #{cnt}"

    total = len(lines)
    if pre and total > 0:
        spans.append((1, total, "__preamble__"))
    if start is not None:
        spans.append((start, total, heading))
    return spans


def review_receipts(args: list[str], root: Path | None = None) -> CheckResult:
    """Content-hash and per-section delta change detection for review receipts."""
    proj_root = find_project_root(root)
    if not args:
        return CheckResult(
            2,
            "",
            "Usage: check receipts hash <file>... | check <receipt-file> <file>... | sections-hash <file> | sections-check <receipt-file> <file>\n",
        )

    def resolve_path(arg: str) -> Path:
        p = Path(arg)
        return p if p.is_absolute() else (proj_root / p)

    mode = args[0]
    rest = args[1:]

    if mode == "hash":
        if not rest:
            return CheckResult(2, "", "review-receipts: hash mode needs at least one file\n")
        rc = 0
        out_lines: list[str] = []
        err_lines: list[str] = []
        for farg in rest:
            fpath = resolve_path(farg)
            if not fpath.is_file():
                err_lines.append(f"review-receipts: no such file: {farg}")
                rc = 2
                continue
            h = _git_blob_hash_file(fpath)
            out_lines.append(f"Reviewed-Content-Hash: {_norm_path(farg)} {h}")
        return CheckResult(
            rc,
            ("\n".join(out_lines) + "\n") if out_lines else "",
            ("\n".join(err_lines) + "\n") if err_lines else "",
        )

    if mode == "check":
        if len(rest) < 2:
            return CheckResult(2, "", "review-receipts: check mode needs a receipt file and at least one file\n")
        receipt_arg = rest[0]
        file_args = rest[1:]
        receipt_path = resolve_path(receipt_arg)
        if not receipt_path.is_file() or receipt_path.stat().st_size == 0:
            lines = ["RECEIPT: NONE"]
            for farg in file_args:
                if not resolve_path(farg).is_file():
                    if _is_unexpanded_glob(farg):
                        lines.append(f"UNRESOLVED: {_norm_path(farg)}")
                    continue
                lines.append(f"NEW: {_norm_path(farg)}")
            return CheckResult(0, "\n".join(lines) + "\n")

        receipt_lines = receipt_path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        latest_hashes: dict[str, str] = {}
        for rline in receipt_lines:
            if rline.startswith("Reviewed-Content-Hash: "):
                parts = rline[len("Reviewed-Content-Hash: ") :].rsplit(" ", 1)
                if len(parts) == 2:
                    latest_hashes[parts[0]] = parts[1].strip()

        out = [f"RECEIPT: {_norm_path(receipt_arg)}"]
        for farg in file_args:
            fpath = resolve_path(farg)
            if not fpath.is_file():
                if _is_unexpanded_glob(farg):
                    out.append(f"UNRESOLVED: {_norm_path(farg)}")
                continue
            norm = _norm_path(farg)
            stored = latest_hashes.get(norm)
            if not stored:
                out.append(f"NEW: {norm}")
                continue
            current = _git_blob_hash_file(fpath)
            out.append(f"{'UNCHANGED' if current == stored else 'CHANGED'}: {norm}")
        return CheckResult(0, "\n".join(out) + "\n")

    if mode == "sections-hash":
        if not rest or not resolve_path(rest[0]).is_file():
            return CheckResult(2, "", "review-receipts: sections-hash needs an existing file\n")
        farg = rest[0]
        fpath = resolve_path(farg)
        raw_lines = fpath.read_bytes().splitlines(keepends=True)
        norm = _norm_path(farg)
        out = []
        for s, e, heading in _section_spans(raw_lines):
            chunk = b"".join(raw_lines[s - 1 : e])
            shash = _git_blob_hash_bytes(chunk) or "NO-HASH-TOOL"
            out.append(f"Reviewed-Section-Hash: {norm}#{heading} {shash}")
        return CheckResult(0, ("\n".join(out) + "\n") if out else "")

    if mode == "sections-check":
        if len(rest) < 2 or not resolve_path(rest[1]).is_file():
            return CheckResult(2, "", "review-receipts: sections-check needs a receipt file and an existing file\n")
        receipt_path = resolve_path(rest[0])
        farg = rest[1]
        fpath = resolve_path(farg)
        norm = _norm_path(farg)
        prefix = f"Reviewed-Section-Hash: {norm}#"
        stored: dict[str, str] = {}
        if receipt_path.is_file() and receipt_path.stat().st_size > 0:
            for rline in receipt_path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
                if rline.startswith(prefix):
                    body = rline[len(prefix) :]
                    if " " in body:
                        key, hval = body.rsplit(" ", 1)
                        if key:
                            stored[key] = hval.strip()

        out: list[str] = []
        if not stored:
            out.append("SECTIONS: NONE")

        raw_lines = fpath.read_bytes().splitlines(keepends=True)
        current_headings: set[str] = set()
        for s, e, heading in _section_spans(raw_lines):
            current_headings.add(heading)
            cur_hash = _git_blob_hash_bytes(b"".join(raw_lines[s - 1 : e])) or "NO-HASH-TOOL"
            sv = stored.get(heading, "")
            if not sv:
                out.append(f"SECTION-NEW: {heading}")
            elif cur_hash == sv:
                out.append(f"SECTION-UNCHANGED: {heading}")
            else:
                out.append(f"SECTION-CHANGED: {heading}")

        for old_heading in sorted(stored):
            if old_heading not in current_headings:
                out.append(f"SECTION-REMOVED: {old_heading}")

        return CheckResult(0, ("\n".join(out) + "\n") if out else "")

    return CheckResult(
        2,
        "",
        "Usage: check receipts hash <file>... | check <receipt-file> <file>... | sections-hash <file> | sections-check <receipt-file> <file>\n",
    )


# ---------------------------------------------------------------------------
# 6. review-scope
# ---------------------------------------------------------------------------

def _gdd_references(gdd: Path, names: dict[str, str], template: set[str]) -> set[str]:
    """Read declared GDD targets, including legacy dependency lists and system names."""
    _, body = parse_frontmatter(gdd.read_text(encoding="utf-8-sig", errors="replace"))
    sections = _gdd_sections(body)
    refs: set[str] = set()
    for section, header in (("Dependencies", "system"), ("Cross-References", "target gdd")):
        column = None
        for line in sections.get(section, []):
            system = ""
            if "|" in line:
                cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip("|"))]
                labels = [cell.strip("*`").casefold() for cell in cells]
                if header in labels:
                    column = labels.index(header)
                    continue
                if section == "Cross-References":
                    if column is None or column >= len(cells) or _gdd_example(line, template):
                        continue
                    line = cells[column]
                elif column is not None and column < len(cells):
                    system = cells[column]
            elif section == "Cross-References":
                continue
            if _gdd_example(line, template):
                continue

            paths = re.findall(r"[\w.-]+\.md\b", line, re.I)
            if system:
                # The template's System column uses the display name of a kebab-case file.
                filename = re.sub(r"\s+", "-", system.strip("*` ").casefold()) + ".md"
                if filename in names:
                    refs.add(names[filename])
            for path in paths:
                target = names.get(path.casefold(), path)
                if _is_system_gdd(Path(target)):
                    refs.add(target)
    refs.discard(gdd.name)
    return refs


def review_scope(root: Path | None = None) -> CheckResult:
    """Compute incremental GDD review scope and declared dependencies."""
    proj_root = find_project_root(root)
    gdd_dir = proj_root / "design" / "gdd"

    if not gdd_dir.is_dir():
        return CheckResult(
            0,
            "PRIOR_REVIEW: NONE (full review required)\nCHANGED:\n  (no system GDDs found)\n",
        )

    reviews = sorted(
        p for p in gdd_dir.iterdir()
        if p.is_file() and p.name.startswith("gdd-cross-review-") and p.suffix == ".md"
    )
    all_sys_gdds = sorted(
        p for p in gdd_dir.iterdir()
        if p.is_file() and p.suffix == ".md" and _is_system_gdd(p)
    )

    if not reviews:
        lines = ["PRIOR_REVIEW: NONE (full review required)", "CHANGED:"]
        if not all_sys_gdds:
            lines.append("  (no system GDDs found)")
        else:
            for g in all_sys_gdds:
                lines.append(f"  {_norm_path(g.relative_to(proj_root))}")
        return CheckResult(0, "\n".join(lines) + "\n")

    last_review = reviews[-1]
    last_rel = _norm_path(last_review.relative_to(proj_root))
    lines = [f"PRIOR_REVIEW: {last_rel}"]

    changed_rels: set[str] = set()
    used_git = False
    git_bin = shutil.which("git")
    if git_bin and (proj_root / ".git").exists():
        try:
            log_proc = _run_cmd([git_bin, "log", "-1", "--format=%H", "--", last_rel], proj_root, timeout=10)
            base_commit = log_proc.stdout.decode("ascii").strip()
            if not log_proc.returncode and base_commit:
                # Keep both names of a rename so unchanged consumers of the old path stay in scope.
                glob_spec = ":(glob)design/gdd/*.md"
                diff = _run_cmd(
                    [git_bin, "diff", "--no-renames", "--name-only", "-z", base_commit, "--", glob_spec],
                    proj_root, timeout=10,
                )
                untracked = _run_cmd(
                    [git_bin, "ls-files", "--others", "--exclude-standard", "-z", "--", glob_spec],
                    proj_root, timeout=10,
                )
                if not diff.returncode and not untracked.returncode:
                    used_git = True
                    for path in (diff.stdout + untracked.stdout).decode("utf-8", errors="replace").split("\0"):
                        if path and _is_system_gdd(Path(path)):
                            changed_rels.add(path)
        except (OSError, subprocess.TimeoutExpired):
            used_git = False

    if not used_git:
        base_mtime = last_review.stat().st_mtime
        for g in all_sys_gdds:
            if g.stat().st_mtime > base_mtime:
                changed_rels.add(_norm_path(g.relative_to(proj_root)))

    lines.append("CHANGED:")
    if not changed_rels:
        lines.append("  (none — no GDDs modified since last review)")
        return CheckResult(0, "\n".join(lines) + "\n")

    for rel in sorted(changed_rels):
        suffix = "" if (proj_root / rel).is_file() else " (removed or renamed)"
        lines.append(f"  {rel}{suffix}")

    lines.append("DEPS (direct dependencies and reverse references — include both ends in review scope):")
    changed = {Path(rel).name for rel in changed_rels}
    names = {name.casefold(): name for name in changed}
    names.update({g.name.casefold(): g.name for g in all_sys_gdds})
    template = _gdd_template_lines(proj_root)
    for g in all_sys_gdds:
        for dep in sorted(_gdd_references(g, names, template)):
            if g.name in changed or dep in changed:
                lines.append(f"  {g.name} -> {dep}")

    return CheckResult(0, "\n".join(lines) + "\n")


# ---------------------------------------------------------------------------
# 7. rotate-session-state
# ---------------------------------------------------------------------------

_STATE_MARKERS = ("<!-- STATUS -->", "<!-- /STATUS -->", "<!-- CHECKPOINT -->", "<!-- /CHECKPOINT -->")


def _is_legacy_approval_card(texts: list[str], start: int) -> bool:
    """An unmarked card needs its own scope and closing pending decision."""
    has_scope = False
    for index in range(start + 1, len(texts)):
        text = texts[index]
        if text.startswith("pending decision:"):
            return has_scope
        if text == "---" or text.startswith(("story:", "story path:", "<!--")) or re.match(r"^#{1,2}\s", text):
            break
        if text.startswith("scope:"):
            has_scope = True
        elif text and not has_scope and not text.startswith(("story approval:", "approval extract:", "approval date:")):
            break
    return False


def _split_session_notes(lines: list[str]) -> tuple[list[str], list[str]]:
    """Retain legacy approval sections, ags-dev cards and later pending decisions in order."""
    approvals = []
    notes = []
    card_level = 0
    end_marker = ""
    texts = [line.strip().lower().replace("**", "").removeprefix("- ") for line in lines]
    for index, line in enumerate(lines):
        text = texts[index]
        if re.fullmatch(r"<!-- /?(?:story[ _-])?approval(?:[ _-]extract)? -->", text):
            if text == end_marker:
                end_marker = ""
            elif end_marker or text.startswith("<!-- /"):
                raise ValueError("unexpected approval marker")
            else:
                end_marker = text.replace("<!-- ", "<!-- /")
            approvals.append(line)
            continue
        if end_marker:
            approvals.append(line)
            continue
        heading = re.match(r"^(#+)\s+(.+)", text)
        if heading and re.match(r"(?:story )?approval\b", heading[2]):
            card_level = len(heading[1])
        elif text == "---" or (heading and len(heading[1]) <= card_level):
            card_level = 0
        elif not card_level and text.startswith(("story:", "story path:", "story approval:", "approval extract:")):
            if _is_legacy_approval_card(texts, index):
                card_level = 2
        if card_level or text.startswith(("story approval:", "approval extract:", "pending decision:")):
            approvals.append(line)
        else:
            notes.append(line)
        if text.startswith("pending decision:"):
            card_level = 0
    if end_marker:
        raise ValueError("unclosed approval marker")
    return approvals, notes


def rotate_session_state(dry_run: bool = False, root: Path | None = None) -> CheckResult:
    """Archive narrative only after validating the complete standalone marker sequence."""
    proj_root = find_project_root(root)
    state_path = proj_root / "production" / "session-state" / "active.md"
    log_dir = proj_root / "production" / "session-logs"

    if not state_path.is_file():
        return CheckResult(0, "no session state at production/session-state/active.md — nothing to rotate\n")

    try:
        text = state_path.read_bytes().decode("utf-8")
    except (OSError, UnicodeError) as exc:
        return CheckResult(1, "", f"rotate-session-state: FAILED — {exc}\n")
    lines = text.splitlines(keepends=True)
    markers = []
    for index, line in enumerate(lines, 1):
        marker = line.removeprefix("\ufeff").strip()
        if marker in _STATE_MARKERS:
            markers.append((index, marker))
    # Older active.md files have only the checkpoint pair.
    if tuple(marker for _, marker in markers) not in (_STATE_MARKERS, _STATE_MARKERS[2:]):
        return CheckResult(3, "REFUSED: active.md needs one standalone CHECKPOINT pair, optionally preceded "
                              "by one STATUS pair. Check .ags/templates/session-state.md.\n")
    split_idx = markers[-1][0]
    try:
        approvals, notes = _split_session_notes(lines[split_idx:])
    except ValueError as exc:
        return CheckResult(3, f"REFUSED: active.md has an {exc}.\n")
    narrative_count = len(notes)
    if narrative_count <= 5:
        return CheckResult(0, f"narrative is {narrative_count} lines — nothing worth rotating\n")

    stamp = _dt.date.today().isoformat()
    archive_rel = f"production/session-logs/session-state-{stamp}.md"
    archive_path = log_dir / f"session-state-{stamp}.md"

    if dry_run:
        moved = "" if approvals else f"lines {split_idx + 1}-{len(lines)} "
        msg = (
            "DRY RUN — no changes written\n"
            f"  checkpoint kept : lines 1-{split_idx}\n"
            f"  approval kept   : {len(approvals)} lines\n"
            f"  narrative moved : {moved}({narrative_count} lines)\n"
            f"  destination     : {archive_rel}\n"
        )
        return CheckResult(0, msg)

    from ags.init_cmd import _atomic_write_bytes

    newline = "\r\n" if "\r\n" in text else "\n"
    archive_header = f"\n---\n\n## Rotated from active.md on {stamp} ({narrative_count} lines)\n\n"
    kept = "".join(lines[:split_idx] + approvals)
    footer = f"\n---\n\n## Notes\n_Narrative through {stamp} rotated to `{archive_rel}`._\n"
    new_active = kept + footer.replace("\n", newline)
    archive_size = None
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        archive_existed = archive_path.exists()
        with archive_path.open("a", encoding="utf-8", newline="") as fh:
            archive_size = os.fstat(fh.fileno()).st_size
            fh.write(archive_header.replace("\n", newline))
            fh.writelines(notes)
        _atomic_write_bytes(state_path, new_active.encode("utf-8"))
    except OSError as exc:
        message = f"rotate-session-state: FAILED — {exc}"
        if archive_size is not None:
            try:
                if archive_existed or archive_size:
                    os.truncate(archive_path, archive_size)
                else:
                    archive_path.unlink(missing_ok=True)
            except OSError as rollback_exc:
                message += f" (archive rollback failed: {rollback_exc})"
        return CheckResult(1, "", message + "\n")

    new_total = len(new_active.splitlines())
    out = f"rotated {narrative_count} lines -> {archive_rel}\nproduction/session-state/active.md is now {new_total} lines\n"
    return CheckResult(0, out)


# ---------------------------------------------------------------------------
# 8. migrate-v1-config
# ---------------------------------------------------------------------------

_TP_KEYS_RE = re.compile(
    r"^\s*-\s+\*\*(Engine|Language|Rendering|Physics|Target Platforms|Primary Input|"
    r"Gamepad Support|Touch Support|Classes|Variables|Constants|Signals(?:/Events)?|"
    r"Files|Scenes(?:/Prefabs)?|Target Framerate|Frame Budget|Draw Calls|Memory Ceiling|"
    r"Framework|Minimum Coverage|Additional Specialists|Language/Code Specialist|"
    r"Shader Specialist|UI Specialist)\*\*:\s*([^\s\[].*)$"
)

_KNOWN_TP_SECTIONS = frozenset(
    {
        "Engine & Language",
        "Input & Platform",
        "Naming Conventions",
        "Performance Budgets",
        "Testing",
        "Forbidden Patterns",
        "Allowed Libraries / Addons",
        "Architecture Decisions Log",
        "Engine Specialists",
    }
)


def _trim_first_line(path: Path) -> str:
    if not path.is_file():
        return ""
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        s = line.strip()
        if s:
            return s
    return ""


def _tp_configured(tp_path: Path) -> bool:
    if not tp_path.is_file():
        return False
    for line in tp_path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        if _TP_KEYS_RE.match(line):
            return True
    return False


def _tp_get(tp_text: str, section: str, key_pat: str) -> str:
    in_sec = False
    grab = False
    val = ""
    pat = re.compile(rf"^-\s+\*\*{key_pat}\*\*:\s*(.*)$")
    for line in tp_text.splitlines():
        if line.startswith(f"## {section}"):
            in_sec = True
            continue
        if in_sec and line.startswith("## "):
            in_sec = False
        if in_sec and grab:
            if re.match(r"^\s+\S", line) and not re.match(r"^\s*-\s+\*\*", line):
                val = f"{val} {line.strip()}".strip()
                continue
            break
        if in_sec:
            m = pat.match(line)
            if m:
                val = m.group(1).strip()
                grab = True
    if val.startswith("[TO BE CONFIGURED"):
        return ""
    return val


def _strip_unit(raw: str) -> str:
    return re.sub(r"\s*(?:ms|MB|mb|fps|FPS|%)\s*$", "", raw).strip()


def _is_num(raw: str) -> bool:
    return bool(raw and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", raw))


def _yaml_str(raw: str) -> str:
    if not raw:
        return "null"
    escaped = raw.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _yaml_num(raw: str) -> str:
    return raw if _is_num(raw) else "null"


def _split_top_commas(raw: str) -> list[str]:
    if not raw:
        return []
    parts: list[str] = []
    depth = 0
    buf: list[str] = []
    for ch in raw:
        if ch == "(":
            depth += 1
        elif ch == ")" and depth > 0:
            depth -= 1
        if ch == "," and depth == 0:
            item = "".join(buf).strip()
            if item:
                parts.append(item)
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def _yaml_list(raw: str) -> str:
    items = _split_top_commas(raw)
    if not items:
        return "[]"
    formatted = ", ".join(_yaml_str(item) for item in items)
    return f"[{formatted}]"


def _agent_name(raw: str) -> str:
    m = re.search(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)+", raw)
    return m.group(0) if m else raw.strip()


def _agent_names(raw: str) -> str:
    names = [_agent_name(el) for el in _split_top_commas(raw)]
    return ", ".join(n for n in names if n)


def migrate_v1_config(dry_run: bool = False, finalize: bool = False, root: Path | None = None) -> CheckResult:
    """Convert a v1.0 CCGS project configuration into project.yaml safely."""
    proj_root = find_project_root(root)
    py_path = proj_root / "project.yaml"
    stage_path = proj_root / "production" / "stage.txt"
    review_path = proj_root / "production" / "review-mode.txt"
    tp_path = proj_root / ".claude" / "docs" / "technical-preferences.md"
    report_path = proj_root / "production" / "migration-report.md"

    tp_text = tp_path.read_text(encoding="utf-8-sig", errors="replace") if tp_path.is_file() else ""
    tp_has_data = _tp_configured(tp_path)
    legacy_present = stage_path.is_file() or review_path.is_file() or tp_has_data

    def _yaml_contains_key_val(key: str, want: str) -> bool:
        if not py_path.is_file():
            return False
        txt = py_path.read_text(encoding="utf-8-sig", errors="replace")
        pat = re.compile(rf'^\s*{re.escape(key)}:\s*"?{re.escape(want)}"?\s*$', re.M)
        return bool(pat.search(txt))

    if finalize:
        if not py_path.is_file():
            return CheckResult(3, "REFUSED: project.yaml does not exist. Run migration first.\n")
        failed: list[str] = []
        if stage_path.is_file():
            want = _trim_first_line(stage_path)
            if want and not _yaml_contains_key_val("stage", want):
                failed.append("production/stage.txt")
        if review_path.is_file():
            want = _trim_first_line(review_path)
            if want == "none":
                want = "solo"
            if want and not _yaml_contains_key_val("review_mode", want):
                failed.append("production/review-mode.txt")
        if tp_has_data:
            eng_raw = _tp_get(tp_text, "Engine & Language", "Engine")
            eng_first = eng_raw.split()[0] if eng_raw.split() else ""
            if eng_first and not _yaml_contains_key_val("name", eng_first):
                failed.append(".claude/docs/technical-preferences.md")
        if failed:
            msg = (
                f"REFUSED: content not preserved in project.yaml for: {' '.join(failed)}\n"
                "  Nothing was deleted. Re-run migration or fix project.yaml by hand.\n"
            )
            return CheckResult(4, msg)
        out_lines: list[str] = []
        for lpath, lrel in ((stage_path, "production/stage.txt"), (review_path, "production/review-mode.txt")):
            if lpath.is_file():
                lpath.unlink()
                out_lines.append(f"deleted {lrel}")
        out_lines.extend(
            [
                "NOTE: .claude/docs/technical-preferences.md is NOT deleted — it still holds Forbidden Patterns and",
                "      Allowed Libraries, which have no project.yaml equivalent.",
                "finalize complete.",
            ]
        )
        return CheckResult(0, "\n".join(out_lines) + "\n")

    # Preflight conflict guard
    if py_path.is_file() and legacy_present:
        conflict = False
        if stage_path.is_file():
            sv = _trim_first_line(stage_path)
            if sv and not _yaml_contains_key_val("stage", sv):
                conflict = True
        if review_path.is_file():
            rv = _trim_first_line(review_path)
            if rv == "none":
                rv = "solo"
            if rv and not _yaml_contains_key_val("review_mode", rv):
                conflict = True
        if tp_has_data:
            ev = _tp_get(tp_text, "Engine & Language", "Engine").split()
            if ev and not _yaml_contains_key_val("name", ev[0]):
                conflict = True

        if conflict:
            return CheckResult(
                3,
                "REFUSED: both project.yaml and legacy files exist, and their values DISAGREE.\n"
                "  Resolve which is authoritative before migrating.\n"
                "  If you already migrated, the next step is: ags check migrate-v1 --finalize\n",
            )
        if report_path.is_file():
            return CheckResult(
                3,
                "REFUSED: both project.yaml and legacy files exist.\n"
                "  Resolve which is authoritative before migrating.\n"
                "  If you already migrated, the next step is: ags check migrate-v1 --finalize\n",
            )
        return CheckResult(0, "Nothing to do: project.yaml exists and the legacy files mirror it (values agree).\n")

    if py_path.is_file():
        return CheckResult(0, "Nothing to do: project.yaml exists and no legacy config was found.\n")
    if not legacy_present:
        return CheckResult(0, "Nothing to do: no legacy config files found (not a v1.0 project).\n")

    warnings: list[str] = []
    manuals: list[str] = []
    stage = _trim_first_line(stage_path) if stage_path.is_file() else ""
    if stage_path.is_file() and not stage:
        warnings.append("production/stage.txt is empty — project.stage left unset")

    review = _trim_first_line(review_path) if review_path.is_file() else ""
    if review_path.is_file():
        if not review:
            warnings.append(
                "production/review-mode.txt is empty — modes.review_mode left unset, so modes.rigor supplies it"
            )
        else:
            warnings.append(
                f"production/review-mode.txt is '{review}' — modes.review_mode is now set EXPLICITLY, which outranks modes.rigor."
            )

    valid_stages = {"", "Concept", "Systems Design", "Technical Setup", "Pre-Production", "Production", "Polish", "Release"}
    if stage not in valid_stages:
        warnings.append(f"project.stage `{stage}` is not a v1.1 stage — preserved raw, resolve by hand")
        manuals.append(f"Confirm `project.stage: {stage}` is intended")

    if review == "none":
        review = "solo"
        warnings.append("modes.review_mode `none` (v1.0 \"no reviews\") migrated to v1.1 `solo`")
    if review not in {"", "full", "lean", "solo"}:
        warnings.append(f"modes.review_mode `{review}` is not a v1.1 value — preserved raw, resolve by hand")
        manuals.append(f"Confirm `modes.review_mode: {review}` is intended")

    eng_raw = _tp_get(tp_text, "Engine & Language", "Engine")
    eng_tokens = eng_raw.split()
    eng_name = eng_tokens[0] if eng_tokens else ""
    eng_ver = (
        eng_tokens[-1]
        if len(eng_tokens) > 1 and re.fullmatch(r"[0-9]+(?:\.[0-9]+)*[A-Za-z0-9]*", eng_tokens[-1])
        else ""
    )
    lang = _tp_get(tp_text, "Engine & Language", "Language")
    render = _tp_get(tp_text, "Engine & Language", "Rendering")
    physics = _tp_get(tp_text, "Engine & Language", "Physics")

    targets = _tp_get(tp_text, "Input & Platform", "Target Platforms")
    primary_input = _tp_get(tp_text, "Input & Platform", "Primary Input")
    gamepad = _tp_get(tp_text, "Input & Platform", "Gamepad Support")
    touch = _tp_get(tp_text, "Input & Platform", "Touch Support")

    n_classes = _tp_get(tp_text, "Naming Conventions", "Classes")
    n_vars = _tp_get(tp_text, "Naming Conventions", "Variables")
    n_const = _tp_get(tp_text, "Naming Conventions", "Constants")
    n_sig = _tp_get(tp_text, "Naming Conventions", "Signals(?:/Events)?")
    n_files = _tp_get(tp_text, "Naming Conventions", "Files")
    n_scenes = _tp_get(tp_text, "Naming Conventions", "Scenes(?:/Prefabs)?")

    p_fps = _strip_unit(_tp_get(tp_text, "Performance Budgets", "Target Framerate"))
    p_budget = _strip_unit(_tp_get(tp_text, "Performance Budgets", "Frame Budget"))
    p_draw = _strip_unit(_tp_get(tp_text, "Performance Budgets", "Draw Calls"))
    p_mem = _strip_unit(_tp_get(tp_text, "Performance Budgets", "Memory Ceiling"))

    for pk, pv in (
        ("target_framerate", p_fps),
        ("frame_budget_ms", p_budget),
        ("draw_call_limit", p_draw),
        ("memory_ceiling_mb", p_mem),
    ):
        if pv and not _is_num(pv):
            warnings.append(f'performance.{pk} not migrated: "{pv}" is not a single number')
            manuals.append(f"Set `performance.{pk}` by hand — the legacy value was: {pv}")

    test_fw = _tp_get(tp_text, "Testing", "Framework")
    test_cov = _strip_unit(_tp_get(tp_text, "Testing", "Minimum Coverage"))
    if test_cov and not _is_num(test_cov):
        warnings.append(f'qa.coverage_minimum not migrated: "{test_cov}" is not a single number')
        manuals.append(f"Set `qa.coverage_minimum` by hand — the legacy value was: {test_cov}")

    s_code_raw = _tp_get(tp_text, "Engine Specialists", "Language/Code Specialist")
    s_shader_raw = _tp_get(tp_text, "Engine Specialists", "Shader Specialist")
    s_ui_raw = _tp_get(tp_text, "Engine Specialists", "UI Specialist")
    s_add_raw = _tp_get(tp_text, "Engine Specialists", "Additional Specialists")

    s_code = _agent_name(s_code_raw)
    s_shader = _agent_name(s_shader_raw)
    s_ui = _agent_name(s_ui_raw)
    s_add = _agent_names(s_add_raw)

    for dkey, raw_v, kept_v in (
        ("specialists.code", s_code_raw, s_code),
        ("specialists.shader", s_shader_raw, s_shader),
        ("specialists.ui", s_ui_raw, s_ui),
        ("specialists.additional", s_add_raw, s_add),
    ):
        if raw_v and raw_v != kept_v:
            warnings.append(f"{dkey} trimmed to `{kept_v}` — the legacy line was: {raw_v}")
            if " or " in raw_v:
                manuals.append(f'`{dkey}` had two candidates ("{raw_v}"); kept the first')

    if tp_path.is_file():
        for line in tp_text.splitlines():
            if line.startswith("## "):
                sec = line[3:].strip()
                if sec and sec not in _KNOWN_TP_SECTIONS:
                    manuals.append(f"Custom section `## {sec}` in technical-preferences.md — not migrated")
        manuals.append("Forbidden Patterns and Allowed Libraries stay in technical-preferences.md")

    warnings.append(
        "modes.rigor is not written — AGS defaults it to `minimal` (lighter than v1.0 `standard`)."
    )
    manuals.append("Decide `modes.rigor`: leave unset for minimal, or pin `standard`")

    for guard, dkey, val in (
        (eng_name, "engine.version", eng_ver),
        (eng_name, "engine.language", lang),
        (eng_name, "engine.rendering", render),
        (eng_name, "engine.physics", physics),
        (s_code + s_shader + s_ui + s_add, "specialists.code", s_code),
        (s_code + s_shader + s_ui + s_add, "specialists.shader", s_shader),
        (s_code + s_shader + s_ui + s_add, "specialists.ui", s_ui),
        (n_classes + n_vars + n_const + n_sig + n_files + n_scenes, "naming.classes", n_classes),
        (n_classes + n_vars + n_const + n_sig + n_files + n_scenes, "naming.variables", n_vars),
        (n_classes + n_vars + n_const + n_sig + n_files + n_scenes, "naming.constants", n_const),
        (n_classes + n_vars + n_const + n_sig + n_files + n_scenes, "naming.signals", n_sig),
        (n_classes + n_vars + n_const + n_sig + n_files + n_scenes, "naming.files", n_files),
        (n_classes + n_vars + n_const + n_sig + n_files + n_scenes, "naming.scenes", n_scenes),
        (targets + primary_input + gamepad + touch, "platform.primary_input", primary_input),
        (targets + primary_input + gamepad + touch, "platform.gamepad_support", gamepad),
        (targets + primary_input + gamepad + touch, "platform.touch_support", touch),
    ):
        if guard and not val:
            warnings.append(f"{dkey} written as `null` — technical-preferences.md had no value for it")

    if dry_run:
        lines = [
            "DRY RUN — nothing written.",
            "would create: project.yaml",
            "would create: production/migration-report.md",
            "",
            "detected sources:",
        ]
        if stage_path.is_file():
            lines.append(f"  production/stage.txt -> project.stage: {stage or '<empty>'}")
        if review_path.is_file():
            lines.append(f"  production/review-mode.txt -> modes.review_mode: {review or '<empty>'}")
        if not review:
            lines.append("  (no production/review-mode.txt — modes.review_mode left unset; modes.rigor will supply it)")
        else:
            lines.append(f"  (modes.review_mode will be set EXPLICITLY to '{review}')")
        if tp_has_data:
            lines.append("  .claude/docs/technical-preferences.md -> engine/platform/naming/performance/testing/specialists")
        if warnings:
            lines.append("")
            lines.append("warnings:")
            lines.extend(f"- {w}" for w in warnings)
        return CheckResult(0, "\n".join(lines) + "\n")

    yaml_lines = [
        "# AGS project configuration — migrated from v1.0 legacy files.",
        "# Review production/migration-report.md before running --finalize.",
        "",
        "schema_version: 1",
        "",
        "framework:",
        "  version: 2.0.0",
        "",
    ]
    if stage:
        yaml_lines.extend(["project:", f'  stage: "{stage}"', ""])
    if review:
        yaml_lines.extend(["modes:", f"  review_mode: {review}", ""])
    if eng_name:
        yaml_lines.extend(
            [
                "engine:",
                f"  name: {_yaml_str(eng_name)}",
                f"  version: {_yaml_str(eng_ver)}",
                f"  language: {_yaml_str(lang)}",
                f"  rendering: {_yaml_str(render)}",
                f"  physics: {_yaml_str(physics)}",
                "",
            ]
        )
    if s_code or s_shader or s_ui or s_add:
        yaml_lines.extend(
            [
                "specialists:",
                f"  code: {_yaml_str(s_code)}",
                f"  shader: {_yaml_str(s_shader)}",
                f"  ui: {_yaml_str(s_ui)}",
                f"  additional: {_yaml_list(s_add)}",
                "",
            ]
        )
    if n_classes or n_vars or n_const or n_sig or n_files or n_scenes:
        yaml_lines.extend(
            [
                "naming:",
                f"  classes: {_yaml_str(n_classes)}",
                f"  variables: {_yaml_str(n_vars)}",
                f"  constants: {_yaml_str(n_const)}",
                f"  signals: {_yaml_str(n_sig)}",
                f"  files: {_yaml_str(n_files)}",
                f"  scenes: {_yaml_str(n_scenes)}",
                "",
            ]
        )
    if p_fps or p_budget or p_draw or p_mem:
        yaml_lines.extend(
            [
                "performance:",
                f"  target_framerate: {_yaml_num(p_fps)}",
                f"  frame_budget_ms: {_yaml_num(p_budget)}",
                f"  draw_call_limit: {_yaml_num(p_draw)}",
                f"  memory_ceiling_mb: {_yaml_num(p_mem)}",
                "",
            ]
        )
    if targets or primary_input or gamepad or touch:
        yaml_lines.extend(
            [
                "platform:",
                f"  targets: {_yaml_list(targets)}",
                f"  primary_input: {_yaml_str(primary_input)}",
                f"  gamepad_support: {_yaml_str(gamepad)}",
                f"  touch_support: {_yaml_str(touch)}",
                "",
            ]
        )
    if test_fw:
        yaml_lines.extend(["testing:", f"  framework: {_yaml_str(test_fw)}", ""])
    if _is_num(test_cov):
        yaml_lines.extend(["qa:", f"  coverage_minimum: {test_cov}", ""])

    py_path.write_text("\n".join(yaml_lines), encoding="utf-8")

    (proj_root / "production").mkdir(parents=True, exist_ok=True)
    rep_lines = [
        "# Migration report — v1.0 to v2.0",
        "",
        "Legacy files were **not** deleted. Read this report, then run",
        "`python .ags/cli.py check migrate-v1 --finalize` when satisfied.",
        "",
        "## Source files detected",
        "",
    ]
    if stage_path.is_file():
        rep_lines.append("- `production/stage.txt`")
    if review_path.is_file():
        rep_lines.append("- `production/review-mode.txt`")
    if tp_has_data:
        rep_lines.append("- `.claude/docs/technical-preferences.md`")
    rep_lines.extend(["", "## Values preserved", "", "| Setting | Value | From |", "|---|---|---|"])
    preserved_rows = [
        ("project.stage", stage, "production/stage.txt"),
        ("modes.review_mode", review, "production/review-mode.txt"),
        ("engine.name", eng_name, ".claude/docs/technical-preferences.md"),
        ("engine.version", eng_ver, ".claude/docs/technical-preferences.md"),
        ("engine.language", lang, ".claude/docs/technical-preferences.md"),
        ("testing.framework", test_fw, ".claude/docs/technical-preferences.md"),
        ("qa.coverage_minimum", test_cov if _is_num(test_cov) else "", ".claude/docs/technical-preferences.md"),
        ("specialists.code", s_code, ".claude/docs/technical-preferences.md"),
        ("engine.rendering", render, ".claude/docs/technical-preferences.md"),
        ("engine.physics", physics, ".claude/docs/technical-preferences.md"),
        ("specialists.shader", s_shader, ".claude/docs/technical-preferences.md"),
        ("specialists.ui", s_ui, ".claude/docs/technical-preferences.md"),
        ("specialists.additional", s_add, ".claude/docs/technical-preferences.md"),
        ("naming.classes", n_classes, ".claude/docs/technical-preferences.md"),
        ("naming.variables", n_vars, ".claude/docs/technical-preferences.md"),
        ("naming.constants", n_const, ".claude/docs/technical-preferences.md"),
        ("naming.signals", n_sig, ".claude/docs/technical-preferences.md"),
        ("naming.files", n_files, ".claude/docs/technical-preferences.md"),
        ("naming.scenes", n_scenes, ".claude/docs/technical-preferences.md"),
        ("platform.targets", targets, ".claude/docs/technical-preferences.md"),
        ("platform.primary_input", primary_input, ".claude/docs/technical-preferences.md"),
        ("platform.gamepad_support", gamepad, ".claude/docs/technical-preferences.md"),
        ("platform.touch_support", touch, ".claude/docs/technical-preferences.md"),
        ("performance.target_framerate", p_fps if _is_num(p_fps) else "", ".claude/docs/technical-preferences.md"),
        ("performance.frame_budget_ms", p_budget if _is_num(p_budget) else "", ".claude/docs/technical-preferences.md"),
        ("performance.draw_call_limit", p_draw if _is_num(p_draw) else "", ".claude/docs/technical-preferences.md"),
        ("performance.memory_ceiling_mb", p_mem if _is_num(p_mem) else "", ".claude/docs/technical-preferences.md"),
    ]
    for skey, sval, sfrom in preserved_rows:
        if sval:
            rep_lines.append(f"| `{skey}` | {sval} | {sfrom} |")
    rep_lines.extend(["", "## Warnings", ""])
    rep_lines.extend([f"- {w}" for w in warnings] if warnings else ["None."])
    rep_lines.extend(["", "## Manual review", ""])
    rep_lines.extend([f"- {m}" for m in manuals] if manuals else ["None."])
    report_path.write_text("\n".join(rep_lines) + "\n", encoding="utf-8")

    out_lines = ["wrote project.yaml", "wrote production/migration-report.md"]
    if warnings:
        out_lines.append("")
        out_lines.append("warnings:")
        out_lines.extend(f"- {w}" for w in warnings)
    out_lines.extend(
        [
            "",
            "Legacy files left in place. Review production/migration-report.md, then:",
            "  python .ags/cli.py check migrate-v1 --finalize",
        ]
    )
    return CheckResult(0, "\n".join(out_lines) + "\n")


# ---------------------------------------------------------------------------
# 9. Tree hash + Engine-Aware Static Validators (`ags verify`)
# ---------------------------------------------------------------------------

_SYNTAX_SUFFIXES = frozenset({".json", ".jsonc", ".yaml", ".yml", ".toml"})


def _walk_project_files(root: Path, *, skip_production: bool = False) -> list[Path]:
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        directory = Path(dirpath)
        excluded = IGNORED_DIRS
        if directory == root:
            excluded |= ROOT_IGNORED_DIRS
            if skip_production:
                excluded |= {"production"}
        elif directory == root / ".ags":
            # AGS runtime state (including our previous receipt) is not static evidence.
            excluded |= {"state"}
        dirnames[:] = sorted(d for d in dirnames if d not in excluded)
        files.extend(directory / name for name in sorted(filenames))
    return files


def _has_json_keys(data: bytes, *keys: str) -> bool:
    try:
        value = json.loads(data)
    except (ValueError, RecursionError):
        return False
    return isinstance(value, dict) and all(key in value for key in keys)


def _restored_csproj(root: Path, files: list[Path] | None = None) -> str | None:
    """Only a NuGet manifest for a project in this tree identifies its SDK output roots."""
    manifest = root / "obj/project.assets.json"
    if (manifest not in files) if files is not None else (not manifest.is_file()):
        return None
    try:
        assets = json.loads(manifest.read_bytes())
        project = Path(assets["project"]["restore"]["projectPath"])
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        return None
    if "targets" not in assets or "libraries" not in assets:
        return None
    exists = (project in files) if files is not None else project.is_file()
    if project.parent == root and project.suffix == ".csproj" and exists:
        return project.stem
    return None


def _is_dotnet_output(rel: str, data: bytes, project: str) -> bool:
    """Recognize SDK artifacts beside a root .csproj without hiding authored bin/obj files."""
    if rel == "obj/project.nuget.cache":
        return _has_json_keys(data, "dgSpecHash", "projectFilePath")
    prefix = f"obj/{project}.csproj.nuget."
    if rel == prefix + "dgspec.json":
        return _has_json_keys(data, "restore", "projects")
    if rel in (prefix + "g.props", prefix + "g.targets"):
        return b'xmlns="http://schemas.microsoft.com/developer/msbuild/2003"' in data[:512]

    match = re.fullmatch(r"(bin|obj)/(?:Debug|Release)/net(?:standard|coreapp)?\d[\w.-]*/(.+)", rel)
    if not match:
        return False
    folder, name = match.groups()
    if name == f"{project}.dll" or (folder == "obj" and name in (f"ref/{project}.dll", f"refint/{project}.dll")):
        return data.startswith(b"MZ")
    if name == f"{project}.pdb":
        return data.startswith(b"BSJB")
    if folder == "bin":
        return name == f"{project}.deps.json" and _has_json_keys(data, "runtimeTarget", "targets", "libraries")
    if re.fullmatch(r"\.NET\w+,Version=v[\d.]+\.AssemblyAttributes\.cs", name):
        return data.startswith(b"// <autogenerated")
    if name in (f"{project}.AssemblyInfo.cs", f"{project}.GlobalUsings.g.cs"):
        return b"// <auto-generated" in data[:256]
    if name in (f"{project}.AssemblyInfoInputs.cache", f"{project}.csproj.CoreCompileInputs.cache"):
        return bool(re.fullmatch(rb"[0-9a-fA-F]{40,64}", data.strip()))
    if name == f"{project}.assets.cache":
        return data.startswith(b"PKGA")
    if name == f"{project}.GeneratedMSBuildEditorConfig.editorconfig":
        return data.startswith(b"is_global = true") and b"build_property.TargetFramework" in data
    if name == f"{project}.csproj.FileListAbsolute.txt":
        return any(line.endswith(f"{project}.dll".encode()) for line in data.splitlines())
    return False


def _is_test_report_xml(data: bytes) -> bool:
    try:
        return ET.fromstring(data).tag in {"testsuite", "testsuites", "test-run", "test-results"}
    except (ET.ParseError, LookupError, ValueError):
        return False


def _is_tree_excluded_path(rel: str) -> bool:
    """Return True if a repo-relative path is statically excluded from `compute_tree_hash`."""
    norm = _norm_path(rel)
    while norm.startswith("./"):
        norm = norm[2:]
    norm = norm.lstrip("/")
    if norm == "docs/tech-debt-register.md":
        return True
    parts = [p for p in norm.split("/") if p]
    if not parts:
        return True
    dir_parts = parts if norm.endswith("/") else parts[:-1]
    if any(part in IGNORED_DIRS for part in dir_parts):
        return True
    if dir_parts and dir_parts[0] in (ROOT_IGNORED_DIRS | {"production"}):
        return True
    return len(dir_parts) >= 2 and dir_parts[0] == ".ags" and dir_parts[1] == "state"


def _is_tree_excluded(root: Path, rel: str, project: str | None = None) -> bool:
    """Return True if `rel` is excluded from `compute_tree_hash`, including SDK and test outputs."""
    norm = _norm_path(rel)
    while norm.startswith("./"):
        norm = norm[2:]
    norm = norm.lstrip("/")
    if _is_tree_excluded_path(norm):
        return True
    if project and norm == "obj/project.assets.json":
        return True
    fpath = root / norm
    if not fpath.is_file():
        return False
    try:
        if project and norm.startswith(("bin/", "obj/")) and _is_dotnet_output(norm, fpath.read_bytes(), project):
            return True
        if norm.startswith(("test-results/", "reports/")) and norm.endswith(".xml"):
            return _is_test_report_xml(fpath.read_bytes())
    except OSError:
        return False
    return False


def _input_hashes(proj_root: Path, files: list[Path]) -> tuple[str, str]:
    """Return the receipt tree hash and a run-only hash of validated production config."""
    tree = hashlib.sha256()
    production = hashlib.sha256()
    project = _restored_csproj(proj_root, files)
    for fpath in files:
        rel = _norm_path(fpath.relative_to(proj_root))
        if rel.startswith("production/"):
            # Validated config must stay stable during commands, but story completion may update it later.
            if fpath.suffix.lower() not in _SYNTAX_SUFFIXES:
                continue
            hasher = production
        elif rel == "docs/tech-debt-register.md" or (project and rel == "obj/project.assets.json"):
            continue
        else:
            hasher = tree
        try:
            data = fpath.read_bytes()
        except OSError:
            continue
        if project and rel.startswith(("bin/", "obj/")) and _is_dotnet_output(rel, data, project):
            continue
        # JUnit and NUnit rewrite timings on every run. Keep other project files in the hash.
        if rel.startswith(("test-results/", "reports/")) and rel.endswith(".xml") and _is_test_report_xml(data):
            continue
        hasher.update(rel.encode("utf-8"))
        hasher.update(b"\0")
        hasher.update(str(len(data)).encode("ascii"))
        hasher.update(b"\0")
        hasher.update(data)
        hasher.update(b"\n")
    return tree.hexdigest(), production.hexdigest()


def compute_tree_hash(root: Path | None = None) -> str:
    """Compute a deterministic SHA-256 content hash of project source/asset/config files."""
    proj_root = find_project_root(root)
    return _input_hashes(proj_root, _walk_project_files(proj_root, skip_production=True))[0]


def _validate_toml_fallback(text: str) -> str | None:
    """Lightweight TOML syntax check for Python 3.10 when tomllib is absent."""
    in_ml_quote: str | None = None
    stack: list[str] = []
    closers = {"[": "]", "{": "}"}

    def _strip_toml_comment(segment: str) -> str:
        quote: str | None = None
        i = 0
        n = len(segment)
        while i < n:
            ch = segment[i]
            if quote:
                if quote == '"' and ch == "\\":
                    i += 2
                    continue
                if ch == quote:
                    quote = None
                i += 1
                continue
            if ch == "#":
                return segment[:i]
            if ch in ('"', "'"):
                quote = ch
            i += 1
        return segment

    def _find_top_level_eq(line: str) -> int:
        quote: str | None = None
        i = 0
        n = len(line)
        while i < n:
            ch = line[i]
            if quote:
                if quote == '"' and ch == "\\":
                    i += 2
                    continue
                if ch == quote:
                    quote = None
                i += 1
                continue
            if ch == "#":
                return -1
            if ch in ('"', "'"):
                quote = ch
            elif ch == "=":
                return i
            i += 1
        return -1

    def _scan_value(segment: str, lineno: int) -> str | None:
        nonlocal in_ml_quote
        i = 0
        n = len(segment)
        quote: str | None = None
        while i < n:
            if in_ml_quote:
                q = in_ml_quote[0]
                if q == '"' and segment[i] == "\\":
                    i += 2
                    continue
                if segment.startswith(in_ml_quote, i):
                    run = 3
                    while i + run < n and segment[i + run] == q:
                        run += 1
                    if run > 5:
                        return f"line {lineno}: invalid quote run in multiline TOML string"
                    in_ml_quote = None
                    i += run
                    continue
                i += 1
                continue
            ch = segment[i]
            if quote:
                if quote == '"' and ch == "\\":
                    i += 2
                    continue
                if ch == quote:
                    quote = None
                i += 1
                continue
            if ch == "#":
                break
            if segment.startswith('"""', i):
                in_ml_quote = '"""'
                i += 3
                continue
            if segment.startswith("'''", i):
                in_ml_quote = "'''"
                i += 3
                continue
            if ch in ('"', "'"):
                quote = ch
            elif ch in closers:
                stack.append(closers[ch])
            elif ch in ("]", "}"):
                if not stack or stack[-1] != ch:
                    return f"line {lineno}: unexpected '{ch}' in TOML"
                stack.pop()
            i += 1
        if quote is not None:
            return f"line {lineno}: unclosed string in TOML"
        return None

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if in_ml_quote or stack:
            err = _scan_value(raw, lineno)
            if err:
                return err
            continue
        if not line or line.startswith("#"):
            continue
        if line.startswith("["):
            hdr = _strip_toml_comment(line).strip()
            if hdr.startswith("[["):
                if not hdr.endswith("]]") or len(hdr) <= 4:
                    return f"line {lineno}: unclosed TOML section header"
            elif not hdr.endswith("]") or len(hdr) <= 2:
                return f"line {lineno}: unclosed TOML section header"
            continue
        eq_idx = _find_top_level_eq(line)
        if eq_idx < 0:
            return f"line {lineno}: expected '=' in TOML assignment"
        err = _scan_value(line[eq_idx + 1 :], lineno)
        if err:
            return err
    if in_ml_quote:
        return "unterminated multiline TOML string"
    if stack:
        return "unclosed TOML array or inline table"
    return None


def _is_jsonc_filename(name: str) -> bool:
    low = name.lower()
    if low in (".eslintrc.json", "devcontainer.json"):
        return True
    return (low.startswith("tsconfig") or low.startswith("jsconfig")) and low.endswith(".json")


def _is_jsonc_path(path_or_rel: str | Path) -> bool:
    norm = _norm_path(path_or_rel)
    parts = [p.lower() for p in norm.split("/") if p]
    if not parts:
        return False
    fname = parts[-1]
    if fname.endswith(".jsonc") or _is_jsonc_filename(fname):
        return True
    return any(d in parts[:-1] for d in (".vscode", ".devcontainer")) and fname.endswith(".json")


_JSONC_TRAILING_COMMA_RE = re.compile(r'"(?:\\.|[^"\\])*"|(,)(?=\s*[}\]])')


def _strip_jsonc(text: str) -> str:
    """Strip // and /* */ comments and trailing commas outside JSON strings for tsconfig/jsconfig."""
    out: list[str] = []
    i = 0
    n = len(text)
    in_str = False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "/":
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
        else:
            out.append(ch)
            i += 1
    no_comments = "".join(out)
    return _JSONC_TRAILING_COMMA_RE.sub(lambda m: "" if m.group(1) else m.group(0), no_comments)


def _validate_universal_syntax(proj_root: Path, files: list[Path]) -> tuple[list[str], int]:
    errors: list[str] = []
    checked = 0
    for fpath in files:
        ext = fpath.suffix.lower()
        if ext not in _SYNTAX_SUFFIXES:
            continue
        checked += 1
        rel = _norm_path(fpath.relative_to(proj_root))
        if ext in (".json", ".jsonc"):
            try:
                raw_json = fpath.read_text(encoding="utf-8-sig")
                json.loads(_strip_jsonc(raw_json) if _is_jsonc_path(rel) else raw_json)
            except Exception as exc:
                errors.append(f"{rel}: invalid JSON ({exc})")
        elif ext in (".yaml", ".yml"):
            try:
                diag = load_yaml(fpath)
                errors.extend(f"{rel}: {e}" for e in diag.errors)
            except Exception as exc:
                errors.append(f"{rel}: invalid YAML ({exc})")
        elif ext == ".toml":
            try:
                content = fpath.read_text(encoding="utf-8-sig")
                if tomllib is not None:
                    tomllib.loads(content)
                else:
                    err = _validate_toml_fallback(content)
                    if err:
                        errors.append(f"{rel}: invalid TOML ({err})")
            except Exception as exc:
                errors.append(f"{rel}: invalid TOML ({exc})")
    return errors, checked


def lfs_check(root: Path | None = None) -> CheckResult:
    rc, out = run_check_lfs(root=root)
    return CheckResult(rc, out)


def save_compat_check(root: Path | None = None) -> CheckResult:
    rc, out = run_check_save_compat(root=root)
    return CheckResult(rc, out)


def l10n_check(root: Path | None = None) -> CheckResult:
    rc, out = run_check_l10n(root=root)
    return CheckResult(rc, out)


def assets_check(root: Path | None = None) -> CheckResult:
    rc, out = run_check_assets(root=root)
    return CheckResult(rc, out)


def compliance_check(root: Path | None = None) -> CheckResult:
    rc, out = run_check_compliance(root=root)
    return CheckResult(rc, out)


def migrate_v2_check(dry_run: bool = False, root: Path | None = None) -> CheckResult:
    rc, out = _migrate_v2_impl(dry_run=dry_run, root=root)
    return CheckResult(rc, out)


def migrate_v3_check(dry_run: bool = False, root: Path | None = None) -> CheckResult:
    rc, out = _migrate_v3_impl(dry_run=dry_run, root=root)
    return CheckResult(rc, out)


def creativity_check(root: Path | None = None) -> CheckResult:
    rc, out = run_check_creativity(root=root)
    return CheckResult(rc, out)


def validate_file_content(
    rel_path: str,
    text: str,
    root: Path,
    engine: str | None = None,
) -> tuple[list[str], list[str]]:
    """Run fast O(1) single-file syntax and engine static checks; return (errors, warnings)."""
    errors: list[str] = []
    warnings: list[str] = []
    norm_rel = _norm_path(rel_path)
    ext = Path(norm_rel).suffix.lower()
    eng = (engine or _detect_engine(root)).lower()
    clean = text.lstrip("\ufeff")

    if ext in (".json", ".jsonc"):
        try:
            json.loads(_strip_jsonc(clean) if _is_jsonc_path(norm_rel) else clean)
        except Exception as exc:
            errors.append(
                f"FORMAT: {norm_rel} is not valid JSON — fix syntax errors before continuing ({exc})"
            )
        return errors, warnings

    if ext in (".yaml", ".yml"):
        diag = parse_yaml_with_diagnostics(clean)
        errors.extend(f"FORMAT: {norm_rel}: {e}" for e in diag.errors)
        return errors, warnings

    if ext == ".toml":
        try:
            if tomllib is not None:
                tomllib.loads(clean)
            else:
                err = _validate_toml_fallback(clean)
                if err:
                    errors.append(f"FORMAT: {norm_rel}: invalid TOML ({err})")
        except Exception as exc:
            errors.append(f"FORMAT: {norm_rel}: invalid TOML ({exc})")
        return errors, warnings

    return validate_single_engine_file(norm_rel, clean, root, eng)


def _run_configured_command(
    name: str,
    tier: str,
    cmd: str,
    proj_root: Path,
    timeout: int = 90,
) -> dict[str, Any]:
    """Execute a configured `project.yaml` shell command and return a structured check record."""
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(proj_root),
            shell=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
        errs = [] if proc.returncode == 0 else [(proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()]
        return {"name": name, "tier": tier, "status": "PASS" if proc.returncode == 0 else "FAIL", "errors": errs}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"name": name, "tier": tier, "status": "FAIL", "errors": [str(exc)]}


def _verification_capabilities(checks: list[dict[str, Any]]) -> dict[str, str]:
    """Report only the evidence each check can provide, regardless of legacy tier labels."""
    capabilities = dict.fromkeys(("static", "tests", "compilation", "game_run", "playtest"), "NOT VERIFIED")
    check_types = {
        "project_commands_test": "tests",
        "project_commands_build": "compilation",
        "project_commands_lint": "static",
        "godot_headless_check": "compilation",
        "unity_dotnet_build": "compilation",
        "web_tsc_check": "compilation",
        "bevy_cargo_check": "compilation",
        "love2d_luac_check": "compilation",
        "custom_cmake_build": "compilation",
    }
    priority = {"NOT VERIFIED": 0, "PASS": 1, "WARN": 2, "FAIL": 3}
    for check in checks:
        capability = check_types.get(check["name"], "static")
        check["capability"] = capability
        status = "FAIL" if check.get("errors") else check["status"]
        if status == "PASS" and check.get("files_checked") == 0:
            continue
        if priority.get(status, 0) > priority[capabilities[capability]]:
            capabilities[capability] = status
    return capabilities


def verify_project(
    root: Path | None = None,
    engine_override: str | None = None,
    write_receipt: bool = True,
    fast: bool = False,
) -> dict[str, Any]:
    """Run universal, engine-aware, and optional test/compiler checks; emit two-tier receipt.json."""
    proj_root = find_project_root(root)
    project_files = _walk_project_files(proj_root)
    inputs = _input_hashes(proj_root, project_files)
    engine = _detect_engine(proj_root, engine_override)

    syntax_errors, syntax_count = _validate_universal_syntax(proj_root, project_files)
    checks: list[dict[str, Any]] = [
        {
            "name": "universal_syntax",
            "status": "FAIL" if syntax_errors else "PASS",
            "files_checked": syntax_count,
            "errors": syntax_errors,
        }
    ]

    py_data = load_yaml(proj_root / "project.yaml").data if (proj_root / "project.yaml").is_file() else {}
    build_cmd = (get_yaml_key(py_data, "commands.build") or "").strip()
    lint_cmd = (get_yaml_key(py_data, "commands.lint") or "").strip()

    if engine == "godot":
        checks.extend(validate_godot(proj_root, project_files, which_fn=shutil.which, fast=fast))
    elif engine == "unity":
        checks.extend(
            validate_unity(
                proj_root,
                project_files,
                which_fn=shutil.which,
                fast=fast,
                build_cmd=build_cmd,
            )
        )
    elif engine == "unreal":
        checks.extend(validate_unreal(proj_root, project_files))
    elif engine == "web":
        checks.extend(validate_web(proj_root, project_files, which_fn=shutil.which, fast=fast))
    elif engine == "bevy":
        checks.extend(validate_bevy(proj_root, project_files, which_fn=shutil.which, fast=fast))
    elif engine in ("love2d", "defold", "love2d-defold"):
        try:
            checks.extend(validate_love2d_defold(proj_root, project_files, which_fn=shutil.which, fast=fast))
        except (OSError, subprocess.TimeoutExpired) as exc:
            checks.append({"name": "love2d_luac_check", "tier": "compiler", "status": "FAIL", "errors": [str(exc)]})
    elif engine == "gamemaker":
        checks.extend(validate_gamemaker(proj_root, project_files))
    elif engine == "custom":
        checks.extend(validate_custom(proj_root, project_files, which_fn=shutil.which, fast=fast))
    elif engine in ("roblox", "uefn", "ugc"):
        checks.extend(validate_ugc(proj_root, project_files, engine=engine))

    # Check compiler output before another command can undo an input change.
    current_inputs = _input_hashes(proj_root, _walk_project_files(proj_root))
    # Honor configured `commands.build` across all non-Unity engines (Unity runs it inside validate_unity).
    if build_cmd and engine != "unity":
        if fast:
            checks.append({"name": "project_commands_build", "tier": "compiler", "status": "SKIPPED", "reason": "--fast"})
        elif current_inputs == inputs:
            checks.append(_run_configured_command("project_commands_build", "compiler", build_cmd, proj_root))
            current_inputs = _input_hashes(proj_root, _walk_project_files(proj_root))

    # Execute `commands.lint` from project.yaml if configured (unless --fast).
    if lint_cmd:
        if fast:
            checks.append({"name": "project_commands_lint", "tier": "lint", "status": "SKIPPED", "reason": "--fast"})
        elif current_inputs == inputs:
            checks.append(_run_configured_command("project_commands_lint", "lint", lint_cmd, proj_root))
            current_inputs = _input_hashes(proj_root, _walk_project_files(proj_root))

    # Execute `commands.test` from project.yaml if configured (unless --fast)
    test_cmd = (get_yaml_key(py_data, "commands.test") or "").strip()
    if test_cmd and not fast and current_inputs == inputs:
        checks.append(_run_configured_command("project_commands_test", "test", test_cmd, proj_root))
        current_inputs = _input_hashes(proj_root, _walk_project_files(proj_root))

    capabilities = _verification_capabilities(checks)
    all_errors = [error for check in checks for error in check.get("errors", [])]
    all_warnings = [warning for check in checks for warning in check.get("warnings", [])]
    invalidated = current_inputs != inputs
    if invalidated:
        detail = " (production/ configuration)" if current_inputs[1] != inputs[1] else ""
        all_errors.append(f"Project inputs changed during verification{detail}. Receipt invalidated. Run verify again on stable inputs.")

    verdict = "FAIL" if all_errors or "FAIL" in capabilities.values() else "PASS"
    full_tier_ran = capabilities["tests"] == "PASS" or capabilities["compilation"] == "PASS"
    verification_tier = "FULL" if (verdict == "PASS" and full_tier_ran) else "STATIC_ONLY"
    timestamp = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    receipt: dict[str, Any] = {
        "schema_version": 2,
        "run_id": str(uuid.uuid4()),
        "tree_hash": inputs[0],
        "tree_hash_after": current_inputs[0],
        "invalidated": invalidated,
        "timestamp": timestamp,
        "engine": engine,
        "verdict": verdict,
        "verification_tier": verification_tier,
        "capabilities": capabilities,
        "checks": checks,
        "errors": all_errors,
        "warnings": all_warnings,
    }

    if write_receipt:
        from ags.init_cmd import _atomic_write_bytes

        receipt_path = proj_root / ".ags" / "state" / "receipt.json"
        _atomic_write_bytes(receipt_path, (json.dumps(receipt, indent=2) + "\n").encode("utf-8"))

    return receipt
