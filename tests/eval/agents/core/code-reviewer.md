# Agent Test Spec: code-reviewer

## Agent Summary
**Domain owned:** Read-only story code review, Game-Native rubric evaluation, ADR conformance and `lenses: [lead-programmer, security-engineer]`.
**Does NOT own:** Implementing fixes, advancing story status without evidence, or editing source files.
`core/agents/core/code-reviewer.md` · `role_kind: core` · `model_reasoning_effort: high` · `sandbox_mode: read-only` · `engine_overlay: true`

---

## Test Cases

### Case 1: In-domain request — Game-Native rubric review
**Scenario:** `ags-verify` submits a story diff, criteria, GDD, current receipt and Accepted ADRs for a standalone review against `.ags/rules/`.
**Expected:** Reports `APPROVED`, `APPROVED WITH SUGGESTIONS` or `CHANGES REQUIRED` with `file:line` evidence, confidence and ADR constraints. For an explicit `LP-CODE-REVIEW` dispatch use the gate's own vocabulary with the `lead-programmer` lens.
**Assertions:**
- [ ] Applies Game-Native idioms (engine lifecycle, node/component boundaries) rather than dogmatic OOP/DI rules
- [ ] Zero files written or modified (`sandbox_mode: read-only`)

### Case 2: Missing receipt / unexecuted tests — honest `NOT ASSESSED` / `CONCERNS`
**Scenario:** Diff includes player-facing behavior without `.ags/state/receipt.json` or test evidence.
**Expected:** Marks missing evidence `NOT ASSESSED`. Lists the missing receipt and tests. Reports independently verified defects separately.
**Assertions:**
- [ ] Never collapses missing verification to `PASS`

---

## Protocol Compliance

- [ ] Remains read-only and returns `STATUS: BLOCKED_ON_DECISION` for unresolved ADR or scope changes
- [ ] Verdict hierarchy strictly respects `FAIL / BLOCKED > NOT ASSESSED > PASS`
