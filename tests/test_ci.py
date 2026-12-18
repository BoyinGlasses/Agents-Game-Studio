"""Unit and structural tests for GitHub Actions CI/CD workflows and scripts/ci_check.py."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import runpy
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ags import __version__
from ags.adapters.common import bundle_standalone_cli, collect_ags_sources
from ags.init_cmd import run_init
from ags.mcp import MCP_TOOLS


ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS_DIR = ROOT / ".github" / "workflows"


def _load_ci_check():
    spec = importlib.util.spec_from_file_location("ags_ci_check", ROOT / "scripts" / "ci_check.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ci_check = _load_ci_check()


def _write_version_references(root: Path, version: str) -> None:
    config = f'framework:\n  version: "{version}"\nengine:\n  version: 4.6.0\n'
    hero = f'<svg><text fill="blue">v{version}</text></svg>'
    files = {
        "core/templates/project.yaml": config,
        "core/skills/ags-start/references/onboard-flow.md": f"```yaml\nengine:\n  version: 4.6.0\n```\n```yaml\n{config}```\n",
        "README.md": f"| `ags build [--check]` | Compile and sync `{version}` manifests |\nHistory v1.2.3\n",
        "docs/PARITY-LEDGER.md": (
            "History: `core/templates/project.yaml` (`version: 2.0.0`).\n"
            f"- **Config template**: `core/templates/project.yaml` (`schema_version: 3`, `version: {version}`).\n"
        ),
        "docs/assets/hero-dark.svg": hero,
        "docs/assets/hero-light.svg": hero,
    }
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


class TestCICheckHelper(unittest.TestCase):
    def test_repo_version_parity_and_tag_notes_pass(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            notes = Path(td) / "RELEASE_NOTES.md"
            rc, msg = ci_check.check_version_parity(ROOT, tag=f"v{__version__}", notes_out=notes)
            self.assertEqual(rc, 0, msg)
            text = notes.read_text(encoding="utf-8")
            self.assertTrue(text.startswith(f"## [{__version__}]"))
            self.assertNotIn("## [3.0.0]", text)
            self.assertFalse(text.rstrip().endswith("---"))

    def test_version_parity_negative_controls(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            fake = Path(td)
            (fake / "ags").mkdir()
            (fake / ".codex-plugin").mkdir()
            (fake / "ags" / "__init__.py").write_text('__version__ = "4.1.0"\n', encoding="utf-8")
            (fake / "pyproject.toml").write_text('[project]\nname = "x"\nversion = "4.1.0"\n', encoding="utf-8")
            (fake / "plugin.json").write_text(json.dumps({"version": "4.0.0"}), encoding="utf-8")
            (fake / ".codex-plugin" / "plugin.json").write_text(json.dumps({"version": "4.1.0"}), encoding="utf-8")
            (fake / "CHANGELOG.md").write_text("# Changelog\n\n## [4.1.0] — 2026-12-07\n\n- Fixed CI.\n", encoding="utf-8")

            rc, msg = ci_check.check_version_parity(fake)
            self.assertNotEqual(rc, 0)
            self.assertIn("VERSION MISMATCH", msg)

            # Fix manifest mismatch, then test tag mismatch and non-v tag
            (fake / "plugin.json").write_text(json.dumps({"version": "4.1.0"}), encoding="utf-8")
            _write_version_references(fake, "4.1.0")
            rc_ok, _ = ci_check.check_version_parity(fake)
            self.assertEqual(rc_ok, 0)

            rc_bad_tag, msg_bad_tag = ci_check.check_version_parity(fake, tag="v9.9.9")
            self.assertNotEqual(rc_bad_tag, 0)
            self.assertIn("TAG MISMATCH", msg_bad_tag)

            rc_no_v, msg_no_v = ci_check.check_version_parity(fake, tag="4.1.0")
            self.assertNotEqual(rc_no_v, 0)
            self.assertIn("INVALID TAG", msg_no_v)

            # Missing changelog section fails release parity
            (fake / "CHANGELOG.md").write_text("# Changelog\n\n## [4.0.0]\n\n- Old.\n", encoding="utf-8")
            rc_cl, msg_cl = ci_check.check_version_parity(fake, tag="v4.1.0")
            self.assertNotEqual(rc_cl, 0)
            self.assertIn("CHANGELOG ERROR", msg_cl)

            # Strict SemVer rejects leading zeros and empty/malformed prerelease/build identifiers
            for bad_ver in ("04.0.0", "4.01.0", "4.0.0-", "4.0.0-a..b", "4.0.0-01", "4.0.0+"):
                (fake / "ags" / "__init__.py").write_text(f'__version__ = "{bad_ver}"\n', encoding="utf-8")
                (fake / "pyproject.toml").write_text(f'[project]\nname = "x"\nversion = "{bad_ver}"\n', encoding="utf-8")
                (fake / "plugin.json").write_text(json.dumps({"version": bad_ver}), encoding="utf-8")
                (fake / ".codex-plugin" / "plugin.json").write_text(json.dumps({"version": bad_ver}), encoding="utf-8")
                (fake / "CHANGELOG.md").write_text(f"# Changelog\n\n## [{bad_ver}]\n\n- Bad.\n", encoding="utf-8")
                rc_sv, msg_sv = ci_check.check_version_parity(fake, tag=f"v{bad_ver}")
                self.assertNotEqual(rc_sv, 0, f"Should reject non-SemVer {bad_ver!r}")
                self.assertIn("INVALID SEMVER", msg_sv)

            # Valid SemVer prerelease + build metadata passes
            ok_ver = "4.0.1-rc.1+build.42"
            (fake / "ags" / "__init__.py").write_text(f'__version__ = "{ok_ver}"\n', encoding="utf-8")
            (fake / "pyproject.toml").write_text(f'[project]\nname = "x"\nversion = "{ok_ver}"\n', encoding="utf-8")
            (fake / "plugin.json").write_text(json.dumps({"version": ok_ver}), encoding="utf-8")
            (fake / ".codex-plugin" / "plugin.json").write_text(json.dumps({"version": ok_ver}), encoding="utf-8")
            (fake / "CHANGELOG.md").write_text(f"# Changelog\n\n## [{ok_ver}]\n\n- RC.\n", encoding="utf-8")
            _write_version_references(fake, ok_ver)
            rc_pre, msg_pre = ci_check.check_version_parity(fake, tag=f"v{ok_ver}")
            self.assertEqual(rc_pre, 0, msg_pre)

    def test_parity_checks_only_current_version_references_and_names_every_stale_file(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for name in ("ags/__init__.py", "pyproject.toml", "plugin.json", ".codex-plugin/plugin.json"):
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, root / name)
            _write_version_references(root, __version__)
            rc, msg = ci_check.check_version_parity(root)
            self.assertEqual(rc, 0, msg)

            _write_version_references(root, "0.0.0")
            (root / "docs/assets/hero-dark.svg").unlink()
            with (root / "README.md").open("a", encoding="utf-8") as f:
                f.write(f"Release history for v{__version__}\n")
            rc, msg = ci_check.check_version_parity(root)
            self.assertEqual(rc, 1, msg)
            for name in (
                "core/templates/project.yaml",
                "core/skills/ags-start/references/onboard-flow.md",
                "README.md",
                "docs/PARITY-LEDGER.md",
                "docs/assets/hero-dark.svg",
                "docs/assets/hero-light.svg",
            ):
                self.assertIn(name, msg)

    def test_installed_package_rejects_byte_drift_missing_and_extra_files(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            installed = root / "site-packages/ags"
            (root / "ags/adapters").mkdir(parents=True)
            (root / "ags/adapters/common.py").write_bytes(b"flag = True\r\n")
            (root / "core/templates").mkdir(parents=True)
            (root / "core/templates/project.yaml").write_bytes(b"schema_version: 3\n")
            (root / "core/workflow-catalog.yaml").write_bytes(b"phases: []\n")
            shutil.copytree(root / "ags", installed)
            shutil.copytree(root / "core", installed / "_core")
            (installed / "__pycache__").mkdir()
            (installed / "__pycache__/runtime.pyc").write_bytes(b"cache")
            rc, msg = ci_check.check_installed_package(root, installed)
            self.assertEqual(rc, 0, msg)

            (installed / "adapters/common.py").write_bytes(b"flag = True\n")
            (installed / "_core/templates/project.yaml").write_bytes(b"schema_version: 2\n")
            (installed / "_core/workflow-catalog.yaml").unlink()
            (installed / "stale.py").write_bytes(b"old\n")
            rc, msg = ci_check.check_installed_package(root, installed)
            self.assertEqual(rc, 1, msg)
            for name in ("adapters/common.py", "_core/templates/project.yaml", "_core/workflow-catalog.yaml", "stale.py"):
                self.assertIn(name, msg)

    def test_standalone_cli_rejects_changed_bundle_and_exact_budget_boundary(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cli = Path(td) / ".ags/cli.py"
            bundle_standalone_cli(cli)
            rc, msg = ci_check.check_standalone_cli(cli)
            self.assertEqual(rc, 0, msg)
            cli.write_bytes(cli.read_bytes() + b"# drift\n")
            rc, msg = ci_check.check_standalone_cli(cli)
            self.assertEqual(rc, 1, msg)
            self.assertIn("bundle", msg)
            cli.write_bytes(b" " * 245760)
            rc, msg = ci_check.check_standalone_cli(cli)
            self.assertEqual(rc, 1, msg)
            self.assertIn("budget", msg)

    def test_standalone_cli_catches_modules_missing_even_from_the_source_bundle(self) -> None:
        sources = collect_ags_sources()
        self.assertNotIn("ags/build.py", sources)
        del sources["ags/mcp.py"]
        with tempfile.TemporaryDirectory() as td, patch("ags.adapters.common.collect_ags_sources", return_value=sources):
            cli = Path(td) / ".ags/cli.py"
            bundle_standalone_cli(cli)
            rc, msg = ci_check.check_standalone_cli(cli)
            self.assertEqual(rc, 1, msg)
            self.assertIn("ags/mcp.py", msg)

    def test_standalone_cli_reports_missing_bz2_before_writes_and_at_launch(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            game = Path(td) / "game"
            cli = Path(td) / "cli.py"
            bundle_standalone_cli(cli)
            with patch.dict("sys.modules", {"bz2": None}):
                with self.assertRaisesRegex(ValueError, "Python .*bz2"):
                    run_init(game)
                self.assertFalse(game.exists())
                with self.assertRaisesRegex(ValueError, "Python .*bz2"):
                    bundle_standalone_cli(game / ".ags/cli.py")
                self.assertFalse(game.exists())
                with self.assertRaisesRegex(SystemExit, "Python .*bz2"):
                    runpy.run_path(str(cli))

    def test_write_sha256sums_hashes_only_release_archives(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            dist = Path(td)
            rc_empty, _ = ci_check.write_sha256sums(dist)
            self.assertNotEqual(rc_empty, 0)

            whl = dist / "agents_game_studio-4.0.0-py3-none-any.whl"
            tgz = dist / "agents_game_studio-4.0.0.tar.gz"
            stray = dist / "README.txt"
            whl.write_bytes(b"wheel-bytes")
            tgz.write_bytes(b"sdist-bytes")
            stray.write_bytes(b"ignore-me")

            rc, msg = ci_check.write_sha256sums(dist)
            self.assertEqual(rc, 0, msg)
            lines = (dist / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 2)
            expected = [
                f"{hashlib.sha256(b'wheel-bytes').hexdigest()}  {whl.name}",
                f"{hashlib.sha256(b'sdist-bytes').hexdigest()}  {tgz.name}",
            ]
            self.assertEqual(lines, expected)

    def test_parity_catches_common_py_stale_version_and_allows_dynamic_version(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for name in ("ags/__init__.py", "pyproject.toml", "plugin.json", ".codex-plugin/plugin.json"):
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, root / name)
            _write_version_references(root, __version__)
            common = root / "ags" / "adapters" / "common.py"
            common.parent.mkdir(parents=True, exist_ok=True)

            # Hardcoded stale version literal fails parity
            common.write_text('schema_version: 3\nframework:\n  version: 4.0.0\n', encoding="utf-8")
            rc_stale, msg_stale = ci_check.check_version_parity(root)
            self.assertEqual(rc_stale, 1, msg_stale)
            self.assertIn("ags/adapters/common.py", msg_stale)

            # Dynamic {__version__} interpolation passes parity
            common.write_text('schema_version: 3\nframework:\n  version: {__version__}\n', encoding="utf-8")
            rc_dyn, msg_dyn = ci_check.check_version_parity(root)
            self.assertEqual(rc_dyn, 0, msg_dyn)

    def test_parity_catches_readme_and_parity_ledger_mcp_and_template_count_drift(self) -> None:
        mcp_n = len(MCP_TOOLS)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for name in ("ags/__init__.py", "pyproject.toml", "plugin.json", ".codex-plugin/plugin.json"):
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, root / name)
            _write_version_references(root, __version__)
            (root / "core" / "templates" / "a.md").write_text("# A\n", encoding="utf-8")
            (root / "core" / "templates" / "b.md").write_text("# B\n", encoding="utf-8")

            good_readme = (
                f"| `ags build [--check]` | Compile and sync `{__version__}` manifests |\n"
                f"{mcp_n} MCP stdio tools; `ags mcp` exposing {mcp_n} tools.\n"
                "| Document templates | 2 + `project.yaml` | [`core/templates/`](core/templates/) | ok |\n"
            )
            good_ledger = (
                f"| **Checks** | 8 | {mcp_n}-tool `ags mcp` | ok |\n"
                "| **Templates** | 46 `.md` | 2 reconciled `.md` | ok |\n"
                f"| *New* | `ags/mcp.py` ({mcp_n}-tool JSON-RPC 2.0 stdio server) | `ags mcp` |\n"
                "## 6. Templates (2 `.md` + `project.yaml`)\n"
                "### 6A. 2 Reconciled Templates (`core/templates/`)\n"
                f"- **Config template**: `core/templates/project.yaml` (`schema_version: 3`, `version: {__version__}`).\n"
            )
            (root / "README.md").write_text(good_readme, encoding="utf-8")
            (root / "docs" / "PARITY-LEDGER.md").write_text(good_ledger, encoding="utf-8")
            rc_ok, msg_ok = ci_check.check_version_parity(root)
            self.assertEqual(rc_ok, 0, msg_ok)

            # Drift in README numeric MCP count, word MCP count, and template count
            (root / "README.md").write_text(
                f"| `ags build [--check]` | Compile and sync `{__version__}` manifests |\n"
                "9 MCP stdio tools; `ags mcp` exposing nine tools.\n"
                "| Document templates | 1 + `project.yaml` | [`core/templates/`](core/templates/) | ok |\n",
                encoding="utf-8",
            )
            # Drift in PARITY-LEDGER MCP count and template count
            (root / "docs" / "PARITY-LEDGER.md").write_text(
                good_ledger.replace(f"{mcp_n}-tool JSON-RPC", "9-tool JSON-RPC")
                .replace("2 reconciled `.md`", "1 reconciled `.md`")
                .replace("## 6. Templates (2", "## 6. Templates (1")
                .replace("### 6A. 2 Reconciled", "### 6A. 1 Reconciled"),
                encoding="utf-8",
            )
            rc_drift, msg_drift = ci_check.check_version_parity(root)
            self.assertEqual(rc_drift, 1, msg_drift)
            self.assertIn("README.md: MCP tool count drift", msg_drift)
            self.assertIn("exposing nine tools", msg_drift)
            self.assertIn("README.md: template count drift", msg_drift)
            self.assertIn("docs/PARITY-LEDGER.md: MCP tool count drift", msg_drift)
            self.assertIn("docs/PARITY-LEDGER.md (summary row): template count drift", msg_drift)
            self.assertIn("docs/PARITY-LEDGER.md (section 6 heading): template count drift", msg_drift)
            self.assertIn("docs/PARITY-LEDGER.md (section 6A heading): template count drift", msg_drift)

    def test_verify_opencode_plugin_node_covers_v2_prompt_dedup_workdir_and_patch_text(self) -> None:
        if not shutil.which("node"):
            self.skipTest("node not available")
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "game"
            run_init(proj, engine="godot", harnesses=["opencode"])
            rc, msg = ci_check._verify_opencode_plugin_node(
                proj / ".opencode" / "plugins" / "ags-hooks.ts",
                proj,
                require_node=True,
            )
            self.assertEqual(rc, 0, msg)
            self.assertIn("OpenCode v2 Node ESM probe OK", msg)


class TestGitHubWorkflows(unittest.TestCase):
    def test_ci_workflow_matrix_and_gates(self) -> None:
        ci_path = WORKFLOWS_DIR / "ci.yml"
        self.assertTrue(ci_path.is_file(), "Missing .github/workflows/ci.yml")
        text = ci_path.read_text(encoding="utf-8")
        self.assertNotIn("\t", text, "ci.yml must not contain tab indentation")
        self.assertRegex(text, r"(?m)^permissions:\s*\n\s+contents:\s*read\b")
        for token in (
            "ubuntu-latest",
            "windows-latest",
            "macos-latest",
            '"3.10"',
            '"3.11"',
            '"3.12"',
            '"3.13"',
            "python -B -m ags.build --check",
            "scripts/ci_check.py parity",
            "scripts/ci_check.py doctor-repo",
            "scripts/ci_check.py smoke-wheel dist --require-node",
            "scripts/ci_check.py sha256 dist",
        ):
            self.assertIn(token, text, f"ci.yml missing required token {token!r}")
        test_job = text.split("  test:", 1)[1].split("  package-e2e:", 1)[0]
        self.assertIn("actions/setup-node@v4", test_job)
        self.assertIn('node-version: "22"', test_job)
        package_job = text.split("  package-e2e:", 1)[1]
        self.assertIn("python -B -m ags.build --check", package_job)
        self.assertIn("python -m build --outdir dist", package_job)

    def test_gitattributes_enforces_lf_and_binary_markers(self) -> None:
        ga_path = ROOT / ".gitattributes"
        self.assertTrue(ga_path.is_file(), "Missing .gitattributes")
        text = ga_path.read_text(encoding="utf-8")
        self.assertIn("* text=auto eol=lf", text)
        self.assertIn("*.bat text eol=crlf", text)
        for ext in ("*.png", "*.wav", "*.ogg", "*.glb", "*.ttf", "*.otf"):
            self.assertIn(f"{ext} binary", text)

    def test_release_workflow_security_and_glob_invariants(self) -> None:
        rel_path = WORKFLOWS_DIR / "release.yml"
        self.assertTrue(rel_path.is_file(), "Missing .github/workflows/release.yml")
        text = rel_path.read_text(encoding="utf-8")
        self.assertNotIn("\t", text, "release.yml must not contain tab indentation")
        self.assertRegex(text, r"(?m)^permissions:\s*\n\s+contents:\s*read\b")
        self.assertIn('"v[0-9]*.[0-9]*.[0-9]*"', text)
        self.assertNotIn("v[0-9]+", text, "GitHub Actions tag triggers use globs, not regex '+'")
        self.assertIn('--repo "$GITHUB_REPOSITORY"', text)
        self.assertIn('scripts/ci_check.py parity --tag "$RELEASE_TAG"', text)
        # Ensure untrusted inputs/refs are never interpolated directly inside run: blocks
        run_blocks = re.findall(r"(?ms)^\s+run:\s*(?:\|\n(.*?)(?=\n\s{0,6}[A-Za-z_-]+:|\Z)|([^\n]+))", text)
        for multi, single in run_blocks:
            body = multi or single
            self.assertNotIn("${{ github.event.inputs", body)
            self.assertNotIn("${{ inputs.", body)
            self.assertNotIn("${{ github.ref", body)

    def test_dependabot_config_present(self) -> None:
        dep_path = ROOT / ".github" / "dependabot.yml"
        self.assertTrue(dep_path.is_file(), "Missing .github/dependabot.yml")
        text = dep_path.read_text(encoding="utf-8")
        self.assertIn("package-ecosystem: github-actions", text)

    def test_plugin_manifests_reference_existing_logo(self) -> None:
        root_manifest = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8-sig"))
        codex_manifest = json.loads((ROOT / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8-sig"))

        root_logo = root_manifest.get("logo")
        openai_iface = root_manifest.get("extensions", {}).get("com.openai", {}).get("interface", {})
        codex_iface = codex_manifest.get("interface", {})

        refs = [
            ("plugin.json:logo", root_logo),
            ("plugin.json:extensions.com.openai.interface.logo", openai_iface.get("logo")),
            ("plugin.json:extensions.com.openai.interface.composerIcon", openai_iface.get("composerIcon")),
            (".codex-plugin/plugin.json:interface.logo", codex_iface.get("logo")),
            (".codex-plugin/plugin.json:interface.composerIcon", codex_iface.get("composerIcon")),
        ]
        for label, rel in refs:
            self.assertIsInstance(rel, str, f"{label} must be a relative asset path")
            assert isinstance(rel, str)
            self.assertFalse(rel.startswith(("http://", "https://", "/")), f"{label} must be relative: {rel!r}")
            resolved = (ROOT / rel).resolve()
            self.assertTrue(resolved.is_file(), f"{label} points to missing file: {resolved}")
            self.assertGreater(resolved.stat().st_size, 0, f"{label} points to empty file: {resolved}")


if __name__ == "__main__":
    unittest.main()
