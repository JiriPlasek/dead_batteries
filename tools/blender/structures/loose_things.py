"""Small things that make a place look used. Cheap: under 900 triangles each, collision a simple closed shape. Long ones lie along X."""
import math
import random

import kit
import parts
from kit import Matrix, Vector, clamp, cuts, fbm, lerp, linspace

IDS = ["barrier_concrete", "barrier_plastic", "traffic_cone", "drum_barrel", "tyre_stack", "hay_bale", "cable_spool", "pallet_stack", "telegraph_pole"]


def _shot(r, z, car=None, **k):
    return dict(views=[(26, 14, r, (0, 0, z), 36), (-150, 18, r, (0, 0, z), 36)], cars=[car] if car else [], **k)


SHOTS = {
    "barrier_concrete": _shot(5.6, 0.45, (0.6, -1.9, 0, 80)), "barrier_plastic": _shot(4.8, 0.45, (0.4, -1.7, 0, 95)), "traffic_cone": _shot(3.6, 0.4, (1.2, -1.4, 0, 60)),
    "drum_barrel": _shot(3.6, 0.45, (1.3, -1.3, 0, 60)), "tyre_stack": _shot(4.6, 0.5, (1.5, -1.5, 0, 60)), "hay_bale": _shot(5.6, 0.5, (0.6, -2.0, 0, 85)),
    "cable_spool": _shot(5.2, 0.7, (1.7, -1.4, 0, 50)), "pallet_stack": _shot(4.8, 0.4, (1.5, -1.5, 0, 60)),
    "telegraph_pole": dict(views=[(28, 5, 16, (0, 0, 4.0), 32), (-35, -4, 4.6, (0, 0, 7.6), 34)], cars=[(1.8, 0.4, 0, 10)]),
}


def loft(v, prof, xs, mat, move=None, caps=True, wear=0.3, smooth=False, uv=None, mats=None):
    """Closed outline (y, z), counter-clockwise seen from +X, pushed along X. move(x, y, z) shifts single points."""
    move = move or (lambda x, y, z: (x, y, z))
    assert sum(p[0] * q[1] - p[1] * q[0] for p, q in zip(prof, prof[1:] + prof[:1])) > 0, "outline runs the wrong way round"
    G = [[Vector(move(x, *p)) for p in prof] for x in xs]
    m = len(prof)
    with v.part():
        for a, b, x0, x1 in zip(G, G[1:], xs, xs[1:]):
            for k in range(m):
                j = (k + 1) % m
                q = [a[k], a[j], b[j], b[k]]
                v.face(q, mats(k) if mats else mat, uv and [uv(x0, k), uv(x0, k + 1), uv(x1, k + 1), uv(x1, k)], wear=wear(k) if callable(wear) else wear, smooth=smooth)
        if caps:
            for g, s in ((G[0], -1), (G[-1], 1)):
                v.face(g, mats(0) if mats else mat, out=(s, 0, 0), wear=0.3)
    return G


def round_path(pts, k=4):
    """Smooth line through the points (Catmull-Rom), k pieces between two of them."""
    P = [Vector(p) for p in pts]
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out = []
    for a, b, c_, d in zip(P, P[1:], P[2:], P[3:]):
        for i in range(k):
            t = i / k
            out.append(0.5 * (2 * b + (c_ - a) * t + (2 * a - 5 * b + 4 * c_ - d) * t * t + (3 * b - a - 3 * c_ + d) * t ** 3))
    return out + [P[-2]]


# ---------------------------------------------------------------- barriers

