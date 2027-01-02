"""The airborne fight. The game counts the two dotted quarters in 6/8."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score_mix import Score, band, take


def main():
    s = Score("high_boss", "The Slack in the Sky", 140, 8, 112,
              [(0, "intro"), (8, "drop"), (24, "build"), (40, "break"),
               (48, "drop"), (64, "build"), (72, "break"), (80, "drop"),
               (104, "build")], meter=2)
    tilt = take(s.name, "tilt")
    line = take(s.name, "line")
    # Keep the second band's straight kick underneath the rolling kit.
    # Roll away the bass when the bows come forward.
    pulse = band(line, 88, "lowpass", 4)
    s.put(0, tilt, 0, 24)
    s.put(0, tilt, 40, 2, -2, fade=.25)
    s.put(0, pulse, 8, 1, -8, fade=.18)
    s.put(8, pulse, 8, 16, -4.5)
    s.put(24, line, 24, 16)
    s.put(24, tilt, 24, 8, -8, 360, pan=-.25)
    s.put(40, tilt, 40, 8)
    s.put(48, line, 48, 16)
    s.put(56, tilt, 56, 8, -6, 250, pan=.25)
    s.put(64, tilt, 64, 48)
    s.put(72, line, 64, 8, -10, 100)
    s.put(80, pulse, 88, 24, -4)
    s.put(104, line, 16, 8, -6, 95)
    s.mark(8, 40, "xx")
    s.mark(48, 64, "xx")
    s.mark(64, 72, "x-")
    s.mark(80, 104, "xx")
    s.mark(104, 112, "x-")
    s.gains([(0, -2), (7.5, 1), (8, 0), (23, 1), (24, 0), (31, 0), (39, 2),
             (40, 0), (46, -1), (48, 0), (64, 0), (72, .5), (74, -2),
             (79, 1), (80, 0), (96, 1), (104, 0), (111.95, 1)])
    s.shape(1.6, -3.4, 1.24, -.8)
    s.master([-17., -9.4, -11.2, -20.5, -9.4, -11., -20., -9.0, -11.7], __file__)


if __name__ == "__main__":
    main()
