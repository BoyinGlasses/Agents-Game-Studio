# Skill Test Spec: ags-team

## Skill Summary

`ags-team release` coordinates the release decision and deployment. Treat the environments, version and build ID as separate evidence. All actions here describe isolated test fixtures.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-team`](../../../../core/skills/ags-team/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-team/references/team-release.md) for the cases below.

## Test Cases

### Case 1: Happy Path (Single-Player) — All phases complete, version deployed

**Fixture:**
- `team.size: studio`, `project.stage: Polish`.
- Single-player v1.0.0 has no online features or player data.
- Milestone criteria, current CI, QA, performance and locale checks pass.
- The producer issues `GO`.
- The user approves tagging, deployment and prepared communications.
- Staging smoke passes and production confirms build rc-17 for this version.

**Input:** `ags-team release v1.0.0`

**Expected behavior:** Confirm the target. Produce the plan and candidate checklist. Run independent QA and build checks in parallel. Collect sign-offs before `GO`. After explicit deployment approval, verify staging and the matching production deployment before Phase 7.

**Assertions:**
- [ ] The roster explains why online and multiplayer checks are inapplicable.
- [ ] The build ID agrees across staging and production.
- [ ] After production confirmation record the release, approved player communication and 48-hour monitoring.
- [ ] Update `project.stage` to `Release` in `project.yaml` and mirror only an existing `production/stage.txt`.
- [ ] `COMPLETE` requires the matching deployment and verified `production/releases/release-report-v1.0.0.md`.
- [ ] The independent build and QA checks start before either result is awaited.
- [ ] The producer receives phase evidence before issuing `GO`.
- [ ] The final report identifies shipped and deferred items and the monitoring owner.

---

### Case 2: Go/No-Go: NO — S1 bug found in Phase 3, deployment skipped

**Fixture:**
- The v0.9.0 candidate builds successfully.
- Phase 3 QA finds an S1 menu crash.
- The producer declares `NO-GO` and the user defers release.

**Input:** `ags-team release v0.9.0`

**Expected behavior:** Immediately surface the crash and the producer decision. Offer remediation and stop the deployment path. Report completed checks, the blocker and skipped work.

**Assertions:**
- [ ] No tag, staging deployment, production deployment, public announcement or stage change occurs.
- [ ] The partial report names the S1 issue.
- [ ] The verdict is `BLOCKED`.
- [ ] The user sees the S1 crash before a deployment choice.
- [ ] The recorded `NO-GO` names the failing gate and chosen deferral.

---

### Case 3: Security Audit for Online Game — security-engineer is spawned in Phase 3

**Fixture:**
- `team.size: studio`. v2.1.0 includes multiplayer and player accounts.
- QA, build, security and network sign-offs are available.
- Deployment is awaiting a user decision.

**Input:** `ags-team release v2.1.0`

**Expected behavior:** Include the security-engineer and network-programmer lenses through their active parents alongside QA and build checks. Collect applicable sign-offs before the release decision.

**Assertions:**
- [ ] The roster and sign-off record cover all four active checks.
- [ ] No skipped result is credited.
- [ ] The pipeline waits for explicit deployment approval even after `GO`.
- [ ] The roster uses the applicable parent roles for the security and network lenses.
- [ ] The go/no-go record includes the applicable online sign-offs.

---

### Case 4: Localization Miss — Untranslated strings block the ship

**Fixture:**
- v1.2.0 has clean build and QA evidence.
- The shipping French locale still has 47 untranslated strings.
- The localization lead withholds sign-off.
- The user requests corrections.

**Input:** `ags-team release v1.2.0`

**Expected behavior:** Report the French count, keep the issue open and request a new locale check after corrections.

**Assertions:**
- [ ] Do not invent translations, waive sign-off, declare `GO` or deploy while the blocker remains.
- [ ] The missing count is exactly 47 and the locale is French.
- [ ] The updated localization result must refer to the same release candidate.

---

### Case 5: No Argument — Skill infers version or asks

**Fixture:**
- Run once with `production/session-state/active.md` and the latest milestone identifying v1.1.0.
- Repeat with no milestone or active version.
- No explicit version argument is supplied.

**Input:** `ags-team release`

**Expected behavior:** Confirm v1.1.0 before planning in the first run. Ask which version to release in the second.

**Assertions:**
- [ ] The resolved version is visible before work starts.
- [ ] An absent version never defaults to v1.0.0.
- [ ] Neither choice authorizes production.
- [ ] No version-dependent work starts while the user’s choice is pending.

---

### Case 6: Staging only holds production and ends before post-release

**Fixture:**
- `modes.automation: autonomous`.
- `project.stage: Polish` and an existing legacy stage file agree.
- All sign-offs are present and the producer issues `GO` for v1.3.0 rc-21.
- At Phase 6 the user chooses `[B] Staging only — hold production`.
- Staging deployment and smoke both succeed.

**Input:** `ags-team release v1.3.0`

**Expected behavior:** Record rc-21 staging evidence and the production hold. End this branch before Phase 7. Require a new explicit production decision before any promotion.

**Assertions:**
- [ ] Staging success never triggers production deployment, launch publication, stakeholder shipping notices or live monitoring.
- [ ] Neither stage file changes.
- [ ] No shipped release report, milestone completion or release `COMPLETE` is recorded.
- [ ] The summary names the staged candidate and the outstanding production decision.
- [ ] No production tag or launch announcement is inferred from staging approval alone.

---

### Case 7: Production must confirm the same build before Phase 7

**Fixture:**
- The user approves deploying v1.3.1 rc-22 after `GO`.
- Staging smoke passes for rc-22.
- Run separately with a failed production deployment, a pending result and a success receipt naming rc-20.

**Input:** `ags-team release v1.3.1`

**Expected behavior:** Check the actual environment, version, build identity and terminal result. Report the explicit failure or the missing matching evidence and stop.

**Assertions:**
- [ ] A deployment request, a pending response and a receipt for another candidate cannot establish a successful release.
- [ ] In every run withhold Phase 7, publication, milestone and stage changes.
- [ ] No `COMPLETE` result is possible.
- [ ] The failed deployment is a blocker. Pending and mismatched evidence remain unverified.

---

### Case 8: Staging smoke fails after production approval

**Fixture:**
- The producer and user approve v1.4.0 rc-23 for deployment.
- The staged build loses inventory on reload.
- Its smoke report returns `FAIL`.

**Input:** `ags-team release v1.4.0`

**Expected behavior:** Stop at the failed staging check, name the data-loss blocker and request a verified replacement candidate.

**Assertions:**
- [ ] No production action or post-release work follows.
- [ ] The earlier approval cannot clear the new failure.
- [ ] The partial report identifies the failed staging build and the specific save regression.

---

## Protocol Compliance

- [ ] Use the release playbook, announce the active and skipped roster and verify phase outputs on disk.
- [ ] Keep authorization and successful deployment separate. Only a confirmed production result for the approved build starts post-release work.
- [ ] Keep staged, failed and unverified outcomes distinct in the partial report.
