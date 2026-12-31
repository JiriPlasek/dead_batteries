"""Small things that also lie in and on the big ones: butts, matches, ash, crumbs, shards. All of it on one sheet (floor_litter).
Everything is built round the local origin; put it in place with g.at(...)."""
import math

import atlas
import fk
import kit
from atlas import LITTER
from fk import M, UP, Vector, lerp, linspace, rad

TAU = math.tau
L = M("litter")


def place(box, a, b, inset=2.0):
    """Shares across and up of a box on the sheet."""
    x0, y0, x1, y1 = box
    return atlas.uv(lerp(x0 + inset, x1 - inset, a), lerp(y1 - inset, y0 + inset, b))


def disc(box, x, y, k=0.97):
    """A point -1..1 on one of the round places."""
    cx, cy, r = box
    return atlas.uv(cx + x * r * k, cy - y * r * k)


def fold(q):
    """0..1 and back again, for a patch that must cover more than it has."""
    q = q % 2.0
    return q if q <= 1.0 else 2.0 - q


def spread(name, metres):
    """Place on a patch that repeats by turning back: metres along, metres across."""
    box = LITTER[name]
    return lambda x, y: place(box, fold(x / metres), fold(y / metres))


def round_uv(g, i0, box, L0, d=(0, 0, 1), o=(0, 0, 0), around=1.0, flip=False):
    """Wraps a box once round everything from face i0 on: the box's width along d (L0 metres from o), its height round it."""
    if g.iscol:
        return
    m = g.M.to_3x3()
    d = (m @ Vector(d)).normalized()
    o = g.M @ Vector(o)
    s = (m @ Vector((1, 0, 0)))
    s = s - d * s.dot(d)
    if s.length < 0.1:
        s = m @ Vector((0, 1, 0))
        s = s - d * s.dot(d)
    s.normalize()
    u = d.cross(s)
    for f in range(i0, len(g.F)):
        q = [Vector(g.P[v]) - o for v in g.F[f]]
        w = [math.atan2(p.dot(u), p.dot(s)) % TAU for p in q]
        if max(w) - min(w) > math.pi:
            w = [k + TAU if k < math.pi else k for k in w]
        g.FU[f] = tuple(place(box, min(1.0, max(0.0, (1 - p.dot(d) / L0) if flip else p.dot(d) / L0)), min(1.0, k / TAU * around)) for p, k in zip(q, w))


def face_disc(g, r, z, box, n=16, up=True, wear=0.0, k=0.97, hole=None):
    """Printed round face. hole = (radius, height) of a sunk middle."""
    P = [(math.cos(TAU * i / n), math.sin(TAU * i / n)) for i in range(n)]
    if hole:
        q, h = hole
        for i in range(n):
            a, b = P[i], P[(i + 1) % n]
            g.face([(a[0] * r, a[1] * r, z), (b[0] * r, b[1] * r, z), (b[0] * q, b[1] * q, h), (a[0] * q, a[1] * q, h)], L,
                   [disc(box, *a, k), disc(box, *b, k), disc(box, b[0] * q / r, b[1] * q / r, k), disc(box, a[0] * q / r, a[1] * q / r, k)], out=(0, 0, 1 if up else -1), smooth=True)
        r, z = q, h
        P = [(a * q / r, b * q / r) for a, b in P]
    g.face([(a * r, b * r, z) for a, b in P], L, [disc(box, a, b, k) for a, b in P], out=(0, 0, 1 if up else -1), wear=wear)


