"""The last finds under the table: a record that lay on the radiator, a poster for a race that was postponed, magazines, a steel rule, a torch, playing cards.

  .cache/venv/Scripts/python.exe tools/blender/floor/art_finds.py [finds mags poster2] [--look=picture.jpg]       (after photo.py in Blender)
Millimetres of the real thing; 1 mm = 0.064 m of the game. All titles, firms and prices are made up.
"""
import math
import os
import sys

import numpy as np

import tex as T
from atlas import FINDS, MAGS, POSTER
from tex import Sheet, blur, ss, strokes
import paintkit as K
from paintkit import Art
from art_books import crease, edges, into, worn
from art_card import scrawl
from paint_boxes import barcode
import paint_paper as P

F = np.float32
MM = T.MM
W = 2048
PHOTO = os.path.join(T.ROOT, ".cache", "floor", "photo")
INK, CREAM, RED = "#1b1a18", "#e2d6b6", "#a52a18"
BIRO, PEN = "#1c2c66", "#1d1c22"


def size(box, px):
    return (box[2] - box[0]) / px, (box[3] - box[1]) / px


def ink(a, w, h):
    """Drawing in black on white as a mask 0..1."""
    return 1 - T.lum(K.arr(a.done().convert("RGB").resize((w, h), K.Image.LANCZOS)))


# ---------------------------------------------------------------- the steel rule

