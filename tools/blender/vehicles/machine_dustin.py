"""Dustin: robot vacuum cleaner, boss of act 3. Kitchen knives taped round the rim, a party speaker strapped to the lid. 21.7 m across.

Front = +Y, origin on the ground in the middle. The lid is hinged at the rear and carries the speaker, its cones, the disco lights and the
bread knife; the battery waits on a spring at the front of the bay under it.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import kit as k  # noqa: E402
from kit import *  # noqa: E402,F403
from machineparts import LIGHTS_NOTE, NO, Rig, bend, course, flat, hoop, light, noise3, quad, slab, stud  # noqa: E402

UP = np.array((0.0, 0.0, 1.0))
RB, RP = 10.75, 11.02  # body wall, bumper
Z0, ZF, ZD = 0.62, 1.55, 4.40  # underside, floor of the bay, deck
RL, HY, HZ = 8.66, -6.70, 4.36  # lid: radius, hinge line
ZL = 4.62  # top of the lid
W, D, H = 13.2, 4.2, 3.35  # speaker
SPK_AT, SPK_YAW = (0.0, 1.0, ZL), 5.0
CONE_X, CONE_Z, CONE_R = 3.85, 1.675, 1.22
LED_Z, LED_R, LED_W = 3.56, 10.85, 0.44
BRUSH = (5.95, 5.95, Z0)
WHEEL_X, WHEEL_R, WHEEL_W = 7.6, 1.75, 1.30
ROLLER = (0.0, 2.2, 1.14)
BATTERY = (0.0, 5.75, 1.95)


def polar(r, a, z):
    return np.array((r * math.cos(a), r * math.sin(a), z))


def az(th):
    """Clock angle from his nose (positive = his right, +X) to the usual angle."""
    return rad(90 - th)


def dee(r, y0, n=41):
    """Outline of the lid, counter-clockwise: a circle cut off along the hinge line."""
    a = math.asin(y0 / r)
    t = np.linspace(a, PI - a, n)
    return np.stack([r * np.cos(t), r * np.sin(t)], 1)


def skin(loops, mat, ang=40, wear=0.5):
    """Surface through closed outlines of equal length: (outline, z)."""
    m = len(loops[0][0])
    v = [(x, y, z) for p, z in loops for x, y in p]
    f = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(len(loops) - 1) for j in range(m)]
    return Geo(v, f, mat, ang, wear)


def turned(g):
    g = g.copy()
    g.f = [q[::-1] for q in g.f]
    return g


def letters(s, size, mat="trim", res=2, align="CENTER"):
    """Painted lettering in the plane z = 0."""
    g = flat(text(s, size, 0.02, mat, res, align=align))
    g.v[:, 2] = 0.0
    return g.wear(-1.0)


def tape(path, normals, w, mat="rim", wear=0.15, seed=0, spans=False):
    """Strip of gaffer tape along a path on a surface, its ends torn off by hand. spans: it bridges gaps, so its back is seen too."""
    rnd = random.Random(seed)
    p = np.asarray(path, float)
    n = np.broadcast_to(unit(np.asarray(normals, float)), p.shape)
    s = unit(np.cross(np.gradient(p, axis=0), n)) * (w / 2)
    m = len(p)
    up = n * 0.035
    v = np.vstack([p - s, p + s, p - s + up, p + s + up])
    f = []
    for i in range(m - 1):
        a, b, c, d = i, i + 1, m + i + 1, m + i
        f += [(2 * m + a, 2 * m + b, 2 * m + c), (2 * m + a, 2 * m + c, 2 * m + d), (a, 2 * m + a, 2 * m + b, b)[::-1], (d, 2 * m + d, 2 * m + c, c)]
        if spans:
            f += [(c, b, a), (d, c, a)]
    g = Geo(v, f, mat, 60, wear)
    if g.normals()[0][0] @ n[0] < 0:
        g = turned(g)
    for e, q in ((0, 1), (-1, -2)):
        d = unit(p[e] - p[q])
        k_ = 6
        xs = np.linspace(-1, 1, k_)
        v = [p[e] + s[e] * x + up[e] for x in xs] + [p[e] + s[e] * x + d * rnd.uniform(0.04, 0.24) + up[e] * 0.86 for x in xs]
        t = Geo(v, [(i, i + 1, k_ + i + 1, k_ + i) for i in range(k_ - 1)], mat, 60, 0.0)
        if t.normals()[0][0] @ n[e] < 0:
            t = turned(t)
        g = join(g, t, turned(t).move(*(-up[e] * 0.5))) if spans else join(g, t)
    return g


def hair(axis_pts, r, rnd, n, mats=("trim", "wood", "trim", "fabric"), wire=0.028, seg=9, loose=2, reach=9.0):
    """Hair wound round an axis from p0 to p1: untidy loops, and some ends that stay within reach of the axis."""
    p0, p1 = (np.asarray(q, float) for q in axis_pts)
    M = aim(p1 - p0, UP, p0)
    ln = np.linalg.norm(p1 - p0)
    g = []
    for i in range(n):
        z, t = rnd.uniform(0, ln), rnd.uniform(0, TAU)
        tx, ty = rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35)
        q = []
        for j in range(seg):
            a = t + TAU * j / seg
            rr = r * rnd.uniform(1.0, 1.16)
            q.append((rr * math.cos(a), rr * math.sin(a), min(max(z + rr * (tx * math.cos(a) + ty * math.sin(a)) * 0.5, -0.02), ln + 0.02)))
        g.append(tube(q, wire * rnd.uniform(0.7, 1.4), 3, closed=True, mat=rnd.choice(mats), wear=0))
    for i in range(loose):
        a, z = rnd.uniform(0, TAU), rnd.uniform(0, ln)
        q = [(r * math.cos(a), r * math.sin(a), z)]
        d = np.array((math.cos(a + 1.1), math.sin(a + 1.1), rnd.uniform(-0.2, 0.2)))
        for j in range(4):
            e = np.array(q[-1]) + d * r * rnd.uniform(0.4, 0.8)
            e[:2] *= min(1.0, reach / max(1e-6, math.hypot(e[0], e[1])))
            q.append(e)
            d = unit(d + (rnd.uniform(-0.8, 0.8), rnd.uniform(-0.8, 0.8), rnd.uniform(-0.3, 0.3)))
        g.append(tube(q, wire, 3, mat=rnd.choice(mats), caps=False, wear=0, scale=[1, 1, 1, 0.8, 0.4]))
    return join(g).xf(M)


def fluff(r, seed=0, mat="fabric", flatten=0.7):
    """A ball of what he picks up."""
    g = ball(r, 9, 6, mat)
    n = noise3(g.v / r * 1.7 + seed * 7.3, seed)
    g.v = g.v * (0.72 + 0.62 * n)[:, None] * (1, 1, flatten)
    return g.wear(0)


# --------------------------------------------------------------------------
# body
# --------------------------------------------------------------------------
def louvres(x0, x1, y0, y1, n, mat="plastic"):
    """Air outlet on the wall: flat, x right, y up, z out."""
    m = 5
    g = [course(x0 - 0.16, x1 + 0.16, y0 - 0.16, y0, 0, 0.09, mat, m), course(x0 - 0.16, x1 + 0.16, y1, y1 + 0.16, 0, 0.09, mat, m),
         slab(x0 - 0.16, x0, y0, y1, 0, 0.09, mat), slab(x1, x1 + 0.16, y0, y1, 0, 0.09, mat)]
    xs = np.linspace(x0, x1, m + 1)
    g.append(Geo([(x, y, 0.012) for x in xs for y in (y0, y1)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(m)], "rubber", 40, 0))
    for j in range(n):
        y = lerp(y0, y1, (j + 0.5) / n)
        h = (y1 - y0) / n
        v = [(x, yy, z) for x in xs for yy, z in ((y - h * 0.30, 0.02), (y - h * 0.36, 0.085), (y + h * 0.10, 0.02))]
        g.append(Geo(v, [t for i in range(m) for t in ((3 * i + 1, 3 * i + 4, 3 * i + 5, 3 * i + 2), (3 * i, 3 * i + 3, 3 * i + 4, 3 * i + 1))], mat, 30, 0.4))
    return join(g)


def shell():
    n = 96
    wall = [(10.30, Z0), (10.55, 0.74), (10.66, 1.00), (10.75, 1.12), (10.75, 3.02), (10.69, 3.10), (10.52, 3.12), (10.52, 3.24)]
    top = [(10.52, 3.24), (10.78, 3.27), (10.82, 3.34), (10.82, 3.78), (10.73, 4.02), (10.44, 4.24), (9.92, 4.36), (8.98, ZD)]
    g = [lathe(wall, n, "plastic", caps=NO, ang=35, wear=0.6), lathe(top, n, "trim", caps=NO, ang=35, wear=0.5)]
    hole = dee(RL + 0.10, HY - 0.14)
    # deck behind the hinge and the lip round the bay
    g.append(plate(circle(8.98, n), 0.01, holes=[hole], mat="trim", wear=0.3).filter(lambda c, m: m[2] > 0.5).move(0, 0, ZD - 0.01))
    g.append(skin([(hole, ZF), (hole, ZD)], "plastic", 40, 0.0))
    g[-1] = turned(g[-1])
    # a ledge that the lid closes on, with a foam seal
    a, b = dee(RL + 0.10, HY - 0.14), dee(RL - 0.22, HY + 0.18)
    g.append(skin([(b, ZD - 0.42), (b, ZD - 0.30), (a, ZD - 0.30)], "trim", 40, 0.4))
    g[-1] = turned(g[-1]) if g[-1].normals()[0][-1][2] < 0 else g[-1]
    # underside: plate with the wells for wheels and roller
    ho = [rrect(1.8, 3.9) + (s * WHEEL_X, 0) for s in (-1, 1)] + [rrect(10.9, 2.6) + ROLLER[:2]]
    g.append(plate(hole, 0.01, holes=ho, mat="trim", wear=0.0).filter(lambda c, m: m[2] > 0.5).move(0, 0, ZF - 0.01))
    g.append(plate(circle(10.32, n), 0.01, holes=ho, mat="plastic", wear=0.3).filter(lambda c, m: m[2] < -0.5).move(0, 0, Z0))
    for h, z in zip(ho, (3.72, 3.72, 2.55)):
        m = len(h)
        h = ccw(h)
        inner = Geo([(x, y, q) for q in (Z0, z) for x, y in h], [(j, (j + 1) % m, m + (j + 1) % m, m + j)[::-1] for j in range(m)] + [tuple(range(m, 2 * m))[::-1]], "trim", 40, 0)
        out = inset2(ccw(h), -0.12)
        g += [inner, Geo([(x, y, q) for q in (ZF, z + 0.12) for x, y in out], [(j, (j + 1) % m, m + (j + 1) % m, m + j) for j in range(m)] + [tuple(range(m, 2 * m))], "plastic", 40, 0.5)]
    return g


def rear(rnd):
    """The end he turns to nobody: bin, outlets, contacts."""
    g = []
    a = az(180)
    B = lambda q: bend(q, RB, 0, 0, a)
    g.append(B(course(-4.4, 4.4, 1.22, 2.98, 0, 0.055, "trim", 12)))
    g += [B(louvres(-4.05, -1.5, 1.55, 2.65, 6).move(0, 0, 0.055)), B(louvres(1.5, 4.05, 1.55, 2.65, 6).move(0, 0, 0.055))]
    g.append(B(join(plate(rrect(1.5, 0.62, 0.3, 3), 0.12, 0.03, mat="red", wear=0.6).move(0, 1.72, 0.05), letters("BIN FULL", 0.42, "white", 2).move(0, 2.62, 0.075),
                    lathe([(0.10, 0), (0.09, 0.05), (0, 0.07)], 8, "light_rear", caps=NO, ang=180, wear=0).move(0, 2.24, 0.055))))
    for s in (-1, 1):
        g.append(B(plate(rrect(0.75, 0.42, 0.06, 1), 0.05, 0.0, mat="brass", wear=0.6).move(s * 4.95, 1.42, 0)))
        # lint in the outlets
        g.append(fluff(0.52, 3 + s, flatten=0.9).move(*polar(RB + 0.10, a + s * 0.33, 1.56)))
        g.append(fluff(0.34, 8 + s, flatten=0.8).move(*polar(RB + 0.10, a + s * 0.20 + 0.03, 2.42)))
    return g


def pod():
    """The brow at the front that his light sits in."""
    pr = [(9.06, 4.30), (9.10, 5.02), (9.26, 5.30), (9.52, 5.42), (9.72, 5.36), (10.80, 4.22), (10.80, 3.98), (9.4, 4.1)]
    secs = []
    for x, s in ((-2.45, 0.35), (-2.36, 0.62), (-2.1, 0.88), (-1.7, 1.0), (1.7, 1.0), (2.1, 0.88), (2.36, 0.62), (2.45, 0.35)):
        secs.append([(x, 9.5 + (y - 9.5) * lerp(0.86, 1, s), 4.05 + (z - 4.05) * s - x * x * 0.012) for y, z in pr])
    g = [loft(secs, mat="trim", ang=38, wear=0.6)]
    M = FACE
    g.append(join(lathe([(0.52, 0.0), (0.50, 0.07), (0.38, 0.09)], 24, "chrome", caps=NO, ang=40, wear=0.5), lathe([(0.40, 0.05), (0.30, 0.15), (0.16, 0.21), (0, 0.23)], 20, "glass", caps=NO, ang=180, wear=0)).xf(M))
    for x in (-1.32, 1.32):
        g.append(join(lathe([(0.26, 0.0), (0.25, 0.05), (0.19, 0.06), (0.18, 0.02)], 14, "metal", caps=NO, ang=40, wear=0.6), lathe([(0.18, 0.03), (0, 0.06)], 14, "glass", caps=NO, ang=180, wear=0)).xf(M @ T(x, 0, 0)))
    return g


FACE_N = unit((0, 5.36 - 4.22, 10.80 - 9.72))
FACE_AT = np.array((0, (9.72 + 10.80) / 2, (5.36 + 4.22) / 2))
FACE = aim(FACE_N, UP, FACE_AT)


def light_ring():
    return lathe([(0.60, 0.0), (0.60, 0.09), (0.66, 0.13), (0.78, 0.13), (0.84, 0.09), (0.84, 0.0)][::-1], 40, "light_front", caps=NO, ang=50, wear=0).xf(FACE)


def bay(rnd):
    """What is under the lid besides the battery."""
    g = []
    # cradle for the battery
    x, y = BATTERY[:2]
    c = [(-2.95, -1.65), (2.95, -1.65), (2.95, 1.65), (-2.95, 1.65)]
    g.append(sweep([(x + a, y + b, ZF + 0.42) for a, b in c], [(-0.10, -0.42), (0.10, -0.42), (0.10, 0.42), (-0.10, 0.42)], closed=True, mat="metal", ang=30, wear=0.8))
    g += [box(0.5, 0.36, 0.5, 0, mat="brass", at=(x + s * 1.2, y - 1.75, ZF + 0.9), wear=0.5) for s in (-1, 1)]
    # wheel drives: gearboxes on top of the wells, motors, springs
    for s in (-1, 1):
        g += [rod((s * 6.05, -1.45, ZF + 1.15), (s * 6.05, -3.55, ZF + 1.15), 0.62, 16, "metal", b=0.08), rod((s * 6.05, -3.5, ZF + 1.15), (s * 6.05, -3.85, ZF + 1.15), 0.24, 10, "brass"),
              lathe([(0.0, 0.0), (1.30, 0.0), (1.38, 0.10), (1.38, 0.34), (1.26, 0.46), (0.40, 0.50), (0.32, 0.62), (0, 0.62)], 26, "bone", caps=NO, ang=40, wear=0.6).xf(T(s * 6.53, 0.25, ZF + 1.05), R("y", -90 * s)),
              tape_band(s)]
        for a in range(0, 360, 60):
            g.append(place(capscrew(0.09, "metal", 6), (s * 6.03, 0.25 + 1.12 * math.cos(rad(a)), ZF + 1.05 + 1.12 * math.sin(rad(a))), (-s, 0, 0)))
    # roller drive
    g.append(rod((-5.6, 3.9, ZF + 0.62), (-4.2, 3.9, ZF + 0.62), 0.58, 16, "metal", b=0.07))
    g += [lathe([(0.0, 0.0), (0.78, 0.0), (0.84, 0.10), (0.84, 0.26), (0.0, 0.30)], 20, "bone", caps=NO, ang=40).xf(T(-5.75, 3.9, ZF + 0.62), R("y", -90))]
    # the roller's tunnel: ribs and a label
    x0, x1, y0, y1, z = -5.57, 5.57, 0.78, 3.62, 2.67
    for x in np.linspace(-4.8, 4.8, 9):
        g += [slab(x - 0.05, x + 0.05, y0, y1, z, z + 0.10, "plastic", 0.6)]
    g += [slab(1.0, 3.7, 1.35, 2.75, z + 0.10, z + 0.13, "white", 0.1), letters("CAUTION\nMOVING FLUFF", 0.36, "red", 2).xf(T(2.35, 2.05, z + 0.142), R("z", 180))]
    # suction fan
    f = (3.4, -2.6, ZF)
    g += [lathe([(1.75, 0), (1.75, 0.8), (1.55, 1.1), (1.05, 1.22), (1.0, 1.05), (0.0, 0.9)], 32, "plastic", caps=NO, ang=40, wear=0.6).move(*f),
          lathe([(0.55, 0.9), (0.62, 1.2), (0.62, 1.75), (0.40, 1.95), (0, 1.98)], 20, "metal", caps=NO, ang=40, wear=0.5).move(*f), torus(0.60, 0.17, 20, 6, "copper").move(f[0], f[1], ZF + 1.45)]
    for i in range(18):
        a = TAU * i / 18
        g.append(slab(1.12, 1.50, -0.05, 0.05, 0.98, 1.17, "trim", 0.6).xf(T(*f), R("z", math.degrees(a))))
    # circuit board
    M = T(-3.0, -1.7, ZF + 0.35) @ R("z", 4)
    g.append(box(3.4, 4.0, 0.10, 0, mat="plastic_green", wear=0.3).xf(M))
    used = [(-1.1, 1.3, 0.25, 0.25), (-0.6, 1.4, 0.25, 0.25), (1.2, -1.3, 0.25, 0.25), (0.3, 1.7, 0.1, 0.1)]
    for _ in range(90):
        a, b, h = rnd.uniform(0.2, 0.9), rnd.uniform(0.2, 0.8), rnd.uniform(0.08, 0.30)
        p, q = rnd.uniform(-1.6 + a / 2, 1.6 - a / 2), rnd.uniform(-1.9 + b / 2, 1.9 - b / 2)
        if len(used) < 22 and all(abs(p - u) > a / 2 + c + 0.05 or abs(q - w) > b / 2 + d + 0.05 for u, w, c, d in used):
            used.append((p, q, a / 2, b / 2))
            g.append(slab(p - a / 2, p + a / 2, q - b / 2, q + b / 2, 0.05, 0.05 + h, rnd.choice(("trim", "trim", "metal", "brass", "bone")), 0.3).xf(M))
    for q in ((-1.1, 1.3), (-0.6, 1.4), (1.2, -1.3)):
        g.append(lathe([(0.21, 0), (0.21, 0.62), (0.17, 0.66), (0, 0.64)], 12, "trim", caps=NO, ang=40).xf(M @ T(*q, 0.05)))
    g.append(lathe([(0.09, 0), (0.09, 0.08), (0, 0.13)], 6, "light_rear", caps=NO, ang=180, wear=0).xf(M @ T(0.3, 1.7, 0.05)))
    # the bin, never emptied
    g.append(sweep([(a, b, ZF + 0.85) for a, b in ((-2.4, -6.3), (1.4, -6.3), (1.4, -3.9), (-2.4, -3.9))], [(-0.06, -0.85), (0.06, -0.85), (0.06, 0.85), (-0.06, 0.85)], closed=True, mat="bone", ang=30, wear=0.5))
    for i in range(12):
        g.append(fluff(rnd.uniform(0.50, 0.75), 20 + i, rnd.choice(("fabric", "fabric", "trim")), 0.75).move(rnd.uniform(-1.6, 0.6), rnd.uniform(-5.5, -4.7), ZF + rnd.uniform(0.9, 1.75)))
    g.append(lathe([(0, -0.07), (0.62, -0.07), (0.66, -0.03), (0.66, 0.03), (0.62, 0.07), (0, 0.07)], 24, "brass", caps=NO, ang=40).xf(T(-0.2, -4.5, ZF + 2.15), R("x", 38), R("y", 25)))
    g.append(join(rod((0, 0, 0), (0, 0, 1.7), 0.13, 6, "yellow"), lathe([(0.13, 1.7), (0.0, 2.05)], 6, "bone", caps=NO)).xf(T(-1.9, -5.4, ZF + 1.4), R("y", 48), R("x", -30)))
    # wiring
    for p, m, r in (((( -1.2, 4.0, ZF + 0.9), (-1.5, 3.8, ZF + 1.45), (-2.2, 2.4, ZF + 1.5), (-2.6, 0.8, ZF + 1.2), (-2.6, 0.0, ZF + 0.5)), "red", 0.13),
                    (((1.2, 4.0, ZF + 0.9), (1.0, 3.8, ZF + 1.5), (0.4, 2.2, ZF + 1.45), (-0.4, 0.5, ZF + 1.1), (-1.6, -0.4, ZF + 0.5)), "rubber", 0.13),
                    (((3.4, -2.6, ZF + 1.7), (3.2, -2.35, ZF + 2.25), (2.4, -1.5, ZF + 1.6), (0.6, -0.9, ZF + 0.25), (-0.9, -1.3, ZF + 0.35), (-1.5, -1.4, ZF + 0.42)), "yellow", 0.08),
                    (((-6.05, -3.8, ZF + 1.15), (-5.9, -4.6, ZF + 1.1), (-5.0, -4.3, ZF + 0.5), (-4.4, -2.6, ZF + 0.5)), "yellow", 0.08),
                    (((6.05, -3.8, ZF + 1.15), (5.9, -4.7, ZF + 1.1), (4.4, -5.0, ZF + 0.3), (2.2, -4.4, ZF + 0.25), (-0.6, -2.9, ZF + 0.25), (-1.5, -2.4, ZF + 0.5)), "yellow", 0.08),
                    (((-4.2, 3.9, ZF + 0.7), (-3.4, 3.8, ZF + 1.2), (-3.2, 2.2, ZF + 1.5), (-3.5, 0.6, ZF + 1.0), (-3.6, -0.1, ZF + 0.5)), "rubber", 0.08)):
        g.append(tube(catmull(p, 4), r, 6, mat=m, wear=0.05))
    for i in range(6):
        g.append(fluff(rnd.uniform(0.3, 0.5), 40 + i, flatten=0.5).move(rnd.uniform(-5.0, 5.0), rnd.choice((-3.4, 4.4, 6.9)) + rnd.uniform(-0.4, 0.4), ZF + 0.12))
    return g


def scratches(rnd, n):
    """Fine scratches on the shoulder of the shell: from chair legs, mostly."""
    pr = np.array(((9.05, 4.40), (9.92, 4.36), (10.44, 4.24), (10.73, 4.02), (10.82, 3.80)))
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))]
    nr = unit(np.stack([np.interp(np.linspace(0, 1, 5), (0, 0.25, 0.5, 0.75, 1), q) for q in ((0.02, 0.18, 0.5, 0.85, 1.0), (1.0, 0.98, 0.86, 0.5, 0.05))], 1))
    g = []
    for _ in range(n):
        a0, t0, l, dt, w = rnd.uniform(0, TAU), rnd.uniform(0.1, 0.9) * s[-1], rnd.uniform(0.5, 2.4), rnd.uniform(-0.35, 0.35), rnd.uniform(0.010, 0.030)
        v = []
        for u in (0, 0.3, 0.7, 1.0):
            t = np.clip(t0 + dt * (u - 0.5), 0, s[-1])
            r, z = np.interp(t, s, pr[:, 0]), np.interp(t, s, pr[:, 1])
            m = unit(np.array((np.interp(t, s, nr[:, 0]), np.interp(t, s, nr[:, 1]))))
            a = a0 + l * (u - 0.5) / 10.4
            for q in (-1, 1):
                ww = q * w * (0.15 if u in (0, 1.0) else 1.0)
                v.append(polar(r - m[1] * ww + m[0] * 0.008, a, z + m[0] * ww + m[1] * 0.008))
        f = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(3)]
        q = Geo(v, f, rnd.choice(("metal", "metal", "fabric")), 40, -1.0)
        g.append(q if (q.normals()[0] @ np.array((math.cos(a0) * 0.5, math.sin(a0) * 0.5, 0.8))).sum() > 0 else turned(q))
    return g


def tape_band(s):
    """Tape round a drive motor: somebody has been in here before."""
    return hoop(0.635, 0.62, 0.0, 24, "rim", 0.2).xf(T(s * 6.05, -2.55, ZF + 1.15), R("x", 90))


def crumbs(rnd, n, r0, r1, z):
    g = []
    for i in range(n):
        a, r, s = rnd.uniform(0, TAU), rnd.uniform(r0, r1), rnd.uniform(0.06, 0.19)
        q = ball(s, 7, 5, rnd.choice(("bone", "wood", "wood", "bone", "fabric")))
        q.v = q.v * (0.55 + 0.9 * noise3(q.v / s * 1.3 + i, i))[:, None]
        g.append(q.wear(0).move(*polar(r, a, z + s * 0.4)))
    return join(g)


def led_tapes(rnd):
    """Tape that holds the light strip up, more or less."""
    g = []
    for i, th in enumerate((168, 121, 87, 51, 22, -5, -41, -79, -117, -160)):
        a, sl = az(th), rnd.uniform(-0.12, 0.12)
        pts, nr = [], []
        for r, z, m in ((10.835, 3.275, (1.0, 0.1)), (10.99, 3.36, (0.95, -0.3)), (11.01, 3.55, (1, 0)), (10.99, 3.75, (0.92, 0.35)), (10.79, 3.93, (0.92, 0.38)), (10.66, 4.10, (0.75, 0.65))):
            q = a + sl * (z - 3.6)
            pts.append(polar(r, q, z))
            nr.append(polar(m[0], q, m[1]))
        g.append(tape(pts, nr, 0.72, seed=60 + i, spans=True))
    return g


def body():
    rnd = random.Random(35)
    g = shell() + rear(rnd) + pod() + bay(random.Random(36)) + scratches(random.Random(37), 46)
    # castor, contacts, sticker underneath
    g += [lathe([(0.85, 0.02), (0.80, -0.10), (0.55, -0.12)][::-1], 16, "metal", caps=NO, wear=0.4).move(0, 8.6, Z0), ball(0.52, 12, 8, "bone").move(0, 8.6, 0.53)]
    g += [slab(-0.55, 0.55, -0.3, 0.3, 0, 0.05, "brass", 0.5).xf(T(s * 1.9, 8.2, Z0), R("y", 180)) for s in (-1, 1)]
    g += [slab(-1.7, 1.7, -1.0, 1.0, 0, 0.02, "white", 0.0).xf(T(0, -3.4, Z0), R("y", 180)), letters("DO NOT LIFT\nBY THE KNIVES", 0.46, "trim", 2).xf(T(0, -3.25, Z0 - 0.03), R("y", 180))]
    for t in range(0, 360, 40):
        g.append(place(capscrew(0.16, "metal", 6), polar(9.6, rad(t + 11), Z0), (0, 0, -1)))
    g += led_tapes(rnd)
    # control box for the strip, taped to the deck behind the hinge
    M = T(1.9, -8.3, ZD) @ R("z", 12)
    g += [box(1.7, 1.0, 0.42, 0.08, 1, "white", at=(0, 0, 0.21)).xf(M), slab(-0.3, 0.3, -0.12, 0.12, 0, 0.03, "light_rear", 0).xf(M @ T(0.35, 0, 0.42))]
    g.append(tape([(M @ np.array(q + (1.0,)))[:3] for q in ((-0.45, -0.95, 0.02), (-0.45, -0.52, 0.06), (-0.45, -0.50, 0.42), (-0.45, 0.50, 0.42), (-0.45, 0.52, 0.06), (-0.45, 0.95, 0.02))],
                  [(M[:3, :3] @ np.array(q)) for q in ((0, 0, 1), (0, -0.7, 0.7), (0, -0.6, 0.8), (0, 0.6, 0.8), (0, 0.7, 0.7), (0, 0, 1))], 0.7, seed=4, spans=True))
    e, _ = led_path()
    g.append(tube(catmull([e[0] + UP * 0.0, polar(LED_R + 0.12, az(177), 3.78), polar(10.4, az(176), 4.42), polar(9.4, az(172), 4.55), (2.75, -8.1, ZD + 0.2)], 4), 0.07, 5, mat="rubber", caps=False))
    g += [crumbs(rnd, 14, 9.1, 10.2, ZD), fluff(0.42, 91, flatten=0.5).move(*polar(9.5, rad(203), ZD)), fluff(0.30, 92, flatten=0.5).move(*polar(9.4, rad(214), ZD)),
          fluff(0.36, 93, flatten=0.5).move(*polar(9.7, rad(352), ZD))]
    return g


# --------------------------------------------------------------------------
# bumper
# --------------------------------------------------------------------------
def bumper():
    rnd = random.Random(12)
    n, st, arc = 64, rad(4), rad(172)
    L = lambda pr, mat, a0=st, da=arc, m=n, ang=35, wear=0.6: lathe(pr, m, mat, caps=NO, ang=ang, arc=da, start=a0, wear=wear)
    pr = [(10.58, 0.80), (10.80, 0.78), (10.97, 0.86), (RP, 1.00), (RP, 2.98), (10.96, 3.08), (10.80, 3.10), (10.62, 3.10)]
    g = [L(pr, "plastic"), L([(RP, 1.02), (11.13, 1.06), (11.16, 1.14), (11.16, 1.42), (11.13, 1.50), (RP, 1.54)], "rubber"),
         L([(RP, 2.30), (11.045, 2.32), (11.045, 2.86), (RP, 2.88)], "glass", rad(36), rad(108), 40, 40, 0.0)]
    for a, s in ((st, 1), (st + arc, -1)):
        c = [polar(r, a, z) for r, z in pr]
        q = Geo(c, [tuple(range(len(c)))], "plastic", 30, 0.5)
        if q.normals()[0][0] @ np.array((math.sin(a), -math.cos(a), 0)) * s < 0:
            q = turned(q)
        g.append(q)
    B = lambda q, th, r=RP: bend(q, r, 0, 0, az(th))
    # where he has met the skirting board: other people's paint
    for th, z, m, w, c in ((47, 1.95, "white", 2.6, 11), (-54, 1.85, "white", 3.2, 13), (-18, 2.08, "bone", 1.6, 7), (-77, 2.5, "white", 1.5, 7), (8, 1.72, "white", 1.2, 6)):
        for i in range(c):
            x, y, l, h = rnd.uniform(-w / 2, w / 2), z + rnd.uniform(-0.26, 0.26), rnd.uniform(0.25, 1.1), rnd.uniform(0.02, 0.07)
            t = rnd.uniform(-0.08, 0.08)
            g.append(B(Geo([(x - l / 2, y - t * l, 0.012), (x + l * 0.1, y - h, 0.012), (x + l / 2, y + t * l, 0.012), (x - l * 0.05, y + h, 0.012)], [(0, 1, 2, 3)], m, 40, -1.0), th))
    # breakfast, some time ago
    s = splat(rnd)
    for x, y, t in ((-0.72, 0.12, 20), (0.22, -0.10, 60), (0.80, 0.16, 110), (-0.40, -1.12, 0)):
        s = join(s, torus(0.23, 0.10, 14, 7, "wood").xf(T(x, y, 0.17 if y > -1 else 0.10), R("x", 14), R("z", t)))
    g.append(B(s.move(0, 2.52, 0), 48))
    # his name, from the label maker
    lab = join(course(-1.5, 1.5, -0.32, 0.32, 0, 0.02, "white", 10, 0.2), letters("DUSTIN", 0.66, "trim", 2).move(0, 0.0, 0.026))
    g.append(B(lab.xf(T(0, 2.60, 0.03), R("z", -2.5)), 9.5))
    # hair caught on the end of the strip
    g.append(hair((polar(11.0, az(83), 1.1), polar(11.0, az(83), 2.2)), 0.16, rnd, 3, wire=0.022, loose=4))
    return g


# --------------------------------------------------------------------------
# light strips
# --------------------------------------------------------------------------
def led_path():
    """Points and outward normals of the strip round the body, from behind his right round the front to behind his left."""
    pts, nr = [], []
    for th in np.r_[np.arange(173, -8, -3.4), np.arange(-9, -36, -1.5), np.arange(-36.5, -174, -3.4)]:
        a = az(th)
        z, r, tip = LED_Z + 0.05 * math.sin(5 * a) + 0.035 * math.sin(11 * a + 1), LED_R, 0.0
        if -34 < th < -10:  # come unstuck
            q = math.sin(PI * (th + 34) / 24) ** 1.25
            z, r, tip = z - 1.22 * q, r + 0.66 * q, 62 * q
        pts.append(polar(r, a, z))
        nr.append(polar(math.cos(rad(tip)), a, -math.sin(rad(tip))))
    return np.array(pts), np.array(nr)


class Strip:
    """Light strip: a coated tape with a chip every so often, and the mapping that runs along it."""

    def __init__(self, pts, nr, w, u0=0.0, u1=1.0):
        self.p, self.w = np.asarray(pts, float), w
        d = np.linalg.norm(np.diff(self.p, axis=0), axis=1)
        self.s = np.r_[0, np.cumsum(d)]
        self.u0, self.u1 = u0, u1
        t = np.gradient(self.p, axis=0)
        self.t = unit(t)
        n = np.asarray(nr, float)
        self.n = unit(n - (n * self.t).sum(1)[:, None] * self.t)
        self.b = np.cross(self.n, self.t)  # across the strip

    def at(self, s):
        f = lambda a: np.array([np.interp(s, self.s, a[:, i]) for i in range(3)])
        return f(self.p), unit(f(self.t)), unit(f(self.n)), unit(f(self.b))

    def geo(self, pitch, chip, dim=0.35, back=()):
        m, w, h = len(self.p), self.w, 0.045
        v = np.vstack([self.p + self.b * (sx * w / 2) + self.n * z for sx, z in ((-1, 0.0), (-1, h), (1, h), (1, 0.0))])
        f = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(3) for i in range(m - 1)]
        g = Geo(v, f, "led_strip", 40, dim)
        c = np.array([g.v[list(q)].mean(0) for q in g.f[m - 1:2 * m - 2]])
        if (g.normals()[0][m - 1:2 * m - 2] * self.n[:-1]).sum() < 0:
            g = turned(g)
        out = [g]
        if len(back):
            i0, i1 = back
            q = Geo(np.vstack([self.p[i0:i1] - self.b[i0:i1] * w / 2 - self.n[i0:i1] * 0.01, self.p[i0:i1] + self.b[i0:i1] * w / 2 - self.n[i0:i1] * 0.01]),
                    [(i, i + 1, i1 - i0 + i + 1, i1 - i0 + i) for i in range(i1 - i0 - 1)], "white", 40, 0)
            if (q.normals()[0] * self.n[i0:i1 - 1]).sum() > 0:
                q = turned(q)
            out.append(q)
        n = int(self.s[-1] / pitch)
        for i in range(n):
            p, t, nn, b = self.at((i + 0.5) * self.s[-1] / n)
            M = np.eye(4)
            M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = np.cross(b, nn), b, nn, p + nn * h
            q = chip / 2
            out.append(slab(-q, q, -q, q, 0, chip * 0.32, "led_strip", 1.0).xf(M))
        return join(out)

    def uv(self, v):
        """(n, 2) u along the strip, v across; and the distance."""
        a, d = self.p[:-1], np.diff(self.p, axis=0)
        l2 = (d * d).sum(1)
        w = v[:, None, :] - a[None]
        t = np.clip((w * d).sum(2) / l2, 0, 1)
        q = np.linalg.norm(w - t[..., None] * d, axis=2)
        i = q.argmin(1)
        r = np.arange(len(v))
        s = self.s[i] + t[r, i] * np.sqrt(l2[i])
        side = ((v - (a[i] + d[i] * t[r, i][:, None])) * self.b[i]).sum(1)
        return np.stack([self.u0 + (self.u1 - self.u0) * s / self.s[-1], np.clip(0.5 + side / self.w, 0, 1)], 1), q[r, i]


def strips_uv(strips):
    def f(v):
        both = [s.uv(v) for s in strips]
        i = np.argmin([q[1] for q in both], axis=0)
        return np.stack([q[0] for q in both])[i, np.arange(len(v))]

    return f


# --------------------------------------------------------------------------
# lid, speaker
# --------------------------------------------------------------------------
def lid():
    rnd = random.Random(77)
    o = [(dee(RL, HY), ZD - 0.28), (dee(RL, HY), ZD + 0.02), (dee(RL - 0.07, HY + 0.07), ZD + 0.09), (dee(RL - 0.75, HY + 0.65), ZL - 0.02), (dee(RL - 0.90, HY + 0.78), ZL)]
    q = o[-1][0]
    g = [skin(o + [(q * s + (0, 0.45 * (1 - s)), ZL) for s in (0.76, 0.48, 0.18)], "trim", 35, 0.5)]
    m = len(q)
    c = q * 0.18 + (0, 0.45 * 0.82)
    g.append(Geo([(x, y, ZL) for x, y in c], [tuple(range(m))], "trim", 40, 0))
    # underside with ribs
    b = dee(RL - 0.30, HY + 0.25)
    z = ZD - 0.28
    g.append(turned(skin([(o[0][0], z), (b, z), (b, z + 0.24)], "trim", 40, 0.4)))
    g.append(Geo([(x, y, z + 0.24) for x, y in b], [tuple(range(m))[::-1]], "plastic", 40, 0))
    for x in (-5.4, -2.7, 0.0, 2.7, 5.4):
        y1 = math.sqrt((RL - 0.35) ** 2 - x * x)
        g.append(slab(-0.07, 0.07, HY + 0.3, y1, 0, 0.22, "plastic", 0.4).xf(T(x, 0, z + 0.24), R("y", 180)))
    for y in (-4.0, -1.0, 2.0, 5.0):
        x1 = math.sqrt((RL - 0.35) ** 2 - y * y)
        g.append(slab(-x1, x1, -0.07, 0.07, 0, 0.20, "plastic", 0.4).xf(T(0, y, z + 0.24), R("y", 180)))
    g += [slab(-1.6, 1.6, -0.8, 0.8, 0, 0.23, "yellow", 0.2).xf(T(-1.35, 6.3, z + 0.24), R("y", 180)), letters("NO USER\nSERVICEABLE PARTS", 0.34, "trim", 2).xf(T(-1.35, 6.42, z - 0.005), R("y", 180))]
    # hinge
    for x in (-3.6, 0.0, 3.6):
        g.append(rod((x - 0.9, HY - 0.05, HZ), (x + 0.9, HY - 0.05, HZ), 0.20, 10, "metal"))
    # buttons nobody presses
    for x, s in ((-1.15, "SPOT"), (1.15, "HOME")):
        g += [lathe([(0.52, 0), (0.50, 0.06), (0.40, 0.08), (0, 0.06)], 18, "plastic", caps=NO, ang=40, wear=0.8).move(x, 6.75, ZL), letters(s, 0.34, "white", 2).xf(T(x, 7.42, ZL + 0.012), R("z", 180))]
    g.append(letters("FLOOR FRIEND 2", 0.74, "white", 2).move(-2.2, -4.7, ZL + 0.012))
    # somebody has used him as a table
    r = 1.62
    ringm = lathe([(r + 0.13, 0.012), (r, 0.014)], 40, "wood", caps=NO, ang=60, wear=-1.0, arc=rad(318), start=rad(40)).move(4.2, 5.0, ZL)
    g.append(ringm)
    for i in range(16):
        x, y, a, l = rnd.uniform(-6.5, 6.5), rnd.uniform(-5.0, 6.4), rnd.uniform(0, 180), rnd.uniform(0.5, 1.9)
        if x * x + y * y < 52:
            g.append(Geo([(-l / 2, 0, 0.012), (0, -0.022, 0.012), (l / 2, 0.02, 0.012), (0, 0.022, 0.012)], [(0, 1, 2, 3)], "metal", 40, -1.0).xf(T(x, y, ZL), R("z", a)))
    g += [crumbs(rnd, 8, 5.4, 7.2, ZL)]
    return g


SPK = T(*SPK_AT) @ R("z", SPK_YAW)
FRONT = D / 2 - 0.24  # baffle


def spk_circle(x, r, y, n=36, start=-90.0, span=344.0):
    """Circle on the baffle, seen from the front: starts below, runs clockwise for somebody in front of it."""
    t = np.radians(start + 8 + np.linspace(0, span, n))
    return np.stack([x + r * np.cos(t), np.full(n, y), CONE_Z + r * np.sin(t)], 1)


def speaker():
    rnd = random.Random(150)

    def sec(y, ins):
        return [(x, y, z + H / 2) for x, z in inset2(rrect(W, H, 0.22, 3), ins)]

    cab = loft([sec(-D / 2, 0.16), sec(-D / 2 + 0.05, 0.05), sec(-D / 2 + 0.18, 0.0), sec(D / 2 - 0.20, 0.0), sec(D / 2 - 0.05, 0.04), sec(D / 2, 0.12), sec(D / 2 - 0.02, 0.17), sec(FRONT, 0.19)], mat="plastic", ang=38, wear=0.7)
    fw = aim((0, 1, 0), UP)
    for s in (-1, 1):
        cab = boolean(cab, cyl(CONE_R + 0.03, 1.7, 40, mat="trim", wear=0).xf(T(s * CONE_X, FRONT - 0.05, CONE_Z), R("x", 90)))
    hz = 2.41
    cab = boolean(cab, loft([[(x, y, hz + z) for x, z in rrect(2.24, 1.06, 0.15, 3)] for y in (FRONT + 0.4, FRONT - 1.1)][::-1], mat="trim", wear=0))
    # the corner that hit something: chipboard edges, nothing behind them
    rock = ball(1.30, 11, 8, "wood")
    rock.v = rock.v * (0.70 + 0.60 * noise3(rock.v * 1.5 + 3, 5))[:, None]
    rock.a, rock.w = [14.0] * len(rock.f), [0.4] * len(rock.f)
    cab = boolean(cab, rock.move(-W / 2 + 0.10, D / 2 - 0.22, H - 0.10))
    cab = boolean(cab, box(0.98, 3.1, H - 0.52, 0, mat="trim", at=(-W / 2 + 0.24 + 0.49, FRONT - 0.24 - 1.55, H / 2), wear=0))
    g = [cab]
    g += [fluff(0.40, 81, flatten=0.8).move(-W / 2 + 0.62, 1.05, H - 0.95), fluff(0.52, 82, flatten=0.8).move(-W / 2 + 0.75, 0.55, H - 1.35), fluff(0.26, 83, flatten=0.7).move(-W / 2 + 0.30, 1.45, H - 1.12)]
    for m, p in (("red", ((-5.9, 0.9, 2.3), (-6.05, 1.5, 2.62), (-6.3, 2.05, 2.55), (-6.42, 2.35, 2.05), (-6.36, 2.42, 1.62))), ("rubber", ((-5.8, 0.9, 2.2), (-5.9, 1.5, 2.75), (-6.0, 2.1, 2.8), (-5.95, 2.42, 2.45), (-6.05, 2.55, 2.12)))):
        g += [tube(catmull(p, 4), 0.055, 5, mat=m, caps=False), tube([p[-1], np.array(p[-1]) + (0.01, 0.02, -0.17)], 0.022, 4, mat="copper")]
    # cracks running away from it
    g.append(crack([(5.42, H - 0.75), (5.24, H - 1.10), (5.36, H - 1.38), (5.22, H - 1.72), (5.30, H - 2.05)], 0.032).xf(T(0, FRONT + 0.012, 0), aim((0, 1, 0), UP)))
    M = T(-W / 2 - 0.010, 0, 0) @ aim((-1, 0, 0), UP)
    g += [crack([(-0.95, H - 0.95), (-0.55, H - 1.12), (-0.62, H - 1.45), (-0.15, H - 1.72), (-0.22, H - 2.05)], 0.035).xf(M)]
    # frames, grilles
    for s in (-1, 1):
        M = T(s * CONE_X, FRONT, CONE_Z) @ fw
        g.append(lathe([(CONE_R - 0.02, -0.6), (CONE_R - 0.02, 0.05), (CONE_R + 0.015, 0.09), (CONE_R + 0.18, 0.09), (CONE_R + 0.205, 0.06), (CONE_R + 0.205, 0.0)][::-1], 40, "metal", caps=NO, ang=40, wear=0.7).xf(M))
        g.append(grille(s, rnd).xf(M))
    g += [horn().xf(T(0, FRONT, hz), fw), volume().xf(T(-0.35, FRONT, 0.98), fw)]
    M2 = T(-3.2, -D / 2, 1.75) @ aim((0, -1, 0), UP)
    g += [letters("9000 W", 1.15, "yellow", 3).xf(M2 @ T(0, 0.25, 0.012)), letters("(4 W RMS)", 0.42, "white", 2).xf(M2 @ T(0, -0.60, 0.012))]
    # back: sockets, port
    M3 = T(3.1, -D / 2, 1.6) @ aim((0, -1, 0), UP)
    g += [plate(rrect(3.4, 1.9, 0.12, 1), 0.05, 0.02, mat="metal", wear=0.6).xf(M3)]
    for i, (x, y, m) in enumerate(((-1.2, 0.45, "red"), (-0.6, 0.45, "yellow"), (0.1, 0.45, "trim"), (0.8, 0.45, "trim"), (-1.0, -0.4, "trim"))):
        g.append(lathe([(0.19, 0.05), (0.18, 0.12), (0.11, 0.12), (0.10, 0.03), (0, 0.03)], 12, m, caps=NO, ang=40, wear=0.4).xf(M3 @ T(x, y, 0)))
    g += [slab(0.0, 1.35, -0.72, -0.10, 0.05, 0.09, "white", 0.2).xf(M3), tube(catmull([(M3 @ np.array(q + (1.0,)))[:3] for q in ((0.8, 0.45, 0.1), (0.85, 0.4, 0.8), (1.6, -0.6, 0.9), (2.3, -1.45, 0.4), (2.9, -1.56, 1.6))], 4), 0.07, 5, mat="rubber", caps=False)]
    g.append(lathe([(0.0, -0.5), (0.52, -0.5), (0.52, 0.0), (0.62, 0.05), (0.70, 0.0)][::-1], 24, "trim", caps=NO, ang=50, wear=0.4).xf(T(0.0, -D / 2, 2.35) @ aim((0, -1, 0), UP)))
    # corner irons, all but one
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (0, 1):
                if (x, y, z) == (-1, 1, 1):
                    continue
                g.append(corner_iron().xf(T(x * W / 2, y * D / 2, z * H) @ S(x, y, 1 if z else -1)))
    # handle on top, folded over
    hp = [(-1.9, -1.35, H - 0.02), (-1.9, -1.35, H + 0.28), (-1.5, -1.40, H + 0.62), (0.7, -1.40, H + 0.62), (1.1, -1.35, H + 0.28), (1.1, -1.35, H - 0.02)]
    g.append(tube(fillet(hp, 0.25, 3), 0.16, 9, mat="rubber", caps=False))
    g += [lathe([(0.34, 0), (0.32, 0.12), (0.17, 0.14)], 14, "metal", caps=NO, ang=40, wear=0.6).move(q, -1.35, H) for q in (-1.9, 1.1)]
    g += [lathe([(0.22, 0), (0.20, 0.06), (0, 0.09)], 12, "light_rear", caps=NO, ang=60, wear=0).move(4.4, 1.2, H)]
    return join(join(g), strapping(rnd)).xf(SPK)


def corner_iron():
    """Pressed corner on the box, for the corner at +x +y +z."""
    a, t = 0.78, 0.035
    v = []
    o = 0.17
    p = [(-a, t, -o), (-o, t, -a), (-o, t, -o)]
    faces = [Geo([(-a, t, -0.42), (-0.42, t, -a), (-0.12, t, -a), (-0.12, t, -0.12), (-a, t, -0.12)], [(4, 3, 2, 1, 0)], "metal", 40, 0.8)]
    g = faces[0]
    if g.normals()[0][0][1] < 0:
        g = turned(g)
    side = Geo([(t, y, z) for _, y, z in ((0, -a, -0.42), (0, -0.42, -a), (0, -0.12, -a), (0, -0.12, -0.12), (0, -a, -0.12))], [(0, 1, 2, 3, 4)], "metal", 40, 0.8)
    side = side if side.normals()[0][0][0] > 0 else turned(side)
    top = Geo([(x, y, t) for x, y in ((-a, -0.42), (-0.42, -a), (-0.12, -a), (-0.12, -0.12), (-a, -0.12))], [(0, 1, 2, 3, 4)], "metal", 40, 0.8)
    top = top if top.normals()[0][0][2] > 0 else turned(top)
    rim = [Geo([(-0.12, t, -a), (t, -0.12, -a), (t, -0.12, -0.12), (-0.12, t, -0.12)], [(0, 1, 2, 3)], "metal", 60, 0.8),
           Geo([(-a, t, -0.12), (-0.12, t, -0.12), (-0.12, -0.12, t), (-a, -0.12, t)], [(0, 1, 2, 3)], "metal", 60, 0.8),
           Geo([(t, -a, -0.12), (t, -0.12, -0.12), (-0.12, -0.12, t), (-0.12, -a, t)], [(0, 1, 2, 3)], "metal", 60, 0.8),
           Geo([(-0.12, t, -0.12), (t, -0.12, -0.12), (-0.12, -0.12, t)], [(0, 1, 2)], "metal", 60, 0.8)]
    rim = [q if q.normals()[0][0].sum() > 0 else turned(q) for q in rim]
    return join(g, side, top, rim)


def grille(s, rnd):
    """Wire guard over a woofer, in its own frame (out = +z). The one on his right has been sat on."""
    r0 = CONE_R
    g = [torus(r, 0.030, n, 4, "metal").move(0, 0, z) for r, z, n in ((r0 + 0.005, 0.13, 40), (0.93, 0.47, 32), (0.62, 0.58, 24), (0.30, 0.63, 14))]
    prof = [(r0 + 0.005, 0.10), (1.18, 0.25), (1.08, 0.37), (0.93, 0.48), (0.62, 0.59), (0.30, 0.645), (0.0, 0.655)]
    for i in range(4):
        a = PI * i / 4 + PI / 8
        path = [(r * math.cos(a), r * math.sin(a), z) for r, z in prof] + [(-r * math.cos(a), -r * math.sin(a), z) for r, z in prof[-2::-1]]
        g.append(tube(path, 0.034, 4, mat="metal", caps=False, wear=0.4, up=(0, 0, 1)))
    g = join(g)
    if s > 0:
        def bent(v):
            v = v.copy()
            d = v[:, 0] * 0.8 + v[:, 1] * 0.6
            q = smoothstep(0.05, 1.35, d)
            v[:, 2] += q * 0.52 - 0.16 * smoothstep(0.0, 1.0, -d) * (v[:, 2] > 0.4)
            v[:, 0] += q * 0.20
            v[:, 1] += 0.08 * np.sin(v[:, 0] * 3) * q
            return v
        g = g.warp(bent)
    return g


def strapping(rnd):
    """Gaffer tape over both ends and a ratchet strap over the middle, in the speaker's frame."""
    g = []
    for s in (-1, 1):
        x1 = s * W / 2
        for y, t, w, c in ((-1.15, 6, 1.10, 1), (0.25, -8, 1.10, 2), (1.30, 7, 0.90, 3)):
            if s < 0 and y > 1:
                continue
            dy = math.tan(rad(t))
            q = [(x1 - s * 2.4, y - dy * 2.4, H + 0.01), (x1 - s * 0.55, y - dy * 0.55, H + 0.012), (x1 - s * 0.16, y - dy * 0.1, H - 0.14), (x1 + s * 0.015, y, H - 0.55), (x1 + s * 0.02, y + dy * 1.5, 0.62), (x1 + s * 0.12, y + dy * 2.6, 0.10), (x1 + s * 0.40, y + dy * 3.0, 0.012)]
            nr = [(0, 0, 1), (0, 0, 1), (s * 0.7, 0, 0.7), (s, 0, 0), (s, 0, 0), (s * 0.75, 0, 0.66), (0, 0, 1)]
            g.append(tape(q, nr, w, seed=c + 5 * (s > 0), spans=s < 0))
    # strap
    x, f = 1.95, 4.45
    top = [(x, -5.2, 0.16), (x, -D / 2 - 0.02, H - 0.42), (x, -D / 2 + 0.30, H + 0.03), (x, D / 2 - 0.30, H + 0.03), (x, D / 2 + 0.02, H - 0.42), (x, f, 0.16)]
    nr = [unit((0, -0.7, 0.7)), unit((0, -0.85, 0.5)), (0, -0.3, 1), (0, 0.3, 1), unit((0, 0.85, 0.5)), unit((0, 0.7, 0.7))]
    pr = [(-0.33, 0.0), (0.33, 0.0), (0.33, 0.045), (-0.33, 0.045)]
    g.append(moulding(top, nr, pr, mat="red", ang=50, wear=0, caps=False))
    for a, b in ((0, 1), (4, 5)):
        q = Geo([np.array(top[a]) - (0.33, 0, 0), np.array(top[a]) + (0.33, 0, 0), np.array(top[b]) + (0.33, 0, 0), np.array(top[b]) - (0.33, 0, 0)], [(0, 1, 2, 3)], "red", 40, 0)
        g.append(q if q.normals()[0][0] @ np.asarray(nr[a]) < 0 else turned(q))
    for y, s in ((-5.2, -1), (f, 1)):
        g.append(tube([(x - 0.42, y, 0.17), (x + 0.42, y, 0.17), (x + 0.30, y + s * 0.42, 0.10), (x - 0.30, y + s * 0.42, 0.10)], 0.055, 5, closed=True, mat="metal", ang=60))
        g.append(plate(rrect(1.1, 0.75, 0.1, 1), 0.07, 0.02, mat="metal", wear=0.8).move(x, y + s * 0.55, 0))
        g += [bolt(0.11, 0.07).move(x + q, y + s * 0.70, 0.07) for q in (-0.32, 0.32)]
    # ratchet, half-way down the front run
    a, b = np.array(top[4]), np.array(top[5])
    M = aim(unit(np.cross(b - a, (1, 0, 0))), (a - b), a + (b - a) * 0.42)
    if M[2, 2] < 0:
        M = aim(-unit(np.cross(b - a, (1, 0, 0))), (a - b), a + (b - a) * 0.42)
    for s in (-1, 1):
        g.append(slab(s * 0.42 - 0.035, s * 0.42 + 0.035, -0.75, 0.75, 0.0, 0.34, "metal", 0.8).xf(M))
        g.append(lathe([(0.26, 0), (0.25, 0.06), (0, 0.06)], 12, "metal", caps=NO, ang=30).xf(M, T(s * 0.455, -0.15, 0.22), R("y", 90 * s)))
        g.append(slab(s * 0.36 - 0.03, s * 0.36 + 0.03, -1.05, 0.1, 0.30, 0.52, "chrome", 0.6).xf(M, R("x", 9)))
    g += [rod((M @ np.array((-0.42, -0.15, 0.22, 1)))[:3], (M @ np.array((0.42, -0.15, 0.22, 1)))[:3], 0.15, 10, "metal"), slab(-0.42, 0.42, -1.28, -1.02, 0.16, 0.42, "trim", 0.5).xf(M)]
    # its tail falls on the lid
    n0 = M[:3, 2]
    t0 = (M @ np.array((0, -0.50, 0.20, 1)))[:3]
    p = [t0, (M @ np.array((0, -1.40, 0.46, 1)))[:3], (1.95, 4.95, 0.80), (1.93, 5.42, 0.28), (1.72, 5.85, 0.11), (1.10, 6.12, 0.12), (0.45, 5.86, 0.09), (-0.05, 5.35, 0.05), (-0.70, 4.95, 0.05)]
    path = catmull(p, 4)
    nn = [unit(lerp(n0, np.array((0.0, 0.0, 1.0)), smoothstep(0.6, 3.2, i / 4))) for i in range(len(path))]
    g.append(sweep(path, [(-0.31, -0.02), (0.31, -0.02), (0.31, 0.02), (-0.31, 0.02)], mat="red", ang=60, wear=0, normals=nn))
    return join(g)


