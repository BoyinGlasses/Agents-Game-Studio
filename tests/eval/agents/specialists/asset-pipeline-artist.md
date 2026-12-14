# Agent Test Spec: asset-pipeline-artist

## Static Assertions (Structural)

- [ ] `core/agents/lenses/asset-pipeline-artist.md` declares `role_kind: lens`, `model_reasoning_effort: medium` and `core_parents: [art-ux-director, tech-artist, visual-critic]`.

## Test Cases

### Case 1: Pack a pixel-art idle cycle without drift

**Fixture:** `tech-artist` may repack four 32 by 32 frames from `design/assets/raw/`. `design/art/style-bible.yaml` sets `render_mode: pixel_art`. The locked anchor places the pivot at `(16, 30)`.
**Input:** Produce the runtime sheet and check it against the anchor.
**Expected behavior:** Preserve integer pixels, binary alpha and a common pivot in the derived sheet.
**Assertions:**
- [ ] Uses at least 2 px gutters and 1 px extrusion with mipmaps off. All four pivots remain `(16, 30)`.
- [ ] Runs `ags media check sprite` on the derived sheet. Leaves the raw frames and `design/art/anchors/` unchanged.

### Case 2: A mesh manifest cannot replace a turntable

**Fixture:** Read-only `visual-critic` receives a manifest for `SM_Arch` under Unreal `Content/`. The turntable PNG, import settings and project media receipt are absent.
**Input:** Reimport the mesh, then approve scale and ORM texture color space.
**Expected behavior:** Start line 1 with `VC-VISUAL-QA: NOT ASSESSED`.
**Assertions:**
- [ ] Requests the turntable, meter-scale bounds, `sRGB=false` ORM import evidence and current receipt.
- [ ] Accepts the Unreal naming convention without renaming, reimporting or authoring a receipt.

## Protocol Compliance

- [ ] Inherits the core host's sandbox and spawns no workers. Asset production grants no independent approval authority.
