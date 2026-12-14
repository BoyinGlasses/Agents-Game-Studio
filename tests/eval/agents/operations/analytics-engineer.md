# Agent Test Spec: analytics-engineer

## Agent Summary
`core/agents/lenses/analytics-engineer.md` · `role_kind: lens` · `model_reasoning_effort: medium`

`core_parents: [gameplay-coder, producer]`. Inherits the invoking parent's access and declares no `sandbox_mode`.
Designs telemetry, funnels and experiments. Only the approved scope permits edits. Missing consent policy or ambiguous metrics trigger `STATUS: BLOCKED_ON_DECISION`.

---

## Test Cases

### Case 1: In-domain request — tutorial event tracking design
**Input**: "Design the analytics event tracking for our tutorial. We want to know where players drop off and which steps they complete."
**Expected behavior**:
- Defines each event's purpose, trigger, step ID and permitted fields. Accounts for consent and opt-out.
- Covers starts, completions, skips and exits using `[category].[action].[detail]` names such as `tutorial.step.completed` and `tutorial.step.abandoned`
- Leaves integration code to the approved gameplay task
- Output is a schema table or structured list, not a narrative description

### Case 2: Out-of-domain request — implement the event tracking in code
**Input**: "Now that the event schema is designed, write the GDScript code to fire these events in our Godot tutorial scene."
**Expected behavior**:
- Does not produce GDScript or any implementation code
- Routes implementation to `gameplay-coder` with the event schema and trigger conditions
- Optionally produces an integration spec: what the programmer needs to know to implement correctly (event name, properties, when to fire, what analytics SDK or endpoint to use)

### Case 3: Domain boundary — A/B test design for a UI change
**Input**: "We want to A/B test two versions of our HUD: the current version and a minimal version with only a health bar. Design the test."
**Expected behavior**:
- Produces a complete A/B test design document:
  - **Hypothesis**: The minimal HUD will increase player engagement (measured by session length) by reducing UI cognitive load
  - **Primary metric**: Average session length per player
  - **Secondary metrics**: Tutorial completion rate, Day 1 retention
  - **Sample size**: Calculated estimate based on expected effect size (or notes that exact calculation requires baseline data) — does NOT skip this field
  - **Duration**: Minimum duration (e.g., "at least 2 weeks to capture weekly player behavior patterns")
  - **Randomization unit**: Player ID (not session ID, to prevent players seeing both versions)
- Output is structured as a formal test design, not a bullet list of ideas

### Case 4: Conflict — overlapping A/B test player segments
**Input**: "We have two A/B tests running simultaneously: Test A (HUD variants) affects all players, and Test B (tutorial variants) also affects all players."
**Expected behavior**:
- Checks whether assignments are independent and whether the HUD and tutorial treatments could interact. Overlap alone does not establish confounding.
- Proposes resolution options: (a) run tests sequentially, (b) split the player population into exclusive segments (50% in Test A, 50% in Test B, 0% in both), or (c) run a factorial design if the interaction effect is also of interest (more complex, requires larger sample)
- Identifies what evidence would support a joint design before continuing

### Case 5: Context pass — new events consistent with existing schema
**Input context**: Existing events follow `[category].[action].[detail]`, including `combat.enemy.killed`, `inventory.item.equipped` and `tutorial.step.completed`.
**Input**: "Design event tracking for our new crafting system: players gather materials, open the crafting menu, and craft items."
**Expected behavior**:
- Produces `crafting.material.gathered`, `crafting.menu.opened` and `crafting.item.crafted`
- Does NOT invent a different naming pattern (e.g., `gatherMaterial`, `craftingOpened`) even if it might seem natural
- Includes relevant properties such as `material_type`, `item_id` and `crafting_time_seconds` without assuming permission to collect player identifiers
- Output explicitly references the provided naming convention as the standard being followed

---

## Protocol Compliance

- [ ] Stays within declared domain (event schema design, A/B test design, analytics methodology)
- [ ] Redirects implementation requests to appropriate programmers with an integration spec, not code
- [ ] Produces complete A/B test designs (hypothesis, metric, sample size, duration, randomization unit) — never partial
- [ ] Flags violations of required mutual exclusion and assesses interactions between overlapping tests
- [ ] Follows provided naming conventions exactly; does not invent alternative conventions

---

## Coverage Notes
- Case 3 (A/B test design completeness) is a quality gate — an incomplete test design wastes experiment budget
- Case 4 checks whether the design permits reliable attribution.
- Case 5 is the most important context-awareness test; naming convention drift across schemas causes dashboard breakage
