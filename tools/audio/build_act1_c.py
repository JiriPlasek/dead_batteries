"""Desert. Let the same muted figure turn sour as the drums get closer."""
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score_mix import Score, band, instrument, ramp, take


def main():
    s = Score("act1_c", "Two Inches of High Noon", 126, 4, 84,
              [(0, "intro"), (4, "build"), (20, "drop"), (28, "break"),
               (36, "drop"), (52, "break"), (60, "drop"), (76, "build")])
    dust = instrument(take(s.name, "dust"), -13.5, -6, .7, 32, -4)
    raw = take(s.name, "scrub")
    scrub = instrument(raw, -10., -4., 1.5, 28, -3)
    s.put(0, dust, 0, 36)
    s.put(2, scrub, 0, 2, -3, 380)
    s.put(12, scrub, 12, 8, 3, 150, pan=.32)
    s.put(28, scrub, 20, 8, 2, 130, pan=-.3)
    # The change of kit sits five milliseconds behind the opening band.
    s.put(36, dust[220:], 36, 16)
    s.put(44, scrub, 0, 4, 1, 155)
    s.put(52, scrub, 12, 8)
    s.put(52, dust, 52, 8, -8, 200, pan=.25)
    s.put(60, dust[132:], 60, 16)
    s.put(68, scrub, 28, 8, 3, 190, pan=-.22)
    s.put(76, scrub, 28, 8)
    s.put(80, dust, 0, 4, -4, 160)
    s.mark(4, 20, "x---")
    s.mark(20, 28, "x-x-")
    s.mark(36, 52, "x---")
    s.mark(60, 76, "x---")
    s.gains([(0, 0), (12, 0), (19, .8), (20, 0), (28, 0), (34, 1), (35.9, -3),
             (36, 0), (51, .5), (52, 0), (59, 2), (60, 0), (76, 0), (83, 1.5)])
    # Re-seat the early pickup after the shaker break and the late kick
    # after the second fill. Return to tape speed on either side of each hit.
    for bar, ms in [(36, -15), (49, 1.4), (51, 3), (60, 1.7), (61, 3.2), (65, 9)]:
        i = s.at(bar)
        t = np.arange(-7200, 7201)
        read = t + ms * 44.1 * np.interp(t, [-7200, -1800, 1800, 7200], [0, 1, 1, 0])
        for ch in range(2):
            s.x[i + t, ch] = np.interp(read, t, s.x[i + t, ch])
    # Double the accent with the short closed hat from the count-in.
    # Keep the shuffled rim in place.
    hat = band(raw[:3200], 2700)
    hat[:20] *= ramp(20)
    hat[-1600:] *= ramp(1600)[::-1]
    for j in np.flatnonzero(s.hits == "x"):
        i = round(j * s.beat)
        s.x[i:i + len(hat)] += hat * (.76 if j % 4 == 0 else .44)
    # Let the sustained bass duck just ahead of the beater, then swell back
    # after the stroke. Rotate three isolated kick strokes from the count-in.
    bass = band(s.x, 138, "lowpass", 3)
    t = np.arange(-4410, 11025)
    duck = np.interp(t / 44.1, [-100, -38, 0, 65, 145, 250], [0, .63, .90, .90, .40, 0])
    strokes = []
    for beat in (2, 6, 10):
        start = round(beat * s.beat)
        drum = band(raw[start:start + 9000], 780, "lowpass")
        drum[:44] *= ramp(44)
        drum[-3000:] *= ramp(3000)[::-1]
        strokes.append(drum)
    for count, beat in enumerate(np.flatnonzero(s.hits == "x")):
        i = round(beat * s.beat)
        s.x[i + t] -= bass[i + t] * duck[:, None]
        s.x[i:i + 9000] += strokes[count % 3] * (.31 if beat % 4 == 0 else .245)
    s.shape(0., -.6, 1.07)
    s.master([-18., -13., -9.2, -22., -9.5, -22.2, -9.2, -13.2], __file__, playback_lufs=-16.)


if __name__ == "__main__":
    main()
