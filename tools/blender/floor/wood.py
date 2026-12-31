"""What is left of the table: planks, a leg; and the rat trap."""
import math

import atlas
import fk
import kit
import lines
from fk import Fr, M, UP, Vector, lerp, linspace, rad

IDS = ["plank_a", "plank_b", "table_leg", "rat_trap"]
SHOTS = {}


def beam(p, tops, half, bev=0.12):
    """Collision of a straight timber along Y: tops = [(y, height)], flat below."""
    g = p.c

    def sec(h):
        r = min(bev, h * 0.45)
        R = [(half - r, 0.0), (half, r), (half, h - r), (half - r, h)]
        return R + [(0.0, h)] + [(-w, z) for w, z in reversed(R)]
    S = [sec(h) for _, h in tops]
    with g.part(b=0.5):
        for i in range(len(tops) - 1):
            (y0, _), (y1, _) = tops[i], tops[i + 1]
            a, b = S[i], S[i + 1]
            K = len(a)
            for j in range(K):
                k = (j + 1) % K
                q = [(a[k][0], y0, a[k][1]), (a[j][0], y0, a[j][1]), (b[j][0], y1, b[j][1]), (b[k][0], y1, b[k][1])]
                g.face([q[0], q[1], q[2]], M("wood"), smooth=True)
                g.face([q[0], q[2], q[3]], M("wood"), smooth=True)
        for i, sg in ((0, -1), (len(tops) - 1, 1)):
            P, T = kit.triangulate(kit.ccw(S[i]))
            for t in T:
                g.face([(P[k][0], tops[i][0], P[k][1]) for k in t], M("wood"), out=(0, sg, 0))


def height(tops):
    """Height of the top at y, exactly as the collision has it."""
    def f(y):
        if y <= tops[0][0]:
            return tops[0][1]
        for (y0, h0), (y1, h1) in zip(tops, tops[1:]):
            if y <= y1:
                return lerp(h0, h1, (y - y0) / max(1e-9, y1 - y0))
        return tops[-1][1]
    return f


