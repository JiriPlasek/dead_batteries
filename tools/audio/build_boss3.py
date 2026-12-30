"""The music of the last boss, where the game moves to the beat: hardstyle on an exact grid.
python -I tools/audio/build_boss3.py [--try] [id ...]        --try writes to .cache/audio_work/boss3 instead of the game

Writes game/assets/audio/music/<id>.ogg and, in music.json, everything the game needs to know where it is in the bar:
bpm, first_beat (seconds, start of the first kick), beats_per_bar, sections [[bar, name], ...] and kicks (one letter per
beat of the file, x = there is a kick on it). Bars count from 1, bar n starts at first_beat + (n - 1) * 4 * 60 / bpm.
boss3 and boss3_fast are our own (hardstyle.py) and share their tune; they also list the robot's words with their times.
The ones ending in _b are a found track that is cut into bars and put together again ("cuts": bars of the source,
counted from 0)."""
import json
import os
import sys

import numpy as np
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_music as bm  # noqa: E402
import dsp  # noqa: E402
import hardstyle  # noqa: E402
import music_lab as lab  # noqa: E402
from dsp import SR, g  # noqa: E402

LUFS = -14.0          # louder than the other music on purpose

FOUND = {
    # source key, tempo and first beat of the source, speed as a fraction, then [from bar, to bar, name]
    "boss3_b": dict(key="bt_battleship", bpm=153, first=0.5593, speed=(1, 1), loop=21, cuts=[
        (0, 4, "intro"), (4, 16, "drop"), (24, 28, "drop"),
        (40, 48, "break"), (56, 64, "build"), (64, 80, "drop"),
        (28, 32, "break"), (52, 56, "break"), (96, 105, "build"), (80, 96, "drop")]),
    "boss3_fast_b": dict(key="bt_battleship", bpm=153, first=0.5593, speed=(20, 17), loop=5, cuts=[
        (60, 64, "build"), (64, 80, "drop"), (52, 56, "break"), (100, 105, "build"), (80, 96, "drop"),
        (44, 48, "break"), (60, 64, "build")]),
}


OWN = {
    "boss3": dict(title="Obstacle Detected", author="made for this game, tune by Edvard Grieg (In the Hall of the Mountain King, 1875)"),
    "boss3_fast": dict(title="Obstacle Detected (Maximum Suction)", author="made for this game, tune by Edvard Grieg (In the Hall of the Mountain King, 1875)")}


def own(id):
    s = hardstyle.SONGS[id]()
    y = hardstyle.mixdown(s)
    ls = (s.loop - 1) * 4 * s.P
    n, i = int(0.004 * SR), int(round(ls * SR))
    f = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, n))[:, None]
    y[-n:] = y[-n:] * (1 - f) + y[i - n: i] * f                # what comes before the jump is the same music as before its target
    on = {round(b * 4) for b, _ in s.kicks if abs(b - round(b)) < 1e-6}
    return y, s, ls, "".join("x" if b * 4 in on else "-" for b in range(s.bars * 4))


def cut(p):
    """Bars of the source in a new order. The seams lie in the last 4 ms before a kick."""
    x = lab.stereo(p["key"]).astype(np.float64)
    B = 240 / p["bpm"] * SR
    at = lambda b: int(round(p["first"] * SR + b * B))
    n = int(0.004 * SR)
    f = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, n))[:, None]
    bars = sum(b - a for a, b, _ in p["cuts"])
    y = np.zeros((int(round(bars * B)), 2))
    pos, sections = 0, []
    ends = []
    for a, b, name in p["cuts"]:
        i = int(round(pos * B))
        s = x[at(a): at(b)]
        s = s[: len(y) - i]
        y[i: i + len(s)] = s
        if i:
            y[i - n: i] = y[i - n: i] * (1 - f) + x[at(a) - n: at(a)] * f
        if not sections or sections[-1][1] != name:
            sections.append([pos + 1, name])
        ends.append(pos)
        pos += b - a
    ls = p["loop"] - 1
    k = np.cumsum([0] + [b - a for a, b, _ in p["cuts"]])
    c = p["cuts"][int(np.nonzero(k == ls)[0][0])][0]          # what the loop jumps to must be a seam as well
    y[-n:] = y[-n:] * (1 - f) + x[at(c) - n: at(c)] * f
    up, down = p["speed"][1], p["speed"][0]
    if up != down:
        y = signal.resample_poly(y, up, down, axis=0, window=("kaiser", 12.0))
    bpm = p["bpm"] * p["speed"][0] / p["speed"][1]
    return y, bpm, bars, ls * 240 / bpm, sections


