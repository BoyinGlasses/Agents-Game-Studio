---
name: ags-audio
description: "Use when authoring or auditing the sound bible, synthesizing or mastering studio SFX, designing FMOD/Wwise/MetaSounds middleware schemas, adaptive music stems, DSP rhythm clocks, LUFS loudness targets, or voice-pool budgets. Do NOT use when brainstorming initial game pillars -> ags-ideate, authoring look-dev shaders or juice -> ags-vfx, or orchestrating multi-discipline feature sprints -> ags-team."
---

# Interactive Audio, Middleware & DSP Architecture

Authors and audits `design/audio/sound-bible.md`, middleware event/bus topologies (`FMOD`, `Wwise`, `MetaSounds`, native engine buses), adaptive music state machines, sample-accurate DSP rhythm clocks, and loudness/polyphony budgets.

## Contract
- **Inputs**: `project.yaml` (`engine`, `genres`, `modes.workflow`, `modes.automation`), `design/art/style-bible.yaml` (`audio.*`), `design/gdd/game-concept.md`, `design/gdd/systems-index.md`, `.ags/templates/sound-bible.md`, `.ags/rules/audio-code.md`, `docs/engine-reference/<engine>/modules/audio.md`
- **Roles**: `tech-artist` (authoring with `audio-director`, `sound-designer`, `audio-tech-designer` lenses), `creative-director` (strictly read-only `AU-SOUND-BIBLE` review with `audio-director` lens)
- **Outputs**: `design/audio/sound-bible.md`, studio-named procedural/mastered SFX (`assets/audio/sfx_<context>_<name>_<variant>.wav|.ogg`), optional `design/audio/audio-event-sheet-[system].md` or `production/qa/audio-audit-[date].md`
- **Verification**: `python .ags/cli.py check assets`, `python .ags/cli.py media check audio [target]` (single file or project sweep), `python .ags/cli.py media check all` (writes `.ags/state/media-receipt.json`), `.ags/gates/au-sound-bible.md` (`AU-SOUND-BIBLE`), `python .ags/cli.py verify`
- **Next Skill**: `ags-architect` (audio middleware ADR), `ags-plan` (`Audio` implementation stories), `ags-verify` (`media-receipt.json` + `AU-SOUND-BIBLE`), `ags-gate`

## Preflight

Run once at startup and hold resolved settings:

```bash
python .ags/cli.py preflight ags-audio [sub-mode] --brief
```

- **Sub-modes**:
  - `sound-bible` *(default)* — author or update `design/audio/sound-bible.md` from `.ags/templates/sound-bible.md`.
  - `produce-sfx` — synthesize zero-dep studio-named SFX (`ags media synth-sfx`), split-master short SFX vs long streams (`ags media process master-audio`), and enforce polyphony/voice-stealing priority ([references/sfx-synthesis-and-mastering.md](references/sfx-synthesis-and-mastering.md)).
  - `middleware` — specify FMOD, Wwise, Unreal MetaSounds, or native bus/bank/RTPC schemas ([references/sound-bible-and-middleware.md](references/sound-bible-and-middleware.md)).
  - `adaptive-dsp` — design horizontal/vertical adaptive music transitions and hardware DSP clock sync for `rhythm` or beat-synced combat ([references/adaptive-music-and-dsp.md](references/adaptive-music-and-dsp.md)).
  - `audit` — run `ags media check audio` / `all`, silent-action audit across all player/UI verbs, LUFS/peak ceilings, polyphony/voice stealing, naming, Streamer/DMCA mode, and closed captions.
- **Persona Load**: Read the active `preflight.roles` persona brief (`.ags/roles/<role>.md` plus relevant `lenses`/`engine` roles) before Phase 1, emit `Active Persona(s): ...`, and pass `python .ags/cli.py brief ags-audio --role <role>` when delegating read-only review roles via native harness subagents.

## Phases

### Phase 1: Context, Genre & Engine Audio Pinning
1. Read `design/gdd/game-concept.md` (or `game-pillars.md`), active `.ags/genres/*.md` (especially `rhythm.md` or `coop-social-mmo.md` for proximity VoIP), and `docs/engine-reference/<engine>/modules/audio.md` (or `modules/core.md`).
2. Confirm middleware choice (`native`, `FMOD`, `Wwise`, `MetaSounds`); if switching middleware impacts build/licensing, surface options and confirm with the user before writing.

### Phase 2: Authoring or Auditing Sonic Artifacts
- **If `sound-bible` / `middleware` / `adaptive-dsp`**: Follow [references/sound-bible-and-middleware.md](references/sound-bible-and-middleware.md) and [references/adaptive-music-and-dsp.md](references/adaptive-music-and-dsp.md).
  - Define sonic pillars, `Master <- Music | SFX_Gameplay | SFX_UI | VO | Ambience` sidechain ducking, `-14` to `-16 LUFS` integrated loudness (`-1.0 dBTP` ceiling), streaming vs in-memory rules, max voice polyphony, and `[category]_[context]_[name]_[variant].[ext]` naming.
  - When `rhythm` is active in `genres`, enforce hardware **DSP clock** authority and the two-pass audio/visual latency calibration flow.
  - Present the proposed document structure and confirm per `modes.automation` (`collaborative` asks before writing; `guided`/`autonomous` writes in-scope design artifacts and summarizes).
- **If `produce-sfx`**: Follow [references/sfx-synthesis-and-mastering.md](references/sfx-synthesis-and-mastering.md). Emit 4-segment studio-named variations via `python .ags/cli.py media synth-sfx`, apply duration-aware mastering via `python .ags/cli.py media process master-audio` (`<1.5s` Peak `-3/-6 dBFS` + `60 Hz` HPF vs `>=1.5s` EBU R128 `-16/-22 LUFS`), enforce `max_event_polyphony <= 4` + `>= 40ms` cooldown + Voice-Stealing Priority (`Critical > High > Normal > Low`), and run `python .ags/cli.py media check audio [target]` (single file or project sweep) plus `python .ags/cli.py media check all` (writes `.ags/state/media-receipt.json`).
- **If `audit`**: Run `python .ags/cli.py check assets`, `python .ags/cli.py media check all`, and the Silent-Action Audit across all gameplay/UI verbs; inspect audio buses/scripts against `.ags/rules/audio-code.md`, flagging missing closed-caption hooks, unstreamed large music files, polyphony clipping risks, or raw clip paths in gameplay code.

### Phase 3: Director Gate & Handoff
1. Apply `review_mode` (`solo`/`lean` skips; `full` dispatches strictly read-only `creative-director` with `.ags/roles/audio-director.md` against `.ags/gates/au-sound-bible.md` without pre-reading the gate in parent context).
2. Summarize outputs and route to `ags-architect` (if middleware requires an ADR) or `ags-plan` ([CONTRACT.md](CONTRACT.md)).

## Gate & Verdict

- **Verdict Precedence**: `FAIL` (`REJECT`) > `CONCERNS` > `NOT ASSESSED` > `PASS` (`APPROVE`).
- **`NOT ASSESSED`**: Emitted whenever `sound-bible.md` or audio assets/buses under audit are absent, unread, or lack measured LUFS/voice telemetry — outranks `PASS`, ranks below `CONCERNS`/`FAIL`.