def barrier_concrete(s, v, c, rng):
    prof = [(0.30, 0.0), (0.30, 0.075), (0.255, 0.13), (0.175, 0.32), (0.13, 0.60), (0.105, 0.785), (0.085, 0.81)]
    prof = prof + [(-y, z) for y, z in reversed(prof)]
    bites = [(1.18, 0.10, 0.81, 0.34, 0.13), (-0.42, -0.10, 0.81, 0.2, 0.07), (-1.5, 0.2, 0.05, 0.3, 0.14), (0.35, 0.3, 0.06, 0.22, 0.09), (-1.5, -0.05, 0.8, 0.22, 0.08)]

    def move(x, y, z):
        p = Vector((x, y, z))
        for bx, by, bz, r, d in bites:
            q = p - Vector((bx, by, bz))
            f = 1 - q.length / r
            if f > 0:
                p = p.lerp(Vector((bx * 0.92, 0, 0.42)), d * f ** 0.6 * (1.0 + 0.4 * math.sin(x * 31 + z * 17)) / 0.4)
        return p
    xs = [-1.5, -1.38, -1.1, -0.6, -0.42, -0.25, 0.15, 0.35, 0.55, 0.95, 1.08, 1.18, 1.3, 1.42, 1.5]
    loft(v, prof, xs, "concrete", move, wear=lambda k: 0.9 if k in (4, 5, 6, 7, 8) else 0.25)
    loft(c, [(0.30, 0.0), (0.30, 0.08), (0.17, 0.33), (0.10, 0.81), (-0.10, 0.81), (-0.17, 0.33), (-0.30, 0.08), (-0.30, 0.0)], [-1.5, 1.5], "concrete")
    for x in (-0.8, 0.8):                       # slots for the fork lift
        for sg in (-1, 1):
            v.box(0.42, 0.012, 0.07, (x, sg * 0.297, 0.0), "iron_dark", base=True, faces="yY", dirt=0.4)
    for sg in (-1, 1):                          # hooks that held it to the next one
        for z in (0.22, 0.62):
            v.tube([(sg * 1.46, -0.05, z), (sg * 1.58, -0.045, z + 0.01), (sg * 1.6, 0.0, z + 0.01), (sg * 1.58, 0.045, z), (sg * 1.46, 0.05, z)], 0.011, 5, "metal_rust", caps=False)
    v.tube([(1.24, 0.03, 0.7), (1.22, 0.07, 0.75), (1.1, 0.075, 0.755), (0.98, 0.04, 0.72)], 0.009, 5, "metal_rust")
    sl = math.degrees(math.atan2(0.045, 0.28))
    for y, n in ((1, 1), (-1, -1)):
        with v.facing((-0.12 * n, y * 0.176, 0.32), (0, n), tilt=sl):
            v.sign("nobody", 1.5, 0.1875, 0.004, 0.06, nx=2)
    for k in range(9):
        v.stain((rng.uniform(-1.4, 1.4), rng.choice((-0.1, 0.1)), 0.8), (rng.uniform(0.05, 0.16), 0.2, rng.uniform(0.2, 0.7)), rng.uniform(0.3, 0.6))
    v.stain((0.1, 0.25, 0.2), (0.5, 0.12, 0.12), 0.35)


def barrier_plastic(s, v, c, rng):
    """Water filled road barrier. The water left years ago."""
    prof = [(0.25, 0.0), (0.25, 0.16), (0.215, 0.22), (0.13, 0.50), (0.118, 0.72), (0.105, 0.82), (0.075, 0.90), (0.04, 0.92)]
    prof = prof + [(-y, z) for y, z in reversed(prof)]

    def move(x, y, z):
        q = 0.0
        for bx in (-0.62, 0.0, 0.62):           # three hollows a side
            if 0.24 < z < 0.8:
                q = max(q, 1 - kit.smooth(0.16, 0.27, abs(x - bx)))
        y *= 1 - 0.34 * q
        d = math.exp(-((x - 0.42) / 0.26) ** 2 - ((z - 0.78) / 0.3) ** 2)        # somebody met it
        e = 1 - 0.12 * kit.smooth(0.88, 1.0, abs(x)) * (1 if z > 0.2 else 0.3)
        return (x * (1 - 0.01 * z), y * e - 0.11 * d + 0.035 * z * math.sin(x * 1.4), z * (1 - 0.13 * d) + 0.012 * math.sin(x * 2.1))
    xs = [-1.0, -0.96, -0.89, -0.78, -0.46, -0.35, -0.27, -0.16, 0.16, 0.27, 0.35, 0.46, 0.78, 0.89, 0.96, 1.0]
    loft(v, prof, xs, "plastic_orange", move, wear=0.0, smooth=True)
    loft(c, [(0.25, 0.0), (0.25, 0.16), (0.13, 0.50), (0.08, 0.90), (-0.08, 0.90), (-0.13, 0.50), (-0.25, 0.16), (-0.25, 0.0)], [-1.0, 1.0], "plastic_orange")
    for x in (-0.5, 0.5):
        for sg in (-1, 1):
            v.box(0.2, 0.014, 0.09, (x, sg * 0.246, 0.015), "iron_dark", base=True, faces="yY", dirt=0.5)
    for x, on in ((-0.84, True), (0.82, False)):
        z = move(x, 0.0, 0.92)[2]
        v.cyl(0.055, 0.035 if on else 0.012, (x, move(x, 0.0, 0.92)[1], z - 0.008), 9, "plastic_white" if on else "iron_dark", smooth=False)
    for sg, zz in ((-1, (0.3, 0.62)), (1, (0.24, 0.56))):
        for z in zz:
            v.box(0.09, 0.12, 0.05, (sg * 1.02, 0.02 * sg, z), "plastic_orange")
    for sg in (-1, 1):                          # reflectors
        for d, m, q in ((0.005, "iron_dark", 0.098), (0.008, "plastic_white", 0.09)):      # rubber edge, then the plate
            v.face([(x, move(x, sg * lerp(0.13, 0.118, (z - 0.5) / 0.22), z)[1] + sg * d, z) for x, z in ((-q, 0.6 - q / 2), (q, 0.6 - q / 2), (q, 0.6 + q / 2), (-q, 0.6 + q / 2))], m, out=(0, sg, 0))
    for k in range(8):
        v.stain((rng.uniform(-0.9, 0.9), rng.choice((-0.15, 0.15)), rng.uniform(0.0, 0.5)), (0.25, 0.2, 0.18), rng.uniform(0.25, 0.55))


