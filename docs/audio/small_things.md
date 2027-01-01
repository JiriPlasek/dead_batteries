# Single sounds that are missing here and there

Each of these has a place in the game already, or gets one in the release named. In 3D unless it says otherwise.

| ID | For | When | Length | Variants | What |
|---|---|---|---|---|---|
| `heal_chime` | 0.4.5 | Mr Drippy, the ice cream van, heals everybody within 18 m, every 3 s. A ring of soft light runs out from it at that moment | 1.2 s | 3 | three or four notes of an **original** worn out ice cream van chime, a bit flat, batteries low, and under it something warm that says: that did you good. It is heard for ten minutes on end, so quiet, short and never annoying. No tune anybody knows. 40 m |
| `petrol_sip` | 0.4.5 | Other People's Petrol: nitro fills up from somebody who has been run over | 0.5 s | 3 | a greedy gulp through a hose and a small burp of the tank. 30 m |
| `roof_over` | 0.4.5 | a car that lay on its roof rolls back on its wheels | 0.5 s | 3 | tin body scrapes round, then four wheels at once. 40 m |
| `acid_line` | 0.4.5 | a small alien spits a line of acid across the way, 0.6 s before it burns there | 0.7 s | 3 | a wet sweep from left to right, then it starts to eat into the ground. A warning: full level at once. 70 m |
| `saucer_lock` | 0.4.5 | a small flying saucer has somebody in its light and keeps up with them | 0.6 s | 2 | a relay, and a light that is suddenly very interested. Must not sound like the Landlord. 70 m |
| `whoosh_flip` | 0.5 | somebody throws off everything that hangs on their car by turning over in the air | 0.5 s | 3 | a car turns over quickly, small bodies let go. 40 m |
| `table_jolt` | 0.5 | the change into act three: one of the two wires that hold the big table snaps, and the corner drops a hand's breadth. Seen from inside the room, real size | 1.6 s | 1 | a table of four metres with a whole landscape on it lurches: old wood, everything on it jumps once, small things roll. Not in 3D is fine |
| `fan_loop` | 0.5 | act three: a desk fan as high as a house stands on the floor and blows cars into the air | 5 to 8 s | 1 | an old fan from the seventies, big as seen from a toy car: motor hum, blades, a bearing that ticks once per turn. 110 m, well below the music |

**Done when** registered in `game/audio/sfx.json`, loops without an audible seam, `tools/audio/check.py` without faults.

## Delivered

### 0.4.5

Delivered the five rows above as 14 mono WAVs in game/assets/audio/sfx, registered in game/audio/sfx.json. Rebuild with `python -I tools/audio/build_sfx.py heal_chime petrol_sip roof_over acid_line saucer_lock`. The two Sound takes in tools/audio/van.wav and tools/audio/hose.wav supply individual drooping tines, suction and spray. The scrape gives way to all four tyres within 9 ms of each other. The saucer closes a small switch and focuses its ballast noise.

Checked the edits, counts, radii, fixed pitch and sample lengths. Peak times were 4.67–5.65 ms for acid_line and 1.43–2.77 ms for saucer_lock. Fourfold oversampling gave a maximum of 0.808. The 200 ms mix levels in table order are −26, −22, −20, −16 and −18 LUFS. The chime sits just above coin_pickup (−27), the roof matches flip and the spit is 2.5 dB above alien_shot. Full tools/audio/check.py passed with zero faults.

No in-game, network or long repetition test. At review time the five names were absent from the game code on dustin. Use one acid_line per line before damage. Pitch and texture sweep past in mono, so literal left-to-right travel needs the emitter to move. Confirm the petrol trigger too, as the siphon in habits.gd currently restores health.