def kicks(y, bpm, sections, bars):
    """Which beats of the finished file carry a kick, one letter per beat: bass right after the beat, and outside the
    drops also a clear attack on it (a held bass note is no kick)."""
    m = np.asarray(y, dtype=np.float64).mean(axis=1)
    P = 60 / bpm
    low = signal.sosfiltfilt(signal.butter(4, [35, 170], "bandpass", fs=SR, output="sos"), m)
    hit = signal.sosfiltfilt(signal.butter(4, [700, 9000], "bandpass", fs=SR, output="sos"), m)
    level = lambda x, a, b: 10 * np.log10(np.mean(x[max(0, int(a * SR)): max(1, int(b * SR))] ** 2) + 1e-9)
    drop = np.zeros(bars, bool)
    for (a, name), b in zip(sections, [s[0] for s in sections[1:]] + [bars + 1]):
        drop[a - 1: b - 1] = name == "drop"
    t = np.arange(bars * 4) * P
    L = np.array([level(low, a + 0.02, a + 0.6 * P) for a in t])
    H = np.array([level(hit, a + 0.002, a + 0.02) - level(hit, a - 0.012, a - 0.001) for a in t])
    full = np.median(L[np.repeat(drop, 4)])
    return "".join("x" if v > full - 5 and (d or h > 4) else "-" for v, h, d in zip(L, H, np.repeat(drop, 4)))


def write(id, y, meta):
    os.makedirs(bm.OUT, exist_ok=True)
    dsp.write_ogg(os.path.join(bm.OUT, id + ".ogg"), y, 6.0)
    js = json.load(open(bm.JSON, encoding="utf-8")) if os.path.exists(bm.JSON) else {}
    js[id] = meta
    bm.save(js)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if "--try" in sys.argv:
        bm.OUT = os.path.join(dsp.ROOT, ".cache", "audio_work", "boss3")
        bm.JSON = os.path.join(bm.OUT, "music.json")
    for id in [a for a in sys.argv[1:] if not a.startswith("--")] or list(OWN) + list(FOUND):
        if id in OWN:
            y, s, ls, hits = own(id)
            bpm, bars, sections = float(s.bpm), s.bars, s.sections
            y = bm.master(y, LUFS, None, 0.0, ls)
            src = dict(OWN[id], licence="own work", page="")
            extra = {"words": [[round(a * s.P, 2), round(b * s.P, 2), t] for a, b, t in sorted(s.words)]}
        else:
            y, bpm, bars, ls, sections = cut(FOUND[id])
            y = bm.master(y, LUFS, FOUND[id].get("tone"), 0.0, ls)
            src, extra = bm.SRC[FOUND[id]["key"]], {}
            hits = kicks(y, bpm, sections, bars)
        meta = {"file": id + ".ogg", "bpm": round(bpm, 2), "first_beat": 0.0, "beats_per_bar": 4, "loop_start": round(ls, 4), "loop_end": round(len(y) / SR, 4), "db": 0.0,
                "sections": sections, "kicks": hits, **extra, "title": src["title"], "author": src["author"], "licence": src["licence"], "url": src["page"]}
        write(id, y, meta)
        print("%-12s %6.1f s  %.2f bpm  %d bars  loop from bar %d (%.3f s)  %.1f LUFS  peak %.1f" % (id, len(y) / SR, bpm, bars, round(ls * bpm / 240) + 1, ls, lab.lufs(y)[0], dsp.peak_db(y)), sections, flush=True)
        for a, name in sections:
            b = min([q[0] for q in sections if q[0] > a] + [bars + 1])
            print("   bar %3d %-6s %s" % (a, name, " ".join(hits[i * 4: i * 4 + 4] for i in range(a - 1, b - 1))))


if __name__ == "__main__":
    main()
