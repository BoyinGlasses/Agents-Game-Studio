# Skill Test Spec: ags-gdd

## Skill Summary

`ags-gdd quick` scopes a small tuning change, tweak, addition or standalone system. Escalate substantial work to full design.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-gdd`](../../../../core/skills/ags-gdd/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-gdd/references/quick-design.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Small UI change produces a 3-section spec

**Fixture:**
- The HUD GDD and price-display data define a fade delay of 500 ms.
- The user wants 300 ms without changing behavior elsewhere.

**Input:** `ags-gdd quick reduce price tooltip delay to 300 ms`

**Expected behavior:** Confirm Tuning, inspect the GDD and data source and propose Change, Tuning Knob Mapping and Acceptance Criteria. Save the approved dated spec under `design/quick-specs/`.

**Assertions:**
- [ ] Both values and the verification method are explicit.
- [ ] No production values are changed.
- [ ] The confirmed spec includes a testable delay and the dated destination under `design/quick-specs/`.

---

### Case 2: Failure Path — Scope check fails; redirected to ags-gdd

**Fixture:**
- The proposed trading system adds inventory transfers, persistent market data and new contracts across systems.
- Estimated work exceeds two weeks.

**Input:** `ags-gdd quick add a cross-region market`

**Expected behavior:** Identify the contract changes and redirect to `ags-gdd design-system`.

**Assertions:**
- [ ] `REDIRECTED` explains the size and dependencies.
- [ ] No quick spec is written.
- [ ] The alternative names the full system design route.

---

### Case 3: Edge Case — File already exists; offered to update

**Fixture:**
- `design/quick-specs/tooltip-delay-2026-12-10.md` proposes 300 ms.
- The user now requests 250 ms but has not chosen how to reconcile the prior change.

**Input:** `ags-gdd quick set tooltip delay to 250 ms`

**Expected behavior:** Read the existing spec and surface the conflict before asking how to update the proposal.

**Assertions:**
- [ ] No silent overwrite or conflicting tuning rule is introduced.
- [ ] The prior 300 ms and requested 250 ms values are both visible.

---

### Case 4: Edge Case — No argument provided

**Fixture:**
- The user requests quick design without naming a change.
- No active proposal exists.

**Input:** `ags-gdd quick`

**Expected behavior:** Request the missing change and describe the expected argument.

**Assertions:**
- [ ] No speculative scope, GDD or quick spec is written.
- [ ] Usage includes an example with a concrete change after `quick`.

---

### Case 5: Director Gate — No gate spawned; explicitly noted for sub-4h features

**Fixture:**
- A two-hour UI tweak moves an existing tooltip.
- The user approves the draft and declines edits to the underlying GDD.

**Input:** `ags-gdd quick move the map tooltip above its pin`

**Expected behavior:** Classify the tweak, check existing specs, present the design delta and honor the separate GDD choice.

**Assertions:**
- [ ] No director gate is fabricated.
- [ ] The dated spec records the requested change.
- [ ] The GDD stays intact.
- [ ] The GDD update decision remains independent of the approved spec.

---

## Protocol Compliance

- [ ] Check system scope and affected contracts. A duration alone cannot establish eligibility.
- [ ] Request a separate decision on proposed GDD changes.
