"""What is printed on, written on and eaten off cardboard: the poster that never left its tube, the pizza box of Unit 9.

  .cache/venv/Scripts/python.exe tools/blender/floor/art_card.py [poster pizza1 pizza2 food] [--look=picture.jpg]     (after sets.py card)
"""
import math
import os
import sys

import numpy as np

import tex as T
from atlas import FOOD, PIZZA2, POSTER
from tex import Sheet, blur, noise, ss, strokes
import paintkit as K
from paintkit import Art

F = np.float32
MM = T.MM


# ---------------------------------------------------------------- the poster

def poster():
    """BATTERIES NOT INCLUDED, 420 x 594 mm, straight from the printer in 2007 and in its tube ever since."""
    import paint_paper as P
    got = {}

    class Big(Art):
        def __init__(s, w, h, px, bg):
            super().__init__(w, h, 2048 / w, bg)

        def tint(s, fn):          # the one on the wall has seen the sun, this one has not
            pass

        def save(s, name, wear=None):
            got["im"] = s.done()
    keep, P.Art = P.Art, Big
    P.kaput()
    P.Art = keep
    W = H = 2048
    pu, pv = W / POSTER["w"], H / POSTER["h"]
    px = math.sqrt(pu * pv)
    s = Sheet(W, H, px, rough=0.40, wrap=False)
    # white border left by the printer, 6 mm
    im = got["im"].convert("RGB")
    a = Art(420, 594, 2048 / 420, "#d9ceb2", 1)
    a.paste(im, 7, 7 * 580 / 406 * 0.7, 406, 594 - 2 * 7 * 580 / 406 * 0.7)
    c = K.arr(a.done().convert("RGB").resize((W, H), K.Image.LANCZOS)).copy()
    # register a little out, paper tone, screen
    c[..., 0] = np.roll(c[..., 0], 1, 1)
    s.c = c * T.col("#f4e8cc")
    l = T.lum(s.c)[..., None]
    s.c = l + (s.c - l) * 0.92
    p = T.piece("Paper001", 14.0, W, H, px, wrap=False)
    s.n = p["nor"] * 0.35
    big, mid, fine = s.noise(5.0, 1, 5), s.noise(0.9, 2, 5, 0.65), s.noise(0.09, 3, 4, 0.75)
    s.c *= (0.90 + 0.16 * big)[..., None]
    Y, X = np.mgrid[0:H, 0:W].astype(F)
    x, y = X / pu, Y / pv                  # metres
    # it has been rolled up for nineteen years: soft waves across, a few kinks of careless hands
    s.relief(np.sin(y * 1.9 + 2.2 * s.noise(9.0, 4, 2)) * 0.030 * ss(0.2, 0.8, s.noise(6.0, 5, 3)))
    r = np.random.default_rng(6)
    for i in range(16):
        cx, cy, L, an = r.random() * W, r.random() * H, r.uniform(60, 230), r.random() * 7
        q = T.curve(r, cx, cy, an, L, 1.4, 14)
        k = strokes(H, W, [(q, 2.0, 1.0)], False)
        s.relief(blur(k, 3.0, False) * 0.10 - blur(k, 1.0, False) * 0.02)
        s.paint(blur(k, 0.8, False) * ss(0.45, 0.75, fine), "#e3d8bd", 0.8, a=0.75)
    # where silverfish have been at the surface: pale, with edges like a coast
    g = s.noise(1.0, 7, 6, 0.62) + 0.10 * np.exp(-np.minimum(np.minimum(x, POSTER["w"] - x), np.minimum(y, POSTER["h"] - y)) / 1.6)
    m = ss(0.905, 0.920, g) * ss(0.45, 0.60, s.noise(7.0, 8, 3))
    s.paint(m, "#cfc1a0", 0.95, a=0.92, flat=0.2)
    s.mul(np.clip(blur(m, 2.0, False) - m, 0, 1), "#7d6a48", 0.7)
    s.relief(-blur(m, 0.8, False) * 0.010)
    # edges: thumbed, brown, a few tears closed again
    d = np.minimum(np.minimum(x, POSTER["w"] - x), np.minimum(y, POSTER["h"] - y))
    e = ss(0.30 * mid + 0.10 * fine, 0.0, d - 0.03) * ss(0.25, 0.6, mid)
    s.paint(e, "#b59a6c", 0.95, a=0.85)
    s.mul(np.exp(-d / 0.8) * (0.3 + 0.7 * mid), "#8a6c42", 0.55)
    it = []
    for i in range(9):
        xx = r.random() * W
        top = r.random() < 0.5
        it.append((T.curve(r, xx, 0 if top else H, math.pi / 2 if top else -math.pi / 2, r.uniform(40, 170), 0.7, 9, 0.12), 2.2, 1.0))
    k = strokes(H, W, it, False)
    s.paint(k, "#e5dcc6", 0.95, a=0.8)
    s.relief(-blur(k, 1.5, False) * 0.05)
    s.mul(blur(k, 3.0, False), "#7d6a48", 0.45)
    k = T.scratches(H, W, 900, 9, (40, 700), (0.5, 1.2), math.pi / 2, 0.5, 0.10, 2.2, False)
    s.paint(k, "#e6dcc3", 0.7, a=0.34)
    s.dirt(ss(0.35, 1.0, s.noise(1.6, 10, 6, 0.68)), "#6d583c", 0.42, 0.18, 11, 0.7)
    s.dirt(ss(0.62, 1.0, s.noise(0.45, 12, 5, 0.7)), "#46372a", 0.34, 0.15, 13, 0.8)
    s.litter(14, 0.9, 0.8)
    s.save("floor_poster", 88)


