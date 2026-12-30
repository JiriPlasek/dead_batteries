"""Nowhere & Back Railroad: boxcar, tank car, flat car and a 12 m piece of track. Everything lies along Y.

The rail head is RT above the ground in the track piece and all cars stand at that height, so both can be put on the same spot."""
import math

import kit
import parts
from kit import Vector, clamp, cuts, lerp, linspace, rad

IDS = ["boxcar", "tank_car", "flat_car", "rail_track"]
RT = 0.205                 # top of the rail
GX = 0.7525                # middle of the rail head
TRACK = [("rail_track", (0, y, 0, 0)) for y in (-12, 0, 12)]
SHOTS = {
    "boxcar": dict(views=[(58, 9, 18.5, (0, 0, 2.0), 34), (-132, 22, 18, (0, 0, 2.1), 34)], cars=[(0.3, 0.1, 1.29, 90, 0, 0), (5.2, -5.0, 0, -14)], **{"with": TRACK}),
    "tank_car": dict(views=[(62, 7, 18, (0, 0, 2.1), 34), (-128, 20, 17.5, (0, 0, 2.0), 34)], cars=[(4.9, 4.4, 0, 8)], **{"with": TRACK}),
    "flat_car": dict(views=[(52, 14, 17.5, (0, 0, 1.4), 34), (-150, 11, 15.5, (0, -1.0, 1.5), 34)], cars=[(0.1, 2.6, 1.26, 4)], **{"with": TRACK}),
    "rail_track": dict(views=[(24, 16, 12.5, (0, 0.6, 0.1), 34), (75, 5, 9.0, (0, 0, 0.3), 34)], cars=[(0.2, 2.4, 0.2, 62)]),
}


# ------------------------------------------------------------------------------------------------- running gear

WHEEL = [(0.004, -0.045), (0.085, -0.045), (0.31, -0.015), (0.345, -0.06), (0.415, -0.06), (0.42, 0.04), (0.449, 0.045), (0.449, 0.07), (0.004, 0.05)]


def truck(v, c, y0, seed=1, turn=0.0):
    """Two axles; the car body rests on it at z = RT + 0.78."""
    zc = RT + 0.42
    c.box(2.3, 2.7, 0.72, (0, y0, RT + 0.02), base=True)
    with v.at(0, y0, 0, rz=turn):
        for y in (-0.86, 0.86):
            v.cyl(0.07, 1.96, (-0.98, y, zc), 8, "metal_dark_rust", axis=(1, 0, 0))
            for sg in (-1, 1):
                with v.at(sg * (GX + 0.005), y, zc, rx=0, ry=-sg * 90, rz=0):
                    v.lathe(WHEEL, 12, "metal_rust", wear=[0.2, 0.2, 0.2, 0.5, 0.9, 0.9, 0.9, 0.5, 0], mats=["metal_rust"] * 4 + ["steel"] * 2 + ["metal_rust"] * 2)
        for sg in (-1, 1):
            x = sg * 0.98
            with v.facing((x, 0, zc), (sg, 0)):
                with v.at(rx=90):
                    top = [(-1.16, 0.12), (-0.98, 0.17), (-0.62, 0.17), (-0.36, 0.34), (0.36, 0.34), (0.62, 0.17), (0.98, 0.17), (1.16, 0.12)]
                    bot = [(1.16, -0.13), (0.68, -0.15), (0.42, -0.3), (-0.42, -0.3), (-0.68, -0.15), (-1.16, -0.13)]
                    v.plate(list(reversed(top + bot)), 0.09, "metal_rust", holes=[[(-0.3, -0.18), (0.3, -0.18), (0.3, 0.2), (-0.3, 0.2)], [(0.42, -0.08), (0.64, 0.02), (0.44, 0.17)], [(-0.44, 0.17), (-0.64, 0.02), (-0.42, -0.08)]], z=-0.11)
                for y in (-0.86, 0.86):
                    v.box(0.27, 0.2, 0.27, (y, 0.07, 0.0), "metal_dark_rust", c=0.03)
                    v.box(0.2, 0.02, 0.18, (y, 0.18, 0.01), "metal_rust")
                for q in (-0.15, 0.1):
                    with v.at(q, 0, 0):
                        v.lathe([(0.06, -0.17), (0.072, -0.11), (0.06, -0.05), (0.072, 0.01), (0.06, 0.07)], 6, "metal_dark_rust", wear=0.4)
        v.box(2.14, 0.34, 0.24, (0, 0, zc + 0.17), "metal_rust", c=0.02, step=1.1)
        v.cyl(0.24, 0.1, (0, 0, zc + 0.28), 12, "metal_dark_rust")
        for y in (-0.42, 0.42):             # brake beams
            v.bar((-0.72, y, zc - 0.12), (0.72, y, zc - 0.12), 0.06, 0.1, "metal_dark_rust")
    for sg in (-1, 1):
        v.stain((sg * 0.98, y0, zc - 0.1), (0.3, 1.2, 0.4), 0.3)


