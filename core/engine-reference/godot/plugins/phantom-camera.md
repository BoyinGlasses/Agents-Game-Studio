# Godot Plugin Reference — Phantom Camera (`PhantomCamera2D` / `PhantomCamera3D`)

**Last verified:** 2026-12-05

## Architecture
- Attach a single `PhantomCameraHost` child under the active `Camera2D` or `Camera3D`.
- Place multiple `PhantomCamera2D` / `PhantomCamera3D` nodes in gameplay scenes (`explore_pcam`, `lockon_pcam`, `boss_intro_pcam`) and switch shots purely by raising `pcam.priority = 20` (zero manual camera transform lerping!).

## Follow, Framing & Noise
- **Follow Modes**: `Simple`, `Glued`, `Framed` (deadzone + soft-zone look-ahead), `Group` (auto-zooms/pans to frame multiple fighters/co-op players), `Path` (rail spline), and `ThirdPerson` (spring-arm collision).
- **Tween Resources**: Assign `PhantomCameraTween` resources (`duration`, `transition`, `ease`) per virtual camera; honor reduced-motion accessibility by scaling noise/shake emitters (`PhantomCameraNoiseEmitter3D`) via player settings.

**Sources:** https://phantom-camera.dev/