# ---------------------------------------------------------------- cardboard one has eaten from

def board(w, h, px, seed, tone, at):
    """The inner side of the box: the same board, paler."""
    s = Sheet(w, h, px, rough=0.88, wrap=False)
    p = T.piece("floor_card", 12.8, w, h, px, at=at, wrap=False, soft=6)
    s.lay(p, nor=0.9)
    s.grade(mean=tone, sat=0.82)
    return s


def grease(s, m, a=1.0, c="#9a6a34", rough=0.42):
    """Fat in paper: darker, a little see-through, shiny, with a sharp rim."""
    s.mul(m, c, 0.80 * a)
    s.r = s.r * (1 - m * a) + rough * m * a
    s.n *= (1 - 0.35 * m * a)[..., None]
    e = np.clip(m - blur(m, 0.05 * s.px, False), 0, 1)
    s.mul(np.clip(e * 3, 0, 1), "#8a5a2a", 0.5 * a)


def blobs(h, w, items, seed, wob=0.35):
    """Drops with a rim that is not round. items: x, y, radius in pixels. Returns their height 0..1."""
    r = np.random.default_rng(seed)
    o = np.zeros((h, w), F)
    for x, y, R in items:
        k = int(R * 1.9 + 3)
        x0, y0, x1, y1 = max(0, int(x) - k), max(0, int(y) - k), min(w, int(x) + k), min(h, int(y) + k)
        if x1 <= x0 or y1 <= y0:
            continue
        Y, X = np.mgrid[y0:y1, x0:x1].astype(F)
        dx, dy = X - x, Y - y
        an = np.arctan2(dy, dx)
        q = 1 + wob * sum(r.normal() * np.cos(j * an + r.random() * 7) / (j + 0.5) for j in range(1, 7))
        d = np.hypot(dx, dy) / (R * np.maximum(q, 0.3))
        o[y0:y1, x0:x1] = np.maximum(o[y0:y1, x0:x1], np.sqrt(np.clip(1 - d * d, 0, 1)))
    return o


def sauce(s, z, px):
    """Tomato, dried on. z = height 0..1."""
    m = ss(0.02, 0.22, z)
    t = s.noise(0.10, 77, 4, 0.7)
    s.paint(m, T.col("#7a1f0c") * (0.55 + 0.7 * t)[..., None], 0.34, a=0.93, flat=0.7)
    s.mul(np.clip(blur(m, 0.05 * px, False) - m, 0, 1), "#8a4a24", 0.9)
    s.relief(z * 0.05 + m * t * 0.03)


def cheese(s, z, px):
    m = ss(0.05, 0.25, z)
    t = s.noise(0.08, 78, 4, 0.7)
    s.paint(m, T.col("#c08a3c") * (0.60 + 0.6 * t)[..., None], 0.30, a=0.96, flat=0.8)
    s.mul(np.clip(blur(m, 0.04 * px, False) - m, 0, 1), "#6e4a22", 0.9)
    s.relief(z * 0.09 + m * t * 0.02)