def timber(p, tops, half, bev, splits, band="face", low="raw", side="side", crack=0.9, off=0.0, depth=0.10):
    """What one sees of it: the old surface above, and where the wood has split (splits = [(end -1 or 1, metres)]) bare fibre with a
    ragged edge toward it. Grain runs along Y."""
    v, r = p.v, p.v.rng
    H = height(tops)
    A, B = tops[0][0], tops[-1][0]
    n = max(12, int(round(2 * (half - bev) / 0.42)))
    ws = linspace(-half + bev, half - bev, n + 1)
    for sg, _ in splits:            # a line runs exactly where the crack is
        k = min(range(1, n), key=lambda q: abs(ws[q] - crack * sg))
        ws[k] = crack * sg
    ends = {sg: L for sg, L in splits}
    # where each line across changes from split to old surface
    jag = {}
    for sg, L in splits:
        base, q = [], 0.0
        for k in range(n + 1):
            q = 0.55 * q + r.uniform(-1.0, 1.0) * L * 0.10
            base.append(L * 0.92 + q + (r.uniform(0.8, 2.4) if r.random() < 0.28 else 0.0) - (r.uniform(0.5, 1.8) if r.random() < 0.25 else 0.0))
        jag[sg] = base
    ridge = [r.uniform(-1, 1) for _ in range(n + 1)]

    def torn(w, y, sg):
        """Place on the band of torn fibre; the split runs through at `crack`."""
        s = w - crack * sg
        return fk.wood("torn", y + off + (0 if s > 0 else 6.7), 0.05 + abs(s) * (0.92 if s > 0 else 2.95 / (half + crack)))

    def fold(i, m):
        """0 1 2 … m … 2 1 0: a narrow band of the sheet laid to and fro over something wide; its grain runs along the folds."""
        q = i % (2 * m)
        return q if q <= m else 2 * m - q

    def old(w, y, k=None):
        if band == "side":          # no cup has ever stood here
            i = min(range(n + 1), key=lambda q: abs(ws[q] - w))
            return fk.wood("side", y + off, 0.12 + fold(i, 5) * 2 * (half - bev) / n)
        return fk.wood(band, y + off, 0.05 + (w + half) * min(1.0, 6.7 / (2 * half)))
    with v.part(b=0.5):
        for k in range(n):
            w0, w1 = ws[k], ws[k + 1]
            lo = [A + jag[-1][j] if -1 in ends else A for j in (k, k + 1)]
            hi = [B - jag[1][j] if 1 in ends else B for j in (k, k + 1)]
            # old surface
            m = max(2, int((B - A) / 3.0))
            for i in range(m):
                q = []
                for w, j, t in ((w0, 0, i), (w1, 1, i), (w1, 1, i + 1), (w0, 0, i + 1)):
                    y = lerp(lo[j], hi[j], (t / m) ** 1.0)
                    q.append((w, y))
                for t in ((0, 1, 2), (0, 2, 3)):
                    v.face([(q[e][0], q[e][1], H(q[e][1])) for e in t], M("wood"), [old(*q[e]) for e in t], smooth=True, wear=[0.5 if q[e][1] in lo + hi and splits else 0.0 for e in t])
            for sg, L in splits:
                e0, ed = (A, lo) if sg < 0 else (B, hi)
                m = max(5, int(L / 1.0))

                def P(j, t, drop=True):
                    y = lerp(e0, ed[j], t / m)
                    f = kit.smooth(0.0, 0.35, t / m)
                    d = (depth * (0.75 + 0.45 * ridge[k + j]) * f + 0.03 * ridge[k + j] * math.sin(y * 0.8 + k) * f) if drop else 0.0
                    return (w0 if j == 0 else w1, y, max(0.02, H(y) - d))
                for i in range(m):
                    q = [P(0, i), P(1, i), P(1, i + 1), P(0, i + 1)]
                    for t in ((0, 1, 2), (0, 2, 3)):
                        v.face([q[e] for e in t], M("wood"), [torn(q[e][0], q[e][1], sg) for e in t], smooth=True, out=UP, wear=0.25)
                # the step up to the old surface
                a, b, c, d = P(0, m), P(1, m), P(1, m, False), P(0, m, False)
                v.face([a, b, c, d], M("wood"), [torn(w, y + 0.5 * (z - a[2]), sg) for w, y, z in (a, b, c, d)], out=(0, sg, 0), wear=0.6)
        # edges, sides and underside
        ys = [t[0] for t in tops]

        def section(y):
            h = H(y)
            q = min(bev, h * 0.45)
            a = [(half - q + q * math.sin(rad(90 * i / 2)), q * (1 - math.cos(rad(90 * i / 2)))) for i in range(3)]
            return a + [(x, h - z) for x, z in reversed(a)]
        # the ragged edge goes on round the corner and down the side: one distance for each line along
        side_ = {}
        for sg, L in splits:
            for sx in (1, -1):
                q = jag[sg][n if sx > 0 else 0]
                side_[sg, sx] = [q + r.uniform(-1.3, 1.3) + (r.uniform(-1.6, 1.6) if j in (2, 4) else 0) for j in range(7)][:6] + [q]
        zs = [0.0, 0.25, 0.5, 0.75, 1.0]
        for sx in (1, -1):
            # lines along: bottom of the side, three between, top, middle of the edge, edge of the top
            def line(j, y):
                q = section(y)
                if j <= 4:
                    (xa, za), (xb, zb) = q[2], q[3]
                    return (sx * lerp(xa, xb, zs[j]), y, lerp(za, zb, zs[j]))
                return (sx * q[j - 1][0], y, q[j - 1][1])

            wide = H((A + B) / 2) > 3.0

            def place(p_, bare, j):
                """j = number of the line along"""
                x, y, z = p_
                d = 0.05 + H(y) - z
                if wide and j < 5:
                    d = 0.15 + 1.35 * (fold(j, 1) if bare else fold(j + 1, 1))
                if bare:
                    return fk.wood("torn", y + off + 3.1 * sx, 0.1 + d * 0.9)
                if j >= 5:
                    return old(sx * (half - bev), y)
                return fk.wood(side, y + off + 3.1 * sx, d)
            for j in range(6):
                lo = [A + side_[-1, sx][i] if -1 in ends else A for i in (j, j + 1)]
                hi = [B - side_[1, sx][i] if 1 in ends else B for i in (j, j + 1)]
                runs = [((A, A), lo, True)] if -1 in ends else []
                runs += [(lo, hi, False)] + ([(hi, (B, B), True)] if 1 in ends else [])
                for u, w, bare in runs:
                    m = max(2, int(abs(w[0] - u[0]) / (1.2 if bare else 3.0)))
                    for i in range(m):
                        f = [line(j, lerp(u[0], w[0], i / m)), line(j + 1, lerp(u[1], w[1], i / m)), line(j + 1, lerp(u[1], w[1], (i + 1) / m)), line(j, lerp(u[0], w[0], (i + 1) / m))]
                        for t in ((0, 1, 2), (0, 2, 3)):
                            v.face([f[e] for e in t], M("wood"), [place(f[e], bare, j + (e in (1, 2))) for e in t], smooth=True, out=(sx, 0, 0.4 if j > 3 else 0), wear=0.7 if j == 5 else 0.35 if j == 4 else 0.05,
                                   dirt=0.35 if bare else 1.0)
        for y0, y1 in zip(ys, ys[1:]):
            a, b = section(y0), section(y1)
            for sx in (1, -1):          # lower edge, near the floor
                for j in range(2):
                    f = [(sx * x, y, z) for (x, z), y in ((a[j], y0), (b[j], y1), (b[j + 1], y1), (a[j + 1], y0))]
                    v.face(f, M("wood"), [place(q, False, 0) if not splits or A + 9 < q[1] < B - 9 else place(q, True, 0) for q in f], smooth=True, out=(sx, 0, -0.3), dirt=0.6)
            for x0, x1 in ((-half + bev, 0.0), (0.0, half - bev)):
                q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
                v.face([(x, y, 0.0) for x, y in q], M("wood"), [fk.wood(low, y + off + 5, 0.05 + (x + half) * min(1.0, 5.8 / (2 * half))) for x, y in q], out=(0, 0, -1))
        # sawn ends: rings, saw marks, dirt
        for y, sg in ((A, -1), (B, 1)):
            s0 = section(y)
            P, T = kit.triangulate(kit.ccw(s0 + [(-x, z) for x, z in reversed(s0)]))
            for t in T:
                v.face([(P[k][0], y, P[k][1]) for k in t], M("wood"), [fk.wood("raw", P[k][0] * 0.5 + off, 0.3 + (H(y) - P[k][1]) * (0.75 if half > H(y) * 0.8 and H(y) > 3 else 1.7) + 0.045 * (P[k][0] - 0.8) ** 2) for k in t],
                       out=(0, sg, 0), wear=0.3)
    # splinters that stick out beyond the end
    for sg, L in splits:
        e = A if sg < 0 else B
        for i in range(9):
            x = r.uniform(-half + 0.3, half - 0.3)
            ln, wd = r.uniform(0.5, 2.6), r.uniform(0.10, 0.30)
            spike(v, (x, e - sg * 0.7, 0.0), (r.uniform(-0.12, 0.12), sg), ln + 0.7, wd, min(0.22, 0.05 + wd * 0.5), off + i)


