"""Dale's shelf, as far as it has fallen down: jackets and covers of nine books, one cloth binding, a page one can read while driving through.

  .cache/venv/Scripts/python.exe tools/blender/floor/art_books.py [books1 books2 books3 books4 page] [--look=picture.jpg]     (after sets.py cloth)
Titles, authors and publishers are made up. Millimetres of the real thing; 1 mm = 0.064 m of the game.
"""
import math
import os
import sys

import numpy as np

import tex as T
from atlas import BOOKS, CLOTH
from tex import Sheet, blur, noise, ss, strokes
import paintkit as K
from paintkit import Art

MM = T.MM
F = np.float32


def edges(h, w, px, sides="tblr"):
    """Metres to the nearest of the named edges, and to the nearest corner between two of them."""
    Y, X = np.mgrid[0:h, 0:w].astype(F) / px
    q = {"l": X, "r": w / px - X, "t": Y, "b": h / px - Y}
    d = np.full((h, w), 99.0, F)
    for s in sides:
        d = np.minimum(d, q[s])
    c = np.full((h, w), 99.0, F)
    for a in "tb":
        for b in "lr":
            if a in sides and b in sides:
                c = np.minimum(c, np.hypot(q[a], q[b]))
    return X, Y, d, c


def crease(s, X, Y, x0, y0, x1, y1, seed, wide=0.035, a=0.9, lift=0.05, paper="#dccfb2", broken=(0.25, 0.65), wob=0.05, flakes=1.0):
    """A fold: the print cracks along it, the sheet stands a little higher on one side."""
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    along = (X - x0) * ux + (Y - y0) * uy
    n = s.noise(0.9, seed, 4, 0.65)
    t = -(X - x0) * uy + (Y - y0) * ux + (n - 0.5) * wob * 2
    on = ss(-0.15, 0.15, along) * ss(L + 0.15, L - 0.15, along)
    q = s.noise(0.09, seed + 1, 4, 0.75)
    k = np.exp(-(t / wide) ** 2) * on
    s.paint(k * ss(*broken, q), paper, 0.92, a=a)
    # flakes that came off beside it
    s.paint(np.exp(-(t / (wide * 2.6)) ** 2) * on * ss(0.70, 0.84, q) * flakes, paper, 0.92, a=a * 0.8)
    s.relief(np.exp(-(t / (wide * 2.6)) ** 2) * on * lift)
    s.c *= (1 - 0.10 * np.exp(-((t - wide * 3) / (wide * 5)) ** 2) * on)[..., None]


def worn(im, w, h, px, seed, gloss=0.42, paper="#d8ccb0", rub=0.22, corner=0.9, sides="tblr", hinge=None, folds=(), film=0.0, shade=None, cups=(), scuff=1.0,
         dirt=1.0, hatch=0.0, print_px=0.0, tone=1.0, grain=0.45):
    """A printed cover after nineteen years: picture `im` on w x h metres. hinge = metres from the left edge where it bends when somebody
    opens it; film = metres by which the lamination comes off; shade = (x, y, w, h) that another book kept from the light."""
    H, W = round(h * px), round(w * px)
    s = Sheet(W, H, px, rough=gloss, wrap=False)
    s.c = K.arr(im.convert("RGB").resize((W, H), K.Image.LANCZOS)).copy()
    r = np.random.default_rng(seed)
    X, Y, d, c = edges(H, W, px, sides)
    if print_px:                    # screen of the printer, seen from as near as this
        l = 1 - s.c.mean(-1)
        s.c *= (1 - 0.16 * K.halftone(0.2 + l * 0.6, print_px, 22))[..., None]
    p = T.piece("Paper005", 20.16, W, H, px, wrap=False, at=(float(r.random()), float(r.random())))
    s.n = p["nor"] * grain
    big, n1, n2 = s.noise(4.5, seed + 1, 5), s.noise(1.1, seed + 2, 5, 0.65), s.noise(0.10, seed + 3, 4, 0.75)
    # time: paler where the sun came, yellower everywhere
    l = T.lum(s.c)[..., None]
    f = np.ones((H, W), F) * 0.16
    if shade:
        x, y, a, b = shade
        q = np.minimum(np.minimum(X - x, x + a - X), np.minimum(Y - y, y + b - Y))
        f = 0.05 + 0.24 * ss(0.05, -0.05, q)
    s.c = s.c + (0.62 - s.c) * (f * 0.55)[..., None] + (l - s.c) * (f * 0.75)[..., None]
    s.c *= (1 - (1 - T.col("#fff0c6")) * (0.35 + 0.8 * big)[..., None] * 0.5) * tone
    s.c *= (0.90 + 0.18 * big)[..., None]
    # where the film lets go: silver, with a hard line
    if film:
        q = d - film * (0.15 + 1.3 * ss(0.35, 0.95, s.noise(2.2, seed + 4, 5, 0.6)))
        m = ss(0.02, -0.02, q)
        s.c = s.c + (0.72 - s.c) * (m * (0.16 + 0.14 * n1))[..., None]
        s.r = s.r * (1 - m) + 0.30 * m
        s.relief(m * 0.02)
        s.paint(np.exp(-(q / 0.018) ** 2), "#e9e2d0", 0.5, a=0.45)
    # haze and hands on the gloss
    for nm, k, at in (("Fingerprints005", 0.24, (0.2, 0.7)), ("Fingerprints008", 0.16, (0.6, 0.1))):
        a = T._resize(T.scan(nm, ("alpha",))["alpha"], 2048, 2048)
        yy, xx = (np.arange(H) + int(at[1] * 2048)) % 2048, (np.arange(W) + int(at[0] * 2048)) % 2048
        s.r += ss(0.08, 0.8, a[yy][:, xx]) * k
    area = w * h
    k = T.scratches(H, W, int(area * 4.5 * scuff), seed + 5, (0.4 * px, 6 * px), (0.5, 1.2), None, 0.4, 0.10, 2.2, False)
    s.paint(k, "#ddd0b4", 0.75, a=0.42)
    k = T.scratches(H, W, max(3, int(area * 0.10 * scuff)), seed + 6, (0.8 * px, 7 * px), (1.0, 2.4), None, 0.4, 0.25, 1.0, False)
    s.paint(k * ss(0.15, 0.5, n2), paper, 0.85, a=0.75)
    s.relief(-k * 0.004)
    # edges down to the paper, corners soft
    e = 0.22 + 1.9 * ss(0.45, 0.95, s.noise(2.6, seed + 16, 4, 0.6)) + 0.5 * ss(0.6, 0.95, n1)          # not like a frame: here nothing, there a lot
    e = ss(rub * e, rub * e * 0.15, d + (n2 - 0.5) * 0.05) * ss(0.10, 0.45, n2 + 0.3 * ss(0.05, 0.0, d))
    e = np.maximum(e, ss(corner, corner * 0.15, c + (n1 - 0.5) * corner * 0.9) * ss(0.05, 0.45, n2 + 0.35 * ss(corner, 0, c)))
    s.paint(np.clip(e, 0, 1), paper, 0.92, a=0.93, flat=0.3)
    s.mul(np.clip(blur(e, 2.0, False) - e, 0, 1), "#6d5535", 0.8)
    s.relief(-blur(np.clip(e, 0, 1), 1.0, False) * 0.006)
    if hinge:
        crease(s, X, Y, hinge, 0.0, hinge + 0.03, h, seed + 7, 0.030, 0.7, -0.05, paper, (0.42, 0.78))
        s.c *= (1 - 0.16 * np.exp(-((X - hinge) / 0.14) ** 2))[..., None]
    for i, q in enumerate(folds):
        crease(s, X, Y, *q, seed + 20 + 3 * i, 0.034, 0.95, 0.055, paper)
    for x, y, R in cups:
        m = K.stain(np.zeros((H, W), F), x * px, y * px, R * px, seed + 9, 0.10, 0.10, 0.10)
        s.mul(m * (0.4 + 0.6 * n1), "#6d4824", 0.62)
        s.r += m * 0.2
    s.dirt(ss(0.35, 1.0, s.noise(1.5, seed + 10, 6, 0.68)) * dirt, "#6a553c", 0.42, 0.12, seed + 11, 0.7)
    s.dirt(ss(0.62, 1.0, s.noise(0.4, seed + 12, 5, 0.7)) * dirt, "#46372a", 0.36, 0.12, seed + 13, 0.8)
    s.dirt(np.exp(-d / 0.45) * ss(0.2, 0.8, n1) * dirt, "#5d4831", 0.45, 0.1, seed + 14, 0.7)
    s.litter(seed + 15, 0.9, 0.9)
    return s


