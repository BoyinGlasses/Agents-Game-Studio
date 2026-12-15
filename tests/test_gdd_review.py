"""Source contracts for GDD content checks and incremental cross-system review."""

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from ags.checks import gdd_structure_check, review_scope
from ags.config import parse_frontmatter


CORE = Path(__file__).resolve().parents[1] / "core"
TEMPLATE = (CORE / "templates" / "game-design-document.md").read_text(encoding="utf-8")
REFERENCES = (
    "## Cross-References\n"
    "| This Document References | Target GDD | Specific Element Referenced | Nature |\n"
    "|---|---|---|---|\n"
)


class TestGddReview(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.gdds = self.root / "design" / "gdd"
        self.gdds.mkdir(parents=True)

    def write(self, name: str, body: str, timestamp: int = 1000000000) -> Path:
        path = self.gdds / name
        path.write_text(body, encoding="utf-8")
        os.utime(path, (timestamp, timestamp))
        return path

    def test_published_cartridge_sections_satisfy_all_declared_extensions(self) -> None:
        count = 0
        for cartridge in sorted((CORE / "genres").glob("*.md")):
            meta, body = parse_frontmatter(cartridge.read_text(encoding="utf-8"))
            (self.root / "project.yaml").write_text(f"genres: [{cartridge.stem}]\n", encoding="utf-8")
            for kind, titles in meta["gdd_extensions"].items():
                count += len(titles)
                with self.subTest(cartridge=cartridge.name, system_type=kind):
                    path = self.write("system.md", f"---\nsystem_type: {kind}\n---\n{body}")
                    result = gdd_structure_check(path, root=self.root)
                    self.assertIn(f"GENRE_EXT_PRESENT ({kind}): {','.join(titles)}", result.stdout)
                    self.assertNotIn("GENRE_EXT_ABSENT", result.stdout)
        self.assertEqual(count, 31)

    def test_unfilled_template_does_not_meet_tier_or_summary_requirements(self) -> None:
        (self.root / "project.yaml").write_text("modes:\n  workflow: full\n", encoding="utf-8")
        self.write("gdd-cross-review-2026-11-01.md", "# Reviewed\n", 999999990)
        self.write("new.md", TEMPLATE)
        output = gdd_structure_check(root=self.root).stdout
        self.assertIn("new.md SUMMARY_ABSENT:", output)
        self.assertIn("new.md TIER_MISSING (full): Overview,Player Fantasy,Detailed Rules,Formulas,"
                      "Edge Cases,Dependencies,Tuning Knobs,Acceptance Criteria", output)
        self.assertIn("new.md PRESENT: \n", output)
        self.assertNotIn("new.md -> ", review_scope(root=self.root).stdout)

    def test_quick_reference_alone_is_not_a_summary(self) -> None:
        (self.root / "project.yaml").write_text("modes:\n  workflow: standard\n", encoding="utf-8")
        metadata = "> **Quick reference** — Layer: `Core` · Priority: `MVP` · Key deps: `None`\n"
        self.write("draft.md", "## Summary\n" + metadata)
        self.write("clock.md", "## Summary\nThe timer ends the round at zero.\n" + metadata)
        output = gdd_structure_check(root=self.root).stdout
        self.assertIn("draft.md SUMMARY_ABSENT:", output)
        self.assertNotIn("clock.md SUMMARY_ABSENT:", output)

    def test_edits_to_mounted_template_count_without_its_other_examples(self) -> None:
        mount = self.root / ".ags" / "templates"
        mount.mkdir(parents=True)
        template = TEMPLATE.replace("## Overview", "## Overview\nExplain the scoring system here.")
        (mount / "game-design-document.md").write_text(template, encoding="utf-8")
        self.write("score.md", template.replace("## Tuning Knobs", "## Tuning Knobs\n| combo | 2 | 1–3 | More | Less |"))
        output = gdd_structure_check(root=self.root).stdout
        self.assertIn("score.md PRESENT: Tuning Knobs\n", output)
        self.assertIn("score.md PLACEHOLDER:", output)

    def test_numbered_extension_with_real_data_and_empty_sibling(self) -> None:
        (self.root / "project.yaml").write_text("genres: [fighting]\n", encoding="utf-8")
        self.write("moves.md", "---\nsystem_type: combat\n---\n"
                   "## 1. Frame Data & Cancel Routes\n### Normal\n| Start | Active |\n|---|---|\n| 5 | 2 |\n"
                   "## Collision Boxes & Priority\n| Type | Priority |\n|---|---|\n"
                   "## Notes\n```md\n## Collision Boxes & Priority\nExample only.\n```\n")
        output = gdd_structure_check(root=self.root).stdout
        self.assertIn("moves.md GENRE_EXT_PRESENT (combat): Frame Data & Cancel Routes\n", output)
        self.assertIn("moves.md GENRE_EXT_ABSENT (combat):  Collision Boxes & Priority\n", output)

    def test_prompts_and_example_rows_are_not_design_data(self) -> None:
        (self.root / "project.yaml").write_text("genres: [fighting]\n", encoding="utf-8")
        self.write("moves.md", "---\nsystem_type: combat\n---\n"
                   "## Frame Data & Cancel Routes\n[Describe the frames\nfor each move.]\n"
                   "## Collision Boxes & Priority\n| Box | Priority |\n|---|---|\n| [e.g., throw] | 1 |\n")
        output = gdd_structure_check(root=self.root).stdout
        self.assertNotIn("GENRE_EXT_PRESENT", output)
        self.assertIn("moves.md GENRE_EXT_ABSENT (combat):  Frame Data & Cancel Routes,Collision Boxes & Priority", output)

    def test_nested_extension_cannot_fill_a_different_required_section(self) -> None:
        (self.root / "project.yaml").write_text("genres: [fighting]\n", encoding="utf-8")
        self.write("moves.md", "---\nsystem_type: combat\n---\n"
                   "## Frame Data & Cancel Routes\n### Collision Boxes & Priority\nThrows have priority.\n")
        output = gdd_structure_check(root=self.root).stdout
        self.assertIn("GENRE_EXT_PRESENT (combat): Collision Boxes & Priority\n", output)
        self.assertIn("GENRE_EXT_ABSENT (combat):  Frame Data & Cancel Routes\n", output)

    def test_only_authored_sections_count_in_a_partial_draft(self) -> None:
        (self.root / "project.yaml").write_text("genres: [fighting]\n", encoding="utf-8")
        self.write("moves.md", "---\nsystem_type: combat\n---\n"
                   "## Overview\n<!-- draft\n## Player Fantasy\nIgnore this. -->\n"
                   "## 2) Detailed Design\n### Core Rules\n- Block lasts six frames.\n"
                   "## Formulas\n```\npoints = 2 * streak\n```\n"
                   "## Edge Cases\n| Case | Result |\n|---|---|\n| [condition] | [resolution] |\n"
                   "## Dependencies\nNone.\n## Tuning Knobs\nTODO\n"
                   "## Acceptance Criteria\n- [ ] A block expires on frame seven.\n"
                   "## 8. Frame Data & Cancel Routes\n[Add frame data here]\n"
                   "## Collision Boxes & Priority\n\n## Notes\nThis text belongs to Notes.\n")
        output = gdd_structure_check(root=self.root).stdout
        self.assertIn("moves.md PRESENT: Detailed Rules,Formulas,Dependencies,Acceptance Criteria\n", output)
        self.assertIn("moves.md GENRE_EXT_ABSENT (combat):  Frame Data & Cancel Routes,Collision Boxes & Priority", output)
        self.assertNotIn("GENRE_EXT_PRESENT", output)
        self.assertIn("moves.md PLACEHOLDER:", output)

    def test_parameter_change_includes_both_consumers_and_direct_dependencies(self) -> None:
        self.write("score.md", "## Formulas\ncombo_multiplier = 2\n")
        self.write("hud.md", REFERENCES + "| Display | `design/gdd/score.md` | `combo_multiplier` | Data dependency |\n")
        self.write("rewards.md", REFERENCES + "| Bonus | [Score](score.md#formulas) | `combo_multiplier` | Rule dependency |\n")
        self.write("other.md", REFERENCES + "| Example | `base.md` | see score.md | Rule dependency |\n")
        self.write("draft.md", TEMPLATE)
        self.write("match-clock.md", "## Dependencies\nNone.\n")
        self.write("base.md", "## Overview\nBase points.\n")
        self.write("gdd-cross-review-2026-11-01.md", "# Reviewed\n", 1000000010)
        self.write("score.md", "## Formulas\nstreak_factor = 4\n"
                   "## Dependencies\n| System | Direction | Nature of Dependency |\n|---|---|---|\n"
                   "| Match Clock | This depends on Match Clock | Time |\n"
                   + REFERENCES + "| Points | `design/gdd/base.md` | points | Data dependency |\n", 1000000020)
        output = review_scope(root=self.root).stdout
        self.assertIn("CHANGED:\n  design/gdd/score.md\nDEPS", output)
        self.assertEqual([line.strip() for line in output.splitlines() if " -> " in line], [
            "hud.md -> score.md", "rewards.md -> score.md", "score.md -> base.md", "score.md -> match-clock.md",
        ])

    def test_only_direct_declarations_drive_scope(self) -> None:
        self.write("gdd-cross-review-2026-11-01.md", "# Reviewed\n", 1000000010)
        self.write("score.md", "## Tuning Knobs\nCombo cap is 5.\n", 1000000020)
        self.write("stats.md", "## 4. Cross-References\n| Target GDD | Specific Element Referenced |\n"
                   "|---|---|\n| `design/gdd/score.md` | cap |\n## Dependencies\n- score.md\n- log.md\n")
        self.write("clock.md", "## Dependencies\n| System | Direction | Nature of Dependency |\n"
                   "|---|---|---|\n| Score | This depends on Score | cap |\n")
        self.write("legacy.md", "## Dependencies\n| System | Direction | Nature of Dependency |\n"
                   "|---|---|---|\n| Points | Reads | `design/gdd/score.md` |\n")
        self.write("achievements.md", "## Dependencies\n- stats.md\n")
        self.write("notes.md", REFERENCES + "<!-- | Example | `score.md` | cap | Data dependency | -->\n"
                   "| [e.g., placeholder] | `score.md` | cap | Data dependency |\n"
                   "## Other\n- score.md\n")
        output = review_scope(root=self.root).stdout
        self.assertEqual([line.strip() for line in output.splitlines() if " -> " in line], [
            "clock.md -> score.md", "legacy.md -> score.md", "stats.md -> score.md",
        ])

    def test_system_name_still_resolves_with_a_file_in_another_column(self) -> None:
        self.write("hud.md", "## Dependencies\n| System | Direction | Nature of Dependency |\n"
                   "|---|---|---|\n| Match Clock | Depends on | See rules.md |\n")
        self.write("gdd-cross-review-2026-11-01.md", "# Reviewed\n", 1000000010)
        self.write("match-clock.md", "## Overview\nRounds last three minutes.\n", 1000000020)
        self.assertIn("hud.md -> match-clock.md", review_scope(root=self.root).stdout)

    def test_template_dependency_link_resolves_from_a_system_gdd(self) -> None:
        draft = self.write("hud.md", TEMPLATE)
        clock = self.write("match-clock.md", "# Match Clock\n")
        link = re.search(r"\[Match Clock\]\(([^)]+)\)", TEMPLATE)
        self.assertIsNotNone(link)
        self.assertEqual(draft.parent / link[1], clock)

    @unittest.skipUnless(shutil.which("git"), "requires git rename history")
    def test_rename_keeps_consumers_of_old_path_and_untracked_gdds(self) -> None:
        def git(*args: str) -> None:
            subprocess.run(["git", "-c", "user.name=Tester", "-c", "user.email=test@example.com", *args],
                           cwd=self.gdds, check=True, capture_output=True)

        git("init", "../..")
        self.write("score.md", "## Formulas\ncombo_multiplier = 2\n")
        self.write("hud.md", REFERENCES + "| Display | `score.md` | `combo_multiplier` | Data dependency |\n")
        self.write("rewards.md", "## Dependencies\n- design/gdd/score.md\n")
        self.write("gdd-cross-review-2026-11-01.md", "# Reviewed\n")
        git("add", ".")
        git("commit", "-m", "Prior review")
        git("mv", "score.md", "scoring.md")
        for mode in ("staged", "committed"):
            if mode == "committed":
                git("commit", "-m", "Rename scoring GDD")
            with self.subTest(mode=mode):
                self.write("new.md", "## Dependencies\n- scoring.md\n")
                output = review_scope(root=self.root).stdout
                self.assertIn("design/gdd/scoring.md", output)
                self.assertIn("design/gdd/new.md", output)
                self.assertIn("hud.md -> score.md", output)
                self.assertIn("rewards.md -> score.md", output)
                self.assertIn("new.md -> scoring.md", output)
