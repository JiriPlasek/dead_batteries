"""What drives, flies or claims to on the base. Front = +Y (the game's -Z). All of it is made up: no real vehicle is meant.

missile_trailer  26 m: a ramp with a foot of radius 8 m, then a road on the back of a missile that is raised to 16 degrees; one leaves it 6.2 m up,
                 over the nose. Drive it from -Y to +Y
jet_tarp         a tarpaulin with JET on it; what is under it is round. A smooth mound of 12 m, 1.4 m high, to be jumped over
truck_6x6, jeep, sedan_black, forklift
heli_broken      came down some time ago
"""
import math

import a51
import kit
from a51 import curve, flat, lattice, linspace, strip
from base_light import lamp_box
from kit import Vector, clamp, lerp, rad

IDS = ["missile_trailer", "jet_tarp", "truck_6x6", "jeep", "sedan_black", "forklift", "heli_broken"]
SHOTS = {
    "missile_trailer": dict(night=True, views=[(62, 7, 36, (0, 0, 3.4), 30), (196, 10, 34, (0, -1.0, 3.0), 30), (20, 3, 30, (0, 3, 3.4), 30)], cars=lambda: [mpose(16.0, 0.5), (4.2, 8.0, 0, 200)]),
    "jet_tarp": dict(night=True, views=[(28, 10, 19, (0, 0, 0.8), 30), (150, 34, 19, (0, 0, 0.4), 30)], cars=[(6.8, 1.0, 0, 20)]),
    "truck_6x6": dict(night=True, views=[(40, 6, 15, (0, 0, 1.5), 32), (214, 8, 15, (0, 0, 1.5), 32)], cars=[(2.6, -0.6, 0, 6)]),
    "jeep": dict(night=True, views=[(36, 8, 8.4, (0, 0, 0.9), 32), (212, 9, 8.4, (0, 0, 0.9), 32)], cars=[(2.1, -0.6, 0, 6)]),
    "sedan_black": dict(night=True, views=[(36, 7, 10, (0, 0, 0.8), 32), (214, 9, 10, (0, 0, 0.8), 32)], cars=[(2.4, -0.6, 0, 6)]),
    "forklift": dict(night=True, views=[(48, 8, 9.4, (0, 0.4, 1.1), 32), (220, 9, 9.4, (0, 0.2, 1.1), 32)], cars=[(2.3, -0.4, 0, 10)]),
    "heli_broken": dict(night=True, views=[(48, 9, 22, (0, -1, 1.6), 32), (232, 12, 22, (0, -1, 1.6), 32)], cars=[(4.6, 2.0, 0, 30)]),
}


# ------------------------------------------------------------------------------------------------- bodies

def sym(half):
    """Closed outline from its right half (x, z), bottom middle to top middle."""
    return list(half) + [(-x, z) for x, z in reversed(half) if abs(x) > 1e-6]


def loft_y(g, secs, mat, caps=(True, True), smooth=True, mats=None, wear=0.15, skip=None, dirt=1.0, inward=False):
    """Skin over outlines [(x, z)] at places y, all with the same number of points. mats(k, i) and skip(k, i): k = piece along Y, i = side.
    inward = the same skin seen from inside (the game does not draw the backs of faces)."""
    n = len(secs[0][1])
    io = -1.0 if inward else 1.0
    end = io if secs[-1][0] > secs[0][0] else -io
    mid = lambda A: Vector((sum(p[0] for p in A) / n, 0, sum(p[1] for p in A) / n))
    with g.part():
        for k, ((y0, A), (y1, B)) in enumerate(zip(secs, secs[1:])):
            c = (mid(A) + mid(B)) / 2 + Vector((0, (y0 + y1) / 2, 0))
            for i in range(n):
                if skip and skip(k, i):
                    continue
                j = (i + 1) % n
                f = [Vector((A[i][0], y0, A[i][1])), Vector((A[j][0], y0, A[j][1])), Vector((B[j][0], y1, B[j][1])), Vector((B[i][0], y1, B[i][1]))]
                m = sum(f, Vector()) / 4 - c
                m.y *= 0.3
                if m.length < 1e-6:
                    m = Vector((0, 0, 1))
                a51.quad(g, f, mats(k, i) if mats else mat, out=m * io, smooth=smooth, wear=wear, dirt=dirt)
        for on, (y, A), k, d in ((caps[0], secs[0], 0, -end), (caps[1], secs[-1], len(secs) - 2, end)):
            if on:
                g.face([(x, y, z) for x, z in A], mats(k, -1) if mats else mat, out=(0, d, 0), smooth=False, wear=wear)


def wheel(g, x, y, r, w, sg, rim="metal_grey", n=14, z=None):
    """Wheel whose outer face lies at x and looks to sg."""
    if g.iscol:
        return
    z = r - 0.01 if z is None else z
    prof = [(r, -w, None), (r, -0.04, "rubber"), (r * 0.9, 0.0, "rubber"), (r * 0.58, 0.0, "rubber"), (r * 0.55, -0.05, rim), (r * 0.22, -0.09, rim), (r * 0.18, -0.02, rim)]
    A = [rad(360.0 * i / n) for i in range(n)]
    ring = lambda q, d: [(x + sg * d, y + q * math.cos(a), z + q * math.sin(a)) for a in A]
    with g.part():
        for (r0, d0, _), (r1, d1, m) in zip(prof, prof[1:]):
            P, Q = ring(r0, d0), ring(r1, d1)
            for i in range(n):
                j = (i + 1) % n
                a = A[i] + math.pi / n
                g.face([P[i], P[j], Q[j], Q[i]], m, out=(sg * (r0 - r1), (d1 - d0) * math.cos(a), (d1 - d0) * math.sin(a)), smooth=True, wear=0.1)
        g.face(ring(*prof[-1][:2]), rim, out=(sg, 0, 0))
        g.face(ring(r, -w), "rubber", out=(-sg, 0, 0))


def hump(c, prof, w0, w1=None):
    """Collision over a side view [(y, z)] that begins and ends on the ground; w1 = half width at the top if it is narrower."""
    w1 = w1 or w0
    zm = max(z for _, z in prof)
    W = lambda z: lerp(w0, w1, z / zm)
    n = len(prof)
    with c.part():
        for (y0, z0), (y1, z1) in zip(prof, prof[1:]):
            a51.quad(c, [(-W(z0), y0, z0), (W(z0), y0, z0), (W(z1), y1, z1), (-W(z1), y1, z1)], "concrete", out=(0, z0 - z1 if y1 > y0 else z1 - z0, abs(y1 - y0) + 1e-3))
        c.face([(-w0, prof[0][0], prof[0][1]), (w0, prof[0][0], prof[0][1]), (w0, prof[-1][0], prof[-1][1]), (-w0, prof[-1][0], prof[-1][1])], out=(0, 0, -1))
        P, T = kit.triangulate(kit.ccw(prof), [], None)
        for sg in (-1, 1):
            for t in T:
                c.face([(sg * W(P[i][1]), P[i][0], P[i][1]) for i in t], out=(sg, 0, 0))


# ------------------------------------------------------------------------------------------------- the missile

ANG, RF, DW = 16.0, 8.0, 2.0                    # angle of the road, radius of its foot, half its width
MR, GAP, YT = 1.2, 0.35, -2.35                  # radius of the missile, its height over the ground at the tail, where its tail is
Y0, YL = -13.4, 9.4                             # where the road begins, where it ends
TA, CA, SA = math.tan(rad(ANG)), math.cos(rad(ANG)), math.sin(rad(ANG))


