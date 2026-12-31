# Dustin's adaptive score — handoff for the main agent

The player chose **Lockjaw** for its weight and **Hunger** for its speed. Keep that combination. The goal is to make the player want to headbang while still being able to read an attack. Listen to the full 2:38 mix in `shots/audio/lockjaw_full.mp3` or open `shots/audio/lockjaw_live.html` in Edge or Chrome. Press Play and hit Dustin four times, then three more times to hear both transitions. The shareable package is `shots/audio/Lockjaw-Demo.zip`.

## What exists

| Phase | Starts at | Tempo | Game stream | First drop and loop start |
|---|---|---|---|---|
| 1 · Lockjaw | Fight start | 172 BPM | `game/assets/audio/music/dustin_1.ogg` | Bar 7, 8.372 s |
| 2 · Redline | HP ≤ 2/3 | 184 BPM | `game/assets/audio/music/dustin_2.ogg` | Bar 5, 5.217 s |
| 3 · Hunger | HP ≤ 1/3 | 198 BPM | `game/assets/audio/music/dustin_3.ogg` | Bar 9, 9.697 s |

These are three independently arranged, looping stereo tracks. Each intro plays once. The full mix plays each phase once in sequence. Actual fight duration depends on damage. The old **Locked Rotor** track remains in the `boss3` slot as a fallback if the phase metadata is missing.

## How to connect combat

Read `docs/DESIGN.md` under Dustin, then inspect `game/audio/dustin_score.gd`, `game/run/run.gd`, `game/audio/sfx.gd` and `game/audio/music.json`. The music hooks already exist. At handoff, `game/core/content.gd` still has `ACTS_BUILT := 2` and `game/enemies/boss.gd` does not instantiate Dustin. The combat below is proposed work.

- Use `Game.run.dustin` while it exists. Read `.phase`, `.bpm` and `.beat(Net.now())` for the current difficulty and pulse. The host checks `Game.boss.share()` and announces the first bar boundary at least 150 ms away. Use the committed phase for attack changes. A big hit can skip a phase. Healing never reverses one.
- `Net.now()` is the shared clock, including when audio is muted. The host owns damage. Clients can drive LEDs, speaker motion and knife animation locally. The late-join snapshot contains the current phase, start time, pending phase and switch time.
- `beat()` is fractional, zero-based and wraps to the loop start. Use `floori(beat)` for the kick string and `1 + floori(beat / 4.0)` for the one-based section bars. The active section is the last entry whose start bar has been reached. An `x` marks a kick on that beat. Decorative rolls do not each trigger a hit. Handle loop wrap, skipped frames and phase changes explicitly. A late join or seek should never replay previous damage.
- Suggested choreography: use builds to telegraph charges, drops to launch attacks and breaks to expose the battery. Pulse the speaker on every marked kick, but choose a dodgeable subset for shockwaves. At 198 BPM a beat is only 303 ms. Increase pattern density across phases and keep a visible warning for muted play. Test with actual jump and recovery times.

## How the music was made

Early procedural tracks sounded too festive or too mechanically repetitive to the player. The successful workflow was to generate original instrumental performances with **Sound**, audition them, then use Python to edit and align them. Lockjaw and Hunger were separate takes. Redline used Sound's continuation of Lockjaw, retaining its guitar and introducing low strings before Hunger. The builder reuses short guitar and drum passages across transitions, aligns downbeats, adds stereo room reflections, shapes kick attacks, levels the breaks and masters the loops.

Reusable creative brief for future takes

> Original instrumental rawstyle and industrial hard techno. Keep a steady four-on-the-floor kick with a blunt chest hit, gritty midrange and a long saturated low tail. Trade a palm-muted low guitar riff against a snarling bass. Let the hats swing, use snare flams, string scrapes, ghost hits and different fills at phrase endings. Leave a breath before the drop. Build dread through a descending low cello figure and dissonant brass. In the final phase push into Frenchcore with pumping reverse bass and gabber kicks. Keep the attack clear in mono. No vocals, bells, music box, festive choir, bright arpeggios or euphoric major-key leads.

## Rebuild and verification

The game uses the Ogg files, their Godot import sidecars and `game/audio/music.json`. Keep those together with the scripts and UID. Several files were untracked at handoff. Preserve unrelated work in the shared files.

The source takes are local and **ignored by Git**. Back up these WAVs before cleaning caches. A fresh checkout of the runtime files alone cannot regenerate the masters.

- `.cache/audio_work/dustin_demos/jaw/jaw.wav`
- `.cache/audio_work/dustin_demos/mid/mid.wav`
- `.cache/audio_work/dustin_demos/hunger/hunger.wav`

With the audio venv and FFmpeg on PATH, run from the repository root in PowerShell only when rebuilding is intended.

```powershell
.cache/venv/Scripts/python.exe -I tools/audio/build_lockjaw.py
.cache/venv/Scripts/python.exe -I tools/audio/make_credits.py
.cache/venv/Scripts/python.exe -I tools/audio/check.py music
```

Inspect the printed fault count. The builder rewrites the three streams, metadata and full WAV/MP3. The standalone HTML embeds copies of the Ogg files and metadata. Refresh those and repackage the ZIP separately after audio edits. The local HTML template is `.cache/jawcheck/player.html`. The previews and isolated tests under `shots/` and `.cache/` are also ignored by Git.

All three tracks passed the project's timing, loop, loudness and peak checks. The local Godot harness `.cache/jaw_test/run.ps1` verified playback, looping, pause, thresholds, delayed changes and late joins with a simulated clock. Edge played the extracted ZIP with web requests blocked. The project compile check reported 156 files and zero bad scripts or scenes, with shutdown warnings involving `game/room/noises.gd` and 3D nodes. **Still unverified**: a playable Dustin encounter, real multiplayer timing, and how the combat mix feels with weapons and voice lines.
