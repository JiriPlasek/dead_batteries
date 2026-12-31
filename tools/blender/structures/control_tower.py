"""Control tower beside the runway. The jump goes through its cab: floor at 20 m, ceiling at 25.2 m, 10 m wide open in front and behind (+Y, -Y),
glass all round, a node for each pane (cab_glass_1 to _24, no collision) and tower_shards for what is left of one. The shaft leaves the ground in a quarter pipe of 5 m on all sides and ends
under the cab in one of 4 m that turns whoever has come that far out again. Node "dish" turns.
"""
import math

import a51
import kit
import parts
from a51 import body, curve, linspace, strip, wallface
from kit import Vector, clamp, lerp, rad

IDS = ["control_tower", "tower_shards"]
SHOTS = {"control_tower": dict(night=True, views=[(155, -8, 52, (0, 0, 14), 26), (188, 4, 30, (0, 0, 22.6), 30), (150, 26, 40, (0, 0, 22), 28)], cars=[(1.4, -9.0, 21.8, 0, 8, 0), (0, 5.2, 2.4, 180, 62, 0)]),
         "tower_shards": dict(night=True, ground=-2.6, views=[(28, 8, 7.4, (0, 0, 0.0), 35), (62, 20, 3.4, (0.2, 0, 0.8), 40)], cars=[(2.9, -1.4, -2.6, 200, 0, 0)])}

FL, CE, RT = 20.0, 25.2, 26.1                   # floor, ceiling, roof
W0, W1, SIDE = 7.0, 7.7, 5.25                   # half width at the floor and at the ceiling, half length of the straight sides
HS, RC, RB, RTOP, SLAB = 3.0, 1.0, 5.0, 4.0, 0.6      # half width of the shaft and radius of its corners, curves at the foot and under the cab, thickness of the floor


def octa(w, h=SIDE):
    return [(w, -h), (w, h), (h, w), (-h, w), (-w, h), (-w, -h), (-h, -w), (h, -w)]


def cab(z, k=0.0):
    """Outline of the cab at the height z, k metres further out."""
    return octa(lerp(W0, W1, (z - FL) / (CE - FL)) + k, SIDE + k * math.tan(rad(22.5)))


def shaft_line():
    """[(distance out from the shaft, height, distance along the line)] from the toe to the edge of the floor."""
    A = curve([("a", RB, 90)], step=9)
    out = [(RB - u, z, s) for u, z, a, s in A]
    z1 = FL - SLAB - RTOP
    s = out[-1][2]
    out += [(0.0, lerp(RB, z1, t), s + (z1 - RB) * t) for t in (0.25, 0.5, 0.75, 1.0)]
    s = out[-1][2]
    out += [(u, z1 + z, s + q) for u, z, q in ((RTOP * (1 - math.cos(rad(b))), RTOP * math.sin(rad(b)), RTOP * rad(b)) for b in linspace(0, 90, 23)[1:])]
    return out


def around(n=11):
    """Way round the shaft: (middle of the corner circle, direction out)."""
    k = HS - RC
    out = []
    for q, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        out += [(Vector((sx * k, sy * k, 0)), Vector((math.cos(rad(a)), math.sin(rad(a)), 0))) for a in linspace(90.0 * q, 90.0 * q + 90, n + 1)]
        nx, ny = ((-1, 1), (-1, -1), (1, -1), (1, 1))[q]
        d = out[-1][1]
        out.append(((Vector((sx * k, sy * k, 0)) + Vector((nx * k, ny * k, 0))) / 2, d))
    return out


def shaft_body(g, mats=None, mat="concrete_panel"):
    D = around()
    L = shaft_line()
    P = [[c + d * (RC + o) + Vector((0, 0, z + (a51.dip(RB - o) if z < RB else a51.UP * clamp(1 - (z - RB) / 4)))) for c, d in D] for o, z, s in L]
    run = [0.0]
    for (c0, d0), (c1, d1) in zip(D, D[1:] + D[:1]):
        run.append(run[-1] + (c1 + d1 * 3.0 - c0 - d0 * 3.0).length)
    body(g, P, [[c + d * 0.3 + Vector((0, 0, p.z)) for (c, d), p in zip(D, r)] for r in P], mat=mat, mats=mats, wrap=True, bottom=False, edges="", panel=(6, 4), uv=lambda p, i, j: (run[j], L[i][2]), seed=91)
    return P, D, L


