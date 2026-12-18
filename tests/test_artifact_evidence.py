"""Exercise artifact observations against mounted catalogs and on-disk evidence."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ags.adapters.common import bundle_standalone_cli
from ags.checks import artifact_check, compute_tree_hash, verify_project
from ags.config import load_yaml
from ags.media import compute_media_hash


REPO = Path(__file__).resolve().parents[1]
CATALOG = REPO / "core" / "workflow-catalog.yaml"
SMOKE = "production/qa/smoke-2026-12-15.md"


class TestArtifactEvidence(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.write(".ags/workflow-catalog.yaml", CATALOG.read_text(encoding="utf-8"))
        self.write("project.yaml", "engine:\n  name: Web\n")

    def write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def row(self, phase: str, step: str) -> str:
        result = artifact_check(phase, self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        return next(line for line in result.stdout.splitlines() if line.startswith(f"  STEP: {step} "))

    def test_missing_and_hollow_documents_are_distinct(self) -> None:
        self.assertIn("status=ABSENT", self.row("concept", "game-concept"))
        for text in ("", " \t\n", "# Concept\n<!-- describe it -->\nTBD", "## Pillars\n[To be designed]",
                     "[TBD]", "TODO: fill in", "---\nstatus: draft\n---\n# Title only"):
            with self.subTest(text=text):
                self.write("design/gdd/game-concept.md", text)
                row = self.row("concept", "game-concept")
                self.assertIn("status=NOT_ASSESSED", row)
                self.assertIn("empty", row)
        self.write("design/gdd/game-concept.md", "# Concept\nCatch falling stars before dawn.")
        self.assertIn("status=PRESENT", self.row("concept", "game-concept"))

    def test_count_excludes_empty_documents(self) -> None:
        for i, body in enumerate(("First decision", "Second decision", "# ADR\nTODO")):
            self.write(f"docs/architecture/adr-{i}.md", body)
        row = self.row("technical-setup", "architecture-decision")
        self.assertIn("status=SHORT", row)
        self.assertIn("count=2", row)
        self.assertIn("min=3", row)

    def test_untouched_templates_do_not_count_as_stories_or_decisions(self) -> None:
        story = "production/epics/town/story-001-jump.md"
        adr = "docs/architecture/adr-0003-physics.md"
        for name, dest in (("story.md", story), ("architecture-decision-record.md", adr)):
            mounted = f".ags/templates/{name}"
            self.write(mounted, (REPO / "core/templates" / name).read_text(encoding="utf-8"))
            self.write(dest, (self.root / mounted).read_text(encoding="utf-8"))
        self.write("docs/architecture/adr-0001.md", "Use a fixed timestep.")
        self.write("docs/architecture/adr-0002.md", "Queue input events.")
        with self.subTest(template="story"):
            self.assertIn("status=NOT_ASSESSED", self.row("pre-production", "create-stories"))
        with self.subTest(template="scope"):
            self.assertIn("no stories in scope", self.row("production", "story-readiness"))
        with self.subTest(template="adr"):
            self.assertIn("status=SHORT count=2", self.row("technical-setup", "architecture-decision"))
        self.write(story, "# Story 001: Jump\nStatus: Ready")
        self.write(adr, "# ADR-0003: Physics\nUse swept collisions.")
        self.assertIn("status=PRESENT", self.row("pre-production", "create-stories"))
        self.assertIn("status=PRESENT count=3", self.row("technical-setup", "architecture-decision"))

    def test_bundled_templates_with_and_without_installed_templates(self) -> None:
        templates = (
            ("game-concept", "design/gdd/game-concept.md", "game-concept"),
            ("art-bible", "design/art/art-bible.md", "art-bible"),
            ("sound-bible", "design/audio/sound-bible.md", "sound-bible"),
            ("systems-index", "design/gdd/systems-index.md", "map-systems"),
            ("epic", "production/epics/demo/EPIC.md", "create-epics"),
            ("sprint-plan", "production/sprints/sprint-001.md", "sprint-plan"),
            ("prototype-report", "prototypes/demo-concept/REPORT.md", "core-loop-prototype"),
            ("vertical-slice-report", "prototypes/demo-vertical-slice/REPORT.md", "vertical-slice"),
            ("ux-spec", "design/ux/menu.md", "ux-design"),
            ("hud-design", "design/ux/hud.md", "ux-design"),
            ("ux-spec", "design/ux/pause.md", "ux-design"),
        )
        for name, path, _ in templates:
            self.write(path, (REPO / f"core/templates/{name}.md").read_text(encoding="utf-8"))
        cli = self.root / ".ags/cli.py"
        bundle_standalone_cli(cli)
        for installed in (False, True):
            if installed:
                for name, path, _ in templates:
                    self.write(f".ags/templates/{name}.md", (self.root / path).read_text(encoding="utf-8"))
            output = subprocess.check_output(
                [sys.executable, "-I", "-B", str(cli), "check", "artifacts"],
                cwd=self.root, text=True, encoding="utf-8",
            )
            for step in sorted({step for _, _, step in templates}):
                with self.subTest(installed=installed, step=step):
                    self.assertRegex(output, rf"STEP: {step} .*status=NOT_ASSESSED")
        self.write("design/art/art-bible.md", "# Art Bible: Starfall\nUse ochre shadows and teal highlights.")
        self.assertIn("status=PRESENT", self.row("concept", "art-bible"))
        self.write("design/ux/menu.md", "# UX Specification: Main Menu\nSelect a save slot.")
        self.write("design/ux/hud.md", "# HUD Design: Starfall\nShow energy above the clock.")
        self.assertIn("status=SHORT count=2", self.row("pre-production", "ux-design"))
        self.write("design/ux/pause.md", "# UX Specification: Pause\nReturn focus to Resume.")
        self.assertIn("status=PRESENT count=3", self.row("pre-production", "ux-design"))

    def test_artifact_verdict_and_unreadable_content(self) -> None:
        path = "docs/architecture/architecture-review-2026-12-01.md"
        for text, status in (("**Verdict**: `NOT ASSESSED`", "NOT_ASSESSED"), ("Verdict: FAIL", "FAIL"),
                             ("Status: STALE", "STALE"), ("FAIL", "FAIL"), ("## Verdict\nNOT_ASSESSED", "NOT_ASSESSED")):
            with self.subTest(text=text):
                self.write(path, f"# Review\n{text}\n")
                self.assertIn(f"status={status}", self.row("technical-setup", "architecture-review"))
        (self.root / path).write_bytes(b"\xff\xfe")
        self.assertIn("status=NOT_ASSESSED", self.row("technical-setup", "architecture-review"))

    def test_latest_dated_review_supersedes_earlier_verdicts(self) -> None:
        for phase, step, prefix in (("technical-setup", "architecture-review", "docs/architecture/architecture-review"),
                                    ("systems-design", "review-all-gdds", "design/gdd/gdd-cross-review")):
            for old, new, status in (("PASS", "NOT ASSESSED", "NOT_ASSESSED"), ("FAIL", "PASS", "PRESENT"),
                                     ("PASS", "FAIL", "FAIL")):
                with self.subTest(step=step, old=old, new=new):
                    self.write(f"{prefix}-2026-12-01.md", f"Verdict: {new}")
                    self.write(f"{prefix}-2026-11-30.md", f"Verdict: {old}")
                    self.assertIn(f"status={status}", self.row(phase, step))
            for verdict in ("**Overall Verdict:** FAIL", "## Verdict: FAIL (3 critical conflicts)"):
                with self.subTest(step=step, verdict=verdict):
                    self.write(f"{prefix}-2026-12-15.md", f"# Review\n{verdict}\nInconsistent reward loops.")
                    self.assertIn("status=FAIL", self.row(phase, step))

    def test_invalid_pattern_or_minimum_cannot_grant_presence(self) -> None:
        for rule in ('pattern: "["', 'min_count: "many"', 'min_count: 0'):
            with self.subTest(rule=rule):
                self.write(".ags/workflow-catalog.yaml", f"""phases:
  sample:
    steps:
      - id: bad-rule
        artifact:
          glob: "project.yaml"
          {rule}
