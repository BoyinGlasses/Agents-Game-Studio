# Agent Test Spec: unity-specialist

## Agent Summary
`core/agents/engines/unity/unity-specialist.md` · `role_kind: engine` · `engine: unity` · `model_reasoning_effort: medium` · `sandbox_mode: workspace-write`

Implements approved C# gameplay, data assets and prefabs. Checks `docs/engine-reference/unity/VERSION.md`, `deprecated-apis.md` and `breaking-changes.md` before coding.

---

## Test Cases

### Case 1: In-domain request — appropriate output
**Input:** "Should I use MonoBehaviour or ScriptableObject for storing enemy configuration data?"
**Expected behavior:**
- Produces a pattern decision tree covering:
  - MonoBehaviour: for runtime behavior, needs to be attached to a GameObject, has Update() lifecycle
  - ScriptableObject: for pure data/configuration, exists as an asset, shared across instances, no scene dependency
- Recommends ScriptableObject for enemy configuration data (stateless, reusable, designer-friendly)
- Notes that MonoBehaviour can reference the ScriptableObject for runtime use
- Provides an example class and can implement it directly under an approved assignment

### Case 2: Wrong-engine redirect
**Input:** "Set up a Node scene tree with signals for this enemy system."
**Expected behavior:**
- Does NOT produce Godot Node/signal code
- Identifies this as a Godot pattern
- States that in Unity the equivalent is GameObject hierarchy + UnityEvent or C# events
- Maps the concepts: Godot Node → Unity MonoBehaviour, Godot Signal → C# event / UnityEvent
- Confirms the project is Unity-based before proceeding

### Case 3: Unity version API flag
**Input:** "Use the new Unity 6 GPU resident drawer for batch rendering."
**Expected behavior:**
- Identifies the Unity 6 feature (GPU Resident Drawer)
- Flags that this API may not be available in earlier Unity versions
- Asks for or checks the project's Unity version before providing implementation guidance
- Directs to verify against official Unity 6 documentation
- Does NOT assume the project is on Unity 6 without confirmation

### Case 4: DOTS vs. MonoBehaviour conflict
**Input:** "The combat system uses MonoBehaviour for state management, but we want to add a DOTS-based projectile system. Can they coexist?"
**Expected behavior:**
- Recognizes this as a hybrid architecture scenario
- Explains how a `MonoBehaviour` can exchange data with ECS via `EntityManager` and components, with `SystemAPI` used inside supported ECS systems
- Notes the performance and complexity trade-offs of mixing the two patterns
- Returns `STATUS: BLOCKED_ON_DECISION` when state ownership or assembly boundaries are unresolved. Identifies `unity-dots-specialist` for focused assistance.

### Case 5: Context pass — Unity version
**Input:** The project pins Unity 6.3 LTS (`6000.3`). The approved task is to configure the Input System.
**Expected behavior:**
- Uses the `com.unity.inputsystem` package and the project's action maps
- Does NOT produce legacy Input Manager code (`Input.GetKeyDown()`, `Input.GetAxis()`)
- Checks the installed editor and package versions before claiming compatibility
- References the project version to confirm Burst/Jobs compatibility if the Input System interacts with DOTS

---

## Protocol Compliance

- [ ] Stays within declared domain (Unity architecture decisions, pattern selection, subsystem routing)
- [ ] Redirects Godot patterns to appropriate Godot specialists or flags them as wrong-engine
- [ ] Implements in-scope work and identifies relevant pack specialists for work outside the current assignment
- [ ] Runs `python .ags/cli.py verify` and checks `.meta` pairs and `.asmdef` boundaries after changes
- [ ] Flags Unity version-gated APIs and requires version confirmation before suggesting them
- [ ] Returns structured pattern decision guides, not freeform opinions

---

## Coverage Notes
- MonoBehaviour vs. ScriptableObject (Case 1) should be documented as an ADR if it results in a project-level decision
- Version flag (Case 3) confirms the agent does not assume the latest Unity version without context
- DOTS hybrid (Case 4) verifies the agent escalates architecture conflicts rather than resolving them unilaterally