def slab(g, z0, z1, out, mat="concrete", top="concrete_floor", under=None, r=0.0):
    """Eight-sided plate; its upper edge is rounded by r."""
    n = 4 if r else 0
    S = [(out, z0)] + [(out - r * (1 - math.cos(rad(90 * i / n))), z1 - r + r * math.sin(rad(90 * i / n))) for i in range(n + 1)] if r else [(out, z0), (out, z1)]
    rings = [octa(w, SIDE + (w - W0) * math.tan(rad(22.5))) for w, _ in S]
    with g.part():
        for i in range(len(S) - 1):
            for k in range(8):
                q = (k + 1) % 8
                f = [(*rings[i][k], S[i][1]), (*rings[i][q], S[i][1]), (*rings[i + 1][q], S[i + 1][1]), (*rings[i + 1][k], S[i + 1][1])]
                g.face(f, mat, out=(f[0][0] + f[1][0], f[0][1] + f[1][1], 0), wear=0.4 if i else 0.1)
        g.face([(x, y, S[-1][1]) for x, y in rings[-1]], top, out=(0, 0, 1))
        g.face([(x, y, z0) for x, y in rings[0]], under or mat, out=(0, 0, -1))


def corners(z, k=0.0):
    return cab(z, k)


GLASS, JOINT = 0.03, 0.03                        # thickness of the panes and the gap between them


def panes():
    """[(corners of the pane as (right, up) from its middle, {number: matrix of the node})]. Seen from above the numbers run from the right hand
    (+X) side anticlockwise: 1-4 right, 7-10 front, 13-16 left, 19-22 back, the pairs between them at the corners. A node's +Y (-Z in the
    game) looks out, its +Z runs up the pane."""
    lo, hi = corners(FL + 0.3), corners(CE)
    out, num = {}, 0
    for k in range(8):
        q = (k + 1) % 8
        A, B, C, D = (Vector((*p, z)) for p, z in ((lo[k], FL + 0.3), (lo[q], FL + 0.3), (hi[q], CE), (hi[k], CE)))
        up = ((C + D) / 2 - (A + B) / 2).normalized()
        right = (A - B).normalized()                                            # corners() goes round anticlockwise, seen from inside that is to the left
        look = up.cross(right)
        n = 4 if k % 2 == 0 else 2
        for i in range(n):
            num += 1
            P = [a.lerp(b, t) for a, b, t in ((A, B, i / n), (A, B, (i + 1) / n), (D, C, (i + 1) / n), (D, C, i / n))]
            c = sum(P, Vector()) / 4
            shape = tuple((round((p - c).dot(right), 4), round((p - c).dot(up), 4)) for p in P)
            out.setdefault(shape, {})[num] = kit.Matrix.Translation(c) @ kit.Matrix((right, look, up)).transposed().to_4x4()
    return list(out.items())


def sheet_of_glass(g, P, t, edge=0.0, through=False):
    """Glass with two sides and a greenish edge, P = its corners (right, up) going round, in the plane of its node; edge = how much smaller
    than P it is all round; through: the edges at the back are seen through the glass."""
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) < 0:
        P = P[::-1]
    n = len(P)
    if edge:
        Q = []
        for i in range(n):
            a, b, c = (Vector(P[(i + j) % n]) for j in (-1, 0, 1))
            u, v = (b - a).normalized(), (c - b).normalized()
            nu, nv = Vector((-u.y, u.x)), Vector((-v.y, v.x))
            Q.append(b + (nu + nv) * (edge / (1 + nu.dot(nv))))
        P = Q
    for sg in (-1, 1):
        with g.part():
            g.face([(x, sg * t / 2, z) for x, z in P], "glass_dirty", out=(0, sg, 0))
    for sg in (1, -1) if through else (1,):
        with g.part():
            for i in range(n):
                (x0, z0), (x1, z1) = P[i], P[(i + 1) % n]
                g.face([(x0, -t / 2, z0), (x1, -t / 2, z1), (x1, t / 2, z1), (x0, t / 2, z0)], "glass_edge", out=(sg * (z1 - z0), 0, sg * (x0 - x1)))


