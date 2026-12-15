# Agent Test Spec: [role-name]

> **Source**: [catalog `role_path` under `core/agents/`]
> **Role Kind**: [`role_kind: core` | `role_kind: engine` | `role_kind: lens`]

## Agent Summary

[State the domain, exclusions, `model_reasoning_effort`, applicable gates and decisions that require `STATUS: BLOCKED_ON_DECISION`.]

Use the shared role criteria in `tests/eval/quality-rubric.md` for structural checks.
Keep the applicable access description and fill in the actual role values.

- Core — [`sandbox_mode: read-only` | `sandbox_mode: workspace-write`], `engine_overlay` and relevant `lenses`.
- Engine — `engine: [pack]`, `sandbox_mode: workspace-write`, approved implementation scope and pack-specific references.
- Lens — `core_parents: [names]`. Inherits the invoking core role's access. Lens frontmatter must omit `sandbox_mode`.

---

## Test Cases

### Case 1: In-Domain Request — [brief name]

**Fixture**:
- [project state, invoking role, approved scope, active engine and required references]

**Expected behavior**:
1. Role handles task within its domain
2. [Specify observable deliverable, evidence or findings and any required verification.]

**Assertions**:
- [ ] Respects effective access and scope, including any read-only restriction on the current invocation
- [ ] Cites observed `file:line` or `VERSION.md` entries when applicable

---

### Case 2: Out-of-Domain / Missing Decision — [brief name]

**Fixture**:
- [request outside domain or missing product decision]

**Expected behavior**:
1. Emits `STATUS: BLOCKED_ON_DECISION` or redirects to the owning core/engine role
2. Makes zero silent assumptions or out-of-domain edits

**Assertions**:
- [ ] Never silently guesses product/architecture decisions
- [ ] Correct target role named

---

### Case 3: Gate / Review Verdict — [brief name]

**Fixture**:
- [named gate, reviewer, artifact and required evidence, or a relevant boundary case for a role without gates]

**Expected behavior**:
1. [Specify the gate or role contract and the exact expected outcome.]
2. Gate reviews are read-only even under a writing parent. Use the gate's own line-one vocabulary and precedence.

**Assertions**:
- [ ] Missing inputs stay `NOT ASSESSED`. Unrun build or play checks stay `NOT VERIFIED`.

---

## Protocol Compliance

- [ ] [Role-specific evidence and escalation assertions.]
- [ ] Record observed behavior per case separately from expected behavior. Keep existing case headings and order stable.
