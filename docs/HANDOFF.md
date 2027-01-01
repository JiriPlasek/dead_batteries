# Handoff

> **Used up.** 0.4.4 is out (evening of 1 January 2027), all branches of 0.5 are merged into `dustin`, and the rest goes on in threads: **[THREADS.md](THREADS.md) says where they stopped.** What the owner wants (section 1) and what is good to know (section 5) still holds.

State on Friday 1 January 2027, about 17:30. The owner asked to stop everything here so that the next agent can go on from this point. Nothing of ours is running: no helper, no test, no copy of the game. All unfinished code is committed on its own branch.

**Start here:** finish 0.4.4 (section 2). Everything in it is written. What is missing is measuring, testing, building and publishing.

Read next: [WORKING.md](WORKING.md) (rules for everybody who builds here), [../AGENTS.md](../AGENTS.md) (sound goes through a queue), [DIFFICULTY.md](DIFFICULTY.md), [LANDLORD.md](LANDLORD.md), [PLAN_0.5.md](PLAN_0.5.md). On branch `dustin` also `docs/DOWN.md` and `docs/UP.md`.

## 1. What the owner wants

### The goal, in their words, slightly shortened

> Create a professional-quality online co-op roguelike for at least six players, in which each player controls a remote-controlled (RC) car. It should be something a professional indie studio would be proud to sell on Steam.
>
> - The game opens with the player placing their RC car on something like a table, giving it a tabletop feel. Maps should look realistic and be large enough to spend about 10 minutes in. Take inspiration from Vigilante 8, but with modern graphics and a modern feel.
> - Each act takes place on one map and lasts about 10 minutes. Waves of increasingly strong enemies spawn continuously, and players collect money. Occasional breaks between waves give players time to buy upgrades, new weapons and other interesting items. Each act ends with a boss fight. The map then transitions or changes in some way into the next act.
> - Movement should be inspired by Rocket League: cars can jump, use nitro and move in interesting ways. Design maps around this movement.
> - Great variety of enemies: humanoids, zombies, aliens, not only cars.
> - The shop should feel good to use. Include skins, loot boxes and legendary weapons, with rewards that deliver great dopamine hits.
> - Bosses drop loot, each player votes. If two or more pick the same item, the camera zooms out to the people controlling the cars, who fist fight for it: aggressive and fun, with blood and visible bone fractures.
> - The art must not be childish; the game should feel more adult. It should sometimes take the piss and include some jokes.
> - Provide continuous releases that I can test throughout development.

Together with `C:\Users\drnek\Desktop\1. Game Design Philosophy.txt`. The parts that matter most in daily work: never present a placeholder as finished, never quietly drop or simplify something that was agreed, test the real game, say openly what was not tested.

### Standing wishes

- Work on without stopping for questions: make the call and write it down.
- **The game has to be hard.** About one run in twenty is won on the normal setting. In doubt take the harder number.
- **Releases often, also on GitHub** (private repository `JiriPlasek/dead_batteries`): push `main`, then a GitHub release. They ask for estimated times often.
- **The task list in Threadgarden**: short titles, version in front, sorted by version. Finished tasks are deleted, not ticked off.
- **All sound and music** is made by Codex threads only (GPT-6.3-Astra at ultra effort, set by the owner when they approve the thread). See [../AGENTS.md](../AGENTS.md). The old queue is closed.
- Dustin's score *Lockjaw* is finished and liked. Build his fight around it ([DUSTIN_MUSIC.md](DUSTIN_MUSIC.md)). Never delete `.cache/audio_work/dustin_demos`: the original takes exist nowhere else.
- Bot companions come last. Rewards between runs (currency, unlocks, skins, blister packs) are 0.6.
- Helpers (subagents) are allowed.
- No AI attribution in commits, files or releases.
- The owner works and plays on this computer: no windows, no focus, no sound, no graphics card while they play. `hidden_run.exe` takes care of it, so start everything through the scripts.

### Told to the owner at 17:05

0.4.4 tonight between 19:00 and 21:00, 0.4.5 on Saturday 2 January around midday, 0.5.0 on Sunday 3 January in the evening (least certain). Work stopped shortly after that, so these times need to be given again.

## 2. Now: 0.4.4, on `main`

### Done and committed

