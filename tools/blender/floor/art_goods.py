"""What fell off the table and off the shelves: the same tins, bottles, mugs and labels as in the room, from 64 times nearer.

  .cache/venv/Scripts/python.exe tools/blender/floor/art_goods.py [goods1 goods2] [--look=picture.jpg]          (after sets.py leather)
Reads the finished art of the room (.cache/room/art, painted by tools/blender/room_props). Millimetres of the real thing; 1 mm = 0.064 m of the game.
"""
import math
import os
import sys

import numpy as np

import tex as T
from atlas import GOODS1, GOODS2
from tex import Sheet, blur, noise, ss, strokes
import paintkit as K
from paintkit import Art
from art_books import edges, into, worn
from art_card import blobs, scrawl

F = np.float32
MM = T.MM
W = 2048


def room(name):
    return K.Image.open(os.path.join(K.ART, name + ".png"))


def size(box, px):
    return (box[2] - box[0]) / px, (box[3] - box[1]) / px


def write(a, x, y, s, f, h, col, seed, ang=0.0, jit=0.8, w=None):
    """Handwriting that gets smaller, not tighter, when there is no room."""
    if w:
        n = sum(a.word(c, f, h, col)[3] / a.k + h * 0.10 if c != " " else h * 0.55 for c in s)
        q = min(1.0, w * 1.05 / n)
        y, h = y + h * (1 - q) / 2, h * q
    return scrawl(a, x, y, s, f, h, col, seed, ang, jit, 0.0, w)


def picture(im, w, h, px, seed, rough=0.3, fade=0.10, tone="#fff3d6", wrap=False):
    """A print as a sheet: colours a little dull, a little yellow."""
    H, W_ = round(h * px), round(w * px)
    s = Sheet(W_, H, px, rough=rough, wrap=wrap)
    c = K.arr(im.convert("RGB").resize((W_, H), K.Image.LANCZOS)).copy()
    l = T.lum(c)[..., None]
    c = l + (c - l) * (1 - fade)
    big = s.noise(4.0, seed, 5)
    s.c = c * T.col(tone) * (0.88 + 0.20 * big)[..., None]
    return s


def filth(s, seed, a=1.0, grain=0.7):
    s.dirt(ss(0.35, 1.0, s.noise(1.5, seed, 6, 0.68)), "#6a553c", 0.42 * a, 0.15, seed + 1, grain)
    s.dirt(ss(0.62, 1.0, s.noise(0.4, seed + 2, 5, 0.7)), "#46372a", 0.38 * a, 0.15, seed + 3, 0.8)
    s.litter(seed + 4, 0.9 * a, 0.8 * a)


# ---------------------------------------------------------------- 1: round things

def can():
    """DEPUTY, once round the tin. Printed on aluminium that has been stood on."""
    box, px = GOODS1["can"], 84.0
    w, h = size(box, px)
    s = picture(room("tin_deputy"), w, h, px, 1, 0.26, 0.05, "#fbeed2", "u")
    n1, n2 = s.noise(1.0, 2, 5, 0.65), s.noise(0.09, 3, 4, 0.75)
    r = np.random.default_rng(4)
    # sharp little folds in the metal, the print burst along them
    it = [(T.curve(r, r.random() * s.w, r.random() * s.h, r.normal(0, 0.5) + (0 if r.random() < 0.6 else math.pi / 2), r.uniform(0.4, 3.0) * px, 0.5, 9, 0.10), 2.0, float(r.uniform(0.35, 1.0))) for _ in range(60)]
    k = strokes(s.h, s.w, it, "u")
    s.relief(blur(k, 3.0, "u") * 0.10 - blur(k, 0.8, "u") * 0.03)
    s.paint(blur(k, 0.6, "u") * ss(0.35, 0.7, n2), "#b9b6ae", 0.34, 0.9, 0.9)
    s.relief((s.noise(0.9, 5, 4, 0.6) - 0.5) * 0.10)
    k = T.scratches(s.h, s.w, 620, 6, (0.3 * px, 4 * px), (0.5, 1.3), None, 0.4, 0.12, 2.0, "u")
    s.paint(k, "#c4c1b9", 0.36, 0.85, 0.62)
    s.paint(ss(0.70, 0.86, n1 * 0.55 + n2 * 0.55), "#aeaaa1", 0.42, 0.8, 0.75)
    filth(s, 10, 1.0)
    return s


def label(name, box, seed, **o):
    """Paper on a bottle that has been wet, dry and wet again: soft waves, corners up, a strip gone."""
    px = 110.0
    w, h = size(box, px)
    s = worn(room(name), w, h, px, seed, gloss=0.55, paper="#c9b88f", rub=0.16, corner=0.7, scuff=1.2, dirt=1.1, tone=1.0, grain=0.5)
    s.relief(np.sin(np.mgrid[0:s.h, 0:s.w][0] / px * 5.0 + 5 * s.noise(3.0, seed + 40, 2)) * 0.016 * ss(0.3, 0.8, s.noise(2.0, seed + 41, 3)))
    # scraped by a thumbnail while thinking
    r = np.random.default_rng(seed)
    x, y = o.get("at", (0.8 * s.w, 0.35 * s.h))
    k = strokes(s.h, s.w, [([(x + i * 5 + r.normal(0, 3), y - r.uniform(0.3, 0.9) * px), (x + i * 5 + r.normal(0, 8), y + r.uniform(0.2, 0.8) * px)], float(r.uniform(4, 11)), float(r.uniform(0.6, 1.0))) for i in range(9)], False)
    m = ss(0.35, 0.6, blur(k, 1.0, False) * (0.6 + 0.6 * s.noise(0.05, seed + 42, 3, 0.7)))
    s.paint(m, "#bfae88", 0.95, a=0.9)
    s.relief(-blur(m, 0.8, False) * 0.014)
    # beer ran down it
    q = strokes(s.h, s.w, [(T.curve(r, r.random() * s.w, r.uniform(0, 0.3) * s.h, math.pi / 2, r.uniform(0.4, 1.0) * s.h, 0.10, 12), float(r.uniform(8, 30)), float(r.uniform(0.3, 0.8))) for _ in range(5)], False)
    q = blur(q, 2.0, False)
    s.mul(q, "#a4814e", 0.45)
    s.mul(np.clip(q - blur(q, 3.0, False), 0, 1) * 3, "#7c5a30", 0.6)
    return s


