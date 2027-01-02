"""Closed base. A strip of bowed tape moves between two different grooves."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score_mix import Score, instrument, take


def main():
    s = Score("act2_c", "No Visitors After Dusk", 126, 4, 84,
              [(0, "intro"), (4, "build"), (12, "drop"), (20, "break"),
               (28, "drop"), (44, "break"), (52, "build"), (60, "drop"), (76, "outro")])
    # The long oscillator tail belongs behind the answering tape. Use the
    # drummer's shorter bass notes to carry the pace when the reel thins out.
    reel = instrument(take(s.name, "reel"), -11., -4., 3., 49, -4.)
    blind = instrument(take(s.name, "blind"), -8.5, -4., 3.2, 35, -5.)
    s.put(0, reel, 0, 20)
    s.put(0, blind, 0, 4, -7, 130)
    s.put(4, blind, 21, 3, -8, 205, pan=.24)
    s.put(8, reel, 0, 4, -5, 151, pan=-.16)
    s.put(12, blind, 12, 8, -3, 145)
    s.put(20, blind, 20, 8)
    s.put(24, reel, 24, 4, -5, 120)
    s.put(28, reel, 28, 16)
    s.put(36, blind, 28, 8, -1, 130)
    s.put(44, reel, 44, 8)
    s.put(52, blind, 4, 8)
    s.put(60, reel, 60, 24)
    s.put(68, blind, 36, 8, -1, 155)
    s.put(76, reel, 22, 6, -6, 136)
    # The splice comes round an eighth note later each time, against a fixed kick.
    for i, bar in enumerate([8, 16, 32, 46, 54, 64, 72, 78]):
        s.put(bar + i / 8, blind, 1, 1.875, -6 if bar == 46 else -2,
              205, fade=.16, pan=(-1) ** i * .55)
    for a, b in [(4, 20), (28, 44), (52, 84)]:
        s.mark(a, b)
    s.gains([(0, 0), (3.8, 1), (4, 0), (19, .8), (20, 0), (27, -2),
             (28, 0), (42, 1), (44, 0), (49, -2), (52, 0), (60, 0),
             (68, .7), (75, 0), (76, 0), (83.9, -1.5)])
    s.shape(0., -.4, .94)
    s.master([-19., -13., -9.3, -24., -9.2, -24., -12.6, -9.1, -13.], __file__, playback_lufs=-16.)


if __name__ == "__main__":
    main()
