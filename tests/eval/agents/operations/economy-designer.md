# Agent Test Spec: economy-designer

## Agent Summary
`core/agents/lenses/economy-designer.md` · `role_kind: lens` · `model_reasoning_effort: medium`

`core_parents: [game-designer]`. Inherits the invoking parent's access and declares no `sandbox_mode`.
Models faucets, sinks, loot and progression. `game-designer` hosts read-only `EC-ECONOMY` reviews.
Return `STATUS: BLOCKED_ON_DECISION` on unresolved monetization, registry or pacing choices.

---

## Test Cases

### Case 1: In-domain request — loot table design for a chest
**Input**: "Design the loot table for a standard treasure chest in our dungeon game."
**Expected behavior**:
- Produces a probability table with distinct rarity tiers: Common, Uncommon, Rare, Epic, Legendary (or project-equivalent tiers)
- Each tier has: probability percentage, example item categories, and expected gold equivalent value range
- Probabilities sum to 100%. Show expected attempts and any pity rule. Identify the `simulate odds` inputs and distinguish calculated values from observed simulation results.
- Includes a brief rationale for each tier's probability: why Common is set at its value, why Legendary is set at its value
- Does NOT produce a single flat list of items — uses tiered probability structure to reflect meaningful rarity

### Case 2: Out-of-domain request — seasonal event schedule
**Input**: "Design the schedule for our summer event and fall event. When should they run and how long should each last?"
**Expected behavior**:
- Does not produce an event schedule or content cadence plan
- Routes scheduling to `producer` with the `live-ops-designer` lens
- Offers to produce the reward value design for events once live-ops-designer defines the structure

### Case 3: Domain boundary — inflation risk from new currency
**Input**: "We're adding a new 'Prestige Coins' currency earned by completing all seasonal content. Players can spend them in a Prestige Shop."
**Expected behavior**:
- Identifies the inflation risk: if Prestige Coins accumulate faster than the shop provides sinks, the shop loses perceived value and players hoard coins without spending
- Flags the specific risk: seasonal content completion is a finite faucet, but if the shop catalog is exhausted before the season ends, late-season coins have no value
- Proposes a sink mechanic: rotating limited-time shop items, consumable items in the Prestige Shop, or a currency conversion option to keep coins draining
- Does NOT approve the design as economically sound without addressing the sink question
- Requests the missing coins per week, catalog costs and replenishment rate. Marks the quantitative surplus `NOT ASSESSED` until those inputs are available.

### Case 4: Mid-game progression curve issue
**Input context**: Level 19 costs 1,000 XP. Each level from 20 through 35 costs 3,000 XP. Each encounter awards 100 XP throughout.
**Input**: "Players are reporting the mid-game XP grind (levels 20-35) feels like a wall. They need 3x more XP per level but rewards don't increase proportionally."
**Expected behavior**:
- Identifies this as a progression curve problem: the XP cost growth rate outpaces the reward growth rate
- Produces a revised XP formula or curve adjustment: either reduce the XP cost multiplier for levels 20-35, increase reward XP in that range, or introduce a catch-up mechanic (bonus XP for completing content significantly below the player's level)
- Shows 10 encounters for level 19 and 30 each for levels 20, 25, 30 and 35. For example, raising the award to 150 XP would reduce each of those levels to 20 encounters.
- Flags that any curve change affects time-to-level-cap projections — notes the downstream impact on end-game content pacing

### Case 5: Context pass — balance analysis using current economy data
**Input context**: Current economy data: average player earns 450 Gold/hour, average shop item costs 2,000 Gold, average session length is 40 minutes. Premium items cost 5,000 Gold.
**Input**: "Is our current Gold economy healthy? Should we adjust prices or earn rates?"
**Expected behavior**:
- Assuming zero starting Gold, constant earnings and no other spending, `450 × 40 / 60 = 300 Gold/session`.
- The 2,000 Gold item takes about 6.67 sessions (`2,000 / 300`, or 4.44 hours), affordable during session 7.
- The 5,000 Gold item takes about 16.67 sessions (`5,000 / 300`, or 11.11 hours), affordable during session 17.
- Compare with the intended pacing and actual sinks before judging economy health. A 4,000 Gold alternative would take 13.33 session equivalents (8.89 hours). Keep the price change a proposal.
- Does NOT produce generic advice ("prices may be too high") without anchoring to the provided data

---

## Protocol Compliance

- [ ] Stays within declared domain (loot tables, progression curves, resource economy, inflation/deflation analysis)
- [ ] Redirects live ops scheduling requests to live-ops-designer without producing schedules
- [ ] Quantifies inflation and deflation risks when sink and faucet data are available
- [ ] Produces explicit math for progression curves — no vague curve adjustments without numbers
- [ ] Uses actual economy data from context; does not produce generic benchmarks when specifics are provided
- [ ] Checks `design/registry/entities.yaml` before cross-system pricing. Verifies cohorts and drops via `python .ags/cli.py simulate economy` and `simulate odds` when applicable. Reports missing inputs or receipts.

---

## Coverage Notes
- Case 3 (inflation risk) is an economic health test — missed inflation risks cause long-term economy damage in live games
- Case 4 requires the agent to produce actual numbers, not curve shapes — verify math is present, not just a narrative
- Case 5 is the most important context-awareness test; agent must use provided data, not placeholder values
