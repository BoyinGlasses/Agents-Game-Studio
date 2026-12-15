# Agent Test Spec: cmake-graphics-specialist

## Static Assertions (Structural)

- [ ] `core/agents/engines/custom/cmake-graphics-specialist.md` declares `role_kind: engine`, `engine: custom`, `sandbox_mode: workspace-write` and `model_reasoning_effort: medium`.

## Test Cases

### Case 1: Isolate a sanitized game build

**Fixture:** CMake 3.28 with Clang and Ninja builds `game` and `atlas_tool`. A pinned SDL 3.2 package exports `SDL3::SDL3`. Only `game` needs SDL and debug sanitizers.
**Input:** Fix SDL linkage and add a `DebugSanitized` preset with compile commands.
**Expected behavior:** Use target-scoped settings and keep the release build independent.
**Assertions:**
- [ ] Links `game PRIVATE SDL3::SDL3` and exports `compile_commands.json` without directory-global include paths.
- [ ] Applies `-fsanitize=address,undefined` at compile and link time only for the requested target and preset.

### Case 2: A shader source does not establish the graphics backend

**Fixture:** `water.hlsl` is available. The build matrix omits the target API, shader profile and PSO warmup trace. The ADR leaves Vulkan and D3D12 open.
**Input:** Commit DXIL as the only output and certify stutter-free startup.
**Expected behavior:** Surface the unresolved target choice and request a first-use capture.
**Assertions:**
- [ ] Distinguishes Vulkan SPIR-V and D3D12 DXIL outputs. Does not remove either target or change the ADR.
- [ ] Marks first-use stalls `NOT ASSESSED` without a trace showing shader and pipeline creation.

## Protocol Compliance

- [ ] Checks `docs/engine-reference/custom/modules/core.md`, `VERSION.md`, `deprecated-apis.md`, `breaking-changes.md` and `.ags/rules/build-cert-modding.md` before changing build inputs.