def traffic_cone(s, v, c, rng):
    bend = lambda p: Vector((p.x + 0.10 * max(0, p.z - 0.3) ** 1.6, p.y - 0.05 * max(0, p.z - 0.25) ** 1.5, p.z))
    v.box(0.42, 0.42, 0.045, (0, 0, 0), "rubber", base=True, c=0.012)
    with v.warp(bend):
        r = lambda z: lerp(0.15, 0.028, (z - 0.045) / 0.68)
        zz = [0.045, 0.075, 0.24, 0.36, 0.46, 0.56, 0.70, 0.725]
        pr = [(0.165, 0.045), (r(0.075), 0.075)] + [(r(z), z) for z in zz[2:7]] + [(0.018, 0.725), (0.016, 0.66)]
        v.lathe(pr, 14, "plastic_orange", mats=["plastic_orange", "plastic_orange", "plastic_white", "plastic_orange", "plastic_white", "plastic_orange", "plastic_orange", "rubber"], wear=0.0)
    c.cyl(0.16, 0.72, (0, 0, 0), 8, r2=0.04)
    for k in range(4):
        v.stain((rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), rng.uniform(0.05, 0.4)), (0.12, 0.12, 0.12), rng.uniform(0.2, 0.5))


# ---------------------------------------------------------------- round things

def drum_barrel(s, v, c, rng):
    dents = [((0.29, 0.12, 0.50), 0.22, 0.085), ((-0.24, -0.2, 0.7), 0.2, 0.06), ((-0.05, 0.3, 0.84), 0.16, 0.05)]

    def push(p):
        q = p.copy()
        for d, r, k in dents:
            f = math.exp(-((p - Vector(d)).length / r) ** 2)
            q = q - Vector((d[0], d[1], 0)).normalized() * k * f
        q.z -= 0.02 * math.exp(-((p - Vector((-0.05, 0.3, 0.88))).length / 0.14) ** 2)
        return q
    h, r = 0.88, 0.292
    with v.warp(push):
        pr = [(r - 0.012, 0.0), (r, 0.02), (r - 0.012, 0.04), (r - 0.012, 0.16), (r - 0.012, 0.28), (r, 0.30), (r - 0.012, 0.32), (r - 0.012, 0.44), (r - 0.012, 0.56), (r, 0.58), (r - 0.012, 0.60), (r - 0.012, 0.72),
              (r - 0.012, 0.84), (r, 0.86), (r - 0.02, h), (r - 0.03, h - 0.018), (r * 0.5, h - 0.02), (0.004, h - 0.015)]
        v.lathe(pr, 18, "metal_blue", wear=[0.7, 0.7, 0, 0, 0.5, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0.7, 0.9, 0.5, 0, 0])
        v.cyl(0.032, 0.014, (0.17, -0.06, h - 0.022), 8, "metal_rust", smooth=False)
        # label
        for i in range(6):
            a0, a1 = (math.radians(lerp(-46, 46, (i + q) / 6) + 98) for q in (0, 1))
            q = r - 0.009
            for z0, z1, w0, w1 in ((0.33, 0.45, 0, 0.5), (0.45, 0.57, 0.5, 1)):
                v.face([(q * math.cos(a0), q * math.sin(a0), z0), (q * math.cos(a1), q * math.sin(a1), z0), (q * math.cos(a1), q * math.sin(a1), z1), (q * math.cos(a0), q * math.sin(a0), z1)], "sign_toxic",
                       [(i / 6, w0), ((i + 1) / 6, w0), ((i + 1) / 6, w1), (i / 6, w1)], out=(math.cos(a0), math.sin(a0), 0), smooth=True)
    c.cyl(r, h, (0, 0, 0), 10)
    for k in range(5):
        a = rng.uniform(0, 6.28)
        v.stain((r * math.cos(a), r * math.sin(a), 0.86), (0.09, 0.09, 0.5), rng.uniform(0.3, 0.6))


