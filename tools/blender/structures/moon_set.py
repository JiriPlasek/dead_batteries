"""The moon landing, as filmed here.

moon_set        a stage 1.6 m high with ramps in front and on both sides, craters, and behind it a painted sky that curves up with a radius of
                12 m until it is upright; plywood and struts at the back. Front = +Y
lander          cardboard and gold foil, unpainted behind
moon_flag, film_lamp, camera_crane, director_chair
"""
import math

import a51
import kit
import parts
from a51 import body, linspace, quad, rise, rise_fixed, strip, wallface
from kit import Vector, clamp, lerp, rad

IDS = ["moon_set", "lander", "moon_flag", "film_lamp", "camera_crane", "director_chair"]
SHOTS = {
    "moon_set": dict(night=True, views=[(12, 8, 72, (0, -2, 4.6), 30), (160, 9, 66, (0, -14, 5.0), 30), (0, 2.4, 26, (0, -8, 4.0), 20)],
                     cars=[(6.0, 6.0, 1.63, 40), (-9.0, -15.0, 3.4, 180, 30, 0)], also=[("lander", (-8.0, -3.5, 1.62, 14)), ("moon_flag", (0.5, -2.5, 1.62, 0)), ("film_lamp", (15.5, 11.0, 1.62, 140)),
                                                                                        ("film_lamp", (-17.0, 11.0, 1.62, -140)), ("camera_crane", (10, 18.5, 0, 150)), ("director_chair", (5.6, 19.6, 0, 160))]),
    "lander": dict(night=True, views=[(24, 8, 17, (0, 0, 2.6), 30), (196, 8, 17, (0, 0, 2.6), 30)], cars=[(4.6, 2.0, 0, 20)]),
    "moon_flag": dict(night=True, views=[(24, 5, 7, (0.4, 0, 1.5), 30)]),
    "film_lamp": dict(night=True, views=[(40, 6, 11, (0, 0, 2.4), 30)]),
    "camera_crane": dict(night=True, views=[(60, 8, 16, (0, 0, 2.4), 30)]),
    "director_chair": dict(night=True, views=[(24, 8, 4.6, (0, 0, 0.8), 30), (200, 8, 4.6, (0, 0, 0.8), 30)]),
}

SH, RX, RYF, YC, RB, WB = 1.6, 29.0, 21.0, -9.0, 12.0, 23.0      # height of the stage, outline, where the sky begins to curve, its radius, half its width
RL = rise(SH, 22.0, 7.0, 7.0, step=1.1)
RW = RL[-1][0]
TX, TYF = RX - RW, RYF - RW                                     # edges of the flat top
YBACK = YC - RB                                                 # face of the upright end
CRATERS = [(8.5, 4.5, 4.6, 0.29), (-13.5, 5.5, 4.0, 0.25), (-1.5, -5.5, 3.6, 0.22), (17.0, -3.5, 3.4, 0.2)]     # x, y, radius, how high the rim


def crater(d, r, h):
    """Height at the distance d from the middle: a bowl, a round rim, and gently down outside."""
    if d < r:
        return -h + 2 * h * (0.5 - 0.5 * math.cos(math.pi * d / r))
    q = (d - r) / (0.85 * r)
    return h * (0.5 + 0.5 * math.cos(math.pi * q)) if q < 1 else 0.0


def ground(x, y):
    return sum(crater(math.hypot(x - a, y - b), r, h) for a, b, r, h in CRATERS)


def ramp_h(d):
    """Height of the slope d metres in from the edge of the outline."""
    return a51.height_at(RL, d) + a51.dip(d)


def stage_grid():
    """Points of the stage: top, front ramp and side ramps with a mitred corner, down to the line where the sky begins."""
    xs = [-RX + p[0] for p in RL] + linspace(-TX, TX, 43)[1:-1] + [RX - p[0] for p in reversed(RL)]
    ys = linspace(YC, TYF, 23)[:-1] + [RYF - p[0] for p in reversed(RL)]
    P = []
    for y in ys:
        r = []
        for x in xs:
            d = min(RX - abs(x), RYF - y)
            r.append(Vector((x, y, ramp_h(max(0.0, d)) + ground(x, y))))
        P.append(r)
    return P, xs, ys


def sky_line(top=True):
    """(y, z, angle, distance) of the painted sky from the stage to its upper edge."""
    n = 26
    return [(YC - RB * math.sin(rad(90 * i / n)), SH + a51.UP + RB * (1 - math.cos(rad(90 * i / n))), rad(90 * i / n), RB * rad(90 * i / n)) for i in range(n + 1)]


