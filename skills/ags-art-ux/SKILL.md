---
name: ags-art-ux
description: "Use when authoring the art bible, locking style-bible.yaml and Master Anchors, building asset specs, producing/post-processing 2D/3D assets, auditing delivered assets, designing anti-slop UX/HUD/typography/accessibility specs, or reviewing UX specs. Do NOT use when brainstorming visual anchors (-> ags-ideate), authoring look-dev shaders or juice (-> ags-vfx), designing cameras or levels (-> ags-world), authoring gameplay GDDs (-> ags-gdd), or reviewing GDDs (-> ags-design-review)."
---

# Art Direction, Asset Pipeline & UX Design

Unifies visual identity authoring (`art-bible`), machine-readable style lock & Master Anchors (`style-lock`), asset inventories and per-asset specs (`asset-spec`), 2D/3D anti-drift asset production (`asset-produce`), measurement-backed asset audits (`asset-audit`), anti-slop game UX/HUD/typography/accessibility authoring (`ux-design`), and independent UX validation (`ux-review`).

## Contract

- **Inputs**: `design/gdd/game-concept.md`, `design/art/art-bible.md`, `design/art/style-bible.yaml`, `design/art/anchors/*`, `design/assets/{entity-inventory,asset-manifest}.md`, `design/assets/specs/*.md`, `assets/{art,audio,vfx,shaders,fonts,data}/**/*`, `.ags/templates/style-bible-template.md`, `.ags/templates/player-journey.md`, `design/accessibility-requirements.md`, `design/ux/*.md`, `design/gdd/*.md`, `design/levels/*.md`, `design/narrative/**`, `design/registry/entities.yaml`, `project.yaml`.
- **Roles**: `art-ux-director` (lenses: `art-director`, `ux-designer`, `accessibility-specialist`, `cinematic-director`, `lighting-artist`, `asset-pipeline-artist`, `xr-specialist`; authoring + `AD-ART-BIBLE`), `tech-artist` (lenses: `asset-pipeline-artist`, `lighting-artist`, `tech-animator`, `vfx-specialist`), `visual-critic` (strictly read-only independent review: `VC-VISUAL-QA`, `AD-VISUAL`, `UX-FLOW`), `gameplay-coder` (lens: `ui-programmer`), `game-designer` (lens: `narrative-director`), `scout`.
- **Outputs**: `design/art/art-bible.md`, `design/art/style-bible.yaml` (`style_bible_version: 1`), `design/art/anchors/anchor_*.png`, `design/assets/{entity-inventory,asset-manifest}.md` (`[category]_[context]_[name]_[variant].[ext]` or Unreal `Content/` official prefixes + `Provenance: human | ai-assisted | ai-generated`), `design/assets/specs/<target>-assets.md`, read-only Asset Audit Report, `design/ux/player-journey.md`, `design/ux/<screen-or-hud-or-interaction-patterns>.md`, `design/accessibility-requirements.md`, read-only UX Review Report, `production/session-state/active.md`.
- **Verification**: `python .ags/cli.py check assets`, `python .ags/cli.py media check all`, binary file measurements verified via CLI/shell or marked `NOT ASSESSED`; accessibility checked against `design/accessibility-requirements.md` or marked `NOT ASSESSED`; `.ags/gates/ad-art-bible.md` (`art-ux-director`) and read-only `visual-critic` verdicts on `.ags/gates/vc-visual-qa.md` (`VC-VISUAL-QA`), `.ags/gates/ad-visual.md` (`AD-VISUAL`), and `.ags/gates/ux-flow.md` (`UX-FLOW`); `ux-review` and `asset-audit` remain strictly read-only.
- **Next Skill**: `ags-vfx` (lighting/shaders/juice), `ags-world` (cameras/levels/cutscenes), `ags-gdd`, `ags-design-review`, `ags-architect`, `ags-team` (`ui` mode), or `ags-gate`.

## Preflight

Run once at startup and hold resolved settings for the run:

```bash
python .ags/cli.py preflight ags-art-ux [mode-or-target] --brief
```

