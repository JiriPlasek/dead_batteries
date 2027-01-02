# Original music

Most of what one hears today is borrowed: good tracks under free licences that other people wrote for something else. What is ours already, and liked: Dustin's three-part score *Lockjaw* ([DUSTIN_MUSIC.md](../DUSTIN_MUSIC.md)), and `down` and `down_boss` for the way under the map. The rest should follow, one piece at a time, in the order of this page. Nothing borrowed is removed before something better of our own has been heard in its place.

**What this game sounds like.** Grown-up, dirty, heavy, with a straight face. A model railway man's back room at night, and a war on his table. Not orchestral trailer music, not chiptune, not cheerful. The owner likes hard, dark, physical electronic music and wants bosses to be **heavy and frightening, with a lot of bass**. The first versions of Dustin's music were sent back three times: too festive, too simple, too mechanical. What was accepted in the end had real performances in it: guitar with dirt on it, drums with fills that are never the same twice, tension in low strings, a breath before the drop. Work like that again. How it was done stands at the end of DUSTIN_MUSIC.md.

**Rules.** Original, and nobody's sound copied: no melody, sample, voice or title of an existing piece. No words. Made so that engine, guns and warnings stay readable over it: leave room between 1 and 4 kHz, no siren, beep, horn or explosion in the music that could be taken for the game. Loops without an audible seam, each with an intro that plays once. Loudness like the other tracks of its kind (`tools/audio/check.py music`). Files in `game/assets/audio/music`, data in `game/audio/music.json` with `bpm`, `loop_start`, `loop_end`, `first_beat`, `beats_per_bar` and `sections` like Dustin's, credits as own work. Takes one would need to build it again stay in `.cache/audio_work/<name>/` and are named in the report.

For every finished piece also an mp3 as one would play it to somebody, `shots/audio/<name>.mp3`: intro, one loop, and for two parts the change between them. The owner listens to these.

## 1. The Landlord (`landlord_1`, `landlord_2`), for 0.4.5: first

The boss of act two, over a run-down Area 51 at night. A flying saucer 46 m across with old blocks of flats on its back. He owns everything here and speaks like a letter from a property company: polite, flat, final. The fight takes 2.5 to 3.5 minutes and is described in [LANDLORD.md](../LANDLORD.md).

**`landlord_1`, in the air.** He hangs there like a thundercloud. Few things happen at a time and each of them is enormous: gas bottles that come down on somebody, and a light that looks for one player until he shoots. So: slow, crushing, patient. Doom and industrial, somewhere between 70 and 90 BPM, or twice that felt at half speed. A bass one feels in the table. Boilers, pipes, stairwells and transformers as percussion, out-of-tune brass or low strings that lean on one like a deadline. Long enough stretches with very little in them: when his eye opens, everything else should be able to hold its breath. What frightens is that he is in no hurry.

**`landlord_2`, grounds maintenance.** He falls out of the sky, stands up on his belly, folds out six blades and becomes a spinning top as big as a stadium that runs round the arena at forty metres a second. The same theme, broken loose: fast, mechanical, brutal, 165 to 185 BPM, and if `landlord_1` runs at half of that, the change can happen on any bar. Blades that chop through the mix at the pulse of the music, riffs in circles that never quite land, a bass that swings round. When he gets dizzy and falls over the fight has 6.5 s of air; a short section every 16 to 20 s that lets go for two bars suits that even when it does not hit it exactly.

Its intro accompanies the fall and the spinning up: about 6 to 8 s from the moment he drops until the blades run, the first beat of the loop is where he sets off.

The game changes from one to the other on the next bar. Both must also work alone.

## 2. Big Earl (`boss1_c`), for 0.5

The boss of act one: a cowboy figure as high as a tower block, made of moulded plastic with paint coming off, in a model desert at noon. Slow steps, a revolver, a rope, a boot. 110 to 130 BPM. A western that has gone bad: baritone guitar through a broken amplifier, a stomp one can see coming, chains and anvils, a low male hum without words at most, and then the full weight of a metal band. Menacing, not merry: no whistling tune, no banjo joke.

