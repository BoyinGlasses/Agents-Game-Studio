# Game UI Craft, Typography & Anti-SaaS-Slop Standards (`ags-art-ux`)

Ensures menus, HUDs, tooltips, and overlays feel like an intentional, genre-authentic game rather than a generic web dashboard.

## 1. Intentional Typography & L10n Fallback Chain
- Commit curated **Display + Body + Mono** font files (`.ttf` / `.otf` / `.woff2`) under `assets/fonts/` (protected as Git `binary` via `.gitattributes`) with license and provenance recorded in `design/assets/asset-manifest.md`.
- Wire a **`fallback_fonts` chain** (e.g., Noto Sans CJK / Vietnamese-capable fallback) in `design/art/style-bible.yaml` and engine font resources so CJK, Vietnamese, Cyrillic, and accented strings never render as `□□□` tofu boxes.
- **Strictly Banned Generic Defaults** (enforced by `ags media check font` & `ags check creativity` inside font-assignment contexts): `Arial`, `Roboto` (including Unreal Slate default), `Inter`, `Space Grotesk`, `Plus Jakarta Sans`, `DM Sans`, `Poppins`, `Montserrat`, `Helvetica`, `Segoe UI`, `Liberation Sans`, `Times New Roman`, `Comic Sans MS`, `LegacyRuntime.ttf`, `FiraSans`.
- **Pixel-Art vs Scaled/3D UI Fonts**: Render `pixel_art` fonts at exact integer multiples with subpixel anti-aliasing off; use MSDF font rendering for dynamically scaled or 3D world-space diegetic UI.

## 2. Kill Web-Dashboard SaaS Tropes
Explicitly reject these generic UI anti-patterns during `ux-design`, `ux-review`, and `VC-VISUAL-QA`:
- Translucent `slate-900` rounded `border-radius: 12-16px` SaaS glass cards with drop shadows.
- Purple-to-cyan AI gradients (`#8B5CF6 -> #06B6D4`) over empty void backgrounds.
- 3-column SaaS pricing-table cards repurposed for roguelike upgrade picks or skill trees.
- Bare floating white HUD text with no dark outline, drop shadow, or subtle gradient backplate (`>= 4.5:1` contrast required over snow, bright VFX, and dark rooms).
- Instant `0ms` `visible = false` / `true` panel pops.
- **Instead**: Build genre-authentic diegetic or 9-slice framing (chamfered tactical plates, inked iron/parchment borders, angled kinetic banners) with `120-220ms` ease-out choreographed stagger transitions.

## 3. Live Title Screen, Title-Safe Margins & Mandatory Gamepad Focus
- **Living Title Screen**: Main menu MUST run over a live in-engine scene, parallax diorama, or animated biome backdrop — never a flat solid-color box.
- **Mandatory Initial Focus & Modal Restore**:
  - On screen open, explicitly grab focus on the primary button (`button.grab_focus()` in Godot, `EventSystem.current.SetSelectedGameObject(...)` / `firstSelectedGameObject` in Unity, `GetDesiredFocusTarget()` in Unreal CommonUI).
  - Closing any sub-modal (`Cancel` / `B` / `Esc`) MUST restore focus to the button that opened it — zero dead gamepad focus traps.
- **Safe-Area & Multi-Aspect Discipline**: Enforce **`3.5%-5%` title-safe / notch / curved-corner HUD inset margins** and verify layout evidence across `16:9` (`1920x1080`), `16:10` Steam Deck (`1280x800`), and `21:9` ultrawide (or mobile safe-area).

## 4. Tactile Menu Juice & Complete Settings Suite
- **Responsive Micro-Feedback**: Ease-out hover scale (`1.03-1.06x`, `80-120ms`), unmistakable directional focus bracket/glow, subtle confirm flash/punch, and paired bus audio events (`sfx_ui_hover_01`, `sfx_ui_confirm_01`, `sfx_ui_back_01`, `sfx_ui_deny_01`).
- **Complete Settings Screen**: Include Display (window mode, resolution, VSync/FPS cap, UI Scale), Audio (Master/Music/SFX/VO/Ambience buses), Controls (KBM + Gamepad remap, deadzones, invert), and Accessibility (**Screen Shake `0-100%`**, **Flash Reduction**, **Subtitle Size & Backplate**, **Colorblind Mode**).
- **Verification**: Run `python .ags/cli.py media check font`, `python .ags/cli.py media check value <ui_capture.png>`, `python .ags/cli.py media check all`, and dispatch read-only `visual-critic` (`VC-VISUAL-QA` / `UX-FLOW`).
