# GameMaker 2024.8+ LTS / Monthly Runtime (Modern GML) — Core Module Reference

**Last verified:** 2026-12-05 | **Support Tier:** Tier-2

## Safe Surface, `Clean Up` & Method State Machine Patterns
```gml
/// Create Event
gui_surf = -1;
hit_buf = buffer_create(256, buffer_grow, 1);
attack_ts = time_source_create(time_source_game, 0.25, time_source_units_seconds, function() {
    can_attack = true;
});
state = method(self, state_idle);

/// Step Event (simulation ONLY — never mutate state in Draw)
state();

/// Draw Event (guard volatile VRAM surface every frame)
if (!surface_exists(gui_surf)) {
    gui_surf = surface_create(320, 180);
}
surface_set_target(gui_surf);
draw_clear_alpha(c_black, 0);
// ... draw offscreen lighting/pixel layer ...
surface_reset_target();
draw_surface_stretched(gui_surf, 0, 0, display_get_gui_width(), display_get_gui_height());

/// Clean Up Event (fires on instance_destroy, room change, AND game end)
if (surface_exists(gui_surf)) surface_free(gui_surf);
if (buffer_exists(hit_buf)) buffer_delete(hit_buf);
if (time_source_exists(attack_ts)) time_source_destroy(attack_ts);
```

## Memory, Batching & Shader Budgets
| Concern | Production Standard | Gotcha |
|---|---|---|
| Vertex Batch Breaks | Keep same-layer sprites on one Texture Group; minimize `shader_set()` / `gpu_set_blendmode()` toggling | Changing shader or blend mode per-enemy breaks batching and multiplies draw calls |
| Pixel-Art Crispness | `gpu_set_texfilter(false)` globally + integer-scaled `application_surface` + `display_set_gui_size()` | Linear filtering on pixel art blurs tiles and exposes atlas bleeding seams |
| Collisions | Use `move_and_collide()` (built-in 2023+) or `place_meeting()` with integer/sub-pixel remainder counters | Raw `x += hspd` without sweep tunnels thin walls at high velocity |
| Shaders (GLSL ES) | GameMaker compiles GLSL ES 1.00 across platforms; clamp `pow()` inputs (`pow(clamp(x, 0.0, 1.0), max(0.001, p))`) | Negative `pow()` bases produce NaN black boxes on ANGLE/D3D11 |

## Common Mistakes & Gotchas
- Freeing `ds_*` or `surface` handles in `Destroy` instead of `Clean Up` — room transitions skip `Destroy` and leak VRAM/RAM permanently!
- Forgetting `surface_reset_target()` (or `shader_reset()`) before an early `exit` in a `Draw` event (corrupts all subsequent rendering).
- Mutating `x`, `y`, or HP inside `Draw` or `Draw GUI` events (breaks pause screens, replay determinism, and multi-viewport cameras).
- Assuming `delta_time` is in seconds (`delta_time` in GML is **microseconds** — divide by `1_000_000` and clamp `<= 0.05`!).

**Sources:** https://manual.gamemaker.io/monthly/en/