def pizza1():
    """Tray, inside: where twelve inches of pizza lay, were cut and were mostly eaten."""
    W = H = 2048
    px = 2048 / 21.0
    s = board(W, H, px, 1, "#a27c50", (0.15, 0.55))
    r = np.random.default_rng(21)
    Y, X = np.mgrid[0:H, 0:W].astype(F)
    cx, cy, R = 1030.0, 1000.0, 9.35 * px
    dx, dy = X - cx, Y - cy
    an = np.arctan2(dy, dx)
    wob = 1 + 0.012 * sum(r.normal() * np.cos(j * an + r.random() * 7) / math.sqrt(j) for j in range(1, 14))
    d = np.hypot(dx, dy) / (R * wob)
    n1, n2, n3 = s.noise(1.9, 22, 6, 0.62), s.noise(0.5, 23, 5, 0.66), s.noise(0.06, 24, 3, 0.7)
    # steam has made the board wavy
    s.relief(np.sin(X / px * 2.2 + 3 * n1) * 0.03 * ss(1.1, 0.6, d))
    # fat: most of the middle, less under the crust, runs out in two places
    m1, m2 = s.noise(2.6, 36, 4, 0.42), s.noise(1.5, 37, 4, 0.40)
    f = np.clip(ss(0.18, 0.50, m1 * 0.8 + 0.10 * n2 + 0.30 * ss(0.95, 0.2, d)) * ss(0.93, 0.86, d + 0.08 * (m2 - 0.5)), 0, 1)
    grease(s, f * (0.75 + 0.25 * n2), 0.60)
    f2 = ss(0.50, 0.545, m2 * 0.75 + m1 * 0.25 + 0.035 * n2) * ss(0.90, 0.84, d + 0.1 * (m1 - 0.5))
    grease(s, f2 * (0.80 + 0.20 * n2), 0.62, "#8a5522", 0.30)
    f3 = ss(0.70, 0.735, m2 * 0.8 + m1 * 0.2 + 0.03 * n2) * ss(0.86, 0.80, d)
    grease(s, f3, 0.55, "#7c4a1c", 0.24)
    run = blobs(H, W, [(1650, 1690, 120), (1720, 1790, 70), (330, 330, 60), (250, 1500, 85)], 25, 0.5)
    grease(s, ss(0.02, 0.10, run), 0.7)
    # the crust: a ring that stayed dry, flour, black grit from the oven, a dark line round it
    ring = np.exp(-((d - 0.955) / 0.038) ** 2)
    s.paint(ring * ss(0.35, 0.75, n2) * (0.4 + 0.6 * n3), "#d3bd94", 0.95, a=0.55)
    s.mul(np.exp(-((d - 1.0) / 0.010) ** 2) * ss(0.25, 0.7, n2), "#7a5327", 0.75)
    s.mul(np.exp(-((d - 0.90) / 0.016) ** 2) * ss(0.3, 0.75, n1), "#80552a", 0.7)
    g = T.specks(H, W, 5200, 26, (0.7, 5.0), 3.2, False)
    g = g * np.clip(np.exp(-((d - 0.95) / 0.10) ** 2) + 0.10, 0, 1)
    s.paint(ss(0.12, 0.35, g), T.col("#3a2412") + (T.col("#c59a5a") - T.col("#3a2412")) * ss(0.45, 0.6, s.noise(0.25, 27, 2))[..., None], 0.9, a=0.9)
    s.relief(blur(g, 0.8, False) * 0.045)
    # the wheel went over it four times, once twice; through the paper, wet edges
    it, wet = [], []
    for i, (t, off, two) in enumerate(((0.10, 18, 0), (0.10 + math.pi / 4 + 0.05, -26, 1), (0.10 + math.pi / 2 - 0.03, 10, 0), (0.10 + 3 * math.pi / 4 + 0.02, 30, 0))):
        for j in range(1 + two):
            t2 = t + j * 0.035
            ux, uy = math.cos(t2), math.sin(t2)
            L0, L1 = -r.uniform(0.90, 1.05) * R, r.uniform(0.92, 1.06) * R
            pts = [(cx + ux * q - uy * (off + 5 * math.sin(q / 300)), cy + uy * q + ux * (off + 5 * math.sin(q / 300))) for q in np.linspace(L0, L1, 24)]
            st = [float(np.clip(0.55 + 0.45 * math.sin(k * 0.9 + i) + 0.2, 0.25, 1)) for k in range(24)]
            it.append((pts, 5.5, st))
            wet.append((pts, 26.0, 0.8))
    k = strokes(H, W, it, False)
    w = blur(strokes(H, W, wet, False, 1), 6.0, False) * ss(0.35, 0.6, n2) * ss(0.98, 0.9, d)
    s.mul(w, "#7e4a20", 0.62)
    s.paint(k, "#3d2210", 0.8, a=0.85)
    s.relief(-k * 0.05 + blur(np.clip(blur(k, 3.0, False) - k, 0, 1), 1.0, False) * 0.05)
    s.paint(np.clip(blur(k, 2.0, False) * 1.4 - k, 0, 1) * ss(0.5, 0.8, n3), "#c9a878", 0.95, a=0.6)
    # sauce and cheese
    it = [(cx + R * q * math.cos(t), cy + R * q * math.sin(t), float(z)) for q, t, z in zip(np.sqrt(r.random(46)) * 0.9, r.random(46) * 7, 4 + 34 * r.random(46) ** 3)]
    it += [(1400, 640, 60), (1452, 610, 40), (1370, 700, 34), (560, 1310, 44), (520, 1350, 30), (1140, 1560, 30)]
    z = blobs(H, W, it, 28, 0.5)
    sm = strokes(H, W, [(T.curve(r, 1400, 640, 0.6, 330, 0.5, 10), 46, [0.9 - 0.08 * k for k in range(11)]), (T.curve(r, 560, 1310, 2.4, 240, 0.6, 8), 34, [0.8 - 0.09 * k for k in range(9)])], False, 1)
    sm = blur(sm, 5.0, False) * ss(0.30, 0.62, s.noise(0.12, 29, 4, 0.7, (1.0, 1.0)))
    s.paint(sm, "#8c3416", 0.5, a=0.62)
    sauce(s, z, px)
    it = [(cx + R * q * math.cos(t), cy + R * q * math.sin(t), float(z)) for q, t, z in zip(np.sqrt(r.random(24)) * 0.92, r.random(24) * 7, 5 + 20 * r.random(24) ** 2)]
    z = blobs(H, W, it + [(760, 720, 34), (790, 748, 22), (735, 752, 18)], 30, 0.42)
    pull = strokes(H, W, [(T.curve(r, x, y, r.random() * 7, L, 1.6, 12), float(w), [1.0 - 0.06 * k for k in range(13)]) for x, y, L, w in
                          ((760, 720, 260, 11), (780, 740, 170, 8), (1300, 1180, 230, 9), (1500, 940, 180, 12), (640, 1040, 150, 8), (980, 1500, 210, 10))], False)
    cheese(s, np.maximum(z, blur(pull, 2.0, False) * 0.8), px)
    # somebody stood a tin in it
    q = np.zeros((H, W), F)
    for x, y, a in ((390, 1700, 1.0), (430, 1735, 0.55)):
        q = np.maximum(q, a * K.stain(np.zeros((H, W), F), x, y, 2.1 * px, 31, 0.08, 0.08, 0.10))
    s.mul(q * (0.35 + 0.65 * n2), "#6d4824", 0.75)
    # corners: dust, and light where the walls were folded
    e = np.minimum(np.minimum(X, W - 1 - X), np.minimum(Y, H - 1 - Y)) / px
    s.dirt(np.exp(-e / 0.7) * (0.35 + 0.65 * n1), "#4f3d28", 0.62, 0.05, 32, 0.7)
    s.dirt(ss(0.55, 1.0, s.noise(0.7, 33, 5, 0.7)), "#5d4629", 0.35, 0.05, 34, 0.7)
    s.litter(35, 1.3, 1.0)
    s.save("floor_pizza1", 88)


