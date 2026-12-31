"""Two low things to jump over: the helipad (octagon of 28 m, 3 m high, ramps on four sides, everything between them a quarter pipe) and a
bunker (4.5 m, 30 degrees on all sides, flat top of 8 x 5 m).
"""
import math

import a51
import kit
import parts
from a51 import body, linspace, rise, rise_fixed, strip, wallface
from kit import Vector, clamp, lerp, rad

IDS = ["helipad", "bunker"]
SHOTS = {
    "helipad": dict(night=True, views=[(24, 12, 52, (0, 0, 1.0), 30), (200, 34, 50, (0, 0, 1.0), 32)], cars=[(2.0, -18.5, 1.45, 0, 15, 0), (15.0, 13.5, 0.6, 135, 16, 0)]),
    "bunker": dict(night=True, views=[(24, 9, 34, (0, 1, 1.6), 30), (205, 14, 40, (0, 0, 1.2), 32)], cars=[(-8.4, 1.0, 1.7, -90, 28, 0)]),
}

AP, HP = 14.0, 3.0                              # half width and height of the pad
SIDE = 2 * AP * math.tan(rad(22.5))
HLINE = rise(HP, 17.0, 10.0, 0.0, step=1.6)
NF = 15


def flank(H, d, base=60.0):
    """[(distance out from the edge, height)] of a quarter pipe that ends at H, toe first; d lifts its toe out of the ground."""
    if H < 1e-4:
        return [(0.0, d)] * (NF + 2)
    F = rise_fixed(H, base, 6.0, 0.0, NF, 1, 0)
    U = F[-1][0]
    return [(U - u, z + lerp(min(d, a51.dip(u)), d, z / H)) for u, z, _ in F]


def turn(p, a):
    c, s = math.cos(rad(a)), math.sin(rad(a))
    return Vector((p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2]))


def pad_bodies(g, mat="concrete_panel"):
    k = SIDE / 2
    down = lambda P: [[Vector((p.x, p.y, -0.6)) for p in r] for r in P]
    full = flank(HP, a51.UP)
    for q in range(4):
        a = 90.0 * q
        # the ramp: rows from its toe to the edge of the pad, with a flank on both sides
        rows = []
        for u, z, _, s in HLINE:
            y = AP + HLINE[-1][0] - u
            d = a51.dip(u)
            F = flank(z, d)
            rows.append([Vector((-k - o, y, h)) for o, h in F[:-1]] + [Vector((x, y, z + d)) for x in linspace(-k, k, 7)] + [Vector((k + o, y, h)) for o, h in reversed(F[:-1])])
        P = [[turn(p, a) for p in r] for r in rows]
        body(g, P, down(P), mat=mat, bottom=g.iscol, edges="uUvV" if g.iscol else "", panel=(4, 8), uv=lambda p, i, j: (p.x, p.y), seed=40 + q)
        # the slanting side between this ramp and the next, and the quarter circles at both its ends
        n = 12
        for kind in ("side", "left", "right"):
            P = []
            for o, h in full:
                if kind == "side":
                    r = [turn((x, AP + o, h), a + 45) for x in linspace(-k, k, 5)]
                else:
                    sg = 1 if kind == "right" else -1
                    r = [turn(Vector((sg * k, AP, h)) + Vector((sg * math.sin(rad(f)), math.cos(rad(f)), 0)) * o, a + 45) for f in linspace(0, 45, n)]
                P.append(r)
            body(g, P, down(P), mat=mat, bottom=g.iscol, edges="uUvV" if g.iscol else "", panel=(5, 6), uv=lambda p, i, j: (p.x, p.y), seed=50 + q)


def octagon(r):
    return [(r / math.cos(rad(22.5)) * math.sin(rad(22.5 + 45 * i)), r / math.cos(rad(22.5)) * math.cos(rad(22.5 + 45 * i))) for i in range(8)]


