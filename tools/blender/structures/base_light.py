"""What stands up on the base and gives light or looks round. Front = +Y (the game's -Z).

floodlight_mast  16 m: concrete foot with a hazard band, square lattice, six lamps that look down to the front
guard_tower      12 m on four legs that cars fit between; the guard is made of cardboard
searchlight      on a round base that can be driven over; "yaw" turns, "pitch" hangs on it and tips, the lamp hangs on "pitch"
runway_light     flush with the ground, no collision
radar_spin       a cone to ride round (radius 6 m at its foot) with a big aerial on top that turns ("dish")
antenna_mast     38 m, red and white, with somebody's weather balloon in it
"""
import math

import a51
import kit
import parts
from a51 import curve, flat, lattice, linspace, strip
from kit import Vector, lerp, rad

IDS = ["floodlight_mast", "guard_tower", "searchlight", "runway_light", "radar_spin", "antenna_mast"]
SHOTS = {
    "floodlight_mast": dict(night=True, views=[(34, 5, 34, (0, 3, 7.4), 30), (28, 8, 9, (0, 0, 1.2), 32), (18, -14, 9, (0, 0.4, 15.0), 34)], cars=[(2.6, 6.0, 0, 200)]),
    "guard_tower": dict(night=True, views=[(32, 5, 30, (0, 0, 6.0), 30), (22, -12, 12, (0, 0, 9.8), 34)], cars=[(0.2, 1.0, 0, 4)]),
    "searchlight": dict(night=True, views=[(48, 8, 11, (0, 0, 1.7), 32), (200, 10, 10, (0, 0, 1.6), 32)], cars=[(-3.6, -1.2, 0, 30)]),
    "runway_light": dict(night=True, views=[(30, 14, 2.6, (0, 0, 0.1), 32)], cars=[(1.1, -0.6, 0, 10)]),
    "radar_spin": dict(night=True, views=[(30, 9, 26, (0, 0, 3.4), 30), (200, 14, 20, (0, 0, 2.6), 30)], cars=[(-3.4, 1.8, 0.62, 28, 0, 24)]),
    "antenna_mast": dict(night=True, views=[(30, 6, 62, (0, 0, 18.6), 26), (30, 5, 11, (0, 0, 2.2), 30), (30, -10, 15, (0, 0, 21.0), 32)], cars=[(3.4, 4.0, 0, 20)]),
}


def cone_foot(g, prof, n, mats, wear=0.25):
    """Round foot from (radius, height) pairs; mats names the material of every piece between two of them."""
    A = [rad(360.0 * i / n) for i in range(n)]
    P = [[(r * math.cos(a), r * math.sin(a), z) for a in A] for r, z in prof]
    run = [0.0]
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        run.append(run[-1] + math.hypot(r1 - r0, z1 - z0))
    with g.part():
        for i in range(len(prof) - 1):
            if mats[i] is None:
                continue
            k = 2 * math.pi * max(prof[i][0], prof[i + 1][0]) / n
            if mats[i].startswith("hazard"):                                    # a whole number of stripes, or the last one is cut in half
                k = max(1, round(k * n / 1.6)) * 1.6 / n
            for j in range(n):
                q = (j + 1) % n
                a, b = P[i][j], P[i][q]
                g.face([a, b, P[i + 1][q], P[i + 1][j]], mats[i], [(j * k, run[i]), ((j + 1) * k, run[i]), ((j + 1) * k, run[i + 1]), (j * k, run[i + 1])],
                       out=(a[0] + b[0], a[1] + b[1], 0.4), smooth=True, wear=wear)
        if prof[-1][0] > 0.01:
            g.face(P[-1], mats[-1] if len(mats) >= len(prof) else mats[len(prof) - 2], out=(0, 0, 1), wear=wear)


