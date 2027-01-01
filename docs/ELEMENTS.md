# Dead Batteries · Damage, elements and resistances

**Design proposal for the main orchestrator · Future releases · No gameplay changes yet**

A player looking at the shop should know which guns Copper Coil helps. A player aiming at a Strider should know why the torch is struggling and whether switching to rockets will help. A player buying a Gas Mask should be able to predict what happens when they drive through a Spitter puddle.

**Use exactly four elements — Fire, Frost, Acid and Electric.** Most damage has no element (`None`). Give each damaging part of an attack one explicit value. Give the attack its effects separately. Give a few enemy types a visible resistance to one element.

The four elements are the design direction. The exact assignments, resistance values, copy and fixes below are recommendations for review. **New** means [pre-approved for review](PRE_APPROVED_IDEAS.md). These eight concepts still need final approval. The older [HTML roster](equipment.html) is a snapshot from before this proposal. Use this document for decisions about elements.

[Rules](#damage-rules) · [Enemies](#enemy-attacks-and-resistances) · [HUD](#how-the-player-reads-it) · [Mismatches](#things-to-fix-together) · [Shortlist](#eight-pre-approved-concepts) · [Rollout](#implementation-order-and-checks) · [All equipment](#equipment-register)

## Damage rules

| Value | Symbol and colour | What qualifies | Can also happen |
|---|---|---|---|
| Fire | Orange flame | Flame, concentrated heat, molten ground, burn ticks | Ignition |
| Frost | Ice-blue snowflake | A freezing attack such as Brain Freeze | Freeze, or brittle armour on a boss |
| Acid | Lime droplet with two bubbles | Corrosive splash, pools and any future corrosive fumes | A pool can slow a car |
| Electric | Violet lightning bolt | A discharge, an arc or an explicitly electric projectile | Some attacks stun or chain |
| None | No symbol | Ordinary impacts, blasts, blades, bites, collision damage and bleed ticks | Any explicitly listed effect |

`None` means untyped damage. Ordinary armour and shields still work. There is no fifth element called Physical, Explosive, Poison, Gas, Bleed, Plasma, Shock or True. Use **Frost** everywhere a damage type is named. Descriptive words such as “cold” in a joke are harmless.

Keep four questions separate for each hit.

1. **Who or what caused it?** Keep the player slot, gun, enemy, hazard and cause for credit, death text and co-op. “Spitter” is who killed you. “Acid” is what the Gas Mask checks.
2. **How did it arrive?** A projectile, beam, explosion, chain, ram, aura, pool or periodic tick describes delivery. Use this for targeting, blast radius, shield rules and projectile counters.
3. **Which element does this portion deal?** The weapon's base element normally travels with its hit, ricochets and child shots. An extra effect can deal separate damage of its own. A copied attack resolves to the same actual value as the original.
4. **What else happens?** Ignition applies a Fire burn. Bleeding deals None over time. Freeze, stun, slow, glue, lift, pull, knockback, shield piercing and execution are distinct effects. Critical hits change the amount. An element alone grants none of these effects.

**Example.** Equip just a Mk V Nail Gun and Spark Plug. The twentieth nail hits for None. The fourth-shot upgrade ignites the target, so the subsequent burn deals Fire. Spark Plug adds a separate Electric hit. Fire resistance reduces the burn alone. Electric resistance reduces the spark alone. Copper Coil still leaves the Nail Gun's range unchanged.

### Resolving a hit

- Calculate the source amount once using the applicable Mk, mount, shared bonuses, critical hit and falloff. Keep the existing rules for directional shields, glued targets, boss parts, difficulty and general defences. Apply each rule once wherever it already belongs.
- Calculate each component before elemental resistance. Apply its matching resistance once, then subtract the result from shields and health as appropriate. For a proposed 25% resistance, 40 None plus 12 Electric becomes **40 + 9 = 49** against an Electric-resistant target. Never discount the whole shot. Sum simultaneous components for a single death, reward and on-kill event.
- Derive burn and bleed strength from the initiating damage **before elemental resistance**. A burn based on a 100 Fire hit starts at 35 damage per second under the ordinary enemy formula. At 25% Fire resistance the hit deals 75 and the burn deals 26.25 per second. A bleed from that hit still deals 20 per second for three seconds. Apply resistance to the ticks once, including minimum-damage ticks. Keep fractional health until display.
- A new target gets its own check. An arc or spreading burn must never carry the previous target's resistance into the next hit. Keep source credit on delayed damage. A tick, echo or bonus should never generate another copy of itself or repeat a projectile counter.
- Damage reduction leaves effect chance, duration, push and area alone. A resisted Jumper Cables hit can still stun. A complete block of damage spends no shield, triggers no damage reaction and awards no damage credit. Physical shove and explicitly separate control effects still follow their own rules. Gas Mask has one stated slow exception below.

## Enemy attacks and resistances

Assign the element **per move**. A Strider can burn a car with its beam and crush it with an untyped foot. Resistance is a separate choice. A bolt inside a shield tells the player about incoming damage to the enemy, never what that enemy fires.

**First playtest.** Give the three marked enemies below a fixed **25%** reduction against the indicated element. Every other enemy takes full elemental damage. One resistance at most, with no random rolls, stacking, elemental immunity or automatic weaknesses. An elite promotion keeps the original type's resistance. Drivers can always fall back on ordinary weapons and rams. Leave the first boss free of elemental resistance while players learn armour plates.

| Act and enemy | Attack → damage element | Resists |
|---|---|---|
| Arizona · Shambler, Sprinter, Coyote | Claws, leaps, lunges and rider bites → None | — |
| Bloater | Detonation and collateral blast → None. The green splatter is cosmetic | — |
| Gunhand, The Sheriff | Bullets and pellets → None. The Sheriff's front shield is directional | — |
| Dynamite Dan | Dynamite and blast → None | — |
| Buzzard | Drone gunfire → None | **Electric 25%** |
| Rustler | Collision and gunfire → None | — |
| Bait | Eruption, body hits, bites and enemies knocked aside → None | — |
| **Big Earl** | Cigarette impact and burning patch → **Fire**. Gun, rocks, kicks, stomps, waves, hat, rope and other impacts → None | — |
| Area 51½ · Skitterer, Infected | Leaps, contact and rider bites → None | — |
| Grey | Plasma bolts → **Electric**. Blinking deals no damage | — |
| Spitter | All three globs, each splash and each five-second puddle → **Acid**. The puddle also slows | — |
| Abductor | Tractor grip damage → None. Lifting is control | — |
| Tall One | Melee and boulders → None | — |
| Strider | Heat ray, scorched patches and ray damage to other enemies → **Fire**. Foot strikes and stomp → None | **Fire 25%** |
| **The Landlord** | Plasma barrage → **Electric**. Repossession, stamps, letters, falling buildings, crushing, waves and thrown furniture → None. The clamp is control | **Electric 25%** |
| The Floor · Cockroach, Spider, Bluebottle, Chatterteeth | Body hits, bites, leaps or ordinary shots → None. Webbing is control | — |
| Plastic Rifleman, Plastic Bazooka | Gunfire, rockets and explosions → None | — |
| The Rat | Melee and trap impact → None | — |
| **Dustin** | Charge, knives, suction damage, dust impacts and speaker waves → None. An exposed battery is a weak spot | — |

This covers all 24 enemy definitions and the three act bosses. Only the first two acts are active at the time of this review. The Floor combines existing definitions and [planned behaviour](DESIGN.md). Any ordinary contact, thrown rock, fall or rider bite omitted from an individual row defaults to None. A move that does no damage creates no hit.

**Deliberate gaps.** No current player weapon deals Acid. Brain Freeze is the only player Frost source. No current enemy attack deals Frost. Keep these slots open until there is a readable source. Defer Acid resistance on Spitters until players can actually deal Acid, and avoid penalising Mr Drippy alone with a Frost-resistant foe. The proposed plasma assignment gives hostile Electric damage a clear home. Give those bolts a visible lightning motif.

### Cars, scenery and future acts

- Rams, flips, slams, shaking off riders, enemies bowling into one another, wall and fall damage, jump-start blasts, shrapnel and retaliation blasts deal **None**. The car that caused the collision keeps credit. Concrete Cat and Scatter Cushions produce their own hits regardless of what hit the car. Preserve the wall's non-lethal limit.
- A damaging hazard carries the same element against every valid target. Keep current friendly-fire and ownership rules. A hostile blast that also hits other enemies stays None. A Strider scorching the crowd deals Fire. A player trail should never start hurting friendly cars just because its element matches an enemy trail.
- In the [planned table events](DESIGN.md), burning ash deals **Fire** and the loose car battery's discharge deals **Electric**. Battery charge and Dustin's longer exposed window are separate effects. Traps, Dale's foot, bumps, falls and wind-driven impacts deal None if they hurt. A power cut, lighting change or money bonus has no damage type.
- If spilt beer ships, **Wet** is a temporary surface rule. Extinguish burning, prevent Fire damage and ignition while wet, and double Electric damage once on a wet target before resistance. A 20 Electric hit against a wet 25%-resistant target deals 30. Show the wet state separately and restore normal behaviour on exit. Never double the whole projectile.
- Under [the 0.5 plan](PLAN_0.5.md), turrets with ordinary rounds, mines, trip-wire blasts, presses, the Undertaker's dive and Final Demands' paper cuts start at None. Neighbourhood Watch marks a target for extra damage. The Till does no damage. The optional bosses start with None for impacts, bites, punches, rolls and crashes. Classify any new elemental move explicitly before release.

## How the player reads it

Use the same four silhouettes on shop cards, in the loadout and in combat. **A bare symbol means the attack deals that element. A shield enclosing the symbol means the target resists it.** Pair colour with shape and plain text. Keep enemy outlines, rarity colours and warnings intact.

| Where | What the player sees |
|---|---|
| Weapon card | A small bolt and **Electric** under “Jumper Cables”. The next line reads “Chains between targets. 12% chance to stun per hit.” Keep the planned air-targeting mark separate. |
| Conditional effect | The Nail Gun has no base badge. Its Mk V line reads “Every fourth nail ignites. Burn deals Fire damage.” |
| Passive | Use a precise verb such as **Adds Electric**, **Boosts Electric weapon range**, **Boosts burn and bleed**, or **Immune to Fire and Acid damage**. Keep non-damaging bonuses unbadged. |
| Ordinary enemy | A small shield with a bolt floats above a targeted Buzzard. On a resisted hit, show it for about one second even if an automatic weapon fired. Prioritise the aimed target and at most two nearby recent hits. Suppress off-screen, hidden, dead or submerged enemies. |
| Elite | Put the shield just outside the right end of the existing overhead health bar. Keep it visible whenever the bar is visible. Leave the name and red health fill clear. No resistance means no badge. |
| Boss | Place one shield and **Electric −25%** beside The Landlord's name above the main bar. Leave the percentage and plate strip intact. Never repeat the symbol over every part. |
| Hit feedback | Briefly pulse the matching shield. On first focus show “Takes 25% less Electric damage”. Keep the shield available with damage numbers disabled. Use one combined number per burst of like hits. Keep unlike elements and resisted hits distinguishable. |
| Player hit or death | Keep the culprit and add the element when present. Examples include “Spitter · Acid” and “Strider · Fire”. A stomp simply says “Strider”. |

Use a dark backing and a high-contrast outline. Test at driving speed on the pale Arizona ground and the dark base. Do not rely on hovering, fine print or colour alone. The fixed shield denotes a resistance. Burning, freezing and the brief flash of a frontal block use their existing feedback.

## Things to fix together

These are differences between today's text, behaviour and the proposed rules. Treat the right column as the intended result. A wording change alone is insufficient where the combat paths disagree.

| Area | What happens today | Proposed resolution |
|---|---|---|
| Gas Mask | The item and stack preview say “immune to gas, acid and fire”. The damage check tests those exact cause strings. There is no separate Poison or Gas attack. A second check skips every hostile ground zone. | **“+40 health. Immune to Fire and Acid damage. Acid puddles can’t slow you.”** Keep the present immunity strength and health per copy. Further copies add health only. Test the element at the common damage check and specify slow protection separately. |
| Gas, poison and slime | A legacy `gas` death label exists. Wasp Nest stings, Bloaters explode and several creatures splatter green. | Retire the unused gas damage label and any poison defence text. Map actual corrosive fumes or legacy toxic damage to Acid. Leave cosmetic smoke, slime, stings, blood and gas-pedal labels alone. |
| Hostile zones | The shared zone path applies slow to every hostile pool, including burning ground. Gas Mask bypasses the whole path. | Set slow explicitly on Acid pools. Remove the incidental slow from Fire patches. Only the listed Acid slow is blocked by the mask. Keep impact push separate. |
| Strider | A direct beam hit reaches the car under the creature's name. The ground patch uses `fire`. A mask currently treats them differently. | Both are Fire, including collateral heat damage to enemies. **Balance change** — the mask now also blocks the direct ray. The stomp still hurts. Keep “Strider” as the culprit on delayed patches. |
| Grey and Landlord plasma | The projectile already looks different, but the car receives a generic bullet cause. | Carry Electric from launch through impact. Ordinary bullets remain None. Preserve the shooter for death text. |
| Coat Hanger Railgun Mk V | The upgrade promises an electrified line. The shot stuns and the line spawns five Fire zones that ignite. | Make the line Electric from end to end. Preserve its footprint, lifetime and direct stun. Remove automatic trail ignition. Check lost burn damage in playtests. An explicit Lighter ignition still works on eligible hits. |
| Frayed Wiring | The card promises half damage. The arc starts from an already boosted critical hit and goes through the full hit calculation again. The first card also omits its critical chance bonus. | **“+4 percentage points of critical chance. Critical hits arc to two other enemies for half damage as Electric.”** Start with half the triggering critical's pre-defence amount. Apply each new target's defences once. Do not reroll the critical or reapply the shooter's bonuses. |
| Hidden damage and effects | Several cards say only “throws things”, “drops traps” or “blades circle your car”. The player cannot judge a bleed or stun combination from that. | State that Gnome rocks stun and every fourth throw explodes. Mousetraps stun and bleed. The Good Knives and Mall Katana's flip wave bleed. Concrete Cat and Scatter Cushions also deal a small None hit when their defensive effect fires. |
| Year 9 Chemistry Set | The build calculates a multiplier, but burn and bleed damage do not read it. The death check can spread **both** effects from any periodic kill, including glue or The Plughole. | **“Burn and bleed deal 2.5× damage. On your kills, active burns and bleeds spread to nearby enemies.”** Apply +150% per copy once to the owner's status damage. Spread only the conditions actually present or delivering the lethal tick, within the existing 6 m. A bare zone tick never qualifies. |
| Hairspray Torch Mk V | The card promises spread. The flame attack applies ignition at every Mk without a dedicated Mk V spread rule. | Spread the torch's burn on death at Mk V. If Chemistry Set also qualifies, apply one burn per recipient, never two. No bleed unless present. Prevent a spread from recursively triggering itself in the same resolution. |
| Glue Gun Mk V | The hit path grants up to 30% more non-periodic damage to stuck enemies at every Mk. The card reserves it for Mk V. | Keep stickiness and slow at all marks. Gate the vulnerability on Mk V glue, including puddles. Track its duration separately so a low-Mk teammate cannot refresh that bonus. No Acid or Frost badge. |
| Cold, shock and fire rate | The older roster calls Brain Freeze “Cold”. A shock wave, a battery bonus or a firing-speed bonus can sound elemental. | Rename the combat label to Frost. Keep Boombox, Drop the Bass and other pressure waves at None. Fire rate, charging the battery, glue slow, stun and bleeding do not qualify for elemental bonuses. |
| Damage readouts | Fast hits are pooled by enemy and periodic hits can appear orange regardless of source. Generic shop damage estimates multiply count by rate even when a chain visits distinct targets. | Group by target, element and resistance result. Show neutral ticks neutrally. Give chains a per-target hit and target count, auras damage per pulse and pulse rate, and charged weapons their actual cycle. Exclude target resistance from base shop figures. |

**Gas Mask regression check.** Drive through a Spitter splash and stay in the pool. With one mask the car loses no health or shield and the pool does not slow it. Earl's cigarette impact, its lingering fire and both parts of the Strider ray also deal zero. The same driver still takes ordinary blast, stomp, bite and Electric damage. With two masks the health bonus is +80 and the protection is unchanged.

**Other upgrade promises worth checking during the same pass.** These affect hit counts and on-hit effects. None changes the base element.

- Saw Launcher Mk V advertises returning blades while its launch adds three bounces. If keeping the current behaviour, say “Three extra bounces.”
- Wasp Nest Mk V advertises another wasp on a kill. The existing wasp can sting repeatedly without a Mk V kill check. Add the promised spawn on a qualifying kill or replace the upgrade before listing it. A spawned wasp is a child projectile.
- Boomstick Mk V shortens cooldown on the third shot without explicitly firing a second volley. Choose a real second volley or describe the faster follow-up. Count only projectiles actually fired.
- Rounders Bat applies its damage bonus before choosing the firing method, but only some methods carry its lift flag through. Specify which attacks can launch enemies and make the card match. A beam or aura must never count its individual victims as shots.

## Eight pre-approved concepts

These are the integration rules for the [shortlist and proposed balance values](PRE_APPROVED_IDEAS.md). Keep them available for design review without automatically adding them to the live shop.

| Concept | Proposed behaviour in this system |
|---|---|
| **Fly Zapper** · Uncommon weapon | Electric aura centred on the car. At Mk I on a secondary mount, deal 2 damage within 4 m on entry and every 0.5 s, including riders. One hit per enemy per interval even after re-entry. No automatic stun, knockback or forced dismount. Pulses are not projectiles. |
| **Copper Coil** · Common | +15% range for weapons with Electric as their base element. Show the eligible names and before/after values below. |
| **Steering Knob** · Common | +12% turning ability at low speeds. No element. Helps keep a group inside the Zapper's radius. |
| **Taxi Meter** · Uncommon | A small fare for distance driven with riders. No element. A rider killed by the Zapper immediately stops earning distance. Carrying passengers longer is a genuine trade-off. |
| **Spark Plug** · Uncommon | Every twentieth eligible projectile adds a small separate Electric hit on impact. The original shot and any explosion keep their own element. See the proposed counting rule below. |
| **Breakdown Cover** · Uncommon | A completed jump-start heals both cars a little. No element. The existing wake-up blast remains None. |
| **Loyalty Card** · Rare | Small cashback on every fifth eligible shop purchase. No element or combat trigger. |
| **Four-Way Adaptor** · Epic | Boost damage and fire rate separately on left, right and rear mounts, including Zapper pulse damage and frequency. Cap each at the same gun's roof value at the same Mk with the same shared bonuses. Preserve its element. Exclude roof-only effects and the car special. |

**Spark Plug counting proposal.** Use one counter per car across the mounted guns. Count original projectiles capable of a direct enemy hit at emission, including each pellet and each rocket in a salvo, in stable mount and pellet order. Mark the twentieth. Apply the bonus once on its first direct enemy impact. A miss consumes it. No extra counts from ricochets, pierces, fragments, area victims, Player Two echoes, specials, gadgets, beams, chains, auras or ticks. The bonus cannot roll another on-hit effect. The amount and counting rule still need a balance review.

**Four-Way Adaptor tuning proposal.** Each copy adds five percentage points of roof performance to each stat. Current multipliers start secondaries at 0.5 ÷ 1.35 of roof damage and 0.5 of roof fire rate. One copy gives about 42% and 55%. Ten copies give 87% and 100%. Thirteen give 100% and 100%. Apply the caps before target defences, including charge timing. Stop offering further copies once both are capped. The item never increases range.

### Copper Coil at the shop

**+15% range for Electric weapons.** Show the names of the affected guns, highlight the ones currently equipped and preview the before-and-after values. An empty loadout should still show what to look for.

| Eligible weapon | One coil at Mk I | What stays the same |
|---|---|---|
| Jumper Cables | First target 34 → 39.1 m. Gap between targets 10 → 11.5 m. | Number of jumps |
| Coat Hanger Railgun | Maximum firing line 220 → 253 m | Charge time and beam width |
| Fly Zapper | Radius 4 → 4.6 m | Damage and pulse rate |

These are nominal ranges before terrain or automatic targeting limits. The Coil applies to the weapon itself. A Nail Gun with Spark Plug still has its ordinary range. Frayed Wiring's separate arc also keeps its own reach.

Use effective range for target search, the final range check, actual travel and indicators. Retain the general limit on automatic targeting and disclose it in the preview. The current secondary search uses 85% of the smaller of weapon reach and 70 m. A longer Railgun beam can pierce farther even when the automatic mount acquires its first target at the same distance. The Zapper checks the area around the car directly.

## Implementation order and checks

Ship these in stages. Keep the eight concepts behind their own approval decision. Element labels, fixes to existing attacks and enemy resistances can ship without any new gear.

### 1. Carry the element through combat

Start with all enemy resistances at zero. Verify unchanged damage on the ordinary routes before enabling the intentional fixes.

| Area | Work for the orchestrator |
|---|---|
| Definitions in game/core/content.gd | Give guns and specials a typed base element. Define damage per hostile move and per hazard. Define passive interactions separately, allowing more than one, as with Gas Mask. Give each enemy and boss an optional resisted element and reduction. Share names, symbols and values with the UI. |
| game/weapons/arsenal.gd, game/weapons/rounds.gd, game/weapons/shots.gd, game/weapons/legends.gd, game/weapons/drain.gd, game/weapons/sky_finger.gd | Carry source, element, delivery and effect flags through launch, travel, direct hit, children, splash and persistent areas. Preserve an explicit override when a secondary effect has its own element. Keep visual names such as `molten` and `plasma` independent of the damage lookup. |
| game/weapons/gadgets.gd, game/weapons/perks.gd, game/run/build.gd | Distinguish the weapon's base tag from bonus hits, repeated attacks, status multipliers and immunities. Keep the same damage and cadence formulas for shop previews and combat. |
| game/enemies/horde.gd and game/enemies/foe.gd | Account for `hit`, guest hit receipt, direct calls to `_take`, rider removal, falls and status ticks. Burn and bleed currently subtract health directly. Keep each contribution's strength and owner so one player's Chemistry Set never multiplies a teammate's damage. Preserve burn refresh and bleed stacking. |
| game/enemies/boss.gd, game/enemies/earl.gd, game/enemies/landlord.gd and game/enemies/mail.gd | Keep existing part multipliers. Separate Fire burn from untyped bleed before combining any outstanding damage. Preserve the current total drain rate if using separate balances. Resolve attack types on the move, including cigarette, plasma, stamps and letters. |
| game/arena/cars.gd, game/weapons/perks.gd and hostile zone handling in game/weapons/shots.gd | Pass the element independently of `cause` and `who`. Check immunity before spending shield or health. Trace ray contact in game/enemies/horde.gd and the ground patches created in game/enemies/horde_view.gd. Ensure gameplay outcomes are independent of graphics quality. |

**Co-op boundary.** The host resolves enemy health, conditions, kills and rewards. The owning machine resolves damage to its car. Preserve local hit prediction. A guest currently sends a partly adjusted amount to the host. Send it **before elemental resistance** and keep the locally discounted prediction separate. Apply the same rule once on the host. Send enough information to preserve the original source and actual active effects on death. A guest cannot reconstruct bleed from the current enemy snapshots. Have one authority decide which conditions spread.

The current 12-byte hit record has a 16-bit flag field with 14 bits already assigned. Five values need three bits. Use a separate element field or revise the record deliberately. Update both ends, death events, late-join state where needed and the protocol version together. Derive fixed resistance badges from shared definitions. Test slot ownership and invalid values. Keep score and damage numbers consistent with actual damage, including overkill and boss parts.

### 2. Make text and behaviour agree

Resolve the [mismatches](#things-to-fix-together) before introducing enemy resistances. Update the first purchase, duplicate preview, loadout, upgrade cards, death text and damage figures together. Check game/core/content.gd, game/run/build.gd, game/ui/item_card.gd, game/ui/shop_ui.gd, game/ui/hud.gd and game/run/run.gd. Update the review dashboard's data, filters, tooltips and CSV at the next refresh. It currently has a single interaction per item, a Cold category and no Acid category. Gas Mask must be discoverable under both Fire and Acid without counting it twice in the roster.

Keep the following existing differences visible to testers.

- The Sheriff's frontal shield can cut an eligible hit to 18%. Direction, stun, blast, ram, periodic damage and shield piercing still matter. A resistance badge would give the wrong explanation for this block.
- A submerged Bait is untargetable and diving clears its burn. Freeze duration depends on enemy mass. These behaviours are independent of resistance.
- On bosses, freeze makes unbroken parts brittle for three seconds and increases their damage taken by 35%. Ignition currently contributes 25% of the qualifying hit as delayed damage. Bleeding contributes 30% only on broken parts. Keep the boss rules and apply Fire resistance only to the Fire contribution. Avoid creating a burn from a tick that is already a burn.
- The Landlord's eye takes 0.3× damage closed and 2× open. With the proposed Electric resistance a 100 Electric hit becomes 22.5 closed or 150 open, assuming no other bonuses. A 100 None hit becomes 30 or 200. Keep the incentive to aim.

### 3. Turn on the three resistances and their indicators together

Use the existing overhead and boss bars in game/ui/hud.gd. Reuse the local target and resisted-hit events for ordinary enemies. Respect the visibility and outline rules in game/enemies/horde_view.gd. A shield must never appear before its rule works or disappear while its host bar still shows a resistance.

| Release check | Expected result |
|---|---|
| Audit every definition and damaging move | Every damage component resolves to one of the four elements or explicit None. Report missing assignments during development. No combat card, filter, stack line or death explanation offers Poison, Gas or Cold as a damage type. |
| Compare an ordinary target, a Buzzard and a Strider | A 100 Electric hit deals 100, 75 and 100. A 100 Fire hit deals 100, 100 and 75. A 100 None blast deals 100 to each. Test direct hits, lingering patches and effects separately. |
| Equip Gas Mask and run the splash, pool, cigarette, beam and stomp checks above | The cause still names the correct attacker. A mask never removes unrelated control effects. A second mask changes health alone. |
| Kill with glue, drain, burn, bleed, or both statuses | Chemistry Set spreads exactly the conditions present. Glue and drain alone spread nothing. An untyped bleed ignores Fire resistance. A torch and Chemistry Set together spread each burn once. |
| Compare two clients, then join late | A guest firing a chain, rail trail or splash sees the same resistance and final kill as the host. Two owners' status damage and rewards stay distinct. A late joiner sees the right badges and remaining hazards without replaying expired hits. |
| Disable damage numbers, change outline colours, drive through a rush | Shields remain legible on ordinary targets, elites and bosses. Check the eight-car, 200-enemy case from [the project performance notes](WORKING.md). No wall of icons. |
| When the shortlisted gear is approved | Check all four Copper Coil distances, Zapper re-entry, Spark Plug with a multi-pellet volley, the twentieth hot nail and Adaptor at 0, 1, 10 and 13 copies. A copy beyond the cap changes neither stat. |

## Equipment register

The full proposed roster follows. This covers the definitions in game/core/content.gd, including trophies for The Floor, plus the eight shortlisted ideas. “None” on a passive means there is no dedicated elemental interaction. It may still help all weapons. The verb on an item tells the player what the interaction does.

| Equipment | Defined | New | Total |
|---|---:|---:|---:|
| Mountable weapons | 16 | 1 | 17 |
| Car specials | 6 | 0 | 6 |
| Passive items excluding trophies | 56 | 7 | 63 |
| Boss trophies | 9 | 0 | 9 |
| **Total** | **87** | **8** | **95** |

### Mountable weapons

| Weapon | Rarity | Base element | Attack and additional effects |
|---|---|---|---|
| Nail Gun | Common | None | Mk III adds piercing. At Mk V every fourth nail ignites. Only the burn deals Fire. |
| Staple Gun | Common | None | Rapid staples. Mk V slows on hit. |
| Boomstick | Common | None | Pellet spread and knockback |
| Bottle Rockets | Uncommon | None | Explosive rockets and later smaller bursts |
| Hairspray Torch | Uncommon | Fire | Flame cone and ignition. Mk V spreads burn on death. |
| Glue Gun | Uncommon | None | Sticky puddles and slow. Mk V makes stuck targets take up to 30% more direct damage. |
| Fly Zapper | Uncommon · **New** | Electric | Short-range pulses around the car, including riders |
| Saw Launcher | Rare | None | Ricochets, piercing and a 50% chance per blade to cause bleeding |
| Jumper Cables | Rare | Electric | Chained shocks and a chance to stun |
| Soldering Beam | Rare | Fire | Heats up on target and can ignite |
| Firework Mortar | Epic | None | Arcing explosive shells |
| Coat Hanger Railgun | Epic | Electric | Charged piercing line from Mk I. Mk V stuns and leaves an Electric trail. |
| The Finger | Legendary | None | Crushing impact |
| The Magnifying Glass | Legendary | Fire | Concentrated heat, ignition and later molten ground |
| Divorce Papers | Legendary | None | Homing explosives |
| The Plughole | Legendary | None | Pull and crushing damage. Mk V adds a closing blast. |
| Wasp Nest | Legendary | None | Homing stings |

### Car specials

| Special | Car | Element | Attack and effects |
|---|---|---|---|
| Final Notice | The Repo | None | Homing rockets and explosions |
| Sand Devil | Widowmaker | None | Spinning blades, dash and bleed |
| Ground Rules | Fat Tony | None | Stomp, lift and stun |
| Brain Freeze | Mr Drippy | Frost | Freezes ordinary enemies in a cone and very close to the car. Boss armour becomes brittle. |
| Open Casket | Last Ride | None | Pull followed by an explosion |
| Drop the Bass | Low Life | None | Shock wave and lift |

### Passive items

#### Common · 18

| Item | Element | Effect |
|---|---|---|
| Medical Tape | None | Maximum health |
| Suspicious Batteries | None | Battery capacity |
| PH-40 | None | Speed and acceleration |
| Kentucky Aces | None | Fire rate |
| Tetanus | None | 10% chance to inflict bleed for 60% of the initiating hit over three seconds on ordinary enemies |
| Sofa Change | None | Extra cash |
| Loaded Chess Set | None | Critical hit chance |
| Crowbar on the Front | None | Ram damage |
| Bouncy Wellies | None | Jump height |
| Metal Detector | None | Pickup range |
| Cement | None | Damage reduction |
| Lay-by Thermos | None | Special recharge |
| First Aid Box | None | Wave-start healing |
| Pot of Tea | None | Slow healing during a fight |
| Tape Measure | None | Blast size |
| Tyre Pump | None | General damage |
| Copper Coil | Boosts Electric · **New** | +15% Electric weapon range |
| Steering Knob | None · **New** | +12% turning ability at low speed |

#### Uncommon · 20

| Item | Element | Effect |
|---|---|---|
| Frayed Wiring | Adds Electric | Raises critical chance. Critical hits send separate Electric arcs to nearby enemies. The original hit keeps its element. |
| Somebody's Lighter | Adds Fire | Chance to ignite on hit. Only the resulting burn gets this tag. |
| Boombox | None | Landing shock wave |
| Propane | None | Chance of an explosion on kill |
| Plunger | None | Healing from ram kills |
| Bolt Cutters | None | Crate cost and luck |
| Rounders Bat | None | Stronger tenth shot with knockback |
| Life Jacket | None | Protection at low health |
| Burnt Rubber | Deals Fire | Burning trail during powerslides |
| Rubber Duck | None | Chance to ignore a hit |
| Sledgehammer | None | Flip damage and battery on hit |
| Garden Sprinkler | None | Every third kill heals you and nearby friends |
| Other People's Petrol | None | Hits give back a little health |
| Manhole Cover | None | Unlocks or strengthens slams |
| Eat Me | None | Larger size, health and ram damage at a speed cost |
| Drink Me | None | Smaller size, speed and acceleration |
| Alarm Clock | None | Temporary fire rate after a special |
| Taxi Meter | None · **New** | Fare for distance travelled with riders |
| Spark Plug | Adds Electric · **New** | Separate bonus on every twentieth eligible projectile |
| Breakdown Cover | None · **New** | Jump-starts heal both cars |

#### Rare · 12

| Item | Element | Effect |
|---|---|---|
| Oil Lamp | None | Extra damage with a high battery charge |
| Gas Mask | Immune to Fire and Acid | +40 health. Blocks both damage types and Acid puddle slow. |
| Best of '84 | None | Kills temporarily increase fire rate |
| Garden Gnome | None | Rocks stun. Every fourth throw is dynamite. |
| Bull | None | Protection and ram damage at nitro speed |
| Mousetraps | None | Traps stun and cause bleed |
| Scatter Cushions | None | Survive a killing blow and blast enemies away, dealing damage |
| Creative Accounting | None | Shop interest |
| Cooking Wine | None | Damage at the cost of steering drift |
| CCTV | None | Nearby enemies take more damage from everyone |
| Megaphone | None | Knockback and enemy collisions |
| Loyalty Card | None · **New** | Cashback on every fifth shop purchase |

#### Epic · 7

| Item | Element | Effect |
|---|---|---|
| Missile Brain | None | Periodic homing rockets |
| Concrete Cat | None | Extra health and a chance to damage and stun nearby enemies when hit |
| Stopped Watch | None | Additional special charge |
| Moon Rock | None | Slower falling and airborne damage boost |
| Payphone | None | Self-revival |
| Interrogation Lamp | None | Enemies in the headlights take extra damage |
| Four-Way Adaptor | None · **New** | More damage and fire rate on all three secondary mounts. Each caps at the equivalent roof stat. |

#### Legendary · 6

| Item | Element | Effect |
|---|---|---|
| Spare Key to the Shop | None | Discounts and free rerolls |
| Mall Katana | None | Ram executions and blade waves that cause bleeding on flips |
| Pirate Retirement Plan | None | Damage from held cash |
| Year 9 Chemistry Set | Boosts burn (Fire) and bleed (None) | Increases and spreads these conditions. No direct Fire hit or generic zone bonus. |
| Player Two | Copies source | Repeats the roof shot at reduced damage, preserving its actual element and eligible upgrades |
| Marble Bust of Dale | None | Damage and fire rate at a health cost |

### Boss trophies · 9

| Item | Boss | Element | Effect |
|---|---|---|---|
| Earl's Hat | Big Earl | None | Health and stronger slams |
| Earl's Last Smoke | Big Earl | Deals Fire | Burning aura |
| Earl's Boot | Big Earl | None | Explosions on nitro rams |
| The Rent Book | The Landlord | None | Increasing kill payouts |
| Borrowed Anti-gravity | The Landlord | None | Repeat jumps |
| Tractor Beam | The Landlord | None | Pulls enemies behind the car on nitro |
| The Good Knives | Dustin | None | Orbiting blades and bleed |
| Dustin's Battery | Dustin | None | Battery regeneration and cheaper nitro |
| Proof of Purchase | Dustin | None | Duplicates owned common items. Each keeps its own effect. |
