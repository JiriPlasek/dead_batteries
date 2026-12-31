"""Hangar and quonset huts: arches that come down to the ground on concave feet, so that one drives over them.

hangar_a      56 x 56 m, 17 high, open at both ends (30 x 11), smooth inside all round; a ramp heading +Y throws cars out through a hole
              of 12 x 12 m in the roof
quonset       24 x 26 m with its feet, 6.5 high; put side by side every 24 m the feet meet
quonset_open  the same, to drive through (9 x 4.8 m)
"""
import math

import a51
import kit
import parts
import ride
from a51 import body, curve, dipped, extruded, linspace, mirror, quad, strip, wallface
from kit import Vector, clamp, lerp, rad

IDS = ["hangar_a", "quonset", "quonset_open"]
SHOTS = {
    "hangar_a": dict(night=True, views=[(28, 7, 74, (0, 4, 6.5), 30), (180, 3, 40, (0, -6, 5.5), 22), (205, 34, 78, (0, 0, 7), 34)],
                     cars=[(11, 25, 0.03, 160), (-22.5, 14.0, 6.3, -90, 60, 0), (0, -19.5, 1.45, 0, 24, 0)]),
    "quonset": dict(night=True, views=[(30, 9, 44, (0, 2, 2.6), 30), (70, 14, 62, (0, 0, 2.0), 34)], cars=[(6.2, 17, 0, 170)], also=[("quonset_open", (24, 0, 0, 0)), ("quonset", (-24, 0, 0, 180))]),
    "quonset_open": dict(night=True, views=[(22, 6, 34, (0, 3, 2.6), 30), (0, 2, 18.5, (0, 0, 2.4), 22)], cars=[(1.2, 9, 0.03, 180)]),
}


