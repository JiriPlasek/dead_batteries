"""Big Earl. Two bands play the same slow walk at 120."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score_mix import Score, band, take


def main():
    s = Score("boss1_c", "Boot Hill by the Ounce", 120, 4, 48,
              [(0, "intro"), (4, "build"), (12, "drop"), (20, "break"),
               (24, "drop"), (32, "break"), (36, "drop"), (44, "drop")])
    heel = take(s.name, "heel")
    spur = take(s.name, "spur", .001)
    # The two walks have different subdivisions. Carry only the deep bass
    # across the first handover so the swinging chain still has room.
    sub = band(spur, 61, "lowpass", 4)
    s.put(0, heel, 0, 12)
    s.put(4, sub, 4, 8, -4)
    s.put(8, spur, 8, 4, -10, 300, pan=.32)
    s.put(12, spur, 12, 12)
    s.put(16, heel, 16, 4, -4, 115, pan=-.25)
    s.put(24, heel, 24, 12)
    s.put(24, sub, 24, 8, -2)
    s.put(36, spur, 36, 8)
    s.put(40, heel, 36, 4, -4, 120, pan=.25)
    s.put(44, heel, 40, 4)
    s.put(44, sub, 44, 4, -1.5)
    s.mark(4, 20, "x-x-")
    s.mark(24, 32, "x-x-")
    s.mark(36, 48, "x-x-")
    s.gains([(0, 0), (4, -1), (12, 1), (19, 1), (20, 0),
             (23.8, -3), (24, 0), (32, 0), (35.7, 2), (36, 0), (47.92, .6)])
    s.shape(2.2, -2.7, 1.07)
    s.master([-17, -12, -9.4, -20.5, -9.3, -19.8, -9., -9.1], __file__)


if __name__ == "__main__":
    main()
