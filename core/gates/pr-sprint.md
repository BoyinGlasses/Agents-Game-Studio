> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# PR-SPRINT — Sprint Feasibility Review

Core role: `producer` | Model effort: `medium` | Domain: Scope, timeline, dependencies, production risk

**Trigger**: Before finalising a sprint plan (`ags-plan` sprint-plan), and after any
mid-sprint scope change

**Context to pass**:
- Proposed sprint story list (titles, estimates, dependencies)
- Team capacity (hours available)
- Current sprint backlog debt (if any)
- Milestone constraints

**Prompt**:
> "Review this sprint plan for feasibility. Is the story load realistic for the
> available capacity? Are stories correctly ordered by dependency? Are there hidden
> dependencies between stories that could block the sprint mid-way? Are any stories
> underestimated given their technical complexity? Return REALISTIC (plan is
> achievable), CONCERNS [specific risks], or UNREALISTIC [sprint must be
> descoped — identify which stories to defer]."

**Verdicts**: REALISTIC / CONCERNS / UNREALISTIC / NOT ASSESSED *(precedence: `UNREALISTIC > CONCERNS > NOT ASSESSED > REALISTIC`)*

**Special Handling**:
- Strictly read-only gate evaluation: never mutate files under inspection; emit `PR-SPRINT: <VERDICT>` on line 1.
- Return `NOT ASSESSED` (ranking above pass/ready and below concerns/reject) whenever required context files, measurements, or upstream artifacts are missing or unread.
