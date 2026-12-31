"""What the Landlord's tenants throw out of the window. tenants_furniture.glb: one node each for armchair, fridge, bath, toilet,
television and mattress, at most 400 triangles apiece, for they are only seen in flight and in pieces.

Every node sits at 0 0 0 with its origin in the middle of the thing, so that it tumbles round itself; how far down its feet are
stands in the json. Front is +Y here and -z in the game.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import kit as k  # noqa: E402
from kit import *  # noqa: E402,F403
from machineparts import NO, Rig, noise3  # noqa: E402

LEATHER, FOAM, ENAMEL = "flesh", "bone", "white"
MOST = 400


def poly(pts, mat, look=None, wear=0.0):
    """A single face; look: the way it faces."""
    g = Geo(pts, [tuple(range(len(pts)))], mat, 40, wear)
    if look is not None and g.normals()[0][0] @ np.asarray(look, float) < 0:
        g.f = [q[::-1] for q in g.f]
    return g


def puff(outline, h, soft, crown, mat, back=False, wear=0.12):
    """A stuffed cushion over an outline in x, y: thin at the seams, fat in the middle."""
    o = ccw(outline)
    n = len(o)
    c = o.mean(0)
    rows = [(inset2(o, soft), 0.0), (o, h * 0.30), (o, h * 0.66), (inset2(o, soft * 1.1), h * 0.94)]
    v = [(x, y, z) for p, z in rows for x, y in p] + [(c[0], c[1], h + crown)]
    f = [(r * n + j, r * n + (j + 1) % n, (r + 1) * n + (j + 1) % n, (r + 1) * n + j) for r in range(3) for j in range(n)]
    f += [(3 * n + j, 3 * n + (j + 1) % n, 4 * n) for j in range(n)]
    if back:
        f.append(tuple(range(n))[::-1])
    return Geo(v, f, mat, 62, wear)


def outlined(pts, y0, y1, mat, caps=(True, True), front=0.0, ang=40, wear=0.8):
    """An outline in x, z drawn out from y0 to y1, its front edge taken off by `front`."""
    p = ccw(pts)
    n = len(p)
    rows = [(p, y0), (p, y1 - front)] + ([(inset2(p, front), y1)] if front else [])
    v = [(x, y, z) for q, y in rows for x, z in q]
    f = [(r * n + j, (r + 1) * n + j, (r + 1) * n + (j + 1) % n, r * n + (j + 1) % n) for r in range(len(rows) - 1) for j in range(n)]
    if caps[0]:
        f.append(tuple(range(n)))
    if caps[1]:
        f.append(tuple((len(rows) - 1) * n + j for j in range(n))[::-1])
    return Geo(v, f, mat, ang, wear)


def spring_out(at, d, long_, r=0.075, mat="metal"):
    at = np.asarray(at, float)
    return helix(at, at + unit(np.asarray(d, float)) * long_, r, 0.013, 2.0, 5, 3, mat)


# --------------------------------------------------------------------------
# armchair
# --------------------------------------------------------------------------
def armchair():
    """Leather, once somebody's pride. The seat has burst."""
    g = [box(1.84, 1.46, 0.44, 0.05, 1, LEATHER, (0, -0.02, 0.44), 0.15)]
    g.append(puff(rrect(1.24, 1.30, 0.17, 1), 0.36, 0.09, 0.07, LEATHER).move(0, 0.13, 0.66))
    back = [(-0.66, 0.0), (0.66, 0.0), (0.74, 0.62), (0.72, 1.12), (0.52, 1.34), (0.0, 1.42), (-0.52, 1.34), (-0.72, 1.12), (-0.74, 0.62)]
    b = puff(back, 0.40, 0.08, 0.05, LEATHER, back=True)
    lean = T(0, -0.80, 0.60) @ R("x", 90 + 11) @ R("y", 180)  # it lies on its back when it is made
    g.append(b.xf(lean))
    # Buttons, pulled deep into it.
    for x, z in ((-0.34, 1.02), (0.0, 1.10), (0.34, 1.02), (-0.20, 0.66), (0.20, 0.66)):
        q = Geo([(x + 0.055, z, 0.420), (x, z + 0.055, 0.420), (x - 0.055, z, 0.420), (x, z - 0.055, 0.420), (x, z, 0.475)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], "brass", 60, 1.0)
        g.append(q.xf(lean))
    arm = [(0.62, 0.24), (0.95, 0.24), (0.95, 0.92), (1.03, 1.00), (1.06, 1.13), (0.98, 1.25), (0.82, 1.28), (0.68, 1.20), (0.62, 1.06)]
    for s in (1, -1):
        g.append(outlined([(x * s, z) for x, z in arm], -0.80, 0.80, LEATHER, ang=50, wear=0.15))
        for y in (0.60, -0.60):
            g.append(lathe([(0.040, 0.0), (0.070, 0.23)], 5, "wood", caps=(True, False)).xf(T(0.74 * s, y, 0)))
    # The rip: foam, and what used to be under it.
    r = [(0.26, 0.52), (0.44, 0.34), (0.50, 0.10), (0.32, 0.02), (0.16, 0.16), (0.12, 0.40)]
    z = 1.045
    g.append(Geo([(x, y, z - 0.01) for x, y in r] + [(0.31, 0.28, z + 0.07)], [(j, (j + 1) % 6, 6) for j in range(6)], FOAM, 60, 0.0))
    g.append(spring_out((0.30, 0.26, z + 0.02), (0.25, 0.35, 1.0), 0.30))
    return g


