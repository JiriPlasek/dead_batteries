"""Cuts, masters and lists the music: game/assets/audio/music/<id>.ogg and game/audio/music.json.
python -I tools/audio/build_music.py [id ...]

A looped file plays from 0, and at its end jumps back to loop_start. The file ends exactly at loop_end, and its last
moments are faded into what comes before loop_start, so the join is the music's own repeat. Points were found with
music_lab.py loops. The last boss has his own script, build_boss3.py."""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsp  # noqa: E402
import music_lab as lab  # noqa: E402
from dsp import SR, g  # noqa: E402

OUT = os.path.join(dsp.ROOT, "game", "assets", "audio", "music")
JSON = os.path.join(dsp.ROOT, "game", "audio", "music.json")
LUFS = -16.0
ORDER = """menu act1 act1_b boss1 boss1_b act2 act2_b boss2 boss2_b act3 act3_b boss3 boss3_fast
shop shop_b brawl brawl_b brawl_c defeat victory""".split()

# id: source key, a = first second used, s = loop start, e = loop end (seconds in the source), xf = crossfade ms,
# once = plays once from a to e with the given fade-out in seconds, pad = seconds of silence before it,
# bell = second in the finished file at which the whole band comes in (the bell of the fist fight lands there),
# wall = up to the bell the music comes through a wall that lets nothing above this many Hz pass
PLAN = json.load(open(os.path.join(dsp.HERE, "music_plan.json"), encoding="utf-8"))
SRC = {i["key"]: i for i in json.load(open(os.path.join(dsp.HERE, "music_sources.json"), encoding="utf-8"))}


def master(x, target=LUFS, tone=None, squeeze=0.0, ls=None):
    """Rumble filter, a little tone, slow levelling if the piece is very dynamic, then a look-ahead limiter."""
    end = len(x)
    if ls is not None:  # let everything that looks ahead see what will follow the end
        i = int(round(ls * SR))
        x = np.concatenate([x, x[i:i + 2 * SR]])
    x = dsp.hp(x, 28)
    for kind, *a in tone or []:
        x = {"bell": dsp.bell, "shelf": dsp.shelf, "hp": dsp.hp, "lp": dsp.lp}[kind](x, *a)
    x = np.asarray(x, dtype=np.float64)
    dry = x
    if squeeze:
        # follow the level over about 80 ms and take back part of what sticks out
        p = np.sqrt(dsp.kpow(x, 0.08)[: len(x)] + 1e-9)
        ref = np.sqrt(np.mean(p ** 2))
        over = np.maximum(20 * np.log10(p / ref) + 3.0, 0) + np.minimum(20 * np.log10(p / ref) + 12.0, 0) * 0.4
        k = 10 ** (-squeeze * over / 20)
        n = int(0.03 * SR)
        k = np.convolve(np.pad(k, n, mode="edge"), np.hanning(n) / np.hanning(n).sum(), "same")[n:-n]
        x = x * k[:, None]
    x = x * g(target - lab.lufs(x[:end])[0])
    for _ in range(5):
        y = dsp.limit(x, -1.2, 3.0, 90.0)
        off = target - lab.lufs(y[:end])[0]
        if abs(off) < 0.1:
            break
        x = x * g(0.8 * off)
    y, dry = y[:end], dry[:end]
    if ls is not None:
        # the levelling and the limiter may stand elsewhere at the end than at the loop start: slide to the same gain
        def gain(t):
            a = slice(max(0, t - int(0.05 * SR)), t)
            return np.sqrt(np.sum(np.asarray(y[a], dtype=np.float64) ** 2) / (np.sum(dry[a] ** 2) + 1e-12))
        n, i = int(0.4 * SR), int(ls * SR)
        step = gain(i) / gain(len(y)) if i > int(0.06 * SR) else 1.0
        y = np.asarray(y, dtype=np.float64)
        y[-n:] *= (step ** (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, n))))[:, None]
        master.step = 20 * np.log10(step)
    return y