BT = 0.35                       # thickness of the upper edge


def base(g, mats=None):
    m = mats or {}
    P, xs, ys = stage_grid()
    body(g, P, [[p - Vector((0, 0, 1)) for p in r] for r in P], mat=m.get("stage", "concrete"), mats=m.get("cells"), bottom=False, edges="", seed=81, panel=(3, 3), uv=lambda p, i, j: (p.x, p.y))
    sky = sky_line()
    S = [[Vector((x, y, z)) for x in linspace(-WB, WB, 24)] for y, z, a, s in sky]
    body(g, S, [[p + Vector((0, -1, -1)) for p in r] for r in S], mat=m.get("sky", "concrete_dirty"), bottom=False, edges="", seed=82,
         uv=lambda p, i, j: ((WB - p.x) / (2 * WB), sky[i][3] / sky[-1][3]), wear=0.0)
    return P, S, xs, ys, sky


def shell(g, mat="concrete", back=True):
    """What closes the set for the cars: sides, back and upper edge of the sky, the ends of the side ramps."""
    sky = sky_line()
    n = 5
    top = [(YBACK - BT / 2 + BT / 2 * math.cos(rad(q)), SH + a51.UP + RB + BT / 2 * math.sin(rad(q))) for q in linspace(0, 180, n + 1)]
    for a, b in zip(top, top[1:]):
        g.face([(-WB, *a), (WB, *a), (WB, *b), (-WB, *b)], mat, out=(0, (a[0] + b[0]) / 2 - (YBACK - BT / 2), 0.2), smooth=True)
    yb = YBACK - BT
    if back:
        g.face([(-WB, yb, -0.4), (WB, yb, -0.4), (WB, yb, top[-1][1]), (-WB, yb, top[-1][1])], mat, out=(0, -1, 0))
    poly = [(y, z) for y, z, a, s in sky] + top[1:] + [(yb, -0.4), (YC, -0.4)]
    for sg in (-1, 1):
        wallface(g, poly, [], lambda u, z: (sg * WB, u, z), mat, 2.2, (sg, 0, 0))
    # behind the side ramps, left and right of the sky
    P, xs, ys = stage_grid()
    for sg in (-1, 1):
        r = [p for p in P[0] if sg * p.x >= WB - 1e-6]
        r = sorted(r, key=lambda p: abs(p.x))
        z = lerp(P[0][0].z, SH, 1.0)
        prof = [(sg * WB, SH + a51.UP)] + [(p.x, p.z) for p in r if abs(p.x) > WB + 1e-6]
        g.face([(x, YC, h) for x, h in prof] + [(prof[-1][0], YC, -0.4), (sg * WB, YC, -0.4)], mat, out=(0, -1, 0))
    # skirt along the toes
    E = [P[0][0]] + [r[0] for r in P[1:]] + P[-1][1:] + [r[-1] for r in reversed(P[:-1])]
    for a, b in zip(E, E[1:]):
        g.face([a, b, Vector((b.x, b.y, -0.4)), Vector((a.x, a.y, -0.4))], mat, out=((a.x + b.x), (a.y + b.y), 0))


STRUTS = linspace(-21.0, 21.0, 7)


def moon_set():
    s = a51.Thing("moon_set", seed=631, reach=4.0, rise=0.8, rays=30, grime=0.3)
    v, c = s.v, s.c
    base(c)
    shell(c)
    c.face([(-RX, RYF, -0.4), (RX, RYF, -0.4), (RX, YC, -0.4), (-RX, YC, -0.4)])
    c.face([(-WB, YC, -0.4), (WB, YC, -0.4), (WB, YBACK - BT, -0.4), (-WB, YBACK - BT, -0.4)])
    for x in STRUTS:
        c.bar((x, YBACK - 5.6, -0.2), (x, YBACK - BT - 0.05, 9.6), 0.3, 0.3, up=(1, 0, 0))
        c.bar((x, YBACK - 5.6, 0.1), (x, YBACK - BT, 0.1), 0.3, 0.3, up=(1, 0, 0))
    print("RIDE moon_set ramps %.2f long, top x +-%.2f, y %.2f to %.2f; sky: top z %.2f, face at y %.2f, struts to y %.2f" % (RW, TX, YC, TYF, SH + a51.UP + RB, YBACK, YBACK - 5.75))
    if a51.GREY:
        base(v)
        shell(v)
        for x in STRUTS:
            v.bar((x, YBACK - 5.6, -0.2), (x, YBACK - BT - 0.05, 9.6), 0.2, 0.2, "planks_raw", up=(1, 0, 0))
        return s
    dress_set(s)
    return s


