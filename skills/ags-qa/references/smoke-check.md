# Smoke Check (`ags-qa smoke-check`)

Critical-path build health gate between implementation completion and QA hand-off. A build that fails a blocking smoke check does not proceed to QA.

**Output:** `production/qa/smoke-[date].md` — record the run date, build ID, commit, platform, mode, and environment. Keep staging and production results separate. A staging pass neither authorizes nor proves production deployment. Re-run on a changed candidate.

---

## Policy Axes & Arguments

- **Save/load or other data integrity failures always block hand-off**, regardless of mode, batch, `qa.level`, or `testing.strict.config`. Preserve known failures even when a later check cannot run.
- **`qa.level`** makes smoke optional at `minimal` outside mandatory phase gates, required before phase transitions at `standard`, and required before every commit at `full`. At `minimal`, only failures unrelated to data integrity may be advisory.
- **`testing.strict.config`** (resolved by `preflight` when `qa.level` is `standard` or `full`):
  1. Check `testing.strict.config` (`true` -> blocking, `false` -> advisory; any value other than `true`/`false` is treated as unset and surfaced to the user).
  2. Else check plain boolean `testing.strict`.
  3. Else default to **blocking** (build-health gate strict default).
  - Note: `NOT ASSESSED` is **never** governed by `testing.strict.config` — an unrun check cannot become advisory-fine.
- **Arguments** support `sprint` (default) or `quick` (diagnostic only, skips Phase 3 and Batch 3), optionally paired with `--platform pc | console | mobile | all`. Use `sprint` for a complete gate verdict.

---

## Phase 1: Detect Test Setup & Config Coherence

1. **Config coherence (run first)**:
   ```bash
   python .ags/cli.py check coherence
   ```
   Include all `[DIFFERS]` lines in the report's Environment section so mismatched `engine.version`, rendering, or `commands.*` presets are surfaced immediately.
2. **Verify actual game test files exist**:
   Search `tests/unit/`, `tests/integration/`, and `tests/smoke/` for real test files (do **not** gate on `tests/` directory existence alone, because `ags-qa test-setup` creates placeholder files).
   If zero game test files exist, **deliver verdict `NOT ASSESSED — no game tests found`** under `tests/{unit,integration,smoke}` and stop, routing to `ags-qa test-setup`.
3. **Inspect CI, engine, smoke checklist, and QA plan**:
   - Check `.github/workflows/` for test workflows. File presence, `check artifacts` reporting `PRESENT`, and a static `.ags/state/receipt.json` cannot establish execution.
   - Read `engine.name` from `preflight` (`project.yaml` plus legacy technical-preferences fallback if present).
   - Locate `production/qa/smoke-tests.md` or `tests/smoke/`.
   - Locate most recent `production/qa/qa-plan-*.md`.
   - Report: `"Environment: [engine]. Game tests: [N]. CI configured: [yes / no]. QA plan: [path / not found]."`

---

## Phase 2: Run Automated Tests

Run headless tests according to the resolved engine:

- **Godot 4**:
  `godot --headless --script tests/gdunit4_runner.gd` (fallback `godot --headless -s addons/gdunit4/GdUnitRunner.gd`).
- **Unity**:
  First verify `com.unity.test-framework` exists in `Packages/manifest.json` (projects missing it hang rather than failing cleanly). If absent, report **`NOT ASSESSED — Unity Test Framework not installed`** with fix (`add com.unity.test-framework to Packages/manifest.json`) and stop without reading stale `test-results/` XML.
  If present, execute with explicit timeout:
  `timeout 900 "<Unity.exe>" -batchmode -runTests -projectPath . -testPlatform EditMode -testResults test-results/results.xml`
  Parse `<test-run>` `passed` and `failed` attributes. **Exit code 124 (timeout) is a gate `FAIL`.**
- **Unreal Engine**:
  Check `Saved/Logs/` for automation test logs (`test` / `automation`) from this build. If none exist, record `NOT RUN` and request results from Session Frontend or CI.
- **Unconfigured engine** — report `NOT ASSESSED` and direct to `ags-settings`.
- **Missing runner / binary** — record `NOT RUN — [reason]` and `NOT ASSESSED`. An IDE/CI run can fill the gap only if its log or results show the required runner executed the suite on the same build. A verbal assurance cannot establish a pass.

Cite the runner command or job and its results file or log. Extract total run, passing count, failing count, failing test names (up to 10 plus overflow count), and runner errors/crashes. A pass requires a completed run with real tests and no skipped required cases.

---

## Phase 3: Check Test Coverage (skip in `quick` mode)