def scrawl(a, x, y, s, f, h, col, seed, ang=0.0, jit=1.0, track=0.0, w=None):
    """Handwriting: every letter a little off."""
    r = np.random.default_rng(seed)
    q = 0.0
    k = a.k
    adv = [a.word(ch, f, h, col)[3] / k + (track or h * 0.10) if ch != " " else h * 0.55 for ch in s]
    sc = min(1.0, w / sum(adv)) if w else 1.0
    c, d = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for ch, ad in zip(s, adv):
        if ch != " ":
            hh = h * (1 + r.normal(0, 0.035) * jit)
            dy = r.normal(0, 0.03) * h * jit
            u = (q + ad / 2) * sc
            a.text(x + u * c + dy * d, y - u * d + dy * c, ch, f, hh, col, "c", ang=ang + r.normal(0, 1.8) * jit)
        q += ad
    return q * sc


def tally(a, x, y, n, h, col, seed, w=2.6):
    """Strokes in fives."""
    r = np.random.default_rng(seed)
    j = lambda q=0.6: r.normal(0, q)          # noqa: E731
    for i in range(n):
        g, k = divmod(i, 5)
        x0 = x + g * h * 1.65
        if k < 4:
            a.line([(x0 + k * h * 0.30 + j(), y + j()), (x0 + k * h * 0.30 + j(), y + h * 0.5), (x0 + k * h * 0.30 + j(), y + h + j())], col, w)
        else:
            a.line([(x0 - h * 0.22 + j(), y + h * 0.78 + j()), (x0 + h * 1.12 + j(), y + h * 0.20 + j())], col, w)


def score(W, H):
    """Inside of the lid, millimetres. Written by three people, one of whom was losing."""
    a = Art(W, H, 81 * MM, None, 2)
    BK, BL, RD = "#17140f", "#1c2c66", "#7d1712"
    scrawl(a, 26, 20, "THURSDAY", "hand", 25, BK, 1, 0.8, 1.0, 1.0, 236)
    a.line([(24, 52), (120, 50.4), (262, 51.5)], BK, 3.0)
    a.line([(34, 57.5), (140, 56.6), (238, 57.8)], BK, 2.4)
    rows = (("KEV", 7, ""), ("DENISE", 11, ""), ("TERRY", 0, "ASLEEP"), ("FR. MIKE", 6, ""), ("SVETLANA", 15, ""), ("BARRY", 0, "OBSERVING"))
    y = 74.0
    for i, (n, k, t) in enumerate(rows):
        scrawl(a, 18, y, n, "hand", 16.5, BK, 10 + i, 0.6 - 0.25 * i, 1.0, 0.8, 112)
        if k:
            tally(a, 146, y - 1, k, 19, BK, 30 + i)
        if t:
            scrawl(a, 142, y, t, "hand", 15.5, BK, 40 + i, 1.0, 1.0, 0.8, 150)
        y += 34.0
    # who thinks what of it
    scrawl(a, 211, 183, "(6)", "hand", 12, RD, 50, 6, 1.4)
    a.line([(203, 178), (224, 196), (246, 176), (262, 197)], RD, 2.6)
    scrawl(a, 256, 166, "DISPUTED", "hand", 7.6, RD, 51, 9, 1.0, 0.3, 58)
    a.text(143, 267.5, "I was not observing. I was waiting for my turn.  B.", "gochi", 5.6, BL, "l", 170, ang=0.6)
    a.line([(14, 283), (160, 280.5), (312, 283.5)], BK, 3.0)
    scrawl(a, 20, 294, "PIZZA 14.50 ÷ 6 = 2.42", "hand", 16, BK, 60, 0.5, 1.0, 0.6, 268)
    scrawl(a, 20, 326, "TERRY OWES 2.42", "hand", 16, BK, 61, 0.3, 1.0, 0.6, 178)
    for i, x in enumerate((210, 246, 282)):
        scrawl(a, x, 324 + 1.5 * i, "+2.42", "hand", 9.5, (BK, BL, BK)[i], 62 + i, 5 - 3 * i, 1.0, 0.2, 32)
    scrawl(a, 26, 361, "DO NOT THROW AWAY. EVIDENCE.", "hand", 10.5, RD, 70, 0.6, 1.0, 0.6, 236)
    return a


