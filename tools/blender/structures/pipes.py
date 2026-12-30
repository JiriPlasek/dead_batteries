"""Storm drain, 5 m inner radius, wall 0.5 m. All pieces share the same 96 corners, so they join without a step.

pipe_straight, pipe_window: along Y, middle on the origin, sunk so that the floor inside is level with the ground.
pipe_bend: starts in the plane y = 0 with the pipe axis on the origin, runs toward +Y and bends 45 degrees toward +X.
pipe_mouth: starts at y = 0 at the end of a pipe whose floor is at z = 0 and opens over 8 m toward +Y into flat ground.
"""
import math

import kit
import parts
from kit import Vector, clamp, cuts, lerp, linspace, rad

IDS = ["pipe_straight", "pipe_bend", "pipe_mouth", "pipe_window"]
R, T, N = 5.0, 0.5, 96
LEN = 16.0
ZA = R + 0.02                   # axis height of the pieces that lie on the ground
SHOTS = {
    "pipe_straight": dict(views=[(33, 8, 27, (0, 0, 4.9), 34), (0, 1, 21.0, (0, 0, 4.7), 26)], cars=[(0.4, 1.2, 0.05, 0), (-7.4, 5.6, 0, 20)]),
    "pipe_bend": dict(views=[(200, 16, 33, (3.0, 8.0, 0), 36), (180, 1, 14.5, (1.2, 0, -0.4), 22)], cars=[(-1.2, 3.0, -4.88, -8)], ground=-5.5),
    "pipe_mouth": dict(views=[(26, 10, 33, (0, 2.5, 5.0), 34), (180, 2, 11.5, (0, 0, 4.6), 22)], cars=[(2.4, 5.6, 0.02, 172)], ground=0.0),
    "pipe_window": dict(views=[(40, 22, 28, (0, 0, 4.7), 32), (0, -9, 17.0, (0, 0, 5.4), 22)], cars=[(-0.2, -1.0, 9.6, 0, 34, 0), (7.6, 4.4, 0, -10)]),
}


class Sec:
    """Cross-section: middle o, travel t, right-hand side b."""

    def __init__(s, o, t, run):
        s.o, s.t = Vector(o), Vector(t).normalized()
        s.b = s.t.cross(Vector((0, 0, 1)))
        s.run = run

    def at(s, i, r, along=0.0):
        a = kit.TAU * (i % N) / N - math.pi / 2
        return s.o + s.b * r * math.cos(a) + Vector((0, 0, r * math.sin(a))) + s.t * along


def tube(v, c, secs, col=None, skip=None, caps=(True, True), inner="concrete_dirty", outer="concrete"):
    """Pipe over the sections; skip(i, k) leaves out cells (k counts round from the bottom)."""
    for g in (v, c):
        S = secs if (g is v or col is None) else [secs[i] for i in col]
        with g.part(b=0.4):
            for i, (p, q) in enumerate(zip(S, S[1:])):
                for k in range(N):
                    if skip and skip(i, k):
                        continue
                    for r, m, sg in ((R, inner, -1), (R + T, outer, 1)):
                        f = [p.at(k, r), q.at(k, r), q.at(k + 1, r), p.at(k + 1, r)]
                        u0, u1 = kit.TAU * k / N * r, kit.TAU * (k + 1) / N * r
                        mid = (f[0] + f[2]) / 2
                        g.face(f, m, [(u0, p.run), (u0, q.run), (u1, q.run), (u1, p.run)], smooth=True, out=(mid - (p.o + q.o) / 2) * sg)
            for s_, sg, on in ((S[0], -1, caps[0]), (S[-1], 1, caps[1])):
                if not on:
                    continue
                for k in range(N):
                    g.face([s_.at(k, R), s_.at(k + 1, R), s_.at(k + 1, R + T), s_.at(k, R + T)], outer, out=s_.t * sg, wear=0.55)


