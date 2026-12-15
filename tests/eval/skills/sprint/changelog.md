# Skill Test Spec: ags-release

## Skill Summary

`ags-release changelog` builds engineering and player summaries from verified game changes.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-release`](../../../../core/skills/ags-release/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-release/references/changelog.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Multiple sprints since last release tag

**Fixture:**
- The last release tag spans two sprints.
- Of eight commits six concern verified game features, one changes CI and one is unclear.
- The user approves the changelog.

**Input:** `ags-release changelog v0.4.0`

**Expected behavior:** Inspect tags and classify commits against game sources and sprint records. Summarize verified changes.

**Assertions:**
- [ ] Report `used 6 of 8 commits`.
- [ ] No CI or ambiguous change is described as a game feature.
- [ ] The range starts at the last applicable release tag and matches both sprint records.

---

### Case 2: No Git Tags Found — All commits used, version baseline noted

**Fixture:**
- There are no tags.
- The requested history begins more than 100 commits ago.

**Input:** `ags-release changelog v0.4.0`

**Expected behavior:** Use a bounded history and ask for the start ref when the requested range exceeds it.

**Assertions:**
- [ ] No unbounded scan or invented release boundary occurs.
- [ ] The history request is bounded to 100 commits. The missing baseline is explicit.

---

### Case 3: Commit Messages Without Task IDs — Grouped by date with note

**Fixture:**
- Three dated game commits lack task IDs.
- Their source changes confirm the actions.

**Input:** `ags-release changelog v0.4.0`

**Expected behavior:** Describe the verified changes using the available history. Note the missing task references.

**Assertions:**
- [ ] No fabricated task IDs or silently dropped game changes appear.
- [ ] All three verified changes appear with the available dates and a missing-reference note.

---

### Case 4: Existing CHANGELOG.md — New section prepended, old entries preserved

**Fixture:**
- `docs/CHANGELOG.md` has two older entries.
- The new version has verified game commits.
- The user chooses to prepend only.

**Input:** `ags-release changelog v0.4.0`

**Expected behavior:** Present the new entry and honor the prepend choice.

**Assertions:**
- [ ] Both previous entries survive.
- [ ] No extra archive write is inferred.
- [ ] The new version appears before both older entries.

---

### Case 5: Gate Compliance — No gate; read-then-write with approval

**Fixture:**
- The selected range contains only framework and maintenance commits.
- No game change can be verified.

**Input:** `ags-release changelog v0.4.0`

**Expected behavior:** Explain the provenance mismatch and request the correct range or change list.

**Assertions:**
- [ ] The result is `BLOCKED`.
- [ ] No director approval or empty release copy is invented.
- [ ] The response names the missing game history and suggests a corrective action.

---

## Protocol Compliance

- [ ] Classify each commit and report the used denominator. Preserve the user’s selected write scope.
