"""The skateboard: what is painted under it, where it broke, its wheels. Make: LUMBAGO. "Go carefully."

  .cache/venv/Scripts/python.exe tools/blender/floor/art_deck.py [--look=picture.jpg]          (after sets.py grip)
The picture stands upright when the tail is up, because that is the end one sees from below: name and skull on the tail, the back runs
down to the nose. It has broken exactly where the name says.
"""
import math
import sys

import numpy as np

import tex as T
from atlas import DECK
from tex import Sheet, blur, noise, ss, strokes
import paintkit as K
from paintkit import Art

F = np.float32
MM = T.MM
PX = DECK["px"]
W, H = 13.0 / MM, (10.142 + 41.201) / MM           # millimetres
BREAK = 10.142 / MM
BONE, SHADE, LINE = "#d6c69c", "#a58a5c", "#0d2224"


def P(cx, cy, k, pts, flip=1, ang=0.0):
    c, d = math.cos(ang), math.sin(ang)
    return [(cx + k * (x * flip * c - y * d), cy + k * (x * flip * d + y * c)) for x, y in pts]


def soft(pts, n=5):
    """Rounds a polygon."""
    q = np.asarray(pts, float)
    for _ in range(n):
        r = np.roll(q, -1, 0)
        q = np.stack([q * 0.75 + r * 0.25, q * 0.25 + r * 0.75], 1).reshape(-1, 2)
        if len(q) > 400:
            break
    return [tuple(v) for v in q]


def bone(a, pts, fill=BONE, lw=1.5):
    p = soft(pts, 3)
    a.poly(p, fill)
    a.line(p, LINE, lw, True)


def vertebra(a, cx, cy, k, hot=False):
    """From behind: two wings, two joints, the thorn in the middle."""
    b, s = ("#f0a024", "#d8401a") if hot else (BONE, SHADE)
    for f in (1, -1):
        bone(a, P(cx, cy, k, [(6, -5), (17, -9), (31, -8), (34, -3), (29, 2), (17, 3), (8, 6)], f), b)
        a.poly(soft(P(cx, cy, k, [(12, -1), (28, -3), (28, 1), (15, 2.4)], f), 3), s)
        bone(a, P(cx, cy, k, [(4, 2), (11, 3), (12, 13), (7, 17), (3, 12)], f), b)
    bone(a, P(cx, cy, k, [(-10, -9), (10, -9), (12, 0), (8, 8), (-8, 8), (-12, 0)]), b)
    bone(a, P(cx, cy, k, [(-3.6, -8), (3.6, -8), (5.0, 4), (2.4, 18), (-2.4, 18), (-5.0, 4)]), s if hot else "#e3d6b0")
    a.line(P(cx, cy, k, [(0.0, -4), (0.4, 12)]), "#fff0a0" if hot else SHADE, 0.9)


def rib(a, cx, cy, k, w, drop, f):
    q = []
    for i in range(15):
        t = i / 14
        q.append((cx + f * (12 * k + w * math.sin(t * 1.75) / math.sin(1.45)), cy + drop * t ** 1.7 - 5 * math.sin(t * math.pi)))
    r = [3.9 * k * (1 - 0.35 * i / 14) for i in range(15)]
    up, lo = [(x, y - e) for (x, y), e in zip(q, r)], [(x, y + e) for (x, y), e in zip(q, r)]
    bone(a, up + lo[::-1], BONE, 1.4)
    a.line([(x, y + e * 0.45) for (x, y), e in list(zip(q, r))[1:-1]], SHADE, 1.2 * k)


