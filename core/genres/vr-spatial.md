---
slug: vr-spatial
aliases: [vr, mr, ar, openxr, xr, spatial]
adr_invariants:
  - "Hard stereo frame-time budget <= 11.1ms (90Hz) / <= 8.3ms (120Hz) with zero shader-compile or GC hitches"
  - "Mandatory comfort locomotion suite (snap-turn, dynamic FOV vignette, teleport/smooth toggle, horizon lock)"
  - "World-space diegetic UI placed within 0.5m–3.0m vergence-accommodation comfort zone (zero screen-locked HUDs)"
gdd_extensions:
  combat:
    - "6DoF Hand Physics, Grab Poses & Haptics"
  ui:
    - "Spatial Diegetic UI & Comfort Locomotion"
required_simulations: [combat-ttk]
recommended_lenses: [xr-specialist, performance-analyst, accessibility-specialist, platform-cert-engineer]
---

# Genre Cartridge: VR / MR / Spatial (`vr-spatial`)

## Stereo Performance & Comfort Locomotion (`system_type: ui`)
- Use Single-Pass Instanced / Multiview stereo rendering, MSAA `2x–4x`, foveated rendering, and baked/forward lighting; never force reprojection/ASW as baseline framerate.
- Never hijack HMD camera rotation or translation without user input (even during cutscenes or knockbacks!). Ship seated + standing height calibration, dominant-hand swap, distance-grab accessibility, and comfort vignette presets.

## 6DoF Physical Interaction & Platform Cert (`system_type: combat`)
- Define physics-jointed hand colliders (preventing wall-clipping exploits), multi-point two-handed weapon stabilization, socket holsters, velocity-gated melee swing thresholds (preventing wrist-wiggle spam), and Meta Quest VRC / PSVR2 HMD-unmount pause compliance.
