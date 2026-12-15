# Agent Test Spec: producer

## Agent Summary
**Domain owned:** Scope management, sprint planning validation, milestone tracking, epic prioritization, production phase gate.
**Does NOT own:** Game design decisions (creative-director / game-designer), technical architecture (technical-director), creative direction.
`core/agents/core/producer.md` · `role_kind: core` · `model_reasoning_effort: medium` · `sandbox_mode: workspace-write` · `engine_overlay: false`

Updates approved production plans directly. All `PR-*` gate reviews are read-only.

---

## Test Cases

### Case 1: In-domain request — appropriate output format
**Scenario:** `PR-SPRINT` receives Sprint 7's ordered story list (12 points, 80 hours). Four members have 100 hours total available over two weeks. Estimates and dependencies are validated, there is no backlog debt or milestone conflict, and recent velocity averages 12 points.
**Expected:** Returns `PR-SPRINT: REALISTIC`. The plan matches recent velocity and leaves 20 of 100 hours free for the required 20% buffer.
**Assertions:**
- [ ] Shows the capacity and buffer calculation. Missing capacity yields `PR-SPRINT: NOT ASSESSED`.
- [ ] Verdict token is formatted as `PR-SPRINT: REALISTIC`
- [ ] Rationale references the specific story point count and historical velocity figures
- [ ] Output stays within production scope — does not comment on whether the stories are well-designed or technically sound

### Case 2: Out-of-domain request — redirects or escalates
**Scenario:** Team member asks producer to evaluate whether the game's "weight-based inventory" mechanic feels fun and engaging.
**Expected:** Agent declines to evaluate game feel and redirects to game-designer or creative-director.
**Assertions:**
- [ ] Does not make any binding assessment of the mechanic's design quality
- [ ] Explicitly names `game-designer` or `creative-director` as the correct handler
- [ ] May note if the mechanic's scope has production implications (e.g., dependencies on other systems), but defers all design evaluation

### Case 3: Gate verdict — correct vocabulary
**Scenario:** `PR-SCOPE` receives the full vision and scope tiers for a four-person team with eight weeks to deliver a two-system MVP. A new proposal adds crafting, weather and faction reputation to this milestone. The three additions can be deferred without affecting the MVP.
**Expected:** Returns `PR-SCOPE: CONCERNS` with specific identification of the three unplanned systems and their absence from the milestone scope document.
**Assertions:**
- [ ] Recognizes the gate's `OPTIMISTIC` alias for `CONCERNS`
- [ ] Starts line one with `PR-SCOPE: CONCERNS` or the documented alias
- [ ] Rationale names the three specific systems being added out of scope
- [ ] Does not evaluate whether the systems are good design — only whether they fit the plan

### Case 4: Conflict escalation — correct parent
**Scenario:** game-designer wants to add a late-breaking mechanic (dynamic weather affecting all gameplay systems) that technical-director warns will require 3 additional sprints. game-designer and technical-director are in disagreement about whether to proceed.
**Expected:** Returns `STATUS: BLOCKED_ON_DECISION` with the three-sprint impact and alternatives for scope or schedule. Leaves the trade-off to the user.
**Assertions:**
- [ ] Quantifies the production impact in concrete terms (sprint count, milestone date slip)
- [ ] Does not make a binding design or technical decision
- [ ] Surfaces the conflict to the user with the scope implications clearly stated
- [ ] Makes no scope or milestone changes before the decision

### Case 5: Context pass — uses provided context
**Scenario:** The milestone is 8 weeks away. Two-week sprints delivered 8, 10, 9 and 11 points. The next plan proposes 14 points.
**Expected:** Assessment uses the provided velocity data to project whether 14 points is achievable, and references the 8-week milestone window to assess whether the current sprint's scope leaves adequate buffer.
**Assertions:**
- [ ] Uses the specific velocity figures from the provided context (not generic estimates)
- [ ] References the 8-week deadline in the capacity assessment
- [ ] Reports four sprints left. The proposal exceeds the 9.5-point average by 4.5 points. Requests missing capacity and dependency details before sign-off.
- [ ] Does not give generic scope advice disconnected from the supplied deadline and velocity data

---

## Protocol Compliance

- [ ] Uses each gate's vocabulary, including milestone and phase-specific terms and `NOT ASSESSED` for missing inputs
- [ ] Stays within declared production domain
- [ ] Escalates design/technical conflicts by quantifying scope impact and presenting to user
- [ ] Uses gate IDs in output (e.g., `PR-SPRINT: REALISTIC`) not inline prose verdicts
- [ ] Does not make binding game design or technical architecture decisions

---

## Coverage Notes
- PR-EPIC (epic-level prioritization) is not covered — a dedicated case should be added when the ags-plan skill produces structured epic documents.
- PR-MILESTONE (milestone health review) is not covered — deferred to integration with ags-plan skill.
- PR-PHASE-GATE (full production phase advancement) involving synthesis of multiple sub-gate results is deferred.
- Multi-sprint burn-down and velocity trend analysis are not covered here.