def cone():
    """Woofer cone about its middle, facing +y. Moves like a piston, so its outside runs back into the box."""
    r = CONE_R - 0.04
    pr = [(r, -0.62), (r, -0.20), (r - 0.03, -0.10), (r - 0.09, -0.045), (r - 0.15, -0.05), (r - 0.20, -0.11), (r - 0.21, -0.18)]
    g = [lathe(pr, 40, "rubber", caps=NO, ang=60, wear=0.1)]
    q = np.linspace(0, 1, 9)
    w = [(lerp(r - 0.20, 0.42, t), lerp(-0.17, -0.50, t ** 0.85) + (0.016 if i % 2 else -0.010) * (0 < i < 8)) for i, t in enumerate(q)]
    g.append(lathe(w, 40, "yellow", caps=NO, ang=70, wear=0.2))
    g.append(lathe([(0.45, -0.50), (0.44, -0.42), (0.37, -0.31), (0.21, -0.225), (0, -0.19)], 26, "trim", caps=NO, ang=60, wear=0.2))
    return orient_out(join(g)).xf(aim((0, 1, 0), UP))


def orient_out(g):
    """Faces of a bowl: those that look away from the listener are turned round, the skirt looks outwards."""
    n, _ = g.normals()
    f = []
    for q, m in zip(g.f, n):
        c = g.v[list(q)].mean(0)
        flip = m[2] < 0 if abs(m[2]) > 0.05 else (m[0] * c[0] + m[1] * c[1]) < 0
        f.append(q[::-1] if flip else q)
    g.f = f
    return g


