"""Saloon cars of no make at all: burnt out in the desert, or dead on the deck of a lorry. Cheap, they are scattered about.
saloon() builds one with its front to +Y; z = 0 is the ground when it stands on tyres."""
import math
import random

import kit
import parts
from kit import Vector, clamp, fbm, lerp, linspace, smooth

IDS = ["wreck_car_a", "wreck_car_b"]
SHOTS = {
    "wreck_car_a": dict(views=[(38, 14, 8.2, (0, 0, 0.6), 36), (-148, 20, 8.2, (0, 0, 0.6), 36)], cars=[(2.6, 0.4, 0, 10)]),
    "wreck_car_b": dict(views=[(42, 14, 8.2, (0, 0, 0.6), 36), (-140, 22, 8.2, (0, 0, 0.6), 36)], cars=[(-2.7, 0.3, 0, -8)]),
}
AF, AR = 1.42, -1.36            # axles
TOP = [(2.22, 0.80), (1.60, 0.868), (0.98, 0.93), (-1.30, 0.95), (-1.75, 0.918), (-2.20, 0.88)]     # upper edge of the side panels


def zt(y):
    for (a, za), (b, zb) in zip(TOP, TOP[1:]):
        if b <= y <= a:
            return lerp(za, zb, (y - a) / (b - a))
    return TOP[0][1] if y > 0 else TOP[-1][1]