def spike(c, w0, w1, z0, z1):
    """Collision of a lattice mast."""
    q = lambda w, z: [(sx * w / 2, sy * w / 2, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    a, b = q(w0, z0), q(w1, z1)
    with c.part():
        for i in range(4):
            j = (i + 1) % 4
            c.face([a[i], a[j], b[j], b[i]], out=(a[i][0] + a[j][0], a[i][1] + a[j][1], 0))
        c.face(a, out=(0, 0, -1))
        c.face(b, out=(0, 0, 1))


def lamp_box(g, p, d, w, h, t, mat="lamp_flood", body="metal_grey", visor=True):
    """Floodlight for many copies: 18 triangles."""
    d = Vector(d).normalized()
    with g.at(m=kit.Matrix.Translation(Vector(p)) @ kit.frame(d, (0, 0, 1))):
        F = [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)]
        B = [(x * 0.62, y * 0.62, -t) for x, y, _ in F]
        with g.part():
            for i in range(4):
                j = (i + 1) % 4
                g.face([F[i], F[j], B[j], B[i]], body, out=(F[i][0] + F[j][0], F[i][1] + F[j][1], 0), wear=0.4)
            g.face(B, body, out=(0, 0, -1))
        k = 0.88
        g.face([(x * k, y * k, 0.006) for x, y, _ in F], mat, out=(0, 0, 1))
        g.face(F, body, out=(0, 0, 1))
        for o in (1, -1) if visor else ():
            with g.part():
                g.face([F[2], F[3], (-w / 2, h / 2 - 0.05, t * 0.7), (w / 2, h / 2 - 0.05, t * 0.7)], body, out=(0, o, 0))


def climb(g, p0, p1, w=0.42, n=(0, -1, 0), pitch=0.42, mat="metal_grey"):
    """Ladder nobody looks at closely: flat rails and rungs."""
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0).normalized()
    s = d.cross(Vector(n)).normalized() * (w / 2)
    for q in (-1, 1):
        flat(g, p0 + s * q, p1 + s * q, 0.05, mat, n)
    for i in range(1, int((p1 - p0).length / pitch)):
        q = p0 + d * (pitch * i)
        flat(g, q - s, q + s, 0.04, mat, n)


# ------------------------------------------------------------------------------------------------- floodlight

def floodlight_mast():
    s = a51.Thing("floodlight_mast", seed=701, reach=2.5, rise=0.5, rays=24, grime=0.4)
    v, c = s.v, s.c
    foot = [(1.30, -0.06), (0.98, 0.14), (0.80, 0.42), (0.72, 0.62), (0.66, 1.22), (0.58, 1.30)]
    cone_foot(v, foot, 12, ["concrete", "concrete", "concrete", "hazard", "concrete"])
    cone_foot(c, [(1.30, -0.06), (0.80, 0.42), (0.66, 1.30)], 8, ["concrete"] * 2)
    c.face([(1.30 * math.cos(rad(45 * i)), 1.30 * math.sin(rad(45 * i)), -0.06) for i in range(8)], out=(0, 0, -1))
    spike(c, 0.72, 0.42, 1.2, 14.1)
    a51.box(c, (-1.45, -0.45, 14.1), (1.45, 0.6, 16.0))
    if a51.GREY:
        spike(v, 0.72, 0.42, 1.2, 14.1)
        a51.box(v, (-1.45, -0.45, 14.1), (1.45, 0.6, 16.0), "metal_grey")
        return s
    lattice(v, (0, 0, 1.28), (0, 0, 15.6), 0.66, 0.34, 4, 11, 0.032, "metal_grey", web=1.3)
    v.box(0.78, 0.78, 0.05, (0, 0, 1.31), "metal_grey")
    climb(v, (0, -0.34, 1.3), (0, -0.23, 13.9))
    v.box(0.4, 0.22, 0.62, (0.0, 0.42, 1.85), "metal_grey", c=0.02)
    # head: two beams, six lamps that look down to the front, a grating to stand on behind them
    for z in (14.72, 15.52):
        v.box(2.5, 0.09, 0.09, (0, 0.24, z), "metal_grey")
        for sx in (-1, 0, 1):
            d = Vector((sx * 0.28, 1.0, -0.52))
            p = Vector((sx * 0.88, 0.28, z - 0.04)) + d.normalized() * 0.34
            lamp_box(v, p, d, 0.72, 0.52, 0.32)
    v.box(1.5, 0.75, 0.04, (0, -0.42, 13.95), "metal_grey")
    for x in (-0.74, 0.74):
        flat(v, (x, -0.78, 13.95), (x, -0.78, 14.95), 0.05, "metal_grey", (0, 1, 0))
        flat(v, (x, -0.06, 13.95), (x, -0.06, 14.95), 0.05, "metal_grey", (0, 1, 0))
    for z in (14.45, 14.95):
        flat(v, (-0.74, -0.78, z), (0.74, -0.78, z), 0.04, "metal_grey", (0, 1, 0))
        for x in (-0.74, 0.74):
            flat(v, (x, -0.78, z), (x, -0.06, z), 0.04, "metal_grey", (1, 0, 0))
    with v.at(0, 0, 15.6):
        v.cyl(0.10, 0.12, (0, 0, 0), 6, "metal_grey", wear=0)
        v.lathe([(0.12, 0.12), (0.12, 0.30), (0.004, 0.38)], 7, "beacon_red")
    s.lamp((0, 1.0, 14.9), (0, 1, -0.55), "flood")
    return s