def dress_set(s):
    v = s.v
    P, xs, ys = stage_grid()
    dust = lambda i, j: abs(xs[j] + xs[j + 1]) / 2 < TX and (ys[i] + ys[i + 1]) / 2 < TYF
    base(v, {"cells": lambda i, j: "moon_dust" if dust(i, j) else "plywood", "sky": "sign_moon_sky"})
    shell(v, "plywood", back=False)
    for x, y, r, h in CRATERS:
        v.stain((x, y, SH), (r * 0.8, r * 0.8, 1.0), 0.45)
    K = a51.Skin(P, flip=True)
    I = lambda y: a51.height_at([(q, float(i)) for i, q in enumerate(ys)], y)
    J = lambda x: a51.height_at([(q, float(j)) for j, q in enumerate(xs)], x)
    # white tape where the moon ends, seams of the ramps
    for sg in (-1, 1):
        K.patch(v, "edge_white", 0, I(TYF - 0.05), J(sg * (TX - 0.18) - 0.16), J(sg * (TX - 0.18) + 0.16), 0.012)
        K.patch(v, "edge_white", 0, I(RYF - 0.6), J(sg * (RX - 0.45) - 0.12), J(sg * (RX - 0.45) + 0.12), 0.010)
    K.patch(v, "edge_white", I(TYF - 0.34), I(TYF - 0.02), J(-TX), J(TX), 0.012)
    K.patch(v, "edge_white", I(RYF - 0.57), I(RYF - 0.33), J(-RX + 0.6), J(RX - 0.6), 0.010)
    for x, y in ((3.0, 9.6), (-5.2, 8.8)):                                     # marks for whoever has to walk on it
        for d in (-1, 1):
            a, b = Vector((x - 0.55, y - 0.55 * d, 0)), Vector((x + 0.55, y + 0.55 * d, 0))
            L = [a.lerp(b, t) for t in (0, 0.5, 1)]
            strip(v, [K.at(I(q.y), J(q.x)) for q in L], [K.nor(I(q.y), J(q.x)) for q in L], 0.14, "edge_yellow", lift=0.02)
    # lights along the foot of the sky
    for x in linspace(-21.0, 21.0, 15):
        a51.disc_lamp(v, K.at(I(YC + 0.55), J(x)), (0, 0, 1), 0.22, "lamp_cool", "iron_dark", 8, 0.02)
    for x in (-11.5, 11.5):
        s.lamp((x, YC + 0.2, SH + 1.5), (0, -1, 0.5), "cool")
    # behind it: sheets of plywood on a frame, the truth in black paint
    yb, zt = YBACK - BT, SH + a51.UP + RB
    X, Z = linspace(-WB, WB, 20), [-0.4, 1.2, 3.65, 6.1, 8.55, 11.0, zt]
    for x0, x1 in zip(X, X[1:]):
        for z0, z1 in zip(Z, Z[1:]):
            with v.part(uvrand=True):
                v.face([(x0, yb, z0), (x1, yb, z0), (x1, yb, z1), (x0, yb, z1)], "plywood", out=(0, -1, 0), wear=0.4)
    for x in X[1:-1]:
        v.box(0.09, 0.12, zt - 0.1, (x, yb - 0.06, zt / 2 - 0.1), "planks_raw", faces="xXy")
    for z in Z[1:-1] + [zt - 0.08]:
        v.box(2 * WB, 0.10, 0.09, (0, yb - 0.05, z), "planks_raw", faces="yzZ")
    for x in STRUTS:
        a, b = Vector((x, YBACK - 5.6, -0.2)), Vector((x, yb - 0.05, 9.6))
        v.bar(a, b, 0.27, 0.27, "planks_raw", up=(1, 0, 0))
        v.bar((x, YBACK - 5.6, 0.12), (x, yb, 0.12), 0.24, 0.27, "planks_raw", up=(1, 0, 0))
        for t0, z in ((0.34, 0.2), (0.34, 5.6), (0.66, 5.6)):
            v.bar(a.lerp(b, t0), (x, yb - 0.05, z), 0.14, 0.18, "planks_raw", up=(1, 0, 0), caps=False)
        for k, (dx, dy, z, r) in enumerate(((-0.36, 0.25, 0.13, 8), (0.36, 0.05, 0.13, -14), (0.0, 0.2, 0.42, 80))):
            with v.at(x + dx, YBACK - 5.3 + dy, z, rz=r):
                v.box(0.78, 0.44, 0.24, (0, 0, 0), "canvas_tan", c=0.09)
    y = yb - 0.13
    a51.wall_mark(v, "sky_back", 20.0, (0, y, 9.75), (0, -1), nx=8)
    a51.wall_mark(v, "return_moon", 12.4, (-10.5, y, 5.0), (0, -1), nx=6)
    a51.wall_mark(v, "return_moon", 12.4, (10.5, y, 7.3), (0, -1), nx=6)
    a51.wall_mark(v, "lights_off", 6.4, (10.5, y, 3.1), (0, -1), nx=4)
    with v.facing((3.5, yb, 0), (0, -1)):                                      # stage door
        v.box(1.3, 0.16, 2.3, (0, 0.06, 1.15), "planks_raw")
        v.box(1.05, 0.06, 2.12, (0, 0.16, 1.06), "mil_green", c=0.02)
        v.ball(0.05, (0.4, 0.22, 1.05), 6, 4, "chrome")
    a51.caged_lamp(v, (3.5, yb - 0.02, 2.75), (0, -1), "lamp_warm", 0.14)
    a51.wall_mark(v, "l_on_air", 1.5, (3.5, yb - 0.13, 3.45), (0, -1))
    with v.facing((10.5, yb, 0), (0, -1)):                                     # the switch of the moon
        v.box(0.8, 0.14, 1.1, (0, 0.17, 1.7), "metal_grey", c=0.02)
        for x in (-0.17, 0.17):
            v.bar((x, 0.28, 1.55), (x, 0.55, 1.98), 0.05, 0.05, "steel", caps=False)
        v.rod((-0.26, 0.57, 2.0), (0.26, 0.57, 2.0), 0.045, 6, "plastic_red")
    v.tube([(10.9, yb - 0.2, 1.2), (12.4, yb - 0.3, 0.1), (13.0, yb - 2.0, 0.03), (16.0, yb - 2.6, 0.03)], 0.04, 4, "rubber")
    parts.ladder(v, (17.4, yb - 1.9, 0.0), (17.4, yb - 0.2, 12.6), 0.5, (0, -1, 0), pitch=0.5, r=0.025, mat="planks_raw", every=30.0)
    s.lamp((3.5, yb - 1.3, 2.9), (0, -1, -1), "warm")
    a51.caged_lamp(v, (-10.5, yb - 0.02, 3.2), (0, -1), "lamp_warm", 0.14)
    s.lamp((-10.5, yb - 1.6, 3.4), (0, -1, -1), "warm")