def _tyre(v, r, w, m, n=12, inner=False, mat="rubber"):
    a, b = r * 0.6, w / 2
    pr = [(a, -b * 0.9), (r * 0.9, -b), (r, -b * 0.62), (r, b * 0.62), (r * 0.9, b), (a, b * 0.9)]
    mats = ["rubber", mat, mat, mat, "rubber"]
    if inner:
        pr, mats = pr + [(a * 1.04, 0.0), (a, -b * 0.9)], mats + ["rubber", "rubber"]
    with v.at(m=m):
        v.lathe(pr, n, "rubber", mats=mats, wear=0.2)


def tyre_stack(s, v, c, rng):
    z, w, r = 0.0, 0.205, 0.33
    for k in range(5):
        x, y = rng.uniform(-0.035, 0.035) * (k > 0), rng.uniform(-0.035, 0.035) * (k > 0)
        _tyre(v, r, w, Matrix.Translation((x, y, z + w / 2)) @ kit.mat_rot(0, 0, rng.uniform(0, 30)), 13, inner=k == 4, mat=("rubber", "plaster_white", "rubber", "metal_red", "rubber")[k])
        z += w - 0.004
    with v.part():
        v.face([(q[0], q[1], z - w + 0.004) for q in kit.circle(0.24, 8)], "rubber", out=(0, 0, 1), dirt=0.4)     # it is dark in there
    m = Matrix.Translation((0.40, 0.33, 0.30)) @ kit.mat_rot(0, 0, 39) @ kit.mat_rot(0, 68, 0)
    _tyre(v, r, w, m, 13, inner=True)
    c.cyl(0.34, z, (0, 0, 0), 10)


# ---------------------------------------------------------------- straw, wood

