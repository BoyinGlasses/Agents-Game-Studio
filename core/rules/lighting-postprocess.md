---
paths:
  - "**/lighting/**"
  - "**/environments/**"
  - "**/*environment*"
  - "**/*postprocess*"
  - "**/*.tres"
  - "**/*.mat"
  - "**/*.lighting"
---

# Lighting & Post-Processing Rules

- **Lock to `design/art/style-bible.yaml`**: Match biome key/fill Kelvin polarity, tonemapper, `bloom_threshold`, exposure bounds, and `dark_mood` rules.
- **No default engine clear-color voids**: Replace unconfigured Godot `#4D4D4D` / Unity `#314D79` backgrounds with authored skyboxes, backdrops, or biome canvases (`ags media check value` hard-fails uniform voids).
- **2D vs 3D pipeline split**:
  - **2D pixel art**: Keep `tonemapper: LINEAR` (sRGB palette lock) + selective `hdr_2d` bloom (`glow_hdr_threshold >= 1.0`, emissives `modulate > 1.0` only) + grounded 2D contact shadows under actors.
  - **3D / 2.5D HDR**: Use Linear color space with `AgX` or `ACES` Filmic, reflection probes, baked GI/lightmaps + realtime hero shadows, tuned cascade bias (no acne or peter-panning), and exponential height fog (`0.002-0.015`).
- **Bounded Auto-Exposure (`<= 2.0 EV`)**: Clamp `min_ev..max_ev` span or lock biome exposure so dark rooms never wash into grey fog and tunnel exits never flashbang.
- **Bloom & Squint Safety**: Keep `bloom_threshold >= 1.0` (`<= 5%` pixels `>= 250/255`), verify 60-30-10 Rule-of-Thirds grayscale squint contrast (`min_fg_bg_luma_delta >= 0.14`), and verify with `python .ags/cli.py media check value <viewport.png>` (or `python .ags/cli.py media check all` for a project sweep).
