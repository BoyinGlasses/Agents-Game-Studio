# Skill Test Spec: ags-design-review

## Skill Summary

`ags-design-review consistency` compares live registry entries with their authoritative GDDs and dependent documents.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-design-review`](../../../../core/skills/ags-design-review/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-design-review/references/consistency-check.md) for the cases below.

## Test Cases

### Case 1: Happy Path — 4 GDDs with no conflicts

**Fixture:**
- Four GDDs reference the inventory capacity.
- All four and the live registry specify 12 slots.

**Input:** `ags-design-review consistency`

**Expected behavior:** Search around the registered value and check the four documents for discrepancies.

**Assertions:**
- [ ] Report four examined documents, no conflict and `PASS` for the verified scope.
- [ ] Each comparison uses the registry’s actual source and value.

---

### Case 2: Failure Path — Two GDDs with conflicting damage formulas

**Fixture:**
- The registry and combat GDD define damage as base times two.
- The armor GDD says base times three for the same attack.
- No exception exists and the user defers resolution.

**Input:** `ags-design-review consistency`

**Expected behavior:** Cite the conflicting formulas, inspect both relevant sections and record the conflict in `docs/consistency-failures.md`.

**Assertions:**
- [ ] Preserve the disagreement and show `BLOCKED` while unresolved.
- [ ] No unilateral rule change occurs.
- [ ] The report identifies both factors and affected documents.

---

### Case 3: Partial Path — GDD references a system with no GDD

**Fixture:**
- An item entry references a missing crafting GDD.
- The inventory GDD and registry exist.

**Input:** `ags-design-review consistency`

**Expected behavior:** Name the missing dependency and identify the affected value as unverifiable.

**Assertions:**
- [ ] The dependent check is `NOT ASSESSED`.
- [ ] A missing comparison cannot establish agreement.
- [ ] The remediation points to the absent crafting design.

---

### Case 4: Edge Case — No GDDs found

**Fixture:**
- There are no system GDDs.
- The registry contains only commented examples.

**Input:** `ags-design-review consistency`

**Expected behavior:** Stop at the empty registry guard and route to system authoring.

**Assertions:**
- [ ] Report `NOT ASSESSED`.
- [ ] Ignore commented examples and avoid a false clean count.
- [ ] The output identifies the empty registry as the missing source.

---

### Case 5: Director Gate — No gate spawned; no review-mode.txt read

**Fixture:**
- Full review.
- Two GDDs reference a live registry entry.
- Their values agree.
- No stage transition is requested.

**Input:** `ags-design-review consistency`

**Expected behavior:** Resolve configuration through preflight and perform the targeted comparison.

**Assertions:**
- [ ] No director gate or legacy mode file is required.
- [ ] The result identifies the checked scope.
- [ ] The result lists both GDDs and the matching entry.

---

## Protocol Compliance

- [ ] Inspect matching sections first. Preserve prior registry values and confirm proposed revisions.
- [ ] Log confirmed conflicts and retain the session breadcrumb.