def spike(g, at, d, L, w, h, off):
    """One splinter lying on the floor: root at `at`, three sides, pointed."""
    n = math.hypot(*d)
    dx, dy = d[0] / n, d[1] / n
    x, y, z = at
    a, b, c = (x - dy * w, y + dx * w, z + 0.01), (x + dy * w, y - dx * w, z + 0.01), (x, y, z + h)
    m = [(q[0] + dx * L * 0.55 + (0.05 if i == 2 else 0), q[1] + dy * L * 0.55, z + 0.01 + (q[2] - z) * 0.75) for i, q in enumerate((a, b, c))]
    tip = (x + dx * L, y + dy * L, z + 0.02)
    with g.part():
        for i, j in ((0, 2), (2, 1)):
            f = [(a, b, c)[i], (a, b, c)[j], m[j], m[i]]
            uv = lambda q, k: fk.wood("torn", (q[1] - y) + off, 1.2 + 0.25 * k + (off * 0.37) % 1.2)          # noqa: E731
            g.face(f, M("wood"), [uv(q, k) for q, k in zip(f, (i, j, j, i))], out=UP, wear=0.4)
            t = [m[i], m[j], tip]
            g.face(t, M("wood"), [uv(q, k) for q, k in zip(t, (i, j, 1))], out=UP, wear=0.4)


