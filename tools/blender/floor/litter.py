"""What nineteen years leave on a floor: the small things that a car sends flying, all of them off one sheet (floor_litter) where that is possible.

One file each, origin on the ground in the middle. Their simple collision is only for whoever wants to put one down for good; arena/litter.gd takes
it out. litter.json has size, half width and weight class of each, and a line for Litter.KINDS (written at every build)."""
import json
import math
import os

import atlas
import bits
import fk
import kit
from atlas import GOODS1, GOODS2, LITTER
from bits import disc, fold, place
from fk import M, UP, Vector, lerp, linspace, rad
from kit import smooth, smoother
from power import through

TAU = math.tau
L = M("litter")
PX = 128.0          # of the plain patches: pixels to a metre


# ---------------------------------------------------------------- shapes

def metres(name):
    b = LITTER[name] if isinstance(name, str) else name
    return b, (b[2] - b[0]) / PX, (b[3] - b[1]) / PX


def turned(g, prof, n, name, wear=0.0, dirt=1.0, smooth=True, k=1.0):
    """Off the lathe, covered with a patch that turns back where it ends: flat rings are seen from above, the rest is wound round."""
    b, w, h = metres(name)
    w, h = w * k, h * k
    acc = [0.0]
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        acc.append(acc[-1] + math.hypot(r1 - r0, z1 - z0))
    fw = wear if isinstance(wear, (list, tuple)) else [wear] * (len(prof) - 1)
    rm = max(r for r, _ in prof)
    q = max(1, round(TAU * rm / (2 * w)))
    with g._auto():
        for j in range(len(prof) - 1):
            (r0, z0), (r1, z1) = prof[j], prof[j + 1]
            flat = abs(z1 - z0) < abs(r1 - r0) * 0.7
            for i in range(n):
                P, U = [], []
                for i_, j_ in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                    a = TAU * (i_ % n) / n
                    r, z = prof[j_]
                    P.append((r * math.cos(a), r * math.sin(a), z))
                    U.append(place(b, fold(P[-1][0] / w + 0.5), fold(P[-1][1] / h + 0.5)) if flat else place(b, fold(2 * q * i_ / n), fold(acc[j_] / h + 0.1)))
                g.face(P, L, U, wear=fw[j], smooth=smooth, dirt=dirt)


def lump(g, at, R, name, seed, n=8, m=6, rough=0.18, smooth=True, wear=0.0, dirt=1.0, fn=None, span=(0.0, 0.0, 1.0, 1.0), turn=(0, 0, 0)):
    """Closed lump with half axes R. Its patch goes half round and back, so there is no seam. fn(direction) stretches it."""
    r = kit.random.Random(seed)
    b, _, _ = metres(name)
    q = kit.mat_rot(*turn)
    P = []
    for i in range(m + 1):
        t = math.pi * i / m
        row = []
        k0 = 1 + rough * r.uniform(-0.6, 0.6)
        for j in range(n):
            a = TAU * (j + 0.5 * (i % 2)) / n if rough > 0.05 else TAU * j / n
            d = Vector((math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)))
            k = (k0 if i in (0, m) else 1 + rough * r.uniform(-1, 1)) * (fn(d) if fn else 1.0)
            row.append(Vector(at) + q @ Vector((d.x * R[0], d.y * R[1], d.z * R[2])) * k)
        P.append([row[0]] * n if i in (0, m) else row)
    u = lambda j, i: place(b, lerp(span[0], span[2], fold(2 * j / n)), lerp(span[1], span[3], 1 - i / m))          # noqa: E731
    with g.part():
        c = Vector(at)
        for i in range(m):
            for j in range(n):
                k = (j + 1) % n
                f = [P[i][j], P[i + 1][j], P[i + 1][k], P[i][k]]
                g.face(f, L, [u(j, i), u(j, i + 1), u(j + 1, i + 1), u(j + 1, i)], smooth=smooth, out=sum(f, Vector()) / 4 - c, wear=wear, dirt=dirt)
    return P


def rounded(g, h, r, uv, k=1, mat=L, wear=0.7, cut=None, dirt=1.0):
    """Block with half sizes h and round edges. uv(axis, sign, a, b, ma, mb): place for the shares a, b of a face (along the next two axes),
    ma, mb = the middle of the bit it belongs to. cut = further lines {axis: [places]}."""
    e = [0.0] if k == 1 else [0.0, 1 - math.tan(rad(22.5))]
    ln = []
    for i in range(3):
        q = [-h[i] + r * t for t in e] + [-h[i] + r]
        ln.append(sorted(set(q + [-x for x in q] + list((cut or {}).get(i, [])))))

    def soft(p):
        c = Vector([kit.clamp(p[i], -(h[i] - r), h[i] - r) for i in range(3)])
        d = Vector(p) - c
        return c + d.normalized() * r if d.length > 1e-9 else Vector(p)
    with g._auto():
        for ax in range(3):
            a, b = (ax + 1) % 3, (ax + 2) % 3
            for sg in (-1, 1):
                o = [0, 0, 0]
                o[ax] = sg
                for a0, a1 in zip(ln[a], ln[a][1:]):
                    for b0, b1 in zip(ln[b], ln[b][1:]):
                        P, U, W = [], [], []
                        for x, y in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
                            q = [0, 0, 0]
                            q[ax], q[a], q[b] = sg * h[ax], x, y
                            P.append(soft(q))
                            if not g.iscol:
                                U.append(uv(ax, sg, (x / h[a] + 1) / 2, (y / h[b] + 1) / 2, ((a0 + a1) / h[a] / 2 + 1) / 2, ((b0 + b1) / h[b] / 2 + 1) / 2))
                            W.append(wear if abs(x) > h[a] - r * 1.01 or abs(y) > h[b] - r * 1.01 else 0.0)
                        g.face(P, mat, U or None, smooth=True, out=o, wear=W, dirt=dirt)


def threaded(g, z0, z1, r0, r1, pitch, n, name, point=0.6, wear=0.5):
    """A real thread, wound upward from z0: core r0, crest r1; it begins as a point when point > 0."""
    b, w, h = metres(name)

    def at(i, r, dz):
        a, z = TAU * i / n, z0 + pitch * i / n + dz
        k = smooth(-0.02, point, z - z0) if point else 1.0
        q = r * k + 0.003
        return Vector((q * math.cos(a), q * math.sin(a), z)), place(b, fold(a * r1 / w), fold(z / h))
    with g._auto():
        for i in range(int((z1 - z0) / pitch * n)):
            m = TAU * (i + 0.5) / n
            for q in ((at(i, r0, 0), at(i + 1, r0, 0), at(i + 1, r1, pitch / 2), at(i, r1, pitch / 2)), (at(i, r1, pitch / 2), at(i + 1, r1, pitch / 2), at(i + n + 1, r0, 0), at(i + n, r0, 0))):
                g.face([p for p, _ in q], L, [u for _, u in q], smooth=True, wear=wear, out=(math.cos(m), math.sin(m), 0))


def slot(g, r, z, cross=True, t=0.10):
    """What a screwdriver goes into: only dark, not deep."""
    b = LITTER["nylon"]
    for a in ((0, 90) if cross else (0,)):
        w = r * (0.60 if cross else 0.99)
        with g.at(0, 0, z, rz=a):
            g.face([(-w, -r * t, 0), (w, -r * t, 0), (w, r * t, 0), (-w, r * t, 0)], L, [place(b, *q) for q in ((0.1, 0.1), (0.5, 0.1), (0.5, 0.3), (0.1, 0.3))], out=UP, dirt=0.4)


def pad(g, outline, z0, z1, top, side, bottom, bev=0.03, wear=0.8, smooth=False):
    """Flat piece with a cut outline: top(x, y), bottom(x, y) and side(way round, 0..1 up) give the places."""
    O = kit.ccw(outline)
    q = kit.offset(O, bev) if bev else O
    n = len(O)
    acc = [0.0]
    for i in range(n):
        acc.append(acc[-1] + math.dist(O[i], O[(i + 1) % n]))
    P, T = kit.triangulate(q)
    P2, T2 = kit.triangulate(O)
    with g._auto():
        for t in T:
            g.face([(*P[i], z1) for i in t], L, [top(*P[i]) for i in t], out=UP, smooth=smooth)
        for t in T2:
            g.face([(*P2[i], z0) for i in t], L, [bottom(*P2[i]) for i in t], out=-UP, smooth=smooth)
        for i in range(n):
            j = (i + 1) % n
            o = (O[j][1] - O[i][1], O[i][0] - O[j][0], 0)
            g.face([(*O[i], z0), (*O[j], z0), (*O[j], z1 - bev), (*O[i], z1 - bev)], L, [side(acc[i], 0), side(acc[i + 1], 0), side(acc[i + 1], 0.8), side(acc[i], 0.8)], out=o, smooth=True)
            if bev:
                g.face([(*O[i], z1 - bev), (*O[j], z1 - bev), (*q[j], z1), (*q[i], z1)], L, [top(*O[i]), top(*O[j]), top(*q[j]), top(*q[i])], out=(o[0], o[1], 0.3), wear=wear, smooth=True)


def ico(n=2):
    """Points and triangles of a ball made of triangles."""
    t = (1 + math.sqrt(5)) / 2
    P = [Vector(q).normalized() for q in ((-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1))]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(n):
        mid, G = {}, []

        def m(a, b):
            k = (min(a, b), max(a, b))
            if k not in mid:
                mid[k] = len(P)
                P.append(((P[a] + P[b]) / 2).normalized())
            return mid[k]
        for a, b, c in F:
            x, y, z = m(a, b), m(b, c), m(c, a)
            G += [(a, x, z), (b, y, x), (c, z, y), (x, y, z)]
        F = G
    return P, F


def bar_col(c, r, a, b, n=8, z=None):
    """Collision of something round that lies from x = a to x = b."""
    with c.at(a, 0, r if z is None else z), c.at(m=kit.frame((1, 0, 0))):
        c.lathe([(0.0, 0.0), (r, 0.0), (r, b - a), (0.0, b - a)], n)


def settle(p):
    """Origin on the ground in the middle of what one sees."""
    q = kit.np.array([a for g in [p.v] + [g for g, _ in p.extra if not g.iscol] for a in g.P])
    lo, hi = q.min(0), q.max(0)
    d = (-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])
    for g in (p.v, p.c):
        g.P = [(a[0] + d[0], a[1] + d[1], a[2] + d[2]) for a in g.P]
        g.stains = [((a[0] + d[0], a[1] + d[1], a[2] + d[2]), r, k) for a, r, k in g.stains]
    p.empties = [(n, a + Vector(d), k) for n, a, k in p.empties]


# ---------------------------------------------------------------- out of a bottle, out of a pocket