def mline(step=2.0):
    """[(y, z, angle)] of the road."""
    L = curve([("a", RF, ANG)], u=Y0, step=step)
    y, z = L[-1][0], L[-1][1]
    n = math.ceil((YL - y) / step)
    out = [(u, h + a51.dip(u - Y0), a) for u, h, a, _ in L]
    return out + [(lerp(y, YL, i / n), z + (YL - y) * i / n * TA + a51.dip(9), rad(ANG)) for i in range(1, n + 1)]


def mz(y):
    L = mline()
    return a51.height_at([(p[0], p[1]) for p in L], y)


def mpose(d, x=0.0):
    y = Y0 + d
    return (x, y, mz(y) + 0.02, 0, ANG if d > 2.2 else ANG * d / 2.2, 0)


def missile_trailer():
    s = a51.Thing("missile_trailer", seed=801, reach=3.0, rise=0.6, rays=28, grime=0.45)
    v, c, vc = s.v, s.c, s.vc
    L = mline()
    T = 0.22
    YB = YT - 1.35                              # where the block under the ramp ends
    P = [[(x, y, z) for x in (-DW, 0.0, DW)] for y, z, a in L]
    Q = [[(x, y + math.sin(a) * T, z - math.cos(a) * T) for x in (-DW, 0.0, DW)] for y, z, a in L]
    a51.body(c, P, Q, mat="concrete")
    a51.body(v, P, Q, mat="metal_plate", side="metal_grey", panel=(2, 1), wear=0.2)
    zb = mz(YB)
    side = [(y, z - 0.03) for y, z, a in L if y < YB] + [(YB, zb - 0.03), (YB, -0.3), (Y0, -0.3)]
    for g in (v, c):                            # block under the ramp
        for sg in (-1, 1):
            a51.wallface(g, side, [], lambda u, w, sg=sg: (sg * (DW - 0.04), u, w), "concrete_panel", 2.4, (sg, 0, 0))
        g.face([(-DW + 0.04, YB, -0.3), (DW - 0.04, YB, -0.3), (DW - 0.04, YB, zb - 0.1), (-DW + 0.04, YB, zb - 0.1)], "concrete_panel", out=(0, 1, 0))
    c.face([(-DW, Y0, -0.3), (DW, Y0, -0.3), (DW, YB, -0.3), (-DW, YB, -0.3)], out=(0, 0, -1))
    # the missile: its axis runs square under the road
    ax = Vector((0, CA, SA))
    up = Vector((0, -SA, CA))
    o = Vector((0, YT, mz(YT))) - up * (MR + T + 0.02)
    LB = (YL - YT) / CA                         # from the tail to where the road ends
    N = 16
    ang = [rad(360.0 * (i + 0.5) / N) for i in range(N)]
    pt = lambda d, r, a: o + ax * d + (Vector((1, 0, 0)) * math.cos(a) + up * math.sin(a)) * r
    nose = [(LB + 0.3 + 4.3 * t, MR * (1 - t ** 2.1) if t < 1 else 0.02) for t in linspace(0, 1, 9)]
    prof = [(0.0, MR * 0.86), (0.25, MR), (1.6, MR), (1.601, MR), (2.3, MR), (2.301, MR), (LB - 2.4, MR), (LB - 2.399, MR), (LB - 1.5, MR), (LB - 1.499, MR), (LB + 0.3, MR)]
    mats = ["paint_white", "paint_white", None, "paint_red", None, "paint_white", None, "paint_red", None, "paint_white"]
    with v.part():
        for (d0, r0), (d1, r1), m in zip(prof, prof[1:], mats):
            for i in range(N):
                j = (i + 1) % N
                if m:
                    v.face([pt(d0, r0, ang[i]), pt(d0, r0, ang[j]), pt(d1, r1, ang[j]), pt(d1, r1, ang[i])], m, out=pt(0, 1, (ang[i] + ang[j]) / 2 if j else 0.0) - o, smooth=True)
        for (d0, r0), (d1, r1) in zip(nose, nose[1:]):
            for i in range(N):
                j = (i + 1) % N
                v.face([pt(d0, r0, ang[i]), pt(d0, r0, ang[j]), pt(d1, r1, ang[j]), pt(d1, r1, ang[i])], "paint_red" if d0 > LB + 2.6 else "paint_white", out=pt(0, 1, (ang[i] + ang[j]) / 2 if j else 0.0) - o, smooth=True)
    M = 8
    with c.part():
        cr = [(0.0, MR), (LB + 0.3, MR)] + [nose[i] for i in (3, 5, 8)]
        ca = [rad(360.0 * (i + 0.5) / M) for i in range(M)]
        for (d0, r0), (d1, r1) in zip(cr, cr[1:]):
            for i in range(M):
                j = (i + 1) % M
                c.face([pt(d0, r0, ca[i]), pt(d0, r0, ca[j]), pt(d1, r1, ca[j]), pt(d1, r1, ca[i])], out=pt(0, 1, (ca[i] + ca[j]) / 2 if j else 0.0) - o)
        c.face([pt(0, MR, a) for a in ca], out=-ax)
    v.face([pt(0.0, MR * 0.86, a) for a in ang], "iron_dark", out=-ax)
    bell = [(0.0, 0.42), (-0.25, 0.5), (-0.62, 0.78), (-0.95, 0.92)]            # nozzle, and the end of a fuse in it
    for q in (1, -1):
        with v.part():
            for (d0, r0), (d1, r1) in zip(bell, bell[1:]):
                for i in range(N):
                    j = (i + 1) % N
                    v.face([pt(d0, r0, ang[i]), pt(d0, r0, ang[j]), pt(d1, r1, ang[j]), pt(d1, r1, ang[i])], "metal_rust" if q > 0 else "iron_dark", out=(pt(0, 1, (ang[i] + ang[j]) / 2 if j else 0.0) - o) * q, smooth=True)
    v.tube([pt(-0.1, 0, 0), pt(-0.9, 0.2, 5.0), Vector((0.9, YT - 0.75, 0.35)), Vector((1.7, YT - 0.7, 0.12)), Vector((2.5, YT - 0.2, 0.06)), Vector((3.1, YT + 0.5, 0.05))], 0.10, 6, "plastic_blue")
    with v.at(3.16, YT + 0.62, 0.02):
        v.lathe([(0.004, 0.0), (0.12, 0.05), (0.09, 0.14), (0.004, 0.30)], 6, "lamp_sodium")         # somebody has lit it
    for sg in (-1, 1):                          # fins, level, so that they stay off the road
        q = [(0.1, MR - 0.05), (3.4, MR - 0.05), (1.3, 2.75), (0.1, 2.75)]
        top, bot = [[o + ax * d + Vector((sg * x, 0, 0)) + up * h for d, x in q] for h in (0.05, -0.05)]
        with v.part():
            v.face(top, "paint_red", out=up)
            v.face(bot, "paint_red", out=-up)
            for i in range(4):
                j = (i + 1) % 4
                e = ((top[i] + top[j]) / 2 - (top[0] + top[2]) / 2)
                v.face([top[i], top[j], bot[j], bot[i]], "edge_white", out=e)
    # writing along both sides, bent round the body
    sheet, uv, k = a51.shape("whom")
    for sg in (-1, 1):
        w = 7.0
        h = w / k
        h0 = -0.02
        fn = lambda a, b, sg=sg: pt(2.45 + (w * a if sg > 0 else w * (1 - a)), MR, (h0 + h * (b - 0.5)) / MR if sg > 0 else math.pi - (h0 + h * (b - 0.5)) / MR)
        a51.decal(v, sheet, fn, lambda a, b, sg=sg: pt(0, 1, (h0 + h * (b - 0.5)) / MR if sg > 0 else math.pi - (h0 + h * (b - 0.5)) / MR) - o, 6, 3, 0.012, uv=uv)
        a51.wall_mark(v, "touchpaper", 4.3, (sg * (DW - 0.04), YB - 2.4, 0.62), (sg, 0), y=0.012)
    # the road: an edge that shines, a line in the middle, the usual notices
    on = lambda x, y, e=0.012: Vector((x, y, mz(y) + e))
    ys = [p[0] for p in L]
    for sg in (-1, 1):
        for y0, y1, z0, z1 in zip(ys, ys[1:], [p[1] for p in L], [p[1] for p in L][1:]):
            v.face([(sg * (DW - 0.02), y0, z0 + 0.012), (sg * (DW - 0.16), y0, z0 + 0.012), (sg * (DW - 0.16), y1, z1 + 0.012), (sg * (DW - 0.02), y1, z1 + 0.012)], "edge_white", out=(0, 0, 1))
    for i in range(6):
        y = -11.4 + i * 1.5 if i < 3 else 1.2 + (i - 3) * 1.5
        v.face([on(-0.07, y), on(0.07, y), on(0.07, y + 0.85), on(-0.07, y + 0.85)], "edge_yellow", out=(0, 0, 1))
    sheet2, uv2, k2 = a51.shape("no_overtaking")
    for y, w, name in ((-4.2, 3.2, "no_overtaking"), (7.3, 1.5, "no_step")):
        sh, q, kk = a51.shape(name)
        h = w / kk * 1.5
        v.face([on(-w / 2, y - h / 2), on(w / 2, y - h / 2), on(w / 2, y + h / 2), on(-w / 2, y + h / 2)], "sign_" + sh, [(q[0], q[1]), (q[2], q[1]), (q[2], q[3]), (q[0], q[3])], out=(0, 0, 1))
    v.face([on(-DW, YL - 0.75), on(DW, YL - 0.75), on(DW, YL - 0.05), on(-DW, YL - 0.05)], "hazard", [(0, 0), (4.8, 0), (4.8, 0.72), (0, 0.72)], out=(0, 0, 1))
    n = Vector((0, CA, SA))
    v.face([Vector((x, YL, mz(YL))) + n * 0.006 - up * h for x, h in ((-DW, 0.02), (DW, 0.02), (DW, T - 0.02), (-DW, T - 0.02))], "edge_yellow", out=n)
    a51.bulbs(v, [on(sg * (DW - 0.28), y, 0.004) for sg in (-1, 1) for y in linspace(-10.5, 8.0, 9)], [up] * 18, 0.06, "lamp_warm")
    for d in linspace(1.4, LB - 0.6, 5):        # what carries the road
        for sg in (-1, 1):
            p = o + ax * d
            v.bar(p + up * MR * 0.55 + Vector((sg * MR * 0.8, 0, 0)), p + up * (MR + 0.02) + Vector((sg * (DW - 0.12), 0, 0)), 0.10, 0.10, "metal_grey", caps=False)
    # trailer: frame, six wheels, two rams
    F0, F1, FZ = 1.2, 10.6, 0.95
    vc.box(2.3, F1 - F0, 0.36, (0, (F0 + F1) / 2, FZ), "mil_green")
    v.box(2.5, 0.5, 0.5, (0, F1 - 0.1, FZ), "mil_green", c=0.05)
    for y in (2.4, 3.9, 5.4):
        for sg in (-1, 1):
            wheel(v, sg * 1.62, y, 0.52, 0.46, sg, "mil_green")
            v.box(0.5, 1.3, 0.06, (sg * 1.40, y, 1.13), "mil_green")
        v.box(2.4, 0.16, 0.16, (0, y, 0.52), "iron_dark")
    c.box(3.24, 4.2, 0.95, (0, 3.9, 0.5))
    for sg in (-1, 1):
        a, b = Vector((sg * 0.72, 7.4, FZ + 0.15)), o + ax * ((8.6 - YT) / CA) - up * (MR + 0.05) + Vector((sg * 0.72, 0, 0))
        v.rod(a, a.lerp(b, 0.62), 0.15, 8, "mil_green")
        v.rod(a.lerp(b, 0.55), b, 0.09, 8, "steel")
        v.box(0.16, 0.16, FZ, (sg * 0.95, 9.9, FZ / 2), "iron_dark")
        v.box(0.5, 0.5, 0.06, (sg * 0.95, 9.9, 0.03), "iron_dark")
        a51.wall_mark(v, "mind_point", 1.9, (sg * 1.15, 8.9, FZ), (sg, 0), y=0.01, h=0.32)
    for d in ((2.9 - YT) / CA, (8.6 - YT) / CA):  # cradles: half rings under the body
        for a0, a1 in zip(range(202, 338, 17), range(219, 355, 17)):
            q = [pt(d + e, MR + 0.08, rad(a)) for a, e in ((a0, -0.16), (a1, -0.16), (a1, 0.16), (a0, 0.16))]
            m = pt(0, 1, rad((a0 + a1) / 2)) - o
            v.face(q, "mil_green", out=m)
            for e, sg in ((-0.16, -1), (0.16, 1)):
                v.face([pt(d + e, MR, rad(a0)), pt(d + e, MR, rad(a1)), pt(d + e, MR + 0.08, rad(a1)), pt(d + e, MR + 0.08, rad(a0))], "mil_green", out=ax * sg)
    zc = lambda y: (o + ax * ((y - YT) / CA)).z - MR / CA
    for y in (2.9,):
        v.box(1.6, 0.3, max(0.1, zc(y) - FZ - 0.1), (0, y, (zc(y) + FZ + 0.1) / 2), "mil_green")
    tip = pt(nose[-1][0], 0, 0)
    with v.at(m=kit.Matrix.Translation(tip) @ kit.frame(ax, (0, 0, 1))):
        v.lathe([(0.10, -0.14), (0.10, 0.02), (0.05, 0.10), (0.004, 0.12)], 8, "beacon_red")
    for sg in (-1, 1):                          # one lamp under the road on each side, for the writing
        p = o + ax * 5.6 + up * (MR - 0.02) + Vector((sg * (DW - 0.35), 0, 0))
        v.box(0.9, 0.14, 0.05, p, "lamp_warm")
        s.lamp((sg * 3.6, 3.4, 1.4), (0, 0, -1), "warm")
    s.lamp(tip + ax * 0.5, (0, 0, -1), "red")
    print("RIDE missile_trailer %.1f to %.1f, lip %.2f high at y %.2f, nose at %.2f" % (Y0, tip.y, mz(YL), YL, tip.y))
    return s


