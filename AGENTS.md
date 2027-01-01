# Dead Batteries: rules for every agent

Read [docs/WORKING.md](docs/WORKING.md) before you start anything. It says what must never happen on this computer, how the game and its tests are run, and what "finished" means. The owner plays and works on this machine: no windows, no focus, no sound.

If you work in a copy of the repository of your own (a thread), run `sh tools/dev/adopt.sh <branches you were told>` in it first.

No attribution to an AI anywhere: not in commits, not in files. The owner is the sole author.

# Audio

All music, sound effects, ambience and voices are made by **Codex threads** that the coordinator gives a brief to. Nobody else generates, sources, synthesizes, edits, mixes or replaces a sound.

- **Whoever builds a part of the game** uses the cue IDs they need right away (`Sfx.at("my_cue", …)`; one that does not exist yet is silent) and writes what each should be into `docs/audio/<feature>.md`: ID, when and where it plays, how long, loop or not, what it should feel like, exact words for voice lines. Look first whether the cue exists: `game/audio/sfx.json`, `dale_lines.json`, `voice.json`. Say in your report that the file is there.
- **Whoever makes the sound** owns `tools/audio`, `game/audio/*.json`, `game/assets/audio`, `docs/credits_audio.md` and its entries in `CREDITS.md`, and writes what was delivered and how it was checked below the brief. Triggers and game logic belong to whoever builds that part.
- `docs/AUDIO_TODO.md` is the old queue. Everything in it is done. It stays as a record of what was asked for and delivered; nothing new goes in, and its watcher is not used any more.
- Dustin's score: [docs/DUSTIN_MUSIC.md](docs/DUSTIN_MUSIC.md). Never delete the source takes in `.cache/audio_work/dustin_demos` of the main folder.
