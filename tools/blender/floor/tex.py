"""Surfaces for things that are 64 times their size: scans laid at the scale of a magnifying glass, painted over with the wear one sees
from that near (scratches, hairs, crumbs, grease, folds). numpy and Pillow, never Blender. The recipes are in sets.py.

A Sheet is measured in metres of the game (1 mm of the real thing = 0.064 m) with `px` pixels to the metre. Row 0 is the top of the
picture, v grows upwards. Colours are sRGB 0..1, heights in metres. Sheets made with wrap=True repeat without a seam in both directions
(or only sideways: wrap="u").
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFile, ImageFilter
from scipy import ndimage as nd

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..", "room_props"))
Image.MAX_IMAGE_PIXELS = None
ImageFile.MAXBLOCK = 1 << 26          # very rough surfaces make long files

ACG = os.path.join(ROOT, ".cache", "dl", "acg_floor")
PH = os.path.join(ROOT, ".cache", "dl", "ph_floor")
OUT = os.environ.get("TEX_OUT") or os.path.join(ROOT, "game", "assets", "structures", "floor")
MM = 0.064
F32 = np.float32


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def col(c):
    if isinstance(c, str):
        c = c.lstrip("#")
        return np.array([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)], F32)
    return np.array(c, F32)


def lum(a):
    return a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11


# ---------------------------------------------------------------- noise that repeats

def noise(h, w, cell, seed=0, octaves=4, rough=0.55, stretch=(1.0, 1.0), wrap=True, even=True):
    """Smooth noise 0..1, blobs of about `cell` pixels (stretched down, across). Repeats when wrap is set."""
    r = np.random.default_rng(seed)
    o, a, s = np.zeros((h, w), F32), 1.0, 0.0
    for _ in range(octaves):
        ny, nx = max(1, round(h / (cell * stretch[0]))), max(1, round(w / (cell * stretch[1])))
        if min(ny, nx) < 3:
            ny, nx = max(3, ny), max(3, nx)
        g = r.random((ny, nx)).astype(F32)
        y, x = np.arange(h, dtype=F32) * ny / h + r.random(), np.arange(w, dtype=F32) * nx / w + r.random()
        yi, xi = np.floor(y).astype(int), np.floor(x).astype(int)
        fy, fx = y - yi, x - xi
        fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        g0, g1 = g[yi % ny], g[(yi + 1) % ny]
        p = g0[:, xi % nx] * (1 - fx) + g0[:, (xi + 1) % nx] * fx
        q = g1[:, xi % nx] * (1 - fx) + g1[:, (xi + 1) % nx] * fx
        o += a * (p * (1 - fy)[:, None] + q * fy[:, None])
        s += a
        a *= rough
        cell = cell / 2.03
        if cell < 1.0:
            break
    o /= s
    if even:
        lo, hi = np.percentile(o[::4, ::4], (0.5, 99.5))
        o = np.clip((o - lo) / max(hi - lo, 1e-6), 0, 1)
    return o


def blur(a, r, wrap=True):
    if r <= 0:
        return a
    m = "wrap" if wrap is True else ("nearest", "wrap") if wrap == "u" else "nearest"
    return nd.gaussian_filter(a, r, mode=m, truncate=3.0) if a.ndim == 2 else np.stack([nd.gaussian_filter(a[..., i], r, mode=m, truncate=3.0) for i in range(a.shape[2])], -1)


# ---------------------------------------------------------------- strokes

def strokes(h, w, items, wrap=True, over=2):
    """Thin marks into a mask 0..1. items: (points in pixels [(x, y)], width in pixels, strength or [strength per point])."""
    W, H = w * over, h * over
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    lay = Image.new("L", (W, H), 0)
    for pts, wd, st in items:
        p = np.asarray(pts, float) * over
        lo, hi = p.min(0) - wd * over, p.max(0) + wd * over
        ox = [q for q in (-1, 0, 1) if hi[0] + q * W > 0 and lo[0] + q * W < W] if wrap else [0]
        oy = [q for q in (-1, 0, 1) if hi[1] + q * H > 0 and lo[1] + q * H < H] if wrap is True else [0]
        ww = max(1, round(wd * over))
        thin = min(1.0, wd * over)
        for a in ox:
            for b in oy:
                q = [(float(x) + a * W, float(y) + b * H) for x, y in p]
                if isinstance(st, (int, float)):
                    v = int(255 * st * thin)
                    # the brighter mark wins: draw into the picture only where it is not already brighter
                    d.line(q, v, ww, joint="curve" if ww > 2 else None)
                else:
                    for i in range(len(q) - 1):
                        d.line([q[i], q[i + 1]], int(255 * thin * (st[i] + st[i + 1]) / 2), ww)
    del lay
    return np.asarray(im.resize((w, h), Image.BOX), F32) / 255


def curve(r, x, y, ang, length, bend=0.15, seg=10, wob=0.0):
    """A line that wanders: starts at x, y in the direction ang, bends by about `bend` radians over its length."""
    k = r.normal(0, bend) / seg
    k2 = r.normal(0, bend * 0.6) / seg
    pts = [(x, y)]
    st = length / seg
    for i in range(seg):
        ang += k + k2 * math.sin(i * 1.3) + r.normal(0, wob)
        x += math.cos(ang) * st
        y += math.sin(ang) * st
        pts.append((x, y))
    return pts


def scratches(h, w, n, seed=0, length=(60, 700), width=(0.5, 1.6), ang=None, spread=0.3, bend=0.12, power=2.0, wrap=True, over=2, fade=True):
    """Scratches in all directions, or mostly along ang (radians, 0 = across). Many faint ones, few deep ones."""
    r = np.random.default_rng(seed)
    it = []
    for _ in range(n):
        a = r.random() * 2 * math.pi if ang is None else ang + r.normal(0, spread) + (math.pi if r.random() < 0.5 else 0)
        L = length[0] * (length[1] / length[0]) ** (r.random() ** 1.3)
        s = r.random() ** power
        p = curve(r, r.random() * w, r.random() * h, a, L, bend, max(4, int(L / 40)))
        st = 0.12 + 0.88 * s
        if fade:
            k = len(p) - 1
            c = r.random() * 0.6 + 0.2
            st = [st * min(1.0, (i / k + 0.03) / c, (1 - i / k + 0.03) / (1 - c)) ** 0.6 for i in range(k + 1)]
        it.append((p, width[0] + (width[1] - width[0]) * s * r.random(), st))
    it.sort(key=lambda q: max(q[2]) if isinstance(q[2], list) else q[2])
    return strokes(h, w, it, wrap, over)


def hairs(h, w, n, seed=0, length=(120, 520), width=(0.8, 1.5), wrap=True, over=2, curl=1.6):
    """Hairs and threads that lie about."""
    r = np.random.default_rng(seed)
    it = []
    for _ in range(n):
        L = r.uniform(*length)
        it.append((curve(r, r.random() * w, r.random() * h, r.random() * 7, L, curl, max(10, int(L / 14)), 0.03), r.uniform(*width), float(r.uniform(0.6, 1.0))))
    return strokes(h, w, it, wrap, over)


def specks(h, w, n, seed=0, size=(0.6, 3.0), power=3.0, wrap=True, oval=0.6):
    """Crumbs and grains: mask 0..1 and height 0..1."""
    r = np.random.default_rng(seed)
    o = np.zeros((h, w), F32)
    for _ in range(n):
        s = size[0] + (size[1] - size[0]) * r.random() ** power
        a, b = s * r.uniform(0.7, 1.3), s * r.uniform(oval, 1.1)
        t = r.random() * math.pi
        k = int(max(a, b) * 1.6 + 2)
        cx, cy = r.random() * w, r.random() * h
        ix, iy = int(cx), int(cy)
        y, x = np.mgrid[iy - k:iy + k + 1, ix - k:ix + k + 1].astype(F32)
        dx, dy = x - cx, y - cy
        u, v = (dx * math.cos(t) + dy * math.sin(t)) / a, (-dx * math.sin(t) + dy * math.cos(t)) / b
        q = np.clip(1.25 - np.sqrt(u * u + v * v), 0, 1) * r.uniform(0.6, 1.0)
        if wrap:
            np.maximum.at(o, (y.astype(int) % h, x.astype(int) % w), q)
        else:
            m = (y >= 0) & (y < h) & (x >= 0) & (x < w)
            np.maximum.at(o, (y[m].astype(int), x[m].astype(int)), q[m])
    return o


def rings(h, w, items, seed=0, wrap=True):
    """Rings of wet cups, items: (x, y, radius) in pixels."""
    r = np.random.default_rng(seed)
    o = np.zeros((h, w), F32)
    y, x = np.mgrid[0:h, 0:w].astype(F32)
    for cx, cy, R in items:
        dx, dy = x - cx, y - cy
        if wrap:
            dx = (dx + w / 2) % w - w / 2
            dy = (dy + h / 2) % h - h / 2
        a = np.arctan2(dy, dx)
        q = sum(r.normal() * np.cos(k * a + r.random() * 7) / k for k in range(1, 7))
        d = np.hypot(dx, dy) / (R * (1 + 0.018 * q))
        e = np.exp(-((d - 1) / 0.035) ** 2) * (0.55 + 0.45 * np.cos(a + r.random() * 7))
        o = np.maximum(o, np.clip(e + (d < 1) * 0.22 * (0.4 + 0.6 * d ** 6), 0, 1))
    return o


# ---------------------------------------------------------------- scans

_scans = {}


def scan(name, need=("diff", "nor", "rough")):
    """Maps of a scan: diff (sRGB), nor = slopes (across, up), rough, disp 0..1."""
    if name in _scans and all(k in _scans[name] for k in need):
        return _scans[name]
    d = _scans.setdefault(name, {})
    if name.startswith("floor_"):          # one of our own, already finished
        q = {k: np.asarray(Image.open(os.path.join(OUT, "%s_%s.jpg" % (name, k))).convert("RGB"), F32) / 255 for k in ("diff", "nor", "arm")}
        n = q["nor"] * 2 - 1
        d.update(diff=q["diff"], nor=-n[..., :2] / np.maximum(n[..., 2:3], 0.2), rough=q["arm"][..., 1], metal=q["arm"][..., 2])
        return d
    if os.path.isdir(os.path.join(ACG, name)):
        f = {"diff": "Color", "nor": "NormalGL", "rough": "Roughness", "disp": "Displacement", "alpha": "Opacity"}
        path = lambda k: os.path.join(ACG, name, f[k] + ".jpg")          # noqa: E731
    else:
        f = {"diff": "diff", "nor": "nor_gl", "rough": "rough", "disp": "disp"}

        def path(k):
            c = [q for q in sorted(os.listdir(os.path.join(PH, name))) if q.startswith(name + "_" + f[k] + "_")]
            return os.path.join(PH, name, c[0]) if c else ""
    for k in need:
        if k in d:
            continue
        p = path(k)
        if not os.path.exists(p):
            d[k] = None
            continue
        im = Image.open(p)
        if k in ("diff", "nor"):
            a = np.asarray(im.convert("RGB"), F32) / 255
            if k == "nor":
                q = a * 2 - 1
                z = np.maximum(q[..., 2:3], 0.2)
                a = -q[..., :2] / z          # slope of the height across and up
        else:
            a = np.asarray(im.convert("I" if im.mode.startswith("I") else "L"), F32)
            a = a / (65535 if im.mode.startswith("I") else 255)
        d[k] = a
    return d


def _resize(a, w, h):
    if a.shape[0] == h and a.shape[1] == w:
        return a
    down = a.shape[0] > h
    q = [np.asarray(Image.fromarray(c).resize((w, h), Image.LANCZOS if down else Image.BICUBIC), F32) for c in ([a] if a.ndim == 2 else np.moveaxis(a, -1, 0))]
    return q[0] if a.ndim == 2 else np.stack(q, -1)


def _cut(err, soft):
    """Cheapest way down through err (rows, columns), repeated so that it ends where it began. Returns a mask 0 left of it, 1 right."""
    h, w = err.shape
    e = np.concatenate([err] * 3)
    c = e.copy()
    for i in range(1, len(e)):
        p = np.pad(c[i - 1], 1, constant_values=1e9)
        c[i] += np.minimum(np.minimum(p[:-2], p[1:-1]), p[2:])
    j = int(np.argmin(c[-1]))
    way = np.zeros(len(e), int)
    for i in range(len(e) - 1, -1, -1):
        way[i] = j
        if i:
            lo, hi = max(0, j - 1), min(w, j + 2)
            j = lo + int(np.argmin(c[i - 1, lo:hi]))
    way = way[h:2 * h]
    x = np.arange(w)[None, :]
    return ss(-soft, soft, x - way[:, None] + 0.0).astype(F32)


def seamless(maps, w, h, ov, soft=6):
    """Cuts pictures of (h + ov, w + ov) down to (h, w) that repeat: the surplus is laid over the opposite edge along the cheapest cut."""
    keys = [k for k in maps if maps[k] is not None]
    k0 = maps["diff"]
    a, b = k0[:, w:w + ov], k0[:, :ov]
    m = _cut(blur(((a - b) ** 2).sum(-1), 1.0, False) + 1e-4, soft)
    for k in keys:
        q = maps[k]
        mm = m[..., None] if q.ndim == 3 else m
        q[:, :ov] = q[:, w:w + ov] * (1 - mm) + q[:, :ov] * mm
        maps[k] = q[:, :w].copy()
    k0 = maps["diff"]
    a, b = k0[h:h + ov], k0[:ov]
    m = _cut(blur(((a - b) ** 2).sum(-1), 1.0, False).T + 1e-4, soft).T
    for k in keys:
        q = maps[k]
        mm = m[..., None] if q.ndim == 3 else m
        q[:ov] = q[h:h + ov] * (1 - mm) + q[:ov] * mm
        maps[k] = q[:h].copy()
    return maps


def piece(name, size, w, h, px, at=(0.0, 0.0), turn=False, wrap=True, ov=0.18, need=("diff", "nor", "rough"), flip=False, soft=6, zoom=(1.0, 1.0)):
    """A piece of a scan as (h, w) maps at px pixels to the metre. size = metres of the game the whole scan covers. at = where in it (0..1).
    A scan that is used whole repeats by itself; a smaller piece is cut so that it repeats. zoom stretches across, up."""
    d = scan(name, need)
    out = {}
    sw, sh = round(size * px * zoom[0]), round(size * px * zoom[1])
    if turn:
        sw, sh = sh, sw
    for k in need:
        a = d[k]
        if a is None:
            out[k] = None
            continue
        a = _resize(a, sw, sh) if a.shape[:2] != (sh, sw) else a
        if k == "nor" and zoom != (1.0, 1.0):
            a = a / np.array(zoom, F32)
        if turn:                       # a quarter turn against the clock: what ran across runs up
            a = np.rot90(a)
            if k == "nor":
                a = np.stack([-a[..., 1], a[..., 0]], -1)
        if flip:
            a = a[:, ::-1]
            if k == "nor":
                a = a * np.array([-1, 1], F32)
        out[k] = a
    H, W = out["diff"].shape[:2]
    if abs(H - h) <= 2 and abs(W - w) <= 2:          # the whole scan
        dy, dx = int(at[1] * H), int(at[0] * W)
        for k in out:
            if out[k] is not None:
                out[k] = np.roll(_resize(out[k].copy(), w, h), (dy, dx), (0, 1))
        return out
    ow, oh = (round(min(w, h) * ov),) * 2 if wrap is True else (round(min(w, h) * ov) if wrap == "u" else 0, 0)
    yy = (np.arange(h + oh) + int(at[1] * H)) % H
    xx = (np.arange(w + ow) + int(at[0] * W)) % W
    for k in out:
        if out[k] is not None:
            out[k] = out[k][yy][:, xx].copy()
    if wrap is True:
        return seamless(out, w, h, ow, soft)
    if wrap == "u":
        a, b = out["diff"][:, w:w + ow], out["diff"][:, :ow]
        m = _cut(blur(((a - b) ** 2).sum(-1), 1.0, False) + 1e-4, soft)
        for k in out:
            if out[k] is not None:
                q = out[k]
                mm = m[..., None] if q.ndim == 3 else m
                q[:, :ow] = q[:, w:w + ow] * (1 - mm) + q[:, :ow] * mm
                out[k] = q[:, :w].copy()
    return out


# ---------------------------------------------------------------- the sheet

class Sheet:
    def __init__(s, w, h, px, c="#808080", rough=0.7, metal=0.0, wrap=True):
        s.w, s.h, s.px, s.wrap = w, h, px, wrap
        s.c = np.zeros((h, w, 3), F32) + col(c)
        s.n = np.zeros((h, w, 2), F32)
        s.r = np.full((h, w), rough, F32)
        s.m = np.full((h, w), metal, F32)
        s.ao = np.ones((h, w), F32)

    def m2px(s, v):
        return v * s.px

    def noise(s, cell, seed=0, octaves=4, rough=0.55, stretch=(1.0, 1.0)):
        """Blobs of `cell` metres."""
        return noise(s.h, s.w, cell * s.px, seed, octaves, rough, stretch, s.wrap)

    def lay(s, p, m=1.0, nor=1.0, rough=True, colour=True):
        """A piece of a scan over what is there, by mask m."""
        m3 = m[..., None] if isinstance(m, np.ndarray) else m
        if colour:
            s.c = s.c * (1 - m3) + p["diff"] * m3
        if p.get("nor") is not None:
            s.n = s.n * (1 - m3) + p["nor"] * nor * m3
        if rough and p.get("rough") is not None:
            s.r = s.r * (1 - m) + p["rough"] * m

    def put(s, p, x, y, nor=1.0, m=None):
        """A piece of a scan with its upper left corner at x, y (pixels), by a mask of its size."""
        h, w = p["diff"].shape[:2]
        a, b, x1, y1 = max(0, x), max(0, y), min(s.w, x + w), min(s.h, y + h)
        q, t = (slice(b, y1), slice(a, x1)), (slice(b - y, y1 - y), slice(a - x, x1 - x))
        k = 1.0 if m is None else m[t]
        k3 = k if m is None else k[..., None]
        s.c[q] = s.c[q] * (1 - k3) + p["diff"][t] * k3
        if p.get("nor") is not None:
            s.n[q] = s.n[q] * (1 - k3) + p["nor"][t] * nor * k3
        if p.get("rough") is not None:
            s.r[q] = s.r[q] * (1 - k) + p["rough"][t] * k
        s.m[q] = s.m[q] * (1 - k) + (p["metal"][t] if p.get("metal") is not None else 0.0) * k

    def full(s, m, x, y):
        """Mask of a part of the sheet as a mask of the whole sheet."""
        o = np.zeros((s.h, s.w), F32)
        h, w = m.shape
        o[max(0, y):y + h, max(0, x):x + w] = m[max(0, -y):s.h - y, max(0, -x):s.w - x]
        return o

    def paint(s, m, c=None, rough=None, metal=None, a=1.0, flat=0.0):
        """Colour, roughness, metal by a mask. flat: how far the relief below disappears."""
        m = np.clip(m * a, 0, 1)
        if c is not None:
            c = c if isinstance(c, np.ndarray) and c.ndim == 3 else col(c)
            s.c = s.c * (1 - m[..., None]) + c * m[..., None]
        if rough is not None:
            s.r = s.r * (1 - m) + rough * m
        if metal is not None:
            s.m = s.m * (1 - m) + metal * m
        if flat:
            s.n = s.n * (1 - m * flat)[..., None]

    def mul(s, m, c, a=1.0):
        """Darkens by a colour, like dirt or wet does."""
        m = np.clip(m * a, 0, 1)[..., None]
        s.c = s.c * (1 - m + col(c) * m)

    def dusty(s, seed=0, coarse=False):
        """Real dust and grime, 0..1, out of a scan: to give the edge of a stain its grain."""
        a = scan("SurfaceImperfections014" if coarse else "SurfaceImperfections015", ("alpha",))["alpha"]
        r = np.random.default_rng(seed)
        H, W = a.shape
        y, x = (np.arange(s.h) + int(r.integers(H))) % H, (np.arange(s.w) + int(r.integers(W))) % W
        if s.wrap and s.h % H == 0 and s.w % W == 0:
            return a[y][:, x]
        return np.clip(a[y][:, x], 0, 1)

    def dirt(s, m, c="#6f5b41", a=0.6, rough=0.2, seed=0, grain=0.55, metal=0.35):
        """Filth by a soft mask, with the grain of real dust in it. Returns the mask used."""
        g = np.clip(s.dusty(seed) * 1.7, 0, 1)
        q = np.clip(m * (1 - grain + grain * g) + m * (1 - m) * (g - 0.5) * grain * 1.6, 0, 1)
        s.mul(q, c, a)
        s.r = np.clip(s.r + q * rough, 0.05, 1)
        s.m = s.m * (1 - q * metal)
        return q

    def grade(s, gain=1.0, gamma=1.0, sat=1.0, tint=None, mean=None):
        """Colour of the whole sheet. mean = the average it should get (kept by scaling)."""
        c = np.clip(s.c, 0, 1) ** gamma * gain
        l = lum(c)[..., None]
        c = l + (c - l) * sat
        if tint is not None:
            c = c * col(tint)
        if mean is not None:
            c = c * (col(mean) / np.maximum(c.reshape(-1, 3).mean(0), 1e-3))
        s.c = c

    def relief(s, z, k=1.0):
        """Height in metres, added as slopes."""
        dx = 1.0 / s.px
        if s.wrap is True:
            gx = (np.roll(z, -1, 1) - np.roll(z, 1, 1)) / (2 * dx)
            gy = (np.roll(z, 1, 0) - np.roll(z, -1, 0)) / (2 * dx)
        else:
            q = np.pad(z, ((1, 1), (0, 0)), mode="edge")
            gy = (q[:-2] - q[2:]) / (2 * dx)
            if s.wrap == "u":
                gx = (np.roll(z, -1, 1) - np.roll(z, 1, 1)) / (2 * dx)
            else:
                q = np.pad(z, ((0, 0), (1, 1)), mode="edge")
                gx = (q[:, 2:] - q[:, :-2]) / (2 * dx)
        s.n[..., 0] += gx * k
        s.n[..., 1] += gy * k

    def litter(s, seed=0, dust=1.0, hair=1.0, tone="#9a8f7c", up=1.0):
        """What settles on everything in this shop: grains, fluff, hairs. Amounts per square metre stay the same on every sheet."""
        area = s.w * s.h / s.px ** 2
        g = specks(s.h, s.w, int(area * 14 * dust), seed + 1, (0.5, 0.030 * s.px), 4.0, s.wrap)
        d = s.noise(3.0, seed + 2, 4)
        g = g * ss(0.12, 0.65, d)
        s.paint(g, tone, rough=0.95, metal=0.0, a=0.85)
        s.relief(blur(g, 0.7, s.wrap) * 0.012, up)
        if hair:
            f = hairs(s.h, s.w, max(1, int(area * 0.055 * hair)), seed + 3, (0.5 * s.px, 2.6 * s.px), (max(0.55, 0.0055 * s.px), max(0.7, 0.010 * s.px)), s.wrap)
            s.paint(f, "#2b241c", rough=0.7, metal=0.0, a=0.6)
            s.relief(blur(f, 0.8, s.wrap) * 0.008, up)

    def save(s, name, q=88, size=None, nor_k=1.0, show=True):
        os.makedirs(OUT, exist_ok=True)
        c = np.clip(s.c, 0.012, 0.93)
        n = np.concatenate([-s.n * nor_k, np.ones((s.h, s.w, 1), F32)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        arm = np.stack([np.clip(s.ao, 0, 1), np.clip(s.r, 0.05, 1), np.clip(s.m, 0, 1)], -1)
        kb = []
        for kind, a, qq in (("diff", c, q), ("nor", n * 0.5 + 0.5, q + 2), ("arm", arm, q - 4)):
            im = Image.fromarray((a * 255 + 0.5).astype(np.uint8))
            if size:
                im = im.resize(size, Image.LANCZOS)
            p = os.path.join(OUT, "%s_%s.jpg" % (name, kind))
            im.save(p, quality=qq, subsampling=0 if kind == "nor" else 2, optimize=True)
            kb.append(os.path.getsize(p) // 1024)
        if show:
            print("SET %-16s %d x %d, %.0f px/m, mean %s rough %.2f, kB %s" % (name, s.w, s.h, s.px, "".join("%02x" % int(v * 255) for v in c.reshape(-1, 3).mean(0)), s.r.mean(), kb), flush=True)


# ---------------------------------------------------------------- a look at a set under a lamp

def lit(name, crop=None, tint=None, size=None, tiles=1, out=None):
    """Picture of a finished set under a low lamp and a window, to judge it without Blender."""
    p = lambda k: os.path.join(out or OUT, "%s_%s.jpg" % (name, k))          # noqa: E731
    c = np.asarray(Image.open(p("diff")).convert("RGB"), F32) / 255
    n = np.asarray(Image.open(p("nor")).convert("RGB"), F32) / 255 * 2 - 1
    a = np.asarray(Image.open(p("arm")).convert("RGB"), F32) / 255
    if tiles > 1:
        c, n, a = (np.tile(q, (tiles, tiles, 1)) for q in (c, n, a))
    if crop:
        x, y, w, h = crop
        c, n, a = c[y:y + h, x:x + w], n[y:y + h, x:x + w], a[y:y + h, x:x + w]
    if tint:
        c = c * col(tint)
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    n = n / np.linalg.norm(n, axis=-1, keepdims=True)
    o = np.zeros_like(lin) + lin * 0.16 * a[..., :1]
    v = np.array([0.0, 0.42, 0.91])
    ro, me = np.clip(a[..., 1:2], 0.08, 1), a[..., 2:3]
    f0 = 0.04 * (1 - me) + lin * me
    for d, e in ((np.array([-0.62, 0.42, 0.66]), np.array([1.0, 0.82, 0.60]) * 2.6), (np.array([0.75, 0.1, 0.55]), np.array([0.6, 0.75, 1.0]) * 0.6)):
        d = d / np.linalg.norm(d)
        hv = (d + v) / np.linalg.norm(d + v)
        nl = np.clip(n @ d.astype(F32), 0, 1)[..., None]
        nh = np.clip(n @ hv.astype(F32), 0, 1)[..., None]
        al = ro ** 2
        D = al ** 2 / (math.pi * ((nh ** 2) * (al ** 2 - 1) + 1) ** 2)
        o += (lin * (1 - me) / math.pi + f0 * D * 0.25) * nl * e * 1.6
    o = o / (1 + o * 0.35)
    o = np.where(o <= 0.0031308, o * 12.92, 1.055 * np.clip(o, 1e-6, None) ** (1 / 2.4) - 0.055)
    im = Image.fromarray((np.clip(o, 0, 1) * 255).astype(np.uint8))
    return im.resize(size, Image.LANCZOS) if size else im


def board(shots, path, cols=2, cell=(900, 560)):
    """Contact sheet: shots = [(label, picture)]."""
    r = -(-len(shots) // cols)
    o = Image.new("RGB", (cols * cell[0], r * cell[1]), (24, 22, 20))
    d = ImageDraw.Draw(o)
    for i, (t, im) in enumerate(shots):
        im = im.convert("RGB")
        im.thumbnail((cell[0] - 8, cell[1] - 8), Image.LANCZOS)
        x, y = i % cols * cell[0] + 4, i // cols * cell[1] + 4
        o.paste(im, (x, y))
        d.rectangle([x, y, x + 8 + 6 * len(t), y + 14], (0, 0, 0))
        d.text((x + 4, y + 1), t, (255, 220, 140))
    o.save(path, quality=90)


__all__ = [n for n in dir() if not n.startswith("__")]
assert ImageFilter