def skull(a, cx, cy):
    """An older gentleman in a flat cap."""
    bone(a, P(cx, cy, 1, [(-30, -14), (-27, -34), (0, -43), (27, -34), (30, -14), (25, 4), (22, 14), (14, 16), (13, 30), (-13, 30), (-14, 16), (-22, 14), (-25, 4)]), BONE, 1.8)
    for f in (1, -1):
        a.poly(soft(P(cx, cy, 1, [(4, -9), (19, -11), (22, 0), (16, 7), (6, 5)], f), 3), LINE)
        a.line(P(cx, cy, 1, [(3, -15), (12, -18), (23, -13)], f), SHADE, 2.0)          # brow, disappointed
        a.line(P(cx, cy, 1, [(24, 6), (18, 12)], f), SHADE, 1.6)
    a.poly(soft(P(cx, cy, 1, [(0, 3), (4.5, 13), (0, 11.5), (-4.5, 13)]), 2), LINE)
    for i in range(-3, 4):
        a.line([(cx + i * 3.4, cy + 19), (cx + i * 3.4, cy + 27)], LINE, 0.9)
    a.line([(cx - 12, cy + 23), (cx + 12, cy + 23)], LINE, 1.2)
    # reading glasses, one bow mended with tape
    for f in (1, -1):
        a.oval(cx + f * 12.5, cy - 1.5, 11.0, 8.6, line="#c8a048", lw=1.5)
    a.line([(cx - 2.2, cy - 2), (cx, cy - 4), (cx + 2.2, cy - 2)], "#c8a048", 1.5)
    a.rect(cx + 22, cy - 6, 5, 4.4, "#8a8c88")
    cap = [(-34, -20), (-33, -38), (-14, -53), (14, -54), (33, -42), (36, -24), (31, -17), (0, -23), (-31, -16)]
    bone(a, P(cx, cy, 1, cap), "#6d5a44", 1.8)
    for i in range(-3, 4):
        a.line([(cx + i * 9.5 - 2, cy - 48 + abs(i) * 3.4), (cx + i * 10.4, cy - 24 + abs(i) * 0.8)], "#54432f", 0.9)
    bone(a, P(cx, cy, 1, [(-36, -20), (0, -27), (36, -20), (31, -11), (0, -16), (-31, -11)]), "#5a4835", 1.8)
    a.oval(cx, cy - 53.5, 3.0, 2.0, fill="#4a3a28")


def pelvis(a, cx, cy):
    for f in (1, -1):
        bone(a, P(cx, cy, 1, [(8, -12), (28, -34), (58, -34), (70, -14), (62, 10), (46, 20), (44, 40), (26, 50), (17, 40), (20, 22), (8, 14)], f), BONE, 1.8)
        a.poly(soft(P(cx, cy, 1, [(26, -24), (52, -26), (60, -10), (44, 4), (28, -4)], f), 3), SHADE)
        a.oval(cx + f * 32, cy + 31, 7.4, 9.0, fill="#173e40", line=LINE, lw=1.5)
    bone(a, P(cx, cy, 1, [(-15, -14), (15, -14), (13, 8), (6, 26), (0, 34), (-6, 26), (-13, 8)]), "#e3d6b0", 1.6)
    for i in range(3):
        for f in (1, -1):
            a.oval(cx + f * (7 - i * 1.3), cy - 5 + i * 9, 1.8, fill=SHADE)


PARTS = ((7, 0.62, 0.72, 0.72), (12, 0.80, 1.10, 0.76), (5, 1.22, 1.42, 0.80))          # neck, back, small of the back: how many, sizes, distance


