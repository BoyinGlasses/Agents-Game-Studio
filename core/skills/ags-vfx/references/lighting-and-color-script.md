# Lighting Architecture & Color Script (`ags-vfx`)

Establishes readable figure-ground value hierarchy, dimension-correct lighting pipelines, and biome color scripts locked to `design/art/style-bible.yaml` (`style_bible_version: 1`).

## 1. Act & Biome Color Script

Map every biome, act, or combat arena to an explicit lighting sheet before lighting production scenes:

| Beat / Biome | Emotional Tone | Key Temp (K) | Fill Temp (K) | Shadow Hue | Fog Density | Value Key (`dark_mood`) | Focal Accent |
|---|---|---|---|---|---|---|---|
| Hub / Sanctuary | Safe, restorative | `3400K` warm lantern | `7500K` twilight blue | `#1A2036` | `0.003` | Mid-low (`false`) | `#FFD166` hearth gold |
| Combat Arena | Tense, crisp | `4500K` neutral-warm | `8200K` slate cool | `#141622` | `0.005` | Low (`true`) | `#FF6B35` hazard / `#4ECDC4` hero |
| Boss Climax | Urgent, high-stakes | `2900K` ember rim | `9000K` storm indigo | `#0E101A` | `0.009` | Low (`true`) | `#FF2A54` danger telegraph |

- **Warm-Key / Cool-Fill Polarity** (or deliberate inverted cool-moonlight / warm-torch polarity): Never light with flat white `(1,1,1)` key and flat grey ambient. Separate lit surfaces from shadows by hue temperature as well as luminance.
- **Lighting Breadcrumbs**: Place subtle luminance pools, rim lights, or emissive landmarks along primary navigation sightlines so players read exits and objectives in under 2 seconds without HUD arrows.

## 2. Value Hierarchy (60-30-10 & Rule-of-Thirds Squint Test)

Desaturate any gameplay viewport to BT.709 linear grayscale (`Y_lin = 0.2126 R_lin + 0.7152 G_lin + 0.0722 B_lin`) and verify the 3-band value separation:
1. **Background (`60%` screen area)**: Lowest contrast and saturation; holds cohesive mood canvas without competing silhouettes.
2. **Midground (`30%` screen area)**: Structural geometry, platforms, cover, and leading lines with medium contrast.
3. **Foreground (`10%` screen area)**: Hero, enemies, interactables, pickups, and danger telegraphs carry the crispest local value contrast (`min_fg_bg_luma_delta >= 0.14` across at least one 3x3 Rule-of-Thirds focal zone).

### Automated Value QA (`ags media check value`)
Run on every viewport screenshot (`>= 320x180`, not `_contact`/`_turntable`):
- **Engine Clear-Color Void Ban**: Hard-fails if `>= 88%` of pixels are flat uniform color or match unconfigured defaults (Godot `#4D4D4D`, Unity `#314D79`). Every production scene MUST configure a custom skybox, backdrop shader, or intentional environment canvas.
- **Bloom Clipping Ceiling**: Pixels with sRGB channel/luma `>= 250/255` MUST stay `<= max_clipped_highlight_pct` (`5.0%` default) — never whitewash the viewport.
- **Mood-Aware Crushed Shadows**: Standard daylight/mid-key biomes warn above `max_crushed_shadow_pct` (`35%` pixels `<= 12/255`); Gothic, Horror, or Deep-Space biomes set `lighting.dark_mood: true` in `style-bible.yaml` (allowing up to `70%` low-key shadow canvas provided Rule-of-Thirds focal contrast passes).

## 3. Dimension-Split Lighting Pipeline

Never apply 3D HDR post-processing defaults blindly to 2D pixel art or vice versa.

### A. 3D & 2.5D HDR Pipeline (`dimension: "3d" | "2.5d"`)
- **Color Space & Tonemapper**: Work in Linear color space; use `AgX` (preferred highlight roll-off) or `ACES` Filmic tonemapping — ban raw un-tonemapped `LINEAR` clipping on bright 3D lights.
- **Bounded Auto-Exposure (`<= 2.0 EV` Span)**: Clamp `min_ev`..`max_ev` within `<= 2.0 EV` (or lock manual biome exposure). Unbounded auto-exposure washes dark horror corridors into chalky grey fog and flashbangs players exiting tunnels.
- **Selective HDR Bloom**: Set `bloom_threshold >= 1.0` (`1.05` recommended) with soft knee (`0.2-0.4`) and moderate intensity so ONLY HDR emissives (`emission > 1.0`) glow; diffuse white shirts and snow must never bloom.
- **GI, Probes & Shadows**:
  - Bake static global illumination (`LightmapGI` / `SDFGI` / `Lumen` / Unity Lightmapper) + place per-room Sky/HDRI Reflection Probes so metallic PBR assets reflect real environment hues instead of black mirrors.
  - Pair baked static shadows with realtime hero/enemy shadows + screen-space contact shadows to ground feet.
  - Tune directional shadow cascade splits (`3-4` cascades) and normal/depth bias per camera far plane to eliminate both shadow acne (striping) and peter-panning (detached feet).
  - Apply subtle SSAO (`radius` matched to hero scale) and exponential height fog (`0.002-0.015`) for aerial depth separation.

### B. 2D Pipeline (`dimension: "2d"`)
- **Exact sRGB Palette Lock**: For `render_mode: pixel_art`, set `tonemapper: LINEAR` (no `AgX`/`ACES` desaturation curve mutating locked palette hexes) and `filter_nearest` with mipmaps disabled.
- **Selective 2D Emissive Bloom**: Enable 2D HDR viewport rendering (`hdr_2d = true` in Godot / URP 2D HDR in Unity) with `glow_hdr_threshold >= 1.0` so ONLY projectiles, runes, sparks, and eyes driven at `modulate > 1.0` bloom while UI and base sprites remain crisp.
- **2D Dynamic Depth**: Combine ambient `CanvasModulate` (cool shadow tint) + directional/local `PointLight2D` pools + `CanvasTexture` normal/specular maps where art direction calls for dynamic lighting.
- **Grounded Contact Shadows**: Every movable 2D actor, prop, and jumpable entity MUST render a soft darkened ellipse/contact shadow anchored to the ground plane so characters never read as pasted stickers.

## 4. Verification Checklist
- Run `python .ags/cli.py media check value production/qa/evidence/<slug>/<viewport>.png`.
- Confirm zero default clear-color backgrounds, zero whitewash bloom, and clear silhouette readability at 25% thumbnail scale.
- Dispatch `visual-critic` (`LF-LOOKDEV-JUICE` / `VC-VISUAL-QA`) with viewport evidence and `media_hash[:8]`.
