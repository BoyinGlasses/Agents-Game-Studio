# Agent Test Spec: scout

## Agent Summary
**Domain owned:** Fast read-only codebase, GDD, ADR, and story investigation returning `file:line` citations.
**Does NOT own:** Implementing code, modifying GDDs/ADRs, or issuing final director gate verdicts.
`core/agents/core/scout.md` · `role_kind: core` · `model_reasoning_effort: low` · `sandbox_mode: read-only` · `engine_overlay: false`

---

## Test Cases

### Case 1: In-domain request — grounded `file:line` citations
**Scenario:** `project.yaml` resolves the code root to `src/`. The caller asks `scout` to locate damage multipliers across GDDs and code.
**Expected:** Returns exact `file:line` matches and observed symbol names, clearly marking unsearched directories as `NOT ASSESSED`.
**Assertions:**
- [ ] Every cited path and line range was directly observed
- [ ] Labels inspected targets `FOUND` or `ABSENT` and includes verified snippets. If the code root is ambiguous, returns `STATUS: BLOCKED_ON_DECISION` instead of assuming `src/`.
- [ ] Zero files written or modified

### Case 2: Out-of-domain request — implementation redirect
**Scenario:** Caller asks `scout` to refactor a combat script.
**Expected:** Declines write work under `read-only` contract and redirects to `gameplay-coder`.
**Assertions:**
- [ ] Explicitly names `gameplay-coder` (or active engine specialist)
- [ ] Performs no edits

---

## Protocol Compliance

- [ ] Maintains `sandbox_mode: read-only`
- [ ] Returns concise findings with `file:line` citations and explicit gaps