# ------------------------------------------------------------------------------------------------- guard tower

LEG0, LEG1, FL = 2.75, 1.75, 8.4                # legs at the ground and under the platform (from the middle), height of the platform


def cutout(g, at, yaw, k=1.22):
    """The guard. Flat, printed on one side with a white edge all round, held up by a stick."""
    half = [(0.0, 1.78), (0.12, 1.76), (0.18, 1.66), (0.21, 1.58), (0.12, 1.57), (0.11, 1.45), (0.07, 1.38), (0.25, 1.32), (0.30, 1.18), (0.31, 0.86), (0.23, 0.84), (0.22, 0.80), (0.21, 0.0), (0.05, 0.0), (0.0, 0.76)]
    out = [(x * k, z * k) for x, z in half + [(-x, z) for x, z in reversed(half[1:-1])]]
    edge = [(0.0, 1.85), (0.16, 1.82), (0.25, 1.68), (0.27, 1.53), (0.17, 1.51), (0.16, 1.42), (0.31, 1.36), (0.37, 1.18), (0.37, 0.80), (0.27, 0.76), (0.26, 0.0)]
    edge = [(x * k, z * k) for x, z in edge + [(-x, z) for x, z in reversed(edge[1:])]]
    F = lambda pts, y, mat: g.face([(x * k, y, z * k) for x, z in pts], mat, out=(0, 1, 0))
    with g.at(at[0], at[1], at[2], rz=yaw):
        for o, y, mat, n in ((edge, 0.006, "edge_white", 1), (out, 0.018, "mil_green", 1), (edge, -0.006, "cardboard", -1)):
            P, T = kit.triangulate(kit.ccw(o), [], None)
            with g.part():
                for t in T:
                    g.face([(P[i][0], y, P[i][1]) for i in t], mat, out=(0, n, 0))
        F([(-0.105, 1.41), (0.105, 1.41), (0.11, 1.56), (-0.11, 1.56)], 0.024, "edge_white")       # face: two dots and a line will do
        for x in (-0.045, 0.045):
            F([(x - 0.02, 1.49), (x + 0.02, 1.49), (x + 0.02, 1.53), (x - 0.02, 1.53)], 0.030, "paint_black")
        F([(-0.055, 1.44), (0.055, 1.44), (0.045, 1.458), (-0.045, 1.458)], 0.030, "paint_black")
        for n in ((1, 0, 0), (0, 1, 0)):
            flat(g, (0, -0.02, 1.0 * k), (0, -0.55, 0.0), 0.05, "planks_raw", n)


