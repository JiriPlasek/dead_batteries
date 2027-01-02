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

Built as planned, in files next to `landlord.gd`: `gas_bill.gd`, `inspection.gd`, `mower.gd` with `top_way.gd` (his way as pieces of arc) and `top_pilot.gd` (where to, only on the host), and `landlord_score.gd`. What is different from the plan, or was not in it:

- **The red carpet lies there 1.35 s ahead** instead of 1.1. His way is decided 1.5 s ahead and never changed after that, and it is the same to the centimetre for everybody at the table. Whoever sees it, needs 0.35 s and then drives sideways gets off it: with the nitro from everywhere, without it from everywhere but the middle third. **Except for whoever drives straight at him**: at 24 m/s they have 0.7 s from the moment it lies under them, and nobody can turn in that.
- **The top never runs into anything by himself.** He used to, once in fifteen spins: he drove into dead ends between the hangars although there was a way round until the last moment. Now he only takes a bend when there is a way out after it, tried metre by metre for about 190 m, and otherwise goes the last way out he knew. So a wall is always somebody's good idea: whoever stays behind something tall for more than about a second and a half makes him cross, and he goes for them without looking.
- **He comes down in every part of the map.** He only does where he can get away from again, and for a while all of those places were in the south-west, because the search stopped as soon as it had twelve very flat ones. Now every part has some: flat ones first, then ones with things up to 4 m on them, then those in the north-east, where it is narrow. If it is further than 40 m to the next one he sends bills and mail on the way, or he would hang there for half a minute and do nothing.
- **Where he can mow** is worked out once, beside everything else (`TopPilot.survey`, 5 to 8 s of one processor), from when he wakes up. If somebody gets him down before that, the game waits for it.
- **Places to hide** are reckoned from where his eye will really be when he shoots: over tall houses he is slower, and was up to 17 m short of where he wanted to be; the eye he shoots from hung 0.6 m lower than the one he reckoned with; and once the place was inside of something low, so that whoever went there stood on top of it. Now 68 of 68 hold, and the second ones of two in a row too.
- **Getting up** he throws whoever is on him, under him or next to him 31 m out of his way: to one side, never to where he is about to run, and over nothing that stands in between. Before, heavy cars only flew half as far and lay among his blades, and one in ten came down right in front of him.
- **When he is dead he hurts nobody**, neither the one under him nor the one he falls on. In every position: lying, getting up, running down, at full speed.
- **Names and hints** for whoever goes down: the gas bill, an inspection of the property, the grounds maintenance.
- **Music:** he looks after it himself (`Boss.has_a_score`). `landlord_1` plays from the beginning of the fight, and `landlord_2` from the first bar line after he lets go, worked out by every machine from the same two moments. Without the second one the first simply goes on, and without both he gets what every boss gets.
- **Somebody who sits down in the middle** gets his way, what is in the air, the blades that are off and those that still run, and the moment he fell. What was over before they came does not happen to them.
- **The computer drivers** no longer drive straight at him while he mows. They still do it more than people will.

How it was tested:

| | |
|---|---|
| `sh tools/dev/rent.sh` | everything he does, in the real fight (`rent.gd`, in three pieces because one run may not take longer than ten minutes): rings, inspections (one, two and three people at once, two in a row), whether the green paint is right, getting up, his way, being lured, getting off the carpet, runaway blades, lying dizzy, coming down from far away, whether he can always be got at, dying in every position. Limits for his way: runs into something by himself in at most a third of the spins, shortest spin over 11 s, average over 14 s |
| `tools/dev/topway.gd` | only his way, hundreds of spins in a minute, from every part of the map: at most one knock of his own in twenty spins; it was one in 320 |
| `tools/dev/score.gd` | the two parts of his music: on which bar it changes, for somebody who comes late as well, and that it stops when he dies |
| `tools/dev/net_rent.sh whole`, `late` | two real copies of the game: what host and guest see, side by side, four times a second |
| `tools/balance/bosses.sh` | how strong he is, see below |

### What is left open

- One in 24 cars with the nitro does not get off the carpet (both times one that drove along with him; when only those were tried it was 0 of 32). Left as it is, and not understood.
- The computer drivers only hide from his eye in about half of the cases (6 of 12, 7 of 11), so what the inspection costs them is more than it will cost people.
- In the middle of the green nobody was hit. The test still counts 1 in 12 or so: a car that has slid four metres down the curved edge of the table, and out of it, before he shoots.
- "Comes down" stopped the picture for 123 ms once after a cold start. Coming down itself takes him less than half a millisecond, and without a picture no such frame can be found. Cause unknown.

### How strong he is

The computer at the wheel, with the measuring rules of `tools/balance/bosses.sh`, whole cars for each person. He was supposed to cost 2.6 to 2.9 and to take two and a half to three and a half minutes. **Single fights, so this is rough**, and only the rows with a number in bold are for the health he has in the game (`by_heads`):

| People | `by_heads` | fight | cost | downs | |
|---|---|---|---|---|---|
| 1 | 0.5 | 250 s | 3.4 | 0 | |
| 1 | **0.47** | 185 s | 3.9 | 0 | as it is |
| 2 | 1.5 | 317 s | 2.3 | 5 | |
| 2 | **1.35** | 313 s | 4.5 | 8 | as it is, all down four times |
| 4 | 2.5 | 247 s | 1.9 | 5 | |
| 4 | **1.9** | 291 s | 2.6 | 10 | as it is, but still with the old way of getting up |
| 4 | **1.9** | 166 s | 1.6 | 3 | as it is |
| 8 | 4.5 | 361 s and 5 % left | 5.0 | 26 | |
| 8 | 2.8 | 88 s | 0.9 | 1 | too weak |
| 8 | **4.2** | 197 s | 2.9 | 16 | as it is |

For eight the health had gone down too far; the last row is what came after that, and five, six and seven went up with it (2.4, 3.0, 3.6). Nobody has measured three, five or seven; their numbers are read off between the others.

One fight of two counts for nothing: he stayed at 43 % for seven minutes. One driver was down, and the other kept going back to the same corner to fetch it, was put back by the hand, and went there again, without ever looking at him. Friends come first for the computer (`bot_driver.gd`). People are not caught in that: `rent.gd --only=reach` puts a car into that very corner, and wherever he lies then (up to 400 m away), 10 of 10 times one can drive to where he can be shot at, and it hurts him.
