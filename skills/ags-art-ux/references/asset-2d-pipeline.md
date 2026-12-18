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

## 3. Pipeline Tool-Selection Tree & Multi-Pass 2D Architecture

Choose the production pipeline intentionally — **NEVER improvise hero, boss, NPC, or focal prop sprites out of crude geometric code shapes**:

| Project Need | Mandatory Pipeline | Why |
|---|---|---|
| High-frame-count action, outfit/skin swaps, dynamic 2D lighting | **3D-to-2D Multi-Pass Pre-Render** (*Dead Cells* / *Hades*) | Zero proportion drift, automatic tangent normals, 50+ palettes at near-zero VRAM |
| Heroes/enemies with `>= 4` animation cycles or swappable armor/weapons | **Modular 2D Skeletal Rigging** (`Skeleton2D` in Godot, Unity 2D Animation, Spine, DragonBones) | Hair color, costume details, and proportions stay mathematically 100% locked across every action |
| Classic handcrafted pixel art, snappy VFX bursts, compact 4–8 frame ambient loops | **Frame-by-Frame Raster Sprite Sheets** (Aseprite / hand-drawn) | Direct per-pixel silhouette & smear-frame mastery |

- **HARD BAN on Crude Programmer-Art Primitives**: Never generate production heroes, bosses, NPCs, weapons, or key props by drawing stacked rectangles/ellipses/polygons in Python Pillow, HTML5 Canvas, or engine `_draw()` primitives. Geometric primitives are strictly restricted to debug collision overlays and disposable greybox prototypes.

### A. *Dead Cells* Multi-Pass 2D Asset Architecture (Thomas Vasseur / Motion Twin)
Render a low-poly 3D animated rig with **zero anti-aliasing (nearest-neighbor pixelation)** into **3 UV-synchronized sheets** sharing the exact same `.atlas` packing grid (paired with `ags-vfx` Shader Recipe 13):
1. **Indexed Color / Palette-Map Sheet** (`.png` with `PLTE` chunk or red-channel ramp index): Pixels store **region/shade indices** ("paint-by-numbers") rather than hardcoded RGB. Swapping 50+ outfits, enemy tiers, or biome color moods requires only a tiny **Palette Ramp LUT** texture — zero redrawn frames and minimal VRAM.
2. **Tangent-Space Normal Map Sheet (`*_n.png`)**: Purple-blue-pink tangent normals baked directly from the 3D mesh on matching atlas cells (imported Linear / `sRGB = false`, OpenGL `+Y` unless Unreal `-Y`). Enables live 2D point-light highlights, form shadows, and weapon/torch rim lighting across pixel art.
3. **Emission / Glow Mask (`*_g.png`)**: Binary/grayscale mask isolating eyes, flames, runes, and charged blades so emissive pixels bypass ambient darkness and drive **Selective HDR Bloom** without washing out diffuse armor.

### B. *Hades* 3D-to-2D Ink-Painted Workflow (Jen Zee & Paige Carter / Supergiant)
1. Lock the canonical **2D turnaround / portrait** first (`anchor_<entity>_turnaround.png`).
2. Sculpt and pose the 3D mesh using a translucent 2D overlay so silhouette proportions match the 2D art line-for-line.
3. Bake **AO + Curvature + Thickness** maps as tonal scaffolding, then **hand-paint crisp black ink linework and deliberate brush strokes** directly onto the texture.
4. Render under an unlit or minimally lit painterly material into multi-angle sprite frames — preserving 100% hand-illustrated craft while delivering silky high-frame-rate rotation and combat motion.

### C. Hue-Shifted Value Ramps & 25% Thumbnail Silhouette Test
- **Hue-Shifted Value Ramps (Ban Muddy Black/White Shading)**: Never shade 2D palettes by mixing pure `#000000` or `#FFFFFF` into a base hue. Shift shadow steps cooler and slightly more saturated toward the biome's shadow temperature (e.g., deep violet/indigo) and shift highlights warmer/brighter toward the key light (e.g., warm gold/ivory).
- **25% Thumbnail Silhouette Test**: Shrink every key hero/enemy sprite to **25% native display size** and flood-fill solid black on white. Role, facing direction, and primary threat/weapon silhouette MUST remain unmistakably readable in under 0.5 seconds.

