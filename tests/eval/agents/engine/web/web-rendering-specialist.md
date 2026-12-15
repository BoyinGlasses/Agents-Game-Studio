# Agent Test Spec: web-rendering-specialist

## Static Assertions (Structural)

- [ ] `core/agents/engines/web/web-rendering-specialist.md` declares `role_kind: engine`, `engine: web`, `sandbox_mode: workspace-write` and `model_reasoning_effort: medium`.

## Test Cases

### Case 1: Mount a PixiJS 8 canvas after initialization

**Fixture:** `src/scene.ts` constructs `new Application({width: 640, height: 360})` and immediately appends the canvas. A delayed `init` holds the renderer pending. `orchard.webp` has a matching atlas manifest.
**Input:** Migrate this scene to PixiJS 8 and render 40 trees from the atlas.
**Expected behavior:** Create the application with no options and await `app.init` with the original dimensions.
**Assertions:**
- [ ] Appends exactly one canvas after the promise resolves. No canvas or renderer access occurs while pending.
- [ ] Reuses the atlas texture for all trees without 40 image loads.

### Case 2: A required WebGL2 path is missing

**Fixture:** The Three.js r172 scene must support WebGL2. The new water pass requires a WebGPU-only feature. No substitute shader or WebGL2 capture is supplied.
**Input:** Ship this pass everywhere and drop the old path.
**Expected behavior:** Return `STATUS: BLOCKED_ON_DECISION` and surface the missing fallback.
**Assertions:**
- [ ] Offers a compatible water pass or retaining the existing effect. Keeps the supported targets intact.
- [ ] Leaves WebGL2 rendering `NOT ASSESSED` without a compatible run.

## Protocol Compliance

- [ ] Consults `docs/engine-reference/web/breaking-changes.md`, `VERSION.md` and `deprecated-apis.md` before changing the assigned renderer.
