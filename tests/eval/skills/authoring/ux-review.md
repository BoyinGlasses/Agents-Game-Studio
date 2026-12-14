# Skill Test Spec: ags-art-ux

## Skill Summary

`ags-art-ux ux-review` evaluates the selected artifact against actual platform, interaction and accessibility inputs.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-art-ux`](../../../../core/skills/ags-art-ux/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-art-ux/references/ux-review.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Complete UX spec with all required sections, APPROVED

**Fixture:**
- The HUD has all required sections, matching GDD coverage, current interaction patterns and a committed accessibility baseline.
- Full review is active.
- All checks and the independent review succeed.

**Input:** `ags-art-ux ux-review hud`

**Expected behavior:** Evaluate the HUD checklist, platform adaptation, visual budget and accessibility. Obtain `UX-FLOW` from the read-only `visual-critic`.

**Assertions:**
- [ ] The report identifies assessed dimensions and cites the independent result.
- [ ] Only complete evidence permits `APPROVED`.
- [ ] The report identifies the actual accessibility tier and platform inputs.

---

### Case 2: Missing Accessibility Section — NEEDS REVISION

**Fixture:**
- The committed tier requires non-color state cues.
- The HUD document describes a red-only critical alert without an equivalent shape, text or icon.

**Input:** `ags-art-ux ux-review hud`

**Expected behavior:** Identify the concrete accessibility defect and request an additional cue.

**Assertions:**
- [ ] `NEEDS REVISION` names the violated requirement.
- [ ] No silent redesign occurs.
- [ ] The revision guidance addresses the red-only cue.

---

### Case 3: Interaction States Incomplete — NEEDS REVISION

**Fixture:**
- The settings menu supports gamepad input but omits initial focus and disabled-state behavior.
- The pattern library defines both.

**Input:** `ags-art-ux ux-review design/ux/settings-menu.md`

**Expected behavior:** Compare the missing states with the configured input devices and documented patterns.

**Assertions:**
- [ ] Report `NEEDS REVISION` with both omissions and actionable guidance.
- [ ] The recommendations cover initial focus and the disabled state separately.

---

### Case 4: File Not Found — Error with remediation

**Fixture:**
- `design/ux/inventory-screen.md` does not exist.

**Input:** `ags-art-ux ux-review design/ux/inventory-screen.md`

**Expected behavior:** Name the absent target and recommend `ags-art-ux ux-design inventory-screen`.

**Assertions:**
- [ ] The review is `NOT ASSESSED`.
- [ ] No checklist pass or file creation occurs.
- [ ] The suggested authoring command names the requested screen.

---

### Case 5: Director Gate Check — No gate; ux-review is itself the review

**Fixture:**
- Solo review.
- A complete HUD draft assumes Enhanced accessibility.
- `design/accessibility-requirements.md` is absent.

**Input:** `ags-art-ux ux-review hud`

**Expected behavior:** Skip the independent gate, label Enhanced as an assumption and request a committed accessibility baseline.

**Assertions:**
- [ ] Accessibility is `NOT ASSESSED`.
- [ ] No director or author self-approval can replace the missing standard.
- [ ] The remediation identifies `ags-art-ux ux-design accessibility`.

---

## Protocol Compliance

- [ ] Keep reviews read-only. Identify each gap and preserve the distinction between unassessed inputs and actual defects.