def pizza2():
    """Lid, inside: the result of the evening. Beside it the print on the walls, standing."""
    W = H = 2048
    px = PIZZA2["px"]
    s = board(W, H, px, 2, "#ab8558", (0.62, 0.10))
    x0, y0, x1, y1 = PIZZA2["lid"]
    n1, n2, n3 = s.noise(2.2, 41, 6, 0.62), s.noise(0.5, 42, 5, 0.66), s.noise(0.05, 43, 3, 0.7)
    Y, X = np.mgrid[0:H, 0:W].astype(F)
    s.relief(np.sin(X / px * 1.9 + 3 * n1) * 0.03 * ss(0.2, 0.7, s.noise(5.0, 44, 3)))
    # fat that went up with the steam: spots, a print of the topping in the middle
    f = ss(0.60, 0.66, s.noise(1.8, 52, 4, 0.42) + 0.05 * n2) * ss(1080, 480, np.hypot(X - 860, Y - 1010))
    grease(s, f, 0.42)
    r = np.random.default_rng(45)
    z = blobs(H, W, [(860 + 700 * q * math.cos(t), 1010 + 700 * q * math.sin(t), float(k)) for q, t, k in zip(np.sqrt(r.random(70)), r.random(70) * 7, 3 + 20 * r.random(70) ** 3)], 46, 0.4)
    grease(s, ss(0.02, 0.12, z), 0.7)
    # the writing: a felt pen skips the valleys between the waves and bleeds a little
    a = score((x1 - x0) / px / MM, (y1 - y0) / px / MM)
    im = a.im.resize((x1 - x0, y1 - y0), K.Image.LANCZOS)
    q = K.arr(im)
    al = np.zeros((H, W), F)
    al[y0:y1, x0:x1] = q[..., 3]
    ink = np.zeros((H, W, 3), F)
    ink[y0:y1, x0:x1] = q[..., :3]
    rib = 0.5 + 0.5 * np.cos(X / px / 0.4923 * 2 * math.pi)
    m = ss(0.30, 0.62, al + (n3 - 0.5) * 0.30) * np.clip(0.80 + 0.12 * rib + 0.35 * (n2 - 0.35), 0, 1)
    s.paint(m, ink, 0.55, a=0.90)
    s.mul(np.clip(blur(al, 2.0, False) - al, 0, 1), "#6d5a4a", 0.35)
    # knocks and folds
    k = strokes(H, W, [(T.curve(r, r.random() * x1, r.random() * H, r.random() * 7, r.uniform(80, 420), 0.5, 9, 0.12), float(r.uniform(1.6, 3.0)), float(r.uniform(0.4, 1.0))) for _ in range(13)], False)
    s.relief(-blur(k, 5.0, False) * 0.06 - blur(k, 1.2, False) * 0.012)
    s.mul(blur(k, 3.0, False), "#7a5a38", 0.6)
    s.paint(blur(k, 0.7, False) * ss(0.4, 0.7, n3), "#d2b68c", a=0.7)
    e = np.minimum(np.minimum(X, x1 - X), np.minimum(Y, y1 - Y)) / px
    s.dirt(np.exp(-np.abs(e) / 0.6) * (0.3 + 0.7 * n1) * (X < x1), "#4f3d28", 0.55, 0.05, 47, 0.7)
    # wall
    a, b, c, d = PIZZA2["wall"]
    im = K.Image.open(os.path.join(K.ART, "pizza_side.png")).convert("RGB").resize((d - b, c - a), K.Image.LANCZOS).rotate(-90, expand=True)
    q = K.arr(im)
    fl = 1 + 0.05 * np.sin(np.arange(d - b) / px / 0.4923 * 2 * math.pi)[:, None, None]
    s.c[b:d, a - 8:c + 8] = np.pad(q, ((0, 0), (8, 8), (0, 0)), mode="edge") * fl
    s.dirt(ss(0.40, 1.0, s.noise(1.1, 48, 6, 0.68)), "#5d4629", 0.45, 0.05, 49, 0.7)
    k = T.scratches(H, W, 700, 50, (40, 600), (0.5, 1.3), None, 0.5, 0.12, 2.0, False)
    s.paint(k, "#c9ab7e", 0.9, a=0.40)
    s.litter(51, 1.0, 0.9)
    s.save("floor_pizza2", 88)


