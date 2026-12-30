"""Prints the hundred from the Bank of Dale and wears it out. Called by banknote.py with the folder that holds sheet.npz.

Without sheet.npz it only writes the clean artwork (print_front.png, print_back.png).
Otherwise: banknote_diff.jpg, _nor.jpg (OpenGL), _arm.jpg (openness, roughness, metal) and _emit.jpg.
Front in the upper half of the texture, back in the lower half.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
from scipy.interpolate import LinearNDInterpolator

SIZE, SS = 1024, 4
MW, MH = 170.0, 72.0                    # the note in millimetres
PX = SIZE / MW
W, H = SIZE, int(round(MH * PX))
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".cache", "dl", "fonts")
HOLT, OLD, OLDI = "holtwoodonesc/HoltwoodOneSC-Regular.ttf", "oldstandardtt/OldStandard-Bold.ttf", "oldstandardtt/OldStandard-Regular.ttf"
COUR, SIGN, PEN, BARL, STEN = "courierprime/CourierPrime-Bold.ttf", "kaushanscript/KaushanScript-Regular.ttf", "gochihand/GochiHand-Regular.ttf", "barlowcondensed/BarlowCondensed-Bold.ttf", "anton/Anton-Regular.ttf"

PAPER = np.array((0.845, 0.865, 0.700))
DARK, MID, PALE = np.array((0.045, 0.165, 0.095)), np.array((0.235, 0.470, 0.255)), np.array((0.480, 0.660, 0.400))
AMBER, RED, BLUE = np.array((0.800, 0.560, 0.150)), np.array((0.640, 0.085, 0.060)), np.array((0.085, 0.130, 0.380))


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def smooth(shape, sigma, seed):
    """Soft noise, 0..1."""
    a = nd.gaussian_filter(np.random.RandomState(seed).rand(*shape), sigma, mode="wrap")
    return (a - a.min()) / (a.max() - a.min())


class Plate:
    """One printing plate: a mask in millimetres, y down."""

    def __init__(self):
        self.im = Image.new("L", (W * SS, H * SS), 0)
        self.d = ImageDraw.Draw(self.im)
        self.s = PX * SS

    def p(self, pts):
        return [(float(x) * self.s, float(y) * self.s) for x, y in pts]

    def line(self, pts, w, v=255, closed=False):
        q = self.p(pts)
        if closed:
            q.append(q[0])
        self.d.line(q, v, max(1, int(round(w * self.s))), joint="curve")

    def poly(self, pts, v=255):
        self.d.polygon(self.p(pts), v)

    def oval(self, x, y, rx, ry, v=255, w=None):
        b = [(x - rx) * self.s, (y - ry) * self.s, (x + rx) * self.s, (y + ry) * self.s]
        if w:
            self.d.ellipse(b, None, v, max(1, int(round(w * self.s))))
        else:
            self.d.ellipse(b, v)

    def rect(self, x0, y0, x1, y1, v=255, r=0.0):
        self.d.rounded_rectangle([x0 * self.s, y0 * self.s, x1 * self.s, y1 * self.s], r * self.s, v)

    def text(self, s, name, x, y, w=None, h=None, v=255, deg=0.0, stroke=0.0, track=0.0):
        """Centred at x, y and fitted to a width and/or height (the smaller one wins)."""
        f = ImageFont.truetype(os.path.join(FONTS, *name.split("/")), 300)
        ink = int(stroke * 300)
        if track:
            xs, cur = [], 0.0
            for c in s:
                xs.append(cur)
                cur += f.getlength(c) + track * 300
            l, t, r, b = 0, f.getbbox(s)[1], cur - track * 300, f.getbbox(s)[3]
        else:
            l, t, r, b = f.getbbox(s, stroke_width=ink)
        im = Image.new("L", (int(r - l) + 12, int(b - t) + 12), 0)
        d = ImageDraw.Draw(im)
        if track:
            for c, q in zip(s, xs):
                d.text((6 + q, 6 - t), c, 255, font=f)
        else:
            d.text((6 - l, 6 - t), s, 255, font=f, stroke_width=ink)
        k = min([q for q in ((w / (r - l)) if w else None, (h / (b - t)) if h else None) if q]) * self.s
        im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
        if deg:
            im = im.rotate(deg, Image.BICUBIC, expand=True)
        self.im.paste(v, (int(x * self.s - im.width / 2), int(y * self.s - im.height / 2)), im)

    def raw(self, m):
        """Add a mask given at the fine size (floats)."""
        a = np.maximum(np.asarray(self.im, np.float32), np.clip(m, 0, 1) * 255)
        self.im = Image.fromarray(a.astype(np.uint8))
        self.d = ImageDraw.Draw(self.im)

    def done(self):
        return np.asarray(self.im.resize((W, H), Image.LANCZOS), np.float32) / 255


def waves(gap=0.95, a=2.1, b=0.75, seed=0.0, w=0.20):
    p = Plate()
    x = np.linspace(-1, MW + 1, 420)
    for k in range(-6, int(MH / gap) + 7):
        p.line(np.c_[x, k * gap + a * np.sin(2 * math.pi * x / 47 + k * 0.085 + seed) + b * np.sin(2 * math.pi * x / 17.3 - k * 0.19 + seed * 2)], w)
    return p


def rosette(p, x, y, r, n=14, m=16, a=0.30, w=0.17, r0=0.30, v=255):
    t = np.linspace(0, 2 * math.pi, 900)
    for i in range(m):
        q = r * (1 - a / 2 + a / 2 * np.sin(n * t + 2 * math.pi * i / m))
        p.line(np.c_[x + q * np.cos(t), y + q * np.sin(t)], w, v)
    for i in range(m):
        q = r * r0 * (1 + 0.42 * np.sin(n // 2 * t + 2 * math.pi * i / m))
        p.line(np.c_[x + q * np.cos(t), y + q * np.sin(t)], w, v)


def frame(p):
    """Dark band with lace knocked out of it."""
    p.rect(2.6, 2.6, MW - 2.6, MH - 2.6)
    p.rect(8.6, 8.6, MW - 8.6, MH - 8.6, 0)
    for o, w in ((3.3, 0.28), (7.9, 0.28)):
        p.line([(o, o), (MW - o, o), (MW - o, MH - o), (o, MH - o)], w, 0, True)
    c = 5.6
    for x in np.arange(c, MW - c + 0.1, 1.30):
        for y in (c, MH - c):
            p.oval(x, y, 1.75, 1.75, 0, 0.20)
    for y in np.arange(c, MH - c + 0.1, 1.30):
        for x in (c, MW - c):
            p.oval(x, y, 1.75, 1.75, 0, 0.20)
    p.line([(9.3, 9.3), (MW - 9.3, 9.3), (MW - 9.3, MH - 9.3), (9.3, MH - 9.3)], 0.25, 255, True)


def corners(p, q, big=(23.0, 13.0)):
    """Shields with the number. p gets the dark ink, q is cut out of it."""
    w, h = big
    for sx in (0, 1):
        for sy in (0, 1):
            x, y = (w / 2 + 3.2, h / 2 + 3.2)
            x, y = (MW - x if sx else x), (MH - y if sy else y)
            p.rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, 255, 3.0)
            q.rect(x - w / 2 + 0.7, y - h / 2 + 0.7, x + w / 2 - 0.7, y + h / 2 - 0.7, 255, 2.4)
            q.rect(x - w / 2 + 1.05, y - h / 2 + 1.05, x + w / 2 - 1.05, y + h / 2 - 1.05, 0, 2.1)
            q.text("100", HOLT, x, y, w=w - 5.0, h=h - 5.2)


def engrave(dark, gap, bulge=None):
    """Turn shades (0 white .. 1 black, at the fine size) into lines of varying weight."""
    h, w = dark.shape
    y = np.arange(h)[:, None] / (PX * SS) + (bulge if bulge is not None else 0)
    v = np.abs(((y / gap) % 1.0) - 0.5) * 2          # 0 in the middle of a line
    return ss(0.10, -0.10, v - dark)


def shade(draw, blur=0.0):
    """Run a drawing on a fresh plate and return it as floats at the fine size."""
    p = Plate()
    draw(p)
    a = np.asarray(p.im, np.float32) / 255
    return nd.gaussian_filter(a, blur * PX * SS) if blur else a


def portrait(cx, cy, rx, ry):
    """The first and last president: a flat cell in a powdered wig. Returns the line engraving and the clean outlines."""
    yy, xx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32) / (PX * SS)
    inside = shade(lambda p: p.oval(cx, cy, rx, ry))
    r = np.hypot((xx - cx) / rx, (yy - cy) / ry)
    d = 0.50 + 0.22 * ss(0.3, 1.0, r) - 0.24 * np.exp(-((xx - cx - 7) ** 2 + (yy - cy + 7) ** 2) / 60)

    def put(d, mask, val):
        return d * (1 - mask) + val * mask

    hx, hw, top, bot = cx, 7.4, cy - 12.4, cy + 9.6
    # coat, collar, neckcloth
    coat = shade(lambda p: p.poly([(cx - 17.5, cy + 24), (cx - 16.5, cy + 15.5), (cx - 9, cy + 11.2), (cx - 4, cy + 9), (cx + 4, cy + 9), (cx + 9, cy + 11.2), (cx + 16.5, cy + 15.5), (cx + 17.5, cy + 24)]), 0.12)
    d = put(d, coat, 0.90 - 0.22 * ss(cx - 2, cx - 14, xx) * ss(cy + 24, cy + 12, yy))
    lap = shade(lambda p: [p.poly([(cx + s * 4.5, cy + 10), (cx + s * 11.5, cy + 12.4), (cx + s * 7.5, cy + 17.0), (cx + s * 9.6, cy + 17.8), (cx + s * 3.2, cy + 24)]) for s in (-1, 1)], 0.05)
    d = put(d, lap, 0.66)
    cloth = shade(lambda p: [p.oval(cx + dx, cy + dy, a, b) for dx, dy, a, b in ((0, 11.4, 5.0, 2.6), (-1.1, 14.4, 3.0, 2.5), (1.3, 16.4, 2.8, 2.4), (-0.6, 18.8, 2.5, 2.4), (0.5, 21.2, 2.2, 2.2))], 0.06)
    folds = 0.5 + 0.5 * np.sin((xx - cx) * 2.6 + 0.9 * np.sin(yy * 1.2))
    d = put(d, cloth, 0.06 + 0.34 * folds ** 3)
    # wig behind the head
    wig = shade(lambda p: [p.oval(cx, cy - 6.4, 10.8, 7.2)] + [p.oval(cx + s * 10.0, cy - 3.6 + 4.7 * i, 4.3 - 0.25 * i, 2.75) for s in (-1, 1) for i in range(4)], 0.05)
    strands = 0.5 + 0.5 * np.sin(np.arctan2(yy - cy + 2, xx - cx) * 34 + 2.2 * np.sin(r * 9))
    d = put(d, wig, 0.05 + 0.20 * strands ** 2 + 0.12 * ss(0, 10, xx - cx))
    curl = np.zeros_like(d)
    for s in (-1, 1):
        for i in range(4):
            ax, ay, a, b = cx + s * 10.0, cy - 3.6 + 4.7 * i, 4.3 - 0.25 * i, 2.75
            q = np.hypot((xx - ax) / a, (yy - ay) / b)
            curl = np.where(q < 1, 0.62 * ss(0.62, 1.0, q) + 0.50 * ss(0.42, 0.0, q), curl)
            d = np.where(q < 1, 0.05 + curl, d)
    # the cell itself
    head = shade(lambda p: (p.rect(hx - hw, top, hx + hw, bot, 255, 1.5)))
    u = np.clip((xx - hx) / hw, -1, 1)
    face = 0.07 + 0.70 * np.abs(np.clip(u - 0.0, 0, 1)) ** 2.0 + 0.36 * np.clip(-u, 0, 1) ** 3
    d = put(d, head, face)
    band = head * (yy < cy - 5.6)
    d = put(d, band, np.clip(0.72 + 0.25 * np.abs(u) - 0.45 * np.exp(-((u + 0.45) / 0.16) ** 2), 0, 1))
    nub = shade(lambda p: p.rect(hx - 2.8, top - 3.0, hx + 2.8, top + 0.3, 255, 0.7))
    d = put(d, nub, 0.10 + 0.65 * np.clip(u * 2.7, 0, 1) ** 2)
    # curls on the forehead
    for i, dx in enumerate((-7.3, -5.0, 5.0, 7.3)):
        q = np.hypot((xx - hx - dx) / 2.0, (yy - top - 0.2 + 0.05 * dx * dx * 0.3) / 2.1)
        d = np.where(q < 1, 0.05 + 0.55 * ss(0.60, 1.0, q) + 0.45 * ss(0.4, 0.0, q), d)
    # shade below the brow and of the nose
    d = d + head * 0.26 * np.exp(-(((xx - hx) / 5.8) ** 2 + ((yy - cy + 2.7) / 0.9) ** 2) ** 2)
    nose = shade(lambda p: p.poly([(hx + 0.1, cy - 1.6), (hx + 1.8, cy + 3.0), (hx + 0.1, cy + 3.5)]), 0.10)
    d = d + 0.38 * nose
    d = d + head * 0.22 * np.exp(-(((xx - hx) / 2.6) ** 2 + ((yy - cy - 7.0) / 0.6) ** 2))
    bulge = 1.5 * np.sqrt(np.clip(1 - ((xx - hx) / 9.0) ** 2, 0, 1))
    lines = engrave(np.clip(d, 0.02, 0.97), 0.52, bulge) * inside

    o = Plate()
    for s in (-1, 1):       # eyes, crossed out by life
        ex = hx + s * 3.15
        for a in (-1, 1):
            o.line([(ex - 1.45, cy + 0.2 - 1.45 * a), (ex + 1.45, cy + 0.2 + 1.45 * a)], 0.72)
        o.line([(ex - 1.9, cy - 3.1 - 0.35 * s), (ex, cy - 3.55), (ex + 1.9, cy - 3.1 + 0.35 * s)], 0.62)
    o.line([(hx - 3.0, cy + 6.1), (hx - 1.2, cy + 5.55), (hx + 0.4, cy + 5.7), (hx + 3.0, cy + 5.05)], 0.55)
    o.line([(hx - 0.9, cy + 3.3), (hx + 0.2, cy + 3.75), (hx + 1.5, cy + 3.25)], 0.36)
    o.line([(hx - hw, top + 1), (hx - hw, bot - 1)], 0.26)
    o.line([(hx + hw, top + 1), (hx + hw, bot - 1)], 0.34)
    o.line([(hx - hw, cy - 5.6), (hx + hw, cy - 5.6)], 0.22)
    o.line([(hx - 2.8, top), (hx - 2.8, top - 2.7), (hx - 2.2, top - 3.1), (hx + 2.2, top - 3.1), (hx + 2.8, top - 2.7), (hx + 2.8, top)], 0.34)
    o.line([(hx - 5.4, top), (hx + 5.4, top)], 0.34)
    out = np.asarray(o.im, np.float32) / 255 * inside
    pl = Plate()
    pl.rect(hx - 1.75, top + 3.15, hx + 1.75, top + 4.05)
    pl.rect(hx - 0.45, top + 1.85, hx + 0.45, top + 5.35)
    return np.maximum(lines, out), np.asarray(pl.im, np.float32) / 255, inside


def cell_icon(p, q, x, y, w, h):
    """Small upright cell for the pyramid: p dark, q cut out."""
    p.rect(x - w * 0.18, y - h * 0.08, x + w * 0.18, y + h * 0.05, 255, 0.2)
    p.rect(x - w / 2, y, x + w / 2, y + h, 255, 0.5)
    q.rect(x - w / 2 + 0.30, y + 0.30, x + w / 2 - 0.30, y + h * 0.26, 255, 0.3)
    for i in range(4):
        q.rect(x - w * 0.36 + 0.42 * i, y + h * 0.33, x - w * 0.36 + 0.42 * i + 0.17, y + h * 0.93, 255)
    p.line([(x - w * 0.22, y + h * 0.10), (x - w * 0.02, y + h * 0.20)], 0.22)
    p.line([(x - w * 0.02, y + h * 0.10), (x - w * 0.22, y + h * 0.20)], 0.22)
    p.line([(x + w * 0.22, y + h * 0.10), (x + w * 0.02, y + h * 0.20)], 0.22)
    p.line([(x + w * 0.02, y + h * 0.10), (x + w * 0.22, y + h * 0.20)], 0.22)


def ink(c, m, col, op=1.0):
    m = np.clip(m * op, 0, 1)[..., None]
    return c * (1 - m) + (col * (0.35 + 0.65 * np.clip(c / PAPER, 0, 1))) * m


def halo(p, *a, **kw):
    """Paper-coloured surround, so that lettering stands clear of the lines below it."""
    q = Plate()
    q.text(*a, **kw)
    return nd.gaussian_filter(nd.maximum_filter(np.asarray(q.im, np.float32) / 255, int(0.55 * PX * SS) | 1), 2).reshape(H, SS, W, SS).mean((1, 3))


def small(a):
    return a.reshape(H, SS, W, SS).mean((1, 3))


def front():
    c = np.broadcast_to(PAPER, (H, W, 3)).copy()
    yy, xx = np.mgrid[0:H, 0:W] / PX
    glow = np.exp(-(((xx - MW / 2) / 34) ** 2 + ((yy - MH / 2) / 26) ** 2))
    c = ink(c, waves(seed=0.4).done(), PALE, 0.95)
    c = ink(c, waves(0.95, 2.1, 0.75, 2.2).done(), MID, 0.42)
    rays = Plate()
    for i in range(72):
        a = 2 * math.pi * i / 72
        rays.line([(MW / 2 + 15 * math.cos(a), 41 + 18 * math.sin(a)), (MW / 2 + 60 * math.cos(a), 41 + 60 * math.sin(a))], 0.36)
    c = ink(c, rays.done() * glow, AMBER, 0.95)
    r = Plate()
    for x in (42.0, 128.0):
        rosette(r, x, 36.4, 14.2)
    c = ink(c, r.done(), MID, 0.95)
    r = Plate()
    for x in (42.0, 128.0):
        rosette(r, x, 36.4, 8.2, 10, 12, 0.5, 0.17, 0.45)
    c = ink(c, r.done(), AMBER, 0.9)
    # portrait with its frame
    cx, cy, rx, ry = MW / 2, 40.2, 16.6, 19.8
    f, g = Plate(), Plate()
    f.oval(cx, cy, rx + 2.6, ry + 2.6)
    for i in range(84):
        a = 2 * math.pi * i / 84
        g.oval(cx + (rx + 1.45) * math.cos(a), cy + (ry + 1.45) * math.sin(a), 0.62, 0.62, 255, 0.20)
    lines, plus, inside = portrait(cx, cy, rx, ry)
    c = ink(c, f.done(), DARK)
    c = c * (1 - small(inside)[..., None]) + PAPER * 1.03 * small(inside)[..., None]
    c = c * (1 - 0.85 * g.done()[..., None]) + PAPER * 0.85 * g.done()[..., None]
    c = ink(c, small(lines), DARK, 0.96)
    c = c * (1 - small(plus)[..., None]) + PAPER * small(plus)[..., None]
    # frame, shields
    p, q = Plate(), Plate()
    frame(p)
    corners(p, q)
    c = ink(c, p.done(), DARK, 0.95)
    c = c * (1 - q.done()[..., None]) + PAPER * q.done()[..., None]
    # words
    t, cut = Plate(), []

    def say(*a, **kw):
        cut.append(halo(None, *a, **kw))
        t.text(*a, **kw)

    say("THE BANK OF DALE", HOLT, MW / 2, 13.3, w=82)
    say("100", HOLT, 42.0, 36.2, w=33)
    say("I PROMISE TO PAY", OLD, 42.0, 53.0, w=29)
    say("THE BEARER.", OLD, 42.0, 56.7, w=20.5)
    say("PROBABLY.", OLD, 42.0, 60.9, w=17.5)
    say("DALE, CHIEF AND ONLY CASHIER", BARL, 129.0, 60.4, w=28)
    u = np.max(cut, 0)[..., None] * 0.80
    c = c * (1 - u) + PAPER * u
    c = ink(c, t.done(), DARK)
    b = Plate()                 # ribbon under the portrait
    b.poly([(55, 58.2), (115, 58.2), (111.5, 61.6), (115, 65.0), (55, 65.0), (58.5, 61.6)])
    c = c * (1 - b.done()[..., None]) + DARK * b.done()[..., None]
    b = Plate()
    b.line([(57.4, 59.0), (112.6, 59.0)], 0.22)
    b.line([(57.4, 64.2), (112.6, 64.2)], 0.22)
    b.text("ONE HUNDRED", HOLT, MW / 2, 61.6, w=43, h=3.5)
    c = c * (1 - b.done()[..., None]) + PAPER * b.done()[..., None]
    n = Plate()
    n.text("DB 00000013", COUR, 42.0, 19.8, w=27)
    n.text("DB 00000013", COUR, 128.0, 19.8, w=27)
    c = ink(c, n.done(), RED, 0.95)
    s = Plate()
    s.text("Dale", SIGN, 128.0, 51.0, w=19, deg=7)
    s.line([(114, 58.0), (143, 57.8)], 0.24)
    s.line([(118, 55.4), (125, 54.4), (139, 51.6), (146, 49.0)], 0.45)
    c = ink(c, s.done(), BLUE, 0.92)
    # somebody had doubts, somebody else had a stamp
    p = Plate()
    p.rect(107, 29, 149, 42.0, 255, 1.2)
    p.rect(108.0, 30.0, 148.0, 41.0, 0, 0.8)
    p.text("TOTALLY REAL", STEN, 128, 35.5, w=37, h=8.6)
    im = p.im.rotate(11, Image.BICUBIC, center=(128 * p.s, 35.5 * p.s))
    m = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) / 255
    m = m * (0.35 + 0.65 * ss(0.30, 0.52, 0.6 * smooth((H, W), 9, 4) + 0.4 * smooth((H, W), 1.2, 5)))
    c = ink(c, m, RED, 0.92)
    return np.clip(c, 0, 1)


def back():
    c = np.broadcast_to(PAPER, (H, W, 3)).copy()
    yy, xx = np.mgrid[0:H, 0:W] / PX
    c = ink(c, waves(1.0, 2.6, 0.9, 1.1).done(), PALE, 0.95)
    c = ink(c, waves(1.0, 2.6, 0.9, 3.0).done(), MID, 0.42)
    r = Plate()
    rosette(r, 33.0, 36.0, 17.0, 11, 18, 0.42)
    c = ink(c, r.done(), MID, 0.95)
    r = Plate()
    rosette(r, 137.0, 36.0, 17.0, 11, 18, 0.42)
    c = ink(c, r.done(), PALE, 0.95)
    # the pyramid
    cx = MW / 2
    f, g = Plate(), Plate()
    f.rect(cx - 33, 17.6, cx + 33, 57.0, 255, 4.0)
    g.rect(cx - 32.3, 18.3, cx + 32.3, 56.3, 255, 3.4)
    c = ink(c, f.done(), DARK)
    m = g.done()[..., None]
    c = c * (1 - m) + PAPER * m
    d = np.zeros((H * SS, W * SS), np.float32)
    y2, x2 = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32) / (PX * SS)
    d = 0.42 - 0.30 * np.exp(-(((x2 - cx) / 17) ** 2 + ((y2 - 24.5) / 10) ** 2)) + 0.10 * np.sin(x2 * 0.5 + y2 * 0.3)
    ground = ss(50.4, 50.9, y2)
    d = d * (1 - ground) + 0.62 * ground
    sky = small(engrave(np.clip(d, 0, 1), 0.60) * (np.asarray(g.im, np.float32) / 255))
    c = ink(c, sky, MID, 0.95)
    rr = Plate()
    for i in range(40):
        a = 2 * math.pi * i / 40
        l = 11.5 if i % 2 else 8.6
        rr.line([(cx + 5.0 * math.cos(a), 23.8 + 5.0 * math.sin(a)), (cx + l * math.cos(a), 23.8 + l * math.sin(a))], 0.30)
    c = ink(c, rr.done() * g.done(), AMBER * 0.75, 0.95)
    p, q = Plate(), Plate()
    hh, ww = 7.0, 5.7
    for row, n in enumerate((5, 4, 3)):
        for i in range(n):
            cell_icon(p, q, cx + (i - (n - 1) / 2) * (ww + 0.7), 51.6 - (row + 1) * (hh + 0.55), ww, hh)
    k = nd.maximum_filter(p.done(), 3)[..., None]
    c = c * (1 - k) + PAPER * k
    c = ink(c, p.done(), DARK)
    c = c * (1 - q.done()[..., None]) + PAPER * q.done()[..., None]
    e = Plate()                 # the eye that has seen enough
    t = np.linspace(-1, 1, 40)
    e.poly(np.r_[np.c_[cx + 4.6 * t, 23.8 - 2.7 * (1 - t ** 2)], np.c_[cx - 4.6 * t, 23.8 + 2.5 * (1 - t ** 2)]])
    m = e.done()[..., None]
    c = c * (1 - m) + PAPER * 1.05 * m
    o = Plate()
    o.line(np.c_[cx + 4.6 * t, 23.8 - 2.7 * (1 - t ** 2)], 0.50)
    o.line(np.c_[cx + 4.6 * t, 23.8 + 2.5 * (1 - t ** 2)], 0.36)
    for a in (-1, 1):
        o.line([(cx - 1.5, 23.8 - 1.5 * a), (cx + 1.5, 23.8 + 1.5 * a)], 0.75)
    c = ink(c, o.done(), DARK)
    p, q = Plate(), Plate()
    frame(p)
    corners(p, q)
    c = ink(c, p.done(), DARK, 0.95)
    c = c * (1 - q.done()[..., None]) + PAPER * q.done()[..., None]
    t, cut = Plate(), []

    def say(*a, **kw):
        cut.append(halo(None, *a, **kw))
        t.text(*a, **kw)

    say("LEGAL TENDER", HOLT, cx, 13.2, w=60)
    say("IN THIS GARAGE ONLY", OLD, cx, 60.4, w=52)
    say("100", HOLT, 33.0, 34.0, w=30)
    u = np.max(cut, 0)[..., None] * 0.80
    c = c * (1 - u) + PAPER * u
    c = ink(c, t.done(), DARK)
    # the last owner's plans
    s = Plate()
    for i, w_ in enumerate(("milk", "eggs", "AMMO!!")):
        s.text(w_, PEN, (134.5, 136.0, 137.5)[i], (25.5, 34.5, 44.2)[i], h=(7.2, 7.6, 8.2)[i], deg=8 - 2 * i, stroke=0.016)
    s.line([(125, 51.0), (149, 48.0)], 0.60)
    s.line([(126, 52.3), (147, 49.7)], 0.55)
    c = ink(c, s.done(), BLUE, 0.94)
    # and the last owner's coffee
    a = np.arctan2(yy - 44, xx - 44)
    q = np.hypot(xx - 44, (yy - 44) * 1.03) + 0.5 * np.sin(a * 3 + 1) + 0.25 * np.sin(a * 7)
    ringm = np.exp(-((q - 14.5) / 0.55) ** 2) * (0.45 + 0.55 * ss(-0.6, 0.8, np.sin(a + 2.0))) + 0.16 * ss(15.0, 13.6, q)
    c = c * (1 - 0.62 * np.clip(ringm, 0, 1)[..., None] * (1 - np.array((0.50, 0.30, 0.13))))
    return np.clip(c, 0, 1)


def wear(c, edges, seed, flip):
    """Creases and dirt. The edges come in 0..1 with v up; flip for the back, which is seen mirrored."""
    n1, n2, n3 = smooth((H, W), 60, seed), smooth((H, W), 14, seed + 1), smooth((H, W), 1.6, seed + 2)
    p = Image.new("L", (W * 2, H * 2), 0)
    d = ImageDraw.Draw(p)
    ridge = np.zeros((H, W), np.float32)
    e = np.asarray(edges, float).copy()
    if flip:
        e[:, [0, 2]] = 1 - e[:, [0, 2]]
    rnd = np.random.RandomState(seed)
    for x0, y0, x1, y1, s in e:
        k = int(np.clip(abs(s) * 400, 0, 245))
        if k < 34:
            continue
        a, b = np.array((x0 * W, (1 - y0) * H)), np.array((x1 * W, (1 - y1) * H))
        m = (a + b) / 2 + rnd.normal(size=2) * 1.2
        d.line([tuple(a * 2), tuple(m * 2), tuple(b * 2)], k, 3 if k > 120 else 2)
    crease = np.asarray(p.resize((W, H), Image.LANCZOS), np.float32) / 255
    # lots of finer ones which only the light knows about
    p = Image.new("L", (W * 2, H * 2), 0)
    d = ImageDraw.Draw(p)
    for i in range(150):
        a = rnd.rand(2) * (W, H)
        t = rnd.uniform(0, math.pi)
        l = rnd.uniform(14, 90)
        b = a + (l * math.cos(t), l * math.sin(t))
        m = (a + b) / 2 + rnd.normal(size=2) * l * 0.08
        d.line([tuple(a * 2), tuple(m * 2), tuple(b * 2)], int(rnd.uniform(40, 170)), int(rnd.choice([1, 2])))
    fine = np.asarray(p.resize((W, H), Image.LANCZOS), np.float32) / 255
    soft = nd.gaussian_filter(crease, 5) * 3.2
    yy, xx = np.mgrid[0:H, 0:W]
    edge = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy)).astype(np.float32)
    lost = np.clip(crease * (0.66 + 1.0 * (n3 - 0.5)) + 0.35 * fine * ss(0.45, 0.65, n3) + 0.7 * ss(7, 0, edge + 9 * (n3 - 0.5)), 0, 1)
    worn = PAPER * np.array((0.985, 0.955, 0.90))
    c = c * (1 - 0.72 * lost[..., None]) + worn * 0.72 * lost[..., None]
    # greasy fingers
    dirt = np.clip(0.55 * ss(0.50, 0.85, 0.6 * n1 + 0.4 * n2) + 0.40 * np.clip(soft, 0, 1) * n2 + 0.30 * ss(60, 0, edge) * n2, 0, 1)
    c = c * (1 - dirt[..., None] * (1 - np.array((0.70, 0.60, 0.44))) * 0.75)
    return c, crease, fine, dirt


def shade_map(uv, ao, flip):
    """Openness of the corners spread over the sheet."""
    q = np.asarray(uv, float).copy()
    if flip:
        q[:, 0] = 1 - q[:, 0]
    f = LinearNDInterpolator(np.c_[q[:, 0] * W, (1 - q[:, 1]) * H], ao)
    yy, xx = np.mgrid[0:H, 0:W]
    a = f(np.c_[xx.ravel() + 0.5, yy.ravel() + 0.5]).reshape(H, W)
    bad = np.isnan(a)
    a = a[tuple(nd.distance_transform_edt(bad, return_distances=False, return_indices=True))]
    return nd.gaussian_filter(a, 3)


def main(folder):
    save = lambda a, n: Image.fromarray(np.clip(np.round(a * 255), 0, 255).astype(np.uint8)).save(os.path.join(folder, n), optimize=True)      # noqa: E731
    fr, bk = front(), back()
    save(fr, "print_front.png")
    save(bk, "print_back.png")
    if not os.path.exists(os.path.join(folder, "sheet.npz")):
        return
    d = np.load(os.path.join(folder, "sheet.npz"))
    diff, nor = np.empty((SIZE, SIZE, 3)), np.empty((SIZE, SIZE, 3))
    arm, emit = np.empty((SIZE, SIZE, 3)), np.empty((SIZE, SIZE, 3))
    for im, ao, y0, flip, seed in ((fr, d["ao_front"], 0, False, 3), (bk, d["ao_back"], SIZE // 2, True, 11)):
        c, crease, fine, dirt = wear(im, d["edges"], seed, flip)
        a = shade_map(d["uv"], ao, flip)
        c = np.clip(c * (0.60 + 0.40 * a)[..., None], 0, 1)
        side = np.random.RandomState(seed).choice([-1, 1])
        h = 0.75 * nd.gaussian_filter(crease, 0.9) + side * 0.95 * nd.gaussian_filter(fine, 0.9) + 5.0 * smooth((H, W), 11, seed + 5) + 2.0 * smooth((H, W), 5, seed + 6)
        gx, gy = np.gradient(h, axis=1), np.gradient(h, axis=0)
        n = np.stack([-gx * 1.5, gy * 1.5, np.ones_like(h)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        rough = 0.80 - 0.22 * dirt + 0.08 * crease
        full = {"diff": c, "nor": n * 0.5 + 0.5, "arm": np.stack([0.15 + 0.85 * a, np.clip(rough, 0, 1), np.zeros_like(a)], -1), "emit": c * 0.24}
        pad = SIZE // 2 - H         # the rest of the half repeats the last row, so that nothing foreign bleeds in
        for name, t in (("diff", diff), ("nor", nor), ("arm", arm), ("emit", emit)):
            t[y0:y0 + H] = full[name]
            t[y0 + H:y0 + H + pad // 2] = full[name][-1:]
            t[y0 + H + pad // 2:y0 + SIZE // 2] = (full[name] if y0 else full[name])[:1]
    # the strip above the back belongs to the back
    for a, n, size, q in ((diff, "diff", SIZE, 93), (nor, "nor", SIZE, 95), (arm, "arm", SIZE // 2, 92), (emit, "emit", SIZE // 2, 90)):
        im = Image.fromarray(np.clip(np.round(a * 255), 0, 255).astype(np.uint8))
        im.resize((size, size), Image.LANCZOS).save(os.path.join(folder, "banknote_%s.jpg" % n), quality=q, subsampling=0, optimize=True)
    print("PAINT written to", folder)


if __name__ == "__main__":
    main(sys.argv[1])
