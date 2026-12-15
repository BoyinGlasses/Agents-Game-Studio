> Gate definition, loaded by `ags-gate` for Production -> Polish ONLY.

# Gate: Production -> Polish

**Required Artifacts:**
- [ ] Resolved code root has active code organized into subsystems
- [ ] All core mechanics from GDD are implemented (cross-reference `design/gdd/` with code root)
- [ ] Main gameplay path is playable end-to-end
- [ ] Test files exist in `tests/unit/` and `tests/integration/` covering Logic and Integration stories
- [ ] All Logic stories from sprint have corresponding unit test files in `tests/unit/`
- [ ] Verify the current build's `ags-qa smoke-check` report in `production/qa/smoke-*.md` at every tier, including `qa.level: minimal`. Apply the smoke rules below before accepting `PASS` or `PASS WITH WARNINGS`.
- [ ] At least one QA plan in `production/qa/` (`ags-qa`) — advisory (`CONCERNS` if missing)
- [ ] QA sign-off report in `production/qa/` (`ags-team` `qa` playbook) with `APPROVED` or `APPROVED WITH CONDITIONS`
- [ ] At least 3 distinct playtest sessions in `production/qa/playtests/` covering new player experience, mid-game systems, and difficulty curve
- [ ] Fun hypothesis from Game Concept explicitly validated or revised

**Quality Checks:**
- [ ] Verify automated results against the runner log and test counts. A missing or unstarted required runner yields `NOT ASSESSED`. Apply `testing.strict.logic`/`.integration` to confirmed test failures outside the mandatory smoke check.
- [ ] Zero critical/blocker bugs open
- [ ] Core loop matches GDD acceptance criteria
- [ ] Compare budgets with measurements for this build and platform in `tests/performance/` or `ags-diagnose perf` captures. Unmeasured performance, estimates, or placeholders yield `NOT ASSESSED`. For measured breaches, `performance.enforce` maps `warn` to `CONCERNS`, `block` to `FAIL`, and `off` to informational at every tier.
- [ ] Critical fun issues from playtests addressed; zero >50%-tester confusion loops
- [ ] Difficulty curve matches `design/difficulty-curve.md` (if present; note hand-authored from `.ags/templates/difficulty-curve.md` if absent)
- [ ] All implemented screens have UX specs, updated `design/ux/interaction-patterns.md`, and verified `design/accessibility-requirements.md` tier compliance

## Smoke evidence and verdict

Check the dated report's build ID, commit, platform, and environment against the candidate, runner logs, and manual observations. `PRESENT`, a checklist such as `smoke-tests.md`, or a static `.ags/state/receipt.json` cannot prove a run. Keep staging and production evidence separate. Only a confirmed production deployment of that build supports a claim that it shipped.

1. **`FAIL`** if Batch 3 save/load or any other data integrity check failed, even when the report claims `PASS WITH WARNINGS`. A failed smoke run or a missing, stale, or contradicted required report also blocks.
2. **`NOT ASSESSED`** if required execution is unverified, a required manual or platform result is incomplete, or performance is unmeasured. Preserve upstream `NOT ASSESSED` and request the missing evidence.
3. Accept **`PASS`** or **`PASS WITH WARNINGS`** only when the suite and every required smoke item passed with evidence. Warnings may cover only advisory `MISSING` story coverage. Evaluate required story tests separately under the active tier.

Failure text remains authoritative in explanatory verdicts, headings, status-first tables, and runner fields. Pending platform checks and placeholder or unmeasured performance remain `NOT ASSESSED`; commit-only evidence requires a clean candidate worktree.

## Workflow Tier Reductions

Baseline above is **`full`**:
- **`full`** — core mechanics + Logic/Integration tests + smoke check + QA sign-off + 3+ playtests all required
- **`standard`** — QA sign-off + per-story test coverage -> recommended; **core mechanics + smoke check + playable end-to-end + 1+ documented playtest + zero critical/blocker bugs** required
- **`minimal`** — **smoke check + playable end-to-end + zero critical/blocker bugs** required; core-mechanics cross-check -> recommended; everything else **drops** (excluding `performance.enforce`, which stays active at every tier, and the smoke check, which is never waived by `qa.level: minimal`)