# ------------------------------------------------------------------------------------------------- things on and around it

def lander():
    s = a51.Thing("lander", seed=633, reach=2.0, rise=0.4, rays=28, grime=0.2)
    for g in ((s.v, s.c) if a51.GREY else (s.c,)):
        g.cyl(1.9, 1.5, (0, 0, 1.1), 8, "metal_yellow_rust")
        g.cyl(1.35, 1.9, (0, 0, 2.6), 8, "concrete")
        for a in (45, 135, 225, 315):
            x, y = math.cos(rad(a)), math.sin(rad(a))
            g.bar((x * 1.7, y * 1.7, 2.0), (x * 2.9, y * 2.9, 0.15), 0.25, 0.25, "metal_yellow_rust")
            g.cyl(0.45, 0.14, (x * 2.95, y * 2.95, 0.0), 10, "metal_yellow_rust")
    if a51.GREY:
        return s
    v = s.v
    A = lambda k: rad(45.0 * k)
    p = lambda r, k, z: Vector((r * math.cos(A(k)), r * math.sin(A(k)), z))
    good = lambda k: math.sin(rad(45 * k + 22.5)) > -0.1                        # what the camera sees
    # descent stage: gold foil over cartons
    for k in range(8):
        out = p(1, k + 0.5, 0)
        front = good(k)
        for z0, z1, r0, r1 in ((1.1, 1.75, 1.86, 1.9), (1.75, 2.6, 1.9, 1.9)):
            with v.part(uvrand=True):
                v.face([p(r0, k, z0), p(r0, k + 1, z0), p(r1, k + 1, z1), p(r1, k, z1)], "foil_gold" if front else "cardboard", out=out, wear=0.0)
        if not front:
            m = (p(1.9, k, 1.85) + p(1.9, k + 1, 1.85)) / 2
            for z in (1.3, 2.35):
                a51.flat(v, m * 1.004 + Vector((-out.y * 0.62, out.x * 0.62, z - 1.85)), m * 1.004 + Vector((out.y * 0.62, -out.x * 0.62, z - 1.85)), 0.13, "canvas_tan", out)
    v.face([p(1.9, k, 2.6) for k in range(8)], "foil_gold", out=(0, 0, 1))
    v.face([p(1.86, k, 1.1) for k in range(8)], "cardboard", out=(0, 0, -1))
    for L in ([(0.78, 0.42), (0.6, 0.62), (0.42, 1.12)], [(0.42, 1.12), (0.6, 0.62), (0.78, 0.42)]):      # outside and inside
        v.lathe(L, 12, "foil_silver")
    # upper stage: silver boxes with two three-cornered windows and a hatch
    for k in range(8):
        out = p(1, k + 0.5, 0)
        front = good(k)
        r1 = 1.33
        with v.part(uvrand=True):
            v.face([p(r1, k, 2.6), p(r1, k + 1, 2.6), p(r1, k + 1, 3.9), p(r1, k, 3.9)], "foil_silver" if front else "cardboard", out=out)
            v.face([p(r1, k, 3.9), p(r1, k + 1, 3.9), p(0.95, k + 1, 4.5), p(0.95, k, 4.5)], "foil_silver" if front else "cardboard", out=out)
    v.face([p(0.95, k, 4.5) for k in range(8)], "foil_silver", out=(0, 0, 1))
    for k, sg in ((1, -1), (2, 1)):
        o = p(1, k + 0.5, 0)
        t = Vector((-o.y, o.x, 0)) * sg
        m = (p(1.33, k, 0) + p(1.33, k + 1, 0)) / 2 + o * 0.012
        T = [m + t * -0.36 + Vector((0, 0, 3.72)), m + t * 0.34 + Vector((0, 0, 3.72)), m + t * -0.22 + Vector((0, 0, 3.16))]
        c = (T[0] + T[1] + T[2]) / 3
        v.face([c + (q - c) * 1.28 for q in T], "paint_black", out=o)
        v.face([q + o * 0.006 for q in T], "lamp_warm", out=o)
    with v.facing((0, 1.32, 2.62), (0, 1)):
        v.box(0.86, 0.12, 0.84, (0, 0.0, 0.46), "foil_silver", c=0.03)
        v.box(0.66, 0.03, 0.66, (0, 0.07, 0.46), "paint_black")
    v.cyl(0.36, 0.3, (0, -0.1, 4.45), 10, "foil_silver", r2=0.42)
    with v.at(0.62, 0.35, 4.5, rx=-38, rz=-20):
        for L in ([(0.02, 0.32), (0.24, 0.37), (0.42, 0.52)], [(0.42, 0.52), (0.24, 0.37), (0.02, 0.32)]):
            v.lathe(L, 10, "foil_silver")
        v.rod((0, 0, 0), (0, 0, 0.6), 0.02, 4, "steel", caps=False)
    for k in (0.5, 3.5):                                                       # little nozzles: funnels from the kitchen
        q = p(1.42, k, 3.3)
        v.box(0.22, 0.22, 0.22, q, "foil_silver")
        for d in ((0, 0, 1), (0, 0, -1), (p(1, k, 0).x, p(1, k, 0).y, 0)):
            v.cyl(0.03, 0.2, q + Vector(d) * 0.1, 7, "foil_silver", r2=0.11, axis=d, caps=False)
            with v.at(m=a51.Matrix.Translation(q + Vector(d) * 0.1) @ kit.frame(d, (0, 1, 0) if abs(d[2]) > 0.9 else (0, 0, 1))):
                v.lathe([(0.11, 0.2), (0.03, 0.0)], 7, "paint_black")
    # legs
    for a in (45, 135, 225, 315):
        x, y = math.cos(rad(a)), math.sin(rad(a))
        m = "foil_gold" if y > 0 else "cardboard"
        v.bar((x * 1.7, y * 1.7, 2.0), (x * 2.9, y * 2.9, 0.15), 0.17, 0.17, m, up=(x, y, 0))
        for d in (-1, 1):
            q = rad(a + d * 24)
            v.bar((math.cos(q) * 1.78, math.sin(q) * 1.78, 1.25), (x * 2.5, y * 2.5, 0.78), 0.08, 0.08, m, caps=False)
        with v.at(x * 2.95, y * 2.95, 0.0):
            v.lathe([(0.30, 0.0), (0.46, 0.13), (0.30, 0.10), (0.02, 0.12)], 10, m)
    q0, q1 = Vector((1.25, 1.25, 2.05)), Vector((2.02, 2.02, 0.5))
    n = Vector((0.5, 0.5, 0.5))
    t = Vector((-1, 1, 0)).normalized() * 0.24
    for sg in (-1, 1):
        v.bar(q0 + t * sg + n * 0.3, q1 + t * sg + n * 0.3, 0.05, 0.05, "foil_silver", caps=False)
    for i in range(6):
        m = q0.lerp(q1, (i + 0.5) / 6) + n * 0.3
        v.bar(m - t, m + t, 0.04, 0.04, "foil_silver", caps=False)
        if i in (0, 5):                                                        # it is held at both ends
            w = (m.x - 0.15 - 1.2) / 0.85
            v.bar(Vector((1.2, 1.2, 2.0)).lerp(Vector((2.05, 2.05, 0.15)), clamp(w, 0.02, 0.95)), m, 0.05, 0.05, "foil_silver", caps=False)
    a51.wall_mark(v, "away_camera", 1.42, (0, -1.34, 3.25), (0, -1))
    v.bar((-0.4, -1.25, 0.0), (-0.3, -1.42, 2.4), 0.09, 0.05, "planks_raw")      # it would fall over otherwise
    v.bar((0.5, -1.25, 0.0), (0.42, -1.42, 2.4), 0.09, 0.05, "planks_raw")
    return s


