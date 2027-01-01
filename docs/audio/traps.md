# The press, trip wires and rising water

From game/down/press_plate.gd, game/down/trip_wire.gd and game/down/rising.gd on dustin at a4810f0d. All five sounds are spatial, at most four voices per ID, with fixed pitch.

| ID | When and where | Length | Variants | Range | Character |
|---|---|---|---|---|---|
| `press_hiss` | On the red light, 4 m above the floor under the loud plate of each row. One plate speaks for three every 2.6 s. | 0.4 s once | 2 | 45 m | A hydraulic valve dumps pressure. Immediate, distinct from the impact. |
| `press_slam` | At floor contact, 0.12 s after the hiss ends, 1 m above the floor. +2 dB. | 0.5 s once | 3 | 90 m | Eight tons of plate on concrete with a short steel ring. |
| `down_wire_snap` | A car or enemy catches a high or low wire. At the middle of the thread, +2 dB. | 0.35 s once | 2 | 45 m | A taut metallic ping and click. This is the entire fuse. |
| `wire_blast` | When the fuse expires, midway between the two charges. +4 dB. | 0.9 s once | 2 | 90 m | A hard detonation echoing down a concrete corridor. |
| `flood_loop` | Follows the top of the water in Long Drop. Audible above 0.02 m depth. A 6 s rise, 8 s at full height by default, then 3.5 s down. | 6 s loop | 1 | 45 m | Dirty water pushing up out of the pipes, a steady threat. |

## Dale

The existing hall announcements in game/down/way_down.gd are nonspatial. Each line plays once, two alternatives per room.

- `down_the_press` (3.364 / 3.910 s) — "It's got a rhythm. Learn it quickly." / "That used to do car doors. Flat ones."
- `down_mind_the_wire` (3.074 / 5.007 s) — "See the wire. Be somewhere else." / "Some you jump. Some you don't. That's the whole exam."
- `down_long_drop` (4.797 / 3.773 s) — "There's a road round the outside. Or there's the middle." / "Something's coming up. Be gone by then."

## Delivered

All five direct calls already have entries in game/audio/sfx.json from AUD-0048, with nine WAVs and one Ogg plus their imports. The recipes in tools/audio/sfx_down.py and credits for tools/audio/down_water.wav already cover them. The six lines match game/audio/dale_lines.json and game/audio/voice.json. No sound or trigger changed. Keep `wire_snap` separate for the supporting cable.

Checked decoded lengths, counts, pitch, ranges, levels and imports. In table order the mix measures −17, −17, −16, −15 and −25.2 LUFS before the gains above. The warning peaks arrive by 3.34 ms for the press and 3.88 ms for the wire. Maximum fourfold oversampled peak below 0.68. Reviewed the flood join at 0.5×, 1× and 1.5×, at most 0.48 RMS sample differences and 0.25 dB between adjacent 50 ms windows. Added duration, attack and seam checks to tools/audio/check.py. The full check passed with zero faults.

No in-game or network listening test. A remote wire may have less than 0.35 s left when the warning arrives because the blast uses the shared clock.