def coupler(v, c, y, sg):
    """Knuckle coupler at the end of the car, looking along sg * y."""
    z = RT + 0.86
    c.box(0.34, 0.62, 0.36, (0, y + sg * 0.27, z))
    with v.at(0, y, z, rz=0 if sg > 0 else 180):
        v.box(0.56, 0.12, 0.36, (0, 0.02, 0), "metal_rust", c=0.02)
        v.box(0.16, 0.4, 0.18, (0, 0.24, 0), "metal_dark_rust", c=0.02)
        o = [(-0.14, 0.36), (0.13, 0.36), (0.17, 0.46), (0.17, 0.62), (0.08, 0.62), (0.06, 0.5), (-0.03, 0.47), (-0.06, 0.52), (0.02, 0.58), (-0.03, 0.66), (-0.14, 0.58)]
        v.plate(o, 0.28, "metal_dark_rust", z=-0.14, wear=0.9)
        v.tube([(-0.05, 0.42, 0.14), (-0.05, 0.42, 0.3), (-0.3, 0.2, 0.3), (-1.15, 0.12, 0.28), (-1.25, 0.12, 0.02)], 0.014, 5, "metal_rust")
        v.tube([(0.36, 0.05, -0.02), (0.38, 0.22, -0.04), (0.36, 0.34, -0.24), (0.33, 0.36, -0.42)], 0.028, 6, "rubber")
        v.box(0.07, 0.07, 0.1, (0.33, 0.36, -0.46), "metal_dark_rust")


def underframe(v, c, L, z1, W):
    """Beams under the floor; z1 = underside of the floor, L = half length."""
    v.ibeam((0, -L, z1 - 0.18), (0, L, z1 - 0.18), 0.3, 0.34, 0.03, 0.03, "metal_rust", step=2.6)
    for y in (-2.6, -0.9, 0.9, 2.6):
        v.bar((-W, y, z1 - 0.1), (W, y, z1 - 0.1), 0.12, 0.2, "metal_dark_rust", step=1.6)
    with v.at(0.78, -0.35, z1 - 0.42, rx=90):
        v.lathe([(0.004, -0.5), (0.19, -0.46), (0.21, -0.4), (0.21, 0.4), (0.19, 0.46), (0.004, 0.5)], 12, "metal_dark_rust")
    with v.at(-0.72, 0.2, z1 - 0.36, rx=90):
        v.lathe([(0.004, -0.3), (0.15, -0.28), (0.15, 0.25), (0.05, 0.28), (0.03, 0.75), (0.004, 0.76)], 10, "metal_rust")
    for x, y in ((0.78, -0.65), (0.78, -0.05), (-0.72, 0.02), (-0.72, 0.38)):
        v.box(0.05, 0.03, 0.24, (x, y, z1 - 0.11), "metal_dark_rust")
    v.tube([(0.5, -L + 0.1, z1 - 0.3), (0.52, -1.0, z1 - 0.32), (0.5, 1.2, z1 - 0.38), (0.5, L - 0.1, z1 - 0.3)], 0.025, 5, "metal_dark_rust")
    c.box(0.9, 2 * L - 5.6, 0.62, (0, 0, z1 - 0.6), base=True)


def brake_wheel(v, x, y, z0, z1, sg):
    v.rod((x, y, z0), (x, y, z1), 0.018, 6, "metal_dark_rust")
    with v.at(x, y, z1):
        v.torus(0.2, 0.017, (0, 0, 0), 16, 5, "metal_rust")
        for a in (0, 60, 120):
            v.rod((0.2 * math.cos(rad(a)), 0.2 * math.sin(rad(a)), 0), (-0.2 * math.cos(rad(a)), -0.2 * math.sin(rad(a)), 0), 0.011, 4, "metal_dark_rust", caps=False)


def grab(v, p, n, w=0.42, off=0.07, vert=False):
    """Hand hold on a wall that looks to n."""
    p, n = Vector(p), Vector((*n, 0))
    d = Vector((0, 0, 1)) if vert else Vector((0, 0, 1)).cross(n)
    a, b = p - d * w / 2, p + d * w / 2
    v.tube([a, a + n * off, b + n * off, b], 0.014, 4, "metal_dark_rust", smooth=False)


# ------------------------------------------------------------------------------------------------- boxcar

BL, BW, FL, ZE, SAG = 6.1, 1.52, 1.28, 4.02, 0.3       # half length, half width, floor, eave, rise of the roof
DO = 1.86                                               # half width of the door opening


