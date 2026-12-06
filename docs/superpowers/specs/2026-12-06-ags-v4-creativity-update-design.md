# Agents Game Studio v4.0 ("Creativity Update") — Master Architecture & Design Specification

- **Date**: 2026-12-06
- **Target Version**: `4.0.0` (`schema_version: 3` in `project.yaml`, 100% backward-compatible with `schema_version: 1` and `schema_version: 2`)
- **Runtime Constraint**: Python `>= 3.10` pure standard library (`dependencies = []` in `pyproject.toml`; standalone offline `.ags/cli.py` bundler upgraded to `zlib + base85` payload compression `< 240 KB`, startup `< 40ms`)
- **Scope Size**: Full Project (Big Update — Multi-Wave `/boost` Execution)
- **Status**: **LOCKED (Revision 5 — Independent Adversarial Review Verified Against Live Codebase; Ready for User Approval -> `/boost`)**

---

## 1. Intent, Why, Goals, Non-Goals & Anti-Goals

### Intent & Why
AGS v3.0 ("Max-Out") built an industry-grade engineering, architecture, simulation, MCP, and governance backbone across 9 engines and 12 genres. However, when AI agents build a real game end-to-end from zero, **engineering governance alone still produces ugly, soulless greybox demos**. Today's failure modes are repeatable and mechanical:

1. **Lazy Placeholder Shipping**: Agents gravitate toward gameplay logic and ship `ColorRect`, `PrimitiveType.Cube`, `/Engine/BasicShapes/Cube`, or untextured `BoxMesh` primitives as "done".
2. **Asset Content & Style Drift (2D & 3D)**: Generated 2D sprite animation sheets drift mid-cycle (e.g., frame 1 red hair -> final frame white hair, 35% height collapse, pixel-art mixels/blurry alpha, shifting foot pivots, alpha halos); generated 3D meshes arrive at 50k–200k non-manifold triangles with unapplied nested node transforms, 100x FBX cm/m unit mismatches, embedded 4K PNG VRAM bombs, inverted normals, missing UVs, and centered pivots that sink props halfway into the floor.
3. **Generic Slop Typography & Web-Dashboard UI**: Agents default to `Arial`, `Roboto`, `Inter`, `Space Grotesk`, `Segoe UI`, or bare engine fallback fonts, placing SaaS `border-radius: 12px` slate cards and purple-cyan gradients over blank backgrounds with zero gamepad initial focus (`grab_focus()` / `firstSelectedGameObject` / `CommonUI`) and broken CJK/Vietnamese tofu glyphs (`□□□`).
4. **Flat Look-Dev, NaN Shaders & Dead Game Feel**: Scenes ship with default engine clear colors (`#4D4D79` / `#314D79`), chalky non-linear color uniforms, unguarded `pow(1.0 - dot(N,V), p)` `NaN` bloom black-boxes, clipped whitewash bloom, zero figure-ground separation, robotic linear animation tweens, infinite-deadlock `time_scale = 0` hitstops, machine-gun polyphony audio clipping, nauseating camera whip, cutscene death bugs, and wall-of-text tutorials.
5. **Self-Grading Creative Blind Spot & Harness Loopholes (Existing Repo Bugs)**: In v3.0, `core/agents/core/art-ux-director.md` is `workspace-write` (the spec author) yet also handles `AD-VISUAL`, `UX-FLOW`, and `AD-PHASE-GATE` review; `core/agents/core/tech-artist.md:15` and `core/skills/ags-art-ux/references/asset-audit.md:18` contradict the studio asset naming regex (`[category]_[name]_[variant]_[size]` vs `[category]_[context]_[name]_[variant]`); 6 broken `.ags/templates/guidance/*` header links remain in `core/templates/{hud-design,ux-spec,interaction-pattern-library}.md`; `ags/adapters/common.py` hardcodes 12 `core_names` and omits `.ttf`/`.otf`/`.woff2`/`.hdr`/`.exr`/`.ktx2` binary `.gitattributes` protection (risking Windows CRLF binary corruption); and `ags/hooks.py` both misses PowerShell/`python -c` receipt forgery in `hook_pre_command` AND leaves `hook_pre_edit` (`write_file`, `edit_file`, `apply_patch`, `apply_edits`, `replace_file_content`) completely unguarded on `.ags/state/**` (`receipt.json`, `media-receipt.json`, `sim-receipt.json`, `perf-receipt.json`).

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
- Violating structural or bundle budgets: `AGENTS.md >= 110` lines, any `SKILL.md > 220` lines, any `CONTRACT.md > 80` lines, any core/engine agent `> 2.5 KB`, any lens `> 3.0 KB`, any rule `> 45` lines, `ags/media.py > 650` lines, `ags/media_workshop.py > 450` lines, or standalone `zlib + base85`-bundled `.ags/cli.py >= 240 KB` (note: raw uncompressed JSON bundling in v3.0 is already `420.4 KB`, so `bundle_standalone_cli()` MUST compress `_BUNDLED_MODULES`).
- Tripping `test_cohesion.py`'s `^schema_version:\s*1\b` guard by putting `schema_version: 1` inside `core/**/*.md` templates/references (`style-bible.yaml` MUST use `style_bible_version: 1`).
- Shipping fake "passing" media post-processing when an optional local tool (`blender`/`ffmpeg`/`pillow`) is missing — MUST return explicit `TOOL_MISSING` status and degrade honestly.
- Allowing an authoring agent to self-approve `VC-VISUAL-QA`, rubber-stamp fake gate citations without real disk PNGs in `production/qa/evidence/`, spoof `media-receipt.json` via single-file MCP `write_receipt`, or forge/delete `.ags/state/**` receipts (`receipt.json`, `media-receipt.json`, `sim-receipt.json`, `perf-receipt.json`) via file-edit tools (`hook_pre_edit`), `apply_edits(cwd/verify)`, or PowerShell/`python -c` shell commands.
- Triggering false-positive blocks on legitimate `ColorRect` post-process `ShaderMaterial` / UI dimming backdrops, invisible 3D collision volumes, `"Inter"` substrings inside `Interaction`/`Interface`, or intentional dark-key Gothic/Horror palettes (`dark_mood: true`).
- Corrupting `.ttf`/`.otf`/`.woff2`/`.hdr`/`.exr`/`.ktx2` binaries via Git CRLF conversion, or dumping `_raw.blend`/`.glb` backups inside runtime `assets/`/`Assets/`/`Content/` directories where engines import duplicate meshes.
- Breaking `schema_version: 1` or `schema_version: 2` projects or introducing orphaned templates/roles/gates/eval entries.

### 1B. 9-Discipline Veteran Director & Harness Red-Team Audit Ledger (Loopholes Closed in Rev 2)

| Discipline Lens | Loophole / Slop Failure Caught in Draft v1 | Mechanical / Architectural Resolution Locked in Rev 2 |
|---|---|---|
| **1. Art Director (2D/3D)** | Sprite frames keep color histogram yet shrink 35% in height; pixel art arrives with blurry bilinear anti-aliased edges/"mixels"; Euclidean RGB `max_delta_e` is perceptually blind; `_raw.glb` backups inside `assets/` bloat game builds. | Added opaque height/mass stability (`max_scale_drift_pct`), `render_mode: pixel_art` binary-alpha & texel-run checks, pure-stdlib CIE Lab $\Delta E_{76}$ perceptual distance, and `design/assets/raw/` out-of-engine backup staging. |
| **2. Principal Tech Artist / Shaders** | Missing `source_color` washes out colors; `pow(1.0 - dot(N,V), p)` yields `-0.001 -> NaN`, turning ACES/AgX bloom into black/magenta boxes; `sRGB=true` on `*_normal`/`*_orm` maps tilts normals 45° & `+Y/-Y` flip inverts Unreal sun; `DECIMATE` without `delimit={'UV'}` rips Meshy `UV0` seams; Blender 4.1+ removed `use_auto_smooth`; lowercase `_ASSET_NAME_RE` false-positives on Epic's Unreal `SM_`/`M_`/`MI_`/`T_`/`WBP_` prefixes & skips `.usf`/`.ush`. | Enforced `source_color` + `clamp` `pow` across `.gdshader`/`.shader`/`.hlsl`/`.usf`/`.ush`/`.wgsl`/`.glsl`, Linear/Non-Color PBR data maps, OpenGL `+Y` vs Unreal DirectX `-Y` normal law, Unreal PascalCase `_UNREAL_ASSET_NAME_RE` under `Content/`, world-AABB + 4K texture caps in `gltf` check, and `delimit={'UV','MATERIAL','SEAM'}` + `bpy.app.version >= (4,1,0)` branching in `clean-3d`. |
| **3. Lighting & Cinematography** | Applying 3D `AgX` tonemapping to sRGB 2D pixel art desaturates sprite palettes; unbounded 3D auto-exposure washes out dark horror rooms into grey fog; `max_crushed_shadow_pct: 25%` fails Gothic biomes; center-only squint fails Rule-of-Thirds UI. | Split 2D (`LINEAR` sRGB + `hdr_2d` emissive-only bloom + 2D contact shadows) vs 3D (`AgX`/`ACES` + bounded `<=2.0 EV` auto-exposure + GI/probes/cascades/fog); added `dark_mood: true`, 3x3 Rule-of-Thirds focal salience, and `#314D79`/`#4D4D4D` clear-color auto-fail. |
| **4. UI, Menu & Typography** | Agents build Tailwind/Shadcn SaaS dashboards (`12px` glass slate cards, purple-cyan gradients, 3-col pricing cards), use Unreal's default `Roboto` or Latin-only display fonts that break CJK/Vietnamese (`□□□`), omit gamepad `grab_focus()`, and `"Inter"` substring-matches `Interface`/`Interaction`. | Banned SaaS card/gradient tropes; required diegetic/9-slice frames, HUD contrast backplates, `fallback_fonts` chain, and initial gamepad focus (`grab_focus`/`firstSelectedGameObject`/`CommonUI`); scoped font scanner strictly to font-assignment AST/property contexts. |
| **5. 2D & 3D Animator** | Static asset checks pass while motion looks amateur: ice-skating walk cycles, robotic linear `lerp` swings, `0.0s` 3D bone pops or `0.5s` sluggish attack blends, frozen statue idles. | Locked Combat Frame-Data Law (`Startup -> 1-3f Active+Smear -> Hitstop -> Recovery+Cancel`), volume-conserving squash/stretch (`sx * sy == 1`), stride-synced locomotion, and split 3D crossfade budgets (`0.04s` attack vs `0.15s` locomotion). |
| **6. Audio Director & DSP** | FFmpeg `loudnorm=I=-16` breaks `<1.5s` footsteps/clicks; 12 same-frame AoE hits sum `+21.5 dB` and clip Master; Python `wave` crashes on 32-bit `IEEE_FLOAT` (`format=3`) WAVs; `ui_hover_01.wav` (`3` segments) fails `check assets` 4-segment regex. | Split `master-audio` (`<1.5s` Peak `-3/-6 dBFS` + `60Hz` HPF + `5ms` fade vs `>=1.5s` `-16/-22 LUFS`); mandated per-event polyphony cap (`<=4`) + `40ms` cooldown/stagger; wrote custom pure-stdlib RIFF `fmt`/`data` parser supporting `IEEE_FLOAT`; standardized `sfx_<ctx>_<name>_<var>.wav`. |
| **7. Camera & Cutscene** | Velocity look-ahead whips nauseatingly on Left-Right taps; platformer Y-camera bobs on every jump; stray projectiles/DoT kill the player mid-cutscene; skipping cutscenes leaves input locked. | Added turnaround hysteresis (`0.2s`) + ground-latch Y-platforming rule; locked **Cutscene Sandbox Contract** (enter: invulnerable + clear threats + zero velocity; skip/exit: atomic transform snap + `0.5s` grace + `finally` HUD/input unlock). |
| **8. Level & Game-Feel ("3Cs")** | Agents ship unforgiving ledge/jump detection and implement Hitstop via `Engine.time_scale = 0.0` + scaled timers (`create_timer` / `WaitForSeconds`), freezing the game in an infinite deadlock! | Locked Coyote Time (`80–120ms`), Input Buffer (`100–150ms`), Apex Hang + `1.8x` Fall Gravity, Corner Nudge; mandated **Local Entity Hitstop** and added static detector flagging `time_scale = 0` paired with scaled timers. |
| **9. AI Harness Architect** | `style-bible.yaml` `schema_version: 1` trips `test_cohesion.py:639`; raw JSON `.ags/cli.py` is already `420.4 KB` in v3.0 (blowing `<280 KB` cap); backticked `- **Status**: \`Complete\`` / `` `In Progress` `` in `story.md` bypasses `_STATUS_COMPLETE_RE` / `_STATUS_IN_PROGRESS_RE`; `hook_pre_edit` allows direct `write_file`/`edit_file`/`apply_patch`/`apply_edits` forgery of `.ags/state/*receipt.json` and omits `perf-receipt.json`; `.ags\state` backslashes/`WriteAllText` bypass shell tamper regex; `_contact.png` skips `value` squint in `story_gate`; `.ts`/`.cpp`/`.usf`/`.ush`/`.wgsl` missing from `_VALIDATED_EDIT_EXTS`. | Renamed to `style_bible_version: 1`; compressed `.ags/cli.py` via `zlib+base85` (`~155 KB`, `<20ms` decode, `<240 KB` cap); updated `_STATUS_COMPLETE_RE`/`_STATUS_IN_PROGRESS_RE`/`_STORY_SHELL_COMPLETE_RE` & story metadata parsers for backticked Markdown values; blocked `.ags/state/**` writes/deletes in `hook_pre_edit` + default-deny `(?:media-|sim-|perf-)?receipt\.json` shell tamper guard; deterministic `Asset`/`Audio`/gameplay `story_gate` matrix; expanded hook extensions & wired all skills/adapters. |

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