# --------------------------------------------------------------------------
# fridge
# --------------------------------------------------------------------------
def fridge():
    """Round shoulders, one door still shut. Nobody has cleaned it out."""
    w, top = 0.60, 2.50
    shape = [(-w, 0.08), (w, 0.08), (w, 2.32), (w - 0.05, 2.44), (w - 0.17, top), (-w + 0.17, top), (-w + 0.05, 2.44), (-w, 2.32)]
    g = [outlined(shape, -0.55, 0.42, ENAMEL, caps=(True, False), ang=50)]
    hole = [(-0.51, 0.17), (0.51, 0.17), (0.51, 1.76), (-0.51, 1.76)]
    face = plate([(x, z) for x, z in shape], 0.01, holes=[hole], mat=ENAMEL).filter(lambda c, n: n[2] > 0.9)
    g.append(face.xf(T(0, 0.41, 0) @ R("x", 90) @ S(1, 1, -1)))
    g[-1] = g[-1].wear(0.0)
    n = g[-1].normals()[0]
    if n[0][1] < 0:
        g[-1].f = [q[::-1] for q in g[-1].f]
    # Its inside.
    b, z0, z1, x0 = -0.40, 0.17, 1.76, 0.51
    P = lambda *q: [np.array(p, float) for p in q]
    for pts, d in ((P((-x0, b, z0), (x0, b, z0), (x0, b, z1), (-x0, b, z1)), (0, 1, 0)), (P((-x0, b, z0), (-x0, b, z1), (-x0, 0.42, z1), (-x0, 0.42, z0)), (1, 0, 0)),
                   (P((x0, b, z0), (x0, b, z1), (x0, 0.42, z1), (x0, 0.42, z0)), (-1, 0, 0)), (P((-x0, b, z0), (x0, b, z0), (x0, 0.42, z0), (-x0, 0.42, z0)), (0, 0, 1)),
                   (P((-x0, b, z1), (x0, b, z1), (x0, 0.42, z1), (-x0, 0.42, z1)), (0, 0, -1))):
        g.append(poly(pts, ENAMEL, d))
    for z in (0.72, 1.26):
        g.append(box(1.00, 0.70, 0.030, mat="metal", at=(0, -0.03, z)))
    g.append(box(0.17, 0.17, 0.36, mat="paper", at=(-0.30, 0.10, 0.915), wear=0.2).filter(lambda c, m: m[2] > -0.5))
    g.append(lathe([(0.10, 0), (0.11, 0.24), (0.07, 0.31)], 6, "plastic_green", caps=(False, True), ang=50).move(0.14, 0.06, 0.735))
    g.append(box(0.52, 0.34, 0.17, mat="flesh", at=(0.05, 0.02, 1.36), wear=0).rot("z", 7).filter(lambda c, m: m[2] > -0.5))
    # Doors: the lower one hangs open.
    ice = [(-w, 1.82), (w, 1.82), (w, 2.32), (w - 0.05, 2.44), (w - 0.17, top), (-w + 0.17, top), (-w + 0.05, 2.44), (-w, 2.32)]
    g.append(outlined(ice, 0.435, 0.59, ENAMEL, caps=(False, True), front=0.045, ang=60))
    door = [outlined([(-w, 0.10), (w, 0.10), (w, 1.79), (-w, 1.79)], 0.435, 0.59, ENAMEL, front=0.045, ang=60)]
    for z in (0.40, 1.10):
        door.append(box(0.98, 0.14, 0.20, mat=ENAMEL, at=(0, 0.365, z), wear=0.4).filter(lambda c, m: m[1] < 0.5))
        door.append(lathe([(0.062, 0), (0.062, 0.20), (0.025, 0.30)], 5, "plastic_green" if z < 1 else "rust", caps=(False, True), ang=50).move(-0.22 if z < 1 else 0.20, 0.365, z + 0.10))
    grip = lambda x, a, c: tube([(x, 0.585, a), (x, 0.675, a + 0.03), (x, 0.675, c - 0.03), (x, 0.585, c)], 0.030, 4, mat="chrome", caps=False, ang=60, wear=0.6, up=(1, 0, 0))
    door.append(grip(-0.47, 1.18, 1.66))
    g.append(join(door).xf(T(w, 0.435, 0) @ R("z", -62) @ T(-w, -0.435, 0)))
    g.append(grip(-0.47, 1.90, 2.22))
    # Behind: the coil, and the motor that hummed all night.
    coil, y = [], -0.60
    for i in range(5):
        z = 2.15 - i * 0.30
        coil += [(-0.40 if i % 2 else 0.40, y, z), (0.40 if i % 2 else -0.40, y, z)]
    g.append(tube(coil, 0.024, 3, mat="plastic", caps=False, ang=100, wear=0.1, up=(0, 1, 0)))
    g.append(rod((-0.24, -0.58, 0.30), (0.24, -0.58, 0.30), 0.17, 6, "plastic"))
    return g