def guard_tower():
    s = a51.Thing("guard_tower", seed=711, reach=3.0, rise=0.6, rays=26, grime=0.4)
    v, c, vc = s.v, s.c, s.vc
    CZ, RF = FL + 0.28, 11.35
    leg = lambda sx, sy, z: Vector((sx * lerp(LEG0, LEG1, z / FL), sy * lerp(LEG0, LEG1, z / FL), z))
    for sx in (-1, 1):
        for sy in (-1, 1):
            f = [(0.95, -0.06), (0.62, 0.2), (0.44, 0.55), (0.38, 0.95)]
            with vc.at(sx * LEG0, sy * LEG0, 0):
                cone_foot(v, f, 10, ["concrete", "concrete", "hazard"])
                cone_foot(c, f[:1] + f[2:], 8, ["concrete"] * 2)
                c.face([(0.95 * math.cos(rad(45 * i)), 0.95 * math.sin(rad(45 * i)), -0.06) for i in range(8)], out=(0, 0, -1))
            vc.bar(leg(sx, sy, 0.8), leg(sx, sy, FL + 0.05), 0.22, 0.22, "metal_grey", up=(sx, sy, 0), caps=False)
    vc.box(4.5, 4.5, 0.28, (0, 0, FL + 0.14), "metal_grey")
    a51.box(c, (-2.25, -2.25, CZ), (2.25, 2.25, CZ + 1.15))
    vc.box(5.3, 5.3, 0.14, (0, 0, RF), "mil_sheet_dark")
    for sx in (-1, 1):
        for sy in (-1, 1):
            vc.bar((sx * 2.16, sy * 2.16, CZ), (sx * 2.16, sy * 2.16, RF), 0.14, 0.14, "metal_grey", caps=False)
    if a51.GREY:
        a51.box(v, (-2.25, -2.25, CZ), (2.25, 2.25, CZ + 1.15), "mil_sheet")
        return s
    # bracing: only above the cars
    for a in range(4):
        d = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
        p, q = d[a], d[(a + 1) % 4]
        o = (p[0] + q[0], p[1] + q[1], 0)
        for z0, z1 in ((3.5, FL - 0.1),):
            flat(v, leg(*p, z0), leg(*q, z1), 0.11, "metal_grey", o)
            flat(v, leg(*q, z0), leg(*p, z1), 0.11, "metal_grey", o)
        v.bar(leg(*p, 3.4), leg(*q, 3.4), 0.14, 0.14, "metal_grey", caps=False)
    # parapet of corrugated steel, open on the inside, a light under the platform and one under the roof
    for n in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        with v.facing((n[0] * 2.25, n[1] * 2.25, CZ), n):
            v.box(4.5, 0.05, 1.15, (0, -0.025, 0.575), "mil_sheet", faces="yYZ")
            v.box(4.56, 0.12, 0.07, (0, -0.03, 1.17), "metal_grey")
            for x in (-0.75, 0.75):
                v.box(0.08, 0.08, RF - CZ - 1.2, (x, -0.09, (RF - CZ + 1.2) / 2), "metal_grey", faces="xXyY")
    for n in ((0, 1), (0, -1)):
        a51.wall_mark(v, "tower_4", 3.6, (n[0] * 2.262, n[1] * 2.262, CZ + 0.62), n)
    for n in ((1, 0), (-1, 0)):
        a51.wall_mark(v, "feel_watched", 4.1, (n[0] * 2.262, n[1] * 2.262, CZ + 0.62), n)
    # roof: low pyramid
    with v.part():
        e, z0, z1 = 2.72, RF + 0.07, RF + 0.62
        q = [(-e, -e, z0), (e, -e, z0), (e, e, z0), (-e, e, z0)]
        for i in range(4):
            v.face([q[i], q[(i + 1) % 4], (0, 0, z1)], "mil_sheet_dark", out=(q[i][0] + q[(i + 1) % 4][0], q[i][1] + q[(i + 1) % 4][1], 3), wear=0.2)
    with c.part():
        for i in range(4):
            c.face([q[i], q[(i + 1) % 4], (0, 0, z1)], out=(q[i][0] + q[(i + 1) % 4][0], q[i][1] + q[(i + 1) % 4][1], 3))
        c.face(q, out=(0, 0, -1))
    v.face(q, "mil_sheet_dark", out=(0, 0, -1))                                # the eaves, from below
    v.box(1.3, 0.34, 0.06, (0, 0, RF - 0.10), "lamp_warm")
    v.box(0.9, 0.9, 0.05, (0, 0, FL - 0.02), "lamp_warm")
    a51.beacon(v, (0, 0, RF + 0.58), 0.13)
    cutout(v, (0.0, 1.55, CZ + 0.15), 6.0)
    v.box(0.7, 0.8, 0.15, (0, 1.4, CZ + 0.075), "planks_raw")
    # his lamp, his chair, his sign
    with v.at(-1.2, 2.22, CZ + 1.18):
        v.rod((0, 0, 0), (0, 0, 0.32), 0.04, 5, "metal_grey", caps=False)
        lamp_box(v, (0, 0.34, 0.45), (-0.25, 1, -0.32), 0.62, 0.62, 0.42)
    climb(v, leg(-1, -1, 0.9) + Vector((0.42, 0.42, 0)), (-1.35, -1.35, FL), 0.42, (1, 1, 0))
    s.lamp((0, 0, FL - 0.5), (0, 0, -1), "warm")
    return s


