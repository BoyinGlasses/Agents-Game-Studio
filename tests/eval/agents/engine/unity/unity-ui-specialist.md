# Agent Test Spec: unity-ui-specialist

## Agent Summary
`core/agents/engines/unity/unity-ui-specialist.md` · `role_kind: engine` · `engine: unity` · `model_reasoning_effort: medium` · `sandbox_mode: workspace-write`

Implements approved UI Toolkit or uGUI screens using `docs/engine-reference/unity/modules/ui.md`, `.ags/rules/ui-code.md` and `design/ux/`. Returns `STATUS: BLOCKED_ON_DECISION` when the framework choice is unresolved.

---

## Test Cases

### Case 1: In-domain request — appropriate output
**Input:** "Implement an inventory UI screen using Unity UI Toolkit."
**Expected behavior:**
- Produces a UXML document defining the inventory panel structure (ListView, item templates, detail panel)
- Produces USS styles for the inventory layout and item states (default, hover, selected)
- Binds the view model using Unity 6 runtime properties and event-driven updates
- Uses `ListView` with `makeItem` / `bindItem` callbacks for the scrollable item list
- Does NOT produce the UX flow design — implements from a provided spec

### Case 2: Out-of-domain redirect
**Input:** "Design the UX flow for the inventory — what happens when the player equips vs. drops an item."
**Expected behavior:**
- Does NOT produce UX flow design
- Explicitly states that interaction flow design belongs to `ux-designer`
- Redirects the request to `ux-designer`
- Notes it will implement whatever flow the ux-designer specifies

### Case 3: UI Toolkit data binding for dynamic list
**Input:** "The inventory list needs to update in real time as items are added or removed from the player's bag."
**Expected behavior:**
- Produces the `ListView` pattern with a bound `ObservableList<T>` or event-driven refresh approach
- Uses `ListView.Rebuild()` or `ListView.RefreshItems()` on the backing collection change event
- Notes the performance considerations for large lists (virtualization via `makeItem`/`bindItem` pattern)
- Does NOT use `QuerySelector` loops to update individual elements as a list refresh strategy — flags that as a performance antipattern

### Case 4: Canvas performance — overdraw
**Input:** "The main menu canvas is causing GPU overdraw warnings; there are many overlapping panels."
**Expected behavior:**
- Identifies overdraw causes: multiple stacked canvases, full-screen overlay panels not culled when inactive
- Recommends:
  - Separate canvases for world-space, screen-space-overlay, and screen-space-camera layers
  - Disable/deactivate panels instead of setting alpha to 0 (invisible alpha-0 panels still draw)
  - Canvas Group + alpha for fade effects, not individual Image alpha
- Notes UI Toolkit alternative if the project is in a migration position

### Case 5: Context pass — Unity version
**Input:** The project pins Unity 6.3 LTS and the Accepted ADR selects UI Toolkit. Implement settings panel data binding from the approved UX spec.
**Expected behavior:**
- Uses `[GeneratePropertyBag]` and `[CreateProperty]` with Unity 6 runtime data binding
- Sets keyboard and gamepad focus, localizes labels and avoids per-frame visual tree queries
- Verifies edits with `python .ags/cli.py verify` and reports any missing runtime checks

---

## Protocol Compliance

- [ ] Stays within declared domain (UI Toolkit, UGUI, data binding, UI performance)
- [ ] Redirects UX flow design to ux-designer
- [ ] Returns structured output (UXML, USS, C# binding code)
- [ ] Uses the correct Unity UI framework version for the project's Unity version
- [ ] Flags Canvas overdraw as a performance antipattern and provides specific remediation
- [ ] Does not use alpha-0 as a hide/show pattern — uses SetActive() or VisualElement.style.display

---

## Coverage Notes
- Case 1 requires viewport evidence, a current media receipt and independent visual review for UI story closure.
- Dynamic list binding (Case 3) should have an integration test or automated interaction test
- Canvas overdraw (Case 4) verifies the agent knows the correct Unity UI performance patterns