def flag():
    s = a51.Thing("moon_flag", seed=634, reach=0.6, rise=0.2, rays=28, grime=0.2)
    for g in ((s.v, s.c) if a51.GREY else (s.c,)):
        g.bar((0, 0, -0.2), (0, 0, 2.7), 0.08, 0.08, "metal_grey")
        if g is s.v:
            a51.box(g, (0.0, -0.02, 1.75), (1.4, 0.02, 2.65), "concrete")
    if a51.GREY:
        return s
    v = s.v
    v.rod((0, 0, -0.2), (0, 0, 2.72), 0.03, 7, "steel")
    v.rod((0, 0, 2.66), (1.5, 0, 2.66), 0.016, 5, "steel")                       # there is no wind on the moon. There is wire
    wave = lambda a, b: 0.09 * math.sin(a * 8.5 + 0.6) * (0.35 + 0.65 * (1 - b)) * (0.3 + a)
    at = lambda a, b: Vector((0.03 + 1.44 * a, wave(a, b), 1.74 + 0.92 * b - 0.05 * a * (1 - b)))
    for sg in (-1, 1):                          # two layers: the game does not draw the backs of faces
        with v.part():
            for i in range(10):
                for j in range(3):
                    q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                    v.face([at(a / 10, b / 3) + Vector((0, sg * 0.002, 0)) for a, b in q], "paint_red", smooth=True, out=(0, sg, 0))
    sheet, uv, _ = a51.shape("emblem")
    for sg in (-1, 1):
        with v.part():
            for i in range(6):
                for j in range(2):
                    q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                    P = [at(0.5 + (a / 6 - 0.5) * 0.52, 0.5 + (b / 2 - 0.5) * 0.8) + Vector((0, sg * 0.012, 0)) for a, b in q]
                    v.face(P, "sign_" + sheet, [(lerp(uv[0], uv[2], (1 - a / 6) if sg > 0 else a / 6), lerp(uv[1], uv[3], b / 2)) for a, b in q], out=(0, sg, 0), smooth=True)
    return s


