---
name: ags-audio
description: "Use when authoring or auditing the sound bible, FMOD/Wwise/MetaSounds middleware schemas, adaptive music stems, DSP rhythm clocks, LUFS loudness targets, or voice-pool budgets. Do NOT use when brainstorming initial game pillars -> ags-ideate or orchestrating multi-discipline feature sprints -> ags-team."
---

# Interactive Audio, Middleware & DSP Architecture

Authors and audits `design/audio/sound-bible.md`, middleware event/bus topologies (`FMOD`, `Wwise`, `MetaSounds`, native engine buses), adaptive music state machines, sample-accurate DSP rhythm clocks, and loudness/polyphony budgets.

## Contract
- **Inputs**: `project.yaml` (`engine`, `genres`, `modes.workflow`, `modes.automation`), `design/gdd/game-concept.md`, `design/gdd/systems-index.md`, `.ags/templates/sound-bible.md`, `.ags/rules/audio-code.md`, `docs/engine-reference/<engine>/modules/audio.md`
- **Roles**: `tech-artist` (with `audio-director`, `sound-designer`, `audio-tech-designer` lenses), `creative-director` (review)
- **Outputs**: `design/audio/sound-bible.md`, optional `design/audio/audio-event-sheet-[system].md` or `production/qa/audio-audit-[date].md`
- **Verification**: `python .ags/cli.py check assets`, `.ags/gates/au-sound-bible.md` (`AU-SOUND-BIBLE`), `python .ags/cli.py verify`
- **Next Skill**: `ags-architect` (audio middleware ADR), `ags-plan` (audio implementation stories), `ags-gate`

## Preflight

Run once at startup and hold resolved settings:

```bash
python .ags/cli.py preflight ags-audio [sub-mode]
```

- **Sub-modes**:
  - `sound-bible` *(default)* — author or update `design/audio/sound-bible.md` from `.ags/templates/sound-bible.md`.
  - `middleware` — specify FMOD, Wwise, Unreal MetaSounds, or native bus/bank/RTPC schemas ([references/sound-bible-and-middleware.md](references/sound-bible-and-middleware.md)).
  - `adaptive-dsp` — design horizontal/vertical adaptive music transitions and hardware DSP clock sync for `rhythm` or beat-synced combat ([references/adaptive-music-and-dsp.md](references/adaptive-music-and-dsp.md)).
  - `audit` — audit LUFS loudness, true-peak ceiling, voice stealing, `[category]_[context]_[name]_[variant].[ext]` naming, Streamer/DMCA mode, and closed captions.

## Phases

### Phase 1: Context, Genre & Engine Audio Pinning
1. Read `design/gdd/game-concept.md` (or `game-pillars.md`), active `.ags/genres/*.md` (especially `rhythm.md` or `coop-social-mmo.md` for proximity VoIP), and `docs/engine-reference/<engine>/modules/audio.md` (or `modules/core.md`).
2. Confirm middleware choice (`native`, `FMOD`, `Wwise`, `MetaSounds`); if switching middleware impacts build/licensing, surface options and confirm with the user before writing.

### Phase 2: Authoring or Auditing Sonic Artifacts
- **If `sound-bible` / `middleware` / `adaptive-dsp`**: Follow [references/sound-bible-and-middleware.md](references/sound-bible-and-middleware.md) and [references/adaptive-music-and-dsp.md](references/adaptive-music-and-dsp.md).
  - Define sonic pillars, `Master <- Music | SFX_Gameplay | SFX_UI | VO | Ambience` sidechain ducking, `-14` to `-16 LUFS` integrated loudness (`-1.0 dBTP` ceiling), streaming vs in-memory rules, max voice polyphony, and `[category]_[context]_[name]_[variant].[ext]` naming.
  - When `rhythm` is active in `genres`, enforce hardware **DSP clock** authority and the two-pass audio/visual latency calibration flow.
  - Present the proposed document structure and confirm per `modes.automation` (`collaborative` asks before writing; `guided`/`autonomous` writes in-scope design artifacts and summarizes).
- **If `audit`**: Run `python .ags/cli.py check assets`, inspect audio buses/scripts against `.ags/rules/audio-code.md`, and flag missing closed-caption hooks, unstreamed large music files, or raw clip paths in gameplay code.

### Phase 3: Director Gate & Handoff
1. Apply `review_mode` (`solo`/`lean` skips; `full` dispatches `tech-artist` with `.ags/roles/audio-director.md` in a read-only check against `.ags/gates/au-sound-bible.md` without pre-reading the gate in parent context).
2. Summarize outputs and route to `ags-architect` (if middleware requires an ADR) or `ags-plan` ([CONTRACT.md](CONTRACT.md)).

## Gate & Verdict

- **Verdict Precedence**: `FAIL` (`REJECT`) > `CONCERNS` > `NOT ASSESSED` > `PASS` (`APPROVE`).
- **`NOT ASSESSED`**: Emitted whenever `sound-bible.md` or audio assets/buses under audit are absent, unread, or lack measured LUFS/voice telemetry — outranks `PASS`, ranks below `CONCERNS`/`FAIL`.
