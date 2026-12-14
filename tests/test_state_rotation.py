"""Regression tests for session state rotation."""

import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from ags.checks import rotate_session_state


class TestStateRotation(unittest.TestCase):
    checkpoint = b"<!-- CHECKPOINT -->\nNext: Test jump\n<!-- /CHECKPOINT -->\n"

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.active = self.root / "production/session-state/active.md"
        self.active.parent.mkdir(parents=True)
        self.logs = self.root / "production/session-logs"

    def test_lone_story_in_notes_does_not_capture_history_through_eof(self) -> None:
        notes = b"## Notes\nStory: S-12\n" + b"History line\n" * 241
        original = self.checkpoint + notes
        self.active.write_bytes(original)

        preview = rotate_session_state(dry_run=True, root=self.root)
        self.assertIn("243 lines", preview.stdout)
        self.assertEqual(self.active.read_bytes(), original)
        self.assertFalse(self.logs.exists())

        result = rotate_session_state(root=self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.active.read_bytes().startswith(self.checkpoint))
        self.assertNotIn(b"Story: S-12", self.active.read_bytes())
        self.assertNotIn(b"History line", self.active.read_bytes())
        archive, = self.logs.glob("session-state-*.md")
        self.assertTrue(archive.read_bytes().endswith(notes))

    def test_only_the_structured_legacy_card_and_pending_decision_stay_active(self) -> None:
        before = b"Story: S-11\nFinished the previous story.\n"
        card = (
            b"- **Story path:** production/epics/jump.md\n**Story Approval**: 2026-12-15\n"
            b"Scope: jump\nOut of Scope: dash\nAcceptance criteria:\n- Reach the ledge\n"
            b"Handoff Class: Mixed\nVerification Method: playtest\nPending decision: None\n"
        )
        pending = b"Pending decision: S-12, add dash?\n"
        after = b"Scope: playtest notes\n" + b"Later note\n" * 8
        self.active.write_bytes(self.checkpoint + before + card + pending + after)

        result = rotate_session_state(root=self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.active.read_bytes().startswith(self.checkpoint + card + pending))
        archive, = self.logs.glob("session-state-*.md")
        self.assertTrue(archive.read_bytes().endswith(before + after))

    def test_failed_active_replacement_restores_archive_before_retry(self) -> None:
        approval = b"Approval extract: S-12\nPending decision: None\n"
        notes = b"History line\n" * 8
        original = self.checkpoint + approval + notes
        archive = self.logs / f"session-state-{date.today()}.md"
        replace = os.replace

        def fail_active(src: Path, dest: Path) -> None:
            if dest == self.active:
                raise PermissionError("active.md locked")
            replace(src, dest)

        for prior in (None, b"", b"\xef\xbb\xbfEarlier session\r\n" + notes):
            with self.subTest(prior=prior):
                self.active.write_bytes(original)
                if prior is not None:
                    self.logs.mkdir(exist_ok=True)
                    archive.write_bytes(prior)
                with mock.patch("os.replace", side_effect=fail_active):
                    failed = rotate_session_state(root=self.root)
                self.assertEqual(failed.returncode, 1)
                self.assertIn("active.md locked", failed.stderr)
                self.assertEqual(self.active.read_bytes(), original)
                self.assertEqual(archive.read_bytes() if archive.exists() else None, prior)

                retry = rotate_session_state(root=self.root)
                self.assertEqual(retry.returncode, 0, retry.stderr)
                self.assertTrue(self.active.read_bytes().startswith(self.checkpoint + approval))
                self.assertNotIn(notes, self.active.read_bytes())
                history = archive.read_bytes()
                self.assertTrue(history.startswith(prior or b""))
                self.assertEqual(history[len(prior or b""):].count(notes), 1)