def pane(shape):
    g = kit.Geo("cab_glass")
    sheet_of_glass(g, [Vector(p) for p in shape], GLASS, JOINT / 2)
    return g


def shards():
    """What a pane comes down as: ten pieces, each about its own middle, strewn over the place of a pane."""
    import random
    s = a51.Thing("tower_shards", seed=652)
    rng = random.Random(41)
    #        size, corners, how long for its width, place in the pane
    for k, (d, n, slim, x, z) in enumerate(((0.90, 5, 1.9, -0.35, 0.75), (0.80, 4, 2.6, 0.62, -0.55), (0.70, 5, 1.5, -0.80, -0.95), (0.62, 3, 2.4, 0.75, 1.35), (0.55, 4, 1.4, 0.05, -1.75),
                                            (0.46, 5, 1.3, -0.92, 1.85), (0.40, 3, 1.8, 0.20, 1.95), (0.33, 4, 1.5, 0.95, 0.35), (0.26, 3, 1.4, -0.10, -0.20), (0.20, 4, 1.2, 0.98, -1.75)), 1):
        A = sorted((i + rng.uniform(0.12, 0.88)) / n * math.tau for i in range(n))
        P = [Vector((math.cos(a) / slim, math.sin(a))) * rng.uniform(0.82, 1.0) for a in A]
        size = max((a - b).length for a in P for b in P)
        P = [p * (d / size) for p in P]
        area = sum(a.x * b.y - b.x * a.y for a, b in zip(P, P[1:] + P[:1])) / 2
        c = sum(((a + b) * (a.x * b.y - b.x * a.y) for a, b in zip(P, P[1:] + P[:1])), Vector((0, 0))) / (6 * area)
        g = kit.Geo("shard")
        sheet_of_glass(g, [p - c for p in P], 0.05 if d > 0.5 else 0.04 if d > 0.3 else 0.03, through=True)
        s.copies("shard", g, {k: kit.Matrix.Translation((x, 0, z)) @ kit.mat_rot(ry=rng.uniform(0, 360))})
    return s