def helipad():
    s = a51.Thing("helipad", seed=581, reach=3.0, rise=0.6, rays=28, grime=0.4)
    v, c = s.v, s.c
    for g in (v, c):
        pad_bodies(g)
        z = HP + a51.UP
        if g is c:
            g.plate(octagon(AP), z + 0.6, z=-0.6)
        else:
            g.region(kit.dens(octagon(AP), 2.9), (), "concrete_floor", 2.4, z)
    print("RIDE helipad ramp %.2f long, toe at %.2f, corner at %.2f" % (HLINE[-1][0], AP + HLINE[-1][0], AP + flank(HP, 0.02)[0][0]))
    if a51.GREY:
        return s
    z = HP + a51.UP
    v.region(kit.offset(kit.ccw(octagon(AP)), 0.0), (kit.dens(kit.ccw(octagon(AP - 0.34)), 2.9),), "edge_yellow", None, z + 0.006)
    v.region(kit.dens(kit.ccw(octagon(AP - 0.42)), 2.9), (kit.dens(kit.ccw(octagon(AP - 1.0)), 2.9),), "hazard", None, z + 0.006)
    a51.floor_mark(v, "h_pad", 15.5, (0, 0, z), 0.0, 0.007)
    for k in range(24):                                                        # green and amber by turns, let into the edge
        t = rad(15.0 * k + 7.5)
        r = AP / max(math.cos(((t + rad(22.5)) % rad(45)) - rad(22.5)), 0.9) - 1.65
        a51.disc_lamp(v, (r * math.sin(t), r * math.cos(t), z), (0, 0, 1), 0.2, "neon_green" if k % 2 else "lamp_sodium", "iron_dark", 8, 0.02)
    for q in range(4):                                                         # the ramps
        P = [[turn((x, AP + HLINE[-1][0] - u, h + a51.dip(u)), 90.0 * q) for x in (-SIDE / 2, SIDE / 2)] for u, h, _, _ in HLINE]
        K = a51.Skin(P)
        if K.nor(2, 0.5).z < 0:
            K = a51.Skin(P, flip=True)
        n = len(HLINE) - 1
        for x in (0.02, 0.965):
            K.patch(v, "edge_white", 0.8, n, x, x + 0.015, 0.010)
        for i in (n - 4.6, n - 3.0, n - 1.4):                                  # up here
            for sg in (-1, 1):
                a, b, c, d = K.at(i, 0.5 + sg * 0.11, 0.012), K.at(i + 0.55, 0.5 + sg * 0.11, 0.012), K.at(i + 1.05, 0.5, 0.012), K.at(i + 0.5, 0.5, 0.012)
                v.face([a, b, c, d], "paint_yellow", out=K.nor(i, 0.5))
        t = rad(90 * q + 45)
        s.lamp((14.6 * math.sin(t), 14.6 * math.cos(t), HP + 1.1), (0, 0, -1), "green" if q % 2 else "warm")
        for sg in (-1, 1):                                                     # in the slanting sides between them
            f = flank(HP, a51.UP)
            o, h = f[len(f) // 2 + 2]
            o1, h1 = f[len(f) // 2 + 3]
            e = Vector((o1 - o, h1 - h)).normalized()
            p, nn = Vector((sg * 3.4, AP + (o + o1) / 2, (h + h1) / 2)), Vector((0, e.y, -e.x))
            if nn.z < 0:
                nn = -nn
            a51.disc_lamp(v, turn(p, 90 * q + 45), turn(nn, 90 * q + 45), 0.24, "lamp_sodium" if q % 2 == 0 else "neon_green", "iron_dark", 10, 0.03)
    return s


# ------------------------------------------------------------------------------------------------- the bunker

BX, BY, BH, BA = 4.0, 2.5, 4.5, 30.0
BLINE = rise(BH, BA, 8.0, 0.0, step=1.8)


def bunker_dirs(n=20):
    """Way round the top: (point of its edge, direction outwards)."""
    out = []
    for q, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, -1), (-1, 1))):
        a0 = 90.0 * q
        out += [(Vector((sx * BX, sy * BY, 0)), Vector((math.sin(rad(a)), math.cos(rad(a)), 0))) for a in linspace(a0, a0 + 90, n + 1)]
        # along the side that follows: right, back, left, front
        a, b = [((BX, BY), (BX, -BY)), ((BX, -BY), (-BX, -BY)), ((-BX, -BY), (-BX, BY)), ((-BX, BY), (BX, BY))][q]
        d = out[-1][1]
        m = 3 if q % 2 == 0 else 4
        out += [(Vector((lerp(a[0], b[0], t), lerp(a[1], b[1], t), 0)), d) for t in linspace(0, 1, m + 1)[1:-1]]
    return out