def saloon(v, seed=1, paint="metal_rust", lid=None, roof=None, inside="iron_dark", trim="metal_dark_rust", hood="shut", boot="shut", gone=(), wheels="rims", seats=True, engine=False,
           glass=False, dents=0.03, sag=0.05, lamps="iron_dark", under=False):
    """hood, boot: shut, open or gone. gone: missing doors, of "FL FR RL RR" (L = -x). wheels: rims, tyres or none. under = also the
    side that nobody sees unless it lies on its roof."""
    rng = random.Random(seed)
    lid, roof = lid or paint, roof or paint

    def X(y, z, s=1):
        w = 0.875 - (0.05 * ((0.62 - z) / 0.36) ** 2 if z < 0.62 else 0.075 * ((z - 0.62) / 0.33) ** 2)
        w *= 1 - 0.11 * smooth(1.2, 2.35, abs(y)) ** 1.6
        return w - dents * max(0.0, fbm((y * 1.1, z * 1.4, s * 3.0), 1.0, 2, seed)) * 1.6

    # ---------- sides
    for s in (-1, 1):
        k = "R" if s > 0 else "L"
        arch = lambda a0: [(a0 + 0.39 * math.cos(math.radians(a)), 0.30 + 0.38 * math.sin(math.radians(a))) for a in (180, 142, 110, 70, 38, 0)]
        O = [(-2.26, 0.42)] + arch(AR) + [(-0.95, 0.24), (1.01, 0.24)] + arch(AF) + [(2.26, 0.42), (2.28, 0.64), (2.22, 0.80), (1.60, zt(1.6)), (0.98, 0.93)]
        for name, a, b in (("F", 0.86, -0.10), ("R", -0.14, -0.95)):
            if name + k in gone:
                O += [(a, zt(a)), (a - 0.02, 0.32), (b, 0.32) if name == "F" else (b + 0.06, 0.62), (b, zt(b))] if name == "F" else [(a, zt(a)), (a, 0.32), (-0.86, 0.32), (b, 0.66), (b, zt(b))]
            else:
                O += [(a, zt(a)), (b, zt(b))]
        O += [(-1.30, 0.95), (-1.75, zt(-1.75)), (-2.20, 0.88), (-2.28, 0.64)]
        O = kit.ccw(O)
        P, T = kit.triangulate(O, (), 0.55, 0.0, seed)
        for off, m, sg in ((0.0, paint, 1), (0.045, inside, -1)):
            with v.part(b=0.5 + 0.2 * s, uvrand=True):
                for t in T:
                    v.face([(s * (X(*P[i], s) - off), P[i][0], P[i][1]) for i in t], m, out=(s * sg, 0, 0), smooth=True, wear=0.15 if off == 0 else 0.0)
        with v.part():
            for a, b in zip(O, O[1:] + O[:1]):
                q = [(s * X(*a, s), *a), (s * X(*b, s), *b), (s * (X(*b, s) - 0.045), *b), (s * (X(*a, s) - 0.045), *a)]
                v.face(q, paint, out=(0, (b[1] - a[1]), -(b[0] - a[0])), wear=0.9)
        # gaps round the doors
        for y in (0.87, -0.12, -0.99):
            zz = [0.3 if y > -0.5 else 0.66, 0.66 if y > -0.5 else 0.8, zt(y) - 0.005]
            with v.part():
                for z0, z1 in zip(zz, zz[1:]):
                    v.face([(s * (X(y, z0, s) + 0.004), y - 0.009, z0), (s * (X(y, z0, s) + 0.004), y + 0.009, z0), (s * (X(y, z1, s) + 0.004), y + 0.009, z1), (s * (X(y, z1, s) + 0.004), y - 0.009, z1)],
                           "iron_dark", out=(s, 0, 0), dirt=0.5)
        # wings: from the side panel to the lids
        for st in ((2.22, 1.60, 0.98), (-1.30, -1.75, -2.20)):
            with v.part(b=0.5 + 0.2 * s):
                for a, b in zip(st, st[1:]):
                    q = [(s * X(a, zt(a), s), a, zt(a)), (s * 0.7, a, zt(a) + 0.012), (s * 0.7, b, zt(b) + 0.012), (s * X(b, zt(b), s), b, zt(b))]
                    v.face(q, paint, out=(0, 0, 1), smooth=True, wear=0.3)
                    v.face([(x, y, z - 0.015) for x, y, z in q], inside, out=(0, 0, -1))
        # back pillar: a broad one
        q = [(s * 0.795, -1.34, 0.95), (s * 0.795, -1.0, 0.95), (s * 0.615, -0.68, 1.40), (s * 0.615, -0.86, 1.40)]
        with v.part():
            v.face(q, paint, out=(s, 0, 0.3), wear=0.5)
            v.face([(x - s * 0.04, y, z) for x, y, z in q], inside, out=(-s, 0, -0.3))
            for a, b in ((0, 3), (1, 2)):
                v.face([q[a], q[b], (q[b][0] - s * 0.04, *q[b][1:]), (q[a][0] - s * 0.04, *q[a][1:])], paint, out=(0, -1 if a == 0 else 1, 0.4), wear=0.9)
        v.bar((s * 0.775, 0.95, 0.92), (s * 0.605, 0.22, 1.405), 0.05, 0.045, paint, up=(0, 1, 0))
        v.bar((s * 0.80, -0.12, 0.93), (s * 0.62, -0.18, 1.41), 0.03, 0.07, paint, up=(0, 1, 0))
    # ---------- roof
    d = rng.uniform(-0.3, 0.3)
    with v.at(-0.63, -0.86, 1.40):
        v.sheet(1.26, 1.1, roof, 0.035, 3, 3, lambda x, y: 0.05 * (1 - ((x - 0.63) / 0.63) ** 2) - sag * math.exp(-((x - 0.63 - d) / 0.4) ** 2 - ((y - 0.5) / 0.4) ** 2), wear=0.8, back=inside)
    # ---------- lids
    for state, ya, yb, hinge in ((hood, 0.99, 2.22, 1), (boot, -1.31, -2.20, -1)):
        if state == "gone":
            continue
        n = 3 if hinge > 0 else 2
        L = abs(yb - ya)
        rise = zt(yb) - zt(ya)
        an = {"shut": 0.0, "open": 52.0 if hinge > 0 else 68.0}[state]
        with v.at(0, ya, zt(ya) + 0.012, rz=0 if hinge > 0 else 180), v.at(rx=math.degrees(math.atan2(rise, L)) + an), v.at(-0.69, 0, 0):
            v.sheet(1.38, L, lid, 0.02, 2, n, lambda x, y: 0.045 * (1 - ((x - 0.69) / 0.69) ** 2) + (0.03 * math.sin(y * 4 + seed) if state == "open" else -0.02 * max(0, fbm((x, y, seed), 1.3, 2, seed))), wear=0.8, back=inside)
    # ---------- front and back
    for s, y, mt in ((1, 2.27, trim), (-1, -2.27, paint)):
        w = X(2.25, 0.62)
        with v.part():
            q = [(-w, 0.42), (w, 0.42), (w, 0.62), (X(2.22, 0.8) - 0.005, 0.80 if s > 0 else 0.88), (-X(2.22, 0.8) + 0.005, 0.80 if s > 0 else 0.88), (-w, 0.62)]
            f = lambda x, z: y - s * (0.10 * (x / w) ** 2 + (0.03 if z > 0.7 else 0.0))
            for p in ([q[0], (0, 0.42), (0, 0.62), q[5]], [(0, 0.42), q[1], q[2], (0, 0.62)], [q[5], (0, 0.62), (0, q[4][1] + 0.05), q[4]], [(0, 0.62), q[2], q[3], (0, q[3][1] + 0.05)]):
                v.face([(x, f(x, z), z) for x, z in p], paint, out=(0, s, 0), wear=0.3)
                v.face([(x, f(x, z) - s * 0.03, z) for x, z in p], inside, out=(0, -s, 0))
        if s > 0:
            v.box(0.86, 0.02, 0.2, (0, y + 0.006, 0.66), "iron_dark", faces="xXYzZ")
            for z in (0.62, 0.7):
                v.box(0.84, 0.02, 0.018, (0, y + 0.022, z), trim, faces="YzZ")
            for x in (-0.6, 0.6):
                v.cyl(0.095, 0.05, (x, y - 0.065, 0.66), 8, lamps, axis=(0, 1, 0), caps=True, smooth=False)
        else:
            for x in (-0.62, 0.62):
                v.box(0.26, 0.03, 0.12, (x, y + 0.03, 0.68), "plastic_red" if glass else "iron_dark", faces="xXyzZ")
        tilt = rng.uniform(-0.08, 0.08)
        v.sweep([(-0.02, -0.055), (0.02, -0.055), (0.02, 0.055), (-0.02, 0.055)], [(-0.86, s * 1.98, 0.48 - tilt), (-0.80, s * 2.3, 0.48 - tilt), (0.80, s * 2.34, 0.48 + tilt), (0.86, s * 1.98, 0.48 + tilt)][::s],
                "chrome" if glass else trim, wear=0.6)
    # ---------- inside
    v.box(1.5, 0.3, 0.24, (0, 0.86, 0.69), inside, base=True)
    v.box(1.5, 0.4, 0.04, (0, -1.15, 0.9), inside, base=True)
    with v.part():
        for z, o in ((0.28, 1), (0.262, -1)):
            v.face([(-0.78, -2.2, z), (0.78, -2.2, z), (0.78, 2.2, z), (-0.78, 2.2, z)], inside if not under or o > 0 else trim, out=(0, 0, o), dirt=0.7)
        for y in (0.99, 0.975):
            v.face([(-0.76, y, 0.28), (0.76, y, 0.28), (0.76, y, 0.72), (-0.76, y, 0.72)], inside, out=(0, 1 if y == 0.99 else -1, 0), dirt=0.7)
    if seats:
        for x in (-0.36, 0.36):
            v.box(0.5, 0.48, 0.24, (x, 0.12, 0.28), trim, base=True, faces="xXYyZ", dirt=0.8)
            with v.at(x, -0.14, 0.46, rx=12):
                v.box(0.48, 0.09, 0.5, (0, 0, 0), trim, base=True, faces="xXYyZ", dirt=0.8)
        with v.at(0, -0.86, 0.44, rx=18):
            v.box(1.3, 0.1, 0.5, (0, 0, 0), trim, base=True, faces="xXYyZ", dirt=0.8)
    if engine:
        v.box(0.42, 0.62, 0.42, (0, 1.5, 0.3), "metal_dark_rust", base=True)
        v.box(0.2, 0.56, 0.1, (0.08, 1.5, 0.72), "iron_dark", base=True)
        if not under:
            v.cyl(0.16, 0.09, (-0.12, 1.62, 0.76), 8, "metal_rust", smooth=False)
    if glass:
        for q in (((-0.74, 0.92, 0.95), (0.74, 0.92, 0.95), (0.59, 0.27, 1.38), (-0.59, 0.27, 1.38)), ((-0.72, -1.28, 0.96), (0.72, -1.28, 0.96), (0.58, -0.84, 1.38), (-0.58, -0.84, 1.38))):
            n = 1 if q[0][1] > 0 else -1
            with v.part():
                v.face(q, "glass_dirty", out=(0, n, 1))
                v.face([(x, y - n * 0.01, z - 0.01) for x, y, z in q], "glass_dirty", out=(0, -n, -1))
    # ---------- wheels
    if wheels != "none":
        for x in (-1, 1):
            for y in (AF, AR):
                r = 0.31 if wheels == "tyres" else 0.2
                if wheels == "tyres":
                    parts.tyre(v, r, 0.18, (x * 0.72, y, 0.31), (1, 0, 0), 12)
                v.cyl(0.2, 0.15, (x * 0.72 - 0.075, y, 0.31), 8, trim, axis=(1, 0, 0), smooth=False)
    if under:
        v.rod((-0.7, AF, 0.31), (0.7, AF, 0.31), 0.035, 4, "metal_rust", caps=False)
        v.rod((-0.7, AR, 0.31), (0.7, AR, 0.31), 0.045, 4, "metal_rust", caps=False)
        v.box(0.22, 0.26, 0.2, (0, AR, 0.29), "metal_rust")
        v.rod((0, AR, 0.27), (0, 0.9, 0.25), 0.035, 4, "metal_rust", caps=False)
        v.tube([(0.3, 1.2, 0.25), (0.34, 0.2, 0.22), (0.3, -0.9, 0.24), (0.42, -2.3, 0.22)], 0.028, 4, "metal_dark_rust", caps=False)
        v.box(0.5, 0.75, 0.1, (-0.3, -1.95, 0.2), "metal_dark_rust")


