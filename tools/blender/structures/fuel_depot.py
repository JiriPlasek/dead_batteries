"""Fuel depot.

tank_v   standing tank, 16 m across, flat roof at 11 m, with a banked run that winds once round it: in heading +Y on the right side (+X),
         one turn to the left, out heading +Y at the height of the roof
tank_h   lying tank, half sunk into a concrete cradle that flows into the ground on all sides: 18 x 36 m, 5.2 m high
"""
import math

import a51
import kit
import parts
from a51 import body, curve, linspace, rise, strip, wallface
from kit import Vector, clamp, lerp, rad

IDS = ["tank_v", "tank_h"]


def _pose(th, q, k=0.0):
    """Preview car on the run at th degrees, q metres out from its inner edge."""
    p = run_point(th * RREF * math.pi / 180, q)
    a = bank_angle(q, 1.0)
    return (p.x, p.y, p.z + 0.03, th, 9, -math.degrees(a))


SHOTS = {
    "tank_v": dict(night=True, views=[(150, 12, 46, (2, 0, 5.0), 30), (300, 9, 48, (0, 0, 5.4), 30), (200, 48, 44, (0, 0, 6), 32)], cars=lambda: [_pose(118, 4.4), (11.0, -11, 0.05, 0), (-2, -3, 11.03, 40)]),
    "tank_h": dict(night=True, views=[(40, 12, 46, (0, 0, 1.6), 30), (90, 6, 40, (0, 0, 1.8), 30)], cars=[(-7.0, 2, 0.75, -90, 24, 0), (4, 21, 0, 150)], also=[("tank_h", (-18.0, 0, 0, 0))]),
}

# ------------------------------------------------------------------------------------------------- the standing tank

RT, HT, R0, TH = 8.0, 11.0, 8.3, 0.3            # radius and height of the tank, inner edge of the run (= edge of the roof), thickness
FLAT, ARC, BANK = 1.8, 4.33, 62.0               # cross-section of the run: flat part, arc length of the bank, its angle at the top
RREF = 10.9                                     # radius along which the climb is measured
YIN, YOUT, FULL = -14.0, 5.0, 300.0             # where the straight way in begins, where the way out ends, degrees until it is up
SIN, STURN = -YIN, RREF * math.tau


def _climb():
    """Curve from the ground to the height of the roof over FULL degrees."""
    want = RREF * rad(FULL)
    lo, hi = 5.0, 40.0
    for _ in range(50):
        m = (lo + hi) / 2
        if rise(HT, m, 30.0, 30.0)[-1][0] > want:
            lo = m
        else:
            hi = m
    return rise(HT, lo, 30.0, 30.0, step=0.8), lo


CLIMB, GRADE = _climb()


def bank_angle(q, m):
    return rad(BANK * m) * clamp((q - FLAT) / ARC)


def cross(q, m):
    """(metres out from the inner edge, metres up) for the place q along the cross-section, m = how much it is banked."""
    if q <= FLAT or m < 1e-4:
        return q, 0.0
    R = ARC / rad(BANK * m)
    a = bank_angle(q, m)
    return FLAT + R * math.sin(a), R * (1 - math.cos(a))


def banked(s):
    """0..1 over the way: flat at both ends."""
    return kit.smooth(-9.5, 1.5, s) * (1 - kit.smooth(STURN - 1.0, STURN + YOUT, s))


def run_point(s, q):
    """s = metres along the way (0 where the turn begins), q = metres out along the cross-section."""
    w, h = cross(q, banked(s))
    z = a51.height_at(CLIMB, s) if s > 0 else 0.0
    if s < 0:
        return Vector((R0 + w, s, h + a51.dip(s - YIN)))
    z += a51.UP if s < RREF * 3 else lerp(a51.UP, 0.0, clamp((s - RREF * 3) / RREF))
    if s <= STURN:
        t = s / RREF
        return Vector(((R0 + w) * math.cos(t), (R0 + w) * math.sin(t), z + h))
    return Vector((R0 + w, s - STURN, z + h))


