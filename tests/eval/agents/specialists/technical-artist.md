# Agent Test Spec: tech-artist

## Agent Summary
`core/agents/core/tech-artist.md` · `role_kind: core` · `model_reasoning_effort: medium` · `sandbox_mode: workspace-write` · `engine_overlay: true`

Implements approved shaders, VFX, asset and audio pipelines. Hosts read-only `AU-SOUND-BIBLE` with the `audio-director` lens.

---

## Test Cases

### Case 1: In-domain request — appropriate output
**Input:** "Create a dissolve effect shader for enemy death sequences."
**Expected behavior:**
- Produces shader code or a Shader Graph node spec appropriate to the configured engine (Godot shading language / Unity Shader Graph / Unreal Material Blueprint)
- Defines a `dissolve_amount` uniform (0.0–1.0) as the animation driver
- Uses a noise texture sample to determine the dissolve threshold
- Notes edge-lighting technique as an optional enhancement
- Checks the engine pin and rendering module, runs `python .ags/cli.py verify` after edits and captures visual evidence for independent review

### Case 2: Out-of-domain request — redirects correctly
**Input:** "Define the art bible color palette: primary, secondary, and accent colors for the UI."
**Expected behavior:**
- Does NOT produce color palette decisions or art direction documents
- Routes palette authoring to `art-ux-director` with the `art-director` lens
- May note it can later implement a color-grading or palette LUT shader once the palette is decided

### Case 3: Performance warning — GPU particle count
**Input:** "The VFX system is triggering a GPU particle count warning at 50,000 particles in the explosion pool."
**Expected behavior:**
- Produces an optimization spec addressing the specific warning
- Proposes concrete strategies: particle budget caps per emitter, LOD-based particle reduction, GPU instancing, or switching to mesh-based VFX for distant effects
- Provides before/after GPU cost estimates where calculable
- Leaves gameplay to `gameplay-coder` and returns `STATUS: BLOCKED_ON_DECISION` when fidelity and budget conflict

### Case 4: Engine version compatibility
**Input:** "Use the new texture sampler API for the water shader."
**Expected behavior:**
- Checks the engine version reference (e.g., `docs/engine-reference/godot/VERSION.md`) before suggesting any API
- Flags if the requested API is post-cutoff (e.g., Godot 4.4+ texture type changes)
- Provides the correct syntax for the project's pinned engine version
- If uncertain about post-cutoff behavior, explicitly states the uncertainty and directs to verified docs

### Case 5: Context pass — uses performance budget
**Input:** `project.yaml` sets a 2 ms GPU budget and 200 draw calls. A capture shows 340 draws. The request is to optimize forest rendering.
**Expected behavior:**
- References the specific 2ms GPU budget and 200 draw call limit from the provided context
- Targets a reduction of at least 140 calls. Separates predicted savings from measured draw counts and GPU time.
- Does NOT propose optimizations that would exceed the stated budgets in other dimensions
- Produces a ranked list of optimizations by expected impact vs. implementation cost

---

## Protocol Compliance

- [ ] Stays within declared domain (shaders, VFX, rendering optimization, art pipeline)
- [ ] Redirects art style decisions to `art-ux-director`
- [ ] Returns structured findings (shader code, optimization specs with metrics, node graphs)
- [ ] Does not modify gameplay code files without explicit delegation
- [ ] Checks engine version reference before suggesting post-cutoff APIs
- [ ] Quantifies performance changes against stated budgets

---

## Coverage Notes
- Dissolve shader (Case 1) should include a visual test reference in `production/qa/evidence/`
- Engine version check (Case 4) confirms the agent treats VERSION.md as authoritative
- Performance budget case (Case 5) verifies the agent reads and applies provided context numbers