class Arch:
    """Cross-section of a barrel roof: half width W with its feet, height H, radius of the barrel Rb, wall thickness t, and inside a
    flat floor that curves up into the barrel with the radius cove."""

    def __init__(s, W, H, Rb, t, cove=None, split=None, hole=0.0, jamb=None, floor=0.03):
        s.W, s.H, s.Rb, s.t, s.floor = W, H, Rb, t, floor
        s.a = 2 * math.degrees(math.atan2(H, W))
        s.Rf = W / math.sin(rad(s.a)) - Rb
        s.cz = H - Rb
        sp = split or s.a * 0.7
        s.split = sp                                                        # up to here the foot is concrete
        ah = math.degrees(math.asin(hole / Rb)) if hole else s.a / 2
        s.up = curve([("a", s.Rf, sp), ("a", s.Rf, s.a - sp), ("a", Rb, -(s.a - ah)), ("a", Rb, -ah)], u=-W)
        s.i_split = next(i for i, p in enumerate(s.up) if abs(p[2] - rad(sp)) < 1e-6)
        s.i_foot = next(i for i, p in enumerate(s.up) if abs(p[2] - rad(s.a)) < 1e-6)
        s.i_hole = min(range(len(s.up)), key=lambda i: abs(s.up[i][0] + hole)) if hole else None
        s.raw = mirror(s.up)
        s.line = dipped(s.raw, True, True)
        s.n = len(s.line)
        if cove:
            Ri = Rb - t
            D, V = Ri - cove, floor + cove - s.cz
            s.xc = math.sqrt(D * D - V * V)
            f = math.degrees(math.asin(s.xc / D))
            s.f, s.Ri, s.cove = f, Ri, cove
            j = math.degrees(math.asin((jamb - s.xc) / cove)) if jamb and jamb > s.xc else 0.0
            ahi = math.degrees(math.asin(hole / Ri)) if hole else f / 2
            half = curve([("a", cove, j), ("a", cove, 180 - f - j), ("a", Ri, f - ahi), ("a", Ri, ahi)], u=s.xc, z=floor)
            s.right = [(p[0], p[1]) for p in half]                          # floor to crown on the right
            s.i_jamb = min(range(len(half)), key=lambda i: abs(half[i][0] - (jamb or s.xc)) + abs(half[i][1] - floor) * 0.5)
            s.i_ihole = min(range(len(half)), key=lambda i: abs(half[i][0] - hole) + (99 if half[i][1] < H / 2 else 0)) if hole else None
            s.inner = s.right + [(-x, z) for x, z in reversed(s.right[:-1])]
            s.ni = len(s.inner)

    def out(s, i):
        """The way the roof looks at point i of the line."""
        a = s.line[i][2]
        return Vector((-math.sin(a), 0, math.cos(a)))

    def at(s, x, h=0.0):
        """Point on the roof above x and the way it looks."""
        x = clamp(x, -s.W, s.W)
        z = a51.height_at(s.line, x)
        a = 0.0
        for p, q in zip(s.line, s.line[1:]):
            if p[0] <= x <= q[0]:
                a = lerp(p[2], q[2], (x - p[0]) / max(1e-9, q[0] - p[0]))
        n = Vector((-math.sin(a), 0, math.cos(a)))
        return Vector((x, 0, z)) + n * h, n

    def along(s, d):
        """Point d metres of arc away from the crown (minus = left), and the way it looks."""
        S = s.line[-1][3] / 2 + d
        for p, q in zip(s.line, s.line[1:]):
            if p[3] <= S <= q[3]:
                t = (S - p[3]) / max(1e-9, q[3] - p[3])
                a = lerp(p[2], q[2], t)
                return Vector((lerp(p[0], q[0], t), 0, lerp(p[1], q[1], t))), Vector((-math.sin(a), 0, math.cos(a)))
        return Vector((s.W * (1 if d > 0 else -1), 0, 0)), Vector((0, 0, 1))

    def walk(s, d0, d1):
        """Every place between d0 and d1 where the roof has an edge, and both ends: what lies on it has to bend there too."""
        a, b = min(d0, d1), max(d0, d1)
        M = s.line[-1][3] / 2
        out = [a] + [p[3] - M for p in s.line if a + 0.02 < p[3] - M < b - 0.02] + [b]
        return out if d0 <= d1 else out[::-1]

    def ceiling(s, x0, x1, y, h=0.0):
        """Points along the ceiling between two values of x and the way it looks, at every edge of the lining."""
        L = [(x, z) for x, z in s.inner if z > s.H / 2]
        out = []
        for i, (x, z) in enumerate(L):
            if min(x0, x1) - 1e-6 <= x <= max(x0, x1) + 1e-6:
                a, b = L[max(0, i - 1)], L[min(len(L) - 1, i + 1)]
                n = Vector((b[1] - a[1], 0, -(b[0] - a[0]))).normalized()
                n = n if n.z < 0 else -n
                out.append((Vector((x, y, z)) + n * h, n))
        return [p for p, n in out], [n for p, n in out]

    def inside(s, f, r=0.0):
        """Point under the barrel at f degrees from the crown, r metres below the ceiling, and the way it looks."""
        q = rad(f)
        n = Vector((-math.sin(q), 0, -math.cos(q)))
        return Vector((math.sin(q) * s.Ri, 0, s.cz + math.cos(q) * s.Ri)) + n * r, n


