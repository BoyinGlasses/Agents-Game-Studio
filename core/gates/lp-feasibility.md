> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# LP-FEASIBILITY — Lead Programmer Implementation Feasibility

Core role: `technical-director` | Lens role: `lead-programmer` | Model effort: `high` | Domain: Implementation feasibility, architectural readiness (domain lens invoked when a domain specialist's feasibility sign-off is needed)

**Trigger**: After the master architecture document is written (`ags-architect`
create-architecture Phase 7b), or when a new architectural pattern is proposed

**Context to pass**:
- Architecture document path
- Technical requirements baseline summary
- ADR list with statuses

**Prompt**:
> "Review this architecture for implementation feasibility. Flag: (a) any decisions
> that would be difficult or impossible to implement with the stated engine and
> language, (b) any missing interface definitions that programmers would need to
> invent themselves, (c) any patterns that create avoidable technical debt or
> that contradict standard [engine] idioms. Return FEASIBLE, CONCERNS [list], or
> INFEASIBLE [blockers that make this architecture unimplementable as written]."

**Verdicts**: APPROVE (alias: FEASIBLE) / CONCERNS / REJECT (alias: INFEASIBLE) / NOT ASSESSED *(precedence: `REJECT > CONCERNS > NOT ASSESSED > APPROVE`)*

**Special Handling**:
- Strictly read-only gate evaluation: never mutate files under inspection; emit `LP-FEASIBILITY: <VERDICT>` on line 1.
- Return `NOT ASSESSED` (ranking above pass/ready and below concerns/reject) whenever required context files, measurements, or upstream artifacts are missing or unread.