def glaze(w, h, px, c, seed, wrap="u", crazed=1.0, rough=0.13):
    """Glazed earthenware: glossy, uneven, with a net of cracks that tea and tar have got into."""
    s = Sheet(w, h, px, c, rough, wrap=wrap)
    big, mid = s.noise(3.5, seed, 5), s.noise(0.5, seed + 1, 5, 0.62)
    s.c = s.c * (0.84 + 0.26 * big + 0.08 * (mid - 0.5))[..., None]
    s.relief((s.noise(0.8, seed + 2, 3) - 0.5) * 0.030 + (s.noise(0.16, seed + 3, 2) - 0.5) * 0.004)
    # net of cracks: borders between the cells round random points
    r = np.random.default_rng(seed + 4)
    from scipy.spatial import cKDTree
    a = w * h / px ** 2
    n = max(60, int(a * 5.0))
    P = r.random((n, 2)) * (h, w)
    Q = np.concatenate([P + (0, d) for d in (-w, 0, w)])
    k = 2
    yy, xx = np.mgrid[0:h:k, 0:w:k].astype(F)
    wob = (T._resize(s.noise(0.5, seed + 5, 3), w, h)[::k, ::k] - 0.5) * px * 0.25
    d, _ = cKDTree(Q).query(np.stack([yy + wob, xx - wob], -1).reshape(-1, 2), 2, workers=4)
    e = (d[:, 1] - d[:, 0]).reshape(yy.shape).astype(F)
    m = T._resize(np.clip(1.6 - e, 0, 1), w, h) * ss(0.30, 0.65, s.noise(2.4, seed + 6, 4)) * crazed
    return s, np.clip(m, 0, 1), big, mid


def mug():
    """MOORSIDE LADIES' BOWLS CLUB, runners-up 1998 (disputed). Once round."""
    box, px = GOODS1["mug"], 78.0
    w, h = size(box, px)
    s, crack, big, mid = glaze(round(w * px), round(h * px), px, "#d5cbb2", 20)
    q = picture(room("mug_bowls"), w, h, px, 21, 0.13, 0.12, "#f6e9cc", "u")
    s.c = q.c * (0.92 + 0.12 * big)[..., None]
    n2 = s.noise(0.08, 22, 4, 0.75)
    # a thousand washes: the print has gone thin, the gold rim has gone
    s.paint(ss(0.62, 0.85, s.noise(1.6, 23, 6, 0.66)) * ss(0.35, 0.7, n2), "#d2c8b0", 0.2, a=0.55)
    s.paint(crack, "#7a5a36", 0.3, a=0.62)
    s.relief(-crack * 0.004)
    # tea ran down from the rim
    r = np.random.default_rng(24)
    k = blur(strokes(s.h, s.w, [(T.curve(r, x * s.w, 0, math.pi / 2, L * s.h, 0.08, 14), float(b), [1.0 - 0.05 * i for i in range(15)]) for x, L, b in ((0.10, 0.7, 12), (0.13, 0.4, 7), (0.55, 0.95, 16), (0.58, 0.5, 9), (0.81, 0.3, 10))], "u"), 1.5, "u")
    s.mul(k, "#8a5a2c", 0.7)
    s.mul(np.clip(k - blur(k, 3.0, "u"), 0, 1) * 3, "#5b3517", 0.6)
    k = T.scratches(s.h, s.w, 500, 25, (0.2 * px, 3 * px), (0.5, 1.1), None, 0.4, 0.12, 2.2, "u")
    s.paint(k, "#8f836c", 0.5, a=0.5)
    filth(s, 30, 0.9)
    return s


def band():
    """Outside of the brewery's ashtray, twice its name. 15.1 m along the strip."""
    y0, y1 = GOODS1["band"]
    h = y1 - y0
    px = W / 15.07
    a = Art(235.5, 30, W / 235.5, "#20362a")
    a.rect(0, 2.4, 236, 1.1, "#b8923e")
    a.rect(0, 26.4, 236, 1.1, "#b8923e")
    for i in range(2):
        x = 58.9 + i * 117.7
        a.text(x, 6.6, "OLD REGRET", "bevan", 12.0, "#d8cba8", w=98)
        a.text(x, 21.3, "BEST BITTER", "oswald", 3.2, "#b8923e", wght=600, track=1.5)
    s, crack, big, mid = glaze(W, h, px, "#20362a", 40, rough=0.14)
    im = K.arr(a.done().convert("RGB").resize((W, h), K.Image.LANCZOS))
    s.c = im * T.col("#f4e8cc") * (0.84 + 0.24 * big)[..., None]
    n2 = s.noise(0.08, 42, 4, 0.75)
    chip(s, 43, 0.6)
    s.paint(crack, "#8d8a6a", 0.3, a=0.25)
    k = T.scratches(h, W, 500, 45, (0.2 * px, 3 * px), (0.5, 1.2), None, 0.4, 0.12, 2.2, "u")
    s.paint(k, "#8f9a84", 0.5, a=0.5)
    s.paint(ss(0.72, 0.9, s.noise(1.2, 46, 6, 0.66)) * ss(0.4, 0.7, n2), "#5c6a58", 0.45, a=0.5)
    filth(s, 50, 1.1)
    return s


def chip(s, seed, dens=1.0, c="#cfc0a0"):
    """Bits knocked out of the glaze: pale earth, a sharp rim."""
    r = np.random.default_rng(seed)
    n = max(2, int(s.w * s.h / s.px ** 2 * 0.35 * dens))
    it = [(r.random() * s.w, r.random() * s.h, float(3 + 14 * r.random() ** 3)) for _ in range(n)]
    z = blobs(s.h, s.w, it, seed + 1, 0.35)
    m = ss(0.02, 0.25, z)
    s.paint(m, T.col(c) * (0.75 + 0.4 * s.noise(0.06, seed + 2, 3, 0.7))[..., None], 0.9, 0.0, 0.95)
    s.relief(-z * 0.03)
    s.mul(np.clip(blur(m, 1.6, s.wrap) - m, 0, 1), "#2a2015", 0.8)


