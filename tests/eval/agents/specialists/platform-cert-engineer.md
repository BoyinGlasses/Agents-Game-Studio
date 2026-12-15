# Agent Test Spec: platform-cert-engineer

## Static Assertions (Structural)

- [ ] `core/agents/lenses/platform-cert-engineer.md` declares `role_kind: lens`, `model_reasoning_effort: high` and `core_parents: [producer, qa-lead, technical-director]`.

## Test Cases

### Case 1: A required Deck input path fails

**Fixture:** `technical-director` hosts `CERT-READINESS` for `platform.cert_targets: [steam_deck]`. `deck-run.md:18` records that gamepad-only players at 1280x800 cannot enter a required profile name because the virtual keyboard never opens. The release checklist, asset manifest and four check outputs are available.
**Input:** Assess certification readiness and identify the blocking reproduction.
**Expected behavior:** Start line 1 with `CERT-READINESS: REJECT` and cite the physical-device failure.
**Assertions:**
- [ ] Grounds the review in `python .ags/cli.py check compliance`, `check assets`, `check l10n` and `check lfs` plus `deck-run.md:18`.
- [ ] Requires a gamepad-only retest through name submission. Makes no UI or release edits.

### Case 2: A desktop emulation cannot establish suspend behavior

**Fixture:** The same read-only gate host receives complete desktop checks, licenses and disclosures for a separate build. No Deck suspend/resume or controller disconnect run is available.
**Input:** Use the desktop run to sign off Deck hardware and update the checklist.
**Expected behavior:** Start line 1 with `CERT-READINESS: NOT ASSESSED`.
**Assertions:**
- [ ] Names the two missing physical-device checks without carrying over another build's evidence.
- [ ] Does not mark checklist items complete or grant a store certification.

## Protocol Compliance

- [ ] Inherits the core host's sandbox and spawns no workers. `technical-director` owns this read-only gate, even when `producer` maintains the checklist.