def hay_bale(s, v, c, rng):
    L, W, H = 2.4, 1.2, 0.9
    ties = [-0.96, -0.58, -0.19, 0.19, 0.58, 0.96]
    r = 0.1
    prof = [(W / 2, 0.0), (W / 2, H * 0.33), (W / 2, H * 0.66), (W / 2, H - r), (W / 2 - r * 0.35, H - r * 0.35), (W / 2 - r, H), (W / 6, H), (-W / 6, H), (-W / 2 + r, H), (-W / 2 + r * 0.35, H - r * 0.35), (-W / 2, H - r),
            (-W / 2, H * 0.66), (-W / 2, H * 0.33), (-W / 2, 0.0)]
    around = [0.0]
    for a, b in zip(prof, prof[1:] + prof[:1]):
        around.append(around[-1] + math.hypot(a[0] - b[0], a[1] - b[1]))

    def move(x, y, z):
        t = min(abs(x - q) for q in ties)
        k = 1 - 0.028 * math.exp(-(t / 0.05) ** 2) + 0.022 * fbm((x * 1.7, y * 2, z * 2), 1.0, 2, 4)
        e = 1 - 0.10 * kit.smooth(1.08, 1.2, abs(x))
        sag = 0.05 * kit.smooth(0.3, 1.2, x) * z
        return (x + 0.03 * fbm((y * 3, z * 3, x), 1.0, 2, 9) * (abs(x) > 1.1), y * k * e * (1 + 0.04 * (1 - z / H)), z * (k if z > 0.02 else 1.0) * (1 - 0.06 * kit.smooth(1.05, 1.2, abs(x))) - sag)
    xs = sorted([-1.2, -1.14, 1.14, 1.2] + [q + d for q in ties for d in (-0.06, 0.0, 0.06)] + [-0.77, -0.385, 0.0, 0.385, 0.77])

    # three strips, so that the picture can start afresh at the edges
    G = [[Vector(move(x, *p)) for p in prof] for x in xs]
    m = len(prof)
    with v.part(b=0.5):
        for i, (a, b) in enumerate(zip(G, G[1:])):
            for k in range(m - 1):
                lo, hi = (0, 4) if k < 4 else (4, 9) if k < 9 else (9, m - 1)
                t0, t1 = ((around[j] - around[lo]) / 1.2 for j in (k, k + 1))
                u0, u1 = ((q + 1.2) / 2.4 for q in (xs[i], xs[i + 1]))
                if k >= 9:
                    t0, t1 = 0.98 - t0, 0.98 - t1
                v.face([a[k], a[k + 1], b[k + 1], b[k]], "sign_straw", [(u0, t0), (u0, t1), (u1, t1), (u1, t0)], out=(a[k] + b[k + 1]) / 2 - Vector((xs[i], 0, H / 2)), smooth=True)
        for g, sg in ((G[0], -1), (G[-1], 1)):
            cen = sum(g, Vector()) / m
            for k in range(m):
                j = (k + 1) % m
                q = [g[k], g[j], cen + Vector((sg * 0.03, 0, 0))]
                v.face(q, "sign_straw", [(0.25 + (p.y / 2.4 + 0.25) * 0.98, clamp(p.z / 1.2)) for p in q], out=(sg, 0, 0), smooth=True)
    for q in ties:                              # twine
        if q == ties[4]:
            v.tube([(q - 0.05, 0.66, 0.0), (q + 0.1, 0.72, 0.012), (q + 0.3, 0.66, 0.012), (q + 0.42, 0.78, 0.01)], 0.006, 3, "plastic_orange")
            continue
        P = [Vector(move(q, *p)) for p in prof]
        cen = Vector((q, 0, H / 2))
        with v.part():
            for a, b in zip(P, P[1:]):
                n = ((a + b) / 2 - cen).normalized() * 0.006
                v.face([a + n - Vector((0.007, 0, 0)), b + n - Vector((0.007, 0, 0)), b + n + Vector((0.007, 0, 0)), a + n + Vector((0.007, 0, 0))], "plastic_orange", out=n, dirt=0.8)
    for x, y, rr, sd in ((1.32, 0.3, 0.15, 1), (0.6, 0.72, 0.12, 2), (-0.7, -0.72, 0.14, 3), (1.25, -0.4, 0.1, 4)):       # what came off
        n = 7
        o = [(x + rr * (1 + 0.4 * math.sin(k * 2.4 + sd)) * math.cos(k * math.tau / n), y + rr * 0.8 * math.sin(k * math.tau / n)) for k in range(n)]
        with v.part():
            for k in range(n):
                j = (k + 1) % n
                q = [(*o[k], -0.01), (*o[j], -0.01), (x, y, rr * 0.42)]
                v.face(q, "sign_straw", [(0.1 * sd + (p[0] - x) / 2.4 + 0.2, 0.4 + (p[1] - y) / 1.2) for p in q], out=(0, 0, 1), smooth=True)
    c.box(L, W, H * 0.98, (0, 0, 0), base=True)


