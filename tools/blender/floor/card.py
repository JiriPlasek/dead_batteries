"""Cardboard: the poster tube, whole and trodden on, and the pizza box of Unit 9 with its lid thrown back."""
import math

import atlas
import fk
import kit
import lines
from fk import Fr, M, UP, Vector, lerp, linspace, rad

IDS = ["tube", "tube_crushed", "pizza_box"]
SHOTS = {}
RI, WALL = 4.5, 0.3
LEN, LIPS = 22.0, 4.5           # half length of the round part, length of the flattened lips in front


def rows(step):
    """Places along the tube; the lips get closer steps."""
    a = [-(LEN + LIPS) + LIPS * i / 8 for i in range(8)]
    return a + kit.cuts(-LEN, LEN, step) + [-q for q in reversed(a)]


class Tube:
    """The middle line of the wall as a strip of cardboard: how it is rolled up at each place."""

    def __init__(s, crushed=False):
        s.crushed = crushed

    def roll(s, y):
        """(curvature of the strip, half its width as an angle on the round tube, height of its lowest inside point)"""
        q = kit.smoother((LEN + LIPS - abs(y)) / LIPS)                 # 0 at the outer end of a lip, 1 where the tube is round
        k = q / RI
        psi = 180.0                 # torn open: all columns of the mesh move together on what is left
        if s.crushed and y > 9.0:
            psi = lerp(180.0, 88.0, kit.smooth(9.0, 16.5, y)) + 5.0 * math.sin(y * 1.7) * kit.smooth(9.5, 12.0, y) * (1 - kit.smooth(LEN - 2, LEN + 1, y))
            psi = lerp(psi, 75.0, kit.smooth(LEN - 1.0, LEN + 2.0, y))
        z = lerp(0.07, WALL, kit.smooth(0.0, 1.0, (LEN + LIPS - abs(y)) / (LIPS * 0.8)))
        return k, psi, z

    def at(s, y, u, r=0.0):
        """Point of the wall: u = way round from the lowest line in metres of the inside, r = how far outside the inner face."""
        k, _, z = s.roll(y)
        if k < 1e-4:
            x, h, nx, nz = u, 0.0, 0.0, 1.0
        else:
            a = u * k
            x, h = math.sin(a) / k, (1 - math.cos(a)) / k
            nx, nz = -math.sin(a), math.cos(a)
        t = WALL if abs(y) <= LEN else lerp(0.05, WALL, kit.smooth(0, 0.8, (LEN + LIPS - abs(y)) / LIPS))
        p = Vector((x, y, z + h)) - Vector((nx, 0, nz)) * (r / WALL * t)
        if s.crushed:
            p = s.dent(p)
        if r > 0:
            p.z = max(p.z, 0.0)
        return p

    def dent(s, p):
        """Somebody stood on it: flat and wide in the middle, the crown pushed in."""
        w = math.exp(-((p.y + 2.0) / 5.0) ** 2)
        if w < 1e-3:
            return p
        ax = RI + WALL
        x, z = p.x, p.z
        t = kit.smooth(0.15, 1.0, z / (2 * ax))
        z -= w * 3.6 * t * (0.55 + 0.45 * math.exp(-(x / 2.6) ** 2))
        x *= 1 + w * 0.18 * (1 - abs(z / ax - 0.75) * 0.5)
        # it lies on more of its belly
        z = z - w * 0.10 * kit.smooth(2.5, 5.0, abs(x)) * (z < 2.5)
        return Vector((x, p.y + w * 0.25 * math.sin(x * 0.8) * t, max(z, 0.0)))


COLS, LIPC = 48, 10             # pieces round the tube; the lips are as wide as LIPC of them on each side of the lowest line
AROUND = 2 * math.pi * RI


def kraft(u, y):
    """Place on the sheet of the wound wall: laid twice round the tube, 12.8 m along it."""
    return u / AROUND * 2, y / 12.8


