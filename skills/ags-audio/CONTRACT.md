# ags-audio — Sonic Identity & Audio Pipeline Contract

## Role in Pipeline
Authors and audits `design/audio/sound-bible.md`, procedural/split-mastered studio SFX (`produce-sfx`), middleware/bus topologies, adaptive music rules, and DSP clock invariants before audio ADR sign-off, `Type: Audio` story breakdown, and `AU-SOUND-BIBLE` verification.

## Inputs Required
| File / Artifact | Required Fields / Sections | Read-Only? |
|---|---|---|
| `project.yaml` | `engine`, `genres`, `modes.workflow`, `modes.review_mode`, `modes.automation` | Yes |
| `design/gdd/game-concept.md` | Pillars, mood/aesthetic targets | Yes |
| `docs/engine-reference/<engine>/` | `VERSION.md` and `modules/audio.md` (or `modules/core.md`) | Yes |

## Preconditions
- Engine audio capabilities are read from `docs/engine-reference/` before recommending bus/DSP APIs.
- If `rhythm` is in `project.yaml` `genres`, `.ags/genres/rhythm.md` invariants (DSP master clock + AV latency calibration) are mandatory.

## Outputs Produced
| File / Artifact | Guaranteed Fields / Sections | Notes |
|---|---|---|
| `design/audio/sound-bible.md` | Sonic palette, Bus/Ducking hierarchy, `-14..-16 LUFS` target, Voice polyphony caps, `[category]_[context]_[name]_[variant].[ext]` naming, A11y/DMCA rules | Confirmed per `modes.automation` |
| `design/audio/audio-event-sheet-[system].md` | Event ID, trigger, bus, priority (`Critical > High > Normal > Low`), polyphony (`<=4`), cooldown (`>=40ms`), spatial/RTPC params | Optional (`middleware` / `produce-sfx`) |
| `assets/audio/sfx_<context>_<name>_<variant>.wav|.ogg` | `48000 Hz`, peak/LUFS/DC/silence verified via `ags media check audio` + `.ags/state/media-receipt.json` | Produced in `produce-sfx` |

## Hard Constraints & Immutability
- Never write gameplay/engine source code inside `ags-audio` (delegate code to `ags-dev` stories).
- Never claim LUFS or voice-stealing compliance passed without inspecting real config/measurements — mark unmeasured items `NOT ASSESSED`.

## Downstream
- `ags-architect`: consumes `sound-bible.md` middleware/bus decisions for audio ADRs.
- `ags-plan` / `ags-dev` / `ags-verify`: consumes event sheets, `Type: Audio` story taxonomy, `.ags/rules/audio-code.md`, and `.ags/state/media-receipt.json` + `AU-SOUND-BIBLE` (full `media_hash`).