def taper(ln, y0, n, flip=False):
    """The way up over a split end as (y, height)."""
    out = []
    for i in range(n + 1):
        s = ln.S * i / n
        y, z, a = ln.at(s)
        out.append(((-1 if flip else 1) * (y0 + y), z + 0.03))
    return list(reversed(out)) if flip else out


def plank(p, L, both, half=3.2, h=1.6):
    ln = lines.SPLINT
    w = ln.end[1]
    a = taper(ln, -L / 2, 16)
    top = a[-1][1]
    ys = kit.cuts(-L / 2 + w, L / 2 - (w if both else 0.0), 3.0)
    t = a + [(y, top) for y in ys[1:-1]]
    t += taper(ln, -L / 2, 16, True) if both else [(L / 2, top)]
    beam(p, t, half)
    f = Fr((0, -L / 2, 0.03), (0, 1, 0), UP)
    fk.wedge(p.c, f, half, 0.03, 0.4)
    if both:
        fk.wedge(p.c, Fr((0, L / 2, 0.03), (0, -1, 0), UP), half, 0.03, 0.4)
    fk.check_foot(p.name, ln)
    v = p.v
    if both:                        # lies on its face: the sawn back is up, with a remark
        timber(p, t, half, 0.12, [(-1, 9.5), (1, 9.0)], "raw", "face", "raw", 0.8, 4.0)
        with v.at(0.7, 5.5, top, rz=84):
            fk.patch(v, M("bits"), atlas.BITS["tape"], 11.0, 3.17, 0.03, 6, 2, bend=lambda x, y: 0.05 * kit.smooth(4.6, 5.5, x) + 0.03 * kit.smooth(1.2, 1.6, -y))
        for x, y in ((-2.2, -12.0), (2.1, -12.6), (-2.0, 14.5), (2.3, 14.1)):
            fk.hole(v, (x, y, top), torn=True)
    else:                           # varnished side up; two screws still in it
        timber(p, t, half, 0.12, [(-1, 9.5)], "face", "raw", "side", -0.7, 1.5)
        for x, y, q in ((-2.1, 45.6, 20), (2.0, 45.2, 75), (-2.0, 20.4, 130)):
            fk.screw(v, (x, y, top - 0.02), 0.34, 0.07, M("steel"), q, True, (0, 0, 1), M("black"), 14)
        fk.hole(v, (2.1, 20.7, top), torn=True)


