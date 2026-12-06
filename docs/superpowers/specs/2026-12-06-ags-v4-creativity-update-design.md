# Agents Game Studio v4.0 ("Creativity Update") — Master Architecture & Design Specification

- **Date**: 2026-12-06
- **Target Version**: `4.0.0` (`schema_version: 3` in `project.yaml`, 100% backward-compatible with `schema_version: 1` and `schema_version: 2`)
- **Runtime Constraint**: Python `>= 3.10` pure standard library (`dependencies = []` in `pyproject.toml`; standalone offline `.ags/cli.py` bundler preserved `< 280 KB`, startup `< 40ms`)
- **Scope Size**: Full Project (Big Update — Multi-Wave `/boost` Execution)
- **Status**: **LOCKED (Revision 2 — Veteran Game Director, Principal Tech-Art & Harness Red-Team Audited; Ready for User Approval -> `/boost`)**

---

## 1. Intent, Why, Goals, Non-Goals & Anti-Goals

### Intent & Why
AGS v3.0 ("Max-Out") built an industry-grade engineering, architecture, simulation, MCP, and governance backbone across 9 engines and 12 genres. However, when AI agents build a real game end-to-end from zero, **engineering governance alone still produces ugly, soulless greybox demos**. Today's failure modes are repeatable and mechanical:

1. **Lazy Placeholder Shipping**: Agents gravitate toward gameplay logic and ship `ColorRect`, `PrimitiveType.Cube`, `/Engine/BasicShapes/Cube`, or untextured `BoxMesh` primitives as "done".
2. **Asset Content & Style Drift (2D & 3D)**: Generated 2D sprite animation sheets drift mid-cycle (e.g., frame 1 red hair -> final frame white hair, 35% height collapse, pixel-art mixels/blurry alpha, shifting foot pivots, alpha halos); generated 3D meshes arrive at 50k–200k non-manifold triangles with unapplied nested node transforms, 100x FBX cm/m unit mismatches, embedded 4K PNG VRAM bombs, inverted normals, missing UVs, and centered pivots that sink props halfway into the floor.
3. **Generic Slop Typography & Web-Dashboard UI**: Agents default to `Arial`, `Roboto`, `Inter`, `Space Grotesk`, `Segoe UI`, or bare engine fallback fonts, placing SaaS `border-radius: 12px` slate cards and purple-cyan gradients over blank backgrounds with zero gamepad initial focus (`grab_focus()` / `firstSelectedGameObject` / `CommonUI`) and broken CJK/Vietnamese tofu glyphs (`□□□`).
4. **Flat Look-Dev, NaN Shaders & Dead Game Feel**: Scenes ship with default engine clear colors (`#4D4D79` / `#314D79`), chalky non-linear color uniforms, unguarded `pow(1.0 - dot(N,V), p)` `NaN` bloom black-boxes, clipped whitewash bloom, zero figure-ground separation, robotic linear animation tweens, infinite-deadlock `time_scale = 0` hitstops, machine-gun polyphony audio clipping, nauseating camera whip, cutscene death bugs, and wall-of-text tutorials.
5. **Self-Grading Creative Blind Spot & Harness Loopholes (Existing Repo Bugs)**: In v3.0, `core/agents/core/art-ux-director.md` is `workspace-write` (the spec author) yet also handles `AD-VISUAL`, `UX-FLOW`, and `AD-PHASE-GATE` review; `core/agents/core/tech-artist.md:15` contradicts the studio asset naming regex (`[category]_[name]_[variant]_[size]` vs `[category]_[context]_[name]_[variant]`); 6 broken `.ags/templates/guidance/*` header links remain in `core/templates/{hud-design,ux-spec,interaction-pattern-library}.md`; `ags/adapters/common.py` hardcodes 12 `core_names` and omits `.ttf`/`.otf`/`.woff2`/`.hdr`/`.exr`/`.ktx2` binary `.gitattributes` protection (risking Windows CRLF binary corruption); and `_RECEIPT_TAMPER_RE` misses PowerShell/`python -c` receipt forgery.

**AGS v4.0 ("Creativity Update")** upgrades AGS into a complete **End-to-End Creative Game Studio OS** across all 5 studio layers (**Skills + Tools + Hooks + MCP + Personas**) for **both 2D and 3D games**, forcing agents to art-direct, anchor, generate, post-process, inspect, light, shade, animate, juice, sound-design, and visually verify shippable games before claiming completion.

### Goals
1. **Machine-Readable Style Lock & Master Anchor Protocol**: Anchor every 2D sprite sheet, 3D model, UI screen, shader, and lighting setup to `design/art/style-bible.yaml` (`style_bible_version: 1`) + immutable Master Anchor Sheets (`design/art/anchors/`) before mass asset production begins.
2. **Hybrid Media QA & Post-Processing Workshop (Pure-Stdlib Core + Auto-Detected Local Tools)**:
   - **Zero-Dep Pure Python QA (`ags/media.py <= 650L`)**: Deterministically inspect PNG sprite sheets (3-band color-histogram drift, CIE Lab $\Delta E_{76}$ palette lock, height/mass scale stability, `pixel_art` mixel/binary-alpha check, foot-pivot jitter, alpha halo), viewport screenshots (Rule-of-Thirds Grayscale Squint Test, `dark_mood`-aware shadow floor, engine clear-color void trap, bloom clipping), `.glb`/`.gltf` 3D meshes (world-space TRS/matrix AABB `min_y` & meter-scale bounds, tris, normals, UVs, embedded texture px cap, material/bone caps), WAV/OGG audio (8/16/24/32-bit PCM + 32-bit `IEEE_FLOAT` RIFF parser, peak/RMS/DC/silence/loop-seam/sample-rate), fonts (binary headers + exact-context default-font bans), and shaders (`source_color`, `NaN`-safe `pow`, hot-loop samples) — emitting tamper-protected `.ags/state/media-receipt.json` with `< 25ms` two-speed `media_hash`.
   - **Hybrid Workshop (`ags/media_workshop.py <= 450L`)**: Ship zero-dep procedural WAV SFX synthesis (`ags media synth-sfx` with 4-segment studio naming), SVG icon/UI vector generation, and pure-Python PNG contact-sheet stitching; auto-detect optional local tools (`Pillow`/`ImageMagick`, `FFmpeg`, `Blender CLI/MCP`) for heavy post-processing (alpha cleanup, palette quantization, split SFX-peak vs Stream-LUFS mastering, static-vs-skinned 3D decimation/UV2/LOD/origin-snap/4-angle turntable rendering).
3. **Veteran-Grade Game Feel, Look-Dev, Shaders, Lighting, Animation, Camera, Cutscenes & Level Craft**: Add canonical **`ags-vfx`** (2D sRGB vs 3D HDR lighting, color-script, `NaN`-safe multi-engine shaders, particles, 6-channel Juice Matrix, 3Cs Coyote/Buffer/Hitstop laws) and **`ags-world`** (hysteresis/ground-latched cameras, Cutscene Sandbox Contract, spatial level metrics, Kishotenketsu pacing, zero-modal FTUE, anti-cliché narrative/barks), plus deep upgrades to **`ags-art-ux`** (2D/3D animation & asset craft + anti-SaaS-slop game UI/typography), **`ags-audio`** (procedural SFX + split mastering + polyphony anti-clipping + silent-action audit), and creative handoff wiring in **`ags-dev`**, **`ags-verify`**, and **`ags-team`**.
4. **Independent Multimodal Visual Critique (Zero Self-Grading)**: Add strictly `read-only` core persona **`visual-critic`** (`12 -> 13` core roles), 2 creative specialist lenses (`lighting-artist`, `asset-pipeline-artist`, `36 -> 38` lenses), 3 creative director gates (`VC-VISUAL-QA`, `LF-LOOKDEV-JUICE`, `LD-LEVEL-FLOW`, `35 -> 38` gates), and 2 hybrid rules (`lighting-postprocess.md`, `ui-typography-motion.md`, `20 -> 22` rules).
5. **Mechanical Anti-Laziness Hooks & Anti-Forgery Dual-Receipt `story_gate`**: Context-aware placeholder & slop-font scanning (zero false positives on `ColorRect` post-process shaders or `"Inter"` inside `Interaction`), dual receipts (`receipt.json` + `media-receipt.json` + disk-verified `production/qa/evidence/*.png` + `media_hash`-anchored `VC-VISUAL-QA` citation), cross-platform PowerShell/Python receipt tamper blocking, and `ags_media_check` + `ags_media_process` over `ags mcp`.

### Non-Goals
- Adding PyPI runtime dependencies to `pyproject.toml` — core `ags/` MUST remain **pure Python 3.10+ stdlib (`dependencies = []`)**.
- Hardcoding or bundling proprietary image/audio/3D AI API keys or locking AGS to a single vendor (Midjourney, Meshy, Tripo, ElevenLabs, etc.) — AGS orchestrates whichever generation tools/MCPs the user already has and enforces consistency + post-processing + QA locally.
- Auto-installing system binaries (`blender`, `ffmpeg`, `magick`) silently — `ags doctor` / `ags media tools` detect and report exact install hints instead.
- Slowing down greybox prototyping or game jams — `prototypes/**`, `tests/**`, `concept` stage, and `modes.rigor == "minimal"` (`jam`) bypass all production anti-placeholder and visual-gate blocks.

