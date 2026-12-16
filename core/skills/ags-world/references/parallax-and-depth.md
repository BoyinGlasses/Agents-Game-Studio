# Parallax Architecture, Multi-Layer Depth & Atmospheric Framing (`ags-world`)

Eliminates flat "cardboard cutout" 2D/2.5D worlds by structuring scenes into a cohesive 7-plane depth stack with atmospheric perspective, living weather motion, near-foreground framing, and shimmer-free pixel snapping.

## 1. The 7-Plane Parallax Depth Stack

Every 2D and 2.5D biome MUST map its art layers across these 7 distinct depth bands so figure-ground readability holds at any scroll speed:

| Plane | Name | Scroll Factor / Depth Band | Contrast & Saturation Rule | Role in Frame |
|---|---|---|---|---|
| **1** | **Sky / Backdrop** | `0.00–0.05x` (Infinity) | Lowest local contrast; soft atmospheric gradient | Biome mood canvas, sun/moon/cloud anchor |
| **2** | **Far Vista / Macro Landmarks** | `0.15–0.25x` | Heavy aerial-perspective fog shift; low chroma; zero pure black | Monumental silhouettes (*Weenies*) & Villeneuve scale anchors |
| **3** | **Mid-Far Environment** | `0.40–0.60x` | Medium-low contrast; muted shadow values; soft edges | Environmental storytelling ruins, forests, distant bridges |
| **4** | **Playable Action Plane** | **`1.00x`** *(Gameplay Plane)* | **Highest local contrast (`min_fg_bg_luma_delta >= 0.14`)**, sharpest edges, crisp contact shadows | Hero, enemies, platforms, hazards, pickups, interactive props |
| **5** | **Mid-Atmospheric Overlays** | `0.95–1.05x` (Behind & just over Plane 4) | Additive/translucent low-alpha light shafts, dust motes, drifting mist, embers | Binds action plane physically into the air volume |
| **6** | **Near-Foreground Framing** | `1.15–1.35x` | Darkened silhouettes + subtle lens blur/soft edges restricted to outer `12–18%` frame edges | Roots, pillars, foliage, chains & over-the-lens spores pulling eye inward |
| **7** | **Post-Process Grade** | Screen-space | Biome Color-Grading LUT, subtle vignette, optional tilt-shift DoF (`2.5D`), pixel snap | Unifies all planes into one cohesive optical image |

## 2. 2D Scroll Multipliers vs True Z-Axis Perspective (*Ori / Hollow Knight / Rayman / Octopath*)

Choose the depth engine architecture matching `creative.dimension` and `sprites_2d.render_mode`:

- **2D Orthographic Scroll Multipliers** (`Parallax2D` / `ParallaxLayer` in Godot, camera-delta layer controllers in Unity/Bevy/Web):
  - Best for strict `pixel_art` and flat hand-drawn 2D platforms.
  - **Vertical Damping Rule**: Dampen Y-axis parallax to `30–60%` of X-axis speed (`scroll_y = scroll_x * 0.45`) on distant planes so jumping or double-jumping never causes nauseating horizon heave.
- **True Z-Axis Perspective Camera (*Ori*, *Rayman Legends*, *Octopath Traveler* HD-2D, *Hollow Knight* subtle 3D depth)**:
  - Place layered 2D cards, painted meshes, and sprites on real world Z-depth coordinates viewed through a controlled **`30–45°` FOV perspective camera**.
  - Yields mathematically exact parallax on pans AND camera zooms, enables real 3D shadows/lights/fog across depth layers, and supports authentic lens Depth-of-Field separating Planes 2 and 6 from razor-sharp Plane 4.

## 3. Atmospheric Perspective Per Depth Band

Enforce optical aerial perspective strictly as layers recede from `1.0x` toward `0.0x` (pair with `ags-vfx` Shader Recipe 14 *Firewatch / Ori* Depth Fog):
1. **Value Compression**: Lift darkest shadow values progressively toward the biome fog/sky color and cap peak highlights so Plane 2/3 never matches Plane 4's value punch.
2. **Saturation Attenuation**: Reduce chroma stepwise by `20–35%` per receding depth band; reserve peak gamut saturation strictly for Plane 4 focal gameplay targets.
3. **Edge Softening (Craig Mullins)**: Keep hard crisp silhouette edges on Plane 4; soften silhouette contrast and paint lost edges across Planes 1–3 and Plane 6 so peripheral layers never fight the hero for foveal focus.
4. **Zero Pure Black on Distant Layers**: Never paint `#000000` shadows onto Far Vista mountains or backdrops — pure black breaks depth illusion and reads as solid foreground collision.

## 4. Near-Foreground Framing & Over-the-Lens Atmosphere

- **Framing Without Occlusion**: Place darkened Plane 6 elements (gnarled roots, archway edges, hanging chains, dark reeds) along the **bottom corners, upper ceiling eaves, and outer `12–18%` screen border** to create theatrical depth framing. **NEVER** place opaque foreground occluders across central combat sightlines, platform edges, or enemy telegraphs; fade foreground props automatically to `<= 0.25` alpha if the player walks behind them.
- **Over-the-Lens Floating Elements**: Drift sparse, softly out-of-focus atmospheric particles (spores, fireflies, snow, ash, rain streaks) at `1.20–1.45x` scroll velocity across the camera plane so movement carries immediate tactile parallax depth.

## 5. Living Motion & Scale Mastery (Akira Kurosawa & Denis Villeneuve)

- **Akira Kurosawa — Composing Movement & Weather as a Living Character**: **STRICTLY BAN dead, sterile static backgrounds.** Every playable biome must run living motion across at least two depth planes even when the hero stands still: rolling wind waves in grass/banners (`ags-vfx` Shader Recipe 7), drifting fog bands, rain/snow/embers angled with wind direction, flickering torches, or distant wildlife. Weather externalizes the scene's emotional mood.
- **Denis Villeneuve — Macro Scale Contrast**: Contrast the compact `1.0u` hero on Plane 4 against towering `15–40u` architectural monoliths, titanic statues, or abyssal chasm walls on Planes 2–3 surrounded by generous negative space (*Framed Ink*). Scale contrast turns routine traversal into memorable awe.

## 6. Pixel-Perfect Parallax Snap & Seamless Tiling Verification

- **Pixel-Perfect Parallax Snap (Zero Sub-Pixel Shimmer)**: On `pixel_art` games, snap every parallax layer's world offset to integer native texels (or render all parallax planes into the `+2px` overscan native-res viewport per `ags-vfx` Shader Recipe 11 Part B). Ban sub-pixel floating-point scroll drift that causes shimmering single-pixel edges and mixels.
- **Seamless Tiling & Anti-Repetition Audit**:
  - Verify horizontal/vertical wrap edges (`left == right`) show zero brightness jumps, color-gradient steps, or cut-off silhouette seams.
  - Break obvious wallpaper repetition by making tiled strip widths `>= 1.5x` viewport width and scattering unique non-tiled prop decals at **prime-ratio spacing intervals** across Planes 2–3.
- **Visual Verification**: Capture active traversal screenshots and run `python .ags/cli.py media check value <viewport.png>` to verify `min_fg_bg_luma_delta >= 0.14` figure-ground separation and clear silhouette readability at 25% thumbnail scale before `VC-VISUAL-QA`.
