# Best Before 1987

The boss below act one, `game/down/beans1987.gd` on branch `dustin` (`git show dustin:game/down/beans1987.gd`). Thirty years of tinned beans have become one animal: twelve tins in a row, each four metres thick and five long next to a toy car of 2.4 m. It crawls, rolls, climbs the wall of a round concrete chamber 90 m across, lashes, and pulls itself tight around somebody. Only its two ends are open. What one shoots off is thrown at whoever did it. At half of it, it tears in two and there are two of it.

**What it should feel like.** Heavy, hollow, wet. Big thin steel with something thick in it that has been shut in for forty years and ferments. Groaning sheet metal is its voice: it has no throat, so nothing may sound like a mouth, a roar or a monster. Disgusting and threatening first, and only then a little funny. No cartoon, no slide whistles, no splat from a comic.

It is loud down there: several guns, engines, the track `down_boss`. Every warning has to be recognised at once and to stay different from the others.

All in 3D at the place where it happens, for everybody down there.

| ID | When | Length | Variants | What |
|---|---|---|---|---|
| `tins_creak` | 0.25 s into the fight: a tower of twelve tins begins to lean | 0.8 s | 1 | a stack as high as a house, and it is not going to hold. Ends with a breath of nothing |
| `tins_tip` | at 1.0 s the top one goes | 0.5 s | 1 | the scrape of rim over rim when it slips off |
| `tins_topple` | twelve times, 0.27 s apart, each tin on concrete; once more at the very end | 0.7 s | 4 | four tons of full tin: a dull blow with a short ring that the contents swallow at once. They must not become a drum roll |
| `tins_join` | eleven times, 0.11 s apart, from the back to the front, the game raises the pitch a little every time | 0.25 s | 2 | two rims bite into each other, with a squelch |
| `tins_open` | a lid bursts off one of its ends | 0.9 s | 2 | a ring pull as big as a car: the pop of the pressure, sheet metal that tears in a curve, something thick coming after |
| `tins_wakes` | directly after it: it lives | 2.2 s | 1 | all twelve tins groan together, from the back to the front, deep, and the last thing in it is a gurgle. The moment one takes one's foot off the throttle |
| `tins_roll_loop` | always, for each of the two halves; the game sets level (0 to 1.2) and pitch (0.7 to 1.5) by its speed | 4 to 6 s | 1 | heavy tins rolling over concrete, seams knocking past, contents slopping half a turn late |
| `tins_ram` | it is going to run somebody over: this is the warning | 0.9 s | 2 | it pulls itself together like a concertina and then pushes off. Full level within 0.01 s |
| `tins_climb` | it goes up the wall to come down rolling across the whole room: a long warning | 1.4 s | 2 | rims catch on concrete, higher and higher |
| `tins_wind` | its tail is drawn back, 1.25 s before the lash | 1.25 s | 2 | metal under tension, rising, stops dead at the end |
| `tins_coil` | it begins to lay itself around somebody; the ring is pulled tight a few seconds later | 1.5 s | 2 | a slow grinding circle that gets closer. The one sound that says: out of here, upwards |
| `tins_squeeze` | the ring is pulled tight | 0.9 s | 2 | a press. All the sheet metal at once, and what squirts out |
| `tins_hit` | it hits a car | 0.5 s | 3 | full tin on small tin. Hard, short, nasty |
| `tins_off` | a tin has had enough and comes off the row | 0.8 s | 3 | a rim is torn open and lets go: this is what one shoots for, so let it feel good |
| `tins_hiss` | that tin takes off towards somebody; it lands 1.35 s later | 1.3 s | 2 | it turns over in the air, whistling through a crack, and gets louder |
| `tins_burst` | it lands | 1.3 s | 3 | a full tin of four metres bursts: crack, belch, and then it rains beans for a while |
| `tins_spit` | an open end spits at somebody hiding | 0.4 s | 3 | a thick, short, forced out lump |
| `tins_splat` | and that lands | 0.5 s | 3 | heavy and wet, small bits after it |
| `tins_tear` | half of it is gone: it tears in two | 1.8 s | 1 | the biggest moment of the fight. A seam as thick as an arm goes, two halves scream apart, and then there is a second of two things breathing where there was one |
| `tins_last` | the last tin has had enough and hops, one last time | 0.7 s | 1 | a tired, empty jump |
| `tins_swell` | it stands on its end and swells, from 0.75 s to 2.9 s after the last hit | 2.15 s exactly | 1 | sheet metal bulging, popping outwards, faster and faster |
| `tins_whistle_loop` | over that; the game raises level and pitch (0.6 to 1.8) | 3 to 4 s | 1 | steam through a crack, thin and hysterical |
| `tins_finale` | it goes off | 3.0 s | 1 | forty years of pressure in one go. Deep, wide, wet, a ring of metal in it, a long rain of beans, and one small lid that runs out on the floor at the end |

**Distance**: 130 m for `tins_wakes`, `tins_tear`, `tins_finale`, `tins_climb`, `tins_coil`, `tins_open`; 90 m for the rest. **Voices**: two for the loops and for `tins_ram`, four for `tins_topple`, `tins_join`, `tins_burst`, `tins_splat`, two for the rest.

**Done when** everything is registered in `game/audio/sfx.json`, the loops have no audible seam, also at the ends of their pitch, `tins_swell` is exactly 2.15 s and `tins_wind` exactly 1.25 s, warnings are at full level within 0.01 s, and `tools/audio/check.py` has no faults.

Dale already has his lines for this fight (`down_chamber`, `down1_half`, `down_won`, `down_lost`).

## Delivered

All 23 rows delivered in game/assets/audio/sfx as 42 WAVs and two Vorbis loops. The five new Sound takes and the earlier hose, rolling steel and game Foley are cut in tools/audio/sfx_tins.py. Rebuild with `python -I tools/audio/build_sfx.py` followed by the IDs above. Avoid a wildcard that would also rebuild the older tins_fall. The roll is 5 s with the contents trailing each rim by about a quarter second. The 3.5 s whistle uses the steam itself to excite the resonance.

Verified counts, voices, ranges, imports and decoded lengths. At 44.1 kHz the wind is 55,125 samples and the swell 94,815. Ram, climb, wind, coil, hiss and swell peak within 8.90 ms. In a dry run of the opening at the scripted gains, spacings and pitches, the peak was 0.675 or less. At source level with the game's +2 dB the four movement warnings measured 6.0–8.7 dB above a down_boss excerpt at 8 s in the 300 Hz–5 kHz band. The finale reaches −10 LUFS with its +8 dB, like intern_punch. Reserved the tail for the lid at 2.359 s. Fourfold oversampled file peaks below 0.90. Reviewed the cuts and decoded joins at normal and extreme pitches. Largest step 1.92 RMS sample differences, at most 0.66 dB across adjacent 50 ms windows. Full tools/audio/check.py and the final SFX checks passed with zero faults.

No in-game or network mix test. All names are used on dustin. Check the timing in game/down/beans1987.gd. The hiss currently starts on receipt alongside tins_off at the departure point. Schedule it at launch (t0 + 0.4) to cover the 1.35 s flight. Check that the ram warning comes early enough and account for the shorter lash draw late in the fight if the dead stop needs to stay locked to it.
