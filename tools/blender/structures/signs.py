"""Draws the sign pictures: letters painted or printed in 1965, then left in the sun.

Where neon tubes follow the painted letters, their positions are noted in sign_marks.json for the builders.

usage: python -I signs.py [name ...] [--sheet out.jpg]
Every picture lands in game/assets/structures/signs/<name>.png and is used by the material sign_<name>.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage as ndi

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
FONTS = os.path.join(ROOT, ".cache", "dl", "fonts")
OUT = os.path.join(ROOT, "game", "assets", "structures", "signs")
SS = 2

F = {
    "rye": "rye/Rye-Regular.ttf", "alfa": "alfaslabone/AlfaSlabOne-Regular.ttf", "lobster": "lobster/Lobster-Regular.ttf",
    "yester": "yesteryear/Yesteryear-Regular.ttf", "oleo": "oleoscript/OleoScript-Bold.ttf", "anton": "anton/Anton-Regular.ttf",
    "gothic": "leaguegothic/LeagueGothic[wdth].ttf", "bebas": "bebasneue/BebasNeue-Regular.ttf", "road": "overpass/Overpass[wght].ttf",
    "stencil": "stardosstencil/StardosStencil-Bold.ttf", "stencil2": "sairastencilone/SairaStencilOne-Regular.ttf",
    "brush": "caveatbrush/CaveatBrush-Regular.ttf", "hand": "gochihand/GochiHand-Regular.ttf", "knewave": "knewave/Knewave-Regular.ttf",
    "bowlby": "bowlbyone/BowlbyOne-Regular.ttf", "holtwood": "holtwoodonesc/HoltwoodOneSC-Regular.ttf", "cinzel": "cinzel/Cinzel[wght].ttf",
    "passion": "passionone/PassionOne-Bold.ttf", "oswald": "oswald/Oswald[wght].ttf", "racing": "racingsansone/RacingSansOne-Regular.ttf",
    "playfair": "playfairdisplaysc/PlayfairDisplaySC-Black.ttf",
}
_fc = {}


def font(name, size):
    k = (name, int(size))
    if k not in _fc:
        f = ImageFont.truetype(os.path.join(FONTS, F[name]), max(4, int(size)))
        if name in ("road", "oswald", "cinzel"):
            try:
                f.set_variation_by_axes([{"road": 800, "oswald": 600, "cinzel": 700}[name]])
            except Exception:
                pass
        _fc[k] = f
    return _fc[k]


def rgb(h):
    if isinstance(h, str):
        h = h.lstrip("#")
        return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
    return np.array(h, np.float32)


def noise(w, h, cell, seed, octaves=4, stretch=(1.0, 1.0), norm=True):
    """Smooth noise, 0..1 around 0.5."""
    r = np.random.default_rng(seed)
    out, amp, tot = np.zeros((h, w), np.float32), 1.0, 0.0
    for _ in range(octaves):
        cw, ch = max(2, int(w / (cell * stretch[0])) + 2), max(2, int(h / (cell * stretch[1])) + 2)
        g = Image.fromarray(r.random((ch, cw)).astype(np.float32))
        out += amp * np.asarray(g.resize((w, h), Image.BICUBIC))
        tot += amp
        amp *= 0.55
        cell = max(1.0, cell / 2)
    out /= tot
    if norm:
        out = np.clip(0.5 + (out - out.mean()) / (out.std() + 1e-6) * 0.18, 0, 1)
    return out


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Sign:
    def __init__(s, w, h, base="#d8d0bc", seed=1):
        s.w, s.h, s.seed = w, h, seed
        s.im = np.ones((h, w, 3), np.float32) * rgb(base)
        s.k = 0
        s.wob = 1.0
        s.marks = {}            # name: [letter, middle x, middle y, width, height] in pixels
        s._boxes = []
        s.points = []           # bolts and other places where rust starts: (x, y, strength)
        s.keep = np.zeros((h, w), np.float32)   # lettering, flakes off less so that it stays readable
        s.cov = np.zeros((h, w), np.float32)    # painted so far; becomes the alpha of a decal

    def sd(s):
        s.k += 1
        return s.seed * 1000 + s.k

    # -------- masks
    def blank(s):
        return Image.new("L", (s.w * SS, s.h * SS), 0)

    def arr(s, m):
        return np.asarray(m.resize((s.w, s.h), Image.LANCZOS), np.float32) / 255

    def paint(s, m, col, op=0.96, brush=0.10, wob=None, stretch=(9, 1)):
        """Fill a mask with paint: uneven edge, brush marks, thin places."""
        a = s.arr(m) if isinstance(m, Image.Image) else m
        wob = s.wob if wob is None else wob
        if wob > 0:
            dx = (noise(s.w, s.h, 26, s.sd(), 2) - 0.5) * 7 * wob
            dy = (noise(s.w, s.h, 26, s.sd(), 2) - 0.5) * 7 * wob
            yy, xx = np.mgrid[0:s.h, 0:s.w].astype(np.float32)
            a = ndi.map_coordinates(a, [yy + dy, xx + dx], order=1, mode="nearest")
        b = noise(s.w, s.h, 7, s.sd(), 3, stretch)
        c = rgb(col) * (1 + (b[..., None] - 0.5) * brush * 2.2)
        s.cov = np.maximum(s.cov, a)
        thin = 1 - np.clip((b - 0.66) * 2.5, 0, 1) * brush * 2.5
        a = (a * op * thin)[..., None]
        s.im = s.im * (1 - a) + np.clip(c, 0, 1) * a

    def draw(s, fn, col, **k):
        """fn(draw, scale) draws white on black."""
        m = s.blank()
        fn(ImageDraw.Draw(m), SS)
        s.paint(m, col, **k)
        return m

    def text_mask(s, t, x, y, size, f="alfa", anchor="mm", track=0.0, jitter=0.0, slant=0.0, arc=0.0, sx=1.0, stroke=0):
        """One line of letters set by hand. arc = rise of the middle in pixels."""
        fo = font(f, size * SS)
        adv, X = [], 0.0
        for i, ch in enumerate(t):
            adv.append(X)
            nx = t[i + 1] if i + 1 < len(t) else ""
            X += (fo.getlength(ch + nx) - fo.getlength(nx) if nx else fo.getlength(ch)) + track * size * SS
        X -= track * size * SS
        W = X * sx
        bb = fo.getbbox("H")
        cap, top = bb[3] - bb[1], bb[1]
        ox = x * SS - {"l": 0, "m": W / 2, "r": W}[anchor[0]]
        oy = y * SS - {"t": 0, "m": cap / 2, "b": cap}[anchor[1]]
        r = np.random.default_rng(s.sd())
        m = s.blank()
        s._boxes = []
        for i, ch in enumerate(t):
            if ch == " ":
                continue
            wd = fo.getlength(ch)
            pad = int(size * SS * 0.5)
            g = Image.new("L", (int(wd) + 2 * pad, int(size * SS * 1.7) + 2 * pad), 0)
            ImageDraw.Draw(g).text((pad, pad), ch, font=fo, fill=255, stroke_width=int(stroke * SS))
            if sx != 1.0:
                g = g.resize((max(1, int(g.width * sx)), g.height), Image.LANCZOS)
            px = ox + adv[i] * sx - pad * sx
            py = oy - top - pad
            u = ((adv[i] + wd / 2) * sx / max(W, 1)) * 2 - 1
            ang = r.uniform(-1, 1) * jitter * 1.4
            if arc:
                py -= arc * SS * (1 - u * u)
                ang += math.degrees(math.atan2(-2 * u * arc * SS, W / 2)) * -1 * -1
                ang = ang if arc else 0
            py += r.uniform(-1, 1) * jitter * size * SS * 0.012
            if ang:
                g = g.rotate(ang, Image.BICUBIC)
            if slant:
                g = g.transform(g.size, Image.AFFINE, (1, slant, -slant * g.height / 2, 0, 1, 0), Image.BICUBIC)
            tmp = Image.new("L", m.size, 0)
            tmp.paste(g, (int(px), int(py)))
            q = g.getbbox()
            if q:
                s._boxes.append([ch, (int(px) + (q[0] + q[2]) / 2) / SS, (int(py) + (q[1] + q[3]) / 2) / SS, (q[2] - q[0]) / SS, (q[3] - q[1]) / SS])
            m = ImageChops.lighter(m, tmp)
        return m

    def width(s, t, size, f, track=0.0):
        return (font(f, size * SS).getlength(t) + track * size * SS * (len(t) - 1)) / SS

    def fit(s, t, f, maxw, maxh, track=0.0):
        """Largest size at which a line fits; maxh counts capital height."""
        size = 100.0
        bb = font(f, 200).getbbox("H")
        cap = (bb[3] - bb[1]) / 200
        return min(maxw / (s.width(t, size, f, track) / size), maxh / cap)

    def text(s, t, x, y, size=None, f="alfa", col="#201c18", box=None, shadow=None, sh=(5, 5), outline=None, ow=3, op=0.96, brush=0.10,
             anchor="mm", track=0.0, jitter=0.6, slant=0.0, arc=0.0, sx=1.0, wob=None, mark=None):
        """Paint a line. box = (w, h) to fit into. shadow: sign writer's block shade in the direction sh."""
        if box:
            size = s.fit(t, f, box[0], box[1], track) if size is None else min(size, s.fit(t, f, box[0], box[1], track))
        m = s.text_mask(t, x, y, size, f, anchor, track, jitter, slant, arc, sx)
        if mark:
            s.marks.setdefault(mark, []).extend([[b[0]] + [round(q, 1) for q in b[1:]] for b in s._boxes])
        if shadow:
            q = m
            n = max(abs(sh[0]), abs(sh[1])) * SS // 2
            for i in range(1, int(n) + 1):
                q = ImageChops.lighter(q, ImageChops.offset(m, int(sh[0] * SS * i / n), int(sh[1] * SS * i / n)))
            s.paint(q, shadow, op, brush, wob)
        if outline:
            q = m.filter(ImageFilter.MaxFilter(int(ow * SS) // 2 * 2 + 1))
            s.paint(q, outline, op, brush, wob)
        s.paint(m, col, op, brush, wob)
        s.keep = np.maximum(s.keep, np.clip(ndi.gaussian_filter(s.arr(m), max(2.0, size * 0.10)) * 1.6, 0, 1) * (1.0 if size < 60 else 0.7))
        return size

    # -------- surfaces
    def planks(s, n, seam="#2a221a", vertical=False, grain=0.16):
        """Turn the background into painted boards."""
        L = s.w if vertical else s.h
        g = noise(s.w, s.h, 5, s.sd(), 4, (1, 22) if vertical else (22, 1))
        s.im *= (1 + (g[..., None] - 0.5) * grain * 2)
        r = np.random.default_rng(s.sd())
        t = np.arange(L, dtype=np.float32)
        sh = np.zeros(L, np.float32)
        s.seams = []
        for i in range(n):
            a, b = L * i / n, L * (i + 1) / n
            tone = r.uniform(-0.07, 0.07)
            q = (t >= a) & (t < b)
            if vertical:
                s.im[:, q] *= 1 + tone
            else:
                s.im[q] *= 1 + tone
            if i:
                s.seams.append(a)
                sh = np.maximum(sh, np.exp(-((t - a) / 1.7) ** 2))
        sh = sh[None, :, None] if vertical else sh[:, None, None]
        s._seam = (sh, rgb(seam))
        s.im = s.im * (1 - sh * 0.85) + rgb(seam) * sh * 0.85

    def reseam(s):
        """Lay the board gaps over the finished lettering."""
        sh, c = s._seam
        s.im = s.im * (1 - sh * 0.85) + c * sh * 0.85

    def panels(s, nx, ny, line=0.35, w=1.0):
        """Joints between metal sheets or poster sheets."""
        for i in range(1, nx):
            x = int(s.w * i / nx)
            s.im[:, x:x + int(1 + w)] *= 1 - line
            s.im[:, x + int(1 + w):x + int(2 + 2 * w)] *= 1 + line * 0.35
        for j in range(1, ny):
            y = int(s.h * j / ny)
            s.im[y:y + int(1 + w)] *= 1 - line
            s.im[y + int(1 + w):y + int(2 + 2 * w)] *= 1 + line * 0.35

    def bolts(s, pts, r=5.0, col="#6d655a", rust=0.8):
        for x, y in pts:
            yy, xx = np.mgrid[0:s.h, 0:s.w]
            d = np.hypot(xx - x, yy - y)
            a = sstep(r + 0.8, r - 0.8, d)[..., None]
            lit = 0.75 + 0.5 * sstep(-r, r, (x - xx) + (y - yy))[..., None]
            ring = np.exp(-((d - r - 1.2) / 1.6) ** 2)[..., None]
            s.im = s.im * (1 - ring * 0.5)
            s.im = s.im * (1 - a) + np.clip(rgb(col) * lit, 0, 1) * a
            s.points.append((x, y + r, rust))

    def corners(s, m=14, **k):
        s.bolts([(m, m), (s.w - m, m), (m, s.h - m), (s.w - m, s.h - m)], **k)

    # -------- time passes
    def fade(s, k=0.35, to="#d9cfb8", desat=0.35, top=0.5):
        """Sun: colours go pale, reds first, most at the top."""
        yy = np.linspace(1, 0, s.h, dtype=np.float32)[:, None]
        q = np.clip(k * (1 - top + top * yy) * (0.6 + 0.8 * noise(s.w, s.h, 160, s.sd(), 3)), 0, 1)[..., None]
        g = s.im @ np.array([0.35, 0.52, 0.13], np.float32)
        s.im = s.im * (1 - q * desat) + g[..., None] * q * desat
        s.im = s.im * (1 - q) + rgb(to) * q

    def chips(s, amount=0.12, under="#6b4a33", bare="#8d8578", cell=46, seed=None, edge=0.35, dark=0.5, mask=None):
        """Paint flakes off where noise and edges say so; the rim is darker."""
        n = noise(s.w, s.h, cell, seed or s.sd(), 6)
        yy, xx = np.mgrid[0:s.h, 0:s.w].astype(np.float32)
        d = np.minimum(np.minimum(xx, s.w - xx), np.minimum(yy, s.h - yy)) / (0.12 * min(s.w, s.h))
        n = n + edge * 0.22 * np.exp(-d * 1.6)
        n = n - s.keep * 0.16
        if mask is not None:
            n = n + mask
        lv = np.quantile(n, 1 - amount)
        a = sstep(lv - 0.006, lv + 0.006, n)
        rim = np.clip(ndi.gaussian_filter(a, 3.2) * 1.5 - a, 0, 1)
        lit = np.clip(np.roll(a, 1, 0) - a, 0, 1)
        mixn = noise(s.w, s.h, 20, s.sd(), 5)
        u = rgb(under) * (0.75 + 0.5 * noise(s.w, s.h, 9, s.sd(), 4)[..., None])
        b = rgb(bare) * (0.85 + 0.3 * noise(s.w, s.h, 6, s.sd(), 3)[..., None])
        t = sstep(0.45, 0.62, mixn)[..., None]
        u = u * (1 - t) + b * t
        s.im = s.im * (1 - rim[..., None] * dark * 0.6)
        s.im = s.im * (1 - a[..., None]) + u * a[..., None]
        s.im = np.clip(s.im + lit[..., None] * 0.12, 0, 1)
        s._chip = a
        return a

    def rust(s, amount=0.6, col="#6e3a1c", length=0.35, extra=0.0):
        """Streaks that run down from bolts, holes and flaked places."""
        src = np.zeros((s.h, s.w), np.float32)
        r = np.random.default_rng(s.sd())
        for x, y, k in s.points:
            for _ in range(6):
                xx, yy = int(x + r.normal(0, 2.6)), int(np.clip(y + r.uniform(-1, 3), 0, s.h - 1))
                if 0 <= xx < s.w:
                    src[yy, xx] = max(src[yy, xx], k * r.uniform(0.4, 1.0))
        if extra and hasattr(s, "_chip"):
            low = np.clip(s._chip - np.roll(s._chip, -2, 0), 0, 1) * (r.random((s.h, s.w)) < 0.06 * extra)
            src = np.maximum(src, low * 0.7)
        src = ndi.gaussian_filter(src, (0.4, 0.9)) * 2.4
        dec = np.exp(-1 / (length * s.h * (0.25 + 1.5 * noise(s.w, 1, 9, s.sd(), 2)[0] ** 2)))
        out = np.zeros_like(src)
        cur = np.zeros(s.w, np.float32)
        for y in range(s.h):
            cur = np.maximum(cur * dec, src[y])
            out[y] = cur
        out = ndi.gaussian_filter(out, (2.0, 0.7)) * (0.55 + 0.9 * noise(s.w, s.h, 14, s.sd(), 4, (0.4, 6)))
        a = np.clip(out * amount * 1.5, 0, 0.92)[..., None]
        s.im = s.im * (1 - a) + rgb(col) * (0.8 + 0.4 * noise(s.w, s.h, 8, s.sd(), 3)[..., None]) * a

    def bullets(s, n=6, r=5.0, area=(0.05, 0.08, 0.95, 0.92), at=None, wood=False):
        rr = np.random.default_rng(s.sd())
        yy, xx = np.mgrid[0:s.h, 0:s.w].astype(np.float32)
        P = at or []
        tries = 0
        while len(P) < n:
            cx, cy = rr.uniform(area[0], area[2]) * s.w, rr.uniform(area[1], area[3]) * s.h
            tries += 1
            if tries < 60 and s.keep[int(cy), int(cx)] > 0.95:      # small print survives
                continue
            for _ in range(rr.integers(1, 3)):
                P.append((cx + rr.normal(0, s.w * 0.02), cy + rr.normal(0, s.w * 0.02)))
        for x, y in P[:n]:
            q = r * rr.uniform(0.75, 1.3)
            R = int(q * 7)
            y0, y1, x0, x1 = max(0, int(y - R)), min(s.h, int(y + R)), max(0, int(x - R)), min(s.w, int(x + R))
            if y1 <= y0 or x1 <= x0:
                continue
            Yy, Xx = yy[y0:y1, x0:x1] - y, xx[y0:y1, x0:x1] - x
            d = np.hypot(Xx, Yy)
            a = np.arctan2(Yy, Xx)
            w = 1 + 0.22 * np.sin(a * 3 + rr.uniform(0, 6)) + 0.16 * np.sin(a * 7 + rr.uniform(0, 6)) + 0.1 * np.sin(a * 13)
            halo = np.exp(-(d / (q * 2.9)) ** 2)[..., None] * 0.65
            crater = sstep(q * 1.75 * w, q * 1.45 * w, d)[..., None]
            hole = sstep(q * 1.08 * (0.6 + 0.4 * w), q * 0.88 * (0.6 + 0.4 * w), d)[..., None]
            lit = (0.55 + 0.45 * np.clip((Xx + Yy) / (q * 2), -1, 1))[..., None]
            p = s.im[y0:y1, x0:x1]
            p = p * (1 - halo) + rgb("#5b2f18") * halo
            p = p * (1 - crater) + rgb("#7a6248" if wood else "#9a9488") * (0.45 + 0.75 * lit) * crater
            p = p * (1 - hole) + rgb("#0d0a08") * hole
            s.im[y0:y1, x0:x1] = p
            if not wood:
                s.points.append((x, y + q, 0.9))

    def grime(s, k=0.35, col="#4b3a28", bottom=0.5, edges=0.5):
        yy, xx = np.mgrid[0:s.h, 0:s.w].astype(np.float32)
        d = np.minimum(np.minimum(xx, s.w - xx), np.minimum(yy, s.h - yy)) / min(s.w, s.h)
        g = edges * np.exp(-d * 14) + bottom * np.clip((yy / s.h - 0.62) / 0.38, 0, 1) ** 2
        g = g * (0.4 + 1.2 * noise(s.w, s.h, 40, s.sd(), 5)) + 0.22 * noise(s.w, s.h, 90, s.sd(), 5)
        drip = noise(s.w, s.h, 10, s.sd(), 4, (0.5, 14))
        g = np.clip(g + (drip - 0.5) * 0.35, 0, 1) * k
        s.im = s.im * (1 - g[..., None]) + s.im * rgb(col) * 1.5 * g[..., None]

    def scratches(s, n=14, col=None, op=0.35):
        r = np.random.default_rng(s.sd())
        m = s.blank()
        d = ImageDraw.Draw(m)
        for _ in range(n):
            x, y, a, L = r.uniform(0, s.w), r.uniform(0, s.h), r.uniform(-0.5, 0.5) + (r.random() < 0.3) * 1.4, r.uniform(20, 160)
            d.line([(x * SS, y * SS), ((x + L * math.cos(a)) * SS, (y + L * math.sin(a)) * SS)], fill=int(r.uniform(90, 255)), width=int(r.integers(1, 3)))
        s.paint(m, col or "#b9b0a0", op, 0.3, 0.3)

    def peel(s, under, amount=0.12, cell=150, seed=None, where=None, curl=True, stretch=(1.0, 1.0)):
        """Poster paper that came off in sheets: shows `under` (array or colour) with a torn white edge and a shadow."""
        n = noise(s.w, s.h, cell, seed or s.sd(), 5, stretch)
        if where is not None:
            n = n + where
        lv = np.quantile(n, 1 - amount)
        a = sstep(lv - 0.003, lv + 0.003, n)
        torn = np.clip(sstep(lv - 0.022, lv - 0.012, n + (noise(s.w, s.h, 7, s.sd(), 3) - 0.5) * 0.03) - a, 0, 1)
        u = under if isinstance(under, np.ndarray) and under.ndim == 3 else np.ones_like(s.im) * rgb(under)
        sh = np.clip(ndi.shift(ndi.gaussian_filter(1 - a, 3), (4, 4), mode="nearest"), 0, 1)
        u = u * (1 - 0.5 * sh[..., None])
        s.im = s.im * (1 - torn[..., None] * 0.85) + rgb("#ddd6c6") * torn[..., None] * 0.85
        s.im = s.im * (1 - a[..., None]) + u * a[..., None]
        return a

    def halftone(s, m, col, cell=6, ang=30, op=0.9):
        """Printed dots; m = grey picture 0..1 (1 = full ink)."""
        yy, xx = np.mgrid[0:s.h, 0:s.w].astype(np.float32)
        a = math.radians(ang)
        u, v = (xx * math.cos(a) + yy * math.sin(a)) / cell, (-xx * math.sin(a) + yy * math.cos(a)) / cell
        d = np.hypot(u - np.round(u), v - np.round(v))
        t = sstep(0.0, 0.14, np.sqrt(np.clip(m, 0, 1)) * 0.72 - d)
        s.paint(t, col, op, 0.05, 0)

    def dust(s, k=0.10, col="#b89a72"):
        n = noise(s.w, s.h, 60, s.sd(), 6)
        a = (np.clip(n - 0.35, 0, 1) * 1.5 * k)[..., None]
        s.im = s.im * (1 - a) + rgb(col) * a

    def soften(s, r=0.45):
        for c in range(3):
            s.im[..., c] = ndi.gaussian_filter(s.im[..., c], r)

    def grain(s, k=0.03):
        r = np.random.default_rng(s.sd())
        s.im *= 1 + (r.random((s.h, s.w, 1)).astype(np.float32) - 0.5) * 2 * k

    def decal(s, flake=0.16, cell=26, thin=0.35):
        """Letters painted straight on steel or wood: whatever was not painted, or fell off, becomes transparent."""
        n = noise(s.w, s.h, cell, s.sd(), 6)
        m = s.cov > 0.5
        lv = np.quantile(n[m], 1 - flake) if m.any() else 1.0
        a = s.cov * (1 - sstep(lv - 0.012, lv + 0.012, n))
        a *= 1 - thin * sstep(0.62, 0.8, noise(s.w, s.h, 5, s.sd(), 3, (9, 1)))
        s.alpha = np.clip(a, 0, 1)
        # colour under the soft edge comes from the nearest solid paint, so that no halo shows
        i = ndi.distance_transform_edt(s.alpha < 0.75, return_distances=False, return_indices=True)
        s.im = s.im[i[0], i[1]]

    def save(s, name):
        os.makedirs(OUT, exist_ok=True)
        s.soften()
        s.grain()
        a = (np.clip(s.im, 0.012, 0.93) * 255).astype(np.uint8)
        if hasattr(s, "alpha"):
            a = np.dstack([a, (np.clip(s.alpha, 0, 1) * 255).astype(np.uint8)])
        Image.fromarray(a).save(os.path.join(OUT, name + ".png"), optimize=True)
        if s.marks:
            f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sign_marks.json")
            d = json.load(open(f)) if os.path.exists(f) else {}
            d[name] = {"size": [s.w, s.h], **s.marks}
            with open(f, "w", newline="\n") as o:
                json.dump(d, o, indent=1, sort_keys=True)
        print("SIGN", name, s.w, s.h)


def poly(pts):
    return lambda d, k: d.polygon([(x * k, y * k) for x, y in pts], fill=255)


def ellipse(x, y, rx, ry):
    return lambda d, k: d.ellipse([(x - rx) * k, (y - ry) * k, (x + rx) * k, (y + ry) * k], fill=255)


def rrect(x0, y0, x1, y1, r):
    return lambda d, k: d.rounded_rectangle([x0 * k, y0 * k, x1 * k, y1 * k], r * k, fill=255)


def frame(x0, y0, x1, y1, r, w):
    return lambda d, k: d.rounded_rectangle([x0 * k, y0 * k, x1 * k, y1 * k], r * k, outline=255, width=int(w * k))


def line(pts, w):
    return lambda d, k: d.line([(x * k, y * k) for x, y in pts], fill=255, width=int(w * k), joint="curve")


def star(cx, cy, R, r=None, n=5, a0=-90):
    r = r or R * 0.4
    out = []
    for i in range(2 * n):
        a = math.radians(a0 + 180 * i / n)
        q = R if i % 2 == 0 else r
        out.append((cx + q * math.cos(a), cy + q * math.sin(a)))
    return poly(out)


def rays(cx, cy, R, n, a0=0.0):
    def f(d, k):
        for i in range(n):
            a, b = math.radians(a0 + 360 * i / n), math.radians(a0 + 360 * (i + 0.5) / n)
            d.polygon([(cx * k, cy * k), ((cx + R * math.cos(a)) * k, (cy + R * math.sin(a)) * k), ((cx + R * math.cos(b)) * k, (cy + R * math.sin(b)) * k)], fill=255)
    return f


def bez(p0, p1, p2, p3, n=16):
    return [tuple((1 - t) ** 3 * p0[i] + 3 * (1 - t) ** 2 * t * p1[i] + 3 * (1 - t) * t * t * p2[i] + t ** 3 * p3[i] for i in (0, 1))
            for t in np.linspace(0, 1, n)]


SIGN = {}


def sign(fn):
    SIGN[fn.__name__] = fn
    return fn


def enamel(s, chips=0.05, rust=0.7, fade=0.3, bul=5, grime=0.4, r=5.0, extra=0.6, cell=40):
    """Usual fate of a painted steel sign."""
    s.fade(fade)
    s.chips(chips, "#5a321c", "#77706a", cell)
    s.scratches(10)
    s.bullets(bul, r)
    s.rust(rust, extra=extra)
    s.grime(grime)
    s.dust(0.12)


# ------------------------------------------------------------------ the town

@sign
def earls_gas():
    s = Sign(1024, 300, "#a8281a", 3)
    s.panels(4, 1, 0.3)
    s.draw(frame(14, 14, 1010, 286, 26, 9), "#e6d9b8")
    s.draw(frame(30, 30, 994, 270, 18, 3), "#e6d9b8")
    s.text("EARL'S", 260, 104, f="rye", col="#f0e4c4", box=(390, 105), shadow="#241210", sh=(8, 8), jitter=0.8)
    s.text("GAS & GUNS", 512, 210, f="rye", col="#eec04a", box=(820, 76), shadow="#241210", sh=(7, 7), jitter=0.8, track=0.02)
    s.draw(star(560, 104, 44), "#eec04a")
    s.text("SERVICE WITH", 760, 82, f="oleo", col="#f0e4c4", box=(300, 34), jitter=0.8)
    s.text("A LIMP", 760, 130, f="oleo", col="#f0e4c4", box=(300, 34), jitter=0.8)
    s.draw(line([(640, 158), (880, 154)], 4), "#eec04a")
    s.bolts([(256 * i + d, y) for i in range(4) for d in (22, 236) for y in (22, 278)], 5)
    enamel(s, 0.07, 0.8, 0.34, 9)
    s.save("earls_gas")


@sign
def earl_plaque():
    s = Sign(1024, 512, "#54401f", 5)
    n = noise(1024, 512, 30, 9, 6)
    s.im *= (0.75 + 0.5 * n[..., None])

    def raised(m, d=3):
        a = s.arr(m)
        lit = ndi.shift(a, (d, d), mode="nearest")
        s.im *= 1 - 0.7 * np.clip(ndi.gaussian_filter(lit, 1.2) - a, 0, 1)[..., None]
        s.im = s.im * (1 - a[..., None] * 0.86) + rgb("#dcb673") * (0.75 + 0.5 * noise(s.w, s.h, 12, s.sd(), 4)[..., None]) * a[..., None] * 0.86
        s.im = np.clip(s.im + 0.2 * np.clip(a - ndi.shift(a, (d * 0.6, d * 0.6), mode="nearest"), 0, 1)[..., None], 0, 1)
        s.keep = np.maximum(s.keep, a)
    m = s.blank()
    frame(20, 20, 1004, 492, 20, 10)(ImageDraw.Draw(m), SS)
    raised(m)
    raised(s.text_mask("BIG EARL, 1964", 512, 132, s.fit("BIG EARL, 1964", "playfair", 850, 92), "playfair"))
    m = s.blank()
    line([(200, 212), (824, 212)], 5)(ImageDraw.Draw(m), SS)
    raised(m)
    raised(s.text_mask("DO NOT CLIMB.", 512, 290, s.fit("DO NOT CLIMB.", "playfair", 700, 66), "playfair"))
    raised(s.text_mask("DO NOT FEED.", 512, 396, s.fit("DO NOT CLIMB.", "playfair", 700, 66), "playfair"))
    # verdigris in the low places
    v = np.clip(noise(1024, 512, 70, 21, 6) - 0.46, 0, 1) * 2.2
    yy = np.linspace(0.4, 1.0, 512)[:, None]
    v = (np.clip(v * yy, 0, 0.75) * (1 - 0.75 * s.keep))[..., None]
    s.im = s.im * (1 - v) + rgb("#5f8272") * (0.8 + 0.4 * n[..., None]) * v
    s.bolts([(52, 52), (972, 52), (52, 460), (972, 460)], 13, "#8d7444", 0.5)
    s.scratches(26, "#d0b070", 0.4)
    s.rust(0.5, "#33523f", 0.3)
    s.grime(0.6, "#33281a")
    s.save("earl_plaque")


@sign
def last_petrol():
    s = Sign(1024, 640, "#e2d6b6", 7)
    s.panels(3, 2, 0.28)
    s.draw(frame(16, 16, 1008, 624, 40, 14), "#a3261a")
    s.text("LAST PETROL", 512, 128, f="alfa", col="#a3261a", box=(880, 108), shadow="#241a14", sh=(7, 7))
    s.draw(rrect(60, 232, 964, 330, 12), "#22323c")
    s.text("UNTIL THE", 512, 281, f="oleo", col="#f0dfae", box=(560, 60), jitter=0.9)
    s.draw(star(140, 281, 30), "#e8b23a")
    s.draw(star(884, 281, 30), "#e8b23a")
    s.text("NEXT", 512, 412, f="alfa", col="#a3261a", box=(420, 96), shadow="#241a14", sh=(7, 7))
    s.text("PETROL", 512, 540, f="alfa", col="#a3261a", box=(760, 104), shadow="#241a14", sh=(7, 7))
    s.bolts([(x, y) for x in (36, 330, 352, 672, 694, 988) for y in (36, 308, 332, 604)], 6)
    enamel(s, 0.08, 0.85, 0.32, 11, r=6)
    s.save("last_petrol")


@sign
def petrol_prices():
    s = Sign(768, 400, "#ddd3b9", 9)
    for i, (n, p) in enumerate((("REGULAR", "29"), ("IRREGULAR", "31"), ("DON'T ASK", "4"))):
        y = 22 + i * 124
        s.draw(rrect(20, y, 748, y + 108, 8), "#1d2a33" if i != 1 else "#8f2217")
        s.text(n, 250, y + 54, f="anton", col="#ece2c6", box=(400, 46), track=0.03)
        s.text(p, 592, y + 54, f="alfa", col="#ece2c6", box=(150, 72))
        s.text("9", 700, y + 36, f="alfa", col="#ece2c6", box=(60, 30))
        s.draw(line([(676, y + 62), (722, y + 62)], 4), "#ece2c6")
        s.text("10", 700, y + 82, f="anton", col="#ece2c6", box=(60, 22))
    s.corners(12)
    enamel(s, 0.09, 0.8, 0.3, 4, r=6)
    s.save("petrol_prices")


@sign
def ice():
    s = Sign(640, 220, "#b9cfd4", 11)
    s.text("ICE", 320, 104, f="passion", col="#b3261c", box=(330, 118), shadow="#f0ede2", sh=(6, 6), track=0.08, outline="#f0ede2", ow=6)
    s.draw(poly([(60, 40)] + [(60 + i * 26, 60 + (i % 2) * (26 + 12 * (i % 3))) for i in range(21)] + [(580, 40), (580, 30), (60, 30)]), "#eef0ea")
    s.text("COLD, HARD AND NOT YOUR FRIEND", 320, 192, f="oswald", col="#22323c", box=(560, 20))
    s.corners(10, r=4)
    enamel(s, 0.10, 0.9, 0.34, 2, r=5)
    s.save("ice")


@sign
def pump_face():
    s = Sign(512, 480, "#c9bfa4", 13)
    s.draw(rrect(14, 14, 498, 466, 26), "#e4dabf")
    s.draw(rrect(40, 40, 472, 330, 10), "#17191a")
    for i, (lab, val) in enumerate((("THIS SALE $", "00.02"), ("GALLONS", "00.07"), ("CENTS PER GALLON", "29.9"))):
        y = 78 + i * 90
        s.text(lab, 58, y, f="oswald", col="#d7ccad", box=(180, 13), anchor="lm")
        s.draw(rrect(250, y - 30, 456, y + 30, 4), "#e6dfc8")
        for j, ch in enumerate(val):
            s.text(ch, 272 + j * 41, y, f="oswald", col="#1b1a18", box=(30, 36), wob=0.2)
        for j in range(1, 5):
            s.draw(line([(251 + j * 41, y - 30), (251 + j * 41, y + 30)], 2), "#6d6655")
    s.text("PAY EARL", 256, 372, f="alfa", col="#a3261a", box=(330, 36))
    s.text("HE KNOWS WHERE YOU PARK", 256, 428, f="oswald", col="#2b2a28", box=(360, 18))
    s.fade(0.25)
    s.chips(0.05, "#5a321c", "#77706a", 30)
    s.scratches(14)
    s.bullets(2, 7)
    s.rust(0.8, extra=0.7)
    s.grime(0.55)
    s.dust(0.2)
    s.save("pump_face")


@sign
def soda():
    s = Sign(448, 1000, "#9c2318", 15)
    s.draw(poly([(0, 330)] + bez((0, 330), (160, 200), (300, 470), (448, 330)) + [(448, 560)] + bez((448, 560), (300, 690), (160, 430), (0, 560))), "#e6dcc2")
    s.text("SODA", 224, 432, f="lobster", col="#9c2318", box=(330, 120), slant=0.0, jitter=1.0, arc=0)
    s.text("COLD", 224, 150, f="alfa", col="#e6dcc2", box=(320, 80), shadow="#3b0d08", sh=(6, 6))
    s.text("(WAS)", 224, 252, f="brush", col="#e6dcc2", box=(200, 46), jitter=1.5)
    s.draw(rrect(56, 640, 392, 900, 12), "#1b1c1c")
    for i, t in enumerate(("ORANGE", "BROWN", "OTHER BROWN", "FLAT")):
        s.draw(rrect(76, 662 + i * 58, 318, 706 + i * 58, 6), "#dfd5bb")
        s.text(t, 197, 684 + i * 58, f="oswald", col="#5b1a12", box=(210, 22))
        s.draw(ellipse(355, 684 + i * 58, 15, 15), "#a8a49a")
    s.text("10 CENTS. NO CHANGE. EVER.", 224, 948, f="oswald", col="#e6dcc2", box=(370, 20))
    s.fade(0.3)
    s.chips(0.08, "#4c2a18", "#807a72", 40)
    s.scratches(20)
    s.bullets(3, 8)
    s.rust(0.8, extra=0.8)
    s.grime(0.5)
    s.dust(0.15)
    s.save("soda")


@sign
def garage():
    s = Sign(896, 180, "#d9ceb2", 17)
    s.planks(3)
    s.text("REPAIRS & REGRETS", 448, 74, f="rye", col="#7d1d14", box=(800, 62), shadow="#c9a24a", sh=(4, 4), jitter=1.0)
    s.text("IF WE CAN'T FIX IT, IT WAS ALREADY DEAD", 448, 146, f="oswald", col="#2a2622", box=(760, 20))
    s.reseam()
    s.fade(0.35)
    s.chips(0.13, "#5b4836", "#8b7a64", 50)
    s.bullets(3, 5, wood=True)
    s.grime(0.45)
    s.save("garage")


@sign
def no_smoking():
    s = Sign(384, 512, "#e2d8be", 19)
    s.draw(rrect(16, 16, 368, 160, 6), "#a3261a")
    s.text("NO SMOKING", 192, 88, f="anton", col="#eee4c8", box=(310, 62))
    s.text("NEAR THE PUMPS.", 192, 214, f="oswald", col="#25211d", box=(300, 28))
    s.text("OR ON THEM.", 192, 278, f="oswald", col="#25211d", box=(300, 28))
    s.text("OR AS THEM.", 192, 342, f="oswald", col="#25211d", box=(300, 28))
    s.text("that means you, Kevin", 192, 440, f="hand", col="#2a3f6b", box=(310, 34), jitter=1.5)
    s.corners(14, r=5)
    enamel(s, 0.07, 0.9, 0.3, 2, r=7)
    s.save("no_smoking")


@sign
def eat():
    s = Sign(560, 1024, "#8f2418", 21)
    s.draw(frame(18, 18, 542, 1006, 44, 12), "#e9ddbc")
    for i, ch in enumerate("EAT"):
        s.text(ch, 280, 190 + i * 320, f="alfa", col="#f0e4c0", box=(330, 205), shadow="#23100c", sh=(12, 12), mark="eat")
    s.bolts([(44, 44), (516, 44), (44, 980), (516, 980), (44, 512), (516, 512)], 8)
    enamel(s, 0.08, 0.9, 0.34, 7, r=8)
    s.save("eat")


@sign
def not_here():
    s = Sign(768, 230, "#e0d5b8", 23)
    s.planks(2)
    s.text("NOT HERE", 384, 116, f="brush", col="#1f1c19", box=(640, 118), jitter=2.2, brush=0.2)
    s.reseam()
    s.fade(0.22)
    s.chips(0.07, "#5b4836", "#8b7a64", 40)
    s.bullets(2, 6, wood=True)
    s.grime(0.45)
    s.save("not_here")


@sign
def diner_menu():
    s = Sign(640, 480, "#1e211f", 25)
    n = noise(640, 480, 60, 5, 5)
    s.im = s.im * (1 + 0.5 * (n[..., None] - 0.4))
    s.text("TODAY'S SPECIAL", 320, 74, f="brush", col="#e6e2d6", box=(520, 50), jitter=1.5, op=0.85, brush=0.35)
    s.draw(line([(80, 118), (560, 112)], 4), "#d8d2c0", op=0.7)
    s.text("YESTERDAY'S SPECIAL", 320, 180, f="hand", col="#e8d9a0", box=(540, 44), jitter=1.5, op=0.85, brush=0.35)
    s.text("EGGS ............ HAD THEM", 320, 270, f="hand", col="#dcd8cc", box=(500, 30), jitter=1.5, op=0.8, brush=0.35)
    s.text("PIE ............. ASK DALE", 320, 336, f="hand", col="#dcd8cc", box=(500, 30), jitter=1.5, op=0.8, brush=0.35)
    s.text("COFFEE ........ WARM-ISH", 320, 402, f="hand", col="#dcd8cc", box=(500, 30), jitter=1.5, op=0.8, brush=0.35)
    s.grime(0.4)
    s.dust(0.4, "#9a9384")
    s.scratches(20, "#cfcabb", 0.25)
    s.save("diner_menu")


@sign
def diner_band():
    s = Sign(1024, 84, "#8c2317", 26)
    s.panels(3, 1, 0.3)
    s.text("FOOD, TECHNICALLY", 512, 42, f="yester", col="#efe3c3", box=(620, 46), size=74, shadow="#2a0d08", sh=(3, 3), jitter=0.4)
    s.draw(line([(30, 42), (200, 42)], 4), "#efe3c3")
    s.draw(line([(824, 42), (994, 42)], 4), "#efe3c3")
    enamel(s, 0.05, 0.6, 0.3, 2, r=4, grime=0.35)
    s.save("diner_band")


@sign
def motel():
    s = Sign(800, 1000, "#24505a", 27)
    s.panels(2, 3, 0.3)
    s.draw(frame(16, 16, 784, 984, 30, 12), "#e6dab8")
    s.text("MOTEL", 400, 156, f="bowlby", col="#efe3c1", box=(640, 142), shadow="#0e2126", sh=(10, 10), mark="motel")
    s.draw(ellipse(400, 452, 222, 178), "#b02a1c")
    s.draw(ellipse(400, 452, 204, 161), "#e8b03c")
    s.text("5", 334, 452, f="alfa", col="#a3261a", box=(200, 216), shadow="#3a100b", sh=(8, 8))
    s.text("1", 446, 400, f="alfa", col="#a3261a", box=(80, 84))
    s.text("2", 502, 506, f="alfa", col="#a3261a", box=(80, 84))
    s.draw(line([(436, 512), (512, 392)], 10), "#a3261a")
    s.draw(rrect(60, 682, 740, 800, 10), "#141a1c")
    s.text("NO", 168, 741, f="bebas", col="#ff8a6a", box=(130, 78), track=0.10, mark="no1")
    s.text("VACANCY", 476, 741, f="bebas", col="#ff8a6a", box=(440, 78), track=0.10, mark="vacancy")
    s.draw(rrect(60, 830, 740, 948, 10), "#141a1c")
    s.text("NO", 184, 889, f="bebas", col="#ff8a6a", box=(130, 78), track=0.10, mark="no2")
    s.text("REASON", 484, 889, f="bebas", col="#ff8a6a", box=(400, 78), track=0.10, mark="reason")
    s.bolts([(x, y) for x in (38, 380, 420, 762) for y in (38, 320, 346, 650, 676, 962)], 6)
    enamel(s, 0.07, 0.85, 0.3, 8, r=7)
    s.save("motel")


@sign
def motel_numbers():
    """4 x 4 small door plates: 1..12 with a 5 1/2, then OFFICE, ICE, LINEN, NO."""
    s = Sign(768, 768, "#2b2420", 29)
    names = ["1", "2", "3", "4", "5", "5h", "6", "7", "8", "9", "10", "11", "OFFICE", "LINEN", "ICE", "NO"]
    for i, t in enumerate(names):
        x, y = (i % 4) * 192, (i // 4) * 192
        s.draw(rrect(x + 5, y + 5, x + 187, y + 187, 10), "#2f2a24" if i < 12 else "#d5c9a9", wob=0)
        s.draw(frame(x + 14, y + 14, x + 178, y + 178, 8, 4), "#b9975a" if i < 12 else "#7d1d14", wob=0.3)
        cx, cy = x + 96, y + 96
        if t == "5h":
            s.text("5", cx - 26, cy, f="alfa", col="#cda85f", box=(80, 92), wob=0.3)
            s.text("1", cx + 26, cy - 24, f="alfa", col="#cda85f", box=(34, 34), wob=0.3)
            s.text("2", cx + 48, cy + 26, f="alfa", col="#cda85f", box=(34, 34), wob=0.3)
            s.draw(line([(cx + 16, cy + 24), (cx + 58, cy - 22)], 5), "#cda85f")
        else:
            s.text(t, cx, cy, f="alfa", col="#cda85f" if i < 12 else "#7d1d14", box=(136, 92 if i < 12 else 40), wob=0.3)
    s.chips(0.05, "#5a4632", "#8a7a5c", 26)
    s.scratches(40)
    s.grime(0.3, edges=0.0)
    s.dust(0.18)
    s.save("motel_numbers")


@sign
def motel_office():
    s = Sign(768, 300, "#d9cfb2", 31)
    s.planks(3)
    s.text("OFFICE", 384, 104, f="lobster", col="#7d1d14", box=(420, 92), shadow="#c9a24a", sh=(4, 4))
    s.text("RING BELL. WAIT. RECONSIDER.", 384, 228, f="oswald", col="#29231e", box=(640, 34))
    s.reseam()
    s.fade(0.3)
    s.chips(0.12, "#5b4836", "#8b7a64", 50)
    s.bullets(2, 6, wood=True)
    s.grime(0.45)
    s.save("motel_office")


@sign
def pool_rules():
    s = Sign(480, 640, "#dfe3da", 33)
    s.draw(rrect(16, 16, 464, 128, 6), "#1f5566")
    s.text("POOL RULES", 240, 72, f="anton", col="#ece8d8", box=(390, 56), track=0.02)
    for i, t in enumerate(("1. NO RUNNING", "2. NO DIVING", "3. NO LIFEGUARD", "4. NO WATER", "5. NO RAMPS")):
        s.text(t, 48, 190 + i * 74, f="oswald", col="#22282a", box=(380, 34), size=60, anchor="lm")
    s.draw(line([(44, 486), (300, 482)], 7), "#a3261a", op=0.9)
    s.draw(line([(48, 474), (290, 496)], 5), "#a3261a", op=0.9)
    s.text("The Management (Dale)", 240, 590, f="yester", col="#22282a", box=(330, 24))
    s.corners(14, r=6)
    enamel(s, 0.08, 0.9, 0.3, 4, r=7)
    s.save("pool_rules")


@sign
def pool_depth():
    """2 x 2: DEEP | 12 FT / LESS DEEP | 7 FT, black on small white tiles."""
    s = Sign(1024, 256, "#c9cfc6", 35)
    for i, t in enumerate(("DEEP", "12 FT", "LESS DEEP", "7 FT")):
        x, y = (i % 2) * 512, (i // 2) * 128
        s.text(t, x + 256, y + 64, f="anton", col="#1c2426", box=(420, 74), track=0.05, wob=0.4)
    g = np.ones((256, 1024), np.float32)
    g[::32] = 0.55
    g[1::32] = 0.7
    g[:, ::32] = 0.55
    g[:, 1::32] = 0.7
    s.im *= g[..., None]
    r = np.random.default_rng(4)
    t = r.random((8, 32)) * 0.16 + 0.88
    s.im *= np.kron(t, np.ones((32, 32)))[..., None]
    s.chips(0.05, "#7f7a6c", "#a39c8b", 24)
    s.grime(0.5, edges=0.0)
    s.save("pool_depth")


@sign
def chapel_notice():
    s = Sign(1024, 720, "#151817", 37)
    s.im *= 1 + 0.4 * (noise(1024, 720, 80, 3, 4)[..., None] - 0.5)
    s.draw(frame(14, 14, 1010, 706, 6, 16), "#d9d0b9")
    s.text("OUR LADY OF", 512, 98, f="playfair", col="#ebe4d0", box=(560, 50), track=0.04)
    s.text("PERPETUAL PARKING", 512, 184, f="playfair", col="#ebe4d0", box=(890, 68), track=0.02)
    s.draw(line([(160, 244), (864, 244)], 4), "#d9d0b9")
    rows = ["SUNDAY MASS      10:00", "VALIDATION       11:00", "CONFESSION       BY PLATE NO.", "GOD IS LOVE.  2 HR MAX."]
    for i, t in enumerate(rows):
        # push-in letters, one of them always missing or crooked
        s.text(t, 130 if i < 3 else 512, 316 + i * 88, f="oswald", col="#ece6d6", size=62, anchor="lm" if i < 3 else "mm", jitter=2.2, track=0.05, wob=0.2)
        y = 316 + i * 88
        s.im[int(y - 40):int(y + 42):10] *= 0.9
    s.dust(0.3, "#a08d6c")
    s.scratches(26, "#c8c2b2", 0.25)
    s.chips(0.05, "#4f3d2c", "#8a7a64", 50)
    s.bullets(3, 7, wood=True)
    s.grime(0.4)
    s.save("chapel_notice")


@sign
def occupied():
    s = Sign(512, 256, "#d8ccb0", 39)
    s.text("OCCUPIED", 256, 96, f="brush", col="#7d1d14", box=(420, 78), jitter=2.0, brush=0.2)
    s.text("since 1964", 256, 192, f="hand", col="#2a2622", box=(260, 38), jitter=2.0)
    s.corners(14, r=5)
    enamel(s, 0.10, 0.9, 0.3, 2, r=6)
    s.save("occupied")


@sign
def tower():
    s = Sign(1024, 330, "#1d3f4a", 41)
    s.text("NOWHERE", 512, 122, f="holtwood", col="#1d3f4a", box=(980, 150), jitter=0.7, track=0.02)
    s.text("POP. DALE", 512, 270, f="alfa", col="#8f2418", box=(560, 74), jitter=1.0, track=0.04)
    s.fade(0.2, "#9aa39a")
    s.bullets(7, 5)
    s.rust(0.8, length=0.4, extra=0.0)
    s.decal(0.10, 30)
    s.save("tower")


@sign
def vane():
    s = Sign(768, 384, "#b7b2a2", 43)
    s.text("WIND NOT", 400, 120, f="alfa", col="#8f2418", box=(560, 84))
    s.text("INCLUDED", 400, 262, f="alfa", col="#8f2418", box=(560, 84))
    s.fade(0.35)
    s.chips(0.09, "#6b3a1e", "#8f8878", 40)
    s.bullets(7, 7)
    s.corners(16, r=6)
    s.rust(0.9, extra=1.0)
    s.grime(0.35)
    s.save("vane")


@sign
def beware():
    s = Sign(640, 440, "#ddd2b6", 45)
    s.text("BEWARE OF DOG.", 320, 84, f="stencil", col="#8f2418", box=(550, 62), jitter=1.0)
    s.text("DOG IS FINE.", 320, 208, f="brush", col="#25211d", box=(470, 66), jitter=2.0, brush=0.2)
    s.text("BEWARE OF DALE.", 320, 338, f="brush", col="#25211d", box=(560, 76), jitter=2.4, brush=0.2)
    s.draw(line([(66, 398), (580, 390)], 7), "#8f2418", op=0.9)
    s.corners(16, r=6)
    enamel(s, 0.09, 0.9, 0.3, 4, r=8)
    s.save("beware")


# ------------------------------------------------------------------ things to fly off

def poster(s, paper="#cbb994", peel=0.08, fade=0.3, nx=5, ny=2, bul=4, seed=None):
    """Printed sheets glued on boards: joints, torn places, sun."""
    s.panels(nx, ny, 0.18, 0.6)
    s.fade(fade)
    under = np.ones_like(s.im) * rgb("#8d7a5c") * (0.7 + 0.6 * noise(s.w, s.h, 6, s.sd(), 4, (1, 20))[..., None])
    keepn = -s.keep * 0.10
    s.peel(under, peel, 170, seed, where=keepn)
    s.scratches(8)
    s.bullets(bul, 5, wood=True)
    s.grime(0.4)
    s.dust(0.14)


def person(s, x, y, k, skin="#c98f6a", hair="#2a1c14", suit="#23262b", tie="#a3261a", smile=True):
    """Half length portrait in flat print colours, k = size."""
    P = lambda pts: [(x + a * k, y + b * k) for a, b in pts]
    s.draw(poly(P([(-1.35, 2.3), (-1.2, 1.25), (-0.5, 0.95), (0.5, 0.95), (1.2, 1.25), (1.35, 2.3)])), suit)
    s.draw(poly(P([(-0.42, 0.92), (0.0, 1.9), (0.42, 0.92)])), "#e6dcc4")
    s.draw(poly(P([(-0.12, 1.1), (0.12, 1.1), (0.19, 1.85), (0.0, 2.12), (-0.19, 1.85)])), tie)
    s.draw(poly(P([(-0.28, 0.55), (0.28, 0.55), (0.32, 1.05), (0.0, 1.22), (-0.32, 1.05)])), skin)
    s.draw(poly(P([(-0.55, 1.0), (-0.32, 0.92), (0.0, 1.85), (-0.3, 2.0)])), "#33373e")
    s.draw(poly(P([(0.55, 1.0), (0.32, 0.92), (0.0, 1.85), (0.3, 2.0)])), "#33373e")
    s.draw(ellipse(x - 0.66 * k, y + 0.05 * k, 0.12 * k, 0.2 * k), skin)
    s.draw(ellipse(x + 0.66 * k, y + 0.05 * k, 0.12 * k, 0.2 * k), skin)
    s.draw(poly(P([(-0.62, -0.3), (-0.55, 0.45), (-0.3, 0.78), (0.0, 0.88), (0.3, 0.78), (0.55, 0.45), (0.62, -0.3), (0.4, -0.7), (-0.4, -0.7)])), skin)
    s.draw(poly(P([(-0.7, 0.0), (-0.72, -0.5), (-0.45, -0.95), (0.1, -1.02), (0.6, -0.8), (0.74, -0.35), (0.68, 0.0), (0.56, -0.38), (0.2, -0.52), (-0.35, -0.42), (-0.57, -0.3)])), hair)
    for e in (-0.26, 0.26):
        s.draw(ellipse(x + e * k, y - 0.06 * k, 0.12 * k, 0.075 * k), "#efe6d2")
        s.draw(ellipse(x + (e + 0.02) * k, y - 0.05 * k, 0.05 * k, 0.06 * k), "#15110e")
        s.draw(line(P([(e - 0.16, -0.2), (e + 0.14, -0.24)]), 0.055 * k), hair)
    s.draw(poly(P([(0.0, 0.0), (0.1, 0.24), (-0.06, 0.26)])), "#a56f4c")
    if smile:
        s.draw(poly(P(bez((-0.3, 0.38), (-0.12, 0.44), (0.12, 0.44), (0.32, 0.34)) + bez((0.32, 0.34), (0.2, 0.68), (-0.16, 0.7), (-0.3, 0.38)))), "#f2ead8")
        s.draw(line(P([(-0.26, 0.5), (0.28, 0.48)]), 0.02 * k), "#8a6a56")
        for q in (-0.12, 0.02, 0.16):
            s.draw(line(P([(q, 0.4), (q, 0.62)]), 0.014 * k), "#8a6a56")


def toy_car(s, x, y, k, body="#a3261a", flip=1):
    """The hero of every hobby shop window."""
    P = lambda pts: [(x + flip * a * k, y + b * k) for a, b in pts]
    s.draw(line(P([(-0.95, -0.35), (-1.25, -1.7)]), 0.05 * k), "#1c1a18")
    s.draw(ellipse(x - flip * 1.25 * k, y - 1.72 * k, 0.07 * k, 0.07 * k), "#e0a92e")
    s.draw(poly(P([(-2.0, 0.25), (-2.05, -0.2), (-1.3, -0.35), (-0.8, -0.85), (0.35, -0.88), (0.95, -0.32), (1.9, -0.18), (2.1, 0.1), (2.05, 0.32)])), body)
    s.draw(poly(P([(-0.98, -0.34), (-0.68, -0.73), (-0.2, -0.75), (-0.2, -0.32)])), "#cfe0dc")
    s.draw(poly(P([(-0.08, -0.32), (-0.08, -0.75), (0.28, -0.74), (0.68, -0.32)])), "#cfe0dc")
    s.draw(line(P([(-1.95, 0.0), (2.0, 0.0)]), 0.07 * k), "#e9ddbc")
    s.draw(ellipse(x + flip * 1.98 * k, y - 0.02 * k, 0.1 * k, 0.13 * k), "#f0d98a")
    for w in (-1.25, 1.25):
        s.draw(ellipse(x + flip * w * k, y + 0.32 * k, 0.48 * k, 0.48 * k), "#191715")
        s.draw(ellipse(x + flip * w * k, y + 0.32 * k, 0.22 * k, 0.22 * k), "#d8cdb0")
        s.draw(ellipse(x + flip * w * k, y + 0.32 * k, 0.07 * k, 0.07 * k), "#191715")


@sign
def ad_1():
    s = Sign(1024, 439, "#d9a32c", 101)
    s.draw(poly([(0, 0), (372, 0), (296, 439), (0, 439)]), "#25303a")
    s.draw(rays(150, 190, 460, 14, 6), "#2f3f4c")
    person(s, 160, 172, 118)
    s.text("INJURED?", 668, 104, f="anton", col="#1b1815", box=(620, 128))
    s.text("GOOD.", 640, 268, f="alfa", col="#a3211a", box=(520, 124), shadow="#1b1815", sh=(8, 8))
    s.draw(poly([(312, 358), (1024, 358), (1024, 439), (298, 439)]), "#1b1815")
    s.text("WICK & FUSE, LAWYERS. WE GET PAID EITHER WAY.", 664, 398, f="oswald", col="#ecdcae", box=(660, 28))
    poster(s, peel=0.09)
    s.save("ad_1")


@sign
def ad_2():
    s = Sign(1024, 439, "#e3d6b4", 103)
    s.draw(poly([(0, 0), (1024, 0), (1024, 176), (0, 250)]), "#2f7f80")
    s.draw(rays(236, 226, 760, 18, 3), "#3b9290", op=0.6)
    s.draw(poly([(0, 250), (1024, 176), (1024, 190), (0, 264)]), "#a3261a")
    toy_car(s, 236, 250, 92)
    for i in range(3):          # the smell
        x0 = 126 + i * 104
        s.draw(line(bez((x0, 132), (x0 + 44, 100), (x0 - 44, 66), (x0 + 6, 30), 24), 11), "#8fae3a", op=0.9)
    s.text("DALE'S", 700, 62, f="lobster", col="#f0e3bd", box=(400, 74), shadow="#143c3e", sh=(5, 5))
    s.text("HOBBY HOLE", 708, 152, f="alfa", col="#e8b43c", box=(590, 72), shadow="#143c3e", sh=(6, 6))
    s.text("WE ARE SORRY", 700, 282, f="anton", col="#23201c", box=(560, 62))
    s.text("ABOUT THE SMELL.", 640, 374, f="anton", col="#a3261a", box=(700, 70))
    s.text("NEXT TO THE PIT", 170, 402, f="oswald", col="#23201c", box=(270, 22))
    poster(s, peel=0.08, seed=9)
    s.save("ad_2")


@sign
def ad_3():
    s = Sign(1024, 439, "#1e3650", 105)
    g = np.linspace(0, 1, 439, dtype=np.float32)[:, None, None]
    s.im = s.im * (1 - g * 0.55) + rgb("#c98a4a") * g * 0.55
    s.draw(rays(206, 206, 900, 22, 4), "#e6c67a", op=0.34)
    # the eye
    eye = bez((52, 212), (120, 96), (292, 96), (360, 212)) + bez((360, 212), (292, 322), (120, 322), (52, 212))
    s.draw(poly([(x + 206 * 0, y) for x, y in eye]), "#efe5cc")
    s.draw(ellipse(206, 208, 74, 74), "#3f6f8a")
    s.draw(ellipse(206, 208, 34, 34), "#14110f")
    s.draw(ellipse(186, 186, 14, 14), "#f5efdf")
    for i in range(9):
        a = math.radians(200 + i * 17.5)
        s.draw(line([(206 + 168 * math.cos(a), 214 + 124 * math.sin(a)), (206 + 208 * math.cos(a), 214 + 164 * math.sin(a))], 8), "#efe5cc")
    s.text("JESUS IS", 690, 74, f="playfair", col="#f1e8d0", box=(560, 78), shadow="#101c2a", sh=(4, 4))
    s.text("WATCHING.", 690, 182, f="playfair", col="#f1e8d0", box=(600, 84), shadow="#101c2a", sh=(4, 4))
    s.text("SO IS DALE.", 650, 338, f="brush", col="#d8402a", box=(640, 112), jitter=2.0, brush=0.2, shadow="#101c2a", sh=(4, 4))
    # Dale, with binoculars
    for a, b, c, d in ((206, 432, 104, 80),):
        s.draw(ellipse(a, b, c, d), "#14110f")
    s.draw(ellipse(206, 366, 40, 40), "#14110f")
    s.draw(poly([(160, 350), (168, 322), (244, 322), (252, 350), (284, 356), (252, 360)]), "#8f2418")
    s.draw(rrect(168, 360, 202, 392, 8), "#2b2b2b")
    s.draw(rrect(210, 360, 244, 392, 8), "#2b2b2b")
    s.draw(ellipse(185, 376, 11, 11), "#cfe0dc")
    s.draw(ellipse(227, 376, 11, 11), "#cfe0dc")
    poster(s, peel=0.07, seed=31)
    s.save("ad_3")


@sign
def ad_4():
    s = Sign(1024, 439, "#a3221a", 107)
    s.draw(rays(270, 226, 1000, 26, 2), "#b5382a")
    # the meat
    st = bez((70, 236), (60, 90), (210, 40), (330, 78)) + bez((330, 78), (470, 110), (500, 210), (430, 300)) + bez((430, 300), (380, 400), (240, 340), (200, 380)) + bez((200, 380), (130, 420), (80, 340), (70, 236))
    s.draw(poly([(x + 9, y + 12) for x, y in st]), "#3c0c08")
    s.draw(poly(st), "#ecdcc0")
    c = (262, 214)
    s.draw(poly([(c[0] + (x - c[0]) * 0.87, c[1] + (y - c[1]) * 0.85) for x, y in st]), "#b4382c")
    s.draw(poly([(c[0] + (x - c[0]) * 0.7 + 14, c[1] + (y - c[1]) * 0.64 - 6) for x, y in st]), "#c24a3a")
    for p in (((150, 170), (190, 210), (230, 170), (280, 200)), ((180, 270), (230, 240), (270, 290), (330, 250)), ((300, 130), (330, 160), (370, 150), (400, 210)), ((130, 250), (150, 290), (170, 280), (190, 330))):
        s.draw(line(bez(*p), 8), "#e6c8ac")
    s.draw(ellipse(352, 232, 34, 27), "#ecdcc0")
    s.draw(ellipse(352, 232, 17, 13), "#8a3a28")
    s.text("MEAT.", 730, 148, f="alfa", col="#f0e2bf", box=(520, 170), shadow="#3c0c08", sh=(10, 10))
    s.draw(star(716, 336, 118, 88, 16), "#e8b43c")
    s.text("$4.", 716, 336, f="alfa", col="#a3221a", box=(170, 88))
    s.text("DON'T ASK", 910, 316, f="brush", col="#f0e2bf", box=(180, 34), jitter=1.6)
    s.text("WHAT FROM", 910, 362, f="brush", col="#f0e2bf", box=(180, 34), jitter=1.6)
    poster(s, peel=0.08, seed=5)
    s.save("ad_4")


@sign
def fallen():
    """Lies on its back; read from the lower edge, which is where the cars come from."""
    s = Sign(1024, 945, "#ddcfab", 109)
    s.draw(poly([(0, 0), (1024, 0), (1024, 300), (0, 250)]), "#2f6f78")
    s.text("YOUR CAR", 512, 142, f="alfa", col="#f0e3bd", box=(880, 142), shadow="#123236", sh=(10, 10))
    # dashed outline of a car seen from above
    r = [(300, 330), (724, 330), (724, 690), (300, 690)]
    pts = []
    for (x0, y0), (x1, y1) in zip(r, r[1:] + r[:1]):
        L = math.hypot(x1 - x0, y1 - y0)
        n = int(L / 44)
        for i in range(n):
            pts.append(((x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n), (x0 + (x1 - x0) * (i + 0.6) / n, y0 + (y1 - y0) * (i + 0.6) / n)))
    for a, b in pts:
        s.draw(line([a, b], 13), "#23201c")
    toy_car(s, 512, 520, 74, "#b9a983")
    s.text("HERE", 512, 818, f="alfa", col="#a3221a", box=(560, 160), shadow="#23201c", sh=(9, 9))
    s.text("CALL 5. ASK FOR DALE.", 512, 925, f="oswald", col="#23201c", box=(520, 22))
    s.panels(4, 4, 0.2, 0.8)
    poster(s, peel=0.12, fade=0.36, nx=4, ny=4, bul=5, seed=14)
    for x in (400, 640):        # tyre tracks of the last customers
        for k in range(2):
            q = sstep(0.42, 0.6, noise(s.w, s.h, 20, s.sd(), 4, (0.6, 6)))
            xx = np.arange(1024)[None, :]
            yy = np.arange(945)[:, None]
            m = np.exp(-(((xx - x - k * 26 + 9 * np.sin(yy / 150 + k)) / 17.0) ** 6)) * (0.35 + 0.65 * q) * (0.6 + 0.4 * ((yy // 9) % 2)) * 0.42
            s.im = s.im * (1 - m[..., None]) + rgb("#1d1a17") * m[..., None]
    s.save("fallen")


@sign
def loop():
    s = Sign(1024, 512, "#8f2017", 111)
    s.panels(4, 2, 0.3)
    s.draw(frame(14, 14, 1010, 498, 34, 12), "#e8b43c")
    s.draw(frame(34, 34, 990, 478, 22, 4), "#f0e3bd")
    s.text("LOOP OF REGRET", 512, 150, f="rye", col="#eebf4a", box=(860, 116), shadow="#2a0906", sh=(9, 9), arc=14)
    s.draw(line([(150, 262), (874, 262)], 6), "#e8b43c")
    s.text("KEEP ARMS, LEGS", 512, 330, f="alfa", col="#f0e3bd", box=(680, 50))
    s.text("AND OPINIONS INSIDE.", 512, 418, f="alfa", col="#f0e3bd", box=(800, 50))
    s.bolts([(256 * i + d, y) for i in range(4) for d in (24, 234) for y in (24, 238, 274, 488)], 5)
    enamel(s, 0.07, 0.85, 0.3, 8, r=6)
    s.save("loop")


@sign
def loop_ways():
    """Two boards on one picture, upper half IN, lower half OUT."""
    s = Sign(512, 512, "#e0d3b0", 113)
    s.draw(rrect(8, 8, 504, 250, 12), "#2f6f78")
    s.text("IN", 178, 128, f="alfa", col="#f0e3bd", box=(220, 120), shadow="#123236", sh=(6, 6))
    s.draw(poly([(320, 104), (400, 104), (400, 62), (476, 128), (400, 194), (400, 152), (320, 152)]), "#e8b43c")
    s.draw(rrect(8, 262, 504, 504, 12), "#8f2017")
    s.text("OUT", 256, 352, f="alfa", col="#f0e3bd", box=(300, 96), shadow="#2a0906", sh=(6, 6))
    s.text("(usually)", 256, 456, f="brush", col="#eebf4a", box=(260, 44), jitter=1.8)
    enamel(s, 0.08, 0.9, 0.3, 4, r=7)
    s.save("loop_ways")


@sign
def randy():
    s = Sign(1024, 340, "#a3221a", 115)
    s.text("RECKLESS", 292, 176, f="knewave", col="#efe2be", box=(500, 210), outline="#1c1714", ow=9, jitter=1.6)
    s.text("RANDY", 782, 172, f="knewave", col="#c62a1c", box=(440, 240), outline="#efe2be", ow=11, jitter=1.6)
    s.draw(star(548, 60, 34), "#e8b43c")
    s.draw(line([(40, 318), (984, 312)], 10), "#e8b43c")
    s.fade(0.25)
    s.scratches(20, "#7b6650", 0.5)
    s.grime(0.3, edges=0)
    s.decal(0.13, 30)
    s.save("randy")


@sign
def marquee():
    s = Sign(1024, 440, "#e2dcc6", 117)
    s.im *= (0.9 + 0.2 * noise(1024, 440, 120, 3, 4)[..., None])
    r = np.random.default_rng(8)
    for i, (t, w) in enumerate((("TONIGHT:", 430), ("SCREEN FELL OVER", 880), ("NO REFUNDS", 580))):
        y = 78 + i * 142
        s.text(t, 512 if i else 300, y, f="gothic", col="#1a1715" if i != 1 else "#a3221a", box=(w, 96), jitter=2.6, track=0.05, wob=0.2)
        for q in (y - 62, y + 60):
            s.draw(line([(0, q), (1024, q)], 5), "#77726a", wob=0)
    s.text("BRING OWN CHAIR", 800, 78, f="gothic", col="#1a1715", box=(330, 52), jitter=2.6, track=0.05, wob=0.2)
    s.chips(0.03, "#5b5143", "#8a8374", 60)
    s.grime(0.5)
    s.bullets(6, 7, wood=True)
    s.dust(0.25)
    s.save("marquee")


@sign
def drivein():
    s = Sign(1024, 300, "#1f4a52", 119)
    s.panels(4, 1, 0.3)
    s.draw(frame(12, 12, 1012, 288, 26, 9), "#e6d9b8")
    s.text("DRIVE-", 326, 148, f="oleo", col="#f0e3bd", box=(480, 150), shadow="#0b2226", sh=(8, 8))
    s.text("IN", 690, 148, f="oleo", col="#f0e3bd", box=(190, 150), shadow="#0b2226", sh=(8, 8))
    s.draw(line([(580, 214), (800, 84)], 17), "#c62a1c", op=0.95)
    s.draw(line([(588, 92), (794, 208)], 15), "#c62a1c", op=0.95)
    s.text("ON", 898, 160, f="brush", col="#d8402a", box=(170, 116), jitter=2.4, brush=0.25)
    enamel(s, 0.08, 0.85, 0.3, 7, r=6)
    s.save("drivein")


@sign
def bridge_out():
    s = Sign(768, 440, "#d98a1c", 121)
    s.draw(frame(14, 14, 754, 426, 20, 10), "#1b1815")
    s.text("BRIDGE OUT", 384, 138, f="road", col="#1b1815", box=(650, 112))
    s.text("SPEED UP", 384, 318, f="brush", col="#efe5cc", box=(560, 128), jitter=2.4, brush=0.25)
    s.corners(30, r=7)
    enamel(s, 0.08, 0.9, 0.3, 9, r=7)
    s.save("bridge_out")


# ------------------------------------------------------------------ beside the road

@sign
def road_a():
    s = Sign(512, 640, "#ddd8c8", 123)
    s.draw(frame(14, 14, 498, 626, 26, 9), "#1b1a18")
    s.text("SPEED", 256, 92, f="road", col="#1b1a18", box=(380, 66), jitter=0)
    s.text("LIMIT", 256, 186, f="road", col="#1b1a18", box=(330, 66), jitter=0)
    s.text("55", 256, 358, f="road", col="#1b1a18", box=(360, 188), jitter=0)
    s.text("IF YOU LIKE", 256, 548, f="road", col="#1b1a18", box=(390, 54), jitter=0)
    s.bolts([(256, 34), (256, 606)], 10)
    enamel(s, 0.06, 0.95, 0.2, 7, r=9)
    s.save("road_a")


def diamond(s, col="#d99a1a"):
    s.im[:] = rgb(col)
    c, h = s.w / 2, s.w / 2
    q = lambda d: [(c, d), (s.w - d, c), (c, s.w - d), (d, c), (c, d), (s.w - d, c)]
    s.draw(line(q(34), 11), "#1b1815", wob=0.2)


@sign
def road_b():
    s = Sign(640, 640, "#d99a1a", 125)
    diamond(s)
    s.text("SLOW", 320, 196, f="road", col="#1b1815", box=(220, 58), jitter=0)
    s.text("CHILDREN", 320, 284, f="road", col="#1b1815", box=(360, 58), jitter=0)
    s.text("FASTER ONES", 320, 372, f="road", col="#1b1815", box=(340, 44), jitter=0)
    s.text("TOO", 320, 450, f="road", col="#1b1815", box=(140, 48), jitter=0)
    s.bolts([(320, 84), (320, 556)], 10)
    enamel(s, 0.05, 0.95, 0.2, 6, r=10)
    s.save("road_b")


@sign
def road_c():
    s = Sign(640, 640, "#d99a1a", 127)
    diamond(s)
    k, ox, oy = 2.55, 172, 168
    P = lambda pts: [(ox + a * k, oy + b * k) for a, b in pts]
    deer = [(20, 74), (24, 62), (34, 57), (52, 55), (68, 52), (76, 42), (79, 30), (84, 24), (92, 24), (102, 31), (100, 36), (91, 37), (89, 46), (86, 58), (82, 68), (90, 74), (101, 72), (104, 82),
            (99, 83), (97, 78), (88, 81), (76, 78), (66, 74), (52, 74), (42, 76), (34, 84), (22, 92), (10, 100), (6, 98), (18, 86), (24, 78), (18, 82)]
    s.draw(poly(P(deer)), "#1b1815", wob=0.2)
    s.draw(line(P([(38, 75), (28, 92), (12, 108)]), 9), "#1b1815", wob=0.2)
    s.draw(line(P([(78, 74), (94, 86), (110, 84)]), 9), "#1b1815", wob=0.2)
    for a, b in ((84, 25), (90, 24)):
        s.draw(line(P([(a, b), (a - 5, b - 12), (a - 3, b - 24)]), 6), "#1b1815", wob=0.2)
        s.draw(line(P([(a - 5, b - 12), (a + 5, b - 18), (a + 6, b - 26)]), 6), "#1b1815", wob=0.2)
    # what it is jumping over
    toy_car(s, 352, 466, 52, "#1b1815")
    s.draw(line([(330, 398), (346, 376)], 6), "#8f2418")
    s.draw(line([(366, 396), (378, 372)], 6), "#8f2418")
    s.bolts([(320, 84), (320, 556)], 10)
    enamel(s, 0.05, 0.95, 0.2, 8, r=10)
    s.save("road_c")


@sign
def road_c_plate():
    s = Sign(512, 220, "#d99a1a", 129)
    s.draw(frame(12, 12, 500, 208, 16, 7), "#1b1815")
    s.text("HE STARTED IT", 256, 110, f="road", col="#1b1815", box=(420, 58), jitter=0)
    enamel(s, 0.07, 0.95, 0.2, 3, r=8)
    s.save("road_c_plate")


@sign
def road_d():
    s = Sign(512, 512, "#ddd8c8", 131)
    s.draw(frame(14, 14, 498, 498, 26, 20), "#a3221a")
    s.text("NO", 256, 262, f="road", col="#1b1a18", box=(370, 230), jitter=0)
    s.bolts([(256, 46), (256, 466)], 10)
    enamel(s, 0.06, 0.95, 0.2, 6, r=10)
    s.save("road_d")


# ------------------------------------------------------------------ lettering on steel

@sign
def rail_name():
    s = Sign(1024, 300, "#d8cfb8", 133)
    s.text("NOWHERE & BACK", 512, 96, f="holtwood", col="#d8cfb8", box=(980, 110), jitter=0.4)
    s.text("RAILROAD CO.", 512, 232, f="holtwood", col="#d8cfb8", box=(720, 70), jitter=0.4)
    s.grime(0.35, edges=0)
    s.decal(0.24, 26, 0.5)
    s.save("rail_name")


@sign
def rail_data():
    s = Sign(512, 420, "#d8cfb8", 135)
    for i, t in enumerate(("N&B  551213", "CAPY.  SOME", "LD LMT  ASK DALE", "LT WT  TOO MUCH", "NEXT STOP  NO")):
        s.text(t, 14, 44 + i * 82, f="stencil", col="#d8cfb8", box=(480, 46 if i else 58), size=90 if i else 110, anchor="lm", jitter=0.5)
    s.grime(0.35, edges=0)
    s.decal(0.2, 22, 0.5)
    s.save("rail_data")


@sign
def graffiti():
    s = Sign(768, 512, "#d8cfb8", 137)
    s.text("DALE WAS", 384, 110, f="brush", col="#dcd6c4", box=(700, 128), jitter=3.0, brush=0.4)
    s.text("HERE", 300, 268, f="brush", col="#dcd6c4", box=(420, 128), jitter=3.0, brush=0.4)
    s.text("he still is", 470, 436, f="hand", col="#c62a1c", box=(500, 84), jitter=2.5, brush=0.3)
    for x, y, L in ((92, 176, 90), (330, 180, 60), (470, 340, 80), (610, 176, 54)):
        s.draw(line([(x, y), (x + 2, y + L)], 6), "#dcd6c4", op=0.9)
    s.decal(0.1, 30, 0.5)
    s.save("graffiti")


@sign
def not_milk():
    s = Sign(1024, 260, "#1d1a18", 139)
    s.text("NOT MILK", 512, 130, f="holtwood", col="#1d1a18", box=(980, 190), jitter=0.4)
    s.fade(0.2, "#6d6455")
    s.rust(0.5, length=0.4)
    s.decal(0.15, 30)
    s.save("not_milk")


@sign
def hump():
    s = Sign(640, 220, "#a3221a", 141)
    s.text("DO NOT HUMP", 320, 72, f="stencil", col="#a3221a", box=(610, 80), jitter=0.5)
    s.text("(it is a railway term)", 320, 172, f="hand", col="#2a2622", box=(470, 40), jitter=1.6)
    s.decal(0.13, 22)
    s.save("hump")


@sign
def airline():
    s = Sign(1024, 110, "#8f2017", 143)
    s.text("TRANS-NOWHERE AIRWAYS", 512, 55, f="racing", col="#8f2017", box=(1000, 82), jitter=0.2, track=0.02)
    s.fade(0.2, "#b9a48c")
    s.decal(0.16, 24)
    s.save("airline")


@sign
def vulture():
    s = Sign(512, 512, "#efe3c3", 145)
    s.draw(ellipse(256, 256, 244, 244), "#8f2017")
    s.draw(ellipse(256, 256, 206, 206), "#e4d6b2")
    body = [(100, 170), (150, 160), (200, 196), (238, 214), (262, 168), (292, 132), (330, 124), (356, 146), (384, 160), (358, 170), (336, 170), (314, 190), (312, 236), (352, 218), (420, 176), (438, 190), (404, 232),
            (420, 236), (384, 268), (396, 276), (346, 300), (318, 322), (300, 366), (314, 412), (284, 396), (262, 420), (250, 388), (222, 404), (232, 360), (214, 312), (168, 292), (178, 280), (134, 256), (150, 246), (108, 214), (122, 206)]
    s.draw(poly(body), "#1c1815")
    s.draw(ellipse(334, 146, 9, 9), "#e8b43c")
    s.fade(0.25)
    s.decal(0.14, 40)
    s.save("vulture")


@sign
def storm():
    s = Sign(1024, 170, "#26221e", 171)
    s.text("STORM DRAIN No. 1", 512, 62, f="stencil", col="#26221e", box=(960, 92), jitter=0.4)
    s.text("LAST STORM: 1911", 512, 139, f="stencil2", col="#26221e", box=(440, 40), jitter=0.4)
    s.decal(0.13, 24)
    s.save("storm")


@sign
def gauge():
    s = Sign(150, 1024, "#d9d2bd", 173)
    for i in range(1, 47):
        y = 1024 - i * 20
        L = 58 if i % 5 == 0 else 26
        s.draw(poly([(0, y - 3), (L, y - 3), (L, y + 3), (0, y + 3)]), "#1d1a17")
    for k, i in enumerate(range(5, 41, 5)):
        s.text(str(14 + 2 * k), 104, 1024 - i * 20, f="gothic", col="#1d1a17", box=(66, 58))
    s.draw(poly([(0, 0), (150, 0), (150, 112), (0, 112)]), "#8f2017")
    s.text("NOAH", 75, 60, f="gothic", col="#eadfc4", box=(128, 84))
    enamel(s, 0.05, 0.75, 0.3, 4, 0.4, 5.0, 0.6, 34)
    s.save("gauge")


@sign
def sender():
    s = Sign(1024, 170, "#26201a", 175)
    s.text("RETURN TO SENDER", 512, 85, f="stencil", col="#26201a", box=(990, 120), jitter=0.6)
    s.decal(0.10, 24)
    s.save("sender")


@sign
def nope():
    s = Sign(640, 200, "#231f1b", 177)
    s.text("N0PE", 320, 100, f="racing", col="#231f1b", box=(600, 168), jitter=0.2, track=0.04)
    s.decal(0.12, 34)
    s.save("nope")


@sign
def quarry():
    s = Sign(1024, 300, "#c9b98f", 147)
    s.planks(4)
    s.text("DESPAIR & SONS", 512, 112, f="holtwood", col="#5a1a12", box=(930, 104), shadow="#e8d9ae", sh=(4, 4))
    s.text("SAND, GRAVEL, HOLES", 512, 232, f="alfa", col="#1f2a2e", box=(720, 50), track=0.03)
    s.reseam()
    s.fade(0.32)
    s.chips(0.12, "#5b4836", "#8b7a64", 60)
    s.bullets(5, 6, wood=True)
    s.grime(0.5)
    s.save("quarry")


@sign
def accident():
    s = Sign(640, 440, "#dfd8c4", 149)
    s.draw(rrect(14, 14, 626, 130, 10), "#2f6a45")
    s.text("SAFETY FIRST-ISH", 320, 72, f="anton", col="#ece6d2", box=(540, 60))
    s.text("DAYS SINCE", 214, 222, f="anton", col="#1f1c19", box=(340, 56))
    s.text("LAST ACCIDENT:", 214, 316, f="anton", col="#1f1c19", box=(360, 56))
    s.draw(rrect(424, 166, 600, 380, 8), "#1f1c19")
    s.draw(rrect(434, 176, 590, 370, 4), "#e9e2cd")
    s.text("0", 512, 272, f="anton", col="#a3221a", box=(120, 150), jitter=3)
    s.corners(28, r=6)
    enamel(s, 0.07, 0.9, 0.28, 4, r=7)
    s.save("accident")


@sign
def belt():
    s = Sign(640, 440, "#d99a1a", 151)
    s.draw(frame(14, 14, 626, 426, 18, 9), "#1b1815")
    s.text("DO NOT RIDE", 320, 98, f="anton", col="#1b1815", box=(520, 74))
    s.text("THE BELT.", 320, 208, f="anton", col="#1b1815", box=(420, 74))
    s.draw(line([(60, 268), (580, 268)], 5), "#1b1815")
    s.text("the belt does not mind", 320, 348, f="hand", col="#7d1d14", box=(520, 52), jitter=2.0)
    s.corners(32, r=6)
    enamel(s, 0.08, 0.9, 0.28, 4, r=7)
    s.save("belt")


@sign
def truck_name():
    s = Sign(1024, 220, "#1c1815", 153)
    s.text("LITTLE BROTHER", 512, 110, f="bowlby", col="#1c1815", box=(990, 140), jitter=0.4)
    s.fade(0.15, "#6d5a3a")
    s.decal(0.2, 26)
    s.save("truck_name")


@sign
def truck_rear():
    s = Sign(1024, 200, "#ddd2b2", 155)
    s.text("HOW IS MY DRIVING?", 512, 62, f="anton", col="#1c1815", box=(760, 66))
    s.text("YOU WILL FEEL IT.", 512, 146, f="anton", col="#a3221a", box=(620, 50))
    s.corners(16, r=6)
    enamel(s, 0.1, 0.9, 0.28, 3, r=7)
    s.save("truck_rear")


@sign
def fire():
    s = Sign(1024, 220, "#191512", 157)
    r = np.random.default_rng(12)
    for col, amp, op in (("#8f2017", 150, 0.95), ("#cf5a1c", 112, 0.95), ("#e8b43c", 70, 0.9)):
        pts = [(0, 220)]
        for i in range(27):
            x = i * 1024 / 26
            pts.append((x, 220 - amp * (r.uniform(0.75, 1.0) if i % 2 else r.uniform(0.25, 0.5))))
        s.draw(poly(pts + [(1024, 220)]), col, op=op, wob=1.6)
    s.text("RING OF FIRE", 512, 90, f="rye", col="#f3e6c4", box=(780, 104), outline="#191512", ow=9, jitter=1.0)
    s.text("ONE AT A TIME. YOU KNOW WHO YOU ARE.", 512, 190, f="oswald", col="#191512", box=(720, 26))
    enamel(s, 0.08, 0.85, 0.22, 5, r=6)
    s.save("fire")


@sign
def splash():
    s = Sign(1024, 200, "#d5c9a8", 159)
    s.planks(2)
    s.text("SPLASH ZONE", 512, 96, f="knewave", col="#a3221a", box=(760, 124), outline="#efe5cc", ow=6)
    for x, y, q in ((90, 60, 26), (130, 120, 14), (70, 140, 10), (930, 70, 20), (965, 130, 28), (900, 150, 9)):
        s.draw(ellipse(x, y, q, q), "#7d1912")
        s.draw(line([(x, y), (x + 1, y + q * 2.6)], q * 0.45), "#7d1912")
    s.reseam()
    s.fade(0.25)
    s.chips(0.11, "#5b4836", "#8b7a64", 40)
    s.bullets(3, 6, wood=True)
    s.grime(0.4)
    s.save("splash")


@sign
def skid():
    """Two tyre marks, transparent between; length runs up the picture. Rubber rubbed into dust, not paint: torn into streaks, lighter
    where the tyre pressed less, because the game shows every point either fully or not at all."""
    w, h = 256, 1024
    s = Sign(w, h, "#6b5c4d", 171)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    run = 1 - yy / h                             # 0 where the braking starts, 1 at the far end
    sway = 7 * np.sin(yy / 210) + 4 * np.sin(yy / 90 + 1)
    streak, hop = noise(w, h, 7, 5, 4, (0.45, 34)), noise(w, h, 44, 6, 3, (1.6, 2.2))
    s.alpha, press = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
    for x, start, sd in ((54, 0.05, 1), (202, 0.0, 2)):
        d = (xx - x - sway) / 27                 # -1..1 across the tyre
        ribs = np.min([sstep(0.03, 0.10, np.abs(d - g)) for g in (-0.52, 0.02, 0.5)], 0)
        p = (0.52 + 0.48 * sstep(0.2, 0.85, np.abs(d))) * (0.35 + 0.65 * sstep(start, start + 0.55, run + (streak - 0.5) * 0.5))
        p = p + (streak - 0.5) * 1.1 + (hop - 0.5) * 0.8
        s.alpha = np.maximum(s.alpha, sstep(1.02, 0.88, np.abs(d) + (streak - 0.5) * 0.25) * ribs * sstep(0.30, 0.52, p) * sstep(start, start + 0.02, run))
        press = np.maximum(press, np.where(np.abs(d) < 1.2, p, 0))
    k = sstep(0.35, 1.15, press)[..., None]
    for name, light, dark in (("skid", "#8a7763", "#3d352d"), ("skid_dark", "#423a33", "#1f1b17")):       # the second one for asphalt
        s.im = rgb(light) * (1 - k) + rgb(dark) * k
        s.save(name)


@sign
def tar():
    """A repair in the road from above: a dark patch with a sealed rim, transparent round it."""
    n = 512
    s = Sign(n, n, "#3a3631", 173)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n * 2 - 1
    big, mid, fine = noise(n, n, 170, 3, 3, (1.0, 1.0)), noise(n, n, 46, 5, 4, (1.0, 1.0)), noise(n, n, 5, 4, 4, (1.0, 1.0))
    q = (np.abs(xx) ** 5 + np.abs(yy) ** 5) ** 0.2 + (big - 0.5) * 0.42 + (fine - 0.5) * 0.06
    s.alpha = sstep(0.87, 0.85, q)
    seal = (sstep(0.70, 0.76, q + (mid - 0.5) * 0.08))[..., None]
    sand = sstep(0.55, 0.78, mid * 0.75 + fine * 0.35)[..., None]
    s.im = rgb("#4a443d") * (0.72 + 0.4 * mid + 0.3 * (fine - 0.5))[..., None]
    s.im = s.im * (1 - 0.42 * seal)
    s.im = s.im * (1 - 0.5 * sand) + rgb("#8d7359") * 0.5 * sand
    s.save("tar")


@sign
def road():
    """Worn road paint, 1 m across and 8 m along: left the double yellow line (0.31 +- 0.16 m, each 0.12 wide), right a white edge line
    (middle at 0.81 m, 0.13 wide). Same places and colours as the lines on the highway of the desert map (terrain.gdshader)."""
    w, h = 128, 1024
    s = Sign(w, h, "#a87a2c", 172)
    x = np.broadcast_to((np.arange(w, dtype=np.float32) + 0.5) / w, (h, w))
    fine, big, along = noise(w, h, 7, 5, 4, (1.0, 1.0)), noise(w, h, 60, 6, 3, (1.0, 1.0)), noise(w, h, 21, 8, 3, (0.5, 3.0))
    ragged = (fine - 0.5) * 0.035
    y = np.minimum(np.abs(x - 0.15), np.abs(x - 0.47))
    e = np.abs(x - 0.81)
    lines = np.maximum(sstep(0.064, 0.054, y + ragged), sstep(0.069, 0.059, e + ragged))
    left = sstep(0.42, 0.54, fine * 0.45 + big * 0.35 + along * 0.35)          # what the sun and the tyres left of it
    s.alpha = lines * left
    k = (x > 0.64).astype(np.float32)[..., None]
    tone = (0.78 + 0.3 * big + 0.16 * (fine - 0.5))[..., None]
    s.im = (rgb("#b78a35") * (1 - k) + rgb("#b4ae9f") * k) * tone
    s.save("road")


@sign
def the_end():
    """What the last film left on the screen."""
    s = Sign(1024, 512, "#2a2926", 173)
    s.text("The End", 512, 236, f="playfair", col="#2a2926", box=(940, 210), jitter=0)
    s.draw(line([(190, 420), (834, 420)], 9), "#2a2926", wob=0)
    s.draw(line([(330, 456), (694, 456)], 6), "#2a2926", wob=0)
    s.decal(0.2, 36, 0.5)
    s.save("the_end")


# ------------------------------------------------------------------ last words

def carved(s, lines, col="#1a130c", light=0.25):
    """Letters cut into wood or stone."""
    for t, y, f, w, h in lines:
        m = s.text_mask(t, s.w / 2, y, s.fit(t, f, w, h), f, jitter=1.4)
        a = ndi.gaussian_filter(s.arr(m), 0.6)
        lit = np.clip(ndi.shift(a, (3, 2), mode="nearest") - a, 0, 1)
        s.im = np.clip(s.im * (1 - 0.82 * a[..., None]) + rgb(col) * 0.82 * a[..., None] + light * lit[..., None], 0, 1)
        s.keep = np.maximum(s.keep, a)


@sign
def grave_1():
    s = Sign(512, 420, "#8b7355", 161)
    s.planks(3, "#1d1610", grain=0.4)
    carved(s, [("HERE LIES BOB", 92, "stencil", 440, 54), ("1921 - 1964", 184, "stencil", 260, 36), ("BATTERIES", 278, "stencil", 370, 50), ("NOT INCLUDED", 356, "stencil", 420, 46)])
    s.reseam()
    s.grime(0.5)
    s.dust(0.2)
    s.save("grave_1")


@sign
def grave_2():
    s = Sign(512, 512, "#8f897b", 163)
    n = noise(512, 512, 40, 3, 6)
    s.im *= 0.72 + 0.56 * n[..., None]
    carved(s, [("MARGE", 110, "playfair", 380, 78), ("SHE HAD THE", 236, "playfair", 390, 42), ("RIGHT OF WAY", 316, "playfair", 420, 42), ("1964", 424, "playfair", 170, 40)], "#2b2720", 0.2)
    s.chips(0.05, "#6d675a", "#a8a294", 60)
    s.grime(0.6)
    s.save("grave_2")


@sign
def grave_3():
    s = Sign(512, 240, "#7b6448", 165)
    s.planks(1, grain=0.45)
    s.text("STILL OWES ME", 256, 70, f="brush", col="#e2d9c2", box=(440, 56), jitter=2.2, brush=0.3)
    s.text("FOUR DOLLARS", 256, 164, f="brush", col="#e2d9c2", box=(440, 62), jitter=2.2, brush=0.3)
    s.chips(0.08, "#5b4836", "#8b7a64", 30)
    s.grime(0.5)
    s.save("grave_3")


@sign
def post_boards():
    """Three finger boards on one picture."""
    s = Sign(768, 576, "#cfc3a2", 167)
    s.planks(3)
    s.text("SOMEWHERE ELSE  214", 384, 96, f="alfa", col="#5a1a12", box=(690, 58), jitter=1.4)
    s.text("HERE  0", 384, 288, f="alfa", col="#1f2a2e", box=(400, 78), jitter=1.4)
    s.text("WATER  HA HA", 384, 480, f="alfa", col="#5a1a12", box=(600, 66), jitter=1.4)
    s.reseam()
    s.fade(0.3)
    s.chips(0.12, "#5b4836", "#8b7a64", 40)
    s.bullets(5, 7, wood=True)
    s.grime(0.4, edges=0.2)
    s.save("post_boards")


def sheet(path, names):
    S = 460
    cols = 4
    ims = []
    for n in names:
        i = Image.open(os.path.join(OUT, n + ".png")).convert("RGBA")
        i = Image.alpha_composite(Image.new("RGBA", i.size, (120, 104, 84, 255)), i).convert("RGB")
        i.thumbnail((S - 6, S - 6))
        ims.append((n, i))
    rows = []
    for k in range(0, len(ims), cols):
        rows.append(ims[k:k + cols])
    H = [max(i.height for _, i in r) + 18 for r in rows]
    o = Image.new("RGB", (cols * S, sum(H)), (30, 30, 30))
    d = ImageDraw.Draw(o)
    y = 0
    for r, h in zip(rows, H):
        for c, (n, i) in enumerate(r):
            o.paste(i, (c * S + 3, y + 3))
            d.text((c * S + 6, y + h - 14), n, fill=(230, 230, 200))
        y += h
    o.save(path, quality=88)


@sign
def flyover_date():
    """Stencilled on the cap beams of the motorway, then corrected by hand for ten years."""
    s = Sign(1024, 190, "#2a2724", 181)
    s.text("OPENING SPRING", 246, 116, f="stencil", col="#2a2724", box=(480, 64), jitter=0.4)
    s.text("1984", 578, 116, f="stencil", col="#2a2724", box=(150, 64), jitter=0.4)
    s.draw(line([(494, 136), (580, 114), (664, 92)], 10), "#b3271b", wob=2.0)
    s.text("1986", 742, 62, f="brush", col="#b3271b", box=(150, 74), jitter=3.0, brush=0.3)
    s.draw(line([(668, 80), (742, 66), (816, 58)], 7), "#dcd6c6", wob=2.0)
    s.text("1991", 922, 56, f="brush", col="#dcd6c6", box=(150, 74), jitter=3.0, brush=0.3)
    s.draw(line([(846, 44), (922, 60), (1004, 68)], 7), "#b3271b", wob=2.0)
    s.text("ask Dale", 850, 150, f="hand", col="#dcd6c6", box=(290, 48), jitter=2.5, brush=0.3)
    s.decal(0.08, 26, 0.4)
    s.save("flyover_date")


@sign
def jump_coward():
    s = Sign(1024, 200, "#d8d2c2", 183)
    s.text("JUMP, COWARD", 512, 92, f="knewave", col="#d8d2c2", box=(980, 122), jitter=2.4, brush=0.3)
    for x, y, L in ((96, 146, 46), (290, 150, 30), (468, 146, 40), (705, 146, 48), (890, 148, 26)):
        s.draw(line([(x, y), (x + 1, y + L)], 6), "#d8d2c2", op=0.9)
    s.decal(0.12, 28, 0.5)
    s.save("jump_coward")


@sign
def get_down():
    """High up on a pier."""
    s = Sign(512, 460, "#b3271b", 185)
    s.text("HOW DO", 256, 84, f="brush", col="#b3271b", box=(430, 96), jitter=3.0, brush=0.35)
    s.text("I GET", 240, 222, f="brush", col="#b3271b", box=(330, 96), jitter=3.0, brush=0.35)
    s.text("DOWN", 262, 362, f="brush", col="#b3271b", box=(420, 104), jitter=3.0, brush=0.35)
    for x, y, L in ((92, 414, 40), (200, 412, 26), (352, 416, 38), (150, 134, 30), (318, 272, 34)):
        s.draw(line([(x, y), (x + 1, y + L)], 5), "#b3271b", op=0.9)
    s.decal(0.1, 26, 0.5)
    s.save("get_down")


@sign
def interstate():
    """Overhead sign of a motorway that was never opened."""
    s = Sign(1024, 480, "#1f5a3c", 187)
    s.draw(frame(12, 12, 1012, 468, 26, 9), "#e6e2d4")
    s.text("INTERSTATE 0", 512, 82, f="road", col="#e6e2d4", box=(640, 60), jitter=0)
    s.draw(line([(40, 136), (984, 136)], 5), "#e6e2d4")
    s.text("NOWHERE", 52, 200, f="road", col="#e6e2d4", box=(420, 56), anchor="lm", jitter=0)
    s.text("0", 972, 200, f="road", col="#e6e2d4", box=(80, 56), anchor="rm", jitter=0)
    s.text("SOMEWHERE ELSE", 52, 290, f="road", col="#e6e2d4", box=(560, 46), anchor="lm", jitter=0)
    s.text("KEEP GOING", 972, 290, f="road", col="#e6e2d4", box=(330, 46), anchor="rm", jitter=0)
    s.panels(6, 2, 0.4, 1.4)
    s.fade(0.3, "#c9c7ae")
    s.text("ROAD CLOSED. ALWAYS WAS.", 512, 396, f="brush", col="#ef7d23", box=(900, 66), jitter=2.6, brush=0.25, op=0.97)
    for x, y, L in ((104, 430, 30), (246, 432, 18), (452, 430, 26), (690, 430, 30), (858, 432, 16)):
        s.draw(line([(x, y), (x + 1, y + L)], 5), "#ef7d23", op=0.9)
    s.points += [(x, y, 0.5) for x in (86, 256, 426, 598, 768, 938) for y in (20, 240)]
    s.chips(0.05, "#6b4a33", "#9a9a90", 40)
    s.bullets(9, 6.5)
    s.rust(0.55, length=0.35)
    s.grime(0.35)
    s.save("interstate")


@sign
def two_brothers():
    """Name board of the car transporter."""
    s = Sign(1024, 128, "#d9cda9", 191)
    s.draw(frame(8, 8, 1016, 120, 10, 5), "#7d1d14")
    s.text("TWO BROTHERS CAR TRANSPORT", 512, 64, f="alfa", col="#7d1d14", box=(960, 52), shadow="#b9a87c", sh=(3, 3), jitter=0.3)
    s.panels(4, 1, 0.4, 1.2)
    s.fade(0.34)
    s.draw(line([(30, 70), (128, 58), (190, 66)], 9), "#1c1a18", wob=1.8)
    s.text("one", 112, 26, f="brush", col="#1c1a18", box=(110, 26), jitter=2.5)
    s.points += [(x, 12, 0.6) for x in (30, 262, 512, 768, 994)]
    s.chips(0.08, "#6b4a33", "#8d8578", 40)
    s.bullets(4, 5)
    s.rust(0.7, length=0.6)
    s.grime(0.4)
    s.save("two_brothers")


@sign
def oversize():
    s = Sign(768, 220, "#e0b02a", 193)
    s.draw(frame(10, 10, 758, 210, 8, 7), "#1b1815")
    s.text("OVERSIZE LOAD", 384, 80, f="anton", col="#1b1815", box=(690, 88), jitter=0.2)
    s.fade(0.3)
    s.text("undersize brakes", 392, 176, f="brush", col="#a3221a", box=(560, 46), jitter=2.4)
    s.corners(26, r=6)
    enamel(s, 0.07, 0.9, 0.18, 3, r=6)
    s.save("oversize")


@sign
def no_riders():
    s = Sign(512, 300, "#efe6cf", 195)
    s.text("NO RIDERS", 256, 58, f="anton", col="#efe6cf", box=(440, 58), jitter=0.3)
    s.text("NO REFUNDS", 256, 150, f="anton", col="#efe6cf", box=(440, 58), jitter=0.3)
    s.text("NO REVERSE GEAR", 256, 242, f="anton", col="#efe6cf", box=(470, 52), jitter=0.3)
    s.decal(0.06, 22, 0.3)
    s.save("no_riders")


@sign
def last_exit():
    """Small panel on top of the overhead sign."""
    s = Sign(640, 150, "#1f5a3c", 197)
    s.draw(frame(8, 8, 632, 142, 14, 6), "#e6e2d4")
    s.text("LAST EXIT: YESTERDAY", 320, 75, f="road", col="#e6e2d4", box=(560, 46), jitter=0)
    s.fade(0.3, "#c9c7ae")
    s.corners(24, r=5)
    s.chips(0.06, "#6b4a33", "#9a9a90", 36)
    s.bullets(3, 6)
    s.rust(0.6, length=0.5)
    s.grime(0.35)
    s.save("last_exit")


@sign
def wrong_way():
    """Sprayed on the back of it, for those who come from the other side."""
    s = Sign(1024, 300, "#d8d2c2", 199)
    s.text("WRONG WAY,", 512, 78, f="brush", col="#d8d2c2", box=(900, 96), jitter=2.8, brush=0.3)
    s.text("GENIUS", 540, 214, f="brush", col="#d8d2c2", box=(620, 96), jitter=2.8, brush=0.3)
    for x, y, L in ((150, 126, 40), (420, 124, 26), (690, 126, 44), (380, 262, 30), (720, 262, 34)):
        s.draw(line([(x, y), (x + 1, y + L)], 6), "#d8d2c2", op=0.9)
    s.decal(0.08, 28, 0.4)
    s.save("wrong_way")


@sign
def straw():
    """Side of a big square bale that has been out for a decade: 2.4 x 1.2 m of pressed stalks, seen from the side."""
    w, h = 1024, 512
    s = Sign(w, h, "#5e4a2c", 201)
    r = np.random.default_rng(5)
    im = Image.fromarray((np.clip(s.im * (0.7 + 0.6 * noise(w, h, 30, 3, 4)[..., None]), 0, 1) * 255).astype(np.uint8)).resize((w * SS, h * SS))
    d = ImageDraw.Draw(im)
    tones = [rgb(q) for q in ("#6f5730", "#8d713f", "#a98c52", "#bfa468", "#d3bd86", "#9a8a68")]
    lay = noise(w, h, 90, 7, 3, (1.0, 0.5))
    for k in range(15000):
        deep = k / 15000                            # first the dark ones at the back, then the bleached ones in front
        x, y = r.uniform(-30, w + 30), r.uniform(-4, h + 4)
        a = r.normal(0, 0.2) + (lay[int(np.clip(y, 0, h - 1)), int(np.clip(x, 0, w - 1))] - 0.5) * 1.1 + (r.random() < 0.06) * r.uniform(-1.5, 1.5)
        L = r.uniform(16, 74)
        c = tones[min(5, int(r.beta(1.2 + 3.2 * deep, 3.0) * 6))] * r.uniform(0.75, 1.1) * (0.62 + 0.42 * deep)
        q = [(x + L * t * math.cos(a) - 2.2 * math.sin(a) * math.sin(t * 3), y + L * t * math.sin(a) + 2.2 * math.cos(a) * math.sin(t * 3)) for t in (0, 0.5, 1)]
        d.line([(u * SS, v * SS) for u, v in q], fill=tuple(int(np.clip(v, 0, 1) * 255) for v in c), width=int(r.integers(2, 5)))
    s.im = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255
    s.im *= 0.72 + 0.5 * noise(w, h, 60, 11, 3)[..., None]
    x = 0.0
    while x < w:                                    # the bale is made of slices
        x += r.uniform(34, 62)
        q = np.exp(-((np.arange(w) - x) / r.uniform(1.6, 3.4)) ** 2)[None, :, None] * r.uniform(0.15, 0.5)
        s.im *= 1 - q
    s.fade(0.35, "#b9ad92", 0.5)
    s.grime(0.35)
    s.save("straw")


@sign
def nobody():
    s = Sign(1024, 128, "#2a2724", 203)
    s.text("PROPERTY OF NOBODY", 512, 64, f="stencil", col="#2a2724", box=(980, 78), jitter=0.4)
    s.decal(0.14, 26, 0.4)
    s.save("nobody")


@sign
def toxic():
    s = Sign(512, 300, "#d9a81f", 205)
    s.draw(frame(8, 8, 504, 292, 10, 8), "#1b1815")
    s.text("TOXIC", 256, 96, f="anton", col="#1b1815", box=(400, 96), jitter=0.3)
    s.text("-ish", 392, 196, f="brush", col="#a3221a", box=(190, 60), jitter=2.4)
    s.text("DO NOT DRINK TWICE", 256, 262, f="oswald", col="#1b1815", box=(430, 28))
    s.fade(0.3)
    s.chips(0.12, "#6b4a33", "#8d8578", 36)
    s.rust(0.7, length=0.5, extra=0.6)
    s.grime(0.45)
    s.save("toxic")


@sign
def this_side():
    s = Sign(768, 190, "#d8d2c2", 207)
    s.text("THIS SIDE UP", 384, 95, f="stencil", col="#d8d2c2", box=(740, 110), jitter=0.4)
    s.decal(0.12, 26, 0.4)
    s.save("this_side")


@sign
def lost():
    """Paper on a telegraph pole."""
    s = Sign(384, 512, "#d6cdb6", 209)
    s.text("LOST", 192, 72, f="anton", col="#1f1c19", box=(300, 88), jitter=0.4)
    s.draw(rrect(72, 136, 312, 318, 2), "#8c8474")
    s.draw(rrect(82, 146, 302, 308, 2), "#a79f8c", brush=0.3)
    s.text("?", 192, 228, f="alfa", col="#5a5244", box=(120, 96), jitter=2)
    s.text("THE WILL TO LIVE", 192, 358, f="oswald", col="#1f1c19", box=(310, 30))
    s.text("if found, keep it", 192, 408, f="hand", col="#7d1d14", box=(280, 32), jitter=1.8)
    for k in range(9):
        x = 28 + k * 41
        s.draw(line([(x, 452), (x, 512)], 2.5), "#3a342c")
    s.fade(0.32, "#cdbf9c")
    s.grime(0.6)
    r = np.random.default_rng(4)
    yy, xx = np.mgrid[0:512, 0:384].astype(np.float32)
    n = noise(384, 512, 24, 9, 4)
    a = np.ones((512, 384), np.float32)
    d = np.minimum(np.minimum(xx, 384 - xx), yy)
    a *= sstep(0, 3, d - 9 * np.clip(n - 0.5, 0, 1) * 2)
    for k in (1, 2, 5, 7):                          # strips that somebody took home
        a[(yy > 452) & (xx > 28 + (k - 1) * 41) & (xx < 28 + k * 41)] = 0
    a *= 1 - (np.hypot(xx - 372, yy - 14) < 46 + 16 * (n - 0.5))
    s.alpha = a
    s.save("lost")


@sign
def applaud():
    """Below the lamps of the stunt show."""
    s = Sign(512, 190, "#e6dcc0", 211)
    s.draw(frame(8, 8, 504, 182, 10, 6), "#7d1d14")
    s.text("APPLAUD", 256, 68, f="alfa", col="#a3221a", box=(420, 84), jitter=0.3)
    s.text("or else", 338, 146, f="brush", col="#1c1a18", box=(250, 58), jitter=2.4)
    s.points += [(x, 12, 0.7) for x in (40, 256, 470)]
    enamel(s, 0.09, 0.9, 0.3, 3, r=6)
    s.save("applaud")


@sign
def checker():
    """Chequered flag after a few hundred windy nights."""
    w, h = 512, 340
    s = Sign(w, h, "#cfc6b0", 213)
    q = 56
    for j in range(7):
        for i in range(10):
            if (i + j) % 2:
                s.draw(poly([(i * q, j * q), ((i + 1) * q, j * q), ((i + 1) * q, (j + 1) * q), (i * q, (j + 1) * q)]), "#1d1b19", wob=0.7)
    s.fade(0.35, "#b9a98a")
    s.grime(0.5)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    n = noise(w, h, 46, 5, 5)
    m = noise(w, h, 9, 6, 3, (5, 1))
    a = sstep(0, 4, (w - 14) - xx - 190 * np.clip(n - 0.42, 0, 1) - 60 * np.clip(m - 0.5, 0, 1))      # frayed at the free end
    a *= 1 - (np.hypot((xx - 300) / 1.5, yy - 210) < 26 + 46 * (n - 0.5))
    a *= sstep(0, 2, np.minimum(yy, h - yy) - 5 * np.clip(m - 0.55, 0, 1) * 6)
    s.alpha = a
    s.save("checker")


if __name__ == "__main__":
    a = sys.argv[1:]
    out = None
    if "--sheet" in a:
        i = a.index("--sheet")
        out = a[i + 1]
        del a[i:i + 2]
    if "--sheet-only" not in a:
        for n in (a or list(SIGN)):
            SIGN[n]()
    a = [q for q in a if not q.startswith("--")]
    if out:
        sheet(out, a or list(SIGN))
