"""Regression tests for session state rotation."""

import tempfile
import unittest
from pathlib import Path

from ags.checks import rotate_session_state


class TestStateRotation(unittest.TestCase):
    checkpoint = b"<!-- CHECKPOINT -->\nNext: Test jump\n<!-- /CHECKPOINT -->\n"

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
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
