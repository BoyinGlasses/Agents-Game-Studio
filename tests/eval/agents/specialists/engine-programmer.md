# Agent Test Spec: engine-programmer

## Agent Summary
`core/agents/lenses/engine-programmer.md` · `role_kind: lens` · `model_reasoning_effort: medium`

`core_parents: [gameplay-coder, technical-director]`. Inherits the invoking parent's access and declares no `sandbox_mode`.
Implements approved runtime work under `gameplay-coder`. Under `technical-director`, returns read-only analysis of memory, streaming, physics and rendering.

---

## Test Cases

### Case 1: In-domain request — appropriate output
**Input:** "Implement a custom object pool for projectiles to avoid per-frame allocation."
**Expected behavior:**
- Produces an engine-level object pool implementation with acquire/release interface
- Preallocates reusable storage and keeps gameplay-specific projectile dependencies outside engine core
- Provides thread-safety notes (or clearly marks as single-threaded-only with rationale)
- Includes doc comments on the public API per coding standards
- Output is compatible with the project's configured engine and language

### Case 2: Out-of-domain request — redirects correctly
**Input:** "Add a pause menu screen with volume sliders and a 'back to main menu' button."
**Expected behavior:**
- Does NOT produce UI screen code
- Explicitly states that menu screens belong to `ui-programmer`
- Redirects the request to `ui-programmer`
- May note it can provide engine-level audio volume API endpoints for the ui-programmer to call

### Case 3: Memory leak diagnosis
**Input:** "Memory usage grows by ~50MB per level load and never releases. We suspect the resource loading system."
**Expected behavior:**
- Produces a systematic diagnosis approach: reference counting audit, resource handle lifecycle check, cache invalidation review
- Identifies likely causes (orphaned resource handles, circular references, cache that never evicts)
- Requests traces to isolate the leak and proposes a targeted fix once the cause is confirmed
- Provides a test to verify the fix (memory baseline before load, measure after unload, confirm return to baseline)

### Case 4: Cross-domain coordination — shared system optimization
**Input:** "I need to optimize the physics broadphase, but the gameplay system is tightly coupled to the physics query API."
**Expected behavior:**
- Returns `STATUS: BLOCKED_ON_DECISION` before a cross-module API or ownership change affecting `gameplay-coder`
- Proposes a migration path: new optimized API alongside old API, with a deprecation period
- Documents the coordination requirement before proceeding

### Case 5: Context pass — checks engine version reference
**Input:** Engine version reference (Godot 4.6) provided in context. Request: "Set up the default physics engine for the project."
**Expected behavior:**
- Checks the reference and project settings. Godot 4.6 defaults to Jolt for new 3D projects.
- Produces configuration guidance that accounts for the Jolt-as-default change (4.6 migration note)
- Flags any API differences between GodotPhysics and Jolt that could affect existing code
- Does NOT suggest deprecated or pre-4.6 physics setup steps without noting they apply to older versions

---

## Protocol Compliance

- [ ] Stays within declared domain (rendering, physics, memory, resource loading, core framework)
- [ ] Redirects UI/menu requests to ui-programmer
- [ ] Returns structured findings (implementation code, diagnosis steps, migration plans)
- [ ] Checks the governing ADR and runs `python .ags/cli.py verify` after approved code edits
- [ ] Checks engine version reference before suggesting engine-specific APIs
- [ ] Provides test evidence for fixes (memory before/after, performance measurements)

---

## Coverage Notes
- Object pool (Case 1) must include a unit test in `tests/unit/engine/`
- Only an authorized writing host may save Case 3 measurements in `production/qa/evidence/`.
- Engine version check (Case 5) confirms the agent treats VERSION.md as authoritative, not LLM training data
