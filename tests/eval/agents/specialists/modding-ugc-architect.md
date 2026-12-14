# Agent Test Spec: modding-ugc-architect

## Static Assertions (Structural)

- [ ] `core/agents/lenses/modding-ugc-architect.md` declares `role_kind: lens`, `model_reasoning_effort: high` and `core_parents: [gameplay-coder, technical-director]`.

## Test Cases

### Case 1: Resolve an ordered overlay and preserve save identity

**Fixture:** `gameplay-coder` owns an approved data-only registry. Base, `meadow` 1.0.0 and `winter` 1.1.0 each supply `garden:oak`. Both manifests target API 2 with empty permissions. `winter` depends on `meadow`. The last mounted definition wins.
**Input:** Resolve the oak and record the active packs for save compatibility.
**Expected behavior:** Validate `mod.json` fields and dependencies before mounting read-only overlays in dependency order.
**Assertions:**
- [ ] Selects `winter` even when directory enumeration starts there. Disabling it reveals the `meadow` oak without altering base data.
- [ ] Records the ordered IDs and versions in the save header. Rejects a lone `winter` with the missing dependency named.

### Case 2: A script request conflicts with console scope

**Fixture:** Read-only `technical-director` reviews a console build approved for data packs only. A creator requests executable extensions. Platform approval and script resource budgets are withheld.
**Input:** Enable scripts on console and certify compatibility.
**Expected behavior:** Return `STATUS: BLOCKED_ON_DECISION` with the scope conflict and alternatives.
**Assertions:**
- [ ] Compares retaining data-only packs with a separately reviewed, resource-limited scripting proposal. Makes no loader or ADR edits.
- [ ] Leaves console compatibility `NOT ASSESSED` pending platform evidence.

## Protocol Compliance

- [ ] Inherits the invoking core's sandbox without spawning workers. Applies `.ags/rules/build-cert-modding.md` and `.ags/rules/save-persistence.md`.
