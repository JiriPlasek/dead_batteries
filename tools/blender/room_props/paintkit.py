"""Pillow helpers for everything printed, written or stuck on in the Room. Runs in .cache/venv, never in Blender.

An Art is a sheet measured in millimetres (y down). Text is set by the height of its capitals.
"""
import math
import os

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont      # noqa: F401
from scipy import ndimage as nd

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
FONTS = os.path.join(ROOT, ".cache", "dl", "fonts")
ART = os.path.join(ROOT, ".cache", "room", "art")
os.makedirs(ART, exist_ok=True)

F = {
    "anton": "anton/Anton-Regular.ttf", "barlow": "barlowcondensed/BarlowCondensed-Bold.ttf", "hand": "PermanentMarker-Regular.ttf",
    "bebas": "bebasneue/BebasNeue-Regular.ttf", "slab": "alfaslabone/AlfaSlabOne-Regular.ttf", "type": "courierprime/CourierPrime-Regular.ttf",
    "typeb": "courierprime/CourierPrime-Bold.ttf", "old": "oldstandardtt/OldStandard-Regular.ttf", "oldb": "oldstandardtt/OldStandard-Bold.ttf",
    "oldi": "oldstandardtt/OldStandard-Italic.ttf", "holt": "holtwoodonesc/HoltwoodOneSC.ttf", "bevan": "bevan/Bevan-Regular.ttf",
    "gothic": "leaguegothic/LeagueGothic-Regular[wdth].ttf", "racing": "racingsansone/RacingSansOne-Regular.ttf", "kaushan": "kaushanscript/KaushanScript-Regular.ttf",
    "stencil": "sairastencilone/SairaStencilOne-Regular.ttf", "stardos": "stardosstencil/StardosStencil-Bold.ttf", "passion": "passionone/PassionOne-Bold.ttf",
    "oswald": "oswald/Oswald[wght].ttf", "overpass": "overpass/Overpass[wght].ttf", "shrik": "shrikhand/Shrikhand-Regular.ttf", "lobster": "lobster/Lobster-Regular.ttf",
    "yest": "yesteryear/Yesteryear-Regular.ttf", "cinzel": "cinzel/Cinzel[wght].ttf", "caveat": "caveatbrush/CaveatBrush-Regular.ttf", "playfair": "playfairdisplaysc/PlayfairDisplaySC-Bold.ttf",
    "gochi": "gochihand/GochiHand-Regular.ttf", "amatic": "amaticsc/AmaticSC-Bold.ttf", "bowl": "bowlbyone/BowlbyOne-Regular.ttf", "lime": "limelight/Limelight-Regular.ttf",
    "oleo": "oleoscript/OleoScript-Bold.ttf", "bungee": "bungee/Bungee-Regular.ttf", "knewave": "knewave/Knewave-Regular.ttf", "carter": "carterone/CarterOne.ttf",
}
_fc = {}


def fpath(name):
    p = os.path.join(FONTS, *F[name].split("/"))
    if os.path.exists(p):
        return p
    d = os.path.dirname(p)
    c = sorted(f for f in os.listdir(d) if f.lower().endswith((".ttf", ".otf"))) if os.path.isdir(d) else []
    if not c:
        raise FileNotFoundError(p)
    stem = os.path.basename(p).split("-")[0].split("[")[0].lower()
    return os.path.join(d, next((f for f in c if f.lower().startswith(stem)), c[0]))


def font(name, px, wght=None):
    key = (name, int(px), wght)
    if key not in _fc:
        f = ImageFont.truetype(fpath(name), max(4, int(px)))
        if wght:
            try:
                f.set_variation_by_axes([wght] if len(f.get_variation_axes()) == 1 else [wght, 100])
            except OSError:
                pass
        _fc[key] = f
    return _fc[key]


def rgb(c):
    if isinstance(c, str):
        c = c.lstrip("#")
        return tuple(int(c[i:i + 2], 16) for i in range(0, len(c), 2))
    return tuple(int(q) for q in c)


# ---------------------------------------------------------------- noise and wear