def boxcar():
    s = kit.Structure("boxcar", seed=181, reach=2.4, rise=0.5)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    for y in (-4.35, 4.35):
        truck(v, c, y)
    underframe(v, c, BL, FL - 0.09, BW - 0.05)
    for sg in (-1, 1):
        coupler(v, c, sg * BL, sg)
    T = 0.09
    hz = 3.9
    # sides: riveted plates outside, boards inside; sg = side
    for sg in (-1, 1):
        a, b = ((BW, -BL), (BW, BL)) if sg > 0 else ((-BW, BL), (-BW, -BL))
        vc.wall(a, b, FL - 0.02, ZE, T, "metal_red", "planks_dark", holes=[(-DO, DO, FL, hz)], step=0.8, jamb="metal_rust")
        with v.facing((sg * BW, 0, 0), (sg, 0)):          # local x = -sg * y
            for q in [-BL + 0.05] + list(linspace(-5.1, -2.9, 3)) + [-DO - 0.05, DO + 0.05] + list(linspace(2.9, 5.1, 3)) + [BL - 0.05]:
                w = 0.1 if abs(q) > 6 or abs(abs(q) - DO) < 0.1 else 0.06
                v.box(w, 0.012, ZE - FL + 0.02, (q, 0.005, (ZE + FL) / 2), "metal_red" if rng.random() < 0.7 else "metal_rust", faces="xXY", step=0.9, uvrand=True)
                for z in linspace(FL + 0.14, ZE - 0.14, 5) if w < 0.08 else ():
                    if rng.random() < 0.9:
                        v.rivet((q, 0.011, z), (0, 1, 0), 0.022, 0.012, "metal_rust")
            for z, h in ((FL - 0.1, 0.2), (ZE - 0.03, 0.12)):         # sills
                v.box(2 * BL + 0.04, 0.05, h, (0, 0.012, z), "metal_rust", step=1.6, uvrand=True)
            # rusted through: boards nailed across
            v.box(0.92, 0.02, 0.62, (-4.75 if sg > 0 else 4.4, 0.02, 1.68), "corrugated_rust", c=0.004, uvrand=True)
            # door rails and the door, pushed all the way open to local +x
            v.box(7.7, 0.09, 0.07, (1.95, 0.09, hz + 0.06), "metal_dark_rust", step=2.6)
            v.box(7.7, 0.05, 0.04, (1.95, 0.07, FL - 0.04), "metal_dark_rust", step=2.6)
            lop = 0.0 if sg > 0 else -2.6
            for g in (v,):
                with g.at(DO + 0.08, 0.075, FL - 0.0, ry=lop):
                    dw, dh = 3.78, hz - FL + 0.02
                    g.box(dw, 0.035, dh, (dw / 2, 0.0, dh / 2), "metal_red", c=0.0, step=0.62, uvrand=True)
                    for q in (0.04, dw - 0.04):
                        g.box(0.09, 0.05, dh, (q, 0.025, dh / 2), "metal_rust", step=1.0)
                    for z in linspace(0.06, dh - 0.06, 6):
                        g.box(dw, 0.04, 0.075, (dw / 2, 0.028, z), "metal_red" if 0.1 < z < dh - 0.1 else "metal_rust", step=1.3, uvrand=True)
                    for q in (0.6, dw - 0.6):
                        if lop and q > 2:
                            continue
                        g.cyl(0.07, 0.03, (q, 0.0, dh + 0.09), 10, "metal_dark_rust", axis=(0, 1, 0))
                        g.box(0.09, 0.015, 0.24, (q, 0.035, dh - 0.02), "metal_dark_rust")
                    g.box(0.05, 0.05, 0.4, (0.12, 0.07, 1.05), "metal_dark_rust", c=0.01)
                    if sg > 0:
                        g.sign("graffiti", 2.75, 1.83, 0.052, 0.5, x=dw / 2 + 0.05, nx=3)
            with c.facing((sg * BW, 0, 0), (sg, 0)):
                c.box(3.86, 0.13, hz - FL + 0.1, (DO + 0.05 + 1.93, 0.065, (hz + FL) / 2))
            v.sign("rail_name", 3.75, 1.1, 0.0135, 2.62, x=-(DO + 0.16 + 1.98), nx=3)
            v.sign("rail_data", 1.35, 1.107, 0.0135, 1.42, x=-(DO + 0.95), nx=2)
            for k, z in enumerate(linspace(FL + 0.12, ZE - 0.45, 6)):       # ladder of hand holds at the corner
                if (sg, k) != (1, 3):
                    grab(v, (-BL + 0.33, 0.0, z), (0, 1), 0.44)
            v.tube([(-BL + 0.12, 0.0, FL - 0.18), (-BL + 0.12, 0.03, FL - 0.52), (-BL + 0.52, 0.03, FL - 0.52), (-BL + 0.52, 0.0, FL - 0.18)], 0.018, 5, "metal_dark_rust", smooth=False)
            for k in range(6):
                v.stain((rng.uniform(-5.8, 5.8), 0, rng.uniform(1.3, 2.0)), (0.7, 0.3, 0.6), rng.uniform(0.15, 0.4))
    # ends with pressed ribs
    for sg in (-1, 1):
        a, b = ((BW, BL), (-BW, BL)) if sg > 0 else ((-BW, -BL), (BW, -BL))
        vc.wall(a, b, FL - 0.02, ZE, T, "metal_red", "planks_dark", step=0.7)
        with v.facing((0, sg * BL, 0), (0, sg)):
            for q, z in enumerate(linspace(FL + 0.26, ZE - 0.22, 8)):
                pr = [(-0.105, 0.0), (0.105, 0.0), (0.055, 0.055), (-0.055, 0.055)]
                v.bar((-BW + 0.12, 0.0, z), (BW - 0.12, 0.0, z), 0.1, 0.1, "metal_red", up=(0, 1, 0), prof=pr, step=1.0, uvrand=False, wear=0.5)
            v.box(2 * BW + 0.06, 0.06, 0.2, (0, 0.01, FL - 0.1), "metal_rust", c=0.01, step=1.2)
            for k, z in enumerate(linspace(FL + 0.12, ZE - 0.45, 6)):
                grab(v, (BW - 0.33, 0.0, z), (0, 1), 0.44, 0.14)
            # arch of the end under the roof
            xs = linspace(-BW, BW, 9)
            v.face([(x, 0.0, ZE + roof(x) - 0.03) for x in reversed(xs)] + [(-BW, 0.0, ZE - 0.02), (BW, 0.0, ZE - 0.02)], "metal_red", out=(0, 1, 0))
            v.face([(x, -T, ZE + roof(x) - 0.03) for x in reversed(xs)] + [(-BW, -T, ZE - 0.02), (BW, -T, ZE - 0.02)], "planks_dark", out=(0, -1, 0))
    # floor and roof
    vc.box(2 * (BW - T), 2 * (BL - T), 0.09, (0, 0, FL - 0.045), "planks_dark", grain=(1, 0, 0), step=0.7, mats={"z": "metal_dark_rust"} if False else None)
    for sg in (-1, 1):                         # sill plate in the doorway
        vc.box(T + 0.02, 2 * DO, 0.09, (sg * (BW - T / 2), 0, FL - 0.045), "metal_plate", step=0.9)
    xs = linspace(-BW - 0.07, BW + 0.07, 13)
    ys = linspace(-BL - 0.05, BL + 0.05, 13)
    hole = lambda i, j: (i, j) in ((9, 8), (10, 8), (9, 9))
    for g in (v, c):
        with g.part():
            up = lambda x, y, d=0.0: Vector((x, y, ZE + roof(x) - d))
            for j in range(12):
                g._b = rng.random() if g is v else 0
                for i in range(12):
                    if hole(i, j):
                        continue
                    m = "metal_rust" if (j in (3, 8) or (j == 10 and i > 6)) else "metal_red"
                    q = [(xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])]
                    g.face([up(*p) for p in q], m, smooth=True, out=(0, 0, 1), wear=0.12)
                    g.face([up(*p, 0.05) for p in q], "planks_dark", smooth=True, out=(0, 0, -1), dirt=0.8)
                    for (di, dj), (a, b) in (((0, -1), (0, 1)), ((1, 0), (1, 2)), ((0, 1), (2, 3)), ((-1, 0), (3, 0))):
                        ni, nj = i + di, j + dj
                        if 0 <= ni < 12 and 0 <= nj < 12 and not hole(ni, nj):
                            continue
                        g.face([up(*q[a]), up(*q[a], 0.05), up(*q[b], 0.05), up(*q[b])], "metal_rust", wear=0.8)
    for j in range(1, 12):                       # low seams between the sheets
        if j == 9:
            continue
        with v.part(uvrand=True):
            P = [Vector((x, ys[j], ZE + roof(x) + 0.001)) for x in xs]
            v.sweep([(0.035, 0.0), (0.014, 0.018), (-0.014, 0.018), (-0.035, 0.0)], P, "metal_rust", wear=0.7, open_prof=True, caps=False)
    for a, b, x, m in ((-BL, -2.1, -0.22, "planks_dark"), (-BL, -3.4, 0.0, "planks_dark"), (-BL + 0.1, -1.2, 0.22, "planks_white"), (-0.9, 3.2, -0.22, "planks_dark"), (1.1, 3.1, 0.0, "planks_dark"), (3.4, BL, 0.0, "planks_dark"), (4.3, BL, 0.22, "planks_dark")):
        v.board((x, a, ZE + SAG + 0.012), (x, b, ZE + SAG + 0.012), 0.2, 0.026, m, jag=(0.0 if a < -5 else 0.12, 0.0 if b == BL else 0.15), seg=2)
    brake_wheel(v, -0.85, BL + 0.17, FL, ZE + 0.62, 1)
    v.box(0.3, 0.2, 0.06, (-0.85, BL + 0.12, ZE - 0.2), "metal_dark_rust")
    # somebody lives here
    with v.at(0.2, -4.9, FL):
        v.box(0.85, 1.75, 0.16, (-0.75, 0.1, 0.0), "fabric", base=True, c=0.05, step=0.35)
        v.box(0.5, 0.32, 0.12, (-0.75, -0.6, 0.15), "plaster_white", c=0.05, rz=0) if False else v.box(0.5, 0.32, 0.12, (-0.75, -0.6, 0.21), "fabric", c=0.05)
        with v.at(0.35, -0.2, 0, rz=14):
            crate(v, 0.6, 0.5, 0.45)
            lantern(v, 0.1, 0.05, 0.45)
            parts.can(v, -0.16, -0.08, 0.45)
            parts.can(v, -0.1, 0.12, 0.45, tip=True)
    with v.at(0.7, -3.3, FL, rz=-20):
        crate(v, 0.75, 0.6, 0.55)
    with v.at(-0.6, 4.9, FL, rz=8):
        crate(v, 0.9, 0.8, 0.7)
    with v.at(0.45, 5.0, FL, rz=-12):
        crate(v, 0.7, 0.9, 0.6)
    c.box(1.7, 0.9, 0.6, (0.0, 4.95, FL), base=True)
    c.box(1.9, 1.7, 0.4, (0.0, -5.1, FL), base=True)
    return s


