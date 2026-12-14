---
slug: racing-sports
aliases: [racing, vehicle, flight, sports, kart]
adr_invariants:
  - "Substepped fixed-timestep vehicle/ball physics (120Hz–500Hz) decoupled from render FPS"
  - "Spline track / sector-delta timing with deterministic ghost-replay input/transform recording"
  - "DirectInput / HID force-feedback (FFB), steering-wheel lock, and flight HOTAS deadzone curves"
gdd_extensions:
  vehicle:
    - "Tire/Aero Physics & Substepping"
    - "FFB, Camera Horizon & Assist Tiers"
  world:
    - "Track Splines, Checkpoints & Referee Rules"
required_simulations: [economy]
recommended_lenses: [combat-feel-designer, camera-designer, network-programmer]
---

# Genre Cartridge: Racing, Vehicle, Flight & Sports (`racing-sports`)

## Tire/Aero Physics & Substepping
- Run suspension raycasts/wheel colliders, Pacejka or lookup-table lateral/longitudinal slip curves, drivetrain torque, and aero drag/downforce on a fixed `120–500Hz` physics substep so lap times never depend on player monitor Hz.

## FFB, Camera Horizon & Assist Tiers
- Define force feedback for changes in grip and surface, including intensity and a disabled setting.
- Provide layered driving/flight assists (ABS, TCS, counter-steer assist, auto-shift) and comfort camera horizon-lock options without penalizing raw simulation mastery.

## Track Splines, Checkpoints & Referee Rules
- Specify anti-cut checkpoint gates, off-track penalty decay, sector delta HUD, deterministic ghost replay serialization, and sports referee rulebook edge cases (advantage play, offside/out-of-bounds tie-breakers, overtime).
- Document AI catch-up / rubber-banding bounds transparently (cap top-speed boost `<= 5%` or use slipstream physics rather than rubber-band cheating).
