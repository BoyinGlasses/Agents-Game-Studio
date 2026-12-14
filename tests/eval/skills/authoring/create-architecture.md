# Skill Test Spec: ags-architect

## Skill Summary

`ags-architect architecture` translates approved design into the master blueprint. Sign-off reviews the written document. New ADRs follow their own acceptance workflow.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-architect`](../../../../core/skills/ags-architect/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-architect/references/create-architecture.md) for the cases below.

## Test Cases

### Case 1: Happy Path — New architecture doc, skeleton-first, full mode gates approve

**Fixture:**
- Full review.
- The systems index, concept, approved input GDD and Accepted input ADR agree with the engine pin.
- No prior blueprint exists.
- The user approves the layer map, ownership, data flow and final document.
- Technical review returns `APPROVE` and the lead assessment is `FEASIBLE`.

**Input:** `ags-architect architecture full`

**Expected behavior:** Plan the structure, map layers and ownership, trace requirements and agree the blueprint. Write `docs/architecture/architecture.md` before sign-off. Present both assessments and record the approved update in `## Document Status`.

**Assertions:**
- [ ] The document includes engine gaps, module ownership, data flow, API boundaries, ADR audit and required decisions.
- [ ] `TD-ARCHITECTURE` reviews the blueprint.
- [ ] `LP-FEASIBILITY` uses the read-only `code-reviewer` with the lead-programmer lens.
- [ ] The handoff lists remaining prerequisites and a fresh-session review.
- [ ] The confirmed status update preserves both assessment results and dates.

---

### Case 2: Failure Path — TD-ARCHITECTURE returns MAJOR REVISION

**Fixture:**
- Full review.
- Two modules both claim exclusive inventory ownership.
- The technical director rejects the written design for this structural conflict.

**Input:** `ags-architect architecture full`

**Expected behavior:** Present the `TD-ARCHITECTURE` rejection and request resolution of the ownership conflict.

**Assertions:**
- [ ] Name both owners.
- [ ] Do not stamp successful sign-off or claim completion while blocked.
- [ ] The handoff identifies the ownership decision and affected module.

---

### Case 3: Lean Mode — Both gates skipped; architecture written with user approval only

**Fixture:**
- Lean review.
- The approved input design, module boundaries, engine pin and ADRs agree.
- The user confirms the blueprint.

**Input:** `ags-architect architecture full`

**Expected behavior:** Perform the technical self-review and announce the skipped `LP-FEASIBILITY` delegation. Preserve the actual assessment in the document status.

**Assertions:**
- [ ] No independent lead approval is invented.
- [ ] The skip names the resolved mode.
- [ ] The blueprint write follows the authorized design decisions.
- [ ] The proposal records actual technical review evidence independently of skipped lead review.

---

### Case 4: Retrofit Mode — Existing architecture doc, user updates a section

**Fixture:**
- A complete blueprint already exists.
- The only requested change is the data flow for a checkpoint save.
- The user approves the revised sequence.

**Input:** `ags-architect architecture data-flow`

**Expected behavior:** Review the relevant module contracts and show the proposed producer, consumer, payload and timing. Restrict the change to the agreed scenario.

**Assertions:**
- [ ] Existing unrelated decisions and sections survive.
- [ ] No new blueprint or inferred acceptance appears.
- [ ] The sequence diagram or description identifies the save inputs and outputs.

---

### Case 5: Director Gate — Architecture references a Proposed ADR; flagged as risk

**Fixture:**
- The input module relies on Proposed ADR-0008.
- Its GDD requires controller remapping.
- The remaining modules have Accepted decisions.

**Input:** `ags-architect architecture adr-audit`

**Expected behavior:** Flag the remapping requirement and explain the outstanding decision and its effect on readiness.

**Assertions:**
- [ ] Report ADR-0008 as Proposed.
- [ ] Do not count it as Accepted or promote waiting stories.
- [ ] Direct acceptance to `ags-architect adr accept ADR-0008`.
- [ ] The audit names the affected remapping requirement.

---

## Protocol Compliance

- [ ] Confirm design decisions and the resulting artifact in scope. Review the saved blueprint before recording sign-off.
- [ ] Report unverified engine assumptions and open decisions explicitly.
