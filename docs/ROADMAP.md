# Roadmap

What the game is meant to be stands in [DESIGN.md](DESIGN.md). This page says how much of it exists, what is wrong with it and what nobody has checked. It is updated with every release.

## Where we are

| Part | State |
|---|---|
| Driving: jumps, flips, nitro, flying, powerslides, slams, walls | done, tuning goes on |
| Map 1, Nowhere, Arizona | playable; some props and details still to come |
| Six cars with their own specials | done; the specials have no model on the car yet |
| Guns | 7 of 16 |
| Items | 49 of 60 work |
| Enemies of act 1 | 7 of 8 (the Buzzard is missing) |
| Waves, money, going down, jump-starting | done |
| Online for up to 8, LAN, join codes, late joining, bots | done |
| Menus, settings, key binding, credits | done |
| Music | menu, act 1 and defeat are in; the other tracks are ready for their acts |
| Dale's lines | written on tape; his voice is being made |
| Shop, crates, Big Earl, act structure | 0.2 |
| The room, placing the car, loot vote, fist fight | 0.3 |
| Act 2 Area 51½, act 3 The Floor, how the table changes | 0.4 |
| Skins, blister packs, more people to play as, table events | 0.5 |
| Steam: lobby, invites | after 0.5, needs a Steam app id |

## What stands in for something else

- After each wave Dale throws every player a gun or an item. That is the shop's job from 0.2 on.
- Waves go on for ever and get harder. From 0.2 an act has four waves and a boss.
- A run starts with the cars already on the table. From 0.3 you put yours down yourself.

## Known problems

- Enemies cannot reach a car deep inside the storm drain. It is a safe place, and it should not be.
- The swimming pool has no hole in the ground under it yet, so it is shallower than it should be.
- Some bushes look nearly black against the light.
- The shock ring of a slam stays level on slopes and cuts into them.

## Not checked

- **A real connection between two homes.** Online play was tested with up to eight copies on one computer. Opening the port on a router (UPnP) has not been tried on a real router.
- **Sound.** Music and effects were chosen by description and checked by measurement. Nobody has listened to them yet.
- **Other computers.** Everything ran on one laptop with an RTX 3080. Speed on weaker cards is unknown.
- **A gamepad.** The bindings exist, no pad was plugged in.

## How it is tested

| Check | What it covers |
|---|---|
| `tools/dev/flow.gd --full` | title, run, pause, break, dying, spare battery, results, again, bots; with real key presses |
| `tools/dev/net_party.sh` | eight copies of the game at one table, one joins late, one leaves, the host goes home; compares what everybody saw |
| `tools/dev/leaks.gd` | gaps a car could fall through |
| `tools/dev/ram_walls.gd` | cars thrown at walls at full speed |
| `tools/release/build.sh` | starts the finished exe with an empty profile and reads its log |
