# Dead Batteries: design

Six grown adults. One enormous table. No insurance.

An online co-op roguelike for 1 to 8 players. You are a burnt-out adult in the back room of a model shop, driving an armed RC car across a hobby table that has started fighting back.

This document is the contract for what the game is. Progress and known problems are in [ROADMAP.md](ROADMAP.md).

## 1. The idea

**The place.** Dale's Hobby Hole, a failing model shop on an industrial estate. Dale spent nineteen years and one marriage building The Table: seven metres by seven, hand-made scenery, every rivet painted. Then he bought a box of old batteries at a house clearance. Put them in, and the miniatures get up and walk.

**The people.** Every Thursday after closing, the regulars turn up with 1:64 RC cars to kill whatever comes out of the table. Dale commentates through a PA he bought from a closed-down bingo hall.

**The two worlds.** This is the hook, and everything hangs off it.

| | The Room | The Table |
|---|---|---|
| Scale | Human | RC car. One unit is one metre to the car, 1/64 m in the room |
| When | Menu, lobby, placing the car, fist fights, results, act changes | Everything you drive, and the loot vote |
| Look | One hanging lamp, cigarette haze, neon, grime | A realistic world with real sky, sun, weather and distance |

When you drive, the world is real. But look to the horizon and, through the haze, there are colossal people holding controllers. They are the other players, and they react to what happens to their car.

**The room** is a real back room with a floor to fight on, a bar, a counter, a wall of model kits and everything nineteen years leave behind. All of it was built for this game. The regulars fill the chairs when few people play, so it is never empty, and they look at whoever is in trouble.

**Tone.** Deadpan and British. The world looks grim and expensive; the jokes come from people taking something stupid completely seriously. Swearing and gore, yes. Cartoon outlines, candy colours and zany voices, no.

## 2. A run

