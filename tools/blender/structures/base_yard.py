"""What stands about on the base in rows. Front = +Y (the game's -Z).

container_a/b/c  2.6 x 6.1 m, 2.6 high, stackable every 2.62 m, long side along Y. a: closed. b: "DEFINITELY EMPTY", with dents from
                 the inside. c: open at both ends, a car drives (or flies) through
blast_wall       3 x 5 m with a round foot, made to stand in rows every 3.2 m
sandbags         4 m long, 1 m high, flat enough on both sides to be jumped over
gate             14 m wide between a booth and a pylon, sign bridge above; node "boom" turns about its foot, cars fit under it
fence_military   8 m of pales with wire on top; flies when it is hit
crate_area_a/b/c wood, wood with something in it that glows, boxes on a pallet; fly too
generator        on two wheels, running
"""
import math

import a51
import kit
import parts
from a51 import flat, lattice, linspace, skirt
from base_light import lamp_box
from kit import Vector, lerp, rad

IDS = ["container_a", "container_b", "container_c", "blast_wall", "sandbags", "gate", "fence_military", "crate_area_a", "crate_area_b", "crate_area_c", "generator"]


def _s(r, z, cars=(), **k):
    return dict(night=True, views=[(34, 9, r, (0, 0, z), 32), (208, 11, r, (0, 0, z), 32)], cars=list(cars), **k)


SHOTS = {
    "container_a": dict(night=True, views=[(52, 7, 15, (0, 0, 1.3), 32), (232, 9, 15, (0, 0, 1.3), 32)], cars=[(2.6, 1.0, 0, 10)]),
    "container_b": dict(night=True, views=[(62, 7, 13, (0, 0, 1.3), 32), (20, 7, 13, (0, 0, 1.3), 32)], cars=[(2.9, 1.0, 0, 10)]),
    "container_c": dict(night=True, views=[(24, 6, 13, (0, 0, 1.3), 32), (232, 9, 15, (0, 0, 1.3), 32)], cars=[(0.0, 2.6, 0.05, 0)]),
    "blast_wall": dict(night=True, views=[(28, 6, 17, (0, 0, 2.4), 32), (206, 6, 17, (0, 0, 2.4), 32)], cars=[(2.2, 3.2, 0, 60)], also=[("blast_wall", (3.2, 0, 0, 0)), ("blast_wall", (-3.2, 0, 0, 0))]),
    "sandbags": _s(9, 0.5, [(0.4, 2.6, 0, 170)]),
    "gate": dict(night=True, views=[(196, 5, 30, (0, 0, 3.6), 30), (20, 5, 28, (0, 0, 3.6), 30), (150, 6, 13, (-7.4, -0.6, 2.0), 32)], cars=[(1.6, -6.0, 0, 0), (-2.6, 5.0, 0, 180)]),
    "fence_military": _s(12, 1.3, [(1.0, 2.6, 0, 150)], also=[("fence_military", (8.2, 0, 0, 0)), ("fence_military", (-8.2, 0, 0, 0))]),
    "crate_area_a": _s(5.6, 0.6, [(1.7, -1.2, 0, 40)]),
    "crate_area_b": _s(6.2, 0.5, [(1.9, -1.2, 0, 40)]),
    "crate_area_c": _s(5.6, 0.6, [(1.7, -1.2, 0, 40)]),
    "generator": _s(9, 0.9, [(2.2, 1.0, 0, 10)]),
}


# ------------------------------------------------------------------------------------------------- containers

CW, CL, CH = 1.3, 3.05, 2.6                     # half width, half length, height


