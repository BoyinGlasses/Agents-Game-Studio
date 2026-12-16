---
paths:
  - "assets/vfx/**"
  - "Assets/VFX/**"
  - "Content/VFX/**"
  - "**/*vfx*/**"
  - "**/*particle*/**"
---

# VFX, Particles & Photosensitivity Rules

- **Shape-Before-Color & Read Priority**: Every effect must read unmistakably in grayscale before color is added (jagged/angular = damage/cut/lightning; soft/rounded = heal/shield/wind; arcs/ribbons = velocity). Silhouette and hitbox clarity outrank spectacle — **pretty VFX that hide enemies or telegraphs are bad VFX**.
- **5-Layer Impact Anatomy**: Never ship a single-emitter burst for production hits. Stack: (1) **Telegraph**, (2) **Slash/Motion Smear Ribbon**, (3) **1–2f Impact Core + Dark Alpha Backing** (so bright cores pop even over bright maps), (4) **Velocity Sparks & Material Debris**, and (5) **Shockwave / Point-Light Pulse / Eroding Smoke / Floor Decal**.
- **Alpha Erosion & 3-Phase Timing (Ban Linear Alpha Fade)**: Never fade fire, smoke, energy, or slashes with plain uniform alpha fade. Drive dissolve via **grayscale noise threshold (`step`/`smoothstep` Alpha Erosion)** paired with a **Color Temperature Ramp** (HDR white-yellow -> orange/red -> dark ash) on a **Fast-In Slow-Out** curve (`0–30%` anticipation, `10–20%` peak/overshoot, `50–80%` dissipation).
- **Hard particle & overdraw budgets**: Cap max particles per emitter, cull off-screen non-gameplay emitters, avoid stacked full-screen alpha quads, and validate 3 keyframes (`Telegraph / Peak / Dissolve`).
- **Object pooling & zero runtime stutter**: Pool hit sparks, decals, and projectile trails; pre-warm GPU particle shaders / PSO caches during loading screens so first-hit combat never stutters.
- **Photosensitivity safety (`<= 3Hz`)**: Never emit full-screen or high-luminance flashes faster than `3 flashes/second` (WCAG 2.3.1 / Harding FPA); expose flash/chromatic-aberration reduction toggles in accessibility settings.
