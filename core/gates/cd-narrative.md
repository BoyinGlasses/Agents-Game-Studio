> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# CD-NARRATIVE — Narrative Consistency Check

Core role: `creative-director` | Model effort: `high` | Domain: Vision, pillars, player experience

**Trigger**: After narrative GDDs, lore documents, dialogue specs, or world-building
documents are authored (`ags-team` narrative, `ags-gdd` design-system for story systems, writer
deliverables)

**Context to pass**:
- Document file path(s)
- Game pillars
- Narrative direction brief or tone guide (if exists at `design/narrative/`)
- Any existing lore that the new document references

**Prompt**:
> "Review this narrative content for consistency with the game's pillars and
> established world rules. Does the tone match the game's established voice? Are
> there contradictions with existing lore or world-building? Does the content serve
> the player experience pillar? Return APPROVE, CONCERNS [specific inconsistencies],
> or REJECT [contradictions that break the narrative foundation]."

**Verdicts**: APPROVE / CONCERNS / REJECT / NOT ASSESSED *(precedence: `REJECT > CONCERNS > NOT ASSESSED > APPROVE`)*

**Special Handling**:
- Strictly read-only gate evaluation: never mutate files under inspection; emit `CD-NARRATIVE: <VERDICT>` on line 1.
- Return `NOT ASSESSED` (ranking above pass/ready and below concerns/reject) whenever required context files, measurements, or upstream artifacts are missing or unread.
