# The Landlord, rebuilt

For release 0.4.5. What the owner asked for, in their words: in the first phase it is good that he is **slow, but he needs to hit hard**. He sends **rockets that have to be dodged**, and from time to time he **charges a deadly laser at one player that cannot be dodged: one has to hide behind a wall**. On the ground he becomes a **spinning top with blades, very fast, that runs round the arena and wrecks everybody**. Strong and slow in the air, then fast and brutal down there. The boss of 0.4.3 is too weak.

This page is the plan. What is built and how strong it came out goes to the end of it.

## What it should feel like

| | In the air | On the ground |
|---|---|---|
| He | hangs there like a thundercloud, few things at a time, each of them enormous | never stands still until he is dizzy |
| You | look up: count rockets, look for a wall | look round: where is the red carpet, where is he coming from |
| Mistakes cost | a third of a car (rocket), nearly all of it (laser) | half a car (blades) |
| Your chance | while he charges and right after it his eye is open | when he falls over |

Four rules hold for everything he does:

1. **It is shown before it hurts, on the ground or in the light, and what is drawn is what counts.** No hidden radius, no hit from something one could not have seen for at least as long as it takes to get out of it.
2. **Going on as before is always wrong, and so is standing still.** But there is always something that is right, and it is the same every time.
3. **The same for everybody.** Where things are follows from the shared clock and from messages that say what begins when. Every machine decides itself what has hit its own cars.
4. **He is slow in the air.** His flight stays as it is (`FlightPath`, `LandlordPilot`).

## Phase one: in the air

Keeps: his entrance, his flight, the boilers that have to be shot, lurching when one goes, shaking people off his roof, the stamp for whoever is under him, the light that lifts cars, his tenants, his post. Goes: `guns` as a move of its own. The guns go on shooting while he does other things (`_pester`), that is what they are for.

New order of what he likes to do: gas bill, inspection, stamp (only when somebody is within 45 m), then everything else, rarely.

### The gas bill (rockets)

He sends the gas bill: **gas bottles with tin fins**, red lead paint, GAS stencilled on them, about 2.6 m long and 0.9 m thick next to a car of 2.4 m. They leave through a chimney with a bang, climb, tip over, follow somebody, and come down on them.

- **How many:** alone 4. Two people 3 each. From three on 2 each, at most 14 in the air. They leave 0.18 s apart.
- **Flight:** up out of the chimney (0.9 s), over in an arc, then each hangs about 18 m above *its* player and follows, with a flame and a trail one cannot overlook. That takes until `LOCK` 0.85 s before it hits. Then it noses over and comes straight down onto one point, faster and faster. The impacts on one player are 0.6 s apart.
- **On the ground:** a thin ring under the player while it follows, the usual red circle (`Vfx.warn`, radius 6) from the moment it is locked. That circle does not move any more.
- **Where to:** the first where the car will be if it goes on as before, curve included (`_ahead`). The second where the car *is*. The third ahead again. So whoever keeps changing what they do is fine.
- **Who decides:** the host says for each: when it starts, which chimney, whom it is after, when it hits; and at the lock the point. Up to the lock every machine lets it follow the car as it sees it, and blends into the locked line within 0.15 s.
- **Roofs count.** If there is something solid between the rocket and its point (layer 1), it goes off up there. The host checks that when it locks and sends the point where it really ends.
- **Hurts:** radius 6 m, in the middle a good third of what a car can take at that time of the game, half of that at the rim (`squash`), and throws it away from there. Everybody in the circle, also his own people.

### The inspection (laser)

He inspects the property. Whoever he looks at has 3.4 s to get out of his sight.

1. He stops what he is doing. All his windows go dark, the eye opens. If he is closer than 35 m to whoever he has picked, he drifts away from them first (up to 1.5 s): a wall does not help against somebody who is right overhead.
2. **His eye lights the land up**: one red spotlight *with shadows*, pointing at that player and following them without lag. Everything it reaches is red. **Whoever stands in a shadow is safe.** That is the whole rule, and it can be seen. With it a thin red line from the eye to the car, or to whatever is in the way.
3. The charge: 3.4 s from when the light is on. The line gets thicker, the sound rises, for the last tenth of a second there is silence.
4. The shot: everything between the eye and the car at once. Seen: **90 % of a whole car**, past the rule that no blow takes more than 70 % (`CarTuning.ONE_BLOW` needs an exception by cause), armour counts. Not seen: whatever is in the way glows, smokes and throws sparks.
5. His eye stays open for 3 s, blind. Every hit on it counts double.

