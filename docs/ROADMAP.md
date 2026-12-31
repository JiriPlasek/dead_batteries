# Roadmap

What the game is meant to be stands in [DESIGN.md](DESIGN.md). This page says how much of it exists, what is wrong with it and what nobody has checked. It is updated with every release.

## Where we are

| Part | State |
|---|---|
| Driving: jumps, flips, nitro, flying, drifting, slams, walls | done, tuning goes on |
| Map 1, Nowhere, Arizona | done: ten named jumps, loose things to knock about |
| Six cars with their own specials | done |
| Guns | all 16 |
| Items | all 60 |
| Enemies of act 1 | all 8 |
| Waves, money, going down, jump-starting | done |
| Shop, crates, loot vote at the end of an act | done |
| Online for up to 8, LAN, joining late, bots | done |
| Online over the internet with only a code | done, never tried between two real homes |
| Menus, settings, key binding, credits | done |
| Music | menu, act 1, Big Earl, shop, fist fight, victory and defeat are in; the other tracks are ready for their acts, the last boss gets a new one |
| Dale | speaks; synthetic voice |
| Big Earl, the first boss | done |
| The room, eight people to play as, placing the car | done |
| Fist fight over contested loot, for 2 to 8 people or against Dale | done, never played with real hands |
| Coming back to one's own car after a lost connection | done |
| Act 2 Area 51½ with its enemies and The Landlord, how the table changes | 0.4 |
| Act 3 The Floor, the last boss who plays hardstyle and fights on the beat, table events | 0.5 |
| Skins, blister packs, progress from run to run | 0.6 |
| Steam: lobby, invites, relay | after that, needs a Steam app id |

## What stands in for something else

- **KEEP GOING** after a win deals the same map again, harder, because acts two and three do not exist yet.
- **Public message boards** introduce the players of an online table to each other. They are free test servers. The Steam version uses Steam's own service.

## Known problems

- Enemies cannot reach a car deep inside the storm drain. It is a safe place, and it should not be.
- The shock ring of a slam stays level on slopes and cuts into them.
- Starting takes about 11 seconds on the computer this is made on, the very first start 40 (pipelines compiled by the graphics driver). `tools/dev/start.gd` measures it, `tools/dev/profile.sh` says which functions took the time.

## Not checked

- **A real connection between two homes.** Playing by code was tested with several copies on one computer, through the real public servers. Whether two real routers let each other in, only two real homes can tell.
- **The fist fight with real hands.** Length, fairness and what breaks were measured over hundreds of fights between bots. Whether it feels good is for people to say.
- **Sound.** Music, effects and Dale were chosen by description and checked by measurement. Nobody has listened to them yet.
- **Other computers.** Everything ran on one laptop with an RTX 3080. Speed on weaker cards is unknown.
- **A gamepad.** The bindings exist, no pad was plugged in.

## How it is tested

| Check | What it covers |
|---|---|
| `tools/dev/flow.gd --full` | title, putting the car down, run, pause, shop, buying, last wave, loot, the fight with Dale, winning, going on, dying, spare battery, results, again, bots; with real key presses |
| `tools/dev/fight.gd --runs=40` | fights between bots: how long, who wins, what breaks; with `--shots` pictures of one |
| `tools/dev/keys.gd` | changing keys in the settings with simulated presses |
| `tools/dev/net_stall.sh` | a guest whose computer freezes, and one whose plug is pulled |
| `tools/dev/jumps.gd` | every named jump with the real car at every speed; which speeds land it |
| `tools/dev/doorway.sh` | the way in over the internet, through the real public servers |
| `tools/dev/net_tour.sh` | several copies of the game play the whole evening: wave, shop, boss, prizes, next round, lobby, another evening with other cars; one joins during the boss fight; compares what everybody saw |
| `tools/dev/act.gd` | bots play whole acts, for the balance: how long, who dies of what, where cars get stuck |
| `tools/dev/ways.gd` | bots drive to places all over the map; lists those that never arrive |
| `tools/dev/revive.gd` | the circle round a dead car, and pickups next to a full one |
| `tools/dev/net_party.sh` | eight copies of the game at one table, one joins late, one leaves, the host goes home; compares what everybody saw |
| `tools/dev/leaks.gd` | gaps a car could fall through |
| `tools/dev/ram_walls.gd` | cars thrown at walls at full speed |
| `tools/release/build.sh` | starts the finished exe with an empty profile and reads its log |