def tray():
    """Inside of the ashtray, rolled out: rim above, the middle below, five metres of tar in between."""
    y0, y1 = GOODS1["tray"]
    h = y1 - y0
    px = math.sqrt(W / 15.07 * h / 5.2)
    s, crack, big, mid = glaze(W, h, px, "#26402f", 60, rough=0.15)
    v = np.linspace(0, 1, h, dtype=F)[:, None] * np.ones((1, W), F)
    n1, n2, n3 = s.noise(1.6, 61, 6, 0.62), s.noise(0.35, 62, 5, 0.66), s.noise(0.05, 63, 3, 0.75)
    # rubbed pale where butts were ground out, brown with tar, black at the bottom
    s.paint(ss(0.30, 0.55, v) * ss(0.40, 0.8, n1), "#5f6a58", 0.45, a=0.45)
    s.dirt(ss(0.10, 0.75, v + (n1 - 0.5) * 0.5), "#6e4c26", 0.85, 0.35, 64, 0.5)
    s.dirt(ss(0.45, 1.0, v + (n2 - 0.5) * 0.45), "#33241a", 0.85, 0.4, 65, 0.5)
    # rubbed out in short curves, a black dot at the end of each
    r = np.random.default_rng(66)
    it, dots = [], []
    for _ in range(90):
        x, y, a, L = r.random() * W, (0.22 + 0.66 * r.random()) * h, r.random() * 7, r.uniform(0.3, 1.4) * px
        p = T.curve(r, x, y, a, L, 1.2, 10)
        it.append((p, float(r.uniform(8, 26)), [0.15 + 0.085 * i for i in range(11)]))
        dots.append((*p[-1], float(r.uniform(7, 24))))
    k = blur(strokes(h, W, it, "u"), 2.0, "u") * ss(0.2, 0.6, n3 * 0.6 + n2 * 0.4)
    s.paint(k, "#1b1613", 0.85, a=0.80)
    z = ss(0.05, 0.6, blobs(h, W, dots, 67, 0.4) * (0.6 + 0.6 * n3))
    s.paint(z, "#0f0c0a", 0.92, a=0.92)
    # ash that no cloth ever reached
    a = ss(0.50, 1.05, v + (n1 - 0.5) * 0.55 + (n3 - 0.5) * 0.25)
    s.paint(a, T.col("#7d7871") * (0.6 + 0.6 * n3)[..., None], 0.95, a=0.72)
    s.relief(a * n3 * 0.03)
    s.paint(crack, "#14100c", 0.4, a=0.5)
    # a rest was too short, twice
    for x in (330, 1420):
        q = blur(strokes(h, W, [([(x, 2), (x + 30, 0.42 * h)], 44, 1.0)], "u", 1), 10, "u")
        s.paint(q, "#1a120b", 0.7, a=0.75)
    chip(s, 68, 0.5)
    s.litter(70, 1.6, 0.8)
    return s


def tin():
    """Front of a litre of emulsion."""
    box, px = GOODS1["tin"], 93.0
    w, h = size(box, px)
    A, B = w / MM, h / MM
    NV, CR, MG = "#22303a", "#d6cbaf", "#cdbf9b"
    a = Art(A, B, px * MM, CR)
    a.rect(0, 0, A, 15, NV)
    a.text(6, 4.0, "HOLLIS & DREW", "oswald", 6.6, CR, "l", 60, wght=600, track=0.7)
    a.text(A - 6, 5.6, "TRADE EMULSION", "oswald", 3.8, CR, "r", 42, wght=500, track=0.4)
    a.text(A / 2, 21.0, "MAGNOLIA", "bevan", 20, NV, "c", 104)
    a.rect(8, 45.4, A - 16, 0.8, NV)
    a.text(A / 2, 48.8, "MATT. COVERS MOST THINGS.", "oswald", 4.8, NV, "c", 100, wght=500, track=0.5)
    a.text(8, 59.4, "1 LITRE", "oswald", 6.0, NV, "l", wght=600)
    a.text(A - 8, 60.2, "ONE COAT, IF YOU ARE NOT FUSSY", "oswald", 3.4, NV, "r", wght=500)
    s = worn(a.done(), w, h, px, 80, gloss=0.4, paper="#b9ab8c", rub=0.2, corner=0.8, scuff=1.3)
    # and how it got out: over the edge and down across its own name
    r = np.random.default_rng(81)
    it = []
    for x, L, b in ((90, 0.9, 46), (150, 0.55, 30), (205, 0.32, 22), (520, 0.62, 26), (560, 1.0, 40), (640, 0.4, 24)):
        it.append((T.curve(r, x, -8, math.pi / 2, L * s.h, 0.06, 14), float(b), 1.0))
    k = strokes(s.h, s.w, it, False)
    k = np.maximum(k, blobs(s.h, s.w, [(p[0][-1][0], p[0][-1][1], p[1] * 0.72) for p in it], 82, 0.10))
    top = ss(0.22 * px, 0.14 * px, np.mgrid[0:s.h, 0:s.w][0] - 18 * np.sin(np.arange(s.w) / 60.0)[None, :])
    z = np.clip(blur(np.maximum(ss(0.2, 0.7, k), top), 4.0, False), 0, 1)
    m = ss(0.40, 0.52, z)
    s.paint(m, T.col("#c9ba94") * (0.88 + 0.18 * s.noise(1.0, 83, 4))[..., None], 0.32, a=1.0, flat=0.9)
    s.relief(ss(0.25, 0.95, z) * 0.14)
    s.mul(np.clip(blur(m, 5.0, False) - m, 0, 1), "#3a3226", 0.7)
    filth(s, 84, 0.8)
    return s


BROWN = "#5a3620"          # the shoe, as its leather comes out after the tint


def stitch():
    """A seam in leather: thread every 0.24 m, in its own groove, some of it gone. 16 m along the strip."""
    y0, y1 = GOODS1["stitch"]
    h, px = y1 - y0, 128.0
    k = 3
    s = Sheet(W, h, px, BROWN, 0.55, wrap="u")
    g = s.noise(0.12, 90, 4, 0.7)
    s.c = s.c * (0.62 + 0.7 * g)[..., None] * (0.85 + 0.3 * s.noise(2.5, 91, 4))[..., None]
    n = 66
    r = np.random.default_rng(92)
    X, Y = np.meshgrid((np.arange(W * k) + 0.5) / k, (np.arange(h * k) + 0.5) / k)
    p = W / n
    i = np.floor(X / p).astype(int) % n
    u = (X / p) % 1.0
    gone = r.random(n) < 0.10
    jit = r.normal(0, 1.4, n)
    mid = h / 2 + jit[i] + (u - 0.5) * 7
    d = np.hypot(np.clip(np.abs(u - 0.5) - 0.24, 0, 1) * p, Y - mid)
    m = ss(7.4, 6.0, d) * ~gone[i]
    tw = 0.6 + 0.4 * np.sin((X * 0.75 + (Y - mid) * 1.1))
    m, tw, hole = (T._resize(q.astype(F), W, h) for q in (m, tw, ss(4.6, 3.2, np.hypot((np.minimum(u, 1 - u)) * p, Y - h / 2))))
    groove = np.exp(-((np.arange(h)[:, None] - h / 2) / 9.0) ** 2) * np.ones((1, W))
    s.relief(-groove.astype(F) * 0.05)
    s.mul(groove * 0.8, "#6d5236", 0.8)
    s.paint(hole, "#0f0a07", 0.95, a=0.95)
    s.paint(m, T.col("#c3aa7c") * (0.55 + 0.6 * tw)[..., None], 0.85, a=1.0)
    s.relief(blur(m, 1.0, "u") * 0.06 + m * tw * 0.012)
    s.mul(np.clip(blur(m, 2.6, "u") - m, 0, 1), "#1d120a", 0.9)
    s.dirt(ss(0.4, 1.0, s.noise(0.8, 93, 5, 0.7)), "#4a3a28", 0.55, 0.1, 94, 0.7)
    return s


