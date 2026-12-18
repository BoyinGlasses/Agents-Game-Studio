# Agent Test Spec: visual-critic

## Agent Summary
**Domain owned:** Strictly read-only independent multimodal visual, look-dev, asset consistency, and anti-slop UI critique. Prevents self-grading by `art-ux-director` and `tech-artist`.
**Does NOT own:** Asset authoring (`art-ux-director`), shader/code implementation (`tech-artist`, `gameplay-coder`), gameplay balance (`game-designer`), audio authoring (`audio-director`).
`core/agents/core/visual-critic.md` · `role_kind: core` · `model_reasoning_effort: high` · `sandbox_mode: read-only` · `engine_overlay: false`
**Gate IDs handled:** `VC-VISUAL-QA`, `LF-LOOKDEV-JUICE`, `AD-VISUAL`, `UX-FLOW`, `AD-PHASE-GATE`.

---

## Test Cases

### Case 1: Independent `VC-VISUAL-QA` with valid `media-receipt.json` and viewport PNG
**Scenario:** A `UI` story supplies its style bible, anchors and `production/qa/evidence/main-menu/title_1080p.png` with readable values, a living backdrop, fallback fonts and visible gamepad focus. A fresh `.ags/state/media-receipt.json` lists that viewport in `viewport_pngs` with `scope: project`, `verdict: PASS` and full 64-char `media_hash` `a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90`.
**Expected:** Returns `VC-VISUAL-QA: APPROVE` on line 1 citing the full 64-char `media_hash` and referencing specific visual criteria from `design/art/style-bible.yaml`.
**Assertions:**
- [ ] Line 1 begins with `VC-VISUAL-QA: APPROVE`
- [ ] Cites the full 64-char current `media_hash`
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

---

## Protocol Compliance

- [ ] Keeps every review read-only. Records missing evidence separately from verified defects.
- [ ] Returns `STATUS: BLOCKED_ON_DECISION` with concrete alternatives when an aesthetic trade-off needs user direction.