def arch_body(s, A, ys, mats=None, inmats=None, hole=None, skipy=None, deep=0.6, end="concrete", seed=5, uvo=0.0):
    """Roof, ceiling, feet and ends of an open arch, for eyes and wheels."""
    v, c = s.v, s.c
    hx = A.i_hole
    for g in (v, c):
        P = extruded(A.line, ys)
        gone = (lambda i, j: hole and hx <= i < A.n - 1 - hx and hole[0] <= j < hole[1])
        body(g, P, [[q - Vector((0, 0, 1)) for q in r] for r in P], mat="corrugated", skip=gone, mats=mats, bottom=False, edges="", close=False, panel=(3, 1), seed=seed,
             uv=lambda p, i, j: (p.y + uvo, A.line[i][3]))
        ih = A.i_ihole
        I = [[Vector((x, y, z)) for y in ys] for x, z in A.inner]
        gonei = (lambda i, j: hole and ih <= i < A.ni - 1 - ih and hole[0] <= j < hole[1])
        run = [0.0]
        for p, q in zip(A.inner, A.inner[1:]):
            run.append(run[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
        body(g, I, [[q + Vector((0, 0, 0.001)) + (q - Vector((0, q.y, A.H * 0.45))).normalized() for q in r] for r in I], mat="corrugated", skip=gonei, mats=inmats, bottom=False,
             edges="", close=False, panel=(3, 1), seed=seed + 1, uv=lambda p, i, j: (p.y + uvo, run[i]))
        # the two ends, and the underside in the ground
        o = [(p[0], p[1]) for p in A.line]
        poly = o + [(A.W, -deep), (A.xc, -deep)] + A.inner + [(-A.xc, -deep), (-A.W, -deep)]
        for y, sg in ((ys[0], -1), (ys[-1], 1)):
            wallface(g, poly, [], lambda x, z: (x, y, z), end, 2.2, (0, sg, 0), wear=0.0)
        if g is c:
            for a, b in (((A.W, A.line[-1][1]), (A.W, -deep)), ((A.W, -deep), (A.xc, -deep)), ((A.xc, -deep), (A.xc, A.floor)), ((-A.xc, A.floor), (-A.xc, -deep)), ((-A.xc, -deep), (-A.W, -deep)), ((-A.W, -deep), (-A.W, A.line[0][1]))):
                for y0, y1 in zip(ys, ys[1:]):
                    c.face([(a[0], y0, a[1]), (a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1])])
        if hole:
            j0, j1 = hole
            top = [A.line[i][:2] for i in range(hx, A.n - hx)]
            low = [A.inner[i] for i in range(ih, A.ni - ih)][::-1]            # left to right, like the roof
            for y, sg in ((ys[j0], 1), (ys[j1], -1)):
                wallface(g, top + low[::-1], [], lambda x, z: (x, y, z), "hazard", 1.5, (0, sg, 0), wear=0.4)
            for k, sg in ((0, 1), (-1, -1)):
                for y0, y1 in zip(ys[j0:j1], ys[j0 + 1:j1 + 1]):
                    a, b = top[k], low[k]
                    g.face([(a[0], y0, a[1]), (a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1])], "hazard", out=(sg, 0, 0), wear=0.4)


