# Skill Test Spec: ags-start

## Skill Summary

`ags-start stage` compares preflight stage with observed artifacts. Detection never advances the project.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-start`](../../../../core/skills/ags-start/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-start/references/stage-detect.md) for the cases below.

## Test Cases

### Case 1: stage.txt Exists — Reads directly and cross-checks artifacts

**Fixture:**
- `project.stage` is unset.
- Legacy `production/stage.txt` says Production.
- A Godot project has 15 source files, current design and an active sprint.

**Input:** `ags-start stage`

**Expected behavior:** Use the legacy stage fallback, check artifacts and compare observed source and sprint activity.

**Assertions:**
- [ ] Production agrees with the observations.
- [ ] The report identifies where the stage came from.
- [ ] The artifact cross-check uses the configured engine’s real code root.

---

### Case 2: No stage.txt but GDDs and Epics Exist — Infers Production

**Fixture:**
- No stage is configured.
- Approved GDDs, epics, a current sprint and twelve scripts in the Godot code root are present.

**Input:** `ags-start stage`

**Expected behavior:** Infer Production from the code count and ongoing development.

**Assertions:**
- [ ] The report cites the evidence without writing a stage decision.
- [ ] The observed stage is Production. The basis includes twelve scripts and the current sprint.

---

### Case 3: No stage.txt, No Docs, No Source — Infers Concept

**Fixture:**
- An empty project lacks concept, brief, engine, stage and source paths.

**Input:** `ags-start stage`

**Expected behavior:** Suggest Concept and identify the unresolved code root as `NOT ASSESSED`.

**Assertions:**
- [ ] No fabricated zero-file count or verified project status appears.
- [ ] The report identifies the missing concept and suggests `ags-start`.

---

### Case 4: Discrepancy — stage.txt says Production but no source code

**Fixture:**
- The legacy stage says Production.
- No YAML stage is set.
- The engine, concept and index exist but the resolved code root is empty.

**Input:** `ags-start stage`

**Expected behavior:** Report configured Production alongside observed Pre-Production and explain the discrepancy.

**Assertions:**
- [ ] Stage Confidence is `CONCERNS`.
- [ ] No stage correction is made automatically.
- [ ] Both configured and observed stages remain visible for the user to reconcile.

---

### Case 5: Director Gate Check — No gate; detection is advisory

**Fixture:**
- `project.yaml` specifies Production.
- A stale legacy mirror says Concept.
- The configured code root contains 25 game scripts and the sprint is active.

**Input:** `ags-start stage producer`

**Expected behavior:** Use the YAML stage and report the observed sprint and artifact status. Offer a project stage report.

**Assertions:**
- [ ] No director gate or automatic advancement occurs.
- [ ] The legacy file does not override the configured stage.
- [ ] The selected producer view names the current sprint and verified stage.

---

## Protocol Compliance

- [ ] Run `python .ags/cli.py check artifacts` and scope gaps to the workflow.
- [ ] Confirm saving `production/project-stage-report.md` according to automation.