def tube(p, crushed):
    T = Tube(crushed)
    n = COLS
    half = math.pi * RI
    for g in (p.v, p.c):
        ys = rows(1.6 if g is p.v else 44.0)
        if crushed:
            ys = sorted(set(ys) | set(linspace(-15, -9, 4)) | set(linspace(-9, 5, 15 if g is p.v else 12)) | set(linspace(5, 9, 3)) | set(linspace(9, 18, 13 if g is p.v else 10)) | {20.0})
        psi = [T.roll(y)[1] / 180.0 for y in ys]
        U = [[half * q * (2 * k / n - 1) for k in range(n + 1)] for q in psi]
        I = [[T.at(y, u, 0.0) for u in us] for y, us in zip(ys, U)]
        O = [[T.at(y, u, WALL) for u in us] for y, us in zip(ys, U)]
        ring = [q > 0.999 for q in psi]
        lined = Poster(ys, U) if g is p.v and not crushed else None

        def alive(i, k):
            """Is there cardboard between the rows i, i + 1 and the columns k, k + 1?"""
            if i < 0 or i >= len(ys) - 1 or k < 0 or k >= n:
                return False
            out = ys[i] < -LEN - 1e-6 or (ys[i + 1] > LEN + 1e-6 and not crushed)
            return not out or n // 2 - LIPC <= k < n // 2 + LIPC
        with g.part(b=0.5):
            for i in range(len(ys) - 1):
                for k in range(n):
                    if not alive(i, k):
                        continue
                    q = [(i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k)]
                    uv = [kraft(U[a][b], ys[a]) for a, b in q]
                    a, b, c, d = (O[x][y] for x, y in q)
                    g.face([c, b, a], M("tube"), [uv[2], uv[1], uv[0]], smooth=True)
                    g.face([d, c, a], M("tube"), [uv[3], uv[2], uv[0]], smooth=True)
                    a, b, c, d = (I[x][y] for x, y in q)
                    m = M("tube")
                    if lined and lined.glued(i, k):
                        m, uv = M("poster"), [lined.uv(U[a_][b_], ys[a_]) for a_, b_ in q]
                    g.face([a, b, c], m, uv[:3], smooth=True)
                    g.face([a, c, d], m, [uv[0], uv[2], uv[3]], smooth=True)
                    joined = ring[i] and ring[i + 1]
                    for di, dk, (e, f) in ((-1, 0, (0, 1)), (0, 1, (1, 2)), (1, 0, (2, 3)), (0, -1, (3, 0))):
                        if alive(i + di, k + dk) or (dk and joined and k + dk in (-1, n)):
                            continue
                        (x0, y0), (x1, y1) = q[e], q[f]
                        s0, s1 = (U[x0][y0], U[x1][y1]) if di else (ys[x0], ys[x1])
                        lo, hi = 0.36, 0.60          # as many layers as fit into five millimetres
                        g.face([I[x1][y1], I[x0][y0], O[x0][y0], O[x1][y1]], M("bits"),
                               [fk.strip("pages2", s1, hi, 16.0), fk.strip("pages2", s0, hi, 16.0), fk.strip("pages2", s0, lo, 16.0), fk.strip("pages2", s1, lo, 16.0)], wear=0.5)
    if lined_with(p, T, crushed):
        return
    # somebody knew, and said so beforehand
    k = RI / (RI + WALL)
    label(p.v, T, -2.6, 8.4, 15.8, 3.0 * k, "bend", (27, 6), turned=True, lift=0.05)
    torn(p.v, T)


def lined_with(p, T, crushed):
    """The whole tube: its poster's loose edges, the address."""
    if crushed:
        return False
    v = p.v
    ys = rows(1.6)
    half = math.pi * RI
    U = [[half * (2 * k / COLS - 1) for k in range(COLS + 1)] for _ in ys]
    q = Poster(ys, U)
    with v.part(b=0.5):
        for i in range(q.i0, q.i1):
            for k in range(q.k0, q.k1):
                if q.glued(i, k):
                    continue
                # finer where it curls
                nu, nv = (3 if k in (q.k0, q.k1 - 1) else 1), (3 if i in (q.i0, q.i1 - 1) else 1)
                P = {(a, b): (lerp(U[0][k], U[0][k + 1], a / nu), lerp(ys[i], ys[i + 1], b / nv)) for a in range(nu + 1) for b in range(nv + 1)}
                for a in range(nu):
                    for b in range(nv):
                        c = [P[a, b], P[a + 1, b], P[a + 1, b + 1], P[a, b + 1]]
                        v.face([T.at(y, u, -q.lift(u, y)) for u, y in c], M("poster"), [q.uv(u, y) for u, y in c], smooth=True)
    label(v, T, -9.5, 9.6, 9.0, 4.9 * RI / (RI + WALL), "address", (7, 6), lift=0.03)
    return True


