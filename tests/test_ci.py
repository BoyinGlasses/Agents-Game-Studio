"""Unit and structural tests for GitHub Actions CI/CD workflows and scripts/ci_check.py."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import tempfile
import unittest
from pathlib import Path

from ags import __version__


ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS_DIR = ROOT / ".github" / "workflows"


def _load_ci_check():
    spec = importlib.util.spec_from_file_location("ags_ci_check", ROOT / "scripts" / "ci_check.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ci_check = _load_ci_check()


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
            rc_pre, msg_pre = ci_check.check_version_parity(fake, tag=f"v{ok_ver}")
            self.assertEqual(rc_pre, 0, msg_pre)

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
