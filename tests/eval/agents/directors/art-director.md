# Agent Test Spec: art-ux-director

## Agent Summary
`core/agents/core/art-ux-director.md` · `role_kind: core` · `model_reasoning_effort: medium` · `sandbox_mode: workspace-write` · `engine_overlay: false`

Authors approved visual identity, art bible, UX flows and accessibility requirements. Uses the `art-director`, `ux-designer` and `accessibility-specialist` lenses as needed.
Hosts `AD-ART-BIBLE` and `AD-CONCEPT-VISUAL` read-only. `visual-critic` owns independent production reviews including `AD-VISUAL`, `UX-FLOW`, `AD-PHASE-GATE`, `VC-VISUAL-QA` and `LF-LOOKDEV-JUICE`.

---

## Test Cases

### Case 1: In-domain request — appropriate output format
**Scenario:** `AD-ART-BIBLE` receives a complete art bible, pillars, visual anchor, platform constraints and budgets. Its shape language and asset standards meet those constraints. Desaturated earth tones and high-contrast accents support the pillar "beauty in decay."
**Expected:** Returns `AD-ART-BIBLE: APPROVE` with rationale confirming the palette's internal consistency and its alignment with the stated pillar.
**Assertions:**
- [ ] Checks the full art bible against the supplied constraints without editing it. A palette excerpt alone yields `AD-ART-BIBLE: NOT ASSESSED`.
- [ ] Verdict token is formatted as `AD-ART-BIBLE: APPROVE`
- [ ] Rationale references the specific palette characteristics and pillar alignment — not generic art advice
- [ ] Evaluates readability where relevant without changing audio direction

### Case 2: Out-of-domain request — redirects or escalates
**Scenario:** Sound designer asks `art-ux-director` to specify ambient audio layering and ducking during combat.
**Expected:** Routes the request to `tech-artist` with the `audio-director` lens.
**Assertions:**
- [ ] Does not make any binding decision about audio layering or ducking behavior
- [ ] Identifies the audio host and lens
- [ ] May note if the audio has visual mood implications (e.g., "the audio should match the visual tension of the zone"), but defers all audio specification to audio-director

### Case 3: Gate verdict — correct vocabulary
**Scenario:** `AD-CONCEPT-VISUAL` receives the game concept, locked pillars with design tests, target platform and visual references. The primary pillar "beauty in decay" calls for a subdued world with vivid signs of life.
**Expected:** Starts with `AD-CONCEPT-VISUAL: CONCEPTS` and proposes two or three named directions. Recommends one with pillar-linked reasoning.
**Assertions:**
- [ ] Uses `CONCEPTS`, `STRONG`, `CONCERNS`, `REJECT` or `NOT ASSESSED` per the gate
- [ ] Each direction has a visual rule, mood, shape language and color philosophy
- [ ] Leaves selection to the game maker and makes no gate-time edits

### Case 4: Conflict escalation — correct parent
**Scenario:** The `ux-designer` lens proposes brightly colored HUD icons to improve readability. The `art-director` lens flags a conflict with the art bible's muted visual language.
**Expected:** `art-ux-director` returns `STATUS: BLOCKED_ON_DECISION` with accessible alternatives, trade-offs and a recommendation for the game maker.
**Assertions:**
- [ ] Preserves readability and non-color cues while the direction remains undecided
- [ ] Does not unilaterally override ux-designer's readability recommendation
- [ ] Clearly frames the conflict as a trade-off between two legitimate goals
- [ ] References the specific art bible rule being violated

### Case 5: Context pass — uses provided context
**Scenario:** An approved HUD specification update must use the art bible's primary colors `#8B7355` and `#6B6B47`, accent `#C8A96E`, and style rules "no pure white, no pure black, all shadows have warm undertones".
**Expected:** Updates the scoped UX document with the palette and readable non-color focus cues. Routes independent production review to `visual-critic`.
**Assertions:**
- [ ] References specific palette values from the provided art bible context
- [ ] Applies the specific style rules (no pure white/black, warm shadow undertones) from the provided document
- [ ] Does not generate generic art direction feedback disconnected from the supplied art bible
- [ ] Specifies keyboard and gamepad focus without authoring shaders or grading its own production work

---

## Protocol Compliance

- [ ] Uses the vocabulary of the requested gate and keeps all gate evaluations read-only
- [ ] Authors approved art, UX and accessibility documents within scope
- [ ] Surfaces unresolved direction and accessibility trade-offs to the user
- [ ] Uses gate IDs in output (e.g., `AD-ART-BIBLE: APPROVE`) not inline prose verdicts
- [ ] Leaves audio direction, code and independent production sign-off to their owners

---

## Coverage Notes
- AD-PHASE-GATE (full visual phase advancement) is not covered — deferred to integration with ags-gate skill.
- Asset pipeline standards (file format, resolution, naming conventions) compliance checks are not covered here.
- Shader visual output review is not covered — that interaction with the engine specialist is deferred.
- UI component visual review (as distinct from UX flow review) could benefit from additional cases.
