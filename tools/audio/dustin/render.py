"""python -I tools/audio/dustin/render.py preview | m1 m2 m3 m4 | join | full  [--stems]

The track is made of four movements, each with its own clock and its own desk; they are put together on exact bars and mastered as one piece.
  preview      breakdown and second drop with an ending      -> shots/audio/dustin_preview.mp3
  m1 .. m4     one or more movements, for working             -> .cache/audio_work/dustin/m1.mp3 ...
  join         the four that have been rendered last           -> shots/audio/dustin_full.mp3 and .json
  full         all of it"""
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
import score2  # noqa: E402
from core import SR, g, lufs  # noqa: E402

OUT = os.path.join(core.ROOT, "shots", "audio")
BANDS = [("low", 80, 1.5), ("high", 6500, 1.8), ("bell", 380, -1.0, 0.7)]


def second(s, z, ending):
    """Breakdown and second drop, from bar z (where the pause begins)."""
    score.paused(s, z)
    a = z + score.PAUSE
    score.breakdown(s, a, seed=0)
    d = a + 32
    score.drop2(s, d, ending=ending, seed=32)
    t = s.t
    s.edits = [
        desk.hole(t(a + 30, 2.62), t(a + 30, 2.72), 0.01, -24),
        desk.repeat(t(d + 7, 3.5), s.beat(0) / 8, 4, 1.0, 0.0),
        desk.stop(t(d + 11, 3.62), 0.13, t(d + 12) - 0.002, 1.2),
        desk.hole(t(d + 15, 3.0) + 0.33, t(d + 16) - 0.004, 0.01, -30),
    ]
    s.loud = (t(d + 16), t(d + 32))
    s.trim = [(0, -2.5), (t(a), -3.0), (t(a + 3), -3.0), (t(a + 12), -2.8), (t(a + 15, 3.9), -2.3), (t(a + 16), -1.9), (t(a + 24), -2.0), (t(a + 30), -1.5), (t(a + 30, 3), -1.5), (t(d) - 0.01, -1.5), (t(d), 0.0)]
    return a, d


def preview():
    s = desk.Song([(0, 174.0)], 68, 5.0)
    a, d = second(s, 0, True)
    s.sections = [("pause", 0, 4, "quiet"), ("breakdown", 4, 36, "quiet"), ("drop 2", 36, 68, "drop")]
    s.pre = 0
    return s


def m1():
    s = desk.Song([(0, 160.0)], 48, 3.0)
    s.pre = 0
    s.sections = [("intro", 0, 12, "quiet"), ("intro, the door opens", 12, 16, "build"), ("drop 1", 16, 32, "drop"), ("drop 1, he lets you wait", 32, 36, "half"), ("drop 1, second half", 36, 44, "drop"), ("drop 1, faster on the spot", 44, 48, "drop")]
    score2.intro(s, 0)
    score2.drop1(s, 16)
    t = s.t
    s.edits = [
        desk.hole(t(15) - 0.05, t(15) - 0.002, 0.008, -30),
        desk.hole(t(15, 3.55), t(16) - 0.004, 0.01, -26),
        desk.repeat(t(16 + 7, 3.5), s.beat(0) / 8, 4, 1.0, 0.0),
        desk.hole(t(16 + 16, 1.2), t(16 + 16, 1.3), 0.01, -20),
        desk.swallow(t(31, 2.0), t(32) - 0.004, score.spin(round(s.beat(0) * 2, 3), 0.7, 2.6, 1.0)),
        desk.stop(t(47, 2.55), 0.52, t(48) - 0.002, 1.3),
    ]
    s.loud = (t(16 + 20), t(16 + 28))
    s.trim = [(0, -3.5), (t(4), -4.8), (t(10), -3.2), (t(12), -3.5), (t(15), -1.2), (t(16) - 0.01, -1.0), (t(16), 0.0)]
    return s


