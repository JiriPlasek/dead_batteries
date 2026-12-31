"""The surfaces of Act 3 that repeat, one recipe each.

  .cache/venv/Scripts/python.exe tools/blender/floor/sets.py steel card …     (all of them without names)
  … --look=.cache/floor/look.jpg      also a picture of the whole sheet and of a piece at full size under a lamp
Scale: 160 pixels to a metre of the game = 10 to a millimetre of the real thing, unless a recipe says otherwise.
"""
import math
import sys

import numpy as np

import tex as T
from atlas import WOOD
from tex import Sheet, blur, noise, piece, scan, scratches, specks, ss, strokes

SETS = {}


def recipe(fn):
    SETS[fn.__name__] = fn
    return fn


def alpha(name, size, h, w, px, at=(0.0, 0.0), turn=False):
    """Opacity of a scan of marks (fingerprints, smears) as a mask."""
    d = scan(name, ("alpha",))
    return piece2(d["alpha"], size, h, w, px, at, turn)


def piece2(a, size, h, w, px, at=(0.0, 0.0), turn=False):
    k = round(size * px)
    a = T._resize(a, k, k)
    if turn:
        a = np.rot90(a)
    yy, xx = (np.arange(h) + int(at[1] * k)) % k, (np.arange(w) + int(at[0] * k)) % k
    return a[yy][:, xx]


def use(s, seed, fine=700, deep=26, ang=None, spread=0.35, light=0.55, relief=0.0025, dark=0.0, rough=0.55, length=(50, 900)):
    """What happens to anything smooth that is pushed about for years: a haze of fine scratches, a few deep ones."""
    a = scratches(s.h, s.w, fine, seed, length, (0.5, 1.2), ang, spread, 0.10, 2.2, s.wrap)
    b = scratches(s.h, s.w, deep, seed + 1, (length[0] * 3, length[1] * 1.6), (1.2, 2.6), ang, spread, 0.2, 1.0, s.wrap)
    m = np.maximum(a * 0.6, b)
    lift = np.clip(s.c + light, 0, 1)
    s.c = s.c * (1 - (m * 0.55)[..., None]) + lift * (m * 0.55)[..., None]
    if dark:
        s.mul(blur(b, 1.0, s.wrap), "#2a2119", dark)
    s.r = s.r * (1 - m * 0.7) + rough * m * 0.7
    s.relief(-(a * 0.35 + b) * relief)
    return a, b


@recipe
def steel():
    """Brushed aluminium and steel, lines across. Tint it for chrome or for old tin."""
    s = Sheet(2048, 2048, 160, rough=0.34, metal=0.88)
    s.lay(piece("Metal009", 12.8, 2048, 2048, 160), nor=0.55)
    s.r = 0.24 + (s.r - s.r.mean()) * 0.6
    s.grade(sat=0.2, mean="#96938d")
    big, mid = s.noise(6.0, 1, 5), s.noise(1.4, 2, 5, 0.6)
    s.c *= (0.90 + 0.18 * big)[..., None]
    f = ss(0.05, 0.75, T._resize(scan("Fingerprints005", ("alpha",))["alpha"], 2048, 2048))
    s.r += f * 0.26 + ss(0.45, 0.9, mid) * 0.10
    s.c *= (1 - 0.10 * f)[..., None]
    use(s, 11, 1500, 70, None, 0.4, 0.34, 0.0030, 0.5, 0.55)
    # a brown film where nobody wipes, and what a cup leaves
    s.dirt(ss(0.30, 1.0, big * 0.4 + mid * 0.6), "#8a7252", 0.75, 0.24, 12, 0.7)
    s.dirt(ss(0.60, 1.0, s.noise(0.5, 13, 5, 0.7)), "#4d3f2e", 0.6, 0.3, 14, 0.8)
    r = T.rings(2048, 2048, [(560, 1410, 330)], 5)
    s.dirt(r, "#5d4022", 0.6, 0.25, 15, 0.35)
    # grey bloom of old aluminium
    p = specks(2048, 2048, 1500, 21, (0.6, 5.5), 3.0) * ss(0.45, 0.8, s.noise(2.2, 22, 4))
    s.paint(p, "#5e5a54", 0.8, 0.35, 0.7)
    s.relief(-blur(p, 0.8) * 0.004)
    s.litter(31, 0.8, 0.7)
    s.save("floor_steel")


