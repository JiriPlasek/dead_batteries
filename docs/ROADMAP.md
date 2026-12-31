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
| Items | all 60 |
| Enemies | 10 in act 1, 7 in act 2 |
| Waves, money, going down, jump-starting | done |
| Shop, crates, loot vote at the end of an act | done |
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
| Act 3 The Floor, the last boss who plays hardstyle and fights on the beat, table events, a scoreboard that says who was best | 0.5 |
| Something to take home from every run: a currency, things to unlock, permanent upgrades; skins, blister packs | 0.6 |
| Steam: lobby, invites, relay | after that, needs a Steam app id |
| Better bots: driving, using the map, helping a friend up, shopping and fighting like people do | last. They fill empty seats and play the tests, and that is enough until the game itself is finished |

## What stands in for something else

- **KEEP GOING** after the second boss starts again in Arizona, harder, because act three does not exist yet.
- **Public message boards** introduce the players of an online table to each other. They are free test servers. The Steam version uses Steam's own service.

## Known problems

- Enemies cannot reach a car deep inside the storm drain or the quarantine tunnel. They are safe places, and they should not be.
- The shock ring of a slam stays level on slopes and cuts into them.
- Whoever loses the second act and starts again within a second or two sees the picture stand still for up to two seconds, because Arizona has to be built again. After a few seconds on the results page it is ready.
- Some of the walking enemies slide a little: how fast their legs go is not set for each kind yet.
- Starting takes about 11 seconds on the computer this is made on, the very first start 40 (pipelines compiled by the graphics driver). `tools/dev/start.gd` measures it, `tools/dev/profile.sh` says which functions took the time.

- With eight cars and 200 enemies the game runs at 95 to 97 % of real time on the computer this is made on, at 26 to 29 pictures a second. The biggest cost left is how many pieces the map is drawn in; joining them is planned for 0.5.

## Not checked

- **Every kind of router.** Playing by code works between real homes. There are routers it cannot get through, strict company and mobile networks above all; the Steam version will send those through Steam's relay.
- **The fist fight with real hands.** Length, fairness and what breaks were measured over hundreds of fights between bots. Whether it feels good is for people to say.
- **Sound.** Music, effects and Dale were chosen by description and checked by measurement. Nobody has listened to them yet.
- **Other computers.** Everything ran on one laptop with an RTX 3080. Speed on weaker cards is unknown.
- **A gamepad.** The bindings exist, no pad was plugged in.

## How it is tested

| Check | What it covers |
|---|---|
| `tools/dev/flow.gd --full` | title, putting the car down, run, pause, shop, buying, last wave, loot, the fight with Dale, winning, going on, dying, spare battery, results, again, bots; with real key presses |
| `tools/dev/fight.gd --runs=40` | fights between bots: how long, who wins, what breaks; with `--shots` pictures of one |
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
| `tools/dev/net_tour.sh` | several copies of the game play the whole evening: wave, shop, boss, prizes, next round, lobby, another evening with other cars; one joins during the boss fight; compares what everybody saw |
| `tools/dev/act.gd` | bots play whole acts, for the balance: how long, who dies of what, where cars get stuck |
| `tools/dev/ways.gd` | bots drive to places all over the map; lists those that never arrive |
| `tools/dev/revive.gd` | the circle round a dead car, and pickups next to a full one |
| `tools/dev/net_grab.sh` | whether a wave is as hard for a guest as for the host: who gets grabbed, what it costs, whose hits are counted |
| `tools/release/compare.sh` | whether the finished game finds everything the project finds: enemies, bosses, cars, guns, sounds, what stands on the maps; part of every build |
| `tools/dev/net_party.sh` | eight copies of the game at one table, one joins late, one leaves, the host goes home; compares what everybody saw |
| `tools/dev/leaks.gd` | gaps a car could fall through |
| `tools/dev/ram_walls.gd` | cars thrown at walls at full speed |
| `tools/release/build.sh` | starts the finished exe with an empty profile and reads its log |