def cap_shape(g):
    n, H = 42, 0.41
    A = [TAU * i / n for i in range(n)]
    box, ins = LITTER["cap"], LITTER["cap_in"]
    ring = lambda r, z: [Vector((r * math.cos(a), r * math.sin(a), z)) for a in A]          # noqa: E731
    top, sh = ring(0.79, H), ring(0.86, H - 0.045)
    low = [Vector(((0.995 if i % 2 else 0.885) * math.cos(a), (0.995 if i % 2 else 0.885) * math.sin(a), 0.0 if i % 2 else 0.025)) for i, a in enumerate(A)]
    inn = ring(0.80, H - 0.075)
    U = lambda i, r: disc(box, math.cos(A[i % n]) * r, math.sin(A[i % n]) * r, 1.0)          # noqa: E731
    I = lambda i, r: disc(ins, math.cos(A[i % n]) * r, math.sin(A[i % n]) * r, 1.0)          # noqa: E731
    with g._auto():
        g.face(top, L, [U(i, 0.79 / 0.86) for i in range(n)], out=UP, smooth=True)
        g.face(inn, L, [I(i, 0.84) for i in range(n)], out=-UP, smooth=True)
        for i in range(n):
            j = (i + 1) % n
            o = A[i] + TAU / n / 2
            o = Vector((math.cos(o), math.sin(o), 0))
            g.face([sh[i], sh[j], top[j], top[i]], L, [U(i, 0.985), U(i + 1, 0.985), U(i + 1, 0.92), U(i, 0.92)], out=o + UP, smooth=True, wear=0.8)
            g.face([low[i], low[j], sh[j], sh[i]], L, [U(i, 0.93), U(i + 1, 0.93), U(i + 1, 0.985), U(i, 0.985)], out=o, smooth=True, wear=[0.9 if k % 2 else 0.1 for k in (i, j)] + [0.4, 0.4])
            g.face([low[j], low[i], inn[i], inn[j]], L, [I(i + 1, 0.99), I(i, 0.99), I(i, 0.86), I(i + 1, 0.86)], out=-o, smooth=True, wear=0.3)


def bent(g, x0, a, r=0.35):
    """What the opener did: from x0 on it goes up by a degrees."""
    def fn(q):
        d = q.x - x0
        if d <= 0:
            return q
        t = min(1.0, d / r) * rad(a)
        k = r / rad(a)
        x, z = (k * math.sin(t), k * (1 - math.cos(t))) if d < r else (k * math.sin(rad(a)) + (d - r) * math.cos(rad(a)), k * (1 - math.cos(rad(a))) + (d - r) * math.sin(rad(a)))
        return Vector((x0 + x - q.z * math.sin(t), q.y, z + q.z * math.cos(t)))
    return g.warp(fn)


def bottle_cap(p):
    with bent(p.v, 0.05, 13), p.v.at(rz=20):
        cap_shape(p.v)
    p.c.cyl(0.95, 0.42, n=10)


def bottle_cap_open(p):
    with p.v.at(0, 0, 0.41, rx=180), bent(p.v, 0.05, 9), p.v.at(rz=-35):
        cap_shape(p.v)
    p.c.cyl(0.95, 0.40, n=10)


def coin(p, R, T, front, back, n=36):
    v = p.v
    A = [TAU * i / n for i in range(n)]

    def ring(box, r0, z0, r1, z1, u0, u1, w, up):
        for i in range(n):
            j = (i + 1) % n
            q = [(r0, z0, i, u0), (r0, z0, j, u0), (r1, z1, j, u1), (r1, z1, i, u1)]
            m = A[i] + TAU / n / 2
            v.face([(r * math.cos(A[k]), r * math.sin(A[k]), z) for r, z, k, _ in q], L, [disc(box, math.cos(A[k]) * u, math.sin(A[k]) * u, 1.0) for _, _, k, u in q],
                   out=(math.cos(m), math.sin(m), 2 * up), smooth=True, wear=w)
    with v.part():
        for box, z, sg in ((front, T, 1), (back, 0.0, -1)):
            with v.at(0, 0, z, rx=0 if sg > 0 else 180):          # the other side is upright when one turns it over
                bits.face_disc(v, R * 0.965, 0.0, box, n, True, 0.35, 0.965, (R * 0.86, -0.013))
        ring(front, R * 0.965, T, R, T - 0.02, 0.965, 1.0, 1.0, 1)
        ring(front, R, T - 0.02, R, 0.02, 1.0, 0.93, 0.6, 0)
        ring(back, R, 0.02, R * 0.965, 0.0, 1.0, 0.965, 1.0, -1)
    p.c.lathe([(0, 0), (R + 0.05, 0.0), (R - 0.02, T), (0, T)], 14)


def penny(p):
    coin(p, 0.986, 0.106, LITTER["coins"][0], LITTER["coins"][1])


def wash_token(p):
    coin(p, 0.77, 0.09, LITTER["coins"][2], LITTER["coins"][3], 32)


def cork(p):
    v = p.v
    R, H, n = 0.77, 2.9, 18
    r = v.rng
    box, e = LITTER["cork"], LITTER["cork_end"]
    prof = [(R - 0.07, 0.0), (R, 0.07), (R * 1.01, H * 0.4), (R * 0.985, H - 0.08), (R - 0.09, H)]
    s = [0.0, 0.03, 0.42, 0.97, 1.0]
    bump = [[1.0 - (0.05 * r.random() if j in (0, 4) else 0.012 * r.random()) for _ in range(n)] for j in range(5)]

    def P(i, j):
        a, (q, z) = TAU * i / n, prof[j]
        q *= bump[j][i % n]
        return Vector((q * math.cos(a), q * math.sin(a), z))
    with v.at(-H / 2, 0, R, rx=205), v.at(m=kit.frame((1, 0, 0))), v.part():
        for j in range(4):
            for i in range(n):
                v.face([P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)], L, [place(box, i / n, s[j]), place(box, (i + 1) / n, s[j]), place(box, (i + 1) / n, s[j + 1]), place(box, i / n, s[j + 1])], smooth=True, wear=0.4 if j in (0, 3) else 0.0)
        v.face([P(i, 4) for i in range(n)], L, [disc(e, P(i, 4).x / R, P(i, 4).y / R) for i in range(n)], out=UP)
        for i in range(n):          # the end that was in the wine
            a, b = P(i, 0), P(i + 1, 0)
            for (q0, q1) in ((1.0, 0.5), (0.5, 0.0)):
                f = [(a, i, q0), (b, i + 1, q0), (b, i + 1, q1), (a, i, q1)]
                v.face([k * q for k, _, q in f], L, [place(box, 0.05 + 0.9 * j / n, 0.02 + 0.15 * q) for _, j, q in f], out=-UP, dirt=0.85)
        slot(v, 0.13, H + 0.004, True, 0.7)          # where the corkscrew went in
    bar_col(p.c, R, -H / 2, H / 2, 10)


def paint_bottle(p):
    """Drab, No. 15, other mud. The cap is somewhere else; what was in the nozzle has set."""
    v = p.v
    R, n = 0.80, 20
    box = GOODS1["drab"]
    G = M("goods1")
    body = [(R - 0.10, 0.0), (R, 0.10), (R, 2.62), (R - 0.05, 2.74)]
    with v.at(0, 0, R, rx=62), v.at(m=kit.frame((1, 0, 0))):
        # u = how far round, up the sheet; the foot of the bottle is on the right
        fk.spin(v, body, n, G, lambda a, j: place(box, 1 - (0.004, 0.04, 0.985, 1.0)[j], a), wear=lambda j: 0.0 if j == 1 else 0.5)
        flat = lambda x, y: place(box, 0.045 + 0.05 * (y / R + 1) / 2, 0.5 + 0.35 * x / R)          # noqa: E731
        ring = lambda r, z: [(r * math.cos(TAU * i / n), r * math.sin(TAU * i / n), z) for i in range(n)]          # noqa: E731
        A, B, C = ring(R - 0.05, 2.74), ring(0.52, 2.92), ring(0.40, 2.94)
        with v.part():
            v.face(ring(R - 0.10, 0.0), G, [flat(x, y) for x, y, _ in ring(R - 0.10, 0.0)], out=-UP)
            for a, b in ((A, B), (B, C)):
                for i in range(n):
                    j = (i + 1) % n
                    q = [a[i], a[j], b[j], b[i]]
                    v.face(q, G, [flat(x, y) for x, y, _ in q], smooth=True, wear=0.4, out=Vector(q[0]) - Vector((0, 0, 2.0)))
        turned(v, [(0.40, 2.92), (0.40, 3.16), (0.35, 3.20), (0.30, 3.22), (0.20, 3.78), (0.12, 4.18), (0.0, 4.20)], 12, "ivory", [0.4, 0.8, 0.0, 0.2, 0.2, 0.0])
        turned(v, [(0.40, 2.98), (0.435, 3.0), (0.435, 3.05), (0.40, 3.07)], 12, "ivory", 0.6)
        lump(v, (0.03, -0.05, 4.16), (0.17, 0.15, 0.20), "char", 5, 8, 5, 0.12, span=(0.0, 0.0, 0.10, 1.0))
        lump(v, (0.12, -0.12, 3.86), (0.10, 0.09, 0.24), "char", 6, 6, 4, 0.12, span=(0.0, 0.0, 0.10, 1.0))
    with p.c.at(0, 0, R), p.c.at(m=kit.frame((1, 0, 0))):
        p.c.lathe([(0, 0), (R, 0), (R, 2.8), (0.38, 3.0), (0.2, 4.2), (0, 4.2)], 12)


# ---------------------------------------------------------------- batteries

def cell(p, R, H, name, leak, seed):
    v = p.v
    n, h = 18, H / 2
    box = LITTER[name]
    r = kit.random.Random(seed)
    with v.at(0, 0, R, rx=-96), v.at(m=kit.frame((1, 0, 0))):
        fk.spin(v, [(R - 0.025, -h + 0.02), (R, -h + 0.05), (R, 0.0), (R, h - 0.05), (R - 0.03, h - 0.015)], n, L, lambda a, j: place(box, a, (0.0, 0.015, 0.5, 0.985, 1.0)[j]), wear=lambda j: 0.9 if j in (0, 3) else 0.0)
        turned(v, [(0.0, -h - 0.02), (R * 0.60, -h - 0.02), (R * 0.66, -h + 0.02), (R - 0.025, -h + 0.02)], n, "rust", [0.0, 0.8, 0.0])
        k = R * 0.36
        turned(v, [(R - 0.03, h - 0.015), (R * 0.62, h - 0.03), (R * 0.58, h - 0.01), (k, h), (k, h + 0.085), (k - 0.02, h + 0.105), (0.0, h + 0.105)], n, "tin", [0.2, 0.4, 0.2, 0.4, 0.9, 0.0])
        # what came out of it
        for i in range(leak):
            a = r.uniform(0, TAU)
            s = r.uniform(0.6, 1.0) * R * 0.50
            q = R * r.uniform(0.55, 0.95)
            lump(v, (q * math.cos(a), q * math.sin(a), -h + r.uniform(-0.03, 0.05)), (s, s * r.uniform(0.7, 1.0), s * r.uniform(0.45, 0.8)), "crust", seed + i, 8, 5, 0.22, turn=(r.uniform(-25, 25), r.uniform(-25, 25), 0))
    bar_col(p.c, R, -h - 0.02, h + 0.1, 10)


