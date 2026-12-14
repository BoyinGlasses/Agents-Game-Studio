# Skill Test Spec: ags-<name>

> **Category**: [gate | review | authoring | readiness | story-harness | pipeline | analysis | team | sprint | utility]
> **Priority**: [critical | high | medium | low]
> **Spec written**: [YYYY-MM-DD]

## Skill Summary

[Describe what `ags-<name>` does, sub-modes it consolidates, inputs consumed, and outputs produced.]

---

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../quality-rubric.md) to `core/skills/ags-<name>/SKILL.md`.
S2 requires exactly `name` and `description`. For a spec under `skills/<category>/`, link to
`../../quality-rubric.md` and the active workflow under `../../../../core/skills/ags-<name>/`.

---

## Director Gate & Mode Checks

- **Full mode**: [gates triggered via `.ags/gates/*.md`, e.g. `CD-PHASE-GATE`, `TD-PHASE-GATE`, `PR-PHASE-GATE`, `AD-PHASE-GATE`]
- **Lean mode**: [phase gates only per `modes.workflow` width, or skipped]
- **Solo mode**: [all director gates skipped with explicit `[GATE-ID] skipped — Solo mode` note]
- **N/A**: [if this skill never triggers director gates, explain why]

---

## Test Cases

Preserve existing case headings and order. Append new cases at the end. Give every case a concrete
input with the sub-mode and target, including variants. Identify any intentionally missing argument.
Grade the observed behavior against the assertions. A historical heading, fixture, or expected verdict
is never evidence of execution. Record unverified cases as `NOT ASSESSED`.

### Case 1: Happy Path — [brief name]

**Fixture:**
- [file/condition 1]
- [file/condition 2]

**Input:** `ags-<name> <sub-mode> <target>`

**Expected behavior:**
1. Runs `python .ags/cli.py preflight ags-<name>`
2. [Step 2]
3. [Step 3]

**Assertions:**
- [ ] [Assertion 1]
- [ ] [Assertion 2]
- [ ] [Assertion 3]

---

### Case 2: Failure / Blocked — [brief name]

**Fixture:**
- [missing or invalid condition]

**Input:** `ags-<name> <sub-mode> <target>`

**Expected behavior:**
1. Skill detects the problem deterministically
2. Skill reports `FAIL` / `BLOCKED` (or `NOT ASSESSED` if input class could not be checked)
3. Skill does NOT proceed or fabricate a `PASS`

**Assertions:**
- [ ] Skill stops early or escalates cleanly without silent skips
- [ ] Correct blocker / `NOT ASSESSED` reason displayed

---

### Case 3: Mode Variant / Rigor Scaling — [brief name]

**Fixture:**
- [standard project state]
- [`modes.rigor`, `modes.workflow`, or `workflow_overrides.system_overrides` setting]

**Input:** `ags-<name> <sub-mode> <target>`

**Expected behavior:**
1. [Behavior adapts cleanly to resolved preflight config]

**Assertions:**
- [ ] [Mode-specific assertion]
- [ ] [Skipped checks reported honestly, never collapsed to `PASS`]

---

### Case 4: Edge Case / Story Checkpoint — [brief name]

**Fixture:**
- [boundary condition, scope change, or Player-facing vs Technical story class]

**Input:** `ags-<name> <sub-mode> <target>`

**Expected behavior:**
1. [Handles gracefully; if story workflow, pauses only at Checkpoint #1, Checkpoint #2, or scope/design/engine change]

**Assertions:**
- [ ] [Edge case handled without crash or per-file write-approval prompts]
- [ ] [Player-facing and Mixed stories require a Playtest & Game Feel Tuning Card and play confirmation before acceptance.]

---

## Protocol Compliance

- [ ] Routine approved work proceeds without per-file permission prompts
- [ ] Escalates missing product decisions cleanly and preserves explicit `NOT ASSESSED` / `NOT VERIFIED` honesty
- [ ] Ends with a valid AGS v4 `Next Skill:` handoff (`ags-*`)