class Poster:
    """It covers the inside but for a gap at the crown. Nearly all of it lies on the wall and is the wall; its border stands off."""

    def __init__(s, ys, U):
        s.k0, s.k1 = 1, COLS - 1
        s.i0 = min(i for i, y in enumerate(ys) if y > -19.2)
        s.i1 = max(i for i, y in enumerate(ys) if y < 19.2)
        s.half, s.y0, s.y1 = U[0][s.k1], ys[s.i0], ys[s.i1]

    def glued(s, i, k):
        return s.i0 < i < s.i1 - 1 and s.k0 + 2 <= k < s.k1 - 2

    def uv(s, u, y):
        return 0.5 + u / s.half / 2 * 0.998, 0.5 + (y - (s.y0 + s.y1) / 2) / (s.y1 - s.y0) * 0.998

    def lift(s, u, y):
        """Off the wall: the long edges hang into the tube, the ends only where nobody drives."""
        a = (s.half - abs(u)) / 1.77          # 0 at the edge, 1 where it is glued
        b = min(y - s.y0, s.y1 - y) / 1.571
        side = 0.34 + 0.20 * math.sin(y * 0.41 + (1 if u > 0 else 2.6)) + 0.08 * math.sin(y * 1.3)
        up = kit.smooth(4.5, 8.0, abs(u))
        q = side * max(0.0, 1 - a) ** 1.7 + (0.10 + 0.07 * math.sin(u * 1.1)) * up * max(0.0, 1 - b) ** 1.6
        return q + 0.012 * min(1.0, max(0.0, 1 - min(a, b)) * 4)


def label(g, T, y, u, w, h, name, n, turned=False, lift=0.03):
    """Paper stuck to the outside, w along the tube and h round it, upright for somebody who stands beside it at +X."""
    x0, y0, x1, y1 = atlas.BITS[name]

    def place(a, b):
        if turned:                  # its writing reads up the sheet
            return atlas.uv(lerp(x0 + 1, x1 - 1, 1 - b), lerp(y1 - 1, y0 + 1, a))
        return atlas.uv(lerp(x0 + 1, x1 - 1, a), lerp(y1 - 1, y0 + 1, b))
    fk.sheet(g, lambda a, b: T.at(y + (a - 0.5) * w, u + (b - 0.5) * h, WALL + lift / max(0.2, 1.0)), linspace(0, 1, n[0]), linspace(0, 1, n[1]), M("bits"), place, 0.02, lower=False, wear=0.7)


def torn(g, T):
    """Layers that came apart where the tube was ripped open: ribbons that remember being round."""
    r = g.rng
    half = math.pi * RI
    for sg, y, L, w, R in ((1, 10.4, 5.0, 0.8, 1.2), (1, 13.8, 3.6, 0.6, 0.8), (1, 17.6, 6.2, 1.0, 1.7), (-1, 11.4, 4.2, 0.7, 0.9), (-1, 15.2, 6.6, 0.9, 1.5), (-1, 19.6, 3.4, 0.7, 0.7), (1, 21.4, 2.6, 0.5, 0.6)):
        def edge(q, r_):
            return T.at(q, sg * half * T.roll(q)[1] / 180.0, r_)
        a, b = edge(y - w / 2, WALL * 0.6), edge(y + w / 2, WALL * 0.6)
        out = (edge(y, 0.0) - T.at(y, sg * (half * T.roll(y)[1] / 180.0 - 0.3), 0.0)).normalized()
        nrm = (edge(y, WALL) - edge(y, 0.0)).normalized() * r.choice((1, 1, -1))
        m = 9
        ang = [L / R * i / m for i in range(m + 1)]
        side = (b - a).normalized() * r.uniform(0.2, 0.5)
        P = [[q + out * (R * math.sin(t)) + nrm * (R * (1 - math.cos(t)) * (1 - 0.25 * t / ang[-1])) + side * (t / ang[-1]) * L * 0.4 for q in (a, b.lerp(a, 0.5 * i / m))] for i, t in enumerate(ang)]
        with g.part():
            for i in range(m):
                f = [P[i][0], P[i][1], P[i + 1][1], P[i + 1][0]]
                for q in f:
                    q.z = max(q.z, 0.03)
                s0, s1 = L * i / m, L * (i + 1) / m
                g.face(f, M("tube"), [kraft(5 + y, s0), kraft(5 + y + w, s0), kraft(5 + y + w, s1), kraft(5 + y, s1)], smooth=True, wear=0.3)


