# Vertical Slice Workflow (`ags-ideate`)

Pre-production end-to-end validation answering: *"Can we build this full game loop at representative production quality, on schedule?"*

## Phase 1: Context & Mode Resolution

Apply `modes.review_mode` (`--review [full|lean|solo]` override) and `modes.automation`. Read:
- `AGENTS.md` / `project.yaml` (tech stack, engine, `naming.*`)
- `design/gdd/game-concept.md` (core fantasy, pillars)
- `design/gdd/systems-index.md` (MVP systems & priorities)
- `docs/architecture/architecture.md` & `docs/architecture/control-manifest.md`
- Key GDDs for sliced systems + any prior `prototypes/*/PIVOT-NOTE.md`

## Phase 2 & Phase 3: Scope, Validation Question & Plan

1. Define the **falsifiable validation question**:
   `"Does a player, starting from nothing, experience [core fantasy] within [N] minutes without developer guidance — and can we build one such [start -> challenge -> resolution] loop in [X] days at representative quality?"`
2. **Scope discipline**:
   - Include ALL core-loop systems needed for one `[start -> challenge -> resolution]` cycle.
   - **Target length: 3-5 minutes** of continuous polished gameplay.
   - **Cut scope before cutting quality** (low-quality slices prove nothing).
   - **Cap total effort at 1-3 weeks**; if longer, cut content rather than extending. Resist mid-slice feature creep.
3. Plan in bullets: systems/GDD sections exercised, exact `[start -> challenge -> resolution]` loop, art/audio quality level, measurable success criteria, hard time limit `[X]` days.
4. Confirm plan with user and write checkpoint to `production/session-state/active.md` (`Phase 4 — Implement`). Update `active.md` at the end of every build day.

## Phase 4: Implement

Confirm a fresh directory for each iteration. Start with `prototypes/[concept-name]-vertical-slice/`, then use the next unused sibling (e.g., `prototypes/[concept-name]-r2-vertical-slice/`). Record the path in `active.md` and reuse it only to resume that iteration. Keep its build, report and pivot note together without overwriting prior iterations. Prefix every code file with:
```
// VERTICAL SLICE - NOT FOR PRODUCTION
// Validation Question: [What this build is proving]
// Date: [Current date]
```

- **Quality standards** (higher than concept prototype): follow `docs/architecture/control-manifest.md` layer rules, `naming.*` from `project.yaml` (else legacy `technical-preferences.md`), no hardcoded gameplay constants (use external config/constants), basic error handling on critical paths, representative or clean placeholder art.
- **Sensory-First Slice Proof Checklist (`Visual #1 -> Audio #2 -> Backend #3`)**: A slice with clean backend code but greybox lighting, silent impacts, and non-stop noise proves *nothing* about commercial viability. Before playtesting, verify all 5 sensory pillars:
  1. **3-Second Visual Persuasion**: Representative biome lighting, figure-ground value contrast, depth/parallax framing, and animated hero/enemy readability hold up on the opening frame (zero engine clear-color voids, zero crude geometric programmer-art stand-ins for hero/boss focal points).
  2. **Emotional Audio Presence**: Representative ambient bed, layered core-verb SFX, and at least one intentional music/silence transition run live — never evaluate feel on mute.
  3. **Murch `Emotion 51%` Priority (Sacrifice Upward)**: If the schedule tightens, cut backend breadth (extra weapons, menus, save slots) before cutting lighting, hit-feel, animation polish, or audio impact on the 3-5 minute loop.
  4. **Ueda Subtraction Pass**: Strip every debug widget, redundant HUD bar, or tutorial popup that breaks immersion; confirm the player reads goals through sightlines, signifiers, and lighting breadcrumbs.
  5. **Miyazaki *Ma* (間) & Backwards Climax Beat**: Include at least one deliberate quiet breathing beat (`10-20s` atmospheric traversal or vista reveal) directly contrasting the slice's peak emotional climax (Yoko Taro backwards payoff).