@recipe
def plastic():
    """Injection moulded toy plastic, light grey: every colour comes from the tint. Dull where hands and wheels have been."""
    s = Sheet(2048, 2048, 160, "#bdbbb8", rough=0.42)
    a = piece("Plastic013B", 12.8, 2048, 2048, 160)
    s.n = a["nor"] * 0.7
    l = T.lum(a["diff"])
    s.c *= (1 + (l - l.mean()) * 0.8)[..., None]
    s.r = 0.40 + (a["rough"] - a["rough"].mean()) * 0.5
    big, mid = s.noise(5.0, 41, 5), s.noise(0.9, 42, 5, 0.62)
    s.c *= (0.92 + 0.14 * big)[..., None]
    grain = s.noise(0.035, 43, 2, 0.6)
    s.relief(blur(grain, 0.6) * 0.0016)
    # flow lines from the mould
    fl = np.sin(s.noise(7.0, 44, 2) * 34.0) * ss(0.55, 0.9, s.noise(4.0, 45, 3))
    s.c *= (1 + 0.018 * fl)[..., None]
    f = ss(0.10, 0.8, T._resize(scan("Fingerprints008", ("alpha",))["alpha"], 2048, 2048))
    s.r += f * 0.14 - 0.05
    use(s, 47, 1500, 80, math.pi / 2, 0.45, 0.24, 0.0035, 0.55, 0.62)
    use(s, 49, 700, 26, None, 0.4, 0.20, 0.003, 0.45, 0.62)
    # rubbed pale where something kept touching it: hundreds of short strokes side by side
    w = ss(0.55, 0.95, s.noise(1.8, 51, 5, 0.65, (2.2, 1.0)))
    r = np.random.default_rng(52)
    it = []
    for _ in range(5200):
        x, y = int(r.integers(2048)), int(r.integers(2048))
        if w[y, x] > r.random():
            it.append((T.curve(r, x, y, math.pi / 2 + r.normal(0, 0.10), r.uniform(20, 170), 0.10, 3), 0.8, float(r.uniform(0.15, 0.7))))
    q = strokes(2048, 2048, it)
    s.paint(q, "#e6e3de", 0.7, None, 0.45)
    s.relief(-q * 0.0016)
    # dirt in the hollows
    s.dirt(ss(0.30, 1.0, mid * 0.65 + (1 - big) * 0.35), "#75634a", 0.60, 0.18, 54, 0.75)
    s.dirt(ss(0.66, 1.0, s.noise(0.45, 55, 5, 0.7)), "#54452f", 0.55, 0.2, 56, 0.8)
    s.litter(53, 0.8, 0.8)
    s.save("floor_plastic")


def flutes(s, period, seed, depth=0.004, across=True, shade=0.05):
    """Cardboard shows its waves through the paper: ribs every `period` metres, never quite even."""
    x = np.arange(s.w, dtype=np.float32) / s.px
    n = round(s.w / s.px / period)
    wob = (s.noise(2.0, seed, 3) - 0.5) * 0.10
    k = 0.45 + 0.75 * s.noise(3.2, seed + 1, 4)
    if across:
        ph = 2 * math.pi * n * (x[None, :] / (s.w / s.px)) + wob * 2 * math.pi
    else:
        ph = 2 * math.pi * n * (x[:, None] / (s.w / s.px)) + wob * 2 * math.pi
    z = np.cos(ph)
    s.relief(z * depth * k)
    s.c *= (1 + shade * z * k)[..., None]
    return z * k


@recipe
def card():
    """Brown corrugated board from outside: kraft paper with its fibres, the waves showing through (they run up the sheet), knocks, folds."""
    s = Sheet(2048, 2048, 160, "#9a7650", 0.9)
    a = piece("Cardboard005", 12.8, 2048, 2048, 160)
    b = piece("Cardboard006", 12.8, 2048, 2048, 160, at=(0.3, 0.2))
    s.lay(a, nor=1.0)
    l = T.lum(b["diff"])
    s.c *= (1 + (l - blur(l, 30)) * 1.1)[..., None]
    s.n += b["nor"] * 0.55
    s.grade(mean="#94704b", sat=0.92)
    big, mid = s.noise(5.0, 61, 5), s.noise(0.8, 62, 5, 0.62)
    s.c *= (0.86 + 0.26 * big)[..., None]
    flutes(s, 0.4923, 63, 0.0045, True, 0.035)
    # single dark and light fibres of old paper
    r = np.random.default_rng(64)
    it = []
    for _ in range(5200):
        L = r.uniform(6, 34)
        it.append((T.curve(r, r.random() * 2048, r.random() * 2048, r.random() * 7, L, 0.9, 4), 0.7, float(r.uniform(0.2, 0.9))))
    q = strokes(2048, 2048, it[:2600])
    s.paint(q, "#5b3e23", a=0.55)
    q = strokes(2048, 2048, it[2600:])
    s.paint(q, "#c9a87c", a=0.5)
    # knocks: the waves pressed flat, the paper burst
    it = []
    for _ in range(26):
        L = r.uniform(120, 700)
        it.append((T.curve(r, r.random() * 2048, r.random() * 2048, r.random() * 7, L, 0.5, 9, 0.12), r.uniform(1.6, 3.4), float(r.uniform(0.4, 1.0))))
    k = strokes(2048, 2048, it)
    s.relief(-blur(k, 5.0) * 0.05 - blur(k, 1.2) * 0.010)
    s.mul(blur(k, 3.0), "#7a5a38", 0.8)
    s.paint(blur(k, 0.7) * ss(0.4, 0.7, s.noise(0.05, 65, 3)), "#c7aa82", a=0.7)
    # rubbed, greasy, wet once
    w = ss(0.58, 0.9, s.noise(1.6, 66, 6, 0.68)) * ss(0.25, 0.75, s.noise(0.03, 67, 2, 0.7))
    s.paint(w, "#b9986c", a=0.42)
    g = ss(0.80, 0.94, s.noise(1.5, 68, 4, 0.5)) * 0.9
    s.mul(g, "#7c5a35", 0.55)
    s.r -= g * 0.30
    t = s.noise(2.4, 69, 5, 0.55)
    s.mul(ss(0.86, 0.875, t) * (0.35 + 0.65 * np.exp(-((t - 0.875) / 0.012) ** 2)), "#7a5835", 0.42)
    s.dirt(ss(0.30, 1.0, mid * 0.6 + (1 - big) * 0.4), "#6f5333", 0.60, 0.04, 71, 0.7)
    s.dirt(ss(0.68, 1.0, s.noise(0.5, 72, 5, 0.7)), "#4c3823", 0.55, 0.04, 73, 0.8)
    s.litter(70, 0.9, 0.9)
    s.save("floor_card")