def joint(v, s, r, w=0.03, mat="iron_dark", h=0.004, gaps=None):
    """Dark line round the pipe, on the inside if r is the inner radius."""
    q = r + (h if r > R + 0.1 else -h)
    with v.part(b=0.5):
        for k in range(N):
            if gaps and gaps(k):
                continue
            f = [s.at(k, q, -w / 2), s.at(k + 1, q, -w / 2), s.at(k + 1, q, w / 2), s.at(k, q, w / 2)]
            v.face(f, mat, smooth=True, out=((f[0] + f[2]) / 2 - s.o) * (1 if q > R + 0.1 else -1), dirt=0.6)


def on_wall(v, s, name, k0, k1, y0, y1, r, n=8, flip=False):
    """Picture on the round wall between the corners k0 and k1 and the distances y0..y1 along the pipe."""
    q = r + (0.008 if r > R + 0.1 else -0.008)
    with v.part():
        for i in range(k0, k1):
            for j in range(n):
                a, b = y0 + (y1 - y0) * j / n, y0 + (y1 - y0) * (j + 1) / n
                f = [s.at(i, q, a), s.at(i, q, b), s.at(i + 1, q, b), s.at(i + 1, q, a)]
                t0, t1 = (i - k0) / (k1 - k0), (i + 1 - k0) / (k1 - k0)
                u0, u1 = (1 - j / n, 1 - (j + 1) / n) if flip else (j / n, (j + 1) / n)
                v.face(f, "sign_" + name, [(u0, t0), (u1, t0), (u1, t1), (u0, t1)], smooth=True, out=((f[0] + f[2]) / 2 - s.at(i, 0.0, (a + b) / 2)) * (1 if r > R + 0.1 else -1))


def cracks(v, s, r, items):
    """Cracks given as (corner0, y0, corner1, y1, amount, seed)."""
    for k0, y0, k1, y1, am, sd in items:
        L = parts.crack_line((k0, y0, 0), (k1, y1, 0), am * 0.42, 26, sd)
        pts, nor = [], []
        for q in L:
            a = kit.TAU * q.x / N - math.pi / 2
            n = s.b * math.cos(a) + Vector((0, 0, math.sin(a)))
            pts.append(s.o + n * r + s.t * q.y)
            nor.append(n if r > R + 0.1 else -n)
        parts.crack(v, pts, nor, 0.03, 0.005)


def wet(v, s, L, rng):
    """Old high-water mark and dirt on the floor."""
    for y in linspace(-L / 2, L / 2, 7):
        o = s.o + s.t * y
        v.stain((o.x, o.y, o.z - R), (2.7, 2.0, 1.0), rng.uniform(0.3, 0.5))
    for k in range(9):
        a, y = rng.uniform(0.6, 5.6), rng.uniform(-L / 2, L / 2)
        o = s.o + s.t * y
        v.stain((o.x + s.b.x * R * math.sin(a), o.y + s.b.y * R * math.sin(a), o.z - R * math.cos(a)), (1.6, 0.9, 1.6), rng.uniform(0.12, 0.35))


def chocks(vc, y):
    for sg in (-1, 1):
        vc.box(1.15, 1.5, 1.2, (sg * 3.42, y, -0.5), "concrete_dirty", base=True, c=0.04, step=0.7, taper=(0.85, 0.9))


def straight():
    s = kit.Structure("pipe_straight", seed=171, reach=3.2, rise=0.5)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    secs = [Sec((0, y, ZA), (0, 1, 0), y) for y in linspace(-LEN / 2, LEN / 2, 9)]
    tube(v, c, secs, range(0, 9, 2))
    mid = secs[4]
    for i in (2, 4, 6):
        joint(v, secs[i], R, 0.035)
        joint(v, secs[i], R + T, 0.05)
    cracks(v, mid, R, [(6, -7.9, 22, -3.0, 1.0, 3), (70, 7.9, 60, 2.6, 0.9, 5), (40, -4, 52, 1.5, 1.0, 8)])
    cracks(v, mid, R + T, [(30, 7.9, 44, 1.0, 1.0, 13), (60, -7.9, 52, -2.0, 1.0, 15), (24, -1, 30, 3.5, 0.8, 17)])
    on_wall(v, mid, "graffiti", 17, 30, -1.9, 4.5, R + T, 8, flip=False)
    wet(v, mid, LEN, rng)
    chocks(vc, -5.0)
    chocks(vc, 5.2)
    lifting(v, mid, (-6.9, 6.9))
    for k in range(7):
        sg = rng.choice((-1, 1))
        v.chunk(rng.uniform(0.07, 0.2), (sg * rng.uniform(3.0, 5.6), sg * rng.uniform(7.6, 8.7), 0.05), "concrete_dirty", seed=k)
    return s