""")
                self.assertIn("status=NOT_ASSESSED", self.row("sample", "bad-rule"))

    def test_any_of_requires_one_complete_alternative(self) -> None:
        self.write(".ags/workflow-catalog.yaml", """phases:
  sample:
    steps:
      - id: review
        artifact:
          any_of:
            - glob: "docs/*.md"
              min_count: 2
              pattern: "Status:[[:space:]]*Approved"
            - glob: "other.md"
              pattern: "Signed"
""")
        self.write("docs/a.md", "Status: Draft")
        self.assertIn("status=PATTERN_MISS", self.row("sample", "review"))
        self.write("docs/b.md", "Status: Approved\nStatus: Approved")
        self.write("other.md", "Pending")
        row = self.row("sample", "review")
        self.assertIn("status=SHORT", row)
        self.assertIn("count=1", row)
        self.write("other.md", "Signed by producer")
        self.assertIn("status=PRESENT alt=2", self.row("sample", "review"))
        self.write("docs/a.md", "Status: Approved")
        self.assertIn("status=PRESENT alt=1", self.row("sample", "review"))
        self.write("other.md", "Signed by producer\nVerdict: FAIL")
        self.assertIn("status=FAIL", self.row("sample", "review"))

    def test_epic_indexes_are_not_stories_and_readiness_is_manual(self) -> None:
        for name in ("first/EPIC", "second/EPIC", "index"):
            self.write(f"production/epics/{name}.md", "Stories: Not yet created")
        self.assertIn("status=ABSENT", self.row("pre-production", "create-stories"))
        for step in ("story-readiness", "qa-plan"):
            row = self.row("production", step)
            self.assertIn("NOT ASSESSED", row)
            self.assertIn("no stories in scope", row)
        self.write("production/epics/first/story-001-jump.md", "# Story 001: Jump\nStatus: Ready")
        self.assertIn("status=PRESENT count=1", self.row("pre-production", "create-stories"))
        row = self.row("production", "story-readiness")
        self.assertIn("status=NO_CHECK", row)
        self.assertNotIn("no stories in scope", row)
        for phase, step in (("systems-design", "design-system"), ("release", "launch-checklist")):
            manual = self.row(phase, step)
            self.assertIn("status=NO_CHECK", manual)
            self.assertIn("NOT ASSESSED", manual)
        self.assertIn("note=Check design/gdd/systems-index.md", self.row("systems-design", "design-system"))

    def test_media_receipt_needs_current_assessed_project_checks(self) -> None:
        path = ".ags/state/media-receipt.json"
        self.write("assets/menu.shader", "void main() {}")
        receipt = {"scope": "project", "verdict": "PASS", "media_hash": compute_media_hash(self.root),
                   "checks": [{"status": "PASS", "target": "assets/menu.shader"}]}
        for change, status in (({"verdict": "NOT_ASSESSED"}, "NOT_ASSESSED"),
                               ({"verdict": "FAIL"}, "FAIL"), ({"checks": []}, "NOT_ASSESSED"),
                               ({"checks": [{"status": "NOT ASSESSED"}]}, "NOT_ASSESSED"),
                               ({"checks": [{"status": "FAIL"}]}, "FAIL"), ({}, "PRESENT")):
            with self.subTest(change=change):
                self.write(path, json.dumps(receipt | change))
                self.assertIn(f"status={status}", self.row("production", "visual-qa"))
        self.write("assets/menu.shader", "void main() { draw(); }")
        self.assertIn("status=STALE", self.row("production", "visual-qa"))
        for malformed in ("{", "[]", "{}"):
            self.write(path, malformed)
            self.assertIn("status=NOT_ASSESSED", self.row("production", "visual-qa"))

    def test_verification_receipt_cannot_substitute_for_smoke_report(self) -> None:
        receipt = verify_project(self.root, fast=True)
        self.assertEqual(receipt["verification_tier"], "STATIC_ONLY")
        for phase in ("production", "polish"):
            row = self.row(phase, "smoke-check")
            self.assertIn("status=NOT_ASSESSED", row)
            self.assertIn("STATIC_ONLY", row)
        path = ".ags/state/receipt.json"
        receipt["verification_tier"] = "FULL"
        receipt["capabilities"]["compilation"] = "PASS"
        self.write(path, json.dumps(receipt))
        self.assertIn("status=NOT_ASSESSED", self.row("production", "smoke-check"))
        receipt["capabilities"]["tests"] = "PASS"
        self.write(path, json.dumps(receipt))
        self.assertNotIn("status=PRESENT", self.row("polish", "smoke-check"))
        self.write("src/game.js", "jump()")
        self.assertIn("status=STALE", self.row("polish", "smoke-check"))
        self.write(path, json.dumps(receipt | {"verdict": "FAIL"}))
        self.assertIn("status=FAIL", self.row("polish", "smoke-check"))

    def smoke_report(self) -> str:
        return ("# Smoke run\nBuild ID: 42\nCommit: abc1234\nPlatform: PC\nEnvironment: staging\n"
                f"Tree hash: {compute_tree_hash(self.root)}\nMode: sprint\n"
                "Runner: node --test (see run.log)\nAutomated tests: PASS 12/12\n"
                "Batch 1: PASS\nBatch 2: PASS\nSave/load: PASS\nPerformance: 60 FPS in town (profiler)\n"
                "**Verdict**: `PASS WITH WARNINGS`\n")

    def test_smoke_gaps_and_integrity_failures_override_claimed_pass(self) -> None:
        self.write("production/qa/smoke-tests.md", "Checklist: verify save/load and performance.")
        with self.subTest(checklist=True):
            self.assertIn("status=ABSENT", self.row("polish", "smoke-check"))
        self.write("production/qa/smoke-2026-12-10.md", self.smoke_report())
        for gap in ("Runner: missing", "NOT RUN — no runner", "Performance not checked this session",
                    "Performance: skipped", "Mode: quick", "Batch 2: NOT ASSESSED", "Verdict: NOT_ASSESSED",
                    "Coverage: UNKNOWN", "Platform checks: incomplete", "Runner: not configured",
                    "Platform checks: not confirmed"):
            with self.subTest(gap=gap):
                self.write(SMOKE, self.smoke_report() + gap)
                self.assertIn("status=NOT_ASSESSED", self.row("polish", "smoke-check"))
        verify_project(self.root, fast=True)
        for failure in ("| Save/load | FAIL |", "Batch 3: failed save/load", "Verdict: FAIL",
                        "Save/load: progress lost", "Data integrity: failure", "Tests timed out",
                        "Save/load: data loss", "Save/load: corrupted"):
            with self.subTest(failure=failure):
                self.write(SMOKE, self.smoke_report() + f"Runner: missing\n{failure}")
                self.assertIn("status=FAIL", self.row("production", "smoke-check"))

    def test_smoke_distinguishes_integrity_failures_from_zero_counters(self) -> None:
        for detail, status in (("Data integrity: FAIL: 0 of 5 coins restored", "FAIL"),
                               ("| Save/load | FAIL | 0 |", "FAIL"), ("Save/load: FAIL: 0", "FAIL"),
                               ("| Batch 1 | FAIL | 0 |", "FAIL"),
                               ("Save/load: PASS - no data loss", "PRESENT"),
                               ("Save/load: FAIL - no data loss", "FAIL"),
                               ("| Failed | 0 |\n| Skipped | 0 |", "PRESENT"), ("| Failed | 1 |", "FAIL"),
                               ('<test-run passed="12" failed="0" skipped="0"/>', "PRESENT"),
                               ('<test-run passed="11" failed="1" skipped="0"/>', "FAIL"),
                               ('<test-run passed="11" failed="0" skipped="1"/>', "NOT_ASSESSED")):
            with self.subTest(detail=detail):
                self.write(SMOKE, self.smoke_report() + detail)
                self.assertIn(f"status={status}", self.row("production", "smoke-check"))

    def test_smoke_preserves_outcomes_across_sections_and_repeated_fields(self) -> None:
        for detail, status in (
            ("## Batch 3 — Data integrity & performance\nBatch 3: PASS", "PRESENT"),
            ("## Failed tests\n0 failed, 0 skipped", "PRESENT"),
            ("## Batch 3 — Data integrity FAILED during reload\nBatch 3: PENDING", "FAIL"),
            ("Batch 3: PENDING\n## Save/load — FAILED after restart", "FAIL"),
            ("Batch 3: PASS\n| Batch 3 | awaiting review |", "NOT_ASSESSED"),
            ("Frame time: TODO (16.67 ms)\nPerformance: 60 FPS", "NOT_ASSESSED"),
        ):
            with self.subTest(detail=detail):
                self.write(SMOKE, self.smoke_report() + detail)
                self.assertIn(f"status={status}", self.row("polish", "smoke-check"))

    def test_smoke_requires_positive_manual_results(self) -> None:
        for result, status in (("DID NOT PASS (0/5 restored)", "FAIL"), ("did not pass", "FAIL"),
                               ("PASS (0/5 restored)", "FAIL"),
                               ("N/A (implemented, out of scope)", "NOT_ASSESSED"),
                               ("N/A (unimplemented)", "NOT_ASSESSED"),
                               ("N/A (unimplemented and out of scope)", "PRESENT")):
            with self.subTest(result=result):
                self.write(SMOKE, self.smoke_report().replace("Save/load: PASS", f"Save/load: {result}"))
                self.assertIn(f"status={status}", self.row("production", "smoke-check"))

    def test_smoke_manual_zero_counters_do_not_clear_failures(self) -> None:
        for result, status in (("PASS (4/4, 0 failed)", "PRESENT"), ("PASS (4/4, 0 failed, 0 skipped)", "PRESENT"),
                               ("PASS (4/4, 10 failed)", "FAIL"), ("PASS (4/4, 1 skipped)", "NOT_ASSESSED"),
                               ("PASS (3/4, 0 failed)", "NOT_ASSESSED"), ("FAIL: 0 of 5 restored", "FAIL"),
                               ("FAIL (4/4, 0 failed)", "FAIL")):
            with self.subTest(result=result):
                self.write(SMOKE, self.smoke_report().replace("Batch 1: PASS", f"Batch 1: {result}"))
                self.assertIn(f"status={status}", self.row("production", "smoke-check"))

    def test_smoke_requires_automated_counts(self) -> None:
        for result, status in (("Automated tests: 0/12 passed", "NOT_ASSESSED"),
                               ("Automated tests: 0 of 12 passed", "NOT_ASSESSED"),
                               ("Automated tests: 11 / 12 passed", "NOT_ASSESSED"),
                               ("Automated tests: PASS 0/0\nManual: PASS 3/3", "NOT_ASSESSED"),
                               ("Batch 1: PASS 3/3", "NOT_ASSESSED"), ("Automated tests: 12 passed", "PRESENT"),
                               ('<test-run passed="12" failed="0" skipped="0"/>', "PRESENT"),
                               ("| Passed | 12 | Failed | 0 | Skipped | 0 |", "PRESENT"),
                               ("| Passed | 12 |\n| Failed | 0 |", "PRESENT")):
            with self.subTest(result=result):
                self.write(SMOKE, self.smoke_report().replace("Automated tests: PASS 12/12", result))
                self.assertIn(f"status={status}", self.row("polish", "smoke-check"))

    def test_smoke_counts_belong_to_the_automated_run(self) -> None:
        table = "| Automated tests | Passed | Failed | Skipped |\n|---|---|---|---|\n| Web | 12 | 0 | 0 |"
        for result, status in (
            ("Automated tests: 0 passed\nPlatform checks: 3/3 passed", "NOT_ASSESSED"),
            ("Automated tests: 0 passed\nOther: 3/3 passed", "NOT_ASSESSED"),
            ("Automated tests: PASS\nManual tests: 3/3 passed", "NOT_ASSESSED"),
            ("## Platform checks\n| Passed | 3 |", "NOT_ASSESSED"),
            ("Platform checks: 3/3 passed\nPassed: 3", "NOT_ASSESSED"),
            ("12 tests passed, 0 tests failed, 0 tests skipped", "PRESENT"),
            ("## Automated Tests\n12 tests passed, 0 tests failed, 0 tests skipped", "PRESENT"),
            ("Automated tests: PASS 12/12, coverage 90%", "PRESENT"),
            ("Automated tests: 12 tests passed, 0 tests failed, 0 tests skipped", "PRESENT"),
            ("Automated tests: 12 passed 0 failed 0 skipped.", "PRESENT"),
            ("Automated tests: 12 tests passed, 1 test failed, 0 tests skipped", "FAIL"),
            ("Automated tests: 12 tests passed, 0 tests failed, 1 test skipped", "NOT_ASSESSED"),
            ('<test-run passed="12"/>', "NOT_ASSESSED"),
            ('<test-run passed="12" failed="N/A"/>', "NOT_ASSESSED"),
            (table, "PRESENT"), (table.replace("12 | 0", "11 | 1"), "FAIL"),
            (table.replace("12 | 0 | 0", "11 | 0 | 1"), "NOT_ASSESSED"),
            (table.replace("12 | 0 | 0", "12 | N/A | 0"), "NOT_ASSESSED"),
            (table.replace("Automated tests", "Platform checks"), "NOT_ASSESSED"),
            (table.replace("12 | 0 | 0", "12 | 0"), "NOT_ASSESSED"),
        ):
            with self.subTest(result=result):
                self.write(SMOKE, self.smoke_report().replace("Automated tests: PASS 12/12", result))
                self.assertIn(f"status={status}", self.row("polish", "smoke-check"))

    def test_smoke_preserves_runner_outcomes_in_suite_tables(self) -> None:
        header = "| Suite | Passed | Failed | Exit code |\n|---|---|---|---|\n"
        unit = "| Unit | 12 | 0 | 0 |"
        timeout = "| Unit | 12 | 0 | 124 |"
        integration = "| Integration | 3 | 0 | 0 |"
        for column, rows, status in (
            ("Exit code", unit, "PRESENT"), ("Exit code", timeout, "FAIL"),
            ("Exit code", "| Error handling | 12 | 0 | 0 |", "PRESENT"),
            ("Exit code", "| Unit | 12 | 0 | 1 |", "FAIL"),
            ("Exit code", unit + " FAIL |", "FAIL"),
            ("Exit code", unit + "\n" + integration, "PRESENT"),
            ("Exit code", timeout + "\n" + integration, "FAIL"),
            ("Exit code", integration + "\n" + timeout, "FAIL"),
            ("Exit code", unit + "\n| Integration | 3 | 0 | N/A |", "NOT_ASSESSED"),
            ("Exit code", "| Unit | 12 | 0 | N/A |", "NOT_ASSESSED"),
            ("Status", "| Unit | 12 | 0 | PASS |", "PRESENT"),
            ("Status", "| Unit | 12 | 0 | PENDING |", "NOT_ASSESSED"),
            ("Status", "| Unit | 12 | 0 | NOT RUN |", "NOT_ASSESSED"),
            ("Status", "| Unit | 12 | 0 | PASS |\n| Integration | 3 | 0 | NOT RUN |", "NOT_ASSESSED"),
            ("Result", "| Unit | 12 | 0 | FAIL |\n| Integration | 3 | 0 | PASS |", "FAIL"),
            ("Runner", "| Unit | 12 | 0 | timeout 900 node --test |", "PRESENT"),
            ("Runner", "| Unit | 12 | 0 | timeout 60 node --test --fail-fast (exit code 124) |", "FAIL"),
            ("Runner", "| Unit | 12 | 0 | timeout 60 node --test (CRASHED) |", "FAIL"),
            ("Runner", "| Unit | 12 | 0 | node not available |", "NOT_ASSESSED"),
            ("Log", "| Unit | 12 | 0 | error.log |", "PRESENT"),
            ("Runner", "| Unit | 12 | 0 | TIMEOUT |", "FAIL"),
            ("Runner", "| Unit | 12 | 0 | missing |", "NOT_ASSESSED"),
            ("Runner status", "| Unit | 12 | 0 | node: TIMEOUT |", "FAIL"),
            ("Runner status", "| Unit | 12 | 0 | TIMED OUT |", "FAIL"),
        ):
            with self.subTest(column=column, rows=rows):
                table = header.replace("Exit code", column) + rows
                self.write(SMOKE, self.smoke_report().replace("Automated tests: PASS 12/12", table))
                self.assertIn(f"status={status}", self.row("production", "smoke-check"))
        report = self.smoke_report().replace("Runner: node --test (see run.log)", "| Runner | node --test (see run.log) |")
        self.write(SMOKE, report.replace("Automated tests: PASS 12/12", header + unit))
        self.assertIn("status=PRESENT", self.row("production", "smoke-check"))
        for row, status in ((unit, "PRESENT"), (timeout, "FAIL")):
            with self.subTest(outer_pipes=False, row=row):
                table = "\n".join(line.strip("| ") for line in (header + row).splitlines())
                self.write(SMOKE, self.smoke_report().replace("Automated tests: PASS 12/12", table))
                self.assertIn(f"status={status}", self.row("production", "smoke-check"))

    def test_smoke_checks_each_suite_and_combined_totals(self) -> None:
        header = "| Suite | Passed | Failed | Skipped | Total |\n|---|---|---|---|---|\n"
        unit = "| Unit | 12 | 0 | 0 | 12 |\n"
        integration = "| Integration | 3 | 0 | 0 | 3 |"
        for rows, status in (
            (unit + integration, "PRESENT"), (unit + integration + "\n| Total | 15 | 0 | 0 | 15 |", "PRESENT"),
            (unit + integration + "\nTotal: 15", "PRESENT"), (unit + integration + "\nTotal: 12", "NOT_ASSESSED"),
            (unit + integration + "\n| Total | 12 | 0 | 0 | 12 |", "NOT_ASSESSED"),
            (unit.replace("0 | 12", "0 | 13") + "| Integration | 3 | 0 | 0 | 2 |", "NOT_ASSESSED"),
            (unit + "| Integration | 0 | 0 | 0 | 0 |", "NOT_ASSESSED"),
            (unit + "| Integration | 3 | 0 | 1 | 4 |", "NOT_ASSESSED"),
            (unit + "| Integration | 3 | 0 | 0 |", "NOT_ASSESSED"),
            (unit + "| Integration | 3 | 0 | 0 | N/A |", "NOT_ASSESSED"),
            (unit + "| Integration | FAIL | 0 | 0 | 3 |", "FAIL"),
            (unit + "| Integration | 3 | ? | 0 | 3 |", "NOT_ASSESSED"),
            (unit + "| Integration | 3 | 1 | 0 | 4 |", "FAIL"),
            ("| Unit | 12 | 0 |\n| Integration | 3 | 1 | 0 | 4 |", "FAIL"),
        ):
            with self.subTest(rows=rows):
                self.write(SMOKE, self.smoke_report().replace("Automated tests: PASS 12/12", header + rows))
                self.assertIn(f"status={status}", self.row("polish", "smoke-check"))
        count = "9" * 5000
        table = header + f"| Unit | {count} | 0 | 0 | {count} |"
        self.write(SMOKE, self.smoke_report().replace("Automated tests: PASS 12/12", table))
        self.assertIn("status=NOT_ASSESSED", self.row("polish", "smoke-check"))

    def test_smoke_ci_must_identify_the_exact_candidate_and_its_own_result(self) -> None:
        for local in ("", "Local runner: NOT RUN — missing binary\n"):
            for details in ("(build 41, see ci.log)", "(build 42.1, see ci.log)", "(build 42-old, see ci.log)",
                            "(build 42, see ci.log)\nCI results: NOT RUN", "(build 42)\nManual: see qa.log",
                            "(build 41)\nCI Job: another (build 42, see ci.log)",
                            "(build 42, see ci.log)\nCI platform: Xbox", "(build 42, see ci.log)\nCI results: 0 passed"):
                with self.subTest(local=local, details=details):
                    job = f"CI Job: editor-tests #819 {details}"
                    self.write(SMOKE, self.smoke_report().replace("Runner: node --test (see run.log)", local + job))
                    self.assertIn("status=NOT_ASSESSED", self.row("production", "smoke-check"))
        report = self.smoke_report().replace("Runner: node --test (see run.log)",
                                            "Local runner: NOT RUN\nCI Job: editor-tests #819 (build 42, see ci.log)")
        self.write(SMOKE, report.replace("Automated tests:", "Automated tests (local):"))
        self.assertIn("status=NOT_ASSESSED", self.row("production", "smoke-check"))
        self.write(SMOKE, report.replace("NOT RUN", "NOT RUN — Tests timed out"))
        self.assertIn("status=FAIL", self.row("production", "smoke-check"))

    def test_smoke_rejects_unknown_or_ambiguous_candidate_and_performance(self) -> None:
        for old, new in (("Build ID: 42", "Build ID: N/A"), ("42", "42\nBuild ID: 43"),
                         ("Build ID: 42", "Build ID: <build>"), ("Runner: node", "Runner: node unavailable"),
                         ("node --test (see run.log)", "PASS"), ("see run.log", "build 41, see run.log"),
                         ("12/12", "12/12, build 41"), ("PC", "PC\nPlatform checks: 0 passed"),
                         ("Batch 2: PASS", "Batch 2: PASS 0/3"), ("PC", "PC\nPlatform checks: N/A"),
                         ("Platform: PC", "Platform: unavailable"), ("Environment: staging", "Environment: TBD"),
                         ("60 FPS", "60 FPS, no measurement"),
                         ("60 FPS", "target of 60 FPS"), ("60 FPS", "budget <= 16.67 ms"),
                         ("60 FPS", "target of 60 FPS with no measurement")):
            with self.subTest(new=new):
                self.write(SMOKE, self.smoke_report().replace(old, new, 1))
                self.assertIn("status=NOT_ASSESSED", self.row("polish", "smoke-check"))
        for runner in ("Runner: node --test --fail-fast", "CI configured: yes\nRunner: node --test"):
            with self.subTest(runner=runner):
                self.write(SMOKE, self.smoke_report().replace("Runner: node --test", runner))
                self.assertIn("status=PRESENT", self.row("polish", "smoke-check"))

    def test_smoke_only_verified_same_build_ci_can_cover_local_not_run(self) -> None:
        local = "Local runner: NOT RUN — missing binary\n"
        job = "CI Job: editor-tests #819 (verified same build, see ci.log)"
        for evidence, status in ((job, "PRESENT"), (job.replace("verified same build", "build 42"), "PRESENT"),
                                 ("CI Job: editor-tests #819\nBuild: 42\nResults: ci.log", "PRESENT"),
                                 (job.replace("verified same build", "build 41"), "NOT_ASSESSED"),
                                 (job.replace("verified same build", "not the same build"), "NOT_ASSESSED"),
                                 (job.replace("see ci.log", "no log available"), "NOT_ASSESSED"),
                                 (job.replace("see ci.log", "results: PASS"), "NOT_ASSESSED"),
                                 (job.replace(", see ci.log", ""), "NOT_ASSESSED"),
                                 (job + "\nLocal platform checks: NOT RUN", "NOT_ASSESSED"),
                                 (job + "\nBatch 2: NOT RUN", "NOT_ASSESSED"),
                                 (job + "\nBatch 2: FAIL", "FAIL")):
            with self.subTest(evidence=evidence):
                self.write(SMOKE, self.smoke_report().replace("Runner: node --test (see run.log)", local + evidence))
                self.assertIn(f"status={status}", self.row("production", "smoke-check"))
        report = self.smoke_report().replace("Runner: node --test (see run.log)", job)
        self.write(SMOKE, report.replace("Automated tests:", "Automated tests (local): NOT RUN — runner missing\nCI tests:"))
        self.assertIn("status=PRESENT", self.row("polish", "smoke-check"))

    def test_smoke_does_not_hide_a_failed_verification_of_the_same_build(self) -> None:
        receipt = verify_project(self.root, fast=True)
        self.write(SMOKE, self.smoke_report())
        self.assertIn("status=PRESENT", self.row("polish", "smoke-check"))
        receipt["verdict"] = "FAIL"
        receipt["capabilities"]["tests"] = "FAIL"
        self.write(".ags/state/receipt.json", json.dumps(receipt))
        self.assertIn("status=FAIL", self.row("polish", "smoke-check"))

    def test_undated_smoke_failure_is_visible_but_undated_pass_cannot_establish_readiness(self) -> None:
        path = "production/qa/smoke-latest.md"
        self.write(path, "Verdict: PASS WITH WARNINGS\nSave/load: FAIL")
        self.assertIn("status=FAIL", self.row("production", "smoke-check"))
        self.write(path, self.smoke_report())
        self.assertIn("status=NOT_ASSESSED", self.row("production", "smoke-check"))

    def test_smoke_report_requires_execution_and_measured_performance_on_current_build(self) -> None:
        report = self.smoke_report()
        for old, new in (("60 FPS", "[16.67ms]"), ("60 FPS", "target 60 FPS"), ("60 FPS", "estimated 60 FPS"),
                         ("60 FPS", "60 FPS (target only)"), ("60 FPS", "16.67ms (estimate only)"),
                         ("Runner: node --test", "Runner: N/A"), ("Runner: node --test", "CI Job: unavailable"),
                         ("Save/load: PASS", "Save/load: N/A"), ("12/12", "0/0"), ("12/12", "11/12"),
                         ("Build ID: 42", ""), ("Environment: staging", ""), ("Platform: PC", ""), (report, "Verdict: PASS")):
            with self.subTest(old=old, new=new):
                self.write(SMOKE, report.replace(old, new))
                self.assertIn("status=NOT_ASSESSED", self.row("polish", "smoke-check"))
        self.write(SMOKE, report.replace("60 FPS", "target 60 FPS, measured 16.67ms"))
        self.assertIn("status=PRESENT", self.row("polish", "smoke-check"))
        self.write(SMOKE, report + "Fail: 0\n0 skipped\nCoverage: MISSING advisory test\nReached the fail state as expected.")
        for phase in ("production", "polish"):
            row = self.row(phase, "smoke-check")
            self.assertIn("required=true", row)
            self.assertIn("status=PRESENT", row)
        self.write("src/game.js", "save()")
        self.assertIn("status=STALE", self.row("production", "smoke-check"))

    def test_smoke_report_commit_unverified_without_git(self) -> None:
        (self.root / ".git/objects").mkdir(parents=True)
        (self.root / ".git/refs").mkdir()
        self.write(".git/HEAD", "abc1234" + "0" * 33 + "\n")
        report = self.smoke_report()
        commit_only = report.replace(f"Tree hash: {compute_tree_hash(self.root)}\n", "")
        with patch.dict("os.environ", PATH=""):
            self.write(SMOKE, commit_only)
            row = self.row("polish", "smoke-check")
            self.assertIn("status=NOT_ASSESSED", row)
            self.assertIn("unverified candidate commit", row)
            self.write(SMOKE, report)
            self.assertIn("status=PRESENT", self.row("polish", "smoke-check"))

    def test_smoke_report_commit_must_match_head(self) -> None:
        if not shutil.which("git"):
            self.skipTest("git not available")
        # A detached HEAD lets git rev-parse read a candidate without creating a commit.
        (self.root / ".git/objects").mkdir(parents=True)
        (self.root / ".git/refs").mkdir()
        self.write(".git/HEAD", "abc1234" + "0" * 33 + "\n")
        report = self.smoke_report()
        commit_only = report.replace(f"Tree hash: {compute_tree_hash(self.root)}\n", "")
        self.write(SMOKE, commit_only)
        self.assertIn("status=PRESENT", self.row("polish", "smoke-check"))
        self.write(".git/HEAD", "1" * 40 + "\n")
        self.assertIn("status=STALE", self.row("polish", "smoke-check"))

    def test_cli_observes_all_seven_phases_without_writing(self) -> None:
        catalog = load_yaml(CATALOG)
        self.assertEqual(catalog.errors, [])
        phases = catalog.data["phases"]
        self.assertEqual(len(phases), 7)
        self.write("prototypes/town-concept/REPORT.md", "Tested a playable loop.")
        self.write("docs/architecture/adr-001.md", "Use a fixed timestep.")
        self.write("production/epics/town/EPIC.md", "Stories: Not yet created")
        self.write("production/gtm/store-page.md", "Catch falling stars before dawn.")
        self.write(SMOKE, "Verdict: PASS\nSave/load: FAIL")

        def snapshot() -> dict[Path, bytes]:
            return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

        before = snapshot()
        all_rows = []
        for phase, info in phases.items():
            with self.subTest(phase=phase):
                proc = subprocess.run(
                    [sys.executable, "-B", "-m", "ags", "check", "artifacts", "--phase", phase, "--root", str(self.root)],
                    cwd=REPO, text=True, encoding="utf-8", capture_output=True, check=False,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                steps = info["steps"]
                self.assertIn(f"STEPS: {len(steps)}\n", proc.stdout)
                self.assertIn(f"PHASE: {phase}\n", proc.stdout)
                self.assertEqual([line.split()[1] for line in proc.stdout.splitlines() if line.startswith("  STEP:")],
                                 [step["id"] for step in steps])
                self.assertIn(f"NO_CHECK: {proc.stdout.count('status=NO_CHECK')}\n", proc.stdout)
                all_rows.extend(line for line in proc.stdout.splitlines() if line.startswith("  STEP:"))
                if phase in ("production", "polish"):
                    self.assertRegex(proc.stdout, r"STEP: smoke-check required=true .*status=FAIL")
        combined = artifact_check(root=self.root)
        self.assertEqual(combined.returncode, 0)
        self.assertIn(f"STEPS: {sum(len(phase['steps']) for phase in phases.values())}\n", combined.stdout)
        self.assertEqual([line for line in combined.stdout.splitlines() if line.startswith("  STEP:")], all_rows)
        self.assertEqual(snapshot(), before)