@recipe
def cloth():
    """Book cloth, light grey: every colour comes from the tint. Rubbed where hands took it from the shelf, spotted by damp."""
    s = Sheet(2048, 2048, 160, "#a5a29c", 0.86)
    q = piece("book_pattern", 6.4, 1024, 1024, 160, need=("diff", "nor", "rough"))
    l = T.lum(q["diff"])
    l = np.tile(l / l.mean(), (2, 2))
    s.n = np.tile(q["nor"], (2, 2, 1)) * 1.1
    s.c = s.c * (0.42 + 0.58 * np.clip(l, 0.3, 2.4))[..., None]
    big, mid = s.noise(5.0, 101, 5), s.noise(0.8, 102, 5, 0.62)
    s.c *= (0.86 + 0.24 * big)[..., None]
    s.r += (l - 1) * 0.05
    # the tops of the threads worn pale
    w = ss(0.52, 0.92, s.noise(2.2, 103, 6, 0.66)) * ss(0.9, 1.5, l)
    s.paint(w, "#e4ddd0", 0.9, None, 0.55)
    k = scratches(2048, 2048, 420, 104, (50, 800), (0.7, 1.8), None, 0.4, 0.12, 2.0)
    s.paint(k * ss(0.7, 1.4, l), "#d8d0c2", 0.9, None, 0.6)
    s.relief(-k * 0.002)
    s.dirt(ss(0.30, 1.0, mid * 0.6 + (1 - big) * 0.4), "#7b6c54", 0.55, 0.03, 105, 0.7)
    s.dirt(ss(0.68, 1.0, s.noise(0.5, 106, 5, 0.7)), "#4f4433", 0.50, 0.03, 107, 0.8)
    # damp once, or sun: paler for no reason
    t = s.noise(2.6, 108, 5, 0.55)
    s.paint(ss(0.74, 0.90, t), "#c4bba8", None, None, 0.16)
    s.litter(109, 1.0, 1.1)
    s.save("floor_cloth")