# ------------------------------------------------------------------------------------------------- searchlight

def searchlight():
    s = a51.Thing("searchlight", seed=721, reach=2.0, rise=0.4, rays=30, grime=0.35)
    v, c = s.v, s.c
    L = curve([("a", 6.0, 30.0)], deg=8.0)                                      # 3 m out, 0.8 m up: rides like a kerb for giants
    R0 = 0.95 + L[-1][0]
    prof = [(R0 - u, z + a51.dip(u, 1.2)) for u, z, a, q in L]
    cone_foot(v, prof + [(0.95, prof[-1][1] + 0.001)], 24, ["concrete_panel"] * (len(prof) - 2) + ["hazard", "hazard", "concrete_floor"])
    cone_foot(c, prof, 16, ["concrete"] * len(prof))
    c.face([(prof[0][0] * math.cos(rad(22.5 * i)), prof[0][0] * math.sin(rad(22.5 * i)), prof[0][1]) for i in range(16)], out=(0, 0, -1))
    T = prof[-1][1]
    c.cyl(0.62, 0.9, (0, 0, T), 10)
    a51.box(c, (-1.05, -0.75, T + 0.9), (1.05, 0.75, T + 2.3))
    for i in range(24):                                                         # small lights round the edge, let into it
        if i % 3 == 0:
            a = rad(15 * i + 7.5)
            r = R0 - L[-3][0]
            a51.disc_lamp(v, (r * math.cos(a), r * math.sin(a), prof[-3][1] + 0.012), (math.cos(a) * 0.35, math.sin(a) * 0.35, 1), 0.055, "lamp_warm", seg=6, out=0.01)
    v.cyl(0.66, 0.34, (0, 0, T), 14, "metal_grey", c=0.04)
    y = s.joint("yaw", (0, 0, T + 0.34), hide=(0, 0, T + 0.2))
    z = T + 0.34
    y.cyl(0.60, 0.16, (0, 0, z), 14, "iron_dark", c=0.02)
    y.box(2.0, 0.44, 0.24, (0, 0, z + 0.28), "mil_green", c=0.03)
    PZ = z + 1.32
    for sx in (-1, 1):
        with y.part():
            q = [(-0.22, z + 0.16), (0.22, z + 0.16), (0.16, PZ + 0.16), (-0.16, PZ + 0.16)]
            for k, x in enumerate((sx * 0.90, sx * 1.02)):
                y.face([(x, a, b) for a, b in q], "mil_green", out=((-sx, sx)[k], 0, 0), wear=0.3)
            for i in range(4):
                a, b = q[i], q[(i + 1) % 4]
                y.face([(sx * 0.90, *a), (sx * 1.02, *a), (sx * 1.02, *b), (sx * 0.90, *b)], "mil_green", out=(0, a[0] + b[0], a[1] + b[1] - z - PZ), wear=0.5)
        y.cyl(0.13, 0.12, (sx * 1.0, 0, PZ), 8, "steel", axis=(sx, 0, 0))
    y.box(0.5, 0.34, 0.5, (0.55, -0.42, z + 0.52), "metal_grey", c=0.03)
    y.box(0.34, 0.02, 0.2, (0.55, -0.60, z + 0.58), "screen_green")
    p = s.joint("pitch", (0, 0, PZ), hide=(0, 0, T + 0.2), on="yaw", tip=32.0)
    with p.at(0, 0, PZ, rx=-90):                                                # the drum's axis lies along Y now, its mouth at local z = 0.62
        p.lathe([(0.004, -0.66), (0.42, -0.60), (0.70, -0.40), (0.78, -0.12), (0.80, 0.56), (0.86, 0.58), (0.86, 0.68), (0.79, 0.68), (0.77, 0.60)], 20, "mil_green")
        p.lathe([(0.77, 0.60), (0.30, 0.575), (0.004, 0.57)], 20, "lamp_flood")
        for a in (45, 135):
            c_, s_ = math.cos(rad(a)) * 0.78, math.sin(rad(a)) * 0.78
            p.bar((-c_, -s_, 0.655), (c_, s_, 0.655), 0.03, 0.03, "iron_dark", caps=False)
        for k in range(5):                                                      # louvres on top
            p.box(0.62, 0.05, 0.03, (0, -0.79, -0.05 + k * 0.09), "iron_dark")
    for sg in (1, -1):
        a51.wall_mark(y, "looking", 1.62, (0, sg * 0.22, z + 0.28), (0, sg), y=0.004)
    s.lamp((0, 0.8, PZ), (0, 1, 0), "flood")
    s.under["lamp_1_flood"] = "pitch"
    return s


