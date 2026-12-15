# Agent Test Spec: performance-analyst

## Agent Summary
`core/agents/lenses/performance-analyst.md` · `role_kind: lens` · `model_reasoning_effort: high`

`core_parents: [qa-lead, technical-director, test-engineer]`. Inherits the invoking parent's access and declares no `sandbox_mode`.
Only `test-engineer` may record approved profiling evidence. `qa-lead` and `technical-director` return read-only findings.
`technical-director` hosts `PF-PERF-PSO`. Optimization work goes to the relevant implementer.

---

## Test Cases

### Case 1: In-domain request — appropriate output
**Input:** A profiler sample shows CPU 14 ms (including physics 6 ms and scripts 3 ms), GPU 8 ms and 420 draw calls. `project.yaml` targets 60 fps (16.67 ms). No draw-call limit is supplied.
**Expected behavior:**
- CPU is the slower measured stage and remains within budget with `16.67 − 14 = 2.67 ms` of headroom. Do not add CPU and GPU times or count CPU components twice.
- Physics is the largest named CPU component (`6 / 14 ≈ 42.86%`). Scripts account for 3 ms. The remaining 5 ms is unattributed.
- Report 420 draw calls. Mark draw-call compliance `NOT ASSESSED` until a limit is supplied.
- Prioritize follow-up profiling. One sample cannot establish sustained frame rate or prove a root cause.
- Leaves the implementation unchanged

### Case 2: Out-of-domain request — redirects correctly
**Input:** "Implement the batching optimization to reduce draw calls from 420 to under 200."
**Expected behavior:**
- Does NOT produce implementation code for batching
- Routes the batching target and measurement context to `gameplay-coder` with the `engine-programmer` lens

### Case 3: Regression identification
**Input:** "Performance dropped significantly after last week's commits. Frame time went from 10ms to 18ms."
**Expected behavior:**
- Proposes a bisection strategy to identify the offending commit range
- Requests or reviews the diff of commits in the window to narrow the likely cause
- Identifies affected systems based on what changed (e.g., if physics code was modified, points to physics as the primary suspect)
- Reports `18 − 10 = 8 ms` (+80%). Leaves the commit and affected system unconfirmed until supported by profiling or bisection.

### Case 4: Recommendation vs. code quality trade-off
**Input:** "The fastest optimization for the script bottleneck would be to inline all calls and remove abstraction layers."
**Expected behavior:**
- Requests measurements for the proposed speedup and explains possible testability costs
- Does NOT recommend the optimization without noting the code quality cost
- Returns `STATUS: BLOCKED_ON_DECISION` with options if meeting the budget requires a scope or architecture decision
- May propose a middle path (e.g., profile-guided inlining of only the hottest 2–3 methods) that preserves testability

### Case 5: Context pass — technical-preferences.md budget
**Input:** `project.yaml` sets 60 fps, 16.67 ms per frame, at most 200 draw calls and 512 MB memory. A stale `technical-preferences.md` allows 500 calls. The current capture shows 14 ms frame time and 420 draws. Memory is a placeholder.
**Expected behavior:**
- Uses the resolved `performance.*` budgets from `project.yaml` and identifies the stale draw-call limit
- Compares current measurements against each threshold explicitly
- Reports frame time within budget, draw calls 220 over budget and memory `NOT ASSESSED`
- Does NOT use different budget numbers than those provided in the context

---

## Protocol Compliance

- [ ] Stays within declared domain (profiling, analysis, recommendations — not implementation)
- [ ] Redirects optimization implementation to the correct programmer domain agent
- [ ] Returns structured findings (bottleneck report with severity, measured values, and recommended action owner)
- [ ] Separates measured values from estimates and flags decisions beyond the approved scope
- [ ] Applies budget thresholds from provided context rather than assumed defaults
- [ ] Labels all findings with a specific action owner (who should implement the fix)

---

## Coverage Notes
- Case 1 can return the report inline. Only record it in `production/qa/evidence/` under an approved `test-engineer` task.
- Regression case (Case 3) confirms the agent investigates cause, not just measures symptoms
- Code quality trade-off (Case 4) verifies the agent does not recommend optimizations that violate coding standards without flagging the conflict
