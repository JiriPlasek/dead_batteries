"""The sheet that many pieces share: strips of cut edges (corrugated board, books, plywood) and small printed things.

  .cache/venv/Scripts/python.exe tools/blender/floor/art_bits.py [--look=picture.jpg]          (after sets.py)
"""
import math
import os
import sys

import numpy as np

import tex as T
from atlas import BITS
from tex import Sheet, blur, noise, ss, strokes
import paintkit as K
from paintkit import Art

F = np.float32
W = 2048


def band(s, rows, c, n=None, r=0.85, m=0.0, guard=7):
    """Puts a finished strip in place and repeats its first and last row outside, so that nothing bleeds in from far away."""
    y0, y1 = rows
    s.c[y0:y1], s.r[y0:y1], s.m[y0:y1] = c, r, m
    if n is not None:
        s.n[y0:y1] = n
    s.c[y0 - guard:y0], s.c[y1:y1 + guard] = s.c[y0], s.c[y1 - 1]


def slopes(z, px, wrap="u"):
    q = Sheet(z.shape[1], z.shape[0], px, wrap=wrap)
    q.relief(z)
    return q.n


def flute(s):
    """Cut edge of corrugated board: two papers, the wave between them, dark holes. 6.4 m across, 0.2 m high."""
    y0, y1 = BITS["flute"]
    h = y1 - y0
    k = 4
    X, Y = np.meshgrid(np.arange(W * 2) / (W * 2), (np.arange(h * k) + 0.5) / (h * k))
    jit = (noise(1, W * 2, 300, 1, 3, 0.6, wrap="u") - 0.5) * 0.5
    ph = X * 13 + jit * 0.35
    mid = 0.5 + 0.355 * np.sin(2 * math.pi * ph) * (0.9 + 0.2 * noise(1, W * 2, 200, 2, 2))
    d = np.abs(Y - mid)
    th = 0.075 * np.sqrt(1 + (0.355 * 2 * math.pi * 0.46 * np.cos(2 * math.pi * ph)) ** 2 * 0.55)
    wave = ss(th + 0.03, th - 0.01, d)
    lin = np.maximum(ss(0.135, 0.105, Y), ss(0.865, 0.895, Y))
    solid = np.maximum(wave, lin)
    fib = noise(h * k, W * 2, 14, 3, 4, 0.75, (0.5, 2.2), "u")
    c = T.col("#1f130a") * (1 - solid[..., None]) + T.col("#b08c62") * solid[..., None] * (0.62 + 0.55 * fib)[..., None]
    c = T._resize(c.astype(F), W, h)
    sol = T._resize(solid.astype(F), W, h)
    fray = noise(h, W, 26, 4, 5, 0.7, (0.4, 2.5), "u")
    c = c * (0.78 + 0.40 * fray)[..., None]
    band(s, (y0, y1), c, slopes(sol * 0.06, 320), 0.95)


def pages(s, rows, px, seed, tone, dark, old):
    """Edge of a closed book: hundreds of leaves, a few of them out of line, brown toward the covers."""
    y0, y1 = rows
    h = y1 - y0
    r = np.random.default_rng(seed)
    k = 4
    leaf = r.random(h * k).astype(F)
    leaf = nd_blur(leaf, 0.8)
    leaf = (leaf - leaf.min()) / (leaf.max() - leaf.min())
    wav = (noise(1, W, 500, seed + 1, 3, 0.5, wrap="u")[0] - 0.5) * 7 * k
    grp = (noise(1, W, 120, seed + 2, 3, 0.6, wrap="u")[0] - 0.5) * 2.4 * k
    yy = np.arange(h * k)[:, None] + wav[None, :] * 0.6 + grp[None, :]
    a = leaf[np.clip(yy, 0, h * k - 1).astype(int)]
    gat = np.zeros(h * k)          # sections of sixteen leaves, sewn: fine dark lines at even distances
    step = h * k / max(6, round(h / px / 0.26))
    for i in range(1, int(h * k / step)):
        gat = np.maximum(gat, np.exp(-((np.arange(h * k) - i * step) / (1.0 * k)) ** 2))
    g = gat[np.clip(yy, 0, h * k - 1).astype(int)]
    z = T._resize((a * 0.7 - g * 0.8).astype(F), W, h)
    a, g = T._resize(a.astype(F), W, h), T._resize(g.astype(F), W, h)
    streak = noise(h, W, 60, seed + 3, 4, 0.7, (0.10, 4.0), "u")
    c = T.col(tone) * (0.72 + 0.34 * a + 0.12 * streak)[..., None]
    c = c * (1 - g * 0.45)[..., None]
    t = np.arange(h) / h
    e = np.exp(-t / 0.10) + np.exp(-(1 - t) / 0.10)
    q = np.clip(e[:, None] * 0.6 + old * ss(0.45, 0.95, noise(h, W, 200, seed + 4, 5, 0.65, (0.7, 1.6), "u")), 0, 1)
    c = c * (1 - q[..., None] + T.col(dark) * q[..., None])
    st = ss(0.72, 0.86, noise(h, W, 300, seed + 5, 5, 0.6, (0.6, 1.0), "u"))
    c = c * (1 - st[..., None] * 0.55 + T.col("#8c6a3c") * st[..., None] * 0.55)
    # corners of leaves that somebody folded, slips left inside
    it = [([(x, y), (x + r.uniform(20, 120), y + r.uniform(-1.5, 1.5))], float(r.uniform(1.0, 2.4)), 1.0) for x, y in zip(r.random(16) * W, r.random(16) * h)]
    m = strokes(h, W, it, "u")
    c = c * (1 - m[..., None] * 0.7)
    band(s, rows, c, slopes(blur(z, 0.5, "u") * 0.020, px), 0.93)


