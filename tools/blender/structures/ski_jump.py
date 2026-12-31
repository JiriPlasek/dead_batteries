"""End of the runway: a jump of 24 x 46 m that bends up to 26 degrees at 9 m. Heading +Y. The first two thirds stand on a closed bank, the
high end on steel legs with room to drive through underneath.
"""
import math

import a51
import kit
import parts
import ride
from a51 import body, linspace, strip, wallface
from kit import Vector, clamp, lerp, rad

IDS = ["ski_jump"]
SHOTS = {"ski_jump": dict(night=True, views=[(152, 9, 62, (0, 2, 3.0), 30), (38, 7, 50, (0, 12, 4.4), 30), (180, 9, 40, (0, -8, 2.4), 28)],
                          cars=[(3.0, 5.0, 2.4, 0, 13, 0), (-7, 27, 0, 100)])}

W, L, H, ANG = 12.0, 46.0, 9.0, 26.0


def _line():
    lo, hi = 2.0, 40.0
    for _ in range(40):
        m = (lo + hi) / 2
        if ride.ramp(H, ANG, m, 3.0)[-1][1] < L:
            lo = m
        else:
            hi = m
    return ride.ramp(H, ANG, lo, 3.0)


LINE = _line()
FR = ride.straight_frames(LINE, 0.0, 1.15, -L / 2, 0.0)
ride.dive(FR, a51.UP, a51.DOWN, 3)
WS = linspace(-W, W, 13)
T = 0.4
YB = L / 2 - 14.0               # from here on it stands on legs


def zat(y):
    for f, g in zip(FR, FR[1:]):
        if f.p.y <= y <= g.p.y:
            return lerp(f.p.z, g.p.z, (y - f.p.y) / (g.p.y - f.p.y))
    return FR[-1].p.z if y > 0 else 0.0


LEGS = [(x, y) for y in (L / 2 - 1.0, L / 2 - 7.2) for x in (-11.2, -3.8, 3.8, 11.2)]


def base(s, plain):
    v, c = s.v, s.c
    ride.deck(v if plain else None, c, FR, WS, T, "asphalt", "sheet", under="metal_grey", side="metal_grey", panel=(4, 2), cth=T)
    # the bank under the low part
    poly = [(f.p.y, f.p.z - 0.05) for f in FR if f.p.y < YB - 0.2] + [(YB, zat(YB) - 0.05), (YB, -0.5), (FR[0].p.y, -0.5)]
    for g in ((v, c) if plain else (c,)):
        for x, sg in ((-W, -1), (W, 1)):
            wallface(g, poly, [], lambda u, z: (x, u, z), "concrete_panel", 2.0, (sg, 0, 0))
        g.face([(-W, YB, -0.5), (W, YB, -0.5), (W, YB, zat(YB) - 0.05), (-W, YB, zat(YB) - 0.05)], "concrete_panel", out=(0, 1, 0))
        if g is c:
            for a, b in zip(poly, poly[1:] + poly[:1]):
                if a[0] == b[0] == YB:
                    continue
                g.face([(-W, *a), (W, *a), (W, *b), (-W, *b)])
        for x, y in LEGS:
            a51.box(g, (x - 0.35, y - 0.35, -0.5), (x + 0.35, y + 0.35, zat(y) - 0.3), "metal_grey")


def BUILD(_):
    s = a51.Thing("ski_jump", seed=551, reach=4.0, rise=0.8, rays=30, grime=0.45)
    base(s, True)
    print("RIDE ski_jump length %.2f, lip %.2f, %d pieces, %.2f deg at most, free under the lip %.2f m, at the bank %.2f m" % (
        FR[-1].p.y - FR[0].p.y, FR[-1].p.z, len(FR) - 1, max(math.degrees(a.t.angle(b.t)) for a, b in zip(FR, FR[1:])), zat(L / 2) - T, zat(YB) - T))
    if not a51.GREY:
        dress(s)
    return s