def into(S, s, x, y, guard=5):
    """Puts a finished small sheet into the big one, its border repeated outside so that nothing bleeds in from far away."""
    h, w = s.h, s.w
    for k in ("c", "n", "r", "m"):
        a = getattr(s, k)
        g = np.pad(a, ((guard, guard), (guard, guard)) + ((0, 0),) * (a.ndim - 2), mode="edge")
        X0, Y0 = max(0, x - guard), max(0, y - guard)
        X1, Y1 = min(S.w, x + w + guard), min(S.h, y + h + guard)
        getattr(S, k)[Y0:Y1, X0:X1] = g[Y0 - y + guard:Y1 - y + guard, X0 - x + guard:X1 - x + guard]


def put(S, name, im, seed, sheet, **o):
    """Cover or spine `name` of one of the sheets in atlas.BOOKS."""
    x0, y0, x1, y1 = BOOKS[sheet][name]
    px = BOOKS[sheet]["px"]
    into(S, worn(im, (x1 - x0) / px, (y1 - y0) / px, px, seed, **o), x0, y0)


def size(sheet, name):
    """Millimetres of a place."""
    x0, y0, x1, y1 = BOOKS[sheet][name]
    px = BOOKS[sheet]["px"] * MM
    return (x1 - x0) / px, (y1 - y0) / px


def sticker(price, w=30, col="#e07a22", shop="OXBOW ROAD HOSPICE SHOP"):
    a = Art(w, w * 0.62, 12, col)
    a.text(w / 2, w * 0.09, shop, "oswald", w * 0.058, "#2a1009", "c", w * 0.92, wght=500)
    a.text(w / 2, w * 0.23, price, "oswald", w * 0.27, "#2a1009", "c", wght=700)
    return K.aged(a.done(), 3, 0.2, 0.2, 0.3, edge=0.3, px=12.0)


def bars(a, x, y, w, h, seed, c="#1b1713", bg=None):
    r = np.random.default_rng(seed)
    if bg:
        a.rect(x - 2.5, y - 2.0, w + 5, h + 6.5, bg)
    q = x
    while q < x + w:
        b = float(r.choice([0.35, 0.35, 0.7, 1.05]))
        a.rect(q, y, b, h, c)
        q += b + float(r.choice([0.35, 0.5, 0.85]))
    return a


# ---------------------------------------------------------------- COPING

OCH, BRN, CRM, ORG = "#c88a2a", "#3a2116", "#e4d3a8", "#bd4a1d"