# ------------------------------------------------------------------------------------------------- a jet

def jet_tarp():
    s = a51.Thing("jet_tarp", seed=811, reach=2.0, rise=0.35, rays=30, grime=0.45, sharp=50.0)
    v, c = s.v, s.c
    L = curve([("a", 6.0, 24.0), ("l", 0.42), ("a", 4.0, -19.0), ("a", 4.0, 14.0), ("a", 2.6, -19.0)], deg=4.0, step=1.2)
    R0 = L[-1][0]                               # rim and dome of something that is not a jet
    line = [(p[0], p[1]) for p in L]
    hz = lambda u: a51.height_at(line, clamp(u, 0.0, R0))

    def S(u, th, lift=0.0):
        """Point of the cloth u metres in from its hem: pulled out at the eight pegs, hanging back between them."""
        q = abs(((th / 45.0) % 1.0) - 0.5) * 2
        r = R0 - u + (0.34 * (1 - q) ** 2 - 0.30 * q) * clamp(1 - u / 2.6) ** 1.4
        z = hz(u) + 0.022 + lift + 0.085 * (1 - q) ** 2 * math.sin(math.pi * clamp(u / 3.2))
        return Vector((r * math.cos(rad(th)), r * math.sin(rad(th)), z))

    def N(u, th):
        a, b = S(u + 0.05, th) - S(u - 0.05 if u > 0.05 else u, th), S(u, th + 1.0) - S(u, th - 1.0)
        n = a.cross(b)
        return (n if n.z > 0 else -n).normalized() if n.length > 1e-9 else Vector((0, 0, 1))
    n = 48
    U = [u for i, (u, z) in enumerate(line) if i % 2 == 0 or i == len(line) - 1]
    with v.part():
        for u0, u1 in zip(U, U[1:]):
            for j in range(n):
                a, b = 360.0 * j / n, 360.0 * (j + 1) / n
                f = [S(u0, a), S(u0, b), S(u1, b), S(u1, a)] if u1 < R0 - 1e-6 else [S(u0, a), S(u0, b), S(u1, a)]
                v.face(f, "canvas_green", [(p.x, p.y) for p in f], out=(0, 0, 1), smooth=True, wear=0.05)
    with v.part():                              # hem
        for j in range(n):
            a, b = 360.0 * j / n, 360.0 * (j + 1) / n
            v.face([S(0.0, a, 0.006), S(0.0, b, 0.006), S(0.15, b, 0.006), S(0.15, a, 0.006)], "canvas_tan", out=(0, 0, 1), smooth=True)
    q = 32
    C = [[((R0 - u) * math.cos(rad(360 * j / q)), (R0 - u) * math.sin(rad(360 * j / q)), z + a51.dip(u, 1.2)) for j in range(q)] for u, z in line]
    with c.part():
        for a, b in zip(C, C[1:]):
            for j in range(q):
                k = (j + 1) % q
                c.face([a[j], a[k], b[k], b[j]] if b is not C[-1] else [a[j], a[k], b[j]], out=(0, 0, 1))
        c.face(C[0], out=(0, 0, -1))

    def lay(pts, w, mat, lift=0.016, step=0.4):
        """Painted line on the cloth through the points (x, y)."""
        Q = []
        for a, b in zip(pts, pts[1:]):
            e = max(1, math.ceil(math.dist(a, b) / step))
            Q += [(lerp(a[0], b[0], i / e), lerp(a[1], b[1], i / e)) for i in range(e)]
        Q.append(pts[-1])
        W = [(R0 - math.hypot(*p), math.degrees(math.atan2(p[1], p[0]))) for p in Q]
        strip(v, [S(*p) for p in W], [N(*p) for p in W], w, mat, lift)
    # somebody has painted on it what is not under it
    half = [(0.0, 4.35), (0.42, 3.2), (0.46, 1.35), (3.9, -0.55), (3.9, -1.25), (0.52, -0.62), (0.50, -2.35), (1.62, -3.15), (1.62, -3.65), (0.0, -3.3)]
    for sg in (-1, 1):
        lay([(sg * x * 0.74, y * 0.74 - 0.15) for x, y in half], 0.12, "edge_white")
    lay([(0.0, -1.6), (0.0, -2.55)], 0.10, "edge_white")
    sheet, uv, kk = a51.shape("jet")
    for mid in (90.0, 270.0):
        a51.decal(v, sheet, lambda a, b: S(lerp(1.02, 2.52, b), mid + (a - 0.5) * 45.0), lambda a, b: N(lerp(1.02, 2.52, b), mid + (a - 0.5) * 45.0), 10, 4, 0.020, uv=uv)
    for th in (45.0, 180.0, 315.0):             # it leaks at the hem
        A = linspace(th - 16.0, th + 16.0, 7)
        e = lambda a, d: S(0.0, a) * (1 + d / R0)
        for a, b in zip(A, A[1:]):
            v.face([(p.x, p.y, 0.014) for p in (e(a, -0.05), e(b, -0.05), e(b, 0.15), e(a, 0.15))], "alien_glow", out=(0, 0, 1))
    for j in range(8):                          # ropes, pegs, and two ropes right across
        th = 45.0 * j + 22.5
        d = Vector((math.cos(rad(th)), math.sin(rad(th)), 0))
        p, q = S(0.08, th), d * (R0 + 1.25) + Vector((0, 0, 0.05))
        v.rod(p, q, 0.022, 4, "canvas_tan", caps=False)
        v.box(0.10, 0.10, 0.14, q, "metal_rust")
        if j in (0, 3):
            A = [(u, th) for u in linspace(0.1, R0, 11)] + [(u, th + 180.0) for u in linspace(R0, 0.1, 11)[1:]]
            strip(v, [S(*a) for a in A], [N(*a) if a[0] < R0 - 0.01 else Vector((0, 0, 1)) for a in A], 0.05, "canvas_tan", 0.026)
    p = S(0.0, 45.0) * 1.05
    s.lamp((p.x, p.y, 0.55), (0, 0, -1), "green")
    print("RIDE jet_tarp half width %.2f, height %.2f" % (R0, line[-1][1]))
    return s