def battery_aa(p):
    cell(p, 0.464, 3.23, "aa", 5, 31)


def battery_aaa(p):
    cell(p, 0.336, 2.85, "aaa", 2, 47)


# ---------------------------------------------------------------- screws, nails, wire

def wood_screw(g, H, name="tin", cross=True, r=0.128, rh=0.262, z0=0.0, point=0.55, plain=0.22, n=10):
    """Upright, its point at z0, the top of its head at H."""
    zs = H - 0.17 - plain
    threaded(g, z0, zs, r * 0.70, r * 1.14, 0.165, n, name, point)
    turned(g, [(r * 0.72, zs - 0.14), (r * 0.74, zs + 0.10), (r * 0.86, H - 0.19), (rh, H - 0.045), (rh, H - 0.012), (rh - 0.022, H), (0.0, H)], 14, name, [0.2, 0.2, 0.2, 0.9, 0.9, 0.0])
    slot(g, rh, H + 0.003, cross)


def lie(g, H, rh, turn=0.0):
    """Lays something that was built upright along X: it rests on its point and on the rim of its head."""
    e = math.degrees(math.asin((rh - 0.02) / H))
    return g.at(m=kit.Matrix.Translation((0, 0, 0.02)) @ kit.mat_rot(0, 90 - e, 0) @ kit.mat_rot(0, 0, turn))


def screw(p):
    with lie(p.v, 2.3, 0.262, 25):
        wood_screw(p.v, 2.3)
    p.c.box(2.3, 0.4, 0.30, (1.15, 0, 0.15))


def screw_brass(p):
    with lie(p.v, 1.65, 0.24, 70):
        wood_screw(p.v, 1.65, "brass", False, 0.115, 0.24, plain=0.42)
    p.c.box(1.65, 0.36, 0.26, (0.82, 0, 0.13))


def screw_block(p):
    """A piece of the table with one of the screws that held it. The screw held."""
    v, c = p.v, p.c
    A, W, H = 4.7, 2.35, 1.15
    WD = M("wood")
    r = v.rng
    jag = [(-A / 2 + (0.10 + 0.55 * r.random()) * (1 if i % 2 else 0.45), y) for i, y in enumerate(linspace(-W / 2, W / 2, 9))]
    O = [(A / 2, -W / 2), (A / 2, W / 2)] + jag[::-1]
    i0 = len(v.F)
    fk.tablet(v, O, 0.0, H, r=0.055, rb=0.055, seg=1, mat=WD, edge=1.9)
    fk.grained(v, i0, 0, (-A / 2, -W / 2, 0), (A / 2, W / 2, H), off=3.0)
    for f in range(i0, len(v.F)):          # the broken end
        q = [Vector(v.P[k]) for k in v.F[f]]
        if max(k.x for k in q) < -A / 2 + 0.75 and abs(kit.newell(q).normalized().z) < 0.7:
            v.FU[f] = tuple(fk.wood("torn", k.y * 1.3 + 2, 0.4 + k.z * 1.6 + k.x * 0.4) for k in q)
    x, y = 0.75, 0.18
    with v.at(x, y, H - 0.02, rx=5, ry=8):
        wood_screw(v, 1.55, z0=-0.10, point=0.0, plain=0.30)
        for i in range(9):          # splinters round it
            a, s = TAU * i / 9 + r.uniform(-0.2, 0.2), r.uniform(0.16, 0.34)
            d, t = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
            q = [d * 0.13 + t * -0.07, d * 0.13 + t * 0.07, d * (0.13 + s * 0.5) + UP * s + t * r.uniform(-0.05, 0.05)]
            for f in (q, q[::-1]):
                v.face(f, WD, [fk.wood("torn", k.x * 2 + 3, 1.0 + k.z * 2 + k.y) for k in f], wear=0.6)
    fk.tablet(c, [(A / 2, -W / 2), (A / 2, W / 2), (-A / 2 + 0.2, W / 2), (-A / 2 + 0.2, -W / 2)], 0.0, H, r=0.08, rb=0.0, seg=1, edge=5)
    c.cyl(0.17, 1.62, (x, y, H - 0.1), 8, axis=(math.sin(rad(8)), -math.sin(rad(5)), 1))
    fk.shade(v, [(x, y, H)], 0.35, 0.4)


def wing_nut(p):
    v, c = p.v, p.c
    n = 14
    turned(v, [(0.17, 0.0), (0.37, 0.0), (0.37, 0.05), (0.30, 0.34), (0.285, 0.36), (0.17, 0.36), (0.155, 0.33), (0.155, 0.03), (0.17, 0.0)], n, "tin", [0.3, 0.9, 0.2, 0.9, 0.2, 0.9, 0.0, 0.4])
    ear = [(0.24, 0.05), (0.42, 0.09), (0.60, 0.22), (0.78, 0.46), (0.835, 0.62), (0.80, 0.74), (0.70, 0.79), (0.59, 0.74), (0.46, 0.55), (0.36, 0.38), (0.24, 0.33)]
    b, w, h = metres("tin")
    mid = (0.55, 0.42)
    k = len(ear)
    for sg in (-1, 1):
        with v.at(rz=0 if sg > 0 else 180), v.part():
            q = [(lerp(mid[0], x, 0.80), lerp(mid[1], z, 0.80)) for x, z in ear]
            u = lambda x, z: place(b, fold(x / w + 0.3), fold(z / h + 0.1))          # noqa: E731
            t = lambda x: lerp(0.10, 0.065, smooth(0.25, 0.8, x))          # noqa: E731
            for s in (-1, 1):
                v.face([(x, s * t(x), z) for x, z in q], L, [u(x, z) for x, z in q], out=(0, s, 0), smooth=True)
                for i in range(k):
                    j = (i + 1) % k
                    f = [(*q[i], 1.0), (*q[j], 1.0), (*ear[j], 0.45), (*ear[i], 0.45)]
                    v.face([(x, s * t(x) * d, z) for x, z, d in f], L, [u(x, z) for x, z, _ in f], out=(0, s, 0), smooth=True, wear=0.5)
            for i in range(k):
                j = (i + 1) % k
                f = [(*ear[i], -1), (*ear[j], -1), (*ear[j], 1), (*ear[i], 1)]
                v.face([(x, d * t(x) * 0.45, z) for x, z, d in f], L, [u(x + d * 0.03, z) for x, z, d in f], out=(ear[j][1] - ear[i][1], 0, ear[i][0] - ear[j][0]), smooth=True, wear=0.9)
    c.cyl(0.36, 0.36, n=8)
    c.box(1.6, 0.18, 0.5, (0, 0, 0.45))


def nail_bent(p):
    """It met a knot."""
    v = p.v
    r, n = 0.085, 10
    b, w, h = metres("rust")
    P = [Vector((-1.45, 0, 0)), Vector((-0.2, 0.0, 0))] + [Vector((-0.2 + 0.62 * math.sin(rad(a)), 0.62 * (1 - math.cos(rad(a))), 0)) for a in (12, 24, 36, 48, 58)]
    d = (P[-1] - P[-2]).normalized()
    P += [P[-1] + d * 0.55, P[-1] + d * 0.95, P[-1] + d * 1.18]
    P = [q + UP * lerp(0.19, r, smooth(-1.45, 0.3, q.x)) for q in P]
    i0 = len(v.F)
    v.tube(P, r, n, L, radii=[r] * (len(P) - 2) + [r * 0.92, 0.012], wear=0.4)
    for f in range(i0, len(v.F)):
        v.FU[f] = tuple(place(b, fold(y / w), fold(x / h)) for x, y in v.FU[f])
    with v.at(-1.45, 0, 0.19), v.at(m=kit.frame((1, 0, 0))):
        turned(v, [(0.0, -0.05), (0.17, -0.05), (0.19, -0.03), (0.19, 0.01), (0.10, 0.05)], 12, "rust", [0.2, 0.9, 0.9, 0.3])
    p.c.box(1.6, 0.25, 0.22, (-0.65, 0, 0.11))
    with p.c.at(0.75, 0.75, 0, rz=58):
        p.c.box(1.6, 0.2, 0.18, (0, 0, 0.09))


def paper_clip(p):
    """Somebody has been thinking with it."""
    v = p.v
    r, n = 0.040, 8
    arc = lambda x, y, q, a0, a1, m=6: [Vector((x + q * math.cos(rad(a)), y + q * math.sin(rad(a)), 0)) for a in linspace(a0, a1, m + 1)]          # noqa: E731
    P = [Vector((-0.62, 0.33, 0)), Vector((0.3, 0.335, 0))] + arc(1.17, 0.0, 0.33, 90, -90, 7) + arc(-1.23, -0.06, 0.27, -90, -270, 6) + arc(0.92, 0.0, 0.21, 90, -90, 6) + [Vector((0.2, -0.21, 0)), Vector((-0.55, -0.215, 0))]
    k = 2 + 8 + 4          # from the second bow on it goes up
    q = []
    for i, a in enumerate(P):
        e = (a.x + 1.35) if i >= k else 0.0
        q.append(Vector((-1.35 + e * math.cos(rad(15)) if i >= k else a.x, a.y * (1 + 0.10 * (i >= k)), r + e * math.sin(rad(15)))))
    i0 = len(v.F)
    v.tube(q, r, n, L, wear=0.5)
    b, w, h = metres("tin")
    for f in range(i0, len(v.F)):
        v.FU[f] = tuple(place(b, fold(y / w), 0.05 + 0.4 * fold(x / h)) for x, y in v.FU[f])


def drawing_pin(p):
    """The wrong way up, as they always are."""
    v = p.v
    turned(v, [(0.0, 0.0), (0.20, 0.018), (0.31, 0.062), (0.345, 0.105), (0.335, 0.125), (0.30, 0.118), (0.17, 0.10), (0.0, 0.10)], 18, "brass", [0.3, 0.3, 0.9, 0.9, 0.7, 0.1, 0.0])
    with v.at(0.0, 0.0, 0.09, rx=2, ry=-3):
        turned(v, [(0.075, 0.0), (0.036, 0.025), (0.033, 0.40), (0.024, 0.50), (0.0, 0.60)], 10, "tin", [0.0, 0.3, 0.8, 1.0])
    p.c.lathe([(0, 0), (0.36, 0.0), (0.33, 0.13), (0.10, 0.13), (0.0, 0.62)], 10)
    p.mark("tip", (0.03, 0.02, 0.68), (0, 0, 1))


