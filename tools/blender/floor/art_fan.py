"""The carton of the desk fan: two printed flaps on brown board.

  .cache/venv/Scripts/python.exe tools/blender/floor/art_fan.py [--look=picture.jpg]          (after sets.py card)
"""
import math
import sys

import numpy as np

import tex as T
from atlas import FAN
from tex import Sheet, blur, ss
import paintkit as K
from paintkit import Art

BLUE, RED = "#1c2f52", "#8e2a1c"
W, H = 312.5, 164.0          # millimetres of a flap


def fan_drawing(a, cx, cy, k, c, bg=None):
    """The fan as a line drawing, k = millimetres of its cage's radius."""
    a.oval(cx, cy, k, line=c, lw=k * 0.055)
    a.oval(cx, cy, k * 0.90, line=c, lw=k * 0.022)
    for i in range(40):
        t = 2 * math.pi * i / 40
        a.line([(cx + k * 0.24 * math.cos(t), cy + k * 0.24 * math.sin(t)), (cx + k * 0.97 * math.cos(t), cy + k * 0.97 * math.sin(t))], c, k * 0.014)
    a.oval(cx, cy, k * 0.24, fill=c)
    a.poly([(cx - k * 0.12, cy + k), (cx + k * 0.12, cy + k), (cx + k * 0.20, cy + k * 1.62), (cx - k * 0.20, cy + k * 1.62)], c)
    a.poly([(cx - k * 0.72, cy + k * 1.86), (cx + k * 0.72, cy + k * 1.86), (cx + k * 0.52, cy + k * 1.60), (cx - k * 0.52, cy + k * 1.60)], c)
    for i in range(3):
        y = cy - k * (0.45 - 0.45 * i)
        a.line([(cx + k * 1.18, y), (cx + k * 1.50, y - k * 0.06), (cx + k * 1.78, y + k * 0.05), (cx + k * 2.1, y)], c, k * 0.045)


def flap_a():
    a = Art(W, H, 6.0, None, 1)
    a.text(16, 20, "SQUALL", "racing", 50, BLUE, "l", track=1.0, fit=196)
    a.rect(16, 80, 196, 3.4, RED)
    a.text(16, 90, "12-INCH DESK FAN", "oswald", 14, BLUE, "l", 196, wght=600, track=0.4)
    a.text(16, 111, "3 SPEEDS · 1 DIRECTION", "oswald", 8.6, BLUE, "l", 196, wght=500, track=0.4)
    a.text(16, 129, "Sold as a cooling aid. Not suitable for hovering.", "oswald", 5.0, BLUE, "l", 196, wght=400)
    a.text(16, 142, "SQUALL DOMESTIC AIR LTD · ENGLAND", "oswald", 4.2, BLUE, "l", wght=400, track=0.5)
    fan_drawing(a, 256, 62, 34, BLUE)
    return a


def arrow(a, x, y, k, c, down=False):
    s = -1 if down else 1
    a.poly([(x - 4 * k, y + s * 9 * k), (x - 4 * k, y - s * 1 * k), (x - 9 * k, y - s * 1 * k), (x, y - s * 12 * k), (x + 9 * k, y - s * 1 * k), (x + 4 * k, y - s * 1 * k), (x + 4 * k, y + s * 9 * k)], c)