@recipe
def mat():
    """Cutting mat, 14 m (22 cm) across the whole sheet with its margins, 20 cm of it along; repeats along. Edge numbers on both sides."""
    px = 2048 / 14.0
    s = Sheet(2048, 2048, px, "#2f5a4b", 0.55, wrap=True)
    a = piece("Plastic013B", 9.0, 2048, 2048, px)
    s.n = a["nor"] * 0.9
    l = T.lum(a["diff"])
    s.c *= (1 + (l - l.mean()) * 1.4)[..., None]
    s.r = 0.56 + (a["rough"] - a["rough"].mean()) * 0.6
    big, mid = s.noise(5.0, 111, 5), s.noise(0.8, 112, 5, 0.62)
    s.c *= (0.82 + 0.34 * big)[..., None]
    # print: a line every centimetre, a stronger one every five, half centimetres as ticks; 20 cm along the sheet, 20 cm across it
    import paintkit as K
    a = K.Art(218.75, 200.0, 2048 / 218.75, None, 2)
    c, x0 = "#c9c58f", (218.75 - 200) / 2
    for i in range(21):
        w = 0.62 if i % 5 == 0 else 0.26
        a.line([(x0 + 10 * i, -1), (x0 + 10 * i, 201)], c, w)
        a.line([(x0, 10 * i), (x0 + 200, 10 * i)], c, w)
    for i in range(200):
        L = 2.6 if i % 5 == 0 else 1.5
        for x, d in ((x0, -1), (x0 + 200, 1)):
            a.line([(x, i), (x + d * L, i)], c, 0.2)
    for i in range(20):
        for x in (4.4, 218.75 - 4.4):
            a.text(x, 10 * i - 1.1 if i else 0.0, str(i if i else 20), "oswald", 2.2, c, "c", wght=400)
    for x, y, t in ((x0 + 100, 100, 45), (x0 + 100, 100, 60)):
        q = math.radians(t)
        a.line([(x - 141 * math.cos(q), y + 141 * math.sin(q)), (x + 141 * math.cos(q), y - 141 * math.sin(q))], c, 0.24, a=0.7)
    m = K.arr(a.im.resize((2048, 2048), K.Image.LANCZOS))[..., 3]
    rub = ss(0.30, 0.62, s.noise(1.8, 113, 6, 0.66)) * ss(0.12, 0.45, s.noise(0.06, 114, 3, 0.7))
    s.paint(m * (0.25 + 0.75 * rub), c, 0.5, a=0.74)
    # cuts: along a ruler, mostly with the grid, some freehand curves round wheel arches
    r = np.random.default_rng(115)
    it = []
    for _ in range(150):
        an = r.choice([0, math.pi / 2, 0.35, 1.2, math.pi / 4]) + r.normal(0, 0.05)
        L = r.uniform(80, 900) if r.random() < 0.7 else r.uniform(900, 1700)
        x, y = r.random() * 2048, r.random() * 2048
        it.append(([(x, y), (x + math.cos(an) * L, y + math.sin(an) * L)], float(r.uniform(1.0, 2.2)), float(r.uniform(0.3, 1.0))))
    for _ in range(26):
        x, y, R = r.random() * 2048, r.random() * 2048, r.uniform(40, 150)
        t0, t1 = r.random() * 7, r.uniform(1.6, 4.2)
        it.append(([(x + R * math.cos(t0 + t1 * k / 24), y + R * math.sin(t0 + t1 * k / 24)) for k in range(25)], float(r.uniform(1.0, 2.0)), float(r.uniform(0.4, 1.0))))
    k = strokes(2048, 2048, it)
    s.paint(k, "#8fa893", 0.8, None, 0.55)
    s.relief(-blur(k, 0.7) * 0.022 + blur(k, 2.2) * 0.012)
    d = strokes(2048, 2048, [(p, w * 0.45, q * 0.9) for p, w, q in it])
    s.mul(d, "#1a2a22", 0.6)
    # paint sprayed past the edge of something: a hard inner edge, a mist outside
    for x, y, w, h, t, c2, sd in ((470, 420, 250, 150, 0.12, "#a8862c", 1), (1430, 980, 330, 120, -0.30, "#b9b3a2", 2), (720, 1510, 180, 180, 0.6, "#7c2a1c", 3), (1660, 300, 130, 220, 0.2, "#5b5f63", 4)):
        Y, X = np.mgrid[0:2048, 0:2048].astype(np.float32)
        dx, dy = X - x, Y - y
        u, v = dx * math.cos(t) + dy * math.sin(t), -dx * math.sin(t) + dy * math.cos(t)
        o = np.hypot(np.maximum(np.abs(u) - w / 2, 0), np.maximum(np.abs(v) - h / 2, 0))
        mist = np.exp(-o / 34.0) * (o > 0) * (0.55 + 0.45 * s.noise(0.02, 120 + sd, 2, 0.8)) * ss(0.2, 0.7, s.noise(1.2, 130 + sd, 4))
        s.paint(mist, c2, 0.78, None, 0.62)
    # drops of glue and paint, one spill of something clear
    g = specks(2048, 2048, 34, 116, (3.0, 15.0), 2.4, oval=0.35) + (s.noise(0.07, 125, 3, 0.6) - 0.5) * 0.5
    s.paint(ss(0.30, 0.42, g), "#b9b094", 0.30, None, 0.42)
    s.relief(ss(0.28, 0.55, g) * 0.012)
    g = specks(2048, 2048, 40, 117, (2.0, 8.0), 2.0, oval=0.4) + (s.noise(0.05, 126, 3, 0.6) - 0.5) * 0.4
    s.paint(ss(0.28, 0.40, g), "#7c1f1a", 0.4, None, 0.85)
    t = ss(0.80, 0.83, s.noise(1.9, 118, 3, 0.45))
    s.r = s.r * (1 - t * 0.6) + 0.14 * t * 0.6
    s.relief(t * 0.012)
    use(s, 119, 900, 30, None, 0.4, 0.16, 0.0025, 0.35, 0.62)
    s.dirt(ss(0.35, 1.0, mid * 0.6 + (1 - big) * 0.4), "#6a5f49", 0.55, 0.12, 121, 0.75)
    s.dirt(ss(0.60, 1.0, s.noise(0.45, 122, 5, 0.7)), "#5a4d3a", 0.32, 0.12, 123, 0.8)
    s.litter(124, 1.3, 1.0)
    s.save("floor_mat")


