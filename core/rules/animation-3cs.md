---
paths:
  - "src/animation/**"
  - "Assets/Scripts/Animation/**"
  - "Source/*/Animation/**"
  - "**/*anim*/**"
  - "**/*character*/**"
  - "**/*camera*/**"
---

# Animation, Rigging & 3Cs (Character, Camera, Controls) Rules

- **Input feel floor**: Implement explicit **input buffering** (`80–150ms`), **coyote time** (`80–120ms` on ledges), and data-driven **cancel windows**; never drop inputs pressed slightly before landing or recovery end.
- **State machine / Motion Matching discipline**: Keep `AnimationTree` / Animator / Unreal `AnimBP`+`Chooser` logic declarative; drive transitions via clean typed parameters rather than scattered gameplay `play()` overrides.
- **Root motion vs code-driven clarity**: Declare per-character whether locomotion velocity is code-driven or root-motion-driven; never mix competing position writers on the same physics tick.
- **Server-safe animation events**: Never gate authoritative damage, resource spend, or projectile spawns solely on client-rendered animation frame callbacks that can skip at low FPS — drive authority from deterministic simulation timers/montage ticks.
- **Camera comfort**: Smoothly damp camera follow/collision (`SpringArm` / Cinemachine / GameplayCamera), decouple screen-shake intensity via an accessibility slider (`0%–100%`), and never invert or lock player look unexpectedly.