def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def cloud(h, w, cell, seed=0, octaves=4, rough=0.55, stretch=(1.0, 1.0)):
    """Smooth noise 0..1; cell = size of the largest blobs in pixels."""
    r = np.random.default_rng(seed)
    o, a, s = np.zeros((h, w), np.float32), 1.0, 0.0
    for _ in range(octaves):
        ny, nx = max(2, int(h / (cell * stretch[0])) + 3), max(2, int(w / (cell * stretch[1])) + 3)
        g = r.random((ny, nx)).astype(np.float32)
        y = np.linspace(0, ny - 3, h) + r.random()
        x = np.linspace(0, nx - 3, w) + r.random()
        o += a * nd.map_coordinates(g, np.meshgrid(y, x, indexing="ij"), order=1, mode="nearest") if cell < 2 else a * _bic(g, y, x)
        s += a
        a *= rough
        cell = max(1.0, cell / 2.03)
    o /= s
    lo, hi = np.percentile(o, (0.5, 99.5))
    return np.clip((o - lo) / max(hi - lo, 1e-6), 0, 1)


def _bic(g, y, x):
    yi, xi = np.floor(y).astype(int), np.floor(x).astype(int)
    fy, fx = y - yi, x - xi
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a = g[yi][:, xi] * (1 - fx) + g[yi][:, xi + 1] * fx
    b = g[yi + 1][:, xi] * (1 - fx) + g[yi + 1][:, xi + 1] * fx
    return a * (1 - fy)[:, None] + b * fy[:, None]


def arr(im):
    return np.asarray(im, np.float32) / 255


def img(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def blend(a, col, m):
    """Lay a colour (0..255 or #hex) over a float picture by mask m."""
    c = np.array(rgb(col), np.float32) / 255
    a[..., :3] = a[..., :3] * (1 - m[..., None]) + c * m[..., None]
    return a


def stain(m, cx, cy, r, seed=0, ring=0.10, wob=0.05, fill=0.25):
    """Ring left by a wet glass, added to mask m; all in pixels."""
    h, w = m.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    a = np.arctan2(y - cy, x - cx)
    rn = np.random.default_rng(seed)
    q = sum(rn.normal() * np.cos(k * a + rn.random() * 7) / k for k in range(1, 7))
    d = np.hypot(x - cx, y - cy) / (r * (1 + wob * q * 0.35))
    e = np.exp(-((d - 1) / (ring * 0.35)) ** 2) * (0.55 + 0.45 * np.cos(a * 1.0 + rn.random() * 7) * 0.9)
    i = (d < 1) * fill * (0.4 + 0.6 * d ** 6)
    return np.maximum(m, np.clip(e + i, 0, 1))


def aged(im, seed=0, fade=0.12, yellow=0.25, dirt=0.35, folds=(), edge=0.5, grain=0.02, rings=(), px=4.0, scuffs=0.25):
    """Time, light and hands on a printed sheet. px = pixels per millimetre. folds: ('x'|'y', position 0..1). rings: (x, y, r) in mm."""
    alpha = im.getchannel("A") if im.mode == "RGBA" else None
    a = arr(im.convert("RGB")).copy()
    h, w = a.shape[:2]
    rn = np.random.default_rng(seed)
    lum = a.mean(-1, keepdims=True)
    a = a + (0.62 - a) * fade * 0.6 + (lum - a) * fade * 0.6
    c1 = cloud(h, w, 60 * px, seed + 1)
    warm = np.array((1.0, 0.93, 0.74), np.float32)
    a *= 1 - (1 - warm) * (yellow * (0.55 + 0.9 * c1))[..., None]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) / px
    c2 = cloud(h, w, 22 * px, seed + 2, 6, 0.65)
    c3 = cloud(h, w, 5 * px, seed + 3, 5, 0.7)
    rim = np.exp(-d / (7 + 9 * c2)) * edge
    a = blend(a, "#4a3520", np.clip(rim * (0.35 + 0.9 * c3), 0, 0.8) * 0.75)
    a = blend(a, "#4c3a26", ss(0.60, 0.95, c2 * 0.7 + c3 * 0.3) * dirt * 0.8)
    for ax, t in folds:
        q = (x / w if ax == "x" else y / h) - t
        L = (w if ax == "x" else h) / px
        q = np.abs(q) * L
        n = cloud(h, w, 3 * px, seed + 9 + int(t * 100), 4, 0.7)
        a = a * (1 - 0.10 * np.exp(-(q / 2.2) ** 2))[..., None]
        a = blend(a, "#efe6d2", np.exp(-(q / 0.30) ** 2) * ss(0.30, 0.75, n) * 0.42)
    for i, (cx, cy, r) in enumerate(rings):
        m = stain(np.zeros((h, w), np.float32), cx * px, cy * px, r * px, seed + 40 + i)
        a = blend(a, "#5a3a1c", m * 0.55 * (0.5 + 0.5 * c3))
    if scuffs:
        n = cloud(h, w, 1.6 * px, seed + 5, 3, 0.8, (1, 6)) * cloud(h, w, 40 * px, seed + 6)
        a = blend(a, "#e9dfca", ss(0.55, 0.85, n) * scuffs)
    a += rn.normal(0, grain, (h, w, 1)).astype(np.float32)
    o = img(a)
    if alpha is not None:
        o.putalpha(alpha)
    return o