#### A. `project.yaml` (`schema_version: 3`) & Scaffold Binary/LFS Hygiene
`ags/config.py` resolves `schema_version: 1`, `2`, and `3` seamlessly (`schema_version = int(sv_raw) if sv_raw in ("1", "2", "3") else 1`, `ENUMS["creative.dimension"] = ("2d", "2.5d", "3d")`, `ENUMS["creative.strict_visual_gate"] = ("true", "false")`, `ENUMS["testing.strict.asset"] = ("true", "false")`, `ENUMS["testing.strict.audio"] = ("true", "false")`, `"creative.strict_visual_gate"`, `"testing.strict.asset"`, `"testing.strict.audio"` added to `LOCALLY_OVERRIDABLE`, **and `"asset", "audio"` added to `resolve_config()`'s `testing_strict` loop at `ags/config.py:1273`** `("logic", "integration", "visual", "ui", "asset", "audio", "config")`), updates `_DEFAULT_PROJECT_YAML` + `core/templates/project.yaml` to `schema_version: 3` (`version: 4.0.0`), protects `*.ttf`, `*.otf`, `*.woff2` as `binary` in both `_DEFAULT_GITATTRIBUTES` and `_LFS_GITATTRIBUTES` while adding `*.hdr`, `*.exr`, `*.ktx2` (`binary` in `_DEFAULT_GITATTRIBUTES`, `filter=lfs diff=lfs merge=lfs -text` in `_LFS_GITATTRIBUTES` + `_LFS_HEAVY_EXTS` in `ags/studio_checks.py` so `ags check lfs` matches `ags init --lfs`), extends `run_check_assets()` (`ags/studio_checks.py:272-274`) to add `proj_root / "Content"` to `asset_dirs` and `.uasset`, `.umap`, `.gltf`, `.hdr`, `.exr`, `.ktx2`, `.ttf`, `.otf`, `.woff2` to `media_exts` (accepting **both** Epic's official single-underscore PascalCase prefix convention `_UNREAL_ASSET_NAME_RE = re.compile(r"^(?:SM|SK|SKM|SKEL|PHYS|A|AS|AM|ABP|BS|CR|IK|M|MI|MF|MPC|PPM|T|TC|HDR|RT|LUT|S|SW|SC|MSS|SB|ATT|NS|NE|PS|BP|WBP|DA|DT|CT|LS|L|LVL|MAP|F|IA|IMC)_[A-Za-z0-9]+(?:_[A-Za-z0-9]+)*\.[A-Za-z0-9]+$")` and 4-segment snake_case `_ASSET_NAME_RE` under `Content/**` or `engine: unreal`, while keeping strict lowercase `_ASSET_NAME_RE` on non-Unreal `assets/` and skipping `Content/{Collections,Developers}/**`, `design/assets/raw/**`, `design/art/anchors/**`, and `production/qa/evidence/**`), and adds **CLI-only** `python .ags/cli.py check migrate-v3 [--dry-run]` (chains `v1 -> v3` or upgrades `v2 -> v3` idempotently; writes commented `# dimension: "2d"  # set to 2d | 2.5d | 3d` so existing 3D projects are never silently misconfigured as `2d`). New optional config keys in `project.yaml` (safe defaults when omitted):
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
  - Omitted / `unset` (default): automatically enabled when (`modes.rigor in ("standard", "full")` AND `project.stage in ("production", "polish", "release")`) OR any creative strict flag (`testing.strict.visual`, `testing.strict.ui`, `testing.strict.asset`, `testing.strict.audio`) equals `"true"` (matching `testing.strict.logic` symmetry in `ags/hooks.py`).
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
  - **Pixel-Art vs HD Alpha & Atlas Padding Discipline**: `pixel_art` enforces integer texel grids (zero "mixels" / mixed pixel sizes), crisp binary alpha (`a in {0, 255}`), and `mipmaps = false`; `hd_hand_painted` / `vector_clean` uses premultiplied or dark-matted anti-aliased edges (zero white `RGB > 220` fringes) + grounded 2D contact drop-shadows under characters so sprites never look like floating stickers. All packed sprite sheets/UI atlases enforce **`>= 2px` transparent cell gutter + 1px edge-pixel extrusion** so adjacent frames never bleed across UV borders under scaling/rotation.
  - **2D Skeletal Cutout vs Frame-by-Frame Rule**: Recommend modular 2D skeletal rigging (`Skeleton2D` / Unity 2D Animation / Spine / DragonBones) for heroes with `>= 4` animations or swappable gear so hair/outfit/proportions stay mathematically 100% locked across actions; reserve raster sprite sheets for pixel art, VFX bursts, and compact 4–8 frame cycles.
  - **2D Animation Principles**: Ban robotic linear tweens; enforce **Combat Frame-Data Law** (`Startup Anticipation -> 1–3f Snappy Active + Motion Smear -> Hitstop Hold -> Ease-Out Recovery with final 35% Cancel Window`), stride-matched walk velocity (zero ice-skating), and volume-conserving squash-and-stretch (`scale_x * scale_y == 1.0`, e.g., jump `(0.82, 1.22)`, land `(1.25, 0.80)`).
  - **Post-Process & Contact-Sheet Loop**: Run `ags media process clean-sprite` -> `ags media check sprite` (3-band color drift, CIE Lab $\Delta E_{76}$, height/mass stability, pivot jitter, mixel/halo check) -> `ags media process contact-sheet` -> dispatch `visual-critic` (`VC-VISUAL-QA`).
- **3D Consistency, Animation & Blender Workshop (`references/asset-3d-pipeline.md`)**:
  - **Reference-Locked 3D Generation**: Feed locked turnaround anchor into 3D generator (or Blender MCP / procedural `bpy` modeling).
  - **Static vs Skinned-Rig Post-Process (`clean-3d`)**: Never drop raw AI `.glb`/`.fbx` into engine scenes, and NEVER dump `_raw` backups inside `assets/`/`Assets/`/`Content/` (where engines double-import them). `ags media process clean-3d` archives untouched originals to `design/assets/raw/<name>_raw.<ext>`, then branches safely:
    - *Static Prop/Env*: Merge-by-distance -> decimate to `style-bible.yaml` tri budget **with `delimit = {'UV', 'MATERIAL', 'SEAM'}`** (preventing `COLLAPSE` decimation from ripping baked Meshy/Tripo `TEXCOORD_0` atlas seams!) -> weighted face-area outward normals + **Blender-version-safe auto-smooth** (`bpy.ops.object.shade_smooth_by_angle(angle=0.523599)` on Blender `>= 4.1` vs `use_auto_smooth` on `3.6 LTS`) -> apply Rotation & Scale `(1,1,1)` -> snap origin to world `min_y = 0` bottom-center -> **preserve existing `TEXCOORD_0` whenever `baseColorTexture` is bound** (run Smart UV Project on `UV0` ONLY if missing; generate non-overlapping lightmap UVs on `TEXCOORD_1`) -> export tangents + LOD0/LOD1/LOD2 `.glb` (inspecting `bpy.ops.export_scene.gltf.get_rna_type().properties` for Blender 3.6 vs 4.x kwargs) -> render 4-angle + top orthographic turntable PNG.
    - *PBR Data-Map & Normal Handedness Law*: Enforce **Linear / Non-Color (`sRGB = false`)** import on all `*_normal`, `*_orm`, `*_roughness`, `*_metallic`, `*_ao`, and `*_mask` maps (never sRGB), and enforce **OpenGL `+Y`** tangent normals (`Godot`, `Unity`, `Blender`, `glTF 2.0`, `Bevy`, `Web`) vs **DirectX `-Y`** (`Unreal Engine` `bFlipGreenChannel = true`).
    - *Skinned Character Rig*: Preserve `Armature`, vertex groups, shape keys, and baked `TEXCOORD_0`; validate root bone at `(0,0,0)` with uniform `1.0` meter scale (`unit_height_range_m`), cap bone influences (`<= 4` weights/vertex, total bones `<= max_skin_joints`), and enforce 3D blend budgets (`0.12–0.20s` locomotion crossfade, `0.03–0.06s` snappy attack entry, Foot IK / velocity stride sync, breathing + look-at idle life).
  - **Verify**: Run `ags media check gltf` -> dispatch `visual-critic` on turntable PNG (`VC-VISUAL-QA`).
