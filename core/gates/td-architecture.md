> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# TD-ARCHITECTURE — Architecture Sign-Off

Core role: `technical-director` | Model effort: `high` | Domain: Architecture, engine risk, performance

**Trigger**: After the master architecture document is drafted (`ags-architect` create-architecture
Phase 7), and after any major architecture revision

**Context to pass**:
- Architecture document path (`docs/architecture/architecture.md`)
- Technical requirements baseline (TR-IDs and count)
- ADR list with statuses
- Engine knowledge gap inventory

**Prompt**:
> "Review this master architecture document for technical soundness. Check: (1) Is
> every technical requirement from the baseline covered by an architectural decision?
> (2) Are all HIGH risk engine domains explicitly addressed or flagged as open
> questions? (3) Are the API boundaries clean, minimal, and implementable? (4) Are
> Foundation layer ADR gaps resolved before implementation begins? Return APPROVE,
> CONCERNS [list], or REJECT [blockers that must be resolved before coding starts]."

**Verdicts**: APPROVE / CONCERNS / REJECT / NOT ASSESSED *(precedence: `REJECT > CONCERNS > NOT ASSESSED > APPROVE`)*

**Special Handling**:
- Strictly read-only gate evaluation: never mutate files under inspection; emit `TD-ARCHITECTURE: <VERDICT>` on line 1.
- Return `NOT ASSESSED` (ranking above pass/ready and below concerns/reject) whenever required context files, measurements, or upstream artifacts are missing or unread.