@recipe
def tube():
    """Wall of a poster tube: kraft paper wound in a spiral. One seam runs across the whole sheet from corner to corner, so that a sheet
    laid twice round the tube joins; 12.8 m along the tube."""
    s = Sheet(2048, 2048, 160, "#a57e52", 0.8)
    a = piece("Cardboard005", 12.8, 2048, 2048, 160, at=(0.55, 0.35))
    b = piece("Paper004", 9.0, 2048, 2048, 160, at=(0.1, 0.4))
    s.lay(a, nor=0.8)
    s.n += b["nor"] * 0.5
    l = T.lum(b["diff"])
    s.c *= (1 + (l - blur(l, 40)) * 1.4)[..., None]
    s.grade(mean="#9d774d", sat=0.95)
    big, mid = s.noise(5.0, 141, 5), s.noise(0.8, 142, 5, 0.62)
    s.c *= (0.86 + 0.26 * big)[..., None]
    s.r = 0.74 + (s.r - s.r.mean()) * 0.5 - 0.10 * ss(0.4, 0.9, big)
    Y, X = np.mgrid[0:2048, 0:2048].astype(np.float32)
    n1, n2 = s.noise(1.3, 143, 5, 0.65), s.noise(0.10, 144, 4, 0.75)

    def seam(off, k, sd):
        """Edge of one wound strip over the next."""
        t = ((X - Y + off + (s.noise(2.6, sd, 3) - 0.5) * 9) % 2048 - 1024) / math.sqrt(2) / 160          # metres beside the seam, + = on top
        up = ss(-0.012, 0.012, t) * ss(1.7, 0.2, t)
        s.relief(up * 0.045 * k)
        s.mul(np.exp(-((t + 0.02) / 0.022) ** 2), "#4c3319", 0.85 * k)
        s.mul(np.exp(-((t + 0.10) / 0.12) ** 2), "#80603c", 0.6 * k)
        s.paint(np.exp(-((t - 0.02) / 0.018) ** 2) * ss(0.3, 0.7, n2), "#cfac7c", 0.9, a=0.75 * k)
        # edge that has come up here and there, glue that came out
        lift = ss(0.62, 0.78, s.noise(0.9, sd + 1, 4, 0.6)) * ss(0.0, 0.03, t) * ss(0.34, 0.0, t)
        s.relief(lift * 0.05 * k)
        s.paint(lift * ss(0.05, 0.0, t), "#d4b48a", 0.9, a=0.8 * k)
        g = np.exp(-((t + 0.05) / 0.05) ** 2) * ss(0.55, 0.8, s.noise(0.25, sd + 2, 4, 0.7))
        s.paint(g, "#8b6a40", 0.28, a=0.7 * k)
        # little creases that run into it
        z = s.noise(0.10, sd + 3, 3, 0.6, (1.0, 1.0)) * np.exp(-np.abs(t) / 0.5)
        s.relief(z * 0.02 * k)
        return t
    seam(1024, 1.0, 145)
    seam(0, 0.40, 155)          # the layer below shows through
    r = np.random.default_rng(165)
    it = []
    for _ in range(4600):
        it.append((T.curve(r, r.random() * 2048, r.random() * 2048, r.random() * 7, r.uniform(6, 34), 0.9, 4), 0.7, float(r.uniform(0.2, 0.9))))
    s.paint(strokes(2048, 2048, it[:2300]), "#5b3e23", a=0.5)
    s.paint(strokes(2048, 2048, it[2300:]), "#c9a87c", a=0.45)
    # knocks, scuffs along the way it was pushed about, one long scrape
    it = []
    for _ in range(18):
        it.append((T.curve(r, r.random() * 2048, r.random() * 2048, r.random() * 7, r.uniform(100, 500), 0.5, 9, 0.10), r.uniform(1.6, 3.2), float(r.uniform(0.4, 1.0))))
    k = strokes(2048, 2048, it)
    s.relief(-blur(k, 5.0) * 0.06 - blur(k, 1.2) * 0.010)
    s.mul(blur(k, 3.0), "#7a5a38", 0.7)
    s.paint(blur(k, 0.7) * ss(0.4, 0.7, n2), "#c7aa82", a=0.7)
    w = ss(0.60, 0.92, s.noise(1.7, 166, 6, 0.68)) * ss(0.25, 0.75, s.noise(0.03, 167, 2, 0.7))
    s.paint(w, "#c3a176", 0.92, a=0.45)
    use(s, 168, 500, 24, math.pi / 2, 0.5, 0.10, 0.002, 0.2, 0.85)
    s.dirt(ss(0.34, 1.0, mid * 0.6 + (1 - big) * 0.4), "#6f5333", 0.55, 0.05, 169, 0.7)
    s.dirt(ss(0.64, 1.0, s.noise(0.45, 170, 5, 0.7)), "#4c3823", 0.40, 0.05, 171, 0.8)
    s.litter(172, 0.9, 0.9)
    s.save("floor_tube")