def cable_tie(p):
    """Cut off, still round something that is gone."""
    v = p.v
    b, w, h = metres("nylon")
    P = [Vector((q * math.cos(t), q * math.sin(t), 0)) for q, t in ((1.05 + 0.32 * k + 0.05 * math.sin(k * 7), rad(lerp(20, 318, k))) for k in linspace(0, 1, 22))]
    T = 0.075
    r = [((a - 0.5) * T, z) for a, z in ((0, 0.0), (1, 0.0), (1, 0.205), (0, 0.205))]
    n = len(P)
    acc, R = 0.0, []
    for i, q in enumerate(P):
        t = (P[min(n - 1, i + 1)] - P[max(0, i - 1)]).normalized()
        s = Vector((t.y, -t.x, 0))
        acc += (q - P[i - 1]).length if i else 0.0
        k = 1.0 if i < n - 2 else (0.75 if i == n - 2 else 0.25)
        tip = 0.03 * math.sin(i * 0.7)
        R.append(([q + s * x + UP * (0.10 + (z - 0.1025) * k + 0.03 + tip) for x, z in r], acc))
    with v.part():
        for (A, s0), (B, s1) in zip(R, R[1:]):
            for j in range(4):
                k = (j + 1) % 4
                f = [A[j], A[k], B[k], B[j]]
                v.face(f, L, [place(b, fold(s / w), fold(j_ * 0.22)) for s, j_ in ((s0, j), (s0, j + 1), (s1, j + 1), (s1, j))], smooth=True, wear=0.5, out=sum(f, Vector()) / 4 - (sum(A, Vector()) + sum(B, Vector())) / 8)
        v.face(R[-1][0], L, [place(b, 0.5, 0.5)] * 4, out=P[-1] - P[-2])
    q, d = P[0], (P[0] - P[1]).normalized()
    with v.at(q.x, q.y, 0.0, rz=math.degrees(math.atan2(d.y, d.x))):
        i0 = len(v.F)
        v.box(0.34, 0.27, 0.36, (0.12, -0.05, 0.18), L, c=0.045, wear=0.8)
        v.box(0.05, 0.17, 0.24, (0.29, -0.05, 0.18), L, faces="XyYzZ", dirt=0.5)
        for f in range(i0, len(v.F)):
            v.FU[f] = tuple(place(b, fold(x / w), fold(y / h)) for x, y in v.FU[f])


# ---------------------------------------------------------------- out of the games cupboard and the desk

FACES = {(2, 1): 1, (2, -1): 6, (0, 1): 2, (0, -1): 5, (1, 1): 3, (1, -1): 4}


def dice(p):
    """One again."""
    h = 0.51
    with p.v.at(0, 0, h, rz=24):
        rounded(p.v, (h, h, h), 0.12, lambda ax, sg, a, b, ma, mb: place(LITTER["dice"][FACES[(ax, sg)] - 1], a, b), 2)
    with p.c.at(0, 0, h, rz=24):
        rounded(p.c, (h, h, h), 0.10, None)


def bone(g, a, b, up=2):
    """One domino, 3.07 x 1.54 x 0.48, its long side along the local Y, its face to +Z; a dots above the line, b below."""
    H = (0.768, 1.536, 0.24)

    def uv(ax, sg, x, y, mx, my):
        if ax == 2 and sg > 0:          # a = along X, b = along Y
            n, q, w = (a, 2 - 2 * y, 1 - x) if my > 0.5 else (b, 2 * y, x)
            return place(LITTER["domino"][n], w, q)
        if ax == 2:
            return place(LITTER["domino_back"], y, x)
        return place(LITTER["domino_back"], 0.02 + 0.03 * (x if ax == 1 else y), 0.2 + 0.6 * (y if ax == 0 else x))
    rounded(g, H, 0.055, uv, 1, cut={1: [0.0]})


def domino(p):
    with p.v.at(0, 0, 0.24, rz=-17):
        bone(p.v, 5, 2)
    with p.c.at(0, 0, 0, rz=-17):
        p.c.box(1.54, 3.07, 0.48, (0, 0, 0.24))


ROW = [(6, 6), (6, 3), (3, 1), (1, 4), (4, 0), (0, 5), (5, 5), (5, 2), (2, 1)]


def domino_row(p):
    """Nine that somebody has set up and then been called to the counter. Each its own node, its origin under its foot."""
    r = kit.random.Random(8)
    for i, (a, b) in enumerate(ROW):
        y = (i - 4) * 1.36 + r.uniform(-0.06, 0.06)
        x = 0.34 * math.sin(i * 0.75) + r.uniform(-0.04, 0.04)
        v, c = p.moving("domino_%d" % (i + 1), (x, y, 0), 20 + i)
        t = -11 * math.cos(i * 0.75) + r.uniform(-4, 4)
        with v.at(x, y, 1.536, rz=t, rx=90):          # face to -Y, where one comes from
            bone(v, a, b)
        with c.at(x, y, 0, rz=t):
            c.box(1.54, 0.48, 3.07, (0, 0, 1.536))


def ball(p, R, n, m, seed):
    v = p.v
    b = LITTER["marble"]
    prof = [(R * math.sin(math.pi * j / m), -R * math.cos(math.pi * j / m)) for j in range(m + 1)]
    with v.at(0, 0, R, rx=38 + seed, ry=20, rz=seed):
        fk.spin(v, prof, n, L, lambda a, j: place(b, a, j / m))
    with p.c.at(0, 0, R):
        p.c.ball(R, n=12, m=6)


def marble(p):
    ball(p, 0.51, 20, 12, 0)


def marble_big(p):
    ball(p, 0.80, 24, 14, 70)


def puzzle_piece(p):
    """Sky, with the bird in it. The rest of the sky has been complete since 2006."""
    v = p.v
    S = 1.5
    knob = [(0.38, 0.0), (0.415, 0.03), (0.41, 0.075), (0.355, 0.13), (0.335, 0.20), (0.37, 0.265), (0.44, 0.30), (0.5, 0.305), (0.56, 0.30), (0.63, 0.265), (0.665, 0.20), (0.645, 0.13), (0.59, 0.075), (0.585, 0.03), (0.62, 0.0)]
    P = []
    for (x0, y0), (dx, dy), sg in (((-0.5, -0.5), (1, 0), -1), ((0.5, -0.5), (0, 1), 1), ((0.5, 0.5), (-1, 0), -1), ((-0.5, 0.5), (0, -1), 1)):
        P.append((x0 * S, y0 * S))
        for a, h in [(0.22, -0.012 * sg)] + knob + [(0.78, 0.014 * sg)]:
            P.append(((x0 + dx * a + dy * h * sg) * S, (y0 + dy * a - dx * h * sg) * S))
    b, k = LITTER["puzzle"], LITTER["puzzle_back"]
    top = lambda x, y: place(b, 0.5 + x / 2.44, 0.5 + y / 2.44)          # noqa: E731
    with v.warp(lambda q: Vector((q.x, q.y, q.z + 0.045 * (q.x + q.y) ** 2 * 0.5))):
        pad(v, P, 0.0, 0.125, top, lambda s, h: place(k, fold(s / 0.9), 0.1 + 0.12 * h), lambda x, y: place(k, (x + 1.2) / 2.4, (y + 1.2) / 2.4), 0.022)


def rubber(p):
    """Erratum. It has removed most of it."""
    v, c = p.v, p.c
    bd, sl = LITTER["rubber_body"], LITTER["rubber"]
    h = (1.80, 0.77, 0.375)

    def wear_down(q):
        k = smooth(0.55, 1.8, q.x)
        z = q.z - (q.z - 0.0) * 0.42 * k * k * (0.55 + 0.45 * smooth(-0.8, 0.8, q.y))
        return Vector((q.x - 0.16 * k * smooth(0.2, 0.75, q.z), q.y * (1 - 0.13 * k * k), z))
    with v.warp(wear_down), v.at(0, 0, h[2]):
        S = lambda i, q: (fold(q * 3), q, 0.05 + 0.5 * q)[i]          # noqa: E731          share of the patch along x, y, z
        rounded(v, h, 0.17, lambda ax, sg, a, b, ma, mb: place(bd, S((ax + 1) % 3, a), S((ax + 2) % 3, b)), 2, wear=0.2, cut={0: [-0.6, 0.6]})
    # the paper round it
    x0, x1, y, z, t = -1.42, 0.72, 0.80, 0.78, 0.035
    ring = [(-y, 0.0), (y, 0.0), (y, z), (-y, z)]
    inn = [(-y + t, t), (y - t, t), (y - t, z - t), (-y + t, z - t)]
    xs = [x0, -0.7, 0.1, x1]
    print_ = {0: (0.02, 0.98), 1: (0.86, 0.985), 2: (0.02, 0.98), 3: (0.015, 0.12)}
    with v.part():
        for i in range(4):
            j = (i + 1) % 4
            lo, hi = print_[i]
            o = ((0, 0, -1), (0, 1, 0), (0, 0, 1), (0, -1, 0))[i]
            for a, b in zip(xs, xs[1:]):
                q = [(a, i), (b, i), (b, j), (a, j)]
                u = []
                for x, k in q:
                    s = (x - x0) / (x1 - x0)
                    if i == 0:
                        s = 1 - s
                    f = (ring[k][0] / y + 1) / 2 if i in (0, 2) else ring[k][1] / z
                    u.append(place(sl, s, lerp(lo, hi, f)))
                v.face([(x, *ring[k]) for x, k in q], L, u, out=o, wear=0.3)
            q = [(x0, *inn[i]), (x1, *inn[i]), (x1, *inn[j]), (x0, *inn[j])]
            v.face(q, L, [place(LITTER["puzzle_back"], *e) for e in ((0.1, 0.3), (0.9, 0.3), (0.9, 0.7), (0.1, 0.7))], out=-Vector(o), dirt=0.4)
            for x, sg in ((x0, -1), (x1, 1)):
                v.face([(x, *ring[i]), (x, *ring[j]), (x, *inn[j]), (x, *inn[i])], L, [place(LITTER["puzzle_back"], *q) for q in ((0.1, 0.1), (0.9, 0.1), (0.9, 0.2), (0.1, 0.2))], out=(sg, 0, 0), wear=0.8)
    c.box(3.5, 1.55, 0.74, (0, 0, 0.37))