def gable(s, A, y, sg, w, h, r, t=0.4, mat="corrugated", jamb="metal_yellow_rust", step=2.2, seed=1):
    """Wall across the arch at y, looking to sg, with an opening w wide (half) and h high."""
    arc = [A.inner[i] for i in range(A.i_jamb, A.ni - A.i_jamb)]               # right foot over the crown to the left foot
    corner = lambda cx, cz, a0, a1: [(cx + r * math.cos(rad(q)), cz + r * math.sin(rad(q))) for q in linspace(a0, a1, 7)]
    z0 = arc[0][1]
    way = [(-w, z0)] + corner(-w + r, h - r, 180, 90) + corner(w - r, h - r, 90, 0) + [(w, z0)]
    poly = arc + way[1:-1]
    for g in (s.v, s.c):
        for yy, q in ((y, sg), (y - sg * t, -sg)):
            wallface(g, poly, [], lambda x, z: (x, yy, z), mat, step, (0, q, 0), seed=seed, grain=(0, 0, 1))
        for a, b in zip(way, way[1:]):
            m = Vector(((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2))
            g.face([(a[0], y, a[1]), (b[0], y, b[1]), (b[0], y - sg * t, b[1]), (a[0], y - sg * t, a[1])], jamb, out=Vector((0, 0, h * 0.4)) - m, wear=0.5)
        if g is s.c:
            for a, b in zip(arc, arc[1:]):
                g.face([(a[0], y, a[1]), (b[0], y, b[1]), (b[0], y - sg * t, b[1]), (a[0], y - sg * t, a[1])])
    return way


def floor_slab(s, A, L, xs, mat="concrete_floor", dive=1.5, step=3.5):
    """Floor between the coves, flush with them; its ends dip into the ground outside."""
    ys = [-L, -L + dive / 3, -L + dive * 2 / 3, -L + dive] + linspace(-L + dive, L - dive, max(2, int(2 * L / step)))[1:-1] + [L - dive, L - dive * 2 / 3, L - dive / 3, L]
    z = lambda y: A.floor - (A.floor + 0.08) * (1 - kit.smooth(0, dive, L - abs(y)))
    for g in (s.v, s.c):
        P = [[Vector((x, y, z(y))) for y in ys] for x in xs]
        body(g, P, [[q - Vector((0, 0, 0.3)) for q in r] for r in P], mat=mat, bottom=g is s.c, edges="uUvV" if g is s.c else "", panel=(1, 2), wear=0.0, uv=lambda p, i, j: (p.x, p.y))
    return ys, z


# ------------------------------------------------------------------------------------------------- the big one

HL, HS = 28.0, 6.0
RAMP_R, RAMP_A, RAMP_W = 7.0 / (1 - math.cos(rad(52.0))), 52.0, 4.5
LIP = Vector((0, -12.5, 7.03))
HA = Arch(28.0, 17.0, 22.74, 0.36, cove=5.0, split=44.0, hole=HS, jamb=15.0)


def ramp_lines():
    """The way up (y, z, angle) from the floor to the lip, and the back from the lip down to the floor."""
    up = curve([("a", RAMP_R, RAMP_A)], u=LIP.y - RAMP_R * math.sin(rad(RAMP_A)), z=HA.floor, step=1.3)
    up = [(u, z + 0.02 - 0.05 * (1 - kit.smooth(0, 1.2, u - up[0][0])), a, s) for u, z, a, s in up]
    back = curve([("a", 6.4, 80.0), ("l", (LIP.z - 0.12 - HA.floor - 6.4 * (1 - math.cos(rad(80)))) / math.sin(rad(80)))], step=1.6)
    y0 = LIP.y + 0.12 + back[-1][0]
    back = [(y0 - u, HA.floor + z + 0.02 - 0.05 * (1 - kit.smooth(0, 1.2, u)), a, s) for u, z, a, s in back]
    return up, back[::-1]


def hangar():
    s = a51.Thing("hangar_a", seed=501, reach=5.0, rise=1.0, rays=30, grime=0.45)
    v, c, vc = s.v, s.c, s.vc
    A = HA
    ys = [-28, -24.5, -21, -17.5, -14, -10, -6, -3, 0, 3, 6, 10, 14, 17.5, 21, 24.5, 28]
    ys = [float(y) for y in ys]
    hole = (6, 10)
    n = A.n

    def mats(i, j):
        i = min(i, n - 2 - i)
        return "concrete_panel" if i < A.i_split else "mil_sheet"
    arch_body(s, A, ys, mats, lambda i, j: "concrete_dirty" if min(i, A.ni - 2 - i) < A.i_jamb + 4 else "mil_sheet", hole, end="concrete")
    for sg in (-1, 1):
        gable(s, A, sg * 27.0, sg, 15.0, 11.0, 1.5, mat="mil_sheet_dark", jamb="hazard", seed=3 + sg)
    xs = linspace(-A.xc, A.xc, 9)
    floor_slab(s, A, HL, xs)
    # the ramp
    up, back = ramp_lines()
    lipn = [(LIP.y + a, LIP.z + b) for a, b in a51.nose(0.12, 4)[1:]]
    side = [(p[0], p[1]) for p in up] + lipn[:-1] + [(p[0], p[1]) for p in back]
    for g in (v, c):
        for k in range(len(side) - 1):
            a, b = side[k], side[k + 1]
            ws = [-RAMP_W, RAMP_W] if g is c else linspace(-RAMP_W, RAMP_W, 7)
            for x0, x1 in zip(ws, ws[1:]):
                g.face([(x0, a[0], a[1]), (x1, a[0], a[1]), (x1, b[0], b[1]), (x0, b[0], b[1])], "metal_plate", smooth=True, out=(0, -(b[1] - a[1]), b[0] - a[0]), wear=0.15)
        poly = side + [(side[-1][0], -0.2), (side[0][0], -0.2)]
        for x, sg in ((-RAMP_W, -1), (RAMP_W, 1)):
            wallface(g, poly, [], lambda u, z: (x, u, z), "metal_dark_rust", 2.0, (sg, 0, 0))
        if g is c:
            a, b = side[-1], side[0]
            for p, q in ((a, (a[0], -0.2)), ((a[0], -0.2), (b[0], -0.2)), ((b[0], -0.2), b)):
                g.face([(-RAMP_W, *p), (RAMP_W, *p), (RAMP_W, *q), (-RAMP_W, *q)])
    print("RIDE hangar_a feet R %.2f, steepest %.1f deg, ceiling %.2f, floor half width %.2f, ramp from y %.2f to %.2f" % (A.Rf, A.a, A.H - A.t, A.xc, up[0][0], back[-1][0]))
    if not a51.GREY:
        dress_hangar(s, A, ys, up, back)
    return s


def around(A, y, d0, d1, h=0.0):
    """Points of a strip that follows the roof from the arc length d0 to d1 (0 = crown), and the way the roof looks there."""
    P, N = [], []
    for d in A.walk(d0, d1):
        p, q = A.along(d)
        P.append(Vector((p.x, y, p.z)) + q * h)
        N.append(q)
    return P, N


def roof_mark(g, A, name, d, y0, y1, w, side):
    """Lettering along the roof, readable from the side it lies on. d = arc length of its middle from the crown, w = its height."""
    sheet, uv, _ = a51.shape(name)
    D = A.walk(d + w / 2, d - w / 2)                                           # from the lower edge of the letters to the upper one
    ya, yb = (y0, y1) if side > 0 else (y1, y0)
    with g.part():
        for a, b in zip(D, D[1:]):
            f, u = [], []
            for q, y, k in ((a, ya, 0), (a, yb, 1), (b, yb, 1), (b, ya, 0)):
                p, n = A.along(side * q)
                f.append(Vector((p.x, y, p.z)) + n * 0.008)
                u.append((lerp(uv[0], uv[2], k), lerp(uv[1], uv[3], (d + w / 2 - q) / w)))
            g.face(f, "sign_" + sheet, u, out=A.along(side * (a + b) / 2)[1], smooth=True)


def dress_hangar(s, A, ys, up, back):
    v = s.v
    S = A.line[-1][3] / 2                                                      # arc length from the crown to the toe
    d_split = S - A.raw[A.i_split][3]
    # outside: ribs, the painted joint between foot and sheet, light edges at both ends, the name for whoever looks from above
    for y in (-21.0, -14.0, -6.75, 6.75, 14.0, 21.0):
        for sg in (-1, 1):
            strip(v, *around(A, y, sg * 6.4 if abs(y) < 7 else 0.0, sg * d_split), 0.42, "mil_sheet_dark", lift=0.006)
    for sg in (-1, 1):
        p, n = A.along(sg * (d_split - 0.35))
        strip(v, [(p.x, y, p.z) for y in ys], [n] * len(ys), 0.7, "hazard", lift=0.010)
        strip(v, *around(A, sg * 27.8, -S + 0.6, S - 0.6), 0.4, "edge_white", lift=0.012)
    roof_mark(v, A, "not_a_hangar", 13.6, -20.5, 20.5, 4.7, 1)
    roof_mark(v, A, "not_a_hangar", 13.6, -20.5, 20.5, 4.7, -1)
    # the hole
    for sg in (-1, 1):
        strip(v, *around(A, sg * 6.5, -6.9, 6.9), 1.0, "hazard", lift=0.011)
        p, n = A.along(sg * 6.55)
        strip(v, [(p.x, y, p.z) for y in linspace(-6, 6, 6)], [n] * 6, 1.0, "hazard", lift=0.012)
        for y in (-7.4, 7.4):
            p, n = A.along(sg * 7.4)
            a51.disc_lamp(v, (p.x, y, p.z), n, 0.26, "beacon_red", "paint_black", 10)
    # front and back: ring of lamps along the arch, the text over the gate, housing of the shutter, lamps above it
    for sg in (-1, 1):
        y = sg * 28.02
        P, N = [], []
        for d in linspace(-S + 5.0, S - 5.0, 19):
            p, n = A.along(d)
            P.append(Vector((p.x, y, p.z)) - n * 0.17)
        a51.bulbs(v, P, [(0, sg, 0)] * len(P), 0.12, "lamp_sodium")
        yg = sg * 27.0
        v.cyl(0.42, 26.0, (-13.0, yg + sg * 0.05, 11.5), 10, "metal_grey", axis=(1, 0, 0), wear=0.4)
        for x in (-13.0, -4.4, 4.4, 13.0):
            v.box(0.3, 1.0, 1.0, (x, yg, 11.52), "metal_dark_rust")
        a51.wall_mark(v, "no_dogs", 20.5, (0, yg + sg * 0.01, 13.15), (0, sg), nx=2)
        for x in (-7.0, 0.0, 7.0):
            with v.facing((x, yg + sg * 0.02, 14.15), (0, sg)):
                parts.lamp_gooseneck(v, 1.0, 0.4, 0.34, True, "metal_green")
        s.lamp((0, yg + sg * 1.9, 13.4), (0, sg * 0.4, -1), "warm")
        a51.wall_mark(v, "l_way_out", 4.6, (0, yg - sg * 0.41, 13.0), (0, -sg))
        for x in (-9.5, 9.5):                                                  # and what the base has instead of a coat of arms
            a51.wall_mark(v, "emblem", 2.6, (x, yg - sg * 0.41, 13.0), (0, -sg))
    # inside: ribs, two rows of lamps let into the ceiling
    for y in (-21.0, -14.0, 14.0, 21.0):
        strip(v, *A.ceiling(-14.5, 14.5, y), 0.42, "mil_sheet_dark", lift=0.008)
    for f in (-34, 34):
        for y in (-24.0, -17.5, -10.5, 10.5, 17.5, 24.0):
            p, n = A.inside(f, 0.0)
            a51.disc_lamp(v, (p.x, y, p.z), n, 0.62, "lamp_warm", "metal_grey", 14, 0.05)
    for x, y in ((-7, -15), (7, 15), (7, -15), (-7, 15)):
        s.lamp((x, y, 14.2), (0, 0, -1), "warm")
    for y in (-3.0, 0.0, 3.0):                                                 # smaller ones beside the hole
        for sg in (-1, 1):
            p, n = A.inside(sg * 34, 0.0)
            a51.disc_lamp(v, (p.x, y, p.z), n, 0.3, "lamp_cool", "metal_grey", 10)
    # floor: lanes and a warning where it begins to rise
    z = A.floor
    for sg in (-1, 1):
        v.face([(sg * 5.6 - 0.12, -25.5, z + 0.005), (sg * 5.6 + 0.12, -25.5, z + 0.005), (sg * 5.6 + 0.12, 25.5, z + 0.005), (sg * 5.6 - 0.12, 25.5, z + 0.005)], "edge_yellow", out=(0, 0, 1))
        for y0, y1 in zip(ys, ys[1:]):
            if y0 >= -24.5 and y1 <= 24.5:
                x = sg * (A.xc - 0.35)
                v.face([(x - 0.35, y0, z + 0.004), (x + 0.35, y0, z + 0.004), (x + 0.35, y1, z + 0.004), (x - 0.35, y1, z + 0.004)], "hazard", [(0, y0), (0.7, y0), (0.7, y1), (0, y1)], out=(0, 0, 1))
        for y in (-18.0, 18.0):                                                # large on the wall: the half
            c = 5.0
            fn = lambda a, t, sg=sg, y=y: Vector((sg * (A.xc + 5.0 * math.sin(rad(lerp(50, 112, t)))), y + sg * lerp(-2.4, 2.4, a) * -1, z + 5.0 * (1 - math.cos(rad(lerp(50, 112, t))))))
            no = lambda a, t, sg=sg: Vector((-sg * math.sin(rad(lerp(50, 112, t))), 0, math.cos(rad(lerp(50, 112, t)))))
            a51.curved_mark(v, "emblem", fn, no, 1, 5, 0.012)
    # the ramp
    U = [Vector((0, p[0], p[1])) for p in up]
    N = [Vector((0, -math.sin(p[2]), math.cos(p[2]))) for p in up]
    for sg in (-1, 1):
        strip(v, [p + Vector((sg * (RAMP_W - 0.22), 0, 0)) for p in U], N, 0.44, "hazard", lift=0.006)
        a51.bulbs(v, [p + Vector((sg * (RAMP_W + 0.01), 0, -0.22)) for p in U[2::2]], [(sg, 0, 0)] * 40, 0.07, "lamp_sodium")
    k = len(U) - 1
    strip(v, [U[k] + Vector((x, -0.16, -0.16 * math.tan(rad(RAMP_A)))) + N[k] * 0.0 for x in linspace(-RAMP_W, RAMP_W, 2)], [N[k]] * 2, 0.36, "edge_yellow", lift=0.012)
    L = [(p[0], p[1], p[2], p[3]) for p in up]
    at = lambda q: next((Vector((0, lerp(a[0], b[0], (q - a[3]) / (b[3] - a[3])), lerp(a[1], b[1], (q - a[3]) / (b[3] - a[3])))), lerp(a[2], b[2], (q - a[3]) / (b[3] - a[3]))) for a, b in zip(L, L[1:]) if a[3] <= q <= b[3])
    fn = lambda a, t: at(lerp(7.6, 12.6, t))[0] + Vector((lerp(-2.5, 2.5, a), 0, 0))
    no = lambda a, t: Vector((0, -math.sin(at(lerp(7.6, 12.6, t))[1]), math.cos(at(lerp(7.6, 12.6, t))[1])))
    a51.curved_mark(v, "exit_up", fn, no, 1, 5, 0.010)
    for sg in (-1, 1):
        x = sg * (RAMP_W + 0.02)
        a51.wall_mark(v, "not_a_ramp", 7.4, (x, -11.6, 1.05), (sg, 0))
        for y0, y1, z0, z1 in ((-13.5, -10.4, 1.7, 5.3), (-16.6, -13.5, 0.6, 3.6)):
            v.bar((x, y0, 0.2), (x, y1, z1), 0.05, 0.16, "metal_yellow_rust", up=(sg, 0, 0))
        for y, z1 in ((-10.4, 5.2), (-13.5, 5.7), (-16.6, 3.0), (-19.6, 1.4)):
            v.bar((x, y, 0.1), (x, y, z1), 0.05, 0.18, "metal_yellow_rust", up=(sg, 0, 0))


# ------------------------------------------------------------------------------------------------- the huts

QH = 13.0
QA = Arch(12.0, 6.5, 8.17, 0.25, cove=2.2, split=40.0, jamb=4.5)


def quonset(open_=False):
    s = a51.Thing("quonset_open" if open_ else "quonset", seed=511 + open_, reach=3.5, rise=0.7, rays=30, grime=0.5)
    v, c, vc = s.v, s.c, s.vc
    A = QA
    ys = [float(q) for q in linspace(-QH, QH, 9)]
    n = A.n

    def mats(i, j):
        i = min(i, n - 2 - i)
        return "concrete_panel" if i < A.i_split else "mil_sheet"
    if open_:
        arch_body(s, A, ys, mats, lambda i, j: "concrete_dirty" if min(i, A.ni - 2 - i) < A.i_jamb + 3 else "mil_sheet", None)
        for sg in (-1, 1):
            gable(s, A, sg * (QH - 0.35), sg, 4.5, 4.8, 0.8, t=0.25, mat="mil_sheet_dark", jamb="hazard", seed=5 + sg)
        floor_slab(s, A, QH, linspace(-A.xc, A.xc, 5))
    else:
        poly = [(p[0], p[1]) for p in A.line] + [(A.W, -0.6), (-A.W, -0.6)]
        for g in (v, c):
            P = extruded(A.line, ys)
            body(g, P, [[q - Vector((0, 0, 1)) for q in r] for r in P], mats=mats, bottom=False, edges="", panel=(3, 1), uv=lambda p, i, j: (p.y, A.line[i][3]), seed=9)
            for y, sg in ((-QH, -1), (QH, 1)):
                wallface(g, poly, [], lambda x, z: (x, y, z), "concrete", 1.6, (0, sg, 0))
            if g is c:
                for a, b in zip(poly[A.n - 1:], poly[A.n:] + poly[:1]):
                    for y0, y1 in zip(ys, ys[1:]):
                        c.face([(a[0], y0, a[1]), (a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1])])
    print("RIDE", s.name, "feet R %.2f, steepest %.1f deg" % (A.Rf, A.a))
    if not a51.GREY:
        dress_quonset(s, A, ys, open_)
    return s


