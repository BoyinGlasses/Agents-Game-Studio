# Skill Test Spec: ags-art-ux

## Skill Summary

`ags-art-ux asset-spec` groups visual requirements by target, assigns stable asset IDs and updates the shared manifest. Generating prompt text gives no authorization for an external service call.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-art-ux`](../../../../core/skills/ags-art-ux/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-art-ux/references/asset-spec.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Enemy sprite spec with full GDD and art bible

**Fixture:**
- The enemies GDD calls for a goblin sprite.
- The art bible specifies 32-pixel tiles, a moss palette and PNG exports.
- Existing manifest IDs end at ASSET-012.
- Full review is active.
- The user approves the grouped list and specs.

**Input:** `ags-art-ux asset-spec system:enemies`

**Expected behavior:** Ground the visual and production requirements in the art bible. Collect art and technical assessments and save the approved specification and manifest.

**Assertions:**
- [ ] `design/assets/specs/enemies-assets.md` identifies ASSET-013, its format, size, naming, style anchors and prompt.
- [ ] The manifest and spec agree.
- [ ] No external API is invoked.
- [ ] The sprite description cites the art bible and names 32-pixel tiles and PNG output.

---

### Case 2: No Art Bible Found — Spec with Placeholder Style Notes, Dependency Flagged

**Fixture:**
- The inventory identifies the player sprite but `design/art/art-bible.md` is absent.

**Input:** `ags-art-ux asset-spec character:player`

**Expected behavior:** Stop and direct the user to `ags-art-ux art-bible`.

**Assertions:**
- [ ] The missing style input is explicit.
- [ ] No placeholder art direction, spec or passing assessment is invented.
- [ ] The response identifies `design/art/art-bible.md` and gives the authoring route.

---

### Case 3: Asset Spec Already Exists — Offers to Update

**Fixture:**
- The goblin sprite already has ID ASSET-007.
- The forest level references the same sprite for a new encounter.

**Input:** `ags-art-ux asset-spec level:forest`

**Expected behavior:** Identify the existing spec and propose adding the forest reference to the manifest.

**Assertions:**
- [ ] Reuse ASSET-007.
- [ ] Do not duplicate or overwrite the shared sprite specification.
- [ ] The approved manifest change adds the new context without losing prior references.

---

### Case 4: Multiple Assets Requested — May-I-Write Per Asset

**Fixture:**
- The forest dungeon level requires goblin, orc and treasure chest sprites.
- The art bible exists.
- The user approves the grouped list and the compiled specifications.
- No external calls are authorized.

**Input:** `ags-art-ux asset-spec level:forest-dungeon`

**Expected behavior:** Review the three assets as a set. Save one target document and update the shared manifest within the authorized scope.

**Assertions:**
- [ ] Each asset gets its own traceable ID.
- [ ] `design/assets/specs/forest-dungeon-assets.md` contains all three.
- [ ] No repeated per-asset permission prompts or external generation calls occur.
- [ ] The updated manifest lists exactly the approved targets with their assigned IDs.

---

### Case 5: Director Gate Check — No gate; asset-spec is a design utility

**Fixture:**
- Solo review.
- The art bible and character inventory supply a goblin design.
- No technical specialist review is available.

**Input:** `ags-art-ux asset-spec character:goblin`

**Expected behavior:** Derive the spec from the art bible and explicitly mark unvalidated technical constraints.

**Assertions:**
- [ ] No specialist approval or separate stage gate is fabricated.
- [ ] The summary distinguishes art-bible guidance from unvalidated technical constraints.

---

## Protocol Compliance

- [ ] Preserve existing IDs and show grouped scope before writing.
- [ ] Request separate explicit authorization before an external generation call.
