> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# CERT-READINESS — Store Certification, Steam Deck, Age Rating & Provenance Gate

Core role: `technical-director` | Lens role: `platform-cert-engineer` | Model effort: `high` | Domain: TRC/XR/Lotcheck/VRC, Steam Deck Verified, IARC/ESRB/PEGI, OSS/Font/AI provenance

**Trigger**: During `ags-gtm` compliance audit and `ags-release` (`release-checklist` / `launch-checklist`)

**Context to pass**:
- `project.yaml` `platform.cert_targets`
- Outputs of `python .ags/cli.py check compliance`, `check assets`, `check l10n`, and `check lfs`
- `design/assets/asset-manifest.md` and release checklist artifact

**Prompt**:
> "Audit release certification readiness across all configured `platform.cert_targets`. Verify: (1) lifecycle compliance (suspend/resume, controller unplug pause, account sign-out, cloud-save conflict handling, PSO warmup), (2) Steam Deck `1280x800` gamepad/legibility/virtual-keyboard rules if targeted, (3) IARC/ESRB/PEGI trigger disclosures including lootbox/gacha odds, (4) GDPR/COPPA privacy policy links, and (5) complete OSS, font, and AI-provenance (`human | ai-assisted | ai-generated`) declarations. Return `APPROVE`, `CONCERNS [minor metadata gaps]`, `REJECT [cert/legal blocker]`, or `NOT ASSESSED [missing target hardware/check outputs]`."

**Verdicts**: APPROVE / CONCERNS / REJECT / NOT ASSESSED *(precedence: `REJECT > CONCERNS > NOT ASSESSED > APPROVE`)*

**Special Handling**:
- Strictly read-only: start line 1 with `CERT-READINESS: <VERDICT>`.
- Any unverified physical hardware cert step (console devkit / HMD / Steam Deck) MUST be flagged `NOT ASSESSED` until tested.