def butt(g, length=1.9, bend=0.0, r=0.253, n=10, crush=0.25, seed=0, ash=False):
    """End of a cigarette along +X, its filter at the origin, lying on z = 0."""
    if g.iscol:
        return
    R = kit.random.Random(seed)
    xs = [0.0, 0.05, 0.55, 1.05, 1.22, 1.42, 1.62, 1.80, 1.90]
    xs = [x * length / 1.9 if x > 1.05 else x for x in xs]
    rings = []
    for i, x in enumerate(xs):
        k = max(0.0, (x - 0.9) / (length - 0.9))
        a = bend * k
        c = Vector((x if x < 0.9 else 0.9 + math.sin(a) / max(a, 1e-6) * (x - 0.9) if a > 1e-4 else x, (1 - math.cos(a)) / max(a, 1e-6) * (x - 0.9) if a > 1e-4 else 0.0, 0))
        q = r * (0.93 if i in (0,) else 1.0) * (1 - 0.10 * k)
        fl = 1 - crush * k * R.uniform(0.6, 1.0)
        c.z = q * fl + 0.004
        jag = 0.0
        rings.append([Vector((c.x - math.sin(a) * math.cos(TAU * j / n) * q + jag, c.y + math.cos(a) * math.cos(TAU * j / n) * q * (1 + 0.5 * (1 - fl)),
                              c.z + math.sin(TAU * j / n) * q * fl + (R.uniform(-0.03, 0.03) if 3 < i < 8 else 0))) for j in range(n)])
    rings[-1] = [p + Vector((R.uniform(-0.10, 0.06), R.uniform(-0.04, 0.04), R.uniform(-0.03, 0.03))) for p in rings[-1]]
    box = LITTER["cig"]
    with g.part():
        for i in range(len(xs) - 1):
            for j in range(n):
                k = (j + 1) % n
                g.face([rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]], L,
                       [place(box, xs[i] / length, j / n), place(box, xs[i] / length, (j + 1) / n), place(box, xs[i + 1] / length, (j + 1) / n), place(box, xs[i + 1] / length, j / n)],
                       smooth=True, out=(rings[i][j] + rings[i][k]) / 2 - sum(rings[i], Vector()) / n)
        for ring, bx, sg in ((rings[0], LITTER["filter"], -1), (rings[-1], LITTER["burnt"], 1)):
            m = sum(ring, Vector()) / n - Vector((0.05 * sg, 0, 0))
            for j in range(n):
                k = (j + 1) % n
                g.face([ring[j], ring[k], m], L, [disc(bx, math.cos(TAU * j / n), math.sin(TAU * j / n)), disc(bx, math.cos(TAU * k / n), math.sin(TAU * k / n)), disc(bx, 0, 0)], out=(sg, 0, 0), smooth=True)


def match(g, burnt=0.0, seed=0, length=2.75):
    """A match along +X lying on z = 0, its head far away. burnt = share of the wood that is charcoal."""
    if g.iscol:
        return
    R = kit.random.Random(seed)
    a = 0.066
    xs = [0.0, 0.03, length * 0.5, length * (1 - max(burnt, 0.06)), length * 0.95, length]
    xs = sorted({round(x, 4) for x in xs})

    def at(x):
        k = max(0.0, (x / length - (1 - burnt)) / max(burnt, 1e-6)) if burnt else 0.0
        return Vector((x - 0.10 * k * k, 0.30 * k * k * burnt * 1.4, a + 0.30 * k * k * burnt)), a * (1 - 0.35 * k)
    with g.part():
        for x0, x1 in zip(xs, xs[1:]):
            (c0, r0), (c1, r1) = at(x0), at(x1)
            ch = burnt and x1 / length > 1 - burnt + 1e-3
            box = LITTER["char"] if ch else LITTER["match"]
            u = (lambda x: (x / length - (1 - burnt)) / burnt) if ch else (lambda x: x / length)
            for j in range(4):
                q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
                e, f = q[j], q[(j + 1) % 4]
                p = [c0 + Vector((0, e[0] * r0, e[1] * r0)), c0 + Vector((0, f[0] * r0, f[1] * r0)), c1 + Vector((0, f[0] * r1, f[1] * r1)), c1 + Vector((0, e[0] * r1, e[1] * r1))]
                g.face(p, L, [place(box, u(x0), j / 4), place(box, u(x0), (j + 1) / 4), place(box, u(x1), (j + 1) / 4), place(box, u(x1), j / 4)], out=sum(p, Vector()) / 4 - (c0 + c1) / 2, wear=0.4)
        c0, r0 = at(0.0)
        g.face([c0 + Vector((0, a_ * r0, b_ * r0)) for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))], L, [place(LITTER["match"], q, w) for q, w in ((0, 0), (0.04, 0), (0.04, 0.2), (0, 0.2))], out=(-1, 0, 0))
        c, _ = at(length)
        box = LITTER["char"] if burnt else LITTER["head"]
        rr = 0.085 if burnt else 0.125
        n, m = 7, 5
        i0 = len(g.F)
        P = [[c + Vector((-0.13 + 0.17 * (1 - math.cos(math.pi * i / m)) * 1.0, math.cos(TAU * j / n) * rr * math.sin(math.pi * i / m) * R.uniform(0.9, 1.1), math.sin(TAU * j / n) * rr * math.sin(math.pi * i / m))) for j in range(n)] for i in range(m + 1)]
        for i in range(m):
            for j in range(n):
                k = (j + 1) % n
                g.face([P[i][j], P[i][k], P[i + 1][k], P[i + 1][j]], L, [place(box, 0.55 + 0.4 * s if burnt else s, t) for s, t in ((i / m, j / n), (i / m, (j + 1) / n), ((i + 1) / m, (j + 1) / n), ((i + 1) / m, j / n))],
                       smooth=True, out=(P[i][j] + P[i + 1][k]) / 2 - c - Vector((0.04, 0, 0)))
        assert i0