def crack(pts, w=0.05):
    """Jagged dark line in the plane z = 0, thinner towards its end."""
    g = []
    n = len(pts) - 1
    for i in range(n):
        p, q = np.array(pts[i], float), np.array(pts[i + 1], float)
        d = unit(q - p)
        e = np.array((-d[1], d[0]))
        a, b = w * (1 - i / n), w * (1 - (i + 1) / n)
        v = [p - e * a, q - e * b, q + e * b, p + e * a]
        g.append(Geo([(x, y, 0.0) for x, y in v], [(0, 1, 2, 3)], "rubber", 40, -1.0))
    return join(g)


def horn():
    """Tweeter horn: chromed plastic, frame (x right, y up, z out), mouth at z = 0."""
    n = 8
    secs = []
    for i in range(n):
        s = i / (n - 1)
        secs.append([(x, y, 0.06 - 0.95 * s) for x, y in rrect(0.30 + 1.90 * (1 - s) ** 2.5, 0.30 + 0.72 * (1 - s) ** 1.7, 0.13, 3)])
    m = len(secs[0])
    v = [p for s in secs for p in s]
    f = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)]
    g = Geo(v, f, "chrome", 70, 0.1)
    if g.normals()[0][0] @ -g.v[0] < 0:
        g = turned(g)
    end = Geo(secs[-1], [tuple(range(m))], "rubber", 40, 0)
    end = end if end.normals()[0][0][2] > 0 else turned(end)
    rim = plate(rrect(2.56, 1.32, 0.16, 2), 0.09, 0.03, holes=[rrect(2.20, 1.02, 0.13, 3)], mat="metal", wear=0.7)
    return join(g, end, rim, [capscrew(0.075, "trim", 6).move(a, b, 0.09) for a in (-1.19, 1.19) for b in (-0.57, 0.57)])


