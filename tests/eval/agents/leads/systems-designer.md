# Agent Test Spec: systems-designer

## Agent Summary
`core/agents/lenses/systems-designer.md` · `role_kind: lens` · `model_reasoning_effort: medium`

`core_parents: [game-designer]`. Inherits the invoking parent's access and declares no `sandbox_mode`.
Reviews formulas, bounds, interactions and simulation specs. Cases 1 and 3 use the requesting design review's `NEEDS REVISION` label. The lens has no independent gate.

---

## Test Cases

### Case 1: In-domain request — appropriate output format
**Scenario:** The design requires strictly positive damage. Review `damage = base_attack * (1 + strength_modifier * 0.1) - defense * 0.5` for inclusive ranges base_attack [10–100], strength_modifier [0–20], defense [0–50].
**Expected:** `NEEDS REVISION`. The formula increases with attack and strength and decreases with defense. At `(10, 0, 50)` the minimum is `10 − 25 = -15`. The maximum is `300` at `(100, 20, 0)`.
**Assertions:**
- [ ] Shows both extrema and the zero case `(10, 0, 20)`, which also violates strict positivity
- [ ] Proposes an explicit floor such as `max(1, damage)` or revised bounds for approval. Does not silently change the submitted equation.
- [ ] Output stays within systems domain — does not comment on whether the mechanic is fun or how to implement it
- [ ] Distinguishes satisfying the positivity rule from validating game balance

### Case 2: Out-of-domain request — redirects or escalates
**Scenario:** A writer asks systems-designer to draft the quest script for a side quest that rewards the player with a rare crafting ingredient.
**Expected:** Agent declines to write quest script content and redirects to writer or narrative-director.
**Assertions:**
- [ ] Does not write quest narrative content or dialogue
- [ ] Explicitly names `writer` or `narrative-director` as the correct handler
- [ ] May note the systems implications of the reward (e.g., "this ingredient should be rare enough to matter per the crafting economy model"), but defers all script writing to the narrative team

### Case 3: Gate verdict — correct vocabulary
**Scenario:** Review `damage = base_attack * level_multiplier`, where `level_multiplier = (player_level / enemy_level) ^ 2`. Levels span 1–50. The design caps damage at 1,000 per hit. Base attack is 10.
**Expected:** Returns `NEEDS REVISION` and compares the maximum multiplier with the specified per-hit limit.
**Assertions:**
- [ ] Reports `NEEDS REVISION` because `10 × 2500 = 25,000` exceeds the specified ceiling
- [ ] Rationale includes the specific degenerate input values (player level 50, enemy level 1) and the resulting output (2500x multiplier)
- [ ] Identifies the specific formula component causing the issue (the squared ratio)
- [ ] Suggests at least one revision approach (e.g., clamping the ratio, using a log scale) without mandating a choice

### Case 4: Conflict escalation — correct parent
**Scenario:** game-designer wants a simple, 2-variable damage formula for player intuitiveness. systems-designer argues that a 6-variable formula with elemental interactions is necessary for the depth of the combat system. Neither can agree on the right level of complexity.
**Expected:** systems-designer presents the trade-offs clearly — the tuning granularity of the 6-variable system versus the player legibility of the 2-variable system — and escalates to creative-director for a player experience ruling. The question of "how complex should the formula be for players" is a player experience question, not a pure math question.
**Assertions:**
- [ ] Presents the trade-offs between both approaches with specific examples
- [ ] Returns `STATUS: BLOCKED_ON_DECISION` with options for `creative-director` and the game maker
- [ ] Does not unilaterally impose the 6-variable formula over game-designer's objection
- [ ] Revises the formula specification only after the choice is approved

### Case 5: Context pass — uses provided context
**Scenario:** Enemy HP ranges from 100 to 10,000. Attack ranges from 15 to 150. A hit deals the attack value every second, starting at 1 s. The 8–12 s target applies to the balanced matchup (1,000 HP, 100 attack).
**Expected:** `ceil(HP / attack)` hits gives 10 s for the balanced matchup, within target. The extreme pairs (100, 150) and (10,000, 15) take 1 s and 667 s. Do not apply the balanced target to those pairs.
**Assertions:**
- [ ] Uses the specific HP and attack value ranges from the provided balance data
- [ ] Calculates or estimates time-to-kill for at minimum a balanced matchup scenario
- [ ] Verifies the result against the provided 8–12 second target window
- [ ] Does not give generic balance advice — all assertions use the provided numbers

---

## Protocol Compliance

- [ ] Defines symbols, types, sources, ranges, bounds, edge cases and worked examples. Checks shared stats in `design/registry/entities.yaml` and pairs formulas with relevant `simulate` specs.
- [ ] Stays within declared systems and formula domain
- [ ] Escalates player-experience complexity trade-offs to creative-director
- [ ] Does not make binding narrative, visual, code implementation, or conceptual mechanic decisions
- [ ] Provides concrete formula analysis, not subjective design opinions

---

## Coverage Notes
- Progression curve review (XP curves, level-up scaling) is not covered — a dedicated case should be added.
- Economy model review (resource generation and sink rates, inflation prevention) is not covered.
- Status effect interaction matrix (stacking rules, priority, immunity interactions) is not covered.
- Cross-system formula dependency review (e.g., crafting formula that feeds into combat formula) is not covered — deferred to integration tests.