def roof(x):
    """Height of the roof over the eave."""
    r = (BW * BW + SAG * SAG) / (2 * SAG)
    return math.sqrt(max(0.0, r * r - x * x)) - (r - SAG)


def crate(v, a, b, h, mat="planks_dark"):
    n = max(2, int(h / 0.16))
    for k in range(n):
        z = h * (k + 0.5) / n
        for sg in (-1, 1):
            v.box(a, 0.018, h / n - 0.014, (0, sg * b / 2, z), mat, uvrand=True, grain=(1, 0, 0))
            v.box(0.018, b, h / n - 0.014, (sg * a / 2, 0, z), mat, uvrand=True, grain=(0, 1, 0))
    v.box(a, b, 0.02, (0, 0, h - 0.012), mat, uvrand=True, grain=(1, 0, 0))
    for x in (-1, 1):
        for y in (-1, 1):
            v.box(0.05, 0.05, h, (x * (a / 2 - 0.01), y * (b / 2 - 0.01), h / 2), mat, uvrand=True)


def lantern(v, x, y, z):
    with v.at(x, y, z):
        v.lathe([(0.075, 0.0), (0.08, 0.05), (0.05, 0.07)], 9, "metal_red")
        v.lathe([(0.05, 0.075), (0.062, 0.13), (0.045, 0.19)], 9, "lamp_warm")
        v.lathe([(0.05, 0.19), (0.05, 0.23), (0.004, 0.27)], 9, "metal_dark_rust")
        v.tube([(-0.07, 0, 0.05), (-0.08, 0, 0.2), (0, 0, 0.34), (0.08, 0, 0.2), (0.07, 0, 0.05)], 0.006, 4, "metal_dark_rust")


