# 0.6: something to take home

What the owner asked for: a reward for every run, a currency, things to unlock, and power that grows a little from game to game. Skins and loot boxes are part of the first brief. This page says what it is to be and how it is to be built. Changes to it are written here.

## What it is for

One run in twenty is won. The other nineteen have to leave something behind, or an evening feels wasted. So after every run there are three answers to the question what it was good for: **caps** to spend, **a step further** on something long, and sometimes **a pack** to rip open. None of it may take the edge off the game: nobody gets through because they have played for a month, but whoever has played for a month has more to choose from when they begin.

Three rules:

1. **More choice before more strength.** Everything one buys for good together is worth about as much as one good thing out of the shop. The normal setting is made for somebody who owns half of it.
2. **Nothing that is there today is taken away.** All cars, guns and things stay available to everybody from the first run on. What has to be unlocked is new.
3. **Earned by playing and by nothing else.** No real money, no daily chores, no clock. Losing pays as well, only less.

## Caps

Bottle caps. Dale takes them because he has a wall to fill. `Profile.data["caps"]` and `["packs"]` exist and have never been used.

| For | Caps |
|---|---|
| every wave survived | 6, 7, 8, 9 in act one, 10 to 13 in act two, 14 to 17 in act three |
| every boss of an act | 25, 40, 60 |
| the boss below, somebody in the air, the Till | 20, 15, 5 each |
| a fist fight won | 5 |
| getting further than ever before on this setting | 30 |
| getting all the way | 100 |

Times 0.5 on Stabilisers, 1 on Dead Batteries, 1.5 on No Refunds. House rules that make it easier: no caps, and the lobby says so before the start. Everybody at the table gets the same for what the table has done; whoever comes late gets what has happened since. Walking out pays what has been earned up to then. Kept the moment it is earned, so that a crash costs nothing.

Roughly: lost in wave three 20, lost to Big Earl 30, lost in act two 100, won 400 and more.

## What they are good for: the back room

A new place in the main menu and in the lobby: Dale's stock room behind the curtain. The camera goes there (the room is real, see game/room), no list on a black background. Three shelves.

### The parts drawer: for good

Small help that is there at the start of every run. Three steps each, 40, 90 and 180 caps. Everybody brings their own, the host sees to it that it counts (`Build` at the start of a run, sent like the rest of it).

| | One step |
|---|---|
| **Pocket Money** | $30 more at the start |
| **Spare Fuse** | the first jump-start of an act takes 0.5 s less |
| **Warm Battery** | 10 % more battery until the first shop |
| **Second Opinion** | once a run one may have the five things on the counter exchanged for nothing (steps: 1, 2, 3 times) |
| **Dent Hammer** | the first dent of a run is a third smaller |
| **Regular Customer** | the first crate in the shop is 8 % cheaper |
| **Glove Box** | at the start one of two (three, four) common things comes along. Comes with the first step, which costs double |
| **Old Friends** | the first tool dropped for somebody lying down in a run also gives them 5 % more health back |

No damage, no health, no speed for good. Together they move the first two shops, not the last boss.

### The key cabinet: another way to begin

Every car gets **two more guns to start with**, out of those that exist, and one of them is chosen in the lobby. They are not bought but earned with that car: reach the Landlord with it; win a fist fight and bring down a boss in the same run with it. The cabinet shows what is missing. This gives six cars eighteen beginnings without a single new number in the balance: a starting gun must not be better than the one the car has, only different (`tools/dev/worth.gd`).

Later additions to the game (cars, guns, things) get their hook here as well.

### Blister packs: what it looks like

There are 49 skins for paint, wheels, aerial, underglow and horn. They are finished and shown on cars, online too, but nobody has ever been able to earn one. Now:

- A pack costs 60 caps, and there is one for free with every new level (`Profile.level_for`, experience = caps earned).
- **Three things in each**, at least one uncommon. Chances are printed on the back of the pack, as Dale has to by law: common 52 %, uncommon 30, rare 13, epic 4, legendary 1. After 12 packs without an epic one or better the next one has one (`pity`).
- What one has already is worth caps: 5, 10, 25, 60, 150.
- **The opening is the reward.** The card lies on the counter, one pulls the blister off by hand (hold and pull, mouse or stick), it resists, it tears, what is in it falls on the felt one by one, face down. One turns them over oneself. The rarer, the longer the pause before it and the more the room takes part: the lamp flickers, Dale looks up, for a legendary one he says something and the others at the table hear it. Never longer than six seconds for somebody who wants it over with: a second press turns all of them.

### The wardrobe

Choose what one has: five slots, seen on one's own car on the bench, which one can turn. What is missing hangs there as an empty hook with its name and rarity. In the lobby the others see changes at once.

## The end of a run

After the paper with everybody's numbers a till receipt comes out of the printer, line by line with a tick: what the run was worth, and what it goes towards ("Spare Fuse, second step: 14 caps to go"). Ten seconds at most, one press and it is all there. Level, pack, unlocked things come after it, each one once. Nobody has to go anywhere to get what they have earned.

## How it is built

- `game/core/takings.gd` counts what a run is worth, on the host, out of signals that exist (wave over, boss dead, fight won…), and tells everybody. `game/core/drawer.gd` knows the parts and what they do, `game/core/packs.gd` what comes out of a pack. None of them know anything about pictures.
- `game/ui/back_room.gd` and friends are the three shelves, `game/ui/receipt.gd` the receipt. Look: shop ephemera, see DESIGN.md section 8 and `game/ui/look.gd`. Everything works with mouse, keyboard and gamepad.
- The profile gets new fields through `merge_defaults`, so old saves go on working. **A save may never lose anything**, and nothing one has opened may be lost when the game is killed during the opening: what is in a pack is decided and saved before it is shown.
- Online everybody has their own caps, parts and packs. The host tells what has been earned, each computer keeps its own book. A guest with other parts does not change the game for the others.
- Numbers in one table each, so that they can be tuned.
- Sounds are described in `docs/audio/back_room.md` (the rip of the blister, the card on the felt, the reveals by rarity, the printer, caps counted into a tin) and Dale's lines with them.

## Tests

`tools/dev/takings.gd` (headless): what a run is worth for every way it can end, for host, guest and somebody who comes late, with and without house rules; nothing counted twice after a cut connection. `packs.gd`: 100,000 packs, shares, pity, doubles, the game killed in the middle. `back_room.gd`: every shelf with mouse, keys and gamepad, old saves, a damaged save, no caps, everything owned. Pictures of all of it in 16:9, 16:10 and 21:9. And `worth.gd` for every new starting gun.

## Order

1. Caps, receipt, book (small, and every run is worth something from then on). 2. Packs and wardrobe. 3. Parts drawer. 4. Key cabinet. Each of them can go out by itself.
