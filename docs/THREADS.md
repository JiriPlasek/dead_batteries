# What the first threads left behind

State on 1 January 2027, 19:50. Eight threads were planned, five ran for 40 minutes (19:02 to 19:42), three never got a place. The owner had all of them closed; **new threads go on from here**. Nothing of them is lost:

| | where |
|---|---|
| their code | branches `keep/…` below, everything committed |
| their logs, pictures and small scripts | `.cache/threads/<name>/` in the main folder, not in git |
| the task texts they were given | `.cache/threads/briefs/`, one file each. To be used again with what stands here added, and without what is done |

A new thread begins with `sh tools/dev/adopt.sh keep/<name>`. Each of these branches already has everything in it that it was built on (`landlord` or `dustin`). What came to `main` after that (numbers of act two, 0.4.4, the plan for 0.6) is missing in all of them: **merge `main` into `landlord` and `dustin` first**, then it comes along with the merge.

| Part | Branch | State |
|---|---|---|
| 0.4.5 the Landlord | `keep/landlord` | point 1 of 10 nearly done |
| 0.5 rooms and traps | `keep/rooms` | point 1 nearly done, 2 and 3 begun |
| 0.5 bosses below | `keep/bosses-below` | moves of two of three tested, strength half measured |
| 0.5 bosses in the air | `keep/bosses-air` | how the Crop Duster falls: written, not finished |
| 0.5 act three | `keep/act-three` | the lost chairs are fixed, collapse begun |
| 0.5 flying enemies, table events, the Till | none | never began |
| sound effects and voices (Codex) | none | never began |
| music (Codex) | none | never began |

## The Landlord (`keep/landlord`)

Done: a new pilot for the top (`game/enemies/top_pilot.gd`), so that he no longer chooses ways that end in something. Being lured works and costs him spin. New bench `tools/dev/topway.gd`: hundreds of spins in a minute, without physics; `--lured` for everybody behind something tall. It allows him 0.15 knocks of his own in a spin and wants 14.5 s on average.

Open:
- **In the real fight (`rent.gd`) he knocks into something three times by himself, on the bench almost never.** What differs is not found. `rent.gd --log` now prints a diary of his last bends at every knock.
- In the last minutes the test in `rent.gd` was made easier to go with that: knocks of his own in up to half of the spins instead of a third, shortest spin 10.5 s instead of 11, average 13.5 instead of 14. **Put it back once the cause is found**, and do not take a pass of it as proof before.
- Points 2 to 10 of the task are not begun: dizzy, lost blades, models, sounds, music, small cues, cost of the light, network, pictures, strength.

## Rooms and traps (`keep/rooms`)

Found: three traps were only described and had no code (`press`, `wire`, `flood`), and turret, mine, ram, switch and tins had never been more than grey and red boxes.

Done and committed: those three traps with tests in `traps.gd`; models for turret, mine, ram, switch, wire and tins (`game/assets/down/bits`); the porcelain is no problem any more, the halls of act three have 30,000 to 41,000 triangles and The Gap 58,156 (limit 60,000); the sign of a jump that stood in front of the door in the shop is moved (`tools/maps/floor.py`, map built again). New behind the skirting board: door, lock, the bend (an old waste pipe), the chamber (under the shop floor, 57,000 triangles, so nothing more fits in) and the long drop (the chimney).

Measured: all rooms of act three 1.8 to 5.0 ms of graphics card in the picture test, without enemies.

Open:
- **Small gaps in the new rooms** (`l_*.log`): door 0, lock 151 of 42,000 rays, bend 119 of 193,500, chamber 297 of 132,000, long drop 103 of 57,000. Nearly all are a few centimetres wide at the edges where two parts meet. One in the chamber is 2.7 m wide, at (-7.3, 30.9, 1.4).
- Nobody has looked at the pictures of the new rooms critically (`shots/down/a3c_*.jpg`).
- The last run of the trap tests on record has two bad lines, and both looked like faults of the test: the plate's height was read a tick too early, and the wire had already gone off before those on foot were put there. Mended, not seen good since.
- Points 2 to 8: driving through all halls of all acts with a full crowd, the doors, network, speed with a crowd, `board_counts.gd`, credits for the three textures.

## Bosses below (`keep/bosses-below`)

**Best Before 1987.** Every move tried against somebody who stands there and somebody who reacts. The lash did its full damage while it was still being drawn back; now that only knocks aside. Two hints said something wrong. Eight places to hide with twelve tins, six of them also with five and with one: none is safe. `spat` was good in both shots that were tried, `barrel` hit nobody in eight.

**The Residents' Association.** Every part of `residents.gd` good.

**The Intern.** His test had not compiled since the merge: `Boss.sting()` belongs to each boss now and the test called it on the class. Mended, **not run since**. `check.sh` does not look at test scripts, which is why nobody noticed; `.cache/threads/bosses-below/.cache/work/tests.gd` loads all of them once and is worth making part of it.