# ------------------------------------------------------------------------------------------------- tank car

def tank_car():
    s = kit.Structure("tank_car", seed=191, reach=2.2, rise=0.5)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    L, R, ZC, fl = 5.45, 1.28, 2.62, 1.24
    for y in (-3.85, 3.85):
        truck(v, c, y)
    for sg in (-1, 1):
        coupler(v, c, sg * L, sg)
    v.ibeam((0, -L, fl - 0.2), (0, L, fl - 0.2), 0.34, 0.36, 0.03, 0.03, "metal_rust", step=2.6)
    c.box(0.9, 5.0, 0.7, (0, 0, fl - 0.66), base=True)
    # the tank: rings of sheet with a kink here and there
    n = 32
    def ends(q):
        return R * math.cos(q) ** 0.72
    prof = [(0.004, -0.72)] + [(R * (1 - (1 - t) ** 2.4) if t < 1 else R, -0.72 + 0.72 * t ** 2.0) for t in (0.22, 0.45, 0.68, 0.86, 1.0)]
    zs = linspace(0.0, 2 * (L - 0.98), 11)
    line = [(r, z) for r, z in prof] + [(R, z) for z in zs[1:]] + [(r, zs[-1] - z) for r, z in reversed(prof[:-1])]
    with v.at(0, -(L - 0.98), ZC, rx=-90):
        v.lathe(line, n, "metal_white_rust", wear=0.05)
    with c.at(0, -(L - 0.98), ZC, rx=-90):
        c.lathe([line[0], line[2], line[4], line[5], (R, zs[5]), line[-6], line[-5], line[-3], line[-1]], n, caps=True)
    for y in (-3.3, -1.62, 1.62, 3.3):          # straps
        with v.at(0, y, ZC, rx=-90):
            v.lathe([(R + 0.002, -0.05), (R + 0.014, -0.045), (R + 0.014, 0.045), (R + 0.002, 0.05)], n, "metal_rust", wear=0.6)
    for y in (-3.85, 3.85):                       # cradles
        o = [(-1.12, -1.38), (1.12, -1.38)] + [(1.3 * math.sin(rad(a)), -1.3 * math.cos(rad(a))) for a in (62, 45, 25, 0, -25, -45, -62)]
        with vc.at(0, y + 0.13, ZC, rx=90):
            vc.plate([(x, z) for x, z in o], 0.26, "metal_rust")
        v.box(2.5, 0.34, 0.28, (0, y, fl - 0.12), "metal_rust", c=0.02, step=1.2)
    # dome
    with vc.at(0, 0, ZC + R - 0.12):
        vc.lathe([(0.62, 0.0), (0.56, 0.1), (0.56, 0.62), (0.48, 0.74), (0.004, 0.8)], 18, "metal_white_rust", caps=True)
        v.lathe([(0.6, 0.06), (0.6, 0.1), (0.57, 0.12)], 18, "metal_rust")
        for a in range(0, 360, 45):
            v.bolt((0.42 * math.cos(rad(a)), 0.42 * math.sin(rad(a)), 0.75), (0, 0, 1), 0.03, 0.03, "metal_dark_rust")
        v.lathe([(0.3, 0.77), (0.3, 0.82), (0.004, 0.85)], 14, "metal_rust")
        for x, h in ((0.2, 0.2), (-0.22, 0.28)):
            v.lathe([(0.05, 0.8), (0.05, 0.8 + h), (0.075, 0.82 + h), (0.004, 0.86 + h)], 8, "metal_dark_rust")
    # walkways, rail round the tank, ladder
    for sg in (-1, 1):
        for q, x in enumerate((1.2, 1.38)):
            for a, b in ((-L + 0.25, -0.1), (-0.08, L - 0.25)):
                if (sg, q, a) == (1, 1, -0.08):
                    v.board((sg * x, a, fl + 0.03), (sg * (x + 0.1), b - 1.6, fl - 0.14), 0.17, 0.035, "planks_dark", jag=(0, 0.2), seg=2)
                    continue
                v.board((sg * x, a, fl + 0.03), (sg * x, b, fl + 0.03), 0.17, 0.035, "planks_dark", seg=2)
        for y in (-4.6, -2.7, -0.9, 0.9, 2.7, 4.6):
            v.bar((sg * 0.15, y, fl - 0.05), (sg * 1.45, y, fl - 0.02), 0.07, 0.09, "metal_dark_rust")
        a = rad(12)
        rx, rz = (R + 0.12) * math.cos(a), ZC + (R + 0.12) * math.sin(a)
        path = [(sg * rx, -L + 0.75, rz), (sg * rx, L - 0.75, rz)]
        for a_, b_ in (((-L + 0.75), 1.7), (1.7, L - 0.75)) if sg > 0 else (((-L + 0.75), -0.45), (0.45, L - 0.75)):
            v.tube([(sg * rx, a_, rz), (sg * rx, (a_ + b_) / 2, rz - 0.015), (sg * rx, b_, rz)], 0.018, 5, "metal_rust")
        for y in (-4.4, -2.5, 2.5, 4.4):
            v.rod((sg * R * 0.97 * math.cos(a), y, ZC + R * 0.97 * math.sin(a)), (sg * rx, y, rz), 0.014, 4, "metal_dark_rust")
        c.box(0.42, 2 * L - 0.5, 0.1, (sg * 1.28, 0, fl))
    # platform at the dome on the ladder side
    parts.ladder(v, (-1.42, 0, fl + 0.05), (-1.36, 0, ZC + 0.95), 0.44, (-1, 0, 0), 0.3)
    parts.ladder(v, (-1.36, 0, ZC + 0.95), (-0.72, 0, ZC + R + 0.42), 0.44, (-0.7, 0, 0.7), 0.3)
    for sg in (-1, 1):                       # end sills with steps and rails
        v.box(2.86, 0.2, 0.24, (0, sg * (L - 0.05), fl - 0.13), "metal_rust", c=0.015, step=1.2)
        for x in (-1, 1):
            v.tube([(x * 1.36, sg * (L - 0.1), fl - 0.2), (x * 1.38, sg * (L - 0.1), fl - 0.62), (x * 1.38, sg * (L - 0.5), fl - 0.62), (x * 1.36, sg * (L - 0.5), fl - 0.2)], 0.018, 5, "metal_dark_rust", smooth=False)
        y = sg * (L - 0.08)
        v.tube([(-1.36, y, fl), (-1.36, y, fl + 0.95), (-1.1, y, fl + 1.02), (0.0, y, fl + (0.98 if sg > 0 else 0.84)), (1.1, y, fl + 1.02), (1.36, y, fl + 0.95), (1.36, y, fl)], 0.02, 6, "metal_rust", smooth=False)
        for q in range(3):
            v.board((-1.42, sg * (L - 0.22 - 0.2 * q), fl + 0.03), (1.42, sg * (L - 0.22 - 0.2 * q), fl + 0.03), 0.18, 0.035, "planks_dark")
        c.box(2.86, 0.7, 0.3, (0, sg * (L - 0.35), fl - 0.1))
    brake_wheel(v, 0.85, L + 0.06, fl - 0.1, fl + 1.35, 1)
    # letters
    def on_tank(name, sg, y0, y1, a0, a1, ny=7, na=5):
        with v.part():
            for i in range(ny):
                for j in range(na):
                    f = []
                    uv = []
                    for u, w in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        y = lerp(y0, y1, u / ny)
                        a = rad(lerp(a0, a1, w / na))
                        f.append((sg * (R + 0.017) * math.cos(a), y, ZC + (R + 0.017) * math.sin(a)))
                        uv.append((u / ny if sg > 0 else 1 - u / ny, w / na))
                    v.face(f, "sign_" + name, uv, smooth=True, out=(sg, 0, 0))
    on_tank("not_milk", 1, -2.75, 2.75, -20, 42)
    on_tank("not_milk", -1, 0.8, 4.3, 14, 54, 5, 4)
    on_tank("hump", -1, -3.1, -1.05, -6, 26, 4, 3)
    # shot at, leaked
    for sg, y, a, r in ((1, -3.4, 10, 0.5), (1, 3.7, 2, 0.6), (-1, -4.0, 5, 0.6), (1, 0.4, -30, 0.7), (-1, 1.8, -12, 0.6)):
        p = Vector((sg * R * math.cos(rad(a)), y, ZC + R * math.sin(rad(a))))
        v.stain((p.x, p.y, p.z - 0.4), (0.4, 0.22, 0.8), r)
        q = Vector((p.x, 0, p.z - ZC)).normalized()
        with v.part(b=0.5):
            o = kit.blob(0, 0, 0.045, 0.05, int(y * 10) + 70, 7, 0.3)
            t = Vector((0, 1, 0))
            u = q.cross(t)
            v.face([p + q * 0.004 + t * a_ + u * b_ for a_, b_ in o], "iron_dark", out=q)
    v.stain((0, 0, ZC + R + 0.2), (0.8, 0.8, 0.5), 0.4)
    for y in linspace(-4.5, 4.5, 7):
        v.stain((0, y, ZC - R), (1.0, 0.9, 0.5), 0.3)
    return s


