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
| Shop, crates, loot at the end of an act | done; the loot vote is a plain pick until 0.3 |
| Online for up to 8, LAN, joining late, bots | done |
| Online over the internet with only a code | done, never tried between two real homes |
| Menus, settings, key binding, credits | done |
| Music | menu, act 1, Big Earl, shop, victory and defeat are in; the other tracks are ready for their acts, the last boss gets a new one |
| Dale | speaks; synthetic voice |
| Big Earl, the first boss | done |
| The room, placing the car, loot vote, fist fight | 0.3 |
| Act 2 Area 51½, act 3 The Floor, how the table changes | 0.4 |
| The last boss plays hardstyle and fights on the beat | 0.4 |
| Skins, blister packs, more people to play as, table events | 0.5 |
| Steam: lobby, invites, relay | after 0.5, needs a Steam app id |

## What stands in for something else

- **Two people want the same loot:** a coin decides. From 0.3 on they fight for it, as designed.
- **KEEP GOING** after a win deals the same map again, harder, because acts two and three do not exist yet.
- **A run starts with the cars already on the table.** From 0.3 you put yours down yourself.
- **Public message boards** introduce the players of an online table to each other. They are free test servers. The Steam version uses Steam's own service.

## Known problems

- Enemies cannot reach a car deep inside the storm drain. It is a safe place, and it should not be.
- Some bushes look nearly black against the light.
- The shock ring of a slam stays level on slopes and cuts into them.
- Loading takes ten to twenty seconds.

## Not checked

- **A real connection between two homes.** Playing by code was tested with several copies on one computer, through the real public servers. Whether two real routers let each other in, only two real homes can tell.
- **Sound.** Music, effects and Dale were chosen by description and checked by measurement. Nobody has listened to them yet.
- **Other computers.** Everything ran on one laptop with an RTX 3080. Speed on weaker cards is unknown.
- **A gamepad.** The bindings exist, no pad was plugged in.

## How it is tested

| Check | What it covers |
|---|---|
| `tools/dev/flow.gd --full` | title, run, pause, shop, buying, last wave, loot, winning, going on, dying, spare battery, results, again, bots; with real key presses |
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