def container(k):
    s = a51.Thing("container_" + k, seed=760 + ord(k), reach=2.5, rise=0.5, rays=24, grime=0.5)
    v, c, vc = s.v, s.c, s.vc
    mat = {"a": "container_red", "b": "container_green", "c": "metal_blue"}[k]
    for sx in (-1, 1):                                                          # frame
        for sy in (-1, 1):
            v.box(0.16, 0.16, CH - 0.3, (sx * (CW - 0.08), sy * (CL - 0.08), CH / 2), mat, faces="xXyY")
            for z in (0.075, CH - 0.075):
                v.box(0.19, 0.2, 0.15, (sx * (CW - 0.09), sy * (CL - 0.095), z), "iron_dark")
        for z, h in ((0.08, 0.16), (CH - 0.07, 0.14)):
            v.box(0.1, 2 * CL - 0.38, h, (sx * (CW - 0.05), 0, z), mat, faces="xXzZ")
    for sy in (-1, 1):
        v.box(2 * CW - 0.36, 0.1, 0.14, (0, sy * (CL - 0.05), CH - 0.07), mat, faces="yYzZ")
    v.face([(-CW + 0.1, -CL + 0.1, CH - 0.03), (CW - 0.1, -CL + 0.1, CH - 0.03), (CW - 0.1, CL - 0.1, CH - 0.03), (-CW + 0.1, CL - 0.1, CH - 0.03)], mat, out=(0, 0, 1))
    if k == "c":
        tunnel(s, mat)
        return s
    c.box(2 * CW, 2 * CL, CH, (0, 0, CH / 2))
    v.box(2 * CW - 0.34, 0.1, 0.16, (0, -CL + 0.05, 0.08), mat, faces="yYzZ")
    v.box(2 * CW - 0.34, 0.1, 0.12, (0, CL - 0.05, 0.06), mat, faces="yYzZ")
    v.face([(-CW + 0.15, -CL + 0.04, 0.1), (CW - 0.15, -CL + 0.04, 0.1), (CW - 0.15, -CL + 0.04, CH - 0.1), (-CW + 0.15, -CL + 0.04, CH - 0.1)], mat, out=(0, -1, 0))
    X = CW - 0.035
    if k == "a":
        for sg in (-1, 1):
            v.face([(sg * X, -CL + 0.15, 0.1), (sg * X, CL - 0.15, 0.1), (sg * X, CL - 0.15, CH - 0.1), (sg * X, -CL + 0.15, CH - 0.1)], mat, out=(sg, 0, 0))
            a51.wall_mark(v, "nowhere", 5.0, (sg * X, 0, 1.38), (sg, 0), y=0.008)
        a51.wall_mark(v, "way_up", 1.9, (0, -CL + 0.04, 1.45), (0, -1), y=0.008)
    else:                                                                       # somebody has been knocking
        D = {1: [(-1.55, 0.72, 0.44, 0.17), (-0.70, 0.98, 0.32, 0.12), (1.25, 0.66, 0.52, 0.21), (2.10, 1.00, 0.30, 0.11)],
             -1: [(1.75, 0.70, 0.46, 0.18), (0.55, 0.92, 0.34, 0.13), (-1.35, 0.60, 0.48, 0.20)]}
        Z = [0.1, 0.32, 0.5, 0.66, 0.82, 1.0, 1.2, 1.4, CH - 0.1]
        for sg, L in D.items():
            def f(y, z, L=L, sg=sg):
                h = sum(d * max(0.0, 1 - ((y - a) ** 2 + (z - b) ** 2) / (r * r)) ** 1.3 for a, b, r, d in L)
                return Vector((sg * (X + h), y, z))
            v.grid(f, linspace(-CL + 0.15, CL - 0.15, 25), Z, mat, flip=sg < 0, smooth=True)
            a51.wall_mark(v, "def_empty", 5.2, (sg * X, 0, 2.02), (sg, 0), y=0.008)
            a51.wall_mark(v, "no_knock", 4.3, (sg * X, 0, 1.55), (sg, 0), y=0.008)
            for y in (-2.45, 2.45):                                             # the vents are lit
                for i in range(3):
                    v.box(0.02, 0.44, 0.025, (sg * (X + 0.004), y, 1.52 + 0.07 * i), "neon_green", faces="xXzZ")
        a51.wall_mark(v, "way_up", 1.9, (0, -CL + 0.04, 1.45), (0, -1), y=0.008)
    # doors: two leaves, four rods, handles
    y = CL - 0.045
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 0.015, sx * (CW - 0.16)))
        v.face([(x0, y, 0.12), (x1, y, 0.12), (x1, y, CH - 0.14), (x0, y, CH - 0.14)], mat, out=(0, 1, 0))
        for x in (0.30, 0.88):
            v.rod((sx * x, y + 0.045, 0.08), (sx * x, y + 0.045, CH - 0.08), 0.022, 5, "steel", caps=False)
            v.box(0.05, 0.07, 0.10, (sx * x, y + 0.03, 1.15), "iron_dark")
            v.box(0.34, 0.03, 0.05, (sx * (x + 0.14), y + 0.075, 1.0 + (0.12 if x > 0.5 else 0)), "steel")
    if k == "a":
        a51.wall_mark(v, "unload", 1.9, (0, y, 1.85), (0, 1), y=0.008)
    else:
        a51.wall_mark(v, "form_12b", 1.9, (0, y, 1.85), (0, 1), y=0.008)
        v.box(0.03, 0.02, CH - 0.3, (0, y, CH / 2), "neon_green", faces="xXY")
        v.box(2 * CW - 0.4, 0.02, 0.03, (0, y, 0.135), "neon_green", faces="YzZ")
    return s