# ------------------------------------------------------------------------------------------------- flat car

def flat_car():
    s = kit.Structure("flat_car", seed=195, reach=2.0, rise=0.45)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    L, W, fl = 6.1, 1.5, 1.24
    for y in (-4.35, 4.35):
        truck(v, c, y)
    underframe(v, c, L, fl - 0.08, W - 0.05)
    for sg in (-1, 1):
        coupler(v, c, sg * L, sg)
    c.box(2 * W, 2 * L, 0.34, (0, 0, fl - 0.17))
    # deck: boards across, two gone, some new
    y = -L
    k = 0
    while y < L - 0.05:
        w = min(rng.choice((0.2, 0.22, 0.24)), L - y)
        k += 1
        if k not in (17, 18, 44):
            v.board((-W - rng.uniform(-0.02, 0.03), y + w / 2, fl - 0.025), (W + rng.uniform(-0.02, 0.03), y + w / 2, fl - 0.025), w - 0.01, 0.05, "planks_raw" if rng.random() < 0.07 else ("planks_white" if rng.random() < 0.08 else "planks_dark"),
                    seg=2, jag=(0.05 if rng.random() < 0.15 else 0, 0.08 if rng.random() < 0.15 else 0))
        else:
            v.board((-W, y + w / 2, fl - 0.025), (-0.5 if k == 17 else 0.3, y + w / 2, fl - 0.03), w - 0.01, 0.05, "planks_dark", jag=(0, 0.25))
        y += w
    for sg in (-1, 1):                       # side sills, stake pockets, a few stakes
        v.channel((sg * W, -L, fl - 0.2), (sg * W, L, fl - 0.2), 0.09, 0.3, 0.02, "metal_rust", flip=sg > 0, step=1.6)
        for q, y in enumerate(linspace(-5.5, 5.5, 10)):
            v.box(0.09, 0.15, 0.19, (sg * (W + 0.045), y, fl - 0.19), "metal_dark_rust", c=0.012)
            if (sg, q) in ((1, 0), (1, 2), (-1, 0), (-1, 1), (-1, 2), (1, 8), (-1, 6)):
                h = {(1, 8): 0.35, (-1, 6): 0.55}.get((sg, q), 1.15)
                vc.box(0.07, 0.11, h + 0.3, (sg * (W + 0.05), y, fl - 0.3), "planks_dark", base=True, uvrand=True, grain=(0, 0, 1))
        with v.facing((sg * (W + 0.002), 0, 0), (sg, 0)):
            v.sign("rail_name", 0.98, 0.287, 0.004, fl - 0.345, x=0.62 * -1, nx=1)
        for y in (-L + 0.35, L - 0.35):
            v.tube([(sg * W, y - 0.2, fl - 0.34), (sg * W, y - 0.2, fl - 0.66), (sg * W, y + 0.2, fl - 0.66), (sg * W, y + 0.2, fl - 0.34)], 0.018, 5, "metal_dark_rust", smooth=False)
    for sg in (-1, 1):
        v.box(2 * W, 0.08, 0.34, (0, sg * (L - 0.02), fl - 0.19), "metal_rust", c=0.015, step=1.2)
    brake_wheel(v, 0.9, L + 0.05, fl - 0.4, fl + 0.85, 1)
    # freight: nobody signed for them
    for x, y, z, r, lid in ((-0.62, -4.75, 0.0, 2, True), (0.42, -4.7, 0.0, -3, True), (-0.12, -4.62, 0.40, 9, True)):
        with vc.at(x, y, fl + z, rz=r):
            coffin(v, c, lid)
    with vc.at(0.95, -2.85, fl, rz=64):
        coffin(v, c, False)
    with v.at(-0.3, -2.75, fl + 0.12, rz=-38, rx=7):           # its lid
        v.plate(COFFIN, 0.035, "planks_raw", grain=(0, 1, 0))
        with v.at(0, 0, 0.037, rz=90):
            pass
    for a, b in (((-W - 0.05, -5.5, fl + 0.15), (-0.1, -5.45, fl + 0.84)), ((-0.1, -5.45, fl + 0.84), (W + 0.05, -5.5, fl + 0.12))):
        parts.chain(v, a, b, 0.045)
    v.cable((W + 0.05, -3.05, fl + 0.4), (W + 0.16, 0.6, fl - 0.9), 0.1, 0.02, 6, 5, "rubber")
    return s