def pencil_stub(p):
    """Three inches of what was a pencil in 1987."""
    v = p.v
    R, B = 0.262, 2.25
    z = R * math.cos(rad(30))
    pb, lb = LITTER["pencil"], LITTER["lead"]
    r = v.rng
    xs = [0.0, 0.06, 0.45, 0.95, 1.5, B]
    O = Vector((0, 0, z))
    hexa = [Vector((0, R * math.cos(rad(60 * i)), R * math.sin(rad(60 * i)))) for i in range(6)]
    with v.part():
        rows = [[O + Vector((x, 0, 0)) + q * ((0.90 if i == 0 else 1.0) - (r.uniform(0, 0.13) if 0 < i < 4 else 0.0)) for q in hexa] for i, x in enumerate(xs)]
        for a, b, x0, x1 in zip(rows, rows[1:], xs, xs[1:]):
            for i in range(6):
                j = (i + 1) % 6
                v.face([a[i], b[i], b[j], a[j]], L, [place(pb, x / 11.2, 1 - k / 6) for x, k in ((x0, i), (x1, i), (x1, i + 1), (x0, i + 1))], out=hexa[i] + hexa[j], wear=0.35)
        v.face(rows[0], L, [place(LITTER["match"], 0.2 + 0.1 * math.cos(rad(60 * i)), 0.5 + 0.4 * math.sin(rad(60 * i))) for i in range(6)], out=(-1, 0, 0))
        n = 12
        ring = [((R if i % 2 == 0 else R * math.cos(rad(30))), rad(30 * i)) for i in range(n)]
        C = [(0.0, 1.0), (0.62, 0.55), (0.92, 0.30), (1.12, 0.12)]          # blunt
        for (x0, k0), (x1, k1) in zip(C, C[1:]):
            for i in range(n):
                j = (i + 1) % n
                f = [O + Vector((B + x, k * ring[e][0] * math.cos(ring[e][1]), k * ring[e][0] * math.sin(ring[e][1]))) for x, k, e in ((x0, k0, i), (x1, k1, i), (x1, k1, j), (x0, k0, j))]
                v.face(f, L, [place(lb, 0.03 + 0.95 * x / 1.38, e / n) for x, e in ((x0, i), (x1, i), (x1, i + 1), (x0, i + 1))], smooth=True, out=sum(f, Vector()) / 4 - O - Vector((B + x0, 0, 0)))
        v.face([O + Vector((B + 1.12, 0.12 * k * math.cos(a), 0.12 * k * math.sin(a))) for k, a in ring], L, [place(lb, 0.95, 0.5)] * n, out=(1, 0, 0))
    bar_col(p.c, 0.24, 0.0, B + 0.9, 6)


def raffle_ticket(p):
    """First prize: a ham. Claimed."""
    v = p.v
    b, w, h = metres("ticket")
    w, h = 3.0, 1.55

    def fn(a, c):
        x, y = (a - 0.5) * w, (c - 0.5) * h
        z = 0.035 + 0.42 * smooth(0.45, 1.0, a) ** 2 * (0.6 + 0.4 * c) + 0.20 * smooth(0.25, 0.0, a) * smooth(0.0, 1.0, c) + 0.02 * math.sin(a * 9)
        return Vector((x - 0.10 * smooth(0.5, 1.0, a), y, z))
    fk.sheet(v, fn, linspace(0, 1, 11), linspace(0, 1, 4), L, lambda a, c: place(b, a, c), 0.025, under=L, underuv=lambda a, c: place(LITTER["gum"], a, c), wear=0.7)


# ---------------------------------------------------------------- smoking

def cig_end(p):
    bits.butt(p.v, 1.9, 0.18, n=12, crush=0.25, seed=4)
    bar_col(p.c, 0.25, 0.0, 1.85, 8)


def cig_end_flat(p):
    """Put out with a shoe."""
    with p.v.warp(lambda q: Vector((q.x, q.y * 1.22, q.z * lerp(0.80, 0.42, smooth(-0.1, 0.9, q.x))))):
        bits.butt(p.v, 1.6, 0.95, n=12, crush=0.45, seed=11)


def match(p):
    bits.match(p.v, 0.0, 3)


def match_burnt(p):
    bits.match(p.v, 0.62, 5)


def matchbox(p):
    """Martyr safety matches. Three left, and one of those has been tried."""
    v, c = p.v, p.c
    G = M("goods2")
    W, D, H, t = 3.39, 2.30, 1.02, 0.04
    grey = LITTER["puzzle_back"]
    top, strike = GOODS2["matchbox"], GOODS2["strike"]

    def squash(q):          # somebody has sat on it
        k = q.z / H
        return Vector((q.x, q.y + 0.13 * k, q.z - 0.06 * k * math.cos(q.y / D * math.pi) * smooth(1.6, 0.6, abs(q.x))))
    xs = [-W / 2, -0.5, 0.6, W / 2]
    ys = [-D / 2, 0.0, D / 2]
    with v.warp(squash), v.part():
        for x0, x1 in zip(xs, xs[1:]):
            a, b = (x0 / W + 0.5), (x1 / W + 0.5)
            for y0, y1 in zip(ys, ys[1:]):
                e, f = (y0 / D + 0.5), (y1 / D + 0.5)
                v.face([(x0, y0, H), (x1, y0, H), (x1, y1, H), (x0, y1, H)], G, [place(top, a, e), place(top, b, e), place(top, b, f), place(top, a, f)], out=UP, smooth=True)
                v.face([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], G, [place(top, a, 1 - e), place(top, b, 1 - e), place(top, b, 1 - f), place(top, a, 1 - f)], out=-UP)
                for z, o in ((H - t, -UP), (t, UP)):          # inside
                    v.face([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], L, [place(grey, a, e), place(grey, b, e), place(grey, b, f), place(grey, a, f)], out=o, dirt=0.6)
            for sg in (-1, 1):
                y = sg * D / 2
                v.face([(x0, y, 0), (x1, y, 0), (x1, y, H), (x0, y, H)], G, [place(strike, a, 0), place(strike, b, 0), place(strike, b, 1), place(strike, a, 1)], out=(0, sg, 0), wear=0.3)
                y -= sg * t
                v.face([(x0, y, 0), (x1, y, 0), (x1, y, H), (x0, y, H)], L, [place(grey, a, 0.1), place(grey, b, 0.1), place(grey, b, 0.6), place(grey, a, 0.6)], out=(0, -sg, 0), dirt=0.6)
        for x, sg in ((-W / 2, -1), (W / 2, 1)):          # cut edges
            for y0, y1 in zip(ys, ys[1:]):
                for z0, z1 in ((0.0, t), (H - t, H)):
                    v.face([(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], L, [place(grey, *q) for q in ((0.1, 0.8), (0.9, 0.8), (0.9, 0.85), (0.1, 0.85))], out=(sg, 0, 0), wear=0.9)
            for y0, y1 in ((-D / 2, -D / 2 + t), (D / 2 - t, D / 2)):
                v.face([(x, y0, 0), (x, y1, 0), (x, y1, H), (x, y0, H)], L, [place(grey, *q) for q in ((0.8, 0.1), (0.85, 0.1), (0.85, 0.7), (0.8, 0.7))], out=(sg, 0, 0), wear=0.9)
    # the drawer, pulled out by a third
    X0, X1, B, Z, s = -0.42, 2.86, D / 2 - 0.07, H - 0.12, 0.045
    with v.warp(lambda q: Vector((q.x, q.y + 0.13 * q.z / H * smooth(2.4, 1.7, q.x), q.z))), v.part():
        u = lambda x, y: place(grey, fold(x / 1.6), fold(y / 1.6))          # noqa: E731
        fl = [(X0, -B, 0.05), (X1, -B, 0.05), (X1, B, 0.05), (X0, B, 0.05)]
        v.face(fl, L, [u(x, y) for x, y, _ in fl], out=-UP)
        fl = [(x, y, 0.09) for x, y, _ in fl]
        v.face(fl, L, [u(x, y) for x, y, _ in fl], out=UP, dirt=0.75)
        for sg in (-1, 1):
            y = sg * B
            for y_, o in ((y, sg), (y - sg * s, -sg)):
                q = [(X0, 0.05), (X1, 0.05), (X1, Z), (X0, Z)]
                v.face([(x, y_, z) for x, z in q], L, [u(x, z) for x, z in q], out=(0, o, 0), dirt=1.0 if o == sg else 0.8)
            v.face([(X0, y, Z), (X1, y, Z), (X1, y - sg * s, Z), (X0, y - sg * s, Z)], L, [u(*q) for q in ((X0, 0), (X1, 0), (X1, 0.05), (X0, 0.05))], out=UP, wear=0.9)
        for x_, o in ((X1, 1), (X1 - s, -1)):
            q = [(-B, 0.05), (B, 0.05), (B, Z), (-B, Z)]
            v.face([(x_, y, z) for y, z in q], L, [u(y + 0.7, z) for y, z in q], out=(o, 0, 0), dirt=1.0 if o > 0 else 0.8)
        v.face([(X1, -B, Z), (X1, B, Z), (X1 - s, B, Z), (X1 - s, -B, Z)], L, [u(*q) for q in ((0, 0), (1.5, 0), (1.5, 0.05), (0, 0.05))], out=UP, wear=0.9)
    with v.at(-0.27, -0.52, 0.10, rz=3):
        bits.match(v, 0.0, 1)
    with v.at(-0.33, 0.05, 0.10, rz=-2):
        bits.match(v, 0.0, 2)
    with v.at(0.46, 0.38, 0.12, rz=6, ry=-20):          # this one leans on the edge
        bits.match(v, 0.35, 4)
    c.box(W, D, H, (0, 0.05, H / 2))
    c.box(1.2, D - 0.14, Z, (2.28, 0.0, Z / 2))


# ---------------------------------------------------------------- food

def biscuit_half(p):
    """Sensible. The other half went into a tea."""
    v, c = p.v, p.c
    R, H = 2.25, 0.42
    r = kit.random.Random(12)
    b, cr = LITTER["biscuit"], LITTER["crumb"]
    n = 30
    O = [(R * math.cos(math.pi * i / n), R * math.sin(math.pi * i / n)) for i in range(1, n)]
    m = 15
    snap = [(lerp(-R, R, i / m), 0.05 + 0.30 * r.random() * math.sin(math.pi * i / m) ** 0.5) for i in range(m + 1)]
    O = snap + O          # along the break from left to right, then round
    top = lambda x, y: place(b, x / (2 * R) * 0.985 + 0.5, y / (R * 1.022) * 0.985)          # noqa: E731
    P, T = kit.triangulate(kit.offset(O, 0.07))
    Q = kit.offset(O, 0.07)
    N = len(O)
    with v.part():
        for t in T:
            v.face([(*P[i], H) for i in t], L, [top(*P[i]) for i in t], out=UP, smooth=True)
            v.face([(*P[i], 0.0) for i in t], L, [place(b, fold(0.03 + (P[i][0] + R) * 0.045), 0.05 + 0.1 * P[i][1]) for i in t], out=-UP, smooth=True, dirt=0.75)
        for i in range(N):
            j = (i + 1) % N
            o = (O[j][1] - O[i][1], O[i][0] - O[j][0], 0)
            broken = i < m
            if broken:
                f = [(*O[i], 0.0), (*O[j], 0.0), (*O[j], H), (*O[i], H)]
                k = [(O[i][0] / 1.6, 0.0), (O[j][0] / 1.6, 0.0), (O[j][0] / 1.6, 0.27), (O[i][0] / 1.6, 0.27)]
                v.face(f, L, [place(cr, fold(x + 4), y) for x, y in k], out=o, wear=0.2)
                for z, sg in ((H, 1), (0.0, -1)):
                    v.face([(*O[i], z), (*O[j], z), (*Q[j], z), (*Q[i], z)], L, [top(*O[i]), top(*O[j]), top(*Q[j]), top(*Q[i])], out=(0, 0, sg))
            else:
                for (d0, z0), (d1, z1) in (((0.07, 0.0), (0.0, 0.10)), ((0.0, 0.10), (0.0, H - 0.09)), ((0.0, H - 0.09), (0.07, H))):
                    A = [(Q if d0 else O)[i], (Q if d0 else O)[j], (Q if d1 else O)[j], (Q if d1 else O)[i]]
                    zz = [z0, z0, z1, z1]
                    v.face([(*a, z) for a, z in zip(A, zz)], L, [top(a[0] * (1 - 0.10 * (H - z)), a[1] * (1 - 0.10 * (H - z))) for a, z in zip(A, zz)], out=(o[0], o[1], 0), smooth=True, dirt=1.0, wear=0.2)
    k = [(R * math.cos(math.pi * i / 8), max(0.1, R * math.sin(math.pi * i / 8))) for i in range(9)]
    fk.tablet(c, k, 0.0, H, r=0.08, rb=0.0, seg=1, edge=5)


def crisp(p):
    """Hodge's, plain, under the radiator since the spring."""
    v = p.v
    b = LITTER["crisp"]
    r = kit.random.Random(3)
    w = [r.uniform(0, 6) for _ in range(4)]

    def fn(a, c):
        x, y = 1.50 * a * math.sqrt(1 - c * c * 0.5), 1.18 * c * math.sqrt(1 - a * a * 0.5)
        k = 1 + 0.05 * math.sin(math.atan2(c, a) * 3 + w[0]) + 0.03 * math.sin(math.atan2(c, a) * 7 + w[1])
        z = 0.42 * a * a - 0.26 * c * c + 0.05 * math.sin(a * 4 + w[2]) * math.sin(c * 5 + w[3])
        return Vector((x * k, y * k, z + 0.4))
    fk.sheet(v, fn, linspace(-1, 1, 12), linspace(-1, 1, 9), L, lambda a, c: place(b, (a + 1) / 2, (c + 1) / 2), 0.07, under=L, underuv=lambda a, c: place(b, (1 - a) / 2, (c + 1) / 2), wear=0.5)


def peanut(p):
    v = p.v
    b = LITTER["peanut"]
    n, m = 14, 14
    X = [-1.12 * math.cos(math.pi * i / m) for i in range(m + 1)]
    r = kit.random.Random(2)

    def rad_(x):
        s = max(0.0, 1 - (abs(x) / 1.125) ** 5) ** 0.5
        return s * (0.40 + 0.09 * math.cos((x + 0.52) * 3.3) + 0.03 * smooth(0.2, -0.8, x))
    rows = []
    for i, x in enumerate(X):
        q = rad_(x) if 0 < i < m else 0.03
        rows.append([Vector((x, 0.10 * x * x + q * math.cos(TAU * j / n) * (1 + 0.05 * math.cos(3 * TAU * j / n)), q * math.sin(TAU * j / n) * 0.93)) * r.uniform(0.985, 1.015) for j in range(n)])
    lo = min(k.z for q in rows for k in q)
    with v.at(0, 0, -lo), v.part():
        for i in range(m):
            for j in range(n):
                k = (j + 1) % n
                f = [rows[i][j], rows[i][k], rows[i + 1][k], rows[i + 1][j]]
                v.face(f, L, [place(b, i_ / m, fold(2 * j_ / n)) for i_, j_ in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))], smooth=True, out=sum(f, Vector()) / 4 - Vector(((X[i] + X[i + 1]) / 2, 0.10 * X[i] ** 2, 0)))
        for q, x in ((rows[0], -1), (rows[-1], 1)):
            v.face(q, L, [place(b, 0.02, 0.5)] * n, out=(x, 0, 0))
        lump(v, (1.13, 0.13, 0.0), (0.07, 0.05, 0.05), "hull", 3, 6, 4, 0.2)
    bar_col(p.c, 0.42, -1.0, 1.0, 8)