def coping():
    W, H = size(1, "a")
    a = Art(W, H, 6.4, OCH)
    a.text(W / 2, 9, "DR. MAUREEN STOTT", "oswald", 6.2, BRN, "c", wght=600, track=1.0)
    a.rect(12, 20.5, W - 24, 0.9, BRN)
    a.text(W / 2, 27, "COPING", "bevan", 36, BRN, "c", fit=W - 24)
    y0 = 60.0                       # the word stands in it up to its waist
    a.rect(0, y0, W, H - y0, BRN)
    q = [(x, y0 - 1.0 + 1.3 * math.sin(x / 7.0)) for x in np.linspace(0, W, 120)]
    a.poly(q + [(W, y0 + 6), (0, y0 + 6)], BRN)
    a.text(W / 2, 70, "A PRACTICAL HANDBOOK", "oswald", 8.4, CRM, "c", W - 26, wght=500, track=1.0)
    # twelve cups of tea from above, less in every one; the last has gone
    x0, dx, y1, dy = 25.5, (W - 51) / 3, 105.0, 42.0
    tea = ("#a5561f", "#a5561f", "#9a4d1b", "#9a4d1b", "#8c4317", "#8c4317", "#7b3812", "#7b3812", "#6b2f0e", "#6b2f0e", "#5b270b")
    for i in range(12):
        x, y = x0 + dx * (i % 4), y1 + dy * (i // 4)
        a.oval(x, y, 17.2, fill=ORG if (i % 4 + i // 4) % 2 else OCH)
        if i == 11:
            a.oval(x, y, 9.4, line="#6b2f0e", lw=1.3, a=0.7)
            continue
        a.oval(x, y, 14.6, fill=CRM)
        a.oval(x, y, 13.4, line="#c0a874", lw=0.5)
        t = math.radians(-35 + (0, 6, -4, 3, 0, -8, 2, 40, 5, -3, 170)[i])
        a.line([(x + 8 * math.cos(t), y - 8 * math.sin(t)), (x + 13.6 * math.cos(t), y - 13.6 * math.sin(t))], "#cbb788", 3.6)
        a.oval(x, y, 9.8, fill="#cbb788")
        R = 8.7 - 0.42 * i
        a.oval(x, y, 8.9, fill="#efe2bf")
        a.oval(x + 0.05 * i, y + 0.05 * i, R, fill=tea[i])
        if i == 6:                  # a biscuit that did not cope
            a.oval(x - 1.4, y + 1.0, 3.6, fill="#c89a55")
            a.poly([(x - 5.2, y + 2.8), (x + 2.6, y + 2.2), (x + 1.8, y + 5.4), (x - 4.0, y + 5.4)], tea[i])
    a.text(W / 2, H - 13.5, "with new material on Sundays", "oldi", 5.0, OCH, "c")
    return a.done()


def coping_spine():
    W, H = size(1, "a_spine")
    a = Art(W, H, 6.4, OCH)
    a.rect(W * 0.665, 0, W, H, BRN)
    a.text(10, H / 2 - 4.0, "STOTT", "oswald", 8.0, BRN, "l", wght=600, track=0.6)
    a.text(W * 0.40, H / 2 - 9.5, "COPING", "bevan", 19, BRN, "c", fit=90)
    a.text(W * 0.665 + 8, H / 2 - 2.6, "A PRACTICAL HANDBOOK", "oswald", 5.2, CRM, "l", 48, wght=500, track=0.4)
    a.oval(W - 13, H / 2, 7.4, line=CRM, lw=0.7)
    a.text(W - 13, H / 2 - 2.6, "P&D", "oldb", 5.2, CRM, "c")
    return a.done()


# ---------------------------------------------------------------- GLUE

PET, SKN = "#1f4a52", "#e2cda0"


def hand(a, x, y, k, c, spread=(118, 101, 88, 74, 36)):
    """A hand from its back, wrist below; returns the tips of little finger, ring, middle, first finger, thumb."""
    P = lambda u, v: (x + u * k, y - v * k)          # noqa: E731
    a.poly([P(-13, -34), P(13, -34), P(17, 2), P(19, 26), P(-19, 26), P(-17, 2)], c)
    a.rect(x - 20 * k, y - 30 * k, 40 * k, 34 * k, c, 9 * k)
    tips = []
    for (u, v, L, w), t in zip(((-15.4, 24, 25, 9.6), (-5.4, 27, 34, 10.6), (5.0, 27, 38, 11.0), (15.0, 24, 34, 10.6), (16, 2, 34, 11.6)), spread):
        q = math.radians(t)
        e = (u + L * math.cos(q), v + L * math.sin(q))
        a.line([P(u, v), P((u + e[0]) / 2 + 0.5, (v + e[1]) / 2), P(*e)], c, w * k)
        tips.append((P(*e), q, w * k))
    return tips


def glue():
    W, H = size(1, "b")
    a = Art(W, H, 6.4, PET)
    a.rect(0, 0, W, 17, ORG)
    a.text(8, 5.4, "HALYARD HANDBOOKS", "oswald", 5.6, SKN, "l", wght=600, track=0.9)
    a.text(W - 8, 5.4, "No. 14", "oswald", 5.6, SKN, "r", wght=500)
    a.text(W / 2, 27, "GLUE", "passion", 44, SKN, "c", fit=W - 17)
    # it runs
    r = np.random.default_rng(4)
    base = 27 + 44 * (W - 17) / a.word("GLUE", "passion", 44, SKN)[3] * a.k - 1.5
    for x, L, w in ((17, 9, 3.2), (26, 22, 4.4), (33, 6, 2.6), (49, 13, 3.4), (57, 7, 2.6), (74, 26, 4.8), (84, 10, 3.0), (92, 5, 2.4), (111, 16, 3.8), (121, 8, 3.0), (128, 19, 3.4)):
        a.poly([(x - w * 1.1, base - 2), (x + w * 1.1, base - 2), (x + w * 0.42, base + 4), (x + w * 0.42, base + L), (x - w * 0.42, base + L), (x - w * 0.42, base + 4)], SKN)
        a.oval(x, base + L, w * 0.62, w * 0.9, fill=SKN)
    y = base + 34
    a.text(W / 2, y, "ITS USE AND MISUSE", "oswald", 8.2, ORG, "c", W - 20, wght=600, track=0.8)
    # everything it is good for
    tips = hand(a, 60, H - 31, 1.02, SKN)
    (lx, ly), lt, lw = tips[4]
    # stamp on the thumb, pencil over three fingers, key, a cup by its handle
    s = Art(17, 20, 12, "#d8c79c")
    s.rect(1.6, 1.6, 13.8, 16.8, ORG)
    s.oval(8.5, 8.6, 4.0, fill="#d8c79c")
    s.text(8.5, 14.6, "2½p", "oldb", 2.3, "#d8c79c", "c")
    a.paste(s.done(), lx - 6, ly - 13, 17, 20, 18)
    p0, p1 = tips[0][0], tips[2][0]
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    px_, py_ = p0[0] - 21 * math.cos(ang), p0[1] - 21 * math.sin(ang) + 6
    qx, qy = p1[0] + 34 * math.cos(ang), p1[1] + 34 * math.sin(ang) + 6
    a.line([(px_, py_), (qx, qy)], ORG, 6.0)
    a.line([(px_, py_), (qx, qy)], "#d9662c", 2.0)
    ex, ey = qx + 9 * math.cos(ang), qy + 9 * math.sin(ang)
    nx, ny = -math.sin(ang) * 3.1, math.cos(ang) * 3.1
    a.poly([(qx + nx, qy + ny), (qx - nx, qy - ny), (ex, ey)], SKN)
    a.line([(qx + 7 * math.cos(ang), qy + 7 * math.sin(ang)), (ex, ey)], BRN, 1.4)
    a.line([(px_ - 3.0 * math.cos(ang), py_ - 3.0 * math.sin(ang)), (px_, py_)], "#b8a87c", 6.0)
    (fx, fy), ft, fw = tips[3]
    a.oval(fx + 13, fy - 9, 9.5, fill="#0f2a30")
    a.oval(fx + 13, fy - 9, 5.0, fill=PET)
    a.line([(fx + 20, fy - 2.5), (fx + 40, fy + 14)], "#0f2a30", 4.2)
    a.line([(fx + 34, fy + 9), (fx + 30.4, fy + 13.6)], "#0f2a30", 3.4)
    a.line([(fx + 39.5, fy + 13.4), (fx + 35.6, fy + 18.4)], "#0f2a30", 3.4)
    a.text(10, H - 14, "R. A.", "oswald", 5.4, SKN, "l", wght=600, track=0.8)
    a.text(W - 9, H - 14, "PELLOW", "oswald", 5.4, SKN, "r", wght=600, track=0.8)
    assert r
    return a.done()


def glue_spine():
    W, H = size(1, "b_spine")
    a = Art(W, H, 6.4, PET)
    a.rect(0, 0, 25, H, ORG)
    a.text(12.5, H / 2 - 5.0, "14", "oswald", 10, SKN, "c", wght=600)
    a.text(32, H / 2 - 7.2, "GLUE", "passion", 14.4, SKN, "l", track=0.6)
    a.text(84, H / 2 - 3.4, "ITS USE AND MISUSE", "oswald", 6.4, ORG, "l", 70, wght=600, track=0.4)
    a.text(W - 6, H / 2 - 2.5, "PELLOW", "oswald", 5.0, SKN, "r", wght=500, track=0.5)
    return a.done()


def books1():
    S = Sheet(2048, 2048, BOOKS[1]["px"], "#6b5a43", 0.8, wrap=False)
    b = Art(*size(1, "a"), 6.4, None, 1)
    b.paste(coping(), 0, 0, b.w, b.h)
    # the jacket has a tear, mended long ago with tape that went brown
    b.poly([(118, 0), (124, 0), (121.5, 8.5), (122.5, 15), (120.2, 21.5), (119.8, 13), (117.6, 7)], "#8d7a58")
    b.poly([(118.4, 0), (123.4, 0), (121, 8.4), (120.1, 17), (119.3, 9)], "#2c3a2c")
    b.rect(108, 6.5, 27, 9.2, "#b98a3a", a=0.52)
    b.rect(108, 6.5, 27, 0.4, "#8a6323", a=0.6)
    b.rect(108, 15.4, 27, 0.4, "#8a6323", a=0.6)
    put(S, "a", b.im, 200, 1, gloss=0.46, hinge=0.62, folds=((10.0, 0.0, 11.0, 1.5), (9.2, 15.0, 11.0, 12.9)), shade=(0, 2.4, 9.4, 12.6), cups=((8.35, 11.35, 1.32),), print_px=0)
    put(S, "a_spine", coping_spine(), 230, 1, gloss=0.5, sides="lr", corner=0.7, rub=0.45, dirt=1.1)
    b = Art(*size(1, "b"), 6.4, None, 1)
    b.paste(glue(), 0, 0, b.w, b.h)
    b.paste(sticker("25p", 26), 9, 166, 26, 16, 8)
    put(S, "b", b.im, 260, 1, gloss=0.52, hinge=0.42, film=0.0, folds=((6.6, 14.0, 9.0, 11.2), (0.0, 1.5, 1.3, 0.0), (8.0, 0.0, 9.0, 1.3)), rub=0.26, corner=1.1, shade=(0, 0, 9.0, 10.1))
    s = worn(glue_spine(), 14.0, (BOOKS[1]["b_spine"][3] - BOOKS[1]["b_spine"][1]) / 100, 100, 290, gloss=0.55, sides="lr", rub=0.4, dirt=1.2)
    X, Y, _, _ = edges(s.h, s.w, 100)
    for i, y in enumerate((0.42, 0.78, 1.02, 1.45)):          # read once, by force
        crease(s, X, Y, 0.0, y, 14.0, y + 0.04, 300 + 3 * i, 0.016, 0.80, 0.03, "#d8ccb0", (0.30, 0.62), 0.012, 0.4)
    into(S, s, *BOOKS[1]["b_spine"][:2])
    S.save("floor_books1", 90)


# ---------------------------------------------------------------- NO, and the tank wagons

RED, DRK = "#9c2419", "#241512"


def no():
    W, H = size(2, "e")
    a = Art(W, H, 6.144, RED)
    a.rect(6, 6, W - 12, H - 12, None, 0, CRM, 0.8)
    a.text(W / 2, 17, "SAYING", "gothic", 24, CRM, "c", track=5.0)
    a.text(W / 2, 53, "NO", "bowl", 88, CRM, "c", fit=W - 26)
    y = 53 + 88 * (W - 26) / (a.word("NO", "bowl", 88, CRM)[3] / a.k) + 11
    y = min(y, 164)
    a.text(W / 2, y, "TO YOUR", "gothic", 17, CRM, "c", track=3.0)
    a.text(W / 2, y + 23, "BROTHER-IN-LAW", "gothic", 26, CRM, "c", W - 30, fit=W - 34)
    a.text(W / 2, H - 21, "in twelve easy stages, and a thirteenth", "oldi", 5.4, CRM, "c")
    a.text(W - 14, 15, "FULLY REVISED", "oswald", 3.4, CRM, "r", wght=500, track=0.4)
    a.text(W - 14, 20.4, "SINCE CHRISTMAS", "oswald", 3.4, CRM, "r", wght=500, track=0.4)
    a.text(14, 15, "THORA", "oswald", 3.4, CRM, "l", wght=500, track=0.4)
    a.text(14, 20.4, "DUNMORE", "oswald", 3.4, CRM, "l", wght=500, track=0.4)
    return a.done()


def no_spine():
    W, H = size(2, "e_spine")
    a = Art(W, H, 6.144, RED)
    a.text(14, H / 2 - 4.0, "SAYING", "gothic", 8.0, CRM, "l", track=0.8)
    a.text(49, H / 2 - 8.0, "NO", "bowl", 16, CRM, "l")
    a.text(92, H / 2 - 4.0, "TO YOUR BROTHER-IN-LAW", "gothic", 8.0, CRM, "l", track=0.8)
    a.text(W - 12, H / 2 - 2.6, "DUNMORE", "oswald", 5.2, CRM, "r", wght=500, track=0.5)
    return a.done()


YEL, BLK = "#d3a426", "#1c1916"


def photo(name, w, h, px, crop, grey=True, seed=1, gain=1.0):
    """One of our own renders as a cheap printed photograph."""
    im = K.Image.open(os.path.join(K.ROOT, ".cache", "room", "box", name)).convert("RGBA")
    k = im.width
    c = [round(q * k) for q in crop]
    W, H = round(w * px), round(h * px)
    im = im.crop((c[0], c[1], c[0] + c[2], c[1] + round(c[2] * h / w)))
    return im.resize((W, H), K.Image.LANCZOS)


def wagons():
    W, H = size(2, "d")
    a = Art(W, H, 6.144, YEL)
    a.rect(0, 0, W, 25, BLK)
    a.text(8, 8.6, "THE LINESIDE LIBRARY", "oswald", 7.2, YEL, "l", W - 40, wght=600, track=0.6)
    a.text(W - 8, 8.6, "VOL. 2", "oswald", 7.2, "#d8ccb0", "r", wght=600)
    a.text(W / 2, 33, "KNOW YOUR", "anton", 14, BLK, "c", fit=W - 16)
    y = 33 + 14 * (W - 16) / (a.word("KNOW YOUR", "anton", 14, BLK)[3] / a.k) + 5
    a.text(W / 2, y, "TANK WAGONS", "anton", 14, BLK, "c", fit=W - 16)
    y += 14 * (W - 16) / (a.word("TANK WAGONS", "anton", 14, BLK)[3] / a.k) + 6
    # plate 1
    pw, ph = W - 16, 64.0
    q = Art(pw, ph, 12, "#9b978f", 1)
    q.tint(lambda z: z * (1.15 - 0.55 * np.linspace(0, 1, z.shape[0])[:, None, None] ** 1.5))
    q.rect(0, 50, pw, 16, "#56524b")
    q.line([(0, 55.5), (pw, 55.5)], "#26241f", 1.2)
    for i in range(24):
        q.rect(i * 5.4, 56, 2.2, 2.6, "#3a3630")
    for x, yy, r in ((14, 14, 20), (40, 9, 24), (86, 13, 26), (104, 8, 18)):
        q.oval(x, yy, r, r * 0.42, fill="#c4c0b6", a=0.35)
    im = K.Image.open(os.path.join(K.ROOT, ".cache", "room", "box", "tank_wagon_cut.png")).convert("RGBA")
    bx = im.getbbox()
    im = im.crop(bx)
    wm = pw - 9
    q.paste(im, 4.5, 56.5 - wm * im.height / im.width, wm, wm * im.height / im.width)

    def grey(z):
        g = T.lum(z)
        g = ss(0.02, 0.98, (g - 0.08) * 1.12)
        z = np.stack([g * 0.97 + 0.03, g * 0.96 + 0.025, g * 0.92 + 0.02], -1)
        return z * (1 - 0.22 * K.halftone(np.clip(1 - g, 0, 1), 4.2, 45))[..., None]
    q.tint(grey)
    a.rect(7.0, y - 1.0, pw + 2, ph + 2, "#d8ccb0")
    a.paste(q.im, 8, y, pw, ph)
    y += ph + 4.0
    a.text(8, y, "Plate 1. A grey one.", "oldi", 3.8, BLK, "l")
    a.text(W / 2, y + 10.5, "THE GREY ONES", "anton", 13, "#8c2417", "c", fit=W - 16)
    a.text(8, H - 13, "1,204 WAGONS. ONE PHOTOGRAPH.", "oswald", 4.4, BLK, "l", W - 40, wght=600, track=0.2)
    a.text(W - 8, H - 13, "F. OGLETHORPE", "oswald", 4.4, BLK, "r", wght=500, track=0.2)
    return a.done()


def wagons_spine():
    W, H = size(2, "d_spine")
    a = Art(W, H, 6.144, YEL)
    a.rect(0, 0, 30, H, BLK)
    a.text(15, 9, "VOL.", "oswald", 5.0, YEL, "c", wght=500, track=0.5)
    a.text(15, 17.5, "2", "anton", 19, YEL, "c")
    a.text(36, 7.5, "KNOW YOUR TANK WAGONS", "anton", 12.5, BLK, "l", 128, track=0.3)
    a.text(36, 28.5, "THE GREY ONES", "anton", 9.4, "#8c2417", "l", track=0.4)
    a.text(W - 7, 29.6, "OGLETHORPE", "oswald", 6.0, BLK, "r", wght=600, track=0.4)
    # small wagon
    x, y = W - 34, 17
    a.rect(x, y - 7, 25, 8.4, "#6b6860", 4)
    a.rect(x + 10.5, y - 9.6, 4, 3, "#6b6860")
    a.rect(x - 1, y + 1.4, 27, 1.4, BLK)
    for u in (3, 7, 18, 22):
        a.oval(x + u, y + 4, 1.7, fill=BLK)
    return a.done()


def books2():
    S = Sheet(2048, 2048, BOOKS[2]["px"], "#6b5a43", 0.8, wrap=False)
    put(S, "e", no(), 400, 2, gloss=0.34, hinge=0.70, film=0.75, folds=((0.0, 14.1, 1.8, 16.0), (11.0, 0.0, 12.2, 1.0)), rub=0.20, corner=0.8, cups=((9.2, 3.1, 1.3), (10.1, 3.7, 1.3)), scuff=1.3)
    put(S, "e_spine", no_spine(), 430, 2, gloss=0.42, sides="lr", rub=0.45, dirt=1.1)
    b = Art(*size(2, "d"), 6.144, None, 1)
    b.paste(wagons(), 0, 0, b.w, b.h)
    b.text(b.w - 10, 158.6, "D. Pritchard", "caveat", 5.0, "#1b2452", "r", ang=2, a=0.85)
    put(S, "d", b.im, 460, 2, gloss=0.42, hinge=0.45, film=0.45, folds=((6.4, 13.4, 8.6, 10.8), (0.0, 0.9, 0.8, 0.0)), rub=0.22, corner=1.0, cups=((2.2, 9.9, 1.35),), scuff=1.2)
    x0, y0, x1, y1 = BOOKS[2]["d_spine"]
    s = worn(wagons_spine(), (x1 - x0) / 96, (y1 - y0) / 96, 96, 490, gloss=0.5, sides="lr", rub=0.4, dirt=1.2)
    X, Y, _, _ = edges(s.h, s.w, 96)
    for i, y in enumerate((0.36, 0.71, 1.02, 1.36, 1.72, 2.07, 2.40, 2.66)):
        crease(s, X, Y, 0.0, y, 13.4, y + 0.04 * (-1) ** i, 500 + 3 * i, 0.016, 0.62 + 0.2 * (i % 3 == 0), 0.03, "#d8ccb0", (0.34, 0.66), 0.012, 0.4)
    into(S, s, x0, y0)
    S.save("floor_books2", 90)


# ---------------------------------------------------------------- cloth

def lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c):
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 1e-7, None) ** (1 / 2.4) - 0.055)