def cut(p):
    x = lab.stereo(p["key"]).astype(np.float64)
    a = int(p.get("a", 0) * SR)
    if p.get("once"):
        y = x[a:int(p["e"] * SR)].copy()
        n = int(p["once"] * SR)
        y[-n:] *= (np.cos(np.linspace(0, np.pi / 2, n)) ** 1.5)[:, None]
        return y, None
    s, e = int(round(p["s"] * SR)), int(round(p["e"] * SR))
    y = x[a:e].copy()
    n = int(p.get("xf", 60) * SR / 1000)
    n = min(n, s - a) if s > a else 0
    if n:
        t = (np.arange(n) + 0.5) / n
        old, new = y[-n:], x[s - n:s]
        rho = float(np.sum(old * new) / (np.sqrt(np.sum(old ** 2) * np.sum(new ** 2)) + 1e-9))
        fa, fb = np.cos(t * np.pi / 2), np.sin(t * np.pi / 2)
        k = 1 / np.sqrt(1 + 2 * max(rho, 0) * fa * fb)
        y[-n:] = old * (fa * k)[:, None] + new * (fb * k)[:, None]
    if p.get("lift"):  # undo the beginning of the band's own fade-out
        sec, db = p["lift"]
        m = int(sec * SR)
        y[-m:] *= (10 ** (db * np.linspace(0, 1, m) / 20))[:, None]
    if a:
        m = int(0.004 * SR)
        y[:m] *= np.linspace(0, 1, m)[:, None]
    if p.get("wall"):
        i, r = int(round((p["bell"] - p.get("pad", 0)) * SR)) - 44, 88      # open again 1 ms before the hit
        dull = dsp.lp(dsp.lp(y[: i + r], p["wall"]), p["wall"])
        k = np.clip((np.arange(i + r) - i + r) / r, 0, 1)[:, None]
        y[: i + r] = dull * (1 - k) + y[: i + r] * k
    n = int(round(p.get("pad", 0) * SR))
    return np.concatenate([np.zeros((n, 2)), y]), (n + s - a) / SR


def save(js):
    order = [k for k in ORDER if k in js] + [k for k in js if k not in ORDER]
    with open(JSON + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        f.write("{\n" + ",\n".join("%s: %s" % (json.dumps(k), json.dumps(js[k], ensure_ascii=False)) for k in order) + "\n}\n")
    os.replace(JSON + ".tmp", JSON)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(OUT, exist_ok=True)
    js = json.load(open(JSON, encoding="utf-8")) if os.path.exists(JSON) else {}
    for id in sys.argv[1:] or list(PLAN):
        p = PLAN[id]
        y, ls = cut(p)
        y = master(y, p.get("lufs", LUFS), p.get("tone"), p.get("squeeze", 0.0), ls)
        name = id + ".ogg"
        dsp.write_ogg(os.path.join(OUT, name), y, p.get("q", 5.0))
        s = SRC[p["key"]]
        i, lra = lab.lufs(y)
        js[id] = {"file": name, "bpm": p.get("bpm", 0), "loop_start": round(ls, 4) if ls is not None else 0.0, "loop_end": round(len(y) / SR, 4), "db": round(p.get("db", 0.0) + (p.get("lufs", LUFS) - i if abs(p.get("lufs", LUFS) - i) > 0.2 else 0), 1),
                  "title": s["title"], "author": s["author"], "licence": s["licence"], "url": s["page"]}
        if ls is None:
            js[id]["loop"] = False
        if "bell" in p:
            js[id]["bell"] = p["bell"]
        print("%-10s %-32s %6.1f s  loop from %-8s %6.1f LUFS  db %+.1f  range %.1f  peak %.1f  %.1f MB%s" % (id, s["title"][:32], len(y) / SR, "%.3f" % ls if ls is not None else "-", i, js[id]["db"], lra, dsp.peak_db(y), os.path.getsize(os.path.join(OUT, name)) / 1e6, "  gain at the join corrected by %+.2f dB" % master.step if ls is not None else ""), flush=True)
        save(js)


if __name__ == "__main__":
    main()
