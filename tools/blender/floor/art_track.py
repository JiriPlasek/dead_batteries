"""The toy track: red plastic that has been in a shop window, two lanes rubbed by thirty years of small wheels, dirt along the lips.

  .cache/venv/Scripts/python.exe tools/blender/floor/art_track.py [--look=picture.jpg]          (after sets.py plastic)
"""
import math
import sys

import numpy as np

import tex as T
from atlas import TRACK
from tex import Sheet, blur, ss, strokes
import paintkit as K
from paintkit import Art

F = np.float32
N = 2048
PX, MID = TRACK["px"], TRACK["mid"]
PY = N / TRACK["run"]


def moulded():
    """Raised letters of the maker, as a height 0..1. Read by whoever drives up the sheet."""
    a = Art(74, 26, 10.0, None, 1)
    a.text(37, 1.5, "SPRUE & SON", "oswald", 8.8, "#ffffff", "c", 72, wght=600, track=0.8)
    a.text(37, 14.0, "TRACK No. 4 · MADE IN ENGLAND", "oswald", 3.2, "#ffffff", "c", 72, wght=500, track=0.4)
    a.text(37, 20.4, "NOT A TOY FOR THE SERIOUS", "oswald", 2.4, "#ffffff", "c", 72, wght=500, track=0.4)
    return np.asarray(a.done().getchannel("A"), F) / 255


def main():
    s = Sheet(N, N, 134, rough=0.45)
    X = (np.arange(N) - MID) / PX
    A = np.abs(X)[None, :].astype(F)
    top = (A < TRACK["half"] + 0.05).astype(F)
    p = T.piece("floor_plastic", 12.8, N, N, 134)
    s.n = p["nor"] * 0.9
    s.r = p["rough"].copy()
    g = p["diff"]
    # colour: deep red below, bleached by the window on one side and wherever it stuck out
    big = s.noise(6.0, 1, 5)
    fade = np.clip(0.35 + 0.35 * big + 0.16 * (X[None, :] / 6.0) * top, 0, 1)
    fade = np.maximum(fade, 0.85 * ss(5.1, 5.4, A) * ss(6.4, 5.7, A))
    red = T.col("#8f2a1d") * (1 - fade[..., None]) + T.col("#a85240") * fade[..., None]
    l = T.lum(g)[..., None]
    s.c = red * (0.45 + 0.55 * l / float(l.mean())) + (g - g.mean((0, 1))) * 0.25
    # lanes: long fine scratches, polished, a grey bloom of rubbed plastic
    r = np.random.default_rng(2)
    lane = np.exp(-((A - 1.35) / 0.85) ** 2) * 0.9 + np.exp(-(A / 1.0) ** 2) * 0.35
    it = []
    for i in range(3400):
        side = 1 if r.random() < 0.5 else -1
        x = side * abs(r.normal(1.35, 0.62)) if r.random() < 0.8 else r.uniform(-4.0, 4.0)
        it.append((T.curve(r, MID + x * PX, r.random() * N, math.pi / 2 + r.normal(0, 0.035), r.uniform(60, 900), 0.05, 5), float(r.uniform(0.5, 1.2)), float(r.uniform(0.08, 0.6) ** 1.2)))
    k = strokes(N, N, it) * top
    s.paint(k, "#c98a78", 0.55, a=0.50)
    s.relief(-k * 0.0018)
    bl = np.clip(lane * (0.35 + 0.65 * s.noise(1.6, 3, 5, 0.65, (3.0, 0.5))) * top, 0, 1)
    s.paint(bl, "#a9685a", 0.34, a=0.38)
    # deep gouges and skids across
    d = T.scratches(N, N, 90, 4, (60, 900), (1.2, 2.8), None, 0.6, 0.25, 0.9) * top
    s.paint(d, "#d2a090", 0.7, a=0.6)
    s.relief(-d * 0.008)
    # black rubber of small tyres
    it = []
    for i in range(26):
        x0, y0, a, L = r.uniform(-3.6, 3.6), r.random() * N, math.pi / 2 + r.normal(0, 0.20), r.uniform(150, 640)
        for o in (-0.5, 0.5):
            it.append((T.curve(np.random.default_rng(100 + i), MID + (x0 + o) * PX, y0, a, L, 0.25, 8), 11.0, 0.8))
    k = blur(strokes(N, N, it, True, 1), 1.6)
    k = k * ss(0.35, 0.75, s.noise(0.10, 5, 4, 0.75, (2.5, 0.6))) * top
    s.paint(k, "#2b2320", 0.75, a=0.42)
    # maker's name, raised
    m = moulded()
    w, h = round(74 * 0.064 * PX), round(26 * 0.064 * PY)
    m = T._resize(m, w, h)
    z = s.full(m, MID - w // 2, 700)
    s.relief(blur(z, 1.1) * 0.028)
    s.c *= (1 + 0.10 * z)[..., None]
    s.paint(np.clip(blur(z, 2.5) - z, 0, 1) * 1.6, "#4a1710", 0.8, a=0.5)
    s.paint(z * ss(0.45, 0.75, s.noise(0.06, 6, 3, 0.8)), "#c98a78", 0.4, a=0.45)
    # lips: rubbed pale along the edge, dirt and fluff in the corner below
    lip = np.exp(-((A - 5.13) / 0.09) ** 2) + np.exp(-((A - 5.46) / 0.09) ** 2)
    s.paint(lip * ss(0.25, 0.7, s.noise(0.35, 7, 5, 0.7, (2.0, 0.6))), "#cf9c8e", 0.6, a=0.75)
    c = np.exp(-((A - 4.40) / 0.18) ** 2) * (0.55 + 0.75 * s.noise(0.8, 8, 5, 0.7, (2.0, 0.6)))
    s.dirt(np.clip(c, 0, 1), "#3a2a1f", 0.88, 0.35, 9, 0.35)
    f = T.hairs(N, N, 420, 10, (20, 150), (0.8, 1.5)) * np.clip(np.exp(-((A - 4.34) / 0.22) ** 2) * 1.5, 0, 1)
    s.paint(f, "#8d8474", 0.95, a=0.8)
    s.dirt(ss(0.40, 1.0, s.noise(1.3, 11, 6, 0.68)) * (0.5 + 0.5 * top), "#4a382a", 0.60, 0.2, 12, 0.75)
    s.dirt(ss(4.5, 6.1, A) * top * 0.35 + (1 - top) * 0.45, "#5a4636", 0.6, 0.15, 13, 0.7)
    s.litter(14, 0.9, 0.7)
    s.save("floor_track", 88)


if __name__ == "__main__":
    main()
    for q in sys.argv:
        if q.startswith("--look="):
            T.board([("track", T.lit("floor_track")), ("as it is", T.lit("floor_track", crop=(300, 600, 1000, 1000)))], q.split("=", 1)[1], 2, (1200, 1200))
