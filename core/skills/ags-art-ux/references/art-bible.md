# Art Bible Authoring & Retrofit (`ags-art-ux`)

Establishes visual identity (`design/art/art-bible.md`), gating downstream asset specs and technical rendering architecture.

## Phase 0: Context & Pattern-Search Retrofit Check

- **`docs.density`**: `terse` (bulleted constraints + references), `balanced` (paragraphs per visual choice), `thorough` (full prose, style explorations, references, rationale).
- **`workflow` & override**: `full` or `workflow_overrides.art_bible_strict: true` requires all 9 sections; `standard` requires sections 1-4 only if visual asset stories exist; `minimal` is optional.
- **Required concept read**: Read `design/gdd/game-concept.md` (fail and point to `ags-ideate brainstorm` if missing). Extract working title, core fantasy, elevator pitch, all pillars, Visual Identity Anchor, and target platform. Read `performance.*` and `engine.name` from `project.yaml` (else legacy `technical-preferences.md`).
- **Non-destructive Retrofit detection**: If `design/art/art-bible.md` exists, inspect WITHOUT reading the whole file:
  1. Pattern-search `^## ` with line numbers to measure section spans.
  2. Pattern-search `\[To be designed\]|\[TBD\]|\[To be written\]|^_?TODO` for placeholders.
  3. Classify each of the 9 sections (`Complete` / `Empty` / `Placeholder`); use a bounded line-range read on an individual section ONLY if ambiguous.
  4. Present the 9-row status table and confirm authoring **only** `Empty`/`Placeholder` sections without modifying existing content.

## Phase 1: Framing

Prompt with two tabs:
- **`Scope`**: `Full bible — all 9 sections` / `Visual identity core (sections 1–4 only)` / `Asset standards only (section 8)` / `Resume — fill in missing sections`. Mark `(Recommended)` directly from the resolved `workflow` / `art_bible_strict` rule (`full` or `art_bible_strict: true` -> Full bible; `standard` -> Sections 1-4 core; `minimal` -> note optional and offer 1-4 rather than defaulting to 9).
- **`References`**: Free-text prompt for reference games, films, or artists (no preset options).

## Phase 2: Visual Identity Foundation (Sections 1-4)

Every section draft comes from `art-ux-director` (lens: `art-director`), is approved one section at a time, and is written immediately to `design/art/art-bible.md` before starting the next section.

- **Section 1 — Visual Identity Statement**: Spawn `art-ux-director` (`art-director`) solo with concept, pillars, platform, references, and any Visual Identity Anchor (ask whether to build on/revise/restart existing anchor). Produce a one-line visual rule + 2-3 supporting principles with design tests anchored to pillars. Prompt `[A] Lock in` / `[B] Revise one-liner` / `[C] Revise principle` / `[D] Custom direction`, then write.
- **Sections 2-4 — Single Batched Delegation -> Sequential Approval**: Spawn `art-ux-director` (`art-director`) **once** with the locked Section 1 + pillars (applying the **Visual Composition, Color & Restraint Craft Standards** below) requesting three mutually consistent, separately labeled blocks:
  1. **Section 2 (Mood & Atmosphere)**: Emotional target, lighting character (temperature/contrast/time of day), 3-5 atmospheric descriptors, energy level, and concrete carrying element per major game state.
  2. **Section 3 (Shape Language)**: Character silhouette readability at thumbnail distance, environment geometry, UI shape grammar, hero vs supporting shape hierarchy tied to Section 1 & pillars.
  3. **Section 4 (Color System)**: Primary 5-7 color roles with world meaning, semantic color vocabulary, per-biome temperature shifts, UI vs world divergence, and colorblind-safe backup cues (shape/icon/sound).
  Present, approve, and write **Section 2** first, then **Section 3**, then **Section 4** (batching applies only to the delegation call, never the user review/write).

## Phase 3: Production Guides (Sections 5-8)

- **Sections 5-6 — Single Batched Delegation -> Sequential Approval**: Spawn `art-ux-director` (`art-director`) **once** with Sections 1-4 requiring character/environment legibility contrast and returning two separately labeled blocks:
  1. **Section 5 (Character Design Direction)**: Player visual archetype, silhouette/feature differentiation across enemies/NPCs/allies, pose/expression style, camera-distance LOD philosophy.
  2. **Section 6 (Environment Design Language)**: World architectural culture/history, texture philosophy (painted/PBR/stylized), prop density rules per area, environmental storytelling without text.
  Approve and write **Section 5**, then **Section 6**.
- **Section 7 — UI/HUD Visual Direction**: Spawn `art-ux-director` (`art-director`: diegetic vs screen-space HUD, typography, iconography, UI motion) and `art-ux-director` (`ux-designer`: interaction pattern alignment & readability/accessibility check) in **parallel**. Surface any conflict explicitly via user prompt — never resolve silently. Write approved section.
- **Section 8 — Asset Standards**: Spawn `art-ux-director` (`art-director`: formats, naming, texture res tiers, LODs, export prefs) and `tech-artist` (poly budgets, texture memory limits, material slots, importer constraints, `performance.*` budgets) in **parallel**. Surface and resolve ideal-vs-budget tradeoffs explicitly. Write approved section.