def lifting(v, s, ys):
    """Rusty lifting eyes cast into the crown."""
    for y in ys:
        for k in (44, 52):
            a, b = s.at(k, R + T - 0.03, y - 0.09), s.at(k, R + T - 0.03, y + 0.09)
            n = (a - s.at(k, 0, y - 0.09)).normalized()
            v.tube([a, a + n * 0.1, (a + b) / 2 + n * 0.16, b + n * 0.1, b], 0.018, 5, "metal_rust")


def bend():
    s = kit.Structure("pipe_bend", seed=173, reach=3.2, rise=0.5, ground=-R - T)
    v, c = s.v, s.c
    rng = v.rng
    RC, n = 24.0, 20
    secs = []
    for i in range(n + 1):
        a = rad(45.0) * i / n
        secs.append(Sec((RC * (1 - math.cos(a)), RC * math.sin(a), 0), (math.sin(a), math.cos(a), 0), RC * a))
    tube(v, c, secs)
    for i in (5, 10, 15):
        joint(v, secs[i], R, 0.035)
        joint(v, secs[i], R + T, 0.05)
    for i in range(0, n + 1, 2):
        o = secs[i].o
        v.stain((o.x, o.y, -R), (2.7, 1.8, 1.0), rng.uniform(0.3, 0.5))
    cracks(v, secs[2], R, [(8, -2.0, 24, 2.0, 1.0, 21), (72, -1.5, 60, 2.4, 0.8, 22)])
    cracks(v, secs[16], R, [(80, -2.0, 66, 1.2, 1.0, 25)])
    cracks(v, secs[4], R + T, [(28, -3.0, 40, 1.6, 1.0, 26), (66, -2.0, 54, 1.8, 0.9, 28)])
    lifting(v, secs[2], (0.0,))
    lifting(v, secs[17], (0.0,))
    e = secs[-1]
    kit.write_json("pipe_bend", {"about": "Middle of the end face, the direction the pipe runs there and the yaw for the next piece, Godot axes. The start face is at the origin and looks to +Z.",
                                 "exit": kit.godot(e.o), "direction": kit.godot(e.t), "yaw_deg": -45.0, "centre_radius": RC, "angle_deg": 45.0, "inner_radius": R, "wall": T})
    zs = {"pipe_straight": ((0, -LEN / 2, ZA), (0, LEN / 2, ZA), (0, 1, 0)), "pipe_window": ((0, -LEN / 2, ZA), (0, LEN / 2, ZA), (0, 1, 0)), "pipe_bend": ((0, 0, 0), tuple(e.o), tuple(e.t)),
          "pipe_mouth": ((0, 0, R), None, (0, 1, 0))}
    kit.write_json("pipes", {"about": "Where the pieces connect: middle of the pipe axis on the face looking back (start) and on the face in front (end), Godot axes. Join pieces so that end and start fall together.",
                             "inner_radius": R, "wall": T, "corners": N,
                             "pieces": {k: {"start": kit.godot(a), "end": kit.godot(b) if b else None, "end_direction": kit.godot(d)} for k, (a, b, d) in zs.items()}})
    return s


RM = R + T / 2