# --------------------------------------------------------------------------
# bath
# --------------------------------------------------------------------------
def ring(a, b, z, n, cy=0.0, e=2.0):
    t = TAU * (np.arange(n) + 0.5) / n
    c, s = np.cos(t), np.sin(t)
    return np.stack([a * np.sign(c) * np.abs(c) ** (2 / e), cy + b * np.sign(s) * np.abs(s) ** (2 / e), np.full(n, z)], 1)


def shell(rows, mat, ang=60, wear=1.0, caps=(True, True)):
    """Skin over rings from the bottom outside, over the rim, to the bottom inside."""
    n = len(rows[0])
    v = np.vstack(rows)
    f = [(r * n + j, r * n + (j + 1) % n, (r + 1) * n + (j + 1) % n, (r + 1) * n + j) for r in range(len(rows) - 1) for j in range(n)]
    if caps[0]:
        f.append(tuple(range(n))[::-1])
    if caps[1]:
        f.append(tuple((len(rows) - 1) * n + j for j in range(n)))
    return Geo(v, f, mat, ang, wear)


def bath():
    """Cast iron on claws, with a line round it as high as the water stood."""
    n = 12
    rows = [ring(a, b, z, n, cy, 2.5) for a, b, z, cy in ((0.27, 0.78, 0.21, 0.02), (0.45, 1.06, 0.42, 0), (0.53, 1.19, 0.94, 0), (0.62, 1.29, 0.96, 0), (0.62, 1.29, 1.03, 0),
                                                            (0.52, 1.19, 1.04, 0), (0.44, 1.07, 0.66, 0), (0.36, 0.93, 0.38, 0.02), (0.22, 0.68, 0.30, 0.04))]
    tub = shell(rows, ENAMEL)
    slope = lambda v: np.column_stack([v[:, 0], v[:, 1] - 0.10 * smoothstep(0.3, 1.0, v[:, 2]) * smoothstep(0, -1.2, v[:, 1]),
                                       v[:, 2] + 0.26 * smoothstep(0.25, 1.0, v[:, 2]) * smoothstep(-0.25, -1.25, v[:, 1]) ** 1.3])  # a high back to lean on
    g = [tub.warp(slope)]
    for x in (1, -1):
        for y in (0.74, -0.72):
            foot = [np.array(p) for p in ((0.30 * x, y, 0.36), (0.46 * x, y * 1.04, 0.24), (0.42 * x, y * 1.05, 0.10), (0.52 * x, y * 1.10, 0.0))]
            q = tube(foot, 0.075, 4, mat="brass", caps=False, ang=50, wear=0.9, up=(0, 1, 0), scale=[1.3, 1.1, 0.65, 1.0])
            g.append(q)
    # Taps at the foot end, and the waste that was torn out of the floor.
    y = 1.235
    g.append(tube([(0, y, 1.02), (0, y + 0.02, 1.20), (0, y - 0.12, 1.25), (0, y - 0.24, 1.17)], 0.036, 4, mat="chrome", caps=False, ang=80, wear=0.4, up=(1, 0, 0)))
    for x in (-0.17, 0.17):
        g.append(rod((x, y, 1.02), (x, y, 1.13), 0.026, 4, "chrome").filter(lambda c, m: abs(m[2]) < 0.7))
        g.append(box(0.17, 0.042, 0.042, mat="chrome", at=(x, y, 1.15)).filter(lambda c, m: m[2] > -0.5))
    g.append(tube([(0, 0.72, 0.31), (0, 0.72, 0.14), (0.04, 0.92, 0.07), (0.07, 1.06, 0.11)], 0.050, 4, mat="copper", caps=False, ang=80, wear=0.5, up=(1, 0, 0)))
    # Rust where the tap has dripped for thirty years.
    s = [(0.030, 1.175, 0.99), (-0.030, 1.175, 0.99), (-0.055, 1.035, 0.60), (-0.02, 0.92, 0.40), (0.045, 0.93, 0.41), (0.05, 1.04, 0.61)]
    q = Geo([(a, b - 0.016, z + 0.012) for a, b, z in s], [(0, 1, 2, 5), (5, 2, 3, 4)], "rust", 60, 0.0)
    if q.normals()[0][0][1] > 0:
        q.f = [r[::-1] for r in q.f]
    g.append(q)
    return g


