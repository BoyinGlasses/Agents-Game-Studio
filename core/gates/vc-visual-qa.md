> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# VC-VISUAL-QA — Independent Multimodal Visual & Asset Consistency Gate

Core role: `visual-critic` | Lens role: `art-director` / `asset-pipeline-artist` | Model effort: `high` | Domain: Style lock, Master Anchor consistency, 2D/3D asset craft, parallax depth, cutscene life, anti-slop UI, viewport readability

**Trigger**: Before locking Master Anchors (`ags-art-ux style-lock`), approving `Type: Asset` contact/turntable evidence, or closing `Visual/Feel`, `UI`, or `Player-facing` stories in `ags-dev` / `ags-verify`

**Context to pass**:
- `design/art/style-bible.yaml` (`style_bible_version: 1`) and relevant `design/art/anchors/*`
- Fresh `.ags/state/media-receipt.json` (`scope: "project"`, `verdict`, full `media_hash`, `generated_at`, `viewport_pngs`, `evidence_pngs`)
- For story closure, pass the repository-relative story path, implementer ID and current `.ags/state/receipt.json` (`tree_hash`, `timestamp` and `run_id` if present).
- Concrete evidence PNG paths under `production/qa/evidence/<story-slug>/*.png` (`_contact`/`_turntable` for `Asset`; `>= 320x180` viewport screenshots for `Visual/Feel`, `UI`, `Player-facing`)

**Prompt**:
> "Inspect the Master Anchors, delivered sprite contact sheets or 3D turntables, and live viewport screenshots against `design/art/style-bible.yaml` and `.ags/state/media-receipt.json` using this **Codified Visual Taste Rubric** (Generator != Critic). Explicitly **REJECT** any of: (1) **Programmer-Art & Voids** — geometric code primitives (`ColorRect`, raw shapes/cubes) used as production characters/bosses/props or default engine clear-color voids (`#4D4D4D`/`#314D79`); (2) **Stiff, Popping or Inconsistent Sprites** — mid-cycle color/scale/pivot drift, loop-seam snaps, robotic linear frame timing, missing smears or asymmetric anticipation, pixel-art mixels, or bright alpha halos; (3) **Flat 1-Layer Scenes** — viewports lacking multi-plane parallax depth, atmospheric perspective, near-foreground framing, Rule-of-Thirds grayscale squint clarity, or 60-30-10 focal hierarchy/negative space; (4) **3D & Character Craft Defects** — cm/m unit mismatch, buried pivots, missing UVs, sRGB PBR data maps, unreadable silhouette, or flat value distribution lacking bottom-to-top focal gradient and detail rest areas; (5) **Frozen Static Cutscenes** — stiff statues lacking breathing/weight-shift micro-acting, eye-trace continuity, or seamless gameplay blend; and (6) **Anti-Slop UI & Norman Doors** — generic SaaS cards, banned OS/default fonts, missing CJK/VN fallbacks, broken gamepad focus, or interactive elements lacking visual affordances/signifiers. Cite concrete rubric defects (never vague 'make prettier') and cap targeted refinement to **1–2 passes** so bold artistic identity is never averaged into blandness. Cite the full current `media_hash` in any passing verdict. Return `APPROVE`, `CONCERNS [minor visual issues]`, `REJECT [concrete rubric blockers]`, or `NOT ASSESSED [missing PNGs, anchors, or media-receipt.json]`."

**Verdicts**: APPROVE / CONCERNS / REJECT / NOT ASSESSED *(precedence: `REJECT > CONCERNS > NOT ASSESSED > APPROVE`)*

**Special Handling**:
- Strictly read-only gate evaluation: never mutate files or self-approve authored assets; start line 1 with `VC-VISUAL-QA: <VERDICT>`.
- **Bounded 1–2 Pass Taste Loop**: Issue actionable, rubric-cited fixes only; once blocking rubric criteria pass without bland homogenization, approve rather than requesting endless subjective tweaks.
- For closure, return the Story Review v1 identity and one `reviews` entry to `ags-verify` as specified in its `references/story-done.md`. Use `gate_id` `VC-VISUAL-QA`, `reviewer_role` `visual-critic`, your own `reviewer_id`, `independent`, `verdict` and UTC `timestamp`. Only an independent `APPROVE` for this run and full evidence hash qualifies. Never supply game-maker acceptance. For `Technical` stories, `ags-verify` records `Accepted By Game Maker: Yes` in the evidence or completion notes only after the game maker accepts.
- Never waive a `FAIL` verdict in `.ags/state/media-receipt.json`; emit `NOT ASSESSED` whenever required PNG evidence, `style-bible.yaml`, or `media-receipt.json` is missing or unread.