What all three pay goes through `Habits.bailiff()` now; not tried in a fight.

Strength so far, computer as driver with the usual rules and what people own by then (`tools/dev/lodger.gd`):

| | people | length | cost for each, in whole cars |
|---|---|---|---|
| Best Before 1987 | 1 | 55 s | 1.11 |
| | 2 | 58 s | 0.62 |
| | 4 | 79 s | 1.11 |
| The Intern | 1 | 92 s and 77 s | 1.47 and 0.52 |
| The Residents' Association | | not measured | |

One fight each, so only a first idea: the tins die too fast and ask too little.

Open:
- **A car gets out past the shut gate of the chamber.** Seed 1, one person, act one. In the repeat with a diary (`stuck.txt`) the car stands 2.5 m inside the gate at 42 s and 19.7 m outside it at 62 s; the gate shuts at 7.5 s. After that nobody reaches anybody and the fight stands still at 46 %. How it gets through is not known. Two ways to look at it: being pushed through the slab by a tin, or being put back on the wrong side after lying on its roof. Whatever it is, a boss must not be able to stand still like that: whoever is outside has to be fetched in.
- Strength for the other two and for more people, network, pictures, stutter at the first appearance, the three cards and the way back up, `hard.gd --only=lessons`, numbers in `DIFFICULTY.md`.

## Bosses in the air (`keep/bosses-air`)

The Crop Duster's end (`game/high/duster_ends.gd`): a red lane on the ground for three seconds, then he comes down in it, ploughs a trench and lies there. What he does to those in the way, cause and hint, wreck, trench texture and pictures (`shots/duster/fall_*.jpg`) are there. A deck that falls faster than 60 m/s used to count as moved by hand and lost its speed under the cars; the limit is higher for the fall.

Open:
- **Where he can come down** (`duster_falls.py` looks for it, `duster_falls.json` keeps it). The last list on record has eight places that cover the circle. In the test 76 moments were still bad, all of them his left wing on the same rocks with a dead tree. The margin round trees was being widened for that, and with it two directions just do not fit any more; the plan was to give the wings more ways to lie.
- Strength and network of the Crop Duster.
- The Moth and the Weather Balloon are not begun. `docs/audio/balloon.md` is not written.

## Act three (`keep/act-three`)

**Nobody loses their chair any more because a computer or the line is slow: commit `46d1edd`, by itself, ready for 0.4.5.** Two causes, both shown before they were mended. The ping counted pictures instead of seconds: at two seconds a picture a guest was thrown out 29.5 s into the collapse, now the longest silence is 4.8 s. And ENet throws unreliable packets away on a slow line, pings as well; there is now a reliable sign of life every 3 s in both directions. Somebody who is really gone is noticed after about 27 s. Test: `tools/dev/net_hush.sh`. One run of it hung without printing anything, once, for no known reason.

Also done: the boards of the eleven jumps are painted; pictures of the collapse from first to last are right for the host, four cars landed with everything they had; thirteen test scripts save their pictures into the copy they lie in.

Open:
- **`tools/dev/net_fall.sh`** (people who come, leave or hang during the collapse). The first case, slow host, one comes late, one is cut off and comes back, ran to its end with "2 different pictures of it". The log says the host and the late one looked after the other guest had already finished and left, so the test is probably comparing different moments. Not proven. The other three cases have no result.
- The line "Next up" after a win in `game/ui/menu.gd` now asks `next_act()`. Not compiled.
- The boards have not been seen in the game.
- `ROADMAP.md` on that branch still says that act three does not exist.
- Not begun: Dustin himself, speed, and the car that was under the ground in act two at (-36.53, -12.15, -153.26).

## Seen while merging, for whoever gets that part

- `board_counts.gd`: more lands on the board for Big Earl (32,509) than he has lost (30,822). Mines, rams and switches have `"counts": false` on purpose; the test has to skip them.
- In act three both `FloorLight` and the power cut write to the lamps in every picture.

## Good to know for the next ones

- **Five threads run at once.** The rest wait in the order of the plan, so what the next release needs goes first: this time both Codex threads waited from beginning to end.
- **Stopping a thread does not stop what it has started.** Two queues went on feeding new copies of the game afterwards. Queues should end by themselves when a file is there (`.cache/stop`), and after a stop somebody has to look.
- Four of the five lost time with a recursive search through the assets. Say it in the task: `git grep`, never `grep -r` over `game`.
- The first check in a fresh copy takes about four minutes instead of a quarter of one, because it reads in the classes again.
- Each copy takes about 4.6 GB.
- Small tasks are better than long lists: after 40 minutes nobody was past the second or third of up to ten points.
