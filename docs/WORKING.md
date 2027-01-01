# Working on Dead Batteries

For everybody who builds a part of it. What the game is meant to be stands in [DESIGN.md](DESIGN.md), what state it is in, in [ROADMAP.md](ROADMAP.md).

## What must never happen

- **Nothing may appear on the screen, take the focus or make a sound.** The owner works and plays on this computer. Start Godot, Blender and the finished game only through the scripts in `tools/dev` and `tools/release`, or through `.cache/bin/hidden_run.exe -t <seconds> <program> …`. They run on a hidden desktop.
- **Whoever plays comes first.** While the finished game stands on the owner's screen, `hidden_run.exe` starts nothing that needs the graphics card (code 75) and ends what is running. That is not a fault in your test: go on with code and with `GODOT_ARGS="--headless --fixed-fps 120"`, one run at a time, and take the pictures later.
- **Never touch `%APPDATA%\Dead Batteries`.** That is the owner's real save. The scripts use `.cache/devdata` instead (another folder: `DEV_DATA=<absolute path>`).
- **Never stop or change a program you did not start.** The owner may be playing one of the builds under `builds/`. End your own by name *and* command line.
- **No sounds.** They are made by Codex threads and by nobody else. Whoever needs one uses its cue ID and describes it in `docs/audio/<feature>.md`, see [AGENTS.md](../AGENTS.md). Look whether the cue exists first: `game/audio/sfx.json`, `voice.json`, `dale_lines.json`. Do not edit files under `game/audio` or `game/assets/audio`.
- Nothing about the owner, their network or their computer goes into files, logs that are kept, or requests to other services.
- Original names, labels and art only. No real brands, no known characters, nothing sexual.
- No attribution to an AI anywhere: not in commits, not in files.

## Threads

A thread of Threadgarden has a whole copy of the repository on a branch of its own. It does not have what git leaves out, so the first thing to do in there is

`sh tools/dev/adopt.sh [branch …]`

It copies the tools and the imported files and merges the branches the task names. After that every script works as described here, with paths inside the copy.