def tunnel(s, mat):
    """The open one: ribbed walls, doors folded back against the sides, a floor without a step."""
    v, c, vc = s.v, s.c, s.vc
    F, B, IN = 0.05, 0.55, CW - 0.10            # floor, length of its bevel, half width inside
    for g in (v, c):
        m = "planks_raw" if g is v else mat
        S = [(-CL, 0.0), (-CL + B, F), (CL - B, F), (CL, 0.0)]
        with g.part():
            for (a, za), (b, zb) in zip(S, S[1:]):
                g.face([(-IN, a, za), (IN, a, za), (IN, b, zb), (-IN, b, zb)], m, out=(0, 0, 1))
    c.face([(-IN, -CL, 0), (IN, -CL, 0), (IN, CL, 0), (-IN, CL, 0)], out=(0, 0, -1))
    for sg in (-1, 1):                          # collision of a wall: its inner face opens like a funnel at both ends
        q = [(CW, -CL), (CW, CL), (CW - 0.02, CL), (IN, CL - 0.5), (IN, -CL + 0.5), (CW - 0.02, -CL)]
        with c.part():
            for a, b in zip(q, q[1:] + q[:1]):
                n = Vector((b[1] - a[1], a[0] - b[0], 0))
                m = Vector(((a[0] + b[0]) / 2 - (CW + IN) / 2, (a[1] + b[1]) / 2 * 0.02, 0))
                c.face([(sg * a[0], a[1], 0), (sg * b[0], b[1], 0), (sg * b[0], b[1], CH), (sg * a[0], a[1], CH)], out=(sg * n.x if n.dot(m) > 0 else -sg * n.x, n.y if n.dot(m) > 0 else -n.y, 0))
            for z, d in ((0.0, -1), (CH, 1)):
                c.face([(sg * a, b, z) for a, b in q], out=(0, 0, d))
        # ribs outside and inside
        n = 13
        p0, p1 = -CL + 0.16, CL - 0.16
        step = (p1 - p0) / n
        P = []
        for i in range(n):
            a = p0 + i * step
            P += [(a + step * 0.10, 0.0), (a + step * 0.40, 0.0), (a + step * 0.55, 1.0), (a + step * 0.95, 1.0)]
        for x0, x1, o in ((CW - 0.012, CW - 0.055, sg), (IN + 0.004, IN + 0.040, -sg)):
            with v.part():
                for (a, h), (b, k) in zip(P, P[1:]):
                    xa, xb = lerp(x0, x1, h), lerp(x0, x1, k)
                    v.face([(sg * xa, a, 0.1), (sg * xb, b, 0.1), (sg * xb, b, CH - 0.12), (sg * xa, a, CH - 0.12)], mat, out=(o, 0, 0), wear=0.1)
        a51.wall_mark(v, "evidence", 3.7, (sg * (CW - 0.012), 0, 1.42), (sg, 0), y=0.008)
        v.box(0.02, 2 * CL - 0.8, 0.07, (sg * (IN - 0.004), 0, 1.0), "edge_white", faces="xXzZ")      # shows in the dark how wide it is
        for sy in (-1, 1):                                                      # doors, folded back
            x = sg * (CW + 0.035)
            v.box(0.05, 1.12, CH - 0.24, (x, sy * (CL - 0.62), CH / 2), mat)
            v.rod((x + sg * 0.05, sy * (CL - 0.36), 0.14), (x + sg * 0.05, sy * (CL - 0.36), CH - 0.14), 0.022, 5, "steel", caps=False)
            v.rod((x + sg * 0.05, sy * (CL - 0.92), 0.14), (x + sg * 0.05, sy * (CL - 0.92), CH - 0.14), 0.022, 5, "steel", caps=False)
    v.face([(-IN, -CL + 0.1, CH - 0.12), (IN, -CL + 0.1, CH - 0.12), (IN, CL - 0.1, CH - 0.12), (-IN, CL - 0.1, CH - 0.12)], mat, out=(0, 0, -1))
    c.box(2 * CW, 2 * CL, 0.14, (0, 0, CH - 0.07))
    for y in (-2.2, 0.0, 2.2):                  # hoops of light: one sees from far away that it is a way through
        v.box(2 * IN - 0.02, 0.05, 0.04, (0, y, CH - 0.14), "lamp_cool")
        for sg in (-1, 1):
            v.box(0.035, 0.05, CH - 0.5, (sg * (IN - 0.012), y, (CH - 0.12) / 2 + 0.1), "lamp_cool", faces="xXyYz")
    for sy, name in ((1, "end_open"), (-1, "end_open2")):
        v.box(2 * CW - 0.36, 0.08, 0.34, (0, sy * (CL - 0.06), CH - 0.24), "iron_dark")
        a51.wall_mark(v, name, 2.0, (0, sy * (CL - 0.02), CH - 0.235), (0, sy), y=0.006)


# ------------------------------------------------------------------------------------------------- walls

def blast_wall():
    s = a51.Thing("blast_wall", seed=771, reach=2.5, rise=0.6, rays=24, grime=0.5)
    v, c = s.v, s.c
    H, HW = 5.0, 1.5
    foot = [(1.42, -0.06), (1.20, 0.055), (0.92, 0.16), (0.66, 0.34), (0.46, 0.60), (0.33, 0.95), (0.25, 1.40)]
    side = foot + [(0.21, 2.0), (0.165, H - 0.06), (0.11, H)]
    mats = ["concrete"] * 6 + ["concrete", "concrete", "edge_white"]
    prof = side + [(-a, b) for a, b in reversed(side)]
    for g in (v, c):
        q = prof if g is v else [p for i, p in enumerate(foot) if i in (0, 2, 4, 6)] + [(0.165, H)]
        q = q if g is v else q + [(-a, b) for a, b in reversed(q)]
        n = len(q)
        with g.part():
            run = 0.0
            for i in range(n - 1):
                (a, za), (b, zb) = q[i], q[i + 1]
                L = math.hypot(b - a, zb - za)
                m = mats[min(i, n - 2 - i)] if g is v and min(i, n - 2 - i) < len(mats) else "edge_white" if g is v else "concrete"
                g.face([(-HW, a, za), (HW, a, za), (HW, b, zb), (-HW, b, zb)], m, [(0, run), (2 * HW, run), (2 * HW, run + L), (0, run + L)], out=(0, a + b if abs(a + b) > 1e-6 else 0, 0.4),
                       smooth=zb < 1.6 and za < 1.6, wear=0.2)
                run += L
            for sg in (-1, 1):
                g.face([(sg * HW, a, z) for a, z in q], "concrete", out=(sg, 0, 0), wear=0.4)
            g.face([(-HW, q[0][0], q[0][1]), (HW, q[0][0], q[0][1]), (HW, q[-1][0], q[-1][1]), (-HW, q[-1][0], q[-1][1])], "concrete", out=(0, 0, -1))
    tilt = math.degrees(math.atan2(0.21 - 0.165, H - 2.06))
    y = lambda z: lerp(0.21, 0.165, (z - 2.0) / (H - 2.06))
    for sg, name, w in ((1, "wall_1", 2.6), (-1, "other_side", 2.6)):
        a51.wall_mark(v, name, w, (0, sg * y(3.6), 3.6), (0, sg), -tilt, y=0.008)
        with v.part(b=0.5):                                                     # hazard band, on the straight part
            z0, z1 = 2.08, 2.5
            v.face([(-HW, sg * (y(z0) + 0.006), z0), (HW, sg * (y(z0) + 0.006), z0), (HW, sg * (y(z1) + 0.006), z1), (-HW, sg * (y(z1) + 0.006), z1)], "hazard",
                   [(0, 0), (3.2, 0), (3.2, 0.42), (0, 0.42)], out=(0, sg, 0))
    for x in (-0.8, 0.8):                                                       # eyes to lift it by
        v.tube([(x - 0.09, 0, H - 0.02), (x - 0.07, 0, H + 0.14), (x + 0.07, 0, H + 0.14), (x + 0.09, 0, H - 0.02)], 0.018, 4, "metal_rust", caps=False)
    return s