def crumb(g, r=0.3, box="crumb", seed=0, n=7, flat=0.75, at=(0, 0, 0)):
    """Broken lump of something eaten."""
    if g.iscol:
        return
    R = kit.random.Random(seed)
    m = 4
    B = LITTER[box]
    o, q = R.random() * 0.3, R.random() * 0.3
    with g.at(*at), g.part():
        P = []
        for i in range(m + 1):
            t = math.pi * i / m
            P.append([Vector((math.sin(t) * math.cos(TAU * j / n), math.sin(t) * math.sin(TAU * j / n), math.cos(t) * flat)) * r * R.uniform(0.75, 1.2) for j in range(n)] if 0 < i < m
                     else [Vector((0, 0, math.cos(t) * flat * r))] * n)
        lo = min(p.z for ring in P for p in ring)
        P = [[p - Vector((0, 0, lo + 0.03 * r)) for p in ring] for ring in P]
        for i in range(m):
            for j in range(n):
                k = (j + 1) % n
                g.face([P[i][j], P[i + 1][j], P[i + 1][k], P[i][k]], L, [place(B, o + 0.7 * s, q + 0.7 * t) for s, t in ((j / n, i / m), (j / n, (i + 1) / m), ((j + 1) / n, (i + 1) / m), ((j + 1) / n, i / m))],
                       smooth=False, out=(P[i][j] + P[i + 1][k]) / 2 - Vector((0, 0, r * flat - lo * 0)) * 0.8, wear=0.3)


def split(p, k, at):
    """The two parts of a polygon beside the plane where coordinate k is `at`."""
    lo, hi = [], []
    for a, b in zip(p, p[1:] + p[:1]):
        if a[k] <= at:
            lo.append(a)
        if a[k] >= at:
            hi.append(a)
        if (a[k] - at) * (b[k] - at) < 0:
            m = a.lerp(b, (at - a[k]) / (b[k] - a[k]))
            m[k] = at
            lo.append(m)
            hi.append(m.copy())
    return lo, hi


def mosaic(g, q, name="ash", metres=3.75, mat=None, smooth=True, dirt=1.0, out=UP, off=(0.0, 0.0), wear=0.0):
    """A face covered with a patch of the sheet seen from above. The patch repeats by turning back, so the face is cut where it turns."""
    box = LITTER[name] if isinstance(name, str) else name
    parts = [[Vector(p) for p in q]]
    for k in (0, 1):
        al = [p[k] for p in sum(parts, [])]
        lo, hi = min(al), max(al)
        for i in range(math.floor((lo - off[k]) / metres) + 1, math.ceil((hi - off[k]) / metres)):
            nxt = []
            for p in parts:
                nxt += [x for x in split(p, k, i * metres + off[k]) if len(x) >= 3]
            parts = nxt
    for p in parts:
        n = len(p)
        if Vector.cross(p[1] - p[0], p[2] - p[0]).length < 1e-7 and n == 3:
            continue
        ce = [math.floor((sum(x[k] for x in p) / n - off[k]) / metres) for k in (0, 1)]
        uv = []
        for x in p:
            s = [min(1.0, max(0.0, (x[k] - off[k]) / metres - ce[k])) for k in (0, 1)]
            uv.append(place(box, *[1 - a if ce[k] % 2 else a for k, a in enumerate(s)]))
        g.face(p, mat or L, uv, smooth=smooth, out=out, dirt=dirt, wear=wear)


