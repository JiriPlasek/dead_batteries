"""The Landlord's rubber stamp: comes out of his belly on a hydraulic rod and hits the ground. Sole 11 x 5 m.

head: origin in the middle of the sole's underside, which is what touches the ground. rod and rod_outer are one metre long from their
lower end up and plain along their length, so that the game can stretch them; gland is the packing at the lower end of rod_outer.
The rod sits in a ball in the head's collar: the sole can come down flat however far the rod leans, up to LEAN degrees.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import kit as k  # noqa: E402
import stampart as sa  # noqa: E402
from kit import *  # noqa: E402,F403
from machineparts import NO, Rig, flat, noise3, quad, stud  # noqa: E402

INK = "ink_wet"
W, D = sa.PAD
Z_PAD, Z_BLOCK, Z_TOP = 0.20, 0.52, 2.20  # letters below, rubber plate, wood
ROD_R, OUTER_R, ROD_FROM = 0.45, 0.66, 3.90
BALL, LEAN = 0.78, 50  # its middle is at ROD_FROM


def letter(c, cache={}):
    """One capital standing on y = 0 at x = 0 with a cap height of 1, 1 thick."""
    if c not in cache:
        g = text(c, 1.0, 1.0, INK, 3, font=sa.FONT)
        lo, hi = g.bounds()
        g.v = (g.v - (lo[0], lo[1], 0)) / (hi[1] - lo[1])  # good for letters that are as high as an E, which these are
        g.v[:, 2] = (g.v[:, 2] > g.v[:, 2].mean()).astype(float)
        cache[c] = g
    return cache[c].copy()


def frame(w, h, r, t, z0, z1, mat, seg=3):
    """Raised line round the sole: outer wall, underside, inner wall."""
    o, i = rrect(w, h, r, seg), rrect(w - 2 * t, h - 2 * t, max(r - t, 0.02), seg)
    n = len(o)
    v = [(x, y, z1) for x, y in o] + [(x, y, z0) for x, y in o] + [(x, y, z0) for x, y in i] + [(x, y, z1) for x, y in i]
    f = [(a * n + (j + 1) % n, a * n + j, (a + 1) * n + j, (a + 1) * n + (j + 1) % n) for a in range(3) for j in range(n)]
    return Geo([(x, y, z) for x, y, z in v], [q[::-1] for q in f], mat, 40, 0.0)


def outline(w, h, r, step=0.9, seg=3):
    """Rounded rectangle with points along its sides as well."""
    q = rrect(w, h, r, seg)
    out = []
    for a, b in zip(q, np.roll(q, -1, 0)):
        n = max(1, round(np.linalg.norm(b - a) / step))
        out += [a + (b - a) * i / n for i in range(n)]
    return np.array(out)


def shrink(p, q):
    """Draw an outline in by q on all sides."""
    hx, hy = np.abs(p).max(0)
    return p * (1 - q / hx, 1 - q / hy)


def skirt(p, rows, mat, ang=40, wear=0.5):
    """Side of a slab: outline p, drawn in by q at height z. rows: (q, z) from the bottom up."""
    n = len(p)
    v = [(x, y, z) for q, z in rows for x, y in (shrink(p, q) if np.isscalar(q) else p + q)]
    return Geo(v, [(a * n + j, a * n + (j + 1) % n, (a + 1) * n + (j + 1) % n, (a + 1) * n + j) for a in range(len(rows) - 1) for j in range(n)], mat, ang, wear)


def sole():
    """Rubber plate and what is raised on it. From above the letters read like the print, so from below they are mirrored."""
    word = "EVICTED"
    wd = {c: letter(c).bounds()[1][0] for c in set(word)}
    g = []
    for c, x, kx, ky in sa.line(word, wd, 9.05, 3.30):
        q = letter(c).filter(lambda c_, n: n[2] < 0.5)  # the side that sits on the plate is never seen
        g.append(q.xf(T(x, -ky / 2, 0), S(kx, ky, Z_PAD + 0.01)))
    for f in sa.FRAMES:
        g.append(frame(*f, 0.0, Z_PAD + 0.01, INK))
    # the plate, its edge a little ragged and swollen
    p = outline(W, D, 0.22, 0.62)
    n = len(p)
    rnd = random.Random(3)
    out = unit(p * (D, W))
    e = lambda q: out * (np.array([rnd.uniform(-0.03, 0.02) for _ in p]) - q)[:, None]
    g.append(skirt(p, [(e(0.03), Z_PAD), (e(0.0), Z_PAD + 0.07), (e(-0.01), Z_BLOCK - 0.09), (e(0.02), Z_BLOCK + 0.01)], "red", 60, 0.2))
    g.append(Geo([(x, y, Z_PAD) for x, y in p * 0.995], [tuple(range(n))[::-1]], "red", 50, 0.0))
    # it gets pressed into an ink pad every time, so the wood has gone red as well, in runs
    q = outline(W + 0.115, D + 0.115, 0.225, 0.42)
    m = len(q)
    h = np.array([rnd.uniform(0.0, 0.10) + (rnd.uniform(0.25, 0.55) if rnd.random() < 0.13 else 0.0) for _ in q])
    for _ in range(2):
        h = (np.roll(h, 1) + 2 * h + np.roll(h, -1)) / 4
    h = Z_BLOCK + 0.10 + h
    v = [(x, y, z) for z in (Z_BLOCK + 0.075,) for x, y in q] + [(x, y, t) for (x, y), t in zip(q, h)]
    g.append(Geo(v, [(j, (j + 1) % m, m + (j + 1) % m, m + j) for j in range(m)], INK, 60, 0.0))
    for _ in range(11):
        s = rnd.randrange(n)
        a, b = p[s], p[(s + 1) % n]
        t = unit(b - a)
        o = np.array((t[1], -t[0]))
        c = a + (b - a) * rnd.random() + o * 0.015
        r, z0, z1 = rnd.uniform(0.035, 0.07), Z_PAD + rnd.uniform(-0.09, 0.10), Z_BLOCK + 0.10
        ln = [(z1, 0.55), ((z0 + z1) / 2, 0.62), (z0 + 2.2 * r, 0.8), (z0 + r, 1.1), (z0 + 0.35 * r, 0.75), (z0, 0.12)]
        g.append(tube([(*(c + o * r * 0.2), z) for z, _ in ln], r, 3, mat=INK, caps=False, wear=0.0, scale=[k_ for _, k_ in ln], up=(*o, 0), start=PI / 2))
    return g


JOINTS = ((-1.18, 0.022), (0.35, 0.016), (1.32, 0.026))  # between the boards: y, half width


def block():
    """Moulded beech, glued up from three boards, with a groove for enormous thumbs."""
    p = outline(W + 0.10, D + 0.10, 0.22, 1.12)
    dent = lambda q, seed: shrink(p, q) - p - unit(p * (D, W)) * np.array([max(0.0, random.Random(seed * 1000 + i).gauss(0, 0.022)) for i in range(len(p))])[:, None]
    g = [skirt(p, [(0.10, Z_BLOCK), (dent(0.0, 1), Z_BLOCK + 0.09), (dent(0.0, 2), 1.13), (0.06, 1.21), (0.20, 1.22)], "wood", 38, 0.9),
         skirt(p, [(0.21, 1.19), (0.21, 1.46)], "wood", 38, 0.2),
         skirt(p, [(0.20, 1.43), (0.06, 1.44), (dent(0.02, 3), 1.52), (dent(0.04, 4), 1.64), (0.30, 1.79), (0.90, 1.95), (1.04, 2.12), (1.16, Z_TOP)], "wood", 38, 0.9)]
    g.append(Geo([(x, y, Z_TOP) for x, y in shrink(p, 1.16)], [tuple(range(len(p)))], "wood", 38, 0.5))
    # joints between the boards, over the ends and along the top
    hx, hy = (W + 0.10) / 2, (D + 0.10) / 2
    over = [(0.06, 1.44), (0.01, 1.53), (0.02, 1.64), (0.30, 1.79), (0.90, 1.95), (1.04, 2.12), (1.16, Z_TOP)]
    for y, w in JOINTS:
        path = [(sx * (hx - q), y * (1 - q / hy), z) for sx, o in ((-1, over), (1, over[::-1])) for q, z in o]
        path = np.array(path)
        nr = np.array([(sx * a, 0, b) for sx, o in ((-1, 1), (1, -1)) for a, b in ((1, -0.2), (1, 0), (0.8, 0.5), (0.4, 1), (0.6, 1), (0.8, 0.5), (0.1, 1))[::o]])
        g.append(sweep(path + unit(nr) * 0.006, [(-w, 0), (w, 0)], normals=unit(nr), mat="wood", caps=False, prof_closed=False, wear=-1.0, mitre=False))
        if g[-1].normals()[0][len(over) - 1][2] < 0:
            g[-1].f = [f[::-1] for f in g[-1].f]
    return g


def corner(sx, sy):
    """Brass round one lower corner of the block, with three screws."""
    r, hx, hy = 0.22, (W + 0.10) / 2, (D + 0.10) / 2
    arc = [(hx - r + r * math.cos(a), hy - r + r * math.sin(a), math.cos(a), math.sin(a)) for a in np.linspace(0, PI / 2, 5)]
    way = [(hx, hy - r - 1.15, 1, 0), (hx, hy - r - 0.62, 1, 0)] + arc + [(hx - r - 0.62, hy, 0, 1), (hx - r - 1.15, hy, 0, 1)]
    top = [0.86, 1.12, 1.15, 1.15, 1.15, 1.15, 1.15, 1.12, 0.86]
    v, t = [], 0.055
    for (x, y, nx, ny), z in zip(way, top):
        for o, h in ((0.0, Z_BLOCK + 0.10), (t, Z_BLOCK + 0.12), (t, z - 0.02), (0.0, z)):
            v.append((x + nx * o, y + ny * o, h))
    m = len(way)
    f = [(4 * i + j, 4 * i + 4 + j, 4 * i + 5 + j, 4 * i + 1 + j) for i in range(m - 1) for j in range(3)] + [(0, 1, 2, 3), (4 * m - 1, 4 * m - 2, 4 * m - 3, 4 * m - 4)]
    g = [Geo(v, f, "brass", 34, 1.0)]
    screw = join(lathe([(0.10, 0.0), (0.085, 0.035), (0.0, 0.050)], 8, "brass", caps=NO, ang=60, wear=0.6), quad(-0.07, 0.07, -0.011, 0.011, 0.052, "trim"))
    for x, y, d, z in ((hx, hy - r - 0.62, (1, 0, 0), 0.83), (hx - r - 0.80, hy, (0, 1, 0), 0.80), (hx - r - 0.25, hy, (0, 1, 0), 0.98)):
        g.append(place(screw, np.array((x, y, z)) + np.array(d) * t, d, (0, 0, 1), 20 + 55 * (len(g))))
    g = join(g)
    if sx < 0:
        g = g.mirror("x")
    if sy < 0:
        g = g.mirror("y")
    return g


def label(sg, big, small):
    """Card in a brass frame on the long side: what it prints."""
    w, h, y = 3.5, 0.50, (D + 0.10) / 2
    e = 0.075  # shade under the frame only
    q = [(x, z, 0.02) for d in (0, e) for x, z in inset2(rrect(w, h), d)]
    g = [Geo(q, [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + [(4, 5, 6, 7)], "paper", 40, 0.0)]
    p = rrect(w, h)
    g.append(sweep([(x, z, 0.03) for x, z in p], [(-0.035, -0.03), (0.035, -0.03), (0.035, 0.03), (-0.035, 0.03)], closed=True, mat="brass", ang=30, wear=0.8, up=(0, 0, 1)))
    a = flat(text(big, 0.40, 0.01, "trim", 1, font=os.path.join(sa.FONTS, "barlowcondensed", "BarlowCondensed-Bold.ttf"), align="LEFT")).wear(-1.0)
    b = flat(text(small or "No.13", 0.20, 0.01, "red", 1, font=os.path.join(sa.FONTS, "barlowcondensed", "BarlowCondensed-Bold.ttf"), align="LEFT")).wear(-1.0)
    a.v[:, :2] -= (a.bounds()[0][0] + w / 2 - 0.12, a.bounds()[0][1] / 2 + a.bounds()[1][1] / 2)
    b.v[:, :2] -= (b.bounds()[1][0] - w / 2 + 0.12, b.bounds()[0][1] / 2 + b.bounds()[1][1] / 2)
    g += [a.move(0, 0, 0.026), b.move(0, 0, 0.026)]
    return join(g).xf(aim((0, sg, 0), (0, 0, 1), (0, sg * y, 0.87)))


def handle():
    """Turned collar on a steel flange, and in its brass cup the ball that the rod comes out of."""
    g = [lathe([(1.36, Z_TOP - 0.02), (1.36, Z_TOP + 0.10), (1.30, Z_TOP + 0.15), (1.08, Z_TOP + 0.15)], 26, "metal", caps=NO, ang=35, wear=0.8)]
    for i in range(8):
        a = TAU * (i + 0.5) / 8
        g.append(bolt(0.105, 0.10).move(1.21 * math.cos(a), 1.21 * math.sin(a), Z_TOP + 0.15))
    z = Z_TOP + 0.13
    g.append(lathe([(1.06, z), (1.09, z + 0.10), (1.02, z + 0.19), (0.88, z + 0.22), (0.86, z + 0.30), (0.97, z + 0.38), (1.02, z + 0.54), (0.97, z + 0.72), (0.86, z + 0.86),
                    (0.74, z + 0.98), (0.70, z + 1.08), (0.76, z + 1.13), (0.76, z + 1.20), (0.68, z + 1.24)], 24, "wood", caps=NO, ang=50, wear=0.7))
    z, b = z + 1.20, ROD_FROM
    g.append(lathe([(0.70, z), (0.79, z + 0.05), (0.92, b - 0.20), (0.92, b - 0.02), (0.89, b + 0.03), (0.80, b + 0.03), (BALL - 0.015, b - 0.05)], 20, "brass", caps=NO, ang=35, wear=0.9))
    g.append(lathe([(BALL * math.cos(t), b + BALL * math.sin(t)) for t in np.radians((-6, 10, 28, 46, 66))] + [(0.0, b + BALL)], 20, "chrome", caps=NO, ang=60, wear=0.0))
    for i in range(3):
        a = TAU * (i + 0.25) / 3
        g.append(place(stud(0.055, 0.045, "metal"), (0.92 * math.cos(a), 0.92 * math.sin(a), b - 0.11), (math.cos(a), math.sin(a), 0)))
    return g


def head():
    parts = {"sole": sole(), "block": block(), "handle": handle(), "corners": [corner(x, y) for x in (-1, 1) for y in (-1, 1)],
             "labels": [label(1, "EVICTED", "INK IS FINAL"), label(-1, "EVICTED", "")]}
    print("  ", {n: join(g).tris() for n, g in parts.items()})
    return join([join(g) for g in parts.values()])


def rod():
    return lathe([(ROD_R, 0.0), (ROD_R, 1.0)], 24, "chrome", caps=(True, True), ang=60, wear=0.0)


def rod_outer():
    """Tube: outside, lower edge, bore."""
    return lathe([(ROD_R + 0.03, 1.0), (ROD_R + 0.03, 0.0), (OUTER_R, 0.0), (OUTER_R, 1.0)], 24, "metal", caps=NO, ang=50, wear=0.25)


def gland():
    """Packing nut with a wiper and what the wiper has collected. Origin like rod_outer's: the lower end of the tube."""
    r = OUTER_R
    g = [lathe([(ROD_R + 0.05, -0.16), (r + 0.02, -0.16), (r + 0.08, -0.12), (r + 0.08, 0.06), (r + 0.20, 0.08), (r + 0.20, 0.25), (r + 0.01, 0.30)], 24, "metal", caps=NO, ang=35, wear=0.9),
         lathe([(ROD_R, -0.24), (ROD_R + 0.07, -0.23), (ROD_R + 0.10, -0.15)], 20, "rubber", caps=NO, ang=60, wear=0.2)]
    for i in range(8):
        a = TAU * (i + 0.5) / 8
        g.append(place(bolt(0.06, 0.05), ((r + 0.115) * math.cos(a), (r + 0.115) * math.sin(a), 0.07), (0, 0, -1)))
    rnd = random.Random(8)
    ring_ = [(ROD_R + rnd.uniform(0.02, 0.07), a) for a in np.linspace(0, TAU, 18, endpoint=False)]
    v = [(q * math.cos(a), q * math.sin(a), z) for z, s in ((-0.36, 0.0), (-0.29, 1.0), (-0.22, 0.6)) for q, a in [(ROD_R + (r_ - ROD_R) * s + 0.002, a) for r_, a in ring_]]
    g.append(Geo(v, [(m * 18 + i, m * 18 + (i + 1) % 18, (m + 1) * 18 + (i + 1) % 18, (m + 1) * 18 + i) for m in range(2) for i in range(18)], "trim", 180, 0.0))
    return join(g)