def nd_blur(a, r):
    from scipy import ndimage as nd
    return nd.gaussian_filter1d(a, r, mode="wrap")


def ply(s):
    """Edge of the board: seven plies of maple, one red, one green, lacquer gone, dirt rubbed in."""
    y0, y1 = BITS["ply"]
    h = y1 - y0
    k = 3
    n = 7
    cols = ["#c79a63", "#7a2a22", "#c09058", "#c9a06c", "#2e5146", "#c2945c", "#b98a53"]
    c = np.zeros((h * k, W, 3), F)
    z = np.zeros((h * k, W), F)
    wob = (noise(1, W, 400, 11, 3, 0.6, wrap="u")[0] - 0.5) * 3 * k
    yy = np.arange(h * k)[:, None] + wob[None, :]
    t = yy / (h * k) * n
    i = np.clip(np.floor(t).astype(int), 0, n - 1)
    f = t - np.floor(t)
    for j in range(n):
        g = noise(h * k, W, 60, 20 + j, 5, 0.75, (0.05, 5.0 if j % 2 == 0 else 0.35), "u")
        q = T.col(cols[j]) * (0.70 + 0.55 * g)[..., None]
        c = np.where((i == j)[..., None], q, c)
    glue = np.minimum(f, 1 - f) < 0.055
    c = np.where(glue[..., None], c * 0.38, c)
    z = np.where(glue, -1.0, 0.0) + noise(h * k, W, 40, 31, 4, 0.7, (0.2, 1.5), "u") * 0.5
    c = T._resize(c, W, h)
    z = T._resize(z.astype(F), W, h)
    d = ss(0.45, 0.95, noise(h, W, 160, 32, 6, 0.7, (0.6, 1.8), "u"))
    c = c * (1 - d[..., None] * 0.6 + T.col("#4a3a2a") * d[..., None] * 0.6)
    band(s, (y0, y1), c, slopes(blur(z, 0.5, "u") * 0.012, 137), 0.72)


def rows_of(s):
    flute(s)
    pages(s, BITS["pages"], 128, 41, "#cdbb95", "#8f7147", 0.35)
    pages(s, BITS["pages2"], 128, 51, "#b9a06f", "#6f5230", 0.8)
    ply(s)


# ---------------------------------------------------------------- single prints

def place(s, im, x0, y0, x1, y1, rough=0.6, metal=0.0, wear=None, nor=None):
    q = K.arr(im.convert("RGB").resize((x1 - x0, y1 - y0), K.Image.LANCZOS))
    s.c[y0:y1, x0:x1], s.r[y0:y1, x0:x1], s.m[y0:y1, x0:x1] = q, rough, metal
    s.n[y0:y1, x0:x1] = 0 if nor is None else nor