As soon as it is registered as `boss1_c` the game plays it in turn with the two that are there.

## 3. Up in the air (`high_boss`), for 0.5

One piece for all three bosses that fly: a paper aeroplane of 1974 on a fishing line over the desert, a silver weather balloon over the base, a moth of 47 m in a dark shop. One lands on them and fights on their back, high above everything, and everybody can fall. Dizzy, wide, dangerous, with wind in it. 120 to 145 BPM, driving, in a metre that leans (6/8 or 7/8 is welcome as long as one can drive to it). Less weight than the others, more height.

## 4. The acts (`act1_c`, `act2_c`, `act3_c`), for 0.5 and after

Ten minutes each, behind everything else. Two to three minutes before they repeat, built in layers that come and go, so that nobody gets tired of them by the third run in an evening.

- `act1_c`, desert at noon: dust, twang, a dirty groove, 125 to 140 BPM. Rises from amusing to worrying.
- `act2_c`, a closed base at night: cold, analogue, paranoid, 120 to 130 BPM. Tape loops, a pulse that is always a bit too close.
- `act3_c`, the lino of a shop at night from two centimetres above it: claustrophobic, industrial, 170 BPM or half of it. Related to *Lockjaw*, because that is where it leads.

## Delivered

**landlord_1 · Rent in Arrears · Right of Entry** — 84 BPM. Four bars of bowed bass, then a 32-bar loop. The weight shifts from a half-time drum to a full stomp, with four bars of air after the first eight and two shorter gaps. Build with `tools/audio/build_landlord.py landlord_1` from `.cache/audio_work/landlord_1/{rent,deed}.wav`. The decoded loop returns at 11.428571 s. Drops measured −9.6 LUFS, breaks −20.7, peak −1.19 dBTP. The +0.15 dB trim keeps it at −10.44 LUFS. The bow and stomp carry the phrase above 200 Hz. The last two bars give way to the opening hit. Preview in `shots/audio/landlord_1.mp3`.

**landlord_2 · Rent in Arrears · Six Blades Included** — 168 BPM. Five bars to fall and spin up (7.142857 s), then four rounds of twelve bars running and two bars clear. Each round lasts 20 s, independent of collisions. Build with `tools/audio/build_landlord.py landlord_2` after part one. The two continuations are `.cache/audio_work/landlord_2/rotor.wav` from rent and `.cache/audio_work/landlord_2/shear.wav` from deed. The intro also uses deed. Drops −9.3 LUFS, breaks −19.6, peak −1.51 dBTP. The builder checks every bar change with the 30 ms fade and renders the last in `shots/audio/landlord.mp3` at 102.857 s. Standalone in `shots/audio/landlord_2.mp3`. Start part two at zero on the next bar. Both parts still need the encounter hook and a combat mix test.

**boss1_c · Boot Hill by the Ounce** — 120 BPM. Four bars of lone baritone, then 44 bars from the first footfall through a chain backbeat, two breaks and the full band. `tools/audio/build_boss1_c.py` cuts `.cache/audio_work/boss1_c/heel.wav` against `.cache/audio_work/boss1_c/spur.wav`, carrying the latter’s deep bass under the live drums. Decoded drops −9.7 LUFS, breaks −20.1, peak −1.13 dBTP. The loop starts at 8 s and the kick drift measured −0.22 ms. `shots/audio/boss1_c.mp3` includes the return. In the existing boss1 pool.

**high_boss · The Slack in the Sky** — 6/8, two dotted quarters per bar at 140 BPM. Eight bars up, then 104 bars with two eight-bar suspensions. `tools/audio/build_high_boss.py` sets the rolling kit in `.cache/audio_work/high_boss/tilt.wav` against the pulse in `.cache/audio_work/high_boss/line.wav`. The decoded loop starts at 6.857143 s, with 1 ms local beat deviation at the join. Drops −9.7 LUFS, breaks −19.9, peak −1.15 dBTP. `shots/audio/high_boss.mp3` includes the loop return. Call this ID for all three fights in the air.

