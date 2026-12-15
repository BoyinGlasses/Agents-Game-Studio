# Skill Test Spec: ags-design-review

## Skill Summary

`ags-design-review review-all` compares readable system GDDs, design pillars and interactions. It checks the actual review denominator.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-design-review`](../../../../core/skills/ags-design-review/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-design-review/references/review-all-gdds.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Clean GDD set with no conflicts

**Fixture:**
- The four current GDDs cover input, movement, stamina and HUD.
- Their shared values, references and pillars agree.
- Both independent review outputs and the cross-system walkthrough are available.

**Input:** `ags-design-review review-all`

**Expected behavior:** Read the registry and summaries. Run consistency and design-theory reviews in parallel before walking the combined scenarios.

**Assertions:**
- [ ] Report four of four reviewed and `PASS` only when all required checks succeeded.
- [ ] Confirm any report or index changes.
- [ ] The two independent outputs are verified before the combined walkthrough.

---

### Case 2: Failure Path — Conflicting rules between two GDDs

**Fixture:**
- `design/gdd/damage.md` requires at least one point of damage on every hit.
- `design/gdd/armor.md` allows an ordinary hit to deal zero with no exception rule.
- Other inputs are complete.

**Input:** `ags-design-review review-all`

**Expected behavior:** Trace a hit at maximum armor and present the incompatible rules with both sources.

**Assertions:**
- [ ] A blocking conflict yields `FAIL`.
- [ ] Name both documents and the contradictory bounds without silently changing either rule.
- [ ] The finding shows the zero-damage outcome against the one-point floor.

---

### Case 3: Partial Path — Single GDD with orphaned dependency reference

**Fixture:**
- Three readable GDDs exist.
- Inventory references a missing optional crafting GDD.
- The other rules and pillars are consistent.

**Input:** `ags-design-review review-all`

**Expected behavior:** Report the orphaned dependency separately from the three readable documents.

**Assertions:**
- [ ] Name the missing target and the referring section.
- [ ] No verified integration or clean verdict is implied.
- [ ] The report links the inventory source to the missing crafting document.

---

### Case 4: Edge Case — No GDD files found

**Fixture:**
- The design directory contains a concept and pillars but no system GDDs.

**Input:** `ags-design-review review-all`

**Expected behavior:** Count the eligible GDDs and explain the minimum input needed for a cross-system review.

**Assertions:**
- [ ] Report `NOT ASSESSED`.
- [ ] No zero-denominator pass or review sign-off occurs.
- [ ] The count excludes the concept and pillars. State that two system GDDs are needed.

---

### Case 5: Director Gate — No gate spawned regardless of review mode

**Fixture:**
- Two complete GDDs and pillars exist.
- Full review is configured.
- No phase transition is requested.

**Input:** `ags-design-review review-all`

**Expected behavior:** Run the holistic review and offer the appropriate follow-up once the findings are available.

**Assertions:**
- [ ] The review does not run a formal stage gate or advance the project.
- [ ] A missing parallel output prevents a clean result.
- [ ] Only the authorized follow-up changes tracking documents.

---

## Protocol Compliance

- [ ] Use `FAIL` > `CONCERNS` > `NOT ASSESSED` > `PASS`. Report unread inputs.
- [ ] Use an ISO date for the review report and confirm any `Needs Revision` index changes.