def leg(p):
    ln = lines.LEG
    a = taper(ln, -18.0, 26)
    t = a + [(y, a[-1][1]) for y in kit.cuts(-18 + ln.end[1], 18.0, 2.4)[1:]]
    beam(p, t, 3.0, 0.5)
    fk.wedge(p.c, Fr((0, -18.0, 0.03), (0, 1, 0), UP), 3.0, 0.03, 0.4)
    fk.check_foot(p.name, ln)
    timber(p, t, 3.0, 0.5, [(-1, 19.5)], "side", "raw", "side", 0.5, 9.0, 0.16)
    v = p.v
    # foot: a steel glide with its nail, and what the shop knew about it
    with v.at(0, 18.0, 3.0, rx=-90):
        v.lathe([(1.7, 0.0), (1.66, 0.10), (1.3, 0.32), (0.7, 0.46), (0.0, 0.50)], 28, M("steel"), wear=0.3)
    with v.at(-0.3, 10.4, a[-1][1], rz=93):
        fk.patch(v, M("bits"), atlas.BITS["tape2"], 6.6, 2.39, 0.03, 4, 2, bend=lambda x, y: 0.06 * kit.smooth(2.4, 3.3, -x) ** 2)


def trap(p):
    v, c = p.v, p.c
    h, hx, hy = 0.45, 2.25, 4.5
    x0, y0, x1, y1 = atlas.BITS["trap"]

    def print_(q):
        return atlas.uv(lerp(x0 + 2, x1 - 2, (q[1] + hy) / (2 * hy)), lerp(y0 + 2, y1 - 2, (q[0] + hx) / (2 * hx)))
    for g in (v, c):
        lo = [(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0)]
        e = 0.06
        md = [(x, y, e) for x, y, _ in lo]
        up = [(-hx + 0.55, -hy + 1.24, h), (hx - 0.55, -hy + 1.24, h), (hx - 0.55, hy - 1.24, h), (-hx + 0.55, hy - 1.24, h)]
        with g.part():
            for r0, r1 in ((lo, md), (md, up)):
                for i in range(4):
                    j = (i + 1) % 4
                    m = Vector(r0[i]) + Vector(r0[j])
                    q = [r0[i], r0[j], r1[j], r1[i]]
                    g.face(q, M("bits"), [print_(k) for k in q], out=(m.x, m.y, 1), wear=0.4)
            g.face(up, M("bits"), [print_(k) for k in up], out=(0, 0, 1))
            g.face(lo, M("bits"), [print_(k) for k in lo], out=(0, 0, -1))
    # low hump for the wheels where the bar lies across: from the sloped edge over the wire
    y1 = -2.95
    q = [(y1 - 0.62, 0.3), (y1 + 1.0, 0.3), (y1 + 1.0, h - 0.01), (y1 + 0.14, h + 0.24), (y1 - 0.14, h + 0.24), (y1 - 0.62, 0.36)]
    with c.part():
        A, B = [Vector((-1.5, a, b)) for a, b in q], [Vector((1.5, a, b)) for a, b in q]
        mid = (sum(A, Vector()) + sum(B, Vector())) / 12
        for i in range(6):
            j = (i + 1) % 6
            f = [A[i], A[j], B[j], B[i]]
            c.face(f, out=sum(f, Vector()) / 4 - mid)
        c.face(A, out=(-1, 0, 0))
        c.face(B, out=(1, 0, 0))
    # spring and staples
    z = 0.75
    for sg in (-1, 1):
        n = 9
        pts = []
        for i in range(n * 10 + 1):
            t = kit.TAU * i / 10
            pts.append((sg * (0.42 + 0.085 * i / 10), 0.24 * math.cos(t), z + 0.24 * math.sin(t)))
        v.tube(pts, 0.05, 5, M("steel"))
        v.tube([(sg * 1.5, -0.22, h - 0.1), (sg * 1.5, -0.22, z + 0.05), (sg * 1.5, 0, z + 0.17), (sg * 1.5, 0.22, z + 0.05), (sg * 1.5, 0.22, h - 0.1)], 0.06, 6, M("steel"))
    # hammer
    g, _ = p.moving("bar", (0, 0, z))
    r = 0.12
    path = [(-1.62, 0, z), (-1.35, 0, z), (-1.35, -0.3, z - 0.02), (-1.35, y1 + 0.35, h + 0.2), (-1.28, y1 + 0.08, h + 0.14), (-1.0, y1, h + 0.13), (1.0, y1, h + 0.13), (1.28, y1 + 0.08, h + 0.14),
            (1.35, y1 + 0.35, h + 0.2), (1.35, -0.3, z - 0.02), (1.35, 0, z), (1.62, 0, z)]
    g.tube(path, r, 8, M("steel"))
    g.rod((-1.35, 0, z), (1.35, 0, z), 0.13, 8, M("steel"))
    # bait plate
    g, _ = p.moving("plate", (0, 0.5, 0.6))
    with g.at(0, 0.5, 0.6, rx=3):
        g.box(1.9, 1.7, 0.07, (0, 1.05, 0.1), M("steel"), c=0.03, step=0.6)
        for sg in (-1, 1):          # its edges are folded up
            g.box(0.06, 1.7, 0.22, (sg * 0.92, 1.05, 0.2), M("steel"), c=0.02)
        g.box(1.3, 0.1, 0.35, (0, 0.2, 0.0), M("steel"), c=0.03)
        g.rod((-0.95, 0, 0), (0.95, 0, 0), 0.06, 6, M("steel"))
        cheese(g, 0.05, 1.12, 0.13)
    # rod that holds the hammer down
    g, _ = p.moving("rod", (0, y1 - 0.45, h + 0.05))
    g.tube([(0, y1 - 0.45, h + 0.05), (0, y1 - 0.3, h + 0.28), (0, y1, h + 0.36), (0, -1.5, z + 0.34), (0, 0.55, z + 0.06)], 0.055, 6, M("steel"))


