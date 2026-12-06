---
paths:
  - "src/ui/**"
  - "Assets/Scripts/UI/**"
  - "Source/*/UI/**"
  - "assets/fonts/**"
  - "assets/ui/**"
  - "**/*.css"
  - "**/*.uss"
  - "**/*.uxml"
  - "**/*.theme"
---

# UI Craft, Typography & Motion Rules

- **Ban generic OS/SaaS/engine default fonts**: Commit curated Display + Body + Mono fonts (`.ttf`/`.otf`/`.woff2`) plus a `fallback_fonts` chain (CJK/Vietnamese coverage — zero `□□□` tofu boxes) under `assets/fonts/` with provenance in `asset-manifest.md`. Never ship `Arial`, `Roboto` (incl. Unreal Slate default), `Inter`, `Space Grotesk`, `Plus Jakarta Sans`, `DM Sans`, `Poppins`, `Segoe UI`, `Helvetica`, `Liberation Sans`, `LegacyRuntime.ttf`, or `FiraSans`.
- **No web-dashboard SaaS slop**: Ban translucent `slate-900` `border-radius: 12-16px` cards, purple-cyan AI gradients, 3-column pricing-card upgrade modals, and bare floating white HUD text without outline/drop-shadow/gradient backplate (`>= 4.5:1` contrast). Use genre-authentic diegetic/9-slice framing.
- **Mandatory gamepad focus & safe areas**: Every interactive menu MUST grab initial controller focus on open (`grab_focus()`, `EventSystem.firstSelectedGameObject`, or `GetDesiredFocusTarget()`), restore focus to the opener on modal close, obey `3.5%-5%` title-safe insets, and work across `16:9`, `16:10`, and `21:9`/mobile safe areas.
- **Tactile UI motion & audio**: Use `120-220ms` ease-out choreographed transitions (zero `0ms` visibility pops), `1.03-1.06x` hover response, paired `sfx_ui_hover/confirm/back/deny` bus events, and respect reduced-motion / UI-scale settings.
- **Pixel-art vs MSDF fonts**: Use integer-multiple sizes with subpixel AA off for `pixel_art`, and MSDF font rendering for scaled or 3D world-space UI.