- **New and changed assets are committed on the thread's own branch**, like scripts. In `game/assets` nothing is shared in a thread, so the remarks below about linked folders do not apply. After new files there: `tools/dev/import.sh`, and commit the `.import` beside them.
- Commit often, with a plain sentence. Do not push, do not touch other branches, other copies or the main folder.
- **One copy of the game at a time**, several only in a network test, and no run longer than ten minutes. One more may run in the background while you write. [When to test, and what](#when-to-test-and-what) is below; keep to it.
- **You may use helpers of your own** (subagents) for searching, reading and second opinions. They do not start the game.
- **Search with `git grep`**, or with `grep` in named files. `grep -r` over `game` reads gigabytes of models and textures and hangs for minutes.
- **When `hidden_run.exe` says that everybody has been told to stop** (code 76), stop as well: commit what you have and report where you are. Do not wait for it to go on and do not go round it.
- Whatever works through a list in the background has to end when you end. Keep such lists short.
- A test that does not pass shows a fault. Find it. Do not widen the limits of the test until it passes; if a limit is really wrong, say so in the report, with the numbers.
- **One thing after the other**: finish a point, test it, commit it, then begin the next. Five finished points are worth more than ten begun ones, and somebody may have to stop you at any time.
- Do not change the numbers that decide how hard the game is (`director.gd`, `difficulty.gd`, `by_heads()`, `together()`), unless the task says so. Report what you measured instead.
- Report at the end: what is done, what was tested and how, what was not, which decisions you made, what the coordinator has to know for the merge, and where the list of wanted sounds is.

## Separate copies made by hand

`tools/dev/worktree.sh <name>` makes `.cache/wt/<name>`: its own branch with its own scripts, shaders, maps, docs and tools. `game/assets`, the imported files and the tools in `.cache` are only linked and belong to everybody.

- Work with paths **inside your copy**. Every script there works on the copy it lies in.
- Commit your own files on your own branch, often, with a plain sentence. Do not push, do not merge, do not switch branches. New `.gd` files get a `.uid` beside them from the import; commit it too.
- Never run `git clean`, `git stash`, `git reset --hard`, `git checkout -- .` or `git worktree remove`, and never delete a folder in there: git and `rm` walk through the links into the real folders.
- New files in `game/assets` are real for everybody at once. Say in your report which ones there are; they are committed from the main folder. Do not change or remove an existing asset somebody else made.
- Others edit the same scripts in their copies, and git has to merge them. So put new things into **new files**, touch the big shared ones (`horde.gd`, `run.gd`, `hud.gd`, `content.gd`, `menu.gd`) in few and small places, and never reformat or reorder what is there.

## The code

- Godot 4.7.2, GDScript with types everywhere: an untyped declaration is an error, also in `for x: Type in …`, in lambdas and their return values, and with `:=` from a Variant. The class reference is in `.cache/godot_docs/doc/classes/*.xml`; read it instead of remembering.
- Comments say why, in plain words, and only where the code does not say it itself. Look at the files around yours and write like them.
- Physics runs at 120 a second with interpolation, gravity is 22, one unit is one metre at the size of the cars. `forward = (−sin yaw, 0, −cos yaw)`.
- Collision layers: 1 world, 2 cars, 4 what takes shots, 8 the solid parts of a boss, 16 boss parts one can drive on.
- A freed object passed to a typed parameter is an error: `x if is_instance_valid(x) else null`. Do not call own functions `_set` or `_get`.
- **The finished game does not contain every file.** Cars, guns, machines and the transmitter only exist as `assets/packed/*.scn` there. Ask with `PartPack.exists(path)` and open with `PartPack.open(path)`, never `ResourceLoader.exists` on one of those.

### Several computers

- The host decides about enemies, waves, money, loot and results. Everybody simulates their own car, and decides themselves what has hit it: `Game.cars.hurt(slot, …)` does nothing for a car that is not `mine`.
- `Net.now()` is the clock they share. Send *what begins and when*, not every step, and let every computer work out the rest from that. An event about an enemy that has just come into the world has to wait about 0.6 s, because the guests get to know it from the 15 pictures a second.
- Somebody can join, leave or hang at any moment. Whoever joins late must see what is going on (`catch_up`, `_late`) and must not be hurt by what is over.
- Slots go from 0 to 7. Test with a guest, not only with the host.

### Speed

- Sixty pictures a second at 1440p on a card much weaker than an RTX 3080 is the aim, and eight cars with two hundred enemies the case that counts. Measure (`tools/dev/prof.gd`), do not guess.
- **Whatever has never been on the screen makes the game stand still** the first time, because the graphics card has to compile it. New materials, particles and shaders have to be shown once behind the loading screen (look for `rehearse` and `game/core/rehearsal.gd`). Every *distinct* shader costs about 30 ms at every start, so reuse what is there (`Surfaces`, `Vfx`, `Outline`).
- No subsurface scattering, lightmaps, VoxelGI, SDFGI or motion vectors. `transparency` above 0 on an instance compiles more; fade in the shader.

## When to test, and what

Starting the game costs about 14 seconds of a processor before a test does anything, and with a dozen copies running at once that became half a minute. On 1 January 2027 the threads spent nearly half of their waiting on starts. So a test is an answer to a question: no question, no test.

1. **While you build**: only the script for the thing in your hands, and only the part you have changed (`--only=…`). Make the changes that belong together first and test once, not after every line.
2. **No `check.sh` before a test.** The test compiles the game as well and says what is wrong. `check.sh` is for before a commit. It finds out by itself whether something new has to be imported, and it is done at once when nothing has changed.
3. **When a point is finished**: your own script once from beginning to end, then commit. Not the tests of others, not the evening, not the network tour, not the frame times, unless your task is about them.
4. **Before a merge**, and only there: `tools/dev/guard.sh --run`. It knows which test watches over which files, runs those whose files have changed, and leaves out what has passed with exactly these files, in whatever copy that was. The coordinator does it; in a thread it is run once at the end, if at all.
5. **Never twice with the same files.** A test that has failed is read, not repeated. `--fixed-fps` with a seed says the same again. If something only happens now and then, write down what is different instead of running it ten times.
6. **Pictures**: one run, one sheet with everything you want to know. Long series for the balance of the game are the coordinator's.
7. **A new test** gets a line near its top that says which files it watches over: `## GUARDS enemies/landlord.gd enemies/landlord_ :: -t 300 [window] [--options]`. Only for tests that judge by themselves (`BAD` in front of every fault) and take less than ten minutes.

Everybody stands in one waiting line, in all copies together: six tests without pictures at once, three with. `hidden_run.exe` does that by itself; the time a test may take begins when it starts, and on a full computer it gets more. A table of several copies does not wait, so make those rare. What everything has cost: `.cache/venv/Scripts/python.exe -X utf8 tools/dev/runs.py [hours]`.

## Trying things out

| | |
|---|---|
| `tools/dev/check.sh` | compiles everything, and makes new classes and files known first if there are any. Has to say `0 bad`. Before a commit, not before a test |
| `tools/dev/guard.sh` | which tests the files as they are now need; `--run` runs them, a name runs only that one |
| `tools/dev/import.sh` | after new files in `game/assets` |
| `tools/dev/run.sh [-t secs] [-r 1600x900] tools/dev/<script>.gd [--by-hand] [--option=…]` | runs the game with a test script; `GODOT_ARGS="--headless"` without pictures, `GODOT_ARGS="--headless --fixed-fps 120"` as fast as it can |
| `App.shot("<path>.jpg")` in a script | a picture. Not in headless runs, there it never comes back |
| `.cache/venv/Scripts/python.exe tools/dev/sheet.py out.jpg <columns> <width> <pictures>` | several pictures on one sheet. **Look at your pictures**, and be hard on them |
| `tools/dev/net_grab.sh`, `net_tour.sh`, `net_party.sh` | several copies of the game at one table |
| `[HOST_SLOW=0.1] [LAG=0.05 CLIMB=0.07 FIGHT=12] tools/dev/net_hush.sh lobby\|change <seconds a picture takes> <for how long> [--quits]` | does anybody lose their chair because a computer or the line is slow? Writes down when every sign of life went out and came in. `net_stall.sh`: the same when one freezes for a while |
| `tools/dev/folk.gd --who=roach --wave=9` (headless) | what the seven of act three do, in numbers: roach, spider, squad, teeth, fly, rat. `folknet.sh`: the same for a guest and for somebody who comes late |
| `GODOT_ARGS="--fixed-fps 60"` `tools/dev/folkshow.gd --who=rat,squad --steps` | pictures of the same seven, each at exactly the moment asked for, however long saving the one before took. `--dark`: with the lamp off |
| `tools/dev/drape.gd` (headless) | lays a spider's web over every car and writes that down. Has to be run again when a car is new or its bodywork has changed |
| `tools/dev/trophies.gd --by-hand --views=main,lobby,near_norm` | the trophies for a won run, as if somebody had won: in the room, close up, free in the hand (`held`). `--won=norm`, `--later`, `--cost`, `--foil=area`; `--full` counts what the graphics card still has to learn |
| `tools/dev/flow.gd --full` | the whole evening with real key presses; needs a window, so no `--headless` |
| `tools/dev/net_board.sh 3 1` | several copies play an evening, leave, come late and come back; every sum on every board is compared |
| `tools/dev/board_counts.gd` | every kind of enemy and every boss gets hit, burnt and cut: is all the health they lose on the scoreboard? Run it after building any new way of hurting somebody |
| `tools/dev/board_shots.gd`, `finale.gd`, `evening.gd --full`, `board_falls.gd --by-hand` | the scoreboard in three window sizes, the end of an evening and every way out of it, and cars that leave the table for a moment |
| `tools/dev/board_paper.gd`, `paper.py` | a drawn screen as a picture without a graphics card, for layouts |

- A test script without `--by-hand` gets cars at once and skips putting them down. In tests that move the car themselves set `Game.driver.car = null`.
- `Game.run.start(2)` starts in act three, although `Content.ACTS_BUILT` is still 2 there.
- A script error in `_ready` of a test script makes the run hang until its time is up: read the log. The root of an error: `tools/dev/check.sh 2>&1 | grep -A2 "Parse Error\|BAD\|SCRIPT ERROR"`.
- Python with numpy, scipy, PIL and numba: `.cache/venv/Scripts/python.exe` (add `-X utf8` when it prints or reads text). Blender 5.2 is installed.

## What "finished" means here

It runs in the game, with somebody else at the table, alone, on every map it belongs to, and after somebody has joined late. It has been looked at in pictures. It has been measured where speed matters. There is a test script for it in `tools/dev` that can be run again. What was not tested is said openly. A placeholder is never called finished, and nothing that was agreed is quietly left out.
