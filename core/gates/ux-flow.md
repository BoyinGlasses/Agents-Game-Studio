> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# UX-FLOW — Player Journey, HUD Readability & Multi-Input UX Gate

Core role: `visual-critic` | Lens role: `ux-designer` | Model effort: `high` | Domain: Screen flows, HUD cognitive load, KBM/gamepad/touch parity, WCAG AA accessibility (independent read-only review)

**Trigger**: During `ags-art-ux` (`ux-review` mode) and Pre-Production UX validation before UI story breakdown

**Context to pass**:
- Target UX specs (`design/ux/*.md`) and `design/ux/player-journey.md` (if present)
- `design/accessibility-requirements.md`
- Active `genres` and `platform.cert_targets` from `project.yaml`

**Prompt**:
> "Review these UX specifications and flows against `design/accessibility-requirements.md`, active genre conventions (e.g., nested tooltips for `rts-4x-sim`, backlog/rollback for `narrative-cozy`, safe-area thumb zones for `mobile-idle-gacha`, world-space `0.5m–3m` UI for `vr-spatial`), and multi-device parity. Can every screen be navigated seamlessly on both Keyboard/Mouse and Gamepad without dead focus traps? Are font sizes (`>= 18px` @ 1080p), contrast (`>= 4.5:1`), and non-color state cues satisfied? Return `APPROVE`, `CONCERNS [friction]`, `REJECT [accessibility/flow blockers]`, or `NOT ASSESSED [missing specs]`."

**Verdicts**: APPROVE / CONCERNS / REJECT / NOT ASSESSED *(precedence: `REJECT > CONCERNS > NOT ASSESSED > APPROVE`)*

**Special Handling**:
- Strictly read-only: never modify UX docs during evaluation; start line 1 with `UX-FLOW: <VERDICT>`.
- Emit `NOT ASSESSED` if target `design/ux/*.md` files are absent or unread.