def rule():
    """BRUNT No. 30: centimetres above, inches below, a hole to hang it up by. Etched, the black worn out of the first ten centimetres."""
    x0, y0, x1, y1 = FINDS["rule"]
    w, h, px = x1 - x0, y1 - y0, 100.0
    s = Sheet(w, h, px, "#8d8a84", 0.33, 0.92, wrap=False)
    # ground lengthwise
    s.c *= (0.90 + 0.13 * s.noise(4.0, 1, 5) + 0.10 * (s.noise(0.05, 2, 3, 0.8, (0.35, 60.0)) - 0.5))[..., None]
    s.relief(s.noise(0.05, 3, 3, 0.8, (0.35, 90.0)) * 0.006)
    a = Art(320, 30, w / 320, "#ffffff", 2)
    for i in range(301):
        L = 5.6 if i % 10 == 0 else 4.2 if i % 5 == 0 else 2.7
        a.rect(i - 0.09 + (0.35 if i == 0 else 0), 0, 0.22, L, "#000000")
        if i % 10 == 0 and i:
            a.text(i - 0.7, 6.0, str(i // 10), "oswald", 3.1, "#000000", "r", wght=500)
    for i in range(12 * 16 - 3):
        x = i * 25.4 / 16
        L = 5.6 if i % 16 == 0 else 4.4 if i % 8 == 0 else 3.4 if i % 4 == 0 else 2.5 if i % 2 == 0 else 1.7
        a.rect(x - 0.09 + (0.35 if i == 0 else 0), 30 - L, 0.22, L, "#000000")
        if i % 16 == 0 and i:
            a.text(x - 0.9, 20.6, str(i // 16), "oswald", 3.1, "#000000", "r", wght=500)
    a.text(3.2, 6.2, "mm", "oswald", 1.9, "#000000", "l", wght=400)
    a.text(3.2, 21.6, "INCHES", "oswald", 1.7, "#000000", "l", wght=400, track=0.15)
    a.text(116, 12.4, "BRUNT", "slab", 5.0, "#000000", "l", fit=26)
    a.text(147, 12.5, "No. 30  STAINLESS, SO FAR", "oswald", 2.2, "#000000", "l", wght=500, track=0.2)
    a.text(147, 15.9, "MADE IN MOORSIDE.  ACCURATE WITHIN REASON.", "oswald", 1.5, "#000000", "l", wght=400, track=0.2)
    m = ink(a, w, h)
    X = np.mgrid[0:h, 0:w][1].astype(F) / px
    n2, n1 = s.noise(0.09, 4, 4, 0.75), s.noise(1.4, 5, 5, 0.65)
    hold = 1 - ss(5.2, 1.0, X) * ss(0.25, 0.75, n2) * 0.9 - ss(0.62, 0.85, n1) * ss(0.35, 0.7, n2) * 0.7
    s.relief(-m * 0.010)
    s.paint(m * np.clip(hold, 0, 1), "#151412", 0.62, 0.15, 0.96)
    # scalpel cuts from being the edge one cuts along, all from the lower side
    r = np.random.default_rng(6)
    it = [([(x, h - 1), (x + r.normal(0, 9), h - r.uniform(4, 26))], float(r.uniform(0.8, 1.7)), float(r.uniform(0.5, 1.0))) for x in r.uniform(0, w, 70)]
    k = strokes(h, w, it, False)
    s.paint(k, "#c9c6bf", 0.3, 0.95, 0.8)
    s.relief(-k * 0.006)
    k = T.scratches(h, w, 420, 7, (30, 500), (0.5, 1.4), 0.0, 0.35, 0.05, 2.0, False)
    s.paint(k, "#bdb9b1", 0.4, 0.9, 0.5)
    k = T.scratches(h, w, 110, 8, (20, 160), (0.5, 1.2), None, 0.4, 0.2, 2.0, False)
    s.paint(k, "#3a3733", 0.5, 0.6, 0.5)
    # glue, paint, freckles of rust; stainless so far
    q = ss(0.91, 0.95, s.noise(0.6, 9, 5, 0.66))
    s.paint(q, "#cdbf9a", 0.35, 0.0, 0.55)
    s.relief(blur(q, 1.5, False) * 0.010)
    for x, y, rr, c in ((612, 116, 26, "#b9ae8a"), (654, 130, 11, "#b9ae8a"), (1660, 112, 17, "#7d2a20"), (1690, 130, 7, "#7d2a20"), (520, 40, 13, "#3d5a63")):
        yy, xx = np.mgrid[0:h, 0:w].astype(F)
        d = np.hypot(xx - x, (yy - y) * 1.15) / rr + (n2 - 0.5) * 0.5
        k = ss(1.0, 0.88, d)
        s.paint(k, c, 0.35, 0.0, 0.95)
        s.relief(np.sqrt(np.clip(1 - d * d, 0, 1)) * 0.030)
    f = ss(0.66, 0.92, s.noise(0.28, 10, 5, 0.75)) * ss(0.5, 0.85, s.noise(2.6, 11, 4))
    s.paint(f, "#6b3f22", 0.85, 0.15, 0.75)
    fp = T._resize(T.scan("Fingerprints005", ("alpha",))["alpha"], 2048, 2048)[700:700 + h]
    s.r += ss(0.08, 0.8, fp) * 0.26
    s.dirt(ss(0.4, 1.0, s.noise(1.3, 12, 6, 0.68)), "#4c4031", 0.45, 0.25, 13, 0.75)
    s.litter(14, 0.6, 0.6)
    return s


# ---------------------------------------------------------------- label of the warped record

def label():
    """TRUDGE Records, sound effects. It lay on the radiator, although it says so on it."""
    C, BR = "#c08a2b", "#2a1a10"
    a = Art(102, 102, 8.0, C)
    a.oval(51, 51, 50, fill=C)
    a.poly([(0, 0), (102, 0), (102, 36), (0, 36)], BR)
    for i in range(3):
        a.rect(0, 37.2 + 1.9 * i, 102, 0.9 - 0.2 * i, BR)
    a.oval(51, 51, 49.2, line=BR, lw=0.5)
    a.text(51, 11.5, "TRUDGE", "slab", 9.4, C, "c", fit=47)
    a.text(51, 24.6, "SOUND LIBRARY", "oswald", 2.6, C, "c", wght=500, track=1.6)
    a.text(51, 30.4, "RECORDED WHERE IT HAPPENED", "oswald", 1.5, C, "c", wght=400, track=0.5)
    a.text(13.5, 46.6, "SIDE", "oswald", 2.2, BR, "c", wght=500, track=0.4)
    a.text(13.5, 50.4, "1", "oswald", 7.6, BR, "c", wght=600)
    a.text(88, 46.6, "TSL 14", "oswald", 2.6, BR, "c", wght=600)
    a.text(88, 51.0, "33 1/3 RPM", "oswald", 2.3, BR, "c", wght=400)
    a.text(88, 55.2, "MONO", "oswald", 2.3, BR, "c", wght=500, track=0.4)
    a.text(51, 62.6, "CAR PARKS", "slab", 5.2, BR, "c", fit=38)
    for i, (t, d) in enumerate((("1. Car Park, Weekday", "4.10"), ("2. Car Park, Evening", "4.10"), ("3. Multi-Storey, Level 2", "5.02"), ("4. Multi-Storey, Level 3", "5.02"), ("5. Car Park with Distant Dog", "0.38"))):
        a.text(29.0 - 0.0 * i, 71.8 + 3.3 * i, t, "oswald", 1.75, BR, "l", wght=400)
        a.text(73.0, 71.8 + 3.3 * i, d, "oswald", 1.75, BR, "r", wght=400)
    a.arc(51, 51, 47.0, "NOT TO BE PLAYED IN A CAR PARK", "oswald", 1.35, BR, 268, 0.42, True, 500)
    scrawl(a, 20.5, 45.6, "NOT ON", "gochi", 4.0, "#15225a", 3, 4, 0.9)
    scrawl(a, 57.5, 44.6, "RADIATOR!", "gochi", 4.0, "#15225a", 4, -3, 0.9, w=23)
    return K.aged(a.done(), 23, 0.22, 0.22, 0.5, edge=0.4, grain=0.015, px=8.0, scuffs=0.35)


# ---------------------------------------------------------------- playing cards, 63 x 88 mm

def suit(a, kind, x, y, h, c, up=True):
    """One pip, its middle at x, y."""
    q = 1 if up else -1
    k = h / 2

    def pts(p):
        return [(x + q * u * k, y + q * v * k) for u, v in p]
    if kind == "d":
        out = []
        for i in range(4):
            a0 = math.pi / 2 * i
            p0, p1 = (0.76 * math.sin(a0), -math.cos(a0)), (0.76 * math.sin(a0 + math.pi / 2), -math.cos(a0 + math.pi / 2))
            for j in range(8):
                t = j / 8
                b = 1 - 0.20 * math.sin(math.pi * t)
                out.append(((p0[0] + (p1[0] - p0[0]) * t) * b, (p0[1] + (p1[1] - p0[1]) * t) * b))
        a.poly(pts(out), c)
        return
    if kind == "c":
        for u, v in ((0, -0.50), (-0.47, 0.18), (0.47, 0.18)):
            a.oval(x + q * u * k, y + q * v * k, 0.46 * k, fill=c)
        a.oval(x, y, 0.24 * k, fill=c)
    else:
        f = 1 if kind == "h" else -1
        lobe = []
        for i in range(60):
            t = 2 * math.pi * i / 60
            lobe.append((16 * math.sin(t) ** 3 / 17.5, -f * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 15.0 - f * 0.12 - (0.12 if kind == "s" else 0)))
        a.poly(pts(lobe), c)
    if kind != "h":
        stem = [(0.07, 0.1)] + [(0.07 + 0.36 * t ** 3, 0.1 + 0.9 * t) for t in np.linspace(0, 1, 8)]
        a.poly(pts(stem + [(-u, v) for u, v in reversed(stem)]), c)


PIPS = {7: [(0, 0), (2, 0), (0, 1.5), (2, 1.5), (0, 3), (2, 3), (1, 0.75)], 9: [(0, 0), (2, 0), (0, 1), (2, 1), (0, 2), (2, 2), (0, 3), (2, 3), (1, 1.5)]}


def card(kind):
    BLUE, RD = "#23405a", "#a3271a"
    a = Art(63, 88, 10.0, CREAM)

    def corners(rank, s, c):
        for up in (True, False):
            b = Art(63, 88, 10.0, None)
            b.text(5.6, 5.0, rank, "oldb", 6.6, c, "c", w=7.0)
            suit(b, s, 5.6, 16.6, 5.4, c)
            a.paste(b.im if up else b.im.rotate(180), 0, 0, 63, 88)
    if kind == "back":
        a.rect(4, 4, 55, 80, BLUE, 1.6)
        b = Art(51, 76, 10.0, BLUE)
        for i in range(-14, 30):          # lattice of the brewery's rope
            for sg in (1, -1):
                b.line([(i * 5.1 if sg > 0 else 51 - i * 5.1, 0), ((i * 5.1 + 43) if sg > 0 else 51 - i * 5.1 - 43, 76)], "#c9b98f", 0.55)
        for i in range(16):
            for j in range(20):
                b.oval(i * 5.1 + (0 if j % 2 == 0 else 2.55) - 2.55 * 0, j * 4.5, 0.75, fill="#c9b98f")
        a.paste(b, 6, 6)
        a.rect(5.2, 5.2, 52.6, 77.6, None, 1.2, "#c9b98f", 0.6)
        a.oval(31.5, 44, 20.5, 13.5, fill=BLUE, line="#c9b98f", lw=0.9)
        a.oval(31.5, 44, 18.6, 11.8, line="#c9b98f", lw=0.35)
        a.text(31.5, 35.0, "DOLDRUM", "slab", 5.0, "#d8c9a0", "c", fit=28)
        a.text(31.5, 42.6, "ALES", "oswald", 3.0, "#d8c9a0", "c", wght=600, track=2.4)
        a.text(31.5, 48.2, "There is always tomorrow.", "oldi", 1.9, "#d8c9a0", "c")
    elif kind == "ace":
        corners("A", "s", INK)
        suit(a, "s", 31.5, 43.0, 40, INK)
        suit(a, "s", 31.5, 42.6, 35.4, CREAM)
        suit(a, "s", 31.5, 42.4, 33.4, INK)
        a.oval(31.5, 43.6, 8.8, 6.0, fill=CREAM)
        a.text(31.5, 40.1, "DOLDRUM", "slab", 2.0, INK, "c", fit=12)
        a.text(31.5, 43.7, "ALES", "oswald", 1.5, INK, "c", wght=600, track=0.8)
        a.text(31.5, 68.0, "52 CARDS WHEN SOLD", "oswald", 1.7, INK, "c", wght=500, track=0.35)
    elif kind == "king":
        corners("K", "h", RD)
        a.rect(10.6, 8.6, 41.8, 70.8, "#dcc27e", 0, INK, 0.45)
        e = P.litho("big_earl", (INK, RD, "#d9a63a", "#eadfc0"), (0.27, 0.50, 0.71), 900, 1.2)
        e = e.crop((0, 0, e.width, round(e.height * 0.52)))
        half = Art(41.0, 35.0, 10.0, "#dcc27e")
        for i in range(9):
            half.poly([(20.5, 35), (-30 + i * 11, -10), (-24.5 + i * 11, -10)], "#cfae5f")
        w = 38.0
        half.paste(e, 0.6, 36.2 - w * e.height / e.width, w, w * e.height / e.width)
        half.rect(0, 33.0, 41, 3, INK)
        half.rect(0, 33.7, 41, 0.6, "#d9a63a")
        a.paste(half, 11.0, 9.0)
        a.paste(half.im.rotate(180), 11.0, 44.0, 41.0, 35.0)
        suit(a, "h", 15.2, 14.0, 6.4, RD)
        suit(a, "h", 47.8, 74.0, 6.4, RD, False)
    elif kind in ("seven", "nine"):
        n, s, c = (7, "c", INK) if kind == "seven" else (9, "d", RD)
        corners(str(n), s, c)
        for u, v in PIPS[n]:
            suit(a, s, 18.8 + 12.7 * u, 16.4 + 18.4 * v, 11.2, c, v <= 1.5)
    else:
        for up in (True, False):
            b = Art(63, 88, 10.0, None)
            for i, ch in enumerate("JOKER"):
                b.text(5.6, 5.2 + 5.6 * i, ch, "oldb", 4.2, INK, "c")
            a.paste(b.im if up else b.im.rotate(180), 0, 0, 63, 88)
        a.rect(10.6, 12, 41.8, 64, "#cfd0b0", 0, INK, 0.45)
        for i in range(24):
            t0, t1 = i * 2 * math.pi / 24, (i + 0.5) * 2 * math.pi / 24
            q = [(31.5, 40), (31.5 + 60 * math.cos(t0), 40 + 60 * math.sin(t0)), (31.5 + 60 * math.cos(t1), 40 + 60 * math.sin(t1))]
            b = Art(63, 88, 4.0, None)
            b.poly(q, "#bfc09b")
            a.paste(b.im.crop((round(11 * b.k), round(12.4 * b.k), round(52 * b.k), round(75.6 * b.k))), 11, 12.4, 41, 63.2)
        e = P.litho("mr_drippy", (INK, RD, "#d9a63a", "#eadfc0"), (0.18, 0.40, 0.62), 900, 1.2)
        w = 39.0
        a.paste(e, 12.0, 42 - w * e.height / e.width / 2, w, w * e.height / e.width, 4)
        a.text(31.5, 64.0, "HE STILL COMES", "slab", 2.9, INK, "c", fit=35)
        a.text(31.5, 69.6, "ON WEDNESDAYS", "slab", 2.9, INK, "c", fit=35)
    return a.done()


# ---------------------------------------------------------------- small patches

def tort():
    """Tortoiseshell of a pair of glasses that has been chewed, slept on and mended."""
    x0, y0, x1, y1 = FINDS["tort"]
    s = Sheet(x1 - x0, y1 - y0, 100.0, "#4b2c18", 0.20, wrap=False)
    a, b, c = s.noise(0.34, 30, 5, 0.62, (1.5, 0.9)), s.noise(0.2, 31, 4, 0.6), s.noise(1.2, 32, 3)
    s.c = s.c * (0.65 + 0.8 * c)[..., None]
    s.paint(ss(0.40, 0.80, b), "#7d5530", a=0.70)
    s.paint(ss(0.47, 0.60, a), "#1e0e08", a=0.94)
    s.paint(ss(0.64, 0.80, a), "#110805", a=0.8)
    k = T.scratches(s.h, s.w, 260, 33, (12, 140), (0.5, 1.2), None, 0.4, 0.2, 2.0, False)
    s.paint(k, "#a08763", 0.6, a=0.5)
    f = T._resize(T.scan("Fingerprints008", ("alpha",))["alpha"], 1024, 1024)[200:200 + s.h, 300:300 + s.w]
    s.r += ss(0.08, 0.8, f) * 0.35
    s.dirt(ss(0.5, 1.0, s.noise(0.7, 34, 5, 0.7)), "#5b4a35", 0.4, 0.3, 35, 0.8)
    s.litter(36, 0.8, 0.0)
    return s


def torch():
    """Label round the torch: DIMWELL No. 2."""
    box = FINDS["torch"]
    px = 110.0
    w, h = size(box, px)
    A, B = w / MM, h / MM
    a = Art(A, B, 7.0, RED)
    a.rect(0, 0, A, 3.0, INK)
    a.rect(0, B - 3.0, A, 3.0, INK)
    a.rect(0, 3.6, A, 0.5, CREAM)
    a.rect(0, B - 4.1, A, 0.5, CREAM)
    b = Art(B, A, 7.0, None)
    b.text(B / 2, 4.2, "DIMWELL", "slab", 9.0, CREAM, "c", fit=B - 17)
    b.text(B / 2, 16.0, "No. 2  POCKET TORCH", "oswald", 2.8, CREAM, "c", wght=600, track=0.6)
    b.rect(8, 20.4, B - 16, 0.35, CREAM)
    b.text(B / 2, 22.0, "NOT FOR SIGNALLING.  POINT AWAY FROM WALLET.", "oswald", 1.5, CREAM, "c", B - 18, wght=500, track=0.2)
    b.text(B / 2, 25.0, "BATTERIES NOT INCLUDED", "oswald", 1.5, "#d9a63a", "c", wght=500, track=0.4)
    a.paste(b.im.rotate(90, expand=True), 0, 0, A, B)
    s = worn(a.done(), w, h, px, 40, gloss=0.34, paper="#b9b6ae", rub=0.05, corner=0.16, scuff=1.6, dirt=1.0, tone=0.95)
    return s


def tab():
    """On every sprue: who made it."""
    x0, y0, x1, y1 = FINDS["tab"]
    w, h, px = x1 - x0, y1 - y0, 128.0
    s = Sheet(w, h, px, "#8f8d86", 0.48, wrap=False)
    A, B = w / px / MM, h / px / MM
    a = Art(A, B, 8.0, "#ffffff")
    a.text(A / 2, 1.8, "SPRUE & SON", "oswald", 3.4, "#000000", "c", fit=A - 4, wght=600)
    a.text(A / 2, 7.6, "1:24  MOORSIDE", "oswald", 2.2, "#000000", "c", fit=A - 9, wght=500)
    m = blur(ink(a, w, h), 0.8, False)
    s.relief(m * 0.030)
    s.c *= (0.86 + 0.22 * m + 0.14 * s.noise(0.7, 41, 4))[..., None]
    s.r -= m * 0.08
    s.dirt(np.clip(blur(m, 4.0, False) - m, 0, 1) * 1.6, "#4d4234", 0.6, 0.2, 42, 0.5)
    s.litter(43, 0.8, 0.0)
    return s


def reflector(S):
    """Mirror behind the bulb, from the front: rings of the lathe, the coating gone brown in the middle."""
    cx, cy, R = FINDS["reflector"]
    n = 2 * R + 8
    y, x = np.mgrid[0:n, 0:n].astype(F) - n / 2
    d = np.hypot(x, y) / R
    s = Sheet(n, n, R / 1.6, "#b9b4a8", 0.16, 0.95, wrap=False)
    r = np.random.default_rng(44)
    ring = np.interp(d * 60, np.arange(70), r.random(70)).astype(F)
    s.c *= (0.72 + 0.36 * ring)[..., None]
    s.relief(ring * 0.010)
    s.paint(ss(0.42, 0.16, d + (s.noise(0.3, 45, 4) - 0.5) * 0.2), "#4a3a28", 0.5, 0.5, 0.8)
    s.dirt(ss(0.75, 1.0, d), "#3d3327", 0.7, 0.3, 46, 0.6)
    into(S, s, cx - n // 2, cy - n // 2, 2)


def warn():
    """Masking tape on the torch."""
    box = FINDS["warn"]
    px = 110.0
    w, h = size(box, px)
    a = Art(w / MM, h / MM, 7.0, "#c6ab72")
    scrawl(a, 5, 2.6, "DO NOT LEAVE ON.", "hand", 5.4, PEN, 5, 0, 0.7, w=56)
    scrawl(a, 9, 11.6, "THAT MEANS YOU KEV", "hand", 4.6, PEN, 6, 1, 0.8, w=48)
    s = worn(a.done(), w, h, px, 50, gloss=0.75, paper="#d9c79b", rub=0.05, corner=0.12, scuff=0.7, dirt=1.2)
    # crepe
    s.relief((s.noise(0.09, 51, 3, 0.7, (0.6, 5.0)) - 0.5) * 0.020)
    return s


def price():
    box = FINDS["price"]
    px = 100.0
    w, h = size(box, px)
    a = Art(w / MM, h / MM, 9.0, "#e0762a")
    a.text(w / MM / 2, 1.4, "DALE'S HOBBY HOLE", "oswald", 1.9, INK, "c", w / MM - 4, wght=500)
    a.text(w / MM / 2, 5.0, "£1.50", "oswald", 7.2, INK, "c", wght=700)
    a.text(w / MM / 2, 14.6, "THE LOT", "oswald", 2.4, INK, "c", wght=600, track=0.6)
    return worn(a.done(), w, h, px, 55, gloss=0.5, paper="#e4d9c0", rub=0.04, corner=0.10, scuff=0.8)


def rear():
    """Back of the poster, runs across the sheet: greyish paper, what is printed on the other side shows through, somebody has written on it."""
    y0, y1 = FINDS["rear"]
    h, px = y1 - y0, 64.0
    s = Sheet(W, h, px, "#b9ac8c", 0.82, wrap="u")
    p = T.piece("Paper001", 14.0, W, h, px, wrap="u")
    s.n = p["nor"] * 0.4
    big, mid, fine = s.noise(6.0, 60, 5), s.noise(0.9, 61, 5, 0.65), s.noise(0.08, 62, 4, 0.75)
    s.c *= (0.84 + 0.20 * big + 0.06 * (mid - 0.5))[..., None]
    X = np.mgrid[0:h, 0:W][1].astype(F) / px
    Y = np.mgrid[0:h, 0:W][0].astype(F) / px
    # the red band and the lettering, from behind
    q = ss(0.0, 0.5, Y - 2.6 - 0.12 * X % 32 * 0) * 0.0
    s.mul(np.clip(q, 0, 1), "#a58a74", 0.3)
    # rolled up for a long time: fine lines along the roll, silverfish, damp from below
    s.relief(np.sin(Y * 5.2 + 2.0 * s.noise(9.0, 63, 2)) * 0.012 * ss(0.3, 0.8, s.noise(5.0, 64, 3)))
    r = np.random.default_rng(65)
    it = [(T.curve(r, r.random() * W, r.random() * h, r.normal(0, 0.4), r.uniform(60, 420), 0.5, 10, 0.06), 2.0, float(r.uniform(0.3, 0.9))) for _ in range(60)]
    k = strokes(h, W, it, "u")
    s.relief(blur(k, 2.6, "u") * 0.07 - blur(k, 0.8, "u") * 0.02)
    s.paint(blur(k, 0.6, "u") * ss(0.4, 0.75, fine), "#d9cfb2", 0.9, a=0.6)
    s.mul(blur(k, 2.0, "u"), "#8c7753", 0.35)
    d = Y + (mid - 0.5) * 0.9
    s.mul(ss(6.2, 8.4, d) * (0.5 + 0.5 * big), "#7a6240", 0.7)
    e = np.exp(-((d - 6.5) / 0.10) ** 2)
    s.mul(e * ss(0.3, 0.7, big), "#6b4f2c", 0.55)
    # marker, bled into the paper
    a = Art(W / px / MM, h / px / MM, px * MM, "#ffffff", 2)
    scrawl(a, 150, 34, "KEEP FOR", "hand", 27, "#000000", 7, 0, 0.8)
    scrawl(a, 168, 72, "NEXT YEAR", "hand", 27, "#000000", 8, 1, 0.8)
    m = ink(a, W, h)
    m = np.clip(blur(m, 1.0, "u") * 1.3 - 0.1 + (fine - 0.5) * 0.25 * (m > 0.05), 0, 1)
    s.paint(m, "#23212a", 0.75, a=0.86)
    s.mul(blur(m, 5.0, "u"), "#5d5a70", 0.25)
    # edge above: thumbed and brown
    s.mul(np.exp(-Y / 0.7) * (0.3 + 0.7 * mid), "#7d6138", 0.6)
    s.dirt(ss(0.35, 1.0, s.noise(1.6, 66, 6, 0.68)), "#6d583c", 0.42, 0.10, 67, 0.7)
    s.dirt(ss(0.62, 1.0, s.noise(0.45, 68, 5, 0.7)), "#46372a", 0.36, 0.10, 69, 0.8)
    s.litter(70, 0.9, 0.7)
    return s


def finds():
    S = Sheet(W, W, 100, "#5a5145", 0.75, wrap=False)
    into(S, rear(), 0, FINDS["rear"][0], 4)
    into(S, rule(), 0, FINDS["rule"][1], 4)
    cx, cy, R = FINDS["label"]
    n = 2 * R + 16
    im = label().convert("RGB").resize((round(2 * R * 102 / 100), ) * 2, K.Image.LANCZOS)
    s = worn(im, im.width / 125.0, im.width / 125.0, 125.0, 75, gloss=0.5, paper="#d9c79b", rub=0.0001, corner=0.0001, scuff=1.0, dirt=0.9, grain=0.4)
    into(S, s, cx - s.w // 2, cy - s.h // 2, 2)
    assert n
    for i, k in enumerate(("back", "ace", "king", "seven", "nine", "joker")):
        x0, y0, x1, y1 = FINDS["cards"][i]
        s = worn(card(k), (x1 - x0) / 80.0, (y1 - y0) / 80.0, 80.0, 80 + 20 * i, gloss=0.36, paper="#cbbf9f", rub=0.10, corner=0.35, scuff=0.8, dirt=0.9, grain=0.3)
        into(S, s, x0, y0, 4)
    for k, fn in (("tort", tort), ("torch", torch), ("tab", tab), ("warn", warn), ("price", price)):
        into(S, fn(), *FINDS[k][:2], 4)
    reflector(S)
    S.save("floor_finds", 91)


# ---------------------------------------------------------------- magazines

def shot(name):
    return K.Image.open(os.path.join(PHOTO, name + ".png")).convert("RGB")


def modeller():
    """THE STATIC MODELLER: for those who prefer things to stay put."""
    Y = "#e9c21f"
    a = Art(210, 297, 5.4, "#6fb1cc")
    im = shot("pole")
    a.paste(im, 0, 0, 210, 297.2)
    a.text(105, 5.6, "FOR THOSE WHO PREFER THINGS TO STAY PUT", "oswald", 3.0, "#f1e8d0", "c", wght=500, track=0.9)
    a.text(9.0, 13.0, "THE STATIC", "oswald", 9.0, Y, "l", wght=600, track=0.8)
    a.text(105, 25.0, "MODELLER", "anton", 40, "#f1e8d0", "c", fit=194)
    a.text(202, 13.4, "No. 211   MARCH   £2.95", "oswald", 3.2, "#f1e8d0", "r", wght=500, track=0.2)
    a.text(202, 18.4, "Monthly, on the whole", "oldi", 3.0, "#f1e8d0", "r")
    # main story below on the left
    a.text(10, 178, "THE POLE", "anton", 25, RED, "l", w=82)
    a.lines(10, 208.5, ["One part.", "Fourteen evenings."], "oldb", 6.6, "#1d1813", 1.55, "l")
    for i, (t, u) in enumerate((("TWELVE GREYS", "compared, in daylight"), ("GLUE", "when to stop"), ("READERS’ SHEDS", "this month: a carport"))):
        y = 84 + 23 * i
        a.text(201, y, t, "oswald", 7.4, "#17252d", "r", wght=700)
        a.text(201, y + 9.6, u, "oldi", 5.0, "#17252d", "r")
        a.rect(201 - 34, y + 17.4, 34, 0.45, "#17252d")
    # what was free has gone, the tape stayed
    a.oval(38, 116, 25, fill=RED)
    a.oval(38, 116, 23.6, line="#f1e8d0", lw=0.5)
    a.text(38, 99.0, "FREE", "anton", 9.5, "#f1e8d0", "c")
    a.text(38, 111.4, "WITH THIS ISSUE", "oswald", 3.2, "#f1e8d0", "c", wght=600, track=0.2)
    a.text(38, 117.4, "ONE WASHER", "oswald", 6.0, Y, "c", 39, wght=700)
    a.oval(38, 131, 5.2, line="#7d1c10", lw=0.7)
    a.oval(38, 131, 2.4, line="#7d1c10", lw=0.6)
    barcode(a, 163, 268, 38, 21, 7)
    # its second life
    a.paste(sticker("50p", "#e9d13a"), 146, 40.5, 27, 17, -7)
    return a.done()


def sticker(t, c):
    a = Art(27, 17, 10.0, c)
    a.text(13.5, 1.6, "DALE'S HOBBY HOLE", "oswald", 1.8, INK, "c", 23, wght=500)
    a.text(13.5, 5.4, t, "oswald", 8.4, INK, "c", wght=700)
    return a.done()


def lino():
    """LINO & LIVING, with the test that explains a good deal."""
    D, G = "#20302c", "#8c2f1b"
    a = Art(210, 297, 5.4, "#a9bab6")
    im = shot("robot")
    w = 297 * im.width / im.height * 0.62
    a.tint(lambda c: np.repeat(np.repeat(K.arr(im.resize((1, 200), K.Image.LANCZOS))[np.clip((np.linspace(0, 1, c.shape[0]) * 199).astype(int), 0, 199)], 1, 1), c.shape[1], 1))
    a.paste(im, 105 - w / 2, 96, w, w * im.height / im.width)
    # soft edge above and below the photograph
    f = np.asarray(a.im.convert("RGB"), F) / 255
    k = a.k
    y0, y1 = int(96 * k), int((96 + w * im.height / im.width) * k)
    for y, sg in ((y0, 1), (y1, -1)):
        n = int(22 * k)
        t = ss(0, 1, np.arange(n) / n)[:, None, None]
        c = f[y - sg * 3 - (1 if sg < 0 else 0) * 0].mean(0)
        if sg > 0:
            f[y:y + n] = f[y:y + n] * t + c * (1 - t)
        else:
            f[y - n:y] = f[y - n:y] * t[::-1] + c * (1 - t[::-1])
    a.im = K.img(f).convert("RGBA")
    a.d = K.ImageDraw.Draw(a.im)
    a.text(105, 11.0, "LINO & LIVING", "playfair", 21, D, "c", fit=191)
    a.rect(9.5, 38.6, 191, 0.5, D)
    a.text(9.5, 41.6, "AUTUMN 2008", "oswald", 3.3, D, "l", wght=500, track=0.5)
    a.text(105, 41.4, "The home from the ankles down", "oldi", 4.4, D, "c")
    a.text(200.5, 41.6, "£3.20", "oswald", 3.3, D, "r", wght=500, track=0.5)
    a.text(105, 60, "ROBOT CLEANERS", "playfair", 14.5, G, "c", fit=158)
    a.text(105, 82, "We let nine of them out. Eight came back.", "oldi", 7.2, D, "c", 170)
    a.text(11, 236, "SKIRTING BOARDS", "oswald", 7.6, D, "l", wght=700)
    a.text(11, 246.4, "The quiet revolution", "oldi", 5.4, D, "l")
    a.text(11, 259, "MY YEAR WITHOUT A RUG", "oswald", 7.6, D, "l", wght=700)
    a.text(11, 269.4, "“People stopped coming.”", "oldi", 5.4, D, "l")
    a.oval(172, 238, 20.5, fill=G)
    a.text(172, 223.0, "WIN!", "playfair", 9.6, "#efe6cf", "c")
    a.text(172, 236.0, "a bucket", "oldi", 7.6, "#efe6cf", "c")
    a.text(172, 247.6, "(p. 64)", "oldi", 3.6, "#efe6cf", "c")
    barcode(a, 163, 268, 38, 21, 9)
    # the shop's own copy, taken home by nobody
    scrawl(a, 118, 283, "Property of SHOP", "gochi", 5.0, BIRO, 11, 3, 0.8, w=42)
    return a.done()


def magnolia():
    """Back cover: Hollis & Drew. 210 x 297 mm, upright; laid on its side later."""
    M, BR = "#cdbd95", "#4a3b28"
    a = Art(210, 297, 4.0, M)
    a.text(105, 104, "Nobody ever got sacked", "old", 11.0, BR, "c", 168)
    a.text(105, 124, "for Magnolia.", "old", 11.0, BR, "c")
    a.rect(92, 146, 26, 0.6, BR)
    a.rect(0, 246, 210, 51, "#5b2119")
    a.text(105, 256, "HOLLIS & DREW", "playfair", 11.5, "#e0d2ab", "c", fit=120)
    a.text(105, 275, "TRADE EMULSION SINCE BEFORE COLOUR", "oswald", 3.8, "#e0d2ab", "c", wght=500, track=0.9)
    # sums on it
    for i, t in enumerate(("  12.40", "   3.99", " 118.00", "  40.00")):
        scrawl(a, 142, 176 + 9.0 * i, t, "gochi", 5.6, BIRO, 30 + i, 0, 0.8)
    a.line([(142, 213), (172, 212)], BIRO, 0.6)
    scrawl(a, 142, 215.6, " 174.39 ??", "gochi", 5.6, BIRO, 36, 0, 0.8)
    return a.done()


def inside():
    """A page out of the modeller: readers' letters round an empty photograph."""
    C = "#d8ceb2"
    a = Art(210, 297, 4.0, C)
    a.rect(14, 14, 182, 9, INK)
    a.text(18, 16.2, "READERS’ SHEDS", "oswald", 4.8, C, "l", wght=700, track=0.5)
    a.text(192, 16.2, "37", "oswald", 4.8, C, "r", wght=700)
    a.text(14, 31, "“I moved the lawnmower", "oldb", 9.6, INK, "l", 182)
    a.text(14, 46, "and never looked back.”", "oldb", 9.6, INK, "l", 182)
    r = np.random.default_rng(5)
    words = "the shed was already there when we moved in and my wife said it would do for the winter which was nineteen years ago the roof is felt and the felt is mostly tape I have found that a grey left open dries to a different grey".split()
    for c in range(3):
        y = 64
        while y < 279:
            if c == 1 and 100 < y < 176:
                y = 178
                continue
            q, n = "", int(r.integers(6, 8))
            i = int(r.integers(0, len(words) - n))
            q = " ".join(words[i:i + n])
            a.text(14 + 62.5 * c, y, q, "old", 2.5, "#2b2721", "l", 57)
            y += 5.0
    a.rect(76.5, 100, 57, 60, "#8b8b80")
    a.paste(shot("pole").crop((280, 900, 860, 1500)), 76.5, 100, 57, 59)
    a.text(105, 163, "The shed. (Photograph taken from it.)", "oldi", 2.6, INK, "c", 57)
    return a.done()


def subscribe():
    """The card that falls out of every magazine."""
    a = Art(148, 105, 5.0, "#d9d2bb")
    a.rect(0, 0, 148, 21, RED)
    a.text(74, 5.6, "YES! I WISH TO CONTINUE.", "oswald", 9.4, "#efe6cf", "c", fit=132, wght=700)
    a.para(9, 27, 84, "Please send me THE STATIC MODELLER every month until one of us stops.", "old", 4.4, INK, 1.6)
    for i, t in enumerate(("NAME", "ADDRESS", "", "SCALE")):
        a.text(9, 55 + 10.5 * i, t, "oswald", 3.0, INK, "l", wght=500, track=0.3)
        a.rect(30, 58.4 + 10.5 * i, 66, 0.35, INK)
    scrawl(a, 31, 52.0, "Marcus", "gochi", 5.0, BIRO, 40, 0, 0.8)
    scrawl(a, 31, 83.6, "actual", "gochi", 5.0, BIRO, 41, 0, 0.8)
    a.rect(114, 27, 25, 30, None, 0, INK, 0.5)
    a.lines(126.5, 32, ["NO", "STAMP", "WILL", "HELP"], "oswald", 3.6, INK, 1.6, "c", wght=500)
    a.text(9, 97, "Cancel at any time. Nobody has.", "oldi", 3.4, INK, "l")
    return a.done()


def tape_left(s, x, y, w, h, seed, turn=0.0):
    """Clear tape that has gone brown, pixels."""
    Y, X = np.mgrid[0:s.h, 0:s.w].astype(F)
    c, d = math.cos(turn), math.sin(turn)
    u, v = (X - x) * c + (Y - y) * d, -(X - x) * d + (Y - y) * c
    n = s.noise(0.06, seed, 3, 0.8)
    m = ss(1.0, -1.0, np.abs(u) - w / 2 + (n - 0.5) * 7) * ss(0.8, -0.8, np.abs(v) - h / 2)
    s.mul(m, "#d3b277", 0.55)
    s.r = s.r * (1 - m) + (0.22 + 0.3 * s.noise(0.3, seed + 1, 3)) * m
    s.relief(blur(m, 0.8, False) * 0.012)
    s.paint(m * ss(0.7, 0.85, s.noise(0.25, seed + 2, 4)), "#e6dcc0", 0.4, a=0.45)
    return m


def mags():
    S = Sheet(W, W, 75, "#5a5145", 0.75, wrap=False)
    px = 75.0
    x0, y0, x1, y1 = MAGS["a"]
    w, h = size(MAGS["a"], px)
    s = worn(modeller(), w, h, px, 100, gloss=0.30, paper="#d9d0b8", rub=0.10, corner=0.8, hinge=0.45, folds=[(w - 3.4, -0.1, w + 0.1, 3.0)], cups=[(8.4, 12.2, 2.45)], scuff=1.0, dirt=0.5, print_px=3.4, grain=0.25)
    q = 7.0 * 0.064 * px / 7.0
    tape_left(s, 38 * q, 131 * q, 34 * q, 13 * q, 120, 0.06)
    into(S, s, x0, y0, 5)
    x0, y0, x1, y1 = MAGS["b"]
    s = worn(lino(), w, h, px, 140, gloss=0.30, paper="#d9d0b8", rub=0.12, corner=0.9, hinge=0.45, folds=[(-0.1, h - 4.1, 4.6, h + 0.1), (w * 0.62, -0.1, w * 0.60, h + 0.1)], cups=[(3.0, 14.6, 2.3)], scuff=1.1, dirt=0.5, print_px=3.4, grain=0.25)
    into(S, s, x0, y0, 5)
    for k, im, seed in (("rear", magnolia(), 160), ("page", inside(), 180)):
        x0, y0, x1, y1 = MAGS[k]
        w, h = size(MAGS[k], 42.0)
        s = worn(im.rotate(90, expand=True), w, h, 42.0, seed, gloss=0.30 if k == "rear" else 0.6, paper="#d9d0b8", rub=0.12, corner=0.7, cups=[(12.2, 4.1, 2.4)] if k == "rear" else (), scuff=1.0, dirt=1.1, grain=0.25)
        into(S, s, x0, y0, 5)
    x0, y0, x1, y1 = MAGS["card"]
    w, h = size(MAGS["card"], 42.25)
    into(S, worn(subscribe(), w, h, 42.25, 200, gloss=0.6, paper="#cbbf9f", rub=0.05, corner=0.3, scuff=0.7, dirt=1.0), x0, y0, 5)
    S.save("floor_mags", 91)


# ---------------------------------------------------------------- the poster that wants to be rolled up again

def sole(h, w, px, x, y, turn, seed):
    """Print of a work shoe, 19 m long: mask. x, y = middle of the heel in metres, turn = which way it walks."""
    Y, X = np.mgrid[0:h, 0:w].astype(F)
    X, Y = X / px[0] - x, Y / px[1] - y
    c, d = math.cos(turn), math.sin(turn)
    u, v = X * c + Y * d, -(X * d) + Y * c          # u to the right of the foot, v backwards
    v = -v                                           # forwards
    half = np.interp(v, [-3.2, -2.6, -1.0, 1.5, 4.5, 8.0, 11.0, 13.5, 15.0, 15.8], [0.0, 1.9, 2.6, 2.5, 2.15, 2.7, 3.35, 3.0, 1.7, 0.0]).astype(F)
    mid = np.interp(v, [-3.2, 4.0, 10.0, 15.8], [0.0, 0.1, 0.45, 0.2]).astype(F)
    e = np.abs(u - mid)
    body = ss(0.0, 0.16, half - e)
    # chevrons, a plain waist, a groove round the edge
    ch = ss(-0.15, 0.25, np.sin((v + np.abs(u - mid) * 0.55) * 2 * math.pi / 1.35))
    waist = ss(2.4, 2.8, v) * ss(6.4, 6.0, v)
    rim = ss(0.34, 0.26, half - e) + ss(0.62, 0.74, half - e)
    m = body * np.clip(rim, 0, 1) * (ch * (1 - waist) + 0.12 * waist)
    n = T.noise(h, w, 0.8 * px[0], seed, 5, 0.65, wrap=False)
    return m * ss(0.08, 0.50, n) * ss(-3.4, 1.0, v + 3.0 * n)


def poster2():
    """WORLD FINALS, 420 x 594 mm; out of a bundle of forty, because it was put off."""
    got = {}

    class Big(Art):
        def __init__(s, w, h, px, bg):
            super().__init__(w, h, W / w, bg)

        def text(s, x, y, t, f="barlow", *a, **k):
            if f not in ("caveat", "yest"):          # the one on the wall is signed
                return super().text(x, y, t, f, *a, **k)

        def tint(s, fn):
            pass

        def save(s, name, wear=None):
            got["im"] = s.done()
    keep, P.Art = P.Art, Big
    P.race()
    P.Art = keep
    a = Art(420, 594, W / 420, "#d9ceb2", 1)
    a.paste(got["im"].convert("RGB"), 6, 6 * 582 / 408 * 0.72, 408, 594 - 2 * 6 * 582 / 408 * 0.72)
    # the strip that was pasted over it in a hurry
    b = Art(232, 50, W / 420, "#e2d8bd", 2)
    b.rect(0, 0, 232, 3.0, INK)
    b.rect(0, 47.0, 232, 3.0, INK)
    b.text(116, 6.8, "POSTPONED", "anton", 25, INK, "c", 212, track=1.2)
    b.text(116, 37.2, "NEW DATE TO FOLLOW", "barlow", 5.6, INK, "c", track=1.4)
    a.paste(b, 181, 422, 232, 50, 4.2)
    H = W
    pu, pv = W / POSTER["w"], H / POSTER["h"]
    px = math.sqrt(pu * pv)
    s = Sheet(W, H, px, rough=0.42, wrap=False)
    c = K.arr(a.done().convert("RGB").resize((W, H), K.Image.LANCZOS)).copy()
    c[..., 0] = np.roll(c[..., 0], 1, 1)          # register a little out
    s.c = c * T.col("#f4e8cc")
    l = T.lum(s.c)[..., None]
    s.c = l + (s.c - l) * 0.92
    p = T.piece("Paper001", 14.0, W, H, px, wrap=False, at=(0.4, 0.2))
    s.n = p["nor"] * 0.35
    big, mid, fine = s.noise(5.0, 301, 5), s.noise(0.9, 302, 5, 0.65), s.noise(0.09, 303, 4, 0.75)
    s.c *= (0.90 + 0.16 * big)[..., None]
    Y, X = np.mgrid[0:H, 0:W].astype(F)
    x, y = X / pu, Y / pv
    d = np.minimum(np.minimum(x, POSTER["w"] - x), np.minimum(y, POSTER["h"] - y))
    # edges of the pasted strip: glue, shadow, a corner that has come off
    cx, cy, an = 297.0 * MM, 447.0 * MM, -math.radians(4.2)
    u, v = (x - cx) * math.cos(an) + (y - cy) * math.sin(an), -(x - cx) * math.sin(an) + (y - cy) * math.cos(an)
    q = np.maximum(np.abs(u) - 116 * MM, np.abs(v) - 25 * MM)
    s.relief(ss(0.03, -0.03, q) * 0.030)
    s.mul(np.exp(-np.clip(q, 0, None) / 0.12) * (q > 0), "#6b5432", 0.5)
    s.mul(ss(0.0, 0.7, q) * ss(1.5, 0.5, q) * ss(0.45, 0.75, mid), "#c4a468", 0.5)
    s.relief(np.sin(u * 2.3 + 3 * s.noise(4.0, 304, 2)) * 0.02 * (q < 0))
    # rolled up tight, from the long sides: waves along the roll, sharp kinks where hands were careless
    s.relief(np.sin(x * 1.7 + 2.2 * s.noise(9.0, 305, 2)) * 0.022 * ss(0.2, 0.8, s.noise(6.0, 306, 3)))
    r = np.random.default_rng(307)
    for i in range(26):
        L = r.uniform(60, 330)
        near = i < 14                     # round the footprint
        X0, Y0 = (r.uniform(5, 19) * pu, r.uniform(27, 37) * pv) if near else (r.random() * W, r.random() * H)
        k = strokes(H, W, [(T.curve(r, X0, Y0, r.random() * 7, L, 1.4, 14), 2.0, 1.0)], False)
        s.relief(blur(k, 3.0, False) * 0.10 - blur(k, 1.0, False) * 0.02)
        s.paint(blur(k, 0.8, False) * ss(0.42, 0.72, fine), "#e3d8bd", 0.8, a=0.78)
    # two long folds, from when somebody sat on the bundle
    for i, (a0, b0, a1, b1) in enumerate(((0.0, 13.2, 26.9, 11.4), (18.6, -0.1, 20.4, 38.1))):
        crease(s, x, y, a0, b0, a1, b1, 310 + 4 * i, 0.034, 0.8, 0.045, "#e0d5b8", (0.40, 0.75), 0.12, 0.7)
    # silverfish
    g = s.noise(1.0, 330, 6, 0.62) + 0.10 * np.exp(-d / 1.6)
    m = ss(0.915, 0.93, g) * ss(0.45, 0.60, s.noise(7.0, 331, 3))
    s.paint(m, "#cfc1a0", 0.95, a=0.92, flat=0.2)
    s.mul(np.clip(blur(m, 2.0, False) - m, 0, 1), "#7d6a48", 0.7)
    # edges, tears
    e = ss(0.30 * mid + 0.10 * fine + 0.002, 0.0, d - 0.03) * ss(0.25, 0.6, mid)
    s.paint(e, "#b59a6c", 0.95, a=0.85)
    s.mul(np.exp(-d / 0.8) * (0.3 + 0.7 * mid), "#8a6c42", 0.55)
    it = []
    for i in range(8):
        top = r.random() < 0.6
        it.append((T.curve(r, r.random() * W, 0 if top else H, math.pi / 2 if top else -math.pi / 2, r.uniform(40, 150), 0.7, 9, 0.12), 2.2, 1.0))
    k = strokes(H, W, it, False)
    s.paint(k, "#e5dcc6", 0.95, a=0.8)
    s.relief(-blur(k, 1.5, False) * 0.05)
    s.mul(blur(k, 3.0, False), "#7d6a48", 0.45)
    k = T.scratches(H, W, 900, 332, (40, 700), (0.5, 1.2), 0.0, 0.5, 0.10, 2.2, False)
    s.paint(k, "#e6dcc3", 0.7, a=0.34)
    # somebody walked across it: that is why it lies flat on this side
    f = sole(H, W, (pu, pv), 8.2, 41.5, 0.30, 333)
    s.mul(f, "#4d3f2e", 0.86)
    s.r = np.clip(s.r + f * 0.35, 0, 1)
    s.relief(-blur(f, 1.2, False) * 0.012)
    s.paint(f * ss(0.72, 0.86, fine), "#a08c69", 0.95, a=0.6)
    s.dirt(ss(0.35, 1.0, s.noise(1.6, 334, 6, 0.68)), "#6d583c", 0.42, 0.18, 335, 0.7)
    s.dirt(ss(0.62, 1.0, s.noise(0.45, 336, 5, 0.7)), "#46372a", 0.34, 0.15, 337, 0.8)
    s.litter(338, 0.9, 0.8)
    s.save("floor_poster2", 89)


ALL = dict(finds=finds, mags=mags, poster2=poster2)
assert edges

if __name__ == "__main__":
    n = [q for q in sys.argv[1:] if q in ALL] or list(ALL)
    for q in n:
        ALL[q]()
    for a in sys.argv:
        if a.startswith("--look="):
            T.board([(q, T.lit("floor_" + q)) for q in n], a.split("=", 1)[1], 2 if len(n) > 1 else 1, (1500, 1500))
