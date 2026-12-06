# 2D Asset Production, Anti-Drift & Animation Craft (`ags-art-ux`)

Prevents sprite style drift, height collapse, pixel-art mixels, alpha halos, and robotic linear animation across 2D and 2.5D games.

## 1. Reference-Locked Generation & Master Anchors
- Never begin animation sheets until `design/art/style-bible.yaml` (`style_bible_version: 1`) and `design/art/anchors/anchor_<entity>_turnaround.png` (front / side / 3-quarter / back silhouette + swatches) receive `VC-VISUAL-QA: APPROVE` from read-only `visual-critic`.
- Every generation prompt or tool call MUST pass `anchor_<entity>_turnaround.png`, the locked hex palette from `style-bible.yaml`, and the explicit `sprites_2d.render_mode` (`pixel_art`, `hd_hand_painted`, or `vector_clean`).
- Archive untouched raw exports in `design/assets/raw/` — never inside runtime `assets/`/`Assets/`/`Content/`.

## 2. Pixel-Art vs HD Alpha, Contact Shadows & Atlas Padding
- **`pixel_art` Mode**:
  - Enforce an integer texel grid (zero "mixels" / mixed pixel sizes across sprites or UI).
  - Enforce crisp binary alpha (`a in {0, 255}`; semi-transparent edge pixels `<= 2%`), `filter_nearest`, and `mipmaps = false`.
- **`hd_hand_painted` & `vector_clean` Modes**:
  - Export clean premultiplied or dark-matted anti-aliased edges — zero bright white unpremultiplied fringes (`0 < a < 180` with `R,G,B > 220`).
  - Render grounded 2D contact drop-shadows beneath characters and movable props so sprites never float like pasted stickers.
- **Atlas Gutter & Extrusion Law**: Every packed sprite sheet and UI atlas MUST reserve **`>= 2px` transparent cell gutter + `1px` edge-pixel extrusion** so scaled/rotated sprites never bleed neighbor-frame seams.

## 3. 2D Skeletal Cutout vs Frame-by-Frame Rule
- **Use Modular 2D Skeletal Rigging** (`Skeleton2D` in Godot, Unity 2D Animation, Spine, DragonBones) for heroes/enemies with `>= 4` animation cycles or swappable armor/weapons so hair color, costume details, and proportions stay mathematically 100% locked across every action.
- **Use Raster Sprite Sheets** for authentic pixel art, snappy VFX bursts, and compact 4-8 frame ambient cycles.

## 4. 2D Animation Craft Principles
- **Ban Robotic Linear Tweens**: Use deliberate anticipation, snappy acceleration, overshoot, and ease-out settle curves.
- **Combat Frame-Data Law**: Structure melee/projectile animations as `Startup (anticipation windup)` -> `Active (1-3f snappy impact + motion smear)` -> `Hitstop Hold` -> `Ease-Out Recovery (final 35% cancel window)`.
- **Stride-Matched Locomotion**: Synchronize foot-plant frames to exact world movement distance per cycle (zero ice-skating).
- **Volume-Conserving Squash & Stretch**: Maintain constant area (`scale_x * scale_y == 1.0`, e.g., takeoff `(0.82, 1.22)`, land `(1.25, 0.80)`).

## 5. Mandatory Post-Process, QA & Critique Loop
1. Run `python .ags/cli.py media process clean-sprite --input <raw.png> --out assets/art/spr_<ctx>_<name>_<var>.png` (when Pillow/ImageMagick available).
2. Run `python .ags/cli.py media check sprite <sheet.png> --anchor design/art/anchors/anchor_<entity>_turnaround.png` — checks 3-band (top/mid/bottom) color-histogram drift (`<= max_band_color_drift`), CIE Lab Delta-E76 palette adherence (`<= max_delta_e`), opaque height/mass stability (`<= max_scale_drift_pct`), foot-pivot jitter (`<= max_pivot_jitter_px`), and `render_mode` mixel/halo rules.
3. Stitch inspection sheet: `python .ags/cli.py media process contact-sheet --input <sheet.png> --out production/qa/evidence/<story-slug>/<name>_contact.png`.
4. Run `python .ags/cli.py media check all` and dispatch read-only `visual-critic` (`VC-VISUAL-QA`) with the contact sheet, anchor, and `media_hash[:8]`.
