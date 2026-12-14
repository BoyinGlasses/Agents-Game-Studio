# Skill Test Spec: ags-arch-review

## Skill Summary

`ags-arch-review review` audits requirements, ADR dependencies, engine compatibility and the architecture document in a fresh session. Blueprint sign-off belongs to `ags-architect architecture`.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-arch-review`](../../../../core/skills/ags-arch-review/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-arch-review/references/architecture-review.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Complete architecture doc in full mode

**Fixture:**
- Full workflow and full review.
- No prior receipt.
- The systems index, input GDD and `docs/architecture/architecture.md` describe one input module.
- Accepted ADR-0001 covers the only active TR, `TR-input-001`.
- Its dependencies explicitly state `None`.
- The Godot 4.4 specialist confirms all cited APIs.
- The user selects report only.

**Input:** `ags-arch-review review full`

**Expected behavior:** Check receipt freshness. Report GDD and ADR counts, trace the requirement, run `python .ags/cli.py check adr-graph`, verify the engine and compare module boundaries. Present the findings and fresh hashes before offering persistence.

**Assertions:**
- [ ] A complete, conflict-free review yields `PASS`.
- [ ] The report cites ADR-0001 and preserves `TR-input-001`.
- [ ] The reviewed GDD and ADR are unchanged.
- [ ] The report-only choice never rewrites the TR registry.
- [ ] The report includes ADR and GDD denominators, graph findings and receipt hashes.

---

### Case 2: Failure Path — Missing required sections

**Fixture:**
- The architecture lacks Data Flow and API Boundaries.
- The input GDD also requires a critical Foundation mapping that no ADR addresses.
- Other ADRs are readable.

**Input:** `ags-arch-review review full`

**Expected behavior:** Identify the two omissions and the uncovered critical requirement. Describe the missing contract and suggest a Foundation ADR.

**Assertions:**
- [ ] The critical gap yields `FAIL` with actionable citations.
- [ ] The verdict rests on requirement impact and names the missing sections.
- [ ] The report proposes a targeted remedy for the missing Foundation mapping.

---

### Case 3: Partial Path — Architecture contradicts an existing ADR

**Fixture:**
- The architecture assigns input to `InputRouter`.
- Accepted ADR-0001 assigns it to `InputStore`.
- A second Accepted ADR-0002 mandates `InputRouter` as exclusive owner of the same state.

**Input:** `ags-arch-review review full`

**Expected behavior:** Cite the conflicting ownership clauses and affected module. Report a blocking cross-ADR conflict.

**Assertions:**
- [ ] The conflict names both ADRs and the architecture section.
- [ ] The verdict is `FAIL`.
- [ ] No decision is silently rewritten or superseded.
- [ ] Both ownership statements are quoted with their supporting locations.

---

### Case 4: Edge Case — File not found

**Fixture:**
- The requested review scope is architecture document coverage alone.
- The input GDD and its Accepted ADR exist, but `docs/architecture/architecture.md` is absent.

**Input:** `ags-arch-review review full` (assess only architecture document coverage)

**Expected behavior:** Name the missing file, report `Architecture document coverage: NOT ASSESSED` and route to `ags-architect architecture`.

**Assertions:**
- [ ] The requested scope receives `NOT ASSESSED`.
- [ ] No passing document verdict or invented coverage appears.
- [ ] The remediation identifies `ags-architect architecture`.

---

### Case 5: Director Gate — Full mode spawns both gates; solo mode skips both

**Fixture:**
- Use two fresh sessions with `modes.workflow: full`.
- Set `modes.review_mode: full` in one and `solo` in the other.
- The inventory GDD, systems index and architecture agree on one module.
- Only Proposed ADR-0004 covers `TR-inventory-001`.
- Its dependencies are explicit.
- No old receipt exists.
- The engine specialist confirms the pinned Godot APIs.
- No other gaps exist.

**Input:** `ags-arch-review review full`

**Expected behavior:** In both runs check receipt freshness, traceability, the ADR graph and engine evidence. Report the Proposed dependency and direct the game maker to `ags-architect adr accept ADR-0004`.

**Assertions:**
- [ ] Both runs report `CONCERNS` for coverage resting on a Proposed ADR.
- [ ] Solo keeps all deterministic checks.
- [ ] Neither run fabricates `TD-ARCHITECTURE` or `LP-FEASIBILITY` sign-off from the separate blueprint workflow.
- [ ] The review never accepts ADR-0004 or moves waiting stories.
- [ ] Both reviews cite ADR-0004 against `TR-inventory-001` and name the acceptance route.

---

## Protocol Compliance

- [ ] Use `FAIL` over `CONCERNS` over `NOT ASSESSED` over `PASS`. Report every unevaluated input.
- [ ] Show cited findings before asking about the report or registry. Preserve existing TR IDs.
- [ ] Do not offer a stage gate while required prerequisites are missing.