@recipe
def grip():
    """Grip tape on a skateboard, black: sand as coarse as gravel, worn smooth and grey where feet were."""
    s = Sheet(2048, 2048, 160, "#1d1c1c", 0.92)
    g1, g2 = s.noise(0.017, 181, 2, 0.6), s.noise(0.05, 182, 2, 0.6)
    z = ss(0.25, 0.95, np.clip(g1 * 0.75 + g2 * 0.35, 0, 1))
    big, mid = s.noise(4.0, 183, 5), s.noise(0.7, 184, 5, 0.62)
    w = np.clip(ss(0.50, 0.88, s.noise(2.6, 185, 5, 0.62, (1.3, 1.0))), 0, 1)          # worn
    s.relief(z * 0.011 * (1 - 0.72 * w))
    s.c *= (0.62 + 0.70 * z * (1 - 0.4 * w) + 0.25 * big)[..., None]
    q = specks(2048, 2048, 30000, 190, (0.6, 1.7), 2.0)
    s.paint(q * (1 - w) * (0.35 + 0.65 * s.noise(0.02, 191, 1)), "#8f8c86", 0.35, a=0.62)          # single grains that catch the light
    s.paint(w * (0.35 + 0.65 * (1 - z)), "#4e4a45", 0.66, a=0.62)
    r = np.random.default_rng(186)
    k = strokes(2048, 2048, [(T.curve(r, r.random() * 2048, r.random() * 2048, r.normal(0, 0.25), r.uniform(80, 700), 0.15, 6), float(r.uniform(1.5, 5.0)), float(r.uniform(0.2, 0.8))) for _ in range(120)])
    s.paint(k * (0.4 + 0.6 * z), "#6a645b", 0.75, a=0.5)
    # shoe dirt sits between the grains
    d = ss(0.38, 0.95, mid * 0.55 + (1 - big) * 0.45)
    s.paint(d * (1 - z) , "#6b5b45", 0.95, a=0.62)
    s.dirt(ss(0.60, 1.0, s.noise(0.5, 187, 5, 0.7)), "#4c4031", 0.35, 0.02, 188, 0.7)
    s.litter(189, 1.6, 1.2)
    s.save("floor_grip", 82)


@recipe
def leather():
    """Old leather, light grey: shoes, their lining and the seat of a stool get their colour from the tint. Creased, polished once, cracked."""
    s = Sheet(2048, 2048, 160, "#a39d94", 0.55)
    a = piece("fabric_leather_02", 32.0, 2048, 2048, 160, at=(0.42, 0.12))
    l = T.lum(a["diff"])
    lo = blur(l, 60)
    k = np.clip(l / np.maximum(lo, 0.05), 0.4, 2.2)
    s.c = s.c * (0.50 + 0.50 * k)[..., None]
    s.n = a["nor"] * 1.15
    big, mid, fine = s.noise(5.0, 201, 5), s.noise(0.9, 202, 5, 0.62), s.noise(0.06, 203, 3, 0.75)
    s.c *= (0.76 + 0.42 * big)[..., None]
    s.r = 0.44 + 0.16 * ss(0.3, 0.9, mid) + (k - 1) * 0.10
    # the surface cracked and rubbed through in places, pale underneath
    b = piece("Leather033C", 15.0, 2048, 2048, 160, at=(0.2, 0.6))
    m = ss(0.30, 0.44, T.lum(b["diff"]))
    w = ss(0.52, 0.80, s.noise(2.8, 204, 6, 0.64))
    m = m * w
    s.paint(m, T.col("#d3c5ae") * (0.7 + 0.4 * fine)[..., None], 0.86, a=0.72)
    s.relief(-blur(m, 0.7) * 0.012)
    # knocks and scrapes
    use(s, 205, 900, 46, None, 0.4, 0.22, 0.0035, 0.35, 0.8)
    r = np.random.default_rng(206)
    it = []
    for _ in range(34):
        x, y, an = r.random() * 2048, r.random() * 2048, r.normal(0.3, 0.8)
        for i in range(int(r.integers(4, 12))):
            it.append((T.curve(r, x + r.normal(0, 9), y + i * r.uniform(2, 6), an + r.normal(0, 0.05), r.uniform(50, 260), 0.1, 5), float(r.uniform(0.8, 2.6)), float(r.uniform(0.3, 1.0))))
    q = strokes(2048, 2048, it)
    s.paint(q * ss(0.15, 0.6, fine + 0.2), "#d8cbb4", 0.88, a=0.65)
    s.relief(-q * 0.006)
    # polish gone black in the creases, grey dust in the grain
    s.mul(ss(1.04, 0.80, k) * ss(0.35, 0.8, big), "#4b4037", 0.55)
    s.dirt(ss(0.30, 1.0, mid * 0.6 + (1 - big) * 0.4), "#6d5d49", 0.5, 0.12, 207, 0.7)
    s.dirt(ss(0.64, 1.0, s.noise(0.5, 208, 5, 0.7)), "#4a3d2e", 0.45, 0.15, 209, 0.8)
    # a tide of road salt
    t = s.noise(3.0, 210, 4, 0.5)
    s.paint(np.exp(-((t - 0.70) / 0.006) ** 2) * ss(0.3, 0.7, fine), "#d9d2c2", 0.95, a=0.5)
    s.litter(211, 1.0, 1.0)
    s.save("floor_leather", 88)


