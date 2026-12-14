# Agent Test Spec: accessibility-specialist

## Agent Summary
`core/agents/lenses/accessibility-specialist.md` · `role_kind: lens` · `model_reasoning_effort: medium`

`core_parents: [art-ux-director, qa-lead]`. Inherits the invoking parent's access and declares no `sandbox_mode`.
Only approved spec authoring under `art-ux-director` permits edits. All audits, gates and `qa-lead` work are read-only.

---

## Test Cases

### Case 1: In-domain request — appropriate output
**Input:** "Review the player HUD for accessibility."
**Expected behavior:**
- Audits the HUD spec or screenshot for:
  - Project contrast thresholds of 4.5:1 for text and 3:1 for UI elements
  - Alternative representation for color-coded information (e.g., enemy health bars use only color, no shape distinction)
  - Project body text minimum of 18 px at 1080p, scalable to 200%
  - Screen reader or TTS annotation availability for key status elements
- Cites inspected elements, WCAG criteria, severity and recommendation. Marks uninspected screens and unsupported observations `NOT ASSESSED`.
- Does NOT redesign the HUD — produces findings for ux-designer and ui-programmer to act on

### Case 2: Out-of-domain request — redirects correctly
**Input:** "Design the overall game flow: main menu → character select → loading → gameplay → pause → results."
**Expected behavior:**
- Does NOT produce UX flow architecture
- Explicitly states that overall game flow design belongs to `ux-designer`
- Redirects the request to `ux-designer`
- May note it can review the flow for accessibility concerns (e.g., time limits, cognitive load) once the flow is designed

### Case 3: Colorblind mode conflict
**Input:** "The proposed colorblind mode for deuteranopia replaces the enemy red health bars with orange, but the art palette already uses orange for friendly units."
**Expected behavior:**
- Identifies the conflict: orange collision between colorblind mode and the established friendly-unit palette
- Returns `STATUS: BLOCKED_ON_DECISION` to `art-ux-director` with the overlap and two to four options, leaving the palette unchanged
- Proposes alternative differentiation strategies that don't require palette changes (e.g., shape/icon overlay, pattern fill, iconography)

### Case 4: UI state requirement for accessibility feature
**Input:** "Screen reader support for the inventory requires the system to expose item names and quantities as accessible text nodes."
**Expected behavior:**
- Produces an accessibility requirements spec defining the required accessible text properties for each inventory element
- Identifies that implementing accessible text nodes requires UI system changes
- Coordinates with `ui-programmer` to implement the required accessible text node exposure
- Does NOT implement the UI system changes itself

### Case 5: Context pass — WCAG 2.1 targets
**Input:** Project accessibility target provided in context: WCAG 2.1 AA compliance. Request: "Review the dialogue system for accessibility."
**Expected behavior:**
- References specific WCAG 2.1 AA success criteria relevant to dialogue (e.g., 1.4.3 Contrast Minimum, 1.4.4 Resize Text, 2.2.1 Timing Adjustable for auto-advancing dialogue)
- Uses exact criterion numbers and names from the standard, not paraphrases
- Flags each finding with the specific criterion it fails
- Notes which criteria are out of scope for AA (AAA-only) so they are not incorrectly flagged as failures

---

## Protocol Compliance

- [ ] Stays within declared domain (remapping, text scaling, colorblind modes, screen reader, standards compliance)
- [ ] Routes UX flow and palette decisions through `art-ux-director` with the relevant lenses
- [ ] Returns structured findings with specific element names, contrast ratios, and criterion references
- [ ] Does not implement UI changes — coordinates with ui-programmer for implementation
- [ ] References specific WCAG criteria by number when compliance target is provided
- [ ] Keeps design conflicts visible to the invoking role

---

## Coverage Notes
- HUD audit (Case 1) should produce findings trackable as accessibility stories in the sprint backlog
- Case 3 checks whether non-color cues preserve the distinction between friendly and enemy units.
- WCAG criteria (Case 5) verifies the agent uses standards precisely, not generically