- **Game UI, Menus & Anti-SaaS-Slop Craft (`references/ui-craft-and-typography.md`)**:
  - **Intentional Typography & L10n Fallback**: Require curated Display + Body + Mono font files (`.ttf`/`.otf`/`.woff2`) + `fallback_fonts` chain (preventing CJK/Vietnamese `□□□` tofu boxes) committed to `assets/fonts/` with license/provenance in `asset-manifest.md`; ban generic OS/SaaS/engine defaults (`Arial`, `Roboto` incl. Unreal Slate default, `Inter`, `Space Grotesk`, `Plus Jakarta Sans`, `DM Sans`, `Poppins`, `Segoe UI`, `LegacyRuntime.ttf`, `FiraSans`).
  - **Kill Web-Dashboard SaaS Tropes**: Explicitly ban `border-radius: 12–16px` translucent `slate-900` glass cards, purple-to-cyan AI gradients (`#8B5CF6 -> #06B6D4`), 3-column web pricing cards for upgrade picks, bare floating white HUD text without dark outline/drop-shadow/gradient backplate (`>= 4.5:1` over snow/explosions), and `0ms` `visible = false` pops. Require genre-authentic diegetic/9-slice framing (chamfered tactical plates, inked iron/parchment borders, or angled kinetic banners — *Persona / Hades / Dead Space* bar) and `120–220ms` choreographed stagger transitions.
  - **Live Title Screen, Safe-Area & Mandatory Gamepad Focus**: Main menu MUST run over a living world/animated backdrop, explicitly grab initial controller focus on open (`grab_focus()` in Godot, `EventSystem.firstSelectedGameObject` in Unity, `GetDesiredFocusTarget()` in Unreal CommonUI), and restore focus to the opener button when closing sub-modals (`Cancel`/`B`/`Esc` always backs out cleanly — zero focus traps). Enforce **`3.5%–5%` title-safe / notch / curved-corner HUD inset margins**, integer-multiple font sizes (`subpixel AA = off`) for `pixel_art`, and MSDF font rendering for scaled/3D world-space UI.
  - **Tactile Menu Juice & Complete Settings**: Hover ease-out scale (`1.03–1.06x`, `80–120ms`), directional focus indicator, confirm flash/punch, paired `sfx_ui_hover_01` / `sfx_ui_confirm_01` / `sfx_ui_back_01` / `sfx_ui_deny_01` events, full Display/Audio/Controls/Accessibility settings (incl. Screen Shake `0–100%`, Flash Reduction, Subtitle Size, UI Scale), and multi-aspect proof (`16:9`, `16:10` Steam Deck `1280x800`, `21:9` ultrawide or mobile safe-area).
