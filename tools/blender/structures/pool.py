"""Kidney-shaped swimming pool without water: a skate bowl. The rim lies level with the ground, everything else is below it.

The outline is the envelope of circles rolled along a bent spine, so the curved walls never meet each other. Every section
through the wall is: level paving, rolled coping, a circular arc that begins 80 degrees steep and ends level on the floor.
pool.json carries the outlines for cutting the terrain.
"""
import math

import numpy as np

import kit
import parts
from kit import Vector, lerp, linspace, rad

IDS = ["pool"]

TOPZ, RC, STEEP = 0.02, 0.32, 80.0      # height of the paving, radius of the coping, steepest part of the wall
DEEP, SHALLOW = 3.8, 2.95
NU = 128


def _outline():
    s = np.linspace(-1, 1, 400)
    sx = np.where(s < 0, 7.15 * s, 7.75 * s)
    sy = 0.062 * sx ** 2
    rho = 5.40 + np.where(s < 0, 0.45, -0.15) * (np.abs(s) ** 2 * (3 - 2 * np.abs(s)))
    c = np.array([0.0, 0.4])
    A = np.linspace(0, math.tau, 1440, endpoint=False)
    d = np.stack([np.cos(A), np.sin(A)], 1)
    lo, hi = np.zeros(len(A)), np.full(len(A), 25.0)
    for _ in range(40):
        m = (lo + hi) / 2
        p = c + d * m[:, None]
        f = (rho[None] - np.hypot(p[:, :1] - sx[None], p[:, 1:] - sy[None])).max(1)
        lo, hi = np.where(f > 0, m, lo), np.where(f > 0, hi, m)
    p = c + d * lo[:, None]
    # equal steps along the rim, then keep only the slow waves: continuous curvature
    for _ in range(3):
        q = np.vstack([p, p[:1]])
        L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
        t = np.linspace(0, L[-1], 1440, endpoint=False)
        p = np.stack([np.interp(t, L, q[:, k]) for k in (0, 1)], 1)
        z = np.fft.fft(p[:, 0] + 1j * p[:, 1])
        z[17:-16] = 0
        z = np.fft.ifft(z)
        p = np.stack([z.real, z.imag], 1)
    p -= (p.max(0) + p.min(0)) / 2
    return p


OUT = _outline()


def rim(u):
    """Point on the rim and unit vector pointing into the pool, u = 0..1."""
    n = len(OUT)
    f = (u % 1.0) * n
    i = int(f)
    t = f - i
    a, b = OUT[i % n], OUT[(i + 1) % n]
    d = OUT[(i + 3) % n] - OUT[(i - 2) % n]
    d = d / np.hypot(*d)
    p = a * (1 - t) + b * t
    return Vector((p[0], p[1])), Vector((-d[1], d[0]))


def floor_z(x, y=0.0):
    return -lerp(DEEP, SHALLOW, kit.smooth(-6.5, 8.5, x))


SA, CA = math.sin(rad(STEEP)), math.cos(rad(STEEP))
_cache = {}


def wall_r(u):
    """Radius of the curved wall at u: the arc has to end level on the sloping floor."""
    k = round(u % 1.0, 7)
    if k not in _cache:
        p, n = rim(u)
        r = 3.8
        for _ in range(12):
            f = p + n * (RC * SA + r * SA)
            r = (TOPZ - RC * (1 - CA) - floor_z(f.x, f.y)) / (1 - CA)
        _cache[k] = r
    return _cache[k]


def section(u, v):
    """v: 0..1 over the coping, 1..2 down the wall."""
    p, n = rim(u)
    if v <= 1.0:
        a = rad(STEEP * v)
        q = p + n * (RC * math.sin(a))
        return Vector((q.x, q.y, TOPZ - RC * (1 - math.cos(a))))
    r = wall_r(u)
    a = rad(STEEP * (2.0 - v))
    q = p + n * (RC * SA + r * (SA - math.sin(a)))
    return Vector((q.x, q.y, TOPZ - RC * (1 - CA) - r * (math.cos(a) - CA)))