def badge():
    """Middle of the fan's cage, 61 mm across."""
    a = Art(64, 64, 10.0, "#b3ada0")
    a.oval(32, 32, 30.4, fill="#b3ada0")
    a.oval(32, 32, 29.6, line="#4a453c", lw=0.5)
    a.oval(32, 32, 25.6, fill="#1c2f52")
    a.oval(32, 32, 24.4, line="#b3ada0", lw=0.5)
    a.text(32, 25.4, "SQUALL", "racing", 11.6, "#c9c2b0", "c", 42)
    a.line([(12, 41.4), (52, 41.4)], "#8e2a1c", 1.3)
    a.arc(32, 32, 20.6, "COOLING SINCE TUESDAY", "oswald", 2.4, "#c9c2b0", 90, 0.35, False, 500)
    a.arc(32, 32, 20.6, "MODEL 3", "oswald", 2.4, "#c9c2b0", 270, 0.35, True, 500)
    return K.aged(a.done(), 7, 0.12, 0.10, 0.45, edge=0.0, px=10.0, scuffs=0.35)


def sachet():
    """The little bag nobody eats, 35 x 41 mm."""
    a = Art(35, 41.5, 10.0, "#d5cfbf")
    a.rect(0, 0, 35, 4.0, "#bdb6a4")
    a.rect(0, 37.5, 35, 4.0, "#bdb6a4")
    for i in range(35):
        for y in (0.6, 2.2, 38.1, 39.7):
            a.oval(0.5 + i, y + 0.4, 0.22, fill="#a49c88")
    a.text(17.5, 7.4, "SILICA GEL", "oswald", 4.2, "#7c1f1a", "c", 30, wght=600)
    a.oval(17.5, 20.0, 5.6, line="#7c1f1a", lw=0.9)
    a.line([(13.6, 16.1), (21.4, 23.9)], "#7c1f1a", 0.9)
    a.oval(17.5, 18.4, 1.5, fill="#1f1a14")
    a.line([(17.5, 20.2), (17.5, 23.2)], "#1f1a14", 1.5)
    a.text(17.5, 28.0, "DO NOT EAT", "oswald", 3.3, "#1f1a14", "c", 30, wght=600)
    a.text(17.5, 33.0, "AGAIN", "oswald", 2.6, "#1f1a14", "c", wght=500)
    return K.aged(a.done(), 9, 0.1, 0.25, 0.4, edge=0.35, px=10.0)


def slip():
    """What marks the place, near the beginning: a bus ticket."""
    a = Art(48, 150, 6, "#d6c9a4")
    a.rect(0, 0, 48, 15, "#7c4a86")
    a.text(24, 4.8, "SINGLE", "oswald", 5.6, "#d6c9a4", "c", wght=600, track=1.2)
    for i, (l, r) in enumerate((("RTE", "9"), ("STAGE", "14"), ("FARE", "0.85"), ("CLASS", "ADULT"), ("TIME", "16.52"))):
        a.text(4, 24 + 12 * i, l, "type", 3.2, "#3b3050", "l", 18)
        a.text(44, 24 + 12 * i, r, "typeb", 4.0, "#3b3050", "r", 21)
    a.text(24, 90, "ASHFIELD RD", "typeb", 4.4, "#3b3050", "c", 41)
    a.text(24, 98, "INDUSTRIAL EST.", "type", 3.8, "#3b3050", "c", 41)
    a.text(24, 113, "Keep this ticket.", "oldi", 3.4, "#3b3050", "c")
    a.text(24, 120, "There is no particular reason.", "oldi", 3.4, "#3b3050", "c", 42)
    for i in range(12):
        a.oval(2 + 4 * i, 149.6, 1.0, fill="#8a7a58")
    return a.done()


def lever_label():
    """On the back of the file. 187 x 55 mm."""
    W, H = 187.5, 54.7
    a = Art(W, H, 8, "#cfc3a2")
    a.rect(3, 3, W - 6, H - 6, None, 1.5, "#27343f", 0.9)
    a.text(9, 8, "NORTHGATE", "oswald", 4.4, "#27343f", "l", wght=600, track=1.2)
    a.text(W - 9, 8, "LEVER ARCH FILE · FOOLSCAP", "oswald", 3.4, "#27343f", "r", wght=500, track=0.4)
    for y in (27, 41):
        a.line([(9, y), (W - 9, y)], "#8a8a7c", 0.4)
    a.text(12, 15.5, "TAX 1998 – 2004", "hand", 10.0, "#1d222c", "l")
    a.text(14, 32.0, "(unopened)", "hand", 6.4, "#1d222c", "l")
    a.text(W - 12, 31.0, "DO NOT", "hand", 7.0, "#8c2417", "r", ang=3)
    return a.done()