@recipe
def knit():
    """A sock, light grey marl; ribs of stitches run up the sheet. Other colours come from the tint. Bobbles, fluff, a life on lino."""
    s = Sheet(2048, 2048, 160, "#a29d95", 0.93)
    a = piece("jersey_melange", 29.7, 2048, 2048, 160, at=(0.1, 0.2))
    l = T.lum(a["diff"])
    k = np.clip(l / l.mean(), 0.35, 2.0)
    s.c = s.c * (0.36 + 0.64 * k)[..., None]
    s.n = a["nor"] * 1.7
    big, mid = s.noise(4.5, 221, 5), s.noise(0.8, 222, 5, 0.62)
    s.c *= (0.80 + 0.32 * big)[..., None]
    # worn felt: the stitches run together, thin and shiny
    w = ss(0.60, 0.88, s.noise(2.6, 223, 6, 0.64))
    s.n *= (1 - 0.6 * w)[..., None]
    s.paint(w * (0.5 + 0.5 * mid), "#8e887e", 0.86, a=0.45)
    # bobbles
    r = np.random.default_rng(224)
    z = np.zeros((2048, 2048), np.float32)
    g = specks(2048, 2048, 1500, 225, (4.0, 17.0), 2.4, oval=0.7) * ss(0.35, 0.75, s.noise(1.6, 226, 4))
    z = blur(g, 1.4)
    fz = s.noise(0.03, 227, 2, 0.8)
    s.paint(ss(0.10, 0.5, z), T.col("#a8a196") * (0.62 + 0.6 * fz)[..., None], 0.97, a=0.9, flat=0.9)
    s.relief(z * 0.09 * (0.7 + 0.5 * fz))
    s.mul(np.clip(blur(g, 4.0) - g, 0, 1), "#4d463d", 0.8)
    # loose fibres
    it = [(T.curve(r, r.random() * 2048, r.random() * 2048, r.random() * 7, r.uniform(18, 120), 1.6, 8), float(r.uniform(0.6, 1.1)), float(r.uniform(0.3, 0.9))) for _ in range(3600)]
    q = strokes(2048, 2048, it)
    s.paint(q, "#c9c1b3", 0.95, a=0.5)
    s.relief(q * 0.006)
    s.dirt(ss(0.32, 1.0, mid * 0.6 + (1 - big) * 0.4), "#6d5d49", 0.6, 0.0, 228, 0.6)
    s.dirt(ss(0.62, 1.0, s.noise(0.5, 229, 5, 0.7)), "#4a3d2e", 0.5, 0.0, 230, 0.7)
    s.litter(231, 2.2, 3.0)
    s.save("floor_knit", 86)


# ---------------------------------------------------------------- wood of the table: bands that run across the whole sheet, tile 1.0