# ------------------------------------------------------------------------------------------------- truck

def truck_6x6():
    s = a51.Thing("truck_6x6", seed=821, reach=2.2, rise=0.45, rays=28, grime=0.55)
    v, c = s.v, s.c
    G = "mil_green"
    v.box(0.95, 6.6, 0.24, (0, -0.1, 0.92), "iron_dark")
    for y, w in ((2.15, 0.36), (-1.15, 0.56), (-2.45, 0.56)):
        for sg in (-1, 1):
            wheel(v, sg * 1.20, y, 0.56, w, sg, G)
        v.box(2.0, 0.15, 0.15, (0, y, 0.56), "iron_dark")
    # bonnet and cab
    bon = [(0.0, 0.86), (0.62, 0.86), (0.70, 1.02), (0.66, 1.42), (0.52, 1.54), (0.0, 1.56)]
    nose_ = [(0.0, 0.86), (0.56, 0.86), (0.62, 1.00), (0.58, 1.30), (0.46, 1.42), (0.0, 1.44)]
    loft_y(v, [(1.55, sym(bon)), (3.05, sym([(x * 0.97, z - 0.05) for x, z in bon])), (3.28, sym(nose_))], G)
    for sg in (-1, 1):                          # wings over the front wheels
        q = [(1.42, 0.86), (1.42, 1.24), (1.62, 1.36), (2.75, 1.36), (3.2, 1.06), (3.2, 0.92)]
        for (y0, z0), (y1, z1) in zip(q, q[1:]):
            v.bar((sg * 0.92, y0, z0), (sg * 0.92, y1, z1), 0.62, 0.05, G, up=(0, 0, 1) if abs(y1 - y0) > 0.05 else (0, 1, 0))
        with v.at(sg * 0.92, 3.17, 1.13):       # lamps in their own boxes
            v.cyl(0.17, 0.16, (0, -0.08, 0), 9, G, axis=(0, 1, 0))
            v.face([(0.14 * math.cos(rad(40 * i)), 0.086, 0.14 * math.sin(rad(40 * i))) for i in range(9)], "lamp_warm", out=(0, 1, 0))
        v.box(0.10, 0.22, 0.10, (sg * 1.16, 1.0, 0.80), "iron_dark")
        v.box(0.55, 0.7, 0.05, (sg * 0.95, 1.05, 0.70), "iron_dark")
    for i in range(5):
        v.box(0.86, 0.03, 0.05, (0, 3.30, 1.00 + i * 0.085), "iron_dark")
    v.box(2.36, 0.18, 0.26, (0, 3.42, 0.78), "iron_dark", c=0.03)
    v.cyl(0.10, 0.5, (-0.25, 3.44, 0.98), 7, "metal_rust", axis=(1, 0, 0))
    lo = [(0.0, 0.90), (1.10, 0.90), (1.16, 1.0), (1.16, 1.62), (0.0, 1.62)]
    hi = lambda f: [(0.0, 1.62), (1.13, 1.62), (1.13, 1.62), (f, 2.42), (0.0, 2.42)]
    loft_y(v, [(0.22, sym(lo)), (1.62, sym(lo))], G, smooth=False)
    glass = lambda k, i: "glass_dark"
    with v.part():                              # upper half: raked windscreen, dark panes let in
        A = [(-1.13, 0.22, 1.62), (1.13, 0.22, 1.62), (1.13, 1.58, 1.62), (-1.13, 1.58, 1.62)]
        B = [(-1.04, 0.28, 2.42), (1.04, 0.28, 2.42), (1.04, 1.22, 2.42), (-1.04, 1.22, 2.42)]
        for i in range(4):
            j = (i + 1) % 4
            a, b, d, e = Vector(A[i]), Vector(A[j]), Vector(B[j]), Vector(B[i])
            o = ((a + b) / 2 - Vector((0, 0.9, 1.62)))
            v.face([a, b, d, e], G, out=o, wear=0.3)
            nn = (b - a).cross(e - a).normalized()
            nn = nn if nn.dot(o) > 0 else -nn
            m0, m1 = (0.06, 0.94) if i != 0 else (0.25, 0.75)
            f = lambda s_, t_: a.lerp(b, s_).lerp(e.lerp(d, s_), t_) + nn * 0.008
            for s0, s1 in ((m0, 0.485), (0.515, m1)) if i == 2 else ((m0, m1),):
                v.face([f(s0, 0.12), f(s1, 0.12), f(s1, 0.88), f(s0, 0.88)], "glass_dark", out=o)
    v.box(2.16, 1.04, 0.07, (0, 0.75, 2.44), G, c=0.02)
    for sg in (-1, 1):
        a51.wall_mark(v, "emblem", 0.52, (sg * 1.16, 0.92, 1.32), (sg, 0), y=0.008)
        v.bar((sg * 1.13, 1.5, 1.75), (sg * 1.45, 1.62, 1.95), 0.03, 0.03, "iron_dark", caps=False)
        v.box(0.05, 0.18, 0.32, (sg * 1.47, 1.63, 2.02), "iron_dark")
    v.rod((0.86, 0.12, 0.9), (0.86, 0.12, 2.85), 0.06, 7, "metal_rust")
    # bed with a tilt of canvas
    v.box(2.40, 3.9, 0.14, (0, -1.85, 1.24), G)
    for sg in (-1, 1):
        v.box(0.07, 3.9, 0.52, (sg * 1.18, -1.85, 1.55), G)
    v.box(2.40, 0.07, 0.6, (0, 0.10, 1.55), G)
    v.box(2.40, 0.07, 0.56, (0, -3.80, 1.55), G)
    arch = [(1.19, 1.74), (1.18, 2.35), (1.06, 2.70), (0.74, 2.92), (0.0, 3.00)]
    ys = linspace(-3.78, 0.10, 9)
    tilt = lambda y, i: [(x, z - (0.045 if i % 2 else 0.0) * (z - 1.74) / 1.26) for x, z in [(0.0, 1.74)] + arch]
    loft_y(v, [(y, sym(tilt(y, i))) for i, y in enumerate(ys)], "canvas_green", caps=(True, True), wear=0.05)
    for sg in (-1, 1):
        a51.wall_mark(v, "laundry", 2.35, (sg * 1.19, -1.85, 2.11), (sg, 0), y=0.012, h=0.62)
        for y, h in ((-3.55, 0.62), (-1.85, 0.46), (-0.15, 0.62)):
            v.box(0.05, 0.08, h, (sg * 1.225, y, 1.24 + h / 2), "iron_dark")
        v.box(0.16, 0.06, 0.12, (sg * 1.02, -3.83, 1.21), "beacon_red")
        v.box(0.5, 0.04, 0.54, (sg * 0.92, -3.55, 0.92), "rubber")
    a51.wall_mark(v, "under_arrest", 2.26, (0, -3.835, 1.55), (0, -1), y=0.012, h=0.24)
    a51.wall_mark(v, "plate", 0.42, (0, -3.835, 1.27), (0, -1), y=0.012)
    v.box(0.5, 1.0, 0.5, (0.86, -0.25, 0.92), "iron_dark", c=0.05)
    # collision: something a car can still climb at the front
    hump(c, [(3.52, 0.0), (3.50, 0.92), (3.2, 1.44), (1.62, 1.62), (1.22, 2.46), (0.2, 2.47)] + [(0.12, 2.94), (-3.8, 2.94), (-3.86, 0.0)], 1.22, 1.06)
    s.lamp((0, 3.7, 1.1), (0, 1, -0.10), "spot")
    return s


