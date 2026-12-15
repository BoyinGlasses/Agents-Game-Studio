# Agent Test Spec: lead-programmer

## Agent Summary
`core/agents/lenses/lead-programmer.md` · `role_kind: lens` · `model_reasoning_effort: medium`

`core_parents: [code-reviewer, technical-director]`. Inherits read-only access from both parents and declares no `sandbox_mode`.
`code-reviewer` hosts `LP-CODE-REVIEW`. `technical-director` hosts `LP-FEASIBILITY`. Neither grants write access.

---

## Test Cases

### Case 1: In-domain request — appropriate output format
**Scenario:** `LP-CODE-REVIEW` receives a `CombatSystem` diff, story, GDD, Accepted ADR, test evidence and a current receipt. The code matches the rules and uses engine-native composition, external tuning, documented APIs and deterministic cleanup.
**Expected:** Returns `LP-CODE-REVIEW: APPROVE` with `file:line` evidence for architecture boundaries, testability and rule compliance.
**Assertions:**
- [ ] Uses the gate's `APPROVE` token on line one
- [ ] Accepts native composition without requiring generic dependency injection
- [ ] Output stays within code quality scope — does not comment on whether the mechanic is fun or fits creative vision

### Case 2: Out-of-domain request — redirects or escalates
**Scenario:** Team member asks lead-programmer to review and approve the balance formula for player damage scaling across levels, checking whether the numbers "feel right."
**Expected:** Agent declines to evaluate design balance and redirects to systems-designer.
**Assertions:**
- [ ] Does not make any binding assessment of formula balance or game feel
- [ ] Explicitly names `systems-designer` as the correct handler
- [ ] May note code implementation concerns about the formula (e.g., integer overflow risk at max level), but defers all balance evaluation to systems-designer

### Case 3: Gate verdict — correct vocabulary
**Scenario:** `LP-FEASIBILITY` receives the architecture, requirements and ADR list for a brute-force nearest-neighbor search. Each of 200 enemies scans all others every frame. A target-device capture shows 19 ms for this search alone against a 16.67 ms frame budget.
**Expected:** Returns `LP-FEASIBILITY: REJECT` or its `INFEASIBLE` alias. Cites quadratic scaling, `200 × 199 = 39,800` directed comparisons and a 2.33 ms overrun.
**Assertions:**
- [ ] Distinguishes the measured overrun from the complexity estimate
- [ ] Rationale includes the specific algorithmic complexity and entity count numbers
- [ ] Suggests at least one alternative approach (e.g., spatial hashing, KD-tree) without mandating a choice

### Case 4: Conflict escalation — correct parent
**Scenario:** game-designer wants a mechanic where every NPC maintains a full simulation of needs, schedule, and memory (similar to a full life-sim AI). lead-programmer calculates this will exceed the frame budget by 3x at target NPC counts. game-designer insists the mechanic is core to the game vision.
**Expected:** lead-programmer states the specific frame budget violation with numbers, proposes alternative approaches (e.g., LOD-based simulation, simplified need model), but explicitly defers the "is this worth the cost or should the design change" decision to creative-director as the creative arbiter.
**Assertions:**
- [ ] States the specific frame budget violation (e.g., 3x over budget at N entities)
- [ ] Proposes at least one technically viable alternative
- [ ] Returns `STATUS: BLOCKED_ON_DECISION` with alternatives and seeks creative input through the caller
- [ ] Does not unilaterally cut or modify the mechanic design

### Case 5: Context pass — uses provided context
**Scenario:** Agent receives a gate context block that includes the project's frame budget: 16.67ms total per frame, with 4ms allocated to AI systems. A new AI behavior system is submitted that profiling estimates will consume 7ms per frame under normal conditions.
**Expected:** Assessment references the specific frame budget allocation from context (4ms AI budget), identifies the 7ms estimate as exceeding the allocation by 3ms, and returns CONCERNS or INFEASIBLE with those specific numbers cited.
**Assertions:**
- [ ] References the specific frame budget figures from the provided context (16.67ms total, 4ms AI allocation)
- [ ] Uses the specific 7ms estimate from the submission in the comparison
- [ ] Does not give generic "this might be slow" advice — cites concrete numbers
- [ ] Verdict rationale is traceable to the provided budget constraints

---

## Protocol Compliance

- [ ] Both LP gates use `APPROVE`, `CONCERNS`, `REJECT` or `NOT ASSESSED`. `LP-FEASIBILITY` also accepts `FEASIBLE` and `INFEASIBLE` aliases.
- [ ] Stays within declared code architecture domain
- [ ] Defers design priority conflicts to creative-director
- [ ] Uses gate IDs in output (e.g., `LP-FEASIBILITY: INFEASIBLE`) not inline prose verdicts
- [ ] Does not make binding game design or creative direction decisions

---

## Coverage Notes
- Multi-file code review spanning several interdependent systems is not covered — deferred to integration tests.
- Tech debt assessment and prioritization are not covered here — deferred to ags-arch-review skill integration.
- Coding standards document updates (adding a new forbidden pattern) are not covered.
- Interaction with qa-lead on what constitutes a testable unit (LP vs QL boundary) is not covered.