def picture():
    a = Art(W, H, PX * MM, "#173e40", 2)
    cx, top = W / 2, 236.0
    y, col = top, []
    for part, (cnt, k0, k1, d) in enumerate(PARTS):
        for i in range(cnt):
            k = k0 + (k1 - k0) * i / (cnt - 1)
            col.append((part, i, y, k))
            y += 25.0 * k * d
    hot = next(q[2] for q in col if q[:2] == (2, 3))
    print("LUMBAGO sits %.0f mm from the tail, the break is at %.0f" % (hot, H - BREAK))
    # pain, seen from outside
    for i in range(40):
        t = 1 - i / 40
        c = [round(u + (v - u) * (1 - t) ** 1.6) for u, v in zip((23, 62, 64), (196, 70, 26))]
        a.oval(cx, hot, 190 * t + 4, 170 * t + 4, fill="#%02x%02x%02x" % tuple(c))
    for i in range(28):
        t = i / 28 * math.tau + 0.05
        r0, r1 = 44 + 5 * (i % 2), 104 + 46 * ((i * 7) % 5) / 4
        e = 0.050
        a.poly([(cx + r0 * math.cos(t - e), hot + r0 * math.sin(t - e)), (cx + r1 * math.cos(t), hot + r1 * math.sin(t)), (cx + r0 * math.cos(t + e), hot + r0 * math.sin(t + e))], "#e9a02c")
    for dx, dy, c in ((2.4, 2.8, LINE), (0, 0, "#e9a02c")):
        a.arc(cx + dx, 158 + dy, 124, "LUMBAGO", "bowl", 19, c, 90, 0.6)
    skull(a, cx, 116)
    for part, i, y, k in col:
        if part == 1:
            w = 74 * math.sin(0.55 + 1.9 * (i + 0.5) / 12) ** 0.6
            for f in (1, -1):
                rib(a, cx, y, k, w - 4, 24 + 2.0 * i, f)
    for part, i, y, k in col:
        vertebra(a, cx, y, k, (part, i) == (2, 3))
    pelvis(a, cx, y + 36)
    # for those who see it from the other end
    a.text(cx, 764, "GO CAREFULLY", "oswald", 9.5, BONE, "c", wght=600, track=3.0, ang=180)
    a.text(cx, 751, "SEVEN PLIES. NO WARRANTY.", "oswald", 4.6, BONE, "c", wght=500, track=1.0, ang=180)
    im = a.done().convert("RGB")
    return np.rot90(K.arr(im), 2).copy()


def maple(h, w, px, seed, tone="#c39a63"):
    """Bare ply; grain runs along the first axis (= along the board)."""
    p = T.piece("plywood", 24.0, w, h, px, at=(0.2, 0.3), turn=True, wrap=False)
    l = T.lum(p["diff"])
    g = noise(h, w, 9, seed, 4, 0.7, (9.0, 0.5), False)
    c = T.col(tone) * (0.55 + 0.5 * np.clip(l / l.mean(), 0.4, 1.7))[..., None] * (0.84 + 0.30 * g)[..., None]
    return c, p["nor"]