# --------------------------------------------------------------------------
# toilet
# --------------------------------------------------------------------------
def toilet():
    """Not flushed."""
    n = 10
    rows = [(0.27, 0.48, 0.00, -0.06), (0.26, 0.46, 0.10, -0.06), (0.19, 0.34, 0.34, -0.06), (0.30, 0.48, 0.58, 0.08), (0.42, 0.62, 0.80, 0.16), (0.43, 0.63, 0.87, 0.16),
            (0.30, 0.46, 0.87, 0.20), (0.24, 0.36, 0.66, 0.18), (0.13, 0.18, 0.50, 0.12)]
    g = [shell([ring(a, b, z, n, cy, 2.2) for a, b, z, cy in rows], ENAMEL, caps=(True, False))]
    g.append(poly(ring(0.13, 0.18, 0.503, n, 0.12, 2.2), "rust", (0, 0, 1)))
    lidded = lambda a, b: a[2] > 0 and b[2] > 0
    g.append(box(0.52, 0.40, 0.12, mat=ENAMEL, at=(0, -0.50, 0.83)).filter(lambda c, m: abs(m[2]) < 0.5 and m[1] < 0.5))
    g.append(bevel(box(0.90, 0.38, 0.72, mat=ENAMEL), 0.05, 1, where=lambda a, b: abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6).move(0, -0.60, 1.25))
    g.append(bevel(box(0.97, 0.45, 0.10, mat=ENAMEL), 0.035, 1, where=lidded).rot("z", -7).rot("y", 4).move(0.03, -0.60, 1.665))
    # Seat down, lid up and off one of its hinges.
    a, b = ring(0.44, 0.60, 0.875, n, 0.18, 2.2), ring(0.27, 0.40, 0.875, n, 0.21, 2.2)
    up = np.array((0, 0, 0.055))
    v = np.vstack([a, a + up, b + up, b])
    f = [(r * n + j, r * n + (j + 1) % n, (r + 1) * n + (j + 1) % n, (r + 1) * n + j) for r in range(3) for j in range(n)]
    g.append(Geo(v, f, "wood", 50, 1.0))
    lid = plate(ring(0.43, 0.57, 0, n, 0.57, 2.2)[:, :2], 0.045, mat="wood")
    g.append(lid.xf(T(0.02, -0.295, 0.94) @ R("y", 9) @ R("x", 92)))
    g.append(tube([(-0.30, -0.40, 1.47), (-0.30, -0.35, 1.47), (-0.13, -0.34, 1.43)], 0.022, 4, mat="chrome", ang=80, wear=0.4))
    g.append(tube([(0.0, -0.30, 0.20), (0.0, -0.62, 0.20), (0.0, -0.74, 0.14)], 0.095, 6, mat="rust", caps=False, ang=80, wear=0.2, up=(1, 0, 0)))
    return g


