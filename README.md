# Dead Batteries

*Six grown adults. One enormous table. No insurance.*

An online co-op roguelike for 1 to 8 players. You are a burnt-out adult in the back room of a model shop, driving an armed RC car across a hobby table that has started fighting back.

**Play it:** download the zip from the newest [release](../../releases), unpack it, start `DeadBatteries.exe`. Windows 10 or 11, 64 bit, a graphics card that can do Vulkan.

| Read | For |
|---|---|
| [CHANGELOG.md](CHANGELOG.md) | what each release added |
| [docs/ROADMAP.md](docs/ROADMAP.md) | what is done, what comes next, known problems, what nobody has tested |
| [docs/DESIGN.md](docs/DESIGN.md) | what the game is, and the decisions behind it |
| [CREDITS.md](CREDITS.md) | everything in here that somebody else made |

## Working on it

Godot 4.7.2 (standard version, no C#). Open `game/project.godot`; the first import takes a few minutes. All code is typed GDScript.

```
game/            the Godot project
  core/          settings, keys, save file, content tables (guns, items, cars, enemies)
  car/           driving, camera, bots, car effects
  arena/ maps/   the table: cars, terrain, props, sky
  enemies/       the horde: thinking on the host, drawing everywhere
  weapons/       guns, shots, item effects
  run/           waves, money, loot, builds
  room/          the back room: people, putting the car down, cameras, lights
  fight/         the fist fight: blows, bones, bots, blood, x-rays
  net/           lobby, join codes, clock
  ui/ audio/ vfx/
tools/           scripts that make the assets, the maps and the releases
  dev/           test games: see below
docs/            design, roadmap, sources of third-party work
```

The scripts in `tools/dev/` run the real game on a hidden desktop, without sound, and leave pictures in `shots/`:

| Command | What it does |
|---|---|
| `tools/dev/check.sh` | compiles every script |
| `tools/dev/run.sh tools/dev/flow.gd --full` | plays from the title through a run and back, with real key presses |
| `tools/dev/net_party.sh 50 2 8` | eight copies on one machine: a full online table with a late joiner and a leaver |
| `tools/dev/run.sh tools/dev/play.gd --bots=5 --wave=3` | a fight with bots, one picture every few seconds; `--act=1` for the second act |
| `GODOT_ARGS="--headless --fixed-fps 120" tools/dev/run.sh tools/dev/act.gd --people=4 --acts=2` | bots play two whole acts as fast as the computer can: who dies of what |
| `tools/dev/run.sh tools/dev/firsts.gd --full` | does everything there is once and lists what made the picture stand still |
| `tools/release/warm.sh` | collects the shaders the game needs, for the build to take along |
| `tools/release/build.sh` | exports, tries out and zips a release |