def on_joint(v, y, w):
    """Corners of the strips laid over a joint: they are the only ones exactly that far beside it."""
    hy = (D + 0.10) / 2
    q = np.interp(v[:, 2], [1.44, 1.53, 1.64, 1.79, 1.95, 2.12, Z_TOP], [0.06, 0.01, 0.02, 0.30, 0.90, 1.04, 1.16])
    return (v[:, 2] > 1.42) & (np.abs(np.abs(v[:, 1] - y * (1 - q / hy)) - w) < 0.004)


def grime(v, n):
    """Old varnish: darker low down and in patches, handled bright where it was gripped."""
    big = noise3(v * (0.5, 0.9, 1.6), 3) * 0.6 + noise3(v * (2.0, 2.0, 2.0), 5) * 0.4
    g = np.clip(0.10 + 0.45 * smoothstep(0.42, 0.75, big) + 0.25 * smoothstep(1.2, 0.5, v[:, 2]), 0, 0.7)
    for y, w in JOINTS:  # black with what has been rubbed into them
        g[on_joint(v, y, w)] = 1.0
    return g


def smear(v, n):
    """Streaks of grease along the rod: they must be the same all the way up, because it gets stretched."""
    a = np.arctan2(v[:, 1], v[:, 0])
    return np.clip(0.95 * np.maximum(0, np.sin(a * 3 + 0.7) * np.sin(a * 7 + 2.0) * 1.6 - 0.15), 0, 0.85)


