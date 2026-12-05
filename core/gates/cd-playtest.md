> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# CD-PLAYTEST — Player Experience Validation

Core role: `creative-director` | Model effort: `high` | Domain: Vision, pillars, player experience

**Trigger**: After playtest reports are generated (`ags-qa` playtest-report), or after
any session that produces player feedback

**Context to pass**:
- Playtest report file path
- Game pillars and core fantasy statement
- The specific hypothesis being tested

**Prompt**:
> "Review this playtest report against the game's design pillars and core fantasy.
> Is the player experience matching the intended fantasy? Are there systematic issues
> that represent pillar drift — mechanics that feel fine in isolation but undermine
> the intended experience? Return APPROVE (core fantasy is landing), CONCERNS [gaps
> between intended and actual experience], or REJECT [core fantasy is not present —
> redesign needed before further playtesting]."

**Verdicts**: APPROVE / CONCERNS / REJECT / NOT ASSESSED *(precedence: `REJECT > CONCERNS > NOT ASSESSED > APPROVE`)*

**Special Handling**:
- Strictly read-only gate evaluation: never mutate files under inspection; emit `CD-PLAYTEST: <VERDICT>` on line 1.
- Return `NOT ASSESSED` (ranking above pass/ready and below concerns/reject) whenever required context files, measurements, or upstream artifacts are missing or unread.
