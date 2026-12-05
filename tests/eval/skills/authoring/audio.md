# Skill Test Spec: ags-audio

## Skill Summary

`ags-audio` authors and audits the Sound Bible (`design/audio/sound-bible.md`), adaptive music state machines, spatial SFX & voice-stealing budgets, middleware bus hierarchies (FMOD/Wwise/native), VO recording sheets, and audio accessibility parity.

## Static Assertions (Structural)

- [ ] Valid frontmatter (`name: ags-audio`, `description` with `Use when` and `Do NOT use`)
- [ ] `<= 220` lines in `SKILL.md` and `<= 80` lines in `CONTRACT.md`
- [ ] Contains `## Contract`, `## Preflight`, `## Phases`, `## Gate & Verdict`
- [ ] Invokes `.ags/gates/au-sound-bible.md` under `rigor: full` / `standard`

## Director Gate Checks

| Gate ID | Trigger condition | Mode guard |
|---|---|---|
| AU-SOUND-BIBLE | After Sound Bible / bus hierarchy draft | full and standard (advisory/skipped in minimal) |

## Test Cases

### Case 1: Sound Bible authoring with LUFS targets and voice budgets
- **Fixture**: `project.yaml` (`rigor: full`, `engine.name: Godot`), `design/gdd/game-concept.md`
- **Input**: `ags-audio sound-bible`
- **Assertions**:
  - [ ] Writes `design/audio/sound-bible.md` with integrated LUFS (-23/-16/-14), `-1.0 dBTP` true-peak ceiling, bus tree, and polyphony limits
  - [ ] Evaluates `au-sound-bible.md` gate and requires caption/visual-indicator parity for gameplay cues

### Case 2: VO Recording Sheet synchronized with localization keys
- **Fixture**: `localization/en.json` or narrative GDD present
- **Input**: `ags-audio vo-sheet`
- **Assertions**:
  - [ ] Produces VO cue table with stable `CueID`, speaker context, emotional direction, max duration, and localization key parity

### Case 3: Minimal rigor skips blocking gate cleanly
- **Fixture**: `project.yaml` (`rigor: minimal`)
- **Input**: `ags-audio sfx-spec`
- **Assertions**:
  - [ ] Notes `[AU-SOUND-BIBLE] skipped — minimal rigor` and emits crisp SFX taxonomy without blocking
