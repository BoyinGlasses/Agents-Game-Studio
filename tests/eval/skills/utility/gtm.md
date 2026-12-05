# Skill Test Spec: ags-gtm

## Skill Summary

`ags-gtm` prepares commercial Go-To-Market, store pages & capsule specs, console/mobile/PC platform certification (`cert-readiness`), age ratings & privacy compliance (`ags check compliance`), ethical monetization audits, and live-ops calendars.

## Static Assertions (Structural)

- [ ] Valid frontmatter (`name: ags-gtm`, `description` with `Use when` and `Do NOT use`)
- [ ] `<= 220` lines in `SKILL.md` and `<= 80` lines in `CONTRACT.md`
- [ ] Contains `## Contract`, `## Preflight`, `## Phases`, `## Gate & Verdict`
- [ ] Invokes `.ags/gates/cert-readiness.md` and `.ags/gates/ec-economy.md` where applicable

## Director Gate Checks

| Gate ID | Trigger condition | Mode guard |
|---|---|---|
| CERT-READINESS | Platform certification / compliance mode | full and standard |
| EC-ECONOMY | Monetization & live-ops review | full and standard |

## Test Cases

### Case 1: Console & Steam Deck certification audit
- **Fixture**: `project.yaml` with `cert_targets: [steam_deck, ps5, switch]`
- **Input**: `ags-gtm compliance`
- **Assertions**:
  - [ ] Runs `python .ags/cli.py check compliance` and evaluates `cert-readiness.md`
  - [ ] Verifies controller glyph parity, save quota, suspend/resume, offline fallback, and ratings disclosure

### Case 2: Store page & capsule deliverable matrix
- **Fixture**: Approved `design/gdd/game-concept.md` and `design/art/art-bible.md`
- **Input**: `ags-gtm store-page`
- **Assertions**:
  - [ ] Produces store hook, tag matrix, capsule safe-zone specs, and gameplay-first trailer shotlist

### Case 3: Monetization dark-pattern rejection
- **Fixture**: Gacha/shop spec missing odds disclosure or containing pay-for-power PvP item
- **Input**: `ags-gtm monetization`
- **Assertions**:
  - [ ] Flags dark patterns / missing odds disclosure as `BLOCKED` under `ec-economy.md` and compliance checks