def snap():
    """Where glazed ware has broken: earth between two skins of glass. 16 m along, 0.4 m high."""
    y0, y1 = GOODS1["snap"]
    h = y1 - y0
    s = Sheet(W, h, 128, "#bfae8c", 0.93, wrap="u")
    g, q = s.noise(0.05, 95, 3, 0.75), s.noise(0.7, 96, 5, 0.66)
    s.c = s.c * (0.68 + 0.45 * g + 0.10 * q)[..., None]
    s.relief(g * 0.02 + q * 0.03)
    v = (np.arange(h) + 0.5)[:, None] * np.ones((1, W))
    e = np.minimum(v, h - v) + (q - 0.5) * 3
    s.paint(ss(5.0, 3.0, e), "#1c2f25", 0.12, a=0.95)
    s.dirt(ss(0.45, 1.0, s.noise(0.6, 97, 5, 0.7)), "#6a553c", 0.6, 0.0, 98, 0.7)
    return s


def drab():
    """Dropper bottle of model paint, 25 mm thick: soft plastic with the paint behind it, and the label round it. Turned on the sheet: once round goes up."""
    box, px = GOODS1["drab"], 94.5
    w, h = (box[3] - box[1]) / px, (box[2] - box[0]) / px
    A, B = w / MM, h / MM
    MUD, PA, INK = "#57452c", "#cfc4a6", "#1d1b18"
    a = Art(A, B, px * MM, MUD)
    a.rect(0, 5.6, A, B - 11.2, PA)
    a.rect(0, 5.6, A, 7.4, INK)
    a.rect(0, B - 9.0, A, 3.4, MUD)
    for x, s in ((A * 0.25, 0), (A * 0.75, 1)):
        if s == 0:
            a.text(x, 6.5, "DRAB", "anton", 5.4, PA, "c", track=0.5)
            a.text(x, 15.0, "15", "anton", 6.6, INK, "c")
            a.text(x, 23.0, "OTHER MUD", "oswald", 3.7, INK, "c", 33, wght=700)
            a.text(x, 28.0, "ACRYLIC  MATT  17 ml", "oswald", 2.0, INK, "c", 33, wght=500, track=0.1)
        else:
            a.text(x, 7.6, "MODEL COLOUR", "oswald", 3.2, PA, "c", 33, wght=600, track=0.3)
            a.lines(x - 16.6, 14.6, ["SHAKE WELL. NO, WELL.", "THIN WITH WATER.", "NOT WITH TEA. DRIES", "DARKER THAN YOU HOPED."], "oswald", 2.35, INK, 1.42, "l", 33, wght=500)
    s = worn(a.done(), w, h, px, 430, gloss=0.34, paper="#b9ad90", rub=0.12, corner=0.0001, scuff=1.6, sides="")
    # a run of paint down one side, thumbed
    s.dirt(ss(0.55, 0.9, s.noise(0.9, 431, 5, 0.65, (2.4, 0.5))), "#4b3a24", 0.9, 0.5, 432, 0.35)
    return s


def turned_up(s):
    """The same sheet turned a quarter to the left: what ran to the right now runs up."""
    for k in ("c", "r", "m", "ao"):
        setattr(s, k, np.rot90(getattr(s, k)).copy())
    n = np.rot90(s.n)
    s.n = np.stack([-n[..., 1], n[..., 0]], -1)
    s.w, s.h = s.h, s.w
    return s


def goods1():
    S = Sheet(W, W, 100, "#5f584b", 0.7, wrap=False)
    for k, fn in (("can", can), ("mug", mug), ("tin", tin)):
        into(S, fn(), *GOODS1[k][:2])
    into(S, label("beer_label", GOODS1["label"], 100, at=(545, 150)), *GOODS1["label"][:2])
    into(S, label("beer_back", GOODS1["back"], 120, at=(330, 250)), *GOODS1["back"][:2])
    into(S, label("beer_neck", GOODS1["neck"], 140, at=(60, 60)), *GOODS1["neck"][:2])
    into(S, turned_up(drab()), *GOODS1["drab"][:2])
    for k, fn in (("band", band), ("tray", tray), ("stitch", stitch), ("snap", snap)):
        into(S, fn(), 0, GOODS1[k][0])
    S.save("floor_goods1", 90)


# ---------------------------------------------------------------- 2: flat things

def cell():
    """MONDAY, 12 V: the front of a car battery, 200 x 120 mm."""
    box, px = GOODS2["cell"], 80.0
    w, h = size(box, px)
    A, B = w / MM, h / MM
    BK, YE, CR, RD = "#1c1a19", "#c99622", "#d3c8ac", "#8f2318"
    a = Art(A, B, px * MM, YE)
    a.rect(0, 0, A, 23, BK)
    a.text(10, 6.2, "CAR BATTERY", "oswald", 10.0, YE, "l", wght=600, track=1.4)
    a.text(A - 10, 6.2, "12 V  44 Ah", "oswald", 10.0, CR, "r", wght=600)
    a.text(A / 2, 30.0, "MONDAY", "anton", 46, BK, "c", A - 22)
    a.rect(0, 84.5, A, B - 84.5, BK)
    a.text(10, 89.6, "STARTS EVENTUALLY", "oswald", 11.0, CR, "l", 106, wght=600, track=0.6)
    a.text(10, 106.5, "Maintenance free. Nobody has ever checked.", "barlow", 4.4, CR, "l", 112, wght=500)
    # acid, eyes, children: what the small signs mean is written under them
    for i, t in enumerate(("ACID", "EYES", "BANG")):
        x = A - 62 + i * 21
        a.poly([(x, 88.5), (x + 9.0, 104.5), (x - 9.0, 104.5)], YE)
        a.poly([(x, 92.0), (x + 6.4, 103.0), (x - 6.4, 103.0)], BK)
        if i == 0:
            a.oval(x, 100.2, 1.7, fill=YE)
            a.poly([(x, 94.6), (x + 1.5, 99.6), (x - 1.5, 99.6)], YE)
        elif i == 1:
            a.oval(x, 99.4, 3.4, 1.9, fill=YE)
            a.oval(x, 99.4, 1.1, fill=BK)
        else:
            q = [(x + (3.6 if j % 2 == 0 else 1.7) * math.cos(j * math.pi / 8), 99.4 + (3.6 if j % 2 == 0 else 1.7) * math.sin(j * math.pi / 8)) for j in range(16)]
            a.poly(q, YE)
        a.text(x, 106.6, t, "oswald", 4.0, YE, "c", wght=600)
    im = a.done()
    s = worn(im, w, h, px, 200, gloss=0.36, paper="#a89c84", rub=0.25, corner=1.2, scuff=1.6, film=0.3)
    eaten(s, 220)
    return s


