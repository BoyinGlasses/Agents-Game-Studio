# Narrative Voice Craft, Subtext & Bark Systems (`ags-world`)

Replaces bland, expository, AI-cliché filler prose with crisp, playable, voice-distinct writing engineered for live gameplay pacing and localization.

## 1. Character Voice Matrix

Before writing any quest, cutscene, or combat bark, lock a Voice Matrix for every speaking character so any line is identifiable with the speaker name hidden:

| Dimension | Specification Rule | Example Contrast (Veteran Blacksmith vs Street Scout) |
|---|---|---|
| **Sentence Length** | Avg words/clause + rhythm pattern | Short declarative (`4-7` words) vs clipped fragments + rhetorical tags |
| **Diction / Register** | Concrete trade/world vocabulary | Iron, slag, temper, weight vs angles, exits, marks, coin |
| **Rhythmic Tics** | Max 1 subtle cadence tell (never cartoon accents) | Drops subjects ("Needs oil.") vs interrupts self with corrections |
| **Emotional Tell** | How they deflect stress/fear/care | Talks about gear condition instead of feelings vs jokes faster when cornered |
| **Forbidden Words** | Vocabulary this character NEVER uses | Never uses abstract poetry or courtly titles vs never speaks formally |

## 2. Subtext-First Dialogue Craft

- **Playable Economy (`<= 2` Lines per Bubble/Bark)**: Keep every in-game speech bubble, subtitle frame, and combat bark to **`<= 2` lines (`<= 90-120` chars total)**, budgeting `+40%` width for German/French/Russian localization expansion (`ags-localize`).
- **Action Over Exposition**: Characters speak to *want* something right now (warn, bargain, stall, brag, hide guilt) — never to recite wiki lore at the player.
- **One Idea Per Beat**: Cut throat-clearing openers (*"Well, you see..."*, *"As you already know..."*, *"Listen carefully..."*). Enter every scene late and leave early.
- **Zero Duplicate UI/Dialogue Info**: If the HUD or world visually shows the bridge collapsed, the companion reacts to the consequence (*"Great. We take the aqueduct."*) rather than narrating the obvious (*"Look! The bridge has collapsed!"*).
- **Naughty Dog & Valve Subtext Economy (Neil Druckmann / Erik Wolpaw)**:
  - **Withhold Direct Emotion (Naughty Dog)**: Characters rarely announce *"I'm terrified you'll leave me."* Express inner conflict through practical deflection, short pauses, or shifted focus; trust animation micro-acting and silence over melodramatic monologues.
  - **Live-Play Reactive Delivery (Valve)**: Deliver character commentary and dark humor *while the player stays in motion* reacting directly to what the player just touched, broke, or ignored — never freeze controls to lecture backstory.
- **Yoko Taro — Backwards Emotional Architecture**: Lock the **final emotional gut-punch or thematic inversion** first, then plant quiet verbal echoes, ironies, and character promises backward into early acts so ordinary early exchanges hit with devastating hindsight at the climax.

## 3. Contextual Dialogue Priority Queue (*Hades*) & Reactive Bark Rules

### A. Greg Kasavin (*Hades*) Contextual Priority Queue
Eliminate dead repetitive NPC loops and turn player failure into **narrative forward momentum**:
- **State-Tagged Entry Schema**: Tag every dialogue beat and reactive bark with lightweight runtime predicates (`last_death_cause`, `equipped_weapon`, `boss_met`, `quest_stage`, `relationship_tier`, `play_once: true`, `priority: 1..100`).
- **Deterministic Selection Order**: Whenever an interaction or trigger fires, filter eligible lines by current world state and pop the **highest-priority unplayed line**:
  1. `Critical Story / Progression Milestone` (unplayed once-only plot beat)
  2. `Immediate Run Context` (specific enemy/trap that just killed the player, boss phase just reached, rare item just equipped)
  3. `Character Relationship & Arc Evolution` (evolving multi-beat side arcs)
  4. `Ambient / Generic Fallback` (only when higher buckets are exhausted, drawn from a shuffle-bag)
- **Failure-as-Momentum Rule**: In roguelikes and challenging action games, losing a run should unlock a fresh reactive response acknowledging *how* the player fell — turning frustration into curiosity to return to the hub.

### B. Barks & Ambient Chatter State Rules

Define deterministic playback rules for every reactive bark bank so companions and enemies never spam or clash with critical audio:
- **Per-Category Cooldown**: `8-20s` per speaker for combat barks, `45-90s` for idle exploration chatter; shared group cooldown (`4-6s`) so two NPCs never talk over each other.
- **Distance Attenuation & Line-of-Sight**: Trigger ambient NPC barks only within audible engagement radius (`12-18m`) and stop firing once the player exits hearing range.
- **Interrupt Priority Hierarchy**:
  1. `Critical` (Boss telegraph, story cutscene VO, player lethal warning) — interrupts lower priorities immediately.
  2. `High` (Quest objective update, companion tactical callout).
  3. `Normal` (Combat hit/taunt/reload barks).
  4. `Low` (Ambient idle chatter) — suppressed during combat or stealth tension; never restarts mid-sentence.
- **Variation Pool**: Author at least `3-5` non-repetitive variants per high-frequency bark event using shuffle-bag (no immediate repeat) selection.

## 4. Anti-AI-Cliché Lexicon (Auto-Reject in Review)

Actively scan and rewrite any narrative draft containing these overused LLM stock tropes:
- **Banned Openers**: *"In a world torn apart by..."*, *"A shadow falls across..."*, *"For centuries, peace reigned until..."*, *"Little did they know..."*, *"Unbeknownst to..."*
- **Banned Purple Metaphors**: *"echoes of the past"*, *"a tapestry of..."*, *"testament to..."*, *"beacon of hope"*, *"shrouded in mystery"*, *"whispers of ancient..."*, *"delve into"*, *"crucible of fate"*
- **Banned Empty Emotional Labels**: *"felt a chill run down their spine"*, *"determination burned in their eyes"*, *"the weight of the world"* — replace with concrete physical behavior, sensory detail, or tight subtextual dialogue.
- **Sign-Off**: Validate narrative voice, bark constraints, and cliché cleanup via `.ags/gates/cd-narrative.md` (`CD-NARRATIVE`).