def popcorn(p):
    v = p.v
    r = kit.random.Random(21)
    A = [((0.0, 0.0, 0.46), 0.46), ((0.42, 0.10, 0.40), 0.38), ((-0.40, 0.22, 0.36), 0.33), ((-0.10, -0.40, 0.34), 0.36), ((0.20, 0.34, 0.70), 0.27), ((-0.26, -0.08, 0.82), 0.34), ((0.26, -0.28, 0.72), 0.25), ((-0.30, -0.38, 0.62), 0.19)]
    for i, (at, q) in enumerate(A):
        o, k = r.uniform(0, TAU), 2 + i % 2
        fn = lambda d, o=o, k=k: 1 + 0.10 * math.cos(k * math.atan2(d.y, d.x) + o) * (1 - d.z * d.z) + 0.07 * math.cos(3 * d.z + o)          # noqa: E731
        lump(v, at, (q, q * r.uniform(0.80, 1.05), q * r.uniform(0.80, 1.0)), "popcorn", 40 + i, 10, 6, 0.03, turn=(r.uniform(-50, 50), r.uniform(-50, 50), 0), dirt=1.3, fn=fn)
    lump(v, (0.02, -0.12, 0.60), (0.20, 0.17, 0.26), "hull", 60, 8, 4, 0.12, turn=(62, 0, 20))          # what is left of its shell, in the cleft
    with p.c.at(0, 0, 0.5):
        p.c.ball(0.58, n=10, m=5, sz=0.86)


def corn(p):
    """The one that did not."""
    lump(p.v, (0, 0, 0.2), (0.30, 0.23, 0.17), "hull", 3, 12, 8, 0.02, fn=lambda d: 1 - 0.36 * smooth(0.1, 1.0, d.x) + 0.06 * abs(d.y), turn=(0, 90, 0))
    lump(p.v, (0.20, 0, 0.2), (0.075, 0.075, 0.06), "ivory", 4, 8, 4, 0.1)


def nut(p):
    """What was in the other peanut, still in its skin."""
    lump(p.v, (0, 0, 0.25), (0.25, 0.27, 0.48), "kernel", 3, 12, 9, 0.02, fn=lambda d: 1 - 0.10 * abs(d.x) ** 0.5 * (d.x > 0) + 0.05 * smooth(0.2, -0.8, d.z), turn=(0, 90, 0))
    lump(p.v, (0.45, 0, 0.27), (0.07, 0.05, 0.05), "ivory", 5, 6, 4, 0.1)


def raisin(p):
    w = [bits.wavy(s, 2, 3, 5) for s in (1, 2, 3)]

    def fn(d):
        a, b = math.atan2(d.y, d.x), math.acos(kit.clamp(d.z, -1, 1))
        return 1 + 0.10 * w[0](a + b * 1.5) * math.sin(b) + 0.09 * abs(math.sin(a * 3 + 4 * b)) * math.sin(b) + 0.05 * w[2](b * 2)
    lump(p.v, (0, 0, 0.24), (0.44, 0.31, 0.23), "raisin", 5, 16, 9, 0.045, fn=fn)


def crumbs(p):
    """Not one thing but a place where somebody ate standing up."""
    v = p.v
    r = kit.random.Random(17)
    for i in range(11):
        a, q = r.uniform(0, TAU), 1.25 * r.random() ** 0.6
        s = lerp(0.26, 0.07, (i / 10) ** 0.6)
        bits.crumb(v, s, ("crumb", "biscuit", "crumb", "crust")[i % 4] if i % 4 != 3 else "crumb", 70 + i, 6, r.uniform(0.5, 0.85), (q * math.cos(a), q * math.sin(a) * 0.8, 0))


def teabag(p):
    """Adequate. It has been in, and it has been trodden on."""
    v, c = p.v, p.c
    s, b = 1.9, LITTER["teabag"]
    w = [bits.wavy(q, 1, 2, 3) for q in (4, 5)]
    side = lambda x, y: (x * (1 - 0.05 * y * y) + 0.05 * w[0](y * 2), y * (1 - 0.06 * x * x) + 0.05 * w[1](x * 2))          # noqa: E731
    full = lambda x, y: (max(0.0, 1 - (abs(x) / 0.90) ** 5) * max(0.0, 1 - (abs(y) / 0.90) ** 5)) ** 0.75          # noqa: E731
    lift = lambda x, y: 0.30 * smooth(1.25, 1.95, x + y) + 0.16 * smooth(-1.2, -1.9, x + y)          # noqa: E731

    def top(x, y):
        a, q = side(x, y)
        return Vector((a * s, q * s, 0.05 + lift(x, y) + full(x, y) * (0.40 + 0.16 * kit.fbm((x * 2.2, y * 2.2, 1.0), 1.0, 2, 4))))

    def low(x, y):
        a, q = side(x, y)
        return Vector((a * s, q * s, 0.015 + lift(x, y) * (1 - 0.6 * full(x, y))))
    us = [-1, -0.9, -0.72, -0.4, 0.0, 0.4, 0.72, 0.9, 1]
    uv = lambda x, y: place(b, (x + 1) / 2, (y + 1) / 2)          # noqa: E731
    with v.part():
        v.grid(top, us, us, L, uv=uv, smooth=True)
        v.grid(low, [-1, -0.5, 0.0, 0.5, 1], [-1, -0.5, 0.0, 0.5, 1], L, uv=uv, smooth=True, flip=True)
        rim = [(u, -1) for u in us] + [(1, u) for u in us[1:]] + [(u, 1) for u in us[-2::-1]] + [(-1, u) for u in us[-2:0:-1]]
        for e, f in zip(rim, rim[1:] + rim[:1]):
            v.face([low(*e), low(*f), top(*f), top(*e)], L, [uv(*e), uv(*f), uv(*f), uv(*e)], out=Vector((e[0] + f[0], e[1] + f[1], 0)))
    # string and label
    a = top(0.86, 0.95)
    P = through([a - Vector((0.2, 0.2, 0.0)), a + UP * 0.03, a + Vector((0.45, 0.10, -0.18)), Vector((2.75, 1.45, 0.05)), Vector((2.95, 0.75, 0.05)), Vector((2.65, 0.25, 0.06))], 0.28)
    i0 = len(v.F)
    v.tube(P, 0.034, 5, L)
    for f in range(i0, len(v.F)):
        v.FU[f] = tuple(place(LITTER["thread"], fold(y), 0.3 + 0.2 * fold(x * 4)) for x, y in v.FU[f])
    tag = LITTER["tag"]
    with v.at(2.75, -0.40, 0.035, rz=-14):
        fn = lambda x, y: Vector(((x - 0.5) * 1.45, (y - 0.5) * 1.25, 0.02 + 0.22 * smooth(0.55, 1.0, x) * smooth(1.0, 0.2, y)))          # noqa: E731
        fk.sheet(v, fn, linspace(0, 1, 4), linspace(0, 1, 3), L, lambda x, y: place(tag, x, y), 0.03, under=L, underuv=lambda x, y: place(LITTER["puzzle_back"], x, y))
    c.box(3.0, 3.0, 0.40, (0, 0, 0.20))


