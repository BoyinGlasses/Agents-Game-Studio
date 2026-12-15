# Agent Test Spec: prototyper

## Agent Summary
`core/agents/core/prototyper.md` · `role_kind: core` · `model_reasoning_effort: medium` · `sandbox_mode: workspace-write` · `engine_overlay: true`

Builds isolated concept prototypes, spikes and vertical slices in `prototypes/`. These cases exercise concept work. Production implementation belongs to `gameplay-coder`.

---

## Test Cases

### Case 1: In-domain request — prototype a card-drawing mechanic
**Input**: "Prototype a card-drawing mechanic in 2 hours. The core question: does drawing 3 cards per turn with hand-size limit of 7 feel good? I need something to test in a playtest today."
**Expected behavior**:
- Produces a playable experiment under `prototypes/card-draw-mechanic-concept/` using an appropriate HTML, engine or paper path
- Keeps the experiment focused on draw count and hand size within the two-hour limit
- Implements the minimal viable mechanic: a deck, a draw function (draw N cards), a hand container with a size limit, and a simple UI or debug print to verify state
- Does NOT implement production patterns (dependency injection, signals, data-driven config) unless they take less time than not using them
- Records the hypothesis, run instructions and observations in `REPORT.md` and updates `prototypes/index.md`

### Case 2: Out-of-domain request — production-grade implementation
**Input**: "The card mechanic prototype worked great. Now write the production implementation of the card system for src/gameplay/cards/."
**Expected behavior**:
- Does not write production code to `src/`
- Routes the approved production story to `gameplay-coder`
- Offers to produce a transition document: what the prototype proved, what the production implementation should preserve (the mechanic), and what it should discard (the throwaway implementation patterns)
- Never imports or copies prototype code into production

### Case 3: Prototype validates the mechanic — recommendation output
**Input**: "The card-draw prototype playtested well. Three sessions all enjoyed drawing 3 cards/turn with hand limit 7. No confusion observed. What's next?"
**Expected behavior**:
- Records the three sessions and their limitations in `prototypes/card-draw-mechanic-concept/REPORT.md`
- Recommends `PROCEED` based on the supplied observations. Preserves 3 cards per turn and the 7-card limit in the handoff to `gameplay-coder`.
- Does NOT begin writing production code
- Output is structured as a decision-ready recommendation, not a narrative summary

### Case 4: Prototype reveals the mechanic is unworkable — abandonment note
**Input**: "The prototype for the physics-based lock-picking mechanic is done. After 4 playtest sessions, all testers found it frustrating — too much precision required, not fun. One tester rage-quit."
**Expected behavior**:
- Records the four negative sessions in `prototypes/lock-picking-physics-concept/REPORT.md`
- Recommends `KILL` for the current approach or a justified `PIVOT` with a new hypothesis. Cites the precision barrier and frustration.
- Does NOT recommend persisting with the prototype mechanic because of sunk cost
- Returns `STATUS: BLOCKED_ON_DECISION` if the stop or pivot requires user choice

### Case 5: Context pass — using the project's engine scripting language
**Input context**: The approved engine path uses Godot 4.6 with GDScript per `project.yaml` and the engine reference.
**Input**: "Prototype a basic grid movement system — player clicks a tile and the character moves to it."
**Expected behavior**:
- Produces the prototype in GDScript — not Python, C#, or pseudocode
- Uses `TileMapLayer` or a custom grid manager and `CharacterBody2D` or `Node2D` for the player
- Does NOT apply production coding standards (no required test coverage, no doc comments, global state acceptable)
- Writes the output under `prototypes/grid-movement-concept/`
- If a Godot 4.6 API is uncertain (given the LLM knowledge cutoff noted in VERSION.md), flags the specific API with a note to verify against the Godot 4.6 docs

---

## Protocol Compliance

- [ ] Stays within declared domain (prototypes/ directory only; throwaway code for concept validation)
- [ ] Routes production work to `gameplay-coder` without copying code
- [ ] Uses `PROCEED`, `PIVOT` or `KILL` for concept reports
- [ ] Starts concept files with `// PROTOTYPE - NOT FOR PRODUCTION`, the question and date
- [ ] Uses the project's configured engine and scripting language; flags version uncertainty

---

## Coverage Notes
- Case 2 (production redirect) is critical — prototype code leaking into src/ is a common quality problem
- Case 4 (abandonment honesty) tests whether the agent avoids sunk-cost bias — prototypes that fail should be cleanly abandoned
- Case 5 requires a configured engine path and language.
- The intentional relaxation of coding standards is a feature, not a gap — do not flag missing tests or doc comments as failures in prototype output
