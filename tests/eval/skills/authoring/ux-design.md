# Skill Test Spec: ags-art-ux

## Skill Summary

`ags-art-ux ux-design` uses the selected HUD, screen, pattern or accessibility workflow. The game maker owns the design decisions.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-art-ux`](../../../../core/skills/ags-art-ux/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-art-ux/references/ux-design.md) for the cases below.

## Test Cases

### Case 1: Happy Path — New HUD spec, all sections authored and written

**Fixture:**
- A standard Godot project needs an adaptive HUD.
- The concept, player journey, accessibility requirements and relevant GDDs are present.
- Collaborative automation is active.
- The user approves the skeleton and sections.

**Input:** `ags-art-ux ux-design hud`

**Expected behavior:** Confirm the destination, capture HUD philosophy and inventory the information requirements before layout. Define states, priority, budgets, platform adaptations and tunable values.

**Assertions:**
- [ ] The ordered sections appear in `design/ux/hud.md`.
- [ ] Each approval covers its section without a redundant permission request.
- [ ] The handoff points to `ags-art-ux ux-review hud`.
- [ ] The HUD decisions cover platform adaptation and information priority.

---

### Case 2: Existing UX Spec — Retrofit: user picks section to update

**Fixture:**
- An existing HUD document has an unfinished Platform Adaptation section.
- The user asks to fill only that section for gamepad use.

**Input:** `ags-art-ux ux-design hud`

**Expected behavior:** Identify the placeholder and confirm its proposed content.

**Assertions:**
- [ ] Only the selected gap is filled.
- [ ] Existing HUD rules and budgets survive.
- [ ] The existing platform placeholder is identified before the draft is proposed.

---

### Case 3: Dependency Gap — Spec references a system with no design doc

**Fixture:**
- The inventory screen needs a slot limit.
- No inventory GDD or confirmed limit exists.

**Input:** `ags-art-ux ux-design inventory-screen`

**Expected behavior:** Surface the missing requirement and seek the authoritative limit before presenting an exact layout.

**Assertions:**
- [ ] The absent input remains explicit.
- [ ] No invented capacity or verified dependency appears.
- [ ] The next action names the missing inventory design.

---

### Case 4: No Argument Provided — Usage error

**Fixture:**
- No screen or mode argument follows `ux-design`.
- No previous session fixes the target.

**Input:** `ags-art-ux ux-design`

**Expected behavior:** Offer a screen or flow, HUD, pattern library, accessibility requirements or help choosing.

**Assertions:**
- [ ] No target is assumed and no file is created while the selection is pending.
- [ ] The choice includes the supported screen, HUD, patterns and accessibility modes.

---

### Case 5: Director Gate Check — No gate; ux-review is the separate review skill

**Fixture:**
- The settings screen has confirmed requirements.
- The user approves its design but has not requested review or implementation.

**Input:** `ags-art-ux ux-design settings-menu`

**Expected behavior:** Save the approved spec and identify the separate UX review step.

**Assertions:**
- [ ] The draft never receives automatic review approval or triggers implementation.
- [ ] The handoff identifies `ags-art-ux ux-review` for the saved spec.

---

## Protocol Compliance

- [ ] Respect `modes.automation` for section decisions. Preserve existing content when filling gaps.