- **Hygiene & Asset-Audit Naming Fix**: Keep `core/templates/guidance/accessibility-requirements-guide.md` intact (preserving `ags/adapters/common.py`'s `jam`/`minimal` skip), fix the **6 broken** stale `.ags/templates/guidance/*` pointers in `core/templates/hud-design.md`, `core/templates/ux-spec.md`, and `core/templates/interaction-pattern-library.md` to reference `.agents/skills/ags-art-ux/references/sections-{hud,ux-spec,patterns}.md`, and fix `core/skills/ags-art-ux/references/asset-audit.md:18` (replacing stale `Art [category]_[name]_[variant]_[size].[ext]` with `[category]_[context]_[name]_[variant].[ext]` + Unreal `Content/` official `SM_`/`SK_`/`M_`/`MI_`/`T_`/`S_`/`NS_`/`BP_`/`WBP_` prefix allowance + `ags media check all`).

#### B. Upgraded `ags-audio`
- Add sub-mode `produce-sfx` (alongside `sound-bible`, `middleware`, `adaptive-dsp`, `audit`).
- **Procedural, Split-Mastered & Anti-Clipping Audio Workflow (`references/sfx-synthesis-and-mastering.md`)**:
  - **4-Segment Studio Naming**: Zero-dep `ags media synth-sfx <preset> --out assets/audio/sfx_<context>_<name>_01.wav --variations 4` emits `[category]_[context]_[name]_[variant].wav` (`01..04`) so generated files pass `ags check assets` with zero naming warnings.
  - **Duration-Aware Mastering (`ags media process master-audio`)**: Never apply EBU R128 gated `loudnorm` to sub-second clicks! Short one-shot SFX (`< 1.5s` or `--kind sfx`) receive Peak normalization (`-3.0 dBFS` gameplay / `-6.0 dBFS` UI hover) + `60 Hz` high-pass rumble cut + `< 15ms` onset trim + `5ms` anti-click tail fade; long streams (`>= 1.5s`, `music`/`vo`/`ambience`) receive EBU R128 `loudnorm` (`-16 LUFS` music/VO, `-22 LUFS` ambience bed, `-1.0 dBTP`), seamless loop crossfade, uniform `48000 Hz` sample rate, and `.ogg` export.
  - **Anti-Machine-Gun Polyphony & Voice-Stealing Contract**: Every gameplay audio event enforces `max_event_polyphony <= 4`, `min_retrigger_ms >= 40ms` (or `0–15ms` micro-stagger on multi-enemy AoE hits), `±5–8%` pitch randomization, `±1.5 dB` gain jitter, and a strict **Voice-Stealing Priority Hierarchy** (`Critical [never stolen]: VO, Boss Telegraph, Parry, Player Hurt` > `High: Player Attack, UI` > `Normal: Enemy Hit` > `Low [steal quietest/oldest]: Footstep, Debris`) so 12 simultaneous hits never phase-sum clip or mute lethal boss cues.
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
       - *3D / 2.5D HDR Pipeline*: Linear color workflow, Warm-Key / Cool-Fill chromatic polarity, Lighting Breadcrumbs toward objectives, `AgX` or `ACES` Filmic tonemapping, **Bounded Auto-Exposure (`min_ev`..`max_ev` clamped within `<= 2.0 EV` span or fixed biome exposure so dark horror rooms never auto-brighten into grey fog and exterior exits never flashbang)**, `bloom_threshold >= 1.0` (only HDR emissives bloom — zero whitewash), Sky/HDRI reflection probes + Baked Lightmaps/GI (`SDFGI`/`Lumen`/Lightmapper) for static world vs Realtime + Contact Shadows for hero/threats, shadow cascade split/bias tuning (zero shadow acne or peter-panning), SSAO, and subtle exponential height fog (`0.002–0.015`).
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

### 3.4 Personas, Roles, Lenses, Gates, Rules, Templates & Runtime Sync

| Layer | v3.0 Count | v4.0 Count | Exact Additions / Fixes |
|---|---|---|---|
| **Core Roles** (`core/agents/core/`) | `12` (`5 RO`, `7 WW`) | **`13`** (`6 RO`, `7 WW`) | **+1 `visual-critic.md`** (`sandbox_mode: read-only`, `model_reasoning_effort: high`, `<= 2.5 KB`; lenses: `art-director`, `ux-designer`, `lighting-artist`, `asset-pipeline-artist`, `vfx-specialist`, `camera-designer`, `cinematic-director`). **Fix** `tech-artist.md:15` naming convention to `[category]_[context]_[name]_[variant].[ext]` (+ Unreal `Content/` official prefixes), scope `art-ux-director.md:24` `AD-*` gate instruction to `AD-CONCEPT-VISUAL` / `AD-ART-BIBLE` (noting `AD-VISUAL`, `UX-FLOW`, `AD-PHASE-GATE` moved to `visual-critic`), sync `qa-lead.md:18` with `Asset`/`Audio` `media-receipt.json` evidence, update `art-ux-director.md` & `tech-artist.md` lens lists bidirectionally, and add `"visual-critic"` to `load_roles_from_mounted()` `core_names` in `ags/adapters/common.py`. |
| **Domain Lenses** (`core/agents/lenses/`) | `36` | **`38`** | **+2 lenses (`<= 3.0 KB`)**: `lighting-artist.md` (`core_parents: [art-ux-director, tech-artist, visual-critic]`) and `asset-pipeline-artist.md` (`core_parents: [art-ux-director, tech-artist, visual-critic]`). Update `core_parents` on existing `art-director`, `ux-designer`, `vfx-specialist`, `camera-designer`, `cinematic-director` to include `visual-critic` (clarifying `AD-*` / `UX-FLOW` host split in `art-director.md:14` and `ux-designer.md:14`) for bidirectional cohesion parity. |
| **Canonical Skills** (`core/skills/`) | `24` | **`26`** | **+2 skills (`<= 220L`)**: `ags-vfx`, `ags-world`. Deep upgrades to `ags-art-ux` (syncing `AD-VISUAL`/`UX-FLOW`/`VC-VISUAL-QA` to `visual-critic` in `SKILL.md` & `ux-review.md`, fixing `asset-audit.md:18` naming), `ags-audio`. **Creative & Story-Type loop wiring** in `ags-plan` (`create-stories.md` adding `Asset | Audio`), `ags-qa` (`SKILL.md:13` + `references/{qa-plan,smoke-check,regression-suite,test-setup}.md` switching `Visual/Feel`/`UI` sign-off from `art-ux-director` to `visual-critic` and adding `Asset | Audio`), `ags-dev` (`SKILL.md` + `references/{story-readiness,dev-story}.md` adding `Asset | Audio`, `>= 2` AC floor, `testing.strict.{asset,audio}`, `style-bible.yaml`, `ags media check`, `production/qa/evidence/<story-slug>/*.png`), `ags-verify` (`SKILL.md`, `CONTRACT.md`, + `references/{story-done,test-evidence-review,code-review}.md` enforcing the 4-branch `Visual/Feel | UI` vs `Asset` vs `Audio` vs `Logic/Integration/Config` evidence + `visual-critic` dispatch), `ags-arch-review` (`references/architecture-review.md:68` `NONE` test-exempt row adding `Asset/Audio`), `ags-team` (`SKILL.md` + `references/team-{polish,ui,audio,combat,level,qa}.md` adding `visual-critic`, `lighting-artist`, `asset-pipeline-artist`, `Asset | Audio`), `ags-gate` (`SKILL.md:12,58` + `references/gate-procedure.md:32,50` replacing `art-ux-director` with `visual-critic` on 4-director panel + `schema_version: 3`), and `schema_version: 3` (`creative.*`, `testing.strict.{asset,audio}`) alignment in `ags-new-game`, `ags-settings`, and `ags-start`. Update `AGENTS.md` (`schema_version: 3`, `ags-vfx`/`ags-world`/`visual-critic` routing incl. lines 26 & 39, ~72 lines `< 110L` cap) and `ags/build.py` (`26` skills, `v4.0.0` plugin descriptions). |
| **Skill Contracts** (`CONTRACT.md`) | `10` | **`13`** | **+3 contracts (`<= 80L`)**: `ags-art-ux/CONTRACT.md`, `ags-vfx/CONTRACT.md`, `ags-world/CONTRACT.md`. |
| **Director Gates** (`core/gates/`) | `35` | **`38`** | **+3 gates** (all with `NOT ASSESSED` ranking + `Special Handling`): `vc-visual-qa.md` (`VC-VISUAL-QA`, host: `visual-critic`), `lf-lookdev-juice.md` (`LF-LOOKDEV-JUICE`, host: `visual-critic`), `ld-level-flow.md` (`LD-LEVEL-FLOW`, host: `creative-director` + `level-designer`). Reassign `Core role: visual-critic | Model effort: high` in `ad-visual.md` (`AD-VISUAL`), `ux-flow.md` (`UX-FLOW`), and `ad-phase-gate.md` (`AD-PHASE-GATE`), add `Asset / Audio` in `ql-story-ready.md:12`, and update `core/gates/INDEX.md` (prefix table `AD-` split row `art-ux-director (AD-CONCEPT-VISUAL, AD-ART-BIBLE) / visual-critic (AD-VISUAL, AD-PHASE-GATE)`, `UX- -> visual-critic`, `+VC-/LF-/LD-` rows, **line 185 Parallel Gate Protocol `visual-critic (lens: art-director) -> AD-PHASE-GATE`**, and Stage Coverage table) so production visual/UX/phase verification NEVER self-grades. |
| **Hybrid Path Rules** (`core/rules/`) | `20` | **`22`** | **+2 rules (`<= 45L`, with `paths:` frontmatter)**: `lighting-postprocess.md` and `ui-typography-motion.md`; also extend existing `shader-code.md` `paths:` with `**/*.wgsl` and `**/*.glsl` + `source_color`/`clamp` `pow` invariants. |
| **Templates** (`core/templates/`) | `42` | **`46`** | **+4 templates** (zero orphans; every one referenced by `ags-art-ux`/`ags-vfx`/`ags-world`; keeps existing `guidance/accessibility-requirements-guide.md`; uses `style_bible_version: 1`): `style-bible-template.md`, `lookdev-shader-spec.md`, `juice-matrix.md`, `cutscene-shotlist.md`. Update `story.md` on **both** `Type:` (line 5) and `Story Type:` (line 48) to `[Logic | Integration | Visual/Feel | UI | Asset | Audio | Config/Data]` (+ `Required evidence:` on line 49), sync `test-evidence.md` & `test-plan.md` for `Asset | Audio`, and update `project.yaml` (`schema_version: 3`, `version: 4.0.0`). |
| **Workflow Catalog** (`core/workflow-catalog.yaml`) | `7` phases | `7` phases | Wire `style-lock` (`ags-art-ux`), `lookdev-lighting` & `juice-matrix` (`ags-vfx`), `level-blockout` & `camera-system` (`ags-world`), `produce-sfx` (`ags-audio`), and `visual-qa` (`skill: ags-art-ux, mode: asset-audit`, artifact `.ags/state/media-receipt.json`) into phases — **all marked `required: false`** so existing `schema_version: 1` & `2` projects remain 100% backward-compatible on `ags-gate` phase transitions (with exact valid `(skill, mode)` pairs verified by `test_cohesion.py`). |

---

### 3.5 Pure-Stdlib Media QA (`ags/media.py <= 650L`) & Hybrid Workshop (`ags/media_workshop.py <= 450L`)

Both modules live under `ags/` and use **100% Python 3.10+ stdlib**. In `ags/adapters/common.py`, `bundle_standalone_cli()` upgrades `_BUNDLE_TEMPLATE` from raw uncompressed JSON (`420.4 KB` in v3.0) to `base64.b85encode(zlib.compress(json_bytes, level=9))` (hydrating `_BUNDLED_MODULES` + `ags._EMBEDDED_MODULES` in `~15ms` on startup so offline `ags sync` stays 100% intact while keeping `.ags/cli.py < 240 KB` and total startup `< 40ms`).

#### A. CLI Interface (`ags/__main__.py`)
```text
python .ags/cli.py media tools [--json]
python .ags/cli.py media check <sprite|value|gltf|audio|font|shader|all> [target] [options] [--no-receipt] [--json]
python .ags/cli.py media synth-sfx <preset> --out <path.wav> [--variations N] [--seed 42] [--duration S] [--json]
python .ags/cli.py media process <contact-sheet|svg-icon|clean-sprite|master-audio|clean-3d> [options] [--json]
```

#### B. `ags/media.py` — Pure-Stdlib Deterministic QA Engines
- **Single-Target vs Whole-Project Receipt & `< 25ms` Two-Speed `media_hash`**:
  - **Only `ags media check all`** writes gate-eligible `.ags/state/media-receipt.json` (`"scope": "project"`). Targeted checks (`sprite|value|gltf|audio|font|shader`) emit stdout/JSON read-only and NEVER overwrite `media-receipt.json`.
  - **Fast Deterministic `media_hash` (No `PreToolUse` Timeout on GB Repos)**: Hashes `design/art/style-bible.yaml`, `design/art/anchors/**`, `production/qa/evidence/**/*.png`, and every discovered project media/shader/font file (excluding `production/{stories,epics,sprints,session-*}/**` and `design/assets/raw/**`) via sorted relative path + byte size + content digest: full `sha256` for files `<= 4 MB`, and windowed `sha256(size_u64 + head_64KB + mid_64KB + tail_64KB)` for binaries `> 4 MB` (evaluates multi-GB 3D/audio projects in `< 25ms` well inside the `15s` hook budget while catching any asset, anchor, or evidence PNG swap).
```json
{
  "schema_version": 1,
  "scope": "project",
  "generated_at": "2026-12-06T12:00:00Z",
  "media_hash": "<sha256 of style-bible.yaml + anchors + evidence PNGs + fast two-speed media digests>",
  "verdict": "PASS | WARN | FAIL | NOT_ASSESSED",
  "evidence_pngs": ["production/qa/evidence/hero-slash/combat_hud_capture.png", "production/qa/evidence/hero-slash/hero_contact.png"],
  "viewport_pngs": ["production/qa/evidence/hero-slash/combat_hud_capture.png"],
  "checks": [
    { "kind": "sprite", "target": "...", "status": "PASS|WARN|FAIL", "metrics": {}, "issues": [] }
  ],
  "workshop_tools": { "pillow": false, "imagemagick": false, "ffmpeg": true, "blender": false }
}
```

1. **`sprite` (Hybrid Fast-Path + Pure-Python PNG Decoder, Anti-Drift, Scale & Mixel Detector)**:
   - Uses C-accelerated `PIL.Image` automatically when `Pillow` is installed (`~6ms`/1080p) with a bit-identical pure-stdlib `struct` + `zlib` fallback (`1, 2, 4, 8, 16`-bit PNGs across color types `0, 2, 3 PLTE+tRNS, 4, 6` and all 5 scanline filters `None, Sub, Up, Average, Paeth`, warning cleanly on `Adam7` `interlace == 1`). Precomputes a 256-entry `sRGB -> Linear` lookup table + `5-5-5` quantized RGB -> CIE Lab memo cache (`<= 32,768` buckets, zero per-pixel `math.pow` stalls!).
   - Checks:
     - Grid divisibility against `--cols`/`--rows` or `--cell WxH` (`style-bible.yaml` `sprites_2d.cell_px`).
     - **3-Band Regional Color-Histogram Drift**: Splits each frame's opaque AABB into **Top 33% (head/hair)**, **Mid 33% (torso)**, and **Bottom 33% (legs)**, computes `4x4x4` RGB histograms per band, and measures L1 distance vs Frame 0 (or `--anchor <png>`). Drift `> max_band_color_drift` (`0.28`) **FAILS** naming the exact frame + band.
     - **Opaque Height & Mass Stability**: Checks frame-to-frame opaque height and pixel-mass drift against `max_scale_drift_pct` (`18%`, bypassed with `--allow-burst` on VFX explosions) — catches AI walk cycles shrinking mid-sheet.
     - **Foot-Pivot Stability**: Checks bottom-opaque-row Y and centroid X variance against `max_pivot_jitter_px` (`3 px`).
     - **`render_mode` Edge & Mixel Check**: In `pixel_art` mode, flags blurry semi-transparent anti-aliasing (`1 <= a <= 254` exceeding `2%` of edge pixels) and inconsistent fat-pixel texel runs ("mixels"); in `hd_hand_painted` / `vector_clean`, flags bright unpremultiplied white halos (`0 < a < 180` with `r,g,b > 220`).
     - **Perceptual Palette Adherence**: Uses the precomputed sRGB -> XYZ (D65) -> CIE Lab `5-5-5` cache to measure % of opaque pixels within true perceptual $\Delta E_{76} \le \text{max\_delta\_e}$ (`28`) of `style-bible.yaml` palette hexes.
2. **`value` (Rule-of-Thirds Grayscale Squint & Clear-Color Void Detector)**:
   - Linearizes sRGB via the 256-entry LUT before applying true **BT.709 linear luminance** $Y_{\text{lin}} = 0.2126 R_{\text{lin}} + 0.7152 G_{\text{lin}} + 0.0722 B_{\text{lin}}$ and perceptual lightness $L^*/100$ (with bounded 2x2/4x4 scanline sampling in pure-stdlib fallback mode on `> 1280x720` captures so 15 multi-aspect 1080p/1440p screenshots complete in `< 500ms` total instead of `67s` Paeth loops!). Requires viewport dimensions `>= 320x180`.
   - Checks:
     - **Engine Default Clear-Color / Void Trap**: **HARD FAILS** if `>= 88%` of pixels share a single flat RGB value or match unconfigured engine clear colors (Godot `#4D4D4D`, Unity `#314D79`).
     - **Bloom / Highlight Clipping**: % of pixels with sRGB channel/luma $\ge 250/255$ (`FAIL` if `> max_clipped_highlight_pct`, default `5%`).
     - **Mood-Aware Crushed Shadows**: % of pixels with sRGB luma $\le 12/255$ (`WARN` above `max_crushed_shadow_pct` default `35%`; respects `lighting.dark_mood: true` allowing up to `70%` low-key horror/dungeon canvas when focal contrast passes).
     - **3x3 Rule-of-Thirds Focal Separation**: Evaluates all 9 Rule-of-Thirds zones + `P95 - P50` perceptual lightness contrast so asymmetric left/right menus and platformer layouts pass cleanly whenever at least one focal zone achieves `>= min_fg_bg_luma_delta` (`0.14`) separation over background median lightness.
3. **`gltf` (Column-Major Hierarchy-Aware `.glb` / `.gltf` 2.0 Inspector)**:
   - Parses `.glb` magic (`glTF` v2) + JSON + BIN chunks (or `.gltf`).
   - Checks:
     - **Column-Major Scene-Hierarchy World Transform & Meter-Scale Bounds**: Composes glTF 2.0 **16-float column-major `matrix`** (`translation = (m[12], m[13], m[14])`) and `translation + rotation (x,y,z,w quat) + scale` (`M_world = M_parent @ M_local`) from scene roots (or rootless nodes if `scenes` is empty) down to mesh primitives, transforming `POSITION.min`/`max` 8 AABB corners into world space while ignoring non-mesh camera/light/empty leaf nodes. Gracefully reads `POSITION.min`/`max` and primitive metadata when `KHR_draco_mesh_compression` / `EXT_meshopt_compression` is present without crashing. Flags non-uniform/unapplied node scales, buried/floating world `min_y` (`|world_min_y| > 0.05` when `pivot_rule == "bottom_center"`), and **100x FBX cm/m unit mismatches** outside `unit_height_range_m` (`hero: 0.4–4.5m`, `prop: 0.05–15.0m`).
     - **Budgets & Attributes**: Checks triangle count (`hero_max_tris`/`prop_max_tris`/`env_chunk_max_tris`), mandatory `NORMAL` + `TEXCOORD_0`, `max_materials_per_mesh` (prevents 40-submesh draw-call soup), `max_skin_joints` (`<= 128`, plus `JOINTS_0`/`WEIGHTS_0` when `skins` exist), and **embedded/referenced texture dimensions** (reads PNG `IHDR` / JPEG `SOF` / WebP `VP8X` / `KTX 20` headers from `bufferViews` against `max_texture_px` so hidden 4K PNG VRAM bombs on props fail immediately).
4. **`audio` (C-Speed `array` RIFF PCM + `IEEE_FLOAT` WAV + `.ogg` Analyzer)**:
   - **`.wav` files**: Parses RIFF `fmt ` + `data` chunks via `struct` + C-accelerated stdlib `array` (`array('B'|'h'|'i'|'f')` + chunked 3-byte sign-extension for 24-bit PCM, scanning 3-minute `48 kHz` stereo tracks in `< 25ms`!) supporting BOTH `WAVE_FORMAT_PCM (1)` (`8/16/24/32`-bit int) AND `WAVE_FORMAT_IEEE_FLOAT (3)` (`32`-bit float — which crashes Python's stdlib `wave` module!):
     - Peak dBFS (`FAIL` if `>= -0.3 dBFS`), RMS loudness (`< -45 dBFS` silent or `> -5 dBFS` crushed), DC offset (`|mean| > 0.02`), sample-rate consistency against `audio.sample_rate_hz`, leading silence (`> max_leading_silence_ms` `25ms` on one-shot SFX), and `--loop` wrap-boundary step jump (`> 0.15` full-scale).
   - **`.ogg` files**: Pure-stdlib validates `OggS` magic + Vorbis/Opus ID header + non-zero payload (`ogg_container_verified`); runs `ffprobe`/`ffmpeg` peak/LUFS measurement when available without deadlocking `.ogg`-only builds.
5. **`font` (Binary Header + Context-Scoped Banned-Default Scanner)**:
   - Validates `.ttf` (`\x00\x01\x00\x00`/`true`), `.otf` (`OTTO`), and `.woff2` (`wOF2`) headers under font directories, and scans UI code/themes/scenes for banned defaults **strictly inside font-assignment contexts** (see Section 3.6A — never substring-matching identifiers like `Interaction`).
6. **`shader` (`NaN`-Safe & Color-Space Static Shader Validator)**:
   - Scans `.gdshader`, `.shader`, `.hlsl`, `.usf`, `.ush`, `.wgsl`, `.glsl` (aligned 1:1 with `core/rules/shader-code.md`) for balanced braces, `shader_type` in `.gdshader` (`.ush` include headers exempt from standalone entry-point checks), texture sampling inside `for`/`while` hot loops, **unguarded `pow(x, y)`** where `x` lacks `clamp`/`saturate`/`max`/`abs` (`NaN` bloom hazard), missing `: source_color` on color uniforms in `.gdshader`, and PSO warmup notes on multi-pass shaders.
7. **`all` (Aggregated Project Media Check & Deterministic Auto-Classification)**:
   - Discovers assets under `assets/`, `Assets/`, `Content/`, `production/qa/evidence/`, and `code_root`, records valid `evidence_pngs` and viewport-qualified `viewport_pngs` (`>= 320x180`, non-`_contact`/`_turntable`, passed `value`), writes `.ags/state/media-receipt.json` (`scope: "project"`), and returns `NOT_ASSESSED` if zero media files exist:
     - **PNG Classification**: Skips `design/art/anchors/**` and `design/assets/raw/**`; checks PNG header/dimensions + companion Godot `.import` (`srgb=1`) / Unity `.meta` (`sRGBTexture: 1`) **Linear/Non-Color compliance** on PBR data maps (`*_normal`, `*_nrm`, `*_roughness`, `*_metallic`, `*_orm`, `*_ao`, `*_height`, `*_mask`, skipping `sprite`/`value` on data maps); checks 4-quadrant silhouette occupancy (`>= 5%` non-background per view) on `*_turntable.png`; routes `production/qa/evidence/**` & `*_screenshot*`/`*_capture*`/`*_viewport*` (excluding `*_contact`/`*_turntable`) to `value` (populating `viewport_pngs`); routes `spr_*`/`sheet_*`/`*_sheet*`/`*_strip*`/`*_anim*` and multi-cell `**/sprites/**` sheets to `sprite`; checks decode + bright-halo integrity on remaining PNGs (`*_emissive` exempt from bright-halo).
     - **GLB/GLTF & Audio Classification**: Routes `char_`/`hero_`/`enemy_`/`boss_`/`npc_` -> `hero`, `env_`/`lvl_`/`terrain_`/`tile_` -> `env`, else `prop` (skipping `design/assets/raw/**`); routes `bgm_`/`mus_`/`amb_`/`*_loop*` -> `--loop` mode, other `.wav` -> one-shot SFX, `.ogg` -> container + optional `ffmpeg` probe.

#### C. `ags/media_workshop.py` — Hybrid Tier-A (Zero-Dep) + Tier-B (Auto-Detected Local Tools)
- **Tool Probe (`detect_workshop_tools()`)**: Checks `PIL`, `magick`/`convert`, `ffmpeg`, `blender`, plus optional `BLENDER_MCP_URL` hint.
- **Tier A — Always-Available Pure-Python Operations (`0` External Deps)**:
  1. **`synth-sfx`**: Procedural WAV generator (`48000 Hz` default matching `style-bible.yaml`, 16-bit mono PCM) with **14 presets** (`ui_hover`, `ui_confirm`, `ui_back`, `ui_deny`, `hit_light`, `hit_heavy`, `parry_clang`, `jump`, `land`, `footstep`, `laser`, `explosion`, `pickup`, `whoosh`), `--variations N` emitting 4-segment studio names (`sfx_ui_hover_01.wav`), `< 5ms` onset, `5ms` tail fade, and automatic `check_audio_wav()` verification.
  2. **`svg-icon`**: Palette-locked SVG generator (`reticle`, `heart`, `shield`, `sword`, `coin`, `panel-9slice`, `badge`) reading hexes from `design/art/style-bible.yaml`.
  3. **`contact-sheet`**: Pure-Python PNG RGBA compositor (`zlib` + `struct`) stitching frames/strips onto a dark neutral inspection grid (`production/qa/evidence/<name>_contact.png`) for `visual-critic`.
- **Tier B — Auto-Detected Heavy Post-Processing (Honest `TOOL_MISSING` When Absent)**:
  1. **`clean-sprite` (`pillow` or `imagemagick`)**: Corner flood-fill background removal, premultiplied/dark-matte 1px fringe cleanup, CIE Lab palette quantization (`pixel_art` nearest-neighbor vs `hd_hand_painted` clean alpha), uniform bottom-center pivot grid packing with `>= 2px` transparent cell gutter + 1px edge extrusion.
  2. **`master-audio` (`ffmpeg`)**: Duration/kind-aware mastering — `< 1.5s` (`--kind sfx`) applies Peak normalization (`-3.0`/`-6.0 dBFS`) + `60 Hz` HPF + silence trim + `5ms` tail fade; `>= 1.5s` (`music`/`vo`/`ambience`) applies EBU R128 `loudnorm` (`-16`/`-22 LUFS`, `-1.0 dBTP`) + seamless `--loop-fade-ms` crossfade + `48000 Hz` `.ogg` export.
  3. **`clean-3d` (`blender` headless CLI, 3.6 LTS & 4.x LTS safe)**: Archives untouched original to `design/assets/raw/<name>_raw.<ext>` (never inside runtime `assets/`), branches static-mesh vs skinned-armature cleanup (`DECIMATE` with `delimit={'UV', 'MATERIAL', 'SEAM'}` preserving baked `TEXCOORD_0` islands whenever `baseColorTexture` exists, generating lightmap `TEXCOORD_1`, `bpy.app.version >= (4, 1, 0)` `shade_smooth_by_angle` vs `3.6` `use_auto_smooth`, version-probed glTF export kwargs, tangents, world `min_y = 0` snap, optional `_lod1`/`_lod2` `.glb`), and renders a 4-angle + top orthographic turntable PNG to `production/qa/evidence/<name>_turntable.png`.

---

### 3.6 Context-Aware Anti-Laziness Hooks, Anti-Forgery `story_gate` & MCP

#### A. Zero-False-Positive Creativity Check & Multi-Engine Hook Coverage (`ags/studio_checks.py` + `ags/hooks.py` + `ags/adapters/`)
- **Expand `_VALIDATED_EDIT_EXTS`, Single-File Validator Dispatch & Harness Hook Matchers (`ags/hooks.py` + `ags/checks.py` + `ags/validators.py` + `ags/adapters/` + `ags/build.py`)**: Add `.cpp`, `.ts`, `.tsx`, `.js`, `.css`, `.uss`, `.uxml`, `.gml`, `.usf`, `.ush`, `.wgsl`, `.glsl`, `.unity`, and `.prefab` to `_VALIDATED_EDIT_EXTS`, widen `hook_pre_edit`'s fallback `candidate_text = proposed_text` branch (`ags/hooks.py:981`) to all non-JSON/YAML/TOML code/shader/UI extensions, **and wire `validate_file_content` / `validate_single_engine_file` (`ags/checks.py:1985`, `ags/validators.py:863-916`)** to invoke `ags.media` single-shader validation on `(.gdshader, .shader, .hlsl, .usf, .ush, .wgsl, .glsl)` plus `ags.studio_checks` single-file creativity scanning across all code/UI/scene extensions (preventing silent `([], [])` fallthrough on newly added extensions). Update `PreToolUse`/`PostToolUse` `matcher` patterns in `ags/adapters/antigravity.py` + `ags/build.py` (`hooks.json`: add `call_mcp_tool|mcp_call_tool` and `mcp_.*run_checks` on `PreToolUse`), `ags/adapters/claude.py` (`mcp__.*(?:apply_edits|run_checks)`), and `ags/adapters/codex.py` (`mcp.*(?:apply_edits|run_checks)`) so MCP batch shell/edit tools cannot bypass hooks, while `ags/adapters/antigravity.py` `_AGS_RULES_MD` adds `VC-*`, `LF-*`, `LD-*`, `AU-*`, `UX-*` to read-only gate prefixes alongside v4 header strings across `ags/adapters/*.py` and `ags/bridge.py`.
- New check subcommand **`python .ags/cli.py check creativity [root]`** (and `ags_check(subcommand="creativity")` in MCP) scans `code_root` with **strict context-aware rules** so legitimate shaders/UI/identifiers NEVER false-positive:
  1. **Visible Gameplay Placeholder Primitives (Post-Process & Collider Safe)**:
     - Flags `PlaceholderTexture2D`, `PlaceholderMesh`, `WorldGridMaterial`, `Default-Material`, `/Engine/BasicShapes/` on visible mesh components, `GameObject.CreatePrimitive(PrimitiveType.` without custom material assignment, and untextured `BoxMesh`/`SphereMesh`/`CapsuleMesh`/`BoxGeometry` on visible actor meshes.
     - **Stateful `.tscn` `ColorRect` Post-Process & Fade Exemption**: Tracks `[node name=... type=... parent=...]` section state in Godot `.tscn` files (resolving `parent="."` and ancestor paths to the root/ancestor node type) so `ColorRect` is flagged ONLY when instantiated/attached under gameplay actor/world nodes (`CharacterBody2D`, `RigidBody2D`, `Area2D`, `StaticBody2D`, `Node2D` outside `ui`/`hud`/`postprocess`/`transition`) WITHOUT a `ShaderMaterial`! Fullscreen `CanvasLayer`/`Control` post-process `ColorRect` shaders and UI modal dimmers pass 100% cleanly. Invisible collision shapes/triggers (`visible = false`, `BoxShape3D`, `BoxCollider`, `UBoxComponent`) are never flagged.
  2. **Property-Scoped Banned Default Fonts (Zero `"Inter"` -> `"Interaction"` False Positives)**:
     - Matches banned default font names (`Arial`, `Roboto` incl. `Engine/Content/Slate/Fonts/Roboto`, `Inter`, `Space Grotesk`, `Plus Jakarta Sans`, `DM Sans`, `Poppins`, `Helvetica`, `Segoe UI`, `Liberation Sans`, `LegacyRuntime.ttf`, `FiraSans`, `Comic Sans`) **ONLY inside explicit font-assignment contexts** (`font-family:`, `font_names`, `SystemFont`, `CreateDynamicFontFromOSFont`, `Resources.GetBuiltinResource<Font>`, `.ttf`/`.otf` font paths, or exact quoted `"Inter"` assigned to a `*font*` key/setter) — NEVER matching bare code identifiers (`Interface`, `Interaction`, `Interpolate`, `Internal`).
  3. **Hitstop `time_scale = 0` Infinite-Deadlock Guard & Gamepad Focus Check**:
     - Flags `Engine.time_scale = 0` / `Time.timeScale = 0` when paired in the same function/coroutine with a scaled timer (`create_timer(` lacking `true` `process_always`/`ignore_time_scale`, or Unity `new WaitForSeconds(` instead of `WaitForSecondsRealtime`) — catching infinite game-freeze hitstop bugs pre-commit!
     - Warns on main/pause menu scripts lacking an initial gamepad focus call (`grab_focus`, `firstSelectedGameObject`, `SetSelectedGameObject`, `GetDesiredFocusTarget`) when desktop/console/Steam Deck targets are active.
- **Unified Exemption Guarantees (`check creativity`, `hook_pre_edit`, `hook_pre_command`)**:
  - Automatically skips `prototypes/**`, `tests/**`, `Assets/Tests/**`, `Source/*/Tests/**`, `addons/ags_bridge/**`.
  - Skips lines (or immediately preceding comment lines) carrying `ags-allow-placeholder: <real reason >= 4 chars>` (rejecting `<reason>` / `todo` / `placeholder`).
  - Exempt when `project.stage` is unset/`None`, OR in `creative.allow_placeholders_in_stages` (`concept`, `systems-design`, `technical-setup`, `pre-production`), OR `modes.rigor == "minimal"` (`jam`).
  - **Active Production (`production`, `polish`, `release`)**: `modes.rigor == "standard"` (`indie`) -> non-blocking `CREATIVITY_ADVISORY` (`WARN`); `modes.rigor == "full"` (`studio`) -> blocking `CREATIVITY_BLOCKER` (exit `1` / hook `deny`).

#### B. Anti-Forgery Dual-Receipt `hook_story_gate` (`ags/hooks.py`)
- Updates `_STATUS_COMPLETE_RE`, `_STATUS_IN_PROGRESS_RE`, and `_STORY_SHELL_COMPLETE_RE` (`ags/hooks.py:89-96, 118-121`) to match backticked and bold Markdown values (`(?:`|\*\*)?Complete(?:`|\*\*)?` and `` (?:`|\*\*)?In Progress(?:`|\*\*)? ``, matching `core/templates/story.md:5-7` so backticked `` - **Status**: `Complete` `` never bypasses `story_gate` and `` - **Status**: `In Progress` `` never false-blocks `rigor=full` `code_root` edits), and extracts story metadata (`Type:` falling back to `Story Type:`, and `Handoff Class:`, stripping surrounding backticks/asterisks/brackets) when transitioning a story to `Status: Complete` (if the `Status: Complete` edit attempts to downgrade `Type:` or `Handoff Class:` from `disk_text` in the same call without returning to `In Progress`, `hook_story_gate` enforces the stricter of `(disk_text, effective_text)` so an agent cannot flip `Type: UI` -> `Type: Config/Data` while closing):
  - **100% Deterministic 4-Branch Story Taxonomy & Evidence Matrix** (when `creative.strict_visual_gate` resolves active per Section 3.1A):
    1. **Gameplay Visual / UI / Player-Facing Stories (`Type: Visual/Feel | UI` under any `Handoff Class`, OR `Handoff Class: Player-facing` under any `Type`)**:
       - Requires fresh `receipt.json` + fresh `.ags/state/media-receipt.json` (`"scope": "project"`, matching two-speed `media_hash` with zero concurrent edits in `_batch_mutates_media_hash` — which, unlike `_batch_mutates_tree_hash`'s `"production/"` exclusion at `ags/hooks.py:1042`, explicitly **includes** `production/qa/evidence/**`, `design/art/style-bible.yaml`, `design/art/anchors/**`, and all media/shader/font paths — and `verdict in ("PASS", "WARN")`).
       - **Real Viewport Screenshot Proof (No `_contact.png` Squint-Bypass or `1x1` PNG Spoof)**: Requires `>= 1` **viewport/UI screenshot** (`>= 320x180` IHDR px, valid PNG signature, NOT suffixed `_contact.png`/`_turntable.png`, and recorded in `media-receipt.json` `viewport_pngs` having passed `value` squint/void/bloom checks) on disk under `production/qa/evidence/<story-slug>/` (or explicitly cited `production/qa/evidence/**/*.png`).
       - **Hash-Anchored Gate Citation**: `## Test Evidence` or `## Completion Notes` cites `VC-VISUAL-QA` or `LF-LOOKDEV-JUICE` (plus `AU-SOUND-BIBLE` if `Type: Audio` with `Player-facing`) **AND** includes the current `media_hash[:8]` prefix from `media-receipt.json`.
    2. **Standalone Asset-Import Stories (`Type: Asset` with `Handoff Class: Technical | Mixed`)**:
       - Requires fresh `receipt.json` + fresh `.ags/state/media-receipt.json` (`"scope": "project"`, matching `media_hash` + zero `_batch_mutates_media_hash` edits, `verdict in ("PASS", "WARN")`).
       - Satisfies visual evidence via `>= 1` `*_contact.png` or `*_turntable.png` (or valid asset sheet PNG `>= 128x128`) recorded in `media-receipt.json` `evidence_pngs` on disk under `production/qa/evidence/<story-slug>/` (or explicitly cited `production/qa/evidence/**/*.png`) — no live gameplay `viewport_pngs` required.
       - Requires `VC-VISUAL-QA` citation **AND** current `media_hash[:8]` prefix in `## Test Evidence` or `## Completion Notes`.
    3. **Standalone Audio / DSP Stories (`Type: Audio` with `Handoff Class: Technical | Mixed`)**:
       - Requires fresh `receipt.json` + fresh `.ags/state/media-receipt.json` (`"scope": "project"`, matching `media_hash` + zero `_batch_mutates_media_hash` edits, `verdict in ("PASS", "WARN")`).
       - Requires `AU-SOUND-BIBLE` citation **AND** current `media_hash[:8]` prefix in `## Test Evidence` or `## Completion Notes` (no PNG screenshot required).
    4. **Non-Creative Technical / Mixed Stories (`Type: Logic | Integration | Config/Data` with `Handoff Class: Technical | Mixed`, or legacy stories with omitted `Type` and non-`Player-facing` `Handoff Class`)**:
       - Requires `receipt.json` alone (100% backward-compatible with v1/v2/v3 engineering stories).
  - **`verdict == "FAIL"` Non-Waivable Invariant & Isolated `WAIVED_VISUAL` Scope**: `media-receipt.json` `verdict == "FAIL"` is **ALWAYS HARD-BLOCKED and NEVER waivable by text!** Keep `_WAIVED_VISUAL_RE` (`WAIVED_VISUAL: <non-placeholder reason>`) strictly separate from `_NOT_VERIFIED_RATIONALE_RE` (`ags/hooks.py:97, 1141`): `WAIVED_VISUAL` applies **ONLY** after `receipt.json` (`PASS` + fresh `tree_hash`) has already passed (never waiving a missing, stale, or failing `receipt.json`!), and waives only missing multimodal gate/screenshot evidence (e.g., headless CI without display) or absent/`NOT_ASSESSED` `media-receipt.json` when zero media files exist.
  - **Dual-Channel (`hook_pre_edit` + `hook_pre_command`) Receipt & `.ags/state` Tamper Protection**:
    - **`hook_pre_edit` & `evaluate_hook` Direct File-Tool Block (`ags/hooks.py`)**: `evaluate_hook` routes `write_file`, `edit_file`, `apply_patch`, `apply_edits`, `replace_file_content`, `multi_replace_file_content`, `write`, `edit`, and `multiedit` to `hook_pre_edit` (while unwrapped read-only `mcp_*` query tools such as `batch_search`/`ags_media_check` no-op cleanly instead of misrouting bare `path` args as edits). Resolve relative paths against `tool_input.get("cwd")` across **all 3** `_extract_edits` branches (`_parse_apply_patch`, `mcp_edits`, and single-file `path_val`), canonicalize `rel` in `_rel_path_for_root` (`ags/hooks.py:702-720`) via `(root_res / norm).resolve()` / `posixpath.normpath` (eliminating `production/../.ags/state/...` and `.ags//state/...` traversal even when target files already exist), and **HARD-BLOCK** any edit/write/patch/move/delete (`_DELETED_FILE_SENTINEL` included, checked BEFORE the delete/extension early-`continue` guards) where `rel.lower() == ".ags/state"` or `rel.lower().startswith(".ags/state/")` (blocking Windows/macOS `.AGS/State/...` case variants too). Extend `_extract_command` (`ags/hooks.py:206`) to extract both inline `tool_input.get("verify")` (`apply_edits`) and batch `tool_input.get("commands")` (`mcp_*run_checks`, prepending `cd <cwd> &&` when `cwd` is set), and whenever a payload carries both edits and shell commands, evaluate BOTH `hook_pre_edit` and `hook_pre_command` and block if either blocks.
    - **`hook_pre_command` Default-Deny Cross-Platform Shell Guard**: Normalize backslashes (`\` -> `/`) before tamper evaluation so Windows `.ags\state\...` paths never slip past, replace v3's unanchored `_RECEIPT_TAMPER_RE` (`\.ags/state/(?:receipt\.json)?`, which unintentionally blocked explicit collaborative `hotfix.lock`/`string-freeze.sha256` shell commands) with a strict directory-level `.ags/state` wipe/move guard (`rm -r`, `rmdir`, `Remove-Item`, `mv`, `Move-Item` targeting `.ags/state` itself), block shell mutation of `session-rules-seen.json`, and enforce **read-only-viewer allowlist inversion** on **`(?:media-|sim-|perf-)?receipt\.json`** (covering `receipt.json`, `media-receipt.json`, `sim-receipt.json`, and `ags/bridge.py`'s `perf-receipt.json`): ANY shell command referencing any of those 4 receipt filenames (even after `cd .ags/state && ...` or `[IO.File]::WriteAllText(...)`) is **BLOCKED** UNLESS every segment referencing it is strictly a read-only inspection (`cat`, `type`, `Get-Content`, `gc`, `Select-String`, `head`, `tail`, `less`, `more`, `jq`, `Test-Path`, `ls`, `dir`, `Get-Item`, `stat`) with zero redirects, mutation cmdlets, or `-c`/`-e`/script interpreters.

#### C. MCP Server & Doctor Upgrades (`ags/mcp.py`, `ags/doctor.py`)
- **`ags/mcp.py` (`6 -> 8` tools; `ags_check` stays strictly read-only)**:
  - `ags_media_check`: `{ kind: "sprite|value|gltf|audio|font|shader|all", target?, anchor?, cols?, rows?, category?, loop?, write_receipt?, root? }` — **`write_receipt` is honored ONLY when `kind == "all"`** (single-target calls force `write_receipt=False` so agents cannot spoof `.ags/state/media-receipt.json` via MCP).
  - `ags_media_process`: `{ operation: "tools|synth-sfx|svg-icon|contact-sheet|clean-sprite|master-audio|clean-3d", params?, root? }`
  - Expand `ags_check` enum with `"creativity"` ONLY (`10 -> 11` read-only checks; `migrate-v1/v2/v3` stay CLI-only).
- **`ags/doctor.py`**:
  - Add `"creative_workshop"` check reporting `style_bible_found`, `media_receipt_status`, `.ags/cli.py` compressed bundle byte size (`< 240 KB`), and `workshop_tools` (`pillow`, `imagemagick`, `ffmpeg`, `blender`). Missing optional Tier-B tools emit `INFO`/`WARN`, never `FAIL`, preserving `doctor.ok == True` in zero-dep environments.

---

## 4. Parallel Execution Wave Architecture (Designed for `/boost`)

Every wave owns **strictly disjoint file paths** after Wave 1 lands runtime modules & schema enums, enabling parallel multi-agent execution with zero merge conflicts:

```mermaid
flowchart TD
    W1["Wave 1: Runtime Kernel v4 (ags/**/*.py, pyproject.toml, runtime unit tests)<br/>__init__/pyproject 4.0.0, config schema v3 + strict_visual_gate & testing.strict.{asset,audio} loop,<br/>ags/media.py (<=650L, LUT/PIL/array, .usf/.ush), ags/media_workshop.py (<=450L, Blender 4.x/UV-delimit),<br/>studio_checks creativity+migrate-v3+LFS+Unreal Content/ (.uasset/.umap + _UNREAL_ASSET_NAME_RE),<br/>checks/validators single-file shader+creativity dispatch, hooks backticked Status + resolved .ags/state block + 4-branch story_gate + perf-receipt/run_checks tamper,<br/>adapters (zlib+base85 cli.py <240KB, 13 core_names, binary/LFS gitattributes, MCP matchers, gate prefixes),<br/>build.py (26 skills v4 metadata), mcp +2 tools, doctor, __main__,<br/>tests/{test_config,test_checks,test_hooks,test_sim_mcp_bridge}.py"]
    W2A["Wave 2A: New Creative Skills & Contracts<br/>core/skills/ags-vfx/** (SKILL.md + CONTRACT.md + 3 refs)<br/>core/skills/ags-world/** (SKILL.md + CONTRACT.md + 3 refs)"]
    W2B["Wave 2B: Upgraded Creative, Planning, QA & Delivery Skills + Templates<br/>core/skills/ags-art-ux/** (+CONTRACT, 3 refs, asset-audit.md:18 fix, visual-critic sync)<br/>core/skills/ags-audio/** (+synth/split-mastering/polyphony/priority ref)<br/>core/skills/{ags-plan,ags-qa,ags-dev,ags-verify,ags-arch-review,ags-team}/** (Asset|Audio taxonomy, visual-critic sign-off, media check)<br/>core/skills/{ags-new-game,ags-settings,ags-start}/** (schema_version: 3 + creative.* sync)<br/>core/templates/** (+4 creative templates, fix 6 guidance links, story.md/test-evidence/test-plan Asset|Audio, project.yaml)"]
    W2C["Wave 2C: Personas, Lenses, Gates, ags-gate, Rules & Catalog<br/>core/agents/core/{visual-critic,art-ux-director,tech-artist,qa-lead}.md,<br/>core/agents/lenses/** (+lighting-artist, +asset-pipeline-artist, 5 parent/gate syncs -> 38),<br/>core/gates/** (+3 gates -> 38, {ad-visual,ux-flow,ad-phase-gate,ql-story-ready}.md, INDEX.md incl. L185),<br/>core/skills/ags-gate/** (4-director panel -> visual-critic + v3),<br/>core/rules/** (+2 rules -> 22, shader-code.md wgsl/glsl, AGENTS.md v3), core/workflow-catalog.yaml"]
    W3["Wave 3: Cohesion, Adapter Integration, Red-Team Media Suite, Eval Catalog & Build<br/>tests/test_media.py (PNG/GLB/IEEE-WAV/OGG/TTF/Shader/Unreal/Hook/Tamper/MCP),<br/>tests/test_adapters.py (26 skills, 18/16 subagents, 56/54 roles, 22 rules, MCP matchers, <240KB cli.py),<br/>tests/test_cohesion.py (26 skills, 13 contracts, 13 core, 38 lenses, 38 gates, 22 rules, 0 stale naming),<br/>tests/eval/** (catalog.yaml + static/behavioral eval specs incl. art-director, audio-director, qa-lead, gate-check, create-stories -> 26 skills, 84 agents),<br/>python -m ags.build (skills/** + hooks.json + 3 plugin manifests) + README/CHANGELOG/MIGRATION/PARITY-LEDGER v4.0.0"]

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
1. **`tests/test_media.py` (Dedicated Creative QA, Workshop & Red-Team Anti-Bypass Suite)**:
   - *Sprite 2D*: Frame 0+1 red hair -> `PASS`; Frame 2 white hair -> `FAIL` (`frame 2`, `top` band); 35% mid-cycle height shrink -> `FAIL` (`max_scale_drift_pct`); `pixel_art` blurry semi-alpha edge -> `FAIL`; CIE Lab $\Delta E_{76}$ out-of-palette -> `WARN`/`FAIL`; 16-bit PNG & indexed `PLTE+tRNS` decode -> `PASS` without crash.
   - *Viewport Value Squint*: Asymmetric Rule-of-Thirds menu -> `PASS`; `dark_mood: true` gothic `#141622` scene with crisp focal contrast -> `PASS` (zero false positive); Unity `#314D79` & Godot `#4D4D4D` flat clear-color greybox -> `FAIL`; clipped bloom whiteout (`>=250`) -> `FAIL`.
   - *glTF / GLB 3D & Normal Data-Map*: Grounded mesh mixing parent 16-float column-major `matrix` (`m[12..14]` translation) + child TRS offsetting local `-0.5` to world `min_y = 0.0` -> `PASS`; 100x FBX cm/m `180m` tall hero -> `FAIL` (`unit_height_range_m`); embedded `4096x4096` PNG inside prop `.glb` -> `FAIL` (`max_texture_px`); missing `TEXCOORD_0` or tri-budget overflow -> `FAIL`; `*_normal.png` paired with Unity `.meta` `sRGBTexture: 1` or Godot `.import` `srgb=1` -> `FAIL`; empty 0%-silhouette `_turntable.png` -> `FAIL`.
   - *Audio WAV / OGG*: `16`-bit PCM & `32`-bit `IEEE_FLOAT` (`format=3`) `-14 dBFS` WAV -> `PASS` (zero `wave.Error` crash, `< 25ms` via stdlib `array`); `0 dBFS` clipped wave -> `FAIL`; `80ms` leading silence on SFX -> `FAIL`; `--loop` boundary step jump -> `FAIL`; valid `OggS` Vorbis/Opus header -> `PASS`.
   - *Shader, Font, Unreal Naming & Multi-Engine Exts*: `.gdshader`/`.usf`/`.ush`/`.wgsl` missing `: source_color` or unguarded `pow(1.0 - dot(N,V), 3.0)` -> `WARN`/`FAIL`; Unreal `Content/Meshes/SM_Prop_Crate_01.glb`, `Content/Textures/T_Hero_D.png`, `Content/UI/WBP_MainMenu.uasset` -> `PASS` with `media_checked == 3` in `run_check_assets()` (while `Content/UI/BadWidget.uasset` in Unreal and `assets/BadHero.png` in Godot emit `ASSET_NAMING`); Web `.ts`/`.css` `BoxGeometry` + `font-family: Inter` & Unreal `.cpp`/`.usf` `/Engine/BasicShapes/Cube` caught via expanded `_VALIDATED_EDIT_EXTS`; `"Inter"` inside `InteractionController.cs` -> `PASS` (zero substring false positive); `creative.strict_visual_gate: invalid` flagged by `ENUMS` and `testing.strict.asset: true` / `testing.strict.audio: true` resolved in `resolve_config()["testing_strict"]`.
   - *Workshop & Fast Hash*: `synth-sfx` emits valid `sfx_ui_hover_01..03.wav` passing both `check_audio_wav()` and `run_check_assets()`; `contact-sheet` & `svg-icon` emit valid PNG/SVG; `clean-3d` embedded `bpy` worker asserts `delimit={'UV', 'MATERIAL', 'SEAM'}` and `bpy.app.version >= (4, 1, 0)` branch; missing Tier-B binaries return `TOOL_MISSING`; `> 4 MB` synthetic binary hashes in `< 10ms` via windowed `media_hash`.
   - *Hooks, Tamper & Anti-Forgery*: Stateful `.tscn` `[node]` `ColorRect` with `ShaderMaterial` under `CanvasLayer` -> `PASS`, raw `ColorRect` child of `CharacterBody2D` in `studio` production -> `BLOCKED`; `Engine.time_scale = 0.0` + scaled `create_timer(0.05)` -> flagged; direct file-tool (`write_file`, `edit_file`, `apply_patch` Add/Update/Delete, `apply_edits` incl. relative `cwd=".ags/state"` and inline `verify="..."`, `call_mcp_tool` wrapping `apply_edits`, `replace_file_content`, plus traversal `production/../.ags/state/receipt.json` and mixed-case `.AGS/State/receipt.json`) targeting `.ags/state/{receipt,media-receipt,sim-receipt,perf-receipt}.json` -> `BLOCKED` in `hook_pre_edit` (while read-only `call_mcp_tool` `batch_search`/`ags_media_check` with `path=".ags/state/receipt.json"` -> `ALLOW`); `Get-Content .ags/state/media-receipt.json`, `cat .ags/state/perf-receipt.json`, and collaborative `rm .ags/state/hotfix.lock` -> `ALLOW`, while `Set-Content`, `cd .ags\state && echo {} > perf-receipt.json`, `mcp_agy-fast_fast_run_checks(commands=[...])` tamper, `[IO.File]::WriteAllText`, and `python -c` tamper -> `BLOCKED`; `Visual/Feel`/`UI`/`Player-facing` story (including backticked `` - **Status**: `Complete` `` / `` - **Type**: `Visual/Feel` ``) with ONLY `icon_contact.png` (or `< 320x180` dummy PNG) and zero `viewport_pngs` passing `value` squint, or attempting same-edit `Type: UI -> Logic` downgrade, or modifying `production/qa/evidence/shot.png` in the same `apply_edits` batch as `Status: Complete`, or using `WAIVED_VISUAL: headless CI` when `receipt.json` is missing/stale, or missing `media_hash[:8]` -> `BLOCKED`; backticked `` - **Status**: `In Progress` `` unlocks `rigor=full` `code_root` edits cleanly; `Type: Asset` + `Handoff Class: Technical` with valid `hero_turntable.png` in `evidence_pngs` + `VC-VISUAL-QA` + `media_hash[:8]` -> `ALLOW`; `Type: Audio` + `Handoff Class: Technical` with `media-receipt.json` + `AU-SOUND-BIBLE` + `media_hash[:8]` -> `ALLOW`; MCP `ags_media_check(kind="sprite", write_receipt=True)` does NOT overwrite `.ags/state/media-receipt.json`.
2. **Updated `tests/test_cohesion.py`, `tests/test_adapters.py`, `tests/test_sim_mcp_bridge.py` & `tests/eval/catalog.yaml`**:
   - Assert exact counts across `test_cohesion.py`, `test_adapters.py`, and `test_sim_mcp_bridge.py`: `26` skills, `13` contracts, `13` core roles (`6` read-only incl. `visual-critic`, `7` workspace-write -> `18` Tier-1 / `16` Tier-2 subagents, `56` / `54` mounted `.ags/roles/*.md`), `38` lenses, `38` gates, `22` rules, `46` templates (`0` orphans, `0` `^schema_version: 1` leaks), `8` MCP tools (`v4.0.0`), updated MCP/hook `matcher` strings, and `84` total agents in `tests/eval/catalog.yaml` with `COMPLIANT` static eval specs.
   - Assert module & bundle caps: `ags/media.py <= 650` lines, `ags/media_workshop.py <= 450` lines, `zlib+base85`-bundled `.ags/cli.py < 240 KB` (with offline `ags sync` round-trip verified).
   - Add `ags-v4`, `ags-allow-placeholder`, `ags-studio` to `allowed_non_skill_ags` in `test_cohesion.py`, enforce zero broken `.ags/templates/guidance/` links and zero stale `[category]_[name]_[variant]_[size]` strings across `core/`, sync existing `tests/eval/**` specs (`art-director.md`, `audio-director.md`, `qa-lead.md`, `gate-check.md`, `create-stories.md`) to `visual-critic`, `AU-SOUND-BIBLE`, & `Asset | Audio`, and assert `AGENTS.md`/`ags-settings`/`ags-start`/`ags-new-game` reference `schema_version: 3`.
3. **Full Repo Checks**:
   - `python -B -m unittest discover -s tests -p "test_*.py"` -> 100% PASS.
   - `python -B -m ags.build --check` -> build in sync.
   - `python -B ags_cli.py doctor --json` -> `"ok": true`.
   - `python -B -m compileall -q ags tests ags_cli.py` -> exit `0`.

---

## 6. Designer Calls Made & Implementation Latitude

### Designer Calls Locked (Incl. 8 Builder Resolutions + 9-Discipline Red-Team Audit)
1. **Zero Self-Grading + Mechanical Anti-Forgery**: `visual-critic` (`read-only`) hosts `VC-VISUAL-QA`, `LF-LOOKDEV-JUICE`, `AD-VISUAL`, `UX-FLOW`, and `AD-PHASE-GATE`; `hook_story_gate` verifies the deterministic 4-branch story-type matrix + `media_hash[:8]` prefix in the gate citation, blocks `.ags/state/**` writes/deletes in `hook_pre_edit` (incl. `apply_edits` `cwd`/`verify`), enforces backslash-normalized default-deny shell tamper blocking across all 4 studio receipts (`receipt.json`, `media-receipt.json`, `sim-receipt.json`, `perf-receipt.json`), and locks single-file MCP `write_receipt=False`.
2. **Cohesion-Safe `style_bible_version: 1` & Inline YAML Grammar**: Avoids `test_cohesion.py:639`'s `^schema_version: 1` check and stays 100% compatible with `ags/config.py`'s pure-stdlib YAML parser (`key: [...]` same-line inline lists or `- item` sequences).
3. **Zero-False-Positive Creativity & Squint Checks**: Stateful `.tscn` `[node]` tracking allows `ColorRect` for post-process `ShaderMaterial` & UI fades; `"Inter"` scoped strictly to font properties across all 9 engine extensions (`_VALIDATED_EDIT_EXTS`); `dark_mood: true` + 3x3 Rule-of-Thirds focal salience protects Gothic/Horror & asymmetric UIs while auto-failing flat `#314D79`/`#4D4D4D` clear-color voids.
4. **Production-Grade 2D/3D/Shader/Audio/3Cs Realities**: Column-major `.glb` world transforms + 100x cm/m bounds + embedded texture px caps + Linear/Non-Color PBR data-map & `+Y/-Y` normal laws; Blender `3.6`/`4.x`-safe static-vs-skinned `clean-3d` branching (`design/assets/raw/` backups, `delimit={'UV','MATERIAL','SEAM'}` preserving `UV0`); C-speed stdlib `array` `32`-bit `IEEE_FLOAT` WAV parser + split `<1.5s` Peak/HPF vs `>=1.5s` `-16/-22 LUFS` mastering + polyphony/voice-stealing priority; `NaN`-safe `clamp` `pow` + `source_color` shaders + `<= 2.0 EV` auto-exposure clamp; Local Entity Hitstop + Cutscene Sandbox Contract.
5. **Fast `< 25ms` Two-Speed `media_hash` & `< 240 KB` `zlib+base85` Bundle Budget**: Windowed `size + 3x64KB` hashing on `> 4 MB` binaries prevents `PreToolUse` hook timeouts on multi-GB projects; `zlib.compress + base64.b85encode` in `bundle_standalone_cli()` shrinks `.ags/cli.py` from `420.4 KB` (v3 raw JSON) down to `~155 KB` (`< 240 KB` hard cap, `~15ms` decode) while preserving `dependencies = []` and offline `ags sync`.

### Left to the Builder (Implementation Latitude)
- Internal private helper split under `ags/` (e.g., `ags/media.py` + `ags/media_workshop.py`, provided line/bundle caps hold and `collect_ags_sources()` bundles cleanly).
- Exact DSP synthesis coefficients for the 14 `synth-sfx` presets, provided every preset emits `48000 Hz`, clip-free, `< 10ms`-onset, distinct WAVs with 4-segment studio filenames.
- Exact headless `bpy` script structure for `clean-3d`, provided raw inputs archive to `design/assets/raw/`, baked `TEXCOORD_0` and `Armature` rigs are never destroyed, and Blender errors exit non-zero cleanly.
