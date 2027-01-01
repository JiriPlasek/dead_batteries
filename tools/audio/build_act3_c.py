"""On the shop floor. The big drum leaves holes for a much smaller kit."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score_mix import Score, take


def main():
    s = Score("act3_c", "Under the Kickboard", 170, 6, 110,
              [(0, "intro"), (6, "build"), (22, "drop"), (38, "break"),
               (46, "build"), (54, "drop"), (62, "break"), (70, "build"),
               (78, "drop"), (94, "drop"), (102, "outro")])
    lino = take(s.name, "lino", -.002)
    aisle = take(s.name, "aisle")
    s.put(0, lino, 0, 38)
    s.put(2, aisle, 2, 4, 4, 100)
    s.put(10, aisle, 6, 12, 1, 150)
    s.put(30, aisle, 18, 4, 2, 130)
    s.put(38, aisle, 22, 8)
    s.put(38, lino, 38, 4, -5, 95)
    s.put(46, aisle, 30, 8)
    s.put(54, lino, 54, 56)
    s.put(54, aisle, 38, 8, 2, 105)
    s.put(64, aisle, 0, 6, 2, 90)
    # Bring the small kit forward in two bursts, keeping the cello in the middle.
    s.put(70, aisle, 46, 8, 6, 130, pan=-.16)
    s.put(86, aisle, 50, 8, 4, 140, pan=.16)
    s.put(94, aisle, 8, 8, 2, 145)
    s.put(104, lino, 0, 6, -3, 83)
    for a, b in [(6, 38), (54, 62), (70, 110)]:
        s.mark(a, b)
        # Each time the big kick returns it takes more of the last bar.
        for j in range(a + 3, b, 4):
            if j in (101, 109):
                continue
            hits = 1 if j in (9, 13, 17, 25, 33) else 3 if j in (85, 93) else 2
            s.hits[j * 4 + hits:j * 4 + 4] = "-"
    s.mark(46, 54, "x---")
    s.gains([(0, 0), (5.9, 1), (6, 0), (18, 1), (22, 0), (38, 0), (42, -1.5),
             (46, 0), (53, 1), (54, 0), (62, 0), (69, 2), (70, 0), (78, 1),
             (86, 0), (94, .7), (102, 0), (109.9, -1)])
    s.shape(.6, -2.4, 1.15, 1.3)
    s.master([-17., -12., -9.4, -21., -13., -9.3, -20.5, -12., -9.2, -9.2, -12.],
             __file__, background=True)


if __name__ == "__main__":
    main()