## 4. 2D Animation Craft Principles (Cooper, Cartwright, Sakurai & Medeiros)

### Jonathan Cooper's 5 Fundamentals of Game Animation (*Game Anim*)
Evaluate every gameplay animation in strict priority order:
1. **Feel**: Input triggers immediate visual response on frame 1 (zero sluggish wind-up bloat before player intent registers).
2. **Fluidity**: Transitions between idle, run, jump, attack, and hurt flow smoothly without hard snaps or foot popping.
3. **Readability**: Clear silhouette poses, contrast against ground, and distinct attack shapes readable in peripheral vision.
4. **Context**: Weight, injury, surface footing, and character personality visibly shape posture and speed.
5. **Elegance**: Every frame earns its memory/time budget; reuse clever poses and overlapping trails rather than redundant filler frames.

### Combat Timing, Continuity & Living Motion Laws
- **Asymmetric Anticipation Law (Mariel Cartwright — *Skullgirls* & Masahiro Sakurai)**:
  - **Player Attacks**: Keep startup ultra-crisp (**`1–3f` / `16–50ms` @ 60Hz**) so pressing Attack feels instantaneous and lethal.
  - **Enemy & Boss Attacks**: Exaggerate silhouette wind-up (**`12–36f` / `200–600ms`**) with unmistakable posture pull-back and glint/audio cue so players read intent and react fairly.
- **Ban Robotic Linear Tweens — Favoring Key Poses**: Cluster frames tightly near extreme anticipation and follow-through **key poses** with explosive 1–2f transitions across the middle arc — never space motion evenly across linear timestamps.
- **Smear Frames & Trajectory Arcs**: On fast melee swings, dashes, or recoils, replace rigid mid-swing limbs with **1–2f tapered smear frames** following a clean circular/parabolic arc so 12–24 fps animation reads at 60 fps speed.
- **Combat Frame-Data Law**: Structure melee/projectile animations as `Startup (asymmetric anticipation)` -> `Active (1-3f snappy impact + motion smear)` -> `Hitstop Hold` -> `Ease-Out Recovery (final 35% cancel window)`.
- **Seamless Loop & Mid-Stride Continuity**: Every looping cycle (`idle`, `run`, `walk`, `fly`) MUST bridge its last frame smoothly back to frame 0 with zero bounding-box jump, foot-pivot pop, or blank flicker; match foot-plant phases across locomotion transitions (**Mid-Stride Continuity**) and sync stride distance to world velocity (zero ice-skating).
- **Secondary Motion & Overlapping Action**: Capes, scarves, hair, belts, foliage, and heavy weapon tails MUST **lag `1–2` frames** behind torso acceleration and overshoot/settle after the body stops.
- **Volume-Conserving Squash & Stretch**: Maintain constant area (`scale_x * scale_y == 1.0`, e.g., takeoff `(0.82, 1.22)`, land `(1.25, 0.80)`).

## 5. Mandatory Post-Process, QA & Critique Loop
1. Run `python .ags/cli.py media process clean-sprite --input <raw.png> --out assets/art/spr_<ctx>_<name>_<var>.png` (when Pillow/ImageMagick available).
2. Run `python .ags/cli.py media check sprite <sheet.png> --anchor design/art/anchors/anchor_<entity>_turnaround.png` — checks 3-band (top/mid/bottom) color-histogram drift (`<= max_band_color_drift`), CIE Lab Delta-E76 palette adherence (`<= max_delta_e`), opaque height/mass stability (`<= max_scale_drift_pct`), foot-pivot jitter (`<= max_pivot_jitter_px`), and `render_mode` mixel/halo rules.
3. Stitch inspection sheet: `python .ags/cli.py media process contact-sheet --input <sheet.png> --out production/qa/evidence/<story-slug>/<name>_contact.png`.
4. Run `python .ags/cli.py media check all` and dispatch read-only `visual-critic` (`VC-VISUAL-QA`) with the contact sheet, anchor, and full `media_hash`.