HX = 10.5
HINGE = 21.0                    # where the bottom ends and the lid begins to rise, measured from the front edge


def pizza(p):
    v, c = p.v, p.c
    ln = lines.PIZZA
    fr = fk.frames(ln, 1.0, 2.5, y0=-22.0, z0=lines.CARD)
    i = min(range(len(fr)), key=lambda k: abs(fr[k].s - HINGE))
    ws = linspace(-HX, HX, 12)
    fk.cardboard(v, fr[:i + 1], HX, lines.CARD, ws, "pizza1", (0, 0, 2048, 2048), wave="sides", b=0.5)
    x0, y0, x1, y1 = atlas.FOOD["top"]
    S = ln.S
    # closed, its print stands upright for whoever sits in front of the box: so its head is at the hinge
    fk.cardboard(v, fr[i:], HX, lines.CARD, ws, "pizza2", atlas.PIZZA2["lid"], wave="sides", under="food", b=0.5,
                 back=lambda w, s: atlas.uv(lerp(x0, x1, w / (2 * HX) + 0.5), lerp(y1, y0, min(1.0, (S - s) / 21.0))))
    fk.solid(c, fr, lambda i, f, d: fk.band(HX, 0.28, [-HX + 0.1, 0.0, HX - 0.1], seg=0, drop=d))
    import player
    player.fill(c, [f for f in fr if f.s > HINGE - 0.5], HX - 0.2, 1.5, 0.26)
    fk.check_foot("pizza", ln)
    # front wall lies flat before the box
    lie = [Fr((0, y, lines.CARD - 0.03), (0, 1, 0), UP, y) for y in (-24.4, -23.6, -22.8, -21.9)]
    fk.cardboard(v, lie, HX - 0.25, 0.17, linspace(-HX + 0.25, HX - 0.25, 7), wave="sides", b=0.45, s0=3.0)
    fk.loft(c, lie, lambda i, f: fk.band(HX - 0.25, 0.2, 1, seg=0))
    fk.wedge(c, lie[0], HX - 0.25, 0.17)
    # side walls of the tray, and flaps of the lid as rails
    for sg in (-1, 1):
        for g in (v, c):
            t = 0.2 if g is v else 0.35
            q = [f for f in fr if f.s <= HINGE + 0.01]
            wall(g, q, sg, lambda f: rail(sg, 0.0, 2.6, t, 0.12), True)
            q = [f for f in fr if f.s >= 25.0]
            wall(g, q, sg, lambda f: rail(sg, 0.0, 2.0 * kit.smooth(24.0, 26.0, f.s), t, 0.35), False)
    # last slice, right of the way
    slice_(p, 5.2, -12.6)
    # what holds the lid up: a sawn-off end of the table
    f = min(fr, key=lambda q: abs(q.p.y - 15.5))
    h = f.at(0, -0.25).z
    n = len(v.F)
    p.vc.box(6.0, 3.0, h - 0.55, (-2.0, 15.5, 0), M("wood"), c=0.15, base=True, step=2.0)
    fk.grained(v, n, 0, (-5.0, 14.0, 0.0), (1.0, 17.0, h - 0.55), side="face", off=2.0)


