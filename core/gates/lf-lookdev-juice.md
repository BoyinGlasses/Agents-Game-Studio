> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# LF-LOOKDEV-JUICE — Lighting, Shaders, VFX & Kinesthetic Juice Gate

Core role: `visual-critic` | Lens role: `lighting-artist` / `vfx-specialist` | Model effort: `high` | Domain: 2D sRGB vs 3D HDR lighting, NaN-safe shaders, particle readability, 3Cs & 6-channel game feel

**Trigger**: After `ags-vfx` look-dev/juice specs or during `ags-verify` / polish verification of lighting, shader, VFX, and combat game-feel stories

**Context to pass**:
- `design/art/style-bible.yaml`, `design/art/lookdev-shader-spec.md`, and `design/art/juice-matrix.md` (if present)
- Fresh `.ags/state/media-receipt.json` (full `media_hash`, `viewport_pngs`, shader/value check metrics)
- Live gameplay viewport captures under `production/qa/evidence/` and touched shader/VFX paths

**Prompt**:
> "Evaluate the lighting, shader safety, VFX readability, and kinesthetic juice against `design/art/style-bible.yaml` and `design/art/juice-matrix.md`. Verify: (1) 2D pixel art preserves sRGB (`LINEAR` tonemapper + grounded contact shadows) while 3D uses Linear HDR (`AgX`/`ACES`, `<= 2.0 EV` bounded exposure, `bloom_threshold >= 1.0`, reflection probes/shadows); (2) shaders enforce `: source_color`/`[MainColor]`, `clamp`/`saturate` before `pow()`, zero hot-loop texture fetches, and PSO warmup; (3) allied VFX never obscure enemy telegraphs and flashes stay `<= 3 Hz` with `screen_shake_scale`; and (4) 3Cs (coyote/buffer/asymmetric gravity) + Local-First Hitstop (zero `time_scale = 0` scaled-timer deadlocks) + 6-channel feedback are wired. Cite the full `media_hash` on pass. Return `APPROVE`, `CONCERNS`, `REJECT`, or `NOT ASSESSED`."

**Verdicts**: APPROVE / CONCERNS / REJECT / NOT ASSESSED *(precedence: `REJECT > CONCERNS > NOT ASSESSED > APPROVE`)*

**Special Handling**:
- Strictly read-only gate evaluation: never modify shaders, scenes, or receipts; start line 1 with `LF-LOOKDEV-JUICE: <VERDICT>`.
- For story closure, return the Story Review v1 identity and `reviews` entry to `ags-verify` using `LF-LOOKDEV-JUICE` and `visual-critic`. Only an independent `APPROVE` bound to this story, verification run, full tree and media hashes qualifies. Record the reviewer ID and UTC decision time. Leave human acceptance to the game maker.
- Emit `NOT ASSESSED` whenever viewport captures, look-dev specs, shader checks, or `media-receipt.json` are missing or unmeasured.