def cloth(w, h, px, tint, at, turn=False):
    """A piece of the set floor_cloth, tinted exactly the way the game tints it, so that stamped and plain parts of one binding match."""
    H, W = round(h * px), round(w * px)
    p = T.piece("floor_cloth", 12.8, W, H, px, wrap=False, at=at, turn=turn)
    s = Sheet(W, H, px, wrap=False)
    s.c = srgb(lin(np.clip(p["diff"], 0, 1)) * lin(T.col(tint))).astype(F)
    s.n, s.r = p["nor"].copy(), p["rough"].copy()
    return s


def stamp(s, a, x, y, seed, gold=True, hold=0.62):
    """Lettering pressed into the cloth: Art `a` (transparent ground) at x, y metres. The gold has gone from the threads that stood highest."""
    im = a.done().resize((round(a.w * MM * s.px), round(a.h * MM * s.px)), K.Image.LANCZOS)
    q = np.asarray(im, F)[..., 3] / 255
    m = s.full(q, round(x * s.px), round(y * s.px))
    n = s.noise(0.05, seed, 3, 0.8)
    b = s.noise(1.6, seed + 1, 5, 0.65)
    press = blur(m, 1.0, False)
    keep = m * ss(0.0, 0.35, n + hold * 0.9 - 0.45 * ss(0.45, 0.9, b)) * (0.35 + 0.65 * ss(0.9, 0.35, b * 0.8))
    s.mul(m, "#6a6258", 0.55)
    if gold:
        s.paint(keep, "#d0a850", 0.36, 0.62, 0.95, flat=0.5)
    s.relief(-press * 0.012)