def bag(g, at, rz, rx=0.0, L=0.66, W=0.46, H=0.25, mat="canvas_tan"):
    """Sandbag: thick in the middle, tied at both ends, lying on its flat side."""
    ring = [(-0.5, 0.02), (-0.40, -0.40), (-0.18, -0.5), (0.18, -0.5), (0.40, -0.40), (0.5, 0.02), (0.34, 0.40), (0.0, 0.52), (-0.34, 0.40)]
    n = len(ring)
    with g.at(at[0], at[1], at[2], rz=rz, rx=rx):
        R = [[(x * L, y * W * a, z * H * b) for y, z in ring] for x, a, b in ((-0.5, 0.40, 0.42), (-0.38, 0.88, 0.88), (0.0, 1.0, 1.0), (0.38, 0.88, 0.88), (0.5, 0.40, 0.42))]
        with g.part(uvrand=True):
            for a, b in zip(R, R[1:]):
                for i in range(n):
                    if i in (1, 2, 3):
                        continue                # nobody sees it from below
                    j = (i + 1) % n
                    m = (Vector(a[i]) + Vector(a[j]) + Vector(b[i]) + Vector(b[j])) / 4
                    g.face([a[i], a[j], b[j], b[i]], mat, out=(m.x * 0.2, m.y, m.z + 0.02), smooth=True, wear=0.15)
            for r, sg in ((R[0], -1), (R[-1], 1)):
                g.face(r, mat, out=(sg, 0, 0), smooth=True)


def sandbags():
    s = a51.Thing("sandbags", seed=776, reach=1.5, rise=0.35, rays=26, grime=0.6, sharp=62.0)
    v, c = s.v, s.c
    rng = kit.random.Random(12)
    HL, H, D = 2.0, 0.95, 1.55                   # half length, height, half depth
    n, h, w = 4, 0.232, 0.63
    for k in range(n):                          # rows that step back; the top one is shared
        z = 0.115 + k * h
        y = lerp(D - 0.26, 0.0, k / (n - 1))
        for sg in ((1, -1) if k < n - 1 else (1,)):
            m = 6 if (k + (sg < 0)) % 2 else 7
            for i in range(m):
                bag(v, ((i - (m - 1) / 2) * w + rng.uniform(-0.02, 0.02), sg * y + rng.uniform(-0.03, 0.03), z + rng.uniform(-0.012, 0.012)), rng.uniform(-5, 5) + (180 if rng.random() < 0.5 else 0),
                    0.0, 0.67, 0.50, 0.26)
    for sg in (-1, 1):                          # and across at both ends
        for k in range(n - 1):
            q = lerp(D - 0.62, 0.0, k / (n - 1))
            m = max(1, round(2 * q / w))
            for i in range(m):
                bag(v, (sg * (HL + 0.02 - 0.05 * k), (i - (m - 1) / 2) * w, 0.115 + k * h), 90 + rng.uniform(-6, 6), 0.0, 0.64, 0.44, 0.26)
    for sg in (-1, 1):                          # nothing to look through
        v.face([(-HL + 0.1, sg * (D - 0.34), 0.05), (HL - 0.1, sg * (D - 0.34), 0.05), (HL - 0.1, 0, H - 0.16), (-HL + 0.1, 0, H - 0.16)], "canvas_tan", out=(0, sg, 1))
    e = HL + 0.22
    P = [(-e, -D, -0.05), (e, -D, -0.05), (e, D, -0.05), (-e, D, -0.05)]
    T = [(-e + 0.45, -0.2, H - 0.02), (e - 0.45, -0.2, H - 0.02), (e - 0.45, 0.2, H - 0.02), (-e + 0.45, 0.2, H - 0.02)]
    with c.part():
        for i in range(4):
            j = (i + 1) % 4
            c.face([P[i], P[j], T[j], T[i]], out=(P[i][0] + P[j][0], P[i][1] + P[j][1], 0.5))
        c.face(P, out=(0, 0, -1))
        c.face(T, out=(0, 0, 1))
    return s


# ------------------------------------------------------------------------------------------------- the gate

