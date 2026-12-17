"""Focused regression tests for ags.studio_checks (M6 hardening)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ags.studio_checks import (
    run_check_assets,
    run_check_compliance,
    run_check_creativity,
    run_check_l10n,
    run_check_save_compat,
)


class TestStudioChecksM6(unittest.TestCase):
    """Verify honest creativity exemptions, pruned walks, l10n, compliance, and Unreal assets."""

    def test_creativity_reports_exempt_and_not_assessed_honestly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            # Intentionally include a placeholder that would fail if actually assessed.
            (root / "src" / "hero.tscn").write_text(
                '[gd_scene format=3]\n[node name="Hero" type="CharacterBody2D"]\n[node name="Body" type="ColorRect" parent="."]\n',
                encoding="utf-8",
            )

            # 1) Unset project.stage -> EXEMPT (never PASS)
            (root / "project.yaml").write_text("schema_version: 3\nengine:\n  name: Godot\nmodes:\n  rigor: full\n", encoding="utf-8")
            rc, out = run_check_creativity(root=root)
            self.assertEqual(rc, 0, out)
            self.assertIn("status=EXEMPT", out)
            self.assertIn("assessed=false", out)
            self.assertIn("files_checked=0", out)
            self.assertIn("project.stage is unset", out)
            self.assertNotIn("status=PASS", out)

            # 2) rigor=minimal -> EXEMPT
            (root / "project.yaml").write_text(
                "schema_version: 3\nproject:\n  stage: Production\nengine:\n  name: Godot\nmodes:\n  rigor: minimal\n",
                encoding="utf-8",
            )
            rc, out = run_check_creativity(root=root)
            self.assertEqual(rc, 0, out)
            self.assertIn("status=EXEMPT", out)
            self.assertIn("rigor=minimal", out)
            self.assertNotIn("status=PASS", out)

            # 3) Stage in allow_placeholders_in_stages -> EXEMPT
            (root / "project.yaml").write_text(
                "schema_version: 3\nproject:\n  stage: Pre-Production\nengine:\n  name: Godot\nmodes:\n  rigor: full\n",
                encoding="utf-8",
            )
            rc, out = run_check_creativity(root=root)
            self.assertEqual(rc, 0, out)
            self.assertIn("status=EXEMPT", out)
            self.assertIn("allow_placeholders_in_stages", out)
            self.assertNotIn("status=PASS", out)

            # 4) Active stage + rigor with zero scannable files -> NOT_ASSESSED
            (root / "src" / "hero.tscn").unlink()
            (root / "project.yaml").write_text(
                "schema_version: 3\nproject:\n  stage: Production\nengine:\n  name: Godot\nmodes:\n  rigor: full\n",
                encoding="utf-8",
            )
            rc, out = run_check_creativity(root=root)
            self.assertEqual(rc, 0, out)
            self.assertIn("status=NOT_ASSESSED", out)
            self.assertIn("assessed=false", out)

    def test_save_compat_and_l10n_prune_skip_walk_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text(
                "schema_version: 3\nengine:\n  name: Web\n  code_root: .\n",
                encoding="utf-8",
            )
            for ignored in ("node_modules/pkg", ".godot/cache", "Library/Bee", "target/debug"):
                d = root / ignored
                d.mkdir(parents=True)
                (d / "fake_save.ts").write_text("function migrate_v1_to_v99() {}\n", encoding="utf-8")
                (d / "fake_ui.ts").write_text('label.text = "Hardcoded Vendor String";\n', encoding="utf-8")

            rc_save, out_save = run_check_save_compat(root=root)
            self.assertEqual(rc_save, 0, out_save)
            self.assertIn("NOT ASSESSED", out_save)

            rc_l10n, out_l10n = run_check_l10n(root=root)
            self.assertEqual(rc_l10n, 0, out_l10n)
            self.assertIn("warnings=0", out_l10n)

    def test_l10n_strips_comments_and_uses_real_ui_text_patterns(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text("schema_version: 3\nengine:\n  name: Godot\n", encoding="utf-8")
            (root / "src").mkdir()
            # Commented assignments, bogus Label.new()("...") syntax, and localized strings must NOT warn
            (root / "src" / "clean.gd").write_text(
                "# label.text = \"Commented Title\"\n"
                "var fake = Label.new()(\"Not Valid Godot Syntax\")\n"
                "label.text = tr(\"MENU_PLAY\")\n",
                encoding="utf-8",
            )
            (root / "src" / "Clean.cs").write_text(
                "// tmp.SetText(\"Commented\");\n"
                "/*\nlabel.text = \"Block Commented\";\n*/\n"
                "label.text = Localize(\"MENU_PLAY\");\n",
                encoding="utf-8",
            )
            (root / "src" / "clean.lua").write_text(
                "-- label.text = \"Lua Comment\"\n"
                "--[[\nlabel.text = \"Lua Block Comment\"\n]]\n",
                encoding="utf-8",
            )
            (root / "src" / "Clean.cpp").write_text(
                'TextBlock->SetText(LOCTEXT("PlayKey", "Play Game"));\n',
                encoding="utf-8",
            )
            rc_clean, out_clean = run_check_l10n(root=root)
            self.assertEqual(rc_clean, 0, out_clean)
            self.assertIn("warnings=0", out_clean, out_clean)

            # Real hardcoded Godot, Unity, and Unreal UI assignments MUST warn (even if comment mentions tr())
            (root / "src" / "hud.gd").write_text(
                'title.text = "Start Game" # TODO: use tr()\n'
                'btn.set_text("Continue")\n',
                encoding="utf-8",
            )
            (root / "src" / "Hud.cs").write_text(
                'scoreText.SetText("High Score"); // Localize later\n',
                encoding="utf-8",
            )
            (root / "src" / "Hud.cpp").write_text(
                'TitleText->SetText(FText::FromString(TEXT("Press Start")));\n',
                encoding="utf-8",
            )
            rc_warn, out_warn = run_check_l10n(root=root)
            self.assertEqual(rc_warn, 0, out_warn)
            self.assertIn("warnings=4", out_warn, out_warn)
            self.assertIn("src/hud.gd:1:", out_warn)
            self.assertIn("src/hud.gd:2:", out_warn)
            self.assertIn("src/Hud.cs:1:", out_warn)
            self.assertIn("src/Hud.cpp:1:", out_warn)

    def test_compliance_parses_provenance_table_cells_not_prose(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text(
                "schema_version: 3\nengine:\n  name: Godot\nplatform:\n  cert_targets: [steam]\n",
                encoding="utf-8",
            )
            manifest = root / "design" / "assets" / "asset-manifest.md"
            manifest.parent.mkdir(parents=True)
            # Explanatory prose mentions ai-generated/ai-assisted, but every Provenance cell is human
            manifest.write_text(
                "# Asset Manifest\n\n"
                "Valid Provenance values: `human`, `ai-assisted`, or `ai-generated`.\n\n"
                "```markdown\n| Asset | Provenance |\n|---|---|\n| example.png | ai-generated |\n```\n\n"
                "| Asset | Type | License | Provenance | AI Disclosure | Source/Notes |\n"
                "|---|---|---|---|---|---|\n"
                "| ai-generated-doc.png | sprite | CC0 | human | none | Hand-painted |\n",
                encoding="utf-8",
            )
            rc_ok, out_ok = run_check_compliance(root=root)
            self.assertEqual(rc_ok, 0, out_ok)
            self.assertNotIn("Steam Valve AI Disclosure", out_ok)

            # Adding an actual ai-assisted row in the Provenance column triggers Steam disclosure
            manifest.write_text(
                "| Asset | Type | License | Provenance | AI Disclosure | Source/Notes |\n"
                "|---|---|---|---|---|---|\n"
                "| spr_hero_idle_01.png | sprite | CC0 | `ai-assisted` | yes | Concept paint-over |\n",
                encoding="utf-8",
            )
            rc_ai, out_ai = run_check_compliance(root=root)
            self.assertEqual(rc_ai, 0, out_ai)
            self.assertIn("Steam Valve AI Disclosure", out_ai)

    def test_assets_matches_unreal_engine_prefix(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text(
                'schema_version: 3\nengine:\n  name: "Unreal Engine 5"\n',
                encoding="utf-8",
            )
            (root / "assets").mkdir()
            (root / "assets" / "SM_Prop_Crate_01.glb").write_bytes(b"glb")
            (root / "assets" / "T_Hero_D.png").write_bytes(b"png")
            rc, out = run_check_assets(root=root)
            self.assertEqual(rc, 0, out)
            self.assertIn("media_checked=2", out)
            self.assertNotIn("ASSET_NAMING", out)


if __name__ == "__main__":
    unittest.main()