def eaten(s, seed, a=1.0):
    """What acid leaves: bleached runs from above, white bloom at their edges."""
    r = np.random.default_rng(seed)
    it = [(T.curve(r, r.random() * s.w, -10, math.pi / 2, r.uniform(0.25, 1.0) * s.h, 0.10, 14), float(r.uniform(0.10, 0.5) * s.px), [1.0 - 0.055 * i for i in range(15)]) for _ in range(7)]
    k = blur(strokes(s.h, s.w, it, False), 3.0, False) * (0.6 + 0.5 * s.noise(0.25, seed + 1, 4, 0.7))
    m = ss(0.25, 0.6, k)
    s.paint(m, "#b7ab8f", 0.85, a=0.55 * a)
    e = np.clip(blur(m, 0.05 * s.px, False) * 2 * (1 - m), 0, 1)
    g = s.noise(0.05, seed + 2, 3, 0.75)
    s.paint(e * ss(0.3, 0.7, g), "#c9d2c4", 0.95, a=0.8 * a)
    s.relief(e * g * 0.03)


def cell_top():
    """What it says between the terminals, 203 x 50 mm."""
    box, px = GOODS2["cell_top"], 80.0
    w, h = size(box, px)
    A, B = w / MM, h / MM
    a = Art(A, B, px * MM, "#1c1a19")
    a.rect(2, 2, A - 4, B - 4, None, 1.5, "#c99622", 1.0)
    a.text(12, 8, "MONDAY", "anton", 15, "#c99622", "l")
    a.text(12, 29, "MOORSIDE ACCUMULATORS LTD.", "oswald", 4.6, "#cabd9c", "l", wght=500, track=0.4)
    a.text(12, 37, "FITTED:            /             SORRY:            /", "oswald", 4.6, "#cabd9c", "l", wght=500)
    a.text(31, 34.2, "4   99", "hand", 7.0, "#cabd9c", "l")
    a.text(A - 12, 8.0, "DO NOT LICK", "oswald", 9.0, "#cabd9c", "r", wght=600, track=0.5)
    a.text(A - 12, 21.0, "THE POSTS. YOU WERE TOLD ABOUT THE SMALL ONES.", "oswald", 3.4, "#cabd9c", "r", 82, wght=500)
    s = worn(a.done(), w, h, px, 230, gloss=0.42, paper="#8f8672", rub=0.25, corner=1.0, scuff=1.6)
    eaten(s, 240, 0.8)
    return s


def name():
    """Plate on the dock of the vacuum cleaner."""
    box, px = GOODS2["name"], 100.0
    w, h = size(box, px)
    A, B = w / MM, h / MM
    a = Art(A, B, px * MM, "#24262a")
    a.rect(1.6, 1.6, A - 3.2, B - 3.2, None, 6.0, "#8f8d86", 0.8)
    a.text(A / 2, 6.4, "FLOOR FRIEND", "overpass", 11.6, "#c4c0b4", "c", 122, wght=600, track=1.6)
    a.text(A / 2, 23.8, "HOME STATION", "overpass", 5.0, "#8f8d86", "c", 74, wght=600, track=1.8)
    return worn(a.done(), w, h, px, 250, gloss=0.30, paper="#6d6b66", rub=0.14, corner=0.8, scuff=1.6, tone=1.0, grain=0.25)


def warn():
    box, px = GOODS2["warn"], 100.0
    w, h = size(box, px)
    A, B = w / MM, h / MM
    BK, YE = "#1c1a19", "#c99622"
    a = Art(A, B, px * MM, YE)
    a.rect(1.4, 1.4, A - 2.8, B - 2.8, None, 1.5, BK, 0.7)
    a.poly([(12.5, 6.0), (20.5, 20.0), (4.5, 20.0)], BK)
    a.poly([(12.5, 9.2), (17.7, 18.4), (7.3, 18.4)], YE)
    a.rect(11.8, 11.6, 1.4, 4.0, BK)
    a.oval(12.5, 17.0, 0.8, fill=BK)
    a.text(23.4, 6.0, "KEEP CLEAR", "oswald", 6.2, BK, "l", 34, wght=700)
    a.text(23.4, 14.8, "OF THE FRONT", "oswald", 4.6, BK, "l", 34, wght=600)
    a.lines(5, 24.6, ["Appliance returns without warning.", "Remove pets, laces, small dolls.", "Do not stand between it and this."], "barlow", 3.0, BK, 1.72, "l", 53, wght=600)
    a.text(5, 40.2, "24 V", "oswald", 2.9, BK, "l", wght=600)
    a.text(A - 5, 40.2, "IP 20", "oswald", 2.9, BK, "r", wght=600)
    return worn(a.done(), w, h, px, 260, gloss=0.40, paper="#a89670", rub=0.18, corner=1.0, scuff=1.4)


def note(box, px, seed, rows, tone="#c4a868"):
    """Masking tape with marker on it. rows: (x, y, size, text, colour, angle, width)."""
    w, h = size(box, px)
    A, B = w / MM, h / MM
    a = Art(A, B, px * MM, tone, 2)
    for i, (x, y, k, t, c, an, b) in enumerate(rows):
        write(a, x, y, t, "hand", k, c, seed + i, an, 0.8, b)
    s = worn(a.done(), w, h, px, seed, gloss=0.86, paper="#d9c79a", rub=0.10, corner=0.4, scuff=0.8, dirt=1.2, sides="lr")
    n = noise(s.h, s.w, 0.07 * px, seed + 9, 3, 0.7, (0.4 * 3, 3.0) if w > h else (3.0, 0.4), False)
    s.relief((n - 0.5) * 0.007)
    s.c *= (0.86 + 0.26 * n)[..., None]
    return s


