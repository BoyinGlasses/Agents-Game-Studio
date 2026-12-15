"""Decision and Checkpoint #2 regressions for the story closure hook."""

from __future__ import annotations

import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import UUID

from ags._media_codecs import encode_png_rgba
from ags.checks import verify_project
from ags.hooks import evaluate_hook, run_hook_cli
from ags.media import check_media_all
from ags.media_workshop import synth_sfx


def review_record(story_id, receipt, media=None, *, gate="VC-VISUAL-QA", play=False):
    timestamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    record = {
        "schema_version": 1, "story_id": story_id, "run_id": receipt.get("run_id", receipt["timestamp"]),
        "tree_hash": receipt["tree_hash"], "author_id": "dev-1",
        "evidence_hash": media["media_hash"] if media else receipt["tree_hash"],
        "reviews": [{
            "gate_id": gate, "reviewer_id": "critic-2", "independent": True,
            "reviewer_role": {"AU-SOUND-BIBLE": "audio-director", "LP-CODE-REVIEW": "code-reviewer"}.get(gate, "visual-critic"),
            "verdict": "APPROVE", "timestamp": timestamp,
        }],
    }
    if play:
        record["game_maker_acceptance"] = {
            "game_maker_id": "human-3", "human": True, "played": True, "accepted": True, "timestamp": timestamp,
        }
    return record