def window():
    s = kit.Structure("pipe_window", seed=177, reach=3.2, rise=0.5)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    ys = linspace(-LEN / 2, LEN / 2, 17)
    secs = [Sec((0, y, ZA), (0, 1, 0), y) for y in ys]
    H, J = 18, (2, 14)              # patch round the hole: corners each side of the crown, rows
    top = N // 2
    inp = lambda i, k: J[0] <= i < J[1] and top - H <= k < top + H
    tube(v, c, secs, None, inp)
    st = kit.TAU / N * RM
    # crown unrolled: x = way round at the middle of the wall, y along the pipe, z = distance from the middle of the wall
    def roll(p):
        a = p[0] / RM
        q = RM + p[2]
        return Vector((q * math.sin(a), p[1], ZA + q * math.cos(a)))
    y0, y1 = ys[J[0]], ys[J[1]]
    X = [st * k for k in range(-H, H + 1)]
    O = [(x, y0) for x in X] + [(X[-1], y) for y in ys[J[0] + 1:J[1]]] + [(x, y1) for x in reversed(X)] + [(X[0], y) for y in reversed(ys[J[0] + 1:J[1]])]
    hole = kit.dens(kit.ccw(kit.blob(0.15, 0.1, 3.75, 4.55, 24, 30, 0.42)), 0.5)
    nor = kit.offset(hole, 1.0)
    hole = [(p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k) for p, q, k in ((a, b, rng.uniform(-0.11, 0.13)) for a, b in zip(hole, nor))]
    n = len(hole)
    nor = kit.offset(hole, 1.0)
    dr = [(hole[i][0] - nor[i][0], hole[i][1] - nor[i][1]) for i in range(n)]       # from the opening into the concrete
    for g in (v, c):
        with g.warp(roll), g.part(b=0.4):
            for h, m, dn in ((-T / 2, "concrete_dirty", True), (T / 2, "concrete", False)):
                rr = RM + h
                g.region(O, [hole], m, 0.5, height=lambda x, y: h, down=dn, smooth=True, seed=3, uv=lambda x, y: (x * rr / RM + math.pi * rr, y))
            hs = [-T / 2, -0.1, 0.06, T / 2] if g is v else [-T / 2, T / 2]
            grid = []
            for k, h in enumerate(hs):
                row = []
                for i in range(n):
                    q = rng.uniform(-0.16, 0.05) if 0 < k < len(hs) - 1 else 0.0
                    row.append((hole[i][0] + dr[i][0] * q, hole[i][1] + dr[i][1] * q, h))
                grid.append(row)
            for i in range(n):
                j = (i + 1) % n
                for k in range(len(hs) - 1):
                    g.face([grid[k][i], grid[k][j], grid[k + 1][j], grid[k + 1][i]], "concrete_dirty", wear=0.75, out=(-dr[i][0], -dr[i][1], 0))
    # steel looking out of the break
    with v.warp(roll):
        for i in range(0, n, 1):
            if rng.random() < 0.58:
                continue
            p = Vector((hole[i][0], hole[i][1], rng.choice((-0.1, 0.08))))
            d = Vector((-dr[i][0], -dr[i][1], 0)).normalized()
            along = abs(d.y) > 0.7
            d = (d + Vector((0, 0, rng.uniform(-0.5, 0.6)))).normalized()
            v.rebar(p - d * 0.05, d, rng.uniform(0.35, 1.3) * (1.25 if along else 0.85), rng.uniform(0.2, 1.0), 0.027, "metal_rust", seed=i, seg=3)
    gap = lambda k: top - H <= (k % N) < top + H
    for i in (4, 8, 12):
        joint(v, secs[i], R, 0.035, gaps=gap)
        joint(v, secs[i], R + T, 0.05, gaps=gap)
    mid = secs[8]
    cracks(v, mid, R + T, [(36, 3.0, 24, 7.6, 1.0, 31), (62, -3.4, 74, -7.6, 1.1, 33), (33, -1.0, 20, -3.2, 1.0, 35), (64, 2.0, 76, 3.0, 1.0, 37)])
    cracks(v, mid, R, [(34, 4.0, 18, 7.8, 1.0, 41), (66, -2.0, 80, -6.6, 1.0, 43)])
    wet(v, mid, LEN, rng)
    chocks(vc, -5.0)
    chocks(vc, 5.2)
    lifting(v, mid, (-7.3, 7.3))
    # what fell in, and what slid off
    for k in range(22):
        a = rng.uniform(-0.62, 0.62)
        y = rng.uniform(-4.5, 4.5)
        r = rng.uniform(0.04, 0.12) if abs(a) < 0.35 else rng.uniform(0.07, 0.2)
        v.chunk(r, (R * math.sin(a), y, ZA - R * math.cos(a) + r * 0.3), "concrete_dirty", seed=k)
    for k in range(13):
        sg = rng.choice((-1, 1))
        v.chunk(rng.uniform(0.09, 0.3), (sg * rng.uniform(4.6, 7.2), rng.uniform(-4.2, 4.2), 0.06), "concrete_dirty", seed=60 + k)
    with vc.at(5.55, 1.2, 0.5, rx=4, ry=52, rz=8):             # one big piece leans on the side
        vc.slab(kit.blob(0, 0, 0.85, 1.25, 19, 11, 0.4), 0.42, "concrete", side="concrete_dirty", step=0.7)
    return s