def stations():
    n = 90
    return [YIN, YIN + 0.5, YIN + 1.0, YIN + 1.5] + linspace(YIN + 1.5, 0, 12)[1:] + [STURN * i / n for i in range(1, n + 1)] + [STURN + 1.7, STURN + 3.4, STURN + YOUT]


QS = [0.0, 0.9, FLAT] + [FLAT + ARC * i / 16 for i in range(1, 17)]


def run_body(g, mats=None, mat="metal_plate", under="metal_grey"):
    S = stations()
    P = [[run_point(s, q) for q in QS] for s in S]
    N = a51.normals(P, flip=False)
    Q = []
    for s, r, n in zip(S, P, N):
        low = s <= 0 or a51.height_at(CLIMB, s) < 2.4          # close to the ground it is filled up, nobody shall get stuck under it
        Q.append([Vector((p.x, p.y, -0.5)) if low else p - k * TH * (1 if k.z > 0 else -1) for p, k in zip(r, n)])
    body(g, P, Q, mat=mat, mats=mats, under=under, side="metal_yellow_rust", edges="uUvV", panel=(3, 6), swap=True, seed=21, wear=0.12)
    return P, Q


POSTS = [a for a in range(100, 331, 23)]


def tank_v():
    s = a51.Thing("tank_v", seed=561, reach=4.5, rise=1.0, rays=30, grime=0.45)
    v, c, vc = s.v, s.c, s.vc
    run_body(c)
    c.cyl(RT, HT - 0.3 + 0.5, (0, 0, -0.5), 72)
    # the roof reaches out to the run, and beyond the end of the turn a plate fills the corner
    c.cyl(R0, 0.3, (0, 0, HT - 0.3), 72)
    corner = [(R0, 0.0), (R0, YOUT)] + [(R0 * math.cos(t), R0 * math.sin(t)) for t in linspace(math.asin(YOUT / R0), 0.0, 9)[:-1]]
    c.plate(corner, 0.3, z=HT - 0.3)
    for a in POSTS:
        z = a51.height_at(CLIMB, rad(a) * RREF)
        r = R0 + 3.6
        c.bar((r * math.cos(rad(a)), r * math.sin(rad(a)), -0.5), (r * math.cos(rad(a)), r * math.sin(rad(a)), z - 0.1), 0.4, 0.4, up=(1, 0, 0))
    print("RIDE tank_v grade %.1f deg, bank %.0f deg, outer edge r %.2f, %.2f over the way, way out at z %.2f" % (GRADE, BANK, R0 + cross(QS[-1], 1)[0], cross(QS[-1], 1)[1], run_point(STURN + YOUT, 0).z))
    if a51.GREY:
        run_body(v)
        v.cyl(RT, HT - 0.3, (0, 0, 0), 72, "metal_grey")
        v.cyl(R0, 0.3, (0, 0, HT - 0.3), 72, "metal_grey")
        v.plate(corner, 0.3, "metal_grey", z=HT - 0.3)
        for a in POSTS:
            z = a51.height_at(CLIMB, rad(a) * RREF)
            r = R0 + 3.6
            v.bar((r * math.cos(rad(a)), r * math.sin(rad(a)), -0.5), (r * math.cos(rad(a)), r * math.sin(rad(a)), z - 0.1), 0.3, 0.3, "metal_grey", up=(1, 0, 0))
        return s
    dress_v(s, corner)
    return s