def wall(g, fr, sg, sec, printed):
    """A flap that stands up at the edge: kraft inside, the maker's name outside, waves on its edge."""
    x0, y0, x1, y1 = atlas.PIZZA2["wall"]
    edge, outer = (2, 1) if sg > 0 else (0, 1)
    S = [sec(f) for f in fr]
    s0, s1 = fr[0].s, fr[-1].s

    def uv(i, j, f):
        w, h = S[i][j % 4]
        s = fr[i].s
        if f == edge:
            up = j % 4 in ((2,) if sg > 0 else (1,))
            return fk.strip("flute", 1.7 + s, 1.0 if up else 0.0, 6.4)
        if f == outer and printed:
            k = (s - s0) / (s1 - s0)
            return atlas.uv(lerp(x0 + 1, x1 - 1, h / 2.6), lerp(y0 + 1, y1 - 1, k if sg > 0 else 1 - k))
        return h + 5.0 + 4 * sg, s
    m = [M("card")] * 4
    m[edge] = M("bits")
    if printed:
        m[outer] = M("pizza2")
    with g.part(b=0.5):
        fk.loft(g, fr, lambda i, f: S[i], lambda j: m[j], wear=lambda j: 0.5 if j == edge else 0.0, uv=uv, capmat=M("bits"),
                capuv=lambda w, h: fk.strip("flute", h, 0.0 if abs(w) > HX else 1.0, 6.4))


def rail(sg, h0, h1, t, lean):
    """Section of an upright flap at the edge of the sheet."""
    a, b = HX - 0.02, HX - 0.02 + lean
    q = [(a - t, h0 - 0.05), (a, h0 - 0.05), (b, max(h1, 0.08)), (b - t, max(h1, 0.08))]
    return q if sg > 0 else [(-x, h) for x, h in reversed(q)]


def slice_(p, x, y):
    """A slice of pizza: tip toward the front, crust at the back."""
    L, half = 9.0, rad(22)

    def top(r, a):
        k = r / L
        z = 0.42 + 0.10 * math.sin(a * 9 + r) + 0.07 * math.sin(r * 2.1) if k < 0.86 else 0.42 + 0.75 * math.sin(math.pi * min(1, (k - 0.86) / 0.14)) ** 0.6
        z *= kit.smooth(0.0, 0.07, k)
        z *= 1 - 0.55 * kit.smooth(0.86, 1.0, abs(a) / half)
        return z

    def at(k, q):
        return (math.sin(q * half) * k * L, -L / 2 + k * L * math.cos(q * half), max(0.03, top(k * L, q * half)))
    with p.c.at(x, y - 1.0, lines.CARD - 0.02, rz=8):
        fk.lump(p.c, at, linspace(0.0, 1.0, 9), linspace(-1, 1, 7), M("food"), z0=0.0)
    g = p.v
    x0, y0, x1, y1 = atlas.FOOD["slice"]
    a0, b0, a1, b1 = atlas.FOOD["crumb"]
    ks, qs = [0.004] + linspace(0.05, 0.84, 17) + linspace(0.865, 1.0, 8), linspace(-1, 1, 15)

    def art(k, q):
        return atlas.uv(x0 + 8 + 100 * k * L * math.cos(q * half) * 0.997, (y0 + y1) / 2 + 100 * k * L * math.sin(q * half) * 0.985)

    def cut(k, up):
        return atlas.uv(lerp(a0 + 2, a1 - 2, k), lerp(b1 - 2, b0 + 2, up))
    with g.at(x, y - 1.0, lines.CARD - 0.02, rz=8), g.part(b=0.5):
        for k0, k1 in zip(ks, ks[1:]):
            for q0, q1 in zip(qs, qs[1:]):
                c = [(k0, q0), (k0, q1), (k1, q1), (k1, q0)]
                for t in ((0, 1, 2), (0, 2, 3)):
                    g.face([at(*c[i]) for i in t], M("food"), [art(*c[i]) for i in t], smooth=True, out=(0, 0, 1))
            for q in (-1, 1):
                A, B = at(k0, q), at(k1, q)
                g.face([(A[0], A[1], 0), (B[0], B[1], 0), B, A], M("food"), [cut(k0, 0), cut(k1, 0), cut(k1, 1), cut(k0, 1)], out=(q, -0.4, 0), smooth=True)
        for q0, q1 in zip(qs, qs[1:]):
            A, B = at(1.0, q0), at(1.0, q1)
            g.face([(A[0], A[1], 0), (B[0], B[1], 0), B, A], M("food"), [art(0.93, q0), art(0.93, q1), art(0.985, q1), art(0.985, q0)], out=(0, 1, 0), smooth=True)


def BUILD(sid):
    p = fk.Piece(sid, seed=560 + IDS.index(sid))
    if sid == "pizza_box":
        pizza(p)
    else:
        tube(p, sid == "tube_crushed")
    return p
