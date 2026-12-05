---
slug: mobile-idle-gacha
aliases: [mobile, idle, incremental, gacha, f2p, clicker]
adr_invariants:
  - "BigDouble (mantissa * 10^exp) currency arithmetic preventing IEEE-754 ~1.79e308 OverflowError"
  - "Tamper-resistant monotonic server/monotonic-clock offline catch-up math and server-verified IAP receipts"
  - "Explicit banner/lootbox probability disclosure + thermal/battery frame-rate throttling (30/60fps)"
gdd_extensions:
  economy:
    - "BigDouble Growth, Prestige & Offline Catch-Up"
    - "Gacha Pity Odds & Ethical Monetization"
  ui:
    - "Safe-Area, Thumb-Zone & Session Cadence UX"
required_simulations: [idle-curve, odds, economy]
recommended_lenses: [economy-designer, live-ops-designer, balance-simulator, security-engineer]
---

# Genre Cartridge: Mobile, Idle/Incremental & Gacha/F2P (`mobile-idle-gacha`)

## Idle Math, Prestige & Offline Catch-Up (`system_type: economy`)
- Model exponential cost (`C_0 * r^n`) vs polynomial/milestone production using `BigDouble` (`ags simulate idle-curve`), tuning prestige reset exponents so every prestige cycle meaningfully compresses prior walls.
- Compute **offline progress** analytically (closed-form integral or coarse tick steps capped by `max_offline_hours`), never simulating millions of raw frames on app resume.

## Gacha Markov Odds, Compliance & Mobile UX (`system_type: economy` / `ui`)
- Verify base rates, soft-pity ramp, hard-pity ceiling, and 50/50 guarantees via `ags simulate odds`, publishing exact consolidated probabilities in-game (`ags check compliance`) and honoring `design/ethics-policy.md` spending safeguards.
- Enforce notch/home-indicator safe areas, one-handed thumb-zone primary CTAs (`>= 44x44dp` touch targets), `<= 150MB` cellular initial bundle budget, and idle `30fps` battery-saver throttling.