def normal(u, v):
    e = 1e-3
    a = section(u + e, v) - section(u - e, v)
    b = section(u, min(2, v + e)) - section(u, max(0, v - e))
    n = a.cross(b)
    return (n if n.z > 0 else -n).normalized()


def ring(off):
    out = []
    for i in range(NU):
        p, n = rim(i / NU)
        out.append((p.x - n.x * off, p.y - n.y * off))
    return out


CUT = [(round(x, 3), round(y, 3)) for x, y in ring(0.75)]
SHOTS = {"pool": dict(views=[(28, 27, 31, (0, -0.4, -1.6), 36), (-104, 9, 15, (1.5, -1.0, -1.6), 26)], hole=CUT,
                      cars=[(-7.2, -1.2, -3.78, 70), (9.95, -1.1, -1.75, -62, 49), (9.5, 9.5, 0.0, 150)])}


def BUILD(_):
    s = kit.Structure("pool", seed=23, reach=5.0, ground=None, rays=40)
    v, c, vc = s.v, s.c, s.vc
    U = [i / NU for i in range(NU + 1)]
    Vc = linspace(0, 1, 9)
    Vw = linspace(1, 2, 21)
    L = 0.0
    arc = [0.0]
    for i in range(NU):
        L += (rim(U[i + 1])[0] - rim(U[i])[0]).length
        arc.append(L)
    for g in (v, c):
        with g.part():
            # coping
            for i in range(NU):
                a, b = U[i], U[i + 1] if i < NU - 1 else U[0]
                for j in range(8):
                    q = [section(a, Vc[j]), section(b, Vc[j]), section(b, Vc[j + 1]), section(a, Vc[j + 1])]
                    k = RC * rad(STEEP) / 8
                    g.face(q, "concrete", [(arc[i], j * k), (arc[i + 1], j * k), (arc[i + 1], j * k + k), (arc[i], j * k + k)], smooth=True,
                           wear=[0.9 - 0.10 * j, 0.9 - 0.10 * j, 0.8 - 0.10 * j, 0.8 - 0.10 * j], out=(0, 0, 1))
                # wall
                acc = 0.0
                for j in range(20):
                    q = [section(a, Vw[j]), section(b, Vw[j]), section(b, Vw[j + 1]), section(a, Vw[j + 1])]
                    h = (q[3] - q[0]).length
                    g.face(q, "plaster_blue", [(arc[i], -acc), (arc[i + 1], -acc), (arc[i + 1], -acc - h), (arc[i], -acc - h)], smooth=True, out=(0, 0, 1))
                    acc += h
            # floor
            f = [section(u, 2.0) for u in U[:-1]]
            zz = {(round(p.x, 4), round(p.y, 4)): p.z for p in f}
            g.region([(p.x, p.y) for p in f], (), "plaster_blue", 0.7, height=lambda x, y: zz.get((round(x, 4), round(y, 4)), floor_z(x, y)), smooth=True)
            # paving, level, then a short slope under the sand
            pav = [0.0, 0.5, 1.0, 1.55]
            R = [ring(o) for o in pav] + [ring(1.8)]
            for k in range(4):
                za, zb = TOPZ, TOPZ if k < 3 else -0.16
                for i in range(NU):
                    j = (i + 1) % NU
                    g.face([(*R[k][i], za), (*R[k + 1][i], zb), (*R[k + 1][j], zb), (*R[k][j], za)], "concrete_dirty", out=(0, 0, 1), wear=0.0 if k < 3 else 0.6)
            if g is c:      # close it underneath: a block with the bowl carved out
                for i in range(NU):
                    j = (i + 1) % NU
                    g.face([(*R[4][i], -0.16), (*R[4][i], -4.4), (*R[4][j], -4.4), (*R[4][j], -0.16)])
                P, T = kit.triangulate(R[4])
                for t in T:
                    g.face([(*P[i], -4.4) for i in reversed(t)])
    # joints of the paving and the coping stones
    for i in range(0, NU, 4):
        p, n = rim(i / NU)
        parts.crack(v, [(p.x, p.y, TOPZ), (p.x - n.x * 0.8, p.y - n.y * 0.8, TOPZ), (p.x - n.x * 1.6, p.y - n.y * 1.6, TOPZ)], w=0.03)
    for i in range(0, NU, 2):
        parts.crack(v, [section(i / NU, q) for q in (0, 0.35, 0.7, 1.0)], [normal(i / NU, q) for q in (0.01, 0.35, 0.7, 0.99)], w=0.03, lift=0.002)
    # waterline tiles, laid on the wall one by one; the missing ones leave grout
    n = 300
    for i in range(n):
        for j in range(2):
            u0, u1 = i / n, (i + 0.94) / n
            q = kit.fbm((math.cos(u0 * 40), math.sin(u0 * 40), j), 1.0, 2, 3)
            if q > 0.33 or v.rng.random() < 0.05:
                continue
            a, b = 1.012 + j * 0.054, 1.012 + j * 0.054 + 0.050
            with v.part():
                P = [section(*k) + normal(*k) * 0.004 for k in ((u0, a), (u1, a), (u1, b), (u0, b))]
                m = "tile_pool" if (i // 3 + j) % 5 else "metal_blue"
                v.face(P, m, [(0, 0), (0.2, 0), (0.2, 0.2), (0, 0.2)], out=(0, 0, 1), smooth=False)
    # a painted lane line and patches of repair
    for u, vv, r, sd, m in ((0.13, 1.42, 0.8, 3, "plaster_damaged"), (0.47, 1.62, 1.1, 5, "concrete_dirty"), (0.71, 1.35, 0.7, 7, "plaster_damaged"), (0.86, 1.55, 0.9, 8, "concrete_dirty")):
        o = kit.blob(0, 0, r, r * 0.7, sd, 14, 0.4)
        P, T = kit.triangulate(o, (), 0.5)
        w = arc[-1]
        with v.part():
            def on(p):
                k = (u + p[0] / w, min(1.98, max(1.02, vv + p[1] / 5.2)))
                return section(*k) + normal(*k) * 0.005
            for t in T:
                v.face([on(P[i]) for i in t], m, [P[i] for i in t], out=(0, 0, 1), smooth=True)
    # cracks: down the wall, across the floor
    for u, d, sd in ((0.05, 0.05, 2), (0.30, -0.04, 3), (0.42, 0.03, 4), (0.63, 0.06, 5), (0.78, -0.05, 6), (0.93, 0.02, 7)):
        r = np.random.RandomState(sd)
        k = [(u + d * t + r.uniform(-0.004, 0.004), 1.0 + 0.98 * t) for t in np.linspace(0.0, r.uniform(0.6, 1.0), 13)]
        parts.crack(v, [section(*q) for q in k], [normal(*q) for q in k], w=0.034, lift=0.003)
    for a, b, sd in (((-9.0, 0.5), (-1.0, -3.2), 3), ((-6.0, -1.0), (-4.0, 1.5), 5), ((1.0, -3.4), (7.8, 0.6), 6), ((4.0, -2.4), (5.6, -0.4), 9)):
        L_ = parts.crack_line((*a, 0), (*b, 0), 0.16, 16, sd)
        parts.crack(v, [Vector((p.x, p.y, floor_z(p.x))) for p in L_], w=0.036, lift=0.004)
    # what the last water left: brown at the deep end, runs from the coping
    v.stain((-7.6, 0.6, -3.9), (4.6, 3.6, 1.3), 0.85)
    v.stain((-2.0, -2.2, -3.6), (3.6, 1.9, 0.9), 0.6)
    v.stain((7.0, -0.5, -3.0), (2.6, 2.0, 0.8), 0.5)
    for i in range(34):
        u = v.rng.random()
        p = section(u, 1.25)
        v.stain(p, (0.42, 0.42, 1.5), v.rng.uniform(0.3, 0.75))
    # drain
    dx, dy = -7.4, 0.55
    with v.at(dx, dy, floor_z(dx) + 0.004):
        v.lathe([(0.42, 0.0), (0.36, 0.012), (0.33, 0.012)], 18, "metal_dark_rust", wear=0.6)
        v.region(kit.circle(0.33, 18), (), "metal_grate", None, 0.008)
    # leavings on the floor, small enough to drive over
    for i in range(24):
        a, r = v.rng.uniform(0, 6.28), v.rng.uniform(0, 2.6)
        x, y = dx + r * math.cos(a) * 1.4, dy + r * math.sin(a)
        v.chunk(v.rng.uniform(0.03, 0.09), (x, y, floor_z(x) + 0.01), v.rng.choice(("plaster_blue", "tile_pool", "concrete_dirty")), flat=0.4)

    # ---------- on the paving, outside the driving line of the coping
    p, n = rim(0.505)       # stub of a diving board at the deep end
    with vc.at(p.x - n.x * 0.95, p.y - n.y * 0.95, TOPZ, rz=math.degrees(math.atan2(n.y, n.x)) - 90):
        c.box(0.6, 0.9, 0.75, (0, 0, 0), base=True)
        v.box(0.62, 0.95, 0.12, (0, 0, 0), "concrete", base=True, c=0.02)
        for x in (-0.24, 0.24):
            v.tube([(x, -0.36, 0.1), (x, -0.36, 0.52), (x, -0.25, 0.62), (x, 0.3, 0.62), (x, 0.36, 0.55), (x, 0.36, 0.1)], 0.026, 7, "chrome")
        v.board((0, -0.55, 0.67), (0, 0.72, 0.68), 0.5, 0.05, "planks_blue", up=(0, 0, 1), jag=(0, 0.28))
    p, n = rim(0.965)       # ladder rails, bent
    with vc.at(p.x, p.y, TOPZ, rz=math.degrees(math.atan2(n.y, n.x)) - 90):
        c.box(0.7, 0.5, 0.85, (0, -0.3, 0), base=True)
        for x, k in ((-0.28, 0.0), (0.28, 0.13)):
            v.tube([(x, -0.55, 0.0), (x, -0.55, 0.55), (x + k * 0.5, -0.45, 0.78), (x + k, -0.25, 0.86), (x + k, 0.0, 0.8), (x + k * 0.6, 0.14, 0.6), (x, 0.16, 0.2), (x, 0.17, -0.1), (x, 0.36, -0.75)],
                   0.024, 8, "chrome")
    for u, uv in ((0.535, (0, 0.5, 1, 1)), (0.03, (0, 0, 1, 0.5))):      # depth marks set in the paving
        p, n = rim(u)
        with v.at(p.x - n.x * 0.55, p.y - n.y * 0.55, TOPZ + 0.004, rz=math.degrees(math.atan2(n.y, n.x)) + 90, rx=-90):
            v.sign("pool_depth", 2.4, 0.3, 0.0, -0.15, nx=3, uv=uv)
    p, n = rim(0.80)
    q = p - n * 1.25
    with vc.at(q.x, q.y, 0, rz=math.degrees(math.atan2(n.y, n.x)) - 90 + 14, rx=4):
        c.box(0.85, 0.1, 2.35, (0, 0, 0), base=True)
        for x in (-0.36, 0.36):
            v.box(0.05, 0.05, 2.35, (x, -0.02, -0.1), "metal_white_rust", base=True)
        v.box(0.92, 0.02, 1.22, (0, 0.016, 1.7), "metal_dark_rust")
        v.sign("pool_rules", 0.9, 1.2, 0.028, 1.1, nx=2, nz=2)

    # ---------- outlines for the terrain, in Godot axes (x, z)
    g = lambda pts: [[round(x, 3), round(-y, 3)] for x, y in pts]
    lo, hi = OUT.min(0), OUT.max(0)
    kit.write_json("pool", {
        "_about": "Points are [x, z] in Godot axes, metres, in order round the pool. The paving is at y = %.2f." % TOPZ,
        "rim": g([tuple(rim(i / NU)[0]) for i in range(NU)]),
        "_cut": "Cut the terrain here: it runs under the paving, between rim and paving_edge.",
        "cut": g(ring(0.75)),
        "paving_edge": g(ring(1.55)),
        "depth_deep": DEEP, "depth_shallow": SHALLOW, "deep_end": g([(dx, dy)])[0],
        "size": [round(float(hi[0] - lo[0]), 2), round(float(hi[1] - lo[1]), 2)],
        "lowest_y": -4.4})
    return s