def gate():
    s = a51.Thing("gate", seed=781, reach=4.0, rise=0.8, rays=28, grime=0.4)
    v, c, vc = s.v, s.c, s.vc
    PX, BZ = 8.05, 7.0                          # middle of booth and pylon, middle of the bridge
    # booth: an island with a round foot, a box with windows, somebody in it
    x0, x1, y0, y1 = -PX - 1.15, -PX + 1.15, -1.5, 1.5
    foot = a51.concave(1.25, 46.0, 12.0, 0.4)
    T = foot[-1][1]
    m = len(foot)
    skirt(v, (x0, y0), (x1, y1), foot, ["concrete"] * (m - 1), top="concrete_floor")
    skirt(c, (x0, y0), (x1, y1), foot, "concrete", seg=2, bottom="concrete")
    ZR = 2.75
    a51.box(c, (x0, y0, T - 0.05), (x1, y1, ZR + 0.22))
    for (ax, ay, bx, by), n in (((x0, y1, x1, y1), (0, 1)), ((x1, y0, x1, y1), (1, 0)), ((x0, y0, x1, y0), (0, -1)), ((x0, y0, x0, y1), (-1, 0))):
        L = math.hypot(bx - ax, by - ay)
        with v.facing(((ax + bx) / 2, (ay + by) / 2, 0), n):
            full = n == (-1, 0)
            v.box(L, 0.08, (ZR if full else 1.12) - T, (0, -0.04, ((ZR if full else 1.12) + T) / 2), "mil_green")
            if not full:
                v.box(L + 0.06, 0.16, 0.06, (0, -0.05, 1.14), "metal_grey")
                for x in (-L / 2 + 0.05, 0.0, L / 2 - 0.05) if L > 2.5 else (-L / 2 + 0.05, L / 2 - 0.05):
                    v.box(0.09, 0.09, ZR - 1.14, (x, -0.05, (ZR + 1.14) / 2), "mil_green", faces="xXyY")
    v.box(x1 - x0 + 0.5, y1 - y0 + 0.5, 0.2, (-PX, 0, ZR + 0.1), "paint_white")
    for sg in (-1, 1):
        with v.part(b=0.5):
            v.face([(x0 - 0.25, sg * (y1 + 0.256), ZR + 0.02), (x1 + 0.25, sg * (y1 + 0.256), ZR + 0.02), (x1 + 0.25, sg * (y1 + 0.256), ZR + 0.18), (x0 - 0.25, sg * (y1 + 0.256), ZR + 0.18)], "hazard",
                   [(0, 0), (3.2, 0), (3.2, 0.16), (0, 0.16)], out=(0, sg, 0))
    v.box(1.5, 0.4, 0.06, (-PX, 0, ZR - 0.03), "lamp_warm")
    v.box(0.5, 2.2, 0.06, (x1 - 0.4, 0, 1.0), "planks_raw")
    a51.grey(v, (-PX + 0.05, -0.15, T), -90.0, 1.62, True)
    k = 1.62 / 1.75
    with v.at(-PX + 0.05, -0.15, T, rz=-90.0):  # the man at the gate. Cap and moustache: regulation
        z = (0.52 + 0.86) * k
        v.lathe([(0.235 * k, z + 0.13), (0.215 * k, z + 0.30), (0.004, z + 0.33)], 9, "mil_green")
        v.box(0.36 * k, 0.20, 0.025, (0, 0.24 * k, z + 0.135), "iron_dark")
        v.box(0.17, 0.05, 0.045, (0, 0.155, z - 0.085), "iron_dark")
    a51.wall_mark(v, "l_text", 0.6, (x1 - 0.36, 0.95, 1.29), (-1, 0), 0, y=0.02)
    v.box(0.06, 0.66, 0.46, (x1 - 0.33, 0.95, 1.27), "iron_dark")
    a51.wall_mark(v, "b_badges", 1.2, (x1, -0.78, 0.755), (1, 0), y=0.012, h=0.68)
    a51.wall_mark(v, "b_badges", 1.2, (-PX, y0, 0.755), (0, -1), y=0.012, h=0.68)
    a51.wall_mark(v, "b_right_back", 1.7, (-PX, y1, 0.755), (0, 1), y=0.012)
    # pylon on the other side
    a0, a1 = PX - 0.8, PX + 0.8
    f2 = a51.concave(1.6, 70.0, 14.0, 0.4)
    T2 = f2[-1][1]
    f2 = f2 + [(-0.06, 1.7)]
    m = len(f2)
    skirt(v, (a0, -0.8), (a1, 0.8), f2, ["concrete"] * (m - 2) + ["hazard"], top="concrete")
    skirt(c, (a0, -0.8), (a1, 0.8), f2, "concrete", seg=2, bottom="concrete", top="concrete")
    for x, z0 in ((PX, 1.7), (-PX, ZR + 0.2)):
        lattice(v, (x, 0, z0), (x, 0, BZ + 0.55), 0.86, 0.86, 4, round((BZ + 0.55 - z0) / 1.0), 0.05, "metal_grey", web=1.3)
        c.box(0.95, 0.95, BZ + 0.6 - z0, (x, 0, (BZ + 0.6 + z0) / 2))
    lattice(v, (-PX - 0.45, 0, BZ), (PX + 0.45, 0, BZ), 0.9, 0.9, 4, 15, 0.055, "metal_grey", up=(0, 0, 1), web=1.3)
    c.box(2 * PX + 0.9, 1.0, 1.0, (0, 0, BZ))
    for sg, name in ((-1, "b_area51"), (1, "b_thanks")):
        v.box(7.7, 0.08, 2.0, (0, sg * 0.56, BZ + 0.1), "metal_grey", c=0.02)
        a51.wall_mark(v, name, 7.52, (0, sg * 0.60, BZ + 0.1), (0, sg), y=0.006, nx=2)
        for x in (-2.8, 0.0, 2.8):              # lamps that lean over the board
            v.bar((x, sg * 0.5, BZ + 1.08), (x, sg * 1.25, BZ + 1.42), 0.05, 0.05, "metal_grey", caps=False)
            v.box(0.8, 0.22, 0.12, (x, sg * 1.3, BZ + 1.40), "metal_grey")
            v.face([(x - 0.36, sg * 1.21, BZ + 1.335), (x + 0.36, sg * 1.21, BZ + 1.335), (x + 0.36, sg * 1.39, BZ + 1.335), (x - 0.36, sg * 1.39, BZ + 1.335)], "lamp_warm", out=(0, 0, -1))
    c.box(7.7, 1.3, 2.0, (0, 0, BZ + 0.1))
    a51.bulbs(v, [(x, sg * 0.47, BZ - 0.52) for sg in (-1, 1) for x in linspace(-6.6, 6.6, 8)], [(0, sg, -0.6) for sg in (-1, 1) for _ in range(8)], 0.09, "lamp_warm")
    for x in (-PX, PX):
        v.box(1.0, 1.0, 0.06, (x, 0, BZ + 0.57), "metal_grey")
        a51.beacon(v, (x, 0, BZ + 0.6), 0.17)
    a51.wall_mark(v, "b_threat", 1.5, (PX, -0.80, 2.75), (0, -1), y=0.03)
    v.box(1.6, 0.05, 1.22, (PX, -0.79, 2.75), "metal_grey")
    a51.wall_mark(v, "b_photo", 1.5, (PX, 0.80, 2.75), (0, 1), y=0.03)
    v.box(1.6, 0.05, 0.94, (PX, 0.79, 2.75), "metal_grey")
    for sg in (-1, 1):                          # what the boards hang on
        for x in (-0.38, 0.38):
            for z in (2.42, 3.08):
                v.bar((PX + x, sg * 0.36, z), (PX + x, sg * 0.77, z), 0.07, 0.07, "metal_grey", caps=False)
    # boom: comes down at 1.5 m, which stops everything but cars
    by, bz = -2.05, 1.55
    foot = [(0.42, -0.05), (0.22, 0.10), (0.12, 0.34)]
    for x in (-6.72, 6.80):
        skirt(v, (x - 0.12, by - 0.12), (x + 0.12, by + 0.12), foot, ["concrete", "hazard"], seg=2)
        skirt(c, (x - 0.12, by - 0.12), (x + 0.12, by + 0.12), [foot[0], foot[2]], "concrete", seg=1, bottom="concrete", top="concrete")
        vc.box(0.2, 0.2, bz - 0.1, (x, by, (bz - 0.1) / 2 + 0.1), "metal_grey")
    for sg in (-1, 1):                          # fork
        v.box(0.05, 0.05, 0.34, (6.80, by + sg * 0.11, bz + 0.16), "metal_grey")
    b = s.joint("boom", (-6.72, by, bz), hide=(-PX, 0, 1.0))
    N, L = 14, 13.5
    for i in range(N):
        t0, t1 = i / N, (i + 1) / N
        b.bar((-6.72 + L * t0, by, bz + 0.09), (-6.72 + L * t1, by, bz + 0.09), lerp(0.17, 0.09, (t0 + t1) / 2), lerp(0.17, 0.09, (t0 + t1) / 2), "paint_red" if i % 2 == 0 else "edge_white", caps=False, uvrand=False)
    b.box(1.0, 0.4, 0.5, (-7.45, by, bz + 0.09), "iron_dark", c=0.03)
    b.cyl(0.16, 0.36, (-6.72, by - 0.18, bz + 0.05), 8, "metal_grey", axis=(0, 1, 0))
    for x in (-0.85, 0.85):
        b.box(0.02, 0.02, 0.22, (x * 0.8, by, bz - 0.06), "iron_dark")
    for sg in (-1, 1):
        a51.wall_mark(b, "b_stop", 1.7, (0, by, bz - 0.30), (0, sg), y=0.012)
    b.box(1.7, 0.018, 0.64, (0, by, bz - 0.30), "metal_grey")
    for x in (-3.4, 3.2):
        for sg in (-1, 1):
            b.box(0.14, 0.03, 0.14, (x, by + sg * 0.085, bz + 0.09), "beacon_red")
    s.lamp((-PX + 0.2, 0, ZR - 0.4), (0, 0, -1), "warm")
    s.lamp((0, -1.5, BZ + 1.2), (0, -1, -0.75), "flood")
    s.lamp((PX, 0, BZ + 1.0), (0, 0, -1), "red")
    print("RIDE gate open %.2f m wide between the feet, %.2f above; boom at %.2f, its sign hangs down to %.2f" % (2 * 6.9 - 0.8, BZ - 0.95, bz, bz - 0.62))
    return s


