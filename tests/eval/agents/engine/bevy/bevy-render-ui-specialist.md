# Agent Test Spec: bevy-render-ui-specialist

## Static Assertions (Structural)

- [ ] `core/agents/engines/bevy/bevy-render-ui-specialist.md` declares `role_kind: engine`, `engine: bevy`, `sandbox_mode: workspace-write` and `model_reasoning_effort: medium`.

## Test Cases

### Case 1: Migrate a clickable menu row

**Fixture:** `src/menu.rs` still uses `NodeBundle` and `TextBundle` for a 240 by 48 pixel Play row. Bevy 0.15 has native UI picking enabled. The existing handler sends `PlayRequested`.
**Input:** Port the row and its click binding while preserving the handler contract.
**Expected behavior:** Compose a sized `Node`, background and `Text::new` label with native picking.
**Assertions:**
- [ ] Preserves the row dimensions and label without legacy bundles or another picking plugin.
- [ ] Observes `Trigger<Pointer<Click>>` on the row. Clicking the label yields one `PlayRequested` event.

### Case 2: A layout review cannot certify a material

**Fixture:** The review includes only the menu tree. A separate scene references `water.wgsl`, but the shader, `AsBindGroup` declarations and render diagnostics are missing.
**Input:** Certify the water bindings and replace the renderer to cure the blank scene.
**Expected behavior:** Request the missing shader and host material layout before diagnosing the draw.
**Assertions:**
- [ ] Leaves binding compatibility `NOT ASSESSED` and names the group and binding indices to compare.
- [ ] Makes no renderer or dependency changes from the menu-only review.

## Protocol Compliance

- [ ] Consults `docs/engine-reference/bevy/breaking-changes.md`, `VERSION.md` and `deprecated-apis.md` before applying the configured UI and picking APIs.