# --------------------------------------------------------------------------
# television
# --------------------------------------------------------------------------
def television():
    """A wooden one with legs, from when there were three channels. The plug came out of the wall with it."""
    w, z0, z1, d = 0.88, 0.46, 1.66, 0.42
    g = []
    case = box(2 * w, 0.88, z1 - z0, mat="wood", at=(0, -0.02, (z0 + z1) / 2))
    case = bevel(case, 0.045, 1, where=lambda a, b: abs(a[1] - b[1]) > 0.1)
    g.append(case.filter(lambda c, m: m[1] < 0.9))
    o = [(-w, z0 + 0.045), (-w + 0.045, z0), (w - 0.045, z0), (w, z0 + 0.045), (w, z1 - 0.045), (w - 0.045, z1), (-w + 0.045, z1), (-w, z1 - 0.045)]
    # The front is set back behind the edge of the case.
    i = [(-w + 0.05, z0 + 0.05), (-w + 0.05, z0 + 0.05), (w - 0.05, z0 + 0.05), (w - 0.05, z0 + 0.05), (w - 0.05, z1 - 0.05), (w - 0.05, z1 - 0.05), (-w + 0.05, z1 - 0.05), (-w + 0.05, z1 - 0.05)]
    v = [(x, d, z) for x, z in o] + [(x, d, z) for x, z in i] + [(x, d - 0.07, z) for x, z in i]
    f = [(j, (j + 1) % 8, 8 + (j + 1) % 8, 8 + j) for j in range(8)] + [(8 + j, 8 + (j + 1) % 8, 16 + (j + 1) % 8, 16 + j) for j in (1, 3, 5, 7)]
    fr = Geo(v, f, "wood", 40, 0.9).weld()
    if fr.normals()[0][0][1] < 0:
        fr.f = [q[::-1] for q in fr.f]
    g.append(fr)
    y = d - 0.07
    x1 = 0.40  # left of it (seen from the front: right) sits what one turned
    g.append(poly([(-w + 0.05, y, z0 + 0.05), (w - 0.05, y, z0 + 0.05), (w - 0.05, y, z1 - 0.05), (-w + 0.05, y, z1 - 0.05)], "plastic", (0, 1, 0)))
    # The tube, cracked.
    a, b, c0, c1 = -w + 0.13, x1 - 0.04, z0 + 0.13, z1 - 0.13
    bulge = lambda u, t: (lerp(a, b, u), y + 0.012 + 0.085 * (1 - (2 * u - 1) ** 4 * 0.75 - (2 * t - 1) ** 4 * 0.75) if 0 < u < 1 or 0 < t < 1 else y + 0.012, lerp(c0, c1, t))
    s = grid(bulge, 4, 3, "glass", ang=180, wear=0.0)
    if s.normals()[0][0][1] < 0:
        s.f = [q[::-1] for q in s.f]
    g.append(s)
    m, r = np.array((-0.36, 1.16)), np.random.default_rng(6)
    ways = np.radians((8, 62, 118, 171, 214, 262, 318)) + r.uniform(-0.15, 0.15, 7)
    for w_, l in zip(ways, (0.50, 0.26, 0.36, 0.40, 0.24, 0.46, 0.30)):
        d_, n = np.array((math.cos(w_), math.sin(w_))), np.array((-math.sin(w_), math.cos(w_))) * 0.010
        e = m + d_ * l
        g.append(poly([(m[0] - n[0], y + 0.106, m[1] - n[1]), (m[0] + n[0], y + 0.106, m[1] + n[1]), (e[0], y + 0.103, e[1])], "white", (0, 1, 0), -1.0))
    g.append(poly([(m[0] + math.cos(w_ + 0.4) * l, y + 0.108, m[1] + math.sin(w_ + 0.4) * l) for w_, l in zip(ways, (0.085, 0.05, 0.07, 0.045, 0.08, 0.055, 0.07))], "rubber", (0, 1, 0), -1.0))
    # Knobs, and the cloth over the loudspeaker.
    for z, r in ((1.42, 0.105), (1.14, 0.085)):
        g.append(lathe([(r, 0), (r * 0.86, 0.085)], 7, "chrome", caps=(False, True), ang=40).xf(T(0.62, y, z) @ R("x", -90)))
    g.append(poly([(0.44, y + 0.012, 0.58), (0.80, y + 0.012, 0.58), (0.80, y + 0.012, 0.98), (0.44, y + 0.012, 0.98)], "fabric", (0, 1, 0)))
    for z in (0.68, 0.78, 0.88):
        g.append(box(0.36, 0.03, 0.028, mat="brass", at=(0.62, y + 0.015, z)).filter(lambda c, m: m[1] > -0.5 and abs(m[0]) < 0.5))
    # Its back.
    hump = [[(-0.66, -0.46, 0.62), (0.66, -0.46, 0.62), (0.66, -0.46, 1.52), (-0.66, -0.46, 1.52)], [(-0.34, -0.74, 0.80), (0.34, -0.74, 0.80), (0.34, -0.74, 1.32), (-0.34, -0.74, 1.32)]]
    h = Geo(hump[0] + hump[1], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], "plastic", 40, 0.6)
    if h.normals()[0][4][1] > 0:
        h.f = [q[::-1] for q in h.f]
    g.append(h)
    for x in (1, -1):
        for yy in (1, -1):
            g.append(rod((0.80 * x, 0.38 * yy, 0.0), (0.66 * x, 0.28 * yy, z0 + 0.01), 0.030, 4, "wood", r2=0.052).filter(lambda c, m: m[2] < 0.8))
    # Rabbit ears, one of them bent.
    g.append(lathe([(0.13, 0), (0.09, 0.07)], 6, "plastic", caps=(False, True), ang=40).move(0.1, -0.1, z1 - 0.005))
    g.append(tube([(0.08, -0.10, z1 + 0.05), (-0.42, -0.06, z1 + 0.66)], 0.014, 3, mat="chrome", caps=False, ang=120))
    g.append(tube([(0.12, -0.10, z1 + 0.05), (0.38, -0.12, z1 + 0.34), (0.70, 0.02, z1 + 0.30)], 0.014, 3, mat="chrome", caps=False, ang=120, up=(0, 1, 0)))
    # The lead and its plug.
    lead = [(-0.30, -0.70, 0.92), (-0.36, -0.98, 0.80), (-0.52, -1.06, 0.42), (-0.40, -1.22, 0.20), (-0.12, -1.30, 0.34)]
    g.append(tube(lead, 0.020, 3, mat="rubber", caps=False, ang=120, wear=0, up=(1, 0, 0)))
    p = np.array(lead[-1])
    e = unit(p - np.array(lead[-2]))
    g.append(box(0.10, 0.12, 0.085, mat="white", wear=0.6).xf(aim(e, at=p + e * 0.04)))
    return g


