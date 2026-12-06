# Kinesthetic 3Cs & 6-Channel Juice Matrix: [Game / Combat System]

- **Status**: `Draft | In Review | Approved`
- **Owner**: `tech-artist` + `gameplay-coder` (`combat-feel-designer`)
- **Review Gate**: `LF-LOOKDEV-JUICE` (`visual-critic`)
- **Accessibility Settings**: `design/accessibility-requirements.md`

---

## 1. Kinesthetic 3Cs Timing Kit
- **Coyote Time**: `[100ms / 6f @ 60Hz]`
- **Input Buffer**: `[120ms / 7f @ 60Hz]` (jump, attack, dodge, parry)
- **Jump Gravity Asymmetry**: Apex hang `[0.5x]` while `|vel.y| < [threshold]`, Fall gravity `[1.8x]`, Early release cut `[0.5x]`
- **Corner / Ledge Nudge**: `[6px (2D) | 0.25m (3D)]`
- **Combat Frame-Data Law**: `Startup -> 1-3f Active+Smear -> Local Hitstop -> Ease-Out Recovery (final 35% Cancel Window)`

## 2. 6-Channel Synchronized Juice Matrix
| Event | 1. Anticipation | 2. Local Hitstop | 3. Visual Impact (Squash `sx*sy==1`) | 4. Camera (`trauma²` / FOV) | 5. Layered Audio (`<=4` poly) | 6. Haptics (`low/high`, ms) |
|---|---|---|---|---|---|---|
| **Light Hit** | `50ms` | `33ms` (`2f`) | `1f` flash + sparks + `(1.12, 0.89)` | `trauma +0.18` | Snap + body (`±6%` pitch) | `High 0.25`, `40ms` |
| **Heavy / Crit** | `100ms` glint | `67ms` (`4f`) | `2f` flash + wave + `(1.25, 0.80)` | `trauma +0.45`, `+3°` FOV | 3-layer + LPF duck | `Low 0.75 / High 0.45`, `110ms` |
| **Parry / Block** | Guard snap | `100ms` (`6f`) | Spark ring + rim flare | `trauma +0.55`, `+4°` FOV | Clang + ring | `High 0.85 / Low 0.50`, `130ms` |
| **Dash / Dodge** | `30ms` coil | `0ms` | `3` afterimages + dust | `+2°` FOV spring | Whoosh + cloth | `Low 0.20`, `50ms` |
| **Jump / Land** | `1f` squash | `0ms` | `(0.82,1.22)` / `(1.25,0.80)` | Ground-latch Y | Surface step | `Low 0.15`, `40ms` |
| **Pickup / Level** | Magnet pull | `0ms` / `50ms` | Shimmer + popup | Subtle pulse | Ascending chime | `High 0.30`, `60ms` |
| **Player Hurt** | Telegraph | `67ms` (`4f`) | `2f` flash + vignette | `trauma +0.60` | Thud + LPF muffle | `Low 0.85`, `150ms` |
| **Boss Phase** | `500ms` roar | `83ms` (`5f`) | Lighting shift + radial wave | `trauma +0.75`, `+5°` FOV | Sub-drop + sting | `Low 0.95`, `220ms` |

## 3. Safety & Anti-Deadlock Invariants
- **Local Entity Hitstop Only**: Freeze attacker/victim animators & velocities while particles/camera/UI keep running. **NEVER** combine `Engine.time_scale = 0` / `Time.timeScale = 0` with scaled timers (`ags check creativity` blocks deadlocks).
- **Readability & Photosensitivity**: Allied VFX alpha never hides enemy telegraphs; flashes strictly `<= 3 Hz` (WCAG 2.3.1); wire `screen_shake_scale` (`0.0-1.0`) and `flash_reduction` toggles.