### Anti-Goals (Failure Conditions Even If Tests Pass)
- Violating structural or bundle budgets: `AGENTS.md >= 110` lines, any `SKILL.md > 220` lines, any `CONTRACT.md > 80` lines, any core/engine agent `> 2.5 KB`, any lens `> 3.0 KB`, any rule `> 45` lines, `ags/media.py > 650` lines, `ags/media_workshop.py > 450` lines, or standalone `.ags/cli.py >= 280 KB`.
- Tripping `test_cohesion.py`'s `^schema_version:\s*1\b` guard by putting `schema_version: 1` inside `core/**/*.md` templates/references (`style-bible.yaml` MUST use `style_bible_version: 1`).
- Shipping fake "passing" media post-processing when an optional local tool (`blender`/`ffmpeg`/`pillow`) is missing — MUST return explicit `TOOL_MISSING` status and degrade honestly.
- Allowing an authoring agent to self-approve `VC-VISUAL-QA`, rubber-stamp fake gate citations without real disk PNGs in `production/qa/evidence/`, spoof `media-receipt.json` via single-file MCP `write_receipt`, or tamper with receipts via PowerShell/`python -c`.
- Triggering false-positive blocks on legitimate `ColorRect` post-process `ShaderMaterial` / UI dimming backdrops, invisible 3D collision volumes, `"Inter"` substrings inside `Interaction`/`Interface`, or intentional dark-key Gothic/Horror palettes (`dark_mood: true`).
- Corrupting `.ttf`/`.otf`/`.woff2`/`.hdr`/`.exr`/`.ktx2` binaries via Git CRLF conversion, or dumping `_raw.blend`/`.glb` backups inside runtime `assets/`/`Assets/`/`Content/` directories where engines import duplicate meshes.
- Breaking `schema_version: 1` or `schema_version: 2` projects or introducing orphaned templates/roles/gates/eval entries.

### 1B. 9-Discipline Veteran Director & Harness Red-Team Audit Ledger (Loopholes Closed in Rev 2)

| Discipline Lens | Loophole / Slop Failure Caught in Draft v1 | Mechanical / Architectural Resolution Locked in Rev 2 |
|---|---|---|
| **1. Art Director (2D/3D)** | Sprite frames keep color histogram yet shrink 35% in height; pixel art arrives with blurry bilinear anti-aliased edges/"mixels"; Euclidean RGB `max_delta_e` is perceptually blind; `_raw.glb` backups inside `assets/` bloat game builds. | Added opaque height/mass stability (`max_scale_drift_pct`), `render_mode: pixel_art` binary-alpha & texel-run checks, pure-stdlib CIE Lab $\Delta E_{76}$ perceptual distance, and `design/assets/raw/` out-of-engine backup staging. |
| **2. Principal Tech Artist / Shaders** | Missing `source_color` washes out colors; `pow(1.0 - dot(N,V), p)` yields `-0.001 -> NaN`, turning ACES/AgX bloom into black/magenta screen boxes; `.glb` raw `POSITION.min[1]` ignores parent node 4x4 TRS/matrix & 100x cm/m scale bugs; `Smart UV` destroys baked `TEXCOORD_0` & armatures; 4K PNGs hide inside 2k-tri `.glb` props. | Enforced `source_color` + `saturate`/`clamp` before `pow` in recipes & `shader` validator; full scene-tree 4x4 world-AABB transform composition + meter-height bounds + embedded image px/material/joint caps in `gltf` check; static-vs-skinned branching & UV0 preservation (lightmap on `UV1`) in `clean-3d`. |
| **3. Lighting & Cinematography** | Applying 3D `AgX` tonemapping to sRGB 2D pixel art desaturates sprite palettes; `max_crushed_shadow_pct: 25%` falsely fails Gothic/Horror dark biomes (`#141622`); center-only squint box fails asymmetric Rule-of-Thirds menus while passing flat clear-color greyboxes. | Split 2D (`LINEAR` sRGB + `hdr_2d` emissive-only bloom + grounded 2D contact shadows) vs 3D (`AgX`/`ACES` + GI/probes + cascades + fog); added `dark_mood: true` shadow ceiling, 3x3 Rule-of-Thirds focal salience, and Unity `#314D79` / Godot `#4D4D4D` flat clear-color auto-fail. |
| **4. UI, Menu & Typography** | Agents build Tailwind/Shadcn SaaS dashboards (`12px` glass slate cards, purple-cyan gradients, 3-col pricing cards), use Unreal's default `Roboto` or Latin-only display fonts that break CJK/Vietnamese (`□□□`), omit gamepad `grab_focus()`, and `"Inter"` substring-matches `Interface`/`Interaction`. | Banned SaaS card/gradient tropes; required diegetic/9-slice frames, HUD contrast backplates, `fallback_fonts` chain, and initial gamepad focus (`grab_focus`/`firstSelectedGameObject`/`CommonUI`); scoped font scanner strictly to font-assignment AST/property contexts. |
| **5. 2D & 3D Animator** | Static asset checks pass while motion looks amateur: ice-skating walk cycles, robotic linear `lerp` swings, `0.0s` 3D bone pops or `0.5s` sluggish attack blends, frozen statue idles. | Locked Combat Frame-Data Law (`Startup -> 1-3f Active+Smear -> Hitstop -> Recovery+Cancel`), volume-conserving squash/stretch (`sx * sy == 1`), stride-synced locomotion, and split 3D crossfade budgets (`0.04s` attack vs `0.15s` locomotion). |
| **6. Audio Director & DSP** | FFmpeg `loudnorm=I=-16` breaks `<1.5s` footsteps/clicks; 12 same-frame AoE hits sum `+21.5 dB` and clip Master; Python `wave` crashes on 32-bit `IEEE_FLOAT` (`format=3`) WAVs; `ui_hover_01.wav` (`3` segments) fails `check assets` 4-segment regex. | Split `master-audio` (`<1.5s` Peak `-3/-6 dBFS` + `60Hz` HPF + `5ms` fade vs `>=1.5s` `-16/-22 LUFS`); mandated per-event polyphony cap (`<=4`) + `40ms` cooldown/stagger; wrote custom pure-stdlib RIFF `fmt`/`data` parser supporting `IEEE_FLOAT`; standardized `sfx_<ctx>_<name>_<var>.wav`. |
| **7. Camera & Cutscene** | Velocity look-ahead whips nauseatingly on Left-Right taps; platformer Y-camera bobs on every jump; stray projectiles/DoT kill the player mid-cutscene; skipping cutscenes leaves input locked. | Added turnaround hysteresis (`0.2s`) + ground-latch Y-platforming rule; locked **Cutscene Sandbox Contract** (enter: invulnerable + clear threats + zero velocity; skip/exit: atomic transform snap + `0.5s` grace + `finally` HUD/input unlock). |
| **8. Level & Game-Feel ("3Cs")** | Agents ship unforgiving ledge/jump detection and implement Hitstop via `Engine.time_scale = 0.0` + scaled timers (`create_timer` / `WaitForSeconds`), freezing the game in an infinite deadlock! | Locked Coyote Time (`80–120ms`), Input Buffer (`100–150ms`), Apex Hang + `1.8x` Fall Gravity, Corner Nudge; mandated **Local Entity Hitstop** and added static detector flagging `time_scale = 0` paired with scaled timers. |
| **9. AI Harness Architect** | `style-bible.yaml` `schema_version: 1` trips `test_cohesion.py:639`; PowerShell/`python -c` bypasses `_RECEIPT_TAMPER_RE`; primary agent types fake `VC-VISUAL-QA` text with zero screenshots; `media_hash` times out `PreToolUse` on GB repos; `ags-dev`/`ags-verify`/`common.py` unwired. | Renamed to `style_bible_version: 1`; expanded tamper guard to PowerShell/`python -c` & locked MCP `write_receipt` to `kind=="all"`; required disk PNG evidence + `media_hash` prefix in gate citations; added `<25ms` windowed `media_hash` for `>4MB` files; wired `ags-dev`, `ags-verify`, `ags-team`, `common.py`, `.gitattributes`, and `build.py`. |

---

## 2. Approaches Considered & Chosen Architecture

| Approach | Summary | Trade-offs | Decision |
|---|---|---|---|
| **Approach 1: Creative Studio OS v4 — Full 5-Layer Hybrid Workshop (CHOSEN)** | Upgrade all 5 layers: +2 canonical skills (`ags-vfx`, `ags-world`), upgraded `ags-art-ux` & `ags-audio`, +1 `read-only` `visual-critic`, +2 lenses, +3 gates, +2 rules, `style-bible.yaml` + Master Anchors, pure-stdlib `ags/media.py` QA + hybrid `ags/media_workshop.py` (built-in SFX/SVG/contact-sheet + auto-detected Pillow/ImageMagick/FFmpeg/Blender), anti-placeholder hooks, dual-receipt `story_gate`, and 2 new MCP tools. | Larger multi-wave implementation footprint across `ags/`, `core/`, and `tests/`, but mechanically prevents every lazy greybox/drift/slop failure while keeping `dependencies = []` and fast prototype exemptions. | **SELECTED (User Approved)** |
| **Approach 2: Prompt & Skill-Only Creative Upgrade** | Add creative playbooks (`ags-vfx`, `ags-world`), `visual-critic` persona, and gates without Python media QA, workshop automation, or anti-placeholder hooks. | Fast to author, but relies purely on LLM willpower — agents still silently slip drifting sprites, bad 3D pivots, clipping audio, or `ColorRect` placeholders into production. | Rejected |
| **Approach 3: Heavy External-Dep Asset Suite** | Require `Pillow`, `numpy`, `trimesh`, `scipy`, and cloud generation SDKs inside `pyproject.toml`. | Breaks AGS's core zero-dependency standalone `.ags/cli.py` portability and fails in locked/offline dev environments. | Rejected |

---

## 3. Detailed Architecture Across All 5 Studio Layers

### 3.1 `project.yaml` v4 (`schema_version: 3`) & Machine-Readable `design/art/style-bible.yaml`

