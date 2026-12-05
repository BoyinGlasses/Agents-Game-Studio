---
slug: coop-social-mmo
aliases: [coop, party, social-deduction, mmo, mmorpg, friendslop]
adr_invariants:
  - "Server/host asymmetric packet filtering — hidden traitor roles or fog-of-war state NEVER sent to unauthorized clients"
  - "Idempotent ACID currency/item trade ledger preventing duplication exploits on disconnect/shard transfer"
  - "Graceful drop-in/drop-out session state sync or host migration without kicking surviving party members"
gdd_extensions:
  network:
    - "Asymmetric State Hiding, VoIP & Host Migration"
  economy:
    - "Trade Ledger, Anti-Dupe & Social Progression"
required_simulations: [economy, odds]
recommended_lenses: [network-programmer, security-engineer, audio-tech-designer, community-manager]
---

# Genre Cartridge: Co-op, Party, Social Deduction & MMO (`coop-social-mmo`)

## Asymmetric Authority, VoIP & Session Resilience (`system_type: network`)
- Social deduction and fog-of-war games MUST strip secret roles, cooldowns, and unseen actor positions at the replication serialization boundary (client UI hiding is a critical security failure).
- Specify spatial proximity **VoIP** attenuation/occlusion curves (dead players routed to ghost bus), non-verbal ping wheel + speech-to-text accessibility, invite-code/lobby NAT traversal, and drop-in/host-migration state handoff.

## Economy Integrity & Couch+Online Input (`system_type: economy`)
- Every player-to-player trade, mail claim, auction, or guild bank transfer MUST use atomic server transaction IDs with rollback on partial failure. Local+online co-op must isolate per-controller Action Maps and UI focus cursors.