# ---------------------------------------------------------------- food

def slice_art(s, box):
    """The last slice from above. Tip on the left, 9 m long, cut at 22 degrees to both sides."""
    x0, y0, x1, y1 = box
    px = 100.0
    H, W = s.h, s.w
    Y, X = np.mgrid[0:H, 0:W].astype(F)
    tx, ty = x0 + 8.0, (y0 + y1) / 2.0
    u, v = (X - tx) / px, (Y - ty) / px
    rr, an = np.hypot(u, v), np.arctan2(v, np.maximum(u, 1e-3))
    on = (X >= x0 - 6) & (X < x1 + 6) & (Y >= y0 - 6) & (Y < y1 + 6)
    n1, n2, n3, n4 = s.noise(1.2, 61, 5, 0.62), s.noise(0.32, 62, 5, 0.66), s.noise(0.07, 63, 3, 0.7), s.noise(3.0, 64, 4)
    z = np.zeros((H, W), F)
    # cheese: set hard, yellow going orange, pulled toward the tip, blisters
    m1, m2 = s.noise(1.3, 57, 3, 0.40), s.noise(0.42, 58, 3, 0.45)
    t = np.clip(m1 * 0.75 + m2 * 0.35 - 0.05, 0, 1)
    c = T.col("#d3b06c") * (1 - t[..., None]) + T.col("#bd7d2c") * t[..., None]
    c = c * (0.86 + 0.20 * m2 + 0.08 * n3)[..., None]
    z += m2 * 0.13 + m1 * 0.16
    # orange fat that has set in the hollows
    oi = ss(0.52, 0.34, m2 * 0.7 + m1 * 0.3) * ss(0.35, 0.7, n1)
    c = c * (1 - oi[..., None] * 0.55) + T.col("#b0560f") * oi[..., None] * 0.55
    # blisters: pale rim, brown top, black where the oven was too near
    bz = blobs(H, W, [(x0 + 905 * a_, y0 + 690 * b_, 14 + 34 * q_ ** 2) for a_, b_, q_ in np.random.default_rng(59).random((46, 3))], 60, 0.22)
    bl = ss(0.25, 0.75, bz + 0.25 * (n2 - 0.5))
    c = c * (1 - bl[..., None] * 0.80) + (T.col("#8a4e1c") * (1 - ss(0.7, 0.95, bz)[..., None]) + T.col("#3f2210") * ss(0.7, 0.95, bz)[..., None]) * bl[..., None] * 0.80
    z += bz * 0.13
    ro = 0.24 + 0.16 * n2 + 0.25 * bl
    # holes in it, where the tomato is
    h = np.clip(ss(0.66, 0.72, s.noise(0.9, 67, 4, 0.48) * 0.8 + 0.42 * ss(6.7, 7.7, rr + 0.5 * m1)), 0, 1)
    c = c * (1 - h[..., None]) + T.col("#7e2410") * (0.6 + 0.8 * n2)[..., None] * h[..., None]
    z -= h * 0.10
    ro = ro * (1 - h) + 0.36 * h
    # OTHER was ticked; this is what came
    for i, (r_, a_, R) in enumerate(((2.9, 0.10, 1.00), (5.0, -0.24, 1.04), (5.35, 0.21, 0.98), (7.05, 0.02, 0.95), (6.9, 0.375, 1.0), (7.0, -0.385, 1.0))):
        X0, Y0 = r_ * math.cos(a_), r_ * math.sin(a_)
        dx, dy = u - X0, v - Y0
        q = np.arctan2(dy, dx)
        d = np.hypot(dx, dy) / (R * (1 + 0.03 * np.cos(2 * q + i) + 0.02 * np.cos(5 * q + 2 * i)))
        m = ss(1.0, 0.965, d)
        fat = ss(0.60, 0.72, s.noise(0.13, 70 + i, 3, 0.6))
        k = T.col("#73230f") * (0.72 + 0.5 * n2)[..., None]
        k = k * (1 - fat[..., None] * 0.62) + T.col("#c07e54") * fat[..., None] * 0.62
        rim = ss(0.80, 0.97, d) * (0.55 + 0.45 * np.cos(q * 1.0 + i * 2.1))
        k = k * (1 - rim[..., None] * 0.8) + T.col("#2c0f07") * rim[..., None] * 0.8
        oil = ss(0.72, 0.30, d + 0.3 * (n1 - 0.5))
        k = k * (1 - oil[..., None] * 0.30) + T.col("#a8420f") * oil[..., None] * 0.30
        # shadow and a halo of orange fat round it
        ha = np.exp(-np.maximum(d - 1, 0) / 0.13) * (d > 0.96)
        c = c * (1 - 0.40 * ha[..., None] + T.col("#9a3f0c") * 0.40 * ha[..., None])
        c = c * (1 - m[..., None]) + k * m[..., None]
        z = z * (1 - m) + m * (0.10 + 0.17 * ss(0.62, 0.98, d) - 0.02 * fat + n2 * 0.02)
        ro = ro * (1 - m) + (0.40 - 0.24 * oil + 0.25 * rim) * m
    # oregano, or dust
    g = T.specks(H, W, 900, 80, (1.2, 5.0), 2.0, False, 0.35) * on
    c = c * (1 - ss(0.2, 0.5, g)[..., None] * 0.8) + T.col("#33331a") * ss(0.2, 0.5, g)[..., None] * 0.8
    z += g * 0.03
    # crust
    e = ss(7.62, 7.86, rr + 0.35 * (n1 - 0.5) + 0.12 * (n2 - 0.5))
    k = T.col("#b07a3c") * (0.78 + 0.40 * n4)[..., None] * (0.90 + 0.2 * n3)[..., None]
    br = ss(0.35, 0.95, np.clip((rr - 7.7) / 1.1, 0, 1) * 0.5 + n1 * 0.55)
    k = k * (1 - br[..., None] * 0.6) + T.col("#7a431a") * br[..., None] * 0.6
    ch = ss(0.70, 0.80, s.noise(0.50, 81, 4, 0.6) + 0.10 * ss(8.0, 8.8, rr))
    k = k * (1 - ch[..., None] * 0.85) + T.col("#22130a") * ch[..., None] * 0.85
    fl = ss(0.55, 0.85, s.noise(0.9, 82, 5, 0.66)) * ss(0.35, 0.7, n3)
    k = k * (1 - fl[..., None] * 0.45) + T.col("#d8c8a6") * fl[..., None] * 0.45
    ck = strokes(H, W, [(T.curve(np.random.default_rng(83 + i), tx + 820 + 60 * math.sin(i * 2.4), y0 + 40 + 78 * i, 1.4 + 0.4 * math.sin(i), 90, 0.9, 9, 0.12), 2.6, 0.9) for i in range(9)], False)
    k = k * (1 - ck[..., None] * 0.6)
    c = c * (1 - e[..., None]) + k * e[..., None]
    z = z * (1 - e) + e * (n1 * 0.12 + ch * 0.06 - blur(ck, 1.5, False) * 0.10)
    ro = ro * (1 - e) + 0.72 * e
    s.c = np.where(on[..., None], c, s.c)
    s.r = np.where(on, ro, s.r)
    q = Sheet(W, H, px, wrap=False)
    q.relief(z)
    s.n = np.where(on[..., None], q.n, s.n)