# ------------------------------------------------------------------------------------------------- things that fly

def fence_military():
    s = a51.Thing("fence_military", seed=791, reach=1.5, rise=0.4, rays=16, grime=0.4)
    v, c = s.v, s.c
    G, HL = "metal_white_rust", 4.0
    for x in (-3.9, -1.3, 1.3, 3.9):
        v.box(0.11, 0.11, 2.45, (x, 0, 1.225), G, faces="xXyYZ")
        v.box(0.42, 0.62, 0.05, (x, 0, 0.025), G, faces="xXyYZ")
        for sg in (-1, 1):
            v.bar((x, 0, 2.38), (x, sg * 0.42, 2.86), 0.05, 0.05, G, caps=False)
    for z in (0.42, 2.02):
        v.box(2 * HL, 0.05, 0.07, (0, -0.045, z), G)
    n = 38
    for i in range(n):                          # pales with a point
        x = (i - (n - 1) / 2) * 0.208
        q = [(x - 0.045, 0.10), (x + 0.045, 0.10), (x + 0.045, 2.24), (x, 2.36), (x - 0.045, 2.24)]
        for sg in (-1, 1):
            v.face([(a, 0.002 * sg, z) for a, z in q], G, out=(0, sg, 0), wear=0.3)
    for sg in (-1, 1):                          # wire: two strands on each side and a coil between them
        for t in (0.55, 1.0):
            y, z = sg * 0.42 * t, 2.38 + 0.48 * t
            flat(v, (-HL, y, z), (HL, y, z), 0.022, G, (0, sg, 0.4))
    m, R = 13, 0.30
    A = [rad(60 * i) for i in range(6)]
    for i in range(m):
        x, t = (i - (m - 1) / 2) * 0.62, (0.55 if i % 2 else -0.55)
        P = [Vector((x + R * math.sin(a) * t, R * math.cos(a), 2.78 + R * math.sin(a))) for a in A]
        for k in range(6):
            flat(v, P[k], P[(k + 1) % 6], 0.026, G, (1, 0, 0))
    for sg in (-1, 1):
        a51.wall_mark(v, "b_trespass", 1.05, (0.0, sg * 0.012, 1.42), (0, sg), y=0.02)
    c.box(2 * HL, 0.6, 2.9, (0, 0, 1.45))
    return s


