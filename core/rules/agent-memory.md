---
paths:
  - ".ags/state/**"
  - ".ags/memory/**"
---

# Agent Memory & Scratch State Rules

`.ags/state/` and `.ags/memory/` are workspace-local scratch/state locations. Never use scratch notes to bypass project design docs, ADRs, or story checkpoints.

## Session reminders and writer handoff

- Keep shared decisions, approvals and next steps in the story, governing docs and `production/session-state/active.md`. Verify them on resume. A file reservation is not evidence of completion.
- Pass a stable `session_id` on each hook. AGS deduplicates rule and persona reminders per project, harness and session in `.ags/state/hook-sessions.sqlite3`. Without a session ID, hooks share the legacy `session-rules-seen.json` list.
- For coordinated edits, also pass `task_id` or `story_id` (prefer both). Use a project-unique task ID and the story’s exact project-relative Markdown path. Hooks also accept `sessionId` and `sessionID` spellings for each ID.
- `PreToolUse` reserves the tool’s files plus any `edited_paths` (`editedPaths`) in one transaction. Supply concrete project paths, including files a shell command will change. Readers may overlap. Each task and file has one writer across harnesses. Different tasks on the same story may edit disjoint files.
- On conflict, wait for the owner or agree on separate files. After interruption, reuse the same harness and IDs. `SessionStart` and compaction show a sample of that session’s reservations. An interrupted `Stop` (`"interrupted": true`) or a session-only idle event keeps them.
- At handoff, send `Stop` with the same harness, session, task and story IDs used to claim. If the original process exited, confirm it stopped before replaying that payload via `python .ags/cli.py hook --harness <harness> Stop` on stdin. Claims do not expire. Never delete the database to take ownership.
- Hooks without a session and a task or story cannot coordinate writers. Assign one writer manually when IDs or edit paths are unavailable.

## Never Record a Temporary Absence as a Durable Fact

AGS ships as a template initialized into a fresh game repo. Early in a project, `src/` / `Assets/` / `Source/`, GDDs, or `tests/` may be absent — and every one of those absences will stop being true as the game grows.

- **Prefer recording a method over an absence state.** Record `"Verify configured engine and existing profile before profiling; return NOT ASSESSED naming missing inputs"` rather than `"This repo has no game code."`
- **If a state snapshot is recorded, state what invalidates it on the same line:**
  `INVALIDATED WHEN: project.yaml configures engine.name or code root contains game source.`
- **Never record absence of game code, assets, tests, or config as a permanent project property.**

## Disclose & Verify

- Any durable note written outside explicit story/doc deliverables must be disclosed in the response with its path.
- Before acting on a recalled note naming a file, path, setting, or count, verify the target on disk first. Memory is a starting point, never verification evidence (see `.ags/rules/skill-authoring.md`).