def dress(s):
    v = s.v
    K = a51.Skin([[f.at(w) for w in WS] for f in FR], flip=True)
    I = lambda y: a51.height_at([(f.p.y, float(i)) for i, f in enumerate(FR)], y)
    J = lambda x: (x + W) / 2.0
    for sg in (-1, 1):
        K.patch(v, "edge_white", I(-21.5), len(FR) - 1, J(sg * 11.4 - 0.18), J(sg * 11.4 + 0.18), 0.008)
    for y in (-21.0, -13.5):
        K.patch(v, "paint_white", I(y), I(y + 4.5), J(-0.35), J(0.35), 0.008)
    K.mark(v, "runway_ends", I(-7.2), I(4.4), J(-7.6), J(7.6), "+i", 0.010)
    for x in (-9.2, -6.6, -4.0, -1.4, 1.4, 4.0, 6.6, 9.2):                      # the keys at the end of every runway
        K.patch(v, "paint_white", I(9.5), I(16.5), J(x - 0.62), J(x + 0.62), 0.008)
    K.patch(v, "hazard_big", I(L / 2 - 2.0), len(FR) - 1, 0, 12, 0.010)
    K.patch(v, "edge_white", I(L / 2 - 2.35), I(L / 2 - 2.05), 0, 12, 0.012)
    # lights along the edges, red ones where it ends
    for sg in (-1, 1):
        for y in linspace(-19.0, 22.0, 11):
            f = min(FR, key=lambda q: abs(q.p.y - y))
            a51.bulbs(v, [f.at(sg * W, -0.17)], [f.b * sg], 0.13, "beacon_red" if y > 11 else "lamp_sodium")
    f = FR[-1]
    a51.bulbs(v, [f.at(x, -0.2) for x in linspace(-9.6, 9.6, 9)], [f.t] * 9, 0.13, "beacon_red")
    # steel under the high end
    ys = sorted({y for _, y in LEGS})
    for x in sorted({x for x, _ in LEGS}):
        pts = [(x, y, zat(y) - T - 0.24) for y in (YB - 0.1, (YB + L / 2) / 2, L / 2 - 0.3)]
        for a, b in zip(pts, pts[1:]):
            v.bar(a, b, 0.26, 0.5, "metal_grey", caps=True)
    for y in ys + [(ys[0] + YB) / 2]:
        v.bar((-W + 0.2, y, zat(y) - T - 0.6), (W - 0.2, y, zat(y) - T - 0.6), 0.24, 0.36, "metal_grey")
    for x, y in LEGS:
        z = zat(y) - T - 0.75
        v.box(0.62, 0.62, z + 0.5, (x, y, (z - 0.5) / 2), "metal_grey", c=0.03)
        v.box(0.66, 0.66, 1.3, (x, y, 0.75), "hazard")
        v.box(0.69, 0.69, 0.16, (x, y, 0.06), "metal_dark_rust")
        for d in (-1, 1):
            if abs(x + d * 1.6) < W - 0.2:
                v.bar((x + d * 0.25, y, z - 1.5), (x + d * 1.7, y, z + 0.1), 0.14, 0.18, "metal_grey", caps=False)
    # the bank says what it thinks of it
    for sg in (-1, 1):
        a51.wall_mark(v, "not_a_ramp", 9.6, (sg * W, 3.0, 0.98), (sg, 0))
        v.face([(sg * (W + 0.006), YB - 0.5, -0.2), (sg * (W + 0.006), YB, -0.2), (sg * (W + 0.006), YB, zat(YB) - T), (sg * (W + 0.006), YB - 0.5, zat(YB) - T)], "hazard",
               [(0, 0), (0.5, 0), (0.5, 5), (0, 5)], out=(sg, 0, 0))
    z = zat(YB) - T
    for x in (-7.5, 0.0, 7.5):
        a51.caged_lamp(v, (x, YB, z - 0.62), (0, 1), "lamp_cool", 0.17)
    for x in (-3.75, 3.75):
        a51.wall_mark(v, "mind_head", 5.4, (x, YB, z - 0.66), (0, 1))
    s.lamp((0, YB + 1.4, z - 0.6), (0, 1, -0.6), "cool")
    for sg in (-1, 1):
        s.lamp((sg * (W + 0.5), L / 2 + 0.5, H + 0.2), (0, 0, -1), "red")