def kuwahara(im, r=5, sectors=8, sharp=8.0):
    """Generalised Kuwahara filter: turns a render into something brushed on."""
    a = arr(im.convert("RGB"))
    n = 2 * r + 1
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
    ang = np.arctan2(yy, xx)
    g = np.exp(-(xx ** 2 + yy ** 2) / (2 * (r / 2.0) ** 2))
    ms, ws = [], []
    for s in range(sectors):
        t = s * 2 * math.pi / sectors
        d = np.abs((ang - t + math.pi) % (2 * math.pi) - math.pi)
        kr = g * ss(math.pi / sectors * 1.35, math.pi / sectors * 0.65, d) if s >= 0 else g
        kr[r, r] = g[r, r] / sectors
        kr = kr / kr.sum()
        m = np.stack([nd.convolve(a[..., c], kr, mode="nearest") for c in range(3)], -1)
        v = np.stack([nd.convolve(a[..., c] ** 2, kr, mode="nearest") for c in range(3)], -1) - m ** 2
        sd = np.sqrt(np.clip(v, 0, None)).sum(-1)
        ms.append(m)
        ws.append(1.0 / (1.0 + (sd * 255 / 6) ** (sharp / 2)))
    w = np.stack(ws, -1)
    w /= w.sum(-1, keepdims=True)
    return img((np.stack(ms, -1) * w[..., None, :]).sum(-1))


def halftone(g, cell, angle=20.0):
    """Grey picture (0..1) as black dots, 1 = ink."""
    h, w = g.shape
    t = math.radians(angle)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = (x * math.cos(t) + y * math.sin(t)) / cell, (-x * math.sin(t) + y * math.cos(t)) / cell
    s = (np.cos(u * 2 * math.pi) + np.cos(v * 2 * math.pi)) / 4 + 0.5
    return ss(-0.08, 0.08, (1 - g) - (1 - s) * 0.98 - 0.0)


# ---------------------------------------------------------------- a sheet to draw on

