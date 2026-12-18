# Look-Dev, Lighting & Shader Specification: [Game / Biome Name]

- **Status**: `Draft | In Review | Approved`
- **Engine & Pipeline**: `[Godot 4 Forward+/Mobile | Unity URP/HDRP | Unreal 5 | Bevy/WebGPU]`
- **Dimension**: `[2d | 2.5d | 3d]`
- **Style Lock**: `design/art/style-bible.yaml`
- **Gate Review (`LF-LOOKDEV-JUICE`)**: `[Pending | APPROVE <full media_hash> | CONCERNS | REJECT]`

---

## 1. Dimension-Split Lighting Pipeline
- **Color Space & Tonemapper**: `[LINEAR sRGB lock (2D pixel art) | Linear HDR + AgX / ACES (3D/2.5D)]`
- **Auto-Exposure Bounds**: `[Fixed biome EV | Clamped min_ev..max_ev <= 2.0 EV span]`
- **Selective Bloom**: `bloom_threshold >= 1.05` (only HDR emissives `> 1.0` bloom; `<= 5%` pixels `>= 250/255`)
- **Shadows & GI**: `[2D CanvasModulate + PointLight2D + grounded contact shadows | 3D Baked GI/Probes + 3-4 cascades + contact shadows]`
- **Clear-Color Void Rule**: Custom authored skybox/backdrop required (Godot `#4D4D4D` / Unity `#314D79` banned).

## 2. Biome / Act Color Script
| Beat / Biome | Mood | Key (K) | Fill (K) | Shadow Hue | Fog Density | `dark_mood` | Lighting Breadcrumb |
|---|---|---|---|---|---|---|---|
| `[Zone 1]` | `[Calm]` | `3600K` | `7600K` | `#1A2036` | `0.003` | `false` | `[Warm doorway lanterns]` |
| `[Zone 2]` | `[Tense]` | `4500K` | `8400K` | `#141622` | `0.006` | `true` | `[Cool rim moonlight on path]` |

## 3. Production Shader Manifest & Safety Invariants
| Shader File | Target Pass | Uniform Color Tags | `pow()` Clamped? | Sampler Filter | PSO Warmup? |
|---|---|---|---|---|---|
| `[spatial_char_hitflash.gdshader]` | `[Opaque]` | `: source_color` | `clamp(x,0,1)` | `[Linear/Nearest]` | `Yes` |
| `[canvas_combat_telegraph.gdshader]` | `[Transparent]` | `: source_color` | `clamp(x,0,1)` | `[Nearest]` | `Yes` |

## 4. Verification & Evidence
- `python .ags/cli.py media check shader` -> `PASS`
- `python .ags/cli.py media check value production/qa/evidence/<slug>/<viewport>.png` -> `PASS` (`min_fg_bg_luma_delta >= 0.14`, zero clear-color void, zero clipped bloom)
- Independent `visual-critic` sign-off on `.ags/gates/lf-lookdev-juice.md` citing the full 64-char `media_hash`.