def body_col(c, lift=0.0):
    """Two boxes: hull and cabin."""
    c.box(1.74, 4.56, 0.66, (0, 0, 0.26 + lift), base=True)
    c.box(1.56, 2.2, 0.5, (0, -0.2, 0.92 + lift), base=True, taper=(0.8, 0.52))


def BUILD(i):
    b_ = i.endswith("_b")
    s = kit.Structure(i, seed=503 if b_ else 501, reach=1.4, rise=0.25)
    v, c = s.v, s.c
    rng = v.rng
    if not b_:
        with v.at(0, 0, -0.13, ry=1.5, rx=-0.6):
            saloon(v, 5, "metal_rust", "metal_white_rust", "metal_dark_rust", hood="shut", boot="open", gone=("FL",), sag=0.12)
        with c.at(0, 0, -0.13):
            body_col(c)
        with v.at(-1.75, 0.75, 0.03, rz=24, ry=4):          # the door
            v.box(0.9, 0.62, 0.05, (0, 0, 0), "metal_rust", c=0.0)
    else:
        for g in (v, c):                                      # on its roof
            with g.at(0.02, 0, 1.36, ry=180), g.at(rx=5.5, ry=2.5):
                if g is v:
                    saloon(v, 9, "metal_dark_rust", "metal_rust", "metal_rust", inside="metal_dark_rust", hood="gone", boot="shut", gone=("FR", "RR"), sag=0.2, seats=False, engine=True, under=True)
                else:
                    body_col(c)
    for k in range(6):
        v.stain((rng.uniform(-0.8, 0.8), rng.uniform(-2, 2), rng.uniform(0.3, 1.2)), (0.5, 0.5, 0.4), rng.uniform(0.2, 0.5))
    return s