COFFIN = [(-0.18, -1.02), (0.18, -1.02), (0.33, 0.52), (0.21, 1.0), (-0.21, 1.0), (-0.33, 0.52)]


def coffin(v, c, lid):
    h = 0.36
    n = len(COFFIN)
    with v.part(uvrand=True):
        for i in range(n):
            a, b = Vector(COFFIN[i]), Vector(COFFIN[(i + 1) % n])
            q = 0.93                                   # a little narrower at the bottom
            f = [(a.x * q, a.y * q, 0.0), (b.x * q, b.y * q, 0.0), (b.x, b.y, h), (a.x, a.y, h)]
            d = (b - a).normalized()
            v.face(f, "planks_raw", grain=(d.x, d.y, 0), out=(d.y, -d.x, 0), wear=0.4)
            if not lid:
                g = [Vector(p) - Vector((d.y, -d.x, 0)) * 0.025 for p in f]
                v.face(g, "planks_dark", grain=(d.x, d.y, 0), out=(-d.y, d.x, 0), dirt=0.6)
                v.face([f[3], f[2], g[2], g[3]], "planks_raw", out=(0, 0, 1), wear=1.0)
        v.face([(x * 0.9, y * 0.9, 0.02) for x, y in COFFIN], "planks_dark", out=(0, 0, 1), dirt=0.4)
    if lid:
        with v.at(0, 0, h):
            v.plate(kit.offset(kit.ccw(COFFIN), 0.02) if False else [(x * 1.05, y * 1.02) for x, y in COFFIN], 0.03, "planks_raw", grain=(0, 1, 0))
            with v.part():
                w, L_ = 0.24, 1.42
                v.face([(w / 2, -L_ / 2, 0.034), (w / 2, L_ / 2, 0.034), (-w / 2, L_ / 2, 0.034), (-w / 2, -L_ / 2, 0.034)], "sign_sender", [(0, 0), (1, 0), (1, 1), (0, 1)], out=(0, 0, 1))
            for x, y in ((-0.13, -0.92), (0.13, -0.92), (0.27, 0.5), (-0.27, 0.5), (0.16, 0.92), (-0.16, 0.92)):
                v.bolt((x, y, 0.03), (0, 0, 1), 0.012, 0.006, "metal_dark_rust")
    c.box(0.6, 2.0, h + (0.03 if lid else 0), (0, 0, 0), base=True)


# ------------------------------------------------------------------------------------------------- track

def bed(x):
    """What the wheels feel: a low, smooth mound up to the rail head."""
    x = abs(x)
    return (RT - 0.012) * (1 - kit.smooth(0.72, 2.3, x))


