# Threads: who works on what

State on 2 January 2027, 01:50. The coordinator (the main chat) starts threads without asking, Claude and Codex both with effort `xhigh`, and says in the chat what happens to each of them. Five run at once, the rest wait in order. What comes back is read, merged by the coordinator, and then the thread is archived.

## Where things go

| | branch | what it is |
|---|---|---|
| 0.4.5 | `main` | everything but the Landlord's fight is merged |
| 0.4.5 | `landlord` | a preview: `main` and the fight as far as it is. The tests and the shaders for the release are run here; what passed counts for `main` as well, because `guard.sh` goes by what is in the files |
| 0.5 | `dustin` | collects 0.5. Does not have the music and the fight of `main` yet |

## Threads that are running or waiting

| Part | Branch (`threads/…`) | goes into | state |
|---|---|---|---|
| 0.4.5 The Landlord: the fight | `0-4-5-the-landlord-the-fight` | `main` | last small finds. The only thing 0.4.5 waits for |
| 0.5 Dustin | `0-5-dustin-the-boss-of-act-three` | `dustin` | fight written, `docs/DUSTIN.md`; read once by the coordinator |
| 0.5 Rooms and traps | `0-5-the-rooms-and-traps-below-the-maps-2` | `dustin` | working |
| 0.5 Three bosses below | `0-5-the-three-bosses-below-2` | `dustin` | working |
| 0.5 Three bosses in the air | `0-5-the-three-bosses-up-in-the-air-2` | `dustin` | waits for a place |
| 0.6 Caps, packs and parts (Codex) | `0-6-caps-packs-and-parts-the-arithmetic` | later | waits for a place |

Done and merged: the Landlord's blades, bottle, light and pictures; sound effects and voices for 0.4.5 and 0.5; the music, seven new tracks.

Not a thread: flying enemies, table events, the Till and the light on The Floor. The coordinator did those on `dustin`.

## What comes after them

- Merging `main` into `dustin`: `Boss.sting()` belongs to each boss there and to the class on `main`, `mower.gd` and `rent.gd` have to ask `Game.boss`.
- Merging `dustin` into `main`: the main folder has files of 0.5 lying about that git does not know (`game/assets/down/boss`, `duster*`, `down_*`). They are on `dustin` and have to be moved out of the way first.
- One small Codex thread for sound once the bosses are done: Dustin's eight missing sounds and three groups of lines (`docs/audio/dustin.md` on his branch), and the track `down`, of which small speakers swallow 19 dB. `.cache/work/miss.py <branches>` lists what is asked for and not there.
- Music of the bosses in the air for all three of them, shaders for the collapse, `tools/release/warm.sh` before the build, balance of act three.

What the first threads left behind (1 January, branches `keep/…`) is all merged; their logs are in `.cache/threads/`, and this file's history has the long version.

## Good to know for the next ones

- **Five threads run at once.** The rest wait in the order of the plan, so what the next release needs goes first: this time both Codex threads waited from beginning to end.
- **Stopping a thread does not stop what it has started.** Two queues went on feeding new copies of the game afterwards. `sh tools/dev/stop.sh` in the main folder now ends every test in every copy and starts no new one until `stop.sh go`.
- Four of the five lost time with a recursive search through the assets. Say it in the task: `git grep`, never `grep -r` over `game`.
- The first check in a fresh copy took about four minutes instead of half a one, because it read in the classes again. `adopt.sh` brings them along now.
- Each copy takes about 4.6 GB.
- Small tasks are better than long lists: after 40 minutes nobody was past the second or third of up to ten points.
