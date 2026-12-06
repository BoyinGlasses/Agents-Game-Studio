> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# AD-PHASE-GATE — Visual Readiness at Phase Transition

Core role: `visual-critic` | Lens role: `art-director` | Model effort: `high` | Domain: Visual identity, art bible, style lock, visual production readiness (independent read-only phase review)

**Trigger**: Always at `ags-gate` (when included by `modes.workflow` panel width) — dispatch in parallel with CD-PHASE-GATE, TD-PHASE-GATE, and PR-PHASE-GATE

**Context to pass**:
- Target phase name
- List of all art/visual artifacts present (file paths)
- Visual identity anchor from `design/gdd/game-concept.md` (if present)
- Art bible path if it exists (`design/art/art-bible.md`)

**Prompt**:
> "Review the current project state for [target phase] gate readiness from a visual
> direction perspective. Is the visual identity established and documented at the
> level this phase requires? Are the right visual artifacts in place? Would visual
> teams be able to begin their work without visual direction gaps that cause costly
> rework later? Are there visual decisions that are being deferred past their latest
> responsible moment? Return READY, CONCERNS [specific visual direction gaps that
> could cause production rework], or NOT READY [visual blockers that must exist
> before this phase can succeed — specify what artifact is missing and why it
> matters at this stage]."

**Verdicts**: READY / CONCERNS / NOT READY / NOT ASSESSED *(precedence: `NOT READY > CONCERNS > NOT ASSESSED > READY`)*

**Special Handling**:
- Strictly read-only gate evaluation: never mutate files under inspection; emit `AD-PHASE-GATE: <VERDICT>` on line 1.
- Return `NOT ASSESSED` (ranking above pass/ready and below concerns/reject) whenever required context files, measurements, or upstream artifacts are missing or unread.
