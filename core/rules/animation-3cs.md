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
- **Asymmetric anticipation**: Keep **player** attack startups ultra-snappy (`1–3 frames`) so input feels immediate, while exaggerating **enemy/boss** wind-up silhouettes and timing windows so threats read fairly under combat chaos.
- **Seamless loop & mid-stride continuity**: Match every cycle's last frame seamlessly to frame 0 (zero pop, drift, or pivot snap) and blend locomotion state transitions mid-stride (`idle <-> run <-> turn <-> land`) instead of restarting rigid pose-0 resets.
- **Favoring keys, smears & follow-through**: Cluster spacing near extreme key poses (ban robotic uniform linear timing), author arc-following **smear frames** on fast swings/dashes, and lag secondary motion (cloaks, hair, belts, weapon tails) by `1–2` frames for living overlapping action.
- **State machine / Motion Matching discipline**: Keep `AnimationTree` / Animator / Unreal `AnimBP`+`Chooser` logic declarative; drive transitions via clean typed parameters rather than scattered gameplay `play()` overrides.
- **Root motion vs code-driven clarity**: Declare per-character whether locomotion velocity is code-driven or root-motion-driven; never mix competing position writers on the same physics tick.
- **Server-safe animation events**: Never gate authoritative damage, resource spend, or projectile spawns solely on client-rendered animation frame callbacks that can skip at low FPS — drive authority from deterministic simulation timers/montage ticks.
- **Camera comfort**: Smoothly damp camera follow/collision (`SpringArm` / Cinemachine / GameplayCamera), decouple screen-shake intensity via an accessibility slider (`0%–100%`), and never invert or lock player look unexpectedly.