@recipe
def wood():
    """The table that used to be a bar front: varnished face, sawn back, torn fibres. Grain across the sheet, repeats only sideways."""
    px = 128
    s = Sheet(2048, 2048, px, wrap="u")
    y0, y1 = WOOD["face"]
    h = y1 - y0 + 40
    a = piece("wood_table_worn", 35.2, 2048, h, px, at=(0.05, 0.30), wrap="u")
    put(s, a, 0, 0.85)
    y0, y1 = WOOD["raw"]
    b = piece("sapele_veneer", 32.0, 2048, y1 - y0 + 40, px, at=(0.12, 0.35), turn=True, wrap="u")
    raw = b["diff"]
    put(s, dict(b, diff=raw), y0, 1.0)
    y0, y1 = WOOD["torn"]
    c = piece("rough_wood", 18.0, 2048, y1 - y0 + 20, px, at=(0.20, 0.22), turn=True, wrap="u", need=("diff", "nor", "rough", "disp"))
    put(s, c, y0, 1.25)
    Y = np.arange(2048)[:, None] * np.ones((1, 2048))
    face, tor = (Y < WOOD["face"][1]), (Y >= WOOD["torn"][0])
    raw = ~face & ~tor
    # sawn back: grey brown, saw marks across, dust in the pores
    r = np.random.default_rng(80)
    lr = T.lum(s.c)
    s.c = np.where(raw[..., None], (lr[..., None] * 0.55 + s.c * 0.45) * T.col("#a98a68") * 1.25, s.c)
    saw = np.sin((np.arange(2048) / 2048 * 2 * math.pi * 74)[None, :] + (s.noise(4.0, 81, 2) - 0.5) * 5) * ss(0.35, 0.8, s.noise(3.0, 82, 4))
    s.relief(np.where(raw, saw * 0.006, 0))
    s.c *= (1 + np.where(raw, saw * 0.05, 0))[..., None]
    s.r = np.where(raw, 0.86, s.r)
    s.dirt(ss(0.35, 1.0, s.noise(1.6, 91, 6, 0.68, (0.6, 1.8))) * raw, "#6a5a47", 0.7, 0.0, 92, 0.6)
    q = strokes(2048, 2048, [(T.curve(r, r.random() * 2048, r.uniform(*WOOD["raw"]), r.normal(0, 0.05), r.uniform(40, 420), 0.06, 4), float(r.uniform(0.7, 1.7)), float(r.uniform(0.2, 0.9)))
                                for _ in range(1500)], "u") * raw
    s.paint(q, "#4a3422", a=0.65)
    s.relief(-q * 0.004)
    # torn: the reddish heart of the wood, brighter on the ridges, dark in between
    z = np.zeros((2048, 2048), np.float32)
    q = c["disp"]
    z[y0:] = q[:2048 - y0]
    fib = noise(2048, 2048, 26, 83, 5, 0.72, (0.16, 9.0), "u")
    zz = np.clip(z * 0.55 + fib * 0.5, 0, 1)
    tc = T.col("#5a3018") * (1 - ss(0.25, 0.8, zz))[..., None] + T.col("#d09a68") * ss(0.25, 0.8, zz)[..., None]
    lt = T.lum(s.c)[..., None]
    s.c = np.where(tor[..., None], tc * (0.55 + 0.9 * lt / max(0.05, float(lt[tor].mean())) * 0.5), s.c)
    s.r = np.where(tor, 0.92, s.r)
    s.relief(np.where(tor, blur(fib, 0.8, "u") * 0.05, 0))
    # the face: nineteen years of beer, heat and leaning
    big = s.noise(5.0, 84, 5)
    w = ss(0.55, 0.85, s.noise(2.4, 85, 6, 0.66, (0.6, 1.8))) * face
    s.paint(w * ss(0.3, 0.8, s.noise(0.10, 86, 4, 0.7, (0.35, 4))), "#8d6844", 0.82, None, 0.62)
    s.r = np.where(face, np.clip(s.r * 0.75 - 0.04 + 0.10 * big, 0.2, 1), s.r)
    t = T.rings(2048, 2048, [(420, 282, 262), (742, 300, 256), (1500, 262, 240), (1840, 292, 262)], 87) * face
    s.paint(t, "#c3a27a", 0.7, None, 0.40)
    m = scratches(2048, 2048, 700, 88, (60, 900), (0.5, 1.3), None, 0.4, 0.14, 2.0, "u") * face
    d = scratches(2048, 2048, 40, 89, (120, 1100), (1.4, 3.0), 0.0, 0.5, 0.2, 1.0, "u") * face
    s.paint(np.maximum(m * 0.6, d), "#b08a60", 0.8, None, 0.55)
    s.relief(-(m * 0.002 + d * 0.012))
    # burns of cigarettes laid down for a moment
    for x, y, L, an in ((1060, 520, 150, 0.35), (1290, 130, 120, 2.2)):
        b_ = strokes(2048, 2048, [([(x, y), (x + math.cos(an) * L, y + math.sin(an) * L)], 46, 1.0)], "u", 1)
        s.paint(blur(b_, 9, "u"), "#1a100a", 0.85, None, 0.92)
        s.relief(-blur(b_, 8, "u") * 0.05)
    s.litter(90, 0.7, 0.6)
    s.save("floor_wood", 88)


def put(s, p, y, nor=1.0):
    """Lays a piece as a band with its first row at y."""
    h = p["diff"].shape[0]
    a, b = max(0, y), min(s.h, y + h)
    q = slice(a - y, b - y)
    s.c[a:b], s.n[a:b], s.r[a:b] = p["diff"][q], p["nor"][q] * nor, p["rough"][q]


def main(argv):
    names = [a for a in argv if not a.startswith("--")] or list(SETS)
    opt = {a[2:].split("=")[0]: (a.split("=", 1) + [""])[1] for a in argv if a.startswith("--")}
    for n in names:
        SETS[n]()
    if "look" in opt:
        sh = []
        for n in names:
            sh.append((n + ", whole", T.lit("floor_" + n, size=(900, 900))))
            sh.append((n + ", 900 x 560 pixels as they are", T.lit("floor_" + n, crop=(500, 700, 900, 560))))
        T.board(sh, opt["look"], 2, (910, 910))


if __name__ == "__main__":
    main(sys.argv[1:])
