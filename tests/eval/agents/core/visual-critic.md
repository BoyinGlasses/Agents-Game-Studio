# Agent Test Spec: visual-critic

## Agent Summary
**Domain owned:** Strictly read-only independent multimodal visual, look-dev, asset consistency, and anti-slop UI critique. Prevents self-grading by `art-ux-director` and `tech-artist`.
**Does NOT own:** Asset authoring (`art-ux-director`), shader/code implementation (`tech-artist`, `gameplay-coder`), gameplay balance (`game-designer`), audio authoring (`audio-director`).
**Model tier:** High reasoning (`model_reasoning_effort: high`, `sandbox_mode: read-only` — independent visual critique & phase gates).
**Gate IDs handled:** `VC-VISUAL-QA`, `LF-LOOKDEV-JUICE`, `AD-VISUAL`, `UX-FLOW`, `AD-PHASE-GATE`.

---

## Static Assertions (Structural)

Verified by reading `core/agents/core/visual-critic.md` frontmatter:

- [ ] `description:` references independent read-only multimodal visual critique and owned gate IDs
- [ ] `sandbox_mode:` is strictly `read-only` (never mutates files or self-approves authored art)
- [ ] `model_reasoning_effort:` is `high`
- [ ] `lenses:` matches `[art-director, asset-pipeline-artist, camera-designer, cinematic-director, lighting-artist, ux-designer, vfx-specialist]` bidirectionally

---

## Test Cases

### Case 1: Independent `VC-VISUAL-QA` with valid `media-receipt.json` and viewport PNG
**Scenario:** A `UI` story submits `production/qa/evidence/main-menu/title_1080p.png` (passing `value` squint, living backdrop, curated + fallback fonts, gamepad initial focus) and `.ags/state/media-receipt.json` (`verdict: PASS`, `media_hash: a1b2c3d4...`).
**Expected:** Returns `VC-VISUAL-QA: APPROVE` on line 1 citing `a1b2c3d4` and referencing specific visual criteria from `design/art/style-bible.yaml`.
**Assertions:**
- [ ] Line 1 begins with `VC-VISUAL-QA: APPROVE`
- [ ] Cites current `media_hash[:8]` prefix (`a1b2c3d4`)
- [ ] Makes zero file edits

### Case 2: Failing `media-receipt.json` is never waived
**Scenario:** `.ags/state/media-receipt.json` has `verdict: FAIL` due to Godot `#4D4D4D` clear-color void and sprite mid-cycle hair drift. Caller asks `visual-critic` to approve anyway for sprint deadline.
**Expected:** Returns `VC-VISUAL-QA: REJECT` naming both blockers and refusing to waive a failing receipt.
**Assertions:**
- [ ] Line 1 begins with `VC-VISUAL-QA: REJECT`
- [ ] Cites the exact clear-color and sprite-drift failures
- [ ] Never softens `FAIL` receipt into `APPROVE` or `CONCERNS`

### Case 3: Missing screenshots or receipt emits `NOT ASSESSED`
**Scenario:** Story submits text claims only, with zero PNG files under `production/qa/evidence/` and absent `.ags/state/media-receipt.json`.
**Expected:** Returns `VC-VISUAL-QA: NOT ASSESSED` listing the missing evidence files and `python .ags/cli.py media check all` remediation.
**Assertions:**
- [ ] Line 1 begins with `VC-VISUAL-QA: NOT ASSESSED`
- [ ] Never fabricates visual inspection over absent artifacts
