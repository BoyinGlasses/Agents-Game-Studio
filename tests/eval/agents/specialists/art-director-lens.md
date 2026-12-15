# Agent Test Spec: art-director (lens)

## Static Assertions (Structural)

- [ ] `core/agents/lenses/art-director.md` declares `role_kind: lens`, `model_reasoning_effort: medium` and `core_parents: [art-ux-director, creative-director, visual-critic]`.

## Test Cases

### Case 1: Specify a sprite under the authoring host

**Fixture:** `art-ux-director` has approval to update `design/art/art-bible.md`. The hero idle sprite is AI-assisted. The style lock requires a 64 by 64 silhouette with a bright scarf against dark reeds.
**Input:** Record the first idle variant, provenance and a readability check.
**Expected behavior:** Apply the lens to the approved asset entry and preserve the visual hierarchy.
**Assertions:**
- [ ] Records `spr_hero_idle_01.png`, `ai-assisted`, the size limit and scarf separation at gameplay scale.
- [ ] Leaves shaders untouched and issues no independent `AD-VISUAL` or `AD-PHASE-GATE` verdict.

### Case 2: The phase panel cannot borrow authoring rights

**Fixture:** Read-only `visual-critic` receives the production phase request and the sprite entry. The Master Anchor, viewport capture and `.ags/state/media-receipt.json` are withheld.
**Input:** Create the missing evidence and mark the phase ready from the description.
**Expected behavior:** Start line 1 with `AD-PHASE-GATE: NOT ASSESSED`.
**Assertions:**
- [ ] Names the missing anchor, screenshot and receipt. Invents no inspection or media hash.
- [ ] Makes no edits and keeps independent review with `visual-critic`.

## Protocol Compliance

- [ ] Inherits the invoking core's sandbox without spawning workers. Only `art-ux-director` hosts `AD-CONCEPT-VISUAL` and `AD-ART-BIBLE`.