def dress_v(s, corner):
    v = s.v
    P, Q = run_body(v)
    S = stations()
    K = a51.Skin(P)
    if K.nor(20, 1).z < 0:
        K = a51.Skin(P, flip=True)
    I = lambda q: a51.height_at([(a, float(i)) for i, a in enumerate(S)], q)
    J = lambda q: a51.height_at([(a, float(j)) for j, a in enumerate(QS)], q)
    n = len(S) - 1
    # tank: three rings of plates, seams, a door for people and one for tea
    zs = [0.0, 1.2, 2.7, 5.35, 8.0, HT - 0.3]
    v.lathe([(RT, z) for z in zs], 72, "metal_white_rust")
    for z in (2.7, 5.35, 8.0):
        v.lathe([(RT + 0.012, z - 0.05), (RT + 0.012, z + 0.05)], 72, "metal_dark_rust")
    v.lathe([(RT + 0.02, 0.0), (RT + 0.02, 0.5)], 72, "hazard")

    def round_(name, a, z0, z1, m):
        """Stencil on the tank: middle at a degrees (0 = +X, against the clock), m plates of the 72 wide."""
        w = 5.0 * m / 2
        c = lambda q: rad(a + (q - 0.5) * 2 * w)
        a51.curved_mark(v, name, lambda q, t: Vector((RT * math.cos(c(q)), RT * math.sin(c(q)), lerp(z0, z1, t))), lambda q, t: Vector((math.cos(c(q)), math.sin(c(q)), 0)), m, 1, 0.03)
    round_("kerosene", 275, 3.0, 6.0, 16)
    round_("kerosene", 55, 5.6, 8.6, 16)
    # roof with the corner plate
    v.cyl(R0, 0.3, (0, 0, HT - 0.3), 72, "metal_grey", top="metal_plate")
    v.plate(corner, 0.3, "metal_plate", z=HT - 0.3)
    z = HT + 0.006
    a51.floor_ring(v, "edge_white", R0 - 0.75, R0 - 0.5, z, 72)
    a51.floor_ring(v, "hazard", R0 - 0.45, R0 - 0.02, z, 60, 95, 95 + 5.0 * 60)
    a51.floor_mark(v, "emblem_y", 6.4, (0, 0, HT), 0.0, 0.008)
    # the run: white at the inside, stripes at the top, a lamp every few metres
    K.patch(v, "edge_white", I(YIN + 1.5), I(STURN * 0.93), J(0.22), J(0.42), 0.008)
    K.patch(v, "hazard", I(YIN + 1.5), n, J(QS[-1] - 0.52), J(QS[-1] - 0.02), 0.010)
    K.patch(v, "hazard_big", I(STURN + YOUT - 0.8), n, 0, J(QS[-1] - 0.55), 0.012)
    for q in (0.0, 14.0, 28.0, 42.0, 56.0):                                    # arrows: up is this way
        i0, i1 = I(q), I(q + 1.8)
        for sg in (-1, 1):
            a, b = 2.6 + sg * 1.5, 2.6
            f = [(i0, J(a)), (I(q + 0.8), J(a)), (i1, J(b)), (I(q + 1.0), J(b))]
            v.face([K.at(*e, 0.016) for e in f], "paint_yellow", out=K.nor(i0, J(2.6)))
    B, N = [], []
    for k, i in enumerate(range(4, n + 1, 4)):
        q = K.at(i, len(QS) - 1)
        e = (K.at(i, len(QS) - 1) - K.at(i, len(QS) - 2)).normalized()
        B.append(q + e * 0.004 - K.nor(i, len(QS) - 1) * TH * 0.5)
        N.append(e)
    a51.bulbs(v, B, N, 0.12, "lamp_sodium")
    # what it stands on
    for k, a in enumerate(POSTS):
        d = Vector((math.cos(rad(a)), math.sin(rad(a)), 0))
        t = Vector((-d.y, d.x, 0))
        z = a51.height_at(CLIMB, rad(a) * RREF)
        p = d * (R0 + 3.6)
        v.bar(p + Vector((0, 0, -0.5)), p + Vector((0, 0, z - 0.5)), 0.34, 0.34, "metal_grey", up=d, c=0.02)
        v.bar(p + Vector((0, 0, 0.05)), p + Vector((0, 0, 1.0)), 0.38, 0.38, "hazard", up=d, caps=False)
        v.bar(d * (RT + 0.02) + Vector((0, 0, z - 0.62)), d * (R0 + 4.6) + Vector((0, 0, z - 0.62 + 0.6)), 0.2, 0.34, "metal_grey", caps=False)
        if z > 5.0:
            for sg in (-1, 1):
                v.bar(p + Vector((0, 0, z - 2.2)), p + t * sg * 1.7 + Vector((0, 0, z - 0.42 + sg * 0.28)), 0.12, 0.12, "metal_grey", caps=False)
            v.bar(p + Vector((0, 0, z - 2.4)), d * RT + Vector((0, 0, z - 3.6)), 0.12, 0.12, "metal_grey", caps=False)
    # pipes come up beside the way in
    for y in (-2.2, -1.4):
        v.tube([(-RT + 0.1, y, 1.1), (-RT - 0.9, y, 1.1), (-RT - 0.9, y, -0.3)], 0.16, 8, "metal_green")
    v.torus(0.3, 0.035, (-RT - 0.95, -1.4, 1.5), 12, 4, "paint_red", axis=(0, 0, 1))
    v.rod((-RT - 0.95, -1.4, 1.1), (-RT - 0.95, -1.4, 1.5), 0.03, 5, "metal_dark_rust")
    for a in (15, 75, 135):
        d = Vector((0.3 * math.cos(rad(a)), 0.3 * math.sin(rad(a)), 0))
        v.bar(Vector((-RT - 0.95, -1.4, 1.5)) - d, Vector((-RT - 0.95, -1.4, 1.5)) + d, 0.04, 0.03, "paint_red", caps=False)
    # light
    a51.beacon(v, (-R0 + 0.35, 0.0, HT), 0.17)
    s.lamp((-R0 + 0.3, 0, HT + 0.9), (0, 0, -1), "red")
    for a in (32, 150, 262):
        d = Vector((math.cos(rad(a)), math.sin(rad(a)), 0))
        z = max(3.3, a51.height_at(CLIMB, rad(a) * RREF) + 2.2) if a < 200 else 6.9
        if a > 100 and a < 200:
            z = a51.height_at(CLIMB, rad(a) * RREF) + 2.6
        a51.caged_lamp(v, d * (RT + 0.0) + Vector((0, 0, z)), (d.x, d.y), "lamp_warm", 0.17)
        s.lamp(d * (RT + 1.0) + Vector((0, 0, z)), (d.x, d.y, -1.2), "warm")