- **Day 3 Sunk-Cost Checkpoint**: If the full `[start -> challenge -> resolution]` loop is not demonstrable by Day 3, STOP and surface whether scope is too large or an architectural assumption failed before continuing.
- **Playtest**: Conduct >=1 playtest once loop runs (naive external testers silent observation, team rotation, solo silent walkthrough, think-aloud UX capture, async Loom/OBS recording, or Wizard-of-Oz for incomplete AI/economy).

## Phase 5: Playtest Debrief

Instruct user to play the full `[start -> challenge -> resolution]` cycle cold without dev shortcuts. Ask **one at a time**:
1. Completed full cycle unguided?
2. Time to first meaningful action?
3. Did it deliver `[core fantasy]` specifically — and did the **first 3 seconds** persuade visually and sonically (`Visual #1 -> Audio #2`, Walter Murch `Emotion 51%` check)?
4. Did tension and quiet *Ma* breathing beats contrast cleanly, or did the slice feel flat/numbing? What blockers, confusion points, or breaks occurred?
5. Developer pipeline check: is this quality achievable for the full game? What took unexpectedly long?
6. Verdict (`PROCEED`, `PIVOT`, or `KILL` + specific reason).
Follow up on vague answers until concrete moments are captured.

## Phase 6 & Phase 7: Report, Velocity Log & Director Gate

1. Populate this iteration's `REPORT.md` from `.ags/templates/vertical-slice-report.md` (fallback headings: `Executive Summary`, `Core Loop Validation`, `Feel Assessment`, `Technical Findings`, **`Velocity Log` (actual day-by-day progress, never estimates)**, `Recommendation`, `Recommended Next Steps`, `Lessons Learned`). If the debrief proposes `KILL`, keep it out of the report and mark `Recommendation` as pending. In `full` mode, pass the proposal separately to the director. Confirm write. Defer the index entry until step 4.
2. **Director review (`CD-PLAYTEST`)**: Apply `modes.review_mode`; in `full`, spawn `creative-director` reading `.ags/gates/cd-playtest.md` with `REPORT.md`, validation question, pillars, and core fantasy. Announce the skip in `lean` or `solo`.
3. Use the debrief verdict unless the director overrides it or the user revises it.
   - Before recording any proposed `KILL`, run the 5-box confirmation checklist (>5 min loop, zero emotional high points, 50%+ testers stuck across 2+ attempts, >50% architecture rebuild needed, 3rd vertical slice attempt).
   - With >=2 checked, ask the user to confirm `KILL`. With 0-1 checked or if the user declines, offer a focused `PIVOT` and wait for a revised verdict. Stop if the verdict is unresolved.
   - For a pending or changed verdict, the main session confirms the write and updates the `Recommendation` and rationale in this iteration's `REPORT.md`. Stop if the write is declined.
4. Only after the final verdict is saved, update `prototypes/index.md` (create if absent). Append one row per iteration with name, date, the report's final verdict, a link to this `REPORT.md` and whether this is the first run or a post-`PIVOT` re-run. Link the prior pivot note if present. If the exact report link already exists, update only that row. Verify the link and matching verdict, then branch on that verdict. If the verdict changes later, repeat steps 3-4 for this iteration and follow the revised branch.

## Phase 8: Branching & Next Steps

- **`PROCEED`**: Production code is written from scratch using the slice as design reference only (never refactor slice code into production; never import from `prototypes/`). Route to `ags-plan` (`epics` for `layer:foundation` & `layer:core` -> `stories` -> `sprint` using slice velocity data) and `ags-gate` (`pre-production`; minimum 1 documented `PROCEED` `REPORT.md` required, 3+ sessions recommended).
- **`PIVOT`**: Ask sequentially: (1) what worked at slice quality, (2) what failed (loop / architecture / pipeline / fun). On confirmation, write `PIVOT-NOTE.md` beside this report and link it from this iteration's row. Route to `ags-gdd` / `ags-architect` revisions, then re-run `ags-ideate vertical-slice`.
- **`KILL`**: Only for a confirmed `KILL`, confirm the write to `prototypes/GRAVEYARD.md`, append the entry and route to `ags-ideate` (`brainstorm` or `prototype`).

## Constraints

- Never import from `prototypes/` into production source.
- Networked games: local 0ms slices validate loop completeness only, not 80ms+ real-network feel.
