# Roadmap

What the game is meant to be stands in [DESIGN.md](DESIGN.md). This page says how much of it exists, what is wrong with it and what nobody has checked. It is updated with every release.

## Where we are

| Part | State |
|---|---|
| Driving: jumps, flips, nitro, flying, drifting, slams, walls | done, tuning goes on |
| Map 1, Nowhere, Arizona | done: ten named jumps, loose things to knock about |
| Map 2, Area 51½ | done: night, working lamps, places where everything weighs less, a silo with a light that lifts, a tunnel |
| Six cars with their own specials | done |
| Guns | all 16 |
| Items | 65 |
| Enemies | 10 in act 1, 7 in act 2 |
| Waves, money, going down, jump-starting | done |
| Shop, crates, loot vote at the end of an act | done |
| House rules: enemies' and players' health and damage, set by the host in the lobby | done |
| Online for up to 8, LAN, joining late, bots | done |
| Online over the internet with only a code | done, played for real on 31 December 2026: "works very well" |
| Menus, settings, key binding, credits | done |
| Music | menu, acts 1 and 2, both bosses, shop, fist fight, victory and defeat are in; act 3's is ready, and so is *Lockjaw*, the last boss's score in three parts, already wired to his health and the shared clock ([DUSTIN_MUSIC.md](DUSTIN_MUSIC.md)) |
| Dale and the Landlord | speak; synthetic voices |
| Big Earl, the first boss | done |
| The Landlord, the second boss | done |
| How the table changes from one act to the next | done |
| The room, eight people to play as, placing the car | done |
| Fist fight over contested loot, for 2 to 8 people or against Dale, with betting | done |
| Coming back to one's own car after a lost connection | done |
| Updates as a small file next to the game, instead of the whole download | done, from 0.4.1 on |
| Damage with a name: fire, frost, acid, electricity. Every card says what it does and does what it says, and three enemies shrug off one of the four ([below](#042-fire-frost-acid-electricity), [ELEMENTS.md](ELEMENTS.md)) | done, 0.4.2 |
| A scoreboard that says who was best: places, crown, delivery note, MVP, titles, Dale's cup | done, 0.4.2 |
| Hard is the normal setting, made so that one run in twenty is won; one softer setting, one worse; a book of runs and wins, a trophy, a reason and a hint for every death ([DIFFICULTY.md](DIFFICULTY.md)) | done, 0.4.3 |
| Act two goes after people who drive; cars do what their cards say; no corner left to hide in ([DIFFICULTY.md](DIFFICULTY.md)) | done, 0.4.4 |
| The Landlord rebuilt: rockets, a light to hide from, a spinning top ([LANDLORD.md](LANDLORD.md)) | 0.4.5 |
| Eight new things for the shop ([PRE_APPROVED_IDEAS.md](PRE_APPROVED_IDEAS.md)) | 0.5 |
| Act 3 The Floor, the last boss who plays hardstyle and fights on the beat, table events | 0.5 |
| In every act: an optional way down with its own boss, another one high up in the air, enemies that fly from the first act on, a till that runs away with the money ([PLAN_0.5.md](PLAN_0.5.md)) | 0.5 |
| Something to take home from every run: a currency, things to unlock, permanent upgrades; skins, blister packs ([PLAN_0.6.md](PLAN_0.6.md)) | 0.6 |
| Steam: lobby, invites, relay | after that, needs a Steam app id |
| Better bots: driving, using the map, helping a friend up, shopping and fighting like people do | last. They fill empty seats and play the tests, and that is enough until the game itself is finished |

## 0.4.2: fire, frost, acid, electricity

The proposal in [ELEMENTS.md](ELEMENTS.md), gone through on 31 December 2026, checked against the code and built, except for the eight new things. It came before the rest of 0.5 because Dustin, the bosses of the ways down, everything that flies and the spilt beer get their attacks from it. The other way round they would have to be made twice.

| Step | What | State |
|---|---|---|
| 1 | Every hit carries its element through launch, flight, splash, puddle, burning and the network, next to who did it and what else it does | done. `tools/dev/elements.gd` looks at every hit of every gun, special and puddle |
| 2 | Cards and game agree: every row of *Things to fix together* | done. `tools/dev/cards.gd` fires every gun and holds it against its card, `tools/dev/hurts.gd` has a test for each promise that once was not kept |
| 3 | Buzzards and the Landlord take 25 % less from electricity, the Strider 25 % less from fire, each with a shield one can see | done. 100 becomes 75 for the host and for a guest. Eight cars with 200 enemies run as fast as in 0.4.1 (measured in turns: 93 and 93 % of real time before, 95 and 99 % now, on a busy computer) |
| 4 | The eight new things, together with the marks for the air on the guns' cards | with 0.5.0. Done when each of them is worth its price when bots play whole acts with it |

**Decided differently from the proposal**

- *Colours.* Its four are the ones our rarities have: lime is next to uncommon, ice blue to rare, violet to epic, orange to legendary. On a card the colour goes on meaning the rarity, and the element is a symbol with its name beside it. In the fight, where there are no rarities, the colours are free.
- *Plasma* from Greys and the Landlord is green today, which will mean acid. It changes its colour when it becomes electric.
- *Fly Zapper.* As written it does 4 damage a second to whoever is near, and a Nail Gun on the same mount does 21. It starts with 6 a pulse and 5 m instead of 2 and 4 m.
- *Four-Way Adaptor.* As written the first one gives a full car 9 % more damage at the price of an epic thing. The Tyre Pump gives 7 % for a sixth of that. It starts with ten points instead of five, which is 19 %.
- *Copper Coil* helps three guns out of seventeen and *Breakdown Cover* nobody who plays alone. They are only offered to somebody who can use them.

**To be watched**

- A quarter less from one kind of damage may be too little to notice. If nobody changes guns because of a shield, it becomes 40 % for the same three before anybody else gets one.
- Players have no acid at all, and frost only in the ice cream van. A gun for each is worth having later, for instance a fire extinguisher and a leaking car battery. Not part of this.

## What stands in for something else

- **KEEP GOING** after the second boss starts again in Arizona, harder, because act three does not exist yet.
- **Public message boards** introduce the players of an online table to each other. They are free test servers. The Steam version uses Steam's own service.

## Known problems

- Enemies still cannot reach a car deep inside the storm drain or the quarantine tunnel. They are no safe places any more, because there is no signal down there and the car goes flat, but somebody who comes in after you would be better.
- The shock ring of a slam stays level on slopes and cuts into them.
- Whoever loses the second act and starts again within a second or two sees the picture stand still for up to two seconds, because Arizona has to be built again. After a few seconds on the results page it is ready.
- Whoever has their car in their hand in the middle of a run hears the fight from the middle of the map, and the boss on the table under it stands still.
- The extra wasp of a Mk V Wasp Nest is only seen by its owner. What it stings counts for everybody.
- Starting takes about 11 seconds on the computer this is made on, the very first start 40 (pipelines compiled by the graphics driver). `tools/dev/start.gd` measures it, `tools/dev/profile.sh` says which functions took the time.

- With eight cars and 200 enemies the game runs at 95 to 97 % of real time on the computer this is made on, at 26 to 29 pictures a second. The biggest cost left is how many pieces the map is drawn in; joining them is planned for 0.5.

## Not checked

- **How hard it is for people.** One run in twenty is what the normal setting is made for. It was set with computer drivers that play like a decent person; nobody has counted real evenings yet. From 0.4.3 on every finished run leaves a line in `history.jsonl` on the computer it was played on.
- **Every kind of router.** Playing by code works between real homes. There are routers it cannot get through, strict company and mobile networks above all; the Steam version will send those through Steam's relay.
- **The fist fight with real hands.** Length, fairness and what breaks were measured over hundreds of fights between bots. Whether it feels good is for people to say.
- **Sound.** Music, effects and Dale were chosen by description and checked by measurement. Nobody has listened to them yet.
- **The scoreboard with people.** Five copies of the game and a bot agreed on all of 138,743 numbers, and 133 ways out of an evening ended with the right person holding the cup. Whether the titles are funny and the points fair is for a table of friends to say.
- **Other computers.** Everything ran on one laptop with an RTX 3080. Speed on weaker cards is unknown.
- **A gamepad.** The bindings exist, no pad was plugged in.

## How it is tested

| Check | What it covers |
|---|---|
| `tools/dev/flow.gd --full` | title, putting the car down, run, pause, shop, buying, last wave, the mouse at the boss, falling off the table, loot, the fight with Dale, winning, going on, dying, spare battery, results, again, bots, house rules; with real key presses |
| `tools/dev/fight.gd --runs=40` | fights between bots: how long, who wins, what breaks; with `--shots` pictures of one; with `--left=spam --right=person` whether somebody who only taps can keep somebody else helpless |
| `tools/dev/cards.gd` | every gun fired at one patient person, at Mk I, II, III and V, against the "damage a second" on its card |
| `tools/dev/elements.gd`, `tools/dev/shields.gd` | what everything that hurts is made of, what a shield takes off and only once, hits from a guest, the Gas Mask, the Rounders Bat; the second one takes pictures |
| `tools/dev/board_counts.gd`, `tools/dev/evening.gd`, `tools/dev/net_board.sh` | whether every bit of health an enemy loses is on the board, a whole evening's worth of scores, and the same numbers on five copies of the game |
| `tools/dev/finale.gd`, `tools/dev/crown.gd`, `tools/dev/titles.gd`, `tools/dev/paper.gd` | the picture at the end of the evening, the bottle cap, who gets which title, the delivery note |
| `tools/dev/hurts.gd` | what a wall, a rammed enemy, the house rules and the things that burn, bleed, stick and arc really cost, against what the cards say |
| `tools/dev/falls.gd` | cars going over the edge: by hand, alone, bots, in a break, at the boss, on the wreck of the Landlord |
| `tools/dev/swap.gd`, `tools/dev/hands.gd` | a gun won with all mounts full; whether the main gun is still the main gun afterwards |
| `tools/dev/menus.gd` | every page of the menu in pictures, with the longest texts; says so when one does not fit on the screen |
| `tools/dev/bets.gd` | betting on a fight, by key and by pad, with two or more people, rich and broke |
| `tools/dev/firsts.gd --full` | does everything there is once after a cold start and lists what made the picture stand still, and why |
| `tools/dev/hitch.gd` | bots play whole acts from a cold start; every slow picture is explained |
| `tools/dev/change.gd` | how the table changes into the next act, in pictures |
| `tools/dev/ends.gd` | what comes after the last boss, after a defeat in act two, and somebody turning up while the table changes |
| `tools/dev/again.gd` | how long it takes until people play again after losing the second act |
| `tools/dev/keys.gd` | changing keys in the settings with simulated presses |
| `tools/dev/net_stall.sh` | a guest whose computer freezes, and one whose plug is pulled |
| `tools/dev/jumps.gd` | every named jump with the real car at every speed; which speeds land it |
| `tools/dev/doorway.sh` | the way in over the internet, through the real public servers |
| `tools/dev/net_tour.sh` | several copies of the game play the whole evening: wave, shop, boss, prizes, next round, lobby, another evening with other cars; one joins during the boss fight; compares what everybody saw; with house rules, and one guest falls off the table |
| `tools/dev/act.gd` | bots play whole acts, for the balance: how long, who dies of what, where cars get stuck. With `--endless` there is always another spare battery, so that every wave is played in every run and what counts is how often everybody was down at once |
| `tools/dev/hard.gd` | the rules that came with the settings: the bell, running away, no signal, circles, dents, spares, the book, medals; and that there is a hint for every way to die |
| `tools/dev/trophies.gd` | what stands on the rim of Dale's table, with and without wins |
| `tools/dev/ways.gd` | bots drive to places all over the map; lists those that never arrive |
| `tools/dev/revive.gd` | the circle round a dead car, and pickups next to a full one |
| `tools/dev/net_grab.sh` | whether a wave is as hard for a guest as for the host: who gets grabbed, what it costs, whose hits are counted |
| `tools/release/compare.sh` | whether the finished game finds everything the project finds: enemies, bosses, cars, guns, sounds, what stands on the maps; part of every build |
| `tools/dev/net_party.sh` | eight copies of the game at one table, one joins late, one leaves, the host goes home; compares what everybody saw |
| `tools/dev/leaks.gd` | gaps a car could fall through |
| `tools/dev/ram_walls.gd` | cars thrown at walls at full speed |
| `tools/release/build.sh` | starts the finished exe with an empty profile and reads its log |
