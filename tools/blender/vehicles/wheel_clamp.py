"""A parking clamp on one wheel of a car: wheel_clamp.glb, a present from the Landlord.

Made for a wheel with a radius of 1: origin in the middle of the wheel, its axis along X, the outside of the car at +X. The jaws hold
the tyre at four and at eight o'clock, below the axle, because above it the wheel arches of our cars reach further out than its inside.
The front and the rear arm differ (one is a telescope), so it may be turned round for the other side of the car.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import kit as k  # noqa: E402
from kit import *  # noqa: E402,F403
from machineparts import NO, Rig, noise3, stud  # noqa: E402

FACE, TREAD = 0.60, 1.045  # the widest of our tyres is 0.58 R to a side, and its lugs need some air
RIM = 0.565  # from here on an arm is out from under the dish: a row of corners here keeps the shade under it from spreading along the arm
OUT = T(0, 0, 0) @ aim((1, 0, 0), (0, 0, 1))  # what is modelled flat (x right, y up) as seen from outside
DOWN = 32.0  # degrees below the axle


def way(a):
    """Direction in the plane of the wheel, degrees from the front upwards."""
    return np.array((0.0, math.cos(k.rad(a)), math.sin(k.rad(a))))


def tube8(w, h, c=0.24):
    """Box section with its corners taken off."""
    q = min(w, h) * c
    return [(-w / 2 + q, -h / 2), (w / 2 - q, -h / 2), (w / 2, -h / 2 + q), (w / 2, h / 2 - q), (w / 2 - q, h / 2), (-w / 2 + q, h / 2), (-w / 2, h / 2 - q), (-w / 2, -h / 2 + q)]


def hook(d, w, h, start, mat, tip=0.70):
    """From the middle of the wheel out, across the tread and in again behind the tyre."""
    x = np.array((1.0, 0.0, 0.0))
    f, t = FACE + 0.012 + h / 2, TREAD + 0.045 + h / 2
    c = 0.10
    path = [d * start + x * f, d * RIM + x * f, d * (t - c) + x * f, d * t + x * (f - c), d * t - x * (f - c), d * (t - c) - x * f, d * tip - x * f]
    nr = [x, x, x + d * 0.4, d + x * 0.4, d - x * 0.4, -x + d * 0.4, -x]
    if start > RIM:
        path, nr = path[:1] + path[2:], nr[1:]
    g = sweep(path, tube8(w, h), normals=unit(np.array(nr)), mat=mat, ang=30, wear=1.0)
    del g.f[-2], g.m[-2], g.a[-2], g.w[-2], g.n[-2]  # the end that is under the dish
    return g


def pad(a, mat):
    """What lies on the tread: a curved plate without its hidden side."""
    s = [way(a + q) for q in (-15, -5, 5, 15)]
    v, f = [], []
    for i, d in enumerate(s):
        for x, r in ((-0.47, TREAD), (-0.44, TREAD + 0.055), (0.44, TREAD + 0.055), (0.47, TREAD)):
            v.append((x, d[1] * r, d[2] * r))
    for i in range(3):
        f += [(4 * i + j, 4 * i + j + 1, 4 * i + j + 5, 4 * i + j + 4) for j in range(3)]
    f += [(3, 2, 1, 0), (12, 13, 14, 15)]
    g = Geo(v, f, mat, 35, 1.0)
    if (g.normals()[0][1] @ way(a)) < 0:
        g.f = [q[::-1] for q in g.f]
    return g


def glyph(c, w=0.62, t=0.215, u=0.18, ch=0.19, ci=0.05):
    """A capital in as few flat pieces as it can be read in: cap height 1, each piece convex, none on top of another."""
    o = [(ch, 0), (w - ch, 0), (w, ch), (w, 1 - ch), (w - ch, 1), (ch, 1), (0, 1 - ch), (0, ch)]
    i = [(t + ci, u), (w - t - ci, u), (w - t, u + ci), (w - t, 1 - u - ci), (w - t - ci, 1 - u), (t + ci, 1 - u), (t, 1 - u - ci), (t, u + ci)]
    ring = [[o[j], o[(j + 1) % 8], i[(j + 1) % 8], i[j]] for j in range(8)]
    bar = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    m = w / 2
    flip = lambda q: [(w - x, y) for x, y in q][::-1]
    if c == "O":
        return ring
    if c == "C":
        return [ring[j] for j in (0, 1, 3, 4, 5, 6, 7)] + [[(w - t, u + ci), (w, ch), (w, 0.37), (w - t, 0.37)], [(w - t, 0.63), (w, 0.63), (w, 1 - ch), (w - t, 1 - u - ci)]]
    if c == "U":
        return [ring[7], ring[0], ring[1], [(0, ch), (t, u + ci), (t, 1), (0, 1)], [(w - t, u + ci), (w, ch), (w, 1), (w - t, 1)]]
    if c == "N":
        q = t * 0.92
        return [bar(0, q, 0, 1), bar(w - q, w, 0, 1), [(q, 0.55), (w - q, 0), (w - q, 0.45), (q, 1)]]
    if c == "T":
        return [bar(0, w, 1 - u, 1), bar(m - t / 2, m + t / 2, 0, 1 - u)]
    if c == "Y":
        a = [(m - t / 2, 0.42), (m, 0.42), (m, 0.75), (1.08 * t, 1), (0, 1)]
        return [bar(m - t / 2, m + t / 2, 0, 0.42), a, flip(a)]
    if c == "A":
        a = [(0, 0), (t, 0), (t, 1 - u - ci), (0, 1 - ch)]
        return [a, flip(a), ring[3], ring[4], ring[5], bar(t, w - t, 0.26, 0.42)]
    if c == "R":
        b, h = 0.42, 0.165
        o = [(t, b), (w - ch, b), (w, b + ch), (w, 1 - ch), (w - ch, 1), (t, 1)]
        i = [(t, b + h), (w - t - ci, b + h), (w - t, b + h + ci), (w - t, 1 - h - ci), (w - t - ci, 1 - h), (t, 1 - h)]
        return [bar(0, t, 0, 1)] + [[o[j], o[j + 1], i[j + 1], i[j]] for j in range(5)] + [[(w - t, 0), (w + 0.02, 0), (t + 0.23, b), (t + 0.01, b)]]
    if c == "I":
        return [bar(m - t / 2, m + t / 2, 0, 1)]
    if c in "EF":
        return [bar(0, t, 0, 1), bar(t, w * 0.94, 1 - u, 1), bar(t, w * 0.84, 0.42, 0.42 + u)] + ([bar(t, w * 0.94, 0, u)] if c == "E" else [])
    if c == "P":
        return glyph("R")[:-1]
    if c == "S":
        q = 0.11
        return [[(0, 1 - u), (w, 1 - u), (w, 1 - q), (w - q, 1), (q, 1), (0, 1 - q)], [(0, u), (0, q), (q, 0), (w - q, 0), (w, q), (w, u)], bar(0, t, 0.41 + u, 1 - u), bar(w - t, w, u, 0.41),
                [(0, 0.41 + u), (0, 0.41 + q), (q, 0.41), (w, 0.41), (w, 0.41 + u - q), (w - q, 0.41 + u)]]
    raise KeyError(c)


def words(s, cap, mat, gap=0.15, space=0.40):
    """A line of those, centred."""
    v, f, x = [], [], 0.0
    for c in s:
        if c == " ":
            x += space - gap
            continue
        for q in glyph(c):
            f.append(tuple(range(len(v), len(v) + len(q))))
            v += [((x + a) * cap, b * cap, 0.0) for a, b in q]
        x += 0.62 + gap
    g = Geo(v, f, mat, 40, -1.0)
    return g.move(-(x - gap) * cap / 2, 0, 0)


def sign():
    """NOT YOUR CAR, on a plate that somebody has riveted on not quite straight."""
    p = rrect(0.68, 0.42, 0.05, 1)
    n = len(p)
    v = [(x, y, z) for z in (0.0, 0.022) for x, y in p]
    g = [Geo(v, [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], "white", 30, 0.8)]
    g += [words("NOT", 0.155, "trim").move(0, 0.012, 0.024), words("YOUR CAR", 0.108, "trim").move(0, -0.150, 0.024)]
    g += [stud(0.020, 0.013, "metal", 5).copy().move(x, y, 0.022) for x in (-0.305, 0.305) for y in (-0.175, 0.175)]
    return join(g).rot("z", 4.0).move(0, 0.03, FACE + 0.192)


def dish():
    """Pressed steel over the wheel nuts, so that nobody gets at them."""
    f = FACE
    g = [lathe([(0.525, f - 0.02), (0.535, f + 0.075), (0.480, f + 0.112), (0.405, f + 0.092), (0.350, f + 0.175), (0.0, f + 0.182)], 24, "yellow", caps=NO, ang=40, wear=1.0)]
    for i in range(5):
        a = TAU * (i + 0.25) / 5
        g.append(stud(0.034, 0.034, "metal", 6).copy().move(0.440 * math.cos(a), 0.440 * math.sin(a), f + 0.101))
    return g


def telescope(d):
    """The rear arm comes out of a wider tube and is locked there."""
    w, h = 0.245, 0.150
    side = np.cross((1.0, 0, 0), d)
    x = np.array((1.0, 0.0, 0.0))
    mid = FACE + 0.012 + h / 2
    g = [hook(d, 0.180, 0.098, 0.66, "metal")]
    outer = sweep([d * 0.33 + x * mid, d * RIM + x * mid, d * 0.775 + x * mid], tube8(w, h), normals=x, mat="yellow", ang=30, wear=1.0)
    lip = sweep([d * 0.765 + x * mid, d * 0.835 + x * mid], tube8(w + 0.045, h + 0.040), normals=x, mat="yellow", ang=30, wear=1.0)
    g += [outer.filter(lambda c, n: n @ d > -0.5 and n @ d < 0.5), lip]
    # holes in the inner tube, one for every size of wheel
    for r in (0.880, 0.950):
        c = d * r + x * (FACE + 0.012 + 0.098 + 0.002)
        g.append(Geo([c + (d * math.cos(a) + side * math.sin(a)) * 0.026 for a in np.linspace(0, TAU, 6, endpoint=False)], [tuple(range(6))], "trim", 40, -1.0))
        if g[-1].normals()[0][0][0] < 0:
            g[-1].f = [q[::-1] for q in g[-1].f]
    return g


def padlock(d):
    """Brass, larger than any car deserves, hanging from an eye on the outer tube."""
    x0 = FACE + 0.012 + 0.150
    at = d * 0.655
    side = np.cross((1.0, 0, 0), d)
    lug = [(0.0, -0.055), (0.075, -0.055), (0.115, -0.020), (0.115, 0.020), (0.075, 0.055), (0.0, 0.055)]  # out, across
    v = [at + np.array((x0 + o - 0.01, 0, 0)) + side * s + d * t for t in (-0.018, 0.018) for o, s in lug]
    n = len(lug)
    g = [Geo(v, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n - 1)], "metal", 30, 0.8)]
    fn, ar = g[0].normals()
    c = np.array([g[0].v[list(q)].mean(0) for q in g[0].f]) - g[0].v.mean(0)
    g[0].f = [q if s > 0 else q[::-1] for q, s in zip(g[0].f, (c * fn).sum(1))]
    x, y, z = x0 + 0.062, at[1], at[2]
    r = 0.078
    arch = [(x, y - r, z - 0.165), (x, y - r, z - 0.030)] + [(x, y - r * math.cos(a), z - 0.030 + r * math.sin(a)) for a in (PI / 4, PI / 2, 3 * PI / 4)] + [(x, y + r, z - 0.030), (x, y + r, z - 0.165)]
    g.append(tube(arch, 0.021, 5, mat="chrome", caps=False, up=(1, 0, 0), wear=0.3))
    g.append(k.box(0.105, 0.285, 0.230, 0.024, 1, "brass").move(x, y, z - 0.270))
    q = x + 0.0535
    g.append(Geo([(q, y + 0.026 * math.cos(a), z - 0.255 + 0.026 * math.sin(a)) for a in np.linspace(0, TAU, 6, endpoint=False)]
                 + [(q, y - 0.010, z - 0.262), (q, y - 0.017, z - 0.325), (q, y + 0.017, z - 0.325), (q, y + 0.010, z - 0.262)], [tuple(range(6)), (6, 7, 8, 9)], "trim", 40, -1.0))
    return g


def chips(seed=4):
    """Where the paint has been knocked off an edge and the rust has come: a ragged patch on the face, and what is next to it on the corner."""
    rnd = random.Random(seed)
    x = np.array((1.0, 0.0, 0.0))
    g = []

    def patch(c, along, inw, nr, length, deep, inw2, nr2, w2):
        c, along, inw, nr, inw2, nr2 = (np.asarray(q, float) for q in (c, along, inw, nr, inw2, nr2))
        n = 5
        top = [c + along * length * (0.5 - (i + rnd.uniform(0.15, 0.85)) / n) + inw * deep * rnd.uniform(0.35, 1.0) * math.sin(PI * (i + 0.5) / n) ** 0.5 for i in range(n)]
        for q, m in (([c - along * length / 2, c + along * length / 2] + top, nr),
                     ([c + along * length * 0.5, c - along * length * 0.5, c - along * length * 0.36 + inw2 * w2, c + along * length * 0.30 + inw2 * w2], nr2)):
            r = Geo([p + m * 0.003 for p in q], [tuple(range(len(q)))], "rust", 40, -1.0)
            if r.normals()[0][0] @ m < 0:
                r.f = [r.f[0][::-1]]
            g.append(r)

    f, r = way(-DOWN), way(180 + DOWN)
    for d, at, sg, w, h, length, deep in ((f, 0.98, 1, 0.215, 0.120, 0.13, 0.055), (f, 0.70, -1, 0.215, 0.120, 0.09, 0.040), (f, 0.60, 1, 0.215, 0.120, 0.05, 0.022),
                                          (r, 0.60, 1, 0.245, 0.150, 0.11, 0.050)):
        side = np.cross(x, d) * sg
        q = min(w, h) * 0.24
        patch(d * at + side * (w / 2 - q) + x * (FACE + 0.012 + h), d, -side, x, length, deep, unit(side - x), unit(side + x), q * 1.41)
    side = np.cross(x, f)  # and where the arm goes over the tread
    q = 0.120 * 0.24
    patch(f * (TREAD + 0.045 + 0.120) + side * (0.215 / 2 - q) + x * 0.22, x, -side, f, 0.16, 0.060, unit(side - f), unit(side + f), q * 1.41)
    return g


def grime(v, n):
    """Road dirt from below, and streaks from everything that rusts."""
    q = noise3(v * (3.0, 3.0, 1.2), 2) * 0.6 + noise3(v * 7.0, 7) * 0.4
    low = smoothstep(0.25, -0.75, v[:, 2])
    return np.clip(0.10 + 0.50 * smoothstep(0.46, 0.72, q) * (0.45 + 0.55 * low) + 0.22 * low, 0, 0.75)


def build(name="wheel_clamp"):
    k.reset()
    f, r = way(-DOWN), way(180 + DOWN)
    parts = {
        "dish": [g.xf(OUT) for g in dish()], "sign": [sign().xf(OUT)], "front arm": [hook(f, 0.215, 0.120, 0.33, "yellow")], "rear arm": telescope(r),
        "pads": [pad(-DOWN, "yellow"), pad(180 + DOWN, "metal")], "padlock": padlock(r), "chips": chips(),
    }
    print("  ", {n: join(g).tris() for n, g in parts.items()})
    rig = Rig(name, 48, 0.55)
    rig.part("clamp", join([join(g) for g in parts.values()]), grime=grime)
    return rig.write(extra={
        "fits": {"wheel_radius": 1.0, "tyre_half_width_up_to": FACE, "jaws_degrees_from_front": [-DOWN, 180 + DOWN]},
        "note": "scale it by the wheel's radius and hang it where the wheel steers but does not spin; outside at +x, so turn it by 180 degrees about y for a wheel on the left",
    })


if __name__ == "__main__":
    build()
