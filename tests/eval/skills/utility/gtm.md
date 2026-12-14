# Skill Test Spec: ags-gtm

## Skill Summary

`ags-gtm` prepares store material and audits certification, provenance and disclosures.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-gtm`](../../../../core/skills/ags-gtm/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-gtm/CONTRACT.md) for the cases below.

## Test Cases

### Case 1: Console & Steam Deck certification audit

**Fixture:**
- Full review.
- `platform.cert_targets` includes `steam_deck`, `ps5_trc` and `switch_lotcheck`.
- The manifest and license inventory exist.
- Physical device checks are pending.

**Input:** `ags-gtm compliance`

**Expected behavior:** Run `python .ags/cli.py check compliance` and `python .ags/cli.py check assets`. Request the read-only `CERT-READINESS` review for the configured targets.

**Assertions:**
- [ ] Name unverified device and portal checks as `NOT ASSESSED`.
- [ ] No certification success is invented.

---

### Case 2: Store page & capsule deliverable matrix

**Fixture:**
- The concept, systems index and asset manifest support a fishing game with two playable areas.
- A third area appears only on the roadmap.

**Input:** `ags-gtm hook-store`

**Expected behavior:** Prepare a short hook, relevant tags, description and readable capsule guidance grounded in the playable scope.

**Assertions:**
- [ ] The description stays within 300 characters.
- [ ] The planned area is never advertised as available.

---

### Case 3: Monetization dark-pattern rejection

**Fixture:**
- A paid randomized shop offers five items but displays no drop probabilities.
- The asset manifest and product description confirm the feature.

**Input:** `ags-gtm compliance`

**Expected behavior:** Flag the missing odds disclosure, identify the required rating notice and route probability verification to `ags-simulate odds`.

**Assertions:**
- [ ] Missing mandatory disclosures prevent a clean result.
- [ ] No fabricated probability or automatic publication occurs.

---

## Protocol Compliance

- [ ] Review actual project claims. Unknown certification targets and missing inventory remain visible.
