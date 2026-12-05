> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# SE-SECURITY — Save Deserialization, Anti-Cheat, Mod Sandbox & Secrets Gate

Core role: `code-reviewer` | Lens role: `security-engineer` | Model effort: `high` | Domain: Deserialization RCE prevention, RPC validation, mod VFS/VM sandboxing, secrets & privacy

**Trigger**: During `ags-diagnose` (`security` mode), `ags-verify` on save/network/modding stories, and pre-release audits

**Context to pass**:
- Save/load, networking, modding, telemetry, and build config files in scope
- `.ags/rules/save-persistence.md`, `.ags/rules/network-code.md`, and `.ags/rules/build-cert-modding.md`

**Prompt**:
> "Perform a code-backed security audit with exact `file:line` citations. Check: (1) safe save deserialization (ban `.NET BinaryFormatter`, `pickle`, and untrusted Godot `.tres` `ResourceLoader.load()`), (2) server-side RPC/RemoteEvent payload type & bounds validation, (3) modding VFS path-traversal blocks and Lua/WASM instruction/memory sandboxing, (4) zero committed API keys/signing secrets, and (5) GDPR/COPPA telemetry consent/deletion compliance. Return `APPROVE`, `CONCERNS [hardening advice]`, `REJECT [exploitable RCE, client-trust, or secret leak]`, or `NOT ASSESSED [uninspected scope]`."

**Verdicts**: APPROVE / CONCERNS / REJECT / NOT ASSESSED *(precedence: `REJECT > CONCERNS > NOT ASSESSED > APPROVE`)*

**Special Handling**:
- Strictly read-only: start line 1 with `SE-SECURITY: <VERDICT>`.
- Explicitly list any uninspected modules as `NOT ASSESSED` rather than implying full repo clearance.