def address():
    """On the poster tube. 141 x 76 mm."""
    W, H = 140.6, 76.4
    INK, PA = "#1d1b18", "#d8cdb0"
    a = Art(W, H, 8, PA)
    a.rect(0, 0, W, 14.5, INK)
    a.text(7, 4.4, "KAPUT FINE TOYS", "anton", 6.4, PA, "l")
    a.text(W - 7, 5.6, "PUBLICITY", "oswald", 4.0, "#cf952a", "r", wght=600, track=0.8)
    a.text(7, 20.0, "TO", "oswald", 2.8, INK, "l", wght=500)
    for i, t in enumerate(("D. PRITCHARD", "DALE'S HOBBY HOLE", "ASHFIELD ROAD IND. EST.", "MOORSIDE")):
        a.line([(16, 26.6 + 9.4 * i), (92, 26.6 + 9.4 * i)], "#a69a7c", 0.3)
        a.text(17, 21.0 + 9.4 * i + (0.0, 0.3, -0.2, 0.4)[i], t, "typeb", 4.5, "#26231f", "l", 76)
    RD = "#8c2417"
    a.rect(100, 20.5, 33, 19, None, 1.0, RD, 0.7)
    a.text(116.5, 23.2, "POSTAGE PAID", "oswald", 2.9, RD, "c", 29, wght=600)
    a.text(116.5, 28.8, "2.80", "oswald", 7.2, RD, "c", wght=600)
    a.oval(110, 45, 9.0, line="#2c2a3c", lw=0.5, a=0.7)
    a.arc(110, 45, 6.4, "MOORSIDE", "barlow", 2.1, "#2c2a3c", 90, 0.3)
    a.text(110, 44.0, "14 MAR 07", "type", 2.0, "#2c2a3c", "c")
    for i in range(5):
        a.line([(118 + 0.2 * i, 40 + 2.4 * i), (126, 39.4 + 2.4 * i), (138, 40.6 + 2.4 * i)], "#2c2a3c", 0.45, a=0.7)
    a.line([(6, 58.5), (W - 6, 58.5)], INK, 0.7)
    a.text(7, 62.0, "CONTENTS", "oswald", 2.8, INK, "l", wght=500)
    a.text(7, 67.0, "1 POSTER. OF NO VALUE.", "typeb", 4.2, "#26231f", "l", 76)
    a.text(113, 63.5, "3rd attempt", "hand", 6.4, "#1c2c66", "c", 44, ang=5)
    return a.done()


def bend():
    """Sticker, 47 x 247 mm, for the other tube. Somebody has added a word."""
    W, H = 247.4, 46.9
    RD, PA = "#97261a", "#d8cdb0"
    a = Art(W, H, 6, RD)
    a.rect(3, 3, W - 6, H - 6, None, 1.5, PA, 1.3)
    a.text(W / 2 - 14, 10.5, "DO NOT BEND", "anton", 26, PA, "c", 186)
    a.text(W - 33, 21, "sorry", "caveat", 9.5, "#1d1b18", "c", 32, ang=7)
    return a.done().rotate(90, K.Image.BICUBIC, expand=True)