class Art:
    def __init__(self, w, h, px=8.0, bg="#e8dfc8", ss_=2):
        self.w, self.h, self.px, self.k = w, h, px, px * ss_
        self.ss = ss_
        self.im = Image.new("RGBA", (round(w * self.k), round(h * self.k)), rgb(bg) + (255,) if bg else (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def q(self, p):
        return [(x * self.k, y * self.k) for x, y in p]

    def _c(self, c, a=255):
        c = rgb(c)
        return c + (a,) if len(c) == 3 else c

    def _soft(self, a, fn):
        """Draw with transparency."""
        lay = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
        fn(ImageDraw.Draw(lay))
        if a < 1:
            lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
        self.im.alpha_composite(lay)
        self.d = ImageDraw.Draw(self.im)

    def rect(self, x, y, w, h, fill=None, r=0.0, line=None, lw=0.5, a=1.0):
        box = [x * self.k, y * self.k, (x + w) * self.k, (y + h) * self.k]

        def go(d):
            d.rounded_rectangle(box, r * self.k, self._c(fill) if fill else None, self._c(line) if line else None, max(1, round(lw * self.k)))
        go(self.d) if a >= 1 else self._soft(a, go)

    def poly(self, pts, fill, a=1.0):
        go = lambda d: d.polygon(self.q(pts), self._c(fill))        # noqa: E731
        go(self.d) if a >= 1 else self._soft(a, go)

    def line(self, pts, col, w=0.4, closed=False, a=1.0):
        pts = list(pts) + ([pts[0]] if closed else [])

        def go(d):
            d.line(self.q(pts), self._c(col), max(1, round(w * self.k)), joint="curve")
            r = w * self.k / 2
            if r > 1:
                for x, y in (self.q(pts)[0], self.q(pts)[-1]):
                    d.ellipse([x - r, y - r, x + r, y + r], self._c(col))
        go(self.d) if a >= 1 else self._soft(a, go)

    def oval(self, cx, cy, rx, ry=None, fill=None, line=None, lw=0.4, a=1.0):
        ry = rx if ry is None else ry
        box = [(cx - rx) * self.k, (cy - ry) * self.k, (cx + rx) * self.k, (cy + ry) * self.k]
        go = lambda d: d.ellipse(box, self._c(fill) if fill else None, self._c(line) if line else None, max(1, round(lw * self.k)))      # noqa: E731
        go(self.d) if a >= 1 else self._soft(a, go)

    def word(self, s, f, h, col, track=0.0, wght=None, squeeze=1.0, stroke=0.0, scol=None):
        """A line of text as a picture; h = height of its capitals in mm."""
        k = self.k
        px = 200.0
        cap = font(f, px, wght).getbbox("H")
        px = 200.0 * h * k / max(1, cap[3] - cap[1])
        fo = font(f, px, wght)
        cap = fo.getbbox("H")
        st = round(stroke * k)
        if track:
            xs, x = [], 0.0
            for i, ch in enumerate(s):
                xs.append(x)
                x += fo.getlength(ch) + track * k
            w = x - track * k
        else:
            xs, w = [0.0], fo.getlength(s)
        pad = round(px * 0.35) + st + 2
        im = Image.new("RGBA", (int(w) + 2 * pad, int(px * 1.7) + 2 * pad), self._c(scol or col)[:3] + (0,))
        d = ImageDraw.Draw(im)
        base = pad + px * 0.35
        for i, ch in enumerate(s if track else [s]):
            d.text((pad + xs[i], base - cap[1]), ch, self._c(col), font=fo, stroke_width=st, stroke_fill=self._c(scol) if scol else None)
        if squeeze != 1.0:
            im = im.resize((max(1, round(im.width * squeeze)), im.height), Image.LANCZOS)
        return im, pad * squeeze, base, w * squeeze        # picture, left edge, top of the capitals, width in pixels

    def text(self, x, y, s, f="barlow", h=5.0, col="#1b1a18", align="c", w=None, track=0.0, ang=0.0, wght=None, stroke=0.0, scol=None, fit=None, a=1.0, skew=0.0):
        """Capitals of height h with their top at y. w: never wider than this (squeezed). fit: exactly this wide (scaled as a whole)."""
        im, l, t, wd = self.word(s, f, h, col, track, wght, 1.0, stroke, scol)
        if fit:
            h = h * fit * self.k / wd
            im, l, t, wd = self.word(s, f, h, col, track * fit * self.k / wd, wght, 1.0, stroke, scol)
        if w and wd > w * self.k:
            q = w * self.k / wd
            im = im.resize((max(1, round(im.width * q)), im.height), Image.LANCZOS)
            l, wd = l * q, wd * q
        if skew:
            sh = math.tan(math.radians(skew))
            im = im.transform((im.width + int(abs(sh) * im.height), im.height), Image.AFFINE, (1, sh, -sh * (t + h * self.k), 0, 1, 0), Image.BICUBIC)
        if a < 1:
            im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
        off = {"l": 0.0, "c": wd / 2, "r": wd}[align]
        if ang:
            cx, cy = l + off, t + h * self.k / 2
            R = max(im.width, im.height) * 2
            big = Image.new("RGBA", (R, R), (0, 0, 0, 0))
            big.paste(im, (round(R / 2 - cx), round(R / 2 - cy)))
            big = big.rotate(ang, Image.BICUBIC)
            self._over(big, round(x * self.k - R / 2), round((y + h / 2) * self.k - R / 2))
        else:
            self._over(im, round(x * self.k - l - off), round(y * self.k - t))
        return h, wd / self.k

    def _over(self, im, x, y):
        x0, y0 = max(0, -x), max(0, -y)
        x1, y1 = min(im.width, self.im.width - x), min(im.height, self.im.height - y)
        if x1 > x0 and y1 > y0:
            self.im.alpha_composite(im.crop((x0, y0, x1, y1)), (x + x0, y + y0))
        self.d = ImageDraw.Draw(self.im)

    def lines(self, x, y, rows, f="barlow", h=3.0, col="#1b1a18", lead=1.6, align="l", w=None, **kw):
        for r in rows:
            if r:
                self.text(x, y, r, f, h, col, align, w, **kw)
            y += h * lead
        return y

    def para(self, x, y, w, s, f="barlow", h=2.4, col="#1b1a18", lead=1.65, align="l", **kw):
        """Text broken into lines of at most w."""
        out, cur = [], ""
        for q in s.split():
            t = (cur + " " + q).strip()
            if cur and self.word(t, f, h, col, kw.get("track", 0.0), kw.get("wght"))[3] > w * self.k:
                out.append(cur)
                cur = q
            else:
                cur = t
        out.append(cur)
        return self.lines(x, y, out, f, h, col, lead, align, **kw)

    def arc(self, cx, cy, r, s, f="barlow", h=3.0, col="#1b1a18", mid=90.0, track=0.0, inside=False, wght=None, spread=1.0):
        """Text on a circle, middle at angle mid (90 = top). inside: reads along the bottom of the circle."""
        fo = font(f, 200, wght)
        cap = fo.getbbox("H")
        sc = h * self.k / (cap[3] - cap[1])
        adv = [fo.getlength(c) * sc + track * self.k for c in s]
        tot = sum(adv) * spread
        pos = -tot / 2
        for c, ad in zip(s, adv):
            t = (pos + ad * spread / 2) / (r * self.k)
            pos += ad * spread
            if c == " ":
                continue
            a = math.radians(mid) + (t if inside else -t)
            im, l, tp, wd = self.word(c, f, h, col, 0, wght)
            R = max(im.width, im.height) * 2
            big = Image.new("RGBA", (R, R), (0, 0, 0, 0))
            big.paste(im, (round(R / 2 - l - wd / 2), round(R / 2 - tp - h * self.k / 2)))
            big = big.rotate(math.degrees(a) - 90 + (180 if inside else 0), Image.BICUBIC)
            self._over(big, round((cx + r * math.cos(a)) * self.k - R / 2), round((cy - r * math.sin(a)) * self.k - R / 2))

    def paste(self, im, x, y, w=None, h=None, ang=0.0, mask=None, a=1.0):
        """A picture (or Art) at x, y with its size in mm."""
        if isinstance(im, Art):
            w, h, im = w or im.w, h or im.h, im.im
        im = im.convert("RGBA").resize((max(1, round(w * self.k)), max(1, round(h * self.k))), Image.LANCZOS)
        if a < 1:
            im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
        if ang:
            c = (x + w / 2, y + h / 2)
            im = im.rotate(ang, Image.BICUBIC, expand=True)
            self._over(im, round(c[0] * self.k - im.width / 2), round(c[1] * self.k - im.height / 2))
        else:
            self._over(im, round(x * self.k), round(y * self.k))

    def tint(self, fn):
        """Lets a function change the picture as floats."""
        al = self.im.getchannel("A")
        o = img(fn(arr(self.im.convert("RGB")).copy()))
        o.putalpha(al)
        self.im = o
        self.d = ImageDraw.Draw(self.im)

    def cut(self, mask):
        """Keep only where the mask (an L picture of any size) is white."""
        self.im.putalpha(ImageChops.multiply(self.im.getchannel("A"), mask.convert("L").resize(self.im.size, Image.LANCZOS)))
        self.d = ImageDraw.Draw(self.im)

    def done(self):
        return self.im.resize((round(self.w * self.px), round(self.h * self.px)), Image.LANCZOS)

    def save(self, name, wear=None):
        im = self.done()
        if wear is not None:
            im = aged(im, px=self.px, **wear)
        im.save(os.path.join(ART, name + ".png"))
        return im


def star(cx, cy, r, n=5, inner=0.4, turn=-90.0):
    return [(cx + (r if i % 2 == 0 else r * inner) * math.cos(math.radians(turn + i * 180 / n)),
             cy + (r if i % 2 == 0 else r * inner) * math.sin(math.radians(turn + i * 180 / n))) for i in range(2 * n)]


def wobble(pts, amp, seed=0, closed=False):
    r = np.random.default_rng(seed)
    p = np.asarray(pts, float)
    return [tuple(q) for q in p + r.normal(0, amp, p.shape)]


def sheet(names, out, cols=4, cell=420, bg=(58, 54, 50)):
    """Small overview of finished pictures, to look at."""
    ims = []
    for n in names:
        im = Image.open(os.path.join(ART, n + ".png")).convert("RGBA")
        im.thumbnail((cell - 12, cell - 12), Image.LANCZOS)
        ims.append(im)
    rows = -(-len(ims) // cols)
    hs = [max(i.height for i in ims[r * cols:(r + 1) * cols]) + 12 for r in range(rows)]
    o = Image.new("RGB", (cols * cell, sum(hs)), bg)
    y = 0
    for r in range(rows):
        for c, im in enumerate(ims[r * cols:(r + 1) * cols]):
            o.paste(im, (c * cell + (cell - im.width) // 2, y + 6), im)
        y += hs[r]
    o.save(out)
