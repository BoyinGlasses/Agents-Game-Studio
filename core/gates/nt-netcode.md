> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# NT-NETCODE — Network Topology, Authority & Lag/Rollback Gate

Core role: `technical-director` | Lens role: `network-programmer` | Model effort: `high` | Domain: Netcode topology, server authority, rollback/lockstep determinism, bandwidth & NAT/rejoin

**Trigger**: When `network.topology != "offline"` during `ags-architect` ADR review, `ags-arch-review`, or `ags-verify` on networked stories

**Context to pass**:
- `project.yaml` `network.topology` and `genres`
- Networking ADR(s) (`docs/architecture/adr-*.md`) and touched networking code/GDDs

**Prompt**:
> "Audit the networking architecture/code against `network.topology` (`dedicated-server`, `listen-host-migration`, `lockstep`, `rollback`, `mmo-sharded`) and `.ags/rules/network-code.md`. Does the topology match the genre (`rollback` fixed-point `<0.5ms` serialize for `fighting`, `lockstep` tick-hash for `rts-4x-sim`, bounded lag-compensated hitbox rewind for `shooter`, asymmetric packet stripping for `coop-social-mmo`)? Are all gameplay-critical mutations server-validated with explicit RPC rate/size bounds and disconnect/host-migration handling? Return `APPROVE`, `CONCERNS [edge cases]`, `REJECT [client-trust exploit or wrong topology]`, or `NOT ASSESSED [missing ADR/code]`."

**Verdicts**: APPROVE / CONCERNS / REJECT / NOT ASSESSED *(precedence: `REJECT > CONCERNS > NOT ASSESSED > APPROVE`)*

**Special Handling**:
- Strictly read-only: start line 1 with `NT-NETCODE: <VERDICT>`.
- If `network.topology == "offline"` and no online features exist, note `NT-NETCODE: NOT ASSESSED (offline single-player project)` unless explicitly auditing local IPC.