def bunker_body(g, mats=None, rows=None):
    D = bunker_dirs()
    U = BLINE[-1][0]
    P = [[p + d * (U - u) + Vector((0, 0, z + a51.dip(u))) for p, d in D] for u, z, a, s in BLINE]
    body(g, P, [[Vector((p.x, p.y, p.z - 1)) for p in r] for r in P], mat="concrete_panel", mats=mats, wrap=True, bottom=False, edges="", panel=(3, 6), uv=lambda p, i, j: (p.x + p.y * 0.3, BLINE[i][3]), seed=61)
    if g.iscol:
        for a, b in zip(P[0], P[0][1:] + P[0][:1]):
            g.face([a, b, Vector((b.x, b.y, -0.6)), Vector((a.x, a.y, -0.6))])
        g.face([Vector((p.x, p.y, -0.6)) for p in P[0]])
        g.face(P[-1], out=(0, 0, 1))
    return P


def bunker():
    s = a51.Thing("bunker", seed=591, reach=3.0, rise=0.6, rays=28, grime=0.45)
    v, c = s.v, s.c
    bunker_body(c)
    print("RIDE bunker %.2f long slopes: x %.2f, y %.2f" % (BLINE[-1][0], BX + BLINE[-1][0], BY + BLINE[-1][0]))
    if a51.GREY:
        bunker_body(v)
        v.region(kit.rect(-BX, -BY, BX, BY), (), "concrete_floor", 2.0, BH + a51.UP)
        return s
    P = bunker_body(v)
    z = BH + a51.UP
    v.region(kit.rect(-BX, -BY, BX, BY), (), "concrete_floor", 2.0, z)
    K = a51.Skin(P, wrap=True)
    if K.nor(len(BLINE) - 2, 2).z < 0:
        K = a51.Skin(P, wrap=True, flip=True)
    last, M = len(BLINE) - 1, len(P[0])
    L = BLINE[-1][3]
    I = lambda d: a51.height_at([(q[3], float(i)) for i, q in enumerate(BLINE)], L - d)          # d metres down from the top
    K.patch(v, "hazard", I(0.62), I(0.04), 0, M, 0.010)
    K.patch(v, "edge_white", I(0.86), I(0.70), 0, M, 0.012)
    v.region(kit.dens(kit.rect(-BX, -BY, BX, BY), 2.0), (kit.dens(kit.rect(-BX + 0.22, -BY + 0.22, BX - 0.22, BY - 0.22), 2.0),), "edge_white", None, z + 0.006)
    for sg in (1, -1):
        J = (lambda x: 90.0 + (x + BX) / 2.0) if sg > 0 else (lambda x: 43.0 + (BX - x) / 2.0)
        for x0, x1 in ((-3.3, -0.5), (0.5, 3.3)):                              # there is light in the slits
            a, b = sorted((J(x0), J(x1)))
            K.patch(v, "metal_dark_rust", I(2.62), I(1.72), a - 0.09, b + 0.09, 0.010)
            K.patch(v, "paint_black", I(2.48), I(1.86), a, b, 0.016)
            K.patch(v, "lamp_warm", I(2.44), I(2.30), a + 0.05, b - 0.05, 0.022)
        if sg > 0:                                                             # and somebody in front of it
            K.patch(v, "paint_black", I(2.45), I(2.10), J(1.55), J(1.85), 0.028)
            K.patch(v, "paint_black", I(2.10), I(1.93), J(1.61), J(1.79), 0.028)
        a, b = sorted((J(-3.7), J(3.7)))
        K.mark(v, "nobody", I(3.75), I(3.06), a, b, "+i", 0.014)
        s.lamp((0, sg * (BY + 4.6), 4.3), (0, sg, -0.8), "warm")
    a51.floor_mark(v, "emblem", 3.0, (0, 0, z), 0.0, 0.008)
    for x, y in ((-3.3, -1.8), (3.3, 1.8), (-3.3, 1.8), (3.3, -1.8)):
        a51.disc_lamp(v, (x, y, z), (0, 0, 1), 0.15, "beacon_red", "iron_dark", 8, 0.02)
    return s


def BUILD(i):
    return {"helipad": helipad, "bunker": bunker}[i]()
