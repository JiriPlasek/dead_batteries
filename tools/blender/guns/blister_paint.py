"""Prints the blister card. Called by blister_pack.py with a folder; writes blister_diff.jpg, _nor.jpg, _arm.jpg.

Atlas 1024 x 1024: front 704 x 960 at the top left, back 320 x 436 at the top right, grey board and the sticker below the back.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont
from scipy import ndimage as nd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blister_paint_layout import BACK, BOARD, CH, CW, FRONT, SIZE, STICK  # noqa: E402

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".cache", "dl", "fonts")
ANTON, BARL, BLACK, MARK = "anton/Anton-Regular.ttf", "barlowcondensed/BarlowCondensed-Bold.ttf", "barlowcondensed/BarlowCondensed-Black.ttf", "PermanentMarker-Regular.ttf"
HOLT, BUNG = "holtwoodonesc/HoltwoodOneSC-Regular.ttf", "bowlbyone/BowlbyOne-Regular.ttf"

hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255.0      # noqa: E731
GREEN, AMBER, RED, PAPER, INK = (hexc(q) for q in ("B8F12B", "F2B632", "E2401B", "E8DFC8", "1B1A18"))
ORANGE, NIGHT = hexc("F0801A"), hexc("2A0B10")


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def smooth(shape, sigma, seed):
    a = nd.gaussian_filter(np.random.RandomState(seed).rand(*shape), sigma, mode="wrap")
    return (a - a.min()) / (a.max() - a.min())


class Plate:
    """A mask in millimetres (x right, y down) at px pixels per millimetre, drawn 4 times finer."""

    def __init__(self, w, h, ppm, ss_=4):
        self.w, self.h, self.k, self.n = int(round(w)), int(round(h)), ppm * ss_, ss_
        self.im = Image.new("L", (self.w * ss_, self.h * ss_), 0)
        self.d = ImageDraw.Draw(self.im)

    def pts(self, p):
        return [(float(x) * self.k, float(y) * self.k) for x, y in p]

    def poly(self, p, v=255):
        self.d.polygon(self.pts(p), v)

    def line(self, p, w, v=255):
        self.d.line(self.pts(p), v, max(1, int(round(w * self.k))), joint="curve")

    def rect(self, x0, y0, x1, y1, r=0.0, v=255):
        self.d.rounded_rectangle([x0 * self.k, y0 * self.k, x1 * self.k, y1 * self.k], r * self.k, v)

    def disc(self, x, y, r, v=255):
        self.d.ellipse([(x - r) * self.k, (y - r) * self.k, (x + r) * self.k, (y + r) * self.k], v)

    def letters(self, s, name, w=None, h=None, stroke=0.0, skew=0.0, deg=0.0, track=0.0):
        """Stamp with a word, fitted to a width or a height (without its outline)."""
        f = ImageFont.truetype(os.path.join(FONTS, *name.split("/")), 260)
        l, t, r, b = f.getbbox(s)
        wide = f.getlength(s) + track * 260 * (len(s) - 1) if track else r - l
        k = min([q for q in ((w / wide) if w else None, (h / (b - t)) if h else None) if q]) * self.k
        o = int(math.ceil(stroke * self.k / k)) if stroke else 0
        im = Image.new("L", (int(wide) + 2 * o + 40, b - t + 2 * o + 40), 0)
        d = ImageDraw.Draw(im)
        if track:
            x = 20 + o
            for c in s:
                d.text((x, 20 + o - t), c, 255, font=f, stroke_width=o)
                x += f.getlength(c) + track * 260
        else:
            d.text((20 + o - l, 20 + o - t), s, 255, font=f, stroke_width=o)
        if skew:
            e = int(abs(skew) * im.height)
            q = Image.new("L", (im.width + e, im.height), 0)
            q.paste(im, (e // 2, 0))
            im = q.transform(q.size, Image.AFFINE, (1, skew, -skew * im.height / 2, 0, 1, 0), Image.BICUBIC)
        im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
        return im.rotate(deg, Image.BICUBIC, expand=True) if deg else im

    def stamp(self, im, x, y, v=255):
        self.im.paste(v, (int(x * self.k - im.width / 2), int(y * self.k - im.height / 2)), im)

    def word(self, s, name, x, y, v=255, **kw):
        self.stamp(self.letters(s, name, **kw), x, y, v)

    def done(self):
        return np.asarray(self.im.resize((self.w, self.h), Image.LANCZOS), np.float32) / 255


def lay(c, m, col, op=1.0):
    m = np.clip(m * op, 0, 1)[..., None]
    return c * (1 - m) + np.asarray(col) * m


def burst(x, y, r0, r1, n, seed=0, wild=0.0, start=0.0, sy=1.0):
    rnd = np.random.RandomState(seed)
    p = []
    for i in range(2 * n):
        r = (r1 if i % 2 == 0 else r0) * (1 + wild * (rnd.rand() - 0.5) * (1 if i % 2 == 0 else 0.35))
        a = start + math.pi * (i + (rnd.rand() - 0.5) * wild * 0.9) / n
        p.append((x + r * math.cos(a), y + sy * r * math.sin(a)))
    return p


def front():
    w, h = FRONT[2:]
    k = w / CW
    P = lambda: Plate(w, h, k)      # noqa: E731
    yy, xx = np.mgrid[0:h, 0:w] / k
    cx, cy = CW / 2, 93.0
    r = np.hypot(xx - cx, (yy - cy) * 0.92)
    a = np.arctan2(yy - cy, xx - cx)
    # hot middle, dark edge
    c = np.empty((h, w, 3))
    for i in range(3):
        c[..., i] = np.interp(r, [0, 34, 62, 92, 120], [1.0, AMBER[i], ORANGE[i] * 0.55 + RED[i] * 0.45, RED[i] * 0.62, NIGHT[i]])
    rays = ss(0.46, 0.54, (a / (2 * math.pi) * 26) % 1.0) * ss(18, 48, r)
    c = c * (1 - 0.34 * rays[..., None]) + np.array((0.42, 0.03, 0.03)) * 0.34 * rays[..., None]
    # halftone that grows towards the edge
    g, t = 1.95, math.radians(38)
    u, v = (xx * math.cos(t) + yy * math.sin(t)) / g, (-xx * math.sin(t) + yy * math.cos(t)) / g
    d = np.hypot(u - np.round(u), v - np.round(v)) * g
    c = lay(c, ss(0.12, -0.12, d - 1.05 * ss(48, 104, r)), INK, 0.62)
    # the bang behind the goods
    q = burst(cx, cy, 36, 52, 17, 4, 0.30, 0.1, 1.0)
    p = P()
    p.poly([(x + 1.3, y + 1.8) for x, y in q])
    c = lay(c, p.done(), INK, 0.65)
    p = P()
    p.poly(q)
    p.line(q + q[:2], 1.7)
    c = lay(c, p.done(), INK)
    p = P()
    p.poly(q)
    e = nd.distance_transform_edt(p.done() > 0.5) / k
    c = lay(c, ss(0.7, 1.0, e), GREEN)
    p = P()
    p.poly(burst(cx, cy, 27, 39, 17, 9, 0.30, 0.25, 1.0))
    c = lay(c, p.done(), np.minimum(GREEN * 1.0 + 0.24, 1.0) * np.array((1.0, 1.0, 0.86)))
    d2 = ss(0.12, -0.12, d - 0.95 * ss(18, 50, r) * (e > 1.2))
    c = lay(c, d2 * (e > 1.0), np.array((0.30, 0.52, 0.03)), 0.50)
    # who knows
    p, q = P(), P()
    p.word("?", BUNG, cx, cy + 1.0, h=52, stroke=1.6)
    q.word("?", BUNG, cx, cy + 1.0, h=52)
    c = lay(c, p.done(), INK, 0.92)
    c = lay(c, q.done(), np.array((0.20, 0.36, 0.03)))
    # title on a slanted band
    y0, y1, sl = 21.0, 45.0, 5.0
    p = P()
    p.poly([(0, y0 + sl), (CW, y0 - 1), (CW, y1 - sl), (0, y1 + 2)])
    c = lay(c, p.done(), INK)
    p = P()
    p.poly([(0, y1 + 2), (CW, y1 - sl), (CW, y1 - sl + 1.5), (0, y1 + 3.5)])
    p.poly([(0, y0 + sl - 1.5), (CW, y0 - 2.5), (CW, y0 - 1.0), (0, y0 + sl)])
    c = lay(c, p.done(), AMBER)
    ang = 3.6
    for s, x, y, wd, col in (("USELESS", 32.8, 33.7, 45.5, (PAPER * 1.05, AMBER)), ("PARTS", 79.0, 30.9, 34.8, (AMBER * 1.04, RED))):
        kw = dict(h=14.6, skew=0.16, deg=ang)
        sh, out, fill = P(), P(), P()
        im = sh.letters(s, ANTON, stroke=0.9, **kw)
        for j in range(9):
            sh.stamp(im, x + 0.17 * j, y + 0.17 * j)
        out.stamp(im, x, y)
        fill.stamp(fill.letters(s, ANTON, **kw), x, y)
        c = lay(c, sh.done(), RED if s == "USELESS" else np.array((0.42, 0.05, 0.03)))
        c = lay(c, out.done(), INK)
        f = ss(y - 3.4, y + 4.4, yy + (xx - x) * math.tan(math.radians(ang)))[..., None]
        m = fill.done()[..., None]
        c = c * (1 - m) + (col[0] * (1 - f) + col[1] * f) * m
    # maker
    p = P()
    p.disc(13.2, 13.4, 8.6)
    c = lay(c, p.done(), INK)
    p = P()
    p.disc(13.2, 13.4, 7.8)
    c = lay(c, p.done(), GREEN)
    p = P()
    p.rect(4.0, 10.2, 22.4, 16.6, 0.6)
    c = lay(c, p.done(), INK)
    p = P()
    p.word("KAPUT", ANTON, 13.2, 13.4, w=15.6)
    c = lay(c, p.done(), GREEN)
    p = P()
    p.word("FINE TOYS", BARL, 13.2, 18.6, w=9.2)
    c = lay(c, p.done(), INK)
    # honest claim
    q = burst(93.0, 51.4, 10.4, 13.0, 20, 2, 0.0, 0.1)
    p = P()
    p.poly([(x + 0.9, y + 1.2) for x, y in q])
    c = lay(c, p.done(), INK, 0.7)
    p = P()
    p.poly(q)
    c = lay(c, p.done(), AMBER * 1.03)
    p = P()
    p.word("0%", ANTON, 92.5, 48.6, w=11.8, deg=9)
    p.word("USEFUL", ANTON, 93.6, 55.3, w=14.4, deg=9)
    c = lay(c, p.done(), np.array((0.55, 0.05, 0.03)))
    # small print
    p = P()
    p.poly([(0, 137.0), (CW, 134.4), (CW, CH), (0, CH)])
    c = lay(c, p.done(), INK)
    p = P()
    p.poly([(0, 135.8), (CW, 133.2), (CW, 134.6), (0, 137.2)])
    c = lay(c, p.done(), GREEN)
    p, q = P(), P()
    p.word("BATTERIES NOT INCLUDED.", ANTON, 36.0, 140.6, w=54)
    q.word("OBVIOUSLY.", ANTON, 75.6, 140.6, w=21.4)
    c = lay(c, p.done(), PAPER)
    c = lay(c, q.done(), GREEN)
    p = P()
    p.word("100% COSMETIC. MAKES YOU NO BETTER AT ANYTHING. WARRANTY VOID IF FOUND.", BARL, 47.8, 145.5, w=77.5)
    c = lay(c, p.done(), PAPER * 0.80)
    p = P()
    p.rect(89.6, 137.4, 105.6, 147.4, 0.9)
    c = lay(c, p.done(), AMBER)
    p = P()
    p.word("AGES", BLACK, 97.6, 139.4, w=7.0)
    p.word("18 TO DEAD", ANTON, 97.6, 143.9, w=13.8)
    c = lay(c, p.done(), INK)
    # reduced, and still here
    q = [(80.0, 6.0), (105.0, 4.2), (106.0, 17.0), (81.0, 18.8)]
    p = P()
    p.poly([(x + 0.4, y + 0.6) for x, y in q])
    c = lay(c, p.done(), INK, 0.6)
    p = P()
    p.poly(q)
    c = lay(c, p.done(), np.array((1.0, 0.47, 0.10)))
    p = P()
    p.word("REDUCED", ANTON, 92.8, 9.4, w=20.5, deg=4)
    p.word("TWICE", MARK, 93.4, 15.0, h=3.6, deg=6)
    c = lay(c, p.done(), INK)
    # cream border like on every card in the shop
    p = P()
    p.rect(0, 0, CW, CH)
    p.rect(2.6, 2.6, CW - 2.6, CH - 2.6, 3.4, 0)
    c = lay(c, p.done(), PAPER)
    return c


def back():
    w, h = BACK[2:]
    k = w / CW
    P = lambda: Plate(w, h, k, 6)      # noqa: E731
    c = np.broadcast_to(PAPER * 0.97, (h, w, 3)).copy()
    p = P()
    p.rect(6, 17, CW - 6, 30, 1.2)
    c = lay(c, p.done(), INK)
    p = P()
    p.word("HOW TO OPEN", ANTON, CW / 2, 23.5, w=62)
    c = lay(c, p.done(), PAPER)
    p, q, z = P(), P(), P()
    for i, (s, wd) in enumerate((("SCISSORS", 47), ("KNIFE", 30), ("TEETH", 30.5), ("HOSPITAL", 47))):
        y = 42.0 + 17.0 * i
        p.disc(16.5, y, 6.2)
        q.word(str(i + 1), ANTON, 16.5, y, h=7.6)
        z.word(s, ANTON, 28.0 + wd / 2, y, w=wd)
    c = lay(c, p.done(), INK)
    c = lay(c, q.done(), PAPER)
    z.line([(27, 58.0), (59, 60.5)], 0.0 + 0.9)
    c = lay(c, z.done(), INK)
    p = P()
    p.word("KEEP AWAY FROM CHILDREN.", BARL, CW / 2, 107.5, w=88)
    p.word("THEY WILL ASK QUESTIONS.", BARL, CW / 2, 115.5, w=88)
    rnd = np.random.RandomState(8)
    x = 10.0
    while x < 58:
        a = rnd.choice([0.6, 1.0, 1.5])
        p.rect(x, 124, x + a, 139)
        x += a + rnd.choice([0.6, 1.0, 1.4])
    p.word("0 00000 00013 0", BARL, 34, 143.0, w=42)
    p.word("MADE WHEREVER", BARL, 83, 128.0, w=38)
    p.word("IT WAS CHEAPEST", BARL, 83, 135.5, w=38)
    c = lay(c, p.done(), INK, 0.92)
    return c


def sticker():
    w, h = STICK[2:]
    k = w / 32.0            # 32 x 20 mm
    c = np.broadcast_to(np.array((1.0, 0.90, 0.12)), (h, w, 3)).copy()
    P = lambda: Plate(w, h, k)      # noqa: E731
    p = P()
    p.rect(0, 0, 32, 20)
    p.rect(0.7, 0.7, 31.3, 19.3, 0.8, 0)
    c = lay(c, p.done(), INK)
    p = P()
    p.word("SURPRISE", ANTON, 16, 5.6, w=26)
    p.word("YOU WILL NOT LIKE", BLACK, 16, 11.9, w=26)
    p.word("THE SURPRISE", BLACK, 16, 16.2, w=20.5)
    return lay(c, p.done(), INK)


def bubble(folder):
    """Clear plastic as a picture: lower half is the wall unrolled (foot at the bottom), upper half the front."""
    s = 512
    a = np.zeros((s, s))
    v = 1 - (np.arange(s) + 0.5) / s
    u = (np.arange(s) + 0.5) / s
    ring = np.interp(v, np.linspace(0, 0.5, 8), [0.16, 0.05, 0.46, 0.05, 0.04, 0.13, 0.50, 0.09])
    low = v < 0.5
    a[low] = ring[low][:, None] * (0.75 + 0.45 * smooth((int(low.sum()), s), (2, 14), 2))
    top = ~low
    uu, vv = np.meshgrid(u, (v[top] - 0.5) * 2)
    e = np.minimum(np.minimum(uu, 1 - uu), np.minimum(vv, 1 - vv))
    f = 0.032 + 0.20 * np.exp(-e / 0.024)
    d = uu * 0.86 + vv * 0.55
    streak = ss(0.40, 0.43, d) * ss(0.60, 0.52, d) + 0.75 * ss(0.645, 0.66, d) * ss(0.715, 0.70, d)
    f = f + 0.17 * streak * ss(0.02, 0.10, e) * (0.55 + 0.45 * vv)
    n = smooth(f.shape, 1.2, 6) * 0.5 + smooth(f.shape, 14, 7) * 0.5
    f = f + 0.10 * ss(0.62, 0.80, n)
    im = Image.new("L", (s * 2, s), 0)
    dr = ImageDraw.Draw(im)
    rnd = np.random.RandomState(3)
    for i in range(46):
        x, y, t, l = rnd.uniform(0, 2 * s), rnd.uniform(0, s), rnd.normal(0.5, 0.5), rnd.uniform(20, 170)
        dr.line([(x, y), (x + l * math.cos(t), y + l * math.sin(t))], int(rnd.uniform(50, 160)), int(rnd.choice([1, 2])))
    f = f + 0.30 * np.asarray(im.resize((s, s // 2), Image.LANCZOS), np.float32) / 255
    a[top] = f
    rgb = np.broadcast_to(np.array((0.97, 0.985, 0.955)), (s, s, 3))
    Image.fromarray(np.clip(np.round(np.dstack([rgb, a]) * 255), 0, 255).astype(np.uint8), "RGBA").save(os.path.join(folder, "bubble.png"), optimize=True)


def main(folder):
    bubble(folder)
    save = lambda a, n, size=SIZE, q=93: Image.fromarray(np.clip(np.round(a * 255), 0, 255).astype(np.uint8)).resize((size, size), Image.LANCZOS).save(os.path.join(folder, n), quality=q, subsampling=0, optimize=True)      # noqa: E731
    diff = np.broadcast_to(PAPER * 0.80, (SIZE, SIZE, 3)).copy()
    height = np.zeros((SIZE, SIZE))
    rough = np.full((SIZE, SIZE), 0.62)
    ao = np.ones((SIZE, SIZE))
    for (x, y, w, h), art, seed, gloss in ((FRONT, front(), 5, 0.34), (BACK, back(), 9, 0.74), (STICK, sticker(), 13, 0.40)):
        n1, n2, n3 = smooth((h, w), w / 9, seed), smooth((h, w), 9, seed + 1), smooth((h, w), 1.5, seed + 2)
        yy, xx = np.mgrid[0:h, 0:w]
        k = w / CW if art.shape[1] != STICK[2] or y == 0 else w / 32.0
        e = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) / k
        cor = np.hypot(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) / k
        lost = np.zeros((h, w))
        if y == 0:              # the card has hung on a peg for years
            q = 0.55 * n2 + 0.45 * n3
            lost = ss(0.60, 0.72, q + 0.30 * ss(3.4, 0, e) + 0.34 * ss(11, 0, cor) - 0.06)
            im = Image.new("L", (w * 2, h * 2), 0)
            dr = ImageDraw.Draw(im)
            rnd = np.random.RandomState(seed)
            for i in range(26):
                p0 = rnd.rand(2) * (w, h) * 2
                t, l = rnd.uniform(0, math.pi), rnd.uniform(20, 170)
                dr.line([tuple(p0), (p0[0] + l * math.cos(t), p0[1] + l * math.sin(t))], int(rnd.uniform(40, 150)), int(rnd.choice([1, 2])))
            # folds across two corners
            for pts, wd in (([(0, 0.875 * h), (0.150 * w, h)], 4), ([(0.80 * w, 0), (w, 0.10 * h)], 3)):
                dr.line([(2 * a, 2 * b) for a, b in pts], 235, wd)
            scratch = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255
            lost = np.clip(lost + scratch * (0.45 + 0.8 * (n3 - 0.3)), 0, 1)
            height[y:y + h, x:x + w] += -0.7 * nd.gaussian_filter(lost, 0.8) + 2.4 * n2
        art = art * (1 - 0.80 * lost[..., None]) + PAPER * 0.96 * 0.80 * lost[..., None]
        dirt = np.clip(0.60 * ss(0.52, 0.90, n1) * (0.4 + 0.6 * n2) + 0.22 * ss(7, 0, e) * n2, 0, 1)
        art = art * (1 - dirt[..., None] * (1 - np.array((0.62, 0.52, 0.42))) * 0.8)
        diff[y:y + h, x:x + w] = art
        rough[y:y + h, x:x + w] = gloss + 0.40 * lost + 0.16 * dirt + 0.05 * (n2 - 0.5)
    x, y, w, h = BOARD
    diff[y:y + h, x:x + w] = np.array((0.62, 0.585, 0.52)) * (0.86 + 0.28 * smooth((h, w), 1.0, 3))[..., None]
    rough[y:y + h, x:x + w] = 0.9
    gx, gy = np.gradient(height, axis=1), np.gradient(height, axis=0)
    n = np.stack([-gx * 1.3, gy * 1.3, np.ones_like(gx)], -1)
    for x, y, w, h in (FRONT, BACK, STICK, BOARD):      # no slope where two parts meet
        for a in (x, x + w - 1, x + w):
            n[:, min(a, SIZE - 1)] = (0, 0, 1)
        for b in (y, y + h - 1, y + h):
            n[min(b, SIZE - 1)] = (0, 0, 1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    save(np.clip(diff, 0, 1), "blister_diff.jpg", SIZE, 93)
    save(n * 0.5 + 0.5, "blister_nor.jpg", SIZE, 94)
    save(np.stack([ao, np.clip(rough, 0.05, 1), np.zeros_like(ao)], -1), "blister_arm.jpg", SIZE // 2, 92)
    print("PAINT written to", folder)


if __name__ == "__main__":
    main(sys.argv[1])