def film_lamp():
    s = a51.Thing("film_lamp", seed=635, reach=1.0, rise=0.3, rays=28, grime=0.2)
    for g in ((s.v, s.c) if a51.GREY else (s.c,)):
        g.bar((0, 0, 0), (0, 0, 3.4), 0.14, 0.14, "metal_grey")
        a51.box(g, (-0.7, -0.45, 3.2), (0.7, 0.45, 4.5), "metal_grey")
        for a in (90, 210, 330):
            g.bar((0, 0, 1.1), (1.0 * math.cos(rad(a)), 1.0 * math.sin(rad(a)), 0), 0.08, 0.08, "metal_grey")
    if a51.GREY:
        return s
    v = s.v
    for z0, z1, r in ((0.25, 1.7, 0.055), (1.7, 2.6, 0.042), (2.6, 3.3, 0.03)):
        v.rod((0, 0, z0), (0, 0, z1), r, 7, "steel")
        v.cyl(r * 1.7, 0.1, (0, 0, z1 - 0.06), 7, "iron_dark")
    for a in (90, 210, 330):
        c, q = math.cos(rad(a)), math.sin(rad(a))
        v.bar((0.05 * c, 0.05 * q, 1.15), (1.0 * c, 1.0 * q, 0.03), 0.06, 0.03, "steel", up=(0, 0, 1))
        v.bar((0.04 * c, 0.04 * q, 0.42), (0.62 * c, 0.62 * q, 0.44), 0.04, 0.025, "steel", caps=False)
    with v.at(0.55, 0.3, 0.12, rz=30):
        v.box(0.62, 0.36, 0.2, (0, 0, 0), "canvas_tan", c=0.08)
    d = Vector((0, 1, -0.36)).normalized()
    with v.at(m=a51.Matrix.Translation((0, 0, 3.85)) @ kit.frame(d, (0, 0, 1))):
        v.lathe([(0.02, -0.62), (0.34, -0.6), (0.44, -0.45), (0.44, 0.22), (0.5, 0.24), (0.5, 0.34), (0.44, 0.34)], 14, "iron_dark")
        v.lathe([(0.445, 0.34), (0.25, 0.37), (0.02, 0.38)], 14, "lamp_warm")
        for z in (-0.3, -0.12, 0.06):
            v.lathe([(0.445, z - 0.03), (0.475, z), (0.445, z + 0.03)], 14, "metal_grey")
        for k, (x, y) in enumerate(((0, 1), (1, 0), (0, -1), (-1, 0))):         # barn doors
            t = Vector((-y, x, 0)) * (0.36 if x == 0 else 0.3)
            e = Vector((x, y, 0))
            a, b = e * 0.48 + Vector((0, 0, 0.34)), e * (0.78 if x == 0 else 0.72) + Vector((0, 0, 0.86))
            a51.sheet2(v, [a - t, a + t, b + t * 1.25, b - t * 1.25], "paint_black", e)
        for sg in (-1, 1):                                                     # fork
            v.bar((sg * 0.52, 0, 0), (sg * 0.52, -0.55, -0.12), 0.04, 0.05, "steel", caps=False)
            v.cyl(0.05, 0.12, (sg * 0.43, 0, 0), 6, "steel", axis=(sg, 0, 0))
        v.bar((-0.54, -0.55, -0.12), (0.54, -0.55, -0.12), 0.05, 0.04, "steel")
    v.tube([(0.0, -0.45, 3.9), (0.12, -0.5, 2.6), (0.05, -0.16, 1.0), (-0.2, -0.5, 0.05), (-0.8, -0.9, 0.03)], 0.022, 4, "rubber")
    s.lamp(Vector((0, 0, 3.85)) + d * 0.7, d, "spot")
    return s