def again():
    """The front of STARTING AGAIN: frame pressed blind, title in what is left of the gold."""
    x0, y0, x1, y1 = BOOKS[3]["c"]
    px = BOOKS[3]["px"]
    W, H = size(3, "c")
    s = cloth((x1 - x0) / px, (y1 - y0) / px, px, CLOTH["green"], (0.1, 0.2))
    a = Art(W, H, 6.144, None)
    for d, w in ((13, 1.4), (17, 0.5)):
        a.rect(d, d, W - 2 * d, H - 2 * d, None, 0, "#ffffff", w)
    stamp(s, a, 0, 0, 601, gold=False)
    a = Art(W, H, 6.144, None)
    a.text(W / 2, 47, "STARTING", "oldb", 17, "#ffffff", "c", fit=128)
    a.text(W / 2, 76, "AGAIN", "oldb", 17, "#ffffff", "c", fit=96)
    a.text(W / 2, 112, "AT FIFTY-THREE", "oldb", 10, "#ffffff", "c", fit=140)
    a.rect(W / 2 - 22, 134, 44, 0.7, "#ffffff")
    a.text(W / 2, 141, "Revised and much reduced edition", "oldi", 5.4, "#ffffff", "c")
    # a sun that could be either
    y = 199.0
    a.line([(W / 2 - 38, y), (W / 2 + 38, y)], "#ffffff", 1.1)
    q = [(W / 2 + 15 * math.cos(math.radians(t)), y - 15 * math.sin(math.radians(t))) for t in range(0, 181, 6)]
    a.line(q, "#ffffff", 1.1)
    for t in range(12, 180, 13):
        c, d = math.cos(math.radians(t)), math.sin(math.radians(t))
        a.line([(W / 2 + 18.5 * c, y - 18.5 * d), (W / 2 + (28 if t % 2 else 24) * c, y - (28 if t % 2 else 24) * d)], "#ffffff", 0.9)
    a.text(W / 2, 226, "R. W. THRUPP", "oldb", 7.0, "#ffffff", "c", track=1.0)
    stamp(s, a, 0, 0, 611)
    X, Y, d, c = edges(s.h, s.w, px)
    n1, n2 = s.noise(1.1, 621, 5, 0.65), s.noise(0.08, 622, 4, 0.75)
    # corners through to the board, edges threadbare
    e = np.maximum(ss(0.24, 0.0, d - 0.22 * n1 + 0.06) * ss(0.25, 0.7, n2) * 0.8, ss(0.95, 0.25, c + (n1 - 0.5) * 0.8))
    s.paint(e, "#a08a63", 0.95, a=0.8, flat=0.4)
    s.relief(-blur(e, 1.0, False) * 0.02)
    s.c *= (1 - 0.30 * np.exp(-((X - 0.62) / 0.16) ** 2))[..., None]          # the joint beside the spine
    z = np.exp(-((X - 0.62) / 0.22) ** 2) * -0.10
    s.relief(z)
    # a jacket covered it until lately: only its edges have seen the sun
    f = ss(0.36, 0.22, d + 0.05 * (n1 - 0.5))
    s.c = s.c + (s.c * 0.62 + 0.17 - s.c) * (f * 0.45)[..., None]
    m = K.stain(np.zeros((s.h, s.w), F), 9.9 * px, 13.7 * px, 1.35 * px, 9, 0.10, 0.08, 0.30)
    s.mul(m, "#4a3a28", 0.75)
    s.r -= m * 0.15
    # the library let it go
    a = Art(62, 24, 12, None, 2)
    a.rect(1, 1, 60, 22, None, 2, "#d8cba8", 1.1)
    a.text(31, 5.0, "WITHDRAWN", "stencil", 7.0, "#d8cba8", "c", 54, track=0.4)
    a.text(31, 15.4, "NO LONGER REQUIRED", "oswald", 3.4, "#d8cba8", "c", 54, wght=500, track=0.3)
    im = a.done().rotate(-14, K.Image.BICUBIC, expand=True)
    k = px * MM / 12
    im = im.resize((round(im.width * k), round(im.height * k)), K.Image.LANCZOS)
    m = s.full(np.asarray(im, F)[..., 3] / 255, round(7.6 * px), round(1.5 * px))
    s.paint(m * ss(0.15, 0.6, s.noise(0.07, 631, 3, 0.8)), "#c9bb98", 0.8, a=0.62)
    s.litter(641, 0.7, 0.8)
    return s