def pill(p):
    """Fifty milligrams, scored, in case half would do."""
    v = p.v
    b = LITTER["pill"]
    R, n = 0.32, 20
    prof = [(0.0, 0.0), (0.20, 0.012), (R - 0.035, 0.05), (R, 0.075), (R, 0.155), (R - 0.035, 0.18), (0.20, 0.218), (0.0, 0.23)]
    for up in (0, 1):
        q = prof[4:] if up else prof[:4]
        fk.spin(v, q, n, L, lambda a, j, q=q, up=up: disc(b, (1 if up else -1) * q[j][0] / R * math.cos(TAU * a), q[j][0] / R * math.sin(TAU * a), 0.96), wear=0.3)
    fk.spin(v, prof[3:5], n, L, lambda a, j: disc(b, math.cos(TAU * a), math.sin(TAU * a), 0.96 - 0.05 * j), wear=0.2)


# ---------------------------------------------------------------- the rest

def dead_fly(p):
    """On its back. It saw the light in there and thought it was a way out."""
    v = p.v
    x0, y0, x1, y1 = LITTER["fly"]
    hind, chest, eye = (x0, y0, x1, (y0 + y1) // 2), (x0, (y0 + y1) // 2, (x0 + x1) // 2, y1), ((x0 + x1) // 2, (y0 + y1) // 2, x1, y1)
    z = 0.19
    lump(v, (0, -0.20, z), (0.175, 0.265, 0.150), hind, 1, 10, 8, 0.02, turn=(90, 0, 0), fn=None)
    lump(v, (0, 0.125, z + 0.005), (0.145, 0.150, 0.135), chest, 2, 10, 6, 0.03)
    lump(v, (0, 0.305, z - 0.02), (0.10, 0.07, 0.10), chest, 3, 8, 5, 0.03)
    for sg in (-1, 1):
        lump(v, (sg * 0.082, 0.318, z - 0.015), (0.068, 0.068, 0.092), eye, 4, 8, 5, 0.0)
        # wings, flat on the floor under it
        O = [(0.06, 0.13), (0.17, 0.02), (0.36, -0.22), (0.44, -0.42), (0.42, -0.53), (0.32, -0.55), (0.19, -0.42), (0.08, -0.12)]
        w = LITTER["wing"]
        U = [place(w, kit.clamp((0.18 - y) / 0.75), kit.clamp(0.9 - (x * 0.8 + y * 0.42 + 0.02) * 1.6)) for x, y in O]
        for d, q in ((1, O), (-1, O)):
            v.face([(sg * x, y, 0.02 + 0.02 * d * 0.2 + 0.05 * smooth(-0.3, -0.55, y)) for x, y in q], L, U, out=(0, 0, d))
        for k, (y, out, back) in enumerate(((0.20, 0.17, 0.13), (0.12, 0.25, 0.02), (0.04, 0.21, -0.14))):
            P = [Vector((sg * 0.05, y, z + 0.09)), Vector((sg * out, y + back * 0.6, z + 0.24 + 0.03 * k)), Vector((sg * (out - 0.11), y + back * 1.2, z + 0.36)), Vector((sg * (out - 0.21 + 0.05 * k), y + back * 1.1, z + 0.29))]
            i0 = len(v.F)
            v.tube(P, 0.014, 4, L, radii=[0.018, 0.015, 0.010, 0.005], caps=False)
            for f in range(i0, len(v.F)):
                v.FU[f] = tuple(place(chest, 0.1 + 0.2 * fold(b * 3), 0.1 + 0.2 * fold(a * 9)) for a, b in v.FU[f])


def receipt_ball(p):
    """Glue, glue, glue, plasters, glue. Thrown at the bin."""
    v, c = p.v, p.c
    b = LITTER["receipt"]
    r = kit.random.Random(14)
    P, F = ico(2)
    # folds: planes that push in what is beyond them, and a fine crumple
    cuts = [(Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized(), r.uniform(0.74, 0.92)) for _ in range(16)] + [(Vector((0.1, 0.05, -1)).normalized(), 0.72)]
    R = 0.98
    q = []
    for d in P:
        k = min([1.0] + [t / max(1e-3, d.dot(n)) for n, t in cuts if d.dot(n) > 0.05])
        q.append(d * R * kit.clamp(k, 0.6, 1.0) * (r.uniform(0.83, 1.04) if d.z > -0.6 else 1.0))
    lo = min(a.z for a in q)
    q = [Vector((a.x, a.y * 0.94, a.z - lo)) for a in q]
    with v.part():
        for f in F:
            t = [q[i] for i in f]
            n = kit.newell(t).normalized()
            ax = max(range(3), key=lambda i: abs(n[i]))
            A, B = ((1, 2), (0, 2), (0, 1))[ax]
            sg = 1 if n[ax] * (1, -1, 1)[ax] > 0 else -1
            o = (0.35 * ax, 1.1 * ax + (0.6 if sg < 0 else 0.0))
            v.face(t, L, [place(b, fold(0.5 + (sg * a[A] + o[0]) / 3.6), fold(0.25 + (a[B] + o[1]) / 6.3)) for a in t], out=sum(t, Vector()) - Vector((0, 0, -3 * lo)), wear=0.55)
    with c.at(0, 0, -lo):
        c.ball(R * 0.86, n=10, m=6)


def dust_bunny(p):
    """Three metres of what falls off people. It moves when a door opens."""
    v = p.v
    r = kit.random.Random(33)
    lint, fib = LITTER["lint"], LITTER["fibre"]
    K = [((0.0, 0.0, 0.66), (0.92, 0.72, 0.60)), ((0.70, 0.20, 0.50), (0.56, 0.50, 0.44)), ((-0.68, -0.14, 0.47), (0.58, 0.48, 0.42)), ((0.08, 0.34, 0.92), (0.52, 0.44, 0.38))]
    for i, (at, R) in enumerate(K):
        lump(v, at, R, "lint", 80 + i, 10, 6, 0.13, turn=(r.uniform(-60, 60), r.uniform(-60, 60), 0) if i == 0 else (0, 0, 0))

    def hair(P, w, k, s=None):
        """Flat strand, both sides, thinner to its end. k = which fibre."""
        n = len(P)
        s = s or Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)))
        b = lint if k is None else fib[k]
        u, y = r.uniform(0.02, 0.9), r.uniform(0.02, 0.8)
        E = []
        for i, q in enumerate(P):
            t = (P[min(n - 1, i + 1)] - P[max(0, i - 1)]).normalized()
            a = t.cross(s)
            a = a.normalized() if a.length > 1e-3 else UP
            E.append((q - a * w * (1 - 0.7 * i / (n - 1)), q + a * w * (1 - 0.7 * i / (n - 1))))
        for i in range(n - 1):
            (a0, a1), (b0, b1) = E[i], E[i + 1]
            f = [a0, a1, b1, b0] if i < n - 2 else [a0, a1, (b0 + b1) / 2]
            U = [place(b, u + c, y + d) for c, d in ((0, 0), (0.05, 0), (0.05, 0.15), (0, 0.15))][:len(f)]
            v.face(f, L, U, smooth=True, dirt=1.9)
            v.face(f[::-1], L, U[::-1], smooth=True, dirt=1.9)

    def skin(i, d, k=0.92):
        at, R = K[i]
        return Vector(at) + Vector((d.x * R[0], d.y * R[1], d.z * R[2])) * k

    def way(z=0.15):
        return Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(z, 1))).normalized()

    def on(q):
        q.z = max(0.03, q.z)
        return q
    pick = lambda q: r.choice((None, 0)) if r.random() < q else r.choice((3, 3, 1, 2))          # noqa: E731
    for i in range(150):          # nap
        d = way()
        a = skin((0, 1, 2, 3)[i % 4], d)
        hair([a, on(a + (d + way() * 0.75).normalized() * r.uniform(0.14, 0.42))], r.uniform(0.018, 0.036), pick(0.97))
    for i in range(52):          # strands that lean out
        d = way()
        a = skin((0, 1, 2, 0, 3)[i % 5], d)
        q = r.uniform(0.35, 0.95)
        m = on(a + (d + way() * 0.3).normalized() * q * 0.5)
        hair([a, m, on(m + (d + way() * 0.9).normalized() * q * 0.6)], r.uniform(0.010, 0.020), pick(0.72))
    for i in range(9):          # long ones go out and come back
        d, e = way(0.6), way(0.6)
        a, z = skin(i % 4, d), skin(i % 4, e)
        m = (a + z) / 2 + (d + e) * r.uniform(0.35, 0.6)
        hair([on(a.lerp(m, t).lerp(m.lerp(z, t), t)) for t in linspace(0, 1, 6)], 0.018, (3, 0, 1, 3, 2)[i % 5])
    bits.crumb(v, 0.15, "crumb", 5, 6, 0.8, (0.55, -0.44, 0.42))
    with v.at(-0.42, -0.72, 0.66, rz=24, rx=40):
        bits.match(v, 0.5, 9, 1.3)