def m2():
    s = desk.Song([(0, 174.0)], 68, 3.0)
    second(s, 0, False)
    s.pre = 0
    s.edits.append(desk.swallow(s.t(67, 2.0), s.t(68) - 0.004, score.spin(round(s.beat(0) * 2, 3), 0.7, 2.8, 1.0), semis=10.0))              # and out comes the bridge
    s.sections = [("pause", 0, 4, "quiet"), ("breakdown, the box", 4, 20, "quiet"), ("breakdown, everybody", 20, 28, "build"), ("breakdown, build-up", 28, 36, "build"), ("drop 2", 36, 48, "drop"), ("drop 2, he stands up", 48, 52, "half"), ("drop 2, the theme", 52, 68, "drop")]
    return s


def m3():
    s = desk.Song([(0, 174.0), (17, 174.0, 200.0), (25, 200.0)], 25, 3.0)
    s.pre = 1
    s.sections = [("bridge", 1, 9, "half"), ("bridge, it goes round you", 9, 13, "quiet"), ("bridge, the box again", 13, 17, "quiet"), ("spin-up", 17, 25, "build")]
    score2.bridge(s, 1)
    score2.spinup(s, 17)
    t = s.t
    s.edits = [desk.hole(t(17 + 6, 2.05), t(17 + 6, 2.65), 0.03, -14), desk.hole(t(24, 3.62), t(25) - 0.004, 0.01, -26)]
    s.loud = (t(1), t(9))
    s.trim = [(0, 0.0), (t(9), 0.0), (t(9, 2), -3.0), (t(17), -4.0), (t(21), 0.0)]
    return s


def m4():
    s = desk.Song([(0, 200.0)], 53, 9.0)
    s.pre = 1
    s.sections = [("finale", 1, 17, "finale"), ("finale, chorale", 17, 33, "finale"), ("finale, half a tone up", 33, 49, "finale"), ("end", 49, 53, "quiet")]
    score2.finale(s, 1)
    score2.after(s, 49)
    t = s.t
    s.edits = [desk.repeat(t(1 + 15, 3.5), s.beat(0) / 8, 4, 1.0, 0.0), desk.hole(t(32, 3.62), t(33) - 0.004, 0.01, -28),
               desk.swallow(t(48, 3.0), t(49) - 0.004, score.spin(round(s.beat(0), 3), 0.9, 2.8, 1.0), semis=7.0, d=-6.0)]
    s.loud = (t(33), t(49))
    s.trim = [(0, 0.0), (t(49), 0.0), (t(49) + 3.0, -2.0), (t(49) + 4.0, -5.0)]
    return s


MOVES = {"m1": (m1, -0.5), "m2": (m2, 0.0), "m3": (m3, -1.2), "m4": (m4, 0.6)}                # and how loud the loud part of each is against the second drop, dB


def build(what, make, stems):
    t0 = time.time()
    s = make()
    print("%s: score %.0f s, %d channels, %.1f s of music, %d kicks" % (what, time.time() - t0, len(s.ch), s.len, len(s.kicks)), flush=True)
    strips = mix.table(what)
    miss = [k for k in s.ch if k not in strips]
    if miss:
        raise KeyError("no strip for " + ", ".join(miss))
    sums = {} if stems else None
    x, groups, table = desk.mix(s, strips, echo_s=0.75 * s.beat(s.pre), edits=s.edits, sums=sums)
    print("mix %.0f s" % (time.time() - t0), flush=True)
    np.save(os.path.join(core.WORK, "premaster_%s.npy" % what), x.astype(np.float32))
    for k, v in groups.items():
        np.save(os.path.join(core.WORK, "group_%s_%s.npy" % (what, k)), v.astype(np.float32))
    if sums:
        for k, v in sums.items():
            np.save(os.path.join(core.WORK, "stem_%s_%s.npy" % (what, k)), v)
    beats = [round(s.t(0, q), 5) for q in range(s.bars * 4 + 1)]
    info = dict(bars=[round(s.t(b), 5) for b in range(s.bars + 1)], beats=beats, bpm=[round(float(s.bpm[b * 4 * s.k]), 3) for b in range(s.bars)], pre=s.pre, sections=s.sections, kicks=[(round(a, 5), k, m, round(l, 5)) for a, k, m, l in sorted(s.marks)],
                loud=s.loud, table=table, tunes=s.tunes, said=[(round(a, 3), b, c, d) for a, b, c, d in sorted(s.said)], recs=sorted(q[0] for q in drums.USED), channels=sorted(s.ch))
    json.dump(info, open(os.path.join(core.WORK, "info_%s.json" % what), "w"))
    return s, x, info


