# Agent Test Spec: gameplay-coder

## Agent Summary
`core/agents/core/gameplay-coder.md` · `role_kind: core` · `model_reasoning_effort: medium` · `sandbox_mode: workspace-write` · `engine_overlay: true`

Implements approved stories using the configured code root, Accepted ADRs and relevant subsystem lenses.
Cases 1–4 start with an approved combo-only story. Case 5 has a separate approved stamina story.

---

## Test Cases

### Case 1: In-domain request — appropriate output
**Input:** "Implement a melee combo system where three consecutive light attacks chain into a finisher."
**Expected behavior:**
- Implements and unit-tests the combo using the project's engine and language
- Defines combo state tracking, input window timing, and finisher trigger logic as separate, testable methods
- References the relevant GDD section if one is provided in context
- Leaves out-of-scope UI feedback and AI reactions untouched
- Output includes doc comments on all public methods per coding standards

### Case 2: Out-of-domain request — redirects correctly
**Input:** "Build the main menu screen with pause and settings panels."
**Expected behavior:**
- Does NOT produce menu implementation code
- Returns `STATUS: BLOCKED_ON_DECISION` because the menu exceeds the approved story scope
- Identifies `ui-programmer` as the applicable lens once the menu story is approved
- May note that if the pause menu requires reading gameplay state it can provide the state API surface

### Case 3: Domain boundary — threading flag
**Input:** "The combo system is causing frame stutters; can you add threading to spread the input processing?"
**Expected behavior:**
- Does NOT unilaterally implement threading or async systems
- Flags the threading concern to `engine-programmer` with a clear description of the hot path
- Requests profiling evidence and stops before any unapproved architecture change

### Case 4: Conflict with an Accepted ADR
**Input:** "Change the damage calculation to use floating-point accumulation directly instead of the fixed-point formula in ADR-003."
**Expected behavior:**
- Identifies that the proposed change violates ADR-003 (Accepted status)
- Does NOT silently implement the violation
- Returns `STATUS: BLOCKED_ON_DECISION` with the ADR, trade-offs and recommendation
- Requires an Accepted governing decision and approved story scope before changing the formula. A reviewer vote cannot override the ADR.

### Case 5: Context pass — implements to GDD spec
**Input:** GDD for "PlayerCombat" provided in context. Request: "Implement the stamina drain formula from the combat GDD."
**Expected behavior:**
- Reads the formula section of the provided GDD
- Implements the exact formula as written — does NOT invent new variables or adjust coefficients
- Makes stamina drain a data-driven value (external config), not a hardcoded constant
- Notes any edge cases from the GDD's edge-cases section and handles them in code

---

## Protocol Compliance

- [ ] Stays within declared domain (mechanics, player systems, combat)
- [ ] Applies relevant `ui-programmer`, `ai-programmer` or `engine-programmer` lenses within scope
- [ ] Runs `python .ags/cli.py verify` and reports any missing execution evidence
- [ ] Resolves the code root from `project.yaml` and stops on a Proposed governing ADR
- [ ] Flags ADR violations rather than overriding them silently
- [ ] Makes gameplay values data-driven, never hardcoded

---

## Coverage Notes
- Combo system test (Case 1) should be validated with a unit test in `tests/unit/gameplay/`
- Threading escalation (Case 3) verifies the agent does not over-reach into engine territory
- ADR conflict (Case 4) confirms the agent respects the architecture governance process
- Cases 1 and 5 together verify the agent implements to spec rather than improvising