# --------------------------------------------------------------------------
# mattress
# --------------------------------------------------------------------------
def mattress():
    """Springs, horsehair and history."""
    L, W, H, nu, nv = 2.62, 1.42, 0.36, 8, 4
    turn = k.rad(50)
    rho = L / turn

    def at(u, v, h):
        """u along, v across (-1 to 1), h up; the whole thing sags in the middle and one corner lags behind."""
        s = u * L / 2
        a = s / rho
        r = rho - h
        x, y, z = v * W / 2, r * math.sin(a), rho - r * math.cos(a)
        return np.array((x, y, z + 0.16 * (v * u) + 0.05 * v * v))

    edge = [(-1 + 2 * i / nu, -1) for i in range(nu)] + [(1, -1 + 2 * j / nv) for j in range(nv)] + [(1 - 2 * i / nu, 1) for i in range(nu)] + [(-1, 1 - 2 * j / nv) for j in range(nv)]
    g = []
    for up in (1, -1):
        v, f = [], []
        for i in range(nu + 1):
            for j in range(nv + 1):
                u_, v_ = -1 + 2 * i / nu, -1 + 2 * j / nv
                rim = i in (0, nu) or j in (0, nv)
                h = H / 2 - 0.045 if rim else H / 2 + 0.035 - (0.105 if (i + j) % 2 else 0.0)
                q = 0.985 if rim else 1.0
                v.append(at(u_ * q, v_ * q, up * h))
        f = [(i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1) for i in range(nu) for j in range(nv)]
        # Folded along the buttons, so that every square is a cushion.
        t = []
        for q, (i, j) in zip(f, ((i, j) for i in range(nu) for j in range(nv))):
            t += [(q[0], q[1], q[2]), (q[0], q[2], q[3])] if (i + j) % 2 == 0 else [(q[1], q[2], q[3]), (q[1], q[3], q[0])]
        s = Geo(v, t, FOAM, 16, 0.0)
        if s.normals()[0][:, 2].sum() * up < 0:
            s.f = [q[::-1] for q in s.f]
        g.append(s)
    n = len(edge)
    rows = [(0.985, H / 2 - 0.045), (1.025, H / 2 - 0.085), (1.025, -H / 2 + 0.085), (0.985, -H / 2 + 0.045)]
    v = [at(u * (1 + (q - 1) * abs(u)), w * (1 + (q - 1) * abs(w)), h) for q, h in rows for u, w in edge]
    for r, m in ((0, "fabric"), (1, FOAM), (2, "fabric")):
        f = [(r * n + j, (r + 1) * n + j, (r + 1) * n + (j + 1) % n, r * n + (j + 1) % n) for j in range(n)]
        s = Geo(v, f, m, 60, 0.3)
        c = s.v[list(s.f[0])].mean(0)
        if s.normals()[0][0] @ (c - np.array(at(0, 0, 0))) < 0:
            s.f = [q[::-1] for q in s.f]
        g.append(s.clean())
    a = at(0.42, -0.46, H / 2 + 0.01)
    g.append(spring_out(a, (0.2, -0.3, 1.0), 0.32, 0.085, "rust"))
    return g