# ------------------------------------------------------------------------------------------------- jeep

def jeep():
    s = a51.Thing("jeep", seed=831, reach=1.6, rise=0.35, rays=28, grime=0.5)
    v, c = s.v, s.c
    G = "mil_green"
    v.box(0.7, 3.3, 0.16, (0, 0, 0.46), "iron_dark")
    for y in (1.12, -1.12):
        for sg in (-1, 1):
            wheel(v, sg * 0.82, y, 0.40, 0.24, sg, G)
        v.box(1.3, 0.1, 0.1, (0, y, 0.40), "iron_dark")
    bon = [(0.0, 0.56), (0.48, 0.56), (0.52, 0.64), (0.52, 0.94), (0.44, 1.02), (0.0, 1.05)]
    loft_y(v, [(0.55, sym(bon)), (1.66, sym([(x * 0.94, z - 0.04) for x, z in bon]))], G)
    for i in range(4):                          # grille: three bars, two square lamps
        v.box(0.52, 0.02, 0.035, (0, 1.675, 0.64 + i * 0.085), "iron_dark")
    for sg in (-1, 1):
        v.box(0.17, 0.03, 0.17, (sg * 0.36, 1.67, 0.80), "lamp_warm")
        q = [(0.50, 0.60), (0.62, 0.84), (1.45, 0.86), (1.74, 0.66)]
        for (y0, z0), (y1, z1) in zip(q, q[1:]):
            v.bar((sg * 0.68, y0, z0), (sg * 0.68, y1, z1), 0.32, 0.04, G)
        v.box(0.06, 1.95, 0.42, (sg * 0.76, -0.62, 0.74), G)                   # tub
        v.box(0.14, 1.95, 0.05, (sg * 0.74, -0.62, 0.96), G)
        a51.wall_mark(v, "emblem", 0.36, (sg * 0.79, -0.22, 0.75), (sg, 0), y=0.006)
        for y, z in ((-0.35, 0.72),):           # seats
            v.box(0.50, 0.50, 0.14, (sg * 0.36, y, z), "canvas_green", c=0.03)
            v.box(0.48, 0.12, 0.56, (sg * 0.36, y - 0.28, z + 0.34), "canvas_green", c=0.03)
    v.box(1.52, 2.1, 0.06, (0, -0.60, 0.56), G)
    v.box(1.52, 0.06, 0.44, (0, -1.58, 0.75), G)
    v.box(1.46, 0.07, 0.36, (0, 0.50, 0.86), G)
    v.box(1.70, 0.12, 0.16, (0, 1.80, 0.52), "iron_dark", c=0.02)
    v.box(1.40, 0.10, 0.14, (0, -1.68, 0.50), "iron_dark", c=0.02)
    for sg in (-1, 1):                          # windscreen, folded up; bar over the seats
        v.bar((sg * 0.70, 0.52, 1.02), (sg * 0.68, 0.36, 1.56), 0.05, 0.05, G, caps=False)
        v.bar((sg * 0.72, -0.95, 0.95), (sg * 0.68, -1.0, 1.62), 0.06, 0.06, "iron_dark", caps=False)
        v.box(0.10, 0.03, 0.08, (sg * 0.62, -1.62, 0.88), "beacon_red")
    v.box(1.42, 0.05, 0.05, (0, 0.36, 1.56), G)
    v.box(0.04, 0.05, 0.54, (0, 0.44, 1.29), G)
    v.box(1.42, 0.06, 0.06, (0, -1.0, 1.62), "iron_dark")
    v.torus(0.17, 0.018, (-0.36, 0.20, 1.10), 12, 4, "iron_dark", axis=(0, 0.8, 0.6))
    v.bar((-0.36, 0.45, 0.95), (-0.36, 0.20, 1.10), 0.04, 0.04, "iron_dark", caps=False)
    with v.at(0.0, -1.70, 0.86, rz=0):          # spare wheel, can, aerial
        v.cyl(0.36, 0.2, (-0.32, -0.02, 0.12), 12, "rubber", axis=(0, 1, 0))
        v.cyl(0.17, 0.215, (-0.32, -0.03, 0.12), 8, G, axis=(0, 1, 0))
        v.box(0.36, 0.17, 0.44, (0.40, -0.02, 0.0), "metal_red", c=0.03)
    v.rod((0.70, -1.50, 0.95), (0.70, -1.72, 2.7), 0.012, 3, "steel", caps=False)
    a51.wall_mark(v, "under_arrest", 1.46, (0, -1.735, 0.505), (0, -1), y=0.012, h=0.13)
    a51.grey(v, (0.36, -0.36, 0.36), 0.0, 1.42, True)                           # the prisoner has the better seat, and somebody's helmet
    k = 1.42 / 1.75
    with v.at(0.36, -0.36, 0.36):
        z = (0.52 + 0.86) * k
        v.lathe([(0.25 * k, z + 0.10), (0.24 * k, z + 0.20), (0.15 * k, z + 0.29), (0.004, z + 0.32)], 9, G)
    hump(c, [(1.86, 0.0), (1.86, 0.60), (1.66, 0.98), (0.54, 1.04), (0.34, 1.58), (-1.04, 1.64), (-1.62, 0.98), (-1.76, 0.42), (-1.76, 0.0)], 0.82, 0.70)
    s.lamp((0, 1.95, 0.8), (0, 1, -0.12), "spot")
    return s