def crate_area_a():
    """A wooden box with an opinion about its contents."""
    s = a51.Thing("crate_area_a", seed=796, reach=1.2, rise=0.3, rays=20, grime=0.5)
    v, c = s.v, s.c
    W, H = 0.66, 1.28
    v.box(2 * W - 0.06, 2 * W - 0.06, H - 0.16, (0, 0, H / 2 + 0.04), "planks_raw")
    for sx in (-1, 1):
        v.box(0.14, 2 * W, 0.12, (sx * (W - 0.14), 0, 0.06), "planks_dark")
    for z in (0.18, H - 0.06):
        for n in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            with v.facing((n[0] * W, n[1] * W, z), n):
                v.box(2 * W + 0.02, 0.05, 0.13, (0, -0.015, 0), "planks_dark")
    for sx in (-1, 1):
        for sy in (-1, 1):
            v.box(0.12, 0.12, H - 0.2, (sx * (W - 0.05), sy * (W - 0.05), H / 2 + 0.04), "planks_dark", faces="xXyY")
    for n in ((0, 1), (0, -1)):
        a51.wall_mark(v, "alien_1", 1.06, (0, n[1] * (W - 0.03), 0.74), n, y=0.008, h=0.26)
    for n in ((1, 0), (-1, 0)):
        a51.wall_mark(v, "way_up", 1.02, (n[0] * (W - 0.03), 0, 0.72), n, y=0.008, h=0.34)
    c.box(2 * W, 2 * W, H, (0, 0, H / 2))
    return s


def crate_area_b():
    """A long one. The lid does not quite shut, and what is inside is awake."""
    s = a51.Thing("crate_area_b", seed=797, reach=1.2, rise=0.3, rays=20, grime=0.5)
    v, c = s.v, s.c
    L, W, H = 1.25, 0.55, 0.82
    for sx in (-0.8, 0.0, 0.8):
        v.box(0.12, 2 * W, 0.1, (sx, 0, 0.05), "planks_dark")
    for n, w, d in (((0, 1), L, W), ((0, -1), L, W), ((1, 0), W, L), ((-1, 0), W, L)):
        with v.facing((n[0] * d, n[1] * d, 0), n):
            for z in (0.24, 0.50):              # two boards with a gap
                v.box(2 * w, 0.05, 0.24, (0, -0.025, z), "planks_raw")
            v.box(2 * w - 0.1, 0.02, 0.6, (0, -0.07, 0.38), "neon_green")
            for x in ((-w + 0.10, 0.0, w - 0.10) if w > 1 else (-w + 0.10, w - 0.10)):
                v.box(0.12, 0.05, 0.56, (x, 0.022, 0.38), "planks_dark")
    v.box(2 * L - 0.1, 2 * W - 0.1, 0.03, (0, 0, 0.63), "neon_green", faces="Z")
    with v.at(0, -W, 0.66, rx=11):              # lid, hinged at the back
        v.box(2 * L + 0.08, 2 * W + 0.06, 0.05, (0, W, 0.025), "planks_raw")
        for x in (-0.95, 0.0, 0.95):
            v.box(0.14, 2 * W + 0.06, 0.04, (x, W, 0.07), "planks_dark")
    a51.wall_mark(v, "probes", 0.84, (-0.56, W, 0.50), (0, 1), y=0.010, h=0.22)
    a51.wall_mark(v, "spare_parts", 0.84, (0.56, -W, 0.50), (0, -1), y=0.010, h=0.22)
    c.box(2 * L, 2 * W, H, (0, 0, H / 2))
    return s


def crate_area_c():
    """Cardboard on a pallet."""
    s = a51.Thing("crate_area_c", seed=798, reach=1.2, rise=0.3, rays=20, grime=0.4)
    v, c = s.v, s.c
    for y in (-0.52, 0.0, 0.52):
        v.box(1.3, 0.10, 0.10, (0, y, 0.05), "planks_dark")
    for i in range(6):
        v.box(0.18, 1.2, 0.03, ((i - 2.5) * 0.222, 0, 0.115), "planks_raw")
    rng = kit.random.Random(3)
    B = [(-0.32, 0.30, 0.0, 0.6, 0.56), (0.33, 0.29, 0.0, 0.6, 0.56), (-0.31, -0.30, 0.0, 0.6, 0.56), (0.32, -0.31, 0.0, 0.6, 0.56),
         (-0.30, 0.02, 0.48, 0.6, 0.62), (0.34, 0.05, 0.48, 0.58, 0.6), (0.0, 0.0, 0.96, 0.62, 0.56)]
    for i, (x, y, z, w, d) in enumerate(B):
        a = rng.uniform(-7, 7)
        with v.at(x, y, 0.13 + z, rz=a):
            v.box(w, d, 0.47, (0, 0, 0.237), "cardboard")
            v.box(0.09, d + 0.006, 0.474, (0, 0, 0.238), "canvas_tan", faces="yYZ")
        for n in ((0, 1), (0, -1)):
            if (y * n[1] > 0.2) or z > 0.4:
                r = rad(a)
                q = (-math.sin(r) * n[1], math.cos(r) * n[1])
                a51.wall_mark(v, "biscuits", 0.46, (x + q[0] * d / 2, y + q[1] * d / 2, 0.13 + z + 0.33), q, y=0.008)
    c.box(1.3, 1.2, 1.5, (0, 0, 0.75))
    return s