def cheese(g, x, y, z):
    """Bait: a piece of cheddar, bitten once, by something with small teeth."""
    r = g.rng
    n0 = len(g.F)
    with g.at(x, y, z, rz=17), g.part():
        # wedge with a bitten corner, sides a little hollow from drying
        o = [(-0.52, -0.40), (0.30, -0.46), (0.36, -0.20), (0.50, -0.06), (0.56, 0.30), (-0.44, 0.40)]
        O = kit.dens(kit.ccw(o), 0.2)
        rings = [(0.0, 0.0), (0.03, 0.06), (0.05, 0.30), (0.02, 0.50), (0.07, 0.56)]
        L = [[(a * (1 - d) + r.uniform(-0.008, 0.008), b * (1 - d) + r.uniform(-0.008, 0.008), h) for a, b in O] for d, h in rings]
        m = len(O)
        for i in range(len(L) - 1):
            for k in range(m):
                g.face([L[i][k], L[i][(k + 1) % m], L[i + 1][(k + 1) % m], L[i + 1][k]], M("food"), smooth=i in (1, 2), wear=0.5 if i == 3 else 0.1)
        g.region([(a, b) for a, b, _ in L[-1]], [], M("food"), 0.22, height=lambda a, b: 0.56 + 0.02 * math.sin(a * 9) * math.cos(b * 8))
    x0, y0, x1, y1 = atlas.FOOD["cheddar"]
    P0 = g.M @ Vector((x, y, z))
    for f in range(n0, len(g.F)):
        P = [Vector(g.P[k]) - P0 for k in g.F[f]]
        g.FU[f] = tuple(atlas.uv(kit.clamp((x0 + x1) / 2 + 95 * (q.x + 0.3 * q.z), x0, x1), kit.clamp((y0 + y1) / 2 + 95 * (q.y - q.z * 0.6), y0, y1)) for q in P)


def BUILD(sid):
    p = fk.Piece(sid, seed=580 + IDS.index(sid), **(dict(reach=2.0, rise=0.3) if sid == "rat_trap" else {}))
    if sid == "plank_a":
        plank(p, 96.0, False)
    elif sid == "plank_b":
        plank(p, 60.0, True)
    elif sid == "table_leg":
        leg(p)
    else:
        trap(p)
    return p
