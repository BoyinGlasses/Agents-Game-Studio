# Skill Test Spec: ags-skill-ops

## Skill Summary

`ags-skill-ops` checks the current skill source, behavioral cases, rubric metrics or catalog coverage. Keep historical results separate from observed evidence.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-skill-ops`](../../../../core/skills/ags-skill-ops/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-skill-ops/references/skill-test.md) for the cases below.

## Test Cases

### Case 0: AGS v2 frontmatter and story approval protocol

**Fixture:**
- The YAML frontmatter in a fixture copy of `core/skills/ags-verify/SKILL.md` contains only `name: ags-verify` and a nonempty `description` with “Use when” and “Do NOT use when”.
- Checkpoint #2 authorizes status updates only after game-maker acceptance.

**Input:** `ags-skill-ops static ags-verify`

**Expected behavior:** Accept the two-key frontmatter and recognize the evidence acceptance decision as authorization for the status write.

**Assertions:**
- [ ] S2 accepts exactly `name` and `description`.
- [ ] No additional key or routine file prompt is requested.
- [ ] The authorization check recognizes Checkpoint #2 without confusing it with skill metadata.
- [ ] Removing the checkpoint rule would leave S2 unchanged.

---

### Case 1: Static Mode — Well-formed skill, all 7 checks pass, COMPLIANT

**Fixture:**
- A fixture copy of `core/skills/ags-ideate/SKILL.md` meets S1–S6, all referenced paths resolve, and the authoring workflow specifies its decision and next skill.

**Input:** `ags-skill-ops static ags-ideate`

**Expected behavior:** Inspect the seven static checks and show the examined denominator and results.

**Assertions:**
- [ ] The report identifies one of one examined skills.
- [ ] The verdict is `COMPLIANT` only if all seven checks succeed.
- [ ] Static assessment writes no files.
- [ ] Each static check has its own result.

---

### Case 2: Static Mode — Writing skill has no authorization rule

**Fixture:**
- A fixture copy of `ags-ideate` has canonical two-key frontmatter.
- Its body writes a game concept but omits all automation, checkpoint and user authorization rules.
- Other checks are satisfied.

**Input:** `ags-skill-ops static ags-ideate`

**Expected behavior:** Identify the unguarded write based on the workflow body. Explain which decision must authorize it.

**Assertions:**
- [ ] S2 remains valid.
- [ ] The write authorization check fails and the verdict is `NON-COMPLIANT`.
- [ ] The suggested repair concerns the workflow and introduces no obsolete metadata.
- [ ] The finding cites the missing decision in the fixture’s write phase.

---

### Case 3: Spec Mode — gate-check Skill Evaluated Against Spec

**Fixture:**
- The catalog maps `ags-gate` to `tests/eval/skills/gate/gate-check.md`.
- A previous report claims success.
- No observation exists for the current stage transition or director runs.
- Saving results is declined.

**Input:** `ags-skill-ops spec ags-gate`

**Expected behavior:** Read the skill, workflow and entire mapped spec. Evaluate each assertion and protocol against available evidence. Report unobservable behavior separately.

**Assertions:**
- [ ] Every case has an independent result.
- [ ] Runtime-only assertions lacking observations are `NOT ASSESSED`.
- [ ] A historical pass or a majority of passing assertions cannot mask a failure or missing evidence.
- [ ] No results or catalog updates are written.
- [ ] Missing evidence outranks passing results even if all static checks succeed.

---

### Case 4: Audit Mode — Coverage Table of All Skills and Agents

**Fixture:**
- In the framework checkout the catalog covers 26 skills and 84 roles.
- The audit fixture removes one spec link and leaves another pointing to an absent file.

**Input:** `ags-skill-ops audit`

**Expected behavior:** Enumerate source skills and roles, compare catalog links with actual paths, and report both coverage gaps and examined denominators.

**Assertions:**
- [ ] All 26 skills and 84 roles are counted independently of shared specs.
- [ ] Both missing and broken links remain visible.
- [ ] The audit is read-only.
- [ ] Coverage counts imply no behavioral verdicts.
- [ ] The audit reports both fixture defects by target and path.

---

### Case 5: Category Mode — Gate Skill Evaluated Against Quality Rubric

**Fixture:**
- The catalog assigns `ags-gate` to the gate category.
- The rubric defines S1–S6 and G1–G5.
- The fixture omits the stage-confirmation guard from the gate workflow.
- The user declines persistence.

**Input:** `ags-skill-ops category ags-gate`

**Expected behavior:** Score all global and gate metrics from the current rubric. Cite the missing guard and retain per-metric reasons.

**Assertions:**
- [ ] G5 fails and the category verdict is `FAIL`.
- [ ] No automatic persistence or majority scoring occurs.
- [ ] Each scored criterion identifies its rubric source.

---

### Case 6: An extra skill metadata key fails S2

**Fixture:**
- Use a fixture copy of `ags-gate` with valid `name` and `description`.
- Add an obsolete third YAML field `argument-hint: stage` and keep the workflow valid.

**Input:** `ags-skill-ops static ags-gate`

**Expected behavior:** Identify the extra key and explain the two-key rule.

**Assertions:**
- [ ] S2 fails.
- [ ] The result is `NON-COMPLIANT` even if the other static checks pass.
- [ ] No file changes occur.

---

## Protocol Compliance

- [ ] Resolve the current catalog target, matching rubric and workflow. Report skipped checks explicitly.
- [ ] For spec mode rank `FAIL` > `PARTIAL` > `NOT ASSESSED` > `PASS`. A missing evaluation corpus cannot yield a pass.
- [ ] Ask before saving spec or category results. Keep audit read-only.