def trap_base():
    """Pine board with the maker's print, 70 x 141 mm, seen from the front; lies on the sheet with its front on the left."""
    W, H, px = 70.3, 140.6, 7.283
    BK, RD = "#1c1713", "#8c1f14"
    a = Art(W, H, px, None, 2)
    a.arc(W / 2, 56, 43, "VERDICT", "bevan", 8.6, RD, 90, 0.5)
    a.text(W / 2, 23.5, "RAT TRAP", "oswald", 5.6, BK, "c", wght=600, track=1.0)
    a.text(W / 2, 32.0, "No. 2", "oldi", 4.4, BK, "c")
    # hammer of a judge
    c, d = math.cos(math.radians(32)), math.sin(math.radians(32))
    P = lambda u, v: (W / 2 + 1 + u * c - v * d, 90 + u * d + v * c)          # noqa: E731
    a.line([P(2, 0), P(23, 0)], BK, 2.0)
    a.line([P(17, 0), P(23.5, 0)], BK, 3.0)
    a.poly([P(-5.5, -8), P(5.5, -8), P(5.5, 8), P(-5.5, 8)], BK)
    for v in (-10.2, 10.2):
        a.poly([P(-6.6, v - 1.7), P(6.6, v - 1.7), P(6.6, v + 1.7), P(-6.6, v + 1.7)], BK)
    a.poly([P(-5.5, -1.0), P(5.5, -1.0), P(5.5, 1.0), P(-5.5, 1.0)], "#c79a62")
    a.text(W / 2, 118.5, "ONE ONLY. RAT NOT SUPPLIED.", "oswald", 3.4, BK, "c", 60, wght=600)
    a.text(W / 2, 126.0, "SET. THEN LEAVE THE ROOM.", "oswald", 3.4, RD, "c", 60, wght=600)
    a.rect(3, 3, W - 6, H - 6, None, 0.5, BK, 0.5)
    im = a.done().rotate(-90, K.Image.BICUBIC, expand=True)
    x0, y0, x1, y1 = BITS["trap"]
    w, h, p = x1 - x0, y1 - y0, (x1 - x0) / 9.0
    q = Sheet(w, h, p, rough=0.8, wrap=False)
    b = T.piece("sapele_veneer", 26.0, w, h, p, at=(0.30, 0.10), turn=True, wrap=False)
    l = T.lum(b["diff"])
    q.c = T.col("#c29a62") * (0.50 + 0.52 * np.clip(l / l.mean(), 0.4, 1.8))[..., None]
    q.n = b["nor"] * 0.9
    g = noise(h, w, 300, 201, 3, 0.45, (0.12, 3.0), False)          # the hard rings of pine
    r = np.sin(g * 46) * 0.5 + 0.5
    q.c *= (1 - 0.30 * r ** 3)[..., None] * T.col("#fff2e2")
    al = K.arr(im.resize((w, h), K.Image.LANCZOS))
    n2, n3 = noise(h, w, 60, 202, 5, 0.66, wrap=False), noise(h, w, 7, 203, 3, 0.7, wrap=False)
    m = al[..., 3] * ss(0.12, 0.42, n2 * 0.7 + n3 * 0.45 + 0.1 * (1 - r))
    q.paint(m, al[..., :3], 0.7, a=0.86)
    k = T.scratches(h, w, 240, 204, (30, 500), (0.6, 1.7), None, 0.4, 0.15, 2.0, False)
    q.paint(k, "#dcc094", 0.85, a=0.5)
    q.relief(-k * 0.004)
    # rust that ran out from under the staples, one stain nobody asks about
    X, Y = np.meshgrid(np.arange(w) / p, np.arange(h) / p)
    for x, y, R in ((4.5, 0.75, 0.55), (4.5, 3.75, 0.62), (4.55, 2.25, 0.8), (1.55, 2.1, 0.45)):
        q.mul(np.exp(-(np.hypot((X - x) / 1.7, Y - y) / R) ** 2) * ss(0.25, 0.75, n2), "#7a4119", 0.8)
    q.dirt(ss(0.52, 0.60, noise(h, w, 170, 205, 5, 0.5, wrap=False)) * np.exp(-(np.hypot(X - 6.1, Y - 2.5) / 1.5) ** 2), "#4a2016", 0.8, 0.0, 206, 0.3)
    q.dirt(ss(0.40, 1.0, noise(h, w, 130, 207, 6, 0.68, wrap=False)), "#6a553c", 0.5, 0.05, 208, 0.7)
    return q


def broom_label():
    """On the head of the broom, 187 x 52 mm."""
    W, H = 187.5, 52.5
    GR, PA, RD = "#20382c", "#d2c6a2", "#8c2417"
    a = Art(W, H, 6, PA)
    a.rect(2.5, 2.5, W - 5, H - 5, None, 1.0, GR, 1.0)
    a.rect(2.5, 2.5, 44, H - 5, GR)
    a.text(24.5, 9, "No.", "oldb", 6.5, PA, "c")
    a.text(24.5, 20, "4", "bevan", 21, PA, "c")
    a.text(116, 8.5, "MOORSIDE BRUSH CO.", "slab", 8.4, GR, "c", 128)
    a.text(116, 24.0, "BROOM", "oswald", 8.0, RD, "c", wght=600, track=5.0)
    a.text(116, 38.5, "STIFF. INDOOR. SULLEN.", "oswald", 4.8, GR, "c", 124, wght=500, track=0.6)
    return a.done().rotate(90, K.Image.BICUBIC, expand=True)


