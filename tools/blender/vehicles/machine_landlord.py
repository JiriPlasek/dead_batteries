"""The Landlord: mothership and boss of act 2, here about the rent. 46 m across.

A council estate that left without giving notice. Origin in the middle of the disc (it flies), front = +Y.
The outer terrace (ring) turns. The eye hangs in a socket underneath behind six shutters; turrets and boilers hang from the belly.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import kit as k  # noqa: E402
import landlord_roofs as lr  # noqa: E402
from kit import *  # noqa: E402,F403
from machineparts import (LIGHTS_NOTE, NO, Rig, bend, course, flat, hoop, light, noise3, on_prof, quad, shingles, slab, stud)  # noqa: E402

UP = (0, 0, 1)
SH = 1.30  # a storey: small, so that he looks bigger

# ring: wall foot radius, bays, storey, lean; underside profile inside to outside
RR, NB, RS, LEAN = 22.35, 96, 1.22, -8.0
SOFFIT = [(18.95, -2.10), (20.45, -1.87), (21.95, -1.64)]
RIM = (22.72, -0.46)

# hull underside, inside to outside
SOC = (8.3, -5.00)
UNDER_C = [(8.3, -5.00), (10.4, -4.78), (12.5, -4.56), (14.3, -4.36)]
UNDER_A = [(15.3, -2.95), (16.8, -2.65), (18.2, -2.36)]
DECK = 2.0

EYE_Z, EYE_R = -5.40, 4.40
LID_R, HINGE = 4.78, (5.05, -5.85)
ENGINE_R, ENGINE_A, CORE_Z = 16.55, (45, 135, 225, 315), -5.90
TURRET_R, TURRET_A = 16.55, (90, 18, -18, -90, 198, 162)
DOOR_W, DOOR_Y0, DOOR_Y1 = 6.8, 9.1, 13.5


def polar(r, a, z):
    return np.array((r * math.cos(a), r * math.sin(a), z))


def stain(v, n):
    """Damp: broad patches, and streaks down anything upright."""
    big = noise3(v * 0.22, 3) * 0.65 + noise3(v * 0.7, 5) * 0.35
    run = noise3(v * (1.9, 1.9, 0.12), 8)
    up = 1 - np.abs(n[:, 2])
    g = 0.16 + 0.34 * smoothstep(0.40, 0.75, big) + 0.46 * up * smoothstep(0.50, 0.86, run)
    return np.clip(g, 0, 0.85)


# --------------------------------------------------------------------------
# walls and windows: x right, y up, z out
# --------------------------------------------------------------------------
CLOTH = ("fabric", "red", "paper", "fabric", "yellow", "bone")


def window(c, x0, x1, y0, y1, d, frame, ledge, rnd):
    """One window; see wall() for the letters."""
    w, h = x1 - x0, y1 - y0
    if c == "S":
        g = [slab(x0 - 0.05, x1 + 0.05, y0 - 0.05, y1 + 0.05, 0.0, 0.035, "metal", 0.3)]
        return join(g + [stud(0.028).move(x, y, 0.035) for x in (x0, x1) for y in (y0, y1)])
    v = [(x, y, z) for z in (0, -d) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    g = [Geo(v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "trim" if c in "BX" or not frame else frame, 40, 0.0)]
    pane = {"L": "light_front", "l": "light_front", "B": "trim", "X": "trim"}.get(c, "glass")
    if c == "A" and rnd.random() < 0.5:
        pane = "light_front"
    g.append(quad(x0, x1, y0, y1, -d - 0.015, pane))
    if c == "B":
        for t in ((0.24, 0.72) if rnd.random() < 0.6 else (0.2, 0.5, 0.82)):
            m = T((x0 + x1) / 2, y0 + h * t, 0) @ R("z", rnd.uniform(-9, 9))
            g.append(slab(-w / 2 - 0.09, w / 2 + 0.09, -0.075, 0.075, 0.0, 0.03, "wood", 0.3).xf(m))
        return join(g)
    if frame and c != "X":
        t = 0.055
        q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0 + t, y0 + t), (x1 - t, y0 + t), (x1 - t, y1 - t), (x0 + t, y1 - t)]
        g.append(Geo([(x, y, -d) for x, y in q], [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], frame, 40, 0.0))
        g.append(quad((x0 + x1) / 2 - 0.022, (x0 + x1) / 2 + 0.022, y0 + t, y1 - t, -d, frame))
    if c in "ld":
        m = rnd.choice(CLOTH)
        e = rnd.random()
        if e < 0.35:
            g.append(quad(x0, x1, y0 + h * rnd.uniform(0.35, 0.7), y1, -d - 0.007, m))
        else:
            f = rnd.uniform(0.25, 0.46)
            g += [quad(x0, x0 + w * f, y0, y1, -d - 0.007, m), quad(x1 - w * f * rnd.uniform(0.6, 1), x1, y0, y1, -d - 0.007, m)]
    if c == "A":
        xm = x0 + w * rnd.uniform(0.4, 0.6)
        g += [slab(xm - 0.24, xm + 0.24, y0, y0 + 0.34, -d, 0.24, "bone", 0.4), quad(xm - 0.19, xm + 0.19, y0 + 0.05, y0 + 0.29, 0.243, "trim")]
    if ledge and c != "A":
        g.append(slab(x0 - 0.06, x1 + 0.06, y0 - 0.07, y0, 0.0, ledge, "bone", 0.3))
    return join(g)


def wall(rows, p, mat, sh=SH, ww=0.64, wh=0.72, sill=0.38, d=0.13, frame="white", top=0.0, ledge=0.0, rnd=None):
    """Front with recessed windows from its lower left corner. rows: a string for each storey, lowest first.

    L lit, l lit with curtains, D dark, d dark with curtains, B boarded up, S steel sheet, X hole, A air conditioner, blank = no window
    """
    nx, ns = len(rows[0]), len(rows)
    xs = [0.0] + [(i + 0.5) * p + s * ww / 2 for i in range(nx) for s in (-1, 1)] + [nx * p]
    ys = [0.0] + [s * sh + sill + q for s in range(ns) for q in (0, wh)] + [ns * sh + top]
    n = len(xs)
    v = [(x, y, 0.0) for y in ys for x in xs]
    f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(ys) - 1) for i in range(n - 1)
         if not (j % 2 and i % 2 and rows[j // 2][i // 2] not in " S")]
    g = [Geo(v, f, mat, 40, 0.3)]
    for s, row_ in enumerate(rows):
        for i, c in enumerate(row_):
            if c != " ":
                g.append(window(c, xs[1 + 2 * i], xs[2 + 2 * i], ys[1 + 2 * s], ys[2 + 2 * s], d, frame, ledge, rnd))
    return join(g)


def row(rnd, n, lit=0.36, bad=0.13, blank=0.04, ac=0.08):
    s = ""
    for _ in range(n):
        q = rnd.random()
        if q < blank:
            s += " "
        elif q < blank + bad:
            s += rnd.choice("BBSSX")
        elif q < blank + bad + lit:
            s += rnd.choice("LLl")
        else:
            s += "A" if rnd.random() < ac else rnd.choice("DDd")
    return s


# --------------------------------------------------------------------------
# clutter
# --------------------------------------------------------------------------
def dish(r=0.36, n=24, mat="bone", arm=True):
    """Satellite dish looking along +Z, its foot behind it at the origin. A small one is one cone each way that is shaded like a bowl."""
    z, d = r * 0.42, r * 0.27
    if r > 0.6:
        pr = [(0.0, z), (r * 0.62, z + r * 0.10), (r, z + d)]
        g = [lathe(pr, n, mat, caps=NO, ang=180, wear=0.0), lathe([(a, b - r * 0.03) for a, b in (pr[0], pr[2])][::-1], n, mat, caps=NO, ang=180, wear=0.0)]
        if g[0].normals()[0][:, 2].mean() < 0:
            g[0].f = [q[::-1] for q in g[0].f]
        if g[1].normals()[0][:, 2].mean() > 0:
            g[1].f = [q[::-1] for q in g[1].f]
    else:
        g = []
        for o, up in ((0.0, 1), (-r * 0.03, -1)):
            c = [(r * math.cos(TAU * i / n), r * math.sin(TAU * i / n)) for i in range(n)]
            q = Geo([(0, 0, z + o)] + [(x, y, z + d + o) for x, y in c], [(0, i + 1, (i + 1) % n + 1)[::up] for i in range(n)], mat, 180, 0.0)
            e = [unit((-x / r * 0.62 * up, -y / r * 0.62 * up, up)) for x, y in c]  # steeper at the rim than a cone would be
            q.n = [np.array([(0, 0, up), e[i], e[(i + 1) % n]][::1] if up > 0 else [e[(i + 1) % n], e[i], (0, 0, up)], float) for i in range(n)]
            g.append(q)
    g.append(tube([(0, 0, -0.02), (0, 0, z)], r * 0.09, 3, mat="metal", caps=False))
    if arm:
        tip = (0, -r * 0.18, z + r * 0.98)
        g.append(tube([(0, -r * 0.96, z + r * 0.24), tip, (0, -r * 0.05, z + r * 0.86)], r * 0.05, 3, mat="trim", caps=False, scale=[0.7, 0.8, 2.0]))
    return join(g)


def aerial(h=1.6, w=0.7, rnd=None):
    """TV aerial: mast from the origin, boom level."""
    a = rnd.uniform(0, 360)
    g = [tube([(0, 0, 0), (0, 0, h)], 0.022, 3, mat="metal", caps=False), tube([(0, -w * 0.7, h - 0.1), (0, w * 0.7, h - 0.1)], 0.016, 3, mat="metal", caps=False)]
    for i in range(5):
        y = lerp(-w * 0.66, w * 0.62, i / 4)
        x = w * lerp(0.46, 0.26, i / 4)
        g.append(tube([(-x, y, h - 0.1), (x, y, h - 0.1)], 0.012, 3, mat="metal", caps=False, up=(0, 1, 0)))
    return join(g).xf(R("z", a), R("x", rnd.uniform(-7, 7)))


def corrugated(w, ln, n, amp, mat="metal"):
    """Sheet in XY, waves across x, facing +Z, seen from both sides."""
    xs = np.linspace(-w / 2, w / 2, 2 * n + 1)
    v = [(x, y, amp * (1 if i % 2 else 0)) for i, x in enumerate(xs) for y in (-ln / 2, ln / 2)]
    f = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(2 * n)]
    g = Geo(v, f, mat, 180, 0.2)
    b = g.copy()
    b.v = b.v - (0, 0, 0.012)
    b.f = [q[::-1] for q in b.f]
    return join(g, b)


def shack(w, dp, h, rnd, mat=None, low=None):
    """Somebody's extension: walls, a window and a sheet of tin with a tyre on it. Origin in the middle of the floor, door side +Y, where it is `low` high."""
    mat = mat or rnd.choice(("wood", "metal", "paper", "rust", "wood"))
    h2 = low or h * rnd.uniform(0.72, 0.86)
    v = [(-w / 2, -dp / 2, 0), (w / 2, -dp / 2, 0), (w / 2, dp / 2, 0), (-w / 2, dp / 2, 0), (-w / 2, -dp / 2, h), (w / 2, -dp / 2, h), (w / 2, dp / 2, h2), (-w / 2, dp / 2, h2)]
    g = [Geo(v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, 40, 0.3)]
    lit = rnd.random() < 0.55
    for n, half, ln in (((0, 1, 0), dp / 2, w), ((1, 0, 0), w / 2, dp), ((-1, 0, 0), w / 2, dp)):
        x = ln * rnd.uniform(-0.18, 0.18)
        m = aim(n, UP, np.array(n) * half)
        g.append(join(slab(x - 0.30, x + 0.30, h * 0.34, h * 0.34 + 0.46, 0, 0.03, "white", 0.2), quad(x - 0.25, x + 0.25, h * 0.34 + 0.05, h * 0.34 + 0.41, 0.034, "light_front" if lit else "glass")).xf(m))
    a = math.degrees(math.atan2(h - h2, dp))
    g.append(corrugated(w + 0.36, dp + 0.5, 5, 0.05, rnd.choice(("metal", "rust", "metal"))).xf(T(0, 0, (h + h2) / 2 + 0.03), R("x", -a), R("y", rnd.uniform(-1.5, 1.5))))
    if rnd.random() < 0.4:
        g.append(torus(0.22, 0.08, 9, 4, "rubber").xf(T(rnd.uniform(-0.3, 0.3) * w, 0.1, (h + h2) / 2 + 0.14), R("x", -a)))
    return join(g)