**act1_c · Two Inches of High Noon** — 126 BPM. Four bars of muted strings into an 80-bar loop (152.381 s). The slide gets rougher over two dub breaks and a change of kit. `tools/audio/build_act1_c.py` uses `.cache/audio_work/act1_c/dust.wav` and `.cache/audio_work/act1_c/scrub.wav`. The sustained bass dips before three alternating kicks from the count-in. Decoded attack drift 0.76 ms, peak −1.02 dBTP. Keep the −4.85 dB playback trim to sit at −16 LUFS like the other acts. Preview in `shots/audio/act1_c.mp3`.

**act2_c · No Visitors After Dusk** — 126 BPM. Four bars in, 80 bars around. A strip of bowed tape moves an eighth later at each appearance while the kick stays put. `tools/audio/build_act2_c.py` cuts `.cache/audio_work/act2_c/reel.wav` with `.cache/audio_work/act2_c/blind.wav`. The decoded loop starts at 7.619048 s. Measured kick body drift 0.28 ms, peak −1.16 dBTP. The −5.43 dB trim brings it to −16 LUFS. Preview in `shots/audio/act2_c.mp3`.

**act3_c · Under the Kickboard** — 170 BPM. Six bars of bowed bass and muted guitar, then 104 bars with the drum kit taking over from the straight kick and handing it back. `tools/audio/build_act3_c.py` uses `.cache/audio_work/act3_c/lino.wav` and `.cache/audio_work/act3_c/aisle.wav`. The decoded loop starts at 8.47059 s, attack drift 0.15 ms, peak −1.15 dBTP. The −4.93 dB trim brings it to −16 LUFS. Preview in `shots/audio/act3_c.mp3`.

The four revised mixes use the same stereo takes. The builders balance the parts before assembly, with parallel saturation on the upper bass and strings. `tools/audio/check.py music` prints stereo band shares for each loop and the estimated change in K-weighted level with everything below 200 Hz removed. A loss above 9.5 dB flags a new original score for review. The loudness, peak and timing tests still apply separately.

Decoded loop measurements in dB, before and after the balance changes. HP200 is the change in level when the low end is removed.

| Track | Mix | 0–60 | 60–120 | 120–250 | 250–500 | 500–1k | 1–2k | 2–4k | 4–8k | HP200 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| act1_c | Before | −3.0 | −3.6 | −13.2 | −20.6 | −26.9 | −26.7 | −28.6 | −30.3 | −15.0 |
| act1_c | After | −4.9 | −4.9 | −7.9 | −9.3 | −15.0 | −15.6 | −19.8 | −22.7 | −5.2 |
| act2_c | Before | −1.2 | −8.2 | −12.0 | −17.0 | −20.9 | −24.6 | −32.9 | −29.1 | −11.1 |
| act2_c | After | −2.3 | −8.5 | −8.5 | −11.3 | −14.4 | −17.6 | −28.0 | −26.6 | −5.9 |
| act3_c | Before | −1.9 | −5.2 | −13.3 | −23.1 | −26.4 | −29.2 | −29.1 | −29.6 | −16.1 |
| act3_c | After | −4.0 | −6.8 | −6.6 | −9.5 | −14.5 | −18.2 | −20.5 | −23.5 | −5.7 |
| landlord_1 | Before | −4.1 | −3.5 | −9.1 | −15.0 | −23.8 | −29.5 | −31.7 | −34.2 | −11.6 |
| landlord_1 | After | −4.5 | −4.1 | −7.7 | −11.9 | −19.4 | −23.8 | −27.4 | −31.5 | −8.5 |

Rebuild from the repository root with the audio venv, `-I` and the builder path. Run `tools/audio/make_credits.py --music-only`, `sh tools/dev/import.sh` and `tools/audio/check.py music` afterwards. Each standalone preview plays through the return and fades over two more bars. Back up the seven take folders before removing the worktree. The MP3s and source takes stay outside Git. These checks cover the files and a simulated phase switch. In-game combat, multiplayer and late joins still need testing.