# ------------------------------------------------------------------------------------------------- the mouth

YH, YE, WE = 2.2, 8.0, 5.2          # headwall, end, half width of the flat floor at the end
NQ, NF = 24, 8


def half(y):
    t = y / YE
    return WE * t * t * (1.5 - 0.5 * t)


def crest(y):
    t = clamp((y - YH) / (YE - YH))
    return lerp(R, 1.2, t ** 1.12)


def lift(y):
    return 0.025 * kit.smooth(0, 1.5, y) - 0.08 * kit.smooth(YE - 0.75, YE, y)


def section(y, closed):
    """[(point, way out of the concrete seen from the inside, run)] from the left lip over the floor to the right lip."""
    w, e = half(y), lift(y)
    top = math.pi if closed else math.acos(clamp((R - crest(y)) / R, -1, 1))
    m = 2 * NQ if closed else NQ
    out = []
    for k in range(m, 0, -1):
        f = top * k / m
        out.append((Vector((-w - R * math.sin(f), y, R - R * math.cos(f) + e)), Vector((-math.sin(f), 0, -math.cos(f))), -w - R * f))
    for k in range(NF + 1):
        x = lerp(-w, w, k / NF)
        out.append((Vector((x, y, e)), Vector((0, 0, -1)), x))
    for k in range(1, m + 1):
        f = top * k / m
        out.append((Vector((w + R * math.sin(f), y, R - R * math.cos(f) + e)), Vector((math.sin(f), 0, -math.cos(f))), w + R * f))
    return out


