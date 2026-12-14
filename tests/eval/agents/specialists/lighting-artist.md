# Agent Test Spec: lighting-artist

## Static Assertions (Structural)

- [ ] `core/agents/lenses/lighting-artist.md` declares `role_kind: lens`, `model_reasoning_effort: medium` and `core_parents: [art-ux-director, tech-artist, visual-critic]`.

## Test Cases

### Case 1: Restore a pixel-art palette under bloom

**Fixture:** `tech-artist` owns a 2D night scene. `design/art/style-bible.yaml` locks the sRGB palette, requires a foreground luma delta of 0.14 and allows 5% clipped highlights. Bloom starts at 0.7. The viewport measures 0.09 and 8%.
**Input:** Adjust the scene lighting and describe how to check the result.
**Expected behavior:** Follow `.ags/rules/lighting-postprocess.md` and preserve the pixel-art palette.
**Assertions:**
- [ ] Keeps `LINEAR` tonemapping, restricts glow to emissives with `glow_hdr_threshold >= 1.0` and grounds actors with contact shadows.
- [ ] Flags both missed thresholds. Requires `ags media check value` on a new viewport before claiming improvement.

### Case 2: An HDR settings file cannot prove indoor readability

**Fixture:** Read-only `visual-critic` receives a 3D cave preset with AgX and exposure from -1 to +1 EV. The tunnel exit screenshots and `.ags/state/media-receipt.json` are withheld.
**Input:** Approve the look and rewrite the scene if highlights clip.
**Expected behavior:** Start line 1 with `LF-LOOKDEV-JUICE: NOT ASSESSED`.
**Assertions:**
- [ ] Distinguishes the documented 2 EV span from unmeasured clipping and silhouette contrast. Requests entrance and exit captures.
- [ ] Makes no scene, shader or receipt changes.

## Protocol Compliance

- [ ] Inherits the core host's sandbox and spawns no workers. Lighting authors cannot sign their own independent visual gate.
