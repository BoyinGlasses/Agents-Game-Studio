# Asset Manifest: [Game Title]

## Document Status
- **Version**: 1.0
- **Last Updated**: [YYYY-MM-DD]
- **Owned By**: `art-ux-director` / `producer`
- **Status**: [Draft | In Production | Release Frozen]

## Progress Summary

| Category | Needed | Spec'd | In Progress | Complete |
| --- | --- | --- | --- | --- |
| 2D / Sprites & UI | 0 | 0 | 0 | 0 |
| 3D / Meshes & Textures | 0 | 0 | 0 | 0 |
| Audio (SFX / Music / VO) | 0 | 0 | 0 | 0 |
| Fonts & Shaders | 0 | 0 | 0 | 0 |

## Naming & Provenance Rules
- **Studio Naming**: `[category]_[context]_[name]_[variant].[ext]` (e.g., `spr_hero_idle_01.png`, `sfx_combat_parry_01.wav`, `fnt_ui_display_regular.ttf`), or Unreal prefix convention (`SM_`, `SK_`, `T_`, `M_`, `MI_`, `S_`, `WBP_`).
- **Allowed `Provenance` Values** (enforced by `python .ags/cli.py check assets`): `human`, `ai-assisted`, or `ai-generated` — never leave blank or use freeform labels.
- **Raw Backups**: Archive editable source files (`.aseprite`, `.blend`, `.psd`, `.wav` stems) under `design/assets/raw/` and track heavy binaries via Git LFS (`python .ags/cli.py check lfs`).
- **Global Asset IDs**: Assign sequential `ASSET-NNN` IDs in `Source/Notes` (cross-referenced from `design/assets/specs/*.md` and `design/assets/entity-inventory.md`).

## Production Asset Inventory

| Asset | Type | License | Provenance | AI Disclosure | Source/Notes |
| --- | --- | --- | --- | --- | --- |
| `spr_hero_idle_01.png` | Sprite | Proprietary (Studio) | human | None | ASSET-001; hand-authored source in `design/assets/raw/` |
| `sfx_ui_confirm_01.wav` | Audio (SFX) | Proprietary (Studio) | human | None | ASSET-002; 48 kHz 24-bit WAV, mastered to -14 LUFS / -1 dBTP |
| `fnt_ui_display_regular.ttf` | Font | OFL-1.1 | human | None | ASSET-003; committed in `assets/fonts/` with full glyph coverage |

## Third-Party, Font & Middleware Licenses

| Package / Pack | Version | License | Attribution Required | Notice Path |
| --- | --- | --- | --- | --- |
| [Font / Pack Name] | [1.0] | [OFL-1.1 / CC0 / MIT] | [Yes / No] | [THIRD-PARTY-NOTICES.md] |

## Storefront AI Disclosure Summary
- **Pre-Generated AI Content**: [None | Describe exact asset categories marked `ai-assisted` or `ai-generated` above for Steam / console store submission]
- **Live-Generated AI Content**: [None | Describe runtime guardrails and moderation policy]
- **Verification**: Run `python .ags/cli.py check assets` and `python .ags/cli.py check compliance` before `ags-gtm compliance` and `ags-release` gates.