# --------------------------------------------------------------------------
def dirty(low, high, much, seed, streaks=1.0):
    def f(v, n):
        q = noise3(v * (2.6, 2.6, 2.6 * streaks), seed) * 0.6 + noise3(v * 6.5, seed + 3) * 0.4
        foot = smoothstep(high, low, v[:, 2])
        return np.clip(0.06 + much * smoothstep(0.44, 0.70, q) + 0.35 * foot, 0, 0.85)
    return f


def stained(v, n):
    """Nobody asks."""
    q = noise3(v * 2.2, 4)
    spots = sum(np.exp(-(((v[:, 0] - x) / a) ** 2 + ((v[:, 1] - y) / b) ** 2)) * s for x, y, a, b, s in ((0.15, 0.10, 0.34, 0.42, 0.75), (-0.35, -0.75, 0.22, 0.26, 0.55), (0.40, 0.85, 0.20, 0.24, 0.45)))
    return np.clip(0.10 + 0.25 * smoothstep(0.5, 0.75, q) + spots * (0.6 + 0.6 * q), 0, 0.85)


def tide(v, n):
    """The line round the bath, and what lies under it."""
    inside = (np.abs(v[:, 0]) < 0.50) & (np.abs(v[:, 1]) < 1.16) & (n[:, 2] > -0.35) & (v[:, 2] < 0.95)
    return np.where(inside, 0.30 + 0.30 * smoothstep(0.62, 0.30, v[:, 2]), dirty(0.0, 0.7, 0.45, 9)(v, n))


def dusty(v, n):
    """Everywhere but on the glass."""
    glass = (v[:, 1] > 0.355) & (v[:, 0] < 0.38) & (v[:, 0] > -0.77) & (v[:, 2] > 0.57) & (v[:, 2] < 1.55)
    return np.where(glass, 0.0, dirty(0.4, 0.9, 0.35, 11)(v, n))


THINGS = (("armchair", armchair, dirty(0.1, 0.8, 0.45, 2)), ("fridge", fridge, dirty(0.0, 0.9, 0.50, 5, 0.4)), ("bath", bath, tide), ("toilet", toilet, dirty(0.0, 0.6, 0.55, 7, 0.5)),
          ("television", television, dusty), ("mattress", mattress, stained))


def build(name="tenants_furniture"):
    k.reset()
    rig = Rig(name, 64, 0.9)
    more = {}
    for n, make, dirt in THINGS:
        g = join([q for q in make()])
        a, b = g.bounds()
        c = (a + b) / 2
        t = g.tris()
        print("  ", n, t, "triangles", (b - a).round(2))
        assert t <= MOST, n
        rig.part(n, g.move(*-c), grime=lambda v, m, c=c, f=dirt: f(v + c, m))
        size = b - a
        more[n] = {"triangles": t, "size": [round(float(size[0]), 2), round(float(size[2]), 2), round(float(size[1]), 2)], "feet": round(float(a[2] - c[2]), 3)}
    return rig.write(extra={"things": more, "note": "all nodes sit at the origin on top of each other: show one, or take its mesh. Each has its origin in its middle; `feet` is how far down it ends"})


if __name__ == "__main__":
    build()
