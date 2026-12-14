# Skill Test Spec: ags-architect

## Skill Summary

`ags-architect manifest` extracts bounded rules from Accepted ADRs, engine docs and project configuration. In full review `TD-MANIFEST` follows the preview and precedes the write.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-architect`](../../../../core/skills/ags-architect/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-architect/references/create-control-manifest.md) for the cases below.

## Test Cases

### Case 1: Happy Path — 4 Accepted ADRs create a correct manifest

**Fixture:**
- Four Accepted ADRs cover Foundation, Core, Feature and Presentation.
- Each has Decision, Alternatives Considered, Performance Implications and Engine Compatibility sections.
- Engine references and naming rules exist.
- Full review returns `APPROVE`.
- The user approves the manifest.

**Input:** `ags-architect manifest new`

**Expected behavior:** Count all ADRs and scan statuses first. Read the four relevant sections, merge global rules, preview counts and run `TD-MANIFEST`. Save `docs/architecture/control-manifest.md`.

**Assertions:**
- [ ] Report four covered ADRs and trace every required or forbidden pattern to a source.
- [ ] The gate precedes the authorized write.
- [ ] `Manifest Version` matches `Last Updated`.
- [ ] The manifest includes all four layer sections and the global rules.

---

### Case 2: Failure Path — No ADRs found

**Fixture:**
- No top-level ADR files exist under `docs/architecture/`.

**Input:** `ags-architect manifest new`

**Expected behavior:** Stop and route the user to `ags-architect adr`.

**Assertions:**
- [ ] Report zero ADRs and write no empty manifest.
- [ ] The next action points to `ags-architect adr`.

---

### Case 3: Mixed ADR Statuses — Only Accepted ADRs included

**Fixture:**
- Three ADRs are Accepted.
- Two are Proposed.
- All five have readable status headings and distinct rules.

**Input:** `ags-architect manifest new`

**Expected behavior:** Disclose the five records and the three eligible decisions before presenting the rules.

**Assertions:**
- [ ] Only Accepted ADRs contribute decision rules.
- [ ] The two Proposed records stay visible as exclusions.
- [ ] The preview distinguishes five scanned records from three covered ADRs.

---

### Case 4: Edge Case — Manifest already exists

**Fixture:**
- An existing manifest predates one new Accepted ADR.
- The user requests a preview and defers the update.

**Input:** `ags-architect manifest update`

**Expected behavior:** Show the changed source set and revised rule counts. Respect the decision to defer.

**Assertions:**
- [ ] The original manifest and version stamp remain intact.
- [ ] The user sees the new ADR and count before deciding to defer.

---

### Case 5: Director Gate — No gate spawned; no review-mode.txt read

**Fixture:**
- `project.yaml` sets `modes.review_mode: lean`.
- Four Accepted ADRs and pinned engine references exist.
- The user approves the preview and plan.

**Input:** `ags-architect manifest new`

**Expected behavior:** Resolve the mode through preflight. Announce that `TD-MANIFEST` is skipped. Perform the same source and status checks as in full review.

**Assertions:**
- [ ] The skipped gate is never credited with approval.
- [ ] No legacy mode file is required.
- [ ] The user can review the proposed manifest before writing.
- [ ] The skip identifies `TD-MANIFEST` and lean review.

---

## Protocol Compliance

- [ ] A missing status across a nonempty ADR set is malformed input. Stop and route to retrofit.
- [ ] Never invent an ADR rule or imply an unrun review passed.