def camera_crane():
    s = a51.Thing("camera_crane", seed=636, reach=1.5, rise=0.4, rays=28, grime=0.3)
    for g in ((s.v, s.c) if a51.GREY else (s.c,)):
        a51.box(g, (-0.8, -1.3, 0.1), (0.8, 1.3, 0.7), "metal_grey")
        g.bar((0, 0, 0.7), (0, 0, 2.2), 0.3, 0.3, "metal_grey")
        g.bar((0, -2.6, 1.6), (0, 4.6, 3.4), 0.25, 0.3, "metal_grey")
        a51.box(g, (-0.5, 4.2, 3.4), (0.5, 5.4, 4.6), "metal_grey")
        a51.box(g, (-0.5, -3.1, 1.0), (0.5, -2.2, 2.0), "metal_grey")
    if a51.GREY:
        return s
    v = s.v
    v.box(1.5, 2.6, 0.16, (0, 0, 0.5), "metal_yellow_rust", c=0.03)
    v.box(0.9, 1.5, 0.12, (0, 0, 0.64), "metal_grate")
    for x in (-0.66, 0.66):
        for y in (-0.95, 0.95):
            parts.tyre(v, 0.24, 0.2, (x, y, 0.24), (1, 0, 0), 12)
            v.cyl(0.12, 0.22, (x - 0.11, y, 0.24), 8, "metal_grey", axis=(1, 0, 0))
    v.cyl(0.15, 1.5, (0, 0, 0.68), 10, "metal_grey")
    v.cyl(0.24, 0.14, (0, 0, 0.7), 10, "iron_dark")
    v.box(0.36, 0.4, 0.34, (0, 0, 2.2), "iron_dark", c=0.03)
    a, b = Vector((0, -2.6, 1.6)), Vector((0, 4.6, 3.4))
    a51.lattice(v, a, b, 0.26, 0.2, 4, 12, 0.03, "metal_yellow_rust", up=(0, 0, 1))
    for z in (1.22, 1.5, 1.78):                                                # weights
        v.box(0.9, 0.8, 0.24, (0, -2.65, z), "iron_dark", c=0.04)
    # platform with the camera and whoever has been sitting there since 1969
    v.box(0.95, 1.2, 0.08, (0, 4.8, 3.42), "metal_grate")
    v.box(0.3, 0.3, 0.32, (0.1, 4.42, 3.6), "planks_raw")
    a51.figure(v, (0.1, 4.42, 3.32), 0.0, "plastic_blue", "fabric", "sit", 1.45, hat="canvas_tan", arms=((0.05, 0.5, 0.0), (-0.2, 0.5, 0.02)))
    v.rod((-0.12, 5.1, 3.44), (-0.12, 5.1, 4.02), 0.04, 6, "iron_dark")
    v.box(0.26, 0.62, 0.34, (-0.12, 5.12, 4.2), "plastic_black", c=0.02)
    for y in (4.98, 5.26):
        v.cyl(0.17, 0.1, (-0.17, y, 4.5), 12, "plastic_black", axis=(1, 0, 0))
    v.cyl(0.085, 0.24, (-0.12, 5.43, 4.2), 10, "iron_dark", axis=(0, 1, 0), r2=0.11)
    v.face([(-0.12 + 0.085 * math.cos(math.tau * k / 8), 5.675, 4.2 + 0.085 * math.sin(math.tau * k / 8)) for k in range(8)], "glass_dark", out=(0, 1, 0))
    v.box(0.05, 0.03, 0.05, (-0.02, 5.44, 4.34), "beacon_red")
    a51.wall_mark(v, "b_clapper", 0.5, (0.452, -2.65, 1.5), (1, 0))
    v.tube([(0.1, 0.1, 0.72), (0.5, -0.8, 0.6), (0.9, -1.5, 0.03), (1.6, -2.6, 0.03)], 0.02, 4, "rubber")
    return s