def cable_spool(s, v, c, rng):
    """Standing on its rims, axis along X."""
    R, W, r = 0.75, 0.94, 0.34
    ring = lambda x: math.sqrt(max(0.0, R * R - x * x))
    with v.at(0, 0, R, rx=14), v.at(ry=90):     # local z = the axle, +X of the world
        for sg in (-1, 1):
            z = W / 2 if sg > 0 else -W / 2 - 0.05
            with v.at(0, 0, z, rz=0 if sg > 0 else 35):
                xs = linspace(-R + 0.012, R - 0.012, 9)
                for k, (a, b) in enumerate(zip(xs, xs[1:])):
                    a, b, m = a + 0.004, b - 0.004, (a + b) / 2
                    cut = (0.0, 0.0) if (sg, k) != (1, 6) else (0.17, 0.09)       # one lost its end
                    v.plate([(a, -ring(a)), (m, -ring(m)), (b, -ring(b)), (b, ring(b) - cut[1]), (m, ring(m) - cut[0]), (a, ring(a) - cut[0] * 0.6)], 0.05, "planks_dark", wear=0.9, grain=(0, 1, 0))
            for k in range(6):
                a = math.radians(65 + 60 * k)
                v.bolt((0.25 * math.cos(a), 0.25 * math.sin(a), sg * (W / 2 + 0.05)), (0, 0, sg), 0.032, 0.03)
            v.face([(p[0], p[1], sg * (W / 2 + 0.053)) for p in kit.circle(0.055, 8)], "rubber", out=(0, 0, sg), dirt=0.4)
        v.lathe([(r, -W / 2), (r, W / 2)], 12, "planks_dark", smooth=False)
        v.lathe([(r, -0.40), (r + 0.1, -0.38), (r + 0.11, -0.12), (r + 0.05, -0.04), (r + 0.05, 0.14), (r, 0.17)], 14, "rubber", smooth=True)       # last layers of cable
    # the end of the cable
    v.tube(round_path([(-0.2, 0.2, R + 0.38), (-0.2, 0.43, R + 0.12), (-0.16, 0.50, 0.42), (-0.04, 0.66, 0.05), (0.2, 0.92, 0.03), (0.08, 1.2, 0.03), (-0.24, 1.14, 0.03), (-0.2, 0.86, 0.05), (0.12, 0.8, 0.085)], 3), 0.026, 4, "rubber", uvrand=False)
    with v.at(0, 0, R, rx=14), v.facing((W / 2 + 0.055, 0, 0), (1, 0)), v.at(0, 0, 0, ry=166):
        v.sign("this_side", 0.98, 0.2424, 0.0, 0.3, nx=1)
    c.cyl(R, W + 0.1, (-W / 2 - 0.05, 0, R), 14, axis=(1, 0, 0))


def pallet_stack(s, v, c, rng):
    def pallet(m, gone=(), mat="planks_dark"):
        with v.at(m=m):
            for k, y in enumerate((-0.46, 0.0, 0.46)):
                v.box(1.2, 0.045, 0.09, (0, y, 0.018), mat, base=True, grain=(1, 0, 0), uvrand=True)
            for k in range(6):
                if k in gone:
                    continue
                x = -0.545 + 0.218 * k
                v.board((x, -0.5, 0.118), (x + rng.uniform(-0.01, 0.01), 0.5 - (0.3 if k + 10 in gone else 0.0), 0.118), 0.14, 0.02, mat, jag=(0, 0.12 if k + 10 in gone else 0))
            for x in (-0.53, 0.0, 0.53):
                v.box(0.13, 1.0, 0.018, (x, 0, 0.0), mat, base=True, grain=(0, 1, 0), uvrand=True)
    z = 0.0
    for k in range(4):
        pallet(Matrix.Translation((rng.uniform(-0.05, 0.05) * (k > 0), rng.uniform(-0.05, 0.05) * (k > 0), z)) @ kit.mat_rot(0, 0, (0, 3, -5, 9)[k]), gone=((), (12,), (4,), (1, 15))[k], mat="planks_raw" if k == 2 else "planks_dark")
        z += 0.13
    m = Matrix.Translation((0.05, 0.62, 0.43)) @ kit.mat_rot(0, 0, 4) @ kit.mat_rot(62, 0, 0)
    pallet(m, gone=(2,))
    c.box(1.2, 1.02, z, (0, 0, 0), base=True)


# ---------------------------------------------------------------- pole