# ------------------------------------------------------------------------------------------------- the black one

def sedan_black():
    s = a51.Thing("sedan_black", seed=841, reach=1.6, rise=0.35, rays=28, grime=0.0, floor=0.8)      # somebody washes it every night
    v, c = s.v, s.c
    B = "car_black"
    H = lambda w, z0, z1, z2: [(0.0, z0), (w * 0.86, z0), (w * 0.97, z0 + 0.10), (w, lerp(z0, z1, 0.62)), (w * 0.97, z1), (w * 0.84, z2), (0.0, z2 + 0.015)]
    secs = [(-2.52, H(0.84, 0.40, 0.84, 0.89)), (-2.40, H(0.89, 0.30, 0.88, 0.95)), (-1.45, H(0.92, 0.25, 0.91, 0.985)), (0.0, H(0.92, 0.25, 0.92, 0.99)), (0.95, H(0.92, 0.25, 0.90, 0.97)),
            (2.25, H(0.90, 0.28, 0.80, 0.86)), (2.47, H(0.86, 0.38, 0.74, 0.79))]
    loft_y(v, [(y, sym(q)) for y, q in secs], B, wear=0.0)
    y0, y1, t0, t1, z0, z1, w0, w1 = -1.72, 0.98, -1.08, 0.22, 0.965, 1.425, 0.78, 0.60
    A = [(-w0, y0, z0), (w0, y0, z0), (w0, y1, z0), (-w0, y1, z0)]
    T = [(-w1, t0, z1), (w1, t0, z1), (w1, t1, z1), (-w1, t1, z1)]
    with v.part():
        for i in range(4):
            j = (i + 1) % 4
            v.face([A[i], A[j], T[j], T[i]], B, out=(A[i][0] + A[j][0], A[i][1] + A[j][1] - y0 - y1, 0.6))
        v.face(T, B, out=(0, 0, 1))
    for i in range(4):                          # bright strips round the glass, along the side, round the wheels
        j = (i + 1) % 4
        v.bar(T[i], T[j], 0.03, 0.03, "chrome", caps=False)
        v.bar(A[i], T[i], 0.035, 0.035, "chrome", caps=False)
    for sg in (-1, 1):
        v.bar((sg * lerp(w0, w1, 0.0), -0.42, z0), (sg * w1, -0.42, z1), 0.05, 0.03, "chrome", caps=False)
        for a, b in zip(secs, secs[1:]):
            v.bar((sg * (a[1][3][0] + 0.004), a[0], a[1][3][1]), (sg * (b[1][3][0] + 0.004), b[0], b[1][3][1]), 0.02, 0.035, "chrome", caps=False)
        for y in (1.55, -1.45):
            wheel(v, sg * 0.935, y, 0.345, 0.22, sg, "chrome")
            Q = [Vector((sg * 0.928, y + 0.40 * math.cos(rad(a)), 0.335 + 0.40 * math.sin(rad(a)))) for a in linspace(-8, 188, 9)]
            strip(v, Q, [(sg, 0, 0)] * 9, 0.05, "chrome", 0.004)
        for x in (0.60, 0.74):                  # four lamps in front, a red strip behind
            v.box(0.12, 0.03, 0.12, (sg * x, 2.47, 0.63), "lamp_warm")
        v.box(0.34, 0.03, 0.13, (sg * 0.60, -2.525, 0.70), "beacon_red")
        v.bar((sg * 0.80, 0.72, 0.95), (sg * 1.02, 0.70, 1.05), 0.03, 0.03, "chrome", caps=False)
        v.box(0.10, 0.06, 0.11, (sg * 1.05, 0.70, 1.07), B)
        for y in (0.30, -0.80):
            v.box(0.02, 0.16, 0.03, (sg * 0.925, y, 0.83), "chrome")
    for i in range(4):
        v.box(0.92, 0.02, 0.022, (0, 2.485, 0.56 + i * 0.05), "chrome")
    for y, z in ((2.52, 0.42), (-2.57, 0.46)):
        v.box(1.76, 0.12, 0.13, (0, y, z), "chrome", c=0.03)
    for sg in (-1, 1):
        v.box(0.44, 0.012, 0.16, (0, 2.585 if sg > 0 else -2.555, 0.44 if sg > 0 else 0.68), "iron_dark")
        a51.wall_mark(v, "plate_us", 0.42, (0, 2.592 if sg > 0 else -2.562, 0.44 if sg > 0 else 0.68), (0, sg), y=0.004)
    v.rod((0.55, -1.95, 0.95), (0.55, -2.10, 1.75), 0.008, 3, "chrome", caps=False)      # two aerials too many
    v.rod((-0.55, -1.95, 0.95), (-0.55, -2.10, 1.75), 0.008, 3, "chrome", caps=False)
    v.rod((0.0, -1.95, 0.95), (0.0, -2.05, 1.45), 0.008, 3, "chrome", caps=False)
    v.box(1.5, 4.2, 0.12, (0, 0, 0.27), "iron_dark")
    hump(c, [(2.60, 0.0), (2.58, 0.50), (2.40, 0.82), (0.98, 0.98), (0.22, 1.43), (-1.08, 1.43), (-1.72, 0.98), (-2.48, 0.90), (-2.62, 0.45), (-2.62, 0.0)], 0.94, 0.62)
    s.lamp((0, 2.75, 0.64), (0, 1, -0.10), "spot")
    return s