def spine_cloth(name, tint, draw, seed, label=None):
    """Back of a cloth binding. Lies along the sheet, or stands in it (head above) when the place is higher than wide."""
    x0, y0, x1, y1 = BOOKS[3][name]
    px = BOOKS[3]["px"]
    up = (y1 - y0) > (x1 - x0)
    W, H = ((y1 - y0), (x1 - x0)) if up else ((x1 - x0), (y1 - y0))
    s = cloth(W / px, H / px, px, tint, (0.05 * (seed % 17), 0.07 * (seed % 11)))
    s.w, s.h = W, H
    w, h = W / px / MM, H / px / MM
    a = Art(w, h, 6.144, None)
    draw(a, w, h)
    stamp(s, a, 0, 0, seed, hold=0.70)
    X, Y, d, c = edges(H, W, px, "lr")
    n1, n2 = s.noise(1.1, seed + 2, 5, 0.65), s.noise(0.08, seed + 3, 4, 0.75)
    e = ss(0.50, 0.0, d - 0.4 * n1 + 0.1) * ss(0.2, 0.6, n2)
    s.paint(e, "#a08a63", 0.95, a=0.8, flat=0.4)
    f = 0.35 + 0.35 * n1                                                        # sun reaches spines first
    s.c = s.c + (s.c * 0.72 + 0.14 - s.c) * (f * 0.6)[..., None]
    if label:
        label(s, px)
    s.dirt(ss(0.4, 1.0, s.noise(1.0, seed + 4, 6, 0.68)), "#5f4e39", 0.5, 0.05, seed + 5, 0.7)
    s.litter(seed + 6, 0.8, 0.7)
    if up:                          # turned with the clock: head above, letters lean to the right
        t = Sheet(H, W, px, wrap=False)
        t.c, t.r, t.m = np.rot90(s.c, -1).copy(), np.rot90(s.r, -1).copy(), np.rot90(s.m, -1).copy()
        n = np.rot90(s.n, -1)
        t.n = np.stack([n[..., 1], -n[..., 0]], -1)
        s = t
    return s


def classmark(s, px):
    """White label of the library, over the gold."""
    a = Art(34, 30, 12, "#cfc4a6")
    a.text(17, 4.5, "158.1", "type", 6.4, "#241f1a", "c")
    a.text(17, 14.5, "THR", "type", 6.4, "#241f1a", "c")
    q = K.arr(K.aged(a.done(), 4, 0.1, 0.4, 0.5, edge=0.6, px=12.0).convert("RGB").resize((round(34 * MM * px), round(30 * MM * px)), K.Image.LANCZOS))
    x, y = round(15.0 * px), round(0.22 * px)
    h, w = q.shape[:2]
    h = min(h, s.h - y)
    s.c[y:y + h, x:x + w], s.r[y:y + h, x:x + w], s.m[y:y + h, x:x + w] = q[:h], 0.75, 0
    s.n[y:y + h, x:x + w] *= 0.35