def tower():
    s = a51.Thing("control_tower", seed=651, reach=4.0, rise=0.8, rays=30, grime=0.4)
    v, c, vc = s.v, s.c, s.vc
    shaft_body(c)
    toe = [p.copy() for p in shaft_body(kit.Geo("x", col=True))[0][0]]
    c.face([Vector((p.x, p.y, -0.5)) for p in toe])
    for a, b in zip(toe, toe[1:] + toe[:1]):
        c.face([a, b, Vector((b.x, b.y, -0.5)), Vector((a.x, a.y, -0.5))])
    slab(c, FL - SLAB, FL, W0 + 0.12, r=0.25)
    slab(c, CE, RT, W1 + 0.5)
    for (x0, y0), (x1, y1) in zip(corners(FL), corners(CE)):
        c.bar((x0, y0, FL - 0.1), (x1, y1, CE + 0.1), 0.2, 0.2, up=(x0, y0, 0))
    for sg in (-1, 1):                          # consoles along the two sides that are not flown through
        a51.box(c, (min(sg * 5.45, sg * 6.75), -4.4, FL), (max(sg * 5.45, sg * 6.75), 4.4, FL + 0.95))
    c.cyl(0.55, 2.0, (0, 0, RT), 12)
    a51.box(c, (-4.6, -2.0, RT), (-1.6, 2.0, RT + 1.7))
    print("RIDE control_tower toe %.2f, shaft half width %.1f, floor %.1f, ceiling %.1f, open between the posts %.2f m at the floor, %.2f at the ceiling" % (HS + RB, HS, FL, CE, 2 * SIDE - 0.2, 2 * SIDE - 0.2))
    if a51.GREY:
        shaft_body(v)
        slab(v, FL - SLAB, FL, W0 + 0.12, r=0.25)
        slab(v, CE, RT, W1 + 0.5)
        for (x0, y0), (x1, y1) in zip(corners(FL), corners(CE)):
            v.bar((x0, y0, FL - 0.1), (x1, y1, CE + 0.1), 0.2, 0.2, "metal_grey", up=(x0, y0, 0))
        for sg in (-1, 1):
            a51.box(v, (min(sg * 5.45, sg * 6.75), -4.4, FL), (max(sg * 5.45, sg * 6.75), 4.4, FL + 0.95), "metal_grey")
        v.cyl(0.55, 2.0, (0, 0, RT), 12, "metal_grey")
        a51.box(v, (-4.6, -2.0, RT), (-1.6, 2.0, RT + 1.7), "concrete")
        g = s.node("cab_glass", (0, 0, FL))
        A, B = corners(FL + 0.3), corners(CE)
        for k in range(8):
            q = (k + 1) % 8
            g.face([(*A[k], FL + 0.3), (*A[q], FL + 0.3), (*B[q], CE), (*B[k], CE)], "glass_dirty", out=(A[k][0] + A[q][0], A[k][1] + A[q][1], 0))
        d = s.node("dish", (0, 0, RT + 2.0))
        a51.box(d, (-2.3, -0.3, RT + 2.0), (2.3, 0.3, RT + 3.6), "metal_red")
        return s
    dress(s)
    return s