def underside():
    """The whole board from below, worn. Rows = way from the nose, columns = from left to right with the nose up."""
    c = picture()
    h, w = c.shape[:2]
    s = Sheet(w, h, PX, rough=0.34, wrap=False)
    s.c = c
    Y, X = np.mgrid[0:h, 0:w].astype(F) / PX
    n1, n2, n3 = s.noise(3.2, 1, 5, 0.62), s.noise(0.6, 2, 5, 0.66), s.noise(0.08, 3, 3, 0.75)
    s.c *= (0.86 + 0.24 * n1)[..., None]
    wood, wn = maple(h, w, PX, 4)
    # slid along kerbs on its middle: paint gone in bundles of strokes across
    r = np.random.default_rng(5)
    it = []
    for _ in range(150):
        y0 = float(np.clip(r.normal(24.0, 5.5), 11.5, 37.0)) * PX
        x0, L = r.uniform(-0.2, 0.7) * w, r.uniform(0.15, 1.1) * w
        an = r.normal(0.0, 0.06)
        for _ in range(int(r.integers(3, 16))):
            yy = y0 + r.normal(0, 16)
            q = r.uniform(0, 0.25) * L
            it.append(([(x0 + q, yy), (x0 + L * r.uniform(0.6, 1.0), yy + math.tan(an) * L)], float(r.uniform(0.8, 3.6)), float(r.uniform(0.3, 1.0))))
    k = strokes(h, w, it, False)
    bulk = ss(0.62, 0.90, noise(h, w, 260, 6, 5, 0.62, (0.35, 2.4), False) * 0.75 + 0.30 * np.exp(-((Y - 24.0) / 7.5) ** 2)) * ss(0.25, 0.6, noise(h, w, 16, 7, 4, 0.7, (0.35, 5.0), False))
    bare = np.clip(np.maximum(ss(0.30, 0.75, k), bulk), 0, 1)
    # tail and nose scraped on the road
    edge = np.minimum(X, 13.0 - X)
    end = np.minimum(Y, h / PX - Y)
    q = ss(1.9, 0.2, end + 0.9 * (n1 - 0.5) + 0.035 * (X - 6.5) ** 2 * 0 + 0.6 * (n2 - 0.5))
    bare = np.maximum(bare, q * ss(0.15, 0.5, noise(h, w, 12, 8, 4, 0.7, (5.0, 0.4), False) + 0.4 * q))
    e = ss(0.75 * n1 + 0.25 * n2, 0.0, edge) * ss(0.30, 0.6, n2)
    bare = np.maximum(bare, e)
    s.paint(np.clip(blur(bare, 1.6, False) * 1.3, 0, 1) * (1 - bare), "#9fa79a", 0.7, a=0.45)          # primer at the rim
    s.c = s.c * (1 - bare[..., None]) + wood * bare[..., None]
    s.n = s.n + wn * bare[..., None] * 0.9
    s.r = s.r * (1 - bare) + 0.80 * bare
    s.relief(-blur(bare, 0.8, False) * 0.012)
    s.mul(bare * ss(0.45, 0.9, n2), "#6f5638", 0.55)
    k = T.scratches(h, w, 1500, 9, (20, 420), (0.5, 1.4), None, 0.4, 0.12, 2.2, False)
    s.paint(k, "#c9bc98", 0.75, a=0.45)
    s.dirt(ss(0.38, 1.0, s.noise(1.6, 10, 6, 0.68)), "#5a4a36", 0.55, 0.15, 11, 0.7)
    s.dirt(ss(0.60, 1.0, s.noise(0.45, 12, 5, 0.7)), "#3b3026", 0.45, 0.12, 13, 0.8)
    s.litter(14, 0.7, 0.4)
    return s


def turned(s, y0, y1):
    """Rows y0 to y1 of the board as a piece of the sheet: down becomes right, right becomes up."""
    o = Sheet(y1 - y0, s.w, s.px, wrap=False)
    f = lambda a: np.rot90(a[y0:y1])          # noqa: E731
    o.c, o.r, o.m = f(s.c), f(s.r), f(s.m)
    n = f(s.n)
    o.n = np.stack([-n[..., 1], n[..., 0]], -1)
    return o


def into(S, s, box, guard=5):
    x0, y0, x1, y1 = box
    for k in ("c", "n", "r", "m"):
        a = getattr(s, k)
        if a.shape[:2] != (y1 - y0, x1 - x0):
            a = T._resize(a.astype(F), x1 - x0, y1 - y0)
        g = np.pad(a, ((guard, guard), (guard, guard)) + ((0, 0),) * (a.ndim - 2), mode="edge")
        a0, b0, a1, b1 = max(0, x0 - guard), max(0, y0 - guard), min(S.w, x1 + guard), min(S.h, y1 + guard)
        getattr(S, k)[b0:b1, a0:a1] = g[b0 - y0 + guard:b1 - y0 + guard, a0 - x0 + guard:a1 - x0 + guard]