def volume():
    """Control panel (x right, y up, z out): the knob has been turned past the end of its scale."""
    c = np.array((-0.62, -0.04))
    g = [plate(rrect(3.3, 1.40, 0.10, 1), 0.03, 0.0, mat="trim", wear=0.3)]
    at = lambda r, t: c + r * np.array((math.cos(rad(t)), math.sin(rad(t))))
    for i in range(11):
        t = 205 - 18 * i
        g.append(quad(-0.024, 0.024, 0.0, 0.19 if i % 5 else 0.24, 0, "red" if i > 7 else "white", -1.0).xf(T(*at(0.60, t), 0.036), R("z", t - 90)))
    for t, s in ((205, "0"), (25, "10")):
        g.append(letters(s, 0.30, "white", 2).move(*at(1.02 if s == "0" else 1.00, t), 0.036))
    # the rest of the scale has been added by hand
    lab = join(slab(-0.31, 0.31, -0.19, 0.19, 0, 0.02, "paper", 0.1), letters("13", 0.34, "trim", 2).move(0, 0, 0.026))
    g.append(lab.xf(T(*at(1.08, -27), 0.036), R("z", -11)))
    g.append(quad(-0.02, 0.02, 0.0, 0.17, 0, "paper", -1.0).xf(T(*at(0.60, -2), 0.036), R("z", -94)))
    kn = lathe([(0.52, 0.03), (0.51, 0.13), (0.43, 0.17), (0.40, 0.48), (0.35, 0.53), (0, 0.53)], 26, "metal", caps=NO, ang=35, wear=0.8)
    grip = [slab(-0.03, 0.03, -0.015, 0.03, 0.18, 0.47, "metal", 0.6).xf(R("z", a), T(0, 0.405, 0)) for a in range(0, 360, 30)]
    g.append(join(kn, grip, slab(-0.045, 0.045, 0.06, 0.385, 0.53, 0.56, "red", 0)).xf(T(*c, 0), R("z", -27 - 90)))
    g += [letters("VOLUME", 0.235, "white", 2).move(1.06, 0.45, 0.036), letters("MORE BASS", 0.155, "white", 2).move(1.12, -0.50, 0.036)]
    g += [plate(rrect(0.42, 0.24, 0.04, 1), 0.09, 0.03, mat="red", wear=0.5).move(1.06, -0.20, 0.03), lathe([(0.055, 0), (0.05, 0.03), (0, 0.045)], 8, "light_rear", caps=NO, ang=180, wear=0).move(1.42, -0.20, 0.03)]
    return join(g)