def seat():
    """Brass plate under the seat of the stool, 125 x 62 mm."""
    box, px = GOODS2["seat"], 80.0
    w, h = size(box, px)
    A, B = w / MM, h / MM
    a = Art(A, B, px * MM, None, 2)
    c = "#ffffff"
    a.rect(4, 4, A - 8, B - 8, None, 2.0, c, 0.9)
    a.text(A / 2, 9.0, "PROPERTY OF", "oldb", 5.4, c, "c")
    a.text(A / 2, 17.4, "THE OLD REGRET", "oldb", 11.4, c, "c", 104)
    a.text(A / 2, 34.0, "NOT TO LEAVE THE BAR", "oldb", 6.4, c, "c", 96)
    a.text(A / 2, 46.4, "(4 OF 6)", "oldb", 5.4, c, "c")
    m = K.arr(a.done().resize((round(w * px), round(h * px)), K.Image.LANCZOS))[..., 3]
    s = Sheet(round(w * px), round(h * px), px, "#8d7138", 0.34, 0.92, False)
    p = T.piece("Metal009", 12.8, s.w, s.h, px, wrap=False)
    l = T.lum(p["diff"])
    s.c *= (0.55 + 0.45 * l / l.mean())[..., None]
    s.n = p["nor"] * 0.4
    big, n2 = s.noise(2.5, 270, 5), s.noise(0.10, 271, 4, 0.75)
    s.c *= (0.80 + 0.35 * big)[..., None]
    s.paint(m, "#17110a", 0.85, 0.1, 0.92)
    s.relief(-blur(m, 0.8, False) * 0.03)
    s.paint(ss(0.55, 0.9, s.noise(1.4, 272, 6, 0.66)) * ss(0.3, 0.7, n2), "#4f5a3c", 0.7, 0.2, 0.55)
    k = T.scratches(s.h, s.w, 420, 273, (0.3 * px, 5 * px), (0.5, 1.4), None, 0.4, 0.12, 2.0, False)
    s.paint(k, "#c7a65c", 0.3, 0.95, 0.6)
    _, _, d, _ = edges(s.h, s.w, px)
    s.dirt(np.exp(-d / 0.25), "#3a2f1f", 0.7, 0.4, 274, 0.6)
    for x, y in ((0.32, 0.32), (w - 0.32, 0.32), (0.32, h - 0.32), (w - 0.32, h - 0.32)):
        yy, xx = np.mgrid[0:s.h, 0:s.w] / px
        q = np.hypot(xx - x, yy - y)
        s.paint(ss(0.16, 0.13, q), "#7d6330", 0.3, 0.9, 1.0)
        s.paint(np.exp(-((q - 0.16) / 0.02) ** 2), "#17110a", 0.9, 0.1, 0.9)
        s.relief(ss(0.17, 0.05, q) * 0.05)
    filth(s, 275, 0.9)
    return s


def insole():
    """The heel of the insole, 72 x 94 mm, toe above: what one drives up."""
    box, px = GOODS2["insole"], 90.0
    w, h = size(box, px)
    A, B = w / MM, h / MM
    H, W_ = round(h * px), round(w * px)
    s = Sheet(W_, H, px, "#8e6b45", 0.72, wrap=False)
    p = T.piece("floor_leather", 12.8, W_, H, px, wrap=False, at=(0.4, 0.2))
    l = T.lum(p["diff"])
    s.c = T.col("#93704a") * (0.45 + 0.55 * np.clip(l / l.mean(), 0.3, 2.0))[..., None]
    s.n = p["nor"] * 0.7
    n1, n2 = s.noise(1.6, 280, 6, 0.64), s.noise(0.09, 281, 4, 0.75)
    a = Art(A, B, px * MM, None, 2)
    G = "#cfa94c"
    a.text(A / 2, 20.0, "PLOD", "bevan", 17, G, "c", 58)
    a.rect(8, 41.4, A - 16, 0.8, G)
    a.text(A / 2, 45.0, "& SON", "oldb", 8.0, G, "c")
    a.text(A / 2, 57.6, "GENTLEMEN'S FOOTWEAR", "oldb", 3.9, G, "c", 58)
    a.text(A / 2, 64.4, "MOORSIDE", "oldb", 3.9, G, "c", track=0.6)
    a.text(A / 2, 74.0, "9½  WIDE", "oldb", 5.4, G, "c")
    m = K.arr(a.done().resize((W_, H), K.Image.LANCZOS))[..., 3] * ss(0.16, 0.44, n1 * 0.55 + n2 * 0.5)
    s.paint(m, G, 0.38, 0.55, 0.95)
    s.relief(-blur(K.arr(a.done().resize((W_, H), K.Image.LANCZOS))[..., 3], 0.8, False) * 0.012)
    # nineteen years of one heel: dark, polished, a rim of salt
    Y, X = np.mgrid[0:H, 0:W_].astype(F) / px
    q = np.hypot((X - w / 2) / 1.9, (Y - h * 0.60) / 2.6) + (n1 - 0.5) * 0.35
    s.mul(ss(1.05, 0.55, q), "#7a5a3a", 0.60)
    s.r -= ss(1.0, 0.4, q) * 0.22
    s.paint(np.exp(-((q - 1.06) / 0.035) ** 2) * ss(0.3, 0.7, n2), "#c9b894", 0.95, a=0.6)
    k = T.scratches(H, W_, 380, 283, (0.3 * px, 5 * px), (0.5, 1.4), math.pi / 2, 0.5, 0.12, 2.0, False)
    s.paint(k, "#b89468", 0.85, a=0.55)
    filth(s, 284, 1.2)
    return s


