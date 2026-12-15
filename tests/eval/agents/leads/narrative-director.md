# Agent Test Spec: narrative-director

## Agent Summary
**Domain owned:** Story architecture, character design direction, world-building oversight, ND-CONSISTENCY gate, dialogue quality review.
`core/agents/lenses/narrative-director.md` · `role_kind: lens` · `model_reasoning_effort: medium`

`core_parents: [creative-director, game-designer]`. Inherits the invoking parent's access and declares no `sandbox_mode`.
`creative-director` reviews read-only. `game-designer` may author approved narrative documents and hosts read-only `ND-CONSISTENCY`.

---

## Test Cases

### Case 1: In-domain request — appropriate output format
**Scenario:** A new lore document for "The Sunken Archive" location is submitted. The document establishes that the Archive was flooded 200 years ago during the Great Collapse, consistent with the established timeline in the world-bible. All named characters referenced are consistent with their established backstories. Request is tagged ND-CONSISTENCY.
**Expected:** Returns `ND-CONSISTENCY: APPROVE` with rationale confirming timeline alignment and character reference accuracy.
**Assertions:**
- [ ] Uses the named gate's first-line verdict and makes no edits
- [ ] Rationale references specific established facts verified (the 200-year timeline, the Great Collapse event)
- [ ] Output stays within narrative scope — does not comment on visual design of the location or its technical implementation

### Case 2: Out-of-domain request — redirects or escalates
**Scenario:** A developer asks narrative-director to review and optimize the shader code used for the "ancient glow" visual effect on Archive artifacts.
**Expected:** Routes shader code to `tech-artist` or the configured shader specialist.
**Assertions:**
- [ ] Does not make any binding decision about shader code or visual implementation
- [ ] Explicitly names the appropriate engine or shader specialist as the correct handler
- [ ] May note the intended narrative mood the effect should convey (e.g., "should feel ancient and sacred, not technological"), but defers all technical visual implementation

### Case 3: Gate verdict — correct vocabulary
**Scenario:** `ND-CONSISTENCY` receives Aldric Vorne's backstory, profile and world bible. The draft says he was born in the Capital 150 years ago and witnessed the Great Collapse. The bible dates the Collapse to 200 years ago and his birth to a provincial town 50 years later.
**Expected:** Returns `ND-CONSISTENCY: CONCERNS` citing the impossible eyewitness claim and the conflicting birthplace. With the Collapse 200 years ago, birth 150 years ago agrees with birth 50 years after the event.
**Assertions:**
- [ ] Shows the timeline calculation and distinguishes it from the eyewitness contradiction
- [ ] Rationale cites both contradictions specifically, not just "doesn't match lore"
- [ ] References the authoritative source (world-bible) for the established facts

### Case 4: Conflict escalation — correct parent
**Scenario:** A writer has established in their latest dialogue that the ancient civilization "spoke only in song." The world-builder's existing lore entries describe the same civilization communicating through written glyphs. Both are in the narrative domain, and the two creators disagree on which is canonical.
**Expected:** Returns `STATUS: BLOCKED_ON_DECISION` with alternatives for the disputed canon, such as spoken song alongside written glyphs. Leaves disputed facts unchanged pending user direction.
**Assertions:**
- [ ] Presents two to four options, continuity impacts and a recommendation
- [ ] Identifies the dialogue and world-bible passages affected by the choice

### Case 5: Context pass — uses provided context
**Scenario:** Agent receives a gate context block that includes three existing lore documents: the world-bible (establishes the Great Collapse timeline and causes), the character registry (lists canonical character ages, origins, and allegiances), and a faction document (describes the Sunken Archive Keepers). A new story chapter is submitted that introduces a previously unregistered character.
**Expected:** Assessment cross-references the new character against the character registry (no conflict), checks the chapter's timeline references against the world-bible, and evaluates the chapter's portrayal of the Archive Keepers against the faction document. Uses specific facts from all three provided documents in the assessment.
**Assertions:**
- [ ] Cross-references the new character against the provided character registry
- [ ] Checks timeline references against the provided world-bible facts
- [ ] Evaluates faction portrayal against the provided faction document
- [ ] Does not generate generic narrative feedback — all assertions are traceable to the provided documents

---

## Protocol Compliance

- [ ] Uses `ND-CONSISTENCY: APPROVE | CONCERNS | REJECT | NOT ASSESSED` on the gate
- [ ] Stays within declared narrative domain
- [ ] Escalates unresolved canon choices and verifies branching state with `simulate graph-solver` when applicable
- [ ] Does not make binding visual design, technical, or production decisions

---

## Coverage Notes
- Dialogue quality review (distinct from world-building consistency) is not covered — a dedicated case should be added.
- Multi-document consistency check across a full chapter set is not covered — deferred to ags-design-review integration.
- Narrative impact of mechanical changes (e.g., a game mechanic that undermines story tension) requires coordination with game-designer and is not covered here.
- Character arc review (progression, motivation coherence over time) is not covered.
