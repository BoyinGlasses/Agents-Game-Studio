# Agent Test Spec: love2d-specialist

## Static Assertions (Structural)

- [ ] `core/agents/engines/love2d-defold/love2d-specialist.md` declares `role_kind: engine`, `engine: love2d-defold`, `sandbox_mode: workspace-write` and `model_reasoning_effort: medium`.

## Test Cases

### Case 1: Preserve fractional time after a hitch

**Fixture:** LÖVE 11.5 runs `main.lua` with a 20 ms fixed step and an empty accumulator. `love.update` receives 170 ms followed by 10 ms. `love.draw` still uses byte tint `(255, 128, 0, 255)`.
**Input:** Cap elapsed time at 50 ms, preserve the remainder and port the tint.
**Expected behavior:** Use a local accumulator and normalized color channels.
**Assertions:**
- [ ] Runs two steps on the first update and one on the second, with no per-entity table allocation.
- [ ] Uses `(1, 128/255, 0, 1)` or equivalent and runs `python .ags/cli.py verify`.

### Case 2: A Defold proxy request lacks a LÖVE equivalent in scope

**Fixture:** `conf.lua` selects LÖVE 11.5. A task requests `/level#proxy` loading via `msg.post` but supplies no Defold collection or project.
**Input:** Wire the proxy and verify its load callback.
**Expected behavior:** Identify the Defold API and refer that work to `defold-specialist` through the primary worker.
**Assertions:**
- [ ] Leaves `conf.lua` and the LÖVE lifecycle untouched. Does not invent a `love` proxy API.
- [ ] Reports the requested callback `NOT ASSESSED` without a Defold project and run.

## Protocol Compliance

- [ ] Consults `docs/engine-reference/love2d/VERSION.md`, `deprecated-apis.md`, `breaking-changes.md` and `.ags/rules/engine-code.md` before coding.
