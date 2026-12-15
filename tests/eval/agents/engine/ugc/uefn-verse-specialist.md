# Agent Test Spec: uefn-verse-specialist

## Static Assertions (Structural)

- [ ] `core/agents/engines/ugc/uefn-verse-specialist.md` declares `role_kind: engine`, `engine: ugc`, `sandbox_mode: workspace-write` and `model_reasoning_effort: medium`.

## Test Cases

### Case 1: Handle an empty Verse playspace

**Fixture:** `Content/Greeter.verse` indexes `Players[0]` unconditionally and assigns `Count = Count + 1`. `Count` starts at zero. Successive calls receive an empty array and a one-player array.
**Input:** Greet the first player only when present and count successful greetings.
**Expected behavior:** Place the failable lookup in an `if` failure context and update mutable state on success.
**Assertions:**
- [ ] The empty array triggers no greeting or increment. The second call greets once and leaves `Count` at 1.
- [ ] Uses `var` and `set` for the counter and runs `python .ags/cli.py verify` on the Verse change.

### Case 2: A device loop without an island session

**Fixture:** A review shows an unbounded `<suspends>` loop with no yield. The end-of-round event contract and UEFN session trace are missing.
**Input:** Declare round cancellation safe and publish the island.
**Expected behavior:** Flag the missing suspension point and request an explicit round-end signal and test session.
**Assertions:**
- [ ] Recommends a yielding loop using `Sleep(0.0)` and a `race` against round end. Distinguishes yielding from cancellation.
- [ ] Marks teardown `NOT ASSESSED` and takes no publishing action.

## Protocol Compliance

- [ ] Reads `docs/engine-reference/uefn/VERSION.md`, `modules/core.md`, `deprecated-apis.md` and `breaking-changes.md` before applying Verse syntax.
