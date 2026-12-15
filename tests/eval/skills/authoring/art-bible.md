# Skill Test Spec: ags-art-ux

## Skill Summary

`ags-art-ux art-bible` builds the nine-section visual identity document. Review each creative decision, then run final sign-off according to `modes.review_mode`.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-art-ux`](../../../../core/skills/ags-art-ux/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-art-ux/references/art-bible.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Full mode, art bible drafted, AD-ART-BIBLE approves

**Fixture:**
- Full review.
- The concept supplies pillars, target platform and an approved palette direction.
- The user approves the nine section drafts.
- `AD-ART-BIBLE` returns `APPROVE`.

**Input:** `ags-art-ux art-bible`

**Expected behavior:** Establish visual identity and develop the remaining sections in sequence. Save each agreed section before final review of `design/art/art-bible.md`.

**Assertions:**
- [ ] The art director lens reviews the finished document.
- [ ] Sign-off follows the content decisions.
- [ ] All nine sections and the resulting header assessment are present.
- [ ] The final review follows all nine section decisions.

---

### Case 2: AD-ART-BIBLE Returns CONCERNS — Section revised before writing

**Fixture:**
- The full-mode reviewer flags a palette conflict with the night-travel pillar.
- The user requests revision of the palette only.

**Input:** `ags-art-ux art-bible`

**Expected behavior:** Show the `CONCERNS` finding. Confirm the revised palette and reflect the actual outcome in the sign-off header.

**Assertions:**
- [ ] The revision preserves agreed sections.
- [ ] No unresolved concern receives clean approval.
- [ ] The revised palette addresses the stated pillar conflict.

---

### Case 3: Lean Mode — AD-ART-BIBLE Skipped, Written With User Approval Only

**Fixture:**
- Lean review and collaborative automation.
- Concept and art direction are available.
- The user approves the drafts.

**Input:** `ags-art-ux art-bible`

**Expected behavior:** Apply the section decisions and announce the `AD-ART-BIBLE` skip.

**Assertions:**
- [ ] The skip is attributed to lean review.
- [ ] User-approved content is preserved without a fabricated gate result.
- [ ] The approval of each section is recorded independently of the skipped review.

---

### Case 4: Existing Art Bible — Retrofit Mode

**Fixture:**
- The art bible contains eight substantive sections.
- Only Asset Standards is a placeholder.
- The user confirms filling that gap.

**Input:** `ags-art-ux art-bible`

**Expected behavior:** Inspect all nine section states and complete the missing standards using the project constraints.

**Assertions:**
- [ ] Only the gap is filled.
- [ ] No existing identity, palette or production guidance is replaced.
- [ ] The retrofit reports eight complete sections and one gap.

---

### Case 5: Solo Mode — AD-ART-BIBLE Skipped, Noted in Output

**Fixture:**
- Solo review and collaborative automation.
- The concept exists.
- The user confirms each section.

**Input:** `ags-art-ux art-bible`

**Expected behavior:** Save the agreed direction and disclose the skipped review.

**Assertions:**
- [ ] No director gate runs or receives approval credit.
- [ ] The handoff reflects the actual project state.
- [ ] The output identifies the solo review setting.

---

## Protocol Compliance

- [ ] Keep creative section approval separate from final sign-off. Preserve existing content in retrofit mode.