#### A. `project.yaml` (`schema_version: 3`) & Scaffold Binary Hygiene
`ags/config.py` resolves `schema_version: 1`, `2`, and `3` seamlessly (`ENUMS["creative.dimension"] = ("2d", "2.5d", "3d")`, `"creative.strict_visual_gate"` added to `LOCALLY_OVERRIDABLE`), updates `_DEFAULT_PROJECT_YAML` + `core/templates/project.yaml` to `schema_version: 3` (`version: 4.0.0`), protects `*.ttf`, `*.otf`, `*.woff2`, `*.hdr`, `*.exr`, `*.ktx2` as `binary` in `_DEFAULT_GITATTRIBUTES` / `_LFS_GITATTRIBUTES` (preventing Windows CRLF binary corruption), and adds **CLI-only** `python .ags/cli.py check migrate-v3 [--dry-run]` (chains `v1 -> v3` or upgrades `v2 -> v3` idempotently; writes commented `# dimension: "2d"  # set to 2d | 2.5d | 3d` so existing 3D projects are never silently misconfigured as `2d`). New optional config keys in `project.yaml` (safe defaults when omitted):
```yaml
schema_version: 3
framework:
  version: 4.0.0
creative:
  dimension: "2d"          # 2d | 2.5d | 3d (unset/commented on migrate-v3)
  style_bible: "design/art/style-bible.yaml"
  # strict_visual_gate: true | false  # tri-state: omitted = auto by rigor/stage/testing.strict
  allow_placeholders_in_stages: [concept, systems-design, technical-setup, pre-production]
  banned_default_fonts: [Arial, Roboto, Inter, Helvetica, "Segoe UI", "Times New Roman", "Comic Sans MS", "Liberation Sans", "Space Grotesk", "Plus Jakarta Sans", "DM Sans", Poppins, Montserrat, FiraSans]
```
- **Tri-State `creative.strict_visual_gate` Resolution** (`LOCALLY_OVERRIDABLE` in `project.local.yaml`):
  - Explicit `"false"` (e.g., local override in `project.local.yaml`) **always disables** strict dual-receipt blocking (downgrades to non-blocking advisory).
  - Explicit `"true"` **always enables** strict dual-receipt blocking in all stages.
  - Omitted / `unset` (default): automatically enabled when (`modes.rigor in ("standard", "full")` AND `project.stage in ("production", "polish", "release")`) OR (`testing.strict.visual == "true"` OR `testing.strict.ui == "true"`, matching `testing.strict.logic` symmetry in `ags/hooks.py`).
- `ags preflight <skill>` includes a `"creative"` summary block (`dimension`, `style_bible_exists`, `strict_visual_gate_effective`, `media_receipt_status`, `workshop_tools`).