# ------------------------------------------------------------------------------------------------- the lying tank

HR, HF, HH, HY = 4.0, 6.5, 5.2, 9.0             # radius of the tank and of the foot, height, half length of its straight part
HA = math.degrees(math.acos(1 - HH / (HR + HF)))
HLINE = curve([("a", HF, HA), ("a", HR, -HA)], step=1.2)
HW = HLINE[-1][0]


def cradle_dirs(n=45, m=9):
    """Way round the tank: (y of the point on its axis, direction outwards)."""
    out = [(HY, Vector((math.sin(rad(a)), math.cos(rad(a)), 0))) for a in linspace(-90, 90, n + 1)]
    out += [(y, Vector((1, 0, 0))) for y in linspace(HY, -HY, m + 1)[1:-1]]
    out += [(-HY, Vector((math.sin(rad(a)), math.cos(rad(a)), 0))) for a in linspace(90, 270, n + 1)]
    out += [(y, Vector((-1, 0, 0))) for y in linspace(-HY, HY, m + 1)[1:-1]]
    return out


def tank_h_body(g, mats=None):
    D = cradle_dirs()
    P = [[Vector((0, y, z + a51.dip(u))) + d * (HW - u) for y, d in D] for u, z, a, s in HLINE]
    run = [0.0]
    for (y0, d0), (y1, d1) in zip(D, D[1:] + D[:1]):
        run.append(run[-1] + (Vector((0, y1, 0)) + d1 * HR - Vector((0, y0, 0)) - d0 * HR).length)
    body(g, P, [[p - Vector((0, 0, 1)) for p in r] for r in P], mat="concrete_panel", mats=mats, wrap=True, bottom=False, edges="", panel=(4, 5), uv=lambda p, i, j: (run[j], HLINE[i][3]), seed=31)
    if g.iscol:
        for a, b in zip(P[0], P[0][1:] + P[0][:1]):
            g.face([a, b, Vector((b.x, b.y, -0.6)), Vector((a.x, a.y, -0.6))])
        g.face([Vector((p.x, p.y, -0.6)) for p in P[0]])
    return P