def flap_b():
    a = Art(W, H, 6.0, None, 1)
    a.rect(16, 16, 74, 92, None, 3, BLUE, 2.6)
    arrow(a, 36, 58, 2.0, BLUE)
    arrow(a, 70, 58, 2.0, BLUE)
    a.line([(24, 86), (82, 86)], BLUE, 2.6)
    a.text(53, 92, "THIS WAY UP", "oswald", 7.4, BLUE, "c", 60, wght=600)
    # umbrella, glass
    a.rect(98, 16, 54, 92, None, 3, BLUE, 2.6)
    q = [(125 + 21 * math.cos(math.radians(t)), 55 - 21 * math.sin(math.radians(t))) for t in range(0, 181, 12)]
    a.poly(q + [(104 + 7, 51), (104 + 14, 55), (125, 50), (125 + 7, 55), (125 + 14, 51)], BLUE)
    a.line([(125, 34), (125, 80), (128, 84), (132, 82)], BLUE, 2.2)
    for i in range(4):
        a.line([(107 + i * 11, 22), (105 + i * 11, 29)], BLUE, 1.6)
    a.text(125, 92, "KEEP DRY", "oswald", 7.4, BLUE, "c", 44, wght=600)
    a.text(16, 118, "CONTENTS: 1 DRAUGHT", "oswald", 11.5, BLUE, "l", 136, wght=600, track=0.3)
    a.text(16, 137, "GROSS 3.4 KG   NETT 3.1 KG   STACK 6 HIGH, NO HIGHER", "oswald", 5.0, BLUE, "l", 136, wght=500, track=0.2)
    # bars
    r = np.random.default_rng(3)
    x = 170.0
    while x < 226:
        w = float(r.choice([0.7, 0.7, 1.4, 2.1]))
        a.rect(x, 108, w, 34, BLUE)
        x += w + float(r.choice([0.7, 1.0, 1.7]))
    a.text(198, 145.5, "5 010 412 000033", "oswald", 4.4, BLUE, "c", wght=400, track=0.5)
    a.text(170, 18, "SQUALL", "racing", 19, BLUE, "l", fit=126)
    a.text(170, 50, "MODEL 3", "oswald", 8.5, BLUE, "l", wght=500, track=0.5)
    return a


def ticket():
    """What a shop sticks on when something comes back."""
    a = Art(66, 48, 8.0, "#d8cfb4")
    a.rect(0, 0, 66, 11, RED)
    a.text(33, 3.0, "RETURNED GOODS", "oswald", 5.4, "#e6dcc0", "c", 58, wght=600, track=0.4)
    for i, (t, v) in enumerate((("ITEM", "fan"), ("REASON", "“blows”"), ("REFUND", "no"))):
        y = 16 + 10.2 * i
        a.text(4, y + 2.0, t, "oswald", 3.0, "#3a2c22", "l", wght=500, track=0.2)
        a.line([(20, y + 6.6), (62, y + 6.6)], "#8a7a60", 0.25)
        a.text(22, y - 0.6, v, "hand", 5.6, "#1b2452", "l")
    return K.aged(a.done(), 5, 0.2, 0.3, 0.35, edge=0.4, px=8.0)


def print_on(s, art, box, seed, tone=0.92):
    """Flexographic print: thin ink on brown paper, paler on the ribs, with pinholes."""
    x0, y0, x1, y1 = box
    im = art.done().resize((x1 - x0, y1 - y0), K.Image.LANCZOS)
    a = np.asarray(im, np.float32) / 255
    h, w = y1 - y0, x1 - x0
    hole = T.noise(h, w, 3.0, seed, 3, 0.8, wrap=False)
    big = T.noise(h, w, 260, seed + 1, 5, 0.6, wrap=False)
    m = a[..., 3] * tone * (0.62 + 0.38 * ss(0.10, 0.42, hole)) * (0.78 + 0.22 * big)
    m = m * (1 - 0.75 * ss(0.62, 0.86, T.noise(h, w, 90, seed + 2, 6, 0.7, wrap=False)))
    full = s.full(m, x0, y0)
    c = np.zeros((s.h, s.w, 3), np.float32)
    c[y0:y1, x0:x1] = a[..., :3]
    base = s.c.copy()
    s.c = base * (1 - full[..., None]) + (c * 0.72 + base * c * 0.55) * full[..., None]
    s.r = s.r * (1 - full * 0.18)