def books3():
    S = Sheet(2048, 2048, BOOKS[3]["px"], "#4b4436", 0.85, wrap=False)
    into(S, again(), *BOOKS[3]["c"][:2])
    WHT = "#ffffff"

    def c_(a, w, h):
        for x in (8, w - 9.5):
            a.rect(x, 0, 1.5, h, WHT)
        a.text(18, h / 2 - 6.4, "STARTING AGAIN", "oldb", 9.6, WHT, "l", track=0.4)
        a.text(18 + 128, h / 2 - 3.2, "AT FIFTY-THREE", "oldb", 5.2, WHT, "l", track=0.3)
    into(S, spine_cloth("c_spine", CLOTH["green"], c_, 650, classmark), *BOOKS[3]["c_spine"][:2])

    def rails(a, w, h):
        a.rect(0, 5.0, w, 0.7, WHT)
        a.rect(0, h - 5.7, w, 0.7, WHT)
        a.text(w / 2 - 14, h / 2 - 5.2, "MODEL RAILWAYS AND MARRIAGE", "gothic", 10.4, WHT, "c", 196, track=0.8)
        a.text(w - 12, h / 2 - 2.6, "3RD ED.", "oldi", 5.2, WHT, "r")

    def claims(a, w, h):
        a.text(16, h / 2 - 5.5, "SMALL CLAIMS", "oldb", 11.0, WHT, "l", track=0.5)
        a.text(150, h / 2 - 3.4, "A LAYMAN’S GUIDE", "oldb", 6.2, WHT, "l", 88, track=0.4)
        for x in (8, 10.5, w - 9.5, w - 7):
            a.rect(x, 0, 0.8, h, WHT)

    def grout(a, w, h):
        a.rect(7, 4, w - 14, h - 8, None, 0, WHT, 0.9)
        a.text(w / 2, h / 2 - 7.2, "GROUT", "bevan", 14.4, WHT, "c", track=9.0)
    for n, (k, fn) in enumerate((("s1", rails), ("s2", claims), ("s3", grout))):
        into(S, spine_cloth(k, CLOTH[("blue", "red", "green")[n]], fn, 700 + 20 * n), *BOOKS[3][k][:2])
    S.save("floor_books3", 90)


# ---------------------------------------------------------------- HOW TO FINISH THINGS: back, spine and front in one piece

SKY, NVY = "#5c8a94", "#16242c"


def outline(a, x, y, s, f, h, c, lw, fit=None):
    """Letters of which only the outline got done."""
    im, l, t, w = a.word(s, f, h, c)
    m = np.asarray(im, F)[..., 3] / 255
    from scipy import ndimage as nd
    e = m * ss(lw * a.k + 1.0, lw * a.k - 1.0, nd.distance_transform_edt(m > 0.5))
    g = K.Image.fromarray((np.dstack([np.zeros(m.shape + (3,)) + np.array(K.rgb(c)), e * 255])).astype(np.uint8), "RGBA")
    a._over(g, round(x * a.k - l), round(y * a.k - t))
    return w / a.k


def finish_():
    W, H = size(4, "wrap")
    px = BOOKS[4]["px"] * MM
    a = Art(W, H, px, SKY)
    sp = BOOKS[4]["spine"]
    x0, x1 = W * sp[0], W * sp[1]                                               # the spine, between back (left) and front (right)
    a.rect(x0, 0, x1 - x0, H, NVY)
    # ---- front
    f0, fw = x1 + 14, W - x1 - 28
    a.text(f0, 24, "HOW TO", "anton", 44, NVY, "l")
    a.text(f0, 84, "FINISH", "anton", 66, "#d9cfb4", "l", fit=fw)
    h = 66 * fw / (a.word("FINISH", "anton", 66, NVY)[3] / a.k)
    y = 84 + h + 16
    w = a.text(f0, y, "THI", "anton", h * 0.93, "#d9cfb4", "l")[1]
    w2 = outline(a, f0 + w + 2, y, "N", "anton", h * 0.93, "#d9cfb4", 1.5)
    # construction lines for the rest, in pencil
    x = f0 + w + w2 + 5
    for v in (y, y + h * 0.93):
        a.line([(x - 6, v), (W - 6, v)], NVY, 0.45, a=0.65)
    for v in (x + 2, x + 24, x + 27):
        a.line([(v, y - 7), (v, y + h * 0.93 + 7)], NVY, 0.4, a=0.45)
    a.text(x + 30, y + h * 0.40, "g s", "caveat", 9, NVY, "l", a=0.6)
    y += h * 0.93 + 20
    a.rect(f0, y, fw, 1.4, NVY)
    a.text(f0, y + 9, "The classic guide, in forty-one steps", "oldi", 8.0, NVY, "l", fw)
    a.text(f0, y + 24, "(steps 1 to 26)", "oldi", 6.4, NVY, "l", fw)
    a.text(f0, H - 24, "LESLIE PEMBURY", "oswald", 9.0, NVY, "l", wght=600, track=1.0)
    # ---- spine: reads from head to foot
    s = Art(H, x1 - x0, 6, NVY)
    h = x1 - x0
    s.text(16, h / 2 - 5.5, "HOW TO FINISH THIN", "anton", 11, "#d9cfb4", "l", track=0.8)
    s.text(H - 16, h / 2 - 3.6, "PEMBURY", "oswald", 7.2, SKY, "r", wght=500, track=0.8)
    a.paste(s.done().rotate(-90, K.Image.BICUBIC, expand=True), x0, 0, x1 - x0, H)
    # ---- back
    b0, bw = 14, x0 - 28
    y = a.para(b0, 26, bw, "“I have recommended this book for years. I look forward to reading it.”", "oldi", 9.4, NVY, 1.7)
    a.text(b0, y + 2, "R. BARRY, ASHFIELD ROAD", "oswald", 5.6, "#d9cfb4", "l", wght=500, track=0.5)
    y = a.para(b0, y + 26, bw, "Is there a shed, a letter or a marriage in your life that wants only the last bit doing? Leslie Pembury has helped thousands of ordinary people to get within reach of the end.",
               "old", 6.4, NVY, 1.75)
    a.text(b0, y + 8, "BY THE SAME AUTHOR", "oswald", 5.0, "#d9cfb4", "l", wght=600, track=0.6)
    a.lines(b0, y + 18, ["Getting Started (out of print)", "Tidying Up (in preparation)", "Knots, Volume One"], "oldi", 6.0, NVY, 1.75)
    bars(a, bw - 34, H - 52, 44, 24, 12, NVY, "#d9cfb4")
    a.text(bw - 12, H - 25.5, "0 7281 0044 1", "oswald", 3.4, NVY, "c", wght=400, track=0.4)
    a.text(b0, H - 50, "SELF-HELP / D.I.Y.", "oswald", 5.0, NVY, "l", wght=500, track=0.4)
    a.text(b0, H - 38, "£4.99", "oswald", 9.0, NVY, "l", wght=600)
    a.paste(sticker("50p", 34, "#d8c02e", "REDUCED TO CLEAR"), b0 + 25, H - 47, 34, 21, -11)
    return a.done()