class StoryReviewTests(unittest.TestCase):
    story_id = "production/stories/story-hud.md"
    header = "Status: In Progress\nType: UI\nHandoff Class: Player-facing\n## Test Evidence\n"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.story = self.root / self.story_id
        self.story.parent.mkdir(parents=True)
        self.story.write_text(self.header, encoding="utf-8")
        self.config = self.root / "project.yaml"
        self.config.write_text(
            "schema_version: 3\nproject:\n  stage: Production\nmodes:\n  rigor: standard\n"
            "creative:\n  strict_visual_gate: true\n", encoding="utf-8",
        )
        self.png = self.root / "production/qa/evidence/hud/screen.png"
        self.png.parent.mkdir(parents=True)
        pixels = bytes((24, 28, 44, 255)) * 320 * 135 + bytes((220, 200, 165, 255)) * 320 * 45
        self.png.write_bytes(encode_png_rgba(320, 180, pixels))
        self.receipt = verify_project(self.root, fast=True)
        self.media = check_media_all(self.root)
        self.assertEqual(self.media["verdict"], "PASS", self.media)
        self.assertIn(self.png.relative_to(self.root).as_posix(), self.media["viewport_pngs"])

    def record(self):
        return review_record(self.story_id, self.receipt, self.media, play=True)

    def proposed(self, notes, header=None):
        content = (header or self.header).replace("In Progress", "Complete") + notes
        payload = {"tool_name": "Write", "tool_input": {"file_path": self.story_id, "content": content}}
        return evaluate_hook("claude", "PreToolUse", payload, root=self.root)[0]

    def test_story_gate_requires_approved_visual_verdict(self):
        for verdict in ("APPROVE", "CONCERNS", "REJECT", "NOT ASSESSED", "FAIL", None):
            with self.subTest(verdict=verdict):
                record = self.record()
                if verdict is None:
                    del record["reviews"][0]["verdict"]
                else:
                    record["reviews"][0]["verdict"] = verdict
                result = self.proposed("Story Review: " + json.dumps(record))
                self.assertEqual(result.blocked, verdict != "APPROVE", result.message)
                if verdict and verdict != "APPROVE":
                    self.assertIn(verdict, result.message)

    def test_review_verdict_precedence_uses_structured_decisions_only(self):
        record = self.record()
        record["reviews"][0]["reviewer_id"] = "reviewer-no-2"
        result = self.proposed("Story Review: " + json.dumps(record))
        self.assertFalse(result.blocked, result.message)
        for verdict in ("NOT ASSESSED", "CONCERNS", "REJECT"):
            record["reviews"].append(dict(record["reviews"][0], verdict=verdict))
            result = self.proposed("Story Review: " + json.dumps(record))
            self.assertTrue(result.blocked, result.message)
            self.assertIn(f"review verdict is {verdict}", result.message)

    def test_record_binds_one_run_and_independent_gate_to_current_evidence(self):
        for field, invalid in (
            ("schema_version", 2), ("schema_version", True), ("story_id", "other/story-hud.md"),
            ("run_id", "old-run"), ("tree_hash", "0" * 64), ("author_id", ""),
            ("evidence_hash", self.media["media_hash"][:8]),
            ("evidence_hash", self.media["media_hash"][:8] + "0" * 56), ("reviews", []),
            ("gate_id", "AU-SOUND-BIBLE"), ("reviewer_role", "art-ux-director"),
            ("reviewer_id", "DEV-1"), ("reviewer_id", " "), ("independent", False), ("independent", 1),
            ("timestamp", "unknown"), ("timestamp", "2000-01-01T00:00:00Z"), ("timestamp", "2999-01-01T00:00:00Z"),
        ):
            with self.subTest(field=field, invalid=invalid):
                record = self.record()
                target = record if field in record else record["reviews"][0]
                target[field] = invalid
                text = "Story Review: " + json.dumps(record) + "\nWAIVED_VISUAL: no GPU on CI"
                self.assertTrue(self.proposed(text).blocked)

    def test_prose_duplicate_or_conflicting_decisions_cannot_approve(self):
        record = self.record()
        valid = "Story Review: " + json.dumps(record)
        for note in ("No concerns", "No findings", "No changes required"):
            with self.subTest(note=note):
                self.assertFalse(self.proposed(valid + "\nCode Review: " + note).blocked)
        legacy = f"VC-VISUAL-QA: APPROVE ({self.media['media_hash'][:8]})"
        record["reviews"].append(dict(record["reviews"][0], verdict="REJECT"))
        for notes in (
            legacy, legacy + "\nWAIVED_VISUAL: no GPU on CI", valid + "\nVC-VISUAL-QA: REJECT",
            valid + "\nGame-maker Play: Pending", valid + "\nStory Review: malformed",
            valid + "\n- **VC-VISUAL-QA**: `NOT ASSESSED`", valid + "\n- **Accepted By Game Maker**: No",
            valid + "\n## Sign-Off\nLF-LOOKDEV-JUICE: CONCERNS", valid + "\nVerdict: BLOCKED",
            valid + "\nGame-maker Play: N/A", valid + "\nGame-maker Play: NOT VERIFIED",
            valid + "\n- **Game-maker Play**: [Pending]", valid + "\nAccepted By Game Maker: [No]",
            valid + "\nReview: [REJECT]", valid + "\nVC-VISUAL-QA: `[REJECT]`",
            valid + "\nReviewer: [REJECT]", valid + "\nReviewer Decision: [REJECT]", valid + "\nGame-maker: [Pending]",
            valid + "\nGame-maker Play: [N/A]", valid + "\nCode Review: [APPROVE] / [REJECT]",
            valid + "\nReview: REJECT", valid + "\nVC-VISUAL-QA: APPROVE / REJECT",
            valid + "\n## Sign-Off\n" + valid.replace("APPROVE", "REJECT"),
            "```\n" + valid + "\n```", "<!--\n" + valid + "\n-->",
            valid + "\n" + valid, valid.replace('"verdict":', '"verdict":"REJECT", "verdict":'),
            "Story Review: " + json.dumps(record), "## Dependencies\n" + valid,
        ):
            with self.subTest(notes=notes[-60:]):
                self.assertTrue(self.proposed(notes).blocked)

    def test_shorter_nested_fence_cannot_expose_a_review_example(self):
        valid = "Story Review: " + json.dumps(self.record())
        for char in ("`", "~"):
            with self.subTest(char=char):
                example = f"{char * 4}markdown\n{char * 3}text\n{valid}\n{char * 3}\n{char * 4}\n"
                self.assertTrue(self.proposed(example).blocked)
                self.assertFalse(self.proposed(example + valid).blocked)

    def test_markdown_status_and_verdict_only_edits_recheck_completion(self):
        record = "Story Review: " + json.dumps(self.record())
        header = self.header.replace("Status: In Progress", "- **Status:** `In Progress`")
        self.assertTrue(self.proposed(record.replace("APPROVE", "REJECT"), header).blocked)
        self.assertFalse(self.proposed(record, header).blocked)
        self.story.write_text(header.replace("In Progress", "Complete") + record, encoding="utf-8")
        edit = {"tool_name": "Edit", "tool_input": {
            "file_path": self.story_id, "old_string": "APPROVE", "new_string": "REJECT"}}
        self.assertTrue(evaluate_hook("claude", "PreToolUse", edit, root=self.root)[0].blocked)
        self.assertFalse(evaluate_hook("claude", "PostToolUse", edit, root=self.root)[0].blocked)

    def test_visible_markdown_decisions_on_proposed_and_saved_stories(self):
        review = "Story Review: " + json.dumps(self.record()) + "\n## Completion Notes\n"
        clean = "- **Code Review**: `No blocking findings`"
        reject = "- **VC-VISUAL-QA**:\n  `REJECT`"
        edit = {"tool_name": "Edit", "tool_input": {
            "file_path": self.story_id, "old_string": "Status: In Progress", "new_string": "Status: Complete"}}
        for notes, blocked in (
            (reject, True), ("- **Game-maker Play**:\n  `Pending`", True),
            ("* **Game-maker Play:**\r\n  [N/A]", True), ("Reviewer Decision:\n  **CONCERNS**", True),
            ("Game maker Play:\nN/A", True), ("Accepted By Game Maker:\nN/A", True),
            ("VC-VISUAL-QA:\nREJECT", True), ("Code Review:\nNo blocking findings", False),
            ("- **Status**:\n  `In Progress`", True), ("Verdict:\n  [APPROVE] / [REJECT]", True),
            ("VC-VISUAL-QA: _REJECT_", True), ("VC-VISUAL-QA: **_REJECT_**", True),
            ("_Reviewer Decision_: __CONCERNS__", True), ("Review: _NOT_ASSESSED_", True),
            ("Game-maker Play: _Pending_", True), ("- **Game-maker Play**:\n  _Pending_", True),
            ("Game-maker Play: _N/A_", True), ("Accepted By Game Maker: _No_", True),
            ("Code Review: No concerns / REJECT", True), ("Code Review: _No concerns_ / _REJECT_", True),
            ("VC-VISUAL-QA: APPROVE / LP-CODE-REVIEW: _REJECT_", True),
            ("Code Review: No findings, REJECT", True), ("Code Review: REJECT / No concerns", True),
            ("Code Review: No changes required / CHANGES REQUIRED", True),
            ("Code Review: APPROVED WITH SUGGESTIONS / CONCERNS", True),
            (clean, False), (clean + ".", False), ("- **Code Review:**\n  `No blocking findings.`", False),
            ("Code Review: _No blocking findings_", False), ("Code Review: **No concerns**", False),
            ("Code Review: No issues / No blockers / No findings / No changes required", False),
            ("Code Review: APPROVE / No blocking findings", False),
            ("Code Review: APPROVED WITH SUGGESTIONS", False),
            (clean + " / REJECT", True), (clean + "\n" + reject, True),
            (f"<!--\n{reject}\n-->\n~~~md\n{reject}\n~~~", False),
            ("> ```md\n> VC-VISUAL-QA: _REJECT_\n> ```", False),
        ):
            for event in ("PreToolUse", "PostToolUse"):
                with self.subTest(notes=notes, event=event):
                    header = self.header if event == "PreToolUse" else self.header.replace("In Progress", "Complete")
                    self.story.write_text(header + review + notes, encoding="utf-8", newline="")
                    result = evaluate_hook("claude", event, edit, root=self.root)[0]
                    self.assertEqual(result.blocked, blocked, result.message)
        self.assertTrue(self.proposed(clean).blocked)

    def test_wrapped_handoff_matches_approval_and_still_requires_play(self):
        active = self.root / "production/session-state/active.md"
        active.parent.mkdir(parents=True)
        card = f"## Approval Extract\nStory: {self.story_id}\n- **Handoff Class**:\n  `Player-facing`\n"
        active.write_text(card, encoding="utf-8")
        header = self.header.replace("Handoff Class: Player-facing", "- **Handoff Class:**\n  `Player-facing`")
        self.story.write_text(header, encoding="utf-8")
        reviewed = "Story Review: " + json.dumps(self.record())
        result = self.proposed(reviewed, header)
        self.assertFalse(result.blocked, result.message)
        no_play = review_record(self.story_id, self.receipt, self.media)
        self.assertTrue(self.proposed("Story Review: " + json.dumps(no_play), header).blocked)
        active.write_text(card.replace("Player-facing", "Mixed"), encoding="utf-8")
        self.assertIn("approval drift", self.proposed(reviewed, header).message)

    def test_wrapped_saved_type_retains_visual_gate_on_reclassification(self):
        header = self.header.replace("UI", "Logic").replace("Player-facing", "Technical")
        reviewed = "Story Review: " + json.dumps(review_record(self.story_id, self.receipt, gate="LP-CODE-REVIEW"))
        reviewed += "\nAccepted By Game Maker: Yes"
        for field in (
            "- **Type**:\n  `UI`", "* **Story Type:**\n  **UI** (HUD)", "- **Type:** **UI**",
            "> **Type**: `UI`", "> **Type**:\n>   `UI`",
            "Handoff Class:\nType:\n  UI", "Type:\nType:\n  UI",
        ):
            with self.subTest(field=field):
                self.story.write_text(header.replace("Type: Logic", field), encoding="utf-8")
                result = self.proposed(reviewed, header)
                self.assertTrue(result.blocked, result.message)
                self.assertIn("branch=visual_ui_player", result.message)
                self.assertIn("evidence_hash", result.message)

    def test_full_rigor_requires_visible_active_status(self):
        self.config.write_text("schema_version: 3\nengine:\n  name: Web\nmodes:\n  rigor: full\n", encoding="utf-8")
        edit = {"tool_name": "Write", "tool_input": {"file_path": "src/hud.js", "content": "export const score = 0;"}}
        wrapped = "- **Status**:\n  `In Progress`"
        for text, blocked in (
            (wrapped, False), ("- **Status:**\r\n  **In Progress**", False),
            ("> **Status**: In Progress", False), ("> **Status**:\n>   `In Progress`", False),
            ("Status: Ready\n<!--\nStatus: In Progress\n-->", True), ("```md\nStatus: In Progress\n```", True),
            ("Status:\n~~~md\nReady\n~~~\nIn Progress", True), ("Status: Complete\n" + wrapped, True),
            ("> **Status**: Complete\n" + wrapped, True),
            ("> ```md\n> Status: In Progress\n> ```", True),
        ):
            with self.subTest(text=text):
                self.story.write_text(text, encoding="utf-8", newline="")
                result = evaluate_hook("claude", "PreToolUse", edit, root=self.root)[0]
                self.assertEqual(result.blocked, blocked, result.message)

    def test_human_play_and_acceptance_are_distinct_from_independent_review(self):
        for handoff in ("Player-facing", "Mixed"):
            header = self.header.replace("Player-facing", handoff)
            self.story.write_text(header, encoding="utf-8")
            for field, value in ((None, None), ("game_maker_id", "critic-2"), ("game_maker_id", "dev-1"),
                                 ("human", False), ("played", False),
                                 ("accepted", "true"), ("timestamp", "2000-01-01T00:00:00Z")):
                with self.subTest(handoff=handoff, field=field):
                    record = self.record()
                    if field:
                        record["game_maker_acceptance"][field] = value
                    else:
                        del record["game_maker_acceptance"]
                    self.assertTrue(self.proposed("Story Review: " + json.dumps(record), header).blocked)
            self.assertFalse(self.proposed("Story Review: " + json.dumps(self.record()), header).blocked)

    def test_play_still_required_for_non_visual_mixed_and_disabled_visual_gate(self):
        for handoff, strict in (("Mixed", True), ("Player-facing", False)):
            with self.subTest(handoff=handoff):
                if not strict:
                    self.config.write_text("schema_version: 3\ncreative:\n  strict_visual_gate: false\n", encoding="utf-8")
                receipt = verify_project(self.root, fast=True)
                header = self.header.replace("UI", "Logic").replace("Player-facing", handoff)
                self.story.write_text(header, encoding="utf-8")
                self.assertTrue(self.proposed("Accepted By Game Maker: yes\n", header).blocked)
                record = review_record(self.story_id, receipt, gate="LP-CODE-REVIEW", play=True)
                self.assertFalse(self.proposed("Story Review: " + json.dumps(record), header).blocked)
                del record["game_maker_acceptance"]
                self.assertTrue(self.proposed("Story Review: " + json.dumps(record), header).blocked)

    def test_technical_review_and_same_write_handoff_downgrade(self):
        header = self.header.replace("UI", "Logic").replace("Player-facing", "Technical")
        record = review_record(self.story_id, self.receipt, gate="LP-CODE-REVIEW")
        text = "Story Review: " + json.dumps(record)
        self.story.write_text(header, encoding="utf-8")
        self.assertTrue(self.proposed("", header).blocked)
        missing = self.proposed(text, header)
        self.assertTrue(missing.blocked, missing.message)
        self.assertIn("Accepted By Game Maker", missing.message)
        text += "\nAccepted By Game Maker: Yes"
        self.assertFalse(self.proposed(text, header).blocked)
        self.assertTrue(self.proposed(text, header + "Handoff Class: Mixed\n").blocked)
        self.story.write_text(header.replace("Technical", "Mixed"), encoding="utf-8")
        self.assertTrue(self.proposed(text, header).blocked)

    def test_earlier_handoff_downgrade_conflicts_with_latest_matching_approval(self):
        active = self.root / "production/session-state/active.md"
        active.parent.mkdir(parents=True)
        for story_id in (self.story_id, "production/epics/jump.md"):
            with self.subTest(story=story_id):
                approval = (
                    f"## Approval Extract\nStory: {story_id}\n**Story Approval**: 2026-12-15\n"
                    "Scope: jump\nOut of Scope: dash\nAcceptance criteria:\n- Jump clears ledge\n"
                    "Handoff Class: Mixed\nVerification Method: playtest\nPending decision: None\n"
                )
                technical = approval.replace("Mixed", "Technical")
                other = technical.replace(story_id, "production/stories/other.md")
                notes = f"## Notes\nStory: {story_id}\nHandoff Class: Technical\n"
                active.write_text(technical + approval + other + notes, encoding="utf-8")
                story = self.root / story_id
                story.parent.mkdir(parents=True, exist_ok=True)
                record = review_record(story_id, self.receipt, gate="LP-CODE-REVIEW")
                header = self.header.replace("UI", "Logic").replace("Player-facing", "Technical")
                body = header + "Story Review: " + json.dumps(record) + "\nAccepted By Game Maker: Yes"
                edit = {"tool_name": "Edit", "tool_input": {
                    "file_path": story_id, "old_string": "In Progress", "new_string": "Complete"}}
                for event in ("PreToolUse", "PostToolUse"):
                    story.write_text(body if event == "PreToolUse" else body.replace("In Progress", "Complete"), encoding="utf-8")
                    result = evaluate_hook("claude", event, edit, root=self.root)[0]
                    self.assertTrue(result.blocked, result.message)
                    self.assertIn("story approval drift", result.message)
                active.write_text(approval + technical + other.replace("Technical", "Mixed")
                                  + notes.replace("Technical", "Mixed"), encoding="utf-8")
                self.assertFalse(evaluate_hook("claude", "PostToolUse", edit, root=self.root)[0].blocked)

    def test_approval_card_goal_preserves_exact_story_path_matching(self):
        active = self.root / "production/session-state/active.md"
        active.parent.mkdir(parents=True)
        header = self.header.replace("UI", "Logic").replace("Player-facing", "Technical")
        reviewed = "Story Review: " + json.dumps(review_record(self.story_id, self.receipt, gate="LP-CODE-REVIEW"))
        body = header + reviewed + "\nAccepted By Game Maker: Yes"
        edit = {"tool_name": "Edit", "tool_input": {
            "file_path": self.story_id, "old_string": "In Progress", "new_string": "Complete"}}
        for story, handoff, blocked in (
            (self.story_id, "Mixed", True),
            (self.story_id + " — Update the score", "Mixed", True),
            (f"`./{self.story_id}` — Update the score", "Mixed", True),
            (self.story_id + " — Update the score", "Technical", False),
            (self.story_id + ".backup — Update the score", "Mixed", False),
            (self.story_id.replace("story-hud", "story-hud-other") + " — Update the score", "Mixed", False),
            ("other/" + self.story_id + " — Update the score", "Mixed", False),
            ("production/stories/story-other.md — Follow " + self.story_id, "Mixed", False),
        ):
            active.write_text(
                f"## Approval Extract\nStory: {story}\n**Story Approval**: 2026-12-15\n"
                f"Handoff Class: {handoff}\nPending decision: None\n", encoding="utf-8",
            )
            for event in ("PreToolUse", "PostToolUse"):
                with self.subTest(story=story, handoff=handoff, event=event):
                    self.story.write_text(body if event == "PreToolUse" else body.replace("In Progress", "Complete"), encoding="utf-8")
                    result = evaluate_hook("claude", event, edit, root=self.root)[0]
                    self.assertEqual(result.blocked, blocked, result.message)
                    if blocked:
                        self.assertIn("story approval drift", result.message)

    def test_player_facing_audio_needs_two_approvals_and_an_audio_check(self):
        header = self.header.replace("UI", "Audio")
        self.story.write_text(header, encoding="utf-8")

        def pair():
            record = review_record(self.story_id, self.receipt, self.media, gate="LF-LOOKDEV-JUICE", play=True)
            record["reviews"].append(dict(record["reviews"][0], reviewer_id="audio-4",
                                          gate_id="AU-SOUND-BIBLE", reviewer_role="audio-director"))
            return record

        self.assertTrue(self.proposed("Story Review: " + json.dumps(pair()), header).blocked)
        synth_sfx("ui_hover", "assets/audio/hover.wav", root=self.root)
        self.receipt = verify_project(self.root, fast=True)
        self.media = check_media_all(self.root)
        record = pair()
        self.assertFalse(self.proposed("Story Review: " + json.dumps(record), header).blocked)
        for i in (0, 1):
            with self.subTest(gate=record["reviews"][i]["gate_id"]):
                one = dict(record, reviews=[record["reviews"][i]])
                self.assertTrue(self.proposed("Story Review: " + json.dumps(one), header).blocked)
                negative = pair()
                negative["reviews"][i]["verdict"] = "NOT ASSESSED"
                self.assertTrue(self.proposed("Story Review: " + json.dumps(negative), header).blocked)

    def test_silencing_or_removing_checked_audio_under_evidence_stales_review(self):
        header = self.header.replace("UI", "Audio").replace("Player-facing", "Technical")
        self.story.write_text(header, encoding="utf-8")
        audio = self.png.with_name("hover.wav")
        synth_sfx("ui_hover", audio, root=self.root)
        media = check_media_all(self.root)
        record = review_record(self.story_id, self.receipt, media, gate="AU-SOUND-BIBLE")
        reviewed = "Story Review: " + json.dumps(record) + "\nAccepted By Game Maker: Yes"
        self.assertFalse(self.proposed(reviewed, header).blocked)
        wav = audio.read_bytes()
        audio.write_bytes(wav[:44] + bytes(len(wav) - 44))
        for change in ("silenced", "removed"):
            with self.subTest(change=change):
                if change == "removed":
                    audio.unlink()
                result = self.proposed(reviewed, header)
                self.assertTrue(result.blocked, result.message)
                self.assertIn("media_hash is stale", result.message)

    def test_same_second_verification_requires_a_new_review_run_id(self):
        with patch("ags.checks._dt") as clock:
            clock.datetime.now.return_value = dt.datetime.now(dt.timezone.utc)
            first = verify_project(self.root, fast=True)
            record = review_record(self.story_id, first, self.media, play=True)
            self.assertFalse(self.proposed("Story Review: " + json.dumps(record)).blocked)
            second = verify_project(self.root, fast=True)
        self.assertEqual(first["timestamp"], second["timestamp"])
        self.assertTrue(self.proposed("Story Review: " + json.dumps(record)).blocked)
        self.assertNotEqual(first["run_id"], second["run_id"])
        self.assertEqual(UUID(second["run_id"]).version, 4)
        record["run_id"] = second["timestamp"]
        self.assertTrue(self.proposed("Story Review: " + json.dumps(record)).blocked)
        record["run_id"] = second["run_id"]
        self.assertFalse(self.proposed("Story Review: " + json.dumps(record)).blocked)

    def test_timestamp_binds_only_legacy_receipts_without_run_id(self):
        legacy = self.receipt.copy()
        legacy.pop("run_id", None)
        reviewed = "Story Review: " + json.dumps(review_record(self.story_id, legacy, self.media, play=True))
        for change in ({}, {"run_id": ""}, {"run_id": None}, {"timestamp": "2000-01-01T00:00:00Z"}):
            with self.subTest(change=change):
                (self.root / ".ags/state/receipt.json").write_text(json.dumps(legacy | change), encoding="utf-8")
                self.assertEqual(self.proposed(reviewed).blocked, bool(change))

    def test_replaced_or_stale_receipts_and_removed_waivers_do_not_count(self):
        approved = "Story Review: " + json.dumps(self.record())
        state = self.root / ".ags/state"
        for name, original, change in (
            ("receipt.json", self.receipt, {"timestamp": "2999-01-01T00:00:00Z"}),
            ("receipt.json", self.receipt, {"invalidated": True}),
            ("receipt.json", self.receipt, {"checks": [{"status": "FAIL"}]}),
            ("receipt.json", self.receipt, {"verification_tier": "FULL"}),
            ("receipt.json", self.receipt, {"verification_tier": "FULL", "capabilities": {}}),
            ("receipt.json", self.receipt, {"verification_tier": "FULL", "capabilities": {"tests": "PASS"}}),
            ("receipt.json", self.receipt, {"schema_version": 99}),
            ("receipt.json", self.receipt, {"story_id": "other/story-hud.md"}),
            ("receipt.json", self.receipt, {"capabilities": {"tests": "FAIL"}}),
            ("receipt.json", self.receipt, {"run_id": "new-run"}),
            ("receipt.json", self.receipt, {"verdict": "FAIL"}),
            ("media-receipt.json", self.media, {"run_id": "other-run"}),
            ("media-receipt.json", self.media, {"story_id": "other/story-hud.md"}),
            ("media-receipt.json", self.media, {"scope": "file"}),
            ("media-receipt.json", self.media, {"verdict": "FAIL"}),
            ("media-receipt.json", self.media, {"checks": [{"status": "FAIL"}]}),
            ("media-receipt.json", self.media, {"generated_at": "2999-01-01T00:00:00Z"}),
        ):
            with self.subTest(name=name, change=change):
                path = state / name
                path.write_text(json.dumps(dict(original, **change)), encoding="utf-8")
                self.assertTrue(self.proposed(approved + "\nWAIVED_VISUAL: no GPU\nNOT VERIFIED: headless CI").blocked)
                path.write_text(json.dumps(original), encoding="utf-8")
        self.png.unlink()
        self.assertTrue(self.proposed(approved + "\nWAIVED_VISUAL: no GPU").blocked)
        empty = check_media_all(self.root)
        self.assertEqual(empty["verdict"], "NOT_ASSESSED")
        waiver = "WAIVED_VISUAL: headless CI without display\n"
        self.story.write_text(self.header + waiver, encoding="utf-8")
        reviewed = "Story Review: " + json.dumps(review_record(self.story_id, self.receipt, empty, gate="LP-CODE-REVIEW", play=True))
        self.assertTrue(self.proposed(reviewed).blocked)
        self.assertTrue(self.proposed("WAIVED_VISUAL: [reason]\n" + reviewed).blocked)
        self.assertTrue(self.proposed(waiver + approved).blocked)
        self.assertTrue(self.proposed(waiver).blocked)
        waived = self.proposed(waiver + reviewed)
        self.assertFalse(waived.blocked, waived.message)
        self.assertIn("WAIVED_VISUAL", waived.message)

    def test_only_current_visible_rationales_can_waive_missing_viewport(self):
        self.png.rename(self.png.with_name("hud_contact.png"))
        media = check_media_all(self.root)
        self.assertIn(media["verdict"], ("PASS", "WARN"), media)
        self.assertFalse(media["viewport_pngs"])
        record = review_record(self.story_id, self.receipt, media, gate="LP-CODE-REVIEW", play=True)
        reviewed = "Story Review: " + json.dumps(record)
        waiver = "WAIVED_VISUAL: headless CI"
        for line in ("", "Note: can use " + waiver, "<!-- " + waiver + " -->", "```\n" + waiver + "\n```",
                     "WAIVED_VISUAL: `<reason>`", "WAIVED_VISUAL: ...", "WAIVED_VISUAL: **TODO**"):
            with self.subTest(line=line):
                self.assertTrue(self.proposed(reviewed + "\n" + line).blocked)
        result = self.proposed(reviewed + "\n" + waiver)
        self.assertFalse(result.blocked, result.message)
        record["reviews"][0]["verdict"] = "REJECT"
        self.assertTrue(self.proposed("Story Review: " + json.dumps(record) + "\n" + waiver).blocked)

    def test_explicit_run_id_and_post_write_missing_file(self):
        record = self.record()
        record["run_id"] = "run-2"
        for data, name in ((self.receipt, "receipt.json"), (self.media, "media-receipt.json")):
            (self.root / ".ags/state" / name).write_text(json.dumps(dict(data, run_id="run-2")), encoding="utf-8")
        text = "Story Review: " + json.dumps(record)
        self.assertFalse(self.proposed(text).blocked)
        self.story.write_text(self.header.replace("In Progress", "Complete") + text.replace("APPROVE", "REJECT"), encoding="utf-8")
        path_only = {"tool_input": {"file_path": self.story_id}}
        self.assertTrue(evaluate_hook("claude", "story_gate", path_only, root=self.root)[0].blocked)
        self.story.unlink()
        content = self.header.replace("In Progress", "Complete") + text
        payload = {"tool_name": "Write", "tool_input": {"file_path": self.story_id, "content": content}}
        self.assertTrue(evaluate_hook("claude", "PostToolUse", payload, root=self.root)[0].blocked)
        edit = {"tool_name": "Edit", "tool_input": {
            "file_path": self.story_id, "old_string": "In Progress", "new_string": "Complete"}}
        result = evaluate_hook("claude", "PostToolUse", edit, root=self.root)[0]
        self.assertTrue(result.blocked, result.message)
        self.assertIn("missing saved story", result.message)

    def test_pre_write_uses_proposal_and_post_write_reads_disk_across_harnesses(self):
        for old in ("Status: In Progress", "> **Status**: In Progress", "> **Status**: `In Progress`",
                    "> **Status**:\n>   `In Progress`"):
            new = old.replace("In Progress", "Complete")
            patch_lines = "\n".join("-" + line for line in old.splitlines()) + "\n" + "\n".join("+" + line for line in new.splitlines())
            payloads = {
                "codex": {"tool_name": "apply_patch", "tool_input": {
                    "command": f"*** Begin Patch\n*** Update File: {self.story_id}\n@@\n{patch_lines}\n*** End Patch"}},
                "claude": {"tool_name": "Edit", "tool_input": {
                    "file_path": self.story_id, "old_string": old, "new_string": new}},
                "opencode": {"tool": "edit", "input": {"filePath": self.story_id, "oldString": old, "newString": new}},
                "antigravity": {"toolCall": {"name": "edit_file", "args": {
                    "Path": self.story_id, "Target": old, "Replacement": new}}},
            }
            for harness, payload in payloads.items():
                for verdict in ("APPROVE", "CONCERNS", "REJECT", "NOT ASSESSED", None):
                    record = self.record()
                    if verdict:
                        record["reviews"][0]["verdict"] = verdict
                    else:
                        del record["reviews"][0]["verdict"]
                    body = self.header.replace("Status: In Progress", old) + "Story Review: " + json.dumps(record)
                    for event in ("PreToolUse", "PostToolUse"):
                        with self.subTest(status=old, harness=harness, event=event, verdict=verdict):
                            self.story.write_text(body if event == "PreToolUse" else body.replace(old, new), encoding="utf-8")
                            rc, out, err = run_hook_cli(harness, event, json.dumps(payload), root=self.root)
                            self.assertEqual(rc, 2 if harness == "claude" and verdict != "APPROVE" else 0, err)
                            self.assertEqual("BLOCKED by story_gate" in out + err, verdict != "APPROVE", out + err)

    def test_post_write_never_accepts_the_payload_over_the_saved_story(self):
        approved = self.header.replace("In Progress", "Complete") + "Story Review: " + json.dumps(self.record())
        rejected = approved.replace("APPROVE", "REJECT")
        for disk, proposal, blocked in ((approved, rejected, False), (rejected, approved, True)):
            self.story.write_text(disk, encoding="utf-8")
            payload = {"tool_name": "Write", "tool_input": {"file_path": self.story_id, "content": proposal}}
            pre, _ = evaluate_hook("claude", "PreToolUse", payload, root=self.root)
            post, _ = evaluate_hook("claude", "PostToolUse", payload, root=self.root)
            self.assertEqual(pre.blocked, not blocked, pre.message)
            self.assertEqual(post.blocked, blocked, post.message)

    def test_unrelated_not_assessed_media_does_not_block_visual_story_but_blocks_audio_story(self):
        ogg = self.root / "assets/audio/bgm_menu.ogg"
        ogg.parent.mkdir(parents=True, exist_ok=True)
        ogg.write_bytes(b"OggS" + b"\x00" * 24 + b"OpusHead" + b"\x00" * 40)
        with patch("ags._media_codecs.shutil.which", return_value=None):
            media = check_media_all(self.root)
        self.assertEqual(media["verdict"], "NOT_ASSESSED")
        self.receipt = verify_project(self.root, fast=True)
        # Visual/UI story with valid PASS viewport PNG passes despite unrelated NOT_ASSESSED .ogg
        ui_record = review_record(self.story_id, self.receipt, media, play=True)
        res_ui = self.proposed("Story Review: " + json.dumps(ui_record))
        self.assertFalse(res_ui.blocked, res_ui.message)
        # Forged verdict=PASS when a check is NOT_ASSESSED is still rejected
        forged = dict(media, verdict="PASS")
        (self.root / ".ags/state/media-receipt.json").write_text(json.dumps(forged), encoding="utf-8")
        self.assertTrue(self.proposed("Story Review: " + json.dumps(ui_record)).blocked)
        (self.root / ".ags/state/media-receipt.json").write_text(json.dumps(media), encoding="utf-8")
        # Audio story MUST block when the only audio check is NOT_ASSESSED
        audio_header = self.header.replace("UI", "Audio").replace("Player-facing", "Technical")
        self.story.write_text(audio_header, encoding="utf-8")
        audio_record = review_record(self.story_id, self.receipt, media, gate="AU-SOUND-BIBLE")
        res_audio = self.proposed("Story Review: " + json.dumps(audio_record) + "\nAccepted By Game Maker: Yes", audio_header)
        self.assertTrue(res_audio.blocked, res_audio.message)
        self.assertIn("PASS/WARN audio check", res_audio.message)
        # Adding a passing WAV allows the Audio story while unrelated .ogg stays NOT_ASSESSED
        synth_sfx("ui_hover", "assets/audio/sfx_ui_hover.wav", root=self.root)
        with patch("ags._media_codecs.shutil.which", return_value=None):
            media2 = check_media_all(self.root)
        self.assertEqual(media2["verdict"], "NOT_ASSESSED")
        self.receipt = verify_project(self.root, fast=True)
        audio_record2 = review_record(self.story_id, self.receipt, media2, gate="AU-SOUND-BIBLE")
        res_audio2 = self.proposed("Story Review: " + json.dumps(audio_record2) + "\nAccepted By Game Maker: Yes", audio_header)
        self.assertFalse(res_audio2.blocked, res_audio2.message)

    def test_story_media_rejects_pass_warn_verdict_contradictions(self):
        # All checks PASS -> forged verdict=WARN must be rejected
        forged_warn = dict(self.media, verdict="WARN")
        (self.root / ".ags/state/media-receipt.json").write_text(json.dumps(forged_warn), encoding="utf-8")
        res_w = self.proposed("Story Review: " + json.dumps(review_record(self.story_id, self.receipt, forged_warn, play=True)))
        self.assertTrue(res_w.blocked, res_w.message)
        self.assertIn("contradictory media checks", res_w.message)
        # Check status WARN -> forged verdict=PASS must be rejected
        warn_checks = [dict(c, status="WARN") if i == 0 else dict(c) for i, c in enumerate(self.media["checks"])]
        forged_pass = dict(self.media, verdict="PASS", checks=warn_checks)
        (self.root / ".ags/state/media-receipt.json").write_text(json.dumps(forged_pass), encoding="utf-8")
        res_p = self.proposed("Story Review: " + json.dumps(review_record(self.story_id, self.receipt, forged_pass, play=True)))
        self.assertTrue(res_p.blocked, res_p.message)
        self.assertIn("contradictory media checks", res_p.message)
