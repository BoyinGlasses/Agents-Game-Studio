# Skill Test Spec: ags-design-review

## Skill Summary

`ags-design-review content-audit` compares planned content against implementation. Summary mode reports gaps inline.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-design-review`](../../../../core/skills/ags-design-review/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-design-review/references/content-audit.md) for the cases below.

## Test Cases

### Case 1: Happy Path — All specified content present

**Fixture:**
- A standard Godot project has a systems index and GDDs specifying four named enemies and three items.
- The registry agrees.
- Matching definitions exist under `assets/data/enemies/` and `assets/data/items/`.

**Input:** `ags-design-review content-audit --summary`

**Expected behavior:** Verify both counts and present the inline gap table.

**Assertions:**
- [ ] Account for all seven entries.
- [ ] Both rows are `COMPLETE` and the gap is zero.
- [ ] No report file is created.
- [ ] The gap table identifies planned and actual counts by content type.

---

### Case 2: Gaps Found — Enemy type missing from assets

**Fixture:**
- The enemies GDD lists Grunt, Sniper and Boss.
- The registry agrees.
- Only Grunt and Sniper exist in the resolved source and asset trees.

**Input:** `ags-design-review content-audit enemies`

**Expected behavior:** Compare the three definitions against the two implemented enemies.

**Assertions:**
- [ ] Name Boss as missing, report two of three and classify the row as `IN PROGRESS`.
- [ ] The missing Boss entry appears with its GDD source.

---

### Case 3: No GDD Content Specs Found — Guidance given

**Fixture:**
- The full-workflow project has an asset folder but no systems index or source GDDs.

**Input:** `ags-design-review content-audit --summary`

**Expected behavior:** Stop and identify the missing design inputs.

**Assertions:**
- [ ] Report `NOT ASSESSED — NO DATA`.
- [ ] No numeric gap percentage appears.
- [ ] The next step identifies `ags-gdd` as the producer of design inputs.

---

### Case 4: Edge Case — Asset in wrong format for target platform

**Fixture:**
- The dialogue GDD specifies two conversations.
- One is present in a supported format.
- Only an unrecognized binary export exists for the other.

**Input:** `ags-design-review content-audit dialogue`

**Expected behavior:** Count supported evidence, note the uncertain export and direct format verification to `ags-art-ux asset-audit`.

**Assertions:**
- [ ] The unverified export never earns implementation credit solely from its filename.
- [ ] The report distinguishes the present but unverified export from an absent conversation.

---

### Case 5: Gate Compliance — Read-only; no gate; gap table for human review

**Fixture:**
- Full review.
- The systems index and quest GDD specify ten quests.
- The source tree and data contain nine.

**Input:** `ags-design-review content-audit --summary`

**Expected behavior:** Report the inline comparison and one outstanding quest.

**Assertions:**
- [ ] The gap is 10%.
- [ ] No director gate, report write or automatic backlog change occurs.
- [ ] The summary gives specified and found counts separately.

---

## Protocol Compliance

- [ ] Resolve the code root before scanning. Mark unknown counts explicitly and avoid division by zero.
