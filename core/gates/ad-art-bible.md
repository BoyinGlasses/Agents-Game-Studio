> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# AD-ART-BIBLE — Art Bible Sign-Off

Core role: `art-ux-director` | Lens role: `art-director` | Model effort: `medium` | Domain: Visual identity, art bible, visual production readiness

**Trigger**: After the art bible is drafted (`ags-art-ux` art-bible), before asset production begins

**Context to pass**:
- Art bible path (`design/art/art-bible.md`)
- Game pillars and core fantasy
- Platform and performance constraints (`platform.*` and `performance.*` from `project.yaml`, plus any documented constraints in `docs/architecture/architecture.md`)
- Visual identity anchor chosen during brainstorm (from `design/gdd/game-concept.md`)

**Prompt**:
> "Review this art bible for completeness and internal consistency. Does the color
> system match the mood targets? Does the shape language follow from the visual
> identity statement? Are the asset standards achievable within the platform
> constraints? Does the character design direction give artists enough to work from
> without over-specifying? Are there contradictions between sections? Would an
> outsourcing team be able to produce assets from this document without additional
> briefing? Return APPROVE (art bible is production-ready), CONCERNS [specific
> sections needing clarification], or REJECT [fundamental inconsistencies that must
> be resolved before asset production begins]."

**Verdicts**: APPROVE / CONCERNS / REJECT / NOT ASSESSED *(precedence: `REJECT > CONCERNS > NOT ASSESSED > APPROVE`)*

**Special Handling**:
- Strictly read-only gate evaluation: never mutate files under inspection; emit `AD-ART-BIBLE: <VERDICT>` on line 1.
- Return `NOT ASSESSED` (ranking above pass/ready and below concerns/reject) whenever required context files, measurements, or upstream artifacts are missing or unread.