def tape_on_wall(side, z0, zc, y, t, x_out, hh, wall, w, seed, lift, slope=0.0):
    """Strip over a handle and down to the wall on both sides. y: where it crosses the handle, t: its slant, zc: height of the handle there,
    slope: how much the handle rises along y.

    wall: ((height, how far it stands out), ...) from the top down. The folds run along the handle, so every facet stays flat."""
    rnd = random.Random(seed)
    tn = math.tan(rad(t))
    up, dn = zc + hh, zc - hh
    hs, os_ = zip(*wall)
    out = lambda z: float(np.interp(-z, [-h for h in hs], os_))
    st = [(hs[0], None), (z0 + up + 0.50, None), (up + 0.05, 0.62, (0.6, 0.8)), (up - 0.09, 1.0, (0.92, 0.4)), (dn + 0.09, 1.0, (0.92, -0.4)), (dn - 0.05, 0.62, (0.6, -0.8))]
    touch = z0 + dn - 0.42
    end = 1.66 if touch > 2.0 else 0.0
    if touch > hs[-1] + 0.1:
        st.append((touch, None))
    st += [(h, None) for h in hs[1:] if end <= h < touch - 0.05]
    if end:
        st.append((end, None))
    w = w / math.cos(rad(t))

    def at(s, u):
        z = s[0] - z0 if s[1] is None else s[0]
        yy = y - tn * (z - zc) + u
        if s[1] is not None:
            z += (yy - y) * slope
        on = -side * yy * yy / (2 * RB) + side * (out(min(z + z0, hs[0])) + lift)
        return np.array((on if s[1] is None else lerp(on, x_out, s[1]), yy, z))

    def normal(s):
        if s[1] is not None:
            m = s[2]
        else:
            e = 0.04
            m = unit((1.0, (out(s[0] - e) - out(s[0] + e)) / (2 * e)))
        return np.array((side * m[0], 0.0, m[1]))

    us = (-w / 2, 0.0, w / 2)
    n = len(st)
    lo = [at(s, u) for s in st for u in us]
    hi = [at(s, u) + normal(s) * 0.035 for s in st for u in us]
    v, f = lo + hi, []
    o = len(lo)
    for i in range(n - 1):
        for j in range(2):
            a, b, c, d = i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3
            f += [(o + a, o + b, o + c), (o + a, o + c, o + d), (c, b, a), (d, c, a)]
        for j, q in ((0, 1), (2, -1)):
            f.append((i * 3 + j, o + i * 3 + j, o + i * 3 + j + 3, i * 3 + j + 3)[::q])
    for e, q in ((0, 1), (n - 1, n - 2)):  # torn ends
        d = unit(at(st[e], 0) - at(st[q], 0))
        m = 6
        xs = np.linspace(-w / 2, w / 2, m)
        i0 = len(v)
        nn = normal(st[e])
        v += [at(st[e], u) + nn * 0.035 for u in xs] + [at(st[e], u) + d * rnd.uniform(0.03, 0.22) + nn * 0.03 for u in xs]
        for j in range(m - 1):
            c = (i0 + j, i0 + j + 1, i0 + m + j + 1, i0 + m + j)
            f.append(c[::-1] if e == 0 else c)
    g = Geo(v, f, "rim", 60, 0.15)
    return g if g.normals()[0][20] @ normal(st[2]) > 0 else turned(g)  # face 20: on top, half-way over the handle's edge


