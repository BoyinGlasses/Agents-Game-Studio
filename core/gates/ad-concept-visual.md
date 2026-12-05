> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# AD-CONCEPT-VISUAL — Visual Identity Anchor

Core role: `art-ux-director` | Lens role: `art-director` | Model effort: `medium` | Domain: Visual identity, art bible, visual production readiness

**Trigger**: After game pillars are locked (`ags-ideate` brainstorm Phase 4), in parallel with CD-PILLARS

**Context to pass**:
- Game concept (elevator pitch, core fantasy, unique hook)
- Full pillar set with names, definitions, and design tests
- Target platform (if known)
- Any reference games or visual touchstones mentioned by the user

**Prompt**:
> "Based on these game pillars and core concept, propose 2-3 distinct visual identity
> directions. For each direction provide: (1) a one-line visual rule that could guide
> all visual decisions (e.g., 'everything must move', 'beauty is in the decay'), (2)
> mood and atmosphere targets, (3) shape language (sharp/rounded/organic/geometric
> emphasis), (4) color philosophy (palette direction, what colors mean in this world).
> Be specific — avoid generic descriptions. One direction should directly serve the
> primary design pillar. Name each direction. Recommend which best serves the stated
> pillars and explain why."

**Verdicts**: CONCEPTS / STRONG / CONCERNS / REJECT / NOT ASSESSED *(precedence: `REJECT > CONCERNS > NOT ASSESSED > STRONG/CONCEPTS`)*

**Special Handling**:
- Strictly read-only gate evaluation: never mutate files under inspection; emit `AD-CONCEPT-VISUAL: <VERDICT>` on line 1.
- Return `NOT ASSESSED` (ranking above pass/ready and below concerns/reject) whenever required context files, measurements, or upstream artifacts are missing or unread.