def tank_h():
    s = a51.Thing("tank_h", seed=571, reach=3.5, rise=0.8, rays=30, grime=0.45)
    v, c = s.v, s.c
    n = len(HLINE)
    foot = next(i for i, p in enumerate(HLINE) if abs(p[2] - rad(HA)) < 1e-6)
    tank_h_body(c)
    print("RIDE tank_h %.1f deg, half width %.2f, half length %.2f" % (HA, HW, HY + HW))
    if a51.GREY:
        tank_h_body(v, lambda i, j: "concrete_panel" if i < foot else "metal_grey")
        return s
    dress_h(s, foot)
    return s


def dress_h(s, foot):
    v = s.v
    P = tank_h_body(v, lambda i, j: "concrete_panel" if i < foot else "mil_green")
    K = a51.Skin(P, wrap=True)
    if K.nor(len(HLINE) - 2, 50).z < 0:
        K = a51.Skin(P, wrap=True, flip=True)
    last = len(HLINE) - 1
    M = len(P[0])
    at = lambda y, sg: (45 + (HY - y) / 2.0) if sg > 0 else (100 + (HY + y) / 2.0)   # column on the long sides
    I = lambda d: a51.height_at([(q[3], float(i)) for i, q in enumerate(HLINE)], d)
    F = HLINE[foot][3]
    K.patch(v, "hazard", I(F - 0.55), foot, 0, M, 0.010)
    K.patch(v, "iron_dark", foot, I(F + 0.10), 0, M, 0.008)
    for sg in (-1, 1):
        K.mark(v, "tea", I(F + 0.45), I(F + 3.55), at(-4.0, sg), at(4.0, sg), "+i", 0.012)
        for y in (-7.0, -5.0, 5.0, 7.0):
            strip(v, *K.col(at(y, sg), foot, last), 0.16, "metal_dark_rust", lift=0.010)
    for j0, j1 in ((0, 45), (54, 99)):                                         # the round ends
        for j in range(j0 + 5, j1, 9):
            strip(v, *K.col(j, foot, last - 1), 0.10, "metal_dark_rust", lift=0.010)
    strip(v, [(0, y, P[last][0].z) for y in linspace(-HY, HY, 10)], [(0, 0, 1)] * 10, 0.3, "edge_white", lift=0.012)
    for sg in (-1, 1):                                                         # sunk into the concrete at both ends
        for d in (-34, 34):
            j = 22.5 + d / 4.0 if sg > 0 else 76.5 + d / 4.0
            p, n = K.at(I(F - 1.6), j), K.nor(I(F - 1.6), j)
            a51.disc_lamp(v, p, n, 0.26, "lamp_sodium", "iron_dark", 10, 0.03)
        p, n = K.at(I(F - 1.6), 22.5 if sg > 0 else 76.5), K.nor(I(F - 1.6), 22.5 if sg > 0 else 76.5)
        s.lamp(p + n * 1.3, (0, 0, -1), "warm")


def BUILD(i):
    return {"tank_v": tank_v, "tank_h": tank_h}[i]()