def washing(p0, p1, rnd, n=5, drop=0.25):
    """Line with clothes; cloth is seen from both sides."""
    path = sag(p0, p1, drop, 6)
    g = [tube(path, 0.014, 3, mat="trim", caps=False)]
    d = unit(np.asarray(p1, float) - p0)
    side = unit(np.cross(d, UP))
    ln = np.linalg.norm(np.asarray(p1, float) - p0)
    for i in range(n):
        t = (i + rnd.uniform(0.25, 0.75)) / n
        c = np.array([np.interp(t, np.linspace(0, 1, 7), path[:, j]) for j in range(3)])
        w, h = min(rnd.uniform(0.32, 0.62), ln / n * 0.86), rnd.uniform(0.45, 0.85)
        q = [c - d * w / 2, c + d * w / 2, c + d * w * 0.46 - (0, 0, h) + side * rnd.uniform(-0.12, 0.12), c - d * w * 0.46 - (0, 0, h * rnd.uniform(0.9, 1)) + side * rnd.uniform(-0.12, 0.12)]
        g.append(Geo(q + q, [(0, 1, 2, 3), (7, 6, 5, 4)], rnd.choice(("white", "red", "fabric", "paper", "bone", "yellow", "trim")), 40, 0.0))
    return join(g)


def flats(w, dp, ns, rnd, mat, lit=0.38, sh=SH, p=1.42, ledge=0.05, frame="white", top=0.38, foot=0.0):
    """Block of flats: four fronts, parapet, roof. Origin in the middle of the foot; foot = height of the blind part below the windows."""
    c = rrect(w, dp)
    g = [Geo([(x, y, -foot) for x, y in c] + [(x, y, 0) for x, y in c], [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], mat, 40, 0.2)] if foot else []
    for n, half, ln in (((0, -1, 0), dp / 2, w), ((1, 0, 0), w / 2, dp), ((0, 1, 0), dp / 2, w), ((-1, 0, 0), w / 2, dp)):
        m = max(1, int(ln / p + 0.3))
        n = np.array(n, float)
        f = wall([row(rnd, m, lit, blank=0.04 if n[1] > -0.5 else 0.40) for _ in range(ns)], ln / m, mat, sh, top=top, frame=frame, ledge=ledge, rnd=rnd)
        g.append(f.xf(aim(n, UP, n * half - np.cross(UP, n) * ln / 2)))
    z = ns * sh + top
    a, b = rrect(w, dp), rrect(w - 0.36, dp - 0.36)
    v = [(x, y, z) for x, y in a] + [(x, y, z) for x, y in b] + [(x, y, z - 0.42) for x, y in b]
    f = [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + [(4 + i, 4 + (i + 1) % 4, 8 + (i + 1) % 4, 8 + i) for i in range(4)]
    g += [Geo(v, f, "bone", 40, 0.4), Geo([(x, y, z - 0.42) for x, y in b], [(0, 1, 2, 3)], "rubber", 40, 0)]
    return join(g)


# --------------------------------------------------------------------------
# the terrace that turns
# --------------------------------------------------------------------------
def ring():
    rnd = random.Random(51)
    n = 32
    steel = ("metal", "metal", "bone", "metal", "rust", "metal", "metal", "wood")
    sof = shingles(SOFFIT, n, 3, 0, 0.03, steel, over=0.02, wear=0.3)
    g = [sof]
    # rows of lights under the rim
    ln = math.dist(SOFFIT[-1], RIM)
    lean = math.degrees(math.atan2(RIM[0] - SOFFIT[-1][0], RIM[1] - SOFFIT[-1][1]))
    nb = 72
    p = TAU * SOFFIT[-1][0] / nb
    for i in range(12):
        w = wall([row(rnd, 6, 0.62, 0.10, 0.06, 0)], p, "paper" if i % 4 else "bone", ln, 1.20, 0.62, 0.40, 0.12, "trim", rnd=rnd)
        g.append(bend(w, SOFFIT[-1][0], SOFFIT[-1][1], lean, TAU * i / 12))
    for i in range(24):
        a = TAU * i / 24
        q = [(SOFFIT[-1][0] - 0.5, SOFFIT[-1][1] - 0.08), (SOFFIT[-1][0] + 0.12, SOFFIT[-1][1] - 0.13), (22.98, -0.52), (22.60, -0.44)]
        g.append(plate(q, 0.16, 0.0, mat="metal", wear=0.5).xf(R("z", math.degrees(a)), R("x", 90), T(0, 0, -0.08)))
    # rim
    g.append(lathe([(22.66, -0.54), (22.98, -0.46), (23.0, -0.40), (23.0, -0.08), (22.92, 0.0), (22.2, 0.02)], 72, "metal", caps=NO, ang=35, wear=0.6))
    for i in range(48):
        a = TAU * (i + 0.5) / 48
        g.append(place(stud(0.13, 0.11, "light_rear" if i % 3 == 0 else "light_front", 7), polar(23.0, a, -0.24), polar(1, a, 0)))
    g.append(lr.ring_roof(random.Random(1066)))
    g.append(lathe([(18.95, 2.42), (18.95, -2.10)], 64, "metal", caps=NO, wear=0))
    # the fronts
    for i in range(24):
        g.append(bend(section(i, rnd), RR, 0.02, LEAN, TAU * i / 24))
    lr.SOLID["ring"].clear()
    rnd = random.Random(77)
    for a, w, dp, h, low in lr.SHEDS:  # backs to the parapet, windows to the lane
        M = T(*polar(lr.PARK - dp * (0.5 if w else 1), rad(a), lr.ROOF)) @ R("z", a + 90 + rnd.uniform(-3, 3))
        if w:
            g.append(shack(w, dp, h, rnd, low=low).xf(M))
            lr.solid("ring", lr.crate(-w / 2, w / 2, -dp / 2, dp / 2, h, low), M)
        else:
            g.append(tank(dp, h, 12, rnd.choice(("metal", "rust")), 0.55).xf(M))
            lr.solid("ring", lr.post(dp, 0.55 + h, 6), M)
        for q in (-1, 1):  # nobody stops dead at a corner
            p, back = (M @ np.array((q * x, y, 0.0, 1.0)) for x, y in (((w / 2, dp / 2), (w / 2, -dp / 2)) if w else ((dp * 0.75, dp * 0.70), (dp * 0.75, -dp * 0.95))))
            seen, hard = lr.wedge(p, polar(21.6, math.atan2(p[1], p[0]) + q * rad(5.1 if w else 4.6), lr.ROOF), back)
            g.append(seen)
            lr.solid("ring", hard)
        g.append(aerial(rnd.uniform(1.4, 2.4), 0.6, rnd).xf(T(*polar(21.5, rad(a + 5.5), lr.ROOF))))
    for a0, a1 in ((47, 69), (208, 217), (262, 272), (321, 333)):  # washing over the parapet
        p, q = polar(21.5, rad(a0 + 5), lr.ROOF + 1.45), polar(21.5, rad(a1 - 4), lr.ROOF + 1.55)
        g.append(washing(p, q, rnd, max(3, int((a1 - a0) / 2.6)), 0.22))
        g += [tube([e - (0, 0, 1.6), e + (0, 0, 0.05)], 0.035, 3, mat="metal", caps=False) for e in (p, q)]
    g.append(letters(sof))
    return g


KINDS = ("dash", "brick", "panel", "grey", "tin", "brick", "dash", "ruin", "panel", "grey", "brick", "tin",
         "dash", "panel", "grey", "dash", "tin", "brick", "grey", "panel", "dash", "tin", "brick", "panel")
SKIN = {"dash": "paper", "brick": "wood", "panel": "bone", "tin": "metal", "ruin": "paper", "grey": "fabric"}


def section(i, rnd):
    """Four bays of the ring, flat: x right, y up, z out."""
    kind = KINDS[i]
    p = TAU * RR / NB
    w = 4 * p
    out, top = rnd.choice((0.0, 0.0, 0.14, -0.10, 0.20)), rnd.choice((0.30, 0.30, 0.42, 0.24))  # parapets: about as high as ring_col has them
    H = 2 * RS + top
    mat = SKIN[kind]
    g = []
    if kind == "ruin":
        return ruin(w, p, rnd)
    rows = [row(rnd, 4, 0.42), row(rnd, 4, 0.46)]
    if kind == "tin":
        rows = [row(rnd, 4, 0.40, 0.15, 0.2), row(rnd, 4, 0.40, 0.15, 0.25)]
    g.append(wall(rows, p, mat, RS, 0.62, 0.66, 0.34, 0.12, "white", top, 0.05 if kind in ("brick", "dash", "grey") else 0, rnd))
    if kind == "tin":
        for x in np.arange(0.12, w, p / 3.0):
            f = (x % p) / p
            if f < 0.24 or f > 0.76:
                g.append(slab(x - 0.025, x + 0.025, 0, H, 0, 0.035, "metal", 0.4))
    g += [course(-0.02, w + 0.02, H - 0.12, H, -0.05, 0.10, "bone" if kind != "tin" else "metal"), course(0, w, RS - 0.05, RS + 0.05, 0, 0.04, "bone") if kind in ("dash", "grey") else None]
    # returns, back of the parapet
    v = [(x, y, z) for x in (0, w / 2, w) for y, z in ((0, 0), (H, 0), (H, -0.22), (0, -0.45), (H - 0.75, -0.30))]
    g.append(Geo(v, [(0, 1, 2, 3), (13, 12, 11, 10), (1, 6, 7, 2), (6, 11, 12, 7), (2, 7, 9, 4), (7, 12, 14, 9)], mat, 40, 0.3))
    if kind == "panel":
        g.append(balcony(0.10, w - 0.10, RS, rnd))
    r, wide, up = lr.FILLET  # tar in the corner between the roof and the parapet
    y1, z1 = unbend(r, lr.ROOF + 0.012, RR, 0.02, LEAN)
    y0 = min(unbend(r + wide, lr.ROOF + up, RR, 0.02, LEAN)[0], H - 0.05)
    xs = (0, w / 2, w)
    g.append(Geo([(x, y, z) for x in xs for y, z in ((y0, -0.225), (y1, z1 - out), (y1 - 0.08, -0.25))], [(0, 3, 4, 1), (3, 6, 7, 4), (0, 1, 2), (8, 7, 6)], ("bone", "metal", "paper")[i % 3], 40, 0.0))
    # downpipe
    x = 0.11
    g.append(tube([(x, H - 0.05, 0.0), (x, H - 0.24, 0.11), (x, 0.24, 0.09), (x + 0.1, 0.05, 0.22)], 0.05, 5, mat=rnd.choice(("trim", "rust", "trim")), caps=False))
    # dishes and boxes on the wall
    for b, s in rnd.sample([(b, s) for b in (1, 2, 3) for s in (0, 1, 1)], rnd.choice((1, 2, 2, 3))):
        g.append(place(dish(rnd.uniform(0.27, 0.36)), (b * p + rnd.uniform(-0.05, 0.05), s * RS + rnd.uniform(0.62, 0.95), 0.0 if kind != "panel" or s else 0.0), unit((rnd.uniform(-0.6, 0.6), 0.45, 1.0)), (0, 1, 0)))
    if rnd.random() < 0.5:
        b = rnd.randrange(1, 4)
        g += [slab(b * p - 0.26, b * p + 0.26, 0.10, 0.50, 0, 0.26, "bone", 0.4),
              lathe([(0.15, 0.0), (0.14, 0.012), (0.0, 0.004)], 9, "trim", caps=NO, wear=0).move(b * p, 0.30, 0.262)]
    return join(g).move(0, 0, out)


def unbend(r, z, r0, z0, lean):
    """Where on the flat drawing (up, out) a point ends up at that radius and height after bend()."""
    c, s = math.cos(rad(lean)), math.sin(rad(lean))
    return (r - r0) * s + (z - z0) * c, (r - r0) * c - (z - z0) * s


def balcony(x0, x1, y, rnd):
    g = [course(x0, x1, y - 0.10, y, 0, 0.66, "bone")]
    n = 2
    for i in range(n):
        a, b = lerp(x0, x1, i / n) + 0.03, lerp(x0, x1, (i + 1) / n) - 0.03
        m = rnd.choice(("red", "yellow", "fabric", "bone", "metal"))
        v = [(a, y - 0.12, 0.62), (b, y - 0.12, 0.62), (b, y + 0.46, 0.62), (a, y + 0.46, 0.62)]
        v += [(x, y_, z + 0.05) for x, y_, z in v]
        g.append(Geo(v, [(4, 5, 6, 7), (3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, 40, 0.4))
        if rnd.random() < 0.7:
            q0, q1 = np.array((a + 0.1, y + 0.98, 0.50)), np.array((b - 0.1, y + 0.98, 0.50))
            wash = washing((q0[0], -q0[2], q0[1]), (q1[0], -q1[2], q1[1]), rnd, 3, 0.05)
            g.append(wash.xf(R("x", -90)))
    for x in (x0 + 0.05, (x0 + x1) / 2, x1 - 0.05):
        g.append(slab(x - 0.03, x + 0.03, y, y + RS - 0.02, 0.58, 0.64, "metal", 0.4))
    return join(g)


def ruin(w, p, rnd):
    """The front has come off: two floors of somebody's wallpaper."""
    g = [quad(0, w, -0.02, 2 * RS, -1.5, "trim")]
    for s in range(2):
        y = s * RS
        for i, m in enumerate(rnd.sample(("red", "paper", "yellow", "bone", "fabric", "wood"), 3)):
            a, b = w * i / 3, w * (i + 1) / 3
            g.append(quad(a, b, y, y + RS, -1.45, m))
            if i:
                g.append(Geo([(a, y, -1.45), (a, y, -0.05 - 0.4 * rnd.random()), (a, y + RS, -0.1 - 0.5 * rnd.random()), (a, y + RS, -1.45)] * 2, [(0, 1, 2, 3), (7, 6, 5, 4)], m, 40, 0.0))
        xs = np.linspace(0, w, 8)
        zf = [-0.02 - 0.5 * rnd.random() for _ in xs]
        for yy, m in ((y, "bone"), (y + RS - (0.09 if s == 0 else 0.17), "bone")):
            v = [(x, yy + q, z) for x, z in zip(xs, zf) for q in (0.0, 0.10)] + [(x, yy + q, -1.45) for x in xs for q in (0.0, 0.10)]
            f = []
            for j in range(7):
                a, b = 2 * j, 2 * j + 2
                f += [(a, b, b + 1, a + 1), (a + 1, b + 1, b + 17, a + 17), (a, a + 16, b + 16, b)]
            g.append(Geo(v, f, m, 40, 0.5))
        for _ in range(6):
            x = rnd.uniform(0.1, w - 0.1)
            g.append(tube([(x, y + RS - 0.05, -0.4), (x + rnd.uniform(-0.1, 0.1), y + RS - 0.05, 0.15), (x + rnd.uniform(-0.2, 0.2), y + RS - rnd.uniform(0.1, 0.5), rnd.uniform(0.2, 0.45))], 0.016, 3, mat="rust", caps=False))
    y0 = unbend(21.62, lr.ROOF, RR, 0.02, LEAN)  # what keeps people from walking off up there
    for t, m in ((0.05, "yellow"), (0.23, "wood")):
        g.append(course(0, w, y0[0] + t, y0[0] + t + 0.13, y0[1] - 0.02, y0[1] + 0.03, m))
    g += [slab(0.5, 1.1, 0.10, 0.95, -1.45, -1.40, "white", 0.2), slab(w * 0.5, w * 0.5 + 0.9, RS + 0.1, RS + 0.45, -1.4, -0.75, "red", 0.3),
          slab(w * 0.5, w * 0.5 + 0.9, RS + 0.45, RS + 0.75, -1.4, -1.2, "red", 0.3), tube([(w * 0.8, 2 * RS, -0.8), (w * 0.8, 2 * RS - 0.35, -0.8)], 0.012, 3, mat="trim", caps=False),
          ball(0.09, 6, 4, "light_front").move(w * 0.8, 2 * RS - 0.42, -0.8)]
    return join(g)


SLOGANS = ("RENT DUE", "NO PETS", "RENT DUE", "NO REFUNDS", "RENT DUE", "NO BALL GAMES", "RENT DUE", "NO SMOKING")


def letters(sof):
    """House rules painted round the underside of the ring, to be read from outside looking up."""
    ref = Ref(sof)
    (r0, z0), (r1, z1) = SOFFIT[0], SOFFIT[-1]
    rm = (r0 + r1) / 2
    words = [flat(text(s, 2.45, 0.02, "yellow", 2)) for s in SLOGANS]
    spans = [(w.bounds()[1][0] - w.bounds()[0][0]) / rm for w in words]
    gap = (TAU - sum(spans)) / len(words)
    g, a = [], math.radians(90) - spans[0] / 2
    for w, s in zip(words, spans):
        v = w.v - (w.bounds()[0] + w.bounds()[1]) / 2
        out = np.empty_like(v)
        for i, (x, y, _) in enumerate(v):
            q = a + s / 2 + x / rm
            h = ref.ray(polar(rm + y, q, -4.0), UP)
            out[i] = h[0] + h[1] * 0.035
        w = w.copy()
        w.v = out
        g.append(w.wear(-1.0))
        a += s + gap
    return join(g)


# --------------------------------------------------------------------------
# the estate on top
# --------------------------------------------------------------------------
IR, IP = 16.8, TAU * 16.8 / 72  # inner terrace: radius, bay

BLOCKS = [  # x, y, width, depth, storeys above the terrace, turn, material
    (-2.6, -1.4, 8.6, 7.0, 5, 6, "paper"),
    (3.9, 7.2, 10.2, 4.2, 3, -8, "bone"),
    (7.7, -3.4, 6.0, 6.0, 4, 24, "wood"),
    (-9.0, 5.0, 7.2, 4.4, 3, 58, "fabric"),
    (1.2, -9.4, 8.6, 4.2, 3, -5, "wood"),
]
FOOT = 2.3


def terrace(kind, nb, ns, rnd, pitched=False, dp=3.3, no=0, hard=None):
    """Six bays of the inner terrace, flat: x right, y up from the deck, z out. hard: gets what is solid on its roof, just as flat."""
    own = random.Random(300 + no)
    w, y0 = nb * IP, 1.15
    top = 0.0 if pitched else rnd.choice((0.28, 0.42, 0.55))
    H = y0 + ns * SH + top
    mat = SKIN[kind]
    xs = np.linspace(0, w, nb // 2 + 1)
    m = len(xs)
    g = [Geo([(x, y, 0) for y in (0, y0) for x in xs], [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], mat, 40, 0.2),
         wall([row(rnd, nb, 0.40) for _ in range(ns)], IP, mat, SH, top=top, ledge=0.05 if kind != "panel" else 0, rnd=rnd).move(0, y0, 0)]
    end = ((0, 0), (H, 0), (H, -dp), (0, -dp)) if pitched else ((0, 0), (H, 0), (H, -0.2), (H - 0.36, -0.2), (H - 0.36, -dp), (0, -dp))
    e = len(end)
    g.append(Geo([(x, y, z) for x in (0, w) for y, z in end], [tuple(range(e)), tuple(range(e, 2 * e))[::-1]], mat, 40, 0.3))
    g.append(Geo([(x, y, -dp) for y in (0, H if pitched else H - 0.36) for x in xs], [(i, m + i, m + i + 1, i + 1) for i in range(m - 1)], mat, 40, 0.3))  # back
    if pitched:
        # planed off where the cars drive: the same two edges as in landlord_col.py
        eo, ei = (unbend(r, {1: 5.16, 2: 6.42}[ns], IR, DECK, -5) for r in (15.70, 14.60))
        lo, li = (H - 0.08, 0.20), (H - 0.08, -dp - 0.2)
        for i in range(m - 1):
            a, b = xs[i] - (0.12 if i == 0 else 0), xs[i + 1] + (0.12 if i == m - 2 else 0)
            v = [(x, y, z) for x in (a, b) for y, z in (lo, eo, ei, li)]
            g.append(Geo(v, [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (4, 0, 3, 7)], "trim", 40, 0.2))
        g.append(Geo([(x, y, z) for x in (0, w) for y, z in ((H, 0), (eo[0] - 0.04, eo[1]), (ei[0] - 0.04, ei[1]), (H, -dp))], [(0, 1, 2, 3), (7, 6, 5, 4)], mat, 40, 0.2))
        ec = unbend(13.35, {1: 4.80, 2: 6.06}[ns], IR, DECK, -5)  # and from there planks on a frame, down to the inner edge
        for p, q in ((eo, ei), (ei, ec)):
            d = np.array(q) - p
            ln = float(np.linalg.norm(d))
            C = np.eye(4)
            C[:3, 1], C[:3, 2], C[:3, 3] = (0, d[0] / ln, d[1] / ln), (0, -d[1] / ln, d[0] / ln), (0, p[0], p[1])
            g.append(lr.crown(w, ln, own).xf(C))
        q = [(x, y, z) for x in (-0.12, w + 0.12) for y, z in (ei, ec, li)]
        g.append(Geo(q, [(1, 4, 5, 2), (0, 1, 2), (5, 4, 3)], "wood", 40, 0.2))
        g += [lr.slope_lights(w, lo, eo, own), lr.slope_lights(w, ec, ei, own, (1, 2) if no == 1 else (0, 1, 2, 3))]  # not under the ramps of house 1
        for x in (0.05, w / 2, w - 0.05) if nb > 4 else (w / 2,):
            rnd.uniform(0, 1), rnd.uniform(0, 1)  # as many as it took once, so that everything after it stays as it was
            y0, y1 = H - 0.42, H + 1.40
            C = T(x, y0, -0.12) @ R("x", -90)  # at the eaves: the ridge is where people drive
            g.append(chimney_stack(own, 0.74, 0.46, y1 - y0).xf(C))
            hard.append(lr.crate(-0.37, 0.37, -0.23, 0.23, y1 - y0 + 0.05).xf(C))
    else:
        v = [(x, y, z) for x in xs for y, z in ((H, 0), (H, -0.2), (H - 0.36, -0.2), (H - 0.36, -dp))]
        f, fm = [], []
        for i in range(m - 1):
            a, b = 4 * i, 4 * i + 4
            f += [(a, b, b + 1, a + 1), (a + 1, b + 1, b + 2, a + 2), (a + 2, b + 2, b + 3, a + 3)]
            fm += ["bone", "bone", "rubber"]
        q = Geo(v, f, "bone", 40, 0.4)
        q.m = fm
        g.append(q)
        if no not in (5, 7, 11):  # those lie under the gangways
            g.append(lr.row_roof(no, w, own).xf(T(0, H - 0.36, 0), R("x", -90)))
            g.append(Geo([(x, y, z) for x in xs for y, z in ((H - 0.08, -0.205), (H - 0.35, -0.62))], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(m - 1)], "bone" if no % 2 else "metal", 40, 0.0))
        if no != 7:
            v = [(x, y, z) for x in xs for y, z in ((H - 0.36, -0.65), (H, -0.2), (H - 0.06, 0.0), (H - 0.6, 0.03))]
            hard.append(Geo(v, [(4 * i + j, 4 * i + j + 1, 4 * i + 5 + j, 4 * i + 4 + j) for i in range(m - 1) for j in range(3)] + [(3, 2, 1, 0), tuple(4 * m - 4 + j for j in range(4))], "collision"))
    return join(g)


def chimney_stack(rnd, w, d, h):
    g = [box(w, d, h, 0, mat="wood", at=(0, 0, h / 2)), box(w + 0.09, d + 0.09, 0.09, 0, mat="wood", at=(0, 0, h - 0.24)), box(w + 0.14, d + 0.14, 0.10, 0, mat="bone", at=(0, 0, h))]
    for x in (-0.23, 0.0, 0.23):
        q = rnd.uniform(0.24, 0.40)
        g.append(lathe([(0.095, h), (0.075, h + q), (0.05, h + q)], 6, "rust", caps=NO, wear=0.3).move(x, 0, 0))
    return join(g)


def factory_chimney():
    """Boiler-house stack, out of true."""
    g = [lathe([(1.12, 0), (1.06, 0.5), (0.70, 9.2), (0.82, 9.35), (0.84, 9.75), (0.72, 9.9), (0.56, 9.9), (0.52, 9.2)], 14, "wood", caps=NO, ang=40, wear=0.5)]
    for z, r in ((3.1, 0.97), (5.4, 0.876), (7.5, 0.79)):
        g.append(hoop(r, 0.13, 0.04, 14, "rust", 0.5).move(0, 0, z))
    for i in range(13):
        z = 1.0 + i * 0.64
        r = lerp(1.06, 0.70, (z - 0.5) / 8.7)
        g.append(tube([(-0.16, -r + 0.02, z), (-0.16, -r - 0.14, z), (0.16, -r - 0.14, z), (0.16, -r + 0.02, z)], 0.02, 3, mat="metal", caps=False))
    return join(g)


def tank(r, h, n=12, mat="metal", legs=0.7):
    """Water tank on a stand."""
    g = [lathe([(0, 0), (r, 0), (r, h * 0.33), (r * 1.03, h * 0.35), (r, h * 0.37), (r, h * 0.66), (r * 1.03, h * 0.68), (r, h * 0.70), (r, h), (r * 0.5, h + r * 0.22), (0, h + r * 0.27)],
               n, mat, caps=NO, ang=40, wear=0.4).move(0, 0, legs)]
    for i in range(4):
        a = TAU * (i + 0.5) / 4
        g.append(tube([(r * 0.85 * math.cos(a), r * 0.85 * math.sin(a), 0), (r * 0.8 * math.cos(a), r * 0.8 * math.sin(a), legs)], 0.05, 4, mat="metal", caps=False))
    return join(g)


def scaffold(w, h, dp=0.9, nx=4):
    """Work suspended. Local: x along the wall, y away from it, z up."""
    P = lambda *p: tube(p, 0.028, 3, mat="metal", caps=False, wear=0.2)
    g = []
    xs = np.linspace(0, w, nx + 1)
    lv = np.arange(0, h + 0.1, 1.25)
    for x in xs:
        for y in (0.12, dp):
            g.append(P((x, y, 0), (x, y, h + 0.35)))
    for i, z in enumerate(lv[1:]):
        g += [P((-0.25, y, z), (w + 0.25, y, z)) for y in (0.12, dp)] + [P((-0.25, dp, z + 0.5), (w + 0.25, dp, z + 0.5))] + [P((x, 0.0, z), (x, dp + 0.2, z)) for x in xs[::2]]
        a = w * (0.0 if i % 2 else 0.3)
        g.append(box(w * 0.7, dp * 0.7, 0.05, 0, mat="wood", at=(a + w * 0.35, dp * 0.55, z + 0.05), wear=0.2))
    for i in range(nx):
        g.append(P((xs[i], dp, lv[i % len(lv)]), (xs[i + 1], dp, lv[min(len(lv) - 1, i + 2)])))
    # a tarpaulin that has come loose
    for x0, x1, z0, z1, sl in ((0.0, w * 0.5, h * 0.42, h + 0.3, 0.0), (w * 0.52, w, h * 0.70, h + 0.25, 0.5)):
        q = grid(lambda u, v, x0=x0, x1=x1, z0=z0, z1=z1, sl=sl: (lerp(x0, x1, u), dp + 0.06 + 0.10 * math.sin(u * 9 + v * 3) * (1 - v) + sl * (1 - v) ** 2, lerp(z0 + 0.5 * u * sl, z1 - 0.12 * math.sin(u * PI), v)), 6, 3, "fabric")
        g.append(thicken(q, 0.01))
    return join(g)


def stairs(flights, w=2.0, h=SH, dp=0.7):
    """Fire escape: zigzag flights. x along the wall, y away from it, z up."""
    g = []
    for i in range(flights):
        a, b = ((0, w) if i % 2 == 0 else (w, 0))
        z = i * h
        pr = [(-dp / 2, -0.03), (dp / 2, -0.03), (dp / 2, 0.03), (-dp / 2, 0.03)]
        g.append(sweep([(a, dp * 0.55, z), (b, dp * 0.55, z + h)], pr, mat="metal", caps=False, wear=0.4))
        g.append(box(0.75, dp, 0.06, 0, mat="metal", at=(b + (0.36 if b else -0.36), dp * 0.55, z + h), wear=0.4))
        g += [tube([(a, dp * 1.05, z + 0.45), (b, dp * 1.05, z + h + 0.45), (b + (0.7 if b else -0.7), dp * 1.05, z + h + 0.45)], 0.02, 3, mat="metal", caps=False)]
        g += [tube([(lerp(a, b, t), dp * 1.05, z + h * t), (lerp(a, b, t), dp * 1.05, z + h * t + 0.45)], 0.015, 3, mat="metal", caps=False) for t in (0.0, 0.5, 1.0)]
    return join(g)


def estate(rnd):
    g = []
    lr.SOLID["hull"].clear()
    own = random.Random(88)
    kinds = ("grey", "brick", "dash", "grey", "brick", "dash", "brick", "dash", "tin", "brick", "dash", "panel")
    for i, kd in enumerate(kinds):
        if i in (4, 9):  # way through: sheds and bins
            for j in range(3):
                a = TAU * (i + 0.2 + 0.3 * j) / 12
                g.append(shack(rnd.uniform(1.6, 2.4), rnd.uniform(1.5, 2.0), rnd.uniform(1.6, 2.6), rnd).xf(T(*polar(min(rnd.uniform(15.2, 16.4), 15.75), a, DECK)), R("z", math.degrees(a) - 90 + rnd.uniform(-12, 12))))
            continue
        hard = []
        house, off = terrace(kd, 6, (2, 1, 2, 2, 0, 1, 2, 1, 2, 0, 2, 1)[i], rnd, kd == "brick", no=i, hard=hard), rnd.uniform(-0.2, 0.2)
        g.append(bend(house.move(0.03, 0, off), IR, DECK, -5, TAU * i / 12))
        for q in hard:
            lr.solid("hull", bend(q.move(0.03, 0, off), IR, DECK, -5, TAU * i / 12))
    # on and off the lower of the pitched roofs; heights as in landlord_col.ROW
    q = random.Random(41)
    g += [lr.boards(30.0, 37.5, (5.385, 5.495, 5.587), (4.91, 5.16, 5.08), (4.38, 5.04), q), lr.boards(60.0, 52.5, (5.525, 5.635, 5.727), (4.89, 5.16, 5.08), (4.38, 5.04), q)]
    tops = []
    for x, y, w, d, ns, t, m in BLOCKS:
        f = FOOT + (SH if ns == 5 else 0)
        M = T(x, y, DECK + f) @ R("z", t)
        g.append(flats(w, d, ns, rnd, m, foot=f).xf(M))
        tops.append(M @ T(0, 0, ns * SH + 0.38 - 0.42))
        lr.solid("hull", lr.solid_parapet(w, d), tops[-1])
    tw, sl, bk, lf, rr = tops
    # tower: lift room, tank, name in lights, scaffold, fire stairs
    g += [box(2.6, 2.2, 1.5, 0, mat="paper", at=(-1.6, -1.2, 0.75), wear=0.3).xf(tw), box(0.9, 0.06, 1.1, 0, mat="trim", at=(-1.6, -0.08, 0.55)).xf(tw),
          tank(0.95, 1.5, 12, "rust", 1.0).xf(tw @ T(2.2, -1.6, 0)), dish(1.35, 28).xf(tw @ T(-1.6, -1.2, 1.5) @ R("z", 20) @ R("x", 38))]
    for j, c in enumerate("SEA VIEW"):
        if c == " ":
            continue
        x = 3.55 - j * 1.01
        m = tw @ T(x, 3.35, 1.25) @ R("y", 0 if j != 5 else 14) @ T(0, 0, 0 if j != 5 else -0.12)
        t = text(c, 1.55, 0.16, "light_rear" if j != 6 else "trim", 1)
        g.append(t.xf(m, R("z", 180), R("x", 90)))
        g += [tube([(q, 0.0, -1.0), (q, 0.0, 0.62)], 0.022, 3, mat="metal", caps=False).xf(m) for q in (-0.22, 0.22)]
    g += [tube([(-3.9, 3.28, z), (3.9, 3.28, z)], 0.03, 3, mat="metal", caps=False).xf(tw) for z in (0.62, 1.88)]
    H = 6 * SH
    g.append(scaffold(4.2, H - 1.0).xf(tw @ T(4.3, 0.9, 0.0 - H + 0.3) @ R("z", -90) @ T(-1.0, 0, 0)))
    g.append(stairs(5).xf(tw @ T(-4.3, -1.4, -H + 0.3) @ R("z", 90)))
    # the slab's hoarding
    bw, bh, bz = 8.6, 2.45, 0.95
    B = sl @ T(0.3, 1.55, 0)
    g += [box(bw, 0.14, bh, 0.03, 1, "white", at=(0, 0, bz + bh / 2), wear=0.3).xf(B)]
    for s, x, z, sz, m in (("LUXURY FLATS", 0, bz + 1.55, 1.12, "red"), ("SOME WITH FLOORS", 0, bz + 0.58, 0.70, "trim")):
        g.append(flat(text(s, sz, 0.02, m, 2)).wear(-1.0).xf(B @ T(x, 0.075, z), R("z", 180), R("x", 90)))
    for x in np.linspace(-bw / 2 + 0.6, bw / 2 - 0.6, 5):
        g += [square_leg((x, -0.12, 0), (x, -0.12, bz + bh - 0.1), 0.10).xf(B), square_leg((x, -0.15, bz + bh * 0.7), (x, -1.5, 0.0), 0.07).xf(B)]
        g += [tube([(x, 0.05, bz + bh), (x, 0.55, bz + bh + 0.32), (x, 0.85, bz + bh + 0.22)], 0.025, 3, mat="metal", caps=False).xf(B),
              box(0.42, 0.22, 0.10, 0, mat="trim", at=(x, 0.90, bz + bh + 0.20)).xf(B), box(0.34, 0.16, 0.02, 0, mat="light_front", at=(x, 0.90, bz + bh + 0.145)).xf(B)]
    # roofs
    g += [shack(2.2, 1.8, 1.5, rnd).xf(bk @ T(-1.2, 0.8, 0)), tank(0.8, 1.2, 12, "metal", 0.8).xf(bk @ T(-1.75, -1.75, 0)), shack(2.6, 2.0, 1.7, rnd).xf(lf @ T(2.0, 0, 0) @ R("z", 180)),
          shack(1.8, 1.6, 1.4, rnd).xf(rr @ T(-3.15, 0, 0)), box(1.5, 1.2, 0.9, 0.05, 1, "metal", at=(3.25, 0.2, 0.55)).xf(rr), dish(0.95, 24).xf(lf @ T(-2.45, 0.3, 0.0) @ R("x", 42))]
    g += [lr.to_let(4.9, 1.45).xf(bk @ T(2.62, 0, 0.40) @ R("z", -90)), lr.greenhouse(1.9, 1.3, 1.15, own).xf(lf @ T(-0.35, -0.6, 0)), lr.pitch(4.3, 3.5).xf(rr @ T(0.12, 0, 0)),
          lr.tub().xf(tw @ T(2.7, 1.3, 0)), lr.lay(1.35, 4.05, 0.05, 2.75, 0.012, "wood").xf(tw), lr.lay(-4.0, -1.0, 0.2, 2.9, 0.010, "bone").xf(tw)]
    for M, x, y, w, d, lit in ((tw, -2.5, 1.5, 2.3, 1.2, "LLD/LDL"), (sl, -3.5, -1.0, 2.3, 1.2, "LLD/LLL"), (sl, -0.7, -1.0, 2.3, 1.2, "DDL/DLD"), (sl, 2.1, -1.0, 2.3, 1.2, "LDL/LLD"), (bk, 0.55, 1.95, 1.9, 1.1, "LL/DL"),
                               (lf, -0.35, 1.25, 1.7, 1.0, "LD/LL")):
        g.append(lr.lantern(w, d, lit).xf(M @ T(x, y, 0)))
    for M, x, y, t in ((tw, 0.65, -2.5, 0), (sl, 4.2, -1.1, 90), (bk, 0.75, -1.9, 90), (tw, -3.5, -2.4, 90)):
        g.append(condenser(rnd).xf(M @ T(x, y, 0) @ R("z", t)))
        lr.solid("hull", lr.crate(-0.62, 0.62, -0.42, 0.42, 0.62), M @ T(x, y, 0) @ R("z", t))
    for M, x, y in ((tw, 0.4, -0.7), (sl, -4.6, 0.3), (sl, 0.8, 0.3), (bk, 1.9, 0.6), (lf, -1.5, -1.6), (lf, 3.2, 1.6), (rr, -1.7, -1.8 + 0.1), (rr, 2.45, 1.6), (tw, 3.9, -2.9)):
        g.append(lr.cowl(own.uniform(0.45, 0.7), own.uniform(0.10, 0.15), own.choice(("metal", "rust", "bone"))).xf(M @ T(x, y, 0)))
    for M, x, y, sx, sy, m in ((tw, 0.0, -0.6, 0.9, 0.7, "glass"), (sl, 0.5, 0.35, 1.5, 0.35, "glass"), (bk, 1.6, 0.1, 0.7, 1.1, "glass"), (lf, -2.6, -1.3, 0.7, 0.5, "glass"), (rr, 2.0, -1.4, 0.9, 0.35, "glass"),
                               (tw, -3.3, 0.0, 0.7, 0.9, "fabric"), (sl, -2.0, 0.2, 1.1, 0.5, "fabric"), (bk, 0.4, -0.5, 1.0, 0.7, "bone"), (lf, 1.0, 1.4, 1.3, 0.45, "metal"), (tw, 1.0, -1.5, 0.8, 0.6, "bone")):
        g.append(lr.blob(sx, sy, m, own, 0.012 if m == "glass" else 0.006).xf(M @ T(x, y, 0)))
    # and what of that is solid; the lift room and the rest of the boxes are in landlord_col.py
    H4 = np.eye(4)
    for M, q in ((bk, lr.post(0.8, 2.0, 6).move(-1.75, -1.75, 0)), (tw, lr.post(0.95, 0.5, 6).move(2.7, 1.3, 0)), (tw, lr.crate(-4.1, 4.1, 3.24, 3.44, 2.02, z=0.2)),
                 (bk, lr.crate(2.54, 2.70, -2.45, 2.45, 1.85, z=0.2)), (lf, lr.crate(-1.3, 0.6, -1.25, 0.05, 0.80)),
                 (lf, box(1.5, 1.5, 0.30, mat="collision", at=(0, 0, 0.52)).xf(T(-2.45, 0.3, 0) @ R("x", 42))), (tw, box(2.2, 2.2, 0.40, mat="collision", at=(0, 0, 0.74)).xf(T(-1.6, -1.2, 1.5) @ R("z", 20) @ R("x", 38)))):
        lr.solid("hull", q, M @ H4)
    for M, spots in ((tw, ((0.2, 0.6), (3.5, 0.4), (-3.7, 1.5), (0.9, -2.9))), (sl, ((-4.2, -1.2), (4.4, 0.6))), (bk, ((0.6, 2.2), (-2.3, -2.3), (2.4, 1.0))), (lf, ((-0.4, -1.4), (3.0, 1.4))), (rr, ((0.0, 1.2), (3.6, -1.2), (-3.9, 1.3)))):
        for x, y in spots:
            g.append(aerial(rnd.uniform(1.3, 2.6), rnd.uniform(0.55, 0.85), rnd).xf(M @ T(x, y, 0)))
    for M, w, d in ((tw, 8.6, 7.0), (sl, 10.2, 4.2), (bk, 6, 6), (lf, 7.2, 4.4), (rr, 8.6, 4.2)):
        for _ in range(4):
            x, y = rnd.uniform(-w / 2 + 0.4, w / 2 - 0.4), rnd.choice((-1, 1)) * (d / 2 - 0.09)
            g.append(dish(rnd.uniform(0.34, 0.5)).xf(M @ T(x, y, 0.42), np.linalg.inv(M @ T(x, y, 0))[:3, :3].tolist() and aim((M[:3, :3].T @ np.array((0.45, 0.72, 0.52))), UP)))
    # the stack, with guys
    c = np.array((-7.4, -8.2, DECK))
    g.append(factory_chimney().xf(T(*c), R("y", -2.2), R("x", 1.4)))
    top = c + (-0.3, -0.2, 8.2)
    g += [tube([top, polar(16.2, a, DECK + 2.5)], 0.02, 3, mat="trim", caps=False) for a in (rad(175), rad(262))]
    # washing between the blocks
    q = lambda M, x, y, z: (M @ np.array((x, y, z, 1.0)))[:3]
    g += [washing(q(tw, 4.3, 2.0, -1.6), q(bk, -2.0, 3.0, -0.4), rnd, 7, 0.5), washing(q(tw, 1.0, 3.5, -3.0), q(sl, -2.0, -2.1, -0.2), rnd, 5, 0.3),
          washing(q(tw, -4.3, 1.5, -2.2), q(lf, 1.0, -2.2, -0.3), rnd, 6, 0.4), washing(q(tw, -1.0, -3.5, -2.4), q(rr, -2.0, 2.1, -0.2), rnd, 6, 0.4)]
    # lights on strings, for a party that nobody came to
    pole = lambda M, x, y, z: tube([q(M, x, y, 0), q(M, x, y, z + 0.04)], 0.035, 3, mat="metal", caps=False)
    g += [pole(tw, 4.0, 2.85, 1.8), pole(tw, 4.0, -0.3, 1.8), pole(lf, 3.3, -1.9, 1.5), pole(rr, 4.0, 1.8, 1.5),
          lr.festoon(q(tw, -0.3, -0.1, 1.5), q(tw, 4.0, 2.85, 1.8), 11, 0.45, own), lr.festoon(q(tw, -0.3, -0.2, 1.5), q(tw, 4.0, -0.3, 1.8), 9, 0.35, own),
          lr.festoon(q(tw, -4.2, 3.2, 0.42), q(lf, 3.3, -1.9, 1.5), 9, 0.5, own), lr.festoon(q(sl, -5.0, -2.0, 0.42), q(lf, 3.4, 2.1, 0.42), 14, 0.9, own),
          lr.festoon(q(tw, 4.2, -3.4, 0.42), q(rr, 4.0, 1.8, 1.5), 13, 0.8, own), lr.festoon(q(rr, -4.2, 2.0, 0.42), c + (0.75, 0.35, 6.4), 12, 0.7, own),
          lr.festoon(q(bk, -2.9, 2.9, 0.42), q(sl, 4.9, -2.0, 0.42), 11, 0.7, own)]
    # the yard: nobody has swept it
    for x, y, sx, sy, m in ((-6.8, 0.6, 1.4, 0.9, "glass"), (4.6, 2.6, 1.7, 0.8, "glass"), (3.2, -6.2, 1.3, 0.5, "glass"), (-3.4, 5.2, 1.6, 1.1, "fabric"), (8.6, -8.6, 1.4, 1.0, "fabric")):
        g.append(lr.blob(sx, sy, m, own, 0.0).move(x, y, DECK + (0.062 if m == "glass" else 0.054)))
    return g


def square_leg(p0, p1, w, mat="metal"):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    return tube([p0, p1], w * 0.7, 4, mat=mat, caps=False, ang=30, wear=0.4)


# --------------------------------------------------------------------------
# the belly
# --------------------------------------------------------------------------
STEEL = ("metal", "bone", "metal", "metal", "rust", "metal", "wood", "metal", "metal")


def zc(r):
    """Height of the inner soffit at radius r."""
    return np.interp(r, [p[0] for p in UNDER_C], [p[1] for p in UNDER_C])


def za(r):
    return np.interp(r, [p[0] for p in UNDER_A], [p[1] for p in UNDER_A])


def soffit_at(r, a):
    """Point and downward normal on the inner or outer soffit."""
    pr = UNDER_C if r < 14.5 else UNDER_A
    return on_prof(pr, (r - pr[0][0]) / (pr[-1][0] - pr[0][0]), a, 0.03)


def under(g, r, a, turn=0.0):
    """Hang something modelled standing up (+Z) on the soffit; its +Y points outwards."""
    p, n = soffit_at(r, a)
    return g.xf(aim(n, (math.cos(a), math.sin(a), 0), p), R("z", turn))


def strip(ln=1.7, on=True):
    """Fluorescent batten."""
    return join(slab(-ln / 2, ln / 2, -0.11, 0.11, 0, 0.06, "bone", 0.3), slab(-ln / 2 + 0.06, ln / 2 - 0.06, -0.045, 0.045, 0.06, 0.13, "light_front" if on else "white", 0))


def arc_pipe(r, a0, a1, rr, mat="metal", drop=0.0, n=5, step=6.0, off=0.06):
    """Pipe along the soffit with both ends bent up into it, and its brackets."""
    m = max(2, int((a1 - a0) / step))
    P = lambda a, o: soffit_at(r, rad(a))[0] - (0, 0, o)
    o = rr + off + drop
    path = [P(a0, -0.3)] + [P(lerp(a0, a1, i / m), o) for i in range(m + 1)] + [P(a1, -0.3)]
    g = [tube(fillet(path, [0] + [rr * 2.6] + [0] * (m - 1) + [rr * 2.6, 0], 2), rr, n, mat=mat, caps=False)]
    for i in range(1, m, 3):
        a = lerp(a0, a1, (i + 0.5) / m)
        g.append(box(0.12, rr * 2.9, o + rr * 0.6, 0, mat="metal", at=(0, 0, 0)).xf(T(*P(a, (o - rr * 0.2) / 2)), R("z", a + 90)))
    return join(g)


def lying_tank(r, ln, mat="metal", n=10):
    """Cylinder along X lying on a surface, strapped down."""
    pr = [(0, -ln / 2), (r * 0.7, -ln / 2 + r * 0.12), (r, -ln / 2 + r * 0.45), (r, ln / 2 - r * 0.45), (r * 0.7, ln / 2 - r * 0.12), (0, ln / 2)]
    g = [lathe(pr, n, mat, caps=NO, ang=50, wear=0.4).xf(T(0, 0, r + 0.08), R("y", 90))]
    for x in (-ln * 0.28, ln * 0.28):
        g.append(hoop(r + 0.02, 0.12, 0, n, "trim", 0.3).xf(T(x, 0, r + 0.08), R("y", 90)))
        g.append(slab(x - 0.12, x + 0.12, -r * 0.8, r * 0.8, 0, r * 0.5, "metal", 0.3))
    return join(g)


def condenser(rnd):
    """Air-conditioning unit, fan down."""
    g = [slab(-0.62, 0.62, -0.42, 0.42, 0, 0.62, "bone", 0.4), lathe([(0.34, 0.0), (0.32, 0.05), (0.28, 0.01), (0, 0.01)], 10, "trim", caps=NO, wear=0.3).move(-0.16, 0, 0.62)]
    for i in range(3):
        g.append(quad(-0.28, 0.28, -0.035, 0.035, 0.64, "metal").xf(T(-0.16, 0, 0), R("z", 60 * i + 15)))
    g += [quad(0.24, 0.54, -0.32, 0.32, 0.625, "trim")]
    return join(g)


def bath():
    """The bathroom floor went. Bottom of a tub coming through, feet first."""
    secs = []
    for z, w, l in ((-0.02, 1.02, 2.10), (0.34, 0.98, 2.02), (0.58, 0.84, 1.80), (0.70, 0.52, 1.35)):
        p = rrect(l, w, w * 0.42, 2)
        secs.append([(x, y, z) for x, y in p])
    g = [loft(secs, mat="white", ang=70, wear=0.3)]
    for x in (-0.62, 0.62):
        for y in (-0.30, 0.30):
            g.append(tube([(x, y, 0.52), (x * 1.12, y * 1.3, 0.70), (x * 1.05, y * 1.25, 0.86)], 0.06, 4, mat="brass", caps=True, scale=[1.2, 0.9, 1.3]))
    g.append(tube(fillet([(-0.55, 0, 0.66), (-0.55, 0, 0.98), (-0.05, 0, 0.98), (-0.05, 0, 1.45)], 0.12, 3), 0.055, 6, mat="copper", caps=False))
    rnd = random.Random(4)
    for i in range(9):
        a = TAU * i / 9
        g.append(box(0.62, 0.12, 0.03, 0, mat="wood", wear=0.2).xf(T(1.22 * math.cos(a), 0.70 * math.sin(a), 0.05), R("z", rnd.uniform(-20, 20)), R("y", rnd.uniform(-22, 22))))
    return join(g)


def garage(sign):
    """Lock-up in the belly behind an up-and-over door: frame, box, lights. sign: 1 front, -1 rear."""
    x, y0, y1 = DOOR_W / 2, DOOR_Y0, DOOR_Y1
    zt = -1.2
    zb = float(zc(11.3)) - 0.42
    c = [(-x, y0), (x, y0), (x, y1), (-x, y1)]
    g = []
    # inside of the box: walls look in, ceiling looks down
    v = [(a, b, z) for z in (zb + 0.1, zt) for a, b in c]
    g.append(Geo(v, [(1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4), (7, 6, 5, 4)], "trim", 40, 0.0))
    for t in (0.2, 0.5, 0.8):
        yy = lerp(y0, y1, t)
        g.append(tube([(-x + 0.05, yy, zb + 0.3), (-x + 0.05, yy, zt - 0.05), (x - 0.05, yy, zt - 0.05), (x - 0.05, yy, zb + 0.3)], 0.10, 4, mat="metal", caps=False, ang=30))
    for t in (0.35, 0.65):
        g.append(strip(4.2).xf(T(0, lerp(y0, y1, t), zt - 0.02), R("x", 180)))
    g += [slab(-0.5, 0.5, 0, 2.2, 0, 0.05, "red", 0.2).xf(aim((0, 1, 0), UP, (1.4, y0 + 0.02, zb + 0.6))), slab(-0.9, 0.9, 0, 1.6, 0, 0.5, "metal", 0.3).xf(aim((0, 1, 0), UP, (-1.4, y0 + 0.02, zb + 0.6)))]
    for xx in (-1.6, 1.6):
        g.append(chain([(xx, (y0 + y1) / 2, zt), (xx, (y0 + y1) / 2, zb + 1.2)], 0.36, 0.045, "metal", 6, 3))
    # frame and stripes
    w, h = 0.46, 0.62
    o = [(-x - w / 2, y0 - w / 2), (x + w / 2, y0 - w / 2), (x + w / 2, y1 + w / 2), (-x - w / 2, y1 + w / 2)]
    g.append(sweep([(a, b, zb + h / 2) for a, b in o], [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], closed=True, mat="metal", ang=30, wear=0.5))
    for (a, b), (c_, d) in ((o[0], o[1]), (o[2], o[3])):
        n = 12
        for i in range(n):
            q0, q1 = lerp(a, c_, (i + 0.08) / n), lerp(a, c_, (i + 0.92) / n)
            s = 0.10 if c_ > a else -0.10
            g.append(Geo([(q0 - s, b - w * 0.42, zb - 0.012), (q1 - s, b - w * 0.42, zb - 0.012), (q1 + s, b + w * 0.42, zb - 0.012), (q0 + s, b + w * 0.42, zb - 0.012)],
                         [(0, 1, 2, 3) if c_ < a else (3, 2, 1, 0)], "yellow" if i % 2 else "trim", 40, 0))
    # soffit round the frame
    a0, a1 = rad(66), rad(114)
    ro, ri = UNDER_C[-1][0], UNDER_C[0][0]
    ou = [polar(ro, a, 0)[:2] for a in np.linspace(a0, a1, 9)] + [polar(ri, a, 0)[:2] for a in np.linspace(a1, a0, 7)]
    f = plate(ou, 0.01, holes=[c], mat="metal", wear=0.2).filter(lambda c_, n: n[2] < -0.5)
    f.v[:, 2] = zc(np.hypot(f.v[:, 0], f.v[:, 1]))
    g.append(f)
    for m in (-1, 1):
        g.append(box(0.5, 0.35, 0.30, 0.05, 1, "yellow", at=(m * (x + 0.2), y1 + 0.55, zb + 0.32)))
        g.append(lathe([(0.17, 0), (0.17, 0.16), (0.10, 0.25), (0, 0.27)], 8, "light_rear", caps=NO, ang=60, wear=0).xf(T(m * (x + 0.2), y1 + 0.55, zb + 0.18), R("x", 180)))
    return join(g).xf(R("z", 0 if sign > 0 else 180))


def door(i):
    """Up-and-over garage door, closed; hinged at its outer edge."""
    x, y0, y1 = DOOR_W / 2 - 0.05, DOOR_Y0 + 0.04, DOOR_Y1 - 0.04
    z = float(zc(11.3)) - 0.42 + 0.06
    m = "red" if i == 1 else "copper"
    n = 15
    pr = []
    for j in range(n):
        a = lerp(-x, x, j / n)
        w = 2 * x / n
        pr += [(a + w * 0.10, 0.0), (a + w * 0.40, 0.0), (a + w * 0.50, 0.075), (a + w * 0.90, 0.075)]
    pr = [(-x, 0.075)] + pr + [(x, 0.075)]
    v = [(p, y, z + q) for y in (y0, (y0 + y1) / 2, y1) for p, q in pr]
    k_ = len(pr)
    f = [(r * k_ + j + 1, r * k_ + j, (r + 1) * k_ + j, (r + 1) * k_ + j + 1) for r in range(2) for j in range(k_ - 1)]
    g = [Geo(v, f, m, 40, 0.4)]
    g.append(Geo([(a, b, z + 0.16) for a, b in ((-x, y0), (x, y0), (x, y1), (-x, y1))], [(0, 1, 2, 3)], "metal", 40, 0.2))
    c = [(-x, y0), (x, y0), (x, y1), (-x, y1)]
    g.append(sweep([(a, b, z + 0.06) for a, b in c], [(-0.09, -0.10), (0.09, -0.10), (0.09, 0.10), (-0.09, 0.10)], closed=True, mat="metal", ang=30, wear=0.5))
    M = T(0.2, (y0 + y1) / 2 + 0.25, z - 0.01) @ R("y", 180) @ R("z", 3)
    g += [plate(rrect(3.0, 1.75, 0.12, 1), 0.05, 0.0, mat="bone", wear=0.5).xf(M), flat(text("13" if i == 1 else "13A", 1.95, 0.02, "trim", 2)).wear(-1.0).xf(M @ T(0, 0, 0.055))]
    g += [stud(0.07, 0.04, "trim").xf(M @ T(a, b, 0.05)) for a in (-1.34, 1.34) for b in (-0.7, 0.7)]
    g += [box(0.9, 0.16, 0.10, 0.02, 1, "metal", at=(0, y0 + 0.45, z - 0.06)), box(0.22, 0.22, 0.05, 0, mat="brass", at=(0, y0 + 0.75, z - 0.02))]
    for q in (-0.75, 0.75):
        g.append(rod((q * x - 0.3, y1 + 0.02, z - 0.04), (q * x + 0.3, y1 + 0.02, z - 0.04), 0.09, 8, "metal"))
    return join(g).xf(R("z", 0 if i == 1 else 180))


def socket():
    g = [lathe([(4.95, -2.6), (4.95, -5.55), (5.12, -5.80), (5.45, -5.98), (5.95, -6.02), (6.10, -5.90), (6.12, -5.72), (6.55, -5.66), (7.55, -5.52), (7.70, -5.40), (7.75, -5.10), (8.35, -4.98)],
               48, "metal", caps=NO, ang=35, wear=0.6),
         lathe([(3.0, -2.6), (4.95, -2.6)], 24, "trim", caps=NO, wear=0)]
    # worn brass bezel, like a door viewer
    g.append(lathe([(5.46, -5.99), (5.52, -6.12), (5.86, -6.13), (5.95, -6.02)], 48, "brass", caps=NO, ang=35, wear=0.8))
    for i in range(24):
        a = TAU * (i + 0.5) / 24
        p = polar(7.05, a, -5.60)
        g.append(place(bolt(0.17, 0.16), p, (0.1 * math.cos(a), 0.1 * math.sin(a), -1)))
    for i in range(6):
        a = rad(90 + 60 * i)
        for s in (-1, 1):
            q = plate([(-0.42, -0.10), (0.30, -0.10), (0.42, 0.14), (0.20, 0.36), (-0.02, 0.36), (-0.42, 0.10)], 0.13, 0.0, mat="metal", wear=0.6)
            M = np.eye(4)
            M[:3, 0], M[:3, 1], M[:3, 2] = (-math.cos(a), -math.sin(a), 0), (0, 0, -1), np.cross((-math.cos(a), -math.sin(a), 0), (0, 0, -1))
            M[:3, 3] = polar(HINGE[0] + 0.15, a, HINGE[1] - 0.06) + np.array((-math.sin(a), math.cos(a), 0)) * (s * 0.62) - M[:3, 2] * 0.065
            g.append(q.xf(M))
    return g


def stump(a):
    """What is left on the hull when a boiler is shot off."""
    g = [lathe([(0.0, 0.05), (0.86, 0.05), (0.90, 0.20), (1.12, 0.20), (1.20, -0.02)][::-1], 14, "metal", caps=NO, ang=40, wear=0.4)]
    for x, y, r, h in ((0.35, 0.2, 0.13, 0.5), (-0.3, 0.35, 0.10, 0.38), (0.0, -0.4, 0.15, 0.6)):
        g.append(lathe([(r * 0.7, h - 0.12), (r * 0.7, h), (r, h), (r, 0)][::-1], 6, "copper", caps=NO, wear=0.4).move(x, y, 0))
    return under(join(g), ENGINE_R, a)


def belly(rnd):
    g = [shingles(UNDER_A, 36, 3, 0, 0.05, STEEL, over=0.02, wear=0.3),
         shingles(UNDER_C, 30, 3, rad(6), 0.05, STEEL, over=0.02, wear=0.3, skip=(5, 6, 7, 8, 20, 21, 22, 23)),
         lathe([(18.2, -2.36), (18.2, DECK + 0.283), (17.9, DECK + 0.283), (17.2, DECK + 0.012), (12, DECK + 0.02), (6, DECK + 0.04), (0, DECK + 0.04)], 64, "metal", caps=NO, wear=0.2)]
    a, b = UNDER_C[-1], UNDER_A[0]
    ln, lean = math.dist(a, b), math.degrees(math.atan2(b[0] - a[0], b[1] - a[1]))
    p = TAU * a[0] / 60
    for i in range(12):
        w = wall([row(rnd, 5, 0.5, 0.12, 0.05, 0)], p, ("paper", "bone", "paper", "wood")[i % 4], ln, 0.86, 0.80, 0.46, 0.14, "white", 0, 0.06, rnd)
        g.append(bend(w, a[0], a[1], lean, TAU * i / 12))
    g.append(lr.gap_plates())
    # corner bead under the windows
    g.append(tube([polar(14.3, t, -4.40) for t in np.linspace(0, TAU, 60, endpoint=False)], 0.11, 5, closed=True, mat="metal", ang=60))
    # tyres that carry the ring
    for i in range(12):
        t = TAU * (i + 0.5) / 12
        g.append(lathe([(0.16, -0.10), (0.30, -0.19), (0.40, -0.15), (0.41, 0.15), (0.30, 0.19)], 10, "rubber", caps=NO, ang=50, wear=0.2).move(*polar(18.56, t, -1.75)))
        g.append(lathe([(0.0, -0.06), (0.16, -0.12)], 8, "metal", caps=NO, wear=0.3).move(*polar(18.56, t, -1.75)))
    # girders
    for t in range(15, 360, 30):
        if abs(math.sin(rad(t))) > 0.94:
            continue
        r0, r1 = 8.4, 14.2
        P = lambda r, o: polar(r, rad(t), float(zc(r)) - o)
        for o, w, h in ((0.17, 0.10, 0.34), (0.36, 0.34, 0.06)):
            g.append(sweep([P(r0, o), P(r1, o)], [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], mat="metal", ang=30, wear=0.5, caps=o > 0.3))
    # lights
    for t in range(0, 360, 30):
        if abs(math.sin(rad(t))) < 0.86:
            g.append(under(strip(1.9, rnd.random() < 0.8), 11.0, rad(t), 90))
    for i, t in enumerate(range(5, 360, 10)):
        if min(abs((t - q + 180) % 360 - 180) for q in ENGINE_A + TURRET_A) > 5.5:
            g.append(under(strip(1.5, i % 5 != 3), 17.2, rad(t), 0 if i % 2 else 90))
    # pipes
    g += [arc_pipe(15.75, -16, 36, 0.13, "copper"), arc_pipe(15.75, 54, 84, 0.13, "copper"), arc_pipe(15.75, 97, 126, 0.16, "metal"), arc_pipe(15.75, 145, 196, 0.13, "rust"),
          arc_pipe(15.75, 204, 218, 0.13, "metal"), arc_pipe(15.75, 232, 264, 0.16, "copper"), arc_pipe(15.75, 278, 306, 0.13, "metal"),
          arc_pipe(9.3, -58, 58, 0.17, "metal"), arc_pipe(9.3, 122, 238, 0.17, "rust"), arc_pipe(13.4, -60, -20, 0.22, "metal"), arc_pipe(13.4, 125, 172, 0.22, "metal", 0.0), arc_pipe(12.7, -52, 8, 0.09, "copper"),
          arc_pipe(12.7, 130, 200, 0.09, "copper")]
    # ducts from the socket out to the boilers
    for t in ENGINE_A:
        a = rad(t)
        P = lambda r, z: polar(r, a, z)
        path = fillet([P(8.0, -5.35), P(10.6, -5.42), P(13.2, -5.05), P(14.75, -5.05), P(15.6, -4.6)], [0, 1.2, 1.2, 0.8, 0], 3)
        g.append(tube(path, 0.40, 9, mat="metal", caps=False))
        for r in (9.2, 11.4, 13.6):
            i = int(np.argmin([abs(np.hypot(*q[:2]) - r) for q in path]))
            d = unit(path[min(i + 1, len(path) - 1)] - path[i])
            g.append(hoop(0.40, 0.16, 0.05, 9, "fabric" if r == 11.4 else "metal", 0.4).xf(aim(d, UP, path[i]), R("z", 20)))
    # things that were put here for now
    g += [under(lying_tank(0.55, 2.6, "red"), 11.6, rad(-14), 90), under(lying_tank(0.46, 2.2, "bone"), 11.2, rad(14), 90), under(lying_tank(0.60, 2.8, "metal"), 11.4, rad(196), 90),
          under(bath(), 11.4, rad(163), 25)]
    for r, t, tr in ((12.6, 28, 0), (12.4, 151, 10), (9.9, 208, 90), (12.5, 214, 0), (12.6, -30, 0), (10.0, -36, 90), (17.0, 63, 0), (17.1, 118, 0), (17.0, 183, 90), (17.1, 246, 0), (17.0, 303, 0), (17.0, -3, 90)):
        g.append(under(condenser(rnd), r, rad(t), tr))
    # cables that sag
    for t0, t1, r0, r1, dr in ((-24, 10, 16.0, 17.8, 0.9), (150, 186, 17.8, 15.9, 1.1), (60, 82, 17.6, 16.0, 0.7), (228, 258, 16.2, 17.8, 1.0), (18, 44, 9.0, 13.8, 1.1), (190, 222, 13.6, 8.9, 1.2), (330, 350, 13.9, 10, 0.9)):
        g.append(tube(sag(soffit_at(r0, rad(t0))[0], soffit_at(r1, rad(t1))[0], dr, 9), 0.045, 3, mat="rubber", caps=False))
    for r, t, n in ((17.9, 35, 4), (13.9, 200, 5), (17.8, 170, 4), (13.9, 20, 3)):
        p = soffit_at(r, rad(t))[0]
        g.append(washing(p, soffit_at(r, rad(t + 14))[0], rnd, n, 0.35))
    for t in ENGINE_A:
        g.append(stump(rad(t)))
    g += [garage(1), garage(-1)]
    return g + socket()


def hull():
    rnd = random.Random(1974)
    return belly(rnd) + estate(rnd)


# --------------------------------------------------------------------------
# the eye
# --------------------------------------------------------------------------
def keyhole(r=0.60, cy=0.56, w0=0.27, w1=0.60, y1=-1.32, n=14):
    """Outline, counter-clockwise."""
    e = math.asin(w0 / r)
    p = [(r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(-PI / 2 + e, 3 * PI / 2 - e, n)]
    return np.array(p + [(-w1, y1), (w1, y1)])


def eyeball():
    """Looks along +Z here; turned to look straight down when placed. An enamelled ball with a lit iris and a keyhole for a pupil."""
    rnd = random.Random(9)
    ri = 2.28
    z0 = math.sqrt(EYE_R ** 2 - ri ** 2)
    p0 = math.degrees(math.asin(ri / EYE_R))
    ph = np.radians(np.r_[np.linspace(150, 60, 9), np.linspace(52, p0, 4)])
    g = [lathe([(EYE_R * math.sin(t), EYE_R * math.cos(t)) for t in ph], 40, "bone", caps=(True, False), ang=180, wear=0.0),
         lathe([(ri + 0.10, z0 - 0.10), (ri + 0.10, z0 + 0.10), (ri - 0.02, z0 + 0.22), (ri - 0.16, z0 + 0.20), (ri - 0.24, z0 - 0.22)], 40, "trim", caps=NO, ang=40, wear=0.6)]
    # iris: a lamp behind copper blades
    zi = z0 - 0.20
    key = keyhole()
    ou = circle(ri - 0.2, 40)
    g.append(plate(ou, 0.01, holes=[key], mat="light_front", wear=0).filter(lambda c, n: n[2] > 0.5).move(0, 0, zi - 0.01))
    mk = len(key)
    v = [(x, y, z) for z in (zi, zi - 1.3) for x, y in key]
    g.append(Geo(v, [(i, (i + 1) % mk, mk + (i + 1) % mk, mk + i)[::-1] for i in range(mk)] + [tuple(range(mk, 2 * mk))], "trim", 60, 0))
    g[-1].f = [q[::-1] for q in g[-1].f[:-1]] + [g[-1].f[-1]]
    g.append(ball(0.24, 10, 6, "light_rear").move(0.0, 0.50, zi - 1.05))
    g.append(sweep([(x, y, zi) for x, y in key], [(-0.09, -0.02), (0.09, -0.02), (0.07, 0.12), (-0.05, 0.14)], closed=True, mat="brass", ang=40, wear=0.8))
    poly = np.array(key)
    for i in range(48):
        a = TAU * i / 48
        e = np.array((math.cos(a), math.sin(a)))
        ts = np.linspace(0.3, 2.0, 60)
        d = sd_poly(ts[:, None] * e, poly)
        r_in = max(float(ts[np.nonzero(d > 0.16)[0][0]]), (1.12, 1.50, 1.30, 1.58)[i % 4] + rnd.uniform(-0.06, 0.06))
        r_out = ri - 0.2
        s = np.array((-e[1], e[0]))
        w0, w1 = 0.078, 0.018
        q = [np.r_[e * r_out + s * w0, zi], np.r_[e * r_out - s * w0, zi], np.r_[e * r_out, zi + 0.16], np.r_[e * r_in + s * w1, zi], np.r_[e * r_in - s * w1, zi], np.r_[e * r_in, zi + 0.05]]
        g.append(Geo(q, [(0, 2, 5, 3), (2, 1, 4, 5), (3, 5, 4)], "copper", 180, 0.2))
        g[-1].f = [t if Geo(q, [t]).normals()[0][0][2] > -0.2 else t[::-1] for t in g[-1].f]
    # cornea
    g.append(lathe([(2.10 * math.cos(t), z0 + 0.10 + 0.86 * math.sin(t)) for t in np.radians([0, 20, 42, 66, 90])], 30, "glass_clear", caps=NO, ang=180, wear=0))
    # veins: red cable, come to the surface
    def on(ph_, az, o=0.0):
        r = EYE_R + o
        return np.array((r * math.sin(ph_) * math.cos(az), r * math.sin(ph_) * math.sin(az), r * math.cos(ph_)))
    for i in range(15):
        az = TAU * (i + rnd.uniform(-0.3, 0.3)) / 15
        ph_, path = rad(rnd.uniform(102, 128)), []
        end = rad(p0 + rnd.uniform(4, 16))
        n = 6
        for j in range(n + 1):
            path.append((lerp(ph_, end, j / n), az))
            az += rnd.uniform(-0.17, 0.17)
        pts = [on(p, q, -0.01) for p, q in path]
        g.append(tube(catmull(pts, 2), 0.075, 3, mat="red", caps=False, wear=0, scale=[lerp(1.0, 0.35, j / (2 * n)) for j in range(2 * n + 1)], up=pts[0]))
        for _ in range(2):
            j = rnd.randrange(1, 5)
            p, q = path[j]
            br, sg = [pts[j]], rnd.choice((-1, 1))
            for m in range(3):
                p -= rad(rnd.uniform(5, 10))
                q += sg * rnd.uniform(0.05, 0.13)
                if p < rad(p0 + 3):
                    break
                br.append(on(p, q, -0.01))
            if len(br) > 2:
                g.append(tube(br, 0.045, 3, mat="red", caps=False, wear=0, scale=[lerp(1, 0.4, j / (len(br) - 1)) for j in range(len(br))], up=br[0]))
    return join(g).xf(T(0, 0, EYE_Z), R("y", 180))


def lid(i):
    """One of six shutters over the eye, closed."""
    a = rad(90 + 60 * i)
    c = np.array((0, 0, EYE_Z))
    nt, nu = 7, 5

    def P(u, t, off=0.0):
        ph = rad(lerp(83, 8, t))
        r = LID_R + off
        h = rad(30) - 0.045 / (LID_R * math.sin(ph))
        az = a + h * (2 * u - 1)
        return c + (r * math.sin(ph) * math.cos(az), r * math.sin(ph) * math.sin(az), -r * math.cos(ph))

    rows = []
    for j in range(nt):
        rows += [(j / nt, 0.0), ((j + 1) / nt, 0.10)]
    m = nu + 1
    v = [P(i_ / nu, t, o) for t, o in rows for i_ in range(m)]
    f = [(r * m + i_, r * m + i_ + 1, (r + 1) * m + i_ + 1, (r + 1) * m + i_) for r in range(len(rows) - 1) for i_ in range(nu)]
    o = len(v)
    back = [(0.0, -0.12), (0.34, -0.12), (0.67, -0.12), (1.0, -0.10)]
    v += [P(i_ / nu, t, q) for t, q in back for i_ in range(m)]
    fb = [(o + r * m + i_, o + (r + 1) * m + i_, o + (r + 1) * m + i_ + 1, o + r * m + i_ + 1) for r in range(3) for i_ in range(nu)]
    body = Geo(v, f, "metal", 30, 0.7)
    inn = Geo(v, fb, "metal", 50, 0.0)
    # edges
    e = []
    for i_, flip in ((0, True), (nu, False)):
        ring_ = [r * m + i_ for r in range(len(rows))]
        inner = [o + r * m + i_ for r in range(4)]
        q = ring_ + inner[::-1]
        e.append(tuple(q[::-1] if flip else q))
    z = (len(rows) - 1) * m
    e += [t for i_ in range(nu) for t in ((o + i_, o + i_ + 1, i_ + 1, i_), (z + i_, z + i_ + 1, o + 3 * m + i_ + 1, o + 3 * m + i_))]
    edge = Geo(v, e, "metal", 30, 0.6)
    g = [body, inn, edge]
    if fix(body.v, body.f[0], c, False, c) != body.f[0]:  # slats and the steps between them turn together
        body.f = [t[::-1] for t in body.f]
    inn.f = [fix(inn.v, t, None, True, c) for t in inn.f]
    edge.f = [out_of(edge.v, t, P(0.5, 0.5, 0.0)) for t in edge.f]
    for t in (0.22, 0.52, 0.80):
        pts = [P(u, t, -0.11) for u in np.linspace(0.03, 0.97, 5)]
        g.append(moulding(pts, [unit(c - p) for p in pts], [(-0.10, -0.02), (0.10, -0.02), (0.05, 0.13), (-0.05, 0.13)], mat="rust" if i % 2 else "metal", wear=0.6))
    # spine and rivets
    ts = np.linspace(0.03, 0.96, 8)
    pts = [P(0.5, t, 0.09) for t in ts]
    g.append(moulding(pts, [unit(p - c) for p in pts], [(-0.13, -0.05), (0.13, -0.05), (0.10, 0.07), (-0.10, 0.07)], mat="rust" if i % 2 else "metal", wear=0.7))
    for j in range(nt):
        for u in (0.16, 0.84):
            t = (j + 0.72) / nt
            p = P(u, t, 0.075)
            g.append(place(stud(0.055, 0.05), p, unit(p - c)))
    # hinge
    h = polar(HINGE[0], a, HINGE[1])
    s = np.array((-math.sin(a), math.cos(a), 0))
    g.append(rod(h - s * 0.92, h + s * 0.92, 0.13, 9, "metal"))
    for q in (-0.3, 0.3):
        p = P(0.5 + q * 0.42, 0.05, 0.0)
        g.append(square_leg(h + s * q, p, 0.20))
    return join(g)


def fix(v, t, c, inward, cen):
    """Turn a face away from the centre of the eye, or towards it."""
    p = v[list(t)]
    n = np.cross(p[1] - p[0], p[2] - p[1])
    d = float(n @ (p.mean(0) - cen))
    return t if (d > 0) != inward else t[::-1]


def out_of(v, t, cen):
    p = v[list(t)]
    n = np.zeros(3)
    for i in range(len(p)):
        n += np.cross(p[i] - cen, p[(i + 1) % len(p)] - cen)
    return t if float(n @ (p.mean(0) - cen)) > 0 else t[::-1]


# --------------------------------------------------------------------------
# turrets and boilers
# --------------------------------------------------------------------------
PIVOT = np.array((0.0, 0.12, -3.05))


def turret():
    """Hangs from the origin; dustbin on a pole with a yoke under it. Front +Y."""
    g = [lathe([(0.30, -0.16), (0.88, -0.14), (0.95, -0.05), (0.95, 0.12)], 14, "metal", caps=NO, ang=40, wear=0.6)]
    for i in range(6):
        a = TAU * (i + 0.5) / 6
        g.append(place(stud(0.09, 0.07), (0.72 * math.cos(a), 0.72 * math.sin(a), -0.145), (0, 0, -1)))
    g.append(lathe([(0.30, -1.40), (0.30, -0.10)], 9, "metal", caps=NO, wear=0.3))
    g.append(hoop(0.30, 0.20, 0.10, 9, "rust").move(0, 0, -0.71))
    g.append(helix((0, 0, -0.15), (0, 0, -1.40), 0.35, 0.035, 2.6, 7, 3, "rubber"))
    # dustbin
    b = [(0.0, -2.52), (0.68, -2.51), (0.72, -2.21), (0.765, -2.17), (0.73, -2.13), (0.755, -1.87), (0.80, -1.83), (0.765, -1.79), (0.79, -1.56), (0.87, -1.54), (0.86, -1.44), (0.28, -1.30)]
    g.append(lathe(b, 14, "metal", caps=NO, ang=40, wear=0.6))
    for s in (-1, 1):
        g.append(tube([(s * 0.76, -0.16, -1.95), (s * 0.92, -0.14, -1.93), (s * 0.92, 0.14, -1.93), (s * 0.76, 0.16, -1.95)], 0.035, 4, mat="metal", caps=False))
        ck = plate([(-0.34, 0.0), (0.34, 0.0), (0.27, -0.42), (0.18, -0.72), (-0.18, -0.72), (-0.27, -0.42)], 0.10, 0.02, mat="yellow", wear=0.8)
        g.append(ck.xf(T(s * 0.52 - 0.05, PIVOT[1], -2.50), R("z", 90), R("x", 90)))
        g.append(lathe([(0.20, 0), (0.19, 0.05), (0.10, 0.06), (0.09, 0.11), (0, 0.11)], 8, "metal", caps=NO, ang=40).xf(aim((s, 0, 0), UP, (s * 0.57, PIVOT[1], PIVOT[2]))))
    g.append(slab(-0.62, 0.62, -0.36, 0.36, 0, 0.09, "metal", 0.5).xf(T(0, PIVOT[1], -2.50), R("x", 180)))
    # lamp and a letterbox to look through
    g += [box(0.62, 0.06, 0.26, 0.02, 1, "brass", at=(0, 0.745, -2.0)), box(0.44, 0.04, 0.09, 0, mat="light_rear", at=(0, 0.79, -2.0))]
    return join(g)


def barrel():
    """Drainpipe gun about its pivot at the origin, along +Y."""
    g = [box(0.62, 1.05, 0.56, 0.07, 1, "metal", at=(0, -0.10, 0)), box(0.50, 0.5, 0.16, 0.03, 1, "rust", at=(0, -0.15, -0.33))]
    al = R("x", -90)
    g.append(lathe([(0.26, 0.40), (0.26, 0.64), (0.17, 0.72), (0.17, 0.80)], 11, "metal", caps=NO, ang=40, wear=0.6).xf(al))
    fins = [(0.17, 0.80)]
    for y in np.arange(5) * 0.15 + 0.88:
        fins += [(0.27, y - 0.02), (0.27, y + 0.02), (0.17, y + 0.075)]
    g.append(lathe(fins, 11, "copper", caps=NO, ang=40, wear=0.6).xf(al))
    g.append(lathe([(0.17, 1.55), (0.21, 1.57), (0.21, 1.70), (0.17, 1.72), (0.17, 2.42)], 11, "metal", caps=NO, ang=40, wear=0.5).xf(al))
    g.append(lathe([(0.17, 2.40), (0.24, 2.46), (0.27, 2.88), (0.17, 2.90), (0.15, 2.50), (0.0, 2.45)], 11, "rust", caps=NO, ang=40, wear=0.8).xf(al))
    g[-1].m = ["trim" if g[-1].v[list(q)].mean(0)[0] ** 2 + g[-1].v[list(q)].mean(0)[2] ** 2 < 0.024 else "rust" for q in g[-1].f]
    for s in (-1, 1):
        g.append(tube([(s * 0.17, 0.30, -0.24), (s * 0.17, 1.62, -0.20)], 0.04, 5, mat="chrome", caps=False))
    # gas bottle behind, for weight
    bt = [(0, -1.72), (0.18, -1.70), (0.26, -1.60), (0.27, -1.50), (0.27, -0.86), (0.24, -0.74), (0.12, -0.66)]
    g.append(lathe(bt, 11, "red", caps=NO, ang=50, wear=0.6).xf(T(0, 0, 0.06), al))
    g.append(hoop(0.285, 0.08, 0, 11, "trim", 0.3).xf(T(0, -1.18, 0.06), al))
    g.append(tube(catmull([(0.0, -1.70, 0.06), (0.0, -1.95, 0.0), (0.24, -1.80, -0.28), (0.26, -0.9, -0.34), (0.16, -0.45, -0.30)], 3), 0.045, 3, mat="rubber", caps=False))
    return join(g)


def engine():
    """Hot-water cylinder in a lagging jacket over a caged core; origin in the core, +Y faces outwards."""
    top = 3.20
    g = []
    g += [lathe([(0.60, 2.45), (0.60, top - 0.2), (1.02, top - 0.2), (1.05, top + 0.08)], 14, "metal", caps=NO, ang=40, wear=0.4)]
    for i in range(6):
        a = TAU * (i + 0.5) / 6
        g.append(place(stud(0.10, 0.08), (0.86 * math.cos(a), 0.86 * math.sin(a), top - 0.2), (0, 0, -1)))
    # cylinder
    g.append(lathe([(1.50, 1.90), (1.42, 2.20), (1.14, 2.43), (0.55, 2.55)], 20, "copper", caps=NO, ang=60, wear=0.4))
    ja = lathe([(1.53, 0.84), (1.72, 0.92), (1.74, 1.18), (1.62, 1.38), (1.75, 1.60), (1.73, 1.84), (1.50, 1.97)], 40, "red", caps=NO, ang=180, wear=0.0)

    def quilt(v):
        v = v.copy()
        a, r = np.arctan2(v[:, 1], v[:, 0]), np.hypot(v[:, 0], v[:, 1])
        q = 1.53 + (r - 1.53) * (0.30 + 0.80 * np.abs(np.sin(a * 4)) ** 0.6)
        v[:, 0], v[:, 1] = np.cos(a) * q, np.sin(a) * q
        return v

    g.append(ja.warp(quilt))
    g.append(hoop(1.625, 0.11, 0, 20, "trim", 0.2).move(0, 0, 1.38))
    g.append(slab(-0.13, 0.13, -0.09, 0.09, 0, 0.05, "brass", 0.5).xf(R("z", -40), aim((0, 1, 0), UP, (0, 1.61, 1.38))))
    # collars and cage round the core
    for pr in ([(0.45, 0.52), (1.66, 0.52), (1.72, 0.57), (1.72, 0.72), (1.54, 0.87)], [(1.36, -0.82), (1.67, -0.82), (1.72, -0.77), (1.72, -0.63), (0.45, -0.62)]):
        g.append(lathe(pr, 22, "metal", caps=NO, ang=40, wear=0.8))
    for i in range(8):
        a = TAU * i / 8
        g.append(tube([(1.50 * math.cos(a), 1.50 * math.sin(a), -0.64), (1.50 * math.cos(a), 1.50 * math.sin(a), 0.54)], 0.075, 5, mat="metal", caps=False))
        g.append(place(stud(0.12, 0.09), (1.50 * math.cos(a), 1.50 * math.sin(a), -0.82), (0, 0, -1)))
    g.append(lathe([(0.45, -0.64), (0.92, -0.42), (1.12, -0.05), (0.92, 0.32), (0.45, 0.54)], 16, "glow", caps=NO, ang=180, wear=0))
    for z in (-0.28, 0.18):
        g.append(torus(1.07, 0.06, 16, 3, "copper").move(0, 0, z))
    # bell
    g.append(lathe([(1.16, -2.24), (1.31, -2.24), (1.48, -1.86), (1.53, -1.40), (1.38, -0.80)], 22, "metal", caps=NO, ang=50, wear=0.7))
    g.append(lathe([(0.0, -1.30), (0.82, -1.38)], 14, "glow", caps=NO, wear=0))
    g.append(lathe([(1.17, -2.24), (0.80, -1.36)][::-1], 22, "trim", caps=NO, ang=60, wear=0))
    for z, r in ((-1.18, 1.50), (-1.86, 1.47)):
        g.append(hoop(r, 0.12, 0.06, 22, "rust", 0.8).move(0, 0, z))
    # feed pipes with valves, thermometer, notice
    for x, m, rr in ((-0.55, "copper", 0.10), (0.60, "copper", 0.10)):
        g.append(tube(fillet([(x, 1.30, 2.10), (x, 1.75, 2.15), (x, 1.75, 2.75), (x * 0.8, 0.8, 2.95), (x * 0.8, 0.6, top)], [0, 0.25, 0.3, 0.2, 0], 2), rr, 6, mat=m, caps=False))
        g.append(join(torus(0.17, 0.035, 8, 3, "red"), quad(-0.16, 0.16, -0.025, 0.025, 0.01, "red"), tube([(0, 0, -0.2), (0, 0, 0.02)], 0.035, 4, mat="brass")).xf(T(x, 2.0, 2.45), R("x", -90)))
    M = T(0, 1.70, 1.42) @ R("z", 180) @ R("x", 90)
    g.append(join(lathe([(0.40, -0.12), (0.40, 0.05), (0.36, 0.09), (0.33, 0.05)], 16, "brass", caps=NO, ang=40, wear=0.7), lathe([(0.34, 0.045), (0, 0.045)], 16, "white", caps=NO, wear=0),
                  Geo([(-0.03, -0.07, 0.06), (0.03, -0.07, 0.06), (0.0, 0.27, 0.06)], [(0, 1, 2)], "red", 40, -1.0).xf(R("z", -118)),
                  [quad(-0.014, 0.014, 0.24, 0.30, 0.052, "trim", -1.0).xf(R("z", t)) for t in range(-130, 131, 26)]).xf(M))
    W = R("z", 62) @ T(0, 1.80, 1.42) @ R("z", 180) @ R("x", 90)
    g.append(join(plate([(-0.42, -0.34), (0.42, -0.34), (0.0, 0.40)], 0.02, 0, mat="yellow", wear=0.3),
                  flat(plate([(-0.04, 0.18), (-0.13, -0.06), (-0.01, -0.04), (-0.06, -0.26), (0.13, 0.04), (0.02, 0.02), (0.07, 0.18)], 0.01, 0, mat="trim", wear=-1.0)).move(0, 0, 0.022)).xf(W))
    return join(g)


def build(name="landlord", rays=32):
    k.reset()
    rig = Rig(name, rays, 3.0)
    rig.part("hull", join(hull()), shade=("ring",), grime=stain)
    rig.part("ring", join(ring()), shade=(), grime=stain)
    c = (0, 0, EYE_Z)
    rig.part("eye", eyeball(), c, shade=(), reach=1.6, grime=lambda v, n: 0.5 * stain(v, n))
    rig.empty("beam", (0, 0, EYE_Z - EYE_R - 0.9), "eye", (0, 0, -1), (0, 1, 0))
    for i in range(6):
        t = 60 * i
        rig.part("eye_lid_%d" % (i + 1), lid(i), polar(HINGE[0], rad(90 + t), HINGE[1]), shade=("hull",), reach=1.5, grime=stain, turn=t)
    for i, t in enumerate(TURRET_A):
        p, _ = soffit_at(TURRET_R, rad(t))
        n = i + 1
        rig.part("turret_%d" % n, turret().move(*p), p, shade=("hull",), reach=1.0)
        rig.part("barrel_%d" % n, barrel().move(*(p + PIVOT)), p + PIVOT, "turret_%d" % n, shade=("turret_%d" % n,), reach=1.0)
        rig.empty("muzzle_%d" % n, p + PIVOT + (0, 2.94, 0), "barrel_%d" % n)
    for i, t in enumerate(ENGINE_A):
        p = polar(ENGINE_R, rad(t), CORE_Z)
        rig.part("engine_%d" % (i + 1), engine().xf(T(*p), R("z", t - 90)), p, shade=("hull",), reach=1.2)
    for i, s in ((1, 1), (2, -1)):
        h = (0, s * (DOOR_Y1 - 0.02), float(zc(11.3)) - 0.40)
        rig.part("hangar_door_%d" % i, door(i), h, shade=("hull",), reach=1.5, grime=stain, turn=0 if s > 0 else 180)
        rig.empty("spawn_%d" % i, (0, s * (DOOR_Y0 + DOOR_Y1) / 2, -4.0), None, (0, 0, -1), (0, s, 0))
    return rig.write(extra={
        "motion": {
            "ring": "turns about y", "eye": "rest pose looks straight down (local -y); beam is its child at the pupil",
            "eye_lid": "rotation.x += 0 (shut) to 1.75 (open); the node's rest yaw puts the hinge on its x axis",
            "hangar_door": "rotation.x += 0 (shut) to 1.6 (open)", "turret": "turns about y, rest facing -z", "barrel": "rotation.x negative looks down",
            "engine": "origin in the glowing core; the hull has a stump behind it, so the node can simply be hidden",
        },
        "noise_detail": 0.18,
        "lights_note": LIGHTS_NOTE,
        "lights": [light("core_%d" % i, (0, -3.6, 0), "7dff3a", 4.0, 17.0, "engine_%d" % i) for i in range(1, 5)] + [light("belly", (0, -14.5, 0), "ffd194", 5.0, 30.0)],
    })


if __name__ == "__main__":
    build()