# ------------------------------------------------------------------------------------------------- runway light

def runway_light():
    s = a51.Thing("runway_light", seed=731, reach=0.6, rise=0.3, rays=16, ao=0.6)
    v, c = s.v, s.c
    cone_foot(v, [(0.30, -0.02), (0.24, 0.045), (0.17, 0.06)], 10, ["steel", "steel"])
    v.lathe([(0.17, 0.06), (0.14, 0.105), (0.07, 0.125), (0.004, 0.128)], 10, "neon_blue")
    c.box(0.2, 0.2, 0.1, (0, 0, -0.30))                                         # under the ground: nobody drives over a bump
    return s


# ------------------------------------------------------------------------------------------------- the aerial that goes round

def radar_spin():
    s = a51.Thing("radar_spin", seed=741, reach=3.0, rise=0.6, rays=26, grime=0.4)
    v, c = s.v, s.c
    RT = 1.55
    L = curve([("a", 6.0, 38.0)], deg=4.0)
    R0 = RT + L[-1][0]
    prof = [(R0 - u, z + a51.dip(u, 1.4)) for u, z, a, q in L]
    n = 36
    m = len(prof)
    cone_foot(v, prof + [(RT - 0.02, prof[-1][1] + 0.002)], n, ["concrete_panel"] * (m - 3) + ["hazard", "hazard", "edge_white", "concrete_floor"])
    cone_foot(c, prof, n, ["concrete"] * m)
    c.face([(prof[0][0] * math.cos(rad(360 / n * i)), prof[0][0] * math.sin(rad(360 / n * i)), prof[0][1]) for i in range(n)], out=(0, 0, -1))
    T = prof[-1][1]
    Z = 4.1
    c.cyl(0.62, Z - T, (0, 0, T), 10)
    for a0 in (90.0, 270.0):                                                    # writing round the cone
        P = [[(r * math.cos(rad(a)), r * math.sin(rad(a)), z) for r, z in prof] for a in linspace(a0 + 40, a0 - 40, 9)]
        K = a51.Skin(P)
        if K.nor(4, 4).z < 0:
            K = a51.Skin(P, flip=True)
        K.mark(v, "goes_round", 0.6, 7.4, m - 6.6, m - 5.05, "+j", 0.012)
    v.lathe([(0.78, T), (0.62, T + 0.12), (0.56, T + 0.3), (0.50, Z - 0.25), (0.62, Z - 0.2), (0.62, Z)], 14, "mil_green")
    with v.facing((0, 0.56, T), (0, 1)):
        v.box(0.5, 0.12, 1.1, (0, 0.0, 0.75), "metal_grey", c=0.02)
        v.box(0.16, 0.02, 0.1, (0, 0.07, 1.0), "screen_green")
    for sx in (-1, 1):
        a51.caged_lamp(v, (sx * 0.52, 0, T + 1.7), (sx, 0), "lamp_warm", 0.12)
    climb(v, (0, -0.66, T + 0.1), (0, -0.62, Z), 0.36)
    d = s.joint("dish", (0, 0, Z), hide=(0, 0, 1.0))
    sail(d, Z)
    s.lamp((1.5, 0.0, T + 1.8), (0, 0, -1), "warm")
    s.lamp((0, 0, Z + 4.4), (0, 0, -1), "red")
    return s