def heap(g, c, fn, us, vs, name="ash", metres=3.75, mat=None, smooth=True, skip=None, dirt=1.0):
    """Loose stuff on the floor: fn(u, v) is its surface (looks up). The collision gets a closed lump."""
    if g is not None and not g.iscol:
        for u0, u1 in zip(us, us[1:]):
            for v0, v1 in zip(vs, vs[1:]):
                if skip and skip((u0 + u1) / 2, (v0 + v1) / 2):
                    continue
                q = [Vector(fn(*k)) for k in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
                for t in ((0, 1, 2), (0, 2, 3)):
                    mosaic(g, [q[i] for i in t], name, metres, mat, smooth, dirt)
    if c is not None:
        fk.lump(c, fn, us, vs, z0=-0.06)


def wavy(seed, *fr):
    """Smooth sum of sines of an angle, about -1..1: closes on itself."""
    r = kit.random.Random(seed)
    k = [(f, r.uniform(0.5, 1.0) / f ** 0.6, r.random() * TAU) for f in fr]
    s = sum(a for _, a, _ in k)
    return lambda t: sum(a * math.sin(f * t + p) for f, a, p in k) / s


def blot(x, y, rx, ry, seed, amount=0.3, n=30, turn=0.0):
    """Outline of something that ran out: lobes, no corners."""
    w = wavy(seed, 2, 3, 4, 5, 7)
    c, d = math.cos(rad(turn)), math.sin(rad(turn))
    out = []
    for i in range(n):
        a = TAU * i / n
        k = 1 + amount * 1.6 * w(a)
        p, q = rx * k * math.cos(a), ry * k * math.sin(a)
        out.append((x + p * c - q * d, y + p * d + q * c))
    return out


def pile(g, c, at, rx, ry, z, seed=1, n=26, name="ash", metres=3.75, amount=0.25, rows=(0.0, 0.3, 0.55, 0.75, 0.9, 1.0), rough=0.12):
    """A small heap swept or run together: z = height in the middle (or a function of the place)."""
    w = wavy(seed, 2, 3, 5, 7, 11)
    f = z if callable(z) else (lambda x, y, s: z * (1 - s * s) ** 1.2)

    def p(i, s, rgh=1.0):
        a = TAU * i / n
        k = s * (1 + amount * 1.6 * w(a))
        x, y = at[0] + rx * k * math.cos(a), at[1] + ry * k * math.sin(a)
        h = 0.0 if s >= 1 else max(0.004, f(x, y, s) * (1 + rgh * rough * 3 * kit.fbm((x * 1.3, y * 1.3, seed), 1.0, 2, 4)))
        return Vector((x, y, h))
    if g is not None and not g.iscol:
        with g.part():
            for s0, s1 in zip(rows, rows[1:]):
                for i in range(n):
                    if s0 == 0:
                        mosaic(g, [p(0, 0), p(i, s1), p(i + 1, s1)], name, metres)
                        continue
                    mosaic(g, [p(i, s0), p(i, s1), p(i + 1, s1)], name, metres)
                    mosaic(g, [p(i, s0), p(i + 1, s1), p(i + 1, s0)], name, metres)
    if c is not None:
        R = [q for q in rows if q in (0.0, 0.55, 0.9, 1.0)] or rows
        with c.part():
            for s0, s1 in zip(R, R[1:]):
                for i in range(n):
                    a, b, d, e = p(i, s0, 0), p(i, s1, 0), p(i + 1, s1, 0), p(i + 1, s0, 0)
                    for t in ([a, b, d],) if s0 == 0 else ([a, b, d], [a, d, e]):
                        c.face(t, out=UP, smooth=True)
            rim = [p(i, 1.0, 0) for i in range(n)]
            lo = [q - UP * 0.06 for q in rim]
            for i in range(n):
                j = (i + 1) % n
                c.face([lo[i], lo[j], rim[j], rim[i]], out=rim[i] - Vector((at[0], at[1], 0)))
            c.face(lo, out=-UP)


def pool(g, outline, mat, h=0.05, soft=0.28):
    """Something wet or sticky on the floor: a thin skin whose rounded edge catches the light. For the glass materials."""
    if g.iscol:
        return
    O = kit.dens(kit.ccw(outline), 0.45)
    n = len(O)
    rows = [(0.0, 0.003)] + [(soft * (1 - math.cos(rad(a))), 0.003 + h * math.sin(rad(a))) for a in (25, 50, 72, 90)]
    Q = [[(x, y, z) for x, y in (kit.offset(O, d) if d else O)] for d, z in rows]
    with g.part():
        for a, b in zip(Q, Q[1:]):
            for i in range(n):
                j = (i + 1) % n
                g.face([a[i], a[j], b[j], b[i]], mat, smooth=True, out=UP)
        P, T = kit.triangulate([(x, y) for x, y, _ in Q[-1]])
        for t in T:
            g.face([(*P[k], rows[-1][1]) for k in t], mat, smooth=True, out=UP)


def shard(g, r, size, thick, seed, mat, curved=True, n=5):
    """Piece of a round vessel of radius r: thin, curved, with sharp corners. Lies on z = 0, bulge down."""
    R = kit.random.Random(seed)
    an = sorted(R.uniform(0, TAU) for _ in range(n))
    an = [a + 0.35 * i / n for i, a in enumerate(an)]
    P = [(size * R.uniform(0.45, 1.0) * math.cos(a), size * 0.7 * R.uniform(0.45, 1.0) * math.sin(a)) for a in [TAU * i / n + R.uniform(-0.4, 0.4) for i in range(n)]]
    P = kit.dens(kit.ccw(P), size * 0.7)
    f = (lambda x: r - math.sqrt(max(0.0, r * r - x * x))) if curved else (lambda x: 0.0)
    assert an
    pts, T = kit.triangulate(P, step=size * 0.6)
    with g.part():
        for t in T:
            g.face([(*pts[i], f(pts[i][0]) + thick) for i in t], mat, out=UP, smooth=True)
            g.face([(*pts[i], f(pts[i][0])) for i in t], mat, out=-UP, smooth=True)
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]
            q = [(*a, f(a[0])), (*b, f(b[0])), (*b, f(b[0]) + thick), (*a, f(a[0]) + thick)]
            g.face(q, mat, out=(b[1] - a[1], a[0] - b[0], 0), wear=1.0)


assert linspace and rad