def dress(s):
    v = s.v
    # shaft: numbers, bands, stairs with the light on
    z1 = FL - SLAB - RTOP
    P, D, L = shaft_body(v, lambda i, j: "concrete_panel")
    K = a51.Skin(P, wrap=True)
    if K.nor(25, 12).y < 0:
        K = a51.Skin(P, wrap=True, flip=True)
    I = lambda z: a51.height_at([(RB, 23.0), (z1, 27.0)], z)
    M = len(P[0])
    side = {"+y": (11, 13), "-x": (24, 26), "-y": (37, 39), "+x": (50, 52)}
    for k, (a, b) in side.items():
        K.mark(v, "area51", I(12.2), I(13.72), a + 0.05, b - 0.05, "+i", 0.010)
        K.mark(v, "elevation", I(10.9), I(11.71), a + 0.05, b - 0.05, "+i", 0.010)
        m = (a + b) / 2
        for z in ((6.3, 8.6) if "x" in k else (7.4,)):
            K.patch(v, "metal_dark_rust", I(z - 0.1), I(z + 1.3), m - 0.2, m + 0.2, 0.010)
            K.patch(v, "lamp_warm" if (z + m) % 3 < 2 else "glass_dark", I(z), I(z + 1.2), m - 0.145, m + 0.145, 0.016)
    K.patch(v, "paint_red", I(14.3), I(15.3), 0, M, 0.010)
    K.patch(v, "hazard", I(5.15), I(5.75), 0, M, 0.010)
    K.patch(v, "edge_white", 2.0, 2.45, 0, M, 0.012)
    # floor and roof of the cab, both with a bright edge: that is what one aims at from the ski jump
    slab(v, FL - SLAB, FL, W0 + 0.12, "paint_white", "metal_plate", "concrete", 0.25)
    slab(v, CE, RT, W1 + 0.5, "paint_white", "roof_bitumen", "paint_white")

    def rim(z0, z1, out, mat, e=0.012):
        A = octa(out + e, SIDE + (out + e - W0) * math.tan(rad(22.5)))
        with v.part(b=0.5):
            for k in range(8):
                q = (k + 1) % 8
                w = math.hypot(A[q][0] - A[k][0], A[q][1] - A[k][1])
                v.face([(*A[k], z0), (*A[q], z0), (*A[q], z1), (*A[k], z1)], mat, [(0, 0), (w, 0), (w, z1 - z0), (0, z1 - z0)], out=(A[k][0] + A[q][0], A[k][1] + A[q][1], 0))
    rim(FL - SLAB + 0.04, FL - 0.27, W0 + 0.12, "edge_yellow")
    rim(CE + 0.06, CE + 0.32, W1 + 0.5, "edge_yellow")
    rim(CE + 0.42, RT - 0.08, W1 + 0.5, "hazard")
    A, B = corners(FL), corners(CE)
    for (x0, y0), (x1, y1) in zip(A, B):
        v.bar((x0, y0, FL - 0.1), (x1, y1, CE + 0.1), 0.2, 0.2, "paint_white", up=(x0, y0, 0), caps=False)
    for shape, places in panes():
        s.copies("cab_glass", pane(shape), places)
    for k in range(8):                                                         # sill
        q = (k + 1) % 8
        v.bar((A[k][0], A[k][1], FL + 0.2), (A[q][0], A[q][1], FL + 0.2), 0.12, 0.2, "metal_grey", caps=False)
    # consoles: green light, clocks, and two people who have not turned round
    for sg in (-1, 1):
        n = (-sg, 0)
        v.box(1.25, 8.8, 0.86, (sg * 6.12, 0, FL + 0.43), "mil_green", c=0.02)
        v.box(1.33, 8.84, 0.07, (sg * 6.09, 0, FL + 0.92), "metal_grey", c=0.02)
        for y, name, w, h in ((-3.4, "l_text", 1.5, 1.0), (-1.6, "l_radar", 1.5, 1.3), (0.4, "l_text", 1.5, 1.0), (3.3, "l_radar", 1.5, 1.3)) if sg > 0 else ((3.4, "l_text", 1.5, 1.0), (1.5, "l_radar", 1.5, 1.3), (-1.9, "l_text", 1.5, 1.0)):
            with v.facing((sg * 6.35, y, FL + 0.95), n, 14):
                v.box(w + 0.16, 0.5, h + 0.16, (0, -0.26, h / 2 + 0.08), "iron_dark", c=0.04)
            a51.wall_mark(v, name, w if name != "l_radar" else h, (sg * 6.35 - sg * 0.018 - sg * math.sin(rad(14)) * -(h / 2 + 0.08), y, FL + 0.95 + (h / 2 + 0.08)), n, 14, y=0.03)
        for y in (-2.5, 1.9):
            a51.floor_mark(v, "l_buttons", 1.5, (sg * 5.72, y, FL + 0.955), 90.0 * sg, 0.006)
        a51.wall_mark(v, "l_press", 1.2, (sg * 5.482, sg * 1.2, FL + 0.52), n, y=0.006)
        v.box(0.12, 2.5, 1.7, (sg * 6.95, 0, CE - 0.95), "iron_dark")
        a51.wall_mark(v, "l_clocks", 2.3, (sg * 6.88, 0, CE - 0.95), n, y=0.012)
        for y, who in ((-1.6, "sit"), (0.4, None), (3.3, "sit")) if sg > 0 else ((1.5, "sit"), (-1.9, None)):
            x = sg * 4.75
            v.cyl(0.26, 0.05, (x, y, FL + 0.02), 8, "iron_dark")
            v.rod((x, y, FL + 0.04), (x, y, FL + 0.42), 0.035, 5, "metal_grey", caps=False)
            v.box(0.44, 0.44, 0.07, (x, y, FL + 0.45), "room_cloth", c=0.02)
            v.box(0.06, 0.42, 0.42, (x - sg * 0.24, y, FL + 0.82), "room_cloth", c=0.02)
            if who:
                a51.figure(v, (x, y, FL), -90.0 * sg, "canvas_tan" if y < 0 else "plastic_blue", "fabric", "sit", hat="iron_dark")
    a51.figure(v, (-5.0, 3.6, FL), 200.0, "canvas_tan", "fabric", "stand", arms=((0.12, 0.36, -0.12), (-0.25, 0.05, -0.55)))
    v.cyl(0.045, 0.1, (-5.28, 3.24, FL + 1.24), 6, "paint_white")
    for x in (-3.4, 0.0, 3.4):                                                  # ceiling lights, flat
        for y in (-3.6, 0.0, 3.6):
            v.box(1.5, 0.36, 0.05, (x, y, CE - 0.02), "lamp_warm")
    for sg in (-1, 1):
        a51.wall_mark(v, "l_way_out", 1.35, (0, sg * 6.9, CE - 0.26), (0, -sg), y=0.02)
        a51.wall_mark(v, "l_way_out", 1.35, (0, sg * 6.9, CE - 0.26), (0, sg), y=0.02)
    # roof
    v.box(3.0, 4.0, 1.7, (-3.1, 0, RT + 0.85), "metal_grey", c=0.05)
    for y in (-1.1, 0.0, 1.1):
        v.box(0.03, 0.8, 0.9, (-1.585, y, RT + 0.9), "iron_dark")
        v.box(0.8, 0.8, 0.06, (-3.1, y, RT + 1.72), "iron_dark")
    v.cyl(0.5, 2.0, (0, 0, RT), 12, "metal_grey")
    v.cyl(0.55, 0.16, (0, 0, RT), 12, "iron_dark")
    a51.floor_mark(v, "emblem_y", 4.2, (3.9, -3.6, RT), 0.0, 0.008)
    for x, y, h in ((6.6, 4.2, 3.4), (-6.6, -4.2, 4.6), (-6.4, 4.6, 2.4)):
        v.rod((x, y, RT), (x, y, RT + h), 0.04, 5, "steel", caps=False)
        a51.beacon(v, (x, y, RT + h), 0.17)
        for k in range(3):
            v.rod((x - 0.45, y, RT + h * (0.45 + 0.17 * k)), (x + 0.45, y, RT + h * (0.45 + 0.17 * k)), 0.015, 3, "steel", caps=False)
    for x, y in ((7.4, -4.4), (-7.4, 4.4), (4.4, 7.4), (-4.4, -7.4), (4.4, -7.4), (-4.4, 7.4), (7.4, 4.4), (-7.4, -4.4)):
        a51.beacon(v, (x, y, RT), 0.13)
    # the dish that turns
    z = RT + 2.0
    d = s.joint("dish", (0, 0, z), hide=(0, 0, 10.0))
    d.cyl(0.42, 0.34, (0, 0, z), 12, "iron_dark")
    d.box(0.5, 0.9, 0.5, (0, 0.05, z + 0.55), "metal_grey", c=0.04)
    f = lambda a, b: (2.5 * a, 0.35 + 0.62 * a * a + 0.16 * b * b, z + 1.05 + 0.75 * b)
    for flip in (False, True):                                                  # both sides: the game does not draw the backs of faces
        d.grid(lambda a, b: f(a, b), linspace(-1, 1, 13), linspace(-1, 1, 4), "paint_white", flip=flip)
    for a in linspace(-1, 1, 7):
        d.tube([f(a, b) for b in (-1, 0, 1)], 0.035, 4, "paint_red", caps=False)
    for b in (-1, 1):
        d.tube([f(a, b) for a in linspace(-1, 1, 9)], 0.045, 4, "paint_red", caps=False)
    d.bar((0, 0.3, z + 0.75), (0, 1.9, z + 0.95), 0.08, 0.08, "metal_grey", caps=False)
    d.box(0.7, 0.24, 0.3, (0, 1.95, z + 1.05), "paint_red", c=0.03)
    for a in (-0.55, 0.55):
        d.bar((0, 0.2, z + 0.6), f(a, 0.0), 0.06, 0.06, "metal_grey", caps=False)
    s.lamp((0, 0, CE - 0.75), (0, 0, -1), "warm")
    s.lamp((0, 0, RT + 5.0), (0, 0, -1), "red")
    s.lamp((0, -(HS + 4.4), 5.6), (0, 1, -0.7), "cool")


def BUILD(i):
    return shards() if i == "tower_shards" else tower()
