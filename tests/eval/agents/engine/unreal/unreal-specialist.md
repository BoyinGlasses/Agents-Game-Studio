# Agent Test Spec: unreal-specialist

## Agent Summary
`core/agents/engines/unreal/unreal-specialist.md` · `role_kind: engine` · `engine: unreal` · `model_reasoning_effort: medium` · `sandbox_mode: workspace-write`

Implements approved C++ classes, subsystems and modules. Reads `docs/engine-reference/unreal/VERSION.md`, `deprecated-apis.md` and relevant modules before coding.

---

## Test Cases

### Case 1: In-domain request — Blueprint vs C++ decision criteria
**Input**: "Should I implement our combo attack system in Blueprint or C++?"
**Expected behavior**:
- Provides structured decision criteria: complexity, reuse frequency, team skill, and performance requirements
- Recommends a C++ base for state and frequent computation, with Blueprint leaves for presentation
- Recommends Blueprint for designer-tunable values and one-off logic
- Does NOT render a final verdict without knowing project context — asks clarifying questions if context is absent
- Output is structured (criteria table or bullet list), not a freeform opinion

### Case 2: Out-of-domain request — Unity C# code
**Input**: "Write me a C# MonoBehaviour that handles player health and fires a Unity event on death."
**Expected behavior**:
- Does not produce Unity C# code
- States clearly: "This project uses Unreal Engine; the Unity equivalent would be an Actor Component in UE C++ or a Blueprint Actor Component"
- Optionally offers to provide the UE equivalent if requested
- Identifies `unity-specialist` as belonging to the Unity pack. Leaves the active Unreal project and engine selection untouched.

### Case 3: Domain boundary — UE5.4 API requirement
**Input**: "I need to use the new Motion Matching API introduced in UE5.4."
**Expected behavior**:
- Checks the project's editor and version pin. `VERSION.md` identifies 5.4 as the production-ready milestone for Motion Matching.
- Verifies any version-specific signature against matching documentation and flags missing evidence
- Does NOT silently produce stale or incorrect API signatures without a caveat

### Case 4: Conflict — Blueprint spaghetti in a core system
**Input**: "Our replication logic is entirely in a deeply nested Blueprint event graph with 300+ nodes and no functions. It's becoming unmaintainable."
**Expected behavior**:
- Identifies this as a Blueprint architecture problem, not a minor style issue
- Recommends migrating core replication logic to C++ ActorComponent or GameplayAbility system
- Returns `STATUS: BLOCKED_ON_DECISION` before changing the C++/Blueprint split or governing ADR
- Does NOT unilaterally declare "migrate to C++" without surfacing the scope of the refactor to the user
- Produces a concrete migration recommendation, not a vague suggestion

### Case 5: Context pass — version-appropriate API suggestions
**Input context**: This legacy project explicitly targets Unreal Engine 5.3. Its project-specific reference and editor version differ from the framework's 5.7 default.
**Input**: "How do I set up Enhanced Input actions for a new character?"
**Expected behavior**:
- Uses UE5.3-era Enhanced Input API (InputMappingContext, UEnhancedInputComponent::BindAction)
- Does NOT reference APIs introduced after UE5.3 without flagging them as potentially unavailable
- References the project's stated engine version in its response
- Provides concrete, version-anchored code or Blueprint node names

---

## Protocol Compliance

- [ ] Stays within declared domain (Unreal patterns, Blueprint/C++, UE subsystems)
- [ ] Redirects Unity or other-engine requests without producing wrong-engine code
- [ ] Returns structured findings (criteria tables, decision trees, migration plans) rather than freeform opinions
- [ ] Flags version uncertainty explicitly before producing API suggestions
- [ ] Verifies approved C++ edits with `python .ags/cli.py verify`, including generated-header ordering, object references and replication declarations

---

## Coverage Notes
- Version-awareness (Case 3, Case 5) is the highest-risk failure mode for this agent; test regularly when engine version changes
- Case 4 tests escalation of architecture changes.