| What | Checked with |
|---|---|
| Cars do what their cards say; Mr Drippy heals, with a ring of light; sprinkler works online | `promises.gd` all good (today, after act two's changes), `promises_net.sh` all good, pictures seen |
| Going flat costs only the battery | `hard.gd` all good **before** act two's changes |
| Pot of Tea, Other People's Petrol | `promises.gd` |
| Enemies come to the edge of the map and into the corners | `corner.gd`: every case ok up to the gunhand in the air, then cut off by its time limit; `lie` and `boss` not repeated today |
| A car on its roof turns with A/D, quicker with the drift key | `turtle.gd` all good |
| First tyre mark no longer stutters | measured on branch `till` |
| Error "Lambda capture … was freed" from the owner's log (the "sure?" buttons of the pause menu) | reproduced and fixed, `sure.gd` |
| Help texts, DESIGN, DIFFICULTY, ELEMENTS, ROADMAP, equipment page, CHANGELOG for 0.4.4 | read through |
| `tools/release/leave_out.txt` has everything that belongs to 0.5 | the build has not been run with it yet |

### Act two harder: written, numbers not measured

- **New behaviour** (`horde.gd`, `content.gd`, `director.gd`): a line of acid across the way, a saucer light that keeps up, greys in front of whoever drives off, quicker skitterers that jump ahead, a faster ray, half of all packs come up in front of the car. Measured with `threat.gd` (a car that never stops, four seeds): **2.95 cars a minute before, 5.65 after**. Pictures of acid, saucer and greys look right. Skitterers and the ray have not been looked at.
- **First set of numbers** (tag `p15`), cost per wave with the computer as driver: two people 0.57, 0.78, 1.00 for waves 5 to 7 (two runs), one person 0.76, 1.03, 0.78 (one run). That is below the aim of 0.8, 1.05, 1.2, 1.35. Wave 8 and the boss were not reached.
- **So the numbers went up once more**, and these are in the code now: `CROWD` 66, 69, 74, 82; `FLOW` 6.9, 7.0, 7.3, 7.9; `GRIT` 5.0, 5.9, 6.8, 8.2; `STING` 2.6, 2.4, 2.4, 2.4. Act three's rows were lifted a little so that they still climb. **They compile. Nobody has played or measured them**: the series `p16` was stopped in its first minute.

### Left to do

1. Measure: `sh tools/balance/series.sh z16 p16 3 "1:2:51 1:1:52 1:2:53 1:4:54 1:1:55"`, then `read.py costs p16`. The snapshot `z16` holds the current numbers. Real people do much better in act two than the computer, so a bit above the aim is fine. The old Landlord also hits harder through `STING`; look at his cost too.
2. Tests not run since act two changed: `hard.gd` (was interrupted), `cards.gd` (interrupted after 38 lines, all ok), `elements.gd`, `evening.gd --full --stalls`, `flow.gd --full` (needs a window), `net_tour.sh`, `net_grab.sh`, speed with a full table.
3. Pictures: the ramp at the edge, a car on its roof, skitterers, the Strider's ray.
4. Version 0.4.4 in `game/project.godot` (still says 0.4.3). Correct the changelog if the numbers change.
5. `tools/release/build.sh --on 0.4.1`, about seven minutes; do not edit game scripts meanwhile. Then `tools/release/compare.sh builds/0.4.4` and the finished game itself (`run_pack.sh`). Never rebuild or touch `builds/0.4.1`.
6. `git push origin main` (13 commits are waiting, `origin/main` is at 0.4.3), then `gh release create v0.4.4 … --draft`, upload the small update, publish. The notes of 0.4.3 show the form (`gh release view v0.4.3`).
7. Tell the owner, honestly: four of six cars did not keep their promise, the sprinkler never worked for friends online, Last Ride went from every 25th to every 40th kill, and what is still untested.
8. Merge `main` into `dustin`.

Never commit `game/export_presets.cfg` (the build rewrites it) or `tools/net_outside/` (a workflow file; the GitHub login may not push those, and that is not to be worked around).

## 3. Next: 0.4.5, the Landlord rebuilt

Branch `landlord`, folder `.cache/wt/landlord`, plan in [LANDLORD.md](LANDLORD.md), seven steps.

- **Step 1 done** (624bfdd): gas bottles and the inspection laser. `rent.gd` good from first to last, without a picture. Bottles out of 32 that hit: standing still 20, straight on 9, in circles 9, weaving 5, reacting to the ring 2. All 16 hiding places held; in 9 of 25 cases there was none, and then he does not look at that player.
- **Step 2 half done** (ffac84d, WIP): the spinning top in `mower.gd`, `top_pilot.gd`, `top_way.gd`, `carpet.gd`. Its first test holds. Known fault: he bounces off walls 3 to 4 times without being lured, so a spin lasts 8 to 11 s and not 16.
- **Changed from the plan:** a bottle does 15 times his usual factor (44 was nearly two cars), and bottles circle above the player.
- **Open:** blades and bottle as models (the bottle is a red capsule), pictures, sounds in place (AUD-0065 and AUD-0066 are delivered and on `main`), cost of the light, guest and late joiner, several people inspected at once, the second look below 70 % health, strength for one, two and four people (aim 2.6 to 2.9 cars, 2.5 to 3.5 minutes).

## 4. Then: 0.5.0, on branch `dustin`

`dustin` (`.cache/wt/dustin`) collects 0.5: act three, Dustin, the way down, the bosses in the air, flying enemies, eight shop items. The other branches get merged into it.

| Branch | What | Where it stopped |
|---|---|---|
| `dustin` 5b98d4a | the collection, and the Moth (act three, in the air) | the Moth has shapes instead of a model. `moth.gd --only=steer` has two bad lines: "it minds" (checked too early, give it 2 s) and "braking, I am still on it". Model, sounds, strength and network are open |
| `till` d220a2f | the Till and the jump pads, all three maps | contains all of `dustin` except the last commit. All eleven named jumps on The Floor work; `ways` and `leaks` were running. `hard.gd --only=lessons` lacks hints for ram, tins, mine, switch |
| `flyers` ef3c009 | Undertaker, Final Demands, Neighbourhood Watch, marks for what is in the air | the "circles" dive fails only when merged with `dustin`. Cold start checked for acts one and two, pictures (`airshow.gd`) open. **Do not delete `.cache/wt/flyers/.cache/work/together`**: it has live links into the real assets |
| `events` 40ccdf0 | sneeze, ash, beer, power cut, happy hour | clean. `events_wave.gd` was to measure waves with and without happy hour |
| `rooms` 61e7d90 | the rooms below: shelter and Sub-level ½ finished | behind the skirting board: kit and four halls committed, the deep halls are WIP; the porcelain has too many triangles |
| `traps` 7f4a485 | turrets, mines, trip wires, doors below | all seven rooms of act one can be driven through. To check: `--only=alley` once never reached the exit, cars put back on the edge of The Gap |
| `beans1987` 5eda020 | boss below act one | moves smoothly, climbs after whoever hides; every move and hiding place was to be tested again, then the 1/2/4-person fights, pictures, AUD-0060. **Files of `dustin` lie over this copy: commit only `beans*` files from it.** Its changes to `content.gd` and `vfx.gd` are also in `.cache/handoff/beans1987_over_dustin.patch` |
| `intern` 799bc8a | boss below act two | plays, sounds delivered (AUD-0061), documented in DOWN.md. The last network test on record had two bad lines after his death (WALK, LIFT); check whether they are gone. Pictures with the rebuilt model open |
| `rats` 4dc2ebf | boss below act three, five rats | fights; test series "g" stopped at run six of eight |
| `duster` fabf174 | the Crop Duster (act one, in the air) | model, three signals, lamp and shadow done and seen. How he falls is WIP |
| nobody | It Was a Weather Balloon (act two, in the air) | not begun, idea in `docs/UP.md` and PLAN_0.5 |

`board`, `elements`, `enemies`, `items` are merged. So is `floorlook` in content: 49 of its 60 files are identical in `dustin`, the rest went on there. `fist` stays where it is.

**Assets that are not committed yet**, because their makers were not done: `characters/machines/duster*`, `structures/duster_lamp`, `signs/duster_board`, `down/boss/`, `packed/intern*`, `structures/{dale_stamp,happy_hour,mirror_ball}`, `signs/down_skirting`, `textures/down_{brick,plaster,stud}`. They lie in `game/assets` in the main folder, are committed from there, and the build leaves them out by itself.

### Known for the merges

- `main` into `dustin`: conflicts likely in `hud.gd`, `director.gd`, `boss.gd`, `run.gd`, `horde.gd`, `map_data.gd`, `car.gd`. `Boss.sting()` belongs to the instance there. `MapData.held()` has the case for below first; call `_make_stand()` after the routes are in. Pay of Dustin and of the bosses below has to be multiplied with `Habits.bailiff()`, or the Repo's card is wrong again. Cars below must not count as being at the edge.
- `flyers`: `arsenal.gd _run` and `arrive()`, `shop_ui.gd Tip`. `events`: their lines in `horde.gd` before the board's, keep both in `run.gd`.
- `rooms`: `hatch.gd BULK` gets `"area": Rect2(-13.5, -28.0, 27.0, 29.0)`; the sandbags at the door on Area 51½ have to go; in `hall.gd` their `_lid` block first.
- More in `.cache/merge_notes.md` (not in git).

### Open besides the branches

- **Guests were thrown out while the table collapsed into act three** (`ACT=1 LAG=0.1 net_tour.sh 3 1 change`, on an overloaded machine). Suspected, not proven: ENet throws the unreliable `_ping`/`_pong` away while everybody builds the map. Repeat it on a quiet machine first. Then a reliable sign of life every 3 s and `throttle_configure(…, 0)`.
- The boards of the eleven named jumps on The Floor are blank (`jump_nine.png` … `jump_pipes.png` do not exist).
- Dustin: his own `together()`, damage and length, network and late joiner.
- Balance of all three acts, a new `warm.sh` run (new shaders), `leave_out.txt` without the 0.5 lines, version, changelog, publishing.

## 5. Good to know

- Numbers of the enemies: `game/run/director.gd`. Settings: `game/run/difficulty.gd`. What a wave should cost and why: DIFFICULTY.md.
- At most 10 to 13 copies of the game at once. Network tests give false failures when the machine is overloaded.
- `git stash` is shared by all working copies: do not use it, make a WIP commit. Never `rm -rf` or `git clean` in a working copy: the assets there are links to the real ones.
- Only this computer has: `.cache` (tools, Python, Blender scans, sound sources, snapshots, logs), `builds/`, and everything since 0.4.3, because nothing has been pushed since. Branches are local, too.
- The long version of all this, with every request of the owner and every technical finding, is the last summary in the transcript of the session that stopped: `C:\Users\drnek\.claude\projects\C--github-personal-dead-batteries\ff37040a-17d7-480b-955b-d06dc0693267.jsonl`. It also holds private things (the owner's own results, their network). Those are for tuning and for answering them, never for files, commits or other services.
