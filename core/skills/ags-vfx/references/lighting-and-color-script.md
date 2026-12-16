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

## 4. Cinematographic Lighting & Shadow Design Craft

### A. Roger Deakins — Motivated Lighting, Negative Fill, Backlight & Tangible Haze
- **Motivated Lighting Law**: Every placed light MUST answer *"Where in the world does this light originate?"* (skylight, lantern, furnace glow, moonlit window, bioluminescent flora). Ban floating unmotivated omnidirectional fill lamps that bleach shadows and flatten depth.
- **Negative Fill (Sculpt by Subtraction)**: Before adding another fill light, **subtract light** — darken opposite walls, narrow shadow cones, and cut redundant ambient boost so shadow masses carve 3D volume. Sculpted darkness creates drama; scattering 20 fill lamps creates grey mush.
- **Backlit Silhouette**: Position strong motivated light behind focal characters, bosses, or doorway thresholds to carve high-contrast silhouettes and electric rim edges instantaneously.
- **Tangible Atmospheric Haze**: Treat air as a physical medium — pair controlled fog/mist/dust volumes with motivated shafts so light visibly cuts through space and cleanly separates foreground, midground, and background depth bands.

### B. Naughty Dog — "The Invisible Hand", Key/Fill/Rim & Bounce GI (Boon Cotter)
- **Lighting as "The Invisible Hand"**: Gameplay readability and player guidance ALWAYS outrank raw photographic realism. Pool light cleanly onto ledges, doors, interactive switches, and enemy silhouettes while letting non-playable walls recede into quiet shadow.
- **Bounce Light / GI = 50% of Lighting Quality**: A directional sun + uniform sky ambient alone produces flat, synthetic imagery. Colored indirect bounce light (warm sandstone floor bouncing up into shadowed arches, emerald moss tinting undersides) supplies half of cinematic realism — bake GI or place subtle, wide, low-intensity motivated bounce fills where realtime GI is unavailable.
- **Key / Fill / Rim Triangle**: Establish one unmistakable directional **Key**, a hue-contrasting **Fill/Bounce**, and tightly scoped **Rim** lights on characters/focal props to detach silhouettes cleanly from dark backdrops without blowing out scene mood.

### C. Nathan Fowkes — *Notan*, Colored Shadows, Contact Shadows & Penumbra Control
- ***Notan* First (2-Value Graphic Design)**: Squint or threshold the viewport into pure 2-value black-and-white shapes before tweaking micro-glossiness. Strong scenes lock a bold, readable light-vs-shadow composition pattern first.
- **Colored Shadows (Ban Muddy Black/Grey)**: Shadows are never "albedo multiplied by black." Tint shadow regions with sky/environment bounce hue (cool indigo/slate shadows under warm golden key; warm ochre bounce inside cool moonlight). In stylized shaders, inject AO into `N·L` **before** sampling a Colored-Shadow Ramp LUT (**AO-as-Shadow-Nudge** — see [references/shader-recipes.md](references/shader-recipes.md) Recipe 12) instead of post-multiplying grey AO over final RGB.
- **Contact Shadows & Penumbra Control**: Ground every character foot, wheel, and prop base with a crisp, dark **contact shadow** (eliminating floating-sticker look). Modulate shadow penumbra edge softness physically by occluder-to-receiver distance and light-source radius: razor-sharp at the contact seam, softening smoothly outward.

### D. 2D / 2.5D Multi-Pass Dynamic Lighting (*Dead Cells / Sea of Stars / Replaced / Octopath*)
- **2D Multi-Pass Pixel Lighting (*Dead Cells / Sea of Stars*)**: Combine Indexed Color/Palette LUT + Tangent Normal Map (`*_n.png`) + Selective Glow Mask (`*_g.png`) + 2D `ShadowCaster` occluders + Selective HDR Bloom (see [references/shader-recipes.md](references/shader-recipes.md) Recipe 13). Even 16-bit pixel art gains dynamic torch flicker, metallic sheen, and grounded shadows without blurring a single texel.
- **2.5D HD-2D Atmospheric Depth (*Octopath Traveler / Replaced*)**: Place 2D sprites on true 3D Z-depth planes receiving real directional/point shadow maps, volumetric/layered haze, water reflections, Selective HDR Bloom, and subtle tilt-shift Depth-of-Field — keeping the playable action plane razor-sharp while softening distant vistas and near-foreground frames.

## 5. Verification Checklist
- Run `python .ags/cli.py media check value production/qa/evidence/<slug>/<viewport>.png`.
- Confirm zero default clear-color backgrounds, zero whitewash bloom, clear Notan value hierarchy, grounded contact shadows, and silhouette readability at 25% thumbnail scale.
- Dispatch `visual-critic` (`LF-LOOKDEV-JUICE` / `VC-VISUAL-QA`) with viewport evidence and `media_hash[:8]`.