def crack():
    """Upper side at the break, 4.3 m from it along the sheet, 13 m across: seven plies that gave up one after another, then the grip tape."""
    x0, y0, x1, y1 = DECK["crack"]
    px = 100.0
    w, h = round(DECK["crack_m"] * px), round(13 * px)
    s = Sheet(w, h, px, "#2a2018", 0.85, wrap=False)
    X = (np.arange(w, dtype=F) / px)[None, :] * np.ones((h, 1), F)          # way from the break
    tones = ("#b08a58", "#2c4c40", "#b8905c", "#c59c64", "#722a20", "#bd9560", "#cba36c")          # from below
    r = np.random.default_rng(21)
    z = np.zeros((h, w), F)
    for i, t in enumerate(tones):
        base = 0.10 + 0.27 * i
        y = np.zeros(h, F)
        for cell, amp in ((420, 0.55), (120, 0.36), (34, 0.24), (11, 0.10)):
            n = noise(1, h, cell, 30 + 5 * i + int(cell) % 7, 1, 0.5, wrap=False)[0]
            y += amp * (np.abs(n - 0.5) * 2) ** (0.8 if cell > 50 else 1.4)
        # long single splinters
        for _ in range(14):
            c0, b, L = r.random() * h, r.uniform(2.5, 9), r.uniform(0.4, 1.5)
            y -= L * np.clip(1 - np.abs(np.arange(h) - c0) / b, 0, 1)
        edge = np.maximum(base + y - 0.25, -0.2)[:, None]
        m = ss(-0.008, 0.008, X - edge)
        c, n = maple(w, h, px, 40 + i, t)
        c, n = np.rot90(c), np.rot90(n)
        n = np.stack([-n[..., 1], n[..., 0]], -1)
        sh = np.exp(-np.maximum(edge - X, 0) / 0.07) * (X < edge)          # shadow on the ply below
        s.mul(sh, "#241810", 0.75)
        s.c = s.c * (1 - m[..., None]) + c * m[..., None]
        s.n = s.n * (1 - m[..., None]) + n * m[..., None]
        s.paint(np.exp(-np.abs(X - edge) / 0.018) * (X >= edge), "#e0bd84", 0.9, a=0.55)
        z = z * (1 - m) + (0.10 * (i + 1)) * m
    # fibres standing up
    it = []
    for _ in range(420):
        a, b = r.uniform(0, w * 0.72), r.random() * h
        it.append((T.curve(r, a, b, math.pi + r.normal(0, 0.10), r.uniform(20, 120), 0.25, 5), float(r.uniform(0.8, 2.6)), float(r.uniform(0.4, 1.0))))
    k = strokes(h, w, it, False)
    s.mul(blur(k, 1.6, False), "#3a2616", 0.55)
    s.paint(k, "#d9b57e", 0.9, a=0.55)
    s.relief(z + k * 0.02)
    # grip tape, torn off with a white seam of glue
    y = np.zeros(h, F)
    for cell, amp in ((500, 0.9), (140, 0.42), (40, 0.14), (12, 0.05)):
        y += amp * (noise(1, h, cell, 60 + int(cell) % 11, 2, 0.5, wrap=False)[0] - 0.35)
    edge = (2.35 + y)[:, None]
    m = ss(-0.012, 0.012, X - edge)
    g = T.piece("floor_grip", 12.8, w, h, px, at=(0.2, 0.4), wrap=False)
    s.mul(np.exp(-np.maximum(edge - X, 0) / 0.09) * (X < edge), "#241810", 0.7)
    s.lay(dict(diff=g["diff"], nor=g["nor"], rough=g["rough"]), m)
    s.paint(np.exp(-((X - edge - 0.02) / 0.030) ** 2) * ss(0.25, 0.6, s.noise(0.12, 71, 4, 0.7)), "#b9b2a4", 0.9, a=0.75)
    s.relief(m * 0.03)
    n1 = s.noise(1.2, 72, 6, 0.68)
    s.dirt(ss(0.35, 1.0, n1) * (1 - 0.6 * m), "#5d4931", 0.6, 0.05, 73, 0.7)
    s.dirt(ss(0.9, 0.0, X) * (0.35 + 0.65 * n1), "#4a3a28", 0.6, 0.05, 74, 0.7)
    s.litter(75, 1.2, 0.8)
    return s


