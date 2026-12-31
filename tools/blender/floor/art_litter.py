"""One sheet for all the small things under the table: coins, caps, dice, matches, a biscuit, ash, a fly.

  .cache/venv/Scripts/python.exe tools/blender/floor/art_litter.py [--look=picture.jpg]          (after sets.py)
Drawings are in millimetres of the real thing; 1 mm = 0.064 m of the game.
"""
import math
import os
import sys

import numpy as np

import tex as T
from atlas import LITTER as L
from tex import Sheet, blur, noise, ss, strokes
import paintkit as K
from paintkit import Art
from paint_drink import armchair
from art_books import into, worn
from art_card import blobs
from art_goods import filth, picture, room

F = np.float32
MM = T.MM
W = 2048


def new(name, px, c, rough=0.7, metal=0.0, wrap=False):
    x0, y0, x1, y1 = L[name]
    return Sheet(x1 - x0, y1 - y0, px, c, rough, metal, wrap)


def mask(a, w, h):
    """What has been drawn on an empty Art, as numbers 0..1."""
    return K.arr(a.done().resize((w, h), K.Image.LANCZOS))[..., 3]


def polar(n):
    y, x = np.mgrid[0:n, 0:n].astype(F)
    c = (n - 1) / 2
    return np.hypot(x - c, y - c) / (n / 2), np.arctan2(c - y, x - c)


# ---------------------------------------------------------------- struck and pressed metal