About 35 minutes: three acts of about ten minutes, then you win. That is what happens to one run in twenty. The other nineteen are for learning how ([How hard it is](#how-hard-it-is)).

1. **Lobby.** You stand at the table with the others. Pick one of eight people, a car and a skin.
2. **Placement.** Your hand holds your car over the table. You choose where to put it down, one click flicks the switch and lets go, and the camera drops into the world. Everybody does this for their own car. After 14 seconds the hand lets go by itself, so nobody waits for anybody.
3. **An act.**

| Phase | Length |
|---|---|
| Wave 1 | 65 s, and then until the last one is dead |
| Shop | up to 45 s (ends when everyone is ready) |
| Wave 2 | 80 s, the same |
| Shop | up to 45 s |
| Wave 3 | 92 s, the same |
| Shop | up to 45 s |
| Wave 4 | 105 s, the same |
| Shop | up to 50 s |
| Boss | about 3 to 4 min |

4. **Boss loot.** Everyone votes for one item. Uncontested picks are yours. Contested picks are settled by fist fight. Whoever wins a gun and has all four mounts full says which one comes off for it, or leaves it lying there and takes its price.
5. **The table changes** into the next act. Everybody takes their car off, the old world sinks into the table with everything on it, two shutters close over the hole, and the next one comes up from under them. It was built in the background while you were fighting over the loot, so nobody waits for a loading bar. Then you put your car down again.
6. **Results** come after the last act, or when it is over sooner. They pay out bottle caps and blister packs (cosmetics only, never real money).

A run ends when every car's batteries are dead at the same time.

### Going down
At zero health your car is a **dead battery**. A circle of ten metres lies round it; a teammate who stays inside for four seconds jump-starts you, at any speed. More helpers are faster. The shock throws whatever stood round the wreck away from you. Nobody comes: you wait until the next break. Every time leaves a **dent**: the most your car can have is a tenth less, down to half, until the shop has beaten it out.

When every car is dead, somebody alone has one **spare battery** for each act, which brings them back once. Two or more have each other and nothing else. While you lie there, and on the page at the end, the game says what it was, and one thing you could have done about it.

### How hard it is
Hard, and that is the normal setting. Whoever hosts picks one of three in the lobby: **Stabilisers**, for seeing the sights, which counts as practice; **Dead Batteries**, the normal one; **No Refunds**, for people who have won. What differs between them, what it was learnt from and how it was measured is in [DIFFICULTY.md](DIFFICULTY.md). The rules are the same on all three:

- **The clock does not save anybody.** When the time of a wave is up nobody new comes, but the shop stays shut until the last one is dead. What is left comes at you, and whoever takes too long over it gets hit harder and harder.
- **The battery is charged by fighting.** Whoever hurts nobody for nine seconds, with enough of them about, loses the battery and then the car, until they hit something again. Roofs do not help, and deep in a pipe there is no signal.
- **No single blow kills a car that is whole.** Whoever goes down has made more than one mistake.
- **Winning counts.** The lobby says how often somebody has tried a setting, how often they have got through and how far they got. Whoever gets through for the first time gets a trophy with their name on it, which stands on Dale's table from then on, and a mark beside their name wherever they play.

### Falling off
The table has an edge, and the floor of the back room is hard. Whoever goes over the rim loses 12 % of their health and has their car in their hand again: the same view as at the start, everything still bolted on, and up to eight seconds to put it down where they like, while the others go on without them. Between two waves nothing else happens to them; the shop is still open with the same things in it.

## 3. Driving

The reference is Rocket League: the car is a body you throw around, and the ground is only one of the surfaces.

- **Jump**, and **jump again** in the air. A second jump with a direction is a **flip** that hits like a truck.
- **Nitro** drains the battery. It pushes along the nose, so it also flies.
- **Air control** on pitch, yaw and roll. With no input the car gently rights itself for landing (can be turned off).
- **Drift**: hold the key and the back comes round, let go and it bites. Holding the angle gives battery back.
- **Slam**: in the air, dive straight down and send out a shock wave that grows with height. **No car can do it by itself.** It comes with a Manhole Cover from the shop, or with Earl's Hat. Every further cover makes it hit half as hard again. As long as somebody cannot do it, the cover turns up a little more often in their shop.
- **Walls** are roads. Quarter pipes, full pipes, loops and the table rim are all drivable at speed.
- **Walls are also walls.** Whoever hits one head-on at 100 km/h or more loses a little: 1.5 % of their health at 100, 5 % at 200, at most once a second. Landings, scrapes, enemies and bosses do not count, and no wall ever takes the last point.
- **Ramming** is for when they stand in the way, not a weapon of its own. A plain Shambler comes apart from about 90 km/h in the first wave and 120 in the fourth; anything bigger only takes a dent. Whoever wants more of it buys it: Fat Tony, Eat Me, Earl's Boot.
- **Jumps with a name.** Some gaps have a board in front of them with a name and one to five skulls. Leave the ground in the right place, land in the right place and everybody is paid, once per jump and wave. The hard ones also have something useful at the far end. `tools/dev/jumps.gd` drives every one of them with the real car and prints at which speeds it works; a jump nobody can make does not ship.

Battery is one resource for nitro, slams and some gadgets. It is charged by kills above all, and by drifting and by batteries lying around the map (AA for a bit, D cell for all of it). By itself it hardly charges at all while a wave is on.

Targets: 32 m/s on the throttle, 55 m/s on nitro, gravity 23 m/s², simulated at 120 Hz. All tuning lives in one file, `game/car/car_tuning.gd`.

### On its roof
A car on its roof is a joke once. After that it is a car one cannot use, so getting up is part of driving and not a punishment:

- **Steering rolls it over to that side**, off its roof, its side or its nose: half a second, a third of a second with the drift key held.
- **A jump does it in the air**, and somebody who does nothing at all is back on the wheels after a second.
- It makes no difference how fast the car slides along on its roof meanwhile.
- In the air the drift key and steering roll the car, and the roll stops where one lets go.
- On the ground the drift key turns a slow car nearly on the spot, and a quick one as it always did.

`tools/dev/turtle.gd` measures all of it.

### Controls

| | Keyboard and mouse | Gamepad |
|---|---|---|
| Throttle, brake / air pitch | W, S | RT, LT / left stick |
| Steer / air yaw | A, D | Left stick |
| Jump, flip | Space | A |
| Nitro | Shift | B |
| Drift while held / air roll | Ctrl | X |
| Aim | Mouse | Right stick |
| Main gun | Left button | RB |
| Special | Right button | LB |
| Use, revive / slam in the air, with the thing for it | E | Y |
| Horn and ping | Q | D-pad up |
| Who carried whom, and turned over with R: who carries what | Tab | View |

Whoever has a controller in their hands sees a drawing of it with every job written next to its button while they put their car down. It follows whatever they have changed in the settings.

## 4. Fighting

**Loadout.** One **main gun** on the roof that you aim, and that hits 35 % harder than it would anywhere else. Up to three **side mounts** that shoot by themselves, at half the damage and half the rate: help, not a replacement. One **special** on a cooldown. Any number of **items**. Everything you own is bolted visibly to the car. Buying a gun you already have upgrades it (Mk II to Mk V); Mk V hits 2.35 times as hard as Mk I and fires 16 % faster, and Mk III and V add a trick. A trick may reach more people; it must not make one gun do several times what the others do to the same one.

**Getting stronger is slow, and they do it too.** A purchase should be felt, and still nobody should reach the point where they stop thinking. So their health grows slowly in the first act (0.88 of the table in `Content`, then 1.02, 1.24, 1.54) and faster than anybody can buy guns in the second (1.93, 2.44, 3.05, 3.78). `tools/dev/act.gd` lets bots play whole acts and prints what they earned, bought and died of. The measure: bots, who drive badly and shop without a plan, reach the boss in about half of their runs. People should do better, and not by standing still.

**A second one of the same.** Before you pay, the card says what two of it do together, and when another one would do nothing at all.

**A card keeps its word.** What it promises, the game does, with the number it says. `tools/dev/cards.gd` fires every gun at a dummy and holds the result against the card, `tools/dev/hurts.gd` checks the promises that once were not kept.

**What damage is made of.** Fire, frost, acid or electricity, or nothing special, which is most of it. It is the attack that is made of something, not whoever does it: a Strider burns with its ray and flattens with its foot. A symbol with its name beside it says so on the card; the colour of a card goes on meaning how rare the thing is. In the fight the numbers have the colour. What a hit sets off besides, burning, bleeding, freezing, stunning, slowing, is a second thing and written out in words.

**Who shrugs something off** wears a shield with the symbol in it. So far three do, and each takes 25 % less from one of the four: Buzzard and Landlord from electricity, Strider from fire. Never more than one, never all of it, and never by chance. Burning and bleeding count from the whole hit, and the shield is counted once, by the host.

**Cars.**

| Car | What it is | Passive | Special |
|---|---|---|---|
| The Repo | Muscle car | Elites and bosses pay 20% more (to the whole table, once, however many Repos there are) | *Final Notice*: six homing rockets |
| Widowmaker | Desert buggy | +20% damage in the air, best air control | *Sand Devil*: spinning blades and a dash |
| Fat Tony | Monster pickup | Double ram damage, hard to shove | *Ground Rules*: seismic stomp |
| Mr Drippy | Ice cream van | Friends within 18 m heal 0.4 health a second, the van itself 0.2, always: in a fight, between waves, in the shop. A ring of light on the ground shows how far it reaches, and who is being healed glows | *Brain Freeze*: freezes everything in front |
| Last Ride | Hearse | Every 40th kill makes the next special free | *Open Casket*: a coffin that drags enemies in, then explodes |
| Low Life | Lowrider | Third jump; flips and whole turns in the air charge the battery | *Drop the Bass*: subwoofer shock wave |

**Guns.** Nail Gun, Boomstick, Staple Gun, Bottle Rockets, Hairspray Torch, Glue Gun, Saw Launcher, Soldering Beam, Jumper Cables, Coat Hanger Railgun, Firework Mortar, and legendaries:

- **The Finger.** A giant finger comes down out of the sky and squashes what you point at.
- **The Magnifying Glass.** Somebody up there holds a lens to the sun. You steer the spot.
- **Divorce Papers.** Homing documents. They explode, and half of everything they touch becomes yours.
- **The Plughole.** A small, hungry black hole.
- **Wasp Nest.** They are not on your side. They just hate the others more.

**Items.** Sixty-five household objects, most of them stackable, with effects that combine (crits that arc, landings that explode, money that hurts). Two of them change the car itself: *Eat Me* makes it 18 % larger, tougher and slower, *Drink Me* 15 % smaller and faster. One sees it, and so does everybody else: a larger car is hit more and reaches further, a smaller one fits through more.

**Rarity** is shown by colour, shape and word: Common, Uncommon, Rare, Epic, Legendary.

**You can see it.** Everything that is fired is an object with a size, a speed and a trail, not a flash. What wants to hurt you has a red edge, what you want to have a gold or green one and a glow that shows over a hill. Both can be made stronger, weaker or another colour.

### Being afraid

The crowd is a crowd: up to two hundred of them. That alone frightens nobody who drives in circles, so there is more to it.

- **They get hold of you.** Whoever is close enough jumps. A few of them on the car bite, scratch and slow it down until you shake them off: a flip, a spin, or simply driving faster than they can hold on.
- **They all come at once.** Once or twice in a wave there is a horn, then a scream from one side, then drums, and three seconds later everything that can run comes from there. Arrows at the edge of the picture say where from. Whoever holds out gets a bonus.
- **Something is under the ground.** Bait, a worm the size of a lorry, hunts the car that drives in a straight line. You hear it and see the mound coming; stop dead or turn hard.
- **There is always somebody big.** From its first wave on, every kind of elite turns up in each wave, and twice if you are many. One or two people get one of a kind at a time, and a smaller one.
- **They keep up.** Those on wheels are quicker than a car without nitro, new ones come up in front of whoever drives away, everybody far from all cars runs (15 m/s, however slow they are otherwise), and whoever shoots aims at where you are going to be.
- **Nothing is given away.** Medkits are rare, and no likelier the worse off you are. Where one lay on the map the next one takes a minute and a half. Crates are not certain either.
- **Alone** you get a smaller crowd that hits a little less hard, because nobody comes to fetch you. In the third act it hits you as hard as a full table, and it is no longer quite as small.
- Below a third of its health one hears the car's own heart.

**The director** (`game/run/director.gd`) decides who comes. It has a purse that fills faster with every wave and every player, saves up for the dear ones instead of always buying the cheapest, and introduces each new kind early in the wave in which it first appears.

**Sizes.** Cars are 57% and enemies 110% of the size they were first built at (`CarModels.SIZE`, `Content.FOE_SIZE`), which makes the map larger and the crowd more of a crowd.

## 5. Acts

Every map is 448 by 448 metres inside a drivable rim, and is laid out as linked lines for speed: a pipe feeds a ramp, which feeds a roof, which feeds a bowl.

### Act 1: Nowhere, Arizona
Dale has never been to America. Late sun, dust, a road through the middle.
*Lines:* dry canyon half-pipe, broken bridge jump, motel swimming pool bowl, quarry terraces, storm drains, fallen drive-in screen, the Loop of Regret.
*Enemies:* Shambler, Sprinter, Coyote (comes in packs, circles, jumps from all sides), Bloater, Gunhand, Dynamite Dan, Rustler (a raider buggy), Buzzard (a drone), Sheriff (elite), Bait (elite, the worm).
*Boss:* **Big Earl**, the 17 metre fibreglass cowboy from the petrol station. He has been standing there the whole act.

### Act 2: Area 51½
A military base at night, lit by its own lamps and by a moon Dale has hung on a wire. Something has crashed in it.
*Lines:* a runway from corner to corner with a ski jump, the trench the wreck has ploughed, hangar roofs, Radar Hill with dishes for bowls, a missile silo with a light that lifts cars out of it, a sloping tunnel, and three places where things weigh less.
*Enemies:* Grey, Skitterer, Spitter, Abductor (a saucer that picks cars up), Tall One, Infected soldier, Strider (elite).
*Boss:* **The Landlord**, a flying saucer with flats on it, here about the rent. He hangs over the base from the first wave on, a little lower after each, and one can see him from everywhere.

- **In the air** he stamps the ground (OVERDUE, FINAL NOTICE, EVICTED), sprays the place in a circle, sends letters that explode, lets tenants out of the back door and lifts cars with his light. One can drive onto him, over gangways that hang down from his rim, and shoot his boilers out from above.
- **NOT YOUR CAR.** Whoever parks on him too long gets a wheel clamp and drives in circles until it is shot off.
- **Without boilers he comes down**, and that is the second half: he lies there, his tenants throw their furniture out of the windows, and now and then he gets up on his edge and rolls over whoever is in the way.

### Act 3: The Floor
The table gives way. Everybody falls off.

**How it begins.** When the Landlord's loot is settled there are no shutters this time. Something cracks, one leg of the table goes, Area 51½ tilts, and everything that is not nailed down slides off it, the cars too. It gets dark. Then everybody lands on what is left of Arizona: a heap of sand on the shop's floor. Nobody puts a car down by hand. For the rest of the evening the table stands there with a corner on the ground.

**The place.** Dale's shop at night, seen from four centimetres above the lino. x runs east, z south, `tools/maps/floor.py` builds it.

| Where | What | What for |
|---|---|---|
| South-west | the heap of sand | everybody lands there, and it is the start |
| Across the south | the drain, a half-pipe that ends in a gully | the fast way from west to east; Dustin cannot cross it (cliff sensor) |
| West | a plank over the drain, then the cat ramp, then a second-hand table, £4 | up and through under it; its top is the highest place |
| West wall | the radiator with its two pipes | rails to grind along |
| North | the counter. Under it a hole somebody has kicked in, behind it Dale's feet | through the shelf and out at the front |
| North-east | orange toy track: loop, curve, ramp, gap | ends in the gully |
| East wall | the dock with Dustin in it, charging since the first wave, his percentage on the display; the socket, the cables, a car battery | where he comes from and what can hurt him |
| South-east | the floor lamp with its foot switch | the light |
| South | the rug with a fold in it, and Fort Dale, made of a cardboard box | jumps, and a place to hold |
| In the middle | nothing | the arena, 72 metres round (15, -30) |

**Things that move**

- *Rat traps.* Drive onto the pedal and a quarter of a second later the bar throws you somewhere worth going: onto the table, over the drain, onto the counter's shelf. They set themselves again after six seconds. They work on enemies, too, only worse.
- *The record player* turns. Whoever drives onto the record is thrown off it, and knows where to if he has practised.
- *The fan* lies on its back and lifts cars.
- *The lamp switch.* A hard landing on it turns the floor lamp off, or on again. In the dark the roaches are bolder and there are only headlights. When the light goes on, every roach runs. Everybody knows that.
- *Dale's foot* taps along when the music is good, and stamps when somebody drives round behind the counter.
- *The car battery* fills the nitro of whoever touches it, gives enemies a shock, and is the best thing in the room to make Dustin run into.

**Who lives there**

Nobody down there is as quick as a car, so most of them do not run after one: three packs out of four come up in front of whoever drives, in sight and forty to ninety metres away.

- **Cockroach.** The crowd. All of them run, stop dead and run again at the same moment: that is what one hears. They crouch for whoever is about to come past, and the faster he is, the more of them jump short or behind him. Climbs onto cars. Whoever is run over and not killed lies on its back with its legs in the air for two seconds and gets up again, once; the second time was the last. While the light is off they hardly stop and jump further. When it goes on they let go of the cars and run for three to four seconds.
- **Spider.** Comes down on a thread one can see and hangs there head first, as high as the camera. Whoever is about to drive past under it has it on top of him a second later, on the mark on the floor; whoever hits it hard while it hangs has it on its back. On the ground it runs, stops and jumps from twelve metres. The web lies on the car for three seconds and makes it slow; nitro or a flip tears it.
- **Plastic soldiers.** A squad comes hopping in step, forms a line across your way, one of them shouts, and 1.3 seconds later all of them fire at once at where you will be. Their red lines follow you and then stand still for the last half second: brake, turn or jump. One rifle always aims right at you, so sitting still is no answer. From the second wave on there is a bazooka with every squad, never one alone. They never hold on to a car and they never retreat. They are stiff and hollow: they fly like toys when they are rammed, clatter, and melt in a fire.
- **Chatterteeth.** Somebody drops them, the key turns, and for seven seconds they come hopping like mad and bite into the bumper, until the spring has run down. Then they stand there with their mouth open and wind themselves up again: that is the moment, everything counts almost three times as much.
- **Fly.** Three at a time, never where they were a moment ago. They see a bullet coming and are beside it, then they need a moment before they can do that again; shot, fire and bumpers they do not see coming. When the buzzing stops, one of them is sitting on the car.
- **Rat** (elite). As big as a lorry. Comes up through the lino: it rises like a lid and cracks, and a second later it breaks. Took the trap and kept walking: it hangs on his tail, and he swings it all the way round, so jump. Bites whoever is in front of him, runs people down, and staggers when he hits a wall instead. Blind on the left eye: he loses whoever gets there, and what comes from there hurts him half as much again, until he has had enough and turns round.

**Dustin,** the last one of the evening: a robot vacuum of 22 metres with kitchen knives, a battered party speaker and a strip of LEDs taped to it. He plays hardstyle: fast, distorted, far too loud, and it comes out of *him*. The fight is on the beat.

- **The score is *Lockjaw*,** three tracks that follow his health: *Lockjaw* at 172 beats a minute, *Redline* at 184 from two thirds, *Hunger* at 198 for the last third. A new one always comes in on a bar, on the shared clock, so everybody at the table hears the same beat at the same moment. It is finished and stays as it is; [DUSTIN_MUSIC.md](DUSTIN_MUSIC.md) says how to hook into it. **The fight is built around it, not the other way round.**
- The kick drum pumps the speaker cones, the lights and the knives, every kick, all the time. Shock waves leave him on *some* kicks, so you jump in time.
- The build-up is the warning, the drop is the charge. You can hear what is coming before you see it. (With the sound off you can see it: the lights count the beats down.)
- The breaks are the breather, three or four bars long: he stops to find his next song, his lid opens and his battery is showing. That is the weak spot.
- **More chaos, not less warning.** Each track adds something on top of what you already know instead of cutting the time you have to react. A jump lasts 0.84 seconds, which is two and a half beats of *Lockjaw* and nearly three of *Hunger*. So the waves come singly at first, one every other bar; then one every bar while he drives; and at last in twos and threes, a beat apart, that one jump clears together. Nothing that hurts comes with less than a second of warning, and two things that need opposite answers never land on the same beat.

He thinks in phrases of four bars. In every phrase of a drop he does one of these, always announced for at least four beats, always landing on a beat:

| Move | What one sees | What to do |
|---|---|---|
| **Charge** | he turns to somebody, the lights run forwards, four beeps, a red lane on the floor; on the first beat of the next bar he goes | get out of the lane, or stand in front of something solid and get out late: **if he hits furniture his lid springs open and he sits there for eight beats**, twice as long with the car battery |
| **Knives** | four kitchen knives fold out, he starts to turn, one turn a bar, and comes nearer | stay away, or sit on top of him |
| **Suction** | he opens up in front; dust, loose things, enemies and cars go in there | get out sideways; whoever goes in is chewed and spat out |
| **Dust** | what he has swallowed comes out of the bag in lumps, one a beat, onto marked places; there are roaches in it | keep moving |
| **Waves** | the speaker, on the beat | jump |

One can drive on his back. It is the best place to shoot his battery from and the worst place to stay: the speaker is up there too, and in the drop every kick throws you a bit into the air.

*Lockjaw* teaches the moves one at a time. *Redline* puts waves under every other move. *Hunger* charges two and three times running, and the knives stay out while he does.

### Table events
Once in most waves the room interferes, never in the first wave of an evening and never while they all come at once. Always announced a good two seconds before, always fair, and they hurt the enemies too:

- **A sneeze** from somebody up there: one hears it coming, and then a gale goes over the map from one side.
- **Somebody bumps into the table.** The glasses rattle, and then everything on it is in the air for a moment. Enemies fall over.
- **Ash** falls off a cigar: glowing lumps on marked places, and they burn on for a while.
- **A spilt beer** comes over the edge as a wave, takes along what is in its way and leaves the ground wet: slippery, no fire, twice the electricity.
- **Power cut.** Twenty seconds of headlights and eyes.
- **Happy hour.** Double money for half a minute, and they know it.

On The Floor nobody can bump into the table any more. Dale stamps instead.

## 6. Shop, crates, money

- Every pickup pays **every** player in full, so nobody races a friend for coins. What is left on the ground flies in at the end of the wave.
- The shop opens by itself at each break, wherever you are, and you can close it and keep driving. Your own car sits on the bench and each purchase is bolted on in front of you. Its health is on the counter in large figures, next to what a repair costs, because that is the first thing to decide.
- **Five things and a crate.** Only the crate is always there. How rare each of the five is comes first and then what it is: about three in ten are guns, but there can be none and there can be five. A lock keeps a thing for next time.
- **Money is tight on purpose.** One cannot have everything on the counter, so buying is choosing. Prices climb by 17 % per visit. New things on the counter cost $25 the first time, $10 more in every later shop, and 60 % more each time within the same one.
- **Crates** drop from elites and are sold in the shop. Opening one is a proper reveal with rarity building up. The card says what is in how many of them: at the start 74 uncommon, 21 rare, 4 epic and 1 legendary out of a hundred.
- **The more crates, the dearer.** Every crate bought makes the next one 60 % dearer, and that stays for the rest of the evening: about $80, 130, 205, 330, 525, 840, before prices climb. *Bolt Cutters* take 15 % off and flatten the climb, up to five of them. Whoever wants to live off crates has to collect Bolt Cutters first.
- **Luck** makes rare things a little likelier, on the counter and in crates. 100 % of it are worth about as much as one shop visit.
- A gun that finds all mounts full never replaces one by itself. One is asked, always.
- **Blister packs** are the between-run loot box: paint, wheels, aerial toppers, underglow, horns. Earned by playing. There is no real money anywhere in the game.

## 7. Boss loot and the fist fight

- A boss drops one item fewer than there are players (never fewer than three, never more than six), at least one of them legendary.
- Everyone sees everyone's vote live and can change it until the clock runs out. There is time to threaten people.
- **Contested items are fought over, and any number can fight.** The camera rises out of the table into the room, the people who want the same thing say so ("MINE." "NO. MINE."), and everybody walks over to the open floor. All contested groups fight at the same time, so nobody waits. You win your item by being the last one standing among those who wanted it. Hitting someone who is not your rival only shoves them.
- **Nobody just waits.** Whoever does not fight can throw bottles and choose which fight to watch, and
- **there is betting,** however few you are. Whoever looks on can put money on somebody until eight seconds after the bell. Whoever fights can put money on themselves before it. The stake is a fifth of the purse and at least 50 dollars; the more people fight for a thing, the more a right bet pays. No money, no bet, and the screen says so.
- **Solo:** Dale wants one of the items too, and you can see which. Pick that one and you fight Dale. Pick another one and you don't.
- Losers get a consolation item, so losing stings but does not ruin the run.
- **House rule:** the host can have a coin settle it instead, for people who do not want to hit their friends.

**The fight.** Punch (tapping goes round a ring of four blows), power punch (hold), kick, headbutt, block, dodge. Arms up at the last moment is a parry and leaves the other one open, but only if they were down before: flapping them about is not timing. Headbutts go through raised arms, kicks go under them. Every blow costs breath, a blow that meets nothing costs double, and without breath nothing is worth much.

**Whoever is hit always gets an answer.** One-two is quick: whoever is hit by the one gets the two as well. After that every blow leaves about a quarter of a second in which the one who was hit can get their arms up, step out or hit back before the next one can land. Arms held up while one is still reeling go up the moment one can move again, and a dodge, kick or headbutt pressed just before that is not lost. Whoever swings into raised arms or at somebody who has just dodged, or misses with one of the big ones, is **open** for a moment: hit now, they stagger and the whole ring can go in. Two hits in a row stun, a third only hurts, unless the reeling was earned (a parry, a guard knocked down, somebody caught open). So nobody who only taps can keep somebody else helpless, and several people cannot either. Waiting behind raised arms beats somebody who only taps, and loses to somebody who also kicks and uses their head.

Every body part has bones that wear out and break: nose, jaw, ribs, both arms, both legs, and at the very end the skull. A broken arm hits like a pillow, a broken leg limps, broken ribs keep you short of breath. A break is shown in slow motion through the skin. Blood stays on faces, clothes and floor.

A fight takes about 28 seconds for two and 46 for eight. After a minute everything hurts twice as much, after 84 seconds whoever looks better wins. `tools/dev/fight_table.sh` measures all of this, also with people who only tap, people who answer the way a person can, and beginners who miss half of it (`tools/dev/fight.gd --left=spam --right=person`).

A gore setting can reduce blood or leave it out, and the x-rays can be turned off by themselves.

## 8. Online

- One player hosts; up to 8 play. Join by LAN list, by code, or, in the Steam version, through a Steam lobby.
- **The code is all a friend needs.** The code is also a key: host and guest leave each other encrypted notes about how they can be reached on a public message board, both send first so that both routers let the answer in, and from then on they talk directly (`game/net/`: `stun`, `mailbox`, `doorman`, `caller`). If the router can open a port by itself, the game asks for that too. What cannot work: two routers that both invent a new number for every visitor, and no IPv6.
- The public boards are free test servers without any promise. Good enough for test builds; the Steam version has to use Steam's own lobbies and relay.
- **Your car is yours.** Each player simulates their own car, so driving never feels laggy. The host runs enemies, waves, money, loot and results. Your hits count when you see them hit; you are hurt only by what reaches you on your screen.
- Empty seats can be filled with bots, which drive, shoot, shop, vote and fight.
- **House rules.** Whoever hosts can turn four knobs before a run, from 25 % to 400 %: the enemies' health and damage, the players' health and damage. Everybody at the table sees them in the lobby, and the results page says what was played with. They are for finding the right balance, and for evenings when nobody wants a fair one.
- Someone leaving never stops the run. Someone joining late gets a car straight away and most of the money the others have made. If the host leaves, everybody keeps what they earned.
- **A bad line is not a goodbye.** A computer that freezes or a line that drops keeps its chair for 25 seconds; after four seconds the others are told who they are waiting for. Whoever was cut off finds a button "back to the last table" and gets back their own car, guns, money and score, for as long as that evening lasts.

### Who was the best
A table of friends wants to know who carried them and who was carried. So the game says it, all the time, by name, and lets the others do the rest.

- **One number for everybody, and the same one on every screen.** The host counts, everybody else shows the host's numbers. What makes points is no secret: damage that was needed (what goes into something already dead does not count), kills by size, damage to bosses, picking somebody up, winning a fist fight, a jump with a name for the first time. Going down costs some.
- **The crown.** Whoever leads has a bent bottle cap for a crown on the roof of their car, and everybody can see it. When it changes hands, everybody reads both names.
- **In the corner**, only with two or more people: places, names, points. Somebody being overtaken is shown as it happens.
- **Tab** opens the whole table: points, damage, kills, damage to the boss, pick-ups, times down, longest streak, fights and bets won. The best in each column is marked.
- **After a wave** a strip for a few seconds: best of this wave, and by how much. Nobody waits for it.
- **After a boss** the best of the act gets a card with their face on it, MVP, and what they did. **Everybody gets a title**, and not all of them are nice: *Nurse*, *Most Expensive Driver*, *Human Shield*, *Bookmaker*, *Pacifist*, *Was Also There*.
- **At the end** the best one stands in the room with Dale's cup (BEST DRIVER 1994, his own), the others stand around it the way people do who have not won it. The board on the wall has all the numbers.
- Whoever comes back after losing the connection keeps their points. Whoever comes late is measured from when they came, and the board says so. Bots are listed and cannot win; if one of them was better than all of you, the board says that, too.
- Alone there is no MVP, only your own records.

## 9. Look and sound

- Scanned real-world materials, low light, dirt in the corners. Nothing pure white, nothing clean.
- The sky over each map is one Dale has painted on the wall round the table, with a horizon, a sun or a moon in the right place, and one or two things his ex-wife should not read.
- Interface as shop ephemera: price stickers, masking tape with marker, blister cards, receipts. Accents: battery green `#B8F12B`, money amber `#F2B632`, danger red `#E2401B`, paper `#E8DFC8`, ink `#1B1A18`.
- Fonts: Anton for shouting, Barlow Condensed for reading, Permanent Marker for Dale.
- **No lessons.** Nobody has to read anything before driving. A key you have not used gets one short line when it would help, and it goes the moment you press it.
- Electric motor whine rather than engines. Real recorded impacts. Dale on a bad speaker.

**Comfort and access.** Camera shake, flashes, gore, motion blur, field of view, aim assist, subtitles, remapping, outlines, colour-independent rarity marks, separate volumes, kilometres or miles.

## 10. Decisions taken without asking

| Question | Decision | Why |
|---|---|---|
| Engine | Godot 4.7.2, typed GDScript | Already installed and used in the owner's other games |
| Which setting is the normal one | The hard one, made so that one run in twenty gets through. Stand-ins drove whole acts until the numbers fitted | Asked for three times: a game that is beaten in an evening is a ride, not an obstacle |
| What happens when the time of a wave is up | Nobody new comes, and nobody goes home | The clock used to save whoever drove in circles for long enough |
| More than two want the same item | All of them fight at once; last one standing | No waiting, scales from 2 to 8, funnier |
| Solo and fist fights | Dale contests one item, and one can avoid him | Otherwise solo players never see the feature; being forced into it would be friction |
| Who decides that a blow has landed | Whoever is hit | You are never hit by something that missed you on your own screen |
| Vote before the camera leaves the table | Yes, the vote happens over the battlefield, the room comes with the first quarrel | The zoom out of the table is the punch line, so it must not be used up earlier |
| How long placing the car may take | 14 seconds, everybody at once | It is a small pleasure, not a queue |
| Who fills an empty room | Regulars, up to four people, and Dale | A big table with one person at it looks sad in the wrong way |
| How to recognise somebody who comes back | A random ticket in their save file, only ever shown to the host | No accounts, no names, nothing that says who they are |
| Who gets money | Everyone, in full | Co-op should not reward stealing |
| Authority | Own car local, enemies on the host | Driving must feel instant; it is co-op, so cheating matters less |
| Skins and boxes | Cosmetic, earned only | Adults hate being fleeced |
| Assets | CC0 scans plus models built by script | Realistic, legal to sell, reproducible |
| How a side gun compares with the same gun on the roof | Between a fifth and a sixth: half the damage, half the rate, and the roof hits 1.35 times as hard | Playtest of 0.3.0: guns that shoot by themselves did all the work |
| Speeds on the screen | Of the model: what one feels, not what a radar in the shop would measure. Kilometres unless one asks for miles | "105" is a car, "1.6" is a snail |
| How much people at a full table earn | Each kill pays less the more people there are; two earn a quarter more than one, four almost twice as much, eight two and a half times | More people meet more enemies that can take more, and every coin pays everybody. Without it eight would earn seven times as much |
| Act 2 while act 1 is played | Built in the background during the loot vote | No loading screen between acts |
| Announcer voice | Synthetic (Kokoro, Apache 2.0) | No voice actor available. Steam requires disclosing this; re-recording with an actor is a drop-in replacement |

## 11. Asset contract

Everything that produces or loads an asset follows this.

- **Units and axes.** Metres. In Blender the front of a thing faces **+Y** and up is +Z; exported with Y up it faces **-Z** in Godot, which is Godot's forward.
- **Origin.** On the ground, centred. Wheels, barrels and other moving parts have their origin at their pivot.
- **Format.** `.glb`, applied transforms, no cameras or lights.
- **Names.** `snake_case`. Empties mark attachment points.
- **Cars:** about 4.2 long. Nodes `body`, `wheel_fl`, `wheel_fr`, `wheel_rl`, `wheel_rr`; empties `mount_roof`, `mount_left`, `mount_right`, `mount_rear`, `exhaust_l`, `exhaust_r`, `antenna`. Material names `paint`, `trim`, `glass`, `chrome`, `rubber`, `rim`, `light_front`, `light_rear`, `plastic`, `metal`. Paint patterns are projected in object space, so cars need no paint UVs.
- **Guns:** node `base` (stays) with child `barrel` (turns and recoils) and empty `muzzle`.
- **Crowd characters:** at most 5 000 triangles, at most 32 bones, one material with one 1024 px texture set.
- **Hero humans:** at most 40 000 triangles, 2048 px textures.
- **Textures.** Colour in sRGB; `_nor` OpenGL normals; `_arm` packs occlusion, roughness, metal.
- **Licences.** CC0 preferred, CC BY accepted with credit, nothing non-commercial or share-alike. Every third-party file is recorded in `docs/CREDITS.md`.