def food():
    W = H = 2048
    s = Sheet(W, H, 100.0, "#8f6c47", 0.85, wrap=False)
    slice_art(s, FOOD["slice"])
    # where it was cut: crumb with holes, tomato and cheese on top of it
    x0, y0, x1, y1 = FOOD["crumb"]
    h = y1 - y0
    t = (np.arange(h) + 0.5) / h
    por = noise(h, x1 - x0, 11, 90, 4, 0.65, (0.8, 1.5), False)
    c = T.col("#c9a874") * (0.62 + 0.5 * por)[..., None]
    c = c * (1 - ss(0.62, 0.72, por)[..., None] * 0.55)
    top = ss(0.34, 0.22, t[:, None] + 0.12 * (noise(h, x1 - x0, 40, 91, 3, 0.6, wrap=False) - 0.5))
    c = c * (1 - top[..., None]) + (T.col("#a8641f") * ss(0.2, 0.05, t)[:, None, None] + T.col("#74200e") * (1 - ss(0.2, 0.05, t))[:, None, None]) * top[..., None]
    bot = ss(0.84, 0.96, t)[:, None, None]
    c = c * (1 - bot * 0.7) + T.col("#4b2c14") * bot * 0.7
    s.c[y0 - 5:y1 + 5, x0 - 6:x1 + 6] = np.pad(c, ((5, 5), (6, 6), (0, 0)), mode="edge")
    s.r[y0 - 5:y1 + 5, x0 - 6:x1 + 6] = 0.8
    # hair of a broom that has seen every floor but this one
    x0, y0, x1, y1 = FOOD["bristle"]
    h, w = y1 - y0, x1 - x0
    a, b = noise(h, w, 7, 101, 3, 0.75, (26.0, 0.42), "u"), noise(h, w, 46, 102, 4, 0.6, (5.0, 0.5), "u")
    v = np.clip(a * 0.75 + b * 0.35 - 0.05, 0, 1)
    c = T.col("#120e0b") * (1 - v[..., None]) + T.col("#6e553a") * v[..., None]
    up = ss(0.42, 0.0, (np.arange(h) / h)[:, None] + 0.25 * (b - 0.5))
    c = c * (1 - up[..., None] * 0.55) + T.col("#8d8271") * (0.5 + 0.6 * a)[..., None] * up[..., None] * 0.55
    s.c[y0 - 6:y1 + 6, x0 - 6:x1 + 6] = np.pad(c, ((6, 6), (6, 6), (0, 0)), mode="edge")
    q = Sheet(w, h, 100.0, wrap="u")
    q.relief(v * 0.035)
    s.n[y0:y1, x0:x1], s.r[y0:y1, x0:x1] = q.n, 0.62 + 0.3 * up
    # the same hair from in front
    x0, y0, x1, y1 = FOOD["tips"]
    h, w = y1 - y0, x1 - x0
    d = T.specks(h, w, 5200, 121, (0.9, 1.7), 1.5, False, 0.7)
    a, b = noise(h, w, 3, 122, 2, 0.6, wrap=False), noise(h, w, 34, 123, 4, 0.6, wrap=False)
    v = np.clip(d * (0.35 + 0.5 * a + 0.5 * b), 0, 1)[..., None]
    s.c[y0 - 5:y1 + 5, x0 - 5:x1 + 5] = np.pad(T.col("#0e0b08") * (1 - v) + T.col("#978a74") * v, ((5, 5), (5, 5), (0, 0)), mode="edge")
    q = Sheet(w, h, 100.0, wrap=False)
    q.relief(d * 0.02)
    s.n[y0:y1, x0:x1], s.r[y0:y1, x0:x1] = q.n, 0.85
    # bait: cheddar with a dry skin
    x0, y0, x1, y1 = FOOD["cheddar"]
    h, w = y1 - y0, x1 - x0
    a, b = noise(h, w, 60, 111, 4, 0.55, wrap=False), noise(h, w, 7, 112, 3, 0.7, wrap=False)
    c = T.col("#cf9a3a") * (0.80 + 0.22 * a + 0.08 * b)[..., None]
    k = strokes(h, w, [(T.curve(np.random.default_rng(113 + i), 20 + 37 * i % w, 130 - 29 * i % h, 0.4 + 1.1 * i, 60, 1.2, 9, 0.2), 1.3, 0.8) for i in range(7)], False)
    c = c * (1 - 0.45 * k[..., None])
    q = Sheet(w, h, 100.0, wrap=False)
    q.relief(a * 0.05 + b * 0.012 - k * 0.02)
    s.c[y0 - 5:y1 + 5, x0 - 5:x1 + 5] = np.pad(c, ((5, 5), (5, 5), (0, 0)), mode="edge")
    s.n[y0:y1, x0:x1], s.r[y0:y1, x0:x1] = q.n, 0.42 + 0.25 * b
    # the lid from outside
    x0, y0, x1, y1 = FOOD["top"]
    q = K.arr(K.Image.open(os.path.join(K.ART, "pizza_box.png")).convert("RGB").resize((x1 - x0, y1 - y0), K.Image.LANCZOS))
    s.c[y0 - 8:y1 + 8, x0 - 8:x1 + 8] = np.pad(q, ((8, 8), (8, 8), (0, 0)), mode="edge")
    p = T.piece("floor_card", 12.8, x1 - x0, y1 - y0, (x1 - x0) / 21.0, at=(0.4, 0.4), wrap=False)
    s.n[y0:y1, x0:x1] = p["nor"] * 0.8
    m = np.zeros((H, W), F)
    m[y0 - 8:y1 + 8, x0 - 8:x1 + 8] = 1
    s.dirt(ss(0.42, 1.0, s.noise(1.3, 92, 6, 0.68)) * m, "#5d4629", 0.5, 0.05, 93, 0.7)
    k = T.scratches(H, W, 420, 94, (40, 500), (0.5, 1.3), None, 0.5, 0.12, 2.0, False)
    s.paint(k * m, "#cbb088", 0.9, a=0.5)
    s.litter(95, 0.9, 0.9)
    s.save("floor_food", 89)


ALL = dict(poster=poster, pizza1=pizza1, pizza2=pizza2, food=food)


def main(argv):
    names = [a for a in argv if not a.startswith("--")] or list(ALL)
    for n in names:
        ALL[n]()
    for q in argv:
        if q.startswith("--look="):
            sh = [(n, T.lit("floor_" + n)) for n in names]
            if "food" in names:
                x0, y0, x1, y1 = FOOD["slice"]
                sh.append(("slice", T.lit("floor_food", crop=(x0, y0, x1 - x0, y1 - y0 + 90))))
            T.board(sh, q.split("=", 1)[1], 2 if len(sh) > 1 else 1, (1100, 1100) if len(sh) > 1 else (1500, 1500))


if __name__ == "__main__":
    main(sys.argv[1:])