def build(name="landlord_stamp"):
    k.reset()
    rig = Rig(name, 32, 1.6)
    rig.part("head", head(), grime=grime)
    rig.part("rod", rod().move(0, 0, ROD_FROM), (0, 0, ROD_FROM), grime=smear)
    rig.part("rod_outer", rod_outer().move(0, 0, ROD_FROM + 1), (0, 0, ROD_FROM + 1), grime=smear)
    rig.part("gland", gland().move(0, 0, ROD_FROM + 1), (0, 0, ROD_FROM + 1))
    return rig.write(extra={
        "sole": {"size": [W, D], "print": "game/assets/fx/stamp_evicted.png is 12 x 6 m of ground with a print of this size in it, its top towards -z"},
        "rod": {"from": ROD_FROM, "diameter": 2 * ROD_R, "outer_diameter": 2 * OUTER_R,
                "ball": {"at": [0, ROD_FROM, 0], "radius": BALL, "leans": LEAN},
                "note": "rod starts in the middle of a ball, %.1f above the ground side of the sole: keep the head level and lean the rod, up to %d degrees any way. "
                        "rod and rod_outer: stretch scale.y, their length is 1. gland sits at the lower end of rod_outer (same position) and is not stretched" % (ROD_FROM, LEAN)},
    }, materials={INK: ["9c0f0a", 0.0, 0.07, 0.0]})


if __name__ == "__main__":
    build()