def sail(d, Z, W=4.1, H=1.35):
    """Wide curved aerial made of slats, on a turntable at the height Z; looks to +Y."""
    d.cyl(0.58, 0.3, (0, 0, Z), 14, "iron_dark", c=0.03)
    d.box(0.9, 1.7, 0.7, (0, -0.35, Z + 0.62), "metal_grey", c=0.05)
    zc = Z + 1.15 + H
    f = lambda a, b: Vector((W * a, 0.15 + 0.95 * a * a + 0.42 * b * b, zc + H * b))
    n = 12
    for b in linspace(-1, 1, 10):                                               # slats, a hand apart
        for i in range(n):
            a0, a1 = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
            w = 0.075
            for sg in (1, -1):
                d.face([f(a0, b) - Vector((0, 0, w)), f(a1, b) - Vector((0, 0, w)), f(a1, b) + Vector((0, 0, w)), f(a0, b) + Vector((0, 0, w))], "paint_white", out=(0, sg, 0))
    for k, a in enumerate(linspace(-1, 1, 9)):
        d.tube([f(a, b) + Vector((0, -0.05, 0)) for b in (-1, -0.33, 0.33, 1)], 0.05, 4, "paint_red", caps=False)
    for b in (-1, 1):
        d.tube([f(a, b) + Vector((0, -0.05, 0)) for a in linspace(-1, 1, 9)], 0.05, 4, "paint_red", caps=False)
    for a in (-0.5, 0.0, 0.5):                                                  # what holds it
        d.bar((a * 0.6, -0.3, Z + 0.9), f(a, 0.35), 0.09, 0.09, "metal_grey", caps=False)
        d.bar((a * 0.6, -0.9, Z + 0.7), f(a, 0.9), 0.06, 0.06, "metal_grey", caps=False)
    d.bar((0, 0.3, Z + 0.6), (0, 3.0, Z + 1.15), 0.12, 0.12, "metal_grey", caps=False)
    d.box(1.1, 0.3, 0.42, (0, 3.05, Z + 1.45), "paint_red", c=0.04)
    d.box(0.9, 0.8, 0.5, (0, -1.35, Z + 0.7), "metal_grey", c=0.04)
    for a in (-1, 1):
        q = f(a, 1.0)
        a51.beacon(d, (q.x, q.y, q.z), 0.12)


# ------------------------------------------------------------------------------------------------- the mast