Load stories from the latest `qa-plan-*.md` (else latest `production/sprints/` file). For each story, match `tests/{unit,integration}/[system]/` and story `Test file:` / `## Test Evidence`:
- `COVERED`: matching automated test file found
- `MANUAL` requires verified evidence in `production/qa/evidence/` and sign-off (`visual-critic` for Visual/Feel/UI/Asset, `AU-SOUND-BIBLE` for Audio). Inspect the relevant result in `.ags/state/media-receipt.json` when used. A missing review or `NOT_ASSESSED` result leaves the required check `NOT ASSESSED`.
- `MISSING`: `Logic` or `Integration` story lacking a test file (advisory gap; blocks `ags-verify` closure)
- `EXPECTED`: `Config/Data` story
- `UNKNOWN`: story file missing or unreadable (forces `NOT ASSESSED` verdict)

---

## Phase 4: Manual Smoke Batches

Select checklist source in priority order and **print `Checklist source: <path or standard fallback>` in the report**:
1. QA plan `## Smoke Test Scope`
2. `production/qa/smoke-tests.md`
3. `tests/smoke/` contents
4. Standard fallback list below

Prompt the user in at most 3 batches plus any requested platform batches. Record each required item's observed result or the reason it could not run. A custom checklist cannot omit required checks.
- **Batch 1 — Core stability (always)**: launch to main menu without crash, new game/session starts, main menu responds to inputs, no crash/hang in basic navigation.
- **Batch 2 — Sprint changes & regression (always)**: primary sprint mechanic(s), prior sprint features, unexpected breakage.
- **Batch 3 — Data integrity & performance (skip in `quick`)** — save known progress, reload, and compare restored state with expected state. Record `N/A` only if saves are unimplemented and out of scope, with the reason. Record measured FPS or frame time with units, scenario, and capture source. A subjective impression or target value cannot establish performance.
- **Platform batches (`--platform pc|console|mobile|all`)**:
  - **PC**: keyboard controls, mouse/cursor visibility, windowed/fullscreen toggle, resolution change.
  - **Console**: gamepad input, TV safe zone / text clipping, no KB/M fallback shown to gamepad user, cold start (no prior save).
  - **Mobile**: touch controls, portrait/landscape orientation change, background/foreground resume, thermal/performance throttling.

---

## Phase 5: Report & Verdict Rules

Generate the report with `Environment` (including `[DIFFERS]`), `Checklist source`, `Automated Tests`, `Test Coverage`, `Manual Smoke Checks`, `Missing Test Evidence`, `Platform-Specific Results` (when `--platform` used), and Verdict:

**First matching verdict wins, including at early stops.** Report every gap alongside the verdict.
1. **`FAIL`** — Any failed save/load or other data integrity check (including lost or corrupted progress), automated failure or timeout (exit 124), or failed required smoke item in Batch 1, Batch 2, Batch 3, or `--platform`. A failed reload plus `MISSING` coverage still blocks.
2. **`NOT ASSESSED`** — No build, no game tests, missing required runner, unverified `NOT RUN`, incomplete suite, `UNKNOWN` coverage, incomplete or unconfirmed required manual or platform check, or unmeasured performance. This includes `quick` and `"Performance not checked this session"`.
3. **`PASS WITH WARNINGS`** — The suite and every required smoke check passed with evidence. Only advisory `MISSING` story coverage remains.
4. **`PASS`** — The same checks passed with evidence and no `MISSING` entries remain.

Failure text remains authoritative when it appears in a heading, explanatory verdict, status-first table, or runner field. A platform run needs completed platform checks, and placeholder, target, estimated, or unmeasured performance does not count as a measurement. Commit-only evidence also needs a clean candidate worktree.

---

## Phase 6: Write & Gate

Present the report and confirm writing `production/qa/smoke-[date].md` per `modes.automation`. Deliver the gate decision:
- **`FAIL` (blocking)** — Hold hand-off for any data integrity failure or other blocking failure. List failures and re-run `ags-qa smoke-check` after fixes.
- **`FAIL` (advisory via `qa.level: minimal` or `testing.strict.config: false`)** — Only when all failures are advisory and every required check has a verified result, log failures and proceed to manual QA (`ags-qa qa-plan`). Resolve before release. The verdict remains `FAIL` for phase gates.
- **`NOT ASSESSED`** — Hold hand-off for any unresolved required check. List each gap, reason, and remedy (obtain the IDE/CI log, run `ags-settings`, produce a build, or complete `sprint`).
- **`PASS` / `PASS WITH WARNINGS`**: Ready for manual QA; surface any `MISSING` items to resolve before `ags-verify`. Never edit game source or test files inside `smoke-check`.
