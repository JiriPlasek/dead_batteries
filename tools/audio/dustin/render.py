"""python -I tools/audio/dustin/render.py preview|full [--stems] [--fast]
Builds the song, sends it through the desk, masters it, writes shots/audio/dustin_<name>.mp3 and the numbers that belong to it."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import core  # noqa: E402
import desk  # noqa: E402
import drums  # noqa: E402
import mix  # noqa: E402
import score  # noqa: E402
from core import SR  # noqa: E402

OUT = os.path.join(core.ROOT, "shots", "audio")


def preview():
    s = desk.Song([(0, 174.0)], 64, 5.0)
    s.sections = [("breakdown", 0, 32), ("drop 2", 32, 64)]
    score.breakdown(s, 0)
    score.drop2(s, 32)
    t = s.t
    s.edits = [
        desk.hole(t(30, 2.62), t(30, 2.72), 0.01, -24),
        desk.repeat(t(32 + 7, 3.5), s.beat(0) / 8, 4, 1.0, 0.0),
        desk.stop(t(32 + 11, 3.62), 0.13, t(32 + 12) - 0.002, 1.2),
        desk.hole(t(32 + 15, 3.0) + 0.30, t(32 + 16) - 0.004, 0.01, -26),
    ]
    s.loud = (t(32), t(64))
    s.trim = [(0, -4.5), (t(3), -6.0), (t(12), -5.5), (t(15, 3.9), -4.5), (t(16), -3.8), (t(24), -3.8), (t(30), -2.2), (t(30, 3), -1.5), (t(32) - 0.01, -1.5), (t(32), 0.0)]
    return s


def main():
    what = sys.argv[1]
    t0 = time.time()
    s = {"preview": preview}[what]()
    print("score %.0f s, %d channels, %.1f s of music, %d kicks" % (time.time() - t0, len(s.ch), s.len, len(s.kicks)))
    miss = [k for k in s.ch if k not in mix.STRIPS]
    if miss:
        raise KeyError("no strip for " + ", ".join(miss))
    sums = {} if "--stems" in sys.argv else None
    x, groups, table = desk.mix(s, mix.STRIPS, echo_s=0.75 * 60 / 174, edits=s.edits, sums=sums)
    print("mix %.0f s" % (time.time() - t0))
    np.save(os.path.join(core.WORK, "premaster_%s.npy" % what), x.astype(np.float32))
    for k, v in groups.items():
        np.save(os.path.join(core.WORK, "group_%s_%s.npy" % (what, k)), v.astype(np.float32))
    if sums:
        for k, v in sums.items():
            np.save(os.path.join(core.WORK, "stem_%s_%s.npy" % (what, k)), v)
    y, d = desk.master(x, -7.5, s.loud, bands=[("high", 6500, 1.5), ("bell", 380, -1.0, 0.7)])
    a = os.path.join(OUT, "dustin_%s.mp3" % what)
    desk.save(a, y)
    json.dump(dict(bars=[round(s.t(b), 4) for b in range(s.bars + 1)], sections=s.sections, kicks=[(round(a, 4), k, m, round(l, 4)) for a, k, m, l in s.marks], loud=s.loud, table=table, tunes=s.tunes),
              open(os.path.join(core.WORK, "info_%s.json" % what), "w"))
    print("used recordings:", sorted(drums.USED))
    print("%s, %.0f s" % (a, time.time() - t0))


if __name__ == "__main__":
    main()