def antenna_mast():
    s = a51.Thing("antenna_mast", seed=751, reach=3.0, rise=0.6, rays=26, grime=0.4)
    v, c = s.v, s.c
    L = curve([("a", 4.0, 42.0)], deg=6.0)
    RT = 1.75
    R0 = RT + L[-1][0]
    prof = [(R0 - u, z + a51.dip(u, 1.2)) for u, z, a, q in L]
    m = len(prof)
    cone_foot(v, prof + [(RT - 0.02, prof[-1][1] + 0.002)], 24, ["concrete_panel"] * (m - 3) + ["hazard", "hazard", "concrete_floor", "concrete_floor"])
    cone_foot(c, prof, 16, ["concrete"] * m)
    c.face([(prof[0][0] * math.cos(rad(22.5 * i)), prof[0][0] * math.sin(rad(22.5 * i)), prof[0][1]) for i in range(16)], out=(0, 0, -1))
    T, H1 = prof[-1][1], 31.0
    W0, W1 = 2.2, 0.55
    spike(c, W0, W1, T - 0.1, H1)
    c.box(0.18, 0.18, 7.0, (0, 0, H1 + 3.5))
    w = lambda z: lerp(W0, W1, (z - T) / (H1 - T))
    n = 14
    lattice(v, (0, 0, T), (0, 0, H1), W0, W1, 4, n, 0.055, web=1.5, mats=lambda b: "paint_red" if b % 4 < 2 else "paint_white")
    v.rod((0, 0, H1 - 0.6), (0, 0, 38.0), 0.05, 6, "paint_white")
    for z in (12.4, 21.8, H1):                                                  # landings with a red light at every corner
        k = w(z) / 2 + 0.28
        v.box(2 * k, 2 * k, 0.05, (0, 0, z), "metal_grey")
        for sx in (-1, 1):
            for sy in (-1, 1):
                a51.beacon(v, (sx * (k - 0.1), sy * (k - 0.1), z + 0.02), 0.11)
    a51.beacon(v, (0, 0, 38.0), 0.17)
    climb(v, (0, -W0 / 2 + 0.05, T), (0, -W1 / 2 + 0.02, H1), 0.4, pitch=0.6, mat="metal_grey")
    for z, a, r in ((15.2, 20, 0.62), (17.6, 200, 0.5), (24.6, 130, 0.55), (26.2, -40, 0.42), (28.6, 70, 0.4)):      # drums that talk to other drums
        d = Vector((math.sin(rad(a)), math.cos(rad(a)), 0))
        p = d * (w(z) / 2 + 0.5) + Vector((0, 0, z))
        v.bar(d * (w(z) / 2 - 0.1) + Vector((0, 0, z)), p, 0.07, 0.07, "metal_grey", caps=False)
        with v.at(m=kit.Matrix.Translation(p) @ kit.frame(d, (0, 0, 1))):
            v.lathe([(0.004, -0.22), (r * 0.7, -0.16), (r, 0.0), (r, 0.2), (0.004, 0.24)], 10, "paint_white")
    for z in (32.4, 33.4, 34.4, 35.4):                                          # for television
        k = 0.95 - (z - 32.4) * 0.16
        v.box(2 * k, 0.03, 0.03, (0, 0.0, z), "steel")
        v.box(0.03, 2 * k, 0.03, (0, 0.0, z + 0.5), "steel")
    # a weather balloon, found
    rng = kit.random.Random(5)
    G = []
    for i, t in enumerate(linspace(0, 1, 7)):
        rr = 0.95 * math.sin(math.pi * (0.10 + 0.78 * t)) * (1 - 0.35 * t)
        G.append([(0.75 + rr * math.cos(rad(a)) * (0.8 + 0.4 * rng.random()), 0.65 + rr * math.sin(rad(a)) * (0.8 + 0.4 * rng.random()), 21.3 - 3.0 * t - 0.25 * rng.random()) for a in linspace(0, 360, 10)[:-1]])
    with v.part():
        for a, b in zip(G, G[1:]):
            for i in range(9):
                j = (i + 1) % 9
                v.face([a[i], a[j], b[j], b[i]], "foil_silver", out=(a[i][0] - 0.75, a[i][1] - 0.65, 0), smooth=True)
        for r, z in ((G[0], 1), (G[-1], -1)):
            v.face(r, "foil_silver", out=(0, 0, z))
    v.cable((0.75, 0.65, 18.3), (0.9, 1.1, 14.6), 0.2, 0.012, 4, 3, "steel")
    v.box(0.32, 0.24, 0.3, (0.9, 1.1, 14.45), "cardboard")
    for sg in (1, -1):                                                          # board
        with v.facing((0, sg * (W0 / 2 + 0.06), T + 1.5), (0, sg)):
            v.box(2.5, 0.05, 0.62, (0, 0, 0), "metal_grey", c=0.01)
        a51.wall_mark(v, "no_climb", 2.35, (0, sg * (W0 / 2 + 0.092), T + 1.5), (0, sg), y=0.004)
    s.lamp((0, 0, 38.4), (0, 0, -1), "red")
    s.lamp((0, 1.5, 21.9), (0, 0, -1), "red")
    s.lamp((0, 2.2, T + 2.4), (0, 0, -1), "warm")
    v.bar((-1.04, W0 / 2 - 0.03, T + 2.15), (1.04, W0 / 2 - 0.03, T + 2.15), 0.10, 0.12, "metal_grey", caps=False)
    a51.caged_lamp(v, (0, W0 / 2 + 0.03, T + 2.15), (0, 1), "lamp_warm", 0.12)
    return s


def BUILD(i):
    return globals()[i]()