def work(names, stems):
    for w in names:
        t0 = time.time()
        make, d = MOVES[w]
        s, x, info = build(w, make, stems)
        y, _ = desk.master(x, -7.5 + d, s.loud, bands=BANDS)
        desk.save(os.path.join(core.WORK, w + ".mp3"), y)
        print("%s, %.0f s" % (w, time.time() - t0), flush=True)


def join():
    """The four movements on one tape. Every bar line of one is a bar line of the next."""
    I = {w: json.load(open(os.path.join(core.WORK, "info_%s.json" % w))) for w in MOVES}
    X = {w: np.load(os.path.join(core.WORK, "premaster_%s.npy" % w)) for w in MOVES}
    ref = {}
    for w in MOVES:
        a, b = I[w]["loud"]
        ref[w] = lufs(X[w][int(a * SR): int(b * SR)].astype(np.float64))
    at, t = {}, 0.0
    for w in MOVES:
        at[w] = t - I[w]["bars"][I[w]["pre"]]
        t += I[w]["bars"][-1] - I[w]["bars"][I[w]["pre"]]
    n = max(int(round(at[w] * SR)) + len(X[w]) for w in MOVES)
    y = np.zeros((n, 2))
    for w in MOVES:
        i = int(round(at[w] * SR))
        x = X[w].astype(np.float64) * g(ref["m2"] - ref[w] + MOVES[w][1])
        j = max(0, -i)
        y[i + j: i + len(x)] += x[j:]
    del X
    # one list of everything
    bars, beats, bpm, sections, kicks, said, tunes = [], [], [], [], [], [], []
    for w in MOVES:
        d, p = I[w], I[w]["pre"]
        b0 = len(bars)
        bars += [round(q + at[w], 5) for q in d["bars"][p:-1]]
        beats += [round(q + at[w], 5) for q in d["beats"][4 * p:-1]]
        bpm += d["bpm"][p:]
        sections += [(a, x - p + b0, z - p + b0, k) for a, x, z, k in d["sections"]]
        kicks += [(round(q[0] + at[w], 5), q[1], q[2], q[3]) for q in d["kicks"]]
        said += [(round(q[0] + at[w], 3), q[1], q[2], q[3]) for q in d["said"]]
        tunes += [(a, [(m, round(q + at[w], 4), l) for m, q, l in v]) for a, v in d["tunes"]]
    bars.append(round(t, 5))
    beats.append(round(t, 5))
    m2 = I["m2"]
    where = (m2["loud"][0] + at["m2"], m2["loud"][1] + at["m2"])
    return y, dict(bars=bars, beats=beats, bpm=bpm, sections=sections, kicks=sorted(kicks), said=sorted(said), tunes=tunes, loud=where, at=at, recs=sorted({q for w in MOVES for q in I[w]["recs"]}), layers=sorted({q for w in MOVES for q in I[w]["channels"]}))