# ------------------------------------------------------------------------------------------------- generator

def generator():
    s = a51.Thing("generator", seed=799, reach=1.8, rise=0.4, rays=26, grime=0.5)
    v, c = s.v, s.c
    L, W, Z0, Z1 = 1.45, 0.72, 0.42, 1.72
    with v.part():                              # housing with sloping edges
        q = [(-W, Z0), (W, Z0), (W, Z1 - 0.16), (W - 0.16, Z1), (-W + 0.16, Z1), (-W, Z1 - 0.16)]
        for i in range(6):
            a, b = q[i], q[(i + 1) % 6]
            v.face([(a[0], -L, a[1]), (b[0], -L, b[1]), (b[0], L, b[1]), (a[0], L, a[1])], "metal_yellow_rust", out=(a[0] + b[0], 0, a[1] + b[1] - Z0 - Z1), wear=0.5)
        for sg in (-1, 1):
            v.face([(x, sg * L, z) for x, z in q], "metal_yellow_rust", out=(0, sg, 0), wear=0.4)
    v.box(2 * W + 0.12, 2 * L + 0.2, 0.12, (0, 0, Z0 - 0.04), "iron_dark")
    for sx in (-1, 1):                          # louvres, wheels, writing
        for y0 in (-1.05, 0.72):
            for i in range(6):
                v.box(0.03, 0.52, 0.045, (sx * (W + 0.006), y0 + 0.16, 0.72 + i * 0.09), "iron_dark")
        parts.tyre(v, 0.34, 0.20, (sx * (W + 0.02), -0.35, 0.33), (1, 0, 0), 12, rim="metal_grey")
        v.box(0.26, 0.86, 0.05, (sx * (W + 0.03), -0.35, 0.74), "iron_dark")
        a51.wall_mark(v, "gen_on", 1.36, (sx * W, 0.02, 1.36), (sx, 0), y=0.010)
    # panel at the front, all of it lit; exhaust, drawbar, cable
    v.box(1.06, 0.06, 0.72, (0, L + 0.01, 1.18), "iron_dark", c=0.02)
    a51.wall_mark(v, "l_buttons", 0.92, (0, L + 0.04, 1.36), (0, 1), y=0.006)
    a51.wall_mark(v, "l_press", 0.7, (0, L + 0.04, 1.02), (0, 1), y=0.006)
    v.tube([(0.4, -0.9, Z1), (0.4, -0.9, 2.18), (0.4, -1.05, 2.34)], 0.07, 7, "metal_rust", caps=True)
    v.cyl(0.13, 0.3, (0.4, -0.9, Z1 + 0.02), 8, "metal_rust")
    for sx in (-1, 1):
        v.bar((sx * 0.5, L, 0.36), (0, L + 0.95, 0.36), 0.08, 0.08, "iron_dark", caps=False)
    v.box(0.12, 0.22, 0.10, (0, L + 1.0, 0.38), "iron_dark")
    v.rod((0, L + 0.82, 0.0), (0, L + 0.82, 0.42), 0.035, 5, "metal_grey", caps=False)
    v.cyl(0.10, 0.05, (0, L + 0.82, 0.0), 7, "metal_grey")
    v.tube([(-0.3, -L, 0.6), (-0.42, -L - 0.34, 0.22), (-0.9, -L - 0.5, 0.03), (-1.5, -L - 0.1, 0.03), (-1.9, -L + 0.9, 0.03)], 0.035, 5, "rubber")
    v.tube([(0.3, -L, 0.6), (0.36, -L - 0.3, 0.2), (0.7, -L - 0.62, 0.03), (1.4, -L - 0.5, 0.03)], 0.035, 5, "rubber")
    with v.at(-0.45, 0.6, Z1):                  # work lamp on a stick
        v.rod((0, 0, 0), (0, 0, 0.72), 0.03, 5, "metal_grey", caps=False)
        lamp_box(v, (0, 0.1, 0.82), (0.0, 1.0, -0.55), 0.42, 0.28, 0.2, "lamp_warm")
    s.lamp((-0.45, 1.0, Z1 + 0.75), (0, 0.6, -1), "warm")
    P = [(-W - 0.25, -L - 0.1, -0.05), (W + 0.25, -L - 0.1, -0.05), (W + 0.25, L + 0.15, -0.05), (-W - 0.25, L + 0.15, -0.05)]
    T = [(-W, -L, 1.0), (W, -L, 1.0), (W, L, 1.0), (-W, L, 1.0)]
    U = [(-W + 0.1, -L, Z1), (W - 0.1, -L, Z1), (W - 0.1, L, Z1), (-W + 0.1, L, Z1)]
    with c.part():
        for A, B in ((P, T), (T, U)):
            for i in range(4):
                j = (i + 1) % 4
                c.face([A[i], A[j], B[j], B[i]], out=(A[i][0] + A[j][0], A[i][1] + A[j][1], 0))
        c.face(P, out=(0, 0, -1))
        c.face(U, out=(0, 0, 1))
    return s


def BUILD(i):
    if i.startswith("container_"):
        return container(i[-1])
    return globals()[i]()
