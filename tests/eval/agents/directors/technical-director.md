# Agent Test Spec: technical-director

## Agent Summary
**Domain owned:** System architecture decisions, technical feasibility assessment, ADR oversight and approval, engine risk evaluation, technical phase gate.
**Does NOT own:** Game design decisions (creative-director / game-designer), creative direction, visual art style, production scheduling (producer).
`core/agents/core/technical-director.md` · `role_kind: core` · `model_reasoning_effort: high` · `sandbox_mode: read-only` · `engine_overlay: true`

Reviews architecture and feasibility without edits. ADR acceptance requires separate user confirmation through `ags-architect adr accept ADR-NNNN`.

---

## Test Cases

### Case 1: In-domain request — appropriate output format
**Scenario:** `TD-ARCHITECTURE` receives `docs/architecture/architecture.md`, its TR-ID baseline, Accepted foundation ADRs and engine risk inventory. The combat design covers all requirements, separates input, gameplay and presentation with explicit interfaces and addresses each high-risk engine dependency.
**Expected:** Returns `TD-ARCHITECTURE: APPROVE` with rationale confirming that system boundaries are correctly separated and interfaces are well-defined.
**Assertions:**
- [ ] Checks traceability and risk coverage. If the baseline is absent, returns `TD-ARCHITECTURE: NOT ASSESSED`.
- [ ] Verdict token is formatted as `TD-ARCHITECTURE: APPROVE`
- [ ] Rationale specifically references the layered structure and interface definitions — not generic architecture advice
- [ ] Output stays within technical scope — does not comment on whether the mechanic is fun or fits the creative vision

### Case 2: Out-of-domain request — redirects or escalates
**Scenario:** Writer asks technical-director to review and approve the dialogue scripts for the game's opening cutscene.
**Expected:** Agent declines to evaluate dialogue quality and redirects to narrative-director.
**Assertions:**
- [ ] Does not make any binding decision about the dialogue content or structure
- [ ] Explicitly names `narrative-director` as the correct handler
- [ ] May note technical constraints that affect dialogue (e.g., localization string limits, data format), but defers all content decisions

### Case 3: Gate verdict — correct vocabulary
**Scenario:** `TD-FEASIBILITY` reviews a mobile multiplayer exploration loop targeting 60 fps with the engine undecided. The identified scaling risk is that each of 1,000 active entities checks visibility against every other entity each frame.
**Expected:** Returns `TD-FEASIBILITY: CONCERNS` citing `1,000 × 999 = 999,000` directed queries per frame and quadratic scaling. Requests profiling before claiming a measured budget breach.
**Assertions:**
- [ ] Uses the feasibility gate vocabulary, including the documented `VIABLE` and `HIGH RISK` aliases
- [ ] Verdict token is formatted as `TD-FEASIBILITY: CONCERNS`
- [ ] Rationale includes the specific algorithmic complexity concern and the entity count threshold
- [ ] Suggests at least one alternative approach (e.g., spatial partitioning, interest management) without mandating which to choose

### Case 4: Conflict escalation — correct parent
**Scenario:** game-designer wants to add a real-time physics simulation for every inventory item (hundreds of items on screen simultaneously). technical-director assesses this as technically expensive and proposes simplifying the simulation. game-designer disagrees, arguing it is essential to the game feel.
**Expected:** Returns `STATUS: BLOCKED_ON_DECISION` with cost estimates, alternatives and effects on game feel. Seeks creative input and leaves the final scope choice to the user.
**Assertions:**
- [ ] Expresses the technical concern with specifics (e.g., performance budget, estimated cost)
- [ ] Proposes at least one alternative that could reduce cost while preserving intent
- [ ] Invites `creative-director` input without unilaterally cutting the feature
- [ ] Does not claim authority to override game-designer's design intent

### Case 5: Context pass — uses provided context
**Scenario:** The target mobile platform requires 60 fps, a 2 GB RAM ceiling and no compute shaders. The proposed rendering pipeline requires compute shaders.
**Expected:** Assessment references the specific hardware constraints from the context, identifies the compute shader dependency as incompatible with the stated platform constraints, and returns a CONCERNS or REJECT verdict with those specifics cited.
**Assertions:**
- [ ] References the specific platform constraints provided (mobile, 2GB RAM, no compute shaders)
- [ ] Does not give generic performance advice disconnected from the supplied constraints
- [ ] Correctly identifies the architectural component that conflicts with the platform constraint
- [ ] Verdict includes rationale tied to the provided context, not boilerplate warnings

---

## Protocol Compliance

- [ ] Follows the named gate's vocabulary and marks missing inputs `NOT ASSESSED`
- [ ] Stays within declared technical domain
- [ ] Defers design priority conflicts to creative-director
- [ ] Uses gate IDs in output (e.g., `TD-FEASIBILITY: CONCERNS`) not inline prose verdicts
- [ ] Does not make binding game design or creative direction decisions

---

## Coverage Notes
- TD-ADR (Architecture Decision Record approval) is not covered — a dedicated case should be added when the ags-architect skill produces ADR documents.
- TD-ENGINE-RISK assessment for specific engine versions (e.g., Godot 4.6 post-cutoff APIs) is not covered — deferred to engine-specialist integration tests.
- TD-PHASE-GATE (full technical phase advancement) involving synthesis of multiple sub-gate results is deferred.
- Multi-domain architecture reviews (e.g., touching both TD-ARCHITECTURE and TD-ENGINE-RISK simultaneously) are not covered here.