def telegraph_pole(s, v, c, rng):
    """8.5 m, crossarms along X, wires run along Y (Z in the game). The places where they are tied are in telegraph_pole.json."""
    lean = lambda p: Vector((p.x + 0.012 * p.z + 0.0016 * p.z * p.z, p.y - 0.006 * p.z, p.z)) if p.z > 0 else p
    pts = []
    with v.warp(lean):
        zz = [-1.0, 0.0, 0.5, 1.6, 2.8, 4.2, 5.6, 7.0, 8.4, 8.5]
        f0 = len(v.F)
        v.tube([(0, 0, z) for z in zz], 0.15, 8, "planks_dark", radii=[0.155, 0.152, 0.15, 0.146, 0.141, 0.134, 0.127, 0.119, 0.111, 0.08], wear=0.25, uvrand=False)
        for f in range(f0, len(v.F) - 2):                   # a trunk has neither joints nor nails: every side wears the same clean strip of one plank, there and back
            k = (f - f0) % 8
            v.FU[f] = tuple((lerp(0.632, 0.722, (q + k) % 2), 1.0 * uv[1]) for q, uv in zip((0, 1, 1, 0), v.FU[f]))
        for z, W, ry, xs in ((8.05, 2.5, 0.6, (-1.13, -0.72, 0.72, 1.13)), (7.25, 2.5, -2.6, (-1.13, -0.72, 0.72, 1.13))):
            with v.at(0, 0.15, z, ry=ry):
                v.board((-W / 2, 0, 0), (W / 2, 0, 0), 0.115, 0.09, "planks_dark", up=(0, 1, 0), seg=4)
                v.bolt((0, 0.045, 0), (0, 1, 0), 0.028, 0.03)
                for sg in (-1, 1):
                    if (sg, z) == (1, 7.25):            # its strut hangs on one bolt
                        v.bar((0.03, -0.022, -0.5), (0.13, -0.01, -1.12), 0.035, 0.006, "metal_rust", up=(0, 1, 0))
                        continue
                    v.bar((sg * 0.62, 0.05, -0.02), (sg * 0.015, -0.026, -0.52), 0.035, 0.006, "metal_rust", up=(0, 1, 0))
                for x in xs:
                    v.rod((x, 0, 0.05), (x, 0, 0.14), 0.011, 4, "metal_rust", caps=False)
                    with v.at(x, 0, 0.10):
                        v.lathe([(0.054, 0.0), (0.054, 0.035), (0.035, 0.065), (0.046, 0.09), (0.004, 0.128)], 6, "glass_dark" if (x, z) in ((0.72, 8.05), (-1.13, 7.25)) else "plastic_white")
                    pts.append(lean(v.M @ Vector((x, 0, 0.165))))
        for k in range(9):                                  # steps
            z = 2.7 + 0.42 * k
            if k in (3, 6):
                continue
            a = 90 if k % 2 else -90
            q = Vector((math.cos(math.radians(a - 18)), math.sin(math.radians(a - 18)), 0))
            v.rod(q * 0.12 + Vector((0, 0, z)), q * 0.27 + Vector((0, 0, z + 0.01)), 0.012, 3, "metal_rust")
        v.lathe([(0.125, 8.44), (0.118, 8.52), (0.004, 8.58)], 9, "metal_rust", smooth=False)
        v.box(0.16, 0.012, 0.09, (0.0, 0.145, 2.2), "plastic_white")
        for i in range(3):                                  # paper goes round the wood
            a0, a1 = (math.radians(lerp(48, 132, (i + q) / 3)) for q in (0, 1))
            q = 0.1525
            v.face([(q * math.cos(a), q * math.sin(a), z) for a, z in ((a0, 1.28), (a1, 1.28), (a1, 1.58), (a0, 1.58))], "sign_lost", [(i / 3, 0), ((i + 1) / 3, 0), ((i + 1) / 3, 1), (i / 3, 1)], out=(0, 1, 0), smooth=True)
        v.tube([(0.125, 0.06, 7.0), (0.14, 0.07, 5.0), (0.15, 0.075, 2.6), (0.155, 0.08, 0.0)], 0.011, 4, "metal_rust")       # earth wire
    c.tube([(0, 0, -1.0), (0, 0, 0.0), (0.075, -0.025, 4.2), (0.218, -0.05, 8.5)], 0.14, 8, caps=True)
    v.stain((0, 0, 0.0), (0.4, 0.4, 0.9), 0.45)
    v.stain((0, 0, 5.4), (0.3, 0.3, 1.1), 0.25)
    kit.write_json("telegraph_pole", {
        "about": "Where the wires are tied, in the pole's own axes (Y up, metres). Crossarms run along x, wires run along z: join insulator i of one pole with insulator i of the next.",
        "insulators": [kit.godot(p) for p in pts], "arms": [[0, 1, 2, 3], [4, 5, 6, 7]], "height": 8.5})


def BUILD(i):
    s = kit.Structure(i, seed=600 + IDS.index(i), reach=1.0, rise=0.22, sharp=47.0 if i == "telegraph_pole" else 38.0)     # its trunk has eight sides
    globals()[i](s, s.v, s.c, s.v.rng)
    return s
