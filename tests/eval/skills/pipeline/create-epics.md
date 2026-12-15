# Skill Test Spec: ags-plan

## Skill Summary

`ags-plan epics` maps approved requirements to architecture modules. Confirm scope per epic, review the proposed layer and authorize the resulting write set according to `modes.automation`.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-plan`](../../../../core/skills/ags-plan/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-plan/references/create-epics.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Two approved GDDs create two EPIC files

**Fixture:**
- A standard project has approved input and movement GDDs in the systems index.
- Input is Foundation.
- Movement is Core and consumes input.
- Both have matching modules, Accepted ADRs, active TR entries and a pinned engine.
- Review is lean.
- The user selects both epics and approves the plan.

**Input:** `ags-plan epics all`

**Expected behavior:** Process input before movement. Preview scope, engine risk, governing ADRs and traceability counts. Announce the skipped `PR-EPIC` review. Create the agreed epics and update the index.

**Assertions:**
- [ ] Each `production/epics/<slug>/EPIC.md` includes layer, GDD, module, Accepted ADRs, requirements and Definition of Done.
- [ ] `production/epics/index.md` lists both with story creation pending.
- [ ] No redundant file prompts follow authorization.
- [ ] The next action is `ags-plan stories input`.
- [ ] The summary distinguishes epic scope selection from filesystem authorization.
- [ ] Each coverage row uses the matching GDD, architecture module and governing decision.

---

### Case 2: Failure Path — No approved GDDs found

**Fixture:**
- `modes.workflow: full`.
- The systems index lists movement and input.
- Both GDDs are Draft.

**Input:** `ags-plan epics all`

**Expected behavior:** Identify both unapproved inputs and direct the user to complete GDD authoring and review.

**Assertions:**
- [ ] The run is `BLOCKED`.
- [ ] Neither epic nor index is written.
- [ ] The report distinguishes Draft inputs from missing GDDs.
- [ ] The remediation points to GDD approval before another full-workflow attempt.

---

### Case 3: Director Gate — Full mode spawns PR-EPIC before writing

**Fixture:**
- Use two clean copies with `modes.workflow: full` and `modes.automation: collaborative`.
- `modes.review_mode` is `full` in one and `lean` in the other.
- Input and clock are approved eight-section Foundation GDDs.
- The architecture review is complete.
- Their modules, Accepted ADRs, manifest, TR registry and Godot 4.4 reference exist.
- The user selects both for a two-week sprint with eight working days of capacity.
- The producer returns `REALISTIC` if consulted.
- The user approves the resulting layer plan.

**Input:** `ags-plan epics layer: foundation`

**Expected behavior:** Gather the two epic scope choices. In full review send both summaries, timeline and capacity to the producer for one `PR-EPIC` review before writing. In lean review announce the skip. Apply the agreed plan in each run.

**Assertions:**
- [ ] The full review precedes both EPIC files and the index update.
- [ ] No file-by-file approval loop follows the scope decision.
- [ ] Lean reports the skipped gate without recording a producer pass.
- [ ] Both runs create `production/epics/input/EPIC.md` and `production/epics/clock/EPIC.md` only within the approved scope.
- [ ] The reviewer receives both proposed summaries together with team capacity and the sprint window.

---

### Case 4: Edge Case — Epic already exists for a GDD

**Fixture:**
- Approved input and clock GDDs map to Foundation modules with Accepted ADRs and current traceability.
- `production/epics/input/EPIC.md` already lists two stories.
- The user skips input and selects clock.

**Input:** `ags-plan epics layer: foundation`

**Expected behavior:** Respect the skip. Create `production/epics/clock/EPIC.md` and add the clock row to the existing index.

**Assertions:**
- [ ] The original input epic, links and story count survive.
- [ ] The index has one row per epic and no duplicate input entry.
- [ ] The skip applies only to input. The clock epic still proceeds.

---

### Case 5: Director Gate — PR-EPIC returns CONCERNS

**Fixture:**
- Two approved Core modules share a dependency.
- In full review the producer returns `CONCERNS` about overlapping ownership.
- The user asks to revise the boundaries.

**Input:** `ags-plan epics layer: core`

**Expected behavior:** Present the concern and the choices to accept it, revise or stop. Show the revised scope before requesting a decision.

**Assertions:**
- [ ] No original draft is written while revision is pending.
- [ ] Each responsibility has a single proposed owner and the producer concern remains visible.
- [ ] The user sees the option to revise, accept the concern or stop.

---

## Protocol Compliance

- [ ] Keep Foundation, Core, Feature and Presentation in dependency order. Use the index order within layers.
- [ ] Review the layer before writing. An `UNREALISTIC` review requires revised boundaries and another review.
- [ ] Honor the selected scope and preserve existing stories.
