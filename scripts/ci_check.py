"""CI/CD helper checks for Agents Game Studio (pure Python 3.10+ stdlib)."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import venv
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(_REPO_ROOT))

from ags import PACKAGE_NAME, __version__
from ags.adapters.common import _compact_bundle_source, bundle_standalone_cli
from ags.build import _snapshot_tree, _tree_drift
from ags.config import parse_yaml
from ags.mcp import MCP_TOOLS

try:
    import tomllib  # type: ignore[import-not-found]
except ModuleNotFoundError:  # Python 3.10 fallback
    tomllib = None  # type: ignore[assignment]

_SEMVER_RE = re.compile(
    r"^(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)"
    r"(?:-(?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*)(?:\.(?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*))*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$"
)
_CLI_BUNDLE_LIMIT_BYTES = 240 * 1024  # 240 KB hard budget


def _read_pyproject_version(pyproject_path: Path) -> str:
    text = pyproject_path.read_text(encoding="utf-8-sig")
    if tomllib is not None:
        data = tomllib.loads(text)
        version = data.get("project", {}).get("version")
        if isinstance(version, str) and version.strip():
            return version.strip()
        raise ValueError("pyproject.toml missing [project].version")
    in_project = False
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line.startswith("[") and line.endswith("]"):
            in_project = line == "[project]"
            continue
        if in_project:
            m = re.match(r'^version\s*=\s*["\']([^"\']+)["\']', line)
            if m:
                return m.group(1).strip()
    raise ValueError("pyproject.toml missing [project].version")


def _read_init_version(init_path: Path) -> str:
    text = init_path.read_text(encoding="utf-8-sig")
    m = re.search(r'(?m)^__version__\s*=\s*["\']([^"\']+)["\']', text)
    if not m:
        raise ValueError("ags/__init__.py missing __version__")
    return m.group(1).strip()


def _read_json_version(path: Path) -> str:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    version = data.get("version") if isinstance(data, dict) else None
    if not isinstance(version, str) or not version.strip():
        raise ValueError(f"{path} missing string 'version'")
    return version.strip()


_NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
}
_COUNT_TOKEN = r"(?:\d+|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)"


def _parse_count(token: str) -> int | None:
    low = token.strip().lower()
    if low.isdigit():
        return int(low)
    return _NUMBER_WORDS.get(low)


def _doc_count_drift(root: Path) -> list[str]:
    """Verify README.md and docs/PARITY-LEDGER.md do not drift on MCP tool or template counts."""
    drifts: list[str] = []
    expected_mcp = len(MCP_TOOLS)
    templates_dir = root / "core" / "templates"
    expected_templates = len(list(templates_dir.rglob("*.md"))) if templates_dir.is_dir() else 0

    readme_path = root / "README.md"
    if readme_path.is_file():
        text = readme_path.read_text(encoding="utf-8-sig")
        mcp_patterns = (
            rf"(?i)\b({_COUNT_TOKEN})\s+MCP(?:\s+stdio)?\s+tools?\b",
            rf"(?i)\b(?:expose|exposing)\s+({_COUNT_TOKEN})\s+(?:studio\s+)?tools?\b",
        )
        mcp_found: list[int] = []
        for pat in mcp_patterns:
            for match in re.finditer(pat, text):
                parsed = _parse_count(match.group(1))
                if parsed is not None:
                    mcp_found.append(parsed)
                    if parsed != expected_mcp:
                        drifts.append(
                            f"README.md: MCP tool count drift — expected {expected_mcp}, found {match.group(0)!r}"
                        )
        if (expected_templates > 0 or "ags mcp" in text) and not mcp_found:
            drifts.append(f"README.md: missing MCP tool count (expected {expected_mcp})")

        if expected_templates > 0:
            tpl_match = re.search(r"(?m)^\|\s*Document templates\s*\|\s*(\d+)\s*\+\s*`project\.yaml`", text)
            actual_tpl = int(tpl_match.group(1)) if tpl_match else None
            if actual_tpl != expected_templates:
                drifts.append(
                    f"README.md: template count drift — expected {expected_templates}, found {actual_tpl!r}"
                )

    ledger_path = root / "docs" / "PARITY-LEDGER.md"
    if ledger_path.is_file():
        text = ledger_path.read_text(encoding="utf-8-sig")
        ledger_mcp = [int(m.group(1)) for m in re.finditer(r"(?i)\b(\d+)-tool\s+(?:`ags mcp`|JSON-RPC)", text)]
        for actual in ledger_mcp:
            if actual != expected_mcp:
                drifts.append(
                    f"docs/PARITY-LEDGER.md: MCP tool count drift — expected {expected_mcp}, found {actual}"
                )
        if (expected_templates > 0 or "ags mcp" in text) and not ledger_mcp:
            drifts.append(f"docs/PARITY-LEDGER.md: missing MCP tool count (expected {expected_mcp})")

        if expected_templates > 0:
            tpl_checks = (
                ("summary row", r"(?m)^\|\s*\*\*Templates\*\*\s*\|[^|]*\|\s*(\d+)\s+reconciled\s+`\.md`"),
                ("section 6 heading", r"(?m)^##\s+6\.\s+Templates\s+\((\d+)\s+`\.md`"),
                ("section 6A heading", r"(?m)^###\s+6A\.\s+(\d+)\s+Reconciled\s+Templates\b"),
            )
            for label, pat in tpl_checks:
                match = re.search(pat, text)
                actual_tpl = int(match.group(1)) if match else None
                if actual_tpl != expected_templates:
                    drifts.append(
                        f"docs/PARITY-LEDGER.md ({label}): template count drift — expected {expected_templates}, found {actual_tpl!r}"
                    )

    return drifts


def _current_version_drift(root: Path, version: str) -> list[str]:
    """Check only the current release labels, leaving history and engine pins alone."""
    hero = r"<text\b[^>]*>\s*v([^<\s]+)\s*</text>"
    labels = {
        "README.md": r"^\| `ags build [^`]+` .*?\bsync `([^`]+)` manifests",
        "docs/PARITY-LEDGER.md": r"^- \*\*Config template\*\*: `core/templates/project\.yaml`.*?`version:\s*([^`]+)`",
        "docs/assets/hero-dark.svg": hero,
        "docs/assets/hero-light.svg": hero,
        "core/templates/project.yaml": None,
        "core/skills/ags-start/references/onboard-flow.md": None,
    }
    drifts = []
    for name, pattern in labels.items():
        path = root / name
        if not path.is_file():
            drifts.append(f"{name}: file missing")
            continue
        text = path.read_text(encoding="utf-8-sig")
        if pattern:
            match = re.search(pattern, text, re.MULTILINE)
            actual = match.group(1) if match else None
        else:
            if path.suffix == ".md":
                blocks = re.findall(r"(?ms)^```yaml[ \t]*\n(.*?)^```", text)
                text = next((b for b in blocks if re.search(r"(?m)^framework:", b)), "")
            framework = parse_yaml(text).get("framework")
            actual = framework.get("version") if isinstance(framework, dict) else None
        if actual != version:
            drifts.append(f"{name}: expected {version}, found {actual!r}")

    common_path = root / "ags" / "adapters" / "common.py"
    if common_path.is_file():
        common_text = common_path.read_text(encoding="utf-8-sig")
        for match in re.finditer(
            r'(?m)^\s*version:\s*["\']?(\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?)["\']?\b',
            common_text,
        ):
            found = match.group(1)
            if found != version:
                drifts.append(
                    f"ags/adapters/common.py: hardcoded stale version literal {found!r} (expected dynamic __version__ or {version!r})"
                )

    drifts.extend(_doc_count_drift(root))
    return drifts


def extract_changelog_section(changelog_text: str, version: str) -> str:
    """Return the Markdown section for `## [<version>] ...` or raise ValueError."""
    header_re = re.compile(rf"(?m)^## \[{re.escape(version)}\][^\n]*$")
    match = header_re.search(changelog_text)
    if not match:
        raise ValueError(f"CHANGELOG.md missing heading '## [{version}]'")
    start = match.start()
    next_heading = re.search(r"(?m)^## \[", changelog_text[match.end() :])
    end = match.end() + next_heading.start() if next_heading else len(changelog_text)
    section = changelog_text[start:end].strip()
    # Trim trailing horizontal rules separating changelog entries
    section = re.sub(r"(?:\r?\n)+---\s*$", "", section).strip()
    body_lines = [ln for ln in section.splitlines()[1:] if ln.strip() and ln.strip() != "---"]
    if not body_lines:
        raise ValueError(f"CHANGELOG.md section for [{version}] is empty")
    return section + "\n"


def check_version_parity(
    repo_root: Path,
    tag: str | None = None,
    notes_out: Path | None = None,
) -> tuple[int, str]:
    """Verify synchronized versions across package/plugin manifests and optional release tag."""
    try:
        versions = {
            "ags/__init__.py": _read_init_version(repo_root / "ags" / "__init__.py"),
            "pyproject.toml": _read_pyproject_version(repo_root / "pyproject.toml"),
            "plugin.json": _read_json_version(repo_root / "plugin.json"),
            ".codex-plugin/plugin.json": _read_json_version(repo_root / ".codex-plugin" / "plugin.json"),
        }
    except (OSError, ValueError) as exc:
        return 1, f"VERSION ERROR: {exc}\n"
    unique = sorted(set(versions.values()))
    if len(unique) != 1:
        detail = ", ".join(f"{k}={v!r}" for k, v in versions.items())
        return 1, f"VERSION MISMATCH: {detail}\n"

    pkg_version = unique[0]
    if not _SEMVER_RE.match(pkg_version):
        return 1, f"INVALID SEMVER: {pkg_version!r}\n"

    drifts = _current_version_drift(repo_root, pkg_version)
    if drifts:
        return 1, "VERSION MISMATCH:\n" + "\n".join(drifts) + "\n"

    if tag is not None:
        clean_tag = tag.strip()
        if not clean_tag.startswith("v"):
            return 1, f"INVALID TAG: {clean_tag!r} must start with 'v'\n"
        tag_version = clean_tag[1:]
        if not _SEMVER_RE.match(tag_version):
            return 1, f"INVALID TAG SEMVER: {clean_tag!r}\n"
        if tag_version != pkg_version:
            return 1, f"TAG MISMATCH: tag={clean_tag!r} != package version={pkg_version!r}\n"

        changelog_path = repo_root / "CHANGELOG.md"
        if not changelog_path.is_file():
            return 1, "CHANGELOG.md missing\n"
        try:
            section = extract_changelog_section(changelog_path.read_text(encoding="utf-8-sig"), pkg_version)
        except ValueError as exc:
            return 1, f"CHANGELOG ERROR: {exc}\n"
        if notes_out is not None:
            notes_out.parent.mkdir(parents=True, exist_ok=True)
            notes_out.write_text(section, encoding="utf-8")

    return 0, f"Version parity OK ({pkg_version}).\n"


def check_repo_doctor(repo_root: Path) -> tuple[int, str]:
    """Run `ags_cli.py doctor --json` and enforce zero errors."""
    proc = subprocess.run(
        [sys.executable, "-B", str(repo_root / "ags_cli.py"), "doctor", "--root", str(repo_root), "--json"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    if proc.returncode != 0:
        return 1, f"doctor exited {proc.returncode}:\n{proc.stdout}\n{proc.stderr}\n"
    try:
        payload = json.loads(proc.stdout)
    except ValueError as exc:
        return 1, f"doctor returned invalid JSON ({exc}):\n{proc.stdout}\n"
    if not payload.get("ok") or payload.get("errors"):
        return 1, f"doctor reported errors: {payload.get('errors')}\n"
    return 0, f"Repo doctor OK ({len(payload.get('checks', []))} checks, 0 errors).\n"


def _venv_paths(venv_dir: Path) -> tuple[Path, Path]:
    if os.name == "nt":
        return venv_dir / "Scripts" / "python.exe", venv_dir / "Scripts" / "ags.exe"
    return venv_dir / "bin" / "python", venv_dir / "bin" / "ags"


def _clean_env() -> dict[str, str]:
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _verify_opencode_plugin_node(plugin_path: Path, project_dir: Path, require_node: bool) -> tuple[int, str]:
    node_bin = shutil.which("node")
    if not node_bin:
        if require_node:
            return 1, "Node.js not found on PATH (--require-node set)\n"
        return 0, "Node.js absent; skipped live OpenCode v2 ESM probe."

    ver_proc = subprocess.run([node_bin, "-p", "process.versions.node"], capture_output=True, text=True, timeout=15)
    if ver_proc.returncode != 0:
        return 1, f"Failed to query node version: {ver_proc.stderr}\n"
    parts = ver_proc.stdout.strip().split(".")
    major = int(parts[0]) if parts and parts[0].isdigit() else 0
    minor = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
    if major < 22 or (major == 22 and minor < 6):
        msg = f"Node.js {ver_proc.stdout.strip()} < 22.6 cannot strip TypeScript types natively"
        return (1, msg + "\n") if require_node else (0, f"{msg}; skipped.")

    node_args = [node_bin]
    if major == 22 and minor < 18:
        node_args.append("--experimental-strip-types")
    script = (
        "import { mkdirSync, writeFileSync, unlinkSync, existsSync } from 'node:fs';\n"
        "import { join } from 'node:path';\n"
        "import { pathToFileURL } from 'node:url';\n"
        "const projDir = process.argv[2];\n"
        "const mod = await import(pathToFileURL(process.argv[1]).href);\n"
        "const def = mod.default;\n"
        "if (!def || def.id !== 'ags-hooks' || typeof def.server !== 'function' || typeof def.setup !== 'function') {\n"
        "  throw new Error('Invalid OpenCode v2 default export shape');\n"
        "}\n"
        "const sessionHooks = new Map();\n"
        "const toolHooks = new Map();\n"
        "let registerCount = 0;\n"
        "const setupCtx = {\n"
        "  location: { directory: projDir },\n"
        "  session: { hook: async (name, fn) => { registerCount++; sessionHooks.set(name, fn); } },\n"
        "  tool: { hook: async (name, fn) => { registerCount++; toolHooks.set(name, fn); } },\n"
        "};\n"
        "const cleanup = await def.setup(setupCtx);\n"
        "for (const req of ['prompt', 'context', 'compaction']) {\n"
        "  if (!sessionHooks.has(req)) throw new Error(`Missing v2 session hook: ${req}`);\n"
        "}\n"
        "for (const req of ['execute.before', 'execute.after']) {\n"
        "  if (!toolHooks.has(req)) throw new Error(`Missing v2 tool hook: ${req}`);\n"
        "}\n"
        "// 0) Duplicate setup() for same location must dedup without re-registering hooks\n"
        "const countAfterFirst = registerCount;\n"
        "const dupCleanup = await def.setup(setupCtx);\n"
        "if (registerCount !== countAfterFirst || typeof dupCleanup !== 'function') {\n"
        "  throw new Error(`Duplicate setup() did not dedup (before=${countAfterFirst}, after=${registerCount})`);\n"
        "}\n"
        "// 1) Prompt + Context hooks must route UserPromptSubmit once and emit [AGS Compass] once\n"
        "await sessionHooks.get('prompt')({\n"
        "  sessionID: 'probe-v2-s1',\n"
        "  prompt: { text: 'design boss fight arena lighting' },\n"
        "});\n"
        "const ctxEvt = { sessionID: 'probe-v2-s1', system: [] };\n"
        "await sessionHooks.get('context')(ctxEvt);\n"
        "await sessionHooks.get('context')(ctxEvt);\n"
        "const compassHits = ctxEvt.system.filter((s) => String(s?.text ?? s).includes('[AGS Compass]'));\n"
        "if (compassHits.length !== 1) {\n"
        "  throw new Error(`Expected exactly 1 [AGS Compass] after 2 context calls, got ${compassHits.length}`);\n"
        "}\n"
        "const routeHits = ctxEvt.system.filter((s) => String(s?.text ?? s).includes('[AGS Route]'));\n"
        "if (routeHits.length !== 1) {\n"
        "  throw new Error(`Expected exactly 1 [AGS Route] from prompt hook, got ${routeHits.length}`);\n"
        "}\n"
        "// Non-matching chatter must clear stale route hint for the session\n"
        "await sessionHooks.get('prompt')({\n"
        "  sessionID: 'probe-v2-s1',\n"
        "  prompt: { text: 'hey' },\n"
        "});\n"
        "const ctxEvt2 = { sessionID: 'probe-v2-s1', system: [] };\n"
        "await sessionHooks.get('context')(ctxEvt2);\n"
        "if (ctxEvt2.system.some((s) => String(s?.text ?? s).includes('[AGS Route]'))) {\n"
        "  throw new Error('Stale [AGS Route] hint was not cleared after chatter prompt');\n"
        "}\n"
        "// 2) Compaction hook must run PreCompact and emit checkpoint\n"
        "const stateDir = join(projDir, 'production', 'session-state');\n"
        "mkdirSync(stateDir, { recursive: true });\n"
        "writeFileSync(join(stateDir, 'active.md'), '# Active\\n<!-- CHECKPOINT -->\\nCurrent: S-01\\n<!-- /CHECKPOINT -->\\n', 'utf-8');\n"
        "const compEvt = { system: [] };\n"
        "await sessionHooks.get('compaction')(compEvt);\n"
        "if (!compEvt.system.some((s) => String(s?.text ?? s).includes('Current: S-01'))) {\n"
        "  throw new Error('Compaction hook did not inject active.md checkpoint');\n"
        "}\n"
        "if (!existsSync(join(projDir, 'production', 'session-logs', 'compaction-log.txt'))) {\n"
        "  throw new Error('Compaction hook did not write compaction-log.txt');\n"
        "}\n"
        "// 3) execute.before must block receipt tamper, V2 shell workdir tamper, and bad patchText\n"
        "let blocked = false;\n"
        "try {\n"
        "  await toolHooks.get('execute.before')({\n"
        "    tool: 'write',\n"
        "    input: { filePath: join(projDir, '.ags', 'state', 'receipt.json'), content: '{}' },\n"
        "  });\n"
        "} catch (err) {\n"
        "  blocked = String(err?.message ?? err).length > 0;\n"
        "}\n"
        "if (!blocked) throw new Error('execute.before did not block .ags/state/receipt.json tamper');\n"
        "let workdirBlocked = false;\n"
        "try {\n"
        "  await toolHooks.get('execute.before')({\n"
        "    tool: 'shell',\n"
        "    input: { command: 'rm -rf *', workdir: '.ags/state' },\n"
        "  });\n"
        "} catch (err) {\n"
        "  workdirBlocked = String(err?.message ?? err).length > 0;\n"
        "}\n"
        "if (!workdirBlocked) throw new Error('execute.before did not block V2 shell workdir=.ags/state tamper');\n"
        "const patchJson = join(projDir, 'probe_patch.json');\n"
        "writeFileSync(patchJson, '{\"ok\": true}\\n', 'utf-8');\n"
        "try {\n"
        "  let patchBlocked = false;\n"
        "  try {\n"
        "    await toolHooks.get('execute.before')({\n"
        "      tool: 'patch',\n"
        "      input: {\n"
        "        patchText: '*** Begin Patch\\n*** Update File: probe_patch.json\\n@@\\n-{\"ok\": true}\\n+{\"ok\": true,\\n*** End Patch\\n',\n"
        "      },\n"
        "    });\n"
        "  } catch (err) {\n"
        "    patchBlocked = String(err?.message ?? err).length > 0;\n"
        "  }\n"
        "  if (!patchBlocked) throw new Error('execute.before did not block V2 patchText breaking JSON syntax');\n"
        "} finally {\n"
        "  if (existsSync(patchJson)) unlinkSync(patchJson);\n"
        "}\n"
        "await toolHooks.get('execute.before')({\n"
        "  tool: 'write',\n"
        "  input: { filePath: join(projDir, 'notes.md'), content: '# ok\\n' },\n"
        "});\n"
        "// 4) execute.after must append [AGS PostToolUse] on broken JSON file\n"
        "const badJson = join(projDir, 'broken_probe.json');\n"
        "writeFileSync(badJson, '{ broken', 'utf-8');\n"
        "try {\n"
        "  const afterEvt = {\n"
        "    tool: 'write',\n"
        "    status: 'completed',\n"
        "    input: { filePath: badJson },\n"
        "    result: { output: 'wrote file', content: [{ type: 'text', text: 'wrote file' }] },\n"
        "  };\n"
        "  await toolHooks.get('execute.after')(afterEvt);\n"
        "  if (!String(afterEvt.result?.output ?? '').includes('[AGS PostToolUse]')) {\n"
        "    throw new Error('execute.after did not append [AGS PostToolUse] to result.output');\n"
        "  }\n"
        "  if (!Array.isArray(afterEvt.result?.content) || !afterEvt.result.content.some((c) => String(c?.text ?? c).includes('[AGS PostToolUse]'))) {\n"
        "    throw new Error('execute.after did not append [AGS PostToolUse] to structured result.content');\n"
        "  }\n"
        "} finally {\n"
        "  if (existsSync(badJson)) unlinkSync(badJson);\n"
        "}\n"
        "if (typeof cleanup === 'function') cleanup();\n"
        "const reCleanup = await def.setup(setupCtx);\n"
        "if (registerCount <= countAfterFirst) {\n"
        "  throw new Error('cleanup() did not release setup() dedup lock');\n"
        "}\n"
        "if (typeof reCleanup === 'function') reCleanup();\n"
        "console.log('OPENCODE_V2_OK');\n"
    )
    node_args.extend(["--input-type=module", "-e", script, str(plugin_path), str(project_dir)])
    proc = subprocess.run(node_args, cwd=project_dir, capture_output=True, text=True, encoding="utf-8", timeout=45)
    if proc.returncode != 0 or "OPENCODE_V2_OK" not in proc.stdout:
        return 1, f"OpenCode v2 Node probe failed (rc={proc.returncode}):\n{proc.stdout}\n{proc.stderr}\n"
    return 0, f"OpenCode v2 Node ESM probe OK (Node {ver_proc.stdout.strip()})."


def check_installed_package(repo_root: Path, installed: Path) -> tuple[int, str]:
    """Compare the installed ags/ package with the checkout, including unmounted core data."""
    modules = _snapshot_tree(repo_root / "ags", "*.py")
    core = _snapshot_tree(repo_root / "core")
    if not modules or not core:
        return 1, "Missing ags/ modules or core/ source files\n"
    expected = modules | {f"_core/{name}": data for name, data in core.items()}
    drifts = _tree_drift("installed ags/", expected, _snapshot_tree(installed))
    if drifts:
        return 1, "Wheel source drift:\n" + "\n".join(drifts) + "\n"
    return 0, f"{len(modules)} modules and {len(core)} core files match source bytes"


def check_standalone_cli(cli_py: Path) -> tuple[int, str]:
    if not cli_py.is_file():
        return 1, "Standalone .ags/cli.py missing\n"
    cli_size = cli_py.stat().st_size
    if cli_size >= _CLI_BUNDLE_LIMIT_BYTES:
        return 1, f".ags/cli.py exceeds 240 KB budget ({cli_size} bytes)\n"
    with tempfile.TemporaryDirectory() as td:
        source_cli = Path(td) / "cli.py"
        bundle_standalone_cli(source_cli)
        if cli_py.read_bytes() != source_cli.read_bytes():
            return 1, "Standalone .ags/cli.py differs from source bundle\n"
        embedded = runpy.run_path(str(source_cli))["_BUNDLED_MODULES"]
    # The bundler excludes build-only ags/build.py and compacts comments/docstrings.
    modules = {
        path.relative_to(_REPO_ROOT).as_posix(): _compact_bundle_source(path.read_text(encoding="utf-8"))
        for path in (_REPO_ROOT / "ags").rglob("*.py")
        if "__pycache__" not in path.parts and path.relative_to(_REPO_ROOT).as_posix() != "ags/build.py"
    }
    drifts = _tree_drift("Standalone bundle", modules, embedded)
    if drifts:
        return 1, "\n".join(drifts) + "\n"
    return 0, f".ags/cli.py={cli_size}B matches source bundle"


def smoke_wheel(target: Path, require_node: bool = False) -> tuple[int, str]:
    """Install built wheel into isolated venv outside repo and verify full multi-harness lifecycle."""
    if target.is_dir():
        wheels = sorted(target.glob("*.whl"))
        if len(wheels) != 1:
            return 1, f"Expected exactly 1 wheel in {target}, found {len(wheels)}\n"
        wheel_path = wheels[0].resolve()
    elif target.is_file() and target.suffix == ".whl":
        wheel_path = target.resolve()
    else:
        return 1, f"Wheel not found: {target}\n"

    env = _clean_env()
    with tempfile.TemporaryDirectory(prefix="ags-wheel-smoke-") as td:
        tmp = Path(td).resolve()
        venv_dir = tmp / "venv"
        venv.create(venv_dir, with_pip=True)
        vpy, vags = _venv_paths(venv_dir)

        install = subprocess.run(
            [str(vpy), "-m", "pip", "install", "--no-deps", "--no-index", str(wheel_path)],
            cwd=tmp,
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        if install.returncode != 0:
            return 1, f"Wheel install failed:\n{install.stdout}\n{install.stderr}\n"

        locate = subprocess.run(
            [str(vpy), "-I", "-X", "utf8", "-c", "from importlib.util import find_spec; print(find_spec('ags').origin)"],
            cwd=tmp, env=env, capture_output=True, text=True, encoding="utf-8", timeout=30,
        )
        installed = Path(locate.stdout.strip()).resolve().parent
        if locate.returncode or not installed.is_relative_to(venv_dir):
            return 1, f"Could not locate isolated ags install:\n{locate.stdout}\n{locate.stderr}\n"
        package_rc, package_msg = check_installed_package(_REPO_ROOT, installed)
        if package_rc:
            return package_rc, package_msg

        ver = subprocess.run([str(vags), "--version"], cwd=tmp, env=env, capture_output=True, text=True, timeout=30)
        if ver.returncode != 0 or ver.stdout.strip() != f"{PACKAGE_NAME} {__version__}":
            return 1, f"`ags --version` failed:\n{ver.stdout}\n{ver.stderr}\n"

        proj = tmp / "smoke-game"
        init_proc = subprocess.run(
            [
                str(vags),
                "init",
                str(proj),
                "--engine",
                "unity",
                "--genre",
                "roguelike-arpg",
                "--harness",
                "all",
                "--mcp",
            ],
            cwd=tmp,
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        if init_proc.returncode != 0:
            return 1, f"`ags init` from wheel failed:\n{init_proc.stdout}\n{init_proc.stderr}\n"

        cli_py = proj / ".ags" / "cli.py"
        cli_rc, cli_msg = check_standalone_cli(cli_py)
        if cli_rc:
            return cli_rc, cli_msg

        # Disable site-packages so a missing embedded module cannot fall back to the wheel.
        standalone = [str(vpy), "-I", "-S", "-B", str(cli_py)]
        doc_proc = subprocess.run(
            [*standalone, "doctor", "--json"],
            cwd=proj,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )
        if doc_proc.returncode != 0:
            return 1, f"Standalone doctor failed:\n{doc_proc.stdout}\n{doc_proc.stderr}\n"
        doc_data: dict[str, Any] = json.loads(doc_proc.stdout)
        if not doc_data.get("ok") or doc_data.get("errors"):
            return 1, f"Standalone doctor reported errors: {doc_data.get('errors')}\n"
        enabled_entry = next((c for c in doc_data.get("checks", []) if c.get("name") == "enabled_harnesses"), {})
        enabled = set(enabled_entry.get("harnesses") or [])
        expected_harnesses = {"codex", "antigravity", "opencode", "claude"}
        if not expected_harnesses.issubset(enabled):
            return 1, f"Missing enabled harnesses: expected {sorted(expected_harnesses)}, got {sorted(enabled)}\n"
        hooks = next((c for c in doc_data.get("checks", []) if c.get("name") == "hook_execution"), {})
        if hooks.get("status") != "PASS" or not expected_harnesses.issubset(hooks.get("tested") or []):
            return 1, f"Incomplete standalone harness hook checks: {hooks}\n"

        verify_proc = subprocess.run(
            [*standalone, "verify", "--fast", "--no-receipt"],
            cwd=proj,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )
        if verify_proc.returncode != 0:
            return 1, f"Standalone verify failed:\n{verify_proc.stdout}\n{verify_proc.stderr}\n"

        # Confirm non-destructive sync preserves user edits in AGENTS.md
        marker = "<!-- ci-smoke-local-edit -->"
        agents_md = proj / "AGENTS.md"
        agents_md.write_text(agents_md.read_text(encoding="utf-8") + f"\n{marker}\n", encoding="utf-8")
        sync_proc = subprocess.run(
            [
                str(vags),
                "sync",
                str(proj),
                "--engine",
                "unity",
                "--genre",
                "roguelike-arpg",
                "--harness",
                "all",
                "--mcp",
            ],
            cwd=tmp,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=120,
        )
        if sync_proc.returncode != 0:
            return 1, f"`ags sync` failed:\n{sync_proc.stdout}\n{sync_proc.stderr}\n"
        if marker not in agents_md.read_text(encoding="utf-8"):
            return 1, "`ags sync` overwrote local edit in AGENTS.md\n"
        cli_rc, cli_msg = check_standalone_cli(cli_py)
        if cli_rc:
            return cli_rc, cli_msg

        node_rc, node_msg = _verify_opencode_plugin_node(
            proj / ".opencode" / "plugins" / "ags-hooks.ts",
            proj,
            require_node=require_node,
        )
        if node_rc != 0:
            return 1, node_msg

    return 0, f"Wheel smoke OK ({wheel_path.name}, {package_msg}, {cli_msg}, 4 harnesses). {node_msg}\n"


def write_sha256sums(dist_dir: Path) -> tuple[int, str]:
    """Write deterministic SHA256SUMS.txt for release archives in dist_dir."""
    if not dist_dir.is_dir():
        return 1, f"Distribution directory not found: {dist_dir}\n"
    artifacts = sorted(
        p for p in dist_dir.iterdir() if p.is_file() and (p.name.endswith(".whl") or p.name.endswith(".tar.gz"))
    )
    if not artifacts:
        return 1, f"No .whl or .tar.gz archives found in {dist_dir}\n"
    lines = []
    for art in artifacts:
        digest = hashlib.sha256(art.read_bytes()).hexdigest()
        lines.append(f"{digest}  {art.name}")
    out_file = dist_dir / "SHA256SUMS.txt"
    out_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0, f"Wrote {out_file.name} for {len(artifacts)} archive(s).\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ci_check", description="AGS CI/CD verification helper.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_par = sub.add_parser("parity", help="Verify package/plugin version parity and optional release tag/changelog.")
    p_par.add_argument("--root", default=".", help="Repository root.")
    p_par.add_argument("--tag", default=None, help="Release git tag (e.g. v4.0.0).")
    p_par.add_argument("--notes-out", default=None, help="Write extracted CHANGELOG section to this path.")

    p_doc = sub.add_parser("doctor-repo", help="Run ags_cli.py doctor --json and fail on errors.")
    p_doc.add_argument("--root", default=".", help="Repository root.")

    p_whl = sub.add_parser("smoke-wheel", help="Install built wheel in isolated venv and run full multi-harness E2E.")
    p_whl.add_argument("target", help="Path to built .whl file or dist/ directory.")
    p_whl.add_argument("--require-node", action="store_true", help="Fail if Node.js >=22.6 is unavailable.")

    p_sha = sub.add_parser("sha256", help="Generate SHA256SUMS.txt for dist archives.")
    p_sha.add_argument("dist_dir", help="Path to dist/ directory.")

    args = parser.parse_args(argv)
    if args.cmd == "parity":
        rc, msg = check_version_parity(
            Path(args.root).resolve(),
            tag=args.tag,
            notes_out=Path(args.notes_out) if args.notes_out else None,
        )
    elif args.cmd == "doctor-repo":
        rc, msg = check_repo_doctor(Path(args.root).resolve())
    elif args.cmd == "smoke-wheel":
        rc, msg = smoke_wheel(Path(args.target), require_node=args.require_node)
    elif args.cmd == "sha256":
        rc, msg = write_sha256sums(Path(args.dist_dir).resolve())
    else:
        rc, msg = 2, f"Unknown command: {args.cmd}\n"

    sys.stdout.write(msg)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