def video(box, side):
    """WEDDING. No: SNOOKER. 78 x 48 mm on its face, 147 x 19.5 mm on its back."""
    px = 110.0 if not side else 100.0
    w, h = size(box, px)
    A, B = w / MM, h / MM
    PA, OR, BK, BL = "#d3c9ae", "#c2521f", "#1d1b18", "#1c2c66"
    a = Art(A, B, px * MM, PA)
    if side:
        a.rect(0, 0, 20, B, OR)
        a.text(10, 6.0, "E 180", "oswald", 7.0, PA, "c", 17, wght=600)
        a.line([(24, 15.8), (A - 4, 15.8)], "#a89c80", 0.3)
        write(a, 25, 4.8, "WEDDING", "hand", 8.4, BL, 3, 0.5, 0.8, 46)
        for y in (6.8, 9.2, 11.0):
            a.line([(23.5, y + 0.5), (48, y - 0.7), (73, y + 0.6)], BK, 1.2)
        write(a, 78, 4.2, "SNOOKER '03", "hand", 9.6, BK, 5, -0.4, 0.8, 63)
    else:
        a.rect(0, 0, A, 9.6, OR)
        a.text(4, 2.6, "VIGIL", "racing", 5.6, PA, "l")
        a.text(A - 4, 3.0, "VIDEO CASSETTE  E 180", "oswald", 3.7, PA, "r", wght=600)
        for y in (19, 27, 35):
            a.line([(4, y), (A - 4, y)], "#a89c80", 0.3)
        write(a, 6, 11.6, "WEDDING", "hand", 6.6, BL, 7, 0.6, 0.8, 40)
        for y in (13.4, 15.4, 17.0):
            a.line([(5, y), (26, y - 0.8), (47, y + 0.5)], BK, 0.9)
        write(a, 6, 20.2, "SNOOKER FINAL", "hand", 7.0, BK, 9, 0.0, 0.8, 66)
        write(a, 6, 29.0, "(first half)", "gochi", 5.2, BK, 11, -0.4, 0.6)
        a.text(4, 39.8, "DO NOT TAPE OVER", "oswald", 3.6, "#8f2318", "l", 34, wght=600)
        a.text(A - 4, 40.2, "SP / LP / DON'T KNOW", "oswald", 2.8, BK, "r", 32, wght=500)
    return worn(a.done(), w, h, px, 300 + side * 20, gloss=0.55, paper="#e0d6bd", rub=0.14, corner=0.6, scuff=1.2)


def cassette():
    """90 minutes for the van, 89 x 40.6 mm. The window is punched out by the model."""
    box, px = GOODS2["cassette"], 110.0
    w, h = size(box, px)
    A, B = w / MM, h / MM
    PA, BK, BL = "#d3c9ae", "#1d1b18", "#1c2c66"
    a = Art(A, B, px * MM, PA)
    a.rect(0, 0, A, 5.4, "#365a52")
    a.text(4, 1.2, "MURMUR", "oswald", 3.4, PA, "l", wght=700, track=0.8)
    a.text(A - 4, 1.2, "C 90", "oswald", 3.4, PA, "r", wght=700)
    a.oval(9.0, 12.4, 4.0, fill="#365a52")
    a.text(9.0, 9.8, "B", "oswald", 5.4, PA, "c", wght=700)
    a.line([(16, 16.0), (A - 4, 16.0)], "#a89c80", 0.3)
    write(a, 17, 7.4, "DALE'S DRIVING MIX", "hand", 6.6, BL, 21, 0.6, 0.8, 66)
    a.rect(0, 33.4, A, B - 33.4, "#365a52")
    write(a, 6, 34.6, "side A is the same song", "gochi", 4.2, PA, 23, 0.0, 0.6, A - 13)
    return worn(a.done(), w, h, px, 340, gloss=0.5, paper="#e0d6bd", rub=0.14, corner=0.5, scuff=1.3)


def matchbox(box, strike=False):
    """MARTYR safety matches, 53 x 36 mm; its striking side."""
    px = 115.0
    w, h = size(box, px)
    A, B = w / MM, h / MM
    if strike:
        s = Sheet(round(w * px), round(h * px), px, "#3a2119", 0.95, wrap=False)
        g = s.noise(0.02, 360, 2, 0.7)
        s.c *= (0.6 + 0.8 * g)[..., None]
        s.relief(g * 0.012)
        r = np.random.default_rng(361)
        k = strokes(s.h, s.w, [([(x, y), (x + r.uniform(60, 260), y + r.uniform(-8, 8))], float(r.uniform(2, 7)), float(r.uniform(0.3, 1.0))) for x, y in zip(r.random(60) * s.w, r.random(60) * s.h)], False)
        s.paint(k * ss(0.2, 0.7, g + 0.2), "#8d7a62", 0.9, a=0.6)
        filth(s, 362, 0.6)
        return s
    BL, YE, RD, CR = "#23405a", "#c99a33", "#94281b", "#d8cba6"
    a = Art(A, B, px * MM, YE)
    a.rect(1.4, 1.4, A - 2.8, B - 2.8, None, 0.0, RD, 0.6)
    a.rect(2.6, 2.6, A - 5.2, B - 5.2, RD)
    a.oval(A / 2, 19.6, 9.6, fill=YE)
    for i in range(24):
        q = 2 * math.pi * i / 24
        a.line([(A / 2 + 10.2 * math.cos(q), 19.6 + 10.2 * math.sin(q)), (A / 2 + 12.8 * math.cos(q), 19.6 + 12.8 * math.sin(q))], YE, 0.6)
    # one match, bent, still smiling a little: no, only bent
    a.line([(A / 2 + 3.6, 27.2), (A / 2 + 2.2, 20.0), (A / 2 - 2.6, 14.6)], CR, 1.5)
    a.oval(A / 2 - 3.1, 13.8, 1.5, 1.9, fill="#1d1b18")
    a.text(A / 2, 3.7, "MARTYR", "bevan", 5.4, CR, "c", 43)
    a.text(A / 2, 30.6, "SAFETY MATCHES", "oswald", 2.7, CR, "c", 44, wght=600, track=0.4)
    a.text(5.6, 13.2, "AV.", "oldb", 2.4, CR, "l")
    a.text(5.6, 16.4, "38", "oldb", 3.6, CR, "l")
    a.text(A - 5.6, 13.2, "USED", "oldb", 2.4, CR, "r")
    a.text(A - 5.6, 16.4, "31", "oldb", 3.6, CR, "r")
    return worn(a.done(), w, h, px, 370, gloss=0.6, paper="#d6c8a4", rub=0.16, corner=0.5, scuff=1.4)


def rating():
    """Under and beside sockets, 51 x 26 mm."""
    box, px = GOODS2["rating"], 150.0
    w, h = size(box, px)
    A, B = w / MM, h / MM
    a = Art(A, B, px * MM, "#b9b5a8")
    BK = "#1d1b18"
    a.text(3, 2.8, "TEDIUM", "racing", 4.4, BK, "l", 25)
    a.text(A - 3, 3.4, "4 WAY  2 METRE", "oswald", 2.9, BK, "r", 18.5, wght=600)
    a.rect(3, 9.2, A - 6, 0.4, BK)
    a.lines(3, 11.0, ["MAX 13 A. ADD THEM UP.", "NOT FOR HEATERS. NOT FOR OTHER", "EXTENSION LEADS. YOU KNOW WHO YOU ARE."], "oswald", 2.5, BK, 1.55, "l", A - 6, wght=500)
    return worn(a.done(), w, h, px, 380, gloss=0.42, paper="#8f8b80", rub=0.10, corner=0.4, scuff=1.3)


