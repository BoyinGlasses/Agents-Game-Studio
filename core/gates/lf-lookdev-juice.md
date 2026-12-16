> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# LF-LOOKDEV-JUICE — Lighting, Shaders, VFX & Kinesthetic Juice Gate

Core role: `visual-critic` | Lens role: `lighting-artist` / `vfx-specialist` | Model effort: `high` | Domain: 2D sRGB vs 3D HDR lighting, colored shadows & AO-nudge, NaN-safe shaders, 5-layer eroding VFX, 3Cs & 6-channel game feel

**Trigger**: After `ags-vfx` look-dev/juice specs or during `ags-verify` / polish verification of lighting, shader, VFX, and combat game-feel stories

**Context to pass**:
- `design/art/style-bible.yaml`, `design/art/lookdev-shader-spec.md`, and `design/art/juice-matrix.md` (if present)
- Fresh `.ags/state/media-receipt.json` (full `media_hash`, `viewport_pngs`, shader/value check metrics)
- Live gameplay viewport captures under `production/qa/evidence/` (including 3-frame VFX evidence `Telegraph / Peak / Dissolve` where applicable) and touched shader/VFX paths

**Prompt**:
> "Evaluate the lighting, shader safety, VFX craft, and kinesthetic juice against `design/art/style-bible.yaml`, `design/art/lookdev-shader-spec.md`, and `design/art/juice-matrix.md` using this **Codified Look-Dev & Feel Taste Rubric** (Generator != Critic). Verify and explicitly **REJECT** violations of: (1) **Lighting, Shadow & Depth Craft** — 2D pixel art preserves sRGB (`LINEAR` tonemapper + grounded contact shadows; multi-pass `_n.png`/`_g.png` when dynamic 2D lighting is used) while 3D uses Linear HDR (`AgX`/`ACES`, `<= 2.0 EV` bounded exposure, `bloom_threshold >= 1.0`, bounce GI/probes); **REJECT muddy black/grey shadows, post-multiplied dirty AO** (must feed **AO-as-Shadow-Nudge** into `N·L` before Ramp LUT lookup for colored shadows), unmotivated flat fill lacking negative fill/Notan separation, or flat 1-layer scenes lacking atmospheric haze/depth framing; (2) **Shader Safety** — enforce `: source_color`/`[MainColor]`, `clamp`/`saturate` before `pow()`, zero hot-loop texture fetches, and PSO warmup; (3) **VFX Craft & Readability** — **REJECT single-emitter linear-alpha-fade VFX**; require **5-layer impact anatomy** (with dark alpha backing for bright cores), **Alpha Erosion + Color Temperature Ramp**, **Shape-Before-Color** grayscale clarity, **Read Priority** (allied VFX never obscure enemy telegraphs), 3-phase Fast-In Slow-Out (`Telegraph / Peak / Dissolve`), and `<= 3 Hz` flash safety with `screen_shake_scale`; and (4) **Kinesthetic 3Cs & Combat Feel** — verify asymmetric anticipation (`1–3f` player startup vs telegraphed enemy wind-up), coyote/buffer/asymmetric gravity, smears/follow-through, Local-First Hitstop (zero `time_scale = 0` scaled-timer deadlocks), directional trauma² shake, and 6-channel feedback. Cap targeted refinement to **1–2 passes** with concrete rubric defects (never average bold art into blandness). Cite the full `media_hash` on pass. Return `APPROVE`, `CONCERNS [minor look-dev/feel gaps]`, `REJECT [concrete rubric blockers]`, or `NOT ASSESSED [missing evidence or media-receipt.json]`."

**Verdicts**: APPROVE / CONCERNS / REJECT / NOT ASSESSED *(precedence: `REJECT > CONCERNS > NOT ASSESSED > APPROVE`)*

**Special Handling**:
- Strictly read-only gate evaluation: never modify shaders, scenes, or receipts; start line 1 with `LF-LOOKDEV-JUICE: <VERDICT>`.
- **Bounded 1–2 Pass Taste Loop**: Report concrete rubric blockers only; stop iterating once look-dev, shadow craft, VFX readability, and feel clear the rubric so bold visual identity stays intact.
- For story closure, return the Story Review v1 identity and `reviews` entry to `ags-verify` using `LF-LOOKDEV-JUICE` and `visual-critic`. Only an independent `APPROVE` bound to this story, verification run, full tree and media hashes qualifies. Record the reviewer ID and UTC decision time. Leave human acceptance to the game maker.
- Emit `NOT ASSESSED` whenever viewport captures, look-dev specs, shader checks, or `media-receipt.json` are missing or unmeasured.