def mouth():
    s = kit.Structure("pipe_mouth", seed=179, reach=3.2, rise=0.6)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    y1 = linspace(0, YH, 5)
    y2 = linspace(YH, YE, 13)
    TW = 0.42
    for g in (v, c):
        with g.part(b=0.4):
            # closed piece in front of the pipe
            S = [section(y, True) for y in y1]
            for a, b in zip(S, S[1:]):
                n = len(a)
                for k in range(n):              # the last cell closes the crown
                    q = (k + 1) % n
                    for off, m, sg in ((0.0, "concrete_dirty", -1), (T, "concrete", 1)):
                        f = [a[k][0] + a[k][1] * off, b[k][0] + b[k][1] * off, b[q][0] + b[q][1] * off, a[q][0] + a[q][1] * off]
                        if k == n - 1:
                            uv = [(a[k][2], a[k][0].y), (a[k][2], b[k][0].y), (a[k][2] + 2 * half(b[k][0].y), b[k][0].y), (a[k][2] + 2 * half(a[k][0].y), a[k][0].y)]
                        else:
                            uv = [(a[k][2], a[k][0].y), (b[k][2], b[k][0].y), (b[q][2], b[q][0].y), (a[q][2], a[q][0].y)]
                        g.face(f, m, uv, smooth=True, out=(a[k][1] + a[q][1]) * sg)
            for r, sg in ((S[0], -1), (S[-1], 1)):
                for k in range(len(r)):
                    q = (k + 1) % len(r)
                    g.face([r[k][0], r[q][0], r[q][0] + r[q][1] * T, r[k][0] + r[k][1] * T], "concrete", out=(0, sg, 0), wear=0.5)
            # open wings
            S = [section(y, False) for y in y2]
            for a, b in zip(S, S[1:]):
                for k in range(len(a) - 1):
                    for off, m, sg in ((0.0, "concrete_dirty", -1), (TW, "concrete", 1)):
                        f = [a[k][0] + a[k][1] * off, b[k][0] + b[k][1] * off, b[k + 1][0] + b[k + 1][1] * off, a[k + 1][0] + a[k + 1][1] * off]
                        g.face(f, m, [(a[k][2], a[k][0].y), (b[k][2], b[k][0].y), (b[k + 1][2], b[k + 1][0].y), (a[k + 1][2], a[k + 1][0].y)], smooth=True, out=(a[k][1] + a[k + 1][1]) * sg)
                for k, sg in ((0, -1), (-1, 1)):            # lips
                    f = [a[k][0], b[k][0], b[k][0] + b[k][1] * TW, a[k][0] + a[k][1] * TW]
                    g.face(f, "concrete", out=(sg * 0.2, 0, 1), wear=0.8)
            for r, sg in ((S[0], -1), (S[-1], 1)):
                for k in range(len(r) - 1):
                    g.face([r[k][0], r[k + 1][0], r[k + 1][0] + r[k + 1][1] * TW, r[k][0] + r[k][1] * TW], "concrete", out=(0, sg, 0), wear=0.6)
    # cut-off wall below the edge, for places where the ground in front lies lower
    side = [(half(y) + 1.9, y, 0.375 + lift(y) - 0.25) for y in linspace(YH, YE - 0.08, 8)]
    wy = side[-1][1]
    front = [(q, wy, (R - math.sqrt(R * R - max(0.0, abs(q) - half(YE)) ** 2)) - 0.24) for q in linspace(side[-1][0], -side[-1][0], 13)[1:-1]]
    way = side + front + [(-x, y, z) for x, y, z in reversed(side)]
    inn = [(x - 0.35 * (1 if x > 0 else -1), y, z) for x, y, z in side[:-1]] + [(q[0] * 0.95, wy - 0.35, q[2]) for q in [side[-1]] + front + [(-side[-1][0], wy, side[-1][2])]] + [(-(x - 0.35), y, z) for x, y, z in reversed(side[:-1])]
    low = lambda p: (p[0], p[1], -2.0)
    with v.part(), c.part():
        for a, b, d, e in zip(way, way[1:], inn, inn[1:]):
            o = (Vector(a) + Vector(b) - Vector(d) - Vector(e)) / 2
            o.z = 0
            v.face([a, b, low(b), low(a)], "concrete", out=o)
            c.face([a, b, low(b), low(a)], out=o)
            c.face([d, e, low(e), low(d)], out=-o)
            c.face([a, b, e, d], out=(0, 0, 1))
            c.face([low(a), low(b), low(e), low(d)], out=(0, 0, -1))
        for a, d in ((way[0], inn[0]), (way[-1], inn[-1])):
            c.face([a, d, low(d), low(a)], out=(0, -1, 0))
    # headwall
    X, Z, TH = 9.2, 12.0, 0.7
    w, e = half(YH), lift(YH)
    r = R + T / 2
    hole = [(w + r * math.sin(f), -(R + e - r * math.cos(f))) for f in linspace(0, math.pi, 41)] + [(-w - r * math.sin(f), -(R + e - r * math.cos(f))) for f in linspace(math.pi, 0, 41)]
    for g in (v, c):
        with g.at(0, YH - 0.05, 0, rx=-90):
            g.slab([(-X, 2.0), (-X, -Z), (X, -Z), (X, 2.0)], TH, "concrete_panel", holes=[hole], step=0.9, c=0.0)
    for a, b in ((-X - 0.08, -3.4), (-3.38, 3.1), (3.12, X + 0.08)):
        vc.box(b - a, TH + 0.24, 0.24, ((a + b) / 2, YH - 0.05 - TH / 2, Z + 0.12), "concrete", c=0.025, step=0.9)
    # expansion joints and cracks on what is driven on
    for y in (YH + 0.02, 4.1, 6.05):
        a, b = section(y - 0.018, y < YH), section(y + 0.018, False)
        if len(a) != len(b):
            a = section(y - 0.018, False)
        with v.part(b=0.5):
            for k in range(len(a) - 1):
                h = 0.004
                v.face([a[k][0] - a[k][1] * h, b[k][0] - b[k][1] * h, b[k + 1][0] - b[k + 1][1] * h, a[k + 1][0] - a[k + 1][1] * h], "iron_dark", smooth=True, out=-(a[k][1] + a[k + 1][1]), dirt=0.6)
    for (x0, a0), (x1, a1), sd in (((-1.8, 2.6), (-3.9, 7.6), 3), ((2.6, 3.0), (0.9, 7.5), 5), ((3.1, 6.2), (5.4, 7.4), 9)):
        parts.crack(v, [Vector((q.x, q.y, lift(q.y))) for q in parts.crack_line((x0, a0, 0), (x1, a1, 0), 0.16, 12, sd)], (0, 0, 1), 0.03, 0.006)
    # letters, the water gauge
    with v.facing((0, YH - 0.05, 0), (0, 1)):
        v.sign("storm", 6.0, 0.996, 0.007, 10.82, nx=4)
        v.box(0.74, 0.03, 4.74, (-7.05, 0.02, 7.75), "metal_dark_rust", c=0.008, step=1.2)
        v.sign("gauge", 0.68, 4.64, 0.037, 5.43, x=-7.05, nx=1, nz=5)
        for z in (5.6, 7.7, 9.9):
            for x in (-7.3, -6.8):
                v.bolt((x, 0.04, z), (0, 1, 0), 0.022, 0.014, "metal_dark_rust")
        for q in range(9):                    # rust and lime running from the coping
            v.stain((rng.uniform(-9, 9), 0, rng.uniform(10.9, 12.0)), (0.5, 0.5, 1.7), rng.uniform(0.15, 0.4))
    # stumps of the grating that kept children out
    for q in range(-5, 6):
        x = q * 0.78 + rng.uniform(-0.05, 0.05)
        dz = math.sqrt(max(0.0, (R + 0.12) ** 2 - max(0.0, abs(x) - w) ** 2))
        p = Vector((x, YH + 0.03, R + e + dz + 0.1))
        if q in (-3, 1):
            continue
        L = rng.uniform(0.16, 0.34)
        v.tube([p + Vector((0, 0, 0.1)), p, p + Vector((rng.uniform(-0.05, 0.05), rng.uniform(0.02, 0.2), -L))], 0.022, 5, "metal_rust")
    # railing on top
    zt = Z + 0.24
    yy = YH - 0.05 - TH / 2
    px = linspace(-X + 0.25, X - 0.25, 9)
    for k, x in enumerate(px):
        lean = (0.0, 0.0) if k not in (5, 6) else (0.35 if k == 5 else 0.62, 0.12)
        v.tube([(x, yy, zt - 0.02), (x + lean[1], yy + lean[0], zt + 1.0 - lean[0] * 0.3)], 0.028, 6, "metal_yellow_rust")
        if k < 8 and k != 2:
            n_ = (0.0, 0.0) if k + 1 not in (5, 6) else (0.35 if k + 1 == 5 else 0.62, 0.12)
            for t in ((0.52, 1.0) if k != 6 else (1.0,)):
                a = Vector((x + lean[1] * t, yy + lean[0] * t, zt + t * (1.0 - lean[0] * 0.3)))
                b = Vector((px[k + 1] + n_[1] * t, yy + n_[0] * t, zt + t * (1.0 - n_[0] * 0.3)))
                v.tube([a, (a + b) / 2 - Vector((0, 0, 0.02 + 0.1 * lean[0])), b], 0.024, 6, "metal_yellow_rust", caps=False)
    for y in linspace(0, YE, 5):
        v.stain((0, y, 0), (2.8 + half(y) * 0.6, 1.7, 0.9), rng.uniform(0.3, 0.45))
    for k in range(10):
        y, t = rng.uniform(5.5, 7.4), rng.uniform(0.5, 1.9)
        v.chunk(rng.uniform(0.05, 0.14), (rng.choice((-1, 1)) * (half(y) + t), y, R - math.sqrt(R * R - t * t) + lift(y)), "concrete_dirty", seed=k, rest=0.4)
    return s


def BUILD(i):
    return {"pipe_straight": straight, "pipe_bend": bend, "pipe_mouth": mouth, "pipe_window": window}[i]()