def tape(s, x0, y0, x1, y1, seed, tone="#a37e4d"):
    """Brown parcel tape along an edge, its ends torn, air under it, fibres where it was pulled."""
    h, w = s.h, s.w
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    n = T.noise(h, w, 40, seed, 5, 0.7, wrap=False)
    d = np.minimum(np.minimum(X - x0 - n * 40, x1 - X - n * 46), np.minimum(Y - y0, y1 - Y - n * 14))
    m = ss(-0.8, 0.8, d)
    wr = T.noise(h, w, 70, seed + 1, 5, 0.6, (1.0, 4.0), wrap=False)
    s.paint(m, tone, 0.26, a=0.72, flat=0.55)
    s.c *= (1 + m * (wr - 0.5) * 0.30)[..., None]
    s.relief(m * (0.010 + wr * 0.025))
    air = ss(0.62, 0.85, T.noise(h, w, 34, seed + 2, 4, 0.6, wrap=False)) * m
    s.c = s.c * (1 + 0.20 * air[..., None])
    return m


def main():
    px = FAN["px"]
    s = Sheet(2048, 2048, px, wrap=False)
    s.lay(T.piece("floor_card", 12.8, 2048, 2048, px, wrap=False, at=(0.2, 0.1)))
    for k, art, sd in (("a", flap_a(), 21), ("b", flap_b(), 31)):
        print_on(s, art, FAN[k], sd)
    x0, y0, x1, y1 = FAN["b"]
    t = ticket().convert("RGB")
    t = t.resize((round(66 * 0.064 * px), round(48 * 0.064 * px)), K.Image.LANCZOS).rotate(-6, K.Image.BICUBIC, expand=True, fillcolor=(0, 0, 0))
    q = K.arr(t)
    mk = ss(0.02, 0.10, q.sum(-1))
    s.put(dict(diff=q, nor=np.zeros(q.shape[:2] + (2,), np.float32), rough=np.full(q.shape[:2], 0.6, np.float32)), x0 + 1400, y0 + 390, m=mk)
    s.relief(blur(s.full(mk, x0 + 1400, y0 + 390), 1.0, False) * 0.03)
    # tape along the free edge of one flap; where the other lost its tape the paper came off with it
    x0, y0, x1, y1 = FAN["a"]
    tape(s, x0 + 160, y1 - 118, x1 - 420, y1 + 60, 41)
    x0, y0, x1, y1 = FAN["b"]
    h, w = s.h, s.w
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    n = T.noise(h, w, 60, 51, 6, 0.72, (0.6, 2.0), wrap=False)
    d = np.minimum(np.minimum(X - x0 - 60, x1 - 300 - X), Y - (y1 - 150) - 120 * n)
    m = ss(-1.0, 1.5, d) * ss(0.30, 0.42, n)
    rib = np.cos((X / px) * 2 * math.pi / 0.4923)
    s.paint(m, "#a98660", 0.95, a=0.85, flat=0.6)
    s.c *= (1 + m * rib * 0.22)[..., None]
    s.relief(m * rib * 0.035 - blur(m, 1.0, False) * 0.02)
    # the fold itself: pressed flat, cracked along the middle
    for k in ("a", "b"):
        x0, y0, x1, y1 = FAN[k]
        n = T.noise(h, w, 18, 61, 4, 0.7, (0.5, 3.0), wrap=False)
        f = np.exp(-((Y - y0 - 14) / 11) ** 2)
        s.mul(f, "#7a5b3a", 0.7)
        s.paint(np.exp(-((Y - y0 - 12 - 6 * n) / 2.4) ** 2) * ss(0.35, 0.7, n), "#c9ab80", 0.95, a=0.8)
        s.relief(-f * 0.05)
    s.save("floor_fan", 88)


if __name__ == "__main__":
    main()
    for q in sys.argv:
        if q.startswith("--look="):
            T.board([("fan", T.lit("floor_fan"))], q.split("=", 1)[1], 1, (1500, 1500))
