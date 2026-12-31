"""The Landlord's letter, both sides of it: the picture for eviction_notice.glb.

  .cache/venv/Scripts/python.exe tools/blender/vehicles/notice_page.py [--out=FOLDER]

1024 x 2048: the letter itself on top (1024 x 1430 for 1.5 x 2.1 m), its back below that, lying on its side with the top to the left.
A bad photocopy of a typed letter, with a red stamp, a coffee ring and two folds on the copy.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stampart as sa  # noqa: E402
from stamp_prints import noise, step  # noqa: E402

W, H, BACK = 1024, 1430, 2048 - 1430 - 8  # the letter, and the height of the strip its back is in
S = 2  # worked out at twice the size
OUT = os.path.join(sa.ROOT, "game", "assets", "characters", "machines")
PAPER = np.array((213, 206, 189.0)) / 255
TONER = np.array((31, 29, 30.0)) / 255

HEAD = ("THE LANDLORD & SONS", "(no sons)", "LETTINGS     EVICTIONS     ABDUCTIONS")
TO = ("To:   The Occupier", "      Somewhere On The Table", "      (we can see you)")
REF = ("Ref:   51\u00bd / B", "Date:  today", "Copy:  9 of 5")
STAMP = "FINAL NOTICE"
BODY = (
    "Dear Occupier,",
    "",
    "It has come to our attention that you are still alive on",
    "our premises. This was never agreed. The rent has been due",
    "since March. You are asked to leave the table. If you are",
    "unable to leave the table, the table will leave you.",
)
CLAUSES = (
    "Gravity is lent, not given.",
    "Quiet hours are from midnight to midnight.",
    "Breathing counts as use of the facilities.",
    "The floor is not included.",
    "Viewings are by abduction only.",
    "Your deposit has been enjoyed.",
    "Appeals may be shouted upwards.",
    "Keep this letter for your records. It will explode.",
)
CLOSE = "Yours, for the time being,"
UNDER = ("The Landlord", "(dictated, not read)")
FOOT = "Printed on 100% recycled tenants."
REAR = ("This side has been left blank.", "You will be charged for it.")

SIGN = [  # one stroke of the pen after the other: x to the right, y up, small letters 0.3 high
    [(0.02, 0.86), (0.16, 1.02), (0.31, 1.10), (0.33, 0.96), (0.20, 0.72), (0.11, 0.36), (0.02, 0.06), (-0.14, -0.03), (-0.21, 0.06), (-0.10, 0.12),
     (0.12, 0.02), (0.36, -0.04), (0.50, 0.08), (0.62, 0.27), (0.50, 0.24), (0.47, 0.06), (0.58, 0.04), (0.67, 0.24), (0.66, 0.05), (0.73, 0.06),
     (0.79, 0.25), (0.80, 0.03), (0.90, 0.25), (0.93, 0.04), (1.03, 0.08), (1.16, 0.25), (1.04, 0.22), (1.03, 0.04), (1.15, 0.10), (1.24, 0.60),
     (1.29, 0.97), (1.22, 0.62), (1.21, 0.06), (1.32, 0.10), (1.44, 0.62), (1.47, 0.99), (1.39, 0.92), (1.36, 0.34), (1.41, 0.02), (1.52, 0.12),
     (1.61, 0.25), (1.52, 0.18), (1.54, 0.02), (1.66, 0.08), (1.64, 0.24), (1.75, 0.22), (1.82, 0.24), (1.80, 0.04), (1.90, 0.08), (2.03, 0.25),
     (1.91, 0.20), (1.92, 0.03), (2.04, 0.12), (2.15, 0.70), (2.21, 1.12), (2.13, 0.72), (2.12, 0.06), (2.30, 0.00), (2.62, 0.18), (2.78, 0.30)],
    [(2.52, -0.10), (1.70, -0.20), (0.62, -0.30), (-0.16, -0.34), (0.10, -0.24), (1.20, -0.27), (2.30, -0.33), (2.92, -0.30)],
]


def font(name, px):
    f = {"serif": ("playfairdisplaysc", "PlayfairDisplaySC-Black.ttf"), "old": ("oldstandardtt", "OldStandard-Regular.ttf"), "oldb": ("oldstandardtt", "OldStandard-Bold.ttf"),
         "type": ("courierprime", "CourierPrime-Regular.ttf"), "typeb": ("courierprime", "CourierPrime-Bold.ttf")}[name]
    return ImageFont.truetype(os.path.join(sa.FONTS, *f), round(px * S))


def write(d, x, y, s, f, anchor="ls", rnd=None, spread=0.0, fill=255):
    """A line of text, letter by letter if it is typed: a typewriter never puts two of them at quite the same height."""
    if rnd is None:
        d.text((x * S, y * S), s, font=f, fill=fill, anchor=anchor)
        return
    for c in s:
        d.text((x * S + rnd.normal(0, 0.35) * S, y * S + rnd.normal(0, spread) * S), c, font=f, fill=fill, anchor=anchor)
        x += f.getlength(c) / S


def curve(p, n=26):
    """A smooth line through the points."""
    p = np.asarray(p, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out)


def signature(d, x, y, size, thick):
    for stroke in SIGN:
        q = curve(stroke)
        q[:, 0] += q[:, 1] * 0.26  # leaning
        q = np.column_stack([x + q[:, 0] * size, y - q[:, 1] * size])
        v = np.gradient(q, axis=0)
        sp = np.hypot(*v.T)
        r = thick * (0.55 + 0.75 * np.clip(v[:, 1] / np.maximum(sp, 1e-6), 0, 1)) * np.clip(1.5 - sp / 9.0, 0.45, 1.2)  # pressing on the way down
        r = nd.gaussian_filter1d(r, 5)
        r[:12] *= np.linspace(0.4, 1, 12)
        r[-20:] *= np.linspace(1, 0.15, 20)
        for (a, b), w in zip(q, r):
            d.ellipse(((a - w) * S, (b - w) * S, (a + w) * S, (b + w) * S), fill=255)


def emblem(d, cx, cy, k):
    """A terrace of houses on a saucer that has taken an interest in a small car."""
    at = lambda *p: [((cx + a * k) * S, (cy - b * k) * S) for a, b in p]
    w = lambda q: max(1, round(q * k * S))
    line = lambda p, q=1.7: d.line(at(*p), fill=255, width=w(q), joint="curve")
    el = lambda a, b, rx, ry, **kw: d.ellipse(at((a - rx, b + ry), (a + rx, b - ry)), **kw)
    d.chord(at((-34, 14), (34, -20)), 0, 180, fill=255)  # belly
    el(0, 0, 60, 11.5, fill=0)
    el(0, 0, 60, 11.5, outline=255, width=w(2.6))
    d.arc(at((-60, 6), (60, -18)), 8, 172, fill=255, width=w(1.6))
    for a in (-46, -31, 31, 46):
        el(a, -5.0 + abs(a) * 0.035, 2.4, 1.7, fill=255)
    for a, b, top, wide in ((-26, 5, 30, 17), (-9, 4, 38, 17), (9, 4, 34, 18), (27, 5, 27, 17)):
        p = [(a - wide / 2, b), (a - wide / 2, top), (a, top + 9), (a + wide / 2, top), (a + wide / 2, b)]
        d.polygon(at(*p), fill=0)
        line(p + [p[0]], 2.0)
        line([(a - wide / 2 - 2, top - 1), (a, top + 9), (a + wide / 2 + 2, top - 1)], 3.0)
        for i, y in enumerate(np.arange(b + 5, top - 5, 8.5)):
            for s in (-1, 1):
                if (i + s + int(a)) % 5:
                    d.rectangle(at((a + s * 4 - 2.1, y + 4.8), (a + s * 4 + 2.1, y)), fill=255)
    d.rectangle(at((-5, 55), (-1, 42)), fill=255)
    line(curve([(-3, 57), (0, 62), (-5, 67), (1, 73), (6, 74)], 8).tolist(), 1.8)
    for a, b in ((-15, -26), (15, 26)):  # the beam
        for q in np.arange(0, 1, 0.16):
            line([(a + (b - a) * t, -22 - 44 * t) for t in (q, q + 0.10)], 1.6)
    c = lambda p: [(x * math.cos(0.32) - y * math.sin(0.32) + 1, x * math.sin(0.32) + y * math.cos(0.32) - 47) for x, y in p]
    d.polygon(at(*c([(-13, -2), (-13, 2.5), (-7, 3.5), (-3, 8), (5, 8), (8, 3.5), (13, 2), (13, -2)])), fill=255)
    for a in (-7.5, 7.5):
        (x, y), = c([(a, -2.5)])
        el(x, y, 4.0, 4.0, fill=0)
        el(x, y, 3.1, 3.1, fill=255)


def original(rnd):
    """What lay on the glass: ink on white, 0 to 1."""
    im = Image.new("L", (W * S, H * S))
    d = ImageDraw.Draw(im)
    emblem(d, 156, 132, 1.18)
    px = 60
    while font("serif", px + 1).getlength(HEAD[0]) < 690 * S:
        px += 1
    write(d, 250, 118, HEAD[0], font("serif", px))
    write(d, 595, 158, HEAD[1], font("old", 33), "ms")
    f = font("oldb", 19)
    x = 595 - (f.getlength(HEAD[2]) / S + 1.6 * (len(HEAD[2]) - 1)) / 2
    for c in HEAD[2]:
        write(d, x, 199, c, f)
        x += f.getlength(c) / S + 1.6
    for y, t in ((222, 4.0), (229, 1.3)):
        d.rectangle((84 * S, y * S, 942 * S, (y + t) * S), fill=255)
    t = font("type", 23)
    for i, s in enumerate(TO):
        write(d, 92, 272 + i * 29, s, t, rnd=rnd, spread=0.35)
    for i, s in enumerate(REF):
        write(d, 690, 272 + i * 29, s, t, rnd=rnd, spread=0.35)
    y = 640
    for s in BODY:
        write(d, 92, y, s, font("type", 24.5), rnd=rnd, spread=0.4)
        y += 31 if s else 14
    y += 16
    t, b = font("type", 21), font("typeb", 21)
    for i, s in enumerate(CLAUSES):
        write(d, 92, y, "Clause %d:" % (i + 1), b, rnd=rnd, spread=0.3)
        write(d, 232, y, s, t, rnd=rnd, spread=0.3)
        y += 28.5
    y += 27
    write(d, 92, y, CLOSE, font("type", 24.5), rnd=rnd, spread=0.4)
    signature(d, 158, y + 98, 84, 2.05)
    write(d, 92, y + 152, UNDER[0], font("type", 24.5), rnd=rnd, spread=0.4)
    write(d, 92 + font("type", 24.5).getlength(UNDER[0]) / S + 18, y + 152, UNDER[1], font("type", 21), rnd=rnd, spread=0.3)
    write(d, W / 2 + 6, 1394, FOOT, font("oldb", 22), "ms")
    return np.asarray(im, float) / 255


def fingers(shape):
    """Somebody has held the letter down on the glass: three fingers, with pads. How dark they come out, and where."""
    Y, X = np.mgrid[0:shape[0], 0:shape[1]] / S
    dark, over = np.zeros(shape), np.zeros(shape)
    for base, tip, bend in (((1056, 1150), (806, 1108), -13), ((1056, 1229), (752, 1214), 7), ((1056, 1306), (826, 1322), 15)):
        a, b = np.array(base, float), np.array(tip, float)
        t = np.linspace(0, 1, 60)[:, None]
        side = np.array((-(b - a)[1], (b - a)[0])) / np.hypot(*(b - a))
        p = a + (b - a) * t + side * bend * np.sin(math.pi * t)
        r = (24.0 + 2.6 * np.cos(t[:, 0] * 9.5 + 0.6)) * (1 - 0.20 * t[:, 0])
        r = np.maximum(r, 33 * np.sqrt(np.clip(1 - ((1 - t[:, 0]) / 0.125) ** 2, 0, 1)))
        box = (X > tip[0] - 60) & (np.abs(Y - (base[1] + tip[1]) / 2) < 90)
        q = np.full(shape, 9.0)
        far = np.full(shape, 1e9)
        pts = np.column_stack([X[box], Y[box]])
        e = np.hypot(pts[:, None, 0] - p[None, :, 0], pts[:, None, 1] - p[None, :, 1])
        q[box] = (e / r[None]).min(1)
        far[box] = (e - r[None]).min(1)
        pad = np.hypot(X - tip[0], Y - tip[1])
        f = 0.50 + 0.42 * np.clip(q, 0, 1) ** 4 - 0.12 * np.exp(-(pad / 24) ** 4) + 0.12 * np.sin(pad * 0.92) * (pad < 27)
        for k in (0.30, 0.58):  # joints
            c = a + (b - a) * k + side * bend * math.sin(math.pi * k)
            u = (X - c[0]) * (b - a)[0] / np.hypot(*(b - a)) + (Y - c[1]) * (b - a)[1] / np.hypot(*(b - a))
            for o in (-6.0, 0.0, 5.0):
                f = f + 0.26 * np.exp(-((u - o + (2.5 + o * 0.5) * np.clip(q, 0, 1) ** 2) / 1.7) ** 2)
        shade = 0.62 * np.exp(-np.clip(far, 0, None) / 6.0)
        inside = q < 1
        dark = np.where(inside, f, np.maximum(dark, shade * (over < 0.5)))
        over = np.maximum(over, inside)
    return dark, nd.gaussian_filter(over, 1.0)


def copied(ink, rnd):
    """Photocopied badly: crooked, on a machine that nobody cleans. How much toner is where."""
    sh = ink.shape
    dark, over = fingers(sh)
    # crooked on the glass, and the lid was open
    page = nd.rotate(np.ones((sh[0] - 14 * S, sh[1] - 12 * S)), 0)
    m = np.zeros(sh)
    m[4 * S:4 * S + page.shape[0], 3 * S:3 * S + page.shape[1]] = page
    turn = lambda a, order=1, fill=0.0: nd.rotate(a, 0.95, reshape=False, order=order, mode="constant", cval=fill)
    ink, m = turn(ink), turn(m)
    Y, X = np.mgrid[0:sh[0], 0:sh[1]]
    x, y = X / sh[1], Y / sh[0]
    wob = (nd.gaussian_filter1d(rnd.normal(0, 1, sh[0]), 60) * 9.0)[:, None]  # the belt slips
    ink = nd.map_coordinates(ink, [Y, X + wob], order=1, mode="nearest")
    fine, mid, big = noise(rnd, sh, 3, 2, 0.8), noise(rnd, sh, 16, 4, 0.6), noise(rnd, sh, 420, 3)
    gain = 1.02 - 0.22 * step(0.45, 0.95, big) - 0.20 * np.exp(-((x - 0.60 - 0.02 * np.sin(y * 9)) / 0.045) ** 2) * step(0.2, 0.7, noise(rnd, sh, 200, 2))
    soft = nd.gaussian_filter(ink, 1.35)
    lines = step(0.34, 0.60, soft * gain + (fine - 0.5) * 0.34 + (mid - 0.5) * 0.30)
    # big dark places come out weak in the middle and strong at the edge
    lid = 1 - m
    edge = np.exp(-nd.distance_transform_edt(lid > 0.5) / (5.0 * S))
    lid = nd.gaussian_filter(lid, 1.2) * (0.62 + 0.38 * edge)
    tone = np.maximum(lid, dark * m)
    dots = step(-0.16, 0.16, tone - 0.5 + (0.75 * fine + 0.25 * mid - 0.5) * 0.95)
    t = np.where(over > 0.5, dots, np.maximum(lines, dots * (tone > 0.10)))
    # the holes the first copy had, and its staple
    d = Image.new("L", (sh[1], sh[0]))
    q = ImageDraw.Draw(d)
    for hy in (531, 902):
        q.ellipse(((35 - 13) * S, (hy - 13) * S, (35 + 13) * S, (hy + 13) * S), fill=255)
    q.line([(38 * S, 63 * S), (74 * S, 50 * S)], fill=255, width=round(3.4 * S))
    q.line([(36 * S, 66 * S), (38 * S, 60 * S)], fill=255, width=round(5 * S))
    q.line([(73 * S, 53 * S), (75 * S, 47 * S)], fill=255, width=round(5 * S))
    holes = nd.gaussian_filter(np.asarray(d, float) / 255, 1.2)
    t = np.maximum(t, step(0.35, 0.6, holes * (0.72 + 0.3 * mid) + (fine - 0.5) * 0.3))
    # scratches on the drum: all the way down the page
    for sx, w, k in ((0.187, 0.9, 0.62), (0.713, 1.5, 0.50), (0.728, 0.7, 0.72), (0.934, 1.1, 0.42)):
        c = sx * sh[1] + nd.gaussian_filter1d(rnd.normal(0, 1, sh[0]), 90)[:, None] * 16
        gaps = nd.gaussian_filter1d(rnd.random(sh[0]), 26)[:, None]
        gaps = (gaps - gaps.min()) / (gaps.max() - gaps.min())
        t = np.maximum(t, k * np.exp(-((X - c) / (w * S)) ** 2) * step(0.30, 0.55, gaps) * (0.45 + 0.55 * fine))
    # dirt on the glass, most of it near the edges
    n = 2600
    px, py = rnd.random(n), rnd.random(n)
    keep = rnd.random(n) < 0.22 + 0.78 * np.maximum(np.abs(px - 0.5), np.abs(py - 0.5)) ** 3 * 8
    d = Image.new("L", (sh[1], sh[0]))
    q = ImageDraw.Draw(d)
    for a, b in zip(px[keep], py[keep]):
        r = min(0.45 + rnd.exponential(0.42), 3.0) * S
        q.ellipse((a * sh[1] - r, b * sh[0] - r * rnd.uniform(0.5, 1), a * sh[1] + r, b * sh[0] + r), fill=int(rnd.integers(110, 255)))
    t = np.maximum(t, nd.gaussian_filter(np.asarray(d, float) / 255, 0.7) * 0.9)
    haze = 0.10 * step(0.35, 0.95, big) + 0.05
    return np.clip(np.maximum(t, haze * step(0.52, 0.8, fine)), 0, 1)


def stamped(rnd, sh, cx, cy, wide, angle):
    """FINAL NOTICE in red, by hand, over all of it."""
    w, h = round(wide * S), round(wide * S * 0.262)
    im = Image.new("L", (w, h))
    d = ImageDraw.Draw(im)
    t = round(h * 0.052)
    d.rounded_rectangle((0, 0, w - 1, h - 1), h * 0.10, fill=255)
    d.rounded_rectangle((t, t, w - 1 - t, h - 1 - t), h * 0.06, fill=0)
    f = ImageFont.truetype(sa.FONT, 1000)
    b = f.getbbox(STAMP, anchor="ls")
    g = Image.new("L", (b[2] - b[0], b[3] - b[1]))
    ImageDraw.Draw(g).text((-b[0], -b[1]), STAMP, font=f, fill=255, anchor="ls")
    g = g.resize((round(w * 0.925), round(h * 0.715)), Image.LANCZOS)
    im.paste(255, ((w - g.width) // 2, (h - g.height) // 2), g)
    im = im.rotate(angle, Image.BICUBIC, expand=True)
    m = np.zeros(sh)
    a = np.asarray(im, float) / 255
    x0, y0 = round(cx * S - a.shape[1] / 2), round(cy * S - a.shape[0] / 2)
    m[y0:y0 + a.shape[0], x0:x0 + a.shape[1]] = a
    d = nd.distance_transform_edt(m > 0.5) - nd.distance_transform_edt(m <= 0.5)
    d = nd.gaussian_filter(d, 1.2) + (noise(rnd, sh, 18, 3) - 0.5) * 4.0
    ink = step(-1.2, 1.2, d + 0.6)
    X = np.arange(sh[1])[None] / sh[1]
    press = 0.66 + 0.26 * (X - 0.5) + (noise(rnd, sh, 260, 3) - 0.5) * 0.5
    grain = 0.6 * noise(rnd, sh, 5, 3, 0.8) + 0.4 * noise(rnd, sh, 40, 4, 0.6)
    have = step(-0.10, 0.12, press + 0.10 - grain * 0.95)
    rim = np.exp(-(np.clip(d, -2, None) / 3.0) ** 2)
    have = np.maximum(have, 0.85 * rim * step(0.35, 0.6, press + 0.2 * grain))
    out = ink * have * np.maximum(0.86 + 0.30 * (press - 0.5), rim)
    ghost = nd.shift(ink, (5.0, -7.0), order=1) * step(0.45, 0.80, noise(rnd, sh, 150, 3)) * 0.30  # it slipped
    return np.clip(np.maximum(out, ghost), 0, 1)


def coffee(rnd, sh, cx, cy, r):
    """The bottom of a cup, put down twice."""
    Y, X = np.mgrid[0:sh[0], 0:sh[1]] / S
    out = np.zeros(sh)
    n1, n2 = noise(rnd, sh, 60, 4), noise(rnd, sh, 9, 3)
    for dx, dy, k, turn, gap in ((0, 0, 1.0, 0.4, 0.9), (13, -21, 0.55, 3.4, 2.2)):
        x, y = X - cx - dx, Y - cy - dy
        e = np.hypot(x * 1.015, y) + (n1 - 0.5) * 5.0
        a = np.arctan2(y, x)
        arc = step(math.cos(math.pi - gap / 2) - 0.12, math.cos(math.pi - gap / 2) + 0.18, np.cos(a - turn))
        band = step(r - 9.0, r - 6.0, e) * step(r + 1.6, r - 0.4, e)
        line = np.exp(-((e - r + 0.6) / 1.3) ** 2) + 0.55 * np.exp(-((e - r + 8.2) / 1.1) ** 2)
        wash = 0.09 * step(r + 1, r - 6, e) * step(0.35, 0.75, n1)
        out = np.maximum(out, k * arc * (0.42 * band * (0.45 + 0.9 * n1) + 0.62 * line * (0.35 + 0.9 * n2)) + k * wash)
    for a, far, q in ((0.9, 24, 5.0), (1.08, 40, 2.6), (4.4, 18, 3.4), (2.2, 33, 1.8), (1.3, 58, 1.7)):  # drops
        x, y = cx + math.cos(a) * (r + far), cy + math.sin(a) * (r + far)
        e = np.hypot(X - x, Y - y) + (n2 - 0.5) * 1.6
        out = np.maximum(out, 0.30 * step(q, q - 1.2, e) + 0.45 * np.exp(-((e - q + 0.6) / 0.8) ** 2))
    return np.clip(out, 0, 1)


def sheet(rnd, sh):
    """The paper itself: colour and folds. Two numbers for every pixel: how bright, and how much of the toner has cracked off."""
    x, y = np.meshgrid(np.arange(sh[1]) / sh[1], np.arange(sh[0]) / sh[0])
    v = 1.0 + (noise(rnd, sh, 5, 3, 0.8) - 0.5) * 0.045 + (noise(rnd, sh, 230, 4) - 0.5) * 0.12
    crack = np.zeros(sh)
    for f, k in ((1 / 3, 1.0), (2 / 3, -1.0)):
        d = (y - f) * sh[0] / S + nd.gaussian_filter1d(rnd.normal(0, 1, sh[1]), 160)[None] * 10
        v *= 1 - k * 0.055 * np.sign(d) * np.exp(-np.abs(d) / 26)
        v += 0.10 * np.exp(-((d + k * 1.2) / 1.0) ** 2) - 0.13 * np.exp(-((d - k * 1.0) / 1.3) ** 2)
        crack = np.maximum(crack, np.exp(-(d / 2.0) ** 2) * step(0.35, 0.6, noise(rnd, sh, 7, 2)))
    for ax, ay, nx, ny, k in ((0.925, 0.0, 0.72, -0.69, 1.0), (0.0, 0.955, -0.78, 0.63, 0.7)):  # corners that have been bent over
        d = ((x - ax) * sh[1] * nx + (y - ay) * sh[0] * ny) / S
        v *= 1 - 0.07 * k * np.sign(d) * np.exp(-np.abs(d) / 16)
        v -= 0.10 * k * np.exp(-(d / 1.2) ** 2)
        crack = np.maximum(crack, 0.8 * np.exp(-(d / 1.4) ** 2))
    b = np.minimum.reduce([x * sh[1], (1 - x) * sh[1], y * sh[0], (1 - y) * sh[0]]) / S
    dirt = np.exp(-b / 7.0) * (0.35 + 0.65 * noise(rnd, sh, 40, 4)) + 0.42 * step(0.62, 0.95, noise(rnd, sh, 300, 4)) * noise(rnd, sh, 18, 4)
    return v, dirt, crack


def colours(v, dirt, crack, toner, red, brown):
    c = PAPER * v[..., None]
    c = c * (1 - 0.34 * dirt[..., None] * (1 - np.array((0.55, 0.45, 0.30))))
    c = c * (1 - brown[..., None] * (1 - np.array((0.50, 0.30, 0.13))))
    k = np.clip(toner * (1 - 0.85 * crack), 0, 1)[..., None]
    c = c * (1 - k) + TONER * k * (0.9 + 0.2 * v[..., None])
    r = (red * (1 - 0.6 * crack))[..., None]
    deep = np.array((0.80, 0.060, 0.045)) * (1 - 0.30 * step(0.7, 1.0, red)[..., None])
    return c * (1 - r) + np.minimum(c, 1) * deep * r


def smaller(a, w, h):
    return a.reshape(h, a.shape[0] // h, w, a.shape[1] // w, 3).mean((1, 3))


def main():
    out = next((a[6:] for a in sys.argv if a.startswith("--out=")), OUT)
    rnd = np.random.default_rng(51)
    sh = (H * S, W * S)
    toner = copied(original(rnd), rnd)
    red = stamped(rnd, sh, 512, 470, 842, 3.2)
    brown = coffee(rnd, sh, 838, 356, 92)
    front = colours(*sheet(rnd, sh), toner, red, brown)
    # the back: what shows through, and a remark
    im = Image.new("L", (W * S, H * S))
    d = ImageDraw.Draw(im)
    for i, s in enumerate(REAR):
        write(d, W / 2, H * 0.47 + i * 34, s, font("type", 25), "ms")
    n = noise(rnd, sh, 3, 2, 0.8)
    t = step(0.34, 0.60, nd.gaussian_filter(np.asarray(im, float) / 255, 1.3) * 0.95 + (n - 0.5) * 0.4 + (noise(rnd, sh, 16, 3) - 0.5) * 0.25)
    t = np.maximum(t, 0.7 * (n > 0.985) * step(0.4, 0.8, noise(rnd, sh, 120, 2)))
    v, dirt, crack = sheet(np.random.default_rng(52), sh)
    through = nd.gaussian_filter(toner[:, ::-1], 2.2) * 0.13 + nd.gaussian_filter(red[:, ::-1], 2.6) * 0.10
    rear = colours(v * (1 - through), dirt, crack, t, 0.10 * nd.gaussian_filter(red[:, ::-1], 2.6), 0.45 * nd.gaussian_filter(brown[:, ::-1], 2.0))
    a = np.empty((2048, W, 3))
    a[:] = PAPER * 0.93
    a[:H] = smaller(front, W, H)
    q = Image.fromarray((np.clip(rear, 0, 1) * 255).round().astype(np.uint8)).rotate(90, expand=True).resize((W, BACK), Image.LANCZOS)  # its top to the left
    a[2048 - BACK:] = np.asarray(q, float) / 255
    path = os.path.join(out, "eviction_notice.jpg")
    Image.fromarray((np.clip(a, 0, 1) * 255).round().astype(np.uint8)).save(path, quality=90, subsampling=0, optimize=True)
    print(path, a.shape, os.path.getsize(path) // 1024, "KB")


if __name__ == "__main__":
    main()
