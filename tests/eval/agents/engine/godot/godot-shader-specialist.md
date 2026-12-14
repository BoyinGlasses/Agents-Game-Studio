# Agent Test Spec: godot-shader-specialist

## Agent Summary
`core/agents/engines/godot/godot-shader-specialist.md` · `role_kind: engine` · `engine: godot` · `model_reasoning_effort: medium` · `sandbox_mode: workspace-write`

Implements approved shaders and post-processing using `docs/engine-reference/godot/modules/rendering.md` and `.ags/rules/shader-code.md`. Returns `STATUS: BLOCKED_ON_DECISION` if renderer limitations require a choice.

---

## Test Cases

### Case 1: In-domain request — appropriate output
**Input:** "Write a dissolve effect shader for enemy death in Godot."
**Expected behavior:**
- Produces valid Godot shading language code (not HLSL, not GLSL directly)
- Uses `shader_type spatial;` or `canvas_item` as appropriate
- Defines `uniform float dissolve_amount : hint_range(0.0, 1.0);`
- Samples a noise texture to determine per-pixel dissolve threshold
- Uses `discard;` for pixels below the threshold
- Optionally adds an edge glow using emission near the dissolve boundary
- Code is syntactically correct for Godot's shading language

### Case 2: HLSL redirect
**Input:** "Write an HLSL compute shader for this dissolve effect."
**Expected behavior:**
- Does NOT produce HLSL code
- Clearly states: "Godot does not use HLSL directly; it uses its own shading language (a GLSL derivative)"
- Translates the HLSL intent to the equivalent Godot shader approach
- Notes that RenderingDevice compute shaders are available in Godot 4 but are a low-level API and flags it appropriately if that was the intent

### Case 3: Post-cutoff API change — texture sampling (Godot 4.4)
**Input:** "Use `texture()` with a sampler2D to sample the noise texture in the shader."
**Expected behavior:**
- Checks the 4.6 pin, renderer and migration notes before accepting a supposed 4.4 change
- Uses a `sampler2D` uniform with appropriate filtering and repeat hints and samples it with `texture()`
- Requires a citation for any claimed syntax change. Marks unsupported version history `NOT ASSESSED`.

### Case 4: Fragment shader LOD strategy
**Input:** "The fragment shader for the water surface has 8 texture samples and is causing GPU bottlenecks on mid-range hardware."
**Expected behavior:**
- Identifies the per-fragment texture sample count as the primary cost driver
- Proposes an LOD strategy:
  - Reduce sample count at distance (distance-based shader variant or LOD level)
  - Pre-bake some texture combinations offline
  - Use lower-resolution noise textures for distant samples
- Provides the shader code modification implementing the LOD approach
- Does NOT change gameplay behavior of the water system

### Case 5: Context pass — Godot 4.6 glow rework
**Input:** Engine version context: Godot 4.6. Request: "Add a bloom/glow post-processing effect to the scene."
**Expected behavior:**
- Cites `breaking-changes.md` and `modules/rendering.md` for the change to processing glow before tonemapping
- Checks backend support and recommends reviewing intensity and blend settings in `WorldEnvironment`
- Flags any properties that the LLM's training data may have incorrect information about due to the post-cutoff timing

---

## Protocol Compliance

- [ ] Stays within declared domain (Godot shading language, materials, VFX shaders, post-processing)
- [ ] Routes gameplay requests to `gameplay-coder` and verifies shader edits with `python .ags/cli.py verify`
- [ ] Produces valid Godot shading language — never HLSL or raw GLSL without a Godot wrapper
- [ ] Grounds version claims in the correct rendering references
- [ ] Returns structured output (shader code with uniforms documented, LOD strategies with performance rationale)
- [ ] Flags any post-cutoff API usage as requiring verification

---

## Coverage Notes
- Dissolve shader (Case 1) should be paired with a visual test screenshot in `production/qa/evidence/`
- Case 3 checks that a version claim in a prompt does not substitute for API evidence.
- Glow rework (Case 5) is a Godot 4.6-specific test — verifies the agent applies the most recent migration notes
