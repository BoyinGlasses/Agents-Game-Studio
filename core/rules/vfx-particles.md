---
paths:
  - "assets/vfx/**"
  - "Assets/VFX/**"
  - "Content/VFX/**"
  - "**/*vfx*/**"
  - "**/*particle*/**"
---

# VFX, Particles & Photosensitivity Rules

- **Hard particle & overdraw budgets**: Cap max particles per emitter, cull off-screen non-gameplay emitters, and avoid stacked full-screen alpha quads that blow mobile/console fillrate.
- **Object pooling & zero runtime stutter**: Pool hit sparks, decals, and projectile trails; pre-warm GPU particle shaders / PSO caches during loading screens so first-hit combat never stutters.
- **Gameplay readability hierarchy**: Silhouette and hitbox clarity outrank visual noise — enemy telegraphs and danger zones must remain readable through allied VFX clutter.
- **Photosensitivity safety (`<= 3Hz`)**: Never emit full-screen or high-luminance flashes faster than `3 flashes/second` (WCAG 2.3.1 / Harding FPA); expose flash/chromatic-aberration reduction toggles in accessibility settings.