def tape(rows, w, h, seed):
    """Masking tape with marker on it; rows: (x, y, size, text, colour, angle)."""
    a = Art(w, h, 6, "#c4a868")
    for x, y, k, t, c, an in rows:
        a.text(x, y, t, "hand", k, c, "l", w - x - 4, ang=an)
    im = K.aged(a.done(), seed, 0.05, 0.25, 0.4, edge=0.35, px=6.0, scuffs=0.2)
    q = K.arr(im.convert("RGB")).copy()
    n = noise(q.shape[0], q.shape[1], 9, seed + 1, 3, 0.7, (0.4, 4.0), False)          # crepe
    return K.img(q * (0.86 + 0.24 * n)[..., None])


def main():
    s = Sheet(2048, 2048, 128, "#77705f", 0.8, wrap="u")
    rows_of(s)
    x, y, r = BITS["badge"]
    place(s, badge(), x - r, y - r, x + r, y + r, 0.36, 0.55)
    im = sachet()
    x0, y0, x1, y1 = BITS["sachet"]
    n = noise(y1 - y0, x1 - x0, 60, 61, 4, 0.6, wrap=False)
    place(s, im, x0, y0, x1, y1, 0.7, 0.0, None, slopes(n * 0.05, 100, False))
    for k, im, o in (("slip", K.aged(slip(), 11, 0.1, 0.25, 0.35, folds=(("y", 0.42),), edge=0.35, px=6.0), 0.85),
                     ("envelope", K.Image.open(os.path.join(K.ART, "envelope_brown.png")), 0.86),
                     ("label", K.aged(lever_label(), 12, 0.1, 0.3, 0.4, edge=0.6, px=8.0, scuffs=0.4, rings=((150, 30, 21),)), 0.72),
                     ("address", K.aged(address(), 13, 0.1, 0.25, 0.4, edge=0.5, px=8.0, scuffs=0.5, folds=(("x", 0.71),)), 0.62),
                     ("bend", K.aged(bend(), 14, 0.15, 0.15, 0.35, edge=0.5, px=6.0, scuffs=0.7), 0.45),
                     ("broom", K.aged(broom_label(), 15, 0.1, 0.2, 0.45, edge=0.6, px=6.0, scuffs=0.5), 0.7),
                     ("tape", tape(((10, 9, 15, "TEMPORARY", "#1b1a18", 1.0), (92, 31, 10, "D.P. 2004", "#1b1a18", 1.0)), 172, 49.5, 16), 0.8),
                     ("tape2", tape(((7, 6, 10.5, "LEG 3. WOBBLES", "#1c2c66", -1.0), (30, 23, 8, "(known)", "#1c2c66", -1.0)), 103, 37.3, 17), 0.8)):
        x0, y0, x1, y1 = BITS[k]
        place(s, im, x0, y0, x1, y1, o, 0.0, None, slopes(noise(y1 - y0, x1 - x0, 90, 62, 5, 0.6, wrap=False) * 0.03, 90, False))
    q = trap_base()
    x0, y0, x1, y1 = BITS["trap"]
    s.c[y0:y1, x0:x1], s.n[y0:y1, x0:x1], s.r[y0:y1, x0:x1], s.m[y0:y1, x0:x1] = q.c, q.n, q.r, 0
    low = np.zeros((2048, 2048), F)
    low[808:] = 1
    k = T.scratches(2048, 2048, 500, 71, (30, 400), (0.5, 1.3), None, 0.5, 0.15, 2.0, "u") * low
    s.paint(k, "#b9b2a0", 0.6, a=0.35)
    s.dirt(ss(0.40, 1.0, s.noise(0.9, 72, 6, 0.68)) * low, "#5f4e39", 0.55, 0.15, 73, 0.75)
    s.litter(74, 0.8, 0.5)
    s.save("floor_bits", 90)


if __name__ == "__main__":
    main()
    for q in sys.argv:
        if q.startswith("--look="):
            T.board([("bits", T.lit("floor_bits")), ("strips as they are", T.lit("floor_bits", crop=(0, 0, 1100, 800)))], q.split("=", 1)[1], 2, (1300, 1300))