def rail_track():
    s = kit.Structure("rail_track", seed=199, reach=0.9, rise=0.3)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    L = 6.0
    xs = [-3.7, -2.35, -1.95, -1.6, -1.3, -1.05, -0.86, -0.64, -0.36, 0.0, 0.36, 0.64, 0.86, 1.05, 1.3, 1.6, 1.95, 2.35, 3.7]
    ys = linspace(-L, L, 17)
    DEEP = -0.95                                          # flat ground hides everything below -0.05

    def ballast(x, y):
        a = abs(x)
        if a > 2.3:
            return -0.05 if a < 3 else DEEP
        z = 0.105 * (1 - kit.smooth(1.25, 2.3, a))
        if a < 0.62:
            z = lerp(0.11, 0.165, 1 - kit.smooth(0.25, 0.62, a))
        k = min(1.0, (L - abs(y)) / 0.8)                 # both ends alike, so pieces join
        return z + k * 0.02 * (kit.fbm((x * 2.1, y * 2.1, 3), 1.0, 3, 7) * 2 - 1) - (0.02 * (1 - k) if False else 0)
    with v.part(b=0.5):
        for j in range(len(ys) - 1):
            for i in range(len(xs) - 1):
                q = [(xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])]
                v.face([(x, y, ballast(x, y)) for x, y in q], "asphalt", [(x, y) for x, y in q], smooth=True, out=(0, 0, 1))
        for y, d in ((-L, -1), (L, 1)):              # closed ends, seen only on the last piece
            for a, b in zip(xs, xs[1:]):
                v.face([p for p in ((a, y, DEEP), (b, y, DEEP), (b, y, ballast(b, y)), (a, y, ballast(a, y))) if p[2] > DEEP or abs(p[0]) < 3], "asphalt", out=(0, d, 0))
    # sleepers
    n = 20
    for k in range(n):
        y = -L + (k + 0.5) * 2 * L / n + rng.uniform(-0.03, 0.03)
        if k == 13:
            continue
        r = rng.uniform(-1.8, 1.8)
        dz = rng.uniform(-0.008, 0.008)
        with v.at(rng.uniform(-0.05, 0.05), y, 0.045 + dz, rz=r):
            v.box(2.55, 0.235, 0.15, (0, 0, 0), "planks_dark", grain=(1, 0, 0), step=0.85, uvrand=True, faces="xXyYZ", wear=1.0)
        for sg in (-1, 1):
            v.box(0.3, 0.17, 0.014, (sg * GX, y, 0.126 + dz), "metal_dark_rust", faces="Z", uvrand=True)
            if rng.random() < 0.8:
                v.box(0.034, 0.032, 0.04, (sg * GX + 0.09 * rng.choice((-1, 1)), y + rng.choice((-0.045, 0.045)), 0.145 + dz), "metal_rust", faces="xXyYZ")
    # rails: foot, web, head
    pr = [(-0.062, 0.0), (0.062, 0.0), (0.062, 0.01), (0.012, 0.022), (0.012, 0.05), (0.035, 0.056), (0.035, 0.076), (0.027, 0.083), (-0.027, 0.083), (-0.035, 0.076), (-0.035, 0.056), (-0.012, 0.05), (-0.012, 0.022), (-0.062, 0.01)]
    for sg in (-1, 1):
        cut = [-L, -1.7 * sg, L]
        for a, b in zip(cut, cut[1:]):
            gap = 0.008
            m = (a + b) / 2
            path = [(sg * GX, a + (gap if a > -L else 0), 0.122), (sg * GX + rng.uniform(-0.012, 0.012), m, 0.122 + rng.uniform(-0.004, 0.003)), (sg * GX, b - (gap if b < L else 0), 0.122)]
            v.sweep(pr, path, "metal_rust", wear=lambda i: 0.9 if i in (6, 7, 8, 9) else 0.1)
            with v.part(b=0.5):        # worn head
                for p, q in zip(path, path[1:]):
                    v.face([(p[0] - 0.024, p[1], p[2] + 0.0838), (p[0] + 0.024, p[1], p[2] + 0.0838), (q[0] + 0.024, q[1], q[2] + 0.0838), (q[0] - 0.024, q[1], q[2] + 0.0838)], "steel", out=(0, 0, 1), wear=0.3)
        y = -1.7 * sg
        for dx in (-0.024, 0.024):               # joint bars
            v.box(0.018, 0.56, 0.045, (sg * GX + dx, y, 0.158), "metal_dark_rust")
    for k in range(7):
        x = rng.choice((-1, 1)) * rng.uniform(1.35, 2.5)
        v.chunk(rng.uniform(0.03, 0.07), (x, rng.uniform(-5.8, 5.8), max(0.0, 0.1 * (1 - kit.smooth(1.25, 2.3, abs(x)))) + 0.01), "concrete_dirty", seed=k)
    # collision: smooth over everything
    cx = [-3.7, -2.4, -2.1, -1.8, -1.5, -1.2, -0.95, -0.72, 0.72, 0.95, 1.2, 1.5, 1.8, 2.1, 2.4, 3.7]
    cz = [DEEP, -0.06] + [bed(x) for x in cx[2:-2]] + [-0.06, DEEP]
    under = DEEP - 0.1
    with c.part():
        for a, b, za, zb in zip(cx, cx[1:], cz, cz[1:]):
            c.face([(a, -L, za), (b, -L, zb), (b, L, zb), (a, L, za)], out=(0, 0, 1), smooth=True)
            c.face([(a, -L, under), (b, -L, under), (b, L, under), (a, L, under)], out=(0, 0, -1))
            for y in (-L, L):
                c.face([(a, y, under), (b, y, under), (b, y, zb), (a, y, za)], out=(0, y, 0))
        for x, z in ((cx[0], cz[0]), (cx[-1], cz[-1])):
            c.face([(x, -L, under), (x, L, under), (x, L, z), (x, -L, z)], out=(x, 0, 0))
    return s


def BUILD(i):
    return {"boxcar": boxcar, "tank_car": tank_car, "flat_car": flat_car, "rail_track": rail_track}[i]()