## Phase 4: Reference Direction (Section 9)

Spawn `art-ux-director` (`art-director`) with Sections 1-8 for 3-5 additive references: per source, name exact visual technique/palette/composition rule to borrow AND what to explicitly avoid. Approve and write.

## Phase 5 & Phase 6: Sign-Off (`AD-ART-BIBLE`) & Close

1. Apply `modes.review_mode`: skip with announcement in `solo`/`lean`; in `full`, spawn `art-ux-director` (`art-director`) reading `.ags/gates/ad-art-bible.md` (pass art bible path, pillars, visual identity anchor). Record header line:
   `> **Art Director Sign-Off (AD-ART-BIBLE)**: APPROVED [date] / CONCERNS (accepted) [date] / REVISED [date]`.
2. Check project state (`systems-index.md`, configured `engine.name`, `design/gdd/*.md`, `gdd-cross-review-*.md`) and build dynamic next-step prompt showing only uncompleted steps plus always `ags-architect` (`architecture`) and `Stop here`.

---

## Visual Composition, Color & Restraint Craft Standards (Mandatory for Sections 2–6)

Apply these studio-proven visual craft laws when drafting Sections 2–6 of `design/art/art-bible.md` and translating them into `design/art/style-bible.yaml`:

### 1. Grayscale Staging, Visual Weight & Negative Space (*Framed Ink* — Marcos Mateu-Mestre)
- **Lock Value Before Hue**: Every key frame, biome concept, and character sheet MUST read cleanly in **3–4 grayscale value steps** before a single color swatch is picked. If the black-and-white thumbnail fails to tell the eye where to look in `< 1s`, hue cannot rescue it.
- **Negative Space as Emotional Instrument**: Treat empty/quiet canvas as an active compositional force — **wide negative space** evokes solitude, awe, or vulnerability; **compressed negative space** (crowded edges, heavy foreground overhang) evokes dread, pressure, and claustrophobia.
- **Visual Weight Balance**: Distribute mass, luminance contrast, and directional lines intentionally; place heaviest visual weight on the narrative/gameplay subject rather than noisy skyboxes or floor textures.

### 2. Edge Control & Value Economy (Craig Mullins)
- **Foveal Vision Rule**: Human vision resolves crisp detail only at the small foveal focal zone. Concentrate **hard edges + peak local value contrast** strictly at the **Focal Point** (hero silhouette, active threat, interactive trigger, storytelling prop).
- **Soft & Lost Edges in the Periphery**: Render distant vistas, background foliage, floor gradients, and atmospheric edges with **soft or lost edges** (merging adjacent dark values into unified shadow shapes). Sharp high-contrast edges everywhere cause instant visual fatigue and destroy depth.

### 3. Gamut Masking (James Gurney — *Color and Light*)
- **Ban Unconstrained 360° Rainbow Palettes**: Never scatter arbitrary hues across the full color wheel in a single biome. Define a **Gamut Mask polygon** (e.g., Atmospheric Triad, Mood-and-Accent triangle, or Complementary Split) per biome — functioning like a musical mode that forces every surface to harmonize automatically.
- **Reserve the Apex Vertex**: Keep `60%` of the frame inside the muted interior of the gamut polygon (low-to-mid chroma) and reserve the **highest-saturation apex vertex** exclusively for the primary focal accent (hero scarf, parry glint, weak point, objective beacon).

### 4. Full-Game Emotional Color Script, Fog Banding & Restraint
- **Full-Game Emotional Color Script (*Journey* — Matt Nava)**: Chart the entire game's hue, saturation, and value arc from Act 1 to finale as one continuous strip *before* production. **Hoard peak hues for the climax** (e.g., withholding pure vibrant cyan sky or radiant gold until the final ascent) — blowing maximum saturation in Level 1 produces visual immunity and flattens late-game awe.
- **Atmospheric Fog Color Banding (*Firewatch* — Jane Ng & Olly Moss)**: Slice 3D/2.5D depth and elevation into deliberate atmospheric fog color bands paired with dynamic sky gradients so foreground, midground, far ridges, and horizon stack like screen-printed illustration planes (see `ags-vfx` Shader Recipe 14 and `ags-world` `parallax-and-depth.md`).
- **Disciplined Restraint (*Inside* — Playdead)**: When a restrained, desaturated, or near-monochrome ground rules `80-90%` of the frame, even a single controlled accent hue (a red tunic, a warm floodlight, a glowing hazard wire) commands unmistakable visual gravity without UI icons.

### 5. 60-30-10 Proportion & Detail Rest Areas
- **60-30-10 Rule**: Allocate **`60%` Dominant Canvas** (low-contrast environment/backdrop establishing mood), **`30%` Secondary Form** (architecture, terrain silhouettes, supporting costume planes), and **`10%` High-Contrast Focal Accent** (gameplay-critical read targets).
- **Detail Rest Areas**: Ban uniform high-frequency texture noise across entire walls, terrains, or outfits. Leave generous **low-frequency rest planes** where the eye relaxes, and **cluster high-frequency micro-detail** strictly around focal zones (faces, weapon tips, doorways, active sockets, interactable edges).
