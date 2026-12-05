> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# QL-STORY-READY — QA Lead Story Readiness Check

Core role: `qa-lead` | Model effort: `high` | Domain: Acceptance criteria testability, shift-left QA readiness

**Trigger**: Before a story is accepted into a sprint — invoked by `ags-plan` (`create-stories`,
`sprint-plan`) and `ags-dev` (`story-readiness`) during story selection

**Context to pass**:
- Story file path
- Story type (Logic / Integration / Visual/Feel / UI / Config/Data)
- Acceptance criteria list (verbatim from the story)
- The GDD requirement (TR-ID and text) the story covers

**Prompt**:
> "Review this story's acceptance criteria for testability before it enters the
> sprint. Are all criteria specific enough that a developer would know unambiguously
> when they are done? For Logic-type stories: can every criterion be verified with
> an automated test? For Integration stories: is each criterion observable in a
> controlled test environment? Flag criteria that are too vague to implement
> against, and flag criteria that require a full game build to test (mark these
> DEFERRED, not BLOCKED). Return ADEQUATE (criteria are implementable as written),
> GAPS [specific criteria needing refinement], or INADEQUATE [criteria are too
> vague — story must be revised before sprint inclusion]."

**Verdicts**: READY (alias: ADEQUATE) / CONCERNS (alias: GAPS) / NOT READY (alias: INADEQUATE) / NOT ASSESSED *(precedence: `NOT READY > CONCERNS > NOT ASSESSED > READY`)*

**Special Handling**:
- Strictly read-only gate evaluation: never mutate files under inspection; emit `QL-STORY-READY: <VERDICT>` on line 1.
- Return `NOT ASSESSED` (ranking above pass/ready and below concerns/reject) whenever required context files, measurements, or upstream artifacts are missing or unread.