def write_json(path, d, y):
    """What the game needs to know: where every bar, beat and kick is, what kind of music plays when, what is said, and where it can go round."""
    sec = lambda b: d["bars"][b]  # noqa: E731
    name = {a: (x, z) for a, x, z, k in d["sections"]}
    length = len(y) / SR
    keys = lambda a, x: "G minor" if x < name["drop 1"][0] + 32 else "A minor, rising to B minor" if a == "spin-up" else "A minor" if x < name["finale"][0] else "B minor" if x < name["finale, half a tone up"][0] else "C minor"  # noqa: E731
    loud = lambda x, z: round(float(lufs(y[int(sec(x) * SR): int(sec(z) * SR)])), 1)  # noqa: E731
    grid = np.array(d["beats"])
    loops = []
    for n, kind, a, b, note in LOOPS(name):
        loops.append(dict(name=n, type=kind, from_bar=a + 1, to_bar=b, start=sec(a), end=sec(b), bars=b - a, bpm=d["bpm"][a], key=keys(n, a), crossfade=0.02, note=note))
    out = dict(
        file=os.path.basename(path).replace(".json", ".mp3"), length=round(length, 3), beats_per_bar=4,
        note="All times in seconds from the beginning of the decoded file. Bars are counted from 1; the end of a section is the bar line at which the next one begins. An mp3 player adds a few ms of silence in front if it ignores the gapless header: convert to ogg or wav from the mp3 with ffmpeg, which removes them. Loops: jump from `end` back to `start`. Lay the crossfade before the jump: the last `crossfade` s before `end` fade into the last `crossfade` s before `start`, so that the first kick keeps its attack. Kicks: note is a midi number (33 = A1 = 55 Hz), on_beat is false for rolls, triplets and pushes. After the last bar line the music box, the last word and a switch follow without a beat until the end of the file.",
        tempo=[dict(from_bar=b + 1, time=sec(b), bpm=d["bpm"][b]) for b in range(len(d["bpm"])) if b == 0 or d["bpm"][b] != d["bpm"][b - 1]],
        sections=[dict(name=a, type=k, from_bar=x + 1, to_bar=z, start=sec(x), end=sec(z), bpm=d["bpm"][x], bpm_end=d["bpm"][z - 1] if a != "spin-up" else 200.0, key=keys(a, x), lufs=loud(x, z)) for a, x, z, k in d["sections"]],
        loops=loops,
        voice=[dict(time=a, text=b, who=c, how=e) for a, b, c, e in d["said"]],
        bars=[dict(bar=i + 1, time=v, bpm=d["bpm"][i]) for i, v in enumerate(d["bars"][:-1])], end_of_last_bar=d["bars"][-1],
        beats=d["beats"],
        kicks=[dict(time=max(0.0, a), kind=k, note=m, length=l, on_beat=bool(np.abs(grid - a).min() < 0.004)) for a, k, m, l in d["kicks"]],
    )
    j = lambda v: json.dumps(v, ensure_ascii=False)  # noqa: E731
    rows = []
    for k, v in out.items():
        if isinstance(v, list) and v and isinstance(v[0], dict):                                # one object per line
            rows.append("%s: [\n  %s\n ]" % (j(k), ",\n  ".join(j(q) for q in v)))
        elif isinstance(v, list):                                                               # one bar per line
            rows.append("%s: [\n  %s\n ]" % (j(k), ",\n  ".join(", ".join(j(q) for q in v[i: i + 4]) for i in range(0, len(v), 4))))
        else:
            rows.append("%s: %s" % (j(k), j(v)))
    open(path, "w", encoding="utf-8", newline="\n").write("{\n " + ",\n ".join(rows) + "\n}\n")


def LOOPS(name):
    a = name["drop 1"][0]
    q = name["breakdown, the box"][0]
    c = name["drop 2, the theme"][0]
    f = name["finale"][0]
    h = name["bridge"][0]
    e = name["finale, half a tone up"][0]
    return [("phase 1", "drop", a, a + 16, "first 16 bars of the first drop"), ("lid open", "quiet", q + 2, q + 10, "music box, theme bars 1-4 at half speed"), ("phase 2", "drop", c, c + 16, "the theme with everything, twice"),
            ("doom", "half", h, h + 8, "the bridge"), ("phase 3", "finale", f, f + 16, "harpsichord, then lead"), ("phase 3, last", "finale", e, e + 16, "C minor")]


def finish():
    y, d = join()
    z, _ = desk.master(y, -7.5, d["loud"], bands=BANDS)
    a = os.path.join(OUT, "dustin_full.mp3")
    desk.save(a, z)
    write_json(a.replace(".mp3", ".json"), d, z)
    json.dump(d, open(os.path.join(core.WORK, "info_full.json"), "w"))
    np.save(os.path.join(core.WORK, "premaster_full.npy"), y.astype(np.float32))
    print("%s, %.1f s, recordings: %s" % (a, len(z) / SR, ", ".join(d["recs"])))


def main():
    a = [q for q in sys.argv[1:] if not q.startswith("--")]
    stems = "--stems" in sys.argv
    if a == ["preview"]:
        s, x, info = build("preview", preview, stems)
        y, _ = desk.master(x, -7.5, s.loud, bands=BANDS)
        desk.save(os.path.join(OUT, "dustin_preview.mp3"), y)
        return
    if a == ["full"]:
        a = list(MOVES) + ["join"]
    work([q for q in a if q in MOVES], stems)
    if "join" in a:
        finish()


if __name__ == "__main__":
    main()