- **Seen** means: the line from the eye to the middle of the car does not go through anything solid of the world (layer 1). Other cars, enemies and he himself are no cover. Each machine decides for its own cars, at the moment of the shot by the shared clock. Anybody else within 2 m of the line in front of the first obstacle gets it too.
- **Only if there is somewhere to hide.** Before he begins, the host looks for a spot within 30 m of that player that is on the ground, can be driven to (`Flow.can_stand`), and from which something is in the way of his eye at the place where he will be. Nobody has one: he takes another player, or something else from his list. That spot is also where the computer drivers run to (`keep_off`).
- **How often:** for the first time below 92 % of his health or after 25 s, then every 24 to 32 s (`breath()` and `Difficulty.at().boss_rest` as for everything). Below 70 % two in a row: the second begins 1.2 s after the first shot.
- **At how many at once:** one for 1 and 2 people, two for 3 to 5, three for 6 to 8. One light that holds them all, or one each: whatever looks clearer and costs less.
- **On the screen,** for whoever is meant: `INSPECTION`, under it `HE CAN SEE YOU` in red or `OUT OF SIGHT` in green, and how long it still takes. For the others one line with the name of whoever it is. On "Stabilisers" it takes 4.6 s and 60 % of a car; on "No Refunds" the whole car.
- **How it looks** (`inspection.gd`, `game/vfx/shade.gd`): while he looks, sun, sky and the rest go dim (`WorldSky.hush`), so that red is the only light and black the only dark. Black alone does not say that one is safe: the shadow may be too narrow, or only dark concrete. So whoever is meant gets worn green paint on the ground where a whole car is really out of his sight, with a low glow along its edge for the view from a car, and a red film on what he does see. Both come from the same rays as the rule. The words stand on a plate, red or green, right under the bar with his health, because red words on red light cannot be read.

## Phase two: grounds maintenance (the spinning top)

Falls out of the sky as now, at half his health or without boilers, and wobbles until he lies there. Then he stands up on the point of his belly, folds six blades out from under his rim and turns into a lawn mower the size of a stadium. It is in the service charge. This replaces `roll` and `thump`; they go, with what only they need.

- **Shape.** He stands on the tip of his underside (`UNDER`: 10.27 m below his middle) and spins about his own axis, leaning into his curves by up to 9°. His rim is then about 10 m up, too high to hit a car. So the blades have to reach down: six bent, rusty mower blades on arms under the hull, tips 25 m from the middle, their edge from 0.5 to 2.2 m above the ground. Folded in, they lie flat under him and are not in the way of anything he does in the air.
- **Spinning up:** 1.8 s, with a ring of dust going out. Whoever is on him or under him then is thrown clear, without harm. Nobody can drive on him while he spins (cars ignore his decks, like `_ghost`), shots hit him as before.
- **Running:** from 30 m/s when he comes down to 42 m/s when he is nearly finished. Curves no tighter than 32 m. He picks somebody, goes *through* the place where they will be and 25 to 40 m on, curves round, and picks the next one. He never stops in between. The pieces of his way are decided by the host about 1.2 s before he is there, and never changed.
- **The red carpet.** In front of him, on the ground, lies the way he is going to take in the next 1.1 s, as wide as his blades reach. Always there, always true. Somebody in the middle of it who reacts at once gets out of it with the nitro, or sideways without.
- **Walls.** The curved edge of the table is his bowl: he runs up it a bit and comes back. Everything taller than about 3 m that is in his way throws him back like a pinball bumper: sparks, a blow one can feel, and it **costs him 2 s of his spin**. So luring him into a hangar is the best thing one can do. What is lower he goes over; loose things fly.
- **What the blades do:** half a car, and it is thrown 30 m/s outwards, in the direction they turn, and up. After that 1.2 s of peace from the blades for this car. Enemies in his way come apart, bosses' paydays excepted.
- **Dizzy.** After 16 s of spin he runs down: the sound drops, he wobbles for 1.6 s, and falls over with his blades in the ground. He lies there for 6.5 s, half a second less each time, but never less than 4.5. Everything done to him counts one and a half times, his eye double. His tenants throw furniture out of the windows (`rest`), less than now. Then he spins up again.
- **Below a fifth of his health** he loses blades while he spins: every 2.5 s one comes off and runs along the ground by itself, 40 m/s, 10 m wide, as high as a car. One jumps over it or drives round it. A third of a car.
- Dying while he spins: he goes over like a top that is done, and explodes where he lies (`grave`, `drop`).