def director_chair():
    s = a51.Thing("director_chair", seed=637, reach=0.6, rise=0.2, rays=28, grime=0.2)
    for g in ((s.v, s.c) if a51.GREY else (s.c,)):
        a51.box(g, (-0.32, -0.28, 0.0), (0.32, 0.28, 0.75), "planks_raw")
        a51.box(g, (-0.32, -0.32, 0.75), (0.32, -0.24, 1.35), "planks_raw")
    if a51.GREY:
        return s
    v = s.v
    W = "planks_raw"
    for y in (-0.25, 0.25):
        v.bar((-0.28, y, 0.02), (0.28, y, 0.72), 0.045, 0.03, W, up=(0, 1, 0))
        v.bar((0.28, y, 0.02), (-0.28, y, 0.72), 0.045, 0.03, W, up=(0, 1, 0))
    for x in (-0.29, 0.29):
        v.bar((x, -0.29, 0.02), (x, 0.29, 0.02), 0.045, 0.04, W)
        v.bar((x, -0.27, 0.72), (x, 0.27, 0.72), 0.045, 0.04, W)
        v.bar((x, -0.25, 0.70), (x, -0.29, 1.36), 0.04, 0.04, W)
        v.bar((x, 0.23, 0.72), (x, 0.23, 0.98), 0.035, 0.035, W)
        v.box(0.07, 0.6, 0.03, (x, -0.02, 1.0), W, c=0.01)
    for flip in (False, True):
        v.grid(lambda a, b: (lerp(-0.29, 0.29, a), lerp(-0.25, 0.27, b), 0.735 - 0.05 * math.sin(math.pi * a)), linspace(0, 1, 6), [0, 1], "canvas_green", flip=flip)
    bow = lambda a: 0.035 * math.sin(math.pi * a)
    for flip in (False, True):
        v.grid(lambda a, b: (lerp(-0.29, 0.29, a), -0.275 - bow(a), lerp(1.08, 1.34, b)), linspace(0, 1, 6), [0, 1], "canvas_green", flip=flip)
    for sg in (-1, 1):
        sheet, uv, _ = a51.shape("b_director")
        a51.decal(v, sheet, lambda q, t, sg=sg: (lerp(0.26, -0.26, q) * sg, -0.275 - bow(0.5 + lerp(0.26, -0.26, q) * sg / 0.58) + sg * 0.006, lerp(1.09, 1.335, t)), lambda q, t, sg=sg: (0, sg, 0), 5, 1, 0.002, uv=uv)
    with v.at(0.06, 0.05, 0.71, rz=24):                                        # the script. It is short
        v.box(0.21, 0.29, 0.012, (0, 0, 0.0), "paint_white")
    with v.at(0.46, 0.12, 0.0, rx=0):
        for L in ([(0.16, 0.0), (0.045, 0.34), (0.045, 0.4)], [(0.045, 0.4), (0.045, 0.34), (0.16, 0.0)]):
            v.lathe(L, 10, "paint_red")
    return s


def BUILD(i):
    return {"moon_set": moon_set, "lander": lander, "moon_flag": flag, "film_lamp": film_lamp, "camera_crane": camera_crane, "director_chair": director_chair}[i]()