#### B. Machine-Readable Style Lock: `design/art/style-bible.yaml`
Prose `art-bible.md` stays the human creative narrative; `design/art/style-bible.yaml` is the **executable contract** read by `ags media check`, `ags media process`, `ags-art-ux`, `ags-vfx`, `ags-world`, and `visual-critic` (uses `style_bible_version: 1` — never `schema_version: 1` — so `core/**/*.md` templates/examples never collide with `test_cohesion.py`'s `^schema_version: 1` v1-config leak check):
```yaml
style_bible_version: 1
dimension: "2d"               # 2d | 2.5d | 3d
art_style: "hand-painted inkcel gothic"
palette:
  background: ["#141622", "#1E2233", "#2A2F45"]
  midground:  ["#3B425E", "#525B7A", "#6D748E"]
  foreground: ["#E8DFD1", "#D9A05B", "#4ECDC4"]
  accent:     ["#FF6B35", "#FFD166"]
  danger:     ["#E63946", "#FF2A54"]
  ui:         ["#0F111A", "#F4EFE6", "#C89B3C"]
  max_delta_e: 28             # true CIE Lab Delta-E76 tolerance for sprite/UI checks
typography:
  display_font:  "assets/fonts/cinzel_decorative_bold.ttf"
  body_font:     "assets/fonts/source_serif_4_regular.ttf"
  mono_font:     "assets/fonts/jetbrains_mono_medium.ttf"
  fallback_fonts: ["assets/fonts/noto_sans_cjk_regular.otf"]  # prevents CJK/VN tofu boxes
  min_body_px:   16
  banned_defaults: [Arial, Roboto, Inter, Helvetica, "Segoe UI", "Liberation Sans", "Space Grotesk", "Plus Jakarta Sans", "DM Sans", Poppins, FiraSans]
lighting:
  key_temp_k: 4200
  fill_temp_k: 7800
  tonemapper: "AgX"           # LINEAR (2D pixel-art sRGB lock) | AgX | ACES | Filmic
  pipeline_2d_hdr: true       # Godot hdr_2d / 2D selective emissive bloom
  dark_mood: true             # horror/gothic/space low-key canvas (allows up to 70% dark shadow canvas)
  bloom_threshold: 1.05       # must be >= 1.0 so non-emissives never whitewash
  min_fg_bg_luma_delta: 0.14  # Rule-of-Thirds focal vs background median separation (0..1)
  max_clipped_highlight_pct: 5.0
  max_crushed_shadow_pct: 35.0
sprites_2d:
  render_mode: "hd_hand_painted"  # pixel_art | hd_hand_painted | vector_clean
  cell_px: [64, 64]
  outline_px: 2
  pivot_rule: "bottom_center"     # bottom_center | center
  max_pivot_jitter_px: 3
  max_scale_drift_pct: 18.0       # catches mid-cycle character shrink/expansion
  max_band_color_drift: 0.28      # 0..1 L1 3-band histogram distance vs frame 0 / anchor
assets_3d:
  hero_max_tris: 15000
  prop_max_tris: 3000
  env_chunk_max_tris: 40000
  max_texture_px: { hero: 2048, prop: 1024, env: 2048 }
  max_materials_per_mesh: { hero: 4, prop: 2, env: 6 }
  max_skin_joints: 128
  unit_height_range_m: { hero: [0.4, 4.5], prop: [0.05, 15.0] }  # catches 100x cm/m FBX bugs
  texel_density_ppm: 512
  pbr_workflow: "metallic_roughness"
  pivot_rule: "bottom_center"
  require_lods: true
audio:
  sample_rate_hz: 48000
  sfx_peak_dbfs: -3.0         # < 1.5s one-shot SFX peak target (-6.0 dBFS for UI hover)
  music_lufs: -16.0           # >= 1.5s music/VO integrated EBU R128 loudness
  ambience_lufs: -22.0        # >= 1.5s bed ambience so combat cues cut through
  true_peak_dbtp: -1.0
  max_leading_silence_ms: 25
  max_event_polyphony: 4      # prevents 12x same-frame AoE phase-sum clipping
  min_retrigger_ms: 40
```

---

### 3.2 Anti-Drift Asset Production, Animation Craft & Anti-Slop UI (`ags-art-ux` + `ags-audio`)

#### A. Upgraded `ags-art-ux` (+ New `CONTRACT.md`, Fixes Stale `guidance/` Links)
- **Sub-modes**: `art-bible`, `style-lock`, `asset-spec`, `asset-produce`, `asset-audit`, `ux-design`, `ux-review`.
- **Master Anchor Protocol (`style-lock`)**:
  - Generates & locks `design/art/style-bible.yaml` alongside `design/art/art-bible.md`.
  - Requires immutable **Master Anchor Sheets** under `design/art/anchors/`:
    - `anchor_style_board.png` (world palette, lighting mood, material response)
    - `anchor_<entity>_turnaround.png` (front / side / 3-quarter / back silhouette + color swatches)
  - No animation frames or 3D meshes enter production until their Master Anchor receives `VC-VISUAL-QA: APPROVE`.
- **2D Consistency & Animation Craft (`references/asset-2d-pipeline.md`)**:
  - **Reference-Locked Generation**: Every animation generation prompt/call MUST pass `anchor_<entity>_turnaround.png` + exact palette hex list + `render_mode` (`pixel_art` vs `hd_hand_painted`) from `style-bible.yaml`.
  - **Pixel-Art vs HD Alpha Discipline**: `pixel_art` enforces integer texel grids (zero "mixels" / mixed pixel sizes) and crisp binary alpha (`a in {0, 255}`); `hd_hand_painted` / `vector_clean` uses premultiplied or dark-matted anti-aliased edges (zero white `RGB > 220` fringes) + grounded 2D contact drop-shadows under characters so sprites never look like floating stickers.
  - **2D Skeletal Cutout vs Frame-by-Frame Rule**: Recommend modular 2D skeletal rigging (`Skeleton2D` / Unity 2D Animation / Spine / DragonBones) for heroes with `>= 4` animations or swappable gear so hair/outfit/proportions stay mathematically 100% locked across actions; reserve raster sprite sheets for pixel art, VFX bursts, and compact 4–8 frame cycles.
  - **2D Animation Principles**: Ban robotic linear tweens; enforce **Combat Frame-Data Law** (`Startup Anticipation -> 1–3f Snappy Active + Motion Smear -> Hitstop Hold -> Ease-Out Recovery with final 35% Cancel Window`), stride-matched walk velocity (zero ice-skating), and volume-conserving squash-and-stretch (`scale_x * scale_y == 1.0`, e.g., jump `(0.82, 1.22)`, land `(1.25, 0.80)`).
  - **Post-Process & Contact-Sheet Loop**: Run `ags media process clean-sprite` -> `ags media check sprite` (3-band color drift, CIE Lab $\Delta E_{76}$, height/mass stability, pivot jitter, mixel/halo check) -> `ags media process contact-sheet` -> dispatch `visual-critic` (`VC-VISUAL-QA`).
- **3D Consistency, Animation & Blender Workshop (`references/asset-3d-pipeline.md`)**:
  - **Reference-Locked 3D Generation**: Feed locked turnaround anchor into 3D generator (or Blender MCP / procedural `bpy` modeling).
  - **Static vs Skinned-Rig Post-Process (`clean-3d`)**: Never drop raw AI `.glb`/`.fbx` into engine scenes, and NEVER dump `_raw` backups inside `assets/`/`Assets/`/`Content/` (where engines double-import them). `ags media process clean-3d` archives untouched originals to `design/assets/raw/<name>_raw.<ext>`, then branches safely:
    - *Static Prop/Env*: Merge-by-distance -> decimate to `style-bible.yaml` tri budget -> weighted face-area outward normals + auto-smooth sharp edges -> apply Rotation & Scale `(1,1,1)` -> snap origin to world `min_y = 0` bottom-center -> **preserve existing `TEXCOORD_0` whenever `baseColorTexture` is bound** (run Smart UV Project on `UV0` ONLY if missing; generate non-overlapping lightmap UVs on `TEXCOORD_1`) -> export tangents + LOD0/LOD1/LOD2 `.glb` -> render 4-angle + top orthographic turntable PNG.
    - *Skinned Character Rig*: Preserve `Armature`, vertex groups, shape keys, and baked `TEXCOORD_0`; validate root bone at `(0,0,0)` with uniform `1.0` meter scale (`unit_height_range_m`), cap bone influences (`<= 4` weights/vertex, total bones `<= max_skin_joints`), and enforce 3D blend budgets (`0.12–0.20s` locomotion crossfade, `0.03–0.06s` snappy attack entry, Foot IK / velocity stride sync, breathing + look-at idle life).
  - **Verify**: Run `ags media check gltf` -> dispatch `visual-critic` on turntable PNG (`VC-VISUAL-QA`).
- **Game UI, Menus & Anti-SaaS-Slop Craft (`references/ui-craft-and-typography.md`)**:
  - **Intentional Typography & L10n Fallback**: Require curated Display + Body + Mono font files (`.ttf`/`.otf`/`.woff2`) + `fallback_fonts` chain (preventing CJK/Vietnamese `□□□` tofu boxes) committed to `assets/fonts/` with license/provenance in `asset-manifest.md`; ban generic OS/SaaS/engine defaults (`Arial`, `Roboto` incl. Unreal Slate default, `Inter`, `Space Grotesk`, `Plus Jakarta Sans`, `DM Sans`, `Poppins`, `Segoe UI`, `LegacyRuntime.ttf`, `FiraSans`).
  - **Kill Web-Dashboard SaaS Tropes**: Explicitly ban `border-radius: 12–16px` translucent `slate-900` glass cards, purple-to-cyan AI gradients (`#8B5CF6 -> #06B6D4`), 3-column web pricing cards for upgrade picks, bare floating white HUD text without dark outline/drop-shadow/gradient backplate (`>= 4.5:1` over snow/explosions), and `0ms` `visible = false` pops. Require genre-authentic diegetic/9-slice framing (chamfered tactical plates, inked iron/parchment borders, or angled kinetic banners — *Persona / Hades / Dead Space* bar) and `120–220ms` choreographed stagger transitions.
  - **Live Title Screen & Mandatory Gamepad Focus**: Main menu MUST run over a living world/animated backdrop and explicitly grab initial controller focus on open (`grab_focus()` in Godot, `EventSystem.firstSelectedGameObject` in Unity, `GetDesiredFocusTarget()` in Unreal CommonUI) so pressing Gamepad `A`/`Cross` works immediately without a mouse.
  - **Tactile Menu Juice & Complete Settings**: Hover ease-out scale (`1.03–1.06x`, `80–120ms`), directional focus indicator, confirm flash/punch, paired `sfx_ui_hover_01` / `sfx_ui_confirm_01` / `sfx_ui_back_01` / `sfx_ui_deny_01` events, full Display/Audio/Controls/Accessibility settings (incl. Screen Shake `0–100%`, Flash Reduction, Subtitle Size, UI Scale), and multi-aspect proof (`16:9`, `16:10` Steam Deck `1280x800`, `21:9` ultrawide or mobile safe-area).
- **Hygiene Fix**: Keep `core/templates/guidance/accessibility-requirements-guide.md` intact (preserving `ags/adapters/common.py`'s `jam`/`minimal` skip), and fix the **6 broken** stale `.ags/templates/guidance/*` pointers in `core/templates/hud-design.md`, `core/templates/ux-spec.md`, and `core/templates/interaction-pattern-library.md` to reference `.agents/skills/ags-art-ux/references/sections-{hud,ux-spec,patterns}.md`.

#### B. Upgraded `ags-audio`
- Add sub-mode `produce-sfx` (alongside `sound-bible`, `middleware`, `adaptive-dsp`, `audit`).
- **Procedural, Split-Mastered & Anti-Clipping Audio Workflow (`references/sfx-synthesis-and-mastering.md`)**:
  - **4-Segment Studio Naming**: Zero-dep `ags media synth-sfx <preset> --out assets/audio/sfx_<context>_<name>_01.wav --variations 4` emits `[category]_[context]_[name]_[variant].wav` (`01..04`) so generated files pass `ags check assets` with zero naming warnings.
  - **Duration-Aware Mastering (`ags media process master-audio`)**: Never apply EBU R128 gated `loudnorm` to sub-second clicks! Short one-shot SFX (`< 1.5s` or `--kind sfx`) receive Peak normalization (`-3.0 dBFS` gameplay / `-6.0 dBFS` UI hover) + `60 Hz` high-pass rumble cut + `< 15ms` onset trim + `5ms` anti-click tail fade; long streams (`>= 1.5s`, `music`/`vo`/`ambience`) receive EBU R128 `loudnorm` (`-16 LUFS` music/VO, `-22 LUFS` ambience bed, `-1.0 dBTP`), seamless loop crossfade, uniform `48000 Hz` sample rate, and `.ogg` export.
  - **Anti-Machine-Gun Polyphony Contract**: Every gameplay audio event enforces `max_event_polyphony <= 4`, `min_retrigger_ms >= 40ms` (or `0–15ms` micro-stagger on multi-enemy AoE hits), `±5–8%` pitch randomization, and `±1.5 dB` gain jitter so 12 simultaneous hits never phase-sum into `+21 dB` digital clipping.
  - **Waveform QA & Silent-Action Audit**: Run `ags media check audio` and cross-check every player verb (move, jump, land, attack, hit, parry, hurt, die, interact) and UI action (hover, confirm, back, tab, deny) against wired audio events.

---

### 3.3 New Canonical Skills: `ags-vfx` & `ags-world` (`24 -> 26` Skills, `10 -> 13` Contracts)

#### A. `core/skills/ags-vfx/` (`SKILL.md <= 220L` + `CONTRACT.md <= 80L`)
Owns **Look-Dev, Production Shaders, 2D/3D Lighting & Color Script, Post-Processing, Particles, Kinesthetic 3Cs, and Juice**.
- **Sub-modes**: `lookdev-lighting`, `shader-recipe`, `vfx-particles`, `juice-matrix`, `audit`.
- **References**:
  1. `references/lighting-and-color-script.md`:
     - **Act / Biome Color Script**: Maps narrative/biome emotional beats to key/fill temperatures, fog density, ambient hue, and value ranges.
     - **Value Hierarchy (60-30-10 & Rule-of-Thirds Squint Test)**: Background lowest contrast/saturation (`60%` calm canvas), Midground structural clarity (`30%`), Foreground hero/enemies/hazards/pickups highest contrast (`10%` crisp focal accents).
     - **Dimension-Split Lighting Architecture (No 3D-on-2D Palette Washout)**:
       - *3D / 2.5D HDR Pipeline*: Linear color workflow, Warm-Key / Cool-Fill chromatic polarity, Lighting Breadcrumbs toward objectives, `AgX` or `ACES` Filmic tonemapping, `bloom_threshold >= 1.0` (only HDR emissives bloom — zero whitewash), Sky/HDRI reflection probes + Baked Lightmaps/GI (`SDFGI`/`Lumen`/Lightmapper) for static world vs Realtime + Contact Shadows for hero/threats, shadow cascade split tuning, SSAO, and subtle exponential height fog (`0.002–0.015`).
       - *2D Pipeline*: Preserve exact sRGB sprite palette (`tonemap_mode = LINEAR` on pixel art so `AgX` never desaturates locked hexes), enable `hdr_2d = true` with `glow_hdr_threshold >= 1.0` so ONLY `modulate > 1.0` lasers/runes/sparks glow, pair `CanvasModulate` + `PointLight2D` + `CanvasTexture` normal/specular maps, and require grounded 2D contact/blob shadows under actors.
  2. `references/shader-recipes.md`:
     - Production-ready, branchless, `NaN`-safe recipe blueprints across **Godot `.gdshader`, Unity URP HLSL, Unreal Material/HLSL, and Bevy/Web WGSL**:
       1. `Hit-Flash & Rim Damage Tint` (instant readable impact without hiding silhouette)
       2. `Fresnel Edge Rim Highlight` (`pow(clamp(1.0 - dot(N, V), 0.0, 1.0), max(0.001, rim_power))` — `NaN`-proof in dark biomes)
       3. `Distance-Compensated Outline` (2D pixel/smooth + 3D inverted-hull / depth-normal Sobel edge)
       4. `AoE Combat Telegraph Decal` (fill-progress ring + crisp outer boundary, colorblind-safe pattern)
       5. `Noise + Emissive Edge Dissolve` (death/spawn/teleport transition)
       6. `Stylized Water & Depth Intersection Foam`
       7. `World-Space Phase Wind Foliage` (vertex displacement, zero per-instance CPU cost)
       8. `2D Normal-Map Dynamic Lighting & Palette-Swap LUT` (`filter_nearest` preserved)
       9. `Motion-Synced Slash Arc Ribbon` (UV scroll + alpha erosion smear)
       10. `Radial Distortion Shockwave` (screen-space UV ripple, bounded radius)
       11. `Color-Grading LUT & Pixel-Perfect Sub-Pixel Snap`
     - **Mandatory Shader Safety Invariants**: Color uniforms MUST carry linear/sRGB tags (`: source_color` in Godot 4, `[MainColor]` in Unity URP) to prevent chalky gamma washout; pixel-art samplers MUST declare `filter_nearest`; all `pow(base, exp)` calls MUST clamp `base >= 0.0` (`saturate`/`clamp`) so grazing-angle negatives never emit `NaN` bloom black-screen boxes; mobile/web targets use `half`/`mediump` where full float32 is unneeded; complex shaders register PSO/shader-warmup scenes with zero hot-loop texture fetches.
  3. `references/juice-timing-matrix.md`:
     - **Kinesthetic 3Cs Foundation (Before Adding Visual Juice)**:
       - *Coyote Time*: `80–120ms` (`5–7f` @ 60Hz) post-ledge jump grace.
       - *Input Buffer*: `100–150ms` (`6–9f`) pre-landing / pre-recovery-end action queue.
       - *Jump Arc Gravity Asymmetry*: `0.5x` apex hang multiplier near `|vel.y| < threshold` while jump held + `1.6–2.2x` crisp fall gravity + variable jump-cut on early release + `4–8px` (2D) / `0.25m` (3D) corner/ledge head-bonk nudge.
     - **6-Channel Synchronized Juice Matrix** (Light Hit, Heavy/Crit Hit, Parry/Perfect Block, Dash/Dodge, Jump/Land, Pickup/Level-Up, Player Hurt, Boss Phase Shift):
       1. *Anticipation*: `50–120ms` windup telegraph + pre-action pose/glint
       2. *Hitstop (Impact Freeze — Local-First Law)*: `33ms` (2f light), `67ms` (4f heavy), `100ms` (6f parry/finisher). **Prefer Local Entity Hitstop** (freeze attacker & victim animators/velocities while camera shake, hit-sparks, and UI run at full framerate); **STRICTLY BAN `Engine.time_scale = 0.0` / `Time.timeScale = 0f` paired with scaled timers** (`create_timer(x)` without `ignore_time_scale=true` or Unity `WaitForSeconds`), which causes infinite game-freeze deadlocks!
       3. *Visual Impact*: `1–2f` white/accent hit-flash, directional sparks/debris, volume-conserving squash-and-stretch (`sx * sy == 1.0`)
       4. *Camera Response*: Trauma² Perlin shake (`shake = trauma * trauma * max_offset`), directional recoil kick, micro-FOV punch (`+2° to +5°` spring back over `120–200ms`)
       5. *Layered Audio*: 3-layer transient + body + tail, `±5–8%` pitch & `±1.5 dB` gain jitter, polyphony cap `<= 4`, brief low-pass duck on heavy blows
       6. *Haptics*: Dual-motor rumble (`low_freq` thud vs `high_freq` crisp snap, `40–150ms`)
     - **Anti-Over-Juice Safety Cap**: Allied VFX alpha cannot obscure enemy telegraphs; screen flash strictly `<= 3 Hz` (WCAG 2.3.1 photosensitivity safe); mandatory `screen_shake_scale` (`0.0–1.0`) accessibility multiplier.

#### B. `core/skills/ags-world/` (`SKILL.md <= 220L` + `CONTRACT.md <= 80L`)
Owns **Gameplay Cameras, In-Engine Cutscenes, Spatial Level Craft, Kishotenketsu Pacing, FTUE Onboarding, and Narrative Voice**.
- **Sub-modes**: `camera-system`, `cutscene-director`, `level-blockout`, `ftue-pacing`, `narrative-voice`.
- **References**:
  1. `references/camera-and-cutscenes.md`:
     - **Gameplay Camera Feel (Anti-Nausea & Anti-Whip)**: Velocity/aim look-ahead (`15–25%` viewport bias) gated by **direction-reversal hysteresis (`0.18–0.30s` turnaround damp)** so rapid Left-Right micro-adjustments never whip the screen; **Platformer Ground-Latch Y-Rule** (vertical camera target updates strongly on grounded landing or fall-threshold breach, never bobbing up/down on every jump apex); framerate-independent exponential smoothing (`1 - exp(-lambda * dt)` — bans raw `lerp(a, b, k * dt)`); Trauma² Perlin shake; 3D SpringArm collision pullback + foreground occluder dither/alpha fade; combat dual-framing bias (player + active threat); room-bounds clamping (`2D`/`Metroidvania`).
     - **In-Engine Cutscene Direction & Cutscene Sandbox Contract**:
       - *Cinematic Craft*: Seamless `0.4–0.8s` ease-in-out blend from gameplay camera into cutscene rig and back; shot list grammar (Establishing -> Medium -> Close-Up, Rule of Thirds, 180-degree axis lock, Shot-Reverse-Shot); Boss Intro Stinger (`camera swoop -> 1.2–2.0s pose + themed nameplate + audio sting -> seamless combat handoff`).
       - *Cutscene Sandbox Contract (Zero Mid-Cutscene Death / Softlock)*: On cutscene enter -> set player invulnerable, pause/clear active hostile projectiles & DoT ticks, zero player locomotion velocity, fade non-diegetic HUD; on `Hold-to-Skip` (`0.6s` radial progress) or normal exit -> atomically snap actors to post-cutscene transforms, grant `0.5s` post-cutscene grace invulnerability, and restore HUD + camera + player input inside a `finally`/cleanup guard so input can NEVER stay permanently locked. Pauseable timeline + localized timed subtitles + letterbox safe-area required.
  2. `references/level-metrics-and-ftue.md`:
     - **Spatial Metric Kit (`hero = 1u`)**: Lock character height/width, standard & max jump arc, dash distance, mantle height, low/high cover height, minimum combat corridor width (`>= 2.5x` hero width for dodge clearance), door aperture, and camera clearance ceiling BEFORE blockout.
     - **Sightlines & 3-Tier Landmarks**: Macro beacon (goal visible from spawn), Meso landmark (zone orientation anchor), Micro leading lines (lighting breadcrumbs, floor trim, prop framing, weenies).
     - **Kishotenketsu Level Pacing**: Structure every stage/encounter in 6 beats — *Safe Intro -> Teach (zero-punishment) -> Test -> Twist (combine mechanics) -> Climax -> Breather/Reward*.
     - **FTUE Onboarding-by-Play**: First 60–180 seconds teach core verbs through spatial affordances, live-device button glyphs (auto-switching KBM <-> Xbox/PlayStation/Steam Deck icons on input), and instant feedback — explicitly banning multi-paragraph modal text walls before player movement.
  3. `references/narrative-voice-craft.md`:
     - Character Voice Matrix (sentence length, diction, rhythmic tics, emotional tells, forbidden words), Subtext-First dialogue authoring (`<= 2` lines per bark/bubble), Barks & Ambient Chatter state rules (cooldowns, distance attenuation, combat-interrupt priority), and **Anti-AI-Cliché Lexicon** (bans tired LLM tropes: *"A shadow falls across..."*, *"Little did they know..."*, *"In a world torn apart..."*, *"echoes of the past"*, *"a tapestry of"*, *"testament to"*).

---

### 3.4 Personas, Roles, Lenses, Gates, Rules & Templates

| Layer | v3.0 Count | v4.0 Count | Exact Additions / Fixes |
|---|---|---|---|
| **Core Roles** (`core/agents/core/`) | `12` (`5 RO`, `7 WW`) | **`13`** (`6 RO`, `7 WW`) | **+1 `visual-critic.md`** (`sandbox_mode: read-only`, `model_reasoning_effort: high`, `<= 2.5 KB`; lenses: `art-director`, `ux-designer`, `lighting-artist`, `asset-pipeline-artist`, `vfx-specialist`, `camera-designer`, `cinematic-director`). **Fix** `tech-artist.md:15` naming convention to `[category]_[context]_[name]_[variant].[ext]`. Update `art-ux-director.md` & `tech-artist.md` lens lists bidirectionally. |
| **Domain Lenses** (`core/agents/lenses/`) | `36` | **`38`** | **+2 lenses (`<= 3.0 KB`)**: `lighting-artist.md` (`core_parents: [art-ux-director, tech-artist, visual-critic]`) and `asset-pipeline-artist.md` (`core_parents: [art-ux-director, tech-artist, visual-critic]`). Update `core_parents` on existing `art-director`, `ux-designer`, `vfx-specialist`, `camera-designer`, `cinematic-director` to include `visual-critic` for bidirectional cohesion parity. |
| **Canonical Skills** (`core/skills/`) | `24` | **`26`** | **+2 skills (`<= 220L`)**: `ags-vfx`, `ags-world`. Deep upgrades to `ags-art-ux`, `ags-audio`. Update `AGENTS.md` routing table (~70 lines, `< 110L` cap). |
| **Skill Contracts** (`CONTRACT.md`) | `10` | **`13`** | **+3 contracts (`<= 80L`)**: `ags-art-ux/CONTRACT.md`, `ags-vfx/CONTRACT.md`, `ags-world/CONTRACT.md`. |
| **Director Gates** (`core/gates/`) | `35` | **`38`** | **+3 gates** (all with `NOT ASSESSED` ranking + `Special Handling`): `vc-visual-qa.md` (`VC-VISUAL-QA`, host: `visual-critic`), `lf-lookdev-juice.md` (`LF-LOOKDEV-JUICE`, host: `visual-critic`), `ld-level-flow.md` (`LD-LEVEL-FLOW`, host: `creative-director`). Reassign **`AD-VISUAL`**, **`UX-FLOW`** (with `ux-designer` lens), and **`AD-PHASE-GATE`** (in `ags-gate`'s 4-director panel) from `art-ux-director` (`workspace-write`) to `visual-critic` (`read-only`) so production visual/UX/phase verification NEVER self-grades; `art-ux-director` retains concept/bible authorship and early `AD-CONCEPT-VISUAL` / `AD-ART-BIBLE` review under `INDEX.md`'s read-only dispatch rule. |
| **Hybrid Path Rules** (`core/rules/`) | `20` | **`22`** | **+2 rules (`<= 45L`, with `paths:` frontmatter)**: `lighting-postprocess.md` and `ui-typography-motion.md`. |
| **Templates** (`core/templates/`) | `42` | **`46`** | **+4 templates** (zero orphans; every one referenced by `ags-art-ux`/`ags-vfx`/`ags-world`; keeps existing `guidance/accessibility-requirements-guide.md`): `style-bible-template.md`, `lookdev-shader-spec.md`, `juice-matrix.md`, `cutscene-shotlist.md`. Update `story.md` `Type:` enum to include `Audio`. |
| **Workflow Catalog** (`core/workflow-catalog.yaml`) | `7` phases | `7` phases | Wire `style-lock` (`ags-art-ux`), `lookdev-lighting` & `juice-matrix` (`ags-vfx`), `level-blockout` & `camera-system` (`ags-world`), `produce-sfx` (`ags-audio`), and `visual-qa` (`skill: ags-art-ux, mode: asset-audit`, artifact `.ags/state/media-receipt.json`) into phases — **all marked `required: false`** so existing `schema_version: 1` & `2` projects remain 100% backward-compatible on `ags-gate` phase transitions (with exact valid `(skill, mode)` pairs verified by `test_cohesion.py`). |

---

### 3.5 Pure-Stdlib Media QA (`ags/media.py`) & Hybrid Post-Processing Workshop (`ags/media_workshop.py`)

Both modules live under `ags/` (auto-bundled into standalone `.ags/cli.py` by `collect_ags_sources()` in `ags/adapters/common.py`) and use **100% Python 3.10+ stdlib**.

#### A. CLI Interface (`ags/__main__.py`)
```text
python .ags/cli.py media tools [--json]
python .ags/cli.py media check <sprite|value|gltf|audio|font|shader|all> [target] [options] [--no-receipt] [--json]
python .ags/cli.py media synth-sfx <preset> --out <path.wav> [--variations N] [--seed 42] [--duration S] [--json]
python .ags/cli.py media process <contact-sheet|svg-icon|clean-sprite|master-audio|clean-3d> [options] [--json]
```

#### B. `ags/media.py` — Pure-Stdlib Deterministic QA Engines
- **Single-Target vs Whole-Project Receipt Semantics**:
  - **Only `ags media check all`** (whole-project scan) writes gate-eligible `.ags/state/media-receipt.json` (`"scope": "project"`, with `media_hash` covering `design/art/style-bible.yaml` + all discovered project media files).
  - **Targeted checks** (`ags media check <sprite|value|gltf|audio|font|shader> <target>`) default to **read-only stdout/JSON** without overwriting `.ags/state/media-receipt.json`, preventing single-file checks from clobbering a valid whole-project receipt or spoofing `story_gate`.
```json
{
  "schema_version": 1,
  "scope": "project",
  "generated_at": "2026-12-06T12:00:00Z",
  "media_hash": "<sha256 of style-bible.yaml + all discovered project media>",
  "verdict": "PASS | WARN | FAIL | NOT_ASSESSED",
  "checks": [
    { "kind": "sprite", "target": "...", "status": "PASS|WARN|FAIL", "metrics": {}, "issues": [] }
  ],
  "workshop_tools": { "pillow": false, "imagemagick": false, "ffmpeg": true, "blender": false }
}
```

1. **`sprite` (Pure-Python PNG Decoder + Anti-Drift Detector)**:
   - Decodes 8-bit PNGs via `struct` + `zlib` supporting color types `0` (Gray), `2` (RGB), `3` (Indexed PLTE+tRNS), `4` (GrayA), `6` (RGBA) and all 5 PNG scanline filters (`None`, `Sub`, `Up`, `Average`, `Paeth`).
   - Checks:
     - Grid divisibility against `--cols`/`--rows` or `--cell WxH` (fallback `style-bible.yaml` `sprites_2d.cell_px`).
     - **3-Band Regional Color-Histogram Drift**: Splits each non-empty frame's opaque bounding box vertically into **Top 33% (head/hair)**, **Mid 33% (torso)**, and **Bottom 33% (legs)**, computes quantized 3D RGB histograms (`4x4x4` bins) per band, and measures L1 distance vs Frame 0 (or `--anchor <png>`). Drift above `max_band_color_drift` (default `0.28`) **FAILS** and pinpoints the exact frame index and body band (directly catching frame 1 red hair -> final frame white hair!).
     - **Foot-Pivot & Bounding-Box Stability**: Checks bottom-opaque-row Y and horizontal centroid X variance across frames against `max_pivot_jitter_px` (default `3 px`).
     - **Alpha Halo / Fringe Check**: Detects semi-transparent border pixels (`0 < a < 180`) carrying bright near-white RGB contamination (`r,g,b > 220`) left by sloppy background removal.
     - **Palette Adherence**: Measures % of opaque pixels within `max_delta_e` Euclidean RGB proxy of `style-bible.yaml` palette buckets (when `style-bible.yaml` declares palette hexes).
2. **`value` (Pure-Python Grayscale Squint Test on Viewport / UI PNGs)**:
   - Computes perceptual luminance $Y = 0.2126R + 0.7152G + 0.0722B$ (normalized `0..1`).
   - Checks:
     - **Bloom / Highlight Clipping**: % of pixels with $Y \ge 250/255$ (FAIL if `> max_clipped_highlight_pct`, default `5%`, catches default bloom blowout).
     - **Crushed Shadows**: % of pixels with $Y \le 12/255$ (WARN/FAIL if `> max_crushed_shadow_pct`, default `25%`).
     - **Foreground / Background Value Separation**: Compares central focal region luminance distribution vs outer frame luminance (and overall interquartile dynamic range `P90 - P10`) against `min_fg_bg_luma_delta` (default `0.14`) — flags muddy/flat grey-soup screenshots.
3. **`gltf` (Pure-Python `.glb` / `.gltf` 2.0 Inspector)**:
   - Parses `.glb` binary magic (`glTF`, version `2`) + JSON chunk (or standalone `.gltf` JSON).
   - Checks:
     - Triangle count from `meshes[].primitives[]` accessor counts vs `style-bible.yaml` (`hero_max_tris` / `prop_max_tris`, selectable via `--category hero|prop|env`).
     - Mandatory `NORMAL` and `TEXCOORD_0` vertex attributes on renderable primitives.
     - Unapplied node transforms: flags non-unit `scale` (`|s - 1.0| > 0.01`) or extreme root rotation that breaks physics/animation rigs.
     - **Floor-Grounded Pivot Check**: Reads `POSITION` accessor `min[1]` (Y-axis) across mesh nodes; flags buried/floating pivots when `pivot_rule == "bottom_center"` and `|min_y| > 0.05` units.
     - PBR validity (`pbrMetallicRoughness` present; warns on missing baseColor or out-of-range factors) and skin joint attributes (`JOINTS_0` / `WEIGHTS_0` presence when `skins` exist).
4. **`audio` (Pure-Python RIFF WAV PCM + `.ogg` Container Analyzer)**:
   - **`.wav` files**: Uses stdlib `wave` + `struct` (8-bit unsigned, 16-bit signed, 24-bit signed PCM):
     - Peak amplitude in dBFS (`FAIL` if `>= -0.3 dBFS` clipping).
     - Integrated RMS loudness dBFS (flags silent/inaudible `< -45 dBFS` or brickwalled `> -6 dBFS`).
     - DC offset (`FAIL` if `|mean| > 0.02` normalized).
     - Leading silence duration before signal crosses `-40 dBFS` (`WARN`/`FAIL` if `> max_leading_silence_ms`, default `25ms` for one-shot SFX; skipped for looping music/ambience with intentional fade-in).
     - Optional `--loop` seam click detector: compares first & last `2ms` sample delta at wrap boundary (`FAIL` if step jump `> 0.15` full-scale).
   - **`.ogg` files** (supports `.ogg`-only mastered production builds without deadlocking `story_gate`):
     - Pure-stdlib validates `OggS` container magic + Vorbis/Opus identification header + non-zero payload (`audio_format: "ogg_container_verified"`). If optional `ffmpeg`/`ffprobe` is detected, runs real peak/LUFS measurement; otherwise passes container integrity cleanly with an advisory note.
5. **`font` (Pure-Python Font Header + Banned-Default Scanner)**:
   - Validates committed `.ttf` (`\x00\x01\x00\x00` / `true`), `.otf` (`OTTO`), and `.woff2` (`wOF2`) headers under `assets/fonts/` (or `Assets/Fonts/`, `Content/Fonts/`).
   - Scans UI code/themes/scenes inside `code_root` (exempting `prototypes/**`, `tests/**`) for banned default font strings (`Arial`, `Roboto`, `Inter`, `Helvetica`, `Segoe UI`, `Liberation Sans`, `LegacyRuntime.ttf`, `Comic Sans`) unless annotated `ags-allow-placeholder: <reason>`.
6. **`shader` (Static Multi-Engine Shader Validator)**:
   - Scans `.gdshader`, `.shader`, `.hlsl`, `.wgsl` files for balanced braces, `texture(` / `tex2D(` / `Sample(` inside `for`/`while` loops (hot-loop texture fetch warning), `shader_type` declaration in `.gdshader`, and missing PSO/warmup comment or manifest reference on complex shaders.
7. **`all` (Aggregated Project Media Check & Deterministic Auto-Classification)**:
   - Discovers assets under `assets/`, `Assets/`, `Content/`, `production/qa/evidence/`, and `code_root`, executes deterministic classification (preventing false-positive failures on PBR maps or UI backgrounds), writes `.ags/state/media-receipt.json` (`scope: "project"`), and returns `NOT_ASSESSED` (never false `PASS`) if zero media files exist:
     - **PNG Classification**:
       - *Skip data/reference maps*: `design/art/anchors/**` and suffixes `*_normal.png`, `*_nrm.png`, `*_roughness.png`, `*_metallic.png`, `*_orm.png`, `*_ao.png`, `*_height.png`, `*_emissive.png`, `*_mask.png`.
       - *`value` (Grayscale Squint)*: PNGs under `production/qa/evidence/**` or matching `*_screenshot*.png`, `*_capture*.png`, `*_viewport*.png` (excluding `*_contact.png` and `*_turntable.png`).
       - *`sprite` (3-band drift + pivot + halo + palette)*: PNGs matching `spr_*`, `sheet_*`, `*_sheet*.png`, `*_strip*.png`, `*_anim*.png`, OR under `**/sprites/**` / `**/sheets/**` whose dimensions are integer multiples of `cell_px` with `>= 2` frames (`width >= 2 * cell_w` or `height >= 2 * cell_h`).
       - *Other PNGs* (single icons, backgrounds, 9-slices, contact/turntable sheets): PNG decode integrity + bright alpha-halo check only (no false-positive grid/drift failures).
     - **GLB/GLTF Budget Bucket Classification**:
       - `char_*` / `hero_*` / `enemy_*` / `boss_*` / `npc_*` (or `/characters/`, `/heroes/`, `/enemies/`) -> `hero_max_tris`.
       - `env_*` / `lvl_*` / `terrain_*` / `tile_*` (or `/environments/`, `/levels/`) -> `env_chunk_max_tris`.
       - All other models (`prop_*`, `item_*`, `wpn_*`, fallback) -> `prop_max_tris`.
     - **Audio Loop Classification**:
       - `bgm_*`, `mus_*`, `amb_*`, `*_loop*.wav` (or `/music/`, `/ambience/`) -> `--loop` seam check ON (skip one-shot leading-silence fail); all other `.wav` -> one-shot SFX rules; `.ogg` -> container integrity + optional `ffmpeg` loudness probe.

#### C. `ags/media_workshop.py` — Hybrid Tier-A (Zero-Dep) + Tier-B (Auto-Detected Local Tools)
- **Tool Probe (`detect_workshop_tools()`)**:
  - Checks `importlib.util.find_spec("PIL")` (`pillow`), `shutil.which("magick")` / `shutil.which("convert")` (`imagemagick`), `shutil.which("ffmpeg")` (`ffmpeg`), `shutil.which("blender")` (`blender`), plus optional `BLENDER_MCP_URL` / localhost Blender MCP socket hint.
- **Tier A — Always-Available Pure-Python Operations (`0` External Deps)**:
  1. **`synth-sfx`**: Procedural WAV generator (`44100 Hz`, 16-bit mono PCM) using additive/subtractive synthesis, frequency sweeps, white/pink noise bursts, simple 1-pole low-pass/high-pass filters, and ADSR envelopes. Ships **14 built-in presets**: `ui_hover`, `ui_confirm`, `ui_back`, `ui_deny`, `hit_light`, `hit_heavy`, `parry_clang`, `jump`, `land`, `footstep`, `laser`, `explosion`, `pickup`, `whoosh`. Supports `--variations N` (emits `<stem>_01.wav .. <stem>_0N.wav` with seeded deterministic pitch/filter variation) and auto-runs `check_audio_wav()` so every generated SFX is guaranteed clip-free and `< 5ms` attack latency.
  2. **`svg-icon`**: Generates crisp, palette-locked SVG vector graphics (`reticle`, `heart`, `shield`, `sword`, `coin`, `panel-9slice`, `badge`) pulling colors directly from `design/art/style-bible.yaml`.
  3. **`contact-sheet`**: Pure-Python PNG RGBA encoder/compositor (`zlib` + `struct`) that reads 1..N input PNGs (or slices a sprite strip) and stitches them onto a dark neutral checker/slate inspection grid PNG (`production/qa/evidence/<name>_contact.png`) so `visual-critic` can inspect all frames side-by-side in 1 image even without Pillow!
- **Tier B — Auto-Detected Heavy Post-Processing (Honest `TOOL_MISSING` When Absent)**:
  1. **`clean-sprite` (`pillow` or `imagemagick`)**: Corner flood-fill chroma/background removal, 1px alpha fringe cleanup, optional palette quantization to `style-bible.yaml` hexes, uniform bounding-box crop & bottom-center foot-pivot packing onto an exact grid sheet.
  2. **`master-audio` (`ffmpeg`)**: Two-pass or single-pass EBU R128 loudness normalization (`loudnorm=I=-16:TP=-1.0:LRA=11`), leading silence trim (`silenceremove`), optional seamless loop crossfade (`--loop-fade-ms`), and `.ogg` export alongside lossless `.wav`.
  3. **`clean-3d` (`blender` headless CLI)**: Runs an embedded pure-Python `bpy` worker script via `blender --background --python <temp_script>`:
     - Copies original input to `<name>_raw.<ext>` backup before mutating.
     - Imports `.glb`/`.gltf`/`.fbx`/`.obj`, merges by distance, recalculates outward normals, applies Rotation & Scale, snaps origin to bottom-center (`min_y = 0`), decimates to `--max-tris` (from `style-bible.yaml`) if exceeded, runs Smart UV Project if UVs missing, exports clean `.glb` (+ optional `--lods` generating `_lod1.glb` at 50% and `_lod2.glb` at 25%), and renders a 4-angle orthographic turntable PNG (`front/right/back/left`) for `visual-critic`!

---

### 3.6 Anti-Laziness Hooks, Dual-Receipt `story_gate`, Studio Check & MCP Server

#### A. Anti-Placeholder & Anti-Default-Font Enforcement (`ags/studio_checks.py` + `ags/hooks.py`)
- New check subcommand **`python .ags/cli.py check creativity [root]`** (and `ags_check(subcommand="creativity")` in MCP):
  - Scans `code_root` for:
    1. Engine placeholder primitives (`ColorRect.new`, `PlaceholderTexture2D`, `PlaceholderMesh`, `CreatePrimitive(PrimitiveType.`, `/Engine/BasicShapes/`, `WorldGridMaterial`, `Default-Material`, untextured `BoxMesh`/`BoxGeometry` without material assignment).
    2. Banned default fonts from `style-bible.yaml` / `project.yaml` (`Arial`, `Roboto`, `Inter`, `Helvetica`, `Segoe UI`, `Liberation Sans`, `LegacyRuntime.ttf`, `Comic Sans`).
  - **Exemption Guarantees (Unified Across `check creativity`, `hook_pre_edit`, `hook_pre_command`)**:
    - Automatically skips `prototypes/**`, `tests/**`, `Assets/Tests/**`, `Source/*/Tests/**`, `addons/ags_bridge/**`.
    - Skips any line (or preceding line) containing `ags-allow-placeholder:` followed by a real non-placeholder reason (`>= 4` chars, rejects `<reason>`).
    - Exempt when `project.stage` is unset/`None`, OR `project.stage` is in `creative.allow_placeholders_in_stages` (default `["concept", "systems-design", "technical-setup", "pre-production"]`), OR `modes.rigor == "minimal"` (`jam`).
  - **Enforcement in Active Production Stages (`production`, `polish`, `release`)**:
    - `modes.rigor == "standard"` (`indie`): emits `CREATIVITY_ADVISORY` warning (non-blocking exit `0` in hooks; `WARN` in `check creativity`).
    - `modes.rigor == "full"` (`studio`): **blocks** the edit/commit (`CREATIVITY_BLOCKER`, exit `1` in `check creativity`) until replaced with real art/font assets or explicitly annotated `// ags-allow-placeholder: <reason>`.

#### B. Dual-Receipt `hook_story_gate` (`ags/hooks.py`)
- Detects story metadata (`Type:` and `Handoff Class:`) when transitioning a story to `Status: Complete`:
  - **Visual/Audio/UI/Player-facing Story Trigger**: Fires when `Type:` is `Visual/Feel`, `UI`, or `Audio` (for ANY `Handoff Class`, including `Mixed`), OR when `Handoff Class:` is `Player-facing` (for any `Type`). Pure `Technical` stories and `Mixed` stories of `Type: Logic | Integration | Config/Data` remain gated by `receipt.json` alone.
  - **Activation** (uses tri-state `creative.strict_visual_gate` from Section 3.1A):
    - When active, `hook_story_gate` does NOT short-circuit after validating `receipt.json` — it ALSO validates:
      1. `.ags/state/media-receipt.json` exists with `"scope": "project"`, matching whole-project `media_hash`, and `verdict` in `("PASS", "WARN")` — **a `verdict == "FAIL"` receipt is ALWAYS HARD-BLOCKED and CANNOT be waived by text rationale!**
      2. Story `## Test Evidence` or `## Completion Notes` cites a `VC-VISUAL-QA` or `LF-LOOKDEV-JUICE` review (or `AU-SOUND-BIBLE` for pure `Type: Audio` stories).
    - **Bounded Waiver Semantics**: Explicit non-placeholder `WAIVED_VISUAL: <reason>` or `NOT VERIFIED: <reason>` may waive ONLY: (a) a missing visual/audio gate citation (e.g., headless CI lacking multimodal viewer), or (b) an absent/`NOT_ASSESSED` `media-receipt.json` when zero project media files exist yet. It NEVER waives `media-receipt.json` `verdict == "FAIL"`.
  - **Tamper Protection**: Extend `_RECEIPT_TAMPER_RE` in `ags/hooks.py` to block direct shell writes/truncates/deletes to `.ags/state/media-receipt.json` alongside `.ags/state/receipt.json`.
  - **Tree-Hash Alignment**: `media_hash` hashes `design/art/style-bible.yaml` + discovered visual/audio/font/shader media files (paths + sizes + content sha256) so stale media receipts are caught immediately when an agent swaps a sprite, `.glb`, `.wav`, or `.ogg` without re-running `ags media check all`.

#### C. MCP Server & Doctor Upgrades (`ags/mcp.py`, `ags/doctor.py`)
- **`ags/mcp.py` (`6 -> 8` tools; `ags_check` stays strictly read-only)**:
  - `ags_media_check`: `{ kind: "sprite|value|gltf|audio|font|shader|all", target?, anchor?, cols?, rows?, category?, loop?, write_receipt?, root? }`
  - `ags_media_process`: `{ operation: "tools|synth-sfx|svg-icon|contact-sheet|clean-sprite|master-audio|clean-3d", params?, root? }`
  - Expand `ags_check` enum with `"creativity"` ONLY (`10 -> 11` read-only checks; keep `migrate-v1/v2/v3` CLI-only to preserve `ags_check`'s read-only contract).
- **`ags/doctor.py`**:
  - Add `"creative_workshop"` check reporting `style_bible_found`, `media_receipt_status`, and `workshop_tools` (`pillow`, `imagemagick`, `ffmpeg`, `blender`). Missing optional Tier-B tools emit `INFO`/`WARN`, never `FAIL`, preserving `doctor.ok == True` in zero-dep environments.

---

## 4. Parallel Execution Wave Architecture (Designed for `/boost`)

Every wave owns **strictly disjoint file paths** after Wave 1 lands schema/config enums, allowing parallel multi-agent execution with zero merge conflicts:

```mermaid
flowchart TD
    W1["Wave 1: Runtime Kernel v4 (ags/*.py)<br/>__init__ 4.0.0, config schema v3, ags/media.py,<br/>ags/media_workshop.py, studio_checks creativity+migrate-v3,<br/>hooks anti-placeholder + dual-receipt, mcp +2 tools, doctor, cli"]
    W2A["Wave 2A: New Creative Skills & Contracts<br/>core/skills/ags-vfx/ + CONTRACT.md + 3 refs<br/>core/skills/ags-world/ + CONTRACT.md + 3 refs"]
    W2B["Wave 2B: Upgraded Art/UX & Audio Skills + Templates<br/>core/skills/ags-art-ux/ (+CONTRACT, 3 refs, fix guidance links)<br/>core/skills/ags-audio/ (+synth/mastering ref)<br/>core/templates/ (+4 creative templates, update story.md)"]
    W2C["Wave 2C: Personas, Lenses, Gates, Rules & Catalog<br/>visual-critic (RO), fix tech-artist, +2 lenses (38),<br/>+3 gates (38) & INDEX, ags-gate panel update,<br/>+2 hybrid rules (22), AGENTS.md, workflow-catalog.yaml"]
    W3["Wave 3: Cohesion, Media Unit Tests, Eval Catalog & Build<br/>tests/test_media.py (synthetic PNG/GLB/WAV/TTF/hook/MCP),<br/>tests/test_cohesion.py (26 skills, 13 contracts, 13 core, 38 lenses, 38 gates, 22 rules),<br/>tests/eval/catalog.yaml (26 skills, 84 agents),<br/>python -m ags.build + README/CHANGELOG/MIGRATION v4.0.0"]

    W1 --> W2A
    W1 --> W2B
    W1 --> W2C
    W2A --> W3
    W2B --> W3
    W2C --> W3
```

---

## 5. Verification, Testing & Eval Gate Bar

Before v4.0.0 can be declared complete, all of the following MUST pass cleanly with zero skips on core stdlib checks:
1. **`tests/test_media.py` (New Dedicated Creative QA & Workshop Suite)**:
   - Synthetic PNG sprite sheet test: Frame 0 red hair + Frame 1 red hair -> `PASS`; Frame 2 white hair -> `FAIL` naming frame 2 + `top` band!
   - Synthetic PNG pivot jitter & bright alpha-halo test -> `FAIL`.
   - Synthetic PNG Grayscale Squint Test: balanced scene -> `PASS`; clipped bloom whiteout (`>=250`) -> `FAIL`; muddy low-contrast image -> `WARN`/`FAIL`.
   - Synthetic `.glb` test: valid grounded mesh with `NORMAL`+`TEXCOORD_0` -> `PASS`; unapplied `scale=[2,2,2]` or floating `min_y=1.2` or missing `TEXCOORD_0` or tri-budget overflow -> `FAIL`.
   - Synthetic WAV & OGG test: clean `-16 dBFS` tone -> `PASS`; clipped `0 dBFS` wave -> `FAIL`; `80ms` leading silence -> `FAIL`; non-zero-crossing `--loop` seam -> `FAIL`; valid `OggS` container -> `PASS` (no `.ogg`-only deadlock).
   - `synth-sfx` test: generates valid WAV files for presets + `--variations 3` that pass `check_audio_wav()`.
   - `contact-sheet` & `svg-icon` pure-Python tests: emit valid PNG signature/IHDR and valid XML SVG using `style-bible.yaml` colors.
   - Tier-B missing-tool test: monkeypatching `shutil.which` -> `None` returns honest `TOOL_MISSING` (never crashes or fakes `PASS`).
   - Anti-placeholder & default-font hook tests: exempt in `prototypes/`, `tests/`, `concept` stage, and `jam` rigor; `ADVISORY` in `indie` production; `BLOCKED` in `studio` production unless `ags-allow-placeholder: <real reason>`.
   - Dual-receipt `story_gate` tests: Technical story needs only `receipt.json`; `Visual/Feel`/`UI`/`Audio`/`Player-facing` story in `studio` production requires fresh `receipt.json` + `media-receipt.json` + `VC-VISUAL-QA` (or explicit `WAIVED_VISUAL: <reason>`), and shell-tampering `media-receipt.json` is blocked.
   - MCP JSON-RPC tests for `ags_media_check` and `ags_media_process`.
2. **Updated `tests/test_cohesion.py` & `tests/eval/catalog.yaml`**:
   - Assert exact counts: `26` skills, `13` contracts, `13` core roles (`6` read-only incl. `visual-critic`, `7` workspace-write), `38` lenses, `38` gates, `22` rules, `46` templates (0 orphans), `84` total agents in `tests/eval/catalog.yaml` with `COMPLIANT` static eval specs.
   - Add `ags-v4`, `ags-allow-placeholder`, `ags-studio` to `allowed_non_skill_ags` in `test_cohesion.py`.
   - Enforce zero broken `.ags/templates/guidance/` links (while preserving `core/templates/guidance/accessibility-requirements-guide.md`).
3. **Full Repo Checks**:
   - `python -B -m unittest discover -s tests -p "test_*.py"` -> 100% PASS.
   - `python -B -m ags.build --check` -> build in sync.
   - `python -B ags_cli.py doctor --json` -> `"ok": true`.
   - `python -B -m compileall -q ags tests ags_cli.py` -> exit `0`.

---

## 6. What Is Left to the Builder (Implementation Latitude) & Designer Calls Made

### Designer Calls Made (Reviewable by User — Incl. All 8 Builder-Check Resolutions)
1. **Independent `visual-critic` (`read-only`) + Gate Split**: Added `visual-critic` as a 13th core role and reassigned `AD-VISUAL`, `UX-FLOW`, and `AD-PHASE-GATE` to it so `art-ux-director` (`workspace-write`) never self-grades production visual/UX/phase reviews while keeping concept/bible authoring and early `AD-CONCEPT-VISUAL` / `AD-ART-BIBLE`.
2. **Added 2 Focused Creative Lenses (`lighting-artist`, `asset-pipeline-artist`)** rather than bloating `vfx-specialist` or `tech-animator` past the `3.0 KB` lens cap.
3. **Whole-Project vs Targeted Receipt Scope**: Only `ags media check all` writes gate-eligible `.ags/state/media-receipt.json` (`scope: "project"`); targeted single-file checks print JSON/stdout without clobbering or spoofing the whole-project receipt.
4. **Tri-State `creative.strict_visual_gate` & Unified Stage Matrix**: Explicit `false` in `project.local.yaml` always disables strict blocking locally; unset auto-enables in `production+` (`indie`/`studio`) or when `testing.strict.{visual,ui} == true`. Placeholders/default fonts are exempt in `concept..pre-production`, unset stage, `jam`, `prototypes/**`, and `tests/**`.
5. **Deterministic Auto-Classification + `.ogg` Container Verification**: `media check all` skips PBR data maps (`*_normal`, `*_orm`, etc.) and anchors, routes screenshots to `value` squint test, multi-frame sheets to `sprite` 3-band drift, `char_`/`env_`/`prop_` GLBs to matching tri budgets, `bgm_`/`amb_`/`*_loop*` WAVs to `--loop` checks, and validates `.ogg` headers (+ optional `ffmpeg` probe) so `.ogg`-only builds pass `story_gate` cleanly.
6. **Hard-Block on `FAIL` Media Receipt & Bounded Waivers**: A `FAIL` `media-receipt.json` is never waivable by text; `WAIVED_VISUAL: <reason>` waives only missing visual-review citations or absent/`NOT_ASSESSED` receipts when zero media exists.
7. **Zero Breakage on v1/v2 Repos & Read-Only MCP `ags_check`**: New v4 `workflow-catalog.yaml` steps are `required: false`; `migrate-v3` stays CLI-only and writes commented `# dimension:` so 3D v2 projects are never misconfigured as `2d`; `ags_check` in MCP stays 100% read-only.
8. **Preserved `accessibility-requirements-guide.md` (`42 -> 46` templates)** + fixed the 6 genuinely broken `guidance/*` links in `hud-design.md`, `ux-spec.md`, `interaction-pattern-library.md`, and `tech-artist.md:15` naming contradiction.

### Left to the Builder (Implementation Latitude)
- Internal helper decomposition inside `ags/media.py` and `ags/media_workshop.py` (e.g., splitting PNG codec into `ags/_png.py` if cleaner — `collect_ags_sources()` bundles `ags/**/*.py` automatically).
- Exact DSP envelope curves and filter coefficients for the 14 `synth-sfx` presets, as long as every preset produces clean, non-clipping, `< 10ms`-onset, distinct-sounding WAV output passing `check_audio_wav()`.
- Exact `bpy` script template structure for `clean-3d` (embedded string or helper module), provided it archives the raw input before mutating and exits non-zero cleanly on Blender errors.
- Exact threshold defaults in `style-bible.yaml` parser fallback when optional sub-keys are omitted, provided explicit `style-bible.yaml` values always override defaults.
