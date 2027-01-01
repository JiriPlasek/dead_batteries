# The Moth

The boss high up in act three, `game/high/moth.gd` on branch `dustin`. Act three plays on the floor of Dale's shop at night. The Moth is 47 m from wing to wing next to a toy car of 2.4 m. It has been eating Dale's jumpers since 1994. It sits on the shade of the big lamp, does a round of the room, and when somebody turns the lamp off it comes down to the next light there is: somebody's headlights. Whoever sits on its back steers it with theirs, into something hard.

**What it should feel like.** Soft and enormous. Everything about it is dust, felt and dry skin, so its loudest sounds are air and not metal. What makes one afraid of it is how much air it moves. No screeching monster, no insect from a horror film, no buzzing: a moth does not buzz. In 3D at the place where it happens, for everybody.

| ID | When | Length | Variants | What |
|---|---|---|---|---|
| `moth_loop` | always while it flies, the game sets the level | 5 to 7 s | 1 | big soft wings, one beat about every 0.9 s, a flutter in between, scales rustling. Well below the music |
| `moth_wind_up` | both wings go down slowly and the spots on them light up. **The warning** for the beat 1.05 s later | 1.05 s exactly | 2 | air is drawn in, dry skin tightens, and it stops dead at the end |
| `moth_beat` | both wings come up: whoever sits on them is thrown off, whoever is below is blown away | 1.2 s | 2 | a sail as big as a house filling in one blow. Deep, dry, with a gust after it. Full level within 0.01 s |
| `moth_shake` | one wing shakes, 1.1 s later the dust comes out of it for 3.4 s | 1.1 s | 2 | quick trembling of something papery, from one side, getting quicker |
| `moth_dust_loop` | while the dust falls (new, the trigger follows) | 3 to 5 s | 1 | powder trickling on lacquer and into an air intake |
| `moth_hit` | somebody has steered it into a wall or a table leg: what one works for in this fight | 1.4 s | 3 | a big soft body against wood: a dull blow, a wing that crackles, things falling off the shelf afterwards. Satisfying |
| `moth_dies` | it has had enough, high up, and comes down in 1.4 to 6 s | 2.5 s | 1 | the beat of its wings stumbles, one stays out, and a long breath goes out of it |
| `moth_lands` | it hits the floor (new, the trigger follows; until now `crash_heavy` plays there) | 2.0 s | 1 | a carpet of 47 m is dropped. Mostly dust, and the boards below it |

**Distance**: 260 m for `moth_beat`, `moth_hit`, `moth_dies`, `moth_lands`, 150 m for the rest. **Voices**: one each, two for `moth_hit`.

### Dale

Like his other lines: one file each, not in 3D. He knows this moth and has given up.

- `high3_wakes` (somebody has landed on it, or turned the lamp off): "That's had four of my jumpers, that." / "She's been up there since ninety-four. Rent-free." / "She goes where the light goes. Point it at something hard."
- `high3_half` (it has lost half of its health): "Mind the wings. I've got to sleep under those." / "That's moth balls for you. Well. That's the moth."
- `high3_dead` (it lies there): "That was my best jumper, mostly." / "She never did me any harm. Apart from the jumpers." / "Well. That'll want hoovering. Not by him."
- `high3_gone` (the wave is over and it has gone back to its lamp): "Back to the lamp. Same as me." / "She's gone to lie down. She's old."

**Done when** registered in `game/audio/sfx.json`, `voice.json` and `dale_lines.json`, `moth_wind_up` is exactly 1.05 s, no audible seam in the loops, every line understood at the first hearing, `tools/audio/check.py` without faults.

## Delivered

Nothing yet.
