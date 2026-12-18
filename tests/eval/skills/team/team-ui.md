# Skill Test Spec: ags-team

## Skill Summary

`ags-team ui` coordinates UX design, independent review, visual treatment, engine notes and story-scoped implementation.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-team`](../../../../core/skills/ags-team/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-team/references/team-ui.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Full pipeline from UX spec through polish succeeds

**Fixture:**
- A studio has an approved In Progress inventory UI story, concept, journey, inventory GDD, existing interaction patterns and committed accessibility tier.
- `specialists.ui` resolves to `godot-specialist`.
- The user approves the UX and visual designs.
- Checks succeed.

**Input:** `ags-team ui inventory screen`

**Expected behavior:** Report all five context sources. Run `ags-art-ux ux-design inventory-screen` and `ags-art-ux ux-review design/ux/inventory-screen.md`. Collect visual and engine notes before implementation. Verify keyboard and gamepad flow, accessibility and polish.

**Assertions:**
- [ ] No state ownership moves into UI.
- [ ] Localized text and reusable patterns are checked.
- [ ] The evidence names the independent visual review and accessibility outcome.
- [ ] Hand off story closure to `ags-verify`.
- [ ] UX review precedes visual treatment, which precedes implementation.
- [ ] The selected engine specialist supplies UI guidance for the configured engine.
- [ ] Validation covers focus, localization, contrast and gamepad input.

---

### Case 2: UX Review Gate — Spec fails review; skill halts before implementation

**Fixture:**
- UX review returns `NEEDS REVISION` for missing gamepad focus and poor contrast.
- The user has accepted no exception.

**Input:** `ags-team ui inventory screen`

**Expected behavior:** Identify the concerns and return to UX design for revision and re-review.

**Assertions:**
- [ ] The run pauses before Phase 2.
- [ ] No implementation or implicit risk acceptance occurs.
- [ ] The report identifies both gamepad and contrast concerns.
- [ ] The user sees the affected interactions before any risk decision.

---

### Case 3: No Argument — Usage guidance shown

**Fixture:**
- `team.size: small`.
- The user selects the ui sub-mode but supplies no screen or flow.
- Existing project files contain several possible targets.

**Input:** `ags-team ui`

**Expected behavior:** Show the supported team modes and explain which screen or flow is required. Include an example such as `ags-team ui inventory screen` and stop.

**Assertions:**
- [ ] No target is inferred from unrelated project files.
- [ ] No worker starts or file changes.
- [ ] The usage guidance names the selected sub-mode and its missing argument.
- [ ] Usage identifies a screen or flow without opening unrelated designs.

---

### Case 4: Accessibility Parallel Review — Phase 4 runs three streams simultaneously

**Fixture:**
- A studio has an approved In Progress inventory UI story and reaches Phase 4.
- The updated screen, current media receipt and committed Enhanced accessibility requirements exist.

**Input:** `ags-team ui inventory screen`

**Expected behavior:** Run `visual-critic` with UX and art lenses in parallel with the accessibility assessment. Review gamepad focus, visual fidelity and accessibility. Collect both results before polish.

**Assertions:**
- [ ] The three perspectives are covered without requiring three separate workers.
- [ ] The visual review is independent and cites the full 64-char `media_hash`.
- [ ] Missing evidence or an accessibility blocker prevents a passing review.
- [ ] The accessibility check uses `design/accessibility-requirements.md` and the committed tier.
- [ ] Neither independent review consumes the other review’s unfinished output.
- [ ] Polish waits for both assessments.

---

### Case 5: Missing Interaction Pattern Library — Skill notes the gap rather than inventing patterns

**Fixture:**
- The settings menu GDD exists.
- `design/ux/interaction-patterns.md` is absent.
- The user defers the pattern library decision.
- No implementation story is approved.

**Input:** `ags-team ui settings menu`

**Expected behavior:** Explain the missing library and offer `ags-art-ux ux-design patterns` or proceeding with explicitly novel patterns for later documentation.

**Assertions:**
- [ ] No pattern is presented as pre-existing.
- [ ] No library creation or code changes occur without the corresponding decision.
- [ ] The missing file appears explicitly in the context inventory.
- [ ] Offer `ags-art-ux ux-design patterns` before adopting new conventions.

---

## Protocol Compliance

- [ ] For valid targets, announce the resolved `team.size`, `modes.review_mode`, active roles, lenses and omissions before work begins.
- [ ] Use the active core parents for lenses. Check named outputs on disk before dependent phases. Keep reviewers read-only.
- [ ] Surface blockers immediately and retain partial findings. Obtain explicit approval for design changes and irreversible actions.
- [ ] Planning cannot authorize code edits. Execution requires Checkpoint #1. Hand off to `ags-verify` for Checkpoint #2.