## On the code that is there

- `game/enemies/landlord.gd` is 2000 lines and stays the one who decides. New things go into their own files next to it: the gas bottles, the inspection, the top (its way, its blades, its carpet). Same style as `mail.gd`, `rim.gd`, `flight_path.gd`, `landlord_pilot.gd`.
- Where he is has to come from the clock on every machine and run through `_carry`/`_pt` (see there), or whoever is near him sees him jerk. The way of the top can be a second `FlightPath`, or pieces of arc; whatever it is, somebody who joins in the middle has to get it (`catch_up`).
- The body: `tools/blender/vehicles/` has the script he was made with. The six blades and the gas bottle are new models, made there, dressed like the rest (`CarVisual.PARTS`, one atlas), and asked for with `PartPack.exists/open`, because the finished game only contains joined models. `Landlord.pieces()` and `Boss.looks()` must show them behind the loading screen, or the game stands still when the first one appears.
- A spotlight with shadows is new for this map in this place: measure what it costs (`tools/dev/prof.gd`, 1080p and 1440p) and keep it under 2 ms on this card for the few seconds.
- `map_data.gd` now knows the curved edge: `held(p, edge)`, `open_to(y)`, `up_the_edge(x, z)`. The host's `LandlordPilot._tops` knows how high everything stands.
- `Cars.hurt(slot, dmg, from, cause, push)`: causes need a name in `Content.CULPRITS` and a hint in `Content.LESSONS` ("gas", "inspection", "mower").
- His name for the fight: `TERMINATE THE LEASE` stays for phase one. Phase two gets its own line on the screen: `GROUNDS MAINTENANCE`.

## What it sounds like

Ordered as AUD-0065 and AUD-0066 in [AUDIO_TODO.md](AUDIO_TODO.md), with these names. Until they are there, they are silent.

`gas_launch`, `gas_fly_loop`, `gas_lock`, `gas_hit`, `inspect_open`, `inspect_charge`, `inspect_shot`, `inspect_seen_loop`, `inspect_hit_wall`, `mower_out`, `mower_up`, `mower_loop`, `mower_cut`, `mower_wall`, `mower_down`, `mower_blade`, `mower_blade_loop`. His lines `ll_gas`, `ll_inspect`, `ll_seen`, `ll_hidden`, `ll_mower`, `ll_dizzy`. Dale's `boss2_inspect`, `boss2_mower`.

## How it is tested

- `tools/dev/rent.gd`, headless, in numbers: every rocket hits where its circle was, and never somebody who left it in time; a car that goes straight on, one that stands still and one that does the right thing; the inspection with and without a wall, with a friend in front, at the moment of the change; no inspection without a place to hide; the carpet is never wrong by more than a metre, and a car in the middle of it that reacts after 0.35 s gets out (with nitro always, without nitro from everywhere but the middle third); the top never leaves the table, never goes through a hangar, never stands still; people on him, under him and behind him when he spins up; one, two, four and eight people.
- With a guest (`tools/dev/net_grab.sh 1 7 …` shows how): the guest sees the same circles, the same light and the same carpet, and is hurt by what it sees. And somebody who joins while he spins.
- Pictures with `tools/dev/rentshow.gd`: day one of every new thing. The lit land with its shadows is the picture this fight is remembered by.
- Strength with `tools/balance/bosses.sh`, see [DIFFICULTY.md](DIFFICULTY.md): in units of whole cars, for one, two and four people at least. Aim for 2.6 to 2.9 with the computer drivers. They hide and dodge worse than people do, and real people found the old one (2.3) too easy. Between 2.5 and 3.5 minutes for a fight that is won.

## What came out

Nothing yet.
