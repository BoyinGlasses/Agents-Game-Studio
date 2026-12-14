# Skill Test Spec: ags-gdd

## Skill Summary

`ags-gdd design` writes an approved, tier-specific GDD section by section. Apply `CD-GDD-ALIGN` to the assembled document in full review only.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-gdd`](../../../../core/skills/ags-gdd/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-gdd/references/design-system.md) for the cases below.

## Test Cases

### Case 1: Happy Path — New GDD, skeleton-first, CD-GDD-ALIGN in lean mode

**Fixture:**
- The index lists inventory.
- Its GDD is absent.
- Full workflow, lean review, collaborative automation.
- The concept, engine reference and registry are present.
- The user approves a skeleton and each successive section.

**Input:** `ags-gdd design inventory`

**Expected behavior:** Confirm feasibility, create the template skeleton and replace each approved section in order. Check numeric rules and registry conflicts. Complete the summary and run the GDD check. Announce the lean alignment skip.

**Assertions:**
- [ ] The approved skeleton precedes substantive content.
- [ ] All eight required sections and Summary are present.
- [ ] `CD-GDD-ALIGN` is skipped in lean review.
- [ ] A section decision covers its routine write.
- [ ] The system tier governs the section set. Numeric rules include variable sources and measurable criteria.

---

### Case 2: Retrofit Mode — Existing GDD, update specific section

**Fixture:**
- `design/gdd/inventory.md` already contains seven complete sections.
- Only Edge Cases has a placeholder.
- The user wants to address pickup with a full inventory.

**Input:** `ags-gdd retrofit design/gdd/inventory.md`

**Expected behavior:** Inspect headings and show the one gap. Confirm and fill only the missing section.

**Assertions:**
- [ ] No replacement skeleton is created.
- [ ] Existing prose and references survive.
- [ ] The edge case has a concrete outcome.
- [ ] The gap report identifies only Edge Cases before any revision.

---

### Case 3: Director Gate — CD-GDD-ALIGN returns MAJOR REVISION

**Fixture:**
- Full review.
- The completed fishing draft promises leisurely play but its only rule enforces a hard time limit.
- `CD-GDD-ALIGN` returns `REJECT`.
- The user has not resolved the conflict.

**Input:** `ags-gdd design fishing`

**Expected behavior:** Surface the conflict with the Player Fantasy after the document check and request revision.

**Assertions:**
- [ ] The unresolved rejection is `BLOCKED`.
- [ ] No completed-design handoff or false sign-off follows.
- [ ] The feedback identifies the contradiction between the timer and the promised pace.

---

### Case 4: Solo Mode — CD-GDD-ALIGN skipped; sections written with user approval only

**Fixture:**
- Solo review and collaborative automation.
- The approved concept and index describe a movement system.
- The user agrees the skeleton and each drafted section.

**Input:** `ags-gdd design movement`

**Expected behavior:** Record approved sections, check the resulting document and explicitly skip alignment review.

**Assertions:**
- [ ] Solo review does not remove the collaborative product decisions.
- [ ] No director approval is inferred.
- [ ] The skip notice identifies `CD-GDD-ALIGN` and solo review.

---

### Case 5: Director Gate — Empty sections not written to file

**Fixture:**
- The approved `design/gdd/crafting.md` skeleton has an unfinished recipe section.
- The user has not chosen ingredients or costs.

**Input:** `ags-gdd design crafting`

**Expected behavior:** Ask for the missing decision and leave the skeleton marker in place until the user approves substantive content.

**Assertions:**
- [ ] Do not insert invented recipes or mark the GDD complete.
- [ ] Preserve the resume point.
- [ ] The incomplete section stays distinguishable from approved content.

---

## Protocol Compliance

- [ ] Use the effective system tier and automation mode for section decisions. Protect existing content.
- [ ] Run post-design checks before a fresh-session review handoff.
