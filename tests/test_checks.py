"""Unit tests for ags.checks (8 ported studio checks + engine-aware validators + receipts)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from ags import __version__
from ags.adapters.common import bundle_standalone_cli
from ags.mcp import _call_tool
from ags.checks import (
    adr_dep_graph,
    artifact_check,
    compute_tree_hash,
    gdd_structure_check,
    migrate_v1_config,
    project_coherence,
    review_receipts,
    review_scope,
    rotate_session_state,
    verify_project,
)
from ags.studio_checks import (
    migrate_v2_config,
    migrate_v3_config,
    run_check_assets,
    run_check_compliance,
    run_check_creativity,
    run_check_l10n,
    run_check_lfs,
    run_check_save_compat,
)


class TestPortedChecks(unittest.TestCase):
    """Test all 8 bash script ports in ags.checks."""

    def test_adr_dep_graph_acyclic_missing_section_and_cycle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            adr_dir = Path(tmp) / "docs" / "architecture"
            adr_dir.mkdir(parents=True)
            (adr_dir / "adr-0001-core.md").write_text(
                "# ADR-0001\n\n## ADR Dependencies\n| **Depends On** | None |\n",
                encoding="utf-8",
            )
            (adr_dir / "adr-0002-combat.md").write_text(
                "# ADR-0002\n\n## ADR Dependencies\n| **Depends On** | ADR-0001, ADR-0003 |\n",
                encoding="utf-8",
            )
            (adr_dir / "adr-0003-damage.md").write_text(
                "# ADR-0003\n\n## ADR Dependencies\n| **Depends On** | ADR-0002 |\n",
                encoding="utf-8",
            )
            (adr_dir / "adr-0004-audio.md").write_text(
                "# ADR-0004\n\n## Context\nNo deps section.\n",
                encoding="utf-8",
            )

            res = adr_dep_graph(adr_dir=adr_dir)
            self.assertEqual(res.returncode, 0)
            self.assertIn("ADRS: 4", res.stdout)
            self.assertIn("adr-0002 -> adr-0001", res.stdout)
            self.assertIn("adr-0002 -> adr-0003", res.stdout)
            self.assertIn("adr-0003 -> adr-0002", res.stdout)
            self.assertIn("NO_DEPS_SECTION: adr-0004", res.stdout)
            self.assertIn("CYCLE: adr-0002", res.stdout)
            self.assertIn("CYCLE: adr-0003", res.stdout)
            self.assertNotIn("CYCLE: adr-0001", res.stdout)

    def test_gdd_structure_check_alias_and_non_system_exclusion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            gdd_dir = root / "design" / "gdd"
            gdd_dir.mkdir(parents=True)
            # Excluded governance file
            (gdd_dir / "systems-index.md").write_text("# Index\n", encoding="utf-8")
            # System GDD using "Detailed Design" alias
            (gdd_dir / "combat.md").write_text(
                "## Overview\nok\n"
                "## 2. Detailed Design\nok\n"
                "## Edge Cases\nok\n"
                "## Dependencies\n- loot.md\n"
                "## Acceptance Criteria\nok\n",
                encoding="utf-8",
            )

            res = gdd_structure_check(root=root)
            self.assertEqual(res.returncode, 0)
            self.assertNotIn("systems-index.md", res.stdout)
            self.assertIn("combat.md PRESENT: Overview,Detailed Rules,Edge Cases,Dependencies,Acceptance Criteria", res.stdout)
            self.assertIn("combat.md ABSENT:  Player Fantasy,Formulas,Tuning Knobs", res.stdout)

    def test_artifact_check_statuses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".ags").mkdir()
            (root / ".ags" / "workflow-catalog.yaml").write_text(
                "phases:\n"
                "  concept:\n"
                "    steps:\n"
                "      - id: present-step\n"
                "        required: true\n"
                "        artifact:\n"
                "          glob: \"design/*.md\"\n"
                "          pattern: \"Engine:[[:space:]]*Godot\"\n"
                "      - id: miss-pattern\n"
                "        required: true\n"
                "        artifact:\n"
                "          glob: \"docs/*.md\"\n"
                "          pattern: \"MUST_EXIST\"\n"
                "      - id: short-step\n"
                "        required: false\n"
                "        artifact:\n"
                "          glob: \"items/*.txt\"\n"
                "          min_count: 2\n"
                "      - id: absent-step\n"
                "        required: true\n"
                "        artifact:\n"
                "          glob: \"missing/*.md\"\n"
                "      - id: anyof-step\n"
                "        required: true\n"
                "        artifact:\n"
                "          any_of:\n"
                "            - glob: \"nope.yaml\"\n"
                "            - glob: \"project.yaml\"\n"
                "              pattern: \"Godot\"\n"
                "      - id: nocheck-step\n"
                "        required: false\n"
                "        artifact:\n"
                "          note: \"Manual check\"\n",
                encoding="utf-8",
            )
            (root / "design").mkdir()
            (root / "design" / "ok.md").write_text("Engine: Godot\n", encoding="utf-8")
            (root / "docs").mkdir()
            (root / "docs" / "other.md").write_text("nothing here\n", encoding="utf-8")
            (root / "items").mkdir()
            (root / "items" / "one.txt").write_text("1\n", encoding="utf-8")
            (root / "project.yaml").write_text("engine:\n  name: Godot\n", encoding="utf-8")

            res = artifact_check(phase="concept", root=root)
            self.assertEqual(res.returncode, 0)
            self.assertIn("PHASES: 1", res.stdout)
            self.assertIn("STEPS: 6", res.stdout)
            self.assertIn("NO_CHECK: 1", res.stdout)
            self.assertIn("STEP: present-step required=true repeatable=false check=glob status=PRESENT", res.stdout)
            self.assertIn("STEP: miss-pattern required=true repeatable=false check=glob status=PATTERN_MISS", res.stdout)
            self.assertIn("STEP: short-step required=false repeatable=false check=glob status=SHORT", res.stdout)
            self.assertIn("STEP: absent-step required=true repeatable=false check=glob status=ABSENT", res.stdout)
            self.assertIn("STEP: anyof-step required=true repeatable=false check=any_of status=PRESENT", res.stdout)
            self.assertIn("STEP: nocheck-step required=false repeatable=false check=none status=NO_CHECK", res.stdout)

    def test_project_coherence_godot_matches_and_diffs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs" / "engine-reference" / "godot").mkdir(parents=True)
            (root / "docs" / "engine-reference" / "godot" / "VERSION.md").write_text(
                "| **Engine Version** | 4.3 |\n"
                "| **Installed at pin time** | 4.3.stable |\n",
                encoding="utf-8",
            )
            (root / "project.yaml").write_text(
                "engine:\n"
                "  name: Godot\n"
                "  version: '4.3'\n"
                "  rendering: Forward+\n"
                "  physics: Jolt\n"
                "commands:\n"
                "  build: godot --headless --export-debug Windows\n",
                encoding="utf-8",
            )
            (root / "project.godot").write_text(
                'config_version=5\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n',
                encoding="utf-8",
            )
            (root / "src").mkdir()
            (root / "src" / "player.gd").write_text("extends CharacterBody2D\n", encoding="utf-8")

            with mock.patch("ags.checks.shutil.which", return_value=None):
                res = project_coherence(root=root)

            self.assertEqual(res.returncode, 0)
            self.assertIn("[MATCH]", res.stdout)
            self.assertIn("[DIFFERS]", res.stdout)
            self.assertIn("gl_compatibility", res.stdout)
            self.assertIn("2D nodes were found under src/", res.stdout)
            self.assertIn("no export_presets.cfg", res.stdout)

    def test_project_coherence_unity_and_unreal_project_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # Unity 6.3 <-> 6000.3.0f1 + URP manifest check
            u_root = Path(tmp) / "unity_proj"
            (u_root / "ProjectSettings").mkdir(parents=True)
            (u_root / "Packages").mkdir(parents=True)
            (u_root / "ProjectSettings" / "ProjectVersion.txt").write_text(
                "m_EditorVersion: 6000.3.0f1\n",
                encoding="utf-8",
            )
            (u_root / "Packages" / "manifest.json").write_text(
                '{"dependencies": {"com.unity.render-pipelines.universal": "17.0.3"}}',
                encoding="utf-8",
            )
            (u_root / "project.yaml").write_text(
                "engine:\n  name: Unity\n  version: '6.3'\n  rendering: URP\n",
                encoding="utf-8",
            )
            with mock.patch("ags.checks.shutil.which", return_value=None):
                u_res = project_coherence(root=u_root)
            self.assertIn("[MATCH]       engine.version (6.3) agrees with ProjectVersion.txt (6000.3.0f1)", u_res.stdout)
            self.assertIn("[MATCH]       engine.rendering (URP) agrees with Packages/manifest.json", u_res.stdout)

            # Unreal 5.7 .uproject EngineAssociation check
            ue_root = Path(tmp) / "ue_proj"
            ue_root.mkdir(parents=True)
            (ue_root / "MyGame.uproject").write_text('{"FileVersion": 3, "EngineAssociation": "5.7"}', encoding="utf-8")
            (ue_root / "project.yaml").write_text(
                "engine:\n  name: Unreal\n  version: '5.7'\n",
                encoding="utf-8",
            )
            with mock.patch("ags.checks.shutil.which", return_value=None):
                ue_res = project_coherence(root=ue_root)
            self.assertIn("[MATCH]       engine.version (5.7) agrees with MyGame.uproject (5.7)", ue_res.stdout)

    def test_review_receipts_content_and_section_delta(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            gdd = root / "combat.md"
            gdd.write_text(
                "Intro line\n"
                "## Overview\n"
                "Original overview\n"
                "## Edge Cases\n"
                "Original edges\n",
                encoding="utf-8",
            )
            receipt = root / "receipt.log"

            h_res = review_receipts(["hash", "combat.md"], root=root)
            sh_res = review_receipts(["sections-hash", "combat.md"], root=root)
            self.assertEqual(h_res.returncode, 0)
            self.assertEqual(sh_res.returncode, 0)
            receipt.write_text(h_res.stdout + sh_res.stdout, encoding="utf-8")

            # Unchanged before edit + unexpanded glob detection + missing optional literal silent.
            c1 = review_receipts(["check", "receipt.log", "combat.md", "optional.yaml", "missing/*.md"], root=root)
            self.assertEqual(c1.returncode, 0)
            self.assertIn("UNCHANGED: combat.md", c1.stdout)
            self.assertNotIn("optional.yaml", c1.stdout)
            self.assertIn("UNRESOLVED: missing/*.md", c1.stdout)

            # Edit only Edge Cases and add Formulas
            gdd.write_text(
                "Intro line\n"
                "## Overview\n"
                "Original overview\n"
                "## Edge Cases\n"
                "Modified edges\n"
                "## Formulas\n"
                "dmg = 10\n",
                encoding="utf-8",
            )

            c2 = review_receipts(["check", "receipt.log", "combat.md"], root=root)
            self.assertIn("CHANGED: combat.md", c2.stdout)

            sc = review_receipts(["sections-check", "receipt.log", "combat.md"], root=root)
            self.assertEqual(sc.returncode, 0)
            self.assertIn("SECTION-UNCHANGED: __preamble__", sc.stdout)
            self.assertIn("SECTION-UNCHANGED: Overview", sc.stdout)
            self.assertIn("SECTION-CHANGED: Edge Cases", sc.stdout)
            self.assertIn("SECTION-NEW: Formulas", sc.stdout)

    def test_review_scope_mtime_fallback_and_deps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            gdd_dir = root / "design" / "gdd"
            gdd_dir.mkdir(parents=True)
            prior = gdd_dir / "gdd-cross-review-2026-10-01.md"
            prior.write_text("# Review\n", encoding="utf-8")
            old_ts = time.time() - 100
            os.utime(prior, (old_ts, old_ts))

            old_gdd = gdd_dir / "inventory.md"
            old_gdd.write_text("## Overview\nUnchanged\n", encoding="utf-8")
            os.utime(old_gdd, (old_ts - 10, old_ts - 10))

            new_gdd = gdd_dir / "combat.md"
            new_gdd.write_text("## Overview\nNew\n## Dependencies\n- inventory.md\n", encoding="utf-8")
            new_ts = time.time()
            os.utime(new_gdd, (new_ts, new_ts))

            res = review_scope(root=root)
            self.assertEqual(res.returncode, 0)
            self.assertIn("PRIOR_REVIEW: design/gdd/gdd-cross-review-2026-10-01.md", res.stdout)
            self.assertIn("design/gdd/combat.md", res.stdout)
            self.assertNotIn("design/gdd/inventory.md\n", res.stdout)
            self.assertIn("combat.md -> inventory.md", res.stdout)

    def test_rotate_session_state_dry_run_and_execute(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state_dir = root / "production" / "session-state"
            state_dir.mkdir(parents=True)
            active = state_dir / "active.md"

            # Refused without marker
            active.write_text("# Active\nline1\nline2\n", encoding="utf-8")
            refused = rotate_session_state(root=root)
            self.assertEqual(refused.returncode, 3)
            self.assertIn("REFUSED:", refused.stdout)

            # Valid checkpoint + 8 lines narrative
            narrative = "\n".join(f"Note {i}" for i in range(1, 9))
            active.write_text(
                "<!-- CHECKPOINT -->\n"
                "Phase: Production\n"
                "<!-- /CHECKPOINT -->\n"
                + narrative
                + "\n",
                encoding="utf-8",
            )
            dry = rotate_session_state(dry_run=True, root=root)
            self.assertEqual(dry.returncode, 0)
            self.assertIn("DRY RUN", dry.stdout)
            self.assertFalse((root / "production" / "session-logs").exists())

            real = rotate_session_state(dry_run=False, root=root)
            self.assertEqual(real.returncode, 0)
            self.assertIn("rotated 8 lines", real.stdout)
            new_text = active.read_text(encoding="utf-8")
            self.assertIn("Phase: Production", new_text)
            self.assertNotIn("Note 8", new_text)
            logs = list((root / "production" / "session-logs").glob("session-state-*.md"))
            self.assertEqual(len(logs), 1)
            self.assertIn("Note 8", logs[0].read_text(encoding="utf-8"))

    def test_rotation_keeps_checkpoint_and_approval_bytes_and_moves_only_notes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            active = root / "production/session-state/active.md"
            active.parent.mkdir(parents=True)
            logs = root / "production/session-logs"
            header = (
                "\ufeff# Active\r\nEverything after `<!-- /CHECKPOINT -->` is narrative.\r\n"
                "<!-- STATUS -->\r\nEpic: Movement\r\n<!-- /STATUS -->\r\n"
                "  <!-- CHECKPOINT -->  \r\nNext: Test jump\r\n<!-- /CHECKPOINT -->\r\n"
            ).encode()
            approval = (
                b"## Approval Extract\r\nStory: production/epics/jump.md\r\n"
                b"**Story Approval**: 2026-12-15\r\nScope: jump\r\nOut of Scope: dash\r\n"
                b"Acceptance criteria:\r\n- Jump clears ledge\r\nHandoff Class: Mixed\r\n"
                b"Verification Method: playtest\r\nPending decision: None\r\n"
            )
            notes = b"## Notes\r\n" + b"".join(f"Note {n}\r\n".encode() for n in range(241))
            pending = b"Pending decision: production/epics/jump.md, add dash?\r\n"
            original = header + approval + notes + pending
            active.write_bytes(original)

            preview = rotate_session_state(dry_run=True, root=root)
            self.assertEqual(preview.returncode, 0, preview.stdout)
            self.assertIn("242 lines", preview.stdout)
            self.assertEqual(active.read_bytes(), original)
            self.assertFalse(logs.exists())

            result = rotate_session_state(root=root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("rotated 242 lines", result.stdout)
            kept = active.read_bytes()
            self.assertTrue(kept.startswith(header + approval))
            self.assertIn(pending, kept)
            self.assertNotIn(b"Note 0", kept)
            archive, = logs.glob("session-state-*.md")
            moved = archive.read_bytes()
            self.assertIn(notes, moved)
            for field in (b"CHECKPOINT", b"STATUS", b"Story Approval", b"Pending decision"):
                self.assertNotIn(field, moved)
            self.assertEqual(rotate_session_state(root=root).returncode, 0)
            self.assertEqual(active.read_bytes(), kept)
            self.assertEqual(archive.read_bytes(), moved)

    def test_rotation_refuses_ambiguous_markers_without_writes(self) -> None:
        status = "<!-- STATUS -->\nTask: Jump\n<!-- /STATUS -->\n"
        checkpoint = "<!-- CHECKPOINT -->\nNext: Play\n<!-- /CHECKPOINT -->\n"
        for layout in (
            "See `<!-- /CHECKPOINT -->` in the template.\n",
            "<!-- /CHECKPOINT -->\n",
            checkpoint + checkpoint,
            status + status + checkpoint,
            checkpoint + status,
            "<!-- STATUS -->\n" + checkpoint,
            "<!-- /STATUS -->\n" + checkpoint,
            "<!-- CHECKPOINT -->\n" + status + "<!-- /CHECKPOINT -->\n",
            "<!-- /CHECKPOINT -->\n<!-- CHECKPOINT -->\n",
            checkpoint + "<!-- /APPROVAL -->\n",
            checkpoint + "<!-- APPROVAL -->\n",
        ):
            with self.subTest(layout=layout), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                active = root / "production/session-state/active.md"
                active.parent.mkdir(parents=True)
                original = (layout + "History\n" * 10).encode()
                active.write_bytes(original)
                for dry_run in (True, False):
                    result = rotate_session_state(dry_run=dry_run, root=root)
                    self.assertEqual(result.returncode, 3, result.stdout)
                    self.assertIn("REFUSED:", result.stdout)
                    self.assertEqual(active.read_bytes(), original)
                    self.assertFalse((root / "production/session-logs").exists())

    def test_rotation_keeps_legacy_approval_card_between_notes(self) -> None:
        fields = (
            b"Scope: Jump\nAcceptance criteria:\n- Reach the ledge\nHandoff Class: Mixed\n"
            b"Verification Method: playtest\nPending decision: None\n"
        )
        for card in (
            b"Story: production/epics/jump.md\n" + fields,
            b"**Story Approval**: 2026-12-15\n" + fields,
            b"Approval extract: S-12\n" + fields,
            b"<!-- APPROVAL -->\nApproved S-12\n<!-- /APPROVAL -->\n",
            b"## Story Approval Extract\nStory: S-12\n### Acceptance criteria\n- Play\nPending decision: None\n",
        ):
            with self.subTest(card=card), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                active = root / "production/session-state/active.md"
                active.parent.mkdir(parents=True)
                header = b"<!-- CHECKPOINT -->\nNext: S-12\n<!-- /CHECKPOINT -->\n"
                active.write_bytes(header + b"Earlier note\n" * 8 + card + b"Later note\n" * 8)
                result = rotate_session_state(root=root)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(card, active.read_bytes())
                archive, = (root / "production/session-logs").glob("session-state-*.md")
                self.assertIn(b"Earlier note\n" * 8 + b"Later note\n" * 8, archive.read_bytes())
                self.assertNotIn(card, archive.read_bytes())

    def test_rotation_keeps_inline_approval_but_archives_following_narrative(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            active = root / "production/session-state/active.md"
            active.parent.mkdir(parents=True)
            header = b"<!-- CHECKPOINT -->\nNext: S-12\n<!-- /CHECKPOINT -->\nApproval extract: S-12\n"
            active.write_bytes(header + b"History\n" * 241)
            result = rotate_session_state(root=root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(active.read_bytes().startswith(header))
            self.assertNotIn(b"History", active.read_bytes())

    def test_rotation_preserves_active_state_when_archive_is_unwritable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            active = root / "production/session-state/active.md"
            active.parent.mkdir(parents=True)
            original = b"<!-- CHECKPOINT -->\nNext: Play\n<!-- /CHECKPOINT -->\n" + b"History\n" * 8
            active.write_bytes(original)
            (root / "production/session-logs").write_bytes(b"file in the way")
            result = rotate_session_state(root=root)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(active.read_bytes(), original)

    def test_migration_preserves_already_current_or_newer_schema(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "project.yaml"
            original = b"schema_version: 3\nengine:\n  version: 2.0.0\nproject:\n  version: 3.0.0"
            path.write_bytes(original)
            for migrate in (migrate_v2_config, migrate_v3_config):
                with self.subTest(migrate=migrate.__name__):
                    rc, out = migrate(root=root)
                    self.assertEqual(rc, 0, out)
                    self.assertEqual(path.read_bytes(), original)

    def test_migration_refuses_invalid_yaml_without_writing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "project.yaml"
            original = b"schema_version: 1\nframework:\n  version: 2.0.0\nengine:\n  version: '3.0.0\n"
            path.write_bytes(original)
            for migrate in (migrate_v2_config, migrate_v3_config):
                rc, out = migrate(root=root)
                self.assertNotEqual(rc, 0, out)
                self.assertEqual(path.read_bytes(), original)

    def test_migration_updates_only_direct_inline_framework_version(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "project.yaml"
            prefix = b'framework: {tools: {version: 3.0.0}, "version": "'
            suffix = b'", name: "AGS v3, demo"} # local\nengine: {version: 3.0.0}\ncreative: {}\n'
            path.write_bytes(b"schema_version: 2\n" + prefix + b"3.0.0" + suffix)
            rc, out = migrate_v3_config(root=root)
            self.assertEqual(rc, 0, out)
            self.assertEqual(path.read_bytes(), b"schema_version: 3\n" + prefix + __version__.encode() + suffix)

    def test_migrations_only_rewrite_schema_and_direct_framework_version(self) -> None:
        for migrate, source, target, old, new in (
            (migrate_v2_config, 1, 2, "2.0.0", "3.0.0"),
            (migrate_v3_config, 1, 3, "2.0.0", __version__),
            (migrate_v3_config, 2, 3, "3.0.0", __version__),
            (migrate_v3_config, 3, 3, __version__, __version__),
        ):
            with self.subTest(source=source, target=target), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                path = root / "project.yaml"
                prefix = "\ufeff# AGS v2 / AGS v3 migration notes\nengine:\n  version: 2.0.0\n"
                suffix = (
                    "  # schema\nframework: # editor\n    tools:\n        version: 2.0.0\n"
                    "    description: |\n        version: 3.0.0\n    version: '"
                )
                tail = (
                    "'  # pinned\n\nversion: 3.0.0\nproject:\n  name: AGS v2 demo\n  version: 2.0.0\n"
                    f'  schema_version: 1\n"framework: sandbox":\n  version: {old}\ngenres: []\ncreative: {{}}\n'
                )
                original = f'{prefix}schema_version: "{source}"{suffix}{old}{tail}'
                expected = f'{prefix}schema_version: "{target}"{suffix}{new}{tail}'
                path.write_bytes(original.encode())
                rc, preview = migrate(dry_run=True, root=root)
                self.assertEqual(rc, 0, preview)
                self.assertEqual(path.read_bytes(), original.encode())
                self.assertEqual(preview.split("\n", 1)[1], expected)
                for _ in range(2):
                    rc, out = migrate(root=root)
                    self.assertEqual(rc, 0, out)
                    self.assertEqual(path.read_bytes(), expected.encode())

    def test_migration_keeps_engine_version_without_framework_and_chains_v1_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "project.yaml"
            path.write_bytes(
                b"schema_version: 1  # legacy\r\nengine:\r\n  version: 3.0.0\r\n"
                b"platform: # store\r\n  cert_tier: steam\r\n  online: true\r\n"
                b"# genres: []\r\n# network:\r\n# cert_targets: []\r\n"
            )
            rc, out = migrate_v3_config(root=root)
            self.assertEqual(rc, 0, out)
            result = path.read_bytes()
            self.assertIn(b"schema_version: 3  # legacy\r\nengine:\r\n  version: 3.0.0\r\n", result)
            self.assertIn(b"platform: # store\r\n  cert_targets: [steam]\r\n", result)
            self.assertIn(b"\r\ngenres: []\r\n", result)
            self.assertIn(b"\r\nnetwork:\r\n  topology: dedicated-server\r\n", result)
            self.assertIn(b"\r\ncreative:\r\n", result)

    def test_migrate_v1_config_dry_run_migrate_and_finalize(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "production").mkdir(parents=True)
            (root / ".claude" / "docs").mkdir(parents=True)
            (root / "production" / "stage.txt").write_text("Systems Design\n", encoding="utf-8")
            (root / "production" / "review-mode.txt").write_text("none\n", encoding="utf-8")
            (root / ".claude" / "docs" / "technical-preferences.md").write_text(
                "## Engine & Language\n"
                "- **Engine**: Godot 4.3\n"
                "- **Language**: GDScript\n\n"
                "## Performance Budgets\n"
                "- **Target Framerate**: 60fps\n"
                "- **Frame Budget**: 16.67ms\n\n"
                "## Engine Specialists\n"
                "- **Language/Code Specialist**: godot-gdscript-specialist (gameplay scripts)\n",
                encoding="utf-8",
            )

            dry = migrate_v1_config(dry_run=True, root=root)
            self.assertEqual(dry.returncode, 0)
            self.assertIn("DRY RUN", dry.stdout)
            self.assertFalse((root / "project.yaml").exists())

            mig = migrate_v1_config(root=root)
            self.assertEqual(mig.returncode, 0)
            py_text = (root / "project.yaml").read_text(encoding="utf-8")
            self.assertIn('stage: "Systems Design"', py_text)
            self.assertIn("review_mode: solo", py_text)
            self.assertIn('name: "Godot"', py_text)
            self.assertIn('version: "4.3"', py_text)
            self.assertIn("target_framerate: 60", py_text)
            self.assertIn('code: "godot-gdscript-specialist"', py_text)
            self.assertTrue((root / "production" / "migration-report.md").is_file())

            # Second migrate refuses while legacy leftovers + migration-report exist
            second = migrate_v1_config(root=root)
            self.assertEqual(second.returncode, 3)

            # Finalize deletes stage.txt & review-mode.txt, preserves technical-preferences.md
            fin = migrate_v1_config(finalize=True, root=root)
            self.assertEqual(fin.returncode, 0)
            self.assertFalse((root / "production" / "stage.txt").exists())
            self.assertFalse((root / "production" / "review-mode.txt").exists())
            self.assertTrue((root / ".claude" / "docs" / "technical-preferences.md").exists())


class TestSmokeArtifactTruth(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / ".ags").mkdir()
        (self.root / ".ags" / "workflow-catalog.yaml").write_text(
            "phases:\n"
            "  qa:\n"
            "    steps:\n"
            "      - id: review\n"
            "        artifact:\n"
            "          glob: docs/architecture/architecture-review-*.md\n"
            "      - id: smoke\n"
            "        artifact:\n"
            "          glob: production/qa/smoke-*.md\n"
            "          evidence: smoke\n",
            encoding="utf-8",
        )
        (self.root / "project.yaml").write_text("engine:\n  name: Web\n", encoding="utf-8")

    def write(self, relative: str, text: str) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def status(self, step: str, phase: str = "qa") -> str:
        result = artifact_check(phase, self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        row = next(line for line in result.stdout.splitlines() if line.startswith(f"  STEP: {step} "))
        return row.split(" status=", 1)[1].split(maxsplit=1)[0]

    def smoke_report(self, *, commit: str = "", tree_hash: bool = True) -> str:
        identity = f"Commit: {commit}\n" if commit else ""
        tree = f"Tree hash: {compute_tree_hash(self.root)}\n" if tree_hash else ""
        return (
            "# Smoke run\nBuild ID: 42\n" + identity + "Platform: PC\nEnvironment: staging\n" + tree
            + "Mode: sprint\nRunner: node --test (see runner.log)\nAutomated tests: PASS 12/12\n"
            + "Batch 1: PASS\nBatch 2: PASS\nSave/load: PASS\n"
            + "Performance: 60 FPS in town (profiler)\nVerdict: PASS\n"
        )

    def test_explanatory_review_verdicts_remain_blocking_or_unassessed(self) -> None:
        self.write("docs/architecture/architecture-review-2026-12-15.md", "Verdict: FAIL because of an ADR cycle.\n")
        self.assertEqual(self.status("review"), "FAIL")
        self.write("docs/architecture/architecture-review-2026-12-15.md", "Verdict: NOT ASSESSED because inputs are missing.\n")
        self.assertEqual(self.status("review"), "NOT_ASSESSED")

    def test_smoke_status_first_table_failure_is_not_lost(self) -> None:
        table = (
            "| Status | Suite | Passed | Failed |\n|---|---|---|---|\n"
            "| FAIL | Save/load | 12 | 0 |"
        )
        for report_table in (table, "\n".join(line.strip("| ") for line in table.splitlines())):
            with self.subTest(report_table=report_table):
                self.write("production/qa/smoke-2026-12-15.md", self.smoke_report().replace("Automated tests: PASS 12/12", report_table))
                self.assertEqual(self.status("smoke"), "FAIL")

    def test_smoke_suite_table_identity_must_match_report_candidate(self) -> None:
        table = (
            "| Suite | Build ID | Environment | Passed | Failed |\n|---|---|---|---|---|\n"
            "| Unit | 41 | production | 12 | 0 |"
        )
        report = self.smoke_report().replace("Runner: node --test (see runner.log)", "Runner: NOT RUN\nCI Job: editor-tests #819 (build 42, see ci.log)")
        self.write("production/qa/smoke-2026-12-15.md", report.replace("Automated tests: PASS 12/12", table))
        self.assertEqual(self.status("smoke"), "NOT_ASSESSED")

    def test_commit_only_smoke_report_is_stale_when_worktree_is_dirty(self) -> None:
        git = shutil.which("git")
        if not git:
            self.skipTest("git is required for commit-bound smoke evidence")
        self.write(".gitignore", "production/\n")
        self.write("src/game.js", "exports.restore = value => value;\n")
        for args in (("init", "-q"), ("add", ".gitignore", "project.yaml", ".ags", "src")):
            result = subprocess.run([git, *args], cwd=self.root, capture_output=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        result = subprocess.run(
            [git, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "--quiet", "-m", "Fixture"],
            cwd=self.root, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        head = subprocess.check_output([git, "rev-parse", "HEAD"], cwd=self.root, text=True).strip()
        report = self.smoke_report(commit=head, tree_hash=False)
        self.write("production/qa/smoke-2026-12-15.md", report)
        self.assertEqual(self.status("smoke"), "PRESENT")
        self.write("src/game.js", "exports.restore = value => 0;\n")
        self.assertEqual(self.status("smoke"), "STALE")

    def test_commit_only_smoke_dirty_check_matches_tree_hash_exclusions(self) -> None:
        git = shutil.which("git")
        if not git:
            self.skipTest("git is required for commit-bound smoke evidence")
        self.write("src/game.js", "exports.restore = value => value;\n")
        self.write("Game.csproj", "<Project Sdk=\"Microsoft.NET.Sdk\"></Project>\n")
        for args in (("init", "-q"), ("add", "project.yaml", ".ags", "src", "Game.csproj")):
            result = subprocess.run([git, *args], cwd=self.root, capture_output=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        result = subprocess.run(
            [git, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "--quiet", "-m", "Fixture"],
            cwd=self.root, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        head = subprocess.check_output([git, "rev-parse", "HEAD"], cwd=self.root, text=True).strip()
        report = self.smoke_report(commit=head, tree_hash=False)

        # Untracked/modified tree-excluded files (even without .gitignore) keep commit-only smoke PRESENT.
        self.write("production/qa/smoke-2026-12-15.md", report)
        self.write(".ags/state/tmp-note.txt", "runtime state\n")
        self.write("docs/tech-debt-register.md", "# Tech Debt\n")
        self.write("src/__pycache__/game.cpython-312.pyc", "bytecode")
        self.write("build/output.bin", "build artifact")
        self.write("test-results/junit.xml", '<testsuite name="smoke" tests="1"/>\n')
        assets = json.dumps({
            "project": {"restore": {"projectPath": str((self.root / "Game.csproj").resolve())}},
            "targets": {},
            "libraries": {},
        })
        self.write("obj/project.assets.json", assets)
        (self.root / "bin" / "Debug" / "net8.0").mkdir(parents=True, exist_ok=True)
        (self.root / "bin" / "Debug" / "net8.0" / "Game.dll").write_bytes(b"MZ\x90\x00")
        self.assertEqual(self.status("smoke"), "PRESENT")

        # Non-JUnit XML, authored files near SDK outputs, and spaced source paths mark worktree STALE.
        for dirty_rel, content in (
            ("test-results/fixture.xml", "<config/>\n"),
            ("bin/authored.txt", "custom\n"),
            ("src/my scene.js", "exports.ok = true;\n"),
        ):
            with self.subTest(dirty_rel=dirty_rel):
                self.write(dirty_rel, content)
                self.assertEqual(self.status("smoke"), "STALE")
                (self.root / dirty_rel).unlink()
                self.assertEqual(self.status("smoke"), "PRESENT")

        # Renaming a verified source file into excluded production/ removes it from the tree -> STALE.
        mv = subprocess.run([git, "mv", "src/game.js", "production/moved.js"], cwd=self.root, capture_output=True, check=False)
        self.assertEqual(mv.returncode, 0, mv.stderr.decode(errors="replace"))
        self.assertEqual(self.status("smoke"), "STALE")

    def test_smoke_heading_reports_data_integrity_failure(self) -> None:
        report = self.smoke_report() + "\n## Batch 3 — Data integrity FAIL\nCloud sync erased local data.\n"
        self.write("production/qa/smoke-2026-12-15.md", report)
        self.assertEqual(self.status("smoke"), "FAIL")

    def test_smoke_observations_override_pass_in_both_catalog_phases(self) -> None:
        catalog = Path(__file__).resolve().parents[1] / "core" / "workflow-catalog.yaml"
        self.write(".ags/workflow-catalog.yaml", catalog.read_text(encoding="utf-8"))
        baseline = self.smoke_report()
        runner = "Runner: node --test (see runner.log)"
        unity = "Runner: timeout 900 Unity.exe -runTests"
        for report, expected in (
            (baseline, "PRESENT"),
            (baseline + "## Save/load FAILED (0/5 restored)\n", "FAIL"),
            (baseline.replace(runner, unity), "PRESENT"),
            (baseline.replace(runner, unity + " (TIMED OUT)"), "FAIL"),
            (baseline.replace(runner, "Runner: not installed"), "NOT_ASSESSED"),
            (baseline.replace("Performance: 60 FPS in town (profiler)", "Performance: TBD (60 FPS)"), "NOT_ASSESSED"),
            (baseline + "Batch 3: PENDING\n", "NOT_ASSESSED"),
        ):
            self.write("production/qa/smoke-2026-12-15.md", report)
            for phase in ("production", "polish"):
                with self.subTest(phase=phase, report=report):
                    self.assertEqual(self.status("smoke-check", phase), expected)

    def test_smoke_runner_failure_platform_pending_and_placeholder_performance(self) -> None:
        cases = (
            ("Runner: node --test (see runner.log)", "Runner: TIMEOUT", "FAIL"),
            ("Runner: node --test (see runner.log)", "Runner: CRASHED", "FAIL"),
            ("Automated tests: PASS 12/12", "Automated tests: 12 passed, runner crashed", "FAIL"),
            ("Mode: sprint", "Mode: sprint --platform pc\nPlatform checks: PENDING", "NOT_ASSESSED"),
            ("Performance: 60 FPS in town (profiler)", "Performance: 60 FPS (placeholder, no capture)", "NOT_ASSESSED"),
        )
        for old, replacement, expected in cases:
            with self.subTest(replacement=replacement):
                self.write(
                    "production/qa/smoke-2026-12-15.md",
                    self.smoke_report().replace(old, replacement),
                )
                self.assertEqual(self.status("smoke"), expected)
        report = self.smoke_report().replace("Mode: sprint", "Mode: sprint --platform pc")
        self.write("production/qa/smoke-2026-12-15.md", report)
        self.assertEqual(self.status("smoke"), "NOT_ASSESSED")
        self.write("production/qa/smoke-2026-12-15.md", report + "Platform checks: PASS 4/4\n")
        self.assertEqual(self.status("smoke"), "PRESENT")

    def test_zero_failed_test_count_does_not_create_failure(self) -> None:
        report = self.smoke_report().replace("Automated tests: PASS 12/12", "Automated tests: PASS 12/12\nFailed tests: 0")
        self.write("production/qa/smoke-2026-12-15.md", report)
        self.assertEqual(self.status("smoke"), "PRESENT")

    def test_cli_and_mcp_observe_identical_smoke_status(self) -> None:
        self.write("production/qa/smoke-2026-12-15.md", self.smoke_report() + "Platform checks: PENDING\n")
        cli = subprocess.run(
            [sys.executable, "-B", "-m", "ags", "check", "artifacts", "--phase", "qa", "--root", str(self.root)],
            cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, encoding="utf-8", check=False,
        )
        self.assertEqual(cli.returncode, 0, cli.stderr)
        failed, mcp_result = _call_tool(
            "ags_check",
            {"subcommand": "artifacts", "phase": "qa", "root": str(self.root)},
            default_root=self.root,
        )
        self.assertFalse(failed)
        self.assertEqual(mcp_result["stdout"], cli.stdout)
        with tempfile.TemporaryDirectory() as tmp:
            standalone = Path(tmp) / "cli.py"
            bundle_standalone_cli(standalone)
            bundled = subprocess.run(
                [sys.executable, "-I", "-B", str(standalone), "check", "artifacts", "--phase", "qa", "--root", str(self.root)],
                cwd=tmp, capture_output=True, text=True, encoding="utf-8", check=False,
            )
            self.assertEqual(bundled.returncode, cli.returncode, bundled.stderr)
            self.assertEqual(bundled.stdout, cli.stdout)


class TestEngineValidatorsAndReceipts(unittest.TestCase):
    """Test Godot, Unity, Unreal static validators and receipt.json generation."""

    def test_godot_legacy_syntax_and_broken_ext_resource(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text("engine:\n  name: Godot\n", encoding="utf-8")
            (root / "project.godot").write_text("config_version=5\n", encoding="utf-8")
            (root / "src").mkdir()
            (root / "src" / "bad.gd").write_text(
                "extends Node\n"
                "export var hp = 10\n"
                "onready var label = $Label\n"
                "func _ready():\n"
                "    var s = preload('res://x.tscn').instance()\n"
                "    connect(\"pressed\", self, \"_on_press\")\n"
                "    yield(get_tree(), \"idle_frame\")\n",
                encoding="utf-8",
            )
            (root / "src" / "main.tscn").write_text(
                '[gd_scene format=3]\n[ext_resource type="Script" path="res://src/missing.gd" id="1"]\n',
                encoding="utf-8",
            )

            with mock.patch("ags.checks.shutil.which", return_value=None):
                receipt = verify_project(root=root, write_receipt=True)

            self.assertEqual(receipt["engine"], "godot")
            self.assertEqual(receipt["verdict"], "FAIL")
            checks = {c["name"]: c for c in receipt["checks"]}
            self.assertEqual(checks["godot_gdscript_syntax"]["status"], "FAIL")
            errs = "\n".join(checks["godot_gdscript_syntax"]["errors"])
            for needle in ("yield()", "export var", "onready var", ".instance()", "connect()"):
                self.assertIn(needle, errs)
            self.assertEqual(checks["godot_ext_resource_paths"]["status"], "FAIL")
            self.assertIn("res://src/missing.gd", "\n".join(checks["godot_ext_resource_paths"]["errors"]))

            receipt_file = root / ".ags" / "state" / "receipt.json"
            self.assertTrue(receipt_file.is_file())
            loaded = json.loads(receipt_file.read_text(encoding="utf-8"))
            self.assertEqual(loaded["tree_hash"], compute_tree_hash(root))

    def test_unity_meta_pairs_and_update_antipatterns(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text("engine:\n  name: Unity\n", encoding="utf-8")
            assets = root / "Assets"
            scripts = assets / "Scripts"
            scripts.mkdir(parents=True)
            # Missing directory .meta for Scripts, missing file .meta for Player.cs, orphaned Ghost.cs.meta
            (scripts / "Player.cs").write_text(
                "public class Player {\n"
                "  void Update() {\n"
                "    var rb = GetComponent<Rigidbody>();\n"
                "    var mgr = FindObjectOfType<GameManager>();\n"
                "  }\n"
                "}\n",
                encoding="utf-8",
            )
            (scripts / "Ghost.cs.meta").write_text("guid: 123\n", encoding="utf-8")

            with mock.patch("ags.checks.shutil.which", return_value=None):
                receipt = verify_project(root=root, write_receipt=True)

            self.assertEqual(receipt["engine"], "unity")
            self.assertEqual(receipt["verdict"], "FAIL")
            checks = {c["name"]: c for c in receipt["checks"]}
            self.assertEqual(checks["unity_meta_pairs"]["status"], "FAIL")
            meta_err_txt = "\n".join(checks["unity_meta_pairs"]["errors"])
            meta_warn_txt = "\n".join(checks["unity_meta_pairs"]["warnings"])
            self.assertIn("orphaned .meta file Assets/Scripts/Ghost.cs.meta", meta_err_txt)
            self.assertIn("missing .meta for directory Assets/Scripts", meta_warn_txt)
            self.assertIn("missing .meta for file Assets/Scripts/Player.cs", meta_warn_txt)
            self.assertEqual(checks["unity_update_antipatterns"]["status"], "WARN")
            self.assertEqual(len(checks["unity_update_antipatterns"]["warnings"]), 2)

            # Removing orphaned .meta allows CLI-created C# scripts to PASS with WARN before Unity Editor import
            (scripts / "Ghost.cs.meta").unlink()
            with mock.patch("ags.checks.shutil.which", return_value=None):
                clean_receipt = verify_project(root=root, write_receipt=True)
            self.assertEqual(clean_receipt["verdict"], "PASS")
            clean_checks = {c["name"]: c for c in clean_receipt["checks"]}
            self.assertEqual(clean_checks["unity_meta_pairs"]["status"], "WARN")

    def test_unreal_generated_h_order_pass_and_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text("engine:\n  name: Unreal\n", encoding="utf-8")
            src = root / "Source" / "MyGame"
            src.mkdir(parents=True)
            bad_h = src / "Hero.h"
            bad_h.write_text(
                "#pragma once\n"
                '#include "CoreMinimal.h"\n'
                '#include "Hero.generated.h"\n'
                '#include "OtherHeader.h"\n'
                "UCLASS()\n"
                "class AHero : public AActor {};\n",
                encoding="utf-8",
            )

            fail_receipt = verify_project(root=root, write_receipt=True)
            self.assertEqual(fail_receipt["verdict"], "FAIL")
            self.assertIn(".generated.h must be the last #include", "\n".join(fail_receipt["errors"]))

            # Fix include order and verify PASS receipt + stable tree hash.
            bad_h.write_text(
                "#pragma once\n"
                '#include "CoreMinimal.h"\n'
                '#include "OtherHeader.h"\n'
                '#include "Hero.generated.h"\n'
                "UCLASS()\n"
                "class AHero : public AActor {};\n",
                encoding="utf-8",
            )
            pass_receipt = verify_project(root=root, write_receipt=True)
            self.assertEqual(pass_receipt["verdict"], "PASS")
            self.assertEqual(pass_receipt["errors"], [])
            # Tree hash excludes .ags/state/receipt.json itself
            self.assertEqual(pass_receipt["tree_hash"], compute_tree_hash(root))

    def test_v3_genre_scoped_gdd_extensions_and_placeholder_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text(
                "schema_version: 2\ngenres: [fighting]\n",
                encoding="utf-8",
            )
            # Mount fighting cartridge into .ags/genres/
            gdir = root / ".ags" / "genres"
            gdir.mkdir(parents=True)
            src_cart = Path(__file__).resolve().parents[1] / "core" / "genres" / "fighting.md"
            (gdir / "fighting.md").write_text(src_cart.read_text(encoding="utf-8"), encoding="utf-8")

            gdd_dir = root / "design" / "gdd"
            gdd_dir.mkdir(parents=True)
            (gdd_dir / "combat.md").write_text(
                "---\nsystem_type: combat\n---\n## Overview\n[To be designed]\n",
                encoding="utf-8",
            )
            (gdd_dir / "hud.md").write_text(
                "---\nsystem_type: ui\n---\n## Overview\nClean HUD.\n",
                encoding="utf-8",
            )

            res = gdd_structure_check(root=root)
            self.assertEqual(res.returncode, 0)
            self.assertIn("combat.md GENRE_EXT_ABSENT (combat):", res.stdout)
            self.assertIn("combat.md PLACEHOLDER:", res.stdout)
            self.assertNotIn("hud.md GENRE_EXT_ABSENT (combat):", res.stdout)

            # Workflow tier & Summary checks when rigor=indie (standard workflow)
            (root / "project.yaml").write_text(
                "schema_version: 2\ngenres: [fighting]\nmodes:\n  rigor: indie\n",
                encoding="utf-8",
            )
            res_tier = gdd_structure_check(target=gdd_dir)
            self.assertIn("combat.md SUMMARY_ABSENT:", res_tier.stdout)
            self.assertIn("combat.md TIER_MISSING (standard):", res_tier.stdout)

    def test_v3_tier1_max_validators_godot_unity_unreal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # 1) Godot .gdshader missing shader_type + C# Node missing partial
            gd_root = Path(tmp) / "gd"
            (gd_root / "src").mkdir(parents=True)
            (gd_root / "project.yaml").write_text("engine:\n  name: Godot\n", encoding="utf-8")
            (gd_root / "src" / "bad.gdshader").write_text("void fragment() {}\n", encoding="utf-8")
            (gd_root / "src" / "Hero.cs").write_text("using Godot;\npublic class Hero : CharacterBody3D {}\n", encoding="utf-8")
            with mock.patch("ags.checks.shutil.which", return_value=None):
                gd_rec = verify_project(root=gd_root, write_receipt=False)
            self.assertEqual(gd_rec["verdict"], "FAIL")
            gd_errs = "\n".join(gd_rec["errors"])
            self.assertIn("shader_type", gd_errs)
            self.assertIn("partial", gd_errs)

            # 2) Unity duplicate .meta GUID + .asmdef cycle + legacy rb.velocity warning
            un_root = Path(tmp) / "un"
            scripts = un_root / "Assets" / "Scripts"
            scripts.mkdir(parents=True)
            (un_root / "project.yaml").write_text("engine:\n  name: Unity\n  version: '6000.3'\n", encoding="utf-8")
            (un_root / "Assets" / "Scripts.meta").write_text("guid: aaaa\n", encoding="utf-8")
            (scripts / "A.cs").write_text("using UnityEngine;\npublic class A : MonoBehaviour { void F(Rigidbody rb){ rb.velocity = Vector3.zero; } }\n", encoding="utf-8")
            (scripts / "A.cs.meta").write_text("guid: 0123456789abcdef0123456789abcdef\n", encoding="utf-8")
            (scripts / "B.cs").write_text("using UnityEngine;\npublic class B : MonoBehaviour {}\n", encoding="utf-8")
            (scripts / "B.cs.meta").write_text("guid: 0123456789abcdef0123456789abcdef\n", encoding="utf-8")
            (scripts / "ModA.asmdef").write_text('{"name": "ModA", "references": ["ModB"]}', encoding="utf-8")
            (scripts / "ModA.asmdef.meta").write_text("guid: 11111111111111111111111111111111\n", encoding="utf-8")
            (scripts / "ModB.asmdef").write_text('{"name": "ModB", "references": ["ModA"]}', encoding="utf-8")
            (scripts / "ModB.asmdef.meta").write_text("guid: 22222222222222222222222222222222\n", encoding="utf-8")
            with mock.patch("ags.checks.shutil.which", return_value=None):
                un_rec = verify_project(root=un_root, write_receipt=False)
            self.assertEqual(un_rec["verdict"], "FAIL")
            un_errs = "\n".join(un_rec["errors"])
            self.assertIn("0123456789abcdef0123456789abcdef", un_errs)
            self.assertIn("ModA", un_errs)
            self.assertIn("linearVelocity", "\n".join(un_rec["warnings"]))
            (scripts / "InputLegacy.cs").write_text(
                "using UnityEngine;\npublic class InputLegacy : MonoBehaviour { void Update(){ if (Input.GetKeyDown(KeyCode.Space)) {} } }\n",
                encoding="utf-8",
            )
            (scripts / "InputLegacy.cs.meta").write_text("guid: 33333333333333333333333333333333\n", encoding="utf-8")
            with mock.patch("ags.checks.shutil.which", return_value=None):
                un_rec2 = verify_project(root=un_root, write_receipt=False)
            self.assertIn("InputAction", "\n".join(un_rec2["warnings"]))

            # 3) Unreal UPROPERTY(Replicated) missing GetLifetimeReplicatedProps (FAIL) + raw UObject* GC warning
            ue_root = Path(tmp) / "ue"
            (ue_root / "Source" / "Game").mkdir(parents=True)
            (ue_root / "project.yaml").write_text("engine:\n  name: Unreal\n", encoding="utf-8")
            (ue_root / "Source" / "Game" / "PawnX.h").write_text(
                '#pragma once\n#include "CoreMinimal.h"\n#include "PawnX.generated.h"\n'
                "UCLASS()\nclass APawnX : public AActor {\n  GENERATED_BODY()\n"
                "  UPROPERTY(Replicated)\n  int32 Ammo;\n"
                "  UObject* RawTarget;\n};\n",
                encoding="utf-8",
            )
            ue_rec = verify_project(root=ue_root, write_receipt=False)
            self.assertEqual(ue_rec["verdict"], "FAIL")
            self.assertIn("GetLifetimeReplicatedProps", "\n".join(ue_rec["errors"]))
            self.assertIn("TObjectPtr", "\n".join(ue_rec["warnings"]))

    def test_v3_tier2_validators_web_bevy_lua_gml_custom_ugc(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # Bevy conflicting Query & deprecated spawn_bundle
            bv = Path(tmp) / "bevy"
            (bv / "src").mkdir(parents=True)
            (bv / "project.yaml").write_text("engine:\n  name: Bevy\n", encoding="utf-8")
            (bv / "src" / "lib.rs").write_text(
                "fn bad_sys(q1: Query<&mut Health>, q2: Query<&Health>) {\n  cmd.spawn_bundle(());\n}\n",
                encoding="utf-8",
            )
            with mock.patch("ags.checks.shutil.which", return_value=None):
                bv_rec = verify_project(root=bv, write_receipt=False)
            self.assertEqual(bv_rec["verdict"], "FAIL")
            self.assertIn("spawn_bundle", "\n".join(bv_rec["errors"]))
            self.assertIn("Without<T>", "\n".join(bv_rec["errors"]))

            # Bevy target/ build cache excluded from tree_hash and universal_syntax
            bv_ok = Path(tmp) / "bevy_ok"
            (bv_ok / "src").mkdir(parents=True)
            (bv_ok / "project.yaml").write_text("engine:\n  name: Bevy\n", encoding="utf-8")
            (bv_ok / "src" / "main.rs").write_text("fn main() {}\n", encoding="utf-8")
            h_clean = compute_tree_hash(bv_ok)
            (bv_ok / "target" / "debug").mkdir(parents=True)
            (bv_ok / "target" / "debug" / "fingerprint.json").write_text("{corrupt_cache", encoding="utf-8")
            self.assertEqual(h_clean, compute_tree_hash(bv_ok))
            self.assertEqual(verify_project(root=bv_ok, write_receipt=False, fast=True)["verdict"], "PASS")

            # Custom SDL3 project using SDL2 SDL_WINDOW_SHOWN + custom_cmake_build compiler check
            cu = Path(tmp) / "custom"
            (cu / "src").mkdir(parents=True)
            (cu / "project.yaml").write_text("engine:\n  name: Custom\n", encoding="utf-8")
            (cu / "CMakeLists.txt").write_text("find_package(SDL3 REQUIRED)\n", encoding="utf-8")
            (cu / "src" / "main.cpp").write_text("int main(){ return SDL_WINDOW_SHOWN; }\n", encoding="utf-8")
            with mock.patch("ags.checks.shutil.which", return_value=None):
                cu_rec = verify_project(root=cu, write_receipt=False)
            self.assertEqual(cu_rec["verdict"], "FAIL")
            self.assertIn("SDL_EVENT_QUIT", "\n".join(cu_rec["errors"]))
            self.assertIn("custom_cmake_build", [c["name"] for c in cu_rec["checks"]])

            # Roblox OnServerEvent without typeof() validation
            rb = Path(tmp) / "roblox"
            (rb / "src").mkdir(parents=True)
            (rb / "project.yaml").write_text("engine:\n  name: Roblox\n", encoding="utf-8")
            (rb / "src" / "shop.server.luau").write_text(
                "BuyRemote.OnServerEvent:Connect(function(player, price)\n  player.Gold -= price\nend)\n",
                encoding="utf-8",
            )
            rb_rec = verify_project(root=rb, write_receipt=False)
            self.assertEqual(rb_rec["verdict"], "FAIL")
            self.assertIn("OnServerEvent", "\n".join(rb_rec["errors"]))

            # Web rAF unclamped delta + JSONC tsconfig.json with comments & trailing comma
            wb = Path(tmp) / "web"
            (wb / "src").mkdir(parents=True)
            (wb / "project.yaml").write_text("engine:\n  name: Web\n", encoding="utf-8")
            (wb / "tsconfig.json").write_text(
                '{\n  /* Vite bundler mode */\n  "compilerOptions": {\n    "strict": true,\n  }\n}\n',
                encoding="utf-8",
            )
            (wb / "src" / "loop.ts").write_text("requestAnimationFrame(step);\n", encoding="utf-8")
            with mock.patch("ags.checks.shutil.which", return_value=None):
                wb_rec = verify_project(root=wb, write_receipt=False)
            self.assertEqual(wb_rec["verdict"], "PASS")
            self.assertIn("spiral-of-death", "\n".join(wb_rec["warnings"]))

            gm = Path(tmp) / "gm"
            (gm / "scripts").mkdir(parents=True)
            (gm / "project.yaml").write_text("engine:\n  name: GameMaker\n", encoding="utf-8")
            (gm / "Game.yyp").write_text('{"resources": [{"id": "a",},],}\n', encoding="utf-8")
            (gm / "scripts" / "init.gml").write_text("list = ds_list_create();\n", encoding="utf-8")
            gm_rec = verify_project(root=gm, write_receipt=False)
            self.assertEqual(gm_rec["verdict"], "PASS")
            self.assertIn("ds_list_destroy", "\n".join(gm_rec["warnings"]))

            uf = Path(tmp) / "uefn"
            (uf / "Content").mkdir(parents=True)
            (uf / "project.yaml").write_text("engine:\n  name: UEFN\n", encoding="utf-8")
            (uf / "Content" / "game_device.verse").write_text("First := Players[0]\n", encoding="utf-8")
            uf_rec = verify_project(root=uf, write_receipt=False)
            self.assertIn("<decides>", "\n".join(uf_rec["warnings"]))
            from ags.doctor import run_doctor
            uf_doc = run_doctor(uf)
            self.assertIn("uefn", uf_doc["checks"][3]["available"])

    def test_v3_studio_checks_lfs_save_l10n_assets_compliance_and_migrate_v2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text(
                "schema_version: 1\n"
                "engine:\n  name: Godot\n"
                "platform:\n  cert_tier: steam\n  online: true\n",
                encoding="utf-8",
            )

            # 1) migrate-v2
            rc, out = migrate_v2_config(dry_run=False, root=root)
            self.assertEqual(rc, 0)
            migrated = (root / "project.yaml").read_text(encoding="utf-8")
            self.assertIn("schema_version: 2", migrated)
            self.assertIn("cert_targets: [steam]", migrated)
            self.assertIn("topology: dedicated-server", migrated)

            # 2) save-compat gap v1 -> v3 fails, adding migrate_v2_to_v3 passes
            saves = root / "tests" / "fixtures" / "saves"
            saves.mkdir(parents=True)
            (saves / "v1.json").write_text('{"save_version": 1}', encoding="utf-8")
            (saves / "v3.json").write_text('{"save_version": 3}', encoding="utf-8")
            (root / "src").mkdir(exist_ok=True)
            (root / "src" / "save.gd").write_text("func migrate_v1_to_v2(d): return d\n", encoding="utf-8")
            rc, out = run_check_save_compat(root=root)
            self.assertEqual(rc, 1)
            self.assertIn("v2 -> v3", out)
            (root / "src" / "save.gd").write_text(
                "func migrate_v1_to_v2(d): return d\nfunc migrate_v2_to_v3(d): return d\n",
                encoding="utf-8",
            )
            rc, out = run_check_save_compat(root=root)
            self.assertEqual(rc, 0, out)

            # 3) l10n placeholder mismatch & string-freeze breach
            loc = root / "locales"
            loc.mkdir()
            (loc / "en.json").write_text('{"greet": "Hello {name}", "hp": "HP {val}"}', encoding="utf-8")
            (loc / "ja.json").write_text('{"greet": "こんにちは {wrong_var}"}', encoding="utf-8")
            freeze = root / ".ags" / "state" / "string-freeze.sha256"
            freeze.parent.mkdir(parents=True, exist_ok=True)
            freeze.write_text("deadbeef\n", encoding="utf-8")
            rc, out = run_check_l10n(root=root)
            self.assertEqual(rc, 1)
            self.assertIn("L10N_MISSING", out)
            self.assertIn("L10N_PLACEHOLDER", out)
            self.assertIn("L10N_FREEZE_BREACH", out)

            # 4) assets invalid provenance & naming warning
            aman = root / "design" / "assets" / "asset-manifest.md"
            aman.parent.mkdir(parents=True)
            aman.write_text(
                "| Asset | Provenance |\n|---|---|\n| hero | unknown-ai |\n",
                encoding="utf-8",
            )
            (root / "assets").mkdir(exist_ok=True)
            (root / "assets" / "BadHero.png").write_bytes(b"png")
            rc, out = run_check_assets(root=root)
            self.assertEqual(rc, 1)
            self.assertIn("ASSET_PROVENANCE", out)
            self.assertIn("ASSET_NAMING", out)

            # 5) compliance gacha missing odds fails, adding odds passes
            gdd = root / "design" / "gdd" / "shop.md"
            gdd.parent.mkdir(parents=True, exist_ok=True)
            gdd.write_text("# Banner Pull\nPlayers spend gems on gacha banner pulls.\n", encoding="utf-8")
            rc, out = run_check_compliance(root=root)
            self.assertEqual(rc, 1)
            self.assertIn("COMPLIANCE_ODDS", out)
            gdd.write_text("# Banner Pull\nGacha drop rate and probability table disclosed.\n", encoding="utf-8")
            rc, out = run_check_compliance(root=root)
            self.assertEqual(rc, 0, out)

            # 6) lfs >5MB blocker
            (root / "assets" / "huge.fbx").write_bytes(b"\x00" * (5 * 1024 * 1024 + 32))
            rc, out = run_check_lfs(root=root)
            self.assertEqual(rc, 1)
            self.assertIn("LFS_BLOCKER", out)

    def test_lfs_check_inside_temp_or_target_ancestor_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            nested_root = Path(tmp) / "Temp" / "Saved" / "target" / "game_repo"
            (nested_root / "assets").mkdir(parents=True)
            (nested_root / "project.yaml").write_text("schema_version: 2\nengine:\n  name: Godot\n", encoding="utf-8")
            # Internal Temp/ build cache inside repo must still be skipped
            (nested_root / "Temp").mkdir()
            (nested_root / "Temp" / "ignored_cache.fbx").write_bytes(b"\x00" * (5 * 1024 * 1024 + 32))
            # Real tracked asset inside repo under ancestor Temp/Saved/target must NOT be skipped
            (nested_root / "assets" / "boss.fbx").write_bytes(b"\x00" * (5 * 1024 * 1024 + 32))
            rc, out = run_check_lfs(root=nested_root)
            self.assertEqual(rc, 1, out)
            self.assertIn("assets/boss.fbx", out)
            self.assertNotIn("ignored_cache.fbx", out)

    def test_v4_creativity_migrate_v3_unreal_assets_and_lfs_heavy_formats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 1) migrate-v3 chains v1 -> v3 idempotently with commented dimension
            (root / "project.yaml").write_text(
                "schema_version: 1\nframework:\n  version: 2.0.0\nproject:\n  stage: Production\nengine:\n  name: Unreal\nmodes:\n  rigor: full\n",
                encoding="utf-8",
            )
            rc, preview = migrate_v3_config(dry_run=True, root=root)
            self.assertEqual(rc, 0)
            self.assertIn("schema_version: 3", preview)
            self.assertIn('# dimension: "2d"', preview)
            rc, _ = migrate_v3_config(dry_run=False, root=root)
            self.assertEqual(rc, 0)
            migrated_once = (root / "project.yaml").read_text(encoding="utf-8")
            rc, _ = migrate_v3_config(dry_run=False, root=root)
            self.assertEqual(rc, 0)
            self.assertEqual((root / "project.yaml").read_text(encoding="utf-8"), migrated_once)

            # 2) Unreal Content/ naming + .uasset/.umap + skips Developers/raw
            (root / "Content" / "Meshes").mkdir(parents=True)
            (root / "Content" / "Textures").mkdir(parents=True)
            (root / "Content" / "UI").mkdir(parents=True)
            (root / "Content" / "Developers").mkdir(parents=True)
            (root / "Content" / "Meshes" / "SM_Prop_Crate_01.glb").write_bytes(b"glb")
            (root / "Content" / "Textures" / "T_Hero_D.png").write_bytes(b"png")
            (root / "Content" / "UI" / "WBP_MainMenu.uasset").write_bytes(b"ua")
            (root / "Content" / "Developers" / "ScratchBad.uasset").write_bytes(b"ua")
            rc, out = run_check_assets(root=root)
            self.assertEqual(rc, 0, out)
            self.assertIn("media_checked=3", out)
            self.assertNotIn("ASSET_NAMING", out)
            (root / "Content" / "UI" / "BadWidget.uasset").write_bytes(b"ua")
            _, out_bad = run_check_assets(root=root)
            self.assertIn("ASSET_NAMING", out_bad)
            self.assertIn("BadWidget.uasset", out_bad)

            # 3) LFS catches .hdr/.exr/.ktx2 when LFS is configured
            (root / ".gitattributes").write_text("*.png filter=lfs diff=lfs merge=lfs -text\n", encoding="utf-8")
            (root / "Content" / "Textures" / "T_Sky_01.hdr").write_bytes(b"hdr")
            (root / "Content" / "Textures" / "T_Light_01.exr").write_bytes(b"exr")
            (root / "Content" / "Textures" / "T_Albedo_01.ktx2").write_bytes(b"ktx2")
            rc_lfs, out_lfs = run_check_lfs(root=root)
            self.assertEqual(rc_lfs, 1)
            for ext in (".hdr", ".exr", ".ktx2"):
                self.assertIn(ext, out_lfs)

            # 4) Creativity check: stateful .tscn ColorRect, scoped fonts, hitstop deadlock, gamepad focus, allow-placeholder
            (root / "project.yaml").write_text(
                "schema_version: 3\nproject:\n  stage: Production\nengine:\n  name: Godot\nmodes:\n  rigor: full\n",
                encoding="utf-8",
            )
            (root / "src").mkdir()
            (root / "src" / "postfx.tscn").write_text(
                '[gd_scene format=3]\n'
                '[sub_resource type="ShaderMaterial" id="ShaderMaterial_1"]\n'
                '[node name="PostFX" type="CanvasLayer"]\n'
                '[node name="Vignette" type="ColorRect" parent="."]\n'
                'material = SubResource("ShaderMaterial_1")\n',
                encoding="utf-8",
            )
            (root / "src" / "InteractionController.cs").write_text(
                "public class InteractionController { public void Interpolate() {} }\n",
                encoding="utf-8",
            )
            (root / "src" / "ext_shader.tscn").write_text(
                '[gd_scene format=3]\n'
                '[ext_resource type="ShaderMaterial" path="res://shaders/hit.tres" id="2_abc"]\n'
                '[node name="Hero" type="CharacterBody2D"]\n'
                '[node name="HeroBody" type="ColorRect" parent="."]\n'
                'material = ExtResource("2_abc")\n',
                encoding="utf-8",
            )
            (root / "src" / "safe_comment.gd").write_text(
                "extends Node\nfunc ok():\n\t# Avoid Engine.time_scale = 0.0 here\n\t# Never use SystemFont Arial or LegacyRuntime.ttf\n\tawait get_tree().create_timer(0.1).timeout\n",
                encoding="utf-8",
            )
            (root / "src" / "safe_hitstop_restore.gd").write_text(
                "extends Node\nfunc parry():\n\tEngine.time_scale = 0.0\n\tawait get_tree().create_timer(0.05, true, false, true).timeout\n\tEngine.time_scale = 1.0\n\tawait get_tree().create_timer(0.2).timeout\n",
                encoding="utf-8",
            )
            (root / "src" / "SafeHitstopRestore.cs").write_text(
                "class C { IEnumerator Parry() { Time.timeScale = 0f; yield return new WaitForSecondsRealtime(0.05f); Time.timeScale = 1f; yield return new WaitForSeconds(0.2f); } }\n",
                encoding="utf-8",
            )
            rc_ok, out_ok = run_check_creativity(root=root)
            self.assertEqual(rc_ok, 0, out_ok)

            (root / "src" / "hero.tscn").write_text(
                '[gd_scene format=3]\n'
                '[node name="Hero" type="CharacterBody2D"]\n'
                '[node name="BodyRect" type="ColorRect" parent="."]\n',
                encoding="utf-8",
            )
            (root / "src" / "hitstop.gd").write_text(
                "extends Node\nfunc freeze():\n\tEngine.time_scale = 0.0\n\tawait get_tree().create_timer(0.05).timeout\n",
                encoding="utf-8",
            )
            (root / "src" / "sameline_hitstop.gd").write_text(
                "extends Node\nfunc freeze(): Engine.time_scale = 0.0; await get_tree().create_timer(0.05).timeout\n",
                encoding="utf-8",
            )
            (root / "src" / "deadlock_before_restore.gd").write_text(
                "extends Node\nfunc freeze():\n\tEngine.time_scale = 0.0\n\tawait get_tree().create_timer(0.05).timeout; Engine.time_scale = 1.0\n",
                encoding="utf-8",
            )
            (root / "src" / "main_menu.gd").write_text("extends Control\nfunc _ready():\n\tpass\n", encoding="utf-8")
            (root / "src" / "unity_hud.cs").write_text(
                'var font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");\n', encoding="utf-8"
            )
            (root / "src" / "hud.css").write_text('body { font-family: "Comic Sans"; }\n', encoding="utf-8")
            rc_fail, out_fail = run_check_creativity(root=root)
            self.assertEqual(rc_fail, 1)
            self.assertIn("BodyRect", out_fail)
            self.assertIn("hitstop deadlock", out_fail)
            self.assertIn("sameline_hitstop.gd", out_fail)
            self.assertIn("deadlock_before_restore.gd", out_fail)
            self.assertIn("gamepad focus", out_fail)
            self.assertIn("LegacyRuntime.ttf", out_fail)
            self.assertIn("Comic Sans", out_fail)

    def test_v4_tscn_ui_token_boundaries_nested_create_timer_and_migrate_v3_creative(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text(
                "schema_version: 3\nproject:\n  stage: Production\nengine:\n  name: Godot\nmodes:\n  rigor: full\n",
                encoding="utf-8",
            )
            (root / "src").mkdir()

            # 1) Legitimate UI / post-process / fade / dim ColorRect names must NOT be flagged
            (root / "src" / "ui_exempt.tscn").write_text(
                '[gd_scene format=3]\n'
                '[node name="World" type="Node2D"]\n'
                '[node name="HUD" type="Node2D" parent="."]\n'
                '[node name="Bar" type="ColorRect" parent="HUD"]\n'
                '[node name="UI" type="Node2D" parent="."]\n'
                '[node name="Bg" type="ColorRect" parent="UI"]\n'
                '[node name="UIOverlay" type="ColorRect" parent="."]\n'
                '[node name="PostProcess" type="ColorRect" parent="."]\n'
                '[node name="ScreenFade" type="ColorRect" parent="."]\n'
                '[node name="DimBackdrop" type="ColorRect" parent="."]\n'
                '[node name="CombatHUD" type="ColorRect" parent="."]\n'
                '[node name="ui_layer" type="Node2D" parent="."]\n'
                '[node name="Shade" type="ColorRect" parent="ui_layer"]\n',
                encoding="utf-8",
            )

            # 2) Nested-paren create_timer with ignore_time_scale=true (positional arg[3] or kwarg) must NOT false-positive
            (root / "src" / "nested_safe_hitstop.gd").write_text(
                "extends Node\n"
                "func parry(dur: float):\n"
                "\tEngine.time_scale = 0.0\n"
                "\tawait get_tree().create_timer(max(0.05, dur), true, false, true).timeout\n"
                "\tEngine.time_scale = 1.0\n"
                "func parry_kw(dur: float):\n"
                "\tEngine.time_scale = 0.0\n"
                "\tawait get_tree().create_timer(clamp(dur, 0.01, 0.2), ignore_time_scale=true).timeout\n"
                "\tEngine.time_scale = 1.0\n",
                encoding="utf-8",
            )

            rc_ok, out_ok = run_check_creativity(root=root)
            self.assertEqual(rc_ok, 0, out_ok)

            # 3) Gameplay nodes containing `ui`/`hud`/`dim` substrings (Druid, Squid, Ruins, Dimension) MUST be flagged
            (root / "src" / "druid_ruins.tscn").write_text(
                '[gd_scene format=3]\n'
                '[node name="Ruins" type="Node2D"]\n'
                '[node name="Druid" type="CharacterBody2D" parent="."]\n'
                '[node name="DruidBody" type="ColorRect" parent="Druid"]\n'
                '[node name="Squid" type="CharacterBody2D" parent="."]\n'
                '[node name="SquidBody" type="ColorRect" parent="Squid"]\n'
                '[node name="RuinsWall" type="ColorRect" parent="."]\n'
                '[node name="DimensionGate" type="ColorRect" parent="."]\n',
                encoding="utf-8",
            )

            # 4) Nested-paren create_timer WITHOUT 4th arg=true MUST still be flagged (even with >=4 commas total)
            (root / "src" / "nested_bad_hitstop.gd").write_text(
                "extends Node\n"
                "func freeze(dur: float):\n"
                "\tEngine.time_scale = 0.0\n"
                "\tawait get_tree().create_timer(max(0.05, min(0.1, dur)), true, false).timeout\n",
                encoding="utf-8",
            )
            (root / "src" / "nested_false_hitstop.gd").write_text(
                "extends Node\n"
                "func freeze(dur: float):\n"
                "\tEngine.time_scale = 0.0\n"
                "\tawait get_tree().create_timer(max(0.05, dur), true, false, false).timeout\n",
                encoding="utf-8",
            )

            rc_fail, out_fail = run_check_creativity(root=root)
            self.assertEqual(rc_fail, 1)
            for expected in ("DruidBody", "SquidBody", "RuinsWall", "DimensionGate", "nested_bad_hitstop.gd", "nested_false_hitstop.gd"):
                self.assertIn(expected, out_fail)
            self.assertNotIn("nested_safe_hitstop.gd", out_fail)
            self.assertNotIn("ui_exempt.tscn", out_fail)

            # 5) migrate_v3_config does not append a duplicate `creative:` block for `creative: # comment` or `creative: {}`
            for raw_creative in (
                "schema_version: 2\nengine:\n  name: Godot\ncreative: # custom comment\n  dimension: \"3d\"\n",
                "schema_version: 2\nengine:\n  name: Godot\ncreative: {}\n",
            ):
                (root / "project.yaml").write_text(raw_creative, encoding="utf-8")
                rc_m, _ = migrate_v3_config(dry_run=False, root=root)
                self.assertEqual(rc_m, 0)
                migrated = (root / "project.yaml").read_text(encoding="utf-8")
                self.assertEqual(
                    len([ln for ln in migrated.splitlines() if ln.startswith("creative")]),
                    1,
                    f"Duplicate creative block found:\n{migrated}",
                )

            # Commented-out `# creative:` still receives a real `creative:` section
            (root / "project.yaml").write_text(
                "schema_version: 2\nengine:\n  name: Godot\n# creative:\n",
                encoding="utf-8",
            )
            rc_mc, _ = migrate_v3_config(dry_run=False, root=root)
            self.assertEqual(rc_mc, 0)
            migrated_c = (root / "project.yaml").read_text(encoding="utf-8")
            self.assertIn("\ncreative:\n", migrated_c)

    def test_unity_slnx_commands_build_vscode_jsonc_and_cli_root_flag(self) -> None:
        import io
        from ags.__main__ import main as ags_main
        from ags.checks import _strip_jsonc
        from ags.validators import detect_engine, validate_unity

        # 1) _strip_jsonc preserves commas inside strings while stripping comments & trailing commas
        parsed = json.loads(
            _strip_jsonc('{\n  // comment\n  "keep": "a, }", /* block */\n  "a": [1, 2,],\n}')
        )
        self.assertEqual(parsed, {"keep": "a, }", "a": [1, 2]})

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "MyUnityGame"
            (root / "Assets").mkdir(parents=True)
            (root / ".vscode").mkdir(parents=True)
            (root / ".vscode" / "settings.json").write_text(
                '{\n  // VS Code JSONC\n  "files.associations": {\n    "*.unity": "yaml",\n  },\n}\n',
                encoding="utf-8",
            )
            (root / "MyUnityGame.slnx").write_text("<Solution />\n", encoding="utf-8")
            (root / "Core.csproj").write_text("<Project />\n", encoding="utf-8")
            (root / "Combat.csproj").write_text("<Project />\n", encoding="utf-8")
            self.assertEqual(detect_engine(root), "unity")

            # 2) Single .slnx passed explicitly to `dotnet build` instead of bare `dotnet build` (MSB1011)
            seen_cmds: list = []

            def fake_run(cmd, **kwargs):
                seen_cmds.append(cmd)
                return mock.Mock(returncode=0, stdout="ok", stderr="")

            with mock.patch("ags.validators.subprocess.run", side_effect=fake_run):
                chks = validate_unity(root, [], which_fn=lambda b: "dotnet" if b == "dotnet" else None)
            build_chk = {c["name"]: c for c in chks}["unity_dotnet_build"]
            self.assertEqual(build_chk["status"], "PASS")
            self.assertEqual(seen_cmds[-1], ["dotnet", "build", "MyUnityGame.slnx", "--nologo"])

            # 3) Multiple .csproj without .sln/.slnx skips gracefully instead of MSB1011 crash
            (root / "MyUnityGame.slnx").unlink()
            chks_multi = validate_unity(root, [], which_fn=lambda b: "dotnet" if b == "dotnet" else None)
            multi_chk = {c["name"]: c for c in chks_multi}["unity_dotnet_build"]
            self.assertEqual(multi_chk["status"], "SKIPPED")
            self.assertIn("commands.build", multi_chk["reason"])

            # 4) commands.build in project.yaml overrides auto-detection in verify_project + .vscode JSONC passes
            (root / "project.yaml").write_text(
                'engine:\n  name: Unity\ncommands:\n  build: "echo custom-build"\n',
                encoding="utf-8",
            )
            with mock.patch("ags.validators.subprocess.run", side_effect=fake_run):
                rec = verify_project(root=root, write_receipt=False)
            self.assertEqual(rec["verdict"], "PASS", rec["errors"])
            self.assertEqual(seen_cmds[-1], "echo custom-build")

            # 5) CLI --root flag accepted before/after check subcommand and receipts
            (root / "sample_doc.md").write_text("# Sample\nok\n", encoding="utf-8")
            for argv in (
                ["doctor", "--root", str(root), "--json"],
                ["verify", "--fast", "--no-receipt", "--root", str(root), "--json"],
                ["check", "creativity", "--root", str(root)],
                ["check", "--root", str(root), "coherence"],
                ["check", "receipts", "--root", str(root), "hash", "sample_doc.md"],
                ["check", "--root", str(root), "receipts", "hash", "sample_doc.md"],
                ["check", "receipts", "hash", "sample_doc.md", "--root", str(root)],
            ):
                out_buf = io.StringIO()
                with mock.patch("sys.stdout", new=out_buf), mock.patch("sys.stderr", new=io.StringIO()):
                    rc = ags_main(argv)
                self.assertEqual(rc, 0, f"CLI failed for {argv}")
                if "receipts" in argv:
                    self.assertIn("Reviewed-Content-Hash: sample_doc.md", out_buf.getvalue())

    def test_multi_engine_false_fail_guards_ignored_dirs_bevy_unreal_godot_web(self) -> None:
        from ags.validators import scan_bevy_rust, scan_gdscript_legacy, validate_unreal, validate_web

        # 1) Bevy ParamSet allowed; tuple Query conflicts and outer conflicts alongside ParamSet caught
        self.assertEqual(
            scan_bevy_rust("sys.rs", "fn ok(mut s: ParamSet<(Query<&mut Transform>, Query<&Transform>)>) {}")[0],
            [],
        )
        bevy_errs, _ = scan_bevy_rust(
            "sys.rs",
            "fn bad(mut q1: Query<(&mut Transform, &Player)>, q2: Query<(&Transform, &Enemy)>) {}",
        )
        self.assertEqual(len(bevy_errs), 1)
        self.assertIn("Transform", bevy_errs[0])
        bevy_mixed_errs, _ = scan_bevy_rust(
            "sys.rs",
            "fn bad2(mut s: ParamSet<(Query<&mut Velocity>, Query<&Velocity>)>, mut q1: Query<&mut Transform>, q2: Query<&Transform>) {}",
        )
        self.assertEqual(len(bevy_mixed_errs), 1)
        self.assertIn("Transform", bevy_mixed_errs[0])

        # 2) GDScript docstrings & string literals ignored while real 3-arg connect() still fails
        self.assertEqual(
            scan_gdscript_legacy("ok.gd", '"""\nexport var a = 1\nyield(x, y)\n"""\nvar s = "foo.instance()"\n'),
            [],
        )
        self.assertEqual(len(scan_gdscript_legacy("bad.gd", 'func f():\n\tconnect("hit", self, "_on_hit")\n')), 1)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 3) Ignored build/IDE dirs (.vs, Build, build, .idea) and .eslintrc.json / devcontainer JSONC
            for rel in (".vs/v17/bad.json", "Build/out/bad.json", "build/_deps/bad.json", ".idea/bad.json"):
                fp = root / rel
                fp.parent.mkdir(parents=True, exist_ok=True)
                fp.write_text("{broken", encoding="utf-8")
            (root / ".eslintrc.json").write_text('{\n  // comment\n  "root": true,\n}\n', encoding="utf-8")
            (root / ".devcontainer").mkdir(parents=True)
            (root / ".devcontainer" / "devcontainer.json").write_text('{\n  "name": "dev",\n}\n', encoding="utf-8")
            (root / "project.yaml").write_text("engine:\n  name: custom\n", encoding="utf-8")
            rec = verify_project(root=root, write_receipt=False, fast=True)
            self.assertEqual(rec["verdict"], "PASS", rec["errors"])

            # 3b) Authored nested Assets/Build/settings.json MUST be validated and hashed (only root Build/ is ignored)
            nested_build = root / "Assets" / "Build" / "settings.json"
            nested_build.parent.mkdir(parents=True, exist_ok=True)
            nested_build.write_text('{"ok": true}\n', encoding="utf-8")
            rec_ok = verify_project(root=root, write_receipt=False, fast=True)
            self.assertEqual(rec_ok["verdict"], "PASS", rec_ok["errors"])
            nested_build.write_text("{broken", encoding="utf-8")
            rec_bad = verify_project(root=root, write_receipt=False, fast=True)
            self.assertEqual(rec_bad["verdict"], "FAIL")
            self.assertNotEqual(rec_ok["tree_hash"], rec_bad["tree_hash"])
            nested_build.write_text('{"ok": true}\n', encoding="utf-8")

            # 4) Unreal .Build.cs ignores braces inside comments and string literals
            bcs = root / "Game.Build.cs"
            bcs.write_text('public class Game : ModuleRules {\n  // {\n  string s = "{";\n}\n', encoding="utf-8")
            self.assertEqual(validate_unreal(root, [bcs])[0]["status"], "PASS")

            # 5) Web validator finds local node_modules/.bin/tsc before global PATH
            web_root = Path(tmp) / "webgame"
            tsc_name = "tsc.cmd" if os.name == "nt" else "tsc"
            local_tsc = web_root / "node_modules" / ".bin" / tsc_name
            local_tsc.parent.mkdir(parents=True)
            local_tsc.write_text("echo ok\n", encoding="utf-8")
            (web_root / "tsconfig.json").write_text("{}\n", encoding="utf-8")
            seen: list = []
            with mock.patch(
                "ags.validators.subprocess.run",
                side_effect=lambda cmd, **kw: (seen.append(cmd), mock.Mock(returncode=0, stdout="", stderr=""))[1],
            ):
                wchks = validate_web(web_root, [], which_fn=lambda _: None)
            self.assertEqual({c["name"]: c for c in wchks}["web_tsc_check"]["status"], "PASS")
            self.assertEqual(seen[-1][0], str(local_tsc))

    def test_check_assets_parses_tables_individually_and_deduplicates_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text("schema_version: 3\nengine:\n  name: Unity\n", encoding="utf-8")
            aman = root / "design" / "assets" / "asset-manifest.md"
            aman.parent.mkdir(parents=True)
            aman.write_text(
                "# Summary\n\n"
                "| Category | Count |\n"
                "|---|---|\n"
                "| Sprites | 1 |\n\n"
                "# Assets\n\n"
                "| Asset | Provenance | Notes |\n"
                "|---|---|---|\n"
                "| spr_hero_idle_01.png | human | Hand-drawn |\n\n"
                "# License Notes\n\n"
                "| License | Scope |\n"
                "|---|---|\n"
                "| CC0 | Audio |\n",
                encoding="utf-8",
            )
            art = root / "Assets" / "Art"
            audio = root / "Assets" / "Audio"
            art.mkdir(parents=True)
            audio.mkdir(parents=True)
            (art / "spr_hero_idle_01.png").write_bytes(b"png")
            (audio / "sfx_ui_click_01.wav").write_bytes(b"wav")
            rc, out = run_check_assets(root=root)
            self.assertEqual(rc, 0, out)
            self.assertIn("media_checked=2", out)
            self.assertNotIn("ASSET_PROVENANCE", out)

            # Truncated data row missing Provenance cell must fail
            (root / "design" / "assets" / "asset-manifest.md").write_text(
                "| Asset | Type | Provenance |\n| --- | --- | --- |\n| hero.png | sprite |\n",
                encoding="utf-8",
            )
            rc_trunc, out_trunc = run_check_assets(root=root)
            self.assertEqual(rc_trunc, 1, out_trunc)
            self.assertIn("ASSET_PROVENANCE", out_trunc)

    def test_check_l10n_empty_string_freeze_and_consistent_base_locale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            loc = root / "locales"
            loc.mkdir()
            (loc / "en_US.json").write_text('{"play": "Play", "quit": "Quit"}\n', encoding="utf-8")
            (loc / "de.json").write_text('{"play": "Spielen"}\n', encoding="utf-8")
            freeze = root / ".ags" / "state" / "string-freeze.sha256"
            freeze.parent.mkdir(parents=True)
            freeze.write_text("   \n", encoding="utf-8")
            rc, out = run_check_l10n(root=root)
            self.assertEqual(rc, 1, out)
            self.assertIn("L10N_FREEZE_INVALID", out)
            self.assertIn("locale 'de' missing 1 key(s): quit", out)

            # Active string freeze must still fail if all locale files are removed
            (loc / "en_US.json").unlink()
            (loc / "de.json").unlink()
            freeze.write_text("deadbeef\n", encoding="utf-8")
            rc_miss, out_miss = run_check_l10n(root=root)
            self.assertEqual(rc_miss, 1, out_miss)
            self.assertIn("L10N_FREEZE_BREACH", out_miss)

    def test_validate_love2d_catches_oserror_timeout_and_uses_utf8(self) -> None:
        from ags.validators import validate_love2d_defold

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            lua = root / "main.lua"
            lua.write_text("function love.update(dt)\nend\n", encoding="utf-8")

            seen_kw: list[dict] = []

            def _ok_run(cmd, **kw):
                seen_kw.append(kw)
                return mock.Mock(returncode=0, stdout="", stderr="")

            with mock.patch("ags.validators.subprocess.run", side_effect=_ok_run):
                chks = validate_love2d_defold(root, [lua], which_fn=lambda _: "luac")
            self.assertEqual({c["name"]: c for c in chks}["love2d_luac_check"]["status"], "PASS")
            self.assertEqual(seen_kw[0].get("encoding"), "utf-8")
            self.assertEqual(seen_kw[0].get("errors"), "replace")

            for exc in (OSError("bad binary"), subprocess.TimeoutExpired("luac", 10)):
                with self.subTest(exc=type(exc).__name__):
                    with mock.patch("ags.validators.subprocess.run", side_effect=exc):
                        chks_err = validate_love2d_defold(root, [lua], which_fn=lambda _: "luac")
                    luac_chk = {c["name"]: c for c in chks_err}["love2d_luac_check"]
                    self.assertEqual(luac_chk["status"], "FAIL")
                    self.assertTrue(luac_chk["errors"])

    def test_validate_toml_fallback_accepts_multiline_arrays_and_rejects_unclosed(self) -> None:
        from ags.checks import _validate_toml_fallback

        valid = (
            "[project]\n"
            'name = "demo"\n'
            "dependencies = [\n"
            '    "foo [bar]", # inline comment with ]\n'
            '    """\n'
            "    multiline entry\n"
            '    """,\n'
            "]\n"
        )
        self.assertIsNone(_validate_toml_fallback(valid))
        self.assertIsNone(_validate_toml_fallback('[a."b]c"] # header comment\n"k=1" = [1, 2]\ns = """hello""""\nt = \'\'\'ok\'\'\'\'\n'))
        self.assertIsNotNone(_validate_toml_fallback("[project]\narr = [\n  1,\n"))
        self.assertIsNotNone(_validate_toml_fallback("[project]\nmismatched = [1, 2}\n"))
        self.assertIsNotNone(_validate_toml_fallback("[project]\nmismatched_ml = {\n  a = 1\n]\n"))
        self.assertIsNotNone(_validate_toml_fallback("[[broken]\nk = 1\n"))
        self.assertIsNotNone(_validate_toml_fallback("[project]\nmissing_equals\n"))
        self.assertIsNotNone(_validate_toml_fallback('[project]\nx = "unclosed\n'))

    def test_project_coherence_strips_godot_res_prefix_for_test_runner(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text(
                'schema_version: 3\nengine:\n  name: Godot\n  version: "4.4"\n'
                'commands:\n  test: "godot --headless -s res://tests/run.gd"\n',
                encoding="utf-8",
            )
            (root / "project.godot").write_text('config_version=5\nconfig/features=PackedStringArray("4.4")\n', encoding="utf-8")
            (root / "tests").mkdir()
            (root / "tests" / "run.gd").write_text("extends SceneTree\n", encoding="utf-8")
            res = project_coherence(root=root)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("commands.test runner exists (tests/run.gd)", res.stdout)

    def test_gdd_structure_check_prefers_explicit_root_over_cwd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cwd_dir = Path(tmp) / "cwd_proj"
            root_dir = Path(tmp) / "target_proj"
            for d, content in (
                (cwd_dir, "# Wrong CWD GDD\n\n## Summary\nTODO\n"),
                (root_dir, "# Right Root GDD\n\n## Summary\nReal combat rules.\n"),
            ):
                g = d / "design" / "gdd" / "combat.md"
                g.parent.mkdir(parents=True)
                (d / "project.yaml").write_text("schema_version: 3\nmodes:\n  workflow: minimal\n", encoding="utf-8")
                g.write_text(content, encoding="utf-8")
            old_cwd = Path.cwd()
            try:
                os.chdir(cwd_dir)
                res = gdd_structure_check(target="design/gdd/combat.md", root=root_dir)
            finally:
                os.chdir(old_cwd)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertNotIn("PLACEHOLDER", res.stdout, res.stdout)

    def test_m5_validator_scoping_and_comment_stripping_regressions(self) -> None:
        from ags.validators import (
            scan_bevy_rust,
            scan_godot_csharp,
            scan_luau_security,
            scan_unreal_header,
            scan_verse_syntax,
            validate_custom,
            validate_gamemaker,
            validate_love2d_defold,
            validate_single_engine_file,
            validate_unity,
            validate_web,
        )

        # 1) Lua hot-loop depth: nested if/for/while/repeat/function blocks must not clear in_hot
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            lua = root / "main.lua"
            lua.write_text(
                "function love.update(dt)\n"
                "  if paused then\n"
                "    return\n"
                "  end\n"
                "  for i = 1, 3 do\n"
                "    local s = 'end'\n"
                "  end\n"
                "  repeat\n"
                "    x = x - 1\n"
                "  until x <= 0\n"
                "  local cb = function() return 1 end\n"
                "  local hot_alloc = { x = 1 }\n"
                "  --[[ local fake_alloc = {} ]]\n"
                "end\n"
                "local outside_alloc = { ok = true }\n",
                encoding="utf-8",
            )
            lua_chks = validate_love2d_defold(root, [lua], fast=True)
            lua_warns = {c["name"]: c for c in lua_chks}["lua_static_checks"]["warnings"]
            self.assertEqual(len(lua_warns), 1, lua_warns)
            self.assertIn("main.lua:12:", lua_warns[0])

            # 2) Unreal header: commented/stringified GetLifetimeReplicatedProps must not bypass FAIL
            hdr_comment = (
                '#pragma once\n#include "CoreMinimal.h"\n#include "Hero.generated.h"\n'
                "UCLASS()\nclass AHero : public AActor {\n"
                "  UPROPERTY(Replicated)\n  int32 Hp;\n"
                "  // TODO: GetLifetimeReplicatedProps\n"
                '  const char* Note = "GetLifetimeReplicatedProps";\n};\n'
            )
            has_u, ue_errs, _ = scan_unreal_header("Hero.h", hdr_comment)
            self.assertTrue(has_u)
            self.assertTrue(any("GetLifetimeReplicatedProps" in e for e in ue_errs), ue_errs)
            has_u_ok, ue_errs_ok, _ = scan_unreal_header(
                "Hero.h",
                hdr_comment + "  virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;\n",
            )
            self.assertTrue(has_u_ok)
            self.assertEqual(ue_errs_ok, [])
            self.assertEqual(scan_unreal_header("Plain.h", "// UCLASS() doc note\nstruct Plain {};\n")[0], False)

            # 3) Bevy Rust: mut-mut conflicts & per-pair Without<T> scoping
            self.assertEqual(
                len(scan_bevy_rust("s.rs", "fn dup(mut a: Query<&mut Transform>, mut b: Query<&mut Transform>) {}")[0]),
                1,
            )
            self.assertEqual(
                len(
                    scan_bevy_rust(
                        "s.rs",
                        "fn bad(mut a: Query<&mut Transform, Without<Dead>>, b: Query<&Transform>) {}",
                    )[0]
                ),
                1,
            )
            self.assertEqual(
                len(
                    scan_bevy_rust(
                        "s.rs",
                        "fn bad3(mut a: Query<&mut Transform>, b: Query<&Transform>, c: Query<&Health, Without<Dead>>) {}",
                    )[0]
                ),
                1,
            )
            self.assertEqual(
                len(
                    scan_bevy_rust(
                        "s.rs",
                        "fn bad_opt(mut a: Query<(&mut Transform, Option<&Player>)>, mut b: Query<&mut Transform, Without<Player>>) {}",
                    )[0]
                ),
                1,
            )
            self.assertEqual(
                len(
                    scan_bevy_rust(
                        "s.rs",
                        "fn bad_lt(mut a: Query<'w, 's, &mut Transform>, b: Query<'w, 's, &Transform>) {}",
                    )[0]
                ),
                1,
            )
            self.assertEqual(
                scan_bevy_rust(
                    "s.rs",
                    "fn ok_pair(mut a: Query<&mut Transform, With<Player>>, mut b: Query<&mut Transform, Without<Player>>) {}",
                )[0],
                [],
            )
            self.assertEqual(
                scan_bevy_rust(
                    "s.rs",
                    "fn ok_data(mut a: Query<(&mut Transform, &Player)>, b: Query<&Transform, Without<Player>>) {}",
                )[0],
                [],
            )

            # 4) Custom C/C++: ignore SDL_QUIT/SDL_WINDOW_SHOWN in comments/strings, catch real use
            (root / "CMakeLists.txt").write_text("find_package(SDL3 REQUIRED)\n", encoding="utf-8")
            ok_cpp = root / "clean.cpp"
            ok_cpp.write_text(
                '// Migrated from SDL_QUIT and SDL_WINDOW_SHOWN\n'
                '/* SDL_QUIT */\n'
                'const char* s = "SDL_WINDOW_SHOWN";\n'
                "int main() { return SDL_EVENT_QUIT; }\n",
                encoding="utf-8",
            )
            self.assertEqual(validate_custom(root, [ok_cpp], fast=True)[0]["errors"], [])
            bad_h = root / "no_guard.h"
            bad_h.write_text("// #pragma once\nint x;\n", encoding="utf-8")
            self.assertTrue(validate_custom(root, [bad_h], fast=True)[0]["warnings"])

            # 5) Unity C#: strip /* */ and strings before MonoBehaviour match and Update() brace counting
            cs = root / "Hero.cs"
            cs.write_text(
                "/* public class WrongName : MonoBehaviour {} */\n"
                "public class Hero : MonoBehaviour {\n"
                "  void Update() {\n"
                '    string s = "}";\n'
                "    char c = '}';\n"
                "    /* } */\n"
                "    var rb = GetComponent<Rigidbody>();\n"
                "  }\n"
                "  void Start() {\n"
                '    string open = "{";\n'
                "    /* rb.velocity = Vector3.zero; Input.GetKeyDown(KeyCode.A); */\n"
                "    var ok = GetComponent<Rigidbody>();\n"
                "  }\n"
                "}\n",
                encoding="utf-8",
            )
            u_warns = {c["name"]: c for c in validate_unity(root, [cs], fast=True)}["unity_update_antipatterns"]["warnings"]
            self.assertEqual(len(u_warns), 1, u_warns)
            self.assertIn("Hero.cs:7:", u_warns[0])
            _, hook_u_warns = validate_single_engine_file("Hero.cs", "/* rb.velocity = 0; Input.GetKeyDown(0); */\n", root, "unity")
            self.assertEqual(hook_u_warns, [])

            # 6) Godot C#: strip /* */ and catch [Signal] across comments without O(N^2)
            self.assertEqual(scan_godot_csharp("N.cs", "/* using Godot; class Bad : Node {} */\n")[0], [])
            gd_cs_errs, _ = scan_godot_csharp(
                "Sig.cs",
                "using Godot;\npublic partial class Sig : Node {\n"
                "  /* class Fake : Node {} */\n"
                "  [Signal]\n  // doc comment\n  public delegate void Damaged();\n"
                "  /* [Signal] */\n  public delegate void PlainCallback();\n}\n",
            )
            self.assertEqual(len(gd_cs_errs), 1, gd_cs_errs)
            self.assertIn("Damaged", gd_cs_errs[0])

            # 7) Web, GameMaker, Luau comment/string stripping
            w_bad = root / "loop.ts"
            w_bad.write_text("requestAnimationFrame(tick); // TODO: clamp dt\n", encoding="utf-8")
            self.assertEqual(len(validate_web(root, [w_bad], fast=True)[0]["warnings"]), 1)
            w_ok = root / "doc.ts"
            w_ok.write_text('// requestAnimationFrame(tick)\nconst msg = "requestAnimationFrame";\n', encoding="utf-8")
            self.assertEqual(validate_web(root, [w_ok], fast=True)[0]["warnings"], [])

            g_bad = root / "leak.gml"
            g_bad.write_text("var a = ds_list_create(); // ds_list_destroy(a);\n", encoding="utf-8")
            self.assertEqual(len(validate_gamemaker(root, [g_bad])[0]["warnings"]), 1)
            g_ok = root / "note.gml"
            g_ok.write_text("/* ds_list_create(); */\n", encoding="utf-8")
            self.assertEqual(validate_gamemaker(root, [g_ok])[0]["warnings"], [])

            luau_errs, _ = scan_luau_security(
                "shop.server.luau",
                "--!strict\nRemote.OnServerEvent:Connect(function(p, x)\n  -- TODO: typeof(x)\nend)\n",
            )
            self.assertEqual(len(luau_errs), 1, luau_errs)
            self.assertEqual(
                scan_luau_security("note.luau", "--!strict\n-- Remote.OnServerEvent:Connect(fn)\n")[0],
                [],
            )

            # 8) Verse <decides> scoped per block (does not leak across later functions)
            verse_src = (
                "Helper()<decides><transacts>:int =\n"
                "    Players[0]\n\n"
                "OnBegin<override>()<suspends>:void =\n"
                "    <# Players[0] #>\n"
                '    Msg := "Players[0]"\n'
                "    if:\n"
                "        Safe := Players[0]\n"
                "    then:\n"
                "        Unsafe := Players[1]\n"
            )
            _, v_warns = scan_verse_syntax("game.verse", verse_src)
            self.assertEqual(len(v_warns), 1, v_warns)
            self.assertIn("game.verse:10:", v_warns[0])

    def test_h8_verify_project_commands_build_and_lint_all_engines(self) -> None:
        import sys

        for engine in ("Unreal", "GameMaker", "Roblox", "UEFN", "Custom"):
            with self.subTest(engine=engine), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "build_ok.py").write_text("print('built')\n", encoding="utf-8")
                (root / "lint_ok.py").write_text("print('linted')\n", encoding="utf-8")
                build_cmd = json.dumps(f'"{sys.executable}" -B build_ok.py')
                lint_cmd = json.dumps(f'"{sys.executable}" -B lint_ok.py')
                (root / "project.yaml").write_text(
                    f"schema_version: 3\nengine:\n  name: {engine}\ncommands:\n"
                    f"  build: {build_cmd}\n"
                    f"  lint: {lint_cmd}\n",
                    encoding="utf-8",
                )
                with mock.patch("ags.checks.shutil.which", return_value=None):
                    rec = verify_project(root=root, write_receipt=False)
                self.assertEqual(rec["verdict"], "PASS", rec["errors"])
                self.assertEqual(rec["verification_tier"], "FULL")
                self.assertEqual(rec["capabilities"]["compilation"], "PASS")
                by_name = {c["name"]: c for c in rec["checks"]}
                self.assertEqual(by_name["project_commands_build"]["status"], "PASS")
                self.assertEqual(by_name["project_commands_lint"]["status"], "PASS")

                # --fast skips both build and lint commands
                rec_fast = verify_project(root=root, write_receipt=False, fast=True)
                self.assertEqual(rec_fast["verification_tier"], "STATIC_ONLY")
                fast_by_name = {c["name"]: c for c in rec_fast["checks"]}
                self.assertEqual(fast_by_name["project_commands_build"]["status"], "SKIPPED")
                self.assertEqual(fast_by_name["project_commands_lint"]["status"], "SKIPPED")

        # Failing lint fails verdict; passing lint alone stays STATIC_ONLY (honest tier)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "lint.py").write_text("raise SystemExit(1)\n", encoding="utf-8")
            lint_only_cmd = json.dumps(f'"{sys.executable}" -B lint.py')
            (root / "project.yaml").write_text(
                "schema_version: 3\nengine:\n  name: Unreal\ncommands:\n"
                f"  lint: {lint_only_cmd}\n",
                encoding="utf-8",
            )
            rec_fail = verify_project(root=root, write_receipt=False)
            self.assertEqual(rec_fail["verdict"], "FAIL")
            self.assertEqual(rec_fail["capabilities"]["static"], "FAIL")
            self.assertEqual(rec_fail["verification_tier"], "STATIC_ONLY")

            (root / "lint.py").write_text("print('clean')\n", encoding="utf-8")
            rec_lint_only = verify_project(root=root, write_receipt=False)
            self.assertEqual(rec_lint_only["verdict"], "PASS", rec_lint_only["errors"])
            self.assertEqual(rec_lint_only["verification_tier"], "STATIC_ONLY")
            self.assertEqual(rec_lint_only["capabilities"]["static"], "PASS")
            self.assertEqual(rec_lint_only["capabilities"]["compilation"], "NOT VERIFIED")

        # Non-Unity commands.build mutating inputs invalidates receipt before commands.test runs
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "data.json").write_text('{"v": 1}\n', encoding="utf-8")
            (root / "b.py").write_text("from pathlib import Path\nPath('data.json').write_text('{\"v\": 2}\\n')\n", encoding="utf-8")
            (root / "t.py").write_text("from pathlib import Path\nPath('data.json').write_text('{\"v\": 1}\\n')\n", encoding="utf-8")
            inv_build_cmd = json.dumps(f'"{sys.executable}" -B b.py')
            inv_test_cmd = json.dumps(f'"{sys.executable}" -B t.py')
            (root / "project.yaml").write_text(
                "schema_version: 3\nengine:\n  name: Unreal\ncommands:\n"
                f"  build: {inv_build_cmd}\n"
                f"  test: {inv_test_cmd}\n",
                encoding="utf-8",
            )
            rec_inv = verify_project(root=root, write_receipt=False)
            self.assertEqual(rec_inv["verdict"], "FAIL")
            self.assertTrue(rec_inv["invalidated"])
            self.assertEqual(rec_inv["capabilities"]["tests"], "NOT VERIFIED")
            self.assertNotIn("project_commands_test", {c["name"] for c in rec_inv["checks"]})

    def test_m8_project_coherence_godot_code_root_and_tier2_engines(self) -> None:
        # 1) Godot Jolt 2D check uses resolve_code_root (engine.code_root) instead of hardcoded src/
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text(
                "schema_version: 3\nengine:\n  name: Godot\n  physics: Jolt\n  code_root: scripts\n",
                encoding="utf-8",
            )
            (root / "project.godot").write_text("config_version=5\n", encoding="utf-8")
            (root / "scripts").mkdir()
            (root / "scripts" / "hero.gd").write_text("extends CharacterBody2D\n", encoding="utf-8")
            with mock.patch("ags.checks.shutil.which", return_value=None):
                res = project_coherence(root=root)
            self.assertIn("[DIFFERS]", res.stdout)
            self.assertIn("2D nodes were found under scripts/", res.stdout)

        # 2) All 8 Tier-2 engines run real coherence checks instead of "unsupported engine"
        cases = [
            (
                "bevy",
                "engine:\n  name: bevy\n  version: '0.15'\n",
                {"Cargo.toml": '[dependencies]\nbevy = "0.15.2"\n'},
                "agrees with Cargo.toml bevy",
                {"Cargo.toml": '[dependencies]\nbevy = "0.14.0"\n'},
                "Cargo.toml declares bevy '0.14.0'",
            ),
            (
                "web",
                "engine:\n  name: web\ncommands:\n  build: npm run build\n",
                {"package.json": '{"scripts":{"build":"vite build"},"devDependencies":{"typescript":"^5.6"}}', "tsconfig.json": "{}"},
                "tsconfig.json exists",
                {"package.json": '{"scripts":{},"devDependencies":{"typescript":"^5.6"}}'},
                "absent from package.json scripts",
            ),
            (
                "gamemaker",
                "engine:\n  name: gamemaker\n  version: '2024.11'\n",
                {"Game.yyp": '{"MetaData": {"IDEVersion": "2024.11.0.179",},}'},
                "agrees with Game.yyp IDEVersion",
                {"Game.yyp": '{"MetaData": {"IDEVersion": "2023.8.0.1"}}'},
                "Game.yyp IDEVersion is '2023.8.0.1'",
            ),
            (
                "love2d",
                "engine:\n  name: love2d\n  version: '11.5'\n",
                {"main.lua": "function love.load() end\n", "conf.lua": 'function love.conf(t) t.version = "11.5" end\n'},
                "agrees with conf.lua (11.5)",
                {"main.lua": "function love.load() end\n", "conf.lua": 'function love.conf(t) t.version = "11.3" end\n'},
                "conf.lua sets t.version = '11.3'",
            ),
            (
                "defold",
                "engine:\n  name: defold\n",
                {"game.project": "[bootstrap]\nmain_collection = /main/main.collectionc\n", "main/main.collection": ""},
                "main_collection target exists (main/main.collection)",
                {"game.project": "[bootstrap]\nmain_collection = /main/missing.collectionc\n"},
                "does not exist",
            ),
            (
                "custom",
                "engine:\n  name: custom\n",
                {"CMakeLists.txt": "cmake_minimum_required(VERSION 3.20)\nproject(MyGame)\n"},
                "CMakeLists.txt declares project()",
                {"CMakeLists.txt": "cmake_minimum_required(VERSION 3.20)\n"},
                "missing a project(...) declaration",
            ),
            (
                "roblox",
                "engine:\n  name: roblox\n",
                {"default.project.json": '{"name":"G","tree":{"$className":"DataModel","src":{"$path":"src"}}}', "src/init.luau": ""},
                "default.project.json tree and $path entries exist",
                {"default.project.json": '{"name":"G","tree":{"$className":"DataModel","src":{"$path":"missing_src"}}}'},
                "missing_src",
            ),
            (
                "uefn",
                "engine:\n  name: uefn\n",
                {"Island.uefnproject": '{"version": 1}', "Content/game.verse": ""},
                "UEFN Content/ directory exists",
                {"Island.uefnproject": "{invalid json"},
                "not valid JSON",
            ),
        ]
        for eng, py_yaml, good_files, expect_match, bad_files, expect_diff in cases:
            with self.subTest(engine=eng):
                with tempfile.TemporaryDirectory() as tmp:
                    g_root = Path(tmp) / "good"
                    g_root.mkdir()
                    (g_root / "project.yaml").write_text(py_yaml, encoding="utf-8")
                    for rel, content in good_files.items():
                        fp = g_root / rel
                        fp.parent.mkdir(parents=True, exist_ok=True)
                        fp.write_text(content, encoding="utf-8")
                    res_ok = project_coherence(root=g_root)
                    self.assertNotIn("unsupported engine", res_ok.stdout)
                    self.assertIn("[MATCH]", res_ok.stdout)
                    self.assertIn(expect_match, res_ok.stdout)

                    b_root = Path(tmp) / "bad"
                    b_root.mkdir()
                    (b_root / "project.yaml").write_text(py_yaml, encoding="utf-8")
                    for rel, content in bad_files.items():
                        fp = b_root / rel
                        fp.parent.mkdir(parents=True, exist_ok=True)
                        fp.write_text(content, encoding="utf-8")
                    res_bad = project_coherence(root=b_root)
                    self.assertNotIn("unsupported engine", res_bad.stdout)
                    self.assertIn("[DIFFERS]", res_bad.stdout)
                    self.assertIn(expect_diff, res_bad.stdout)


if __name__ == "__main__":
    unittest.main()