def books4():
    S = Sheet(2048, 2048, BOOKS[4]["px"], "#6b5a43", 0.8, wrap=False)
    px = BOOKS[4]["px"]
    x0, y0, x1, y1 = BOOKS[4]["wrap"]
    w, h = (x1 - x0) / px, (y1 - y0) / px
    a, b = (q * w for q in BOOKS[4]["spine"])
    s = worn(finish_(), w, h, px, 800, gloss=0.40, rub=0.26, corner=1.3, film=0.55, scuff=1.1,
             folds=((w - 2.6, h, w, h - 3.4), (w - 1.4, 0, w, 1.7), (0, h - 1.9, 1.7, h), (0, 5.6, 3.6, 0)), cups=((w - 5.0, h - 4.2, 1.35), (4.4, 11.5, 1.35)))
    X, Y, _, _ = edges(s.h, s.w, px)
    for i, x in enumerate((a - 0.03, a + 0.42, a + 0.8, (a + b) / 2 + 0.25, b - 0.32, b + 0.03, b + 0.75, a - 0.72)):
        crease(s, X, Y, x, 0.0, x + 0.05 * (-1) ** i, h, 830 + 3 * i, 0.020, 0.85, 0.04, "#d8ccb0", (0.26, 0.58) if i < 6 else (0.45, 0.8), 0.014, 0.4)
    into(S, s, x0, y0)
    S.save("floor_books4", 90)


# ---------------------------------------------------------------- two pages

TEXT_L = ["By now you will have stopped. Most readers stop on page 41. If you are reading this you are either doing very well, or you have dropped the book and it has fallen open here.",
          "There are nine reasons why people do not finish things. We shall look at four.",
          "THE THING WAS LARGER THAN IT LOOKED",
          "A shed, for example, is mostly shed. People who have built the floor of one often believe that they have built half of it. They have built the floor. Floors are encouraging and should be treated with suspicion.",
          "SOMETHING ELSE WAS STARTED",
          "It is a mistake to call this laziness. It takes considerable energy to keep eleven things unfinished at the same time. Draw up a list of them. Do not finish the list; that would be the twelfth."]
TEXT_R = ["A PART WAS MISSING",
          "In the author’s experience a part is always missing. It is under the table. It has been under the table for some years, together with whatever else is under the table, and that is the reason why nobody has looked.",
          "Do not go down there. Order another part. It will arrive on the day you find the first one, and you will then have two parts and a new thing to finish.",
          "SOMEBODY HAS LEFT",
          "This is dealt with in Chapter Nine, which the author hopes to write.",
          ]


def leaf(W, H, left):
    a = Art(W, H, BOOKS["page"]["px"] * MM, "#cdbf9d")
    ink, m = "#2a231c", 21
    w = W - 2 * m - 4
    x = m if left else m + 4

    def body(y, rows, h=3.6):
        for t in rows:
            if t.isupper():
                a.text(x, y + 4, t, "oldb", 3.5, ink, "l", track=0.3)
                y += 14
            else:
                y = a.para(x, y, w, t, "old", h, ink, 1.95) + 4.0
        return y
    if left:
        a.text(x, 14, "44", "old", 3.4, ink, "l")
        a.text(x + w, 14, "HOW TO FINISH THINGS", "old", 2.8, ink, "r", track=0.5)
        a.text(x + w / 2, 42, "CHAPTER THREE", "old", 4.6, ink, "c", track=1.6)
        a.text(x + w / 2, 55, "Why You Stopped", "oldb", 9.4, ink, "c")
        a.rect(x + w / 2 - 14, 73, 28, 0.5, ink)
        body(86, TEXT_L)
    else:
        a.text(x, 14, "WHY YOU STOPPED", "old", 2.8, ink, "l", track=0.5)
        a.text(x + w, 14, "45", "old", 3.4, ink, "r")
        y = body(30, TEXT_R)
        y += 5
        a.rect(x, y, w, H - y - 26, None, 0, ink, 0.5)
        a.text(x + 7, y + 7, "EXERCISE 3", "oldb", 4.2, ink, "l", track=0.6)
        q = a.para(x + 7, y + 18, w - 14, "Write down something you have finished. Take your time.", "old", 3.6, ink, 1.9)
        for i in range(5):
            v = q + 9 + 13 * i
            if v < H - 32:
                a.line([(x + 7, v), (x + w - 7, v)], ink, 0.3, a=0.7)
        a.text(x + 12, q + 1.0, "tea", "caveat", 7.5, "#1b2452", "l", ang=2)
    return a.done()


def page():
    b = BOOKS["page"]
    px = b["px"]
    S = Sheet(2048, 2048, px, "#cdbf9d", 0.92, wrap=False)
    p = T.piece("Paper001", 14.0, 2048, 2048, px, wrap=False)
    for n, left, sd in (("left", True, 900), ("right", False, 930)):
        x0, y0, x1, y1 = b[n]
        w, h = (x1 - x0) / px, (y1 - y0) / px
        s = Sheet(x1 - x0, y1 - y0, px, rough=0.92, wrap=False)
        s.c = K.arr(leaf(w / MM, h / MM, left).convert("RGB").resize((s.w, s.h), K.Image.LANCZOS)).copy()
        s.n = p["nor"][y0:y1, x0:x1] * 0.6
        X, Y, d, c = edges(s.h, s.w, px)
        g = X if not left else w - X                      # metres from the gutter
        n1 = s.noise(1.6, sd, 5, 0.65)
        # what the other side of the leaf says shows through a little
        back = K.arr(leaf(w / MM, h / MM, not left).convert("L").resize((s.w, s.h), K.Image.LANCZOS))[:, ::-1]
        s.c *= (1 - 0.10 * (1 - ss(0.3, 0.75, back)))[..., None]
        s.c *= (0.88 + 0.20 * s.noise(4.0, sd + 1, 5))[..., None]
        s.mul(np.exp(-g / 1.1), "#5a4228", 0.75)
        s.mul(np.exp(-d / 0.9) * (0.4 + 0.6 * n1), "#a0763e", 0.60)
        # foxing
        f = T.specks(s.h, s.w, 150, sd + 2, (1.0, 7.0), 3.0, False) * ss(0.4, 0.8, n1)
        s.mul(blur(f, 1.2, False), "#8a5a2c", 0.65)
        z = (s.noise(3.2, sd + 3, 3, 0.5, (2.0, 0.8)) - 0.5) * 0.35
        s.relief(z)
        m = K.stain(np.zeros((s.h, s.w), F), (3.3 if left else 9.6) * px, (17.6 if left else 6.2) * px, 1.35 * px, sd, 0.10, 0.10, 0.35)
        s.mul(m, "#8a5f30", 0.55)
        s.dirt(ss(0.45, 1.0, s.noise(1.3, sd + 4, 6, 0.68)), "#8a7350", 0.45, 0.0, sd + 5, 0.7)
        s.litter(sd + 6, 0.6, 0.8)
        into(S, s, x0, y0)
    S.save("floor_page", 90)


ALL = dict(books1=books1, books2=books2, books3=books3, books4=books4, page=page)

if __name__ == "__main__":
    a = [q for q in sys.argv[1:] if not q.startswith("--")] or list(ALL)
    for q in a:
        ALL[q]()
    lk = [q.split("=", 1)[1] for q in sys.argv if q.startswith("--look=")]
    if lk:
        T.board([(q, T.lit("floor_" + q)) for q in a], lk[0], 2, (1400, 1400))
