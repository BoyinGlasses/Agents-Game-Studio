# Machine-Readable Style Lock Template (`design/art/style-bible.yaml`)

> Use this template in `ags-art-ux` (`style-lock` mode) to create `design/art/style-bible.yaml` alongside `design/art/art-bible.md` and immutable Master Anchor sheets under `design/art/anchors/`.
> Read by `python .ags/cli.py media check`, `ags media process`, `ags-vfx`, `ags-world`, and `visual-critic`.
> **IMPORTANT**: Always keep `style_bible_version: 1` (never `schema_version: 1`).

```yaml
style_bible_version: 1
dimension: "2d"               # 2d | 2.5d | 3d
art_style: "[concise visual direction — e.g., hand-painted inkcel gothic]"
palette:
  background: ["#141622", "#1E2233", "#2A2F45"]
  midground:  ["#3B425E", "#525B7A", "#6D748E"]
  foreground: ["#E8DFD1", "#D9A05B", "#4ECDC4"]
  accent:     ["#FF6B35", "#FFD166"]
  danger:     ["#E63946", "#FF2A54"]
  ui:         ["#0F111A", "#F4EFE6", "#C89B3C"]
  max_delta_e: 28             # true CIE Lab Delta-E76 tolerance for sprite/UI checks
typography:
  display_font:  "assets/fonts/[display_font].ttf"
  body_font:     "assets/fonts/[body_font].ttf"
  mono_font:     "assets/fonts/[mono_font].ttf"
  fallback_fonts: ["assets/fonts/noto_sans_cjk_regular.otf"]
  min_body_px:   16
  banned_defaults: [Arial, Roboto, Inter, Helvetica, "Segoe UI", "Liberation Sans", "Space Grotesk", "Plus Jakarta Sans", "DM Sans", Poppins, FiraSans]
lighting:
  key_temp_k: 4200
  fill_temp_k: 7800
  tonemapper: "AgX"           # LINEAR (2D pixel-art sRGB lock) | AgX | ACES | Filmic
  pipeline_2d_hdr: true
  dark_mood: false            # set true for gothic/horror/space low-key canvases
  bloom_threshold: 1.05       # must be >= 1.0 so non-emissives never whitewash
  min_fg_bg_luma_delta: 0.14  # Rule-of-Thirds focal vs background median separation (0..1)
  max_clipped_highlight_pct: 5.0
  max_crushed_shadow_pct: 35.0
sprites_2d:
  render_mode: "hd_hand_painted"  # pixel_art | hd_hand_painted | vector_clean
  cell_px: [64, 64]
  outline_px: 2
  pivot_rule: "bottom_center"     # bottom_center | center
  max_pivot_jitter_px: 3
  max_scale_drift_pct: 18.0
  max_band_color_drift: 0.28
assets_3d:
  hero_max_tris: 15000
  prop_max_tris: 3000
  env_chunk_max_tris: 40000
  max_texture_px: { hero: 2048, prop: 1024, env: 2048 }
  max_materials_per_mesh: { hero: 4, prop: 2, env: 6 }
  max_skin_joints: 128
  unit_height_range_m: { hero: [0.4, 4.5], prop: [0.05, 15.0] }
  texel_density_ppm: 512
  pbr_workflow: "metallic_roughness"
  pivot_rule: "bottom_center"
  require_lods: true
audio:
  sample_rate_hz: 48000
  sfx_peak_dbfs: -3.0
  music_lufs: -16.0
  ambience_lufs: -22.0
  true_peak_dbtp: -1.0
  max_leading_silence_ms: 25
  max_event_polyphony: 4
  min_retrigger_ms: 40
```

## Required Master Anchors (`design/art/anchors/`)
- `design/art/anchors/anchor_style_board.png` — palette, lighting mood, material response
- `design/art/anchors/anchor_<entity>_turnaround.png` — front / side / 3-quarter / back silhouette + swatches
- Gate sign-off: `VC-VISUAL-QA: APPROVE` by read-only `visual-critic` before mass asset production.