def tin_lid(p):
    """Lid of a litre of Magnolia, the right way up for once: a bowl with a skin of paint in it."""
    v, c = p.v, p.c
    ST, PT = M("steel"), M("magnolia")
    n = 36
    prof = [(0.0, 0.0), (2.18, 0.0), (2.36, 0.03), (2.46, 0.12), (2.50, 0.33), (2.57, 0.40), (2.82, 0.40), (2.875, 0.36), (2.80, 0.30)]
    i0 = len(v.F)
    v.lathe(prof[1:][::-1], n, ST, wear=[0.3, 0.9, 0.5, 0.7, 0.3, 0.1, 0.0], uvr=2.4)          # from the rim inward: seen from above
    v.lathe([(2.80, 0.30), (2.55, 0.34), (2.53, 0.10), (2.40, 0.0), (0.0, 0.0)][::-1], n, ST, wear=0.2, uvr=2.4)
    fk.planar(v, i0)
    w = bits.wavy(9, 2, 3, 5, 7)
    edge = lambda t: 2.18 + 0.10 * w(t)          # noqa: E731
    rows = [(0.0, 0.075), (0.60, 0.065), (0.96, 0.07), (1.0, 0.008)]

    def pt(i, k):
        t = TAU * i / n
        q, z = rows[k]
        x, y = q * edge(t) * math.cos(t), q * edge(t) * math.sin(t)
        return Vector((x, y, z + (0.05 * kit.fbm((x * 0.8, y * 2.4, 3), 1.0, 2, 4) if k < 3 else 0)))
    with v.part():
        for k in range(len(rows) - 1):
            for i in range(n):
                q = [pt(i, k), pt(i, k + 1), pt((i + 1) % n, k + 1), pt((i + 1) % n, k)]
                v.face(q[:3] if k == 0 else q, PT, out=UP, smooth=True)
        # a run over the edge, where it was poured from
        way = [(2.12, 0.085), (2.36, 0.09), (2.44, 0.15), (2.47, 0.34), (2.54, 0.43), (2.69, 0.455), (2.86, 0.435), (2.925, 0.36), (2.93, 0.2), (2.93, 0.05)]
        tongue = lambda a: 0.35 + 0.65 * abs(math.sin(a * 7.5 + 0.6)) ** 0.7 * (0.5 + 0.5 * math.cos(a * 4))          # noqa: E731

        def run(a, k):          # a = across, -1..1; k = number of the point on the way
            wide = lerp(0.66, 0.24, smooth(-0.5, 4.5, k)) * (1 + 0.10 * math.sin(k * 1.9 + a))
            q, z = way[int(k)]
            if k >= 8:
                z = lerp(0.36, z, tongue(a) if k == 8 else tongue(a) ** 0.8)
            t = -math.pi / 2 + a * wide + 0.12
            q -= 0.03 * smooth(0.6, 1.0, abs(a)) if 2 < k else 0.0
            return Vector((q * math.cos(t), q * math.sin(t), z - 0.03 * smooth(0.7, 1.0, abs(a)) * (3 < k < 7)))
        v.grid(run, linspace(-1, 1, 13), list(range(10)), PT, smooth=True, flip=True)
    c.lathe([(0.0, -0.05), (3.45, -0.05), (3.45, 0.0), (3.15, 0.14), (2.92, 0.38), (2.62, 0.42), (2.40, 0.16), (2.05, 0.07), (0.0, 0.07)], 24)
    fk.shade(v, [(1.4, 1.2, 0.05), (-1.3, 0.4, 0.05)], 0.35, 0.7)


# ---------------------------------------------------------------- the list

LIGHT, MEDIUM, HEAVY = "light", "medium", "heavy"
HEFT = {LIGHT: 1.2, MEDIUM: 0.95, HEAVY: 0.7}
# id: (builder, weight, sound, pitch, db, what it is)
THINGS = {
    "bottle_cap": (bottle_cap, LIGHT, "ping", 1.5, -8, "Crown cap of Old Regret, bent by the opener."),
    "bottle_cap_open": (bottle_cap_open, LIGHT, "ping", 1.4, -8, "The same, on its back, seal up."),
    "penny": (penny, MEDIUM, "ping", 1.1, -7, "Old penny, Moorside Urban District 1911, a pigeon on it."),
    "wash_token": (wash_token, MEDIUM, "ping", 1.3, -8, "Brass token of the wash house: one dry, not money."),
    "battery_aa": (battery_aa, HEAVY, "crate_land", 1.7, -5, "Kaput, AA, dead and leaking."),
    "battery_aaa": (battery_aaa, MEDIUM, "crate_land", 2.0, -7, "Kaput, AAA, dead."),
    "paper_clip": (paper_clip, LIGHT, "ping", 1.8, -12, "Paper clip that somebody has been thinking with."),
    "screw": (screw, MEDIUM, "ping", 1.0, -8, "Steel wood screw, cross head."),
    "screw_brass": (screw_brass, MEDIUM, "ping", 1.2, -9, "Short brass screw, slotted."),
    "screw_block": (screw_block, HEAVY, "crate_land", 0.9, -2, "Piece of the broken table with a wood screw standing in it."),
    "wing_nut": (wing_nut, MEDIUM, "ping", 0.9, -8, "Wing nut."),
    "nail_bent": (nail_bent, MEDIUM, "ping", 0.95, -9, "Rusty nail that met a knot."),
    "drawing_pin": (drawing_pin, LIGHT, "ping", 1.9, -10, "Brass drawing pin, point up."),
    "cable_tie": (cable_tie, LIGHT, "crate_land", 2.2, -14, "Cable tie, cut, still round something that is gone."),
    "pencil_stub": (pencil_stub, LIGHT, "crate_land", 1.8, -8, "Three inches of a pencil of the Moorside Education Committee."),
    "rubber": (rubber, MEDIUM, "land_soft", 1.4, -4, "Erratum rubber. Removes most of it."),
    "dice": (dice, MEDIUM, "crate_land", 1.6, -5, "A die that says one."),
    "domino": (domino, MEDIUM, "crate_land", 1.5, -4, "One domino on its back, five and two; Old Regret, return to bar."),
    "domino_row": (domino_row, MEDIUM, "crate_land", 1.5, -4, "Nine dominoes set up 1.36 m apart, nodes domino_1 (at the end towards you) to domino_9, origin of each under its foot."),
    "marble": (marble, MEDIUM, "glass_tinkle", 1.4, -8, "Glass marble."),
    "marble_big": (marble_big, HEAVY, "glass_tinkle", 1.0, -5, "Big glass marble."),
    "puzzle_piece": (puzzle_piece, LIGHT, "crate_land", 2.1, -11, "The piece with the bird, missing since 2006."),
    "raffle_ticket": (raffle_ticket, LIGHT, "land_soft", 2.0, -12, "Thursday Club grand draw, number 114. First prize a ham (claimed)."),
    "matchbox": (matchbox, MEDIUM, "crate_land", 1.5, -5, "Martyr safety matches, drawer half out, three left."),
    "match": (match, LIGHT, "crate_land", 2.4, -14, "Match."),
    "match_burnt": (match_burnt, LIGHT, "crate_land", 2.4, -15, "Match, used."),
    "cig_end": (cig_end, LIGHT, "land_soft", 1.8, -10, "End of a Chaplain King Size."),
    "cig_end_flat": (cig_end_flat, LIGHT, "land_soft", 1.7, -10, "Another, put out with a shoe."),
    "cork": (cork, MEDIUM, "crate_land", 1.4, -7, "Wine cork, bottled in the garage in 2009."),
    "paint_bottle": (paint_bottle, HEAVY, "crate_land", 1.2, -3, "Dropper bottle of Drab model paint, No. 15, other mud, its nozzle set solid."),
    "tin_lid": (tin_lid, MEDIUM, "crash_light", 1.6, -5, "Lid of a litre of Magnolia, a shallow bowl with a skin of paint in it."),
    "biscuit_half": (biscuit_half, MEDIUM, "bullet_impact_dirt", 0.9, 0, "Half a Sensible tea biscuit."),
    "crisp": (crisp, LIGHT, "bullet_impact_dirt", 1.4, -3, "Crisp."),
    "peanut": (peanut, LIGHT, "crate_land", 1.9, -8, "Peanut in its shell."),
    "popcorn": (popcorn, LIGHT, "land_soft", 1.6, -6, "Popcorn. There has never been a cinema."),
    "corn": (corn, LIGHT, "crate_land", 2.2, -12, "The one that did not."),
    "nut": (nut, LIGHT, "crate_land", 2.1, -10, "The peanut itself, in its red skin."),
    "raisin": (raisin, LIGHT, "land_soft", 1.5, -8, "Raisin, or so one hopes."),
    "crumbs": (crumbs, LIGHT, "bullet_impact_dirt", 1.6, -6, "Eleven crumbs as one piece, for a corner: better left lying than kicked about."),
    "teabag": (teabag, MEDIUM, "land_soft", 0.9, -1, "Adequate tea, used, with its string and label."),
    "pill": (pill, LIGHT, "crate_land", 2.3, -13, "Round pill, scored, 50."),
    "dead_fly": (dead_fly, LIGHT, "land_soft", 2.2, -14, "Bluebottle on its back."),
    "receipt_ball": (receipt_ball, LIGHT, "land_soft", 1.8, -8, "Crumpled receipt of the Hobby Hole."),
    "dust_bunny": (dust_bunny, LIGHT, "land_soft", 0.8, -4, "Ball of fluff, three metres, hair, a crumb and a match in it. No collision: one drives through it."),
}
SHARP = {"drawing_pin": "tip", "nail_bent": None, "screw_block": None}
STAY = {"crumbs"}
IDS = list(THINGS)
SHOTS = {}
SMOOTH = {"paper_clip": 62, "dead_fly": 62, "teabag": 62, "raisin": 75, "corn": 60, "nut": 60, "popcorn": 75, "peanut": 60, "dust_bunny": 80, "battery_aa": 45, "wing_nut": 50, "pill": 50, "cig_end_flat": 60, "crisp": 60}


def note(p):
    """One line of litter.json: sizes in the axes of the game."""
    sid = p.name
    P = kit.np.array([q for g in [p.v] + [g for g, _ in p.extra if not g.iscol] for q in g.P])
    s = P.max(0) - P.min(0)
    x, y, z = (round(float(q), 2) for q in s)
    fn, w, snd, pitch, db, what = THINGS[sid]
    long_ = max(x, y) > 1.55 * min(x, y)
    d = {"what": what, "size": [x, z, y], "weight": w, "r": 0.0 if long_ else round((x + y) / 4 * 0.92, 2), "heft": HEFT[w], "snd": snd, "pitch": pitch, "db": db}
    if sid in SHARP:
        d["sharp"] = SHARP[sid] or True
    if sid in STAY:
        d["stay"] = True
    if sid == "domino_row":
        d["nodes"] = [g.name for g, _ in p.extra if not g.iscol]
        d["size_each"] = [1.54, 3.07, 0.48]
    path = os.path.join(fk.OUT, "litter.json")
    old = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    old[sid] = d
    about = ("Small loose things of Act 3, all in this folder as <name>.glb (kind for the map: floor/<name>). size = x, height, z in metres; r = half its width as "
             "Litter.KINDS wants it, 0 for what is longer than wide; weight = light, medium or heavy, heft a proposal for it; snd, pitch, db: proposals out of sfx.json; "
             "sharp = hurts tyres (or the node at its point); stay = better not kicked about.")
    kit.write_json("litter", {"_about": about, **{k: old[k] for k in IDS if k in old}})


def BUILD(sid):
    fn = THINGS[sid][0]
    big = sid in ("dust_bunny", "teabag", "tin_lid", "screw_block", "domino_row", "biscuit_half", "matchbox", "paint_bottle")
    p = fk.Piece(sid, seed=800 + IDS.index(sid), reach=1.2 if big else 0.7, rays=40, rise=0.12, grime=0.30, sharp=SMOOTH.get(sid, 38.0))
    fn(p)
    if sid != "domino_row":
        settle(p)
    note(p)
    return p


assert atlas and lerp and smoother