# ------------------------------------------------------------------------------------------------- forklift

def forklift():
    s = a51.Thing("forklift", seed=851, reach=1.6, rise=0.35, rays=28, grime=0.5)
    v, c = s.v, s.c
    Y = "metal_yellow_rust"
    loft_y(v, [(-1.45, sym([(0.0, 0.32), (0.48, 0.32), (0.54, 0.45), (0.54, 0.95), (0.44, 1.10), (0.0, 1.12)])), (-0.55, sym([(0.0, 0.26), (0.54, 0.26), (0.60, 0.40), (0.60, 0.92), (0.50, 1.06), (0.0, 1.08)])),
               (-0.50, sym([(0.0, 0.26), (0.54, 0.26), (0.60, 0.40), (0.60, 0.56), (0.50, 0.62), (0.0, 0.62)])), (0.72, sym([(0.0, 0.26), (0.54, 0.26), (0.60, 0.40), (0.60, 0.56), (0.50, 0.62), (0.0, 0.62)]))], Y)
    v.box(1.02, 0.24, 0.72, (0, -1.50, 0.70), "iron_dark", c=0.05)
    for y, r in ((0.42, 0.34), (-1.02, 0.28)):
        for sg in (-1, 1):
            wheel(v, sg * 0.66, y, r, 0.24, sg, Y, n=12)
    v.box(0.50, 0.46, 0.14, (0, -0.32, 0.72), "plastic_black", c=0.03)
    v.box(0.48, 0.12, 0.50, (0, -0.58, 1.08), "plastic_black", c=0.03)
    v.box(0.9, 0.16, 0.5, (0, 0.66, 0.84), Y, c=0.04)
    v.bar((0, 0.60, 1.0), (0, 0.38, 1.16), 0.04, 0.04, "iron_dark", caps=False)
    v.torus(0.15, 0.016, (0, 0.36, 1.17), 10, 4, "iron_dark", axis=(0, -0.7, 0.7))
    v.bar((-0.15, 0.36, 1.17), (0.15, 0.36, 1.17), 0.03, 0.015, "iron_dark", caps=False)
    v.bar((0, 0.254, 1.064), (0, 0.38, 1.19), 0.03, 0.015, "iron_dark", caps=False)
    for sg in (-1, 1):                          # cage over the driver
        v.bar((sg * 0.50, 0.66, 0.6), (sg * 0.44, 0.36, 2.02), 0.06, 0.06, Y, caps=False)
        v.bar((sg * 0.50, -1.10, 1.0), (sg * 0.44, -0.86, 2.02), 0.06, 0.06, Y, caps=False)
        v.bar((sg * 0.44, 0.38, 2.02), (sg * 0.44, -0.88, 2.02), 0.06, 0.06, Y, caps=False)
        a51.wall_mark(v, "max_load", 0.84, (sg * 0.585, -1.0, 0.80), (sg, 0), y=0.012, h=0.15)
        # mast, forks, and what they lift
        v.box(0.09, 0.13, 2.05, (sg * 0.32, 0.86, 1.18), "iron_dark")
        v.rod((sg * 0.18, 0.88, 0.2), (sg * 0.18, 0.88, 1.9), 0.035, 6, "steel", caps=False)
        v.box(0.11, 1.12, 0.045, (sg * 0.28, 1.54, 0.34), "steel")
        v.box(0.11, 0.05, 0.6, (sg * 0.28, 0.985, 0.62), "steel")
        with v.at(sg * 0.40, 0.72, 1.62):
            lamp_box(v, (0, 0.14, 0), (0, 1, -0.3), 0.20, 0.16, 0.12, "lamp_warm")
    for i in range(6):
        v.box(0.88, 0.04, 0.035, (0, 0.30 - i * 0.23, 2.03), Y)
    v.box(0.92, 0.05, 0.07, (0, 0.955, 0.80), "iron_dark")
    v.box(0.76, 0.10, 0.08, (0, 0.86, 2.18), "iron_dark")
    a51.beacon(v, (0.3, -0.74, 2.05), 0.075, "lamp_sodium", "iron_dark")
    W, H = 0.50, 0.96                           # the secret
    with v.at(0, 1.62, 0.37, rz=2):
        v.box(2 * W - 0.05, 2 * W - 0.05, H - 0.05, (0, 0, H / 2), "planks_raw")
        for z in (0.07, H - 0.06):
            for n in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                with v.facing((n[0] * W, n[1] * W, z), n):
                    v.box(2 * W + 0.02, 0.04, 0.11, (0, -0.015, 0), "planks_dark")
        for n in ((0, 1), (1, 0), (-1, 0)):
            a51.wall_mark(v, "alien_1", 0.80, (n[0] * (W - 0.025), n[1] * (W - 0.025), 0.52), n, y=0.008, h=0.20)
    a51.box(c, (-0.66, -1.62, 0.0), (0.66, 0.72, 1.10))
    a51.box(c, (-0.50, -1.05, 1.0), (0.50, 0.95, 2.08))
    a51.box(c, (-0.52, 0.72, 0.0), (0.52, 2.14, 1.34))
    return s


# ------------------------------------------------------------------------------------------------- helicopter