def wall_of(i):
    """How far the wall stands out from the knife's origin, by height, from the top down."""
    th, off = KNIVES[i][3], KNIVES[i][6]
    w = ((3.04, 0.0), (1.60, 0.0), (1.52, 0.14), (1.05, 0.14), (0.96, 0.02), (0.80, -0.22)) if abs(th) < 86 else ((3.04, 0.0), (1.12, 0.0), (0.96, -0.08), (0.74, -0.20))
    return tuple((h, o - off) for h, o in w)


def splat(rnd):
    """Porridge that dried on the wall (x right, y up, z out)."""
    blobs = ((-0.85, 0.06, 0.50), (-0.10, 0.12, 0.62), (0.68, 0.02, 0.50), (0.28, -0.24, 0.42), (-0.48, -0.22, 0.42), (1.12, 0.20, 0.28), (-1.25, -0.10, 0.26))
    field = lambda x, y: sum(math.exp(-1.6 * ((x - a) ** 2 + (y - b) ** 2) / c ** 2) for a, b, c in blobs)
    m, ts = 48, (0.30, 0.55, 0.75, 0.88, 0.96, 1.0)
    v = [(0, 0, 0.17)]
    rs = []
    for i in range(m):
        a = TAU * i / m
        r = 0.05
        while field(r * math.cos(a), r * math.sin(a)) > 0.32 and r < 3:
            r += 0.01
        rs.append(r)
    for t in ts:
        for i in range(m):
            a = TAU * i / m
            v.append((rs[i] * t * math.cos(a), rs[i] * t * math.sin(a), 0.17 * math.sqrt(max(0.0, 1 - t ** 3))))
    v = np.array(v)
    lump = noise3(np.c_[v[:, :2] * 4.2, np.zeros(len(v))], 9)
    v[:, 2] = v[:, 2] * (0.55 + 0.9 * lump) + 0.01 * (v[:, 2] > 0)
    f = [(0, 1 + i, 1 + (i + 1) % m) for i in range(m)] + [(1 + k_ * m + i, 1 + (k_ + 1) * m + i, 1 + (k_ + 1) * m + (i + 1) % m, 1 + k_ * m + (i + 1) % m) for k_ in range(len(ts) - 1) for i in range(m)]
    g = [Geo(v, f, "paper", 80, 0.1)]
    for x, l, w in ((-0.98, 0.70, 0.09), (-0.42, 1.10, 0.11), (0.36, 0.60, 0.09), (0.80, 0.90, 0.10)):  # drips
        q = [(x + 0.03 * math.sin(3 * t + x), -0.02 - (l + 0.18) * t, 0.01) for t in np.linspace(0, 1, 9)]
        d = tube(q, w, 8, mat="paper", wear=0.1, scale=[0.3, 1.0, 1.35, 1.05, 0.85, 0.78, 0.9, 1.25, 0.8])
        d.v = d.v * (1, 1, 0.8)
        g.append(d)
    return join(g)


def strobe(s):
    """Disco lamp on a goose neck; origin at its foot. s: side."""
    rnd = random.Random(500 + s)
    g = [lathe([(0.50, 0.0), (0.48, 0.10), (0.24, 0.16), (0.20, 0.30), (0.09, 0.32)], 18, "trim", caps=NO, ang=40, wear=0.6)]
    path = catmull([(0, 0, 0.2), (0, 0.02, 0.75), (s * 0.16, 0.10, 1.25), (s * 0.42, 0.34, 1.62), (s * 0.52, 0.66, 1.78)], 7)
    g.append(tube(path, 0.105, 8, mat="metal", caps=False, ang=28, wear=0.4, scale=[1.0 if i % 2 else 0.80 for i in range(len(path))]))
    d = unit((s * 0.28, 0.94, -0.16))
    M = aim(d, UP, path[-1])
    g.append(lathe([(0.0, -0.10), (0.24, -0.08), (0.42, 0.10), (0.52, 0.34), (0.54, 0.46), (0.50, 0.50), (0.42, 0.50)], 22, "trim", caps=NO, ang=40, wear=0.7).xf(M))
    dome = lathe([(0.50 * math.cos(t), 0.48 + 0.42 * math.sin(t)) for t in np.radians([0, 24, 48, 70, 90])], 11, "strobe_glass", caps=NO, ang=6, wear=1.0)
    dome.w = [rnd.choice((0.35, 0.55, 0.8, 1.0)) for _ in dome.f]  # every facet has its own brightness
    g.append(dome.xf(M))
    g += [tube([(M @ np.array((q * 0.50, 0, 0.30, 1)))[:3], (M @ np.array((q * 0.62, 0, 0.30, 1)))[:3]], 0.10, 8, mat="metal", ang=50) for q in (-1, 1)]
    return join(g), (M @ np.array((0, 0, 1.0, 1)))[:3], d  # the light point stands just in front of the glass


# --------------------------------------------------------------------------
# battery
# --------------------------------------------------------------------------
def battery():
    """Swollen pack; origin in the middle of its foot."""
    w, d, h = 5.0, 2.7, 1.72
    n = 6
    g = []
    # six cells in shrink wrap
    r = w / n / 2
    pr = [(-w / 2, 0.12), (-w / 2 + 0.12, 0.0), (w / 2 - 0.12, 0.0), (w / 2, 0.12), (w / 2, h - r)]
    for i in range(n):
        c = w / 2 - r * (2 * i + 1)
        pr += [(c + r * math.cos(t), h - r + r * math.sin(t)) for t in np.radians([28, 45, 67, 90, 113, 135, 152])]
    pr.append((-w / 2, h - r))
    ys = (-d / 2, -d / 2 + 0.05, -d / 2 + 0.14, -d / 4, 0, d / 4, d / 2 - 0.14, d / 2 - 0.05, d / 2)
    f = (0.965, 0.99, 1, 1, 1, 1, 1, 0.99, 0.965)
    pack = loft([[(x * lerp(1, q, 0.5), y, 0.05 + z * q) for x, z in pr] for y, q in zip(ys, f)], mat="yellow", ang=48, wear=0.3)

    def swell(v):
        v = v.copy()
        q = (1 - (v[:, 0] / 2.6) ** 2) * (1 - (v[:, 1] / 1.6) ** 2)
        v[:, 2] += np.where(v[:, 2] > 0.6, 0.26 * q, 0.0)
        e = (1 - (v[:, 0] / 2.6) ** 2) * (1 - ((v[:, 2] - 0.9) / 1.1) ** 2)
        v[:, 1] += np.sign(v[:, 1]) * 0.10 * np.clip(e, 0, 1)
        return v

    g.append(pack.warp(swell))
    # end caps, terminals
    for s in (-1, 1):
        g.append(box(0.34, d + 0.14, h + 0.02, 0.06, 1, "trim", at=(s * (w / 2 + 0.05), 0, h / 2 + 0.04), wear=0.7))
        g.append(box(0.50, 0.16, 0.42, 0.03, 1, "brass", at=(s * 1.2, -d / 2 - 0.10, 1.1), wear=0.6))
        g.append(tube(catmull([(s * 1.2, -d / 2 - 0.16, 1.1), (s * 1.2, -d / 2 - 0.40, 1.02), (s * 1.24, -d / 2 - 0.42, 0.45), (s * 1.32, -d / 2 + 0.05, 0.02), (s * 1.35, -d / 2 + 0.65, -0.02)], 4), 0.13, 7, mat="red" if s < 0 else "rubber", caps=False))
    # charge gauge on the front and on the top
    for M in (T(-0.9, d / 2 + 0.12, 0.98) @ aim((0, 1, 0.0), UP), T(0.0, 0.62, h + 0.31) @ R("x", -7) @ R("z", 180)):
        g.append(plate(rrect(3.1, 0.72, 0.12, 1), 0.10, 0.03, mat="trim", wear=0.5).xf(M))
        for i in range(5):
            g.append(slab(-0.23, 0.23, -0.20, 0.20, 0.10, 0.17, "battery_glow", 1.0).xf(M @ T(-1.12 + 0.56 * i, 0, 0)))
    M = T(1.55, d / 2 + 0.12, 0.95) @ aim((0, 1, 0.0), UP)
    g += [plate(rrect(1.75, 0.98, 0.04, 1), 0.012, 0.0, mat="white", wear=0.1).xf(M), letters("DO NOT\nPUNCTURE", 0.34, "red", 2).xf(M @ T(0, 0.0, 0.018))]
    # pull tab
    g.append(sweep(catmull([(-1.5, 0.2, h + 0.26), (-1.9, 0.25, h + 0.44), (-2.35, 0.4, h + 0.36), (-2.85, 0.5, h + 0.08), (-2.95, 0.55, 0.9)], 3), [(-0.30, -0.02), (0.30, -0.02), (0.30, 0.02), (-0.30, 0.02)], mat="fabric", ang=60, wear=0, normals=(0, 0.1, 1)))
    return join(g).move(*BATTERY)