def wheel():
    """Face of a wheel: yellowed urethane, the maker's name, a bearing that has seen rain. 104 pixels to... as big as its place."""
    R = 26.0
    a = Art(2 * R, 2 * R, 8, "#bfa876")
    a.oval(R, R, R * 0.985, fill="#c4ae7c")
    a.oval(R, R, R * 0.86, line="#a8925f", lw=0.4)
    a.arc(R, R, 18.4, "LUMBAGO", "bowl", 5.2, "#8c2417", 90, 0.3)
    a.arc(R, R, 18.4, "52 MM. SLOW.", "oswald", 4.0, "#173e40", 270, 0.3, True, 600)
    a.oval(R, R, 12.2, fill="#7a6a48")
    a.oval(R, R, 11.4, fill="#8f8c86")
    a.oval(R, R, 9.6, fill="#3a332c")
    a.oval(R, R, 9.0, fill="#7c4a28")
    a.oval(R, R, 6.2, fill="#8f8c86")
    a.oval(R, R, 4.2, fill="#4a453e")
    return K.aged(a.done(), 31, 0.1, 0.2, 0.6, edge=0.0, px=8.0, scuffs=0.3)


def main(argv):
    S = Sheet(2048, 2048, PX, "#3a3128", 0.7, wrap=False)
    s = underside()
    b, c = round(10.142 * PX), round((10.142 + DECK["cut"]) * PX)
    into(S, turned(s, c, s.h), DECK["tail"])
    into(S, turned(s, b, c), DECK["mid"])
    into(S, turned(s, 0, b), DECK["nose"])
    q = crack()
    into(S, q, DECK["crack"])
    x, y, r = DECK["wheel"]
    im = K.arr(wheel().convert("RGB").resize((2 * r, 2 * r), K.Image.LANCZOS))
    S.c[y - r:y + r, x - r:x + r] = im
    S.r[y - r:y + r, x - r:x + r] = 0.42
    Y, X = np.mgrid[0:2 * r, 0:2 * r].astype(F)
    d = np.hypot(X - r, Y - r) / r
    S.m[y - r:y + r, x - r:x + r] = 0.7 * ((d < 0.44) & (d > 0.37) | (d < 0.24)).astype(F)
    # tread: flat in the middle, dirty, one flat spot from braking
    x0, y0, x1, y1 = DECK["tread"]
    t = Sheet(x1 - x0, y1 - y0, 100.0, "#b8a272", 0.55, wrap="u")
    v = np.abs((np.arange(t.h) + 0.5) / t.h - 0.5)[:, None] * 2
    n1, n2 = t.noise(1.2, 41, 5, 0.62), t.noise(0.10, 42, 4, 0.7)
    t.c *= (0.80 + 0.35 * n1)[..., None]
    t.dirt(np.clip(ss(0.75, 0.45, v) * (0.55 + 0.6 * n1), 0, 1), "#54483a", 0.80, 0.2, 43, 0.5)
    k = T.scratches(t.h, t.w, 420, 44, (20, 260), (0.6, 1.8), 0.0, 0.25, 0.1, 1.8, "u")
    t.paint(k, "#cbb88a", 0.7, a=0.45)
    g = T.specks(t.h, t.w, 900, 45, (0.8, 4.0), 2.6, "u") * ss(0.85, 0.6, v)
    t.mul(ss(0.2, 0.5, g), "#2a231c", 0.8)
    t.relief(-blur(g, 0.8, "u") * 0.03 + n2 * 0.01)
    into(S, t, DECK["tread"], 4)
    S.save("floor_deck", 89)
    for q in argv:
        if q.startswith("--look="):
            T.board([("deck", T.lit("floor_deck")), ("break", T.lit("floor_deck", crop=(1600, 930, 448, 910)))], q.split("=", 1)[1], 2, (1500, 1500))


if __name__ == "__main__":
    main(sys.argv[1:])