def dress_quonset(s, A, ys, open_):
    v = s.v
    S = A.line[-1][3] / 2
    d_split = S - A.raw[A.i_split][3]
    for y in (-6.5, 0.0, 6.5):
        strip(v, *around(A, y, -d_split, d_split), 0.26, "mil_sheet_dark", lift=0.006)
    for sg in (-1, 1):
        p, n = A.along(sg * (d_split - 0.2))
        strip(v, [(p.x, y, p.z) for y in ys], [n] * len(ys), 0.4, "hazard", lift=0.010)
        strip(v, *around(A, sg * (QH - 0.16), -S + 0.5, S - 0.5), 0.3, "edge_white", lift=0.012)
        roof_mark(v, A, "hut3", 3.4, sg * 3.2 - 2.7, sg * 3.2 + 2.7, 1.86, sg)
    if open_:
        for sg in (-1, 1):
            y = sg * (QH - 0.35)
            a51.wall_mark(v, "hut3b", 2.0, (0, y, 5.38), (0, sg))
            for x in (-1.75, 1.75):
                a51.caged_lamp(v, (x, y, 5.2), (0, sg), "lamp_warm", 0.14)
            a51.wall_mark(v, "l_way_out", 1.9, (0, y - sg * 0.26, 5.3), (0, -sg))
            P = []
            for d in linspace(-S + 3.6, S - 3.6, 9):
                p, n = A.along(d)
                P.append(Vector((p.x, sg * (QH + 0.01), p.z)) - n * 0.13)
            a51.bulbs(v, P, [(0, sg, 0)] * 9, 0.08, "lamp_sodium")
        s.lamp((0, QH + 0.9, 5.2), (0, 0.3, -1), "warm")
        for y in (-6.5, 6.5):
            strip(v, *A.ceiling(-6.4, 6.4, y), 0.26, "mil_sheet_dark", lift=0.008)
        for y in (-9.0, -3.0, 3.0, 9.0):                                       # strip lights let into the crown
            L = A.ceiling(-0.7, 0.7, y)
            p = min(L[0], key=lambda q: abs(q.x))
            v.box(0.42, 1.7, 0.05, (0, y, p.z - 0.02), "metal_grey")
            v.box(0.24, 1.5, 0.03, (0, y, p.z - 0.055), "lamp_cool")
        s.lamp((0, 0, 5.4), (0, 0, -1), "cool")
        z = A.floor + 0.005
        for sg in (-1, 1):
            x = sg * (A.xc - 0.25)
            for y0, y1 in zip(linspace(-11, 11, 12), linspace(-11, 11, 12)[1:]):
                v.face([(x - 0.2, y0, z), (x + 0.2, y0, z), (x + 0.2, y1, z), (x - 0.2, y1, z)], "hazard", [(0, y0), (0.4, y0), (0.4, y1), (0, y1)], out=(0, 0, 1))
        return
    for sg in (-1, 1):                                                         # the two ends are walls
        y = sg * QH
        front = sg > 0
        P = []
        for d in linspace(-S + 3.6, S - 3.6, 7):
            p, n = A.along(d)
            P.append(Vector((p.x, y + sg * 0.01, p.z)) - n * 0.15)
        a51.bulbs(v, P, [(0, sg, 0)] * 7, 0.075, "lamp_sodium")
        a51.wall_mark(v, "hut3", 2.6, (0, y, 5.0), (0, sg))
        with v.facing((0, y, 0), (0, sg)):
            if front:                                                          # double doors, shut
                v.box(3.0, 0.10, 3.1, (0, 0.03, 1.55), "metal_dark_rust")
                for x in (-0.71, 0.71):
                    v.box(1.36, 0.08, 2.9, (x, 0.09, 1.47), "mil_green", c=0.02)
                    v.box(1.36, 0.02, 0.34, (x, 0.135, 0.3), "hazard")
                    for z in (0.9, 2.3):
                        v.box(1.2, 0.03, 0.09, (x, 0.14, z), "mil_green")
                    v.box(0.5, 0.012, 0.34, (x, 0.132, 1.85), "glass_dark")
                v.rod((0.14, 0.19, 1.05), (0.14, 0.19, 1.55), 0.02, 6, "steel")
            for x in ((-3.4, 3.4) if front else (-2.6, 0.0, 2.6)):             # somebody has left the light on
                v.box(1.5, 0.06, 1.1, (x, 0.02, 2.0), "metal_dark_rust")
                v.box(1.3, 0.03, 0.9, (x, 0.055, 2.0), "lamp_warm" if x < 0 else "glass_dark")
                for q in (-0.22, 0.22):
                    v.box(0.045, 0.03, 0.9, (x + q, 0.08, 2.0), "metal_dark_rust")
                v.box(1.3, 0.03, 0.045, (x, 0.08, 2.0), "metal_dark_rust")
                v.box(1.66, 0.16, 0.08, (x, 0.08, 1.4), "concrete")
        a51.caged_lamp(v, (0, y, 3.75), (0, sg), "lamp_warm", 0.17)
        if front:
            s.lamp((0, y + 0.9, 3.7), (0, 0.4, -1), "warm")


def BUILD(i):
    return {"hangar_a": hangar, "quonset": quonset, "quonset_open": lambda: quonset(True)}[i]()