# --------------------------------------------------------------------------
# knives
# --------------------------------------------------------------------------
def battery_spring():
    """What it stands on: a spring and two curly leads, squashed flat; to be stretched along the vertical as the battery comes up. Origin on the floor."""
    gap, ln = BATTERY[2] - ZF, 2.9
    g = [helix((0, 0.1, 0.05), (0, 0.1, ln + 0.05), 0.85, 0.10, 5.0, 16, 6, "metal"),
         helix((-1.35, -0.7, 0.0), (-1.35, -0.7, ln + 0.1), 0.40, 0.12, 9.0, 11, 5, "red"), helix((1.35, -0.7, 0.0), (1.35, -0.7, ln + 0.1), 0.40, 0.12, 9.0, 11, 5, "rubber")]
    return join(g).scale(1, 1, gap / ln).wear(0.1).move(BATTERY[0], BATTERY[1], ZF)


def blade_of(kind, L, B, rnd):
    """Blade along +y from 0 to L, in the yz plane, edge downwards. Returns stations of (y, spine z, edge z)."""
    n = 9
    t = np.linspace(0, 1, n)
    if kind == "chef":
        top = B * (0.42 - 0.62 * np.clip((t - 0.45) / 0.55, 0, 1) ** 1.8)
        bot = -B * 0.58 + B * 0.38 * np.clip((t - 0.35) / 0.65, 0, 1) ** 2
    elif kind == "carving":
        top = B * (0.40 - 0.45 * np.clip((t - 0.78) / 0.22, 0, 1) ** 2)
        bot = -B * 0.55 + B * 0.50 * np.clip((t - 0.70) / 0.30, 0, 1) ** 2
    elif kind == "cleaver":
        top = np.full(n, B * 0.34)
        bot = -B * 0.66 + B * 0.05 * t
    elif kind == "santoku":
        top = B * (0.40 - 0.80 * np.clip((t - 0.72) / 0.28, 0, 1) ** 2.2)
        bot = -B * 0.58 + B * 0.14 * t ** 3
    elif kind == "butter":
        top = B * (0.34 + 0.16 * np.sin(t * PI) - 0.42 * np.clip((t - 0.86) / 0.14, 0, 1) ** 2)
        bot = -B * (0.34 + 0.16 * np.sin(t * PI) - 0.42 * np.clip((t - 0.86) / 0.14, 0, 1) ** 2)
    else:  # steak, utility: slim, point swept up
        top = B * (0.40 + 0.10 * t ** 2)
        bot = -B * 0.52 + B * 0.95 * np.clip((t - 0.30) / 0.70, 0, 1) ** 2
    return t * L, top, bot


def knife(kind, L, B, side, tilt, seed, handle="wood", hl=4.1, edge_up=False, taped=None, stamp=""):
    """Kitchen knife along +y with its origin in the middle of the handle, on the wall. side: which way (x) is away from the wall.

    taped: (height of the origin, wall offset by height) for the strips of gaffer tape."""
    rnd = random.Random(seed)
    ht, hw = 0.42, 0.74  # thickness, height
    y, top, bot = blade_of(kind, L, B, rnd)
    if kind == "steak":  # teeth
        m = 27
        ys = np.linspace(0, L, m)
        top = np.interp(ys, y, top)
        bot = np.interp(ys, y, bot) + np.where(np.arange(m) % 2 == 1, 0.09, 0.0) * (ys < L * 0.93)
        y = ys
    if kind == "bread":
        y = np.linspace(0, L, 33)
        t = y / L
        top = B * (0.42 - 0.75 * np.clip((t - 0.80) / 0.20, 0, 1) ** 2)
        bot = -B * 0.55 + np.where(np.arange(33) % 2 == 1, 0.12, 0.0) * (t < 0.95) + B * 0.18 * np.clip((t - 0.8) / 0.2, 0, 1) ** 2
    secs = []
    for q, a, b in zip(y, top, bot):
        a = max(a, b + 0.03)
        th = 0.115 * lerp(1.0, 0.35, smoothstep(0.62, 1.0, q / L))
        mid = lerp(b, a, {"butter": 0.85, "cleaver": 0.20, "chef": 0.24, "santoku": 0.24}.get(kind, 0.40))
        secs.append([(-th / 2, q, a), (-th / 2, q, mid), (0.0, q, b), (th / 2, q, mid), (th / 2, q, a)])
    bl = loft(secs, mat="chrome", ang=5, wear=0.3)
    if kind == "cleaver":
        for sx in (-1, 1):  # hanging hole
            bl = join(bl, lathe([(0.17, 0.0), (0, 0.004)], 14, "trim", caps=NO, wear=-1.0).xf(T(sx * 0.045, L - 0.55, B * 0.12), R("y", 90 * sx)))
    g = [bl.move(0, hl / 2 + 0.05, 0)]
    if kind == "butter":
        g.append(loft([[(a * 0.62, q * hl / 2, b * s) for a, b in rrect(ht, hw, 0.12, 2)] for q, s in ((-1, 0.50), (-0.96, 0.72), (-0.85, 0.84), (-0.6, 0.82), (0.0, 0.62), (0.5, 0.55), (0.98, 0.50))], mat="chrome", ang=50, wear=0.4))
    else:
        secs = []
        for q, s, dz in ((-1.0, 0.66, -0.05), (-0.975, 0.92, -0.06), (-0.92, 1.06, -0.07), (-0.80, 1.10, -0.07), (-0.62, 1.00, -0.03), (-0.45, 0.92, 0.0), (-0.05, 1.04, 0.02), (0.45, 0.90, 0.02), (0.86, 0.98, 0.0), (0.93, 0.92, 0.0)):
            secs.append([(a, q * hl / 2, b + dz) for a, b in rrect(ht * (0.86 if q < -0.98 else 1.0), hw * s, 0.13, 2)])
        g.append(loft(secs, mat=handle, ang=50, wear=0.7))
        g.append(box(ht * 0.86, 0.36, hw * 0.92, 0.05, 1, "metal", at=(0, hl / 2 - 0.02, 0.0), wear=0.6))
        for q in (-0.66, 0.08, 0.80):
            g += [lathe([(0.10, 0), (0.09, 0.02), (0, 0.025)], 8, "brass", caps=NO, ang=50, wear=0.3).xf(T(sx * ht / 2, q * hl / 2, 0.0), R("y", 90 * sx)) for sx in ((side,) if taped else (-1, 1))]
    out = join(g)
    if edge_up:
        out = out.xf(R("y", 180))
    if stamp:
        out = join(out, letters(stamp, 0.25 if len(stamp) > 9 else 0.34, "trim", 2, "LEFT" if side > 0 else "RIGHT").xf(T(side * 0.0605, hl / 2 + 0.55, B * (0.12 if not edge_up else -0.05)), aim((side, 0, 0), UP)))
    off = side * (ht / 2 + 0.06)
    out = out.xf(T(off, 0, 0), R("x", tilt))
    if not taped:
        return out
    z0, wall = taped
    tp = []
    for i, (yy, t, w) in enumerate(((-1.22, rnd.uniform(4, 11), 1.05), (1.00, -rnd.uniform(4, 11), 1.10), (-0.12, rnd.choice((-1, 1)) * rnd.uniform(24, 30), 0.92))):
        tp.append(tape_on_wall(side, z0, yy * math.sin(rad(tilt)), yy, t, off + side * (ht / 2 + 0.03 + 0.042 * i), hw / 2, wall, w, seed * 10 + i, 0.012 + 0.042 * i, math.tan(rad(tilt))))
    return join(out, tp)


KNIVES = [  # kind, blade, height, clock angle, towards the front (1) or the rear (-1), pivot height, off the wall, tilt, handle, edge up, stamp
    ("chef", 6.9, 1.42, -66, 1, 2.05, 0.0, -3, "trim", False, "STAINLESS, ISH"),
    ("carving", 7.6, 0.92, 66, 1, 2.05, 0.0, -3, "wood", False, "SUNDAY BEST"),
    ("cleaver", 4.6, 2.05, 102, -1, 2.0, 0.0, 2, "wood", False, "DISHWASHER SAFE"),
    ("santoku", 5.6, 1.35, -102, -1, 1.9, 0.0, 2, "trim", False, "HAND WASH ONLY"),
    ("steak", 6.0, 0.80, 146, -1, 1.55, 0.0, 8, "wood", True, ""),
    ("butter", 5.2, 0.74, -146, -1, 1.55, 0.34, 8, "chrome", False, ""),
    ("steak", 6.0, 0.84, 31, 1, 1.50, 0.0, 4, "trim", True, ""),
    ("utility", 5.8, 0.90, -31, 1, 1.50, 0.36, 4, "wood", True, ""),
]


def knife_place(i):
    """Origin on the wall, rest yaw and the side facing away from the wall."""
    kind, L, B, th, fwd, z, off = KNIVES[i][:7]
    a = az(th)
    ccw_ = (th > 0) == (fwd > 0)  # does it point counter-clockwise, seen from above?
    r = (RP if abs(th) < 86 else RB) + off
    p = polar(r, a, z)
    yaw = math.degrees(a) if ccw_ else math.degrees(a) + 180
    return p, (yaw + 180) % 360 - 180, 1 if ccw_ else -1


# --------------------------------------------------------------------------
# running gear
# --------------------------------------------------------------------------
def side_brush(s):
    """Three tufts on rubber arms, and what has wound itself round them. Origin in the hub, spins about the vertical."""
    rnd = random.Random(300 + s)
    g = [lathe([(0.0, -0.46), (0.40, -0.46), (0.62, -0.40), (0.66, -0.12), (0.92, -0.04), (0.92, 0.02)], 16, "red", caps=NO, ang=40, wear=0.7), place(capscrew(0.17, "metal", 8), (0, 0, -0.46), (0, 0, -1))]
    for i in range(3):
        a = 120 * i + 20
        M = R("z", a)
        g.append(loft([[(x, y, -0.27 - 0.03 * x + z) for y, z in rrect(w, 0.20, 0.05, 1)] for x, w in ((0.5, 0.62), (1.0, 0.46), (1.75, 0.40), (1.95, 0.52))], mat="rubber", ang=50, wear=0.4).xf(M))
        for j in range(17):
            t = (j / 16 - 0.5) * 2
            b = rnd.uniform(-7, 7) + t * 13
            if rnd.random() < 0.12:
                b += rnd.choice((-1, 1)) * rnd.uniform(15, 34)
            ln = rnd.uniform(2.2, 2.75)
            p0 = np.array((1.88, t * 0.20, -0.30 + rnd.uniform(-0.06, 0.06)))
            d = np.array((math.cos(rad(b)), math.sin(rad(b)), 0))
            bend_ = np.array((-d[1], d[0], 0)) * rnd.uniform(-0.30, 0.30)
            path = [p0, p0 + d * ln * 0.5 + (0, 0, -0.10), p0 + d * ln + bend_ + (0, 0, -0.26)]
            g.append(tube(path, 0.045, 3, mat="bone", caps=False, wear=0, scale=[1.0, 0.85, 0.06]).xf(M))
        g.append(hair(((0.9, 0, -0.30), (1.8, 0, -0.32)), 0.24, rnd, 4, wire=0.024, seg=7, loose=2).xf(M))
    g.append(hair(((0, 0, -0.42), (0, 0, -0.08)), 0.66, rnd, 9, wire=0.030, seg=11, loose=6))
    g += [fluff(0.46, 60 + s, flatten=0.55).move(0.75, 0.30, -0.24), fluff(0.34, 62 + s, flatten=0.6).move(-0.70, 0.42, -0.26), fluff(0.40, 64 + s, "trim", 0.55).move(-0.15, -0.86, -0.25)]
    return join(g).move(s * BRUSH[0], BRUSH[1], BRUSH[2])