def heli_broken():
    s = a51.Thing("heli_broken", seed=861, reach=2.6, rise=0.45, rays=28, grime=0.55, sharp=48.0)
    v, c = s.v, s.c
    G = "mil_green"
    # cabin: lies on its left side a little, nose down in the ground
    H = lambda w, z0, z1, k=0.8: [(0.0, z0), (w * 0.62, z0), (w * 0.95, lerp(z0, z1, 0.22)), (w, lerp(z0, z1, 0.5)), (w * k, lerp(z0, z1, 0.86)), (w * k * 0.5, z1), (0.0, z1)]
    secs = [(4.35, H(0.10, 0.92, 1.10)), (4.05, H(0.62, 0.62, 1.46)), (3.3, H(1.02, 0.42, 1.98)), (2.5, H(1.18, 0.36, 2.42)), (1.6, H(1.24, 0.34, 2.60)), (-0.4, H(1.24, 0.34, 2.62)), (-1.7, H(1.12, 0.46, 2.58)), (-2.7, H(0.72, 0.98, 2.38))]
    n = len(sym(secs[0][1]))
    win = lambda k, i: "glass_dark" if k in (1, 2, 3) and i in (3, 4, 5, 6, 7, 8) else G
    M = kit.Matrix.Translation((0.25, 0.35, -0.12)) @ kit.mat_rot(rx=-7.0, ry=13.0)
    with v.at(m=M):
        body_ = [(y, sym(q)) for y, q in reversed(secs)]
        loft_y(v, body_, G, mats=lambda k, i: win(len(secs) - 2 - k, i), skip=lambda k, i: (k in (2,) and i in (2, 3)))
        loft_y(v, body_, "iron_dark", skip=lambda k, i: (k in (2,) and i in (2, 3)), inward=True)
        for i, (y0, y1) in enumerate(((3.92, 4.0), (3.1, 3.18), (2.42, 2.50))):         # frames round the glass
            q = secs[1 + i][1]
            pts = [(x * 1.012, (y0 + y1) / 2, z * 1.004) for x, z in sym(q)]
            for a, b in zip(pts[2:12], pts[3:12]):
                v.bar(a, b, 0.07, 0.05, G, caps=False)
        for a, b in (((0.0, 4.1, 1.47), (0.0, 1.6, 2.63)),):
            v.bar(a, b, 0.08, 0.05, G, caps=False)
        # the open door and what is inside
        v.box(2.1, 2.0, 0.06, (0, 0.6, 0.56), "iron_dark")
        for x in (-0.75, 0.0):
            v.box(0.5, 0.5, 0.12, (x, 0.1, 0.92), "canvas_green", c=0.02)
            v.box(0.5, 0.1, 0.6, (x, -0.2, 1.24), "canvas_green", c=0.02)
            v.box(0.36, 0.36, 0.30, (x, 0.1, 0.72), "metal_grey")
        v.box(1.9, 0.30, 0.86, (0.0, 1.90, 1.01), "plastic_black")
        for x, w, m in ((-0.52, 0.62, "screen_green"), (0.22, 0.62, "screen_green"), (0.72, 0.16, "beacon_red")):
            v.box(w, 0.03, 0.34 if w > 0.3 else 0.10, (x, 1.745, 1.20), m)
        v.box(0.04, 1.55, 1.5, (1.27, -0.95, 1.42), G)                          # door slid back
        a51.wall_mark(v, "back_in_5", 1.38, (1.29, -0.95, 1.52), (1, 0), y=0.012, h=0.24)
        a51.wall_mark(v, "area51", 1.5, (-1.235, -0.6, 1.62), (-1, 0), 4, y=0.03)
        # engines, mast, and two of four blades
        loft_y(v, [(-1.6, sym([(0.0, 2.45), (0.50, 2.45), (0.62, 2.62), (0.54, 2.90), (0.0, 2.98)])), (0.6, sym([(0.0, 2.45), (0.56, 2.45), (0.70, 2.64), (0.60, 3.02), (0.0, 3.10)])), (1.15, sym([(0.0, 2.45), (0.36, 2.45), (0.44, 2.56), (0.36, 2.76), (0.0, 2.80)]))], G)
        for sg in (-1, 1):
            v.cyl(0.17, 0.5, (sg * 0.44, -1.95, 2.72), 8, "metal_rust", axis=(sg * 0.35, 1, 0))
        v.cyl(0.13, 0.62, (0, -0.1, 3.0), 8, "steel")
        v.cyl(0.30, 0.14, (0, -0.1, 3.55), 8, "iron_dark")
        for a, L, droop in ((66, 5.6, 2.5), (156, 5.2, 1.2), (246, 2.1, 0.12), (336, 1.2, 0.05)):
            d = Vector((math.cos(rad(a)), math.sin(rad(a)), 0))
            q = [d * (0.25 + L * t) + Vector((0, -0.1, 3.62 - droop * t ** 2.2)) for t in linspace(0, 1, 6)]
            for p, r in zip(q, q[1:]):
                v.bar(p, r, 0.34, 0.05, "iron_dark", caps=True)
        for sg in (-1, 1):                      # skids, one bent away
            x = sg * 1.15
            v.tube([(x, -1.4, 0.04), (x, 2.0, 0.04), (x * 0.98, 2.6, 0.22)], 0.05, 6, "steel")
            for y in (-0.8, 1.3):
                v.bar((sg * 0.7, y, 0.42), (x, y, 0.05), 0.06, 0.06, "steel", caps=False)
        # torn edge where the tail was
        rng = kit.random.Random(4)
        ring = sym(secs[-1][1])
        for i in range(n):
            a, b = Vector((ring[i][0], -2.7, ring[i][1])), Vector((ring[(i + 1) % n][0], -2.7, ring[(i + 1) % n][1]))
            t = (a + b) / 2 + Vector((rng.uniform(-0.12, 0.12), -rng.uniform(0.15, 0.5), rng.uniform(-0.1, 0.1)))
            a51.sheet2(v, [a, b, t], G, (a + b) / 2 - Vector((0, -2.7, 1.68)), wear=0.9)
    # the tail came down behind, the other way round
    Mt = kit.Matrix.Translation((-0.9, -5.6, 0.0)) @ kit.mat_rot(rz=-24.0)
    with v.at(m=Mt):
        T = lambda r, z: sym([(0.0, z - r), (r * 0.8, z - r * 0.6), (r * 0.9, z + r * 0.3), (r * 0.5, z + r * 0.9), (0.0, z + r)])
        loft_y(v, [(1.9, T(0.48, 0.45)), (0.0, T(0.36, 0.60)), (-2.0, T(0.24, 0.78))], G, caps=(False, True))
        v.face([(x, 1.9, z) for x, z in T(0.48, 0.45)], "iron_dark", out=(0, 1, 0))
        v.tube([(0, -1.25, 0.52), (0, -1.75, 0.10), (0, -2.15, 0.02), (0, -2.45, 0.10)], 0.045, 6, "steel")
        with v.part():                          # fin
            q = [(-1.3, 0.92), (-2.0, 0.95), (-2.75, 2.35), (-2.25, 2.40)]
            for x in (-0.05, 0.05):
                v.face([(x, y, z) for y, z in q], G, out=(x, 0, 0), wear=0.4)
            for i in range(4):
                (y0, z0), (y1, z1) = q[i], q[(i + 1) % 4]
                v.face([(-0.05, y0, z0), (0.05, y0, z0), (0.05, y1, z1), (-0.05, y1, z1)], "edge_yellow" if i == 2 else G, out=(0, (y0 + y1) / 2 + 2.05, (z0 + z1) / 2 - 1.65))
        a51.wall_mark(v, "emblem", 0.6, (0.055, -2.18, 1.72), (1, 0), y=0.008)
        a51.wall_mark(v, "emblem", 0.6, (-0.055, -2.18, 1.72), (-1, 0), y=0.008)
        v.cyl(0.10, 0.2, (0.06, -2.42, 2.05), 7, "steel", axis=(1, 0, 0))
        for a in (20, 200):
            d = Vector((0, math.cos(rad(a)), math.sin(rad(a))))
            v.bar(Vector((0.24, -2.42, 2.05)), Vector((0.24, -2.42, 2.05)) + d * 0.75, 0.03, 0.14, "iron_dark", up=(1, 0, 0))
        a51.beacon(v, (0, -2.5, 2.36), 0.10)
    # collision: a hull over the cabin that can be climbed from the front, a bar for the tail
    with c.at(m=M):
        pick = lambda q: sym([q[0], q[1], q[3], q[4], q[6]])
        loft_y(c, [(y, pick(q)) for y, q in (secs[-1], secs[5], secs[3], secs[2], secs[0])], "concrete")
        c.box(1.2, 2.6, 0.7, (0, -0.4, 2.75))
    with c.at(m=Mt):
        loft_y(c, [(1.9, sym([(0.0, 0.0), (0.42, 0.0), (0.42, 0.76), (0.0, 0.94)])), (-2.0, sym([(0.0, 0.0), (0.24, 0.0), (0.24, 0.9), (0.0, 1.05)])), (-2.7, sym([(0.0, 0.6), (0.08, 0.6), (0.08, 2.3), (0.0, 2.35)]))], "concrete")
    p = Mt @ Vector((0, -2.5, 2.9))
    s.lamp(p, (0, 0, -1), "red")
    s.lamp((1.9, 0.6, 1.9), (0, 0, -1), "warm")
    with v.at(m=M):
        a51.caged_lamp(v, (0.94, 0.6, 2.37), (1, 0), "lamp_warm", 0.10)
    return s


def BUILD(i):
    return globals()[i]()