def core():
    """Inside of a roll of tape: grey board wound in a spiral, the maker's name over and over. 15.4 x 3.1 m."""
    box, px = GOODS2["core"], 100.0
    w, h = size(box, px)
    A, B = w / MM, h / MM
    a = Art(A, B, px * MM, None, 2)
    for i in range(3):
        x = 40 + i * 80
        a.text(x, 10.0 + (i % 2) * 18, "GRIPE", "anton", 9.4, "#7c1f1a", "c", ang=0)
        a.text(x, 21.6 + (i % 2) * 18, "GAFFER 50 mm x 25 m", "oswald", 3.4, "#1d1b18", "c", wght=500)
        for q in (x + 40, x - 200):
            a.text(q, 13.0 + ((i + 1) % 2) * 18, "THIS IS THE END OF IT", "oswald", 3.4, "#1d1b18", "c", wght=500)
    s = Sheet(round(w * px), round(h * px), px, "#9b9080", 0.88, wrap="u")
    p = T.piece("Cardboard005", 12.8, s.w, s.h, px, wrap="u")
    l = T.lum(p["diff"])
    s.c *= (1 + (l - blur(l, 30, "u")) * 2.0)[..., None]
    s.n = p["nor"] * 0.8
    n2 = s.noise(0.08, 390, 4, 0.75)
    Y, X = np.mgrid[0:s.h, 0:s.w].astype(F)
    t = ((X + Y * 1.9) % (s.w / 2.0)) / px
    s.mul(np.exp(-((t - 0.05) / 0.03) ** 2), "#3f372b", 0.8)
    s.relief(ss(0.0, 0.04, t) * ss(1.6, 0.2, t) * 0.03)
    q = K.arr(a.done().resize((s.w, s.h), K.Image.LANCZOS))
    s.paint(q[..., 3] * ss(0.15, 0.5, n2 * 0.6 + s.noise(0.9, 391, 5) * 0.5), q[..., :3], 0.8, a=0.85)
    k = T.scratches(s.h, s.w, 300, 392, (0.3 * px, 3 * px), (0.6, 1.6), None, 0.4, 0.2, 2.0, "u")
    s.paint(k, "#c2b8a4", 0.9, a=0.5)
    filth(s, 393, 1.1)
    return s


def layers(box):
    """Side of the roll: a hundred turns of silver tape, lint in the glue."""
    w, h = box[2] - box[0], box[3] - box[1]
    s = Sheet(w, h, 100, "#6f7074", 0.45, wrap="u")
    r = np.random.default_rng(400)
    q = blur(np.repeat(r.random(h).astype(F)[:, None], w, 1), 0.7, "u")
    q = (q - q.min()) / (q.max() - q.min())
    s.c *= (0.45 + 0.8 * q)[..., None]
    s.relief(q * 0.03)
    n = s.noise(0.5, 401, 5, 0.7, (0.3, 2.0))
    s.dirt(ss(0.35, 0.9, n), "#4a3f30", 0.8, 0.3, 402, 0.7)
    f = T.hairs(h, w, 26, 403, (30, 120), (0.8, 1.6), "u")
    s.paint(f, "#b7aa92", 0.9, a=0.8)
    return s


def pat(box):
    """Portable appliance testing, on the plug: 26 x 14 mm."""
    w, h = (box[2] - box[0]) / 150.0, (box[3] - box[1]) / 150.0
    A, B = w / MM, h / MM
    a = Art(A, B, 150 * MM, "#c9c4b4")
    a.rect(0, 0, A, 3.8, "#8f2318")
    a.text(A / 2, 0.8, "FAILED", "oswald", 2.3, "#d8d0bc", "c", wght=700, track=0.6)
    for y, t in ((4.9, "DATE"), (7.6, "BY"), (10.3, "IN USE")):
        a.text(1.4, y, t, "oswald", 1.45, "#1d1b18", "l", wght=600)
        a.rect(8.2, y + 1.9, A - 9.4, 0.12, "#8f8b80")
    a.text(9, 4.3, "3/11/03", "gochi", 2.3, "#1c2c66", "l")
    a.text(9, 7.0, "D. Pritchard", "gochi", 2.2, "#1c2c66", "l", 15.5)
    a.text(9, 9.7, "yes", "gochi", 2.2, "#1c2c66", "l")
    return worn(a.done(), w, h, 150.0, 410, gloss=0.4, paper="#8f8b80", rub=0.06, corner=0.2, scuff=1.0)


def goods2():
    G = GOODS2
    BK, BL, RD = "#1b1a18", "#1c2c66", "#8c2417"
    S = Sheet(W, W, 100, "#5f584b", 0.7, wrap=False)
    for k, s in (("cell", cell()), ("cell_top", cell_top()), ("name", name()), ("warn", warn()), ("seat", seat()), ("insole", insole()), ("video", video(G["video"], 0)),
                 ("video_side", video(G["video_side"], 1)), ("cassette", cassette()), ("matchbox", matchbox(G["matchbox"])), ("strike", matchbox(G["strike"], True)),
                 ("rating", rating()), ("core", core()), ("layers", layers(G["layers"])), ("pat", pat(G["pat"])),
                 ("note", note(G["note"], 100.0, 420, ((7, 4.6, 11.0, "DO NOT MOVE.", BK, 0.5, 128), (9, 19.4, 9.4, "HE GETS LOST.", BK, 0.3, 98), (126, 21.6, 7.4, "D.P.", BK, 2, None))))):
        into(S, s, *G[k][:2])
    for i, (t, c, k, b) in enumerate((("FRIDGE", BK, 9.6, 34), ("KETTLE", BK, 9.6, 34), ("HEATER (NO)", RD, 7.6, 37), ("?", BK, 11.0, None), ("HIM", BL, 9.0, None))):
        box = G["tapes"][i]
        x = {"?": 18, "HIM": 9}.get(t, 3.5)
        into(S, note(box, 110.0, 440 + 20 * i, ((x, 4.0, k, t, c, 1.0 - 0.6 * i, b),)), *box[:2])
    S.save("floor_goods2", 90)


ALL = dict(goods1=goods1, goods2=goods2)

if __name__ == "__main__":
    n = [q for q in sys.argv[1:] if q in ALL] or list(ALL)
    for q in n:
        ALL[q]()
    for a in sys.argv:
        if a.startswith("--look="):
            T.board([(q, T.lit("floor_" + q)) for q in n], a.split("=", 1)[1], 2 if len(n) > 1 else 1, (1500, 1500))
