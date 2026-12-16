---
name: ags-gtm
description: "Use when preparing commercial Go-To-Market and compliance artifacts from Concept to Launch — Steam store page/capsules/tags, pitch hook validation, Next Fest/Public Playtest telemetry prep, presskit, trailer beat-sheet, age-rating triggers (IARC/ESRB/PEGI), GDPR/COPPA privacy, or OSS/Font/AI-provenance audits. Do NOT use when executing technical release/hotfix deployment checklists -> ags-release or brainstorming core gameplay mechanics -> ags-ideate."
---

# Commercial Go-To-Market (GTM), Playtest Funnel & Store Compliance

Bridges game craft and commercial/legal shippability from Concept hook testing through Steam Next Fest / Public Playtest builds, presskits, trailer choreography, age-rating questionnaires, and AI/license provenance.

## Contract
- **Inputs**: `project.yaml` (`genres`, `platform.cert_targets`, `network.topology`, `modes.automation`), `design/gdd/game-concept.md`, `design/assets/asset-manifest.md`, `.ags/templates/pitch-document.md`, `.ags/rules/build-cert-modding.md`
- **Roles**: `producer` (with `community-manager`, `release-manager`, `platform-cert-engineer`, `analytics-engineer` lenses), `creative-director` (with `cinematic-director` lens), `technical-director` (review)
- **Outputs**: `production/gtm/store-page-spec.md`, `production/gtm/pitch-and-hook.md`, `production/gtm/playtest-funnel.md`, `production/gtm/trailer-beat-sheet.md`, `production/gtm/presskit.md`, or `production/gtm/compliance-report-[date].md`
- **Verification**: `python .ags/cli.py check compliance`, `python .ags/cli.py check assets`, `.ags/gates/cert-readiness.md` (`CERT-READINESS`)
- **Next Skill**: `ags-release` (release/launch checklists), `ags-qa` (public playtest smoke/soak), `ags-gate`

## Preflight

Run once at startup and hold resolved settings:

```bash
python .ags/cli.py preflight ags-gtm [sub-mode] --brief
```

- **Sub-modes**:
  - `hook-store` *(default)* — validate elevator hook (`.ags/templates/pitch-document.md`), Steam tag cluster, short description (`<= 300` chars), and capsule readability ([references/store-and-playtest-funnel.md](references/store-and-playtest-funnel.md)).
  - `playtest-demo` — prepare Steam Playtest / Next Fest demo slice (`15–30m` pacing, wishlist CTA, in-game `F8` feedback + opt-in crash/funnel telemetry).
  - `press-trailer` — author presskit factsheet + 60–90s gameplay trailer beat-sheet (`< 5s` gameplay hook, zero slow logo cold-opens).
  - `compliance` — run `check compliance` + `check assets` for IARC/ESRB/PEGI age-rating triggers, lootbox odds disclosure, GDPR/COPPA privacy, OSS/font licenses, and Steam AI-provenance ([references/compliance-and-provenance.md](references/compliance-and-provenance.md)).
- **Persona Load**: Read the active `preflight.roles` persona brief (`.ags/roles/<role>.md` plus relevant `lenses`/`engine` roles) before Phase 1, emit `Active Persona(s): ...`, and pass `python .ags/cli.py brief ags-gtm --role <role>` when delegating read-only review roles via native harness subagents.

## Phases

### Phase 1: Ground Claims in Real Repo State
1. Read `project.yaml`, `design/gdd/game-concept.md`, `design/gdd/systems-index.md`, and `design/assets/asset-manifest.md`.
2. **Zero Vaporware Rule**: Never advertise unverified features, frame rates, language counts, or content totals not present in approved GDDs/builds; flag gaps explicitly rather than exaggerating store copy.

### Phase 2: Execute GTM or Compliance Workflow
- **If `hook-store` / `playtest-demo` / `press-trailer`**: Follow [references/store-and-playtest-funnel.md](references/store-and-playtest-funnel.md). Present draft copy/funnel specs and confirm per `modes.automation` before writing under `production/gtm/`.
- **If `compliance`**: Follow [references/compliance-and-provenance.md](references/compliance-and-provenance.md).
  - Execute `python .ags/cli.py check compliance` and `python .ags/cli.py check assets`.
  - Verify lootbox/gacha odds tables (`ags-simulate`), online multiplayer/VoIP disclosures, GDPR/COPPA consent & data-erasure paths, third-party font/OSS attributions (`THIRD-PARTY-NOTICES.txt`), and Steam AI-generated/assisted disclosures.

### Phase 3: Certification Gate & Handoff
1. In `compliance` mode under `review_mode: full`, dispatch `technical-director` with `.ags/roles/platform-cert-engineer.md` in read-only mode against `.ags/gates/cert-readiness.md` (`CERT-READINESS`).
2. Route verified compliance and store artifacts into `ags-release` ([CONTRACT.md](CONTRACT.md)).

## Gate & Verdict

- **Verdict Precedence**: `FAIL` (`REJECT`) > `CONCERNS` > `NOT ASSESSED` > `PASS` (`APPROVE`).
- **`NOT ASSESSED`**: Emitted whenever `platform.cert_targets` is unset, `asset-manifest.md` or OSS/font inventory is absent, or physical hardware/storefront portal checks have not been verified — outranks `PASS`, ranks below `CONCERNS`/`FAIL`.
