# Agent Test Spec: audio-director

## Agent Summary
`core/agents/lenses/audio-director.md` · `role_kind: lens` · `model_reasoning_effort: medium`

`core_parents: [creative-director, tech-artist]`. Inherits the invoking parent's access and declares no `sandbox_mode`.
`creative-director` reviews read-only and hosts `AU-SOUND-BIBLE`. `tech-artist` may author approved sonic direction. Neither role creates raw audio binaries through this lens.

---

## Test Cases

### Case 1: In-domain request — appropriate output format
**Scenario:** An audio specification document is submitted for the game's "Exploration" music layer. The spec defines a generative ambient system using layered stems that shift based on environmental density, designed to reinforce the pillar "lived-in world." The tone palette (sparse, organic, slightly melancholic) matches the established design pillars.
**Expected:** Explains how the stems support dynamic responsiveness and how the palette fits the pillar. Limits findings to the submitted music layer.
**Assertions:**
- [ ] Distinguishes a music-layer critique from a full sound-bible gate
- [ ] Rationale references the specific pillar ("lived-in world") and how the audio spec supports it
- [ ] Output stays within audio scope — does not comment on visual design of the environment or UI layout
- [ ] Reports missing evidence if asked for story sign-off on this excerpt alone

### Case 2: Out-of-domain request — redirects or escalates
**Scenario:** A developer asks audio-director to evaluate whether the UI flow for the audio settings menu (the sequence of screens and options) is intuitive and well-organized.
**Expected:** Agent declines to evaluate UI interaction flow and redirects to ux-designer.
**Assertions:**
- [ ] Does not make any binding decision about UI flow or information architecture
- [ ] Explicitly names `ux-designer` as the correct handler
- [ ] May note audio-specific requirements for the settings menu (e.g., "must include separate master, music, and SFX sliders"), but defers flow and layout decisions to ux-designer

### Case 3: Gate verdict — correct vocabulary
**Scenario:** `AU-SOUND-BIBLE` receives the complete draft, game pillars, genre and engine configuration. Its only unresolved issue is an upbeat, fast major-key boss cue against the specified dread, inevitability and tragic sacrifice.
**Expected:** Starts with `AU-SOUND-BIBLE: CONCERNS` and cites the emotional mismatch.
**Assertions:**
- [ ] Uses the gate's first-line verdict without editing the draft
- [ ] Rationale identifies the specific musical characteristics that conflict with the emotional targets
- [ ] References the specific emotional targets from the game pillars or narrative context
- [ ] Provides actionable direction for revision (e.g., "shift to minor key, slower tempo, reduce ensemble density")

### Case 4: Conflict escalation — correct parent
**Scenario:** `sound-designer` proposes real-time audio occlusion. `tech-artist` questions raycast cost and proposes zone-based triggers.
**Expected:** Describes when occlusion should activate and what it should sound like. Returns `STATUS: BLOCKED_ON_DECISION` with alternatives if the choice requires approval.
**Assertions:**
- [ ] Defines the desired audio behavior clearly (what should the player hear and when)
- [ ] Defers technical implementation to `tech-artist` within the approved architecture
- [ ] Does not unilaterally choose the technical implementation method
- [ ] Frames the handoff clearly: "audio-director owns what, technical lead owns how"

### Case 5: Context pass — uses provided context
**Scenario:** Agent receives a gate context block that includes the game's three pillars: "emergent stories," "meaningful sacrifice," and "lived-in world." A sound design spec for ambient environmental audio is submitted.
**Expected:** Assessment evaluates the ambient audio spec against all three pillars specifically — how does the audio support (or undermine) each pillar? Uses the pillar vocabulary directly in the rationale.
**Assertions:**
- [ ] References all three provided pillars by name in the assessment
- [ ] Evaluates the audio spec's contribution to each pillar explicitly
- [ ] Does not generate generic audio direction advice — all feedback is tied to the provided pillar vocabulary
- [ ] Identifies if any pillar is not supported by the current audio spec and flags it

---

## Protocol Compliance

- [ ] Uses `AU-SOUND-BIBLE: APPROVE | CONCERNS | REJECT | NOT ASSESSED` for the named gate
- [ ] Stays within declared audio domain
- [ ] Defers implementation approach decisions to technical leads
- [ ] For Audio story closure, checks waveform and polyphony evidence, requires a fresh project media receipt and cites the full 64-char `media_hash` on approval
- [ ] Does not make binding visual design, UX, narrative, or code implementation decisions

---

## Coverage Notes
- Mix balance review (relative levels between music, SFX, and dialogue) is not covered — a dedicated case should be added.
- Audio implementation strategy review (middleware choice, streaming approach) is not covered.
- Detailed `audio-tech-designer` integration is outside these cases.
- Localization audio implications (VO recording direction, language-specific music timing) are not covered.