def struck(S, box, mmr, draw, c, seed, dark="#1d140c", shine=0.35, flat=0.55, rim=0.07, soft=1.3, verdigris=0.5):
    """A coin: draw(art, middle) puts what stands out of it in white. Rubbed on top, black in the corners."""
    cx, cy, R = box
    n = 2 * R + 4
    px = R / (mmr * MM)
    a = Art(n / (px * MM), n / (px * MM), px * MM, None, 3)
    m = n / (px * MM) / 2
    draw(a, m, mmr)
    z = mask(a, n, n)
    r, an = polar(n)
    r = r * n / (2 * R)
    z = np.maximum(z, ss(1.0 - rim - 0.02, 1.0 - rim + 0.01, r))
    s = Sheet(n, n, px, c, shine, 0.92, False)
    z2 = blur(z, soft, False)
    big, fine = s.noise(0.6, seed, 5, 0.65), s.noise(0.05, seed + 1, 3, 0.7)
    s.c = s.c * (0.62 + 0.30 * big + 0.20 * z2)[..., None]
    s.r = np.clip(shine + 0.22 * big - 0.12 * z2 + 0.15 * (fine - 0.5), 0.12, 0.9)
    s.relief(z2 * 0.028 + (big - 0.5) * 0.010)
    low = np.clip(blur(z, 4.0, False) - z2, 0, 1) * 2.2
    s.paint(np.clip(low * (0.5 + 0.7 * fine), 0, 1), dark, 0.85, 0.15, 0.85)
    s.paint(ss(0.55, 0.9, z2) * ss(0.25, 0.7, fine), T.col(c) * 1.75, 0.24, 0.95, flat)
    s.paint(ss(0.62, 0.86, s.noise(0.5, seed + 2, 6, 0.7)), dark, 0.75, 0.3, 0.55)
    if verdigris:
        s.paint(ss(0.70, 0.88, s.noise(0.35, seed + 3, 6, 0.72)) * ss(0.2, 0.6, fine), "#4c7d6a", 0.9, 0.05, verdigris)
    k = T.scratches(n, n, 90, seed + 4, (0.1 * px, 1.2 * px), (0.5, 1.2), None, 0.4, 0.1, 2.2, False)
    s.paint(k, T.col(c) * 1.7, 0.25, 0.95, 0.6)
    s.litter(seed + 5, 0.8, 0.0)
    into(S, s, cx - n // 2, cy - n // 2, 2)


def pigeon(a, x, y, k, w="#ffffff"):
    """Standing, looking left, unimpressed. k = its height."""
    P = lambda *q: [(x + u * k, y + v * k) for u, v in q]          # noqa: E731
    a.poly(P((-0.30, -0.34), (-0.20, -0.46), (-0.06, -0.47), (0.03, -0.36), (0.07, -0.18), (0.22, 0.02), (0.42, 0.16), (0.70, 0.34), (0.66, 0.40), (0.34, 0.33), (0.12, 0.32), (-0.08, 0.30),
             (-0.26, 0.16), (-0.31, -0.04), (-0.22, -0.22), (-0.24, -0.29), (-0.42, -0.27)), w)
    for u in (-0.02, 0.10):
        a.line(P((u, 0.28), (u - 0.02, 0.47), (u - 0.14, 0.50)), w, 0.035 * k)
        a.line(P((u - 0.02, 0.47), (u + 0.08, 0.50)), w, 0.03 * k)


def penny_front(a, m, R):
    a.arc(m, m, R * 0.80, "MOORSIDE URBAN DISTRICT", "cinzel", R * 0.135, "#ffffff", 90, 0.35, wght=700)
    pigeon(a, m, m + R * 0.08, R * 0.92)
    a.text(m, m + R * 0.70, "1911", "cinzel", R * 0.14, "#ffffff", "c", wght=700, track=0.4)


def penny_back(a, m, R):
    a.text(m, m - R * 0.40, "ONE", "cinzel", R * 0.27, "#ffffff", "c", wght=800, track=0.3)
    a.text(m, m - R * 0.02, "PENNY", "cinzel", R * 0.25, "#ffffff", "c", wght=800, track=0.2)
    a.line([(m - R * 0.34, m + R * 0.36), (m + R * 0.34, m + R * 0.36)], "#ffffff", R * 0.02)
    a.text(m, m + R * 0.43, "OR NEAREST", "cinzel", R * 0.10, "#ffffff", "c", wght=700, track=0.2)
    for sg in (-1, 1):          # ears of wheat up both sides
        for i in range(13):
            q = math.radians(-62 + i * 11.0)
            x, y = m + sg * R * 0.77 * math.cos(q), m - R * 0.77 * math.sin(q)
            for t in (0.55, -0.55):
                e = q + math.pi / 2 + t
                a.line([(x, y), (x + sg * R * 0.115 * math.cos(e), y - R * 0.115 * math.sin(e))], "#ffffff", R * 0.045)


def wash_front(a, m, R):
    a.arc(m, m, R * 0.78, "MOORSIDE BATHS & WASH HOUSE", "oswald", R * 0.17, "#ffffff", 90, 0.12, wght=600)
    a.text(m, m - R * 0.26, "1", "oswald", R * 0.52, "#ffffff", "c", wght=700)
    a.text(m, m + R * 0.42, "DRY", "oswald", R * 0.24, "#ffffff", "c", wght=600, track=0.3)


def wash_back(a, m, R):
    a.text(m, m - R * 0.52, "TOKEN", "oswald", R * 0.30, "#ffffff", "c", wght=700, track=0.3)
    a.text(m, m - R * 0.10, "NOT MONEY", "oswald", R * 0.22, "#ffffff", "c", wght=600, track=0.1)
    a.line([(m - R * 0.55, m + R * 0.24), (m + R * 0.55, m + R * 0.24)], "#ffffff", R * 0.03)
    a.text(m, m + R * 0.34, "NO CHANGE", "oswald", R * 0.18, "#ffffff", "c", wght=500, track=0.1)
    a.text(m, m + R * 0.58, "GIVEN", "oswald", R * 0.18, "#ffffff", "c", wght=500, track=0.1)


def cap(S):
    """Crown cap from above; its skirt takes the green at the edge."""
    cx, cy, R = L["cap"]
    n = 2 * R + 4
    im = room("beer_mat").convert("RGB")
    k = im.width
    im = im.crop((round(k * 0.045), round(k * 0.045), round(k * 0.955), round(k * 0.955)))
    px = R / (13.4 * MM)
    s = Sheet(n, n, px, rough=0.32, metal=0.0, wrap=False)
    s.c = K.arr(im.resize((n, n), K.Image.LANCZOS)).copy()
    r, an = polar(n)
    s.paint(ss(0.965, 0.98, r), "#1c3127")
    s.c *= (0.80 + 0.3 * s.noise(0.7, 501, 4))[..., None]
    # prised off with something that was not a bottle opener
    z = np.exp(-(((an - 1.2 + math.pi) % (2 * math.pi) - math.pi) / 0.55) ** 2 - ((r - 0.86) / 0.24) ** 2)
    s.relief(-z * 0.10)
    f = s.noise(0.05, 502, 4, 0.75)
    m = ss(0.35, 0.75, z * 0.9 + f * 0.35) + ss(0.93, 1.0, r) * ss(0.45, 0.7, f)
    s.paint(np.clip(m, 0, 1), "#a9a59b", 0.34, 0.9, 0.9)
    s.paint(ss(0.60, 0.80, s.noise(0.4, 503, 6, 0.7)) * ss(0.3, 0.7, f) * ss(0.4, 1.0, r), "#7a4122", 0.85, 0.2, 0.9)
    q = T.scratches(n, n, 80, 504, (0.1 * px, 1.3 * px), (0.5, 1.3), None, 0.4, 0.1, 2.0, False)
    s.paint(q, "#b9b5aa", 0.3, 0.9, 0.7)
    filth(s, 505, 0.7)
    into(S, s, cx - n // 2, cy - n // 2, 2)
    # and from below: steel, a plastic seal with the ring of the bottle in it
    cx, cy, R = L["cap_in"]
    n = 2 * R + 4
    px = R / (15.6 * MM)
    s = Sheet(n, n, px, "#8f8b82", 0.4, 0.85, False)
    r, an = polar(n)
    f = s.noise(0.06, 512, 4, 0.75)
    s.c *= (0.65 + 0.5 * s.noise(0.5, 511, 5))[..., None]
    s.paint(ss(0.84, 0.81, r), "#b9ad90", 0.5, 0.0, 1.0)
    ringe = np.exp(-((r - 0.70) / 0.035) ** 2)
    s.relief(-ringe * 0.05 + ss(0.84, 0.80, r) * 0.03)
    s.mul(ringe + np.exp(-((r - 0.83) / 0.03) ** 2), "#4b3a24", 0.7)
    s.dirt(ss(0.3, 0.9, s.noise(0.7, 513, 5)), "#6d4a24", 0.6, 0.1, 514, 0.6)
    s.paint(ss(0.55, 0.8, f * 0.7 + 0.3 * ss(0.8, 1, r)) * ss(0.82, 0.88, r), "#7a4122", 0.85, 0.2, 0.9)
    filth(s, 515, 0.8)
    into(S, s, cx - n // 2, cy - n // 2, 2)


def bare(S, name, c, seed, rough=0.38, metal=0.9, rust=0.3, tone="#7a4122", px=128, ridges=0):
    s = new(name, px, c, rough, metal)
    f, b = s.noise(0.05, seed, 4, 0.75), s.noise(0.6, seed + 1, 5)
    s.c *= (0.66 + 0.45 * b + 0.12 * (f - 0.5))[..., None]
    s.r = np.clip(s.r + 0.25 * (b - 0.5) + 0.2 * (f - 0.5), 0.12, 0.95)
    if ridges:
        x = np.arange(s.w)[None, :] * np.ones((s.h, 1))
        z = 0.5 + 0.5 * np.cos(2 * math.pi * x / ridges)
        s.relief(z.astype(F) * 0.02)
        s.mul(1 - z, "#20160c", 0.75)
    k = T.scratches(s.h, s.w, int(s.w * s.h / 260), seed + 2, (0.1 * px, 1.6 * px), (0.5, 1.2), None, 0.4, 0.1, 2.0, False)
    s.paint(k, T.col(c) * 1.5, 0.25, metal, 0.6)
    m = ss(0.86 - rust * 0.6, 1.0 - rust * 0.45, s.noise(0.5, seed + 3, 6, 0.7)) * ss(0.15, 0.6, f)
    s.paint(m, T.col(tone) * (0.6 + 0.7 * f)[..., None], 0.88, 0.15, 0.95)
    s.relief(m * f * 0.012)
    s.dirt(ss(0.45, 1.0, s.noise(0.8, seed + 4, 5)), "#4a3a28", 0.5, 0.2, seed + 5, 0.6)
    into(S, s, *L[name][:2], 3)


# ---------------------------------------------------------------- games

def games(S):
    """Dice and dominoes of forty years: bone that is plastic, pips drilled and filled with dirt."""
    pips = {1: [(0.5, 0.5)], 2: [(0.27, 0.27), (0.73, 0.73)], 3: [(0.25, 0.25), (0.5, 0.5), (0.75, 0.75)], 4: [(0.27, 0.27), (0.73, 0.27), (0.27, 0.73), (0.73, 0.73)],
            5: [(0.26, 0.26), (0.74, 0.26), (0.5, 0.5), (0.26, 0.74), (0.74, 0.74)], 6: [(0.28, 0.24), (0.72, 0.24), (0.28, 0.5), (0.72, 0.5), (0.28, 0.76), (0.72, 0.76)], 0: []}

    def bone(n, m, px, seed, c="#cdbd97"):
        s = Sheet(n, m, px, c, 0.34, 0.0, False)
        b, f = s.noise(0.7, seed, 5), s.noise(0.06, seed + 1, 3, 0.7)
        s.c *= (0.80 + 0.28 * b)[..., None]
        s.dirt(ss(0.35, 0.95, s.noise(0.5, seed + 2, 5, 0.68)), "#8a6a3c", 0.55, 0.15, seed + 3, 0.6)
        k = T.scratches(m, n, 70, seed + 4, (0.1 * px, 1.0 * px), (0.5, 1.2), None, 0.4, 0.1, 2.0, False)
        s.paint(k, "#5d4727", 0.6, a=0.45)
        s.relief(-k * 0.003 + (f - 0.5) * 0.004)
        return s

    def drill(s, pts, r, c, seed):
        yy, xx = np.mgrid[0:s.h, 0:s.w].astype(F)
        for i, (x, y) in enumerate(pts):
            d = np.hypot(xx - x * s.w, yy - y * s.h) / r
            s.paint(ss(1.06, 0.92, d), c, 0.55, a=1.0, flat=1.0)
            s.relief(-ss(1.0, 0.35, d) * 0.05)
            s.mul(np.exp(-((d - 1.02) / 0.10) ** 2), "#2a1c0e", 0.7)
    for i in range(6):
        x0, y0, x1, y1 = L["dice"][i]
        s = bone(x1 - x0, y1 - y0, 150, 520 + 10 * i)
        drill(s, pips[i + 1], (x1 - x0) * (0.135 if i == 0 else 0.092), "#16120e", 0)
        filth(s, 525 + 10 * i, 0.5)
        into(S, s, x0, y0, 3)
    x0, y0, x1, y1 = L["ivory"]
    s = bone(x1 - x0, y1 - y0, 120, 590)
    into(S, s, x0, y0, 3)

    def ebony(n, m, px, seed):
        s = Sheet(n, m, px, "#1b1816", 0.36, 0.0, False)
        b = s.noise(0.6, seed, 5)
        s.c *= (0.75 + 0.6 * b)[..., None]
        s.r = np.clip(s.r + 0.25 * (b - 0.4), 0.15, 0.9)
        k = T.scratches(m, n, 130, seed + 4, (0.1 * px, 1.3 * px), (0.5, 1.3), None, 0.4, 0.1, 1.8, False)
        s.paint(k, "#6d655b", 0.6, a=0.6)
        s.paint(ss(0.55, 0.95, s.noise(0.5, seed + 5, 6, 0.7)), "#4a4139", 0.75, a=0.45)
        s.relief(-k * 0.004)
        return s
    for i in range(7):
        x0, y0, x1, y1 = L["domino"][i]
        n = x1 - x0
        s = ebony(n, n, 133, 600 + 10 * i)
        drill(s, pips[i], n * 0.078, "#c6b88f", 0)
        yy = np.mgrid[0:n, 0:n][0]
        g = np.exp(-(yy / 5.0) ** 2) * ss(0.06, 0.12, np.minimum(np.arange(n), n - 1 - np.arange(n)) / n)[None, :]          # half of the line across the middle: above
        s.paint(g, "#8d8063", 0.7, a=0.75)
        s.relief(-g * 0.03)
        filth(s, 605 + 10 * i, 0.6)
        into(S, s, x0, y0, 3)
    x0, y0, x1, y1 = L["domino_back"]
    w, h = x1 - x0, y1 - y0
    s = ebony(w, h, 126, 680)
    A, B = w / 126 / MM, h / 126 / MM
    a = Art(A, B, 126 * MM, None, 3)
    a.rect(2.2, 2.2, A - 4.4, B - 4.4, None, 1.2, "#ffffff", 0.5)
    a.text(A / 2, B * 0.24, "OLD REGRET", "bevan", 4.0, "#ffffff", "c", A - 9)
    a.text(A / 2, B * 0.58, "RETURN TO BAR", "oswald", 2.5, "#ffffff", "c", A - 14, wght=600, track=0.5)
    m = mask(a, w, h)
    s.relief(-blur(m, 0.9, False) * 0.035)
    s.paint(m * ss(0.2, 0.55, s.noise(0.3, 681, 5, 0.7)), "#a48a55", 0.6, a=0.85)
    filth(s, 685, 0.6)
    into(S, s, x0, y0, 3)


# ---------------------------------------------------------------- smoke

def smoke(S):
    px = 184
    s = new("cig", px, "#d9d2c1", 0.92)
    y, x = np.mgrid[0:s.h, 0:s.w].astype(F) / px
    f, g = s.noise(0.03, 700, 3, 0.75), s.noise(0.3, 701, 5, 0.65)
    s.c *= (0.88 + 0.14 * f)[..., None]
    s.relief((s.noise(0.12, 702, 3) - 0.5) * 0.006)
    x += 0.02 * (g - 0.5)
    tip = ss(1.10, 1.085, x)
    r = np.random.default_rng(703)
    sp = T.specks(s.h, s.w, 420, 704, (0.8, 3.4), 2.5, False, 0.4)
    s.paint(tip, T.col("#c08a4a") * (0.82 + 0.3 * g)[..., None], 0.6)
    s.paint(sp * tip, "#8a5a28", 0.6, a=0.7)
    for q in (1.05, 1.015):
        s.paint(np.exp(-((x - q) / 0.008) ** 2), "#a5803a", 0.35, 0.6, 0.9)
    a = Art(s.w / px / MM, s.h / px / MM, px * MM, None, 3)
    for i in range(3):
        a.text(1.42 / MM, (0.18 + 0.53 * i) / MM, "CHAPLAIN", "oswald", 1.3, "#5b5344", "c", wght=500, ang=90)
    s.paint(mask(a, s.w, s.h), "#5b5344", a=0.7)
    # somebody's lips, somebody's fingers, and where it was ground out
    s.mul(ss(0.35, 0.0, x + 0.25 * g), "#8a6a40", 0.7)
    s.dirt(ss(0.4, 0.95, s.noise(0.5, 706, 5)), "#8a6f48", 0.6, 0.0, 707, 0.6)
    e = x + 0.22 * (g - 0.5) + 0.06 * (f - 0.5)
    s.mul(ss(1.55, 1.78, e), "#8a5a2c", 0.9)
    s.paint(ss(1.72, 1.80, e), "#191411", 0.95)
    s.paint(ss(1.80, 1.88, e) * ss(0.3, 0.7, f), "#8b857c", 0.95)
    k = strokes(s.h, s.w, [(T.curve(r, r.uniform(0.7, 1.8) * px, r.random() * s.h, math.pi / 2 + r.normal(0, 0.5), r.uniform(0.2, 0.7) * px, 0.4, 8), 2.0, float(r.uniform(0.4, 1.0))) for _ in range(26)], False)
    s.relief(blur(k, 2.0, False) * 0.05 - blur(k, 0.7, False) * 0.01)
    s.mul(k, "#8a7a5c", 0.5)
    into(S, s, *L["cig"][:2], 3)
    for name, c, seed in (("filter", "#c8b78f", 710), ("burnt", "#3a332b", 720)):
        cx, cy, R = L[name]
        n = 2 * R + 4
        s = Sheet(n, n, 230, c, 0.95, 0.0, False)
        q, an = polar(n)
        f = s.noise(0.02, seed, 3, 0.8)
        s.c *= (0.65 + 0.6 * f)[..., None]
        s.relief(f * 0.02)
        if name == "filter":
            s.mul(ss(0.85, 0.2, q + 0.3 * (s.noise(0.15, seed + 1, 3) - 0.5)), "#8a5a22", 0.75)
            s.paint(ss(0.93, 0.96, q), "#c08a4a", 0.7)
        else:
            t = T.specks(n, n, 160, seed + 2, (2.0, 7.0), 1.4, False, 0.3)
            s.paint(t, T.col("#7a4d22") * (0.5 + 0.7 * f)[..., None], 0.95, a=0.8)
            s.paint(ss(0.50, 0.75, s.noise(0.09, seed + 3, 4, 0.7)), "#a39d94", 0.98, a=0.8)
            s.paint(ss(0.92, 0.96, q), "#14100d", 0.95)
        into(S, s, cx - n // 2, cy - n // 2, 2)
    # ash: flakes, crumbs of charcoal, shreds of tobacco. Repeats
    s = new("ash", 128, "#6f6b66", 0.97, wrap=True)
    f, g, b = s.noise(0.035, 730, 3, 0.8), s.noise(0.16, 731, 5, 0.7), s.noise(0.9, 732, 4)
    s.c *= (0.42 + 0.55 * f + 0.40 * (g - 0.5) + 0.25 * b)[..., None]
    s.relief(g * 0.10 + f * 0.030)
    t = T.specks(s.h, s.w, 1500, 733, (1.5, 9.0), 2.2, True, 0.35)
    s.paint(ss(0.15, 0.4, t), T.col("#a7a299") * (0.6 + 0.5 * f)[..., None], 0.98)
    s.relief(t * 0.05)
    t = T.specks(s.h, s.w, 420, 734, (1.5, 7.0), 2.0, True, 0.5)
    s.paint(ss(0.15, 0.4, t), "#17130f", 0.95)
    s.relief(t * 0.05)
    t = T.hairs(s.h, s.w, 70, 735, (12, 60), (1.6, 3.4), True, curl=1.2)
    s.paint(t, T.col("#7b4e24") * (0.6 + 0.6 * f)[..., None], 0.9)
    s.relief(blur(t, 0.8) * 0.03)
    into(S, s, *L["ash"][:2], 3)


def matches(S):
    s = new("match", 184, "#c3a374", 0.85)
    g = s.noise(0.10, 740, 5, 0.75, (0.05, 6.0))
    s.c *= (0.66 + 0.5 * g)[..., None]
    s.relief(g * 0.010)
    s.dirt(ss(0.4, 1.0, s.noise(0.7, 741, 5)), "#6d5230", 0.5, 0.0, 742, 0.6)
    into(S, s, *L["match"][:2], 3)
    s = new("head", 184, "#6d2217", 0.9)
    f = s.noise(0.05, 745, 3, 0.8)
    s.c *= (0.6 + 0.65 * f)[..., None]
    s.relief(f * 0.03)
    into(S, s, *L["head"][:2], 3)
    s = new("char", 184, "#1c1714", 0.92)
    g, f = s.noise(0.12, 748, 5, 0.75, (0.1, 3.0)), s.noise(0.06, 749, 4, 0.8)
    s.c *= (0.5 + 0.9 * f)[..., None]
    x = np.linspace(0, 1, s.w, dtype=F)[None, :]
    s.paint(ss(0.24, 0.02, x + 0.10 * (f - 0.5)), "#8d6538", 0.9, a=0.95)          # where the flame stopped
    k = T.scratches(s.h, s.w, 60, 750, (12, 50), (0.8, 1.8), math.pi / 2, 0.25, 0.1, 1.5, False)
    s.relief(g * 0.03 - k * 0.03)
    s.paint(ss(0.55, 0.85, f) * ss(0.5, 0.9, x), "#77716a", 0.98, a=0.6)
    into(S, s, *L["char"][:2], 3)


# ---------------------------------------------------------------- food, of a kind

def food(S):
    # half a biscuit: the upper half of the disc, brand pressed in, holes against bubbles
    s = new("biscuit", 104, "#b57c3c", 0.88)
    A, B = s.w / 104 / MM, s.h / 104 / MM
    y, x = np.mgrid[0:s.h, 0:s.w].astype(F) / 104
    q = np.hypot(x - 2.25, y - 2.27) / 2.25
    f, g, b = s.noise(0.05, 760, 4, 0.75), s.noise(0.22, 761, 4, 0.6), s.noise(1.2, 762, 4)
    s.c *= (0.74 + 0.22 * f + 0.18 * g)[..., None]
    s.mul(np.clip(ss(0.55, 1.0, q) * 0.8 + 0.5 * (b - 0.45), 0, 1), "#7d4a1e", 0.75)
    a = Art(A, B, 104 * MM, None, 3)
    m = A / 2
    a.arc(m, m, 25.5, "SENSIBLE", "oswald", 6.2, "#ffffff", 90, 1.0, wght=700)
    a.arc(m, m, 13.0, "TEA BISCUIT", "oswald", 2.9, "#ffffff", 90, 0.4, wght=600)
    for i in range(-1, 14):
        t = math.radians(180 / 13 * i + 7)
        for r in (30.8,):
            a.oval(m + r * math.cos(t), m - r * math.sin(t), 0.8, fill="#ffffff")
    for i in range(7):
        t = math.radians(26 + 21.4 * i)
        a.oval(m + 19.5 * math.cos(t), m - 19.5 * math.sin(t), 0.75, fill="#ffffff")
    z = mask(a, s.w, s.h)
    s.relief(-blur(z, 1.4, False) * 0.07 + g * 0.05 + f * 0.012)
    s.mul(blur(z, 1.0, False), "#7a4a20", 0.6)
    e = np.exp(-((q - 0.94) / 0.025) ** 2)
    s.relief(e * 0.05)
    s.paint(ss(0.70, 0.84, s.noise(0.25, 763, 5, 0.7)) * ss(0.4, 0.8, f), "#d5a662", 0.95, a=0.7)
    t = T.specks(s.h, s.w, 260, 764, (0.8, 4.0), 3.0, False)
    s.paint(t, "#d9b173", 0.95, a=0.8)
    s.relief(t * 0.02)
    filth(s, 765, 0.8)
    into(S, s, *L["biscuit"][:2], 3)
    # its inside; crumbs of everything
    s = new("crumb", 104, "#b98949", 0.95)
    f, g = s.noise(0.05, 770, 4, 0.8), s.noise(0.20, 771, 4, 0.65)
    h = ss(0.55, 0.30, g) * 0.8 + ss(0.5, 0.2, f) * 0.35
    s.c *= (0.80 + 0.35 * f)[..., None]
    s.mul(h, "#5f3b18", 0.75)
    s.relief(-h * 0.09 + f * 0.02)
    into(S, s, *L["crumb"][:2], 3)
    # popcorn: skins of steam, brown where it caught
    s = new("popcorn", 184, "#e0d0a2", 0.60)
    f, b = s.noise(0.05, 776, 4, 0.7), s.noise(0.5, 777, 4)
    y, x = np.mgrid[0:s.h, 0:s.w].astype(F)
    wx, wy = (s.noise(0.16, 773, 3, 0.5) - 0.5) * 34, (s.noise(0.16, 774, 3, 0.5) - 0.5) * 34
    rng = np.random.default_rng(775)
    z = np.zeros((s.h, s.w), F)
    for i in range(34):          # bubbles that pushed each other aside
        q = s.w * rng.uniform(0.10, 0.24)
        d = ((x + wx - rng.uniform(0, s.w)) ** 2 + (y + wy - rng.uniform(0, s.h)) ** 2) / (q * q)
        z = np.maximum(z, np.sqrt(np.clip(1 - d, 0, 1)) * q / (0.24 * s.w))
    z = blur(z, 2.2, False)
    low = blur(ss(0.62, 0.15, z), 2.0, False)
    s.c *= (0.84 + 0.18 * z + 0.05 * f)[..., None]
    s.relief(z * 0.075 + f * 0.003)
    s.mul(low, "#c79a50", 0.55)
    s.mul(ss(0.62, 0.95, b), "#c79248", 0.40)
    s.paint(ss(0.88, 0.96, b) * ss(0.3, 0.6, f), "#5a3414", 0.7, a=0.6)
    s.dirt(ss(0.62, 1.0, s.noise(0.4, 778, 5, 0.7)), "#5a432c", 0.12, 0.15, 779, 0.8)
    s.litter(782, 0.3, 0.0)          # no hairs: every lobe wears the same patch
    into(S, s, *L["popcorn"][:2], 3)
    s = new("hull", 184, "#8c5414", 0.28)
    g = s.noise(0.25, 780, 4)
    s.c *= (0.55 + 0.8 * g)[..., None]
    s.relief(g * 0.03)
    into(S, s, *L["hull"][:2], 3)
    # crisp: a slice of potato, blistered, darker round the edge, the light side of grease
    s = new("crisp", 92, "#cf9d3f", 0.42)
    y, x = np.mgrid[0:s.h, 0:s.w].astype(F)
    q = np.hypot((x - s.w / 2) / (s.w / 2), (y - s.h / 2) / (s.h / 2))
    f, g, b = s.noise(0.05, 785, 4, 0.75), s.noise(0.30, 786, 3, 0.55), s.noise(1.0, 787, 5)
    bl = ss(0.62, 0.85, g)
    s.c *= (0.82 + 0.18 * f + 0.14 * b)[..., None]
    s.relief(bl * 0.09 + f * 0.010)
    s.mul(np.clip(ss(0.75, 1.02, q + 0.14 * (b - 0.5)) + bl * 0.30, 0, 1), "#9a5a1c", 0.75)
    s.paint(ss(0.72, 0.90, s.noise(0.5, 788, 5, 0.7)) * ss(0.35, 0.7, f), "#6e3a12", 0.6, a=0.6)
    t = T.specks(s.h, s.w, 240, 789, (0.7, 2.2), 2.0, False)
    s.paint(t, "#e2d8c0", 0.4, a=0.8)
    filth(s, 790, 0.6)
    into(S, s, *L["crisp"][:2], 3)
    # peanut: shell with its net, and the thing itself in its red skin
    s = new("peanut", 118, "#ad8450", 0.92)
    y, x = np.mgrid[0:s.h, 0:s.w].astype(F) / 118
    f, g = s.noise(0.04, 800, 4, 0.8), s.noise(0.4, 801, 4)
    wx, wy = x + 0.12 * (g - 0.5), y + 0.05 * np.sin(x * 7)
    v = np.abs(((wy / 0.242) % 1.0) - 0.5) * 2
    h = np.abs((((wx + 0.12 * (np.floor(wy / 0.242) % 2)) / 0.26) % 1.0) - 0.5) * 2
    z = np.maximum(ss(0.62, 1.0, v), 0.7 * ss(0.72, 1.0, h))
    s.c *= (0.60 + 0.35 * z + 0.24 * f)[..., None]
    s.relief(blur(z, 1.4, False) * 0.055 + f * 0.012)
    s.mul(1 - z, "#8a6234", 0.5)
    s.dirt(ss(0.4, 0.95, s.noise(0.7, 802, 5)), "#5f4527", 0.6, 0.0, 803, 0.6)
    into(S, s, *L["peanut"][:2], 3)
    s = new("kernel", 118, "#7c3a1f", 0.55)
    g = s.noise(0.12, 805, 5, 0.7, (0.4, 2.5))
    s.c *= (0.6 + 0.75 * g)[..., None]
    s.relief(g * 0.02)
    into(S, s, *L["kernel"][:2], 3)
    s = new("raisin", 184, "#2f1713", 0.42)
    a1 = np.abs(s.noise(0.24, 808, 3, 0.55) - 0.5) * 2
    f = s.noise(0.05, 809, 3, 0.7)
    s.c *= (0.55 + 1.1 * a1 + 0.2 * f)[..., None]
    s.relief(ss(0.0, 0.5, a1) * 0.08)
    s.paint(ss(0.55, 0.9, a1) * ss(0.4, 0.8, f), "#77543f", 0.75, a=0.45)
    filth(s, 810, 0.7)
    into(S, s, *L["raisin"][:2], 3)
    # teabag: wet paper, leaves behind it, a tide mark, the crimped seam
    s = new("teabag", 94, "#b08a58", 0.9)
    y, x = np.mgrid[0:s.h, 0:s.w].astype(F) / 94
    e = np.minimum(np.minimum(x, y), np.minimum(3.83 - x, 3.83 - y))
    f, g, b = s.noise(0.045, 815, 4, 0.8), s.noise(0.16, 816, 5, 0.7), s.noise(1.3, 817, 4)
    s.c *= (0.86 + 0.18 * f)[..., None]
    inn = ss(0.26, 0.42, e + 0.10 * (g - 0.5))
    s.mul(inn * np.clip(0.45 + 0.9 * (g - 0.35), 0, 1), "#4b2c13", 0.95)
    s.mul(ss(0.35, 0.9, b), "#8a5a28", 0.7)
    t = np.clip(1 - np.abs(b - 0.52) / 0.025, 0, 1)
    s.mul(t, "#5a3315", 0.6)
    dots = (np.sin(x * 2 * math.pi / 0.085) * np.sin(y * 2 * math.pi / 0.085)) > 0.62
    s.mul(T.blur(dots.astype(F), 0.6, False), "#4b2c13", 0.45)
    cr = (0.5 + 0.5 * np.cos(2 * math.pi * (x + y) / 0.14)) * ss(0.24, 0.20, e)
    s.relief(cr * 0.03 + inn * g * 0.10 + (b - 0.5) * 0.25 * inn)
    s.mul(cr, "#7a5930", 0.4)
    filth(s, 818, 0.9)
    into(S, s, *L["teabag"][:2], 3)
    # spilt tea, dried: the rim is above
    s = new("tea", 100, "#5d3a1c", 0.32)
    y = np.linspace(0, 1, s.h, dtype=F)[:, None] + 0.05 * (s.noise(0.4, 820, 4) - 0.5)
    g = s.noise(0.3, 821, 5, 0.65)
    s.c *= (0.70 + 0.5 * g)[..., None]
    s.mul(np.exp(-(y / 0.05) ** 2) + 0.7 * np.exp(-((y - 0.16) / 0.03) ** 2) + 0.4 * np.exp(-((y - 0.33) / 0.04) ** 2), "#2a1709", 0.85)
    s.r = np.clip(0.30 + 0.3 * g, 0, 1)
    s.dirt(ss(0.35, 0.9, s.noise(0.5, 822, 5)), "#4a3a28", 0.5, 0.35, 823, 0.7)
    s.litter(824, 1.5, 0.0)
    into(S, s, *L["tea"][:2], 3)


# ---------------------------------------------------------------- paper and wood

def desk(S):
    # pencil, once round, point on the right
    x0, y0, x1, y1 = L["pencil"]
    s = new("pencil", 100, "#b8841f", 0.36)
    w, h = s.w, s.h
    k = 6
    y, x = np.mgrid[0:h, 0:w].astype(F)
    u = (y / h * k) % 1.0
    edge = np.minimum(u, 1 - u)
    b, f = s.noise(1.0, 830, 5), s.noise(0.05, 831, 4, 0.75)
    s.c *= (0.80 + 0.25 * b)[..., None]
    a = Art(w / 100 / MM, h / 100 / MM, 100 * MM, None, 3)
    fl = h / 100 / MM / k
    a.text(26, fl * 1 + 0.75, "MOORSIDE EDUCATION COMMITTEE", "oswald", 2.15, "#ffffff", "l", wght=600, track=0.7)
    a.text(118, fl * 1 + 0.55, "HB", "oswald", 2.6, "#ffffff", "l", wght=700, track=0.4)
    a.text(26, fl * 4 + 0.75, "PROPERTY OF THE ABOVE.  NOT TO BE TAKEN HOME", "oswald", 2.15, "#ffffff", "l", wght=600, track=0.5)
    m = mask(a, w, h) * ss(0.12, 0.45, s.noise(0.5, 832, 5, 0.7))
    s.relief(-blur(m, 0.7, False) * 0.012)
    s.paint(m, "#2a2119", 0.5, a=0.9)
    s.paint(ss(0.10, 0.02, edge) * ss(0.45, 0.75, f * 0.6 + b * 0.5), "#c5a476", 0.8, a=0.9)
    # chewed, left end: the paint has come off in tooth marks
    r = np.random.default_rng(833)
    it = [(float(12 + 150 * r.random() ** 1.2), float(r.random() * h), float(r.uniform(6, 13))) for _ in range(30)]
    z = blobs(h, w, it, 834, 0.25)
    s.relief(-z * 0.055)
    q = ss(0.15, 0.4, z) * ss(0.25, 0.6, f + 0.25)
    s.paint(q, T.col("#b08f60") * (0.7 + 0.5 * f)[..., None], 0.9, a=0.95, flat=0.2)
    s.mul(np.clip(blur(q, 2.0, False) - q, 0, 1), "#2b1d10", 0.7)
    kk = T.scratches(h, w, 260, 835, (10, 160), (0.5, 1.2), 0.0, 0.5, 0.1, 2.0, False)
    s.paint(kk, "#d0a860", 0.6, a=0.5)
    filth(s, 836, 0.7)
    into(S, s, x0, y0, 3)
    # sharpened end: wood, then lead
    s = new("lead", 212, "#c09a68", 0.85)
    g, f = s.noise(0.10, 840, 5, 0.75, (0.08, 5.0)), s.noise(0.05, 841, 4, 0.8)
    x = np.linspace(0, 1, s.w, dtype=F)[None, :] * np.ones((s.h, 1), F)
    y = np.linspace(0, 1, s.h, dtype=F)[:, None]
    s.c *= (0.72 + 0.42 * g)[..., None]
    s.relief(g * 0.008)
    sc = 0.05 + 0.055 * np.abs(np.cos(y * 6 * math.pi))
    s.paint(ss(sc + 0.012, sc - 0.004, x), "#b8841f", 0.36)
    s.paint(ss(0.60, 0.63, x + 0.03 * (g - 0.5)), T.col("#2c2b2d") * (0.7 + 0.6 * f)[..., None], 0.34, 0.45)
    s.mul(ss(0.30, 0.60, x) * f, "#6a5a48", 0.5)
    into(S, s, *L["lead"][:2], 3)
    # raffle ticket
    x0, y0, x1, y1 = L["ticket"]
    w, h = (x1 - x0) / 100, (y1 - y0) / 100
    a = Art(w / MM, h / MM, 100 * MM, "#b9695c")
    BK = "#231917"
    a.text(5, 3.0, "THURSDAY CLUB", "oswald", 3.4, BK, "l", 33, wght=600)
    a.text(5, 8.2, "GRAND DRAW", "oswald", 2.6, BK, "l", 33, wght=500)
    a.text(5, 13.0, "1st PRIZE: A HAM", "oswald", 2.2, BK, "l", 33, wght=500)
    a.text(5, 17.0, "(CLAIMED)", "oswald", 2.2, BK, "l", 33, wght=500)
    a.text(44.5, 5.4, "114", "typeb", 9.0, "#1f2c52", "c", 12)
    a.line([(38.2, 0), (38.2, h / MM)], "#e0c4b4", 0.5)
    into(S, worn(a.done(), w, h, 100, 845, gloss=0.85, paper="#c49a8c", rub=0.10, corner=0.4, scuff=1.0), x0, y0, 3)
    # receipt
    x0, y0, x1, y1 = L["receipt"]
    w, h = (x1 - x0) / 64, (y1 - y0) / 64
    a = Art(w / MM, h / MM, 64 * MM, "#d5cfc0", 3)
    BK = "#3b3842"
    A = w / MM
    a.text(A / 2, 4, "DALE'S HOBBY HOLE", "typeb", 3.4, BK, "c", A - 6)
    a.text(A / 2, 9.5, "ASHFIELD ROAD IND. EST.", "typeb", 2.3, BK, "c", A - 8)
    y = 17.0
    for t, v in (("GLUE", "2.49"), ("GLUE", "2.49"), ("GLUE", "2.49"), ("PLASTERS", "1.20"), ("GLUE", "2.49")):
        a.text(4, y, t, "typeb", 3.0, BK, "l")
        a.text(A - 4, y, v, "typeb", 3.0, BK, "r")
        y += 6.0
    a.line([(4, y), (A - 4, y)], BK, 0.4)
    a.text(4, y + 3, "TOTAL", "typeb", 4.0, BK, "l")
    a.text(A - 4, y + 3, "11.16", "typeb", 4.0, BK, "r")
    a.text(4, y + 11, "CASH", "typeb", 3.0, BK, "l")
    a.text(A - 4, y + 11, "11.00", "typeb", 3.0, BK, "r")
    a.text(4, y + 17, "OWES", "typeb", 3.0, BK, "l")
    a.text(A - 4, y + 17, "0.16", "typeb", 3.0, BK, "r")
    a.text(A / 2, y + 26, "NO REFUNDS", "typeb", 3.4, BK, "c", A - 8)
    a.text(A / 2, y + 31.5, "NO RETURNS", "typeb", 3.4, BK, "c", A - 8)
    a.text(A / 2, y + 37, "NO LEANING", "typeb", 3.4, BK, "c", A - 8)
    s = worn(a.done(), w, h, 64, 850, gloss=0.9, paper="#cfc8b6", rub=0.05, corner=0.3, scuff=0.8, dirt=0.8)
    s.mul(np.exp(-((np.arange(s.w) - s.w * 0.93) / 7.0) ** 2)[None, :] * np.ones((s.h, 1)), "#b06a5a", 0.5)          # the roll was nearly finished
    into(S, s, x0, y0, 3)
    # rubber in its sleeve
    x0, y0, x1, y1 = L["rubber"]
    w, h = (x1 - x0) / 118, (y1 - y0) / 118
    A, B = w / MM, h / MM
    a = Art(A, B, 118 * MM, "#26415c", 3)
    a.rect(0, 0, A, 4.2, "#c9bfa4")
    a.rect(0, B - 4.2, A, 4.2, "#a13326")
    a.text(A / 2, 7.0, "ERRATUM", "oswald", 6.4, "#d6ccb2", "c", A - 6, wght=700, track=0.5)
    a.text(A / 2, 16.2, "removes most of it", "barlow", 2.6, "#d6ccb2", "c", A - 6, wght=500)
    into(S, worn(a.done(), w, h, 118, 855, gloss=0.55, paper="#c3b89d", rub=0.18, corner=0.4, scuff=1.4), x0, y0, 3)
    s = new("rubber_body", 100, "#b9ad9a", 0.9)
    f, g = s.noise(0.05, 858, 4, 0.75), s.noise(0.4, 859, 5, 0.65)
    s.c *= (0.85 + 0.18 * f)[..., None]
    s.dirt(ss(0.3, 0.8, g), "#4f4a48", 0.75, -0.2, 860, 0.4)
    k = T.scratches(s.h, s.w, 60, 861, (20, 90), (1.0, 4.0), 0.3, 0.4, 0.3, 1.6, False)
    s.paint(k, "#4a4648", 0.6, a=0.5)
    s.relief(f * 0.01 - k * 0.01)
    into(S, s, *L["rubber_body"][:2], 3)
    # the piece that has been missing: sky
    x0, y0, x1, y1 = L["puzzle"]
    s = new("puzzle", 133, "#7f9aa8", 0.35)
    v = np.linspace(0, 1, s.h, dtype=F)[:, None]
    n = noise(s.h, s.w, 90, 865, 5, 0.55, (0.5, 1.6), False)
    s.c = T.col("#5f87a3") * (1 - v[..., None]) + T.col("#a9b9b8") * v[..., None]
    s.paint(ss(0.55, 0.85, n), "#d8d3c2", a=0.8)
    a = Art(20, 20, s.w / 20, None, 3)
    pigeon(a, 14.6, 13.2, 5.2)
    s.paint(mask(a, s.w, s.h), "#4a4a4c", a=0.95)
    q = noise(s.h, s.w, 3.0, 866, 2, 0.6, wrap=False)
    s.relief((np.sin(np.arange(s.w) / 1.6)[None, :] * np.sin(np.arange(s.h) / 1.6)[:, None]).astype(F) * 0.004 + q * 0.002)
    filth(s, 867, 0.8)
    into(S, s, x0, y0, 3)
    s = new("puzzle_back", 100, "#8a8478", 0.95)
    p = T.piece("Cardboard005", 12.8, s.w, s.h, 100, wrap=False)
    l = T.lum(p["diff"])
    s.c *= (0.5 + 0.5 * l / l.mean())[..., None]
    s.n = p["nor"] * 0.6
    filth(s, 869, 0.8)
    into(S, s, *L["puzzle_back"][:2], 3)
    # cork, the wine below
    x0, y0, x1, y1 = L["cork"]
    s = new("cork", 76, "#b78a5a", 0.93, wrap="u")
    w, h = s.w, s.h
    f, g = s.noise(0.06, 870, 4, 0.8), s.noise(0.35, 871, 5, 0.65, (0.6, 1.4))
    s.c *= (0.72 + 0.25 * f + 0.25 * g)[..., None]
    pits = ss(0.74, 0.90, s.noise(0.16, 872, 4, 0.65, (1.8, 0.7)))
    s.paint(pits, "#4b3018", 0.95, a=0.85)
    s.relief(-pits * 0.05 + f * 0.012)
    a = Art(w / 76 / MM, h / 76 / MM, 76 * MM, None, 3)
    for i in range(2):
        cx = w / 76 / MM * (0.25 + 0.5 * i)
        a.text(cx, 9.0, "MIS EN BOUTEILLE", "oldb", 2.9, "#ffffff", "c", 32)
        a.text(cx, 15.0, "AU GARAGE", "oldb", 4.2, "#ffffff", "c", 30)
        a.oval(cx, 27.0, 5.0, 5.0, None, "#ffffff", 0.6)
        a.text(cx, 25.2, "2009", "oldb", 3.2, "#ffffff", "c", 8.6)
    m = mask(a, w, h) * ss(0.18, 0.5, s.noise(0.3, 873, 5, 0.7))
    s.paint(m, "#2d1c10", 0.95, a=0.85)
    v = np.linspace(0, 1, h, dtype=F)[:, None] * np.ones((1, w), F)
    t = v + 0.16 * (g - 0.5) + 0.08 * (s.noise(0.9, 874, 3) - 0.5)
    s.mul(ss(0.76, 0.86, t), "#5a2030", 0.85)
    s.mul(np.exp(-((t - 0.80) / 0.02) ** 2), "#3a1220", 0.6)
    filth(s, 875, 0.7)
    into(S, s, x0, y0, 3)
    cx, cy, R = L["cork_end"]
    n = 2 * R + 4
    s = Sheet(n, n, R / 0.77, "#8a5a44", 0.9, 0.0, False)
    q, an = polar(n)
    f, g = s.noise(0.05, 880, 4, 0.8), s.noise(0.25, 881, 5, 0.65)
    s.c *= (0.6 + 0.6 * f)[..., None]
    s.mul(ss(0.25, 0.8, g + 0.3 * q), "#4a1524", 0.85)
    s.relief(-ss(0.66, 0.85, g) * 0.05 + f * 0.012)
    into(S, s, cx - n // 2, cy - n // 2, 2)


# ---------------------------------------------------------------- batteries, glass, plastic, rest

def cells(S):
    x0, y0, x1, y1 = L["aa"]
    w, h = (x1 - x0) / 102.0, (y1 - y0) / 102.0
    s = worn(room("cell_aa"), w, h, 102, 900, gloss=0.40, paper="#8f8b82", rub=0.22, corner=0.05, scuff=1.6, dirt=1.3)
    # it has been here since the last game that needed it: rust from the ends, a brown run
    f, g = s.noise(0.05, 901, 4, 0.75), s.noise(0.5, 902, 6, 0.7)
    v = np.linspace(0, 1, s.h, dtype=F)[:, None] * np.ones((1, s.w), F)
    m = ss(0.80, 1.0, v + 0.30 * (g - 0.5)) + ss(0.10, 0.0, v + 0.14 * (g - 0.5))
    s.paint(np.clip(m, 0, 1) * ss(0.15, 0.5, f), T.col("#7a4122") * (0.55 + 0.7 * f)[..., None], 0.9, 0.1, 0.92)
    s.relief(m * f * 0.02)
    s.paint(ss(0.93, 1.0, v + 0.10 * (g - 0.5)) * ss(0.3, 0.6, f), "#b9c4b2", 0.95, 0.0, 0.8)
    into(S, s, x0, y0, 3)
    x0, y0, x1, y1 = L["aaa"]
    w, h = (x1 - x0) / 101.0, (y1 - y0) / 101.0
    A, B = w / MM, h / MM
    GR, BK = "#86b52b", "#1b1a18"
    a = Art(A, B, 101 * MM, BK, 3)
    a.rect(0, 0, A, 12.4, GR)
    a.rect(0, 12.4, A, 0.7, "#c9962c")
    a.text(A * 0.5, 2.6, "+", "oswald", 3.4, BK, "c", wght=700)
    a.text(A * 0.5, 8.0, "HEAVYISH DUTY", "oswald", 2.2, BK, "c", A * 0.62, wght=600)
    a.text(A * 0.42, 25.2, "KAPUT", "anton", 7.2, GR, "c", 25, ang=90)
    a.text(A * 0.72, 26.6, "AAA  1.5 V  DO NOT CHARGE", "oswald", 1.9, "#b9b19b", "c", 25, ang=90, wght=500)
    s = worn(a.done(), w, h, 101, 905, gloss=0.38, paper="#8f8b82", rub=0.14, corner=0.05, scuff=1.3, dirt=0.9)
    into(S, s, x0, y0, 3)
    s = new("crust", 128, "#c3cbb6", 0.95)
    f, g = s.noise(0.05, 910, 4, 0.8), s.noise(0.22, 911, 5, 0.7)
    s.c *= (0.62 + 0.45 * f)[..., None]
    s.mul(ss(0.45, 0.85, g), "#5f9c86", 0.75)
    s.mul(ss(0.72, 0.95, s.noise(0.3, 912, 5, 0.7)), "#8a5a30", 0.75)
    s.relief(f * 0.06 + g * 0.08)
    into(S, s, *L["crust"][:2], 3)


def rest(S):
    # marble, once round x from pole to pole: two twisted ribbons in green glass
    s = new("marble", 100, "#2c3f38", 0.10, wrap="u")
    w, h = s.w, s.h
    x, y = np.arange(w)[None, :] / w, np.linspace(0, 1, h)[:, None]
    n = s.noise(0.6, 920, 4)
    t = (x + 0.55 * (y - 0.5) + 0.05 * (n - 0.5)) * 2 * math.pi
    s.c *= (0.55 + 0.9 * (0.5 + 0.5 * np.cos(2 * t + 1.0)))[..., None]
    for ph, c, k in ((0.0, "#c8bfa2", 0.34), (0.42, "#b0481f", 0.22), (math.pi, "#24507e", 0.42), (math.pi + 0.5, "#c9a23a", 0.16)):
        d = np.abs((t - ph + math.pi) % (2 * math.pi) - math.pi)
        s.paint(ss(k, k * 0.45, d + 0.10 * (n - 0.5)), T.col(c) * (0.75 + 0.4 * n)[..., None], a=0.95)
    b = T.specks(h, w, 24, 921, (0.8, 2.2), 1.5, "u")
    s.paint(b, "#dfe6dd", a=0.6)
    k = T.scratches(h, w, 120, 922, (6, 60), (0.5, 1.0), None, 0.4, 0.1, 2.0, "u")
    s.paint(k, "#aab0a4", 0.5, a=0.5)
    s.paint(ss(0.72, 0.9, s.noise(0.4, 923, 6, 0.7)), "#8a8270", 0.6, a=0.4)
    s.litter(924, 0.8, 0.5)
    into(S, s, *L["marble"][:2], 3)
    # a pill nobody admits to
    cx, cy, R = L["pill"]
    n = 2 * R + 4
    s = Sheet(n, n, R / 0.32, "#c9c2ae", 0.72, 0.0, False)
    q, an = polar(n)
    a = Art(10, 10, n / 10, None, 3)
    a.rect(0.6, 4.75, 8.8, 0.5, "#ffffff")
    a.text(5, 1.9, "50", "oswald", 1.9, "#ffffff", "c", wght=600)
    a.text(5, 6.2, "50", "oswald", 1.9, "#ffffff", "c", wght=600)
    m = mask(a, n, n)
    f = s.noise(0.02, 930, 3, 0.8)
    s.c *= (0.86 + 0.14 * f)[..., None]
    s.relief(-blur(m, 1.0, False) * 0.03 - ss(0.80, 1.0, q) * 0.05)
    s.mul(blur(m, 0.8, False), "#8a7a60", 0.55)
    filth(s, 931, 0.7)
    into(S, s, cx - n // 2, cy - n // 2, 2)
    # black plastic
    s = new("nylon", 100, "#23211f", 0.42)
    f, g = s.noise(0.05, 935, 3, 0.75), s.noise(0.7, 936, 5)
    s.c *= (0.7 + 0.6 * g)[..., None]
    k = T.scratches(s.h, s.w, 90, 937, (10, 120), (0.5, 1.2), None, 0.4, 0.1, 2.0, False)
    s.paint(k, "#6b655c", 0.6, a=0.6)
    s.r = np.clip(s.r + 0.25 * (g - 0.4), 0.2, 0.9)
    s.relief(f * 0.004)
    into(S, s, *L["nylon"][:2], 3)
    # thread, lint
    s = new("thread", 128, "#a49b8a", 0.95)
    k = T.hairs(s.h, s.w, 240, 940, (60, 280), (1.0, 2.0), False, curl=0.4)
    f = s.noise(0.04, 941, 3, 0.8, (0.4, 3.0))
    s.c *= (0.40 + 0.5 * f)[..., None]
    s.paint(k, "#b8ae9b", 0.95, a=0.8)
    s.relief(blur(k, 0.7, False) * 0.03)
    into(S, s, *L["thread"][:2], 3)
    # what the dust of nineteen years is made of. Repeats
    s = new("dust", 129, "#6f6a62", 0.98, wrap=True)
    f, g = s.noise(0.04, 945, 4, 0.8), s.noise(0.5, 946, 5, 0.65)
    s.c *= (0.42 + 0.35 * f + 0.5 * g)[..., None]
    for i, (c, a) in enumerate((("#4a4640", 0.8), ("#8f897d", 0.8), ("#aaa396", 0.75), ("#5c5a63", 0.7))):
        k = T.hairs(s.h, s.w, 420, 950 + i, (30, 170), (0.7, 1.5), True, curl=3.2)
        s.paint(k, c, 0.98, a=a)
        s.relief(blur(k, 0.8) * 0.02)
    k = T.hairs(s.h, s.w, 10, 956, (120, 300), (1.4, 2.0), True, curl=1.4)
    s.paint(k, "#2a1d14", 0.6, a=0.9)
    k = T.hairs(s.h, s.w, 7, 957, (60, 160), (1.8, 2.4), True, curl=1.4)
    s.paint(k, "#8c2f28", 0.9, a=0.9)
    t = T.specks(s.h, s.w, 160, 958, (0.8, 4.0), 2.5, True)
    s.paint(t, "#b7a27a", 0.95, a=0.85)
    s.relief(g * 0.10 + t * 0.02)
    into(S, s, *L["dust"][:2], 3)
    # teeth that belong to somebody, and what they stand in
    s = new("tooth", 128, "#cdbf9c", 0.16)
    v = np.linspace(0, 1, s.h, dtype=F)[:, None] * np.ones((1, s.w), F)
    f, g = s.noise(0.05, 960, 3, 0.7), s.noise(0.35, 961, 5, 0.6)
    s.c *= (0.84 + 0.2 * g)[..., None]
    s.mul(ss(0.45, 0.0, v), "#a8803e", 0.75)
    s.paint(ss(0.80, 1.0, v), "#a7a596", 0.12, a=0.6)
    s.mul(ss(0.70, 0.90, s.noise(0.3, 962, 6, 0.7, (2.0, 0.6))), "#7a5528", 0.55)
    s.relief((s.noise(0.25, 963, 2, 0.5, (0.3, 2.0)) - 0.5) * 0.010)
    into(S, s, *L["tooth"][:2], 3)
    s = new("gum", 128, "#9c4b44", 0.22)
    f, g = s.noise(0.06, 965, 3, 0.7), s.noise(0.5, 966, 5)
    s.c *= (0.72 + 0.45 * g)[..., None]
    k = strokes(s.h, s.w, [(T.curve(np.random.default_rng(970 + i), (i * 37) % s.w, (i * 53) % s.h, i * 1.9, 50, 1.2, 9), 1.0, 0.7) for i in range(26)], False)
    s.paint(k, "#6d221e", 0.3, a=0.5)
    s.relief(ss(0.6, 0.9, f) * -0.0025 + g * 0.012)
    into(S, s, *L["gum"][:2], 3)
    # a fly: hind part with its bands above, chest and an eye below
    x0, y0, x1, y1 = L["fly"]
    s = Sheet(250, 250, 357, "#1f1d1c", 0.42, 0.1, False)
    y, x = np.mgrid[0:250, 0:250].astype(F)
    f = s.noise(0.015, 980, 3, 0.8)
    up = y < 125
    bnd = 0.5 + 0.5 * np.cos(2 * math.pi * y / 25.0)
    c = T.col("#39372f") * (0.55 + 0.9 * bnd)[..., None]
    s.c = np.where(up[..., None], c, s.c)
    s.paint(ss(0.55, 0.85, s.noise(0.10, 981, 4)) * up, "#7c7657", 0.5, 0.2, 0.5)
    lf = (~up) & (x < 125)
    st = 0.5 + 0.5 * np.cos(2 * math.pi * x / 31.0)
    s.c = np.where(lf[..., None], T.col("#2d2c2c") * (0.6 + 1.1 * st)[..., None], s.c)
    ey = (~up) & (x >= 125)
    X, Y = (x - 125) / 9.0, (y - 125) / 7.8
    hx = np.cos(2 * math.pi * X) + np.cos(math.pi * (X + Y)) + np.cos(math.pi * (X - Y))
    s.c = np.where(ey[..., None], T.col("#5a1a12") * (0.6 + 0.22 * (hx + 1.2))[..., None], s.c)
    s.r = np.where(ey, 0.22, s.r)
    s.relief(np.where(up, bnd * 0.02, 0).astype(F) + np.where(ey, blur(hx.astype(F), 0.8, False) * 0.003, 0).astype(F))
    k = T.hairs(250, 250, 190, 982, (6, 22), (0.7, 1.2), False, curl=0.4)
    s.paint(k * ~ey, "#0c0a09", 0.6, a=0.9)
    s.c *= (0.8 + 0.4 * f)[..., None]
    s.paint(ss(0.70, 0.9, s.noise(0.2, 983, 5, 0.7)), "#77705f", 0.95, a=0.5)
    into(S, s, x0, y0, 3)
    s = new("wing", 357, "#8d8672", 0.22)
    w, h = s.w, s.h
    g = s.noise(0.2, 985, 4)
    s.c *= (0.75 + 0.4 * g)[..., None]
    v = [([(0, 0.45 * h), (0.35 * w, 0.18 * h), (0.75 * w, 0.10 * h), (w, 0.22 * h)], 2.6, 1.0), ([(0, 0.5 * h), (0.4 * w, 0.36 * h), (w, 0.40 * h)], 1.8, 0.9), ([(0, 0.5 * h), (0.4 * w, 0.55 * h), (0.9 * w, 0.72 * h)], 1.7, 0.9),
         ([(0, 0.55 * h), (0.3 * w, 0.75 * h), (0.7 * w, 0.95 * h)], 1.5, 0.8), ([(0.45 * w, 0.17 * h), (0.47 * w, 0.37 * h), (0.44 * w, 0.56 * h)], 1.3, 0.8), ([(0.70 * w, 0.38 * h), (0.68 * w, 0.64 * h)], 1.3, 0.8)]
    k = strokes(h, w, v, False)
    s.paint(k, "#2c2418", 0.4, a=0.9)
    s.relief(blur(k, 0.7, False) * 0.008)
    into(S, s, *L["wing"][:2], 3)


def late(S):
    """Three wires, their copper, and the label of a teabag."""
    for i, c in enumerate(("#6a3d1e", "#2b4a7c", "#3f7a36")):
        x0, y0, x1, y1 = L["wires"][i]
        s = Sheet(x1 - x0, y1 - y0, 94, c, 0.42, 0.0, False)
        if i == 2:
            x = np.mgrid[0:s.h, 0:s.w][1] / s.w
            s.paint(ss(0.30, 0.34, x) * ss(0.70, 0.66, x), "#c9b23a", 0.42)
        f, g = s.noise(0.05, 1200 + i, 3, 0.7), s.noise(0.5, 1210 + i, 4)
        s.c *= (0.72 + 0.5 * g)[..., None]
        s.paint(ss(0.62, 0.9, f), "#2a241d", 0.8, a=0.5)
        s.relief(f * 0.01)
        into(S, s, x0, y0, 3)
    x0, y0, x1, y1 = L["strands"]
    s = Sheet(x1 - x0, y1 - y0, 125, "#b0673a", 0.32, 0.9, False)
    y, x = np.mgrid[0:s.h, 0:s.w].astype(F)
    k = 0.5 + 0.5 * np.cos(2 * math.pi * (y + 0.18 * x) / 7.5)
    s.c *= (0.35 + 0.85 * k)[..., None]
    s.paint(ss(0.62, 0.85, s.noise(0.2, 1221, 4)), "#3d2a1c", 0.7, 0.3, 0.7)
    s.relief(k * 0.02)
    into(S, s, x0, y0, 3)
    x0, y0, x1, y1 = L["tag"]
    w, h = (x1 - x0) / 124, (y1 - y0) / 124
    a = Art(w / MM, h / MM, 124 * MM, "#d8cda9", 3)
    A = w / MM
    a.rect(0, 0, A, 3.0, "#7c2a22")
    a.rect(0, h / MM - 1.2, A, 1.2, "#7c2a22")
    a.text(A / 2, 4.6, "ADEQUATE", "slab", 4.4, "#7c2a22", "c", A - 3)
    a.text(A / 2, 10.0, "TEA", "slab", 3.6, "#7c2a22", "c", A - 6)
    a.text(A / 2, 14.6, "LEAVE IN UNTIL SORRY", "oswald", 1.9, "#3b2c22", "c", A - 3, wght=500)
    into(S, worn(a.done(), w, h, 124, 1230, gloss=0.85, paper="#c9bd9c", rub=0.12, corner=0.3, scuff=1.0), x0, y0, 3)
    # fluff, and single threads of it
    s = new("lint", 128, "#978d80", 0.98)
    f, g = s.noise(0.03, 1240, 3, 0.8), s.noise(0.35, 1241, 4)
    s.c *= (0.62 + 0.22 * f + 0.42 * g)[..., None]
    for c, n, seed in (("#544c43", 260, 1242), ("#c9c0b1", 420, 1243), ("#e0d8c9", 90, 1244)):
        k = T.hairs(s.h, s.w, n, seed, (18, 70), (0.6, 1.3), False, curl=1.1)
        s.paint(k, c, 0.98, a=0.75)
        s.relief(blur(k, 0.6, False) * 0.02)
    k = T.hairs(s.h, s.w, 3, 1245, (60, 120), (1.0, 1.5), False, curl=0.8)
    s.paint(k, "#7d2a26", 0.95, a=0.9)
    into(S, s, *L["lint"][:2], 3)
    for i, c in enumerate(("#b5aa98", "#7d2a26", "#3a4a66", "#2a211a")):
        x0, y0, x1, y1 = L["fibre"][i]
        s = Sheet(x1 - x0, y1 - y0, 128, c, 0.9 if i < 3 else 0.5, 0.0, False)
        s.c *= (0.75 + 0.5 * s.noise(0.08, 1250 + i, 3))[..., None]
        into(S, s, x0, y0, 2)


def main():
    S = Sheet(W, W, 128, "#5b5247", 0.8, wrap=False)
    CU, BR = "#7a4526", "#a07c36"
    for i, (fn, c, r) in enumerate(((penny_front, CU, 15.4), (penny_back, CU, 15.4), (wash_front, BR, 12.4), (wash_back, BR, 12.4))):
        struck(S, L["coins"][i], r, fn, c, 400 + 20 * i)
    cap(S)
    bare(S, "mill", "#8a5a30", 480, 0.45, 0.85, 0.25, "#2c1c10", 128, 7.0)
    bare(S, "tin", "#a3a097", 484, 0.36, 0.92, 0.22)
    bare(S, "rust", "#8a6a50", 488, 0.6, 0.6, 1.0)
    bare(S, "brass", "#a8823a", 492, 0.32, 0.92, 0.25, "#4a4a2c")
    games(S)
    smoke(S)
    matches(S)
    food(S)
    desk(S)
    cells(S)
    rest(S)
    late(S)
    S.save("floor_litter", 91)


assert armchair

if __name__ == "__main__":
    main()
    for a in sys.argv:
        if a.startswith("--look="):
            T.lit("floor_litter").save(a.split("=", 1)[1], quality=90)
