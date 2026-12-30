"""Paints the texture set of the medkit. Called by medkit.py with the folder that holds texels.npz and layout.json.

Every texel knows where it sits on the tin, so noise, chips and dirt run on across the seams of the unwrap.
Writes medkit_diff.png, medkit_nor.png (OpenGL), medkit_arm.png (openness, roughness, metal) and medkit_emit.png.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd

SIZE = 1024
SS = 4
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".cache", "dl", "fonts")
ANTON = "anton/Anton-Regular.ttf"
BARLOW = "barlowcondensed/BarlowCondensed-Bold.ttf"
HAND = "PermanentMarker-Regular.ttf"

RED, CREAM = np.array((0.795, 0.070, 0.135)), np.array((0.965, 0.935, 0.865))
GROUND, STEEL, RUST = np.array((0.085, 0.080, 0.095)), np.array((0.50, 0.49, 0.47)), np.array((0.33, 0.155, 0.075))
DUST = np.array((0.52, 0.39, 0.265))


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t)
    if np.ndim(a) and np.shape(a)[-1] == 3 and t.ndim and t.shape[-1:] != (3,):
        t = t[..., None]
    return a + (b - a) * t


def noise(p, seed=0):
    """Smooth value noise in 0..1 at points p."""
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * f * (f * (f * 6 - 15) + 10)
    o = 0.0
    for c in range(8):
        d = np.array(((c >> 0) & 1, (c >> 1) & 1, (c >> 2) & 1))
        q = i + d
        h = (q[..., 0] * 374761393 + q[..., 1] * 668265263 + q[..., 2] * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
        h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
        h = ((h ^ (h >> 16)) & 0xFFFF) / 65535.0
        w = np.prod(np.where(d == 1, f, 1 - f), axis=-1)
        o = o + h * w
    return o


def fbm(p, freq, oct_=4, seed=0):
    o, a, s = 0.0, 1.0, 0.0
    for k in range(oct_):
        o = o + a * noise(p * freq * 2.03 ** k + 17.3 * k, seed + k)
        s += a
        a *= 0.5
    return o / s


def font(name, px):
    return ImageFont.truetype(os.path.join(FONTS, *name.split("/")), px)


class Board:
    """A drawing as big as one half of the tin, in metres: x to the right from the middle of the front, z up."""

    def __init__(self, lay):
        self.px, self.lay = lay["PX"], lay
        self.w, self.h = int(lay["SLEN"] * self.px) + 16, int(lay["TLEN"] * self.px) + 16
        self.im = Image.new("L", (self.w * SS, self.h * SS), 0)
        self.d = ImageDraw.Draw(self.im)
        self.tz = np.array(lay["zt"])
        self.mid = lay["W"] - lay["RC"]

    def at(self, x, z):
        t = np.interp(z, self.tz[:, 0], self.tz[:, 1])
        return (8 + (x + self.mid) * self.px) * SS, (8 + (self.lay["TLEN"] - t) * self.px) * SS

    def write(self, s, name, x, z, width=None, height=None, deg=0.0):
        f = font(name, 400)
        l, t, r, b = f.getbbox(s)
        im = Image.new("L", (r - l + 8, b - t + 8), 0)
        ImageDraw.Draw(im).text((4 - l, 4 - t), s, 255, font=f)
        k = (width / (r - l) if width else height / (b - t)) * self.px * SS
        im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
        if deg:
            im = im.rotate(deg, Image.BICUBIC, expand=True)
        c = self.at(x, z)
        self.im.paste(255, (int(c[0] - im.width / 2), int(c[1] - im.height / 2)), im)

    def stroke(self, pts, w, seed=0, wob=0.0015, fade=0.0):
        """A line drawn by hand."""
        r = np.random.RandomState(seed)
        pts = np.asarray(pts, float)
        n = 60
        u = np.linspace(0, len(pts) - 1, n)
        q = np.c_[np.interp(u, range(len(pts)), pts[:, 0]), np.interp(u, range(len(pts)), pts[:, 1])]
        q += nd.gaussian_filter1d(r.normal(size=q.shape), 6, axis=0) * wob * 4
        for i, (x, z) in enumerate(q):
            c = self.at(x, z)
            e = w * self.px * SS / 2 * (1 - fade * i / n) * (0.85 + 0.3 * r.rand())
            if i:
                self.d.line([last, c], 255, int(e * 2))
            self.d.ellipse([c[0] - e, c[1] - e, c[0] + e, c[1] + e], 255)
            last = c

    def done(self):
        return np.asarray(self.im.resize((self.w, self.h), Image.LANCZOS), np.float32) / 255


def lay_on(board, rect, shape=(SIZE, SIZE)):
    """Put a board at its place in the texture."""
    o = np.zeros(shape, np.float32)
    x, y = rect[0] - 8, rect[1] - 8
    a = board[:min(board.shape[0], SIZE - y), :min(board.shape[1], SIZE - x)]
    o[y:y + a.shape[0], x:x + a.shape[1]] = a
    return o


def plus(x, y, ln, w, r):
    """Signed distance to a plus with rounded arm ends."""
    def bar(a, b):
        qx, qy = np.abs(x) - (a / 2 - r), np.abs(y) - (b / 2 - r)
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    return np.minimum(bar(ln, w), bar(w, ln))


def main(folder):
    d = np.load(os.path.join(folder, "texels.npz"))
    lay = json.load(open(os.path.join(folder, "layout.json")))
    pos, nrm, st, gid, push, near, ppm = (d[q] for q in ("pos", "nrm", "st", "gid", "push", "near", "ppm"))
    pos, st = pos.astype(np.float64), st.astype(np.float64)
    ID, R, PX = lay["ID"], lay["RECT"], lay["PX"]
    on = gid > 0
    # openness comes in at a third of the size
    a = d["ao"]
    hole = np.isnan(a)
    a = a[tuple(nd.distance_transform_edt(hole, return_distances=False, return_indices=True))]
    ao = nd.zoom(nd.gaussian_filter(a, 0.6), 3, order=1)[:SIZE, :SIZE]
    ao = np.clip(1 - (1 - ao) * 1.15, 0, 1)

    col = np.zeros((SIZE, SIZE, 3))
    rough, metal = np.full((SIZE, SIZE), 0.5), np.zeros((SIZE, SIZE))
    h = np.zeros((SIZE, SIZE))
    emit = np.zeros((SIZE, SIZE))
    X, Y, Z = pos[..., 0], pos[..., 1], pos[..., 2]
    s, t = st[..., 0], st[..., 1]
    tin = (gid > 0) & (gid < 10)
    sides = (gid == 1) | (gid == 2)
    front, top, low = gid == ID["strip"], gid == ID["top"], gid == ID["bottom"]

    # --- enamel -------------------------------------------------------------------------------------------------
    n1, n2, n3 = fbm(pos, 3.1, 4, 1), fbm(pos, 13.0, 4, 5), fbm(pos, 47.0, 3, 9)
    red = RED * (1 + 0.10 * (n1[..., None] - 0.5) + 0.05 * (n2[..., None] - 0.5))
    fx = lay["W"] - lay["RC"]
    cs = fx * 2 + lay["RC"] * math.pi / 2 + (lay["D"] - lay["RC"])
    zc = -0.105
    wob = (n3 - 0.5) * 0.004
    f1 = plus(s - fx, Z - zc, 0.620, 0.215, 0.072)
    f2 = plus(s - cs, Z - zc, 0.500, 0.170, 0.057)
    f3 = plus(st[..., 0], st[..., 1], 0.500, 0.170, 0.057)
    sd = np.where(sides, np.minimum(f1, f2), np.where(top, f3, 9.0)) + wob
    pl = np.clip(0.5 - sd * PX, 0, 1)
    # lettering, front half and back half
    bf = Board(lay)
    bf.write("FIRST AID", ANTON, -0.468, -0.122, width=0.285)
    bf.write("FOR CARS", ANTON, 0.468, -0.122, width=0.285)
    bf.write("ASK A GROWN-UP", BARLOW, 0.475, -0.222, width=0.285)
    bb = Board(lay)
    bb.write("REFILL WITH", BARLOW, -0.468, -0.080, width=0.26)
    bb.write("TAPE AND HOPE", BARLOW, -0.468, -0.135, width=0.26)
    print_ = np.maximum(lay_on(bf.done(), R["strip"]), lay_on(bb.done(), R["strip2"]))
    pr = np.maximum(pl, print_)
    # print rubs off before the enamel does
    rub = ss(0.64, 0.76, n2 * 0.55 + n3 * 0.45 + 0.08 * near) * 0.7
    pr_ = pr * (1 - rub * (n3 > 0.47))
    c = mix(red, CREAM * (1 + 0.05 * (n2[..., None] - 0.5)), pr_)
    ro = 0.23 + 0.10 * n2 + 0.05 * pr
    hh = 0.0004 * nd.gaussian_filter(pr, 0.7) + 0.0006 * (n1 - 0.5)

    # --- chips ---------------------------------------------------------------------------------------------------
    T = lay["TLEN"]
    zt = np.array(lay["zt"])
    bead = np.interp(lay["ZR"] + 0.010, zt[:, 0], zt[:, 1])
    e = np.zeros((SIZE, SIZE))
    ex = lambda q, w: np.exp(-(q / w) ** 2)
    e = np.where(sides, np.maximum.reduce([ex(t - (T - 0.047), 0.035), ex(t - 0.035, 0.040), 0.9 * ex(t - bead, 0.016)]), 0)
    cor = np.maximum(ex(s - (2 * fx + 0.078), 0.05), ex(s - (lay["SLEN"] - 0.078), 0.05))
    e = np.where(sides, np.maximum(e, 0.62 * cor), e)
    tx, ty = lay["W"] - 0.048 - np.abs(X), lay["D"] - 0.048 - np.abs(Y)
    e = np.where(top, ex(np.minimum(tx, ty), 0.03), e)
    e = np.where(low, 0.5 + 0.5 * ex(np.minimum(tx, ty), 0.05), e)
    # round the latch, the hinges and the feet of the handle
    e = np.maximum(e, np.where(front, 0.75 * ex(np.hypot(s - fx + 0.505, Z - 0.03), 0.10), 0))
    e = np.maximum(e, np.where(gid == ID["strip2"], 0.7 * ex(np.hypot(np.abs(s - fx) - 0.42, Z - 0.05), 0.10), 0))
    e = np.maximum(e, np.where(top, 0.7 * ex(np.hypot(np.abs(X) - 0.345, Y), 0.07), 0))
    q = 0.52 * fbm(pos, 9.0, 4, 21) + 0.48 * fbm(pos, 31.0, 4, 33)
    q = (q - 0.5) * 2.3 + 0.5
    chip = q - (1.00 - 0.40 * e - 0.33 * ss(0.50, 1.0, near))
    ring = ss(0.0, 0.010, chip)
    core = ss(0.022, 0.050, chip)
    iron = mix(np.broadcast_to(RUST, c.shape) * (0.7 + 0.7 * n3[..., None]), np.broadcast_to(STEEL, c.shape), ss(0.56, 0.70, n3) * 0.75)
    c = mix(c, GROUND * (0.8 + 0.5 * n3[..., None]), ring)
    c = mix(c, iron, core)
    ro = ro + ring * 0.25 + core * 0.18
    me = core * ss(0.50, 0.62, n3) * 0.8
    hh = hh - 0.0016 * ss(-0.004, 0.012, chip)
    bare = ring

    # fine cracks round the blows
    cr = np.abs(fbm(pos, 21.0, 2, 51) - 0.5)
    crack = ss(0.012, 0.003, cr) * ss(0.30, 0.55, near) * ss(0.95, 0.75, near) * tin * 0.7
    c = mix(c, GROUND, crack * 0.75)
    hh = hh - crack * 0.0005

    # --- scratches, rust and dust ----------------------------------------------------------------------------------
    r = np.random.RandomState(12)
    sc = np.zeros((SIZE, SIZE), np.float32)
    for name in ("strip", "strip2"):
        b = Board(lay)
        for i in range(46):
            x, z = r.uniform(-0.70, 1.35), r.uniform(-0.47, 0.27)
            an, ln = r.normal(0.15, 0.55), r.choice([0.03, 0.05, 0.08, 0.13, 0.24], p=[0.3, 0.3, 0.2, 0.14, 0.06])
            m = (x + math.cos(an) * ln * 0.5 + r.normal() * 0.006, z + math.sin(an) * ln * 0.5 + r.normal() * 0.006)
            b.stroke([(x, z), m, (x + math.cos(an) * ln, z + math.sin(an) * ln)], r.choice([0.0010, 0.0016, 0.0024], p=[0.5, 0.35, 0.15]), i, 0.0004, 0.7)
        sc = np.maximum(sc, lay_on(b.done(), R[name]))
    t3 = np.zeros((SIZE, SIZE), np.float32)
    im = Image.new("L", (SIZE * 2, SIZE * 2), 0)
    dr = ImageDraw.Draw(im)
    for i in range(34):
        x, y = R["top"][0] + r.uniform(0, 545), R["top"][1] + r.uniform(0, 242)
        an, ln = r.uniform(0, math.pi), r.uniform(8, 60)
        dr.line([(2 * x, 2 * y), (2 * x + 2 * ln * math.cos(an), 2 * y + 2 * ln * math.sin(an))], int(r.uniform(90, 230)), int(r.choice([1, 2, 3])))
    t3 = np.asarray(im.resize((SIZE, SIZE), Image.LANCZOS), np.float32) / 255 * top
    sc = np.maximum(sc, t3)
    c = mix(c, mix(c, np.broadcast_to(np.array((0.93, 0.62, 0.60)), c.shape), 0.65), sc * (1 - bare) * 0.75)
    ro = ro + sc * 0.2
    hh = hh - sc * 0.0004
    # rust that ran down from the bare spots
    run = np.zeros((SIZE, SIZE))
    seed_ = (core * ss(0.50, 0.65, n2)) * sides
    drip = 0.55 + 0.9 * (noise(np.stack([s * 95, s * 0, gid * 3.0], -1), 71) - 0.5)
    for name in ("strip", "strip2"):
        x0, y0 = R[name]
        w_, h_ = int(lay["SLEN"] * PX) + 1, int(T * PX)
        cur = np.zeros(w_)
        for y in range(y0, y0 + h_):
            cur = np.maximum(cur * (0.955 + 0.03 * drip[y, x0:x0 + w_]), seed_[y, x0:x0 + w_])
            run[y, x0:x0 + w_] = cur
    run = nd.gaussian_filter(run, (1.2, 0.8)) * (1 - core) * sides
    c = mix(c, c * np.array((0.62, 0.42, 0.30)) + np.array((0.07, 0.030, 0.008)), np.clip(run * 0.75, 0, 0.75))
    ro = ro + run * 0.22
    # dust of the desert, dirt in the corners
    dirt = np.clip((1 - ao) * 1.35 - 0.12 + 0.35 * (n2 - 0.5), 0, 1)
    c = mix(c, c * np.array((0.42, 0.36, 0.32)), dirt * 0.85)
    dust = (ss(-0.22, -0.50, Z) * 0.55 + 0.20 * top + 0.12) * ss(0.36, 0.68, 0.6 * n1 + 0.4 * n2)
    dust = np.where(low, 0.55, dust)
    c = mix(c, np.broadcast_to(DUST, c.shape), dust * 0.55)
    ro = ro + dust * 0.45 + dirt * 0.30

    # --- the hand of the owner -------------------------------------------------------------------------------------
    b = Board(lay)
    b.stroke([(0.316, -0.229), (0.47, -0.217), (0.640, -0.221)], 0.0062, 3)
    b.stroke([(0.636, -0.208), (0.49, -0.232), (0.322, -0.215)], 0.0050, 4)
    b.write("NONE LEFT", HAND, 0.485, -0.315, width=0.285, deg=5)
    ink = lay_on(b.done(), R["strip"]) * (0.86 + 0.14 * (n3 > 0.42)) * (1 - 0.6 * ring)
    c = mix(c, np.broadcast_to(np.array((0.040, 0.040, 0.055)), c.shape), ink * 0.94)
    ro = mix(ro, 0.42, ink)

    m = tin
    col[m], rough[m], metal[m], h[m] = c[m], ro[m], me[m], hh[m]
    h = h + push * (1 + 0.0 * n1)
    emit[m] = (pl * (1 - rub * 0.8) * (1 - ring) * (1 - 0.75 * dirt) * (1 - 0.5 * dust))[m]

    # --- tape --------------------------------------------------------------------------------------------------------
    m = (gid == ID["tape"]) | (gid == ID["tape2"])
    a_, b_ = st[..., 0], st[..., 1]
    p2 = np.stack([a_ * 1.0, b_, gid * 1.0], -1)
    crease = np.abs(noise(np.stack([a_ * 13 + b_ * 16, b_ * 5 - a_ * 2, gid * 1.0], -1), 81) - 0.5)
    crease = ss(0.045, 0.0, crease)
    crease2 = ss(0.030, 0.0, np.abs(noise(np.stack([a_ * 31 - b_ * 9, b_ * 21, gid * 1.0], -1), 83) - 0.5))
    wv = np.sin(2 * math.pi * a_ / 0.0105) * 0.5 + 0.5
    wu = np.sin(2 * math.pi * b_ / 0.0128) * 0.5 + 0.5
    g = np.array((0.565, 0.575, 0.585)) * (0.90 + 0.12 * fbm(p2, 18.0, 3, 85))[..., None]
    g = g * (0.95 + 0.07 * (wv * 0.6 + wu * 0.4))[..., None]
    wd = np.where(gid == ID["tape"], 0.128, 0.118)
    rim = ss(0.010, 0.001, wd / 2 - np.abs(b_))
    la = np.where(gid == ID["tape"], st[..., 0][gid == ID["tape"]].max(), st[..., 0][gid == ID["tape2"]].max())
    endd = np.minimum(a_, la - a_)
    tatter = ss(0.030, 0.004, endd + 0.016 * noise(np.stack([b_ * 160, gid * 1.0, a_ * 6], -1), 87))
    g = mix(g, np.broadcast_to(np.array((0.27, 0.245, 0.22)), g.shape), np.clip(rim * 0.75 + 0.55 * crease, 0, 0.85))
    g = mix(g, np.broadcast_to(np.array((0.78, 0.77, 0.73)), g.shape), tatter * 0.55 * (wu > 0.45))
    g = mix(g, np.broadcast_to(DUST, g.shape), 0.30 * ss(0.45, 0.72, fbm(p2, 11.0, 4, 89)))
    g = mix(g, g * 0.45, np.clip((1 - ao) * 1.0 - 0.15, 0, 0.8))
    col[m], rough[m], metal[m] = g[m], (0.42 + 0.20 * crease + 0.12 * wv)[m], 0.12
    h[m] = (0.0016 * crease + 0.0010 * crease2 + 0.00028 * wv + 0.00028 * wu)[m]

    # --- plaster -----------------------------------------------------------------------------------------------------
    m = gid == ID["plaster"]
    g = np.array((0.800, 0.560, 0.415)) * (0.92 + 0.14 * fbm(p2, 25.0, 3, 91))[..., None]
    pad = ss(0.004, -0.004, np.maximum(np.abs(a_) - 0.062, np.abs(b_) - 0.040))
    u, w = (a_ / 0.0150), (b_ / 0.0150)
    dot = np.hypot(u - np.round(u), w - np.round(w)) * 0.0150
    dots = ss(0.0046, 0.0030, dot) * (1 - pad) * (np.abs(b_) < 0.045)
    g = mix(g, np.broadcast_to(np.array((0.40, 0.235, 0.155)), g.shape), dots * 0.85)
    g = mix(g, np.broadcast_to(np.array((0.845, 0.640, 0.500)), g.shape), pad * 0.6)
    # what comes out of a car is black
    oil = ss(0.040, 0.012, np.hypot(a_ - 0.006, (b_ + 0.004) * 1.25) + 0.030 * (fbm(p2, 34.0, 3, 93) - 0.5))
    halo = ss(0.055, 0.028, np.hypot(a_ - 0.006, (b_ + 0.004) * 1.25) + 0.036 * (fbm(p2, 26.0, 3, 95) - 0.5))
    g = mix(g, np.broadcast_to(np.array((0.36, 0.215, 0.115)), g.shape), halo * 0.60)
    g = mix(g, np.broadcast_to(np.array((0.075, 0.050, 0.035)), g.shape), oil * 0.92)
    edge = ss(0.012, 0.0, np.minimum(0.0525 - np.abs(b_), 0.0525 - np.hypot(np.maximum(np.abs(a_) - 0.1175, 0), b_)))
    g = mix(g, g * np.array((0.50, 0.44, 0.40)), edge * 0.7)
    g = mix(g, g * np.array((0.55, 0.47, 0.42)), np.clip((1 - ao) * 1.1 - 0.12, 0, 0.8))
    col[m], rough[m], metal[m] = g[m], (0.78 - 0.45 * oil)[m], 0.0
    weave = np.sin(2 * math.pi * (a_ + b_) / 0.0085) * np.sin(2 * math.pi * (a_ - b_) / 0.0085)
    h[m] = (0.00022 * weave - 0.0010 * dots + 0.0006 * pad)[m]

    # --- steel and rubber ------------------------------------------------------------------------------------------------
    m = (gid == ID["steel"]) | (gid == ID["wire"])
    ru = ss(0.52, 0.66, 0.55 * n2 + 0.45 * n3 + 0.30 * (1 - ao) - 0.06)
    g = np.array((0.60, 0.59, 0.57)) * (0.80 + 0.35 * fbm(pos * np.array((1, 1, 0.25)), 60.0, 3, 101))[..., None]
    g = mix(g, np.broadcast_to(RUST, g.shape) * (0.75 + 0.6 * n3[..., None]), ru * 0.85)
    g = mix(g, g * 0.30, np.clip((1 - ao) * 1.3 - 0.2, 0, 0.85))
    col[m], rough[m], metal[m] = g[m], (0.34 + 0.40 * ru + 0.10 * n3)[m], (0.95 - 0.80 * ru)[m]
    h[m] = (0.0006 * (n3 - 0.5) - 0.0006 * ru * n3)[m]
    m = gid == ID["grip"]
    ribs = np.sin(2 * math.pi * a_ / 0.0185) * 0.5 + 0.5
    g = np.array((0.060, 0.058, 0.060)) * (0.8 + 0.6 * n2[..., None])
    g = mix(g, np.broadcast_to(DUST, g.shape), 0.22 * ss(0.40, 0.70, n2) + 0.10 * (1 - ribs))
    col[m], rough[m], metal[m] = g[m], 0.78, 0.0
    h[m] = (0.0022 * ribs)[m]

    # --- maps -------------------------------------------------------------------------------------------------------------
    fill = nd.distance_transform_edt(~on, return_distances=False, return_indices=True)
    spread = lambda q: q[tuple(fill)]
    h = spread(h)
    pm = spread(ppm)
    # slopes are taken inside each part only, so that islands do not see each other
    gx, gy = np.gradient(h, axis=1) * pm, np.gradient(h, axis=0) * pm
    part = spread(gid)
    for g_, ax in ((gx, 1), (gy, 0)):
        bad = (part != np.roll(part, 1, ax)) | (part != np.roll(part, -1, ax))
        g_[bad] = 0
    lim = lambda q: np.clip(q, -1.6, 1.6)
    n = np.stack([-lim(gx), lim(gy), np.ones_like(gx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    ao_ = np.clip(0.12 + 0.88 * ao, 0, 1)
    save = lambda q, name: Image.fromarray(np.clip(np.round(q * 255), 0, 255).astype(np.uint8)).save(os.path.join(folder, "medkit_%s.png" % name), optimize=True)
    save(spread(np.clip(col, 0, 1)), "diff")
    save(n * 0.5 + 0.5, "nor")
    save(np.stack([spread(ao_), np.clip(spread(rough), 0.05, 1), np.clip(spread(metal), 0, 1)], -1), "arm")
    save(spread(np.clip(emit, 0, 1))[..., None] * CREAM, "emit")
    print("PAINT written to", folder)


if __name__ == "__main__":
    main(sys.argv[1])