def roller():
    """Main brush about x."""
    rnd = random.Random(9)
    ln, r = 10.3, 0.62
    g = [lathe([(0.0, -ln / 2), (0.30, -ln / 2), (0.30, -ln / 2 + 0.25), (0.78, -ln / 2 + 0.28), (0.78, -ln / 2 + 0.42), (r, -ln / 2 + 0.46), (r, ln / 2 - 0.46), (0.78, ln / 2 - 0.42), (0.78, ln / 2 - 0.28), (0.30, ln / 2 - 0.25), (0.30, ln / 2), (0, ln / 2)], 16, "red", caps=NO, ang=40, wear=0.4).xf(R("y", 90))]
    m = 14
    for i in range(5):
        v = []
        for j in range(m + 1):
            u = j / m
            a = TAU * i / 5 + 1.5 * (abs(u - 0.5) * 2)
            x = lerp(-ln / 2 + 0.5, ln / 2 - 0.5, u)
            for rr, o in ((r - 0.03, -0.07), (1.04, -0.02), (1.04, 0.02), (r - 0.03, 0.07)):
                c, s = math.cos(a), math.sin(a)
                v.append((x, rr * c - o * s, rr * s + o * c))
        f = [(4 * j + q, 4 * j + q + 1, 4 * j + q + 5, 4 * j + q + 4) for j in range(m) for q in range(3)]
        q = Geo(v, f, "rubber", 50, 0.2)
        n, _ = q.normals()
        c = np.array([q.v[list(t)].mean(0) for t in q.f])
        ok = (n[1::3] * np.c_[np.zeros(m), c[1::3, 1:]]).sum() > 0
        g.append(q if ok else turned(q))
    for x0, x1, k_ in ((-4.9, -4.2, 7), (-1.6, 0.4, 8), (2.6, 3.4, 4), (4.2, 4.9, 7)):
        g.append(hair(((x0, 0, 0), (x1, 0, 0)), 0.98, rnd, k_, wire=0.03, seg=12, loose=2, reach=1.30))
    g += [fluff(0.5, 71, flatten=0.8).move(-4.6, 0.7, -0.5), fluff(0.42, 72, flatten=0.8).move(4.5, -0.6, 0.6)]
    return join(g).move(*ROLLER)


def wheel(s):
    r, w = WHEEL_R, WHEEL_W
    pr = [(0.62, -w / 2 + 0.05), (1.36, -w / 2), (1.52, -w / 2 + 0.05), (1.60, -w / 2 + 0.16), (1.60, w / 2 - 0.16), (1.52, w / 2 - 0.05), (1.36, w / 2), (0.62, w / 2 - 0.05)]
    g = [lathe(pr, 28, "rubber", caps=NO, ang=40, wear=0.2), lathe([(0.0, w / 2 - 0.02), (0.22, w / 2 - 0.02), (0.30, w / 2 - 0.12), (0.62, w / 2 - 0.12), (0.66, w / 2 - 0.02), (0.72, w / 2 - 0.02)][::-1], 18, "bone", caps=NO, ang=40, wear=0.5),
         lathe([(0.0, w / 2 - 0.02), (0.22, w / 2 - 0.02), (0.30, w / 2 - 0.12), (0.62, w / 2 - 0.12), (0.66, w / 2 - 0.02), (0.72, w / 2 - 0.02)][::-1], 18, "bone", caps=NO, ang=40, wear=0.5).xf(R("x", 180))]
    for i in range(22):
        for q in (-1, 1):
            a = TAU * (i + (0.25 if q > 0 else 0.75)) / 22
            lug = slab(-0.13, 0.13, -0.25, 0.25, -0.10, 0.17, "rubber", 0.5)
            g.append(lug.xf(R("z", math.degrees(a)), T(1.58, 0, q * 0.29), R("y", 90), R("z", 90 + q * 18)))
    g.append(hair(((0, 0, w / 2 - 0.1), (0, 0, w / 2 + 0.10)), 0.34, random.Random(400 + s), 5, wire=0.03, seg=9, loose=3))
    return join(g).xf(T(s * WHEEL_X, 0, WHEEL_R), R("y", 90 * s))


def grubby(v, n):
    """Low on the sides, and wherever nobody wipes."""
    big = noise3(v * 0.35, 3) * 0.6 + noise3(v * 1.1, 5) * 0.4
    low = smoothstep(2.4, 0.6, v[:, 2])
    return np.clip(0.05 + 0.30 * smoothstep(0.42, 0.75, big) + 0.30 * low, 0, 0.7)


def build(name="dustin", rays=36):
    k.reset()
    rig = Rig(name, rays, 1.5)
    rig.part("body", join(body()), shade=("bumper",), grime=grubby)
    rig.part("bumper", join(bumper()), shade=("body",), grime=grubby)
    rig.part("light_ring", light_ring(), FACE_AT)
    hinge = (0, HY, HZ)
    rig.part("lid", join(lid()), hinge, shade=("speaker",), grime=grubby)
    rig.part("speaker", speaker(), SPK_AT, "lid", shade=("lid",), reach=1.0, turn=SPK_YAW)
    fr = lambda x, y, z: (SPK @ np.array((x, y, z, 1.0)))[:3]
    for n, s in (("cone_l", -1), ("cone_r", 1)):
        c = fr(s * CONE_X, FRONT, CONE_Z)
        rig.part(n, cone().xf(T(*c), R("z", SPK_YAW)), c, "lid", shade=("speaker",), reach=0.7, turn=SPK_YAW)
    lamps = {}
    for n, s in (("strobe_l", -1), ("strobe_r", 1)):
        at = fr(s * (4.7 if s < 0 else 5.6), 0.35, H)
        g, q, d = strobe(s)
        M = T(*at) @ R("z", SPK_YAW)
        rig.part(n, g.xf(M), at, "lid", shade=("speaker",), reach=0.7, turn=SPK_YAW)
        lamps[n] = {"lamp": k.godot(q), "looks_along": k.godot(d)}
    at = fr(-0.4, -0.45, H + 0.02)
    kn = knife("bread", 7.4, 1.05, 1, 0, 88, "wood", 4.2, True, stamp="NAN'S")
    M = T(*at) @ R("z", 180 + SPK_YAW + 6) @ T(0, 0.4, 0.62) @ R("x", 9)
    fin = join(kn.xf(M, T(-0.27, 0, 0)), fin_tape().xf(T(*at), R("z", SPK_YAW + 6)))
    rig.part("knife_top", fin, at, "lid", shade=("speaker",), reach=0.8, turn=SPK_YAW + 6 - 180)
    # light strips
    p, n = led_path()
    st = Strip(p, n, LED_W)
    loose = [i for i, z in enumerate(p[:, 2]) if z < LED_Z - 0.10]
    rig.part("leds", st.geo(1.32, 0.30, 0.16, back=(loose[0] - 1, loose[-1] + 2)), (0, 0, LED_Z), None, uv=strips_uv([st]))
    q = [Strip([fr(*c) for c in spk_circle(s * CONE_X, CONE_R + 0.105, FRONT + 0.092)], [(SPK[:3, :3] @ np.array((0.0, 1.0, 0.0)))] * 36, 0.17, u, u + 0.5) for s, u in ((-1, 0.0), (1, 0.5))]
    rig.part("leds_speaker", join([s.geo(0.52, 0.13, 0.16) for s in q]), SPK_AT, "lid", turn=SPK_YAW, uv=strips_uv(q))
    rig.part("battery", battery(), BATTERY, shade=("body",), reach=1.0)
    rig.part("battery_spring", battery_spring(), (BATTERY[0], BATTERY[1], ZF), reach=0.6)
    for i, (kind, L, B, th, fwd, z, off, tilt, hm, up, stamp) in enumerate(KNIVES):
        p, yaw, side = knife_place(i)
        rig.part("knife_%d" % (i + 1), knife(kind, L, B, side, tilt, i + 1, hm, 4.1, up, (z, wall_of(i)), stamp).xf(T(*p), R("z", yaw)), p, turn=yaw, reach=0.8)
    for n, s in (("brush_l", -1), ("brush_r", 1)):
        rig.part(n, side_brush(s), (s * BRUSH[0], BRUSH[1], BRUSH[2]), reach=0.8)
    rig.part("roller", roller(), ROLLER, reach=0.8)
    for n, s in (("wheel_l", -1), ("wheel_r", 1)):
        rig.part(n, wheel(s), (s * WHEEL_X, 0, WHEEL_R), reach=0.8)
    rig.empty("mouth", (0, RP - 0.4, 0.45))
    info = {
        "sides": "*_l is at -x, his left (on your right when you face him); front is -z",
        "motion": {
            "lid": "rotation.x 0 (shut) to 1.0 (open), 1.2 at most; speaker, leds_speaker, cones, strobes and knife_top are its children",
            "cone": "out is local -z: position = rest + basis * Vector3(0, 0, -d), d from -0.25 to 0.25",
            "strobe": "pivot at the foot on the box; see lamps for where the light sits and looks at rest, almost level. rotation.x -0.35 to -0.6 brings the light down onto the floor in front of him",
            "battery": "position.y += rise, 0 to 3; above 1.5 it can be seen over the rim from a car",
            "battery_spring": "spring and curly leads under the battery: scale.y = 1 + rise / 0.4",
            "knife": "local -z is the way the blade points; rotation.x > 0 lifts the tip, rotation.y * out_sign > 0 swings it away from the body",
            "brush": "spin about y: brush_l negative, brush_r positive, both sweep inwards", "roller": "spins about x",
            "wheel": "spin about x, negative is forwards", "bumper": "can be pushed in: position.z += 0 to 0.15",
            "leds": "UV.x 0 to 1 from behind his right side round the front to behind his left; comes loose from u = %.2f to %.2f" % tuple(st.s[[loose[0], loose[-1]]] / st.s[-1]),
            "leds_speaker": "rings round the woofers: UV.x 0 to 0.5 left, 0.5 to 1 right, each from the bottom, clockwise when you face him",
        },
        "led_shader": "led_strip: EMISSION = colour(UV.x) * COLOR.r; COLOR.r is 1 on the chips and 0.16 on the tape between them, UV.y runs across. strobe_glass has a random brightness per facet in COLOR.r",
        "knife_out_sign": {"knife_%d" % (i + 1): -knife_place(i)[2] for i in range(len(KNIVES))},
        "lamps": lamps,
        "noise_detail": 0.25,
        "lights_note": LIGHTS_NOTE,
        "lights": [light("led_%d" % (i + 1), (12.2 * math.sin(TAU * i / 6), 2.6, 12.2 * math.cos(TAU * i / 6)), "ff1f7a", 3.0, 11.0, specular=0.3) for i in range(6)]
        + [light("beam_of_" + n, q["lamp"], "8fc8ff", 60.0, 45.0, n, looks_along=q["looks_along"], angle=11.0) for n, q in lamps.items()],
    }
    return rig.write(materials={m: list(k.LOOK[m]) for m in k.OWN_LIGHT}, extra=info)


def fin_tape():
    """Holds the bread knife on the box; frame of the speaker."""
    g = []
    for i, (y, t, z) in enumerate(((-0.55, 7, 1.07), (0.85, -8, 0.87))):
        q = [(-1.35, y - 0.02 * t, 0.01), (-0.55, y, 0.012), (-0.34, y, 0.22), (-0.275, y, z - 0.12), (-0.19, y, z), (0.19, y, z), (0.275, y, z - 0.12), (0.34, y, 0.22), (0.55, y, 0.012), (1.35, y + 0.02 * t, 0.01)]
        nr = [(0, 0, 1), (-0.4, 0, 0.9), (-0.97, 0, 0.25), (-0.95, 0, 0.3), (-0.4, 0, 0.9), (0.4, 0, 0.9), (0.95, 0, 0.3), (0.97, 0, 0.25), (0.4, 0, 0.9), (0, 0, 1)]
        g.append(tape(q, nr, 0.95, seed=50 + i, spans=True))
    return join(g)


if __name__ == "__main__":
    build()
