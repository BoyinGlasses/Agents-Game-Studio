# Skill Test Spec: ags-release

## Skill Summary

`ags-release patch-notes` prepares player-facing notes for a specified version from verified changes.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-release`](../../../../core/skills/ags-release/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-release/references/patch-notes.md) for the cases below.

## Test Cases

### Case 1: Happy Path — Changelog filtered to player-facing entries

**Fixture:**
- The v0.4.0 changelog and game history confirm a new harbor and a fixed menu freeze.
- A CI update and internal task numbers also appear.

**Input:** `ags-release patch-notes v0.4.0`

**Expected behavior:** Verify game provenance and describe the harbor and menu fix in player language.

**Assertions:**
- [ ] The player notes contain neither maintenance details nor internal IDs.
- [ ] The copy covers both the new harbor and the fixed freeze in plain language.

---

### Case 2: No Changelog Found — Directed to run ags-release first

**Fixture:**
- No changelog, sprint evidence, explicit change list or verified game commits exist for v0.4.0.

**Input:** `ags-release patch-notes v0.4.0`

**Expected behavior:** Request the correct history or an explicit list and recommend `ags-release changelog`.

**Assertions:**
- [ ] The result is `BLOCKED`.
- [ ] No invented notes or publication occurs.
- [ ] The next action identifies the changelog sub-mode and requires game-specific sources.

---

### Case 3: Tone Guidance from Design Folder — Incorporated into output

**Fixture:**
- The design guidance uses friendly harbor language.
- The verified change fixes lost bait on canceled casts.

**Input:** `ags-release patch-notes v0.4.0`

**Expected behavior:** Explain the fix in the established project voice.

**Assertions:**
- [ ] The wording stays faithful to the fix and makes no unsupported promises.
- [ ] The player impact describes bait preservation in the project’s established voice.

---

### Case 4: Patch Note Template Exists — Used instead of generated structure

**Fixture:**
- An approved patch-note layout and verified change list exist.
- The user requests a brief post.

**Input:** `ags-release patch-notes v0.4.0 --style brief`

**Expected behavior:** Use the approved layout and keep the wording brief.

**Assertions:**
- [ ] The draft identifies the version and player impact without invented feature sections.
- [ ] The existing layout and requested brief style are both respected.

---

### Case 5: Gate Compliance — No gate; community-manager is separate

**Fixture:**
- The game history is verified.
- The user authorizes the draft and its archive only.

**Input:** `ags-release patch-notes v0.4.0`

**Expected behavior:** Present the draft and record approved notes under `docs/patch-notes/`.

**Assertions:**
- [ ] No formal stage gate, storefront update or public announcement occurs.
- [ ] The approved version file is `docs/patch-notes/v0.4.0.md`.

---

## Protocol Compliance

- [ ] Only verified game changes enter player copy. Draft approval never implies release authorization.