- Resolve `modes.workflow`, `workflow_overrides.art_bible_strict`, `docs.density` (`terse` / `balanced` / `thorough`), `modes.automation`, `modes.review_mode` (`--review [full|lean|solo]` overrides), and `creative.dimension` (`2d` / `2.5d` / `3d`).
- Read `engine.name`, `performance.*`, `naming.*`, and `platform.*` from `project.yaml` (fall back to legacy `technical-preferences.md` if present).
- **Persona Load**: Read the active `preflight.roles` persona brief (`.ags/roles/<role>.md` plus relevant `lenses`/`engine` roles) before Phase 1, emit `Active Persona(s): ...`, and pass `python .ags/cli.py brief ags-art-ux --role <role>` when delegating read-only review roles via native harness subagents.

| Mode | Trigger | Reference |
|---|---|---|
| `art-bible` | 9-section art bible (Gamut Masking, Framed Ink, Edge Control, Color Script, `ags-world` `parallax-and-depth.md`) | [references/art-bible.md](references/art-bible.md) |
| `style-lock` | Lock `design/art/style-bible.yaml` (`style_bible_version: 1`) + Master Anchors | [references/asset-2d-pipeline.md](references/asset-2d-pipeline.md) |
| `asset-spec` | Entity/screen inventory (`Phase 0b`) or `ASSET-NNN` specs | [references/asset-spec.md](references/asset-spec.md) |
| `asset-produce` | Multi-pass 2D (*Dead Cells*/*Hades*) & stylized 3D (*TF2*/*Arcane*/*Xrd*) production QA | [references/asset-2d-pipeline.md](references/asset-2d-pipeline.md), [references/asset-3d-pipeline.md](references/asset-3d-pipeline.md) |
| `asset-audit` | Read-only naming, media QA, format, size-budget, orphan, missing audit | [references/asset-audit.md](references/asset-audit.md) |
| `ux-design` | Anti-slop UI (*Persona 5*, *Dead Space* diegetic, Don Norman affordances, typography, accessibility) | [references/ux-design.md](references/ux-design.md), [references/ui-craft-and-typography.md](references/ui-craft-and-typography.md) |
| `ux-review` | Read-only UX spec, `hud`, `patterns`, or `all` validation (`visual-critic`) | [references/ux-review.md](references/ux-review.md) |

## Phases

### 1. Art Bible (`art-bible`)
- Follow [references/art-bible.md](references/art-bible.md).
- **Tier & retrofit**: `full` or `workflow_overrides.art_bible_strict: true` -> all 9 sections; `standard` -> sections 1-4 when visual asset stories exist (recommended option derived from tier); `minimal` -> optional. If `design/art/art-bible.md` exists, detect section status via heading + placeholder pattern search without reading complete sections (bounded line-range read only when ambiguous) and fill only `Empty`/`Placeholder` sections.
- **Delegation batching**: Section 1 spawns `art-ux-director` (`art-director`) solo -> approve & write immediately. Sections 2-4 use **one** batched `art-ux-director` call returning 3 mutually consistent blocks, approved & written one section at a time. Sections 5-6 use **one** batched `art-ux-director` call ensuring character/environment legibility, approved & written one by one. Section 7 pairs `art-director` + `ux-designer`; Section 8 pairs `art-director` + `tech-artist`; Section 9 compiles 3-5 additive references. Surface any specialist conflicts directly.
- **Sign-off (`AD-ART-BIBLE`)**: In `full` review mode (`solo`/`lean` skip with note), spawn `art-ux-director` (`art-director`) reading `.ags/gates/ad-art-bible.md` and record verdict in header.

### 2. Style Lock & Master Anchor Protocol (`style-lock`)
- Generate `design/art/style-bible.yaml` from `.ags/templates/style-bible-template.md` (`style_bible_version: 1`) locking `dimension`, palette hexes, curated + `fallback_fonts`, lighting/tonemapping, `sprites_2d`, `assets_3d`, and `audio` budgets.
- Produce immutable Master Anchor sheets under `design/art/anchors/`: `anchor_style_board.png` and `anchor_<entity>_turnaround.png`.
- Dispatch strictly read-only `visual-critic` against `.ags/gates/vc-visual-qa.md` (`VC-VISUAL-QA`); no animation sheets or 3D meshes enter production until their Master Anchor achieves `VC-VISUAL-QA: APPROVE`.

### 3. Asset Specs & Inventory (`asset-spec`)
- Follow [references/asset-spec.md](references/asset-spec.md).
- No-arg routing: check `design/assets/entity-inventory.md` -> else `design/assets/asset-manifest.md` -> else run **Phase 0b (Entity & Screen Inventory)** to build `design/assets/entity-inventory.md` from `systems-index.md`, GDD `Visual/Audio Requirements` + `UI Requirements` searches, `entities.yaml`, `art-bible.md`, and `design/narrative/`.
- Require `design/art/art-bible.md`; run Shared Asset Protocol and global sequential `ASSET-NNN` assignment; default review mode for `asset-spec` comes from resolved `modes.review_mode` (`lean` default -> `art-director` only; `full` -> parallel `visual-critic` + `tech-artist`; `solo` -> art bible alone).
- **External API guard**: Any live external image/3D-generation API call MUST unconditionally prompt the user regardless of `modes.automation`.

### 4. Asset Production & Workshop Post-Processing (`asset-produce`)
- Follow [references/asset-2d-pipeline.md](references/asset-2d-pipeline.md) (2D multi-pass, animation craft & `ags-world` `parallax-and-depth.md` layering) or [references/asset-3d-pipeline.md](references/asset-3d-pipeline.md) (3D silhouette/planar/vertex-normal craft), staging raw inputs exclusively in `design/assets/raw/` (never inside runtime `assets/`/`Assets/`/`Content/`).
- Run `python .ags/cli.py media process clean-sprite|clean-3d|contact-sheet|svg-icon` (honoring honest `TOOL_MISSING` when optional local binaries are absent), verify with `python .ags/cli.py media check sprite|gltf|all`, and dispatch strictly read-only `visual-critic` (`VC-VISUAL-QA` / `AD-VISUAL`) on contact/turntable PNGs citing full `media_hash`.

### 5. Asset Audit (`asset-audit`) — Read-Only
- Follow [references/asset-audit.md](references/asset-audit.md).
- Run **Insufficient Input Gate** first (`FOUND` vs `ABSENT` per input), execute `python .ags/cli.py check assets` and `python .ags/cli.py media check all`, and measure file metrics via CLI/shell — any unmeasurable cell or absent input MUST be reported as `NOT ASSESSED` (never emit clean `COMPLIANT` over zero data).

### 6. UX Design (`ux-design`) — Screen / `hud` / `patterns` / `accessibility`
- Follow [references/ux-design.md](references/ux-design.md) and [references/ui-craft-and-typography.md](references/ui-craft-and-typography.md), loading **ONLY the ONE active mode's section guide**: [references/sections-ux-spec.md](references/sections-ux-spec.md), [references/sections-hud.md](references/sections-hud.md), [references/sections-patterns.md](references/sections-patterns.md), or `.ags/templates/guidance/accessibility-requirements-guide.md`.
- Enforce anti-SaaS-slop game UI, curated + `fallback_fonts`, `3.5%-5%` safe areas, and mandatory initial gamepad focus. `accessibility` writes strictly to `design/accessibility-requirements.md`; `hud` verifies GDD denominator `N`; retrofit mode edits placeholders in-place only.

### 7. UX Review (`ux-review`) — Read-Only
- Follow [references/ux-review.md](references/ux-review.md) using Checklists 3A (`ux-spec`), 3B (`hud`), and 3C (`patterns`), evaluating inputs against `project.yaml` `platform.*`. Dispatch strictly read-only `visual-critic` (`ux-designer` lens) on `.ags/gates/ux-flow.md` (`UX-FLOW`) in `full` review mode. Missing `design/accessibility-requirements.md` forces `Accessibility: NOT ASSESSED` and blocks `APPROVED`. Route downstream to [CONTRACT.md](CONTRACT.md).

## Gate & Verdict

- **`COMPLETE` / `COMPLIANT` / `APPROVED`**: Target deliverable written or validated cleanly against all required dimensions.
- **`NOT ASSESSED`** *(ranks ABOVE `COMPLETE` / `COMPLIANT` / `APPROVED` and BELOW `NEEDS REVISION` / `MAJOR REVISION NEEDED` / `NON-COMPLIANT` / `REJECT` / `BLOCKED`)*: Required inputs (`art-bible.md`, `accessibility-requirements.md`, asset standards, binary files) are absent/unreadable, or shell measurements/checklist dimensions could not execute — list every unassessed item and its remediation.
- **`NEEDS REVISION` / `MAJOR REVISION NEEDED` / `WARNINGS` / `NON-COMPLIANT` / `BLOCKED` / `REJECT`**: Blocking gaps, standards violations, declined writes, or director rejection requiring fixes before production handoff.
