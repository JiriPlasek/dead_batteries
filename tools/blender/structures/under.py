"""What the furniture of the third map, The Floor, has in common: old wood cut out of one sheet, cables, screws, chewing gum, labels.

A metre of the real shop is 64 m here. Old wood is floor_wood: bands of one sheet that run along the grain and repeat every 16 m, so a
table and a bar stool are one surface each. Surfaces wider than a band get it laid to and fro; nobody sees where it turns.
"""
import math

import a51
import kit
from kit import Matrix, Vector, clamp, lerp, rad

UP = Vector((0, 0, 1))
WOOD = dict(face=(0, 880), side=(566, 880), raw=(880, 1650), torn=(1650, 2048))         # rows of the sheet, 128 to a metre
LOOK = dict(sharp=47.0, reach=7.0, rays=40, rise=2.4, grime=0.42, floor=0.30)            # for Thing(): soft corners, mop marks


def Thing(name, seed=7, **k):
    s = a51.Thing(name, seed, **{**LOOK, **k})
    s.v.ghost = ("sign_under",)
    return s


def wide(band):
    return (WOOD[band][1] - WOOD[band][0] - 24) / 128.0


def wood(band, along, across):
    """Place on the sheet: metres along the grain, metres from the upper edge of the band."""
    y0, y1 = WOOD[band]
    return along / 16.0, 1.0 - (y0 + 12 + clamp(across * 128.0, 0.0, y1 - y0 - 24)) / 2048.0


def fold(t):
    k = math.floor(t + 1e-9)
    return t - k if k % 2 == 0 else 1.0 - (t - k)


def cells(W, band, k=1.25):
    """In how many strips a surface W metres wide is laid with the band (stretched by k at most)."""
    return max(1, math.ceil(W / (wide(band) * k) - 1e-6))


def across(s, W, band, n=None):
    """Metres across the band for the place s on a surface W wide."""
    n = n or cells(W, band)
    return fold(s / W * n) * min(wide(band), W / n)


# ------------------------------------------------------------------------------------------------- timber

SIDES = (("b", (0, -1)), ("r", (1, 0)), ("t", (0, 1)), ("l", (-1, 0)))


def outline(w, h, r, band, bands=None, kr=2):
    """Section of a timber with round edges, side by side: {side: [(x, y, wear, metres across the band)]} and the band of each side."""
    out = {}
    for key, n in SIDES:
        b = (bands or {}).get(key, band)
        t = (-n[1], n[0])
        W, H = (w, h) if key in "tb" else (h, w)
        q = lambda s, d: (t[0] * (s - W / 2) + n[0] * (H / 2 - d), t[1] * (s - W / 2) + n[1] * (H / 2 - d))
        a = [rad(45.0 - 45.0 * i / kr) for i in range(kr + 1)]
        S = [(r - r * math.sin(x), r - r * math.cos(x), 1.0 if i < kr else 0.4) for i, x in enumerate(a)] if r else [(0.0, 0.0, 0.6)]
        m = cells(W, b)
        S += [(W * i / m, 0.0, 0.0) for i in range(1, m) if r * 1.2 < W * i / m < W - r * 1.2]
        S += [(W - r + r * math.sin(x), r - r * math.cos(x), 1.0 if i < kr else 0.4) for i, x in reversed(list(enumerate(a)))] if r else [(W, 0.0, 0.6)]
        out[key] = (b, [(*q(s, d), e, across(s, W, b, m)) for s, d, e in S])
    return out


def timber(g, a, b, w, h, up=(0, 0, 1), band="side", bands=None, r=0.3, step=5.0, off=None, ends=(True, True), skip="", wear=0.8, dirt=1.0, kr=2, mat="floor_wood", end="raw"):
    """Straight piece of wood from a to b, w wide and h high, its upper side toward `up`. bands: {side: band}, sides t b l r."""
    a, b = Vector(a), Vector(b)
    if g.iscol:
        g.bar(a, b, w, h, up=up)
        return
    L = (b - a).length
    zs = kit.cuts(0.0, L, step)
    off = g.rng.random() * 16 if off is None else off
    O = outline(w, h, r, band, bands, kr)
    with g.at(m=Matrix.Translation(a) @ kit.frame(b - a, up)), g.part():
        for key, (bd, pts) in O.items():
            if key in skip:
                continue
            for (x0, y0, e0, c0), (x1, y1, e1, c1) in zip(pts, pts[1:]):
                for z0, z1 in zip(zs, zs[1:]):
                    g.face([(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], mat, [wood(bd, z0 + off, c0), wood(bd, z0 + off, c1), wood(bd, z1 + off, c1), wood(bd, z1 + off, c0)],
                           smooth=True, wear=[e0 * wear, e1 * wear, e1 * wear, e0 * wear], dirt=dirt)
        pts = [(p[0], p[1]) for _, q in O.values() for p in q[:-1]]
        for on, z, sg in ((ends[0], 0.0, -1), (ends[1], L, 1)):
            if on:
                sawn(g, pts, z, sg, off, wear * 0.6, end, mat)


def sawn(g, pts, z, sg, off=0.0, wear=0.5, band="raw", mat="floor_wood"):
    """End of a timber: across the grain, darker. pts in the local X-Y plane."""
    P, T = kit.triangulate(kit.ccw(pts))
    lo = min(p[1] for p in P)
    k = min(1.0, wide(band) / max(0.1, max(p[1] for p in P) - lo))
    with g._auto():
        for t in T:
            g.face([(P[i][0], P[i][1], z) for i in t], mat, [wood(band, P[i][0] * 0.4 + off, (P[i][1] - lo) * k) for i in t], out=(0, 0, sg), wear=wear, dirt=0.86)


def turned(g, a, b, prof, n=16, band="side", off=None, mat="floor_wood", wear=0.0, dirt=1.0, caps=(False, False), smooth=True):
    """Leg off a lathe: prof = [(radius, metres from a)]. wear: a number or one for each point of prof."""
    a, b = Vector(a), Vector(b)
    off = g.rng.random() * 16 if off is None else off
    R = max(p[0] for p in prof)
    m = 2 * max(1, round(math.pi * R / wide(band)))
    w = min(wide(band), math.tau * R / m)
    e = wear if isinstance(wear, (list, tuple)) else [wear] * len(prof)
    with g.at(m=Matrix.Translation(a) @ kit.frame(b - a, (0, 0, 1) if abs((b - a).normalized().z) < 0.9 else (0, 1, 0))), g.part():
        for i in range(len(prof) - 1):
            (r0, z0), (r1, z1) = prof[i], prof[i + 1]
            for k in range(n):
                t0, t1 = math.tau * k / n, math.tau * (k + 1) / n
                c0, c1 = fold(k / n * m) * w, fold((k + 1) / n * m) * w
                if c0 == c1 and m >= n:
                    c1 = c0 + 0.2
                g.face([(r0 * math.cos(t0), r0 * math.sin(t0), z0), (r0 * math.cos(t1), r0 * math.sin(t1), z0), (r1 * math.cos(t1), r1 * math.sin(t1), z1), (r1 * math.cos(t0), r1 * math.sin(t0), z1)],
                       mat, None if g.iscol else [wood(band, z0 + off, c0), wood(band, z0 + off, c1), wood(band, z1 + off, c1), wood(band, z1 + off, c0)], smooth=smooth,
                       wear=[e[i], e[i], e[i + 1], e[i + 1]], dirt=dirt)
        for on, (r, z), sg in ((caps[0], prof[0], -1), (caps[1], prof[-1], 1)):
            if on or g.iscol and r > 1e-3:
                p = kit.circle(r, n)
                if g.iscol:
                    g.face([(x, y, z) for x, y in p], mat, out=(0, 0, sg))
                else:
                    sawn(g, p, z, sg, off, 0.4, mat=mat)


def boards(g, P, band="face", off=0.0, n=None, flip=False, mat="floor_wood", wear=0.0, dirt=1.0, split=0.0, seed=1, edge=0.35, W=None, away=None):
    """Wood on a grid P[i][j], i along the grain and +Y, j along +X: looks up, or down with flip. split: metres at its start where the
    varnish is gone and bare fibre shows, with a ragged edge. away(i, j) leaves cells out."""
    rng = kit.random.Random(seed)
    m, k = len(P), len(P[0])
    P = [[Vector(p) for p in r] for r in P]
    mi = m // 2
    s = [0.0]
    for j in range(1, k):
        s.append(s[-1] + (P[mi][j] - P[mi][j - 1]).length)
    a = [0.0]
    for i in range(1, m):
        a.append(a[-1] + (P[i][k // 2] - P[i - 1][k // 2]).length)
    W = W or s[-1]
    n = n or cells(W, band)
    cut = [split * (0.72 if j % 2 else 1.12) * rng.uniform(0.8, 1.25) for j in range(k)]
    N = a51.normals(P, flip=not flip)

    def at(j, d):
        i = next((i for i in range(m - 2) if d <= a[i + 1]), m - 2)
        return P[i][j].lerp(P[i + 1][j], clamp((d - a[i]) / max(1e-9, a[i + 1] - a[i])))
    with g._auto():
        for bare in ((True, False) if split else (False,)):
            for i in range(m - 1):
                for j in range(k - 1):
                    if away and away(i, j):
                        continue
                    if split:                   # each line along is cut at its own place, so the edge between the two woods is ragged
                        lim = min if bare else max
                        q = [(j, lim(a[i], cut[j])), (j, lim(a[i + 1], cut[j])), (j + 1, lim(a[i + 1], cut[j + 1])), (j + 1, lim(a[i], cut[j + 1]))]
                        q = [p for t, p in enumerate(q) if p != q[t - 1]]
                        if len(q) < 3:
                            continue
                    else:
                        q = [(j, a[i]), (j, a[i + 1]), (j + 1, a[i + 1]), (j + 1, a[i])]
                    e = [edge if split and abs(d - cut[y]) < 0.05 else wear if y in (0, k - 1) else 0.0 for y, d in q]
                    if bare:
                        uv = [wood("torn", d + off * 3, 0.1 + across(s[y], W, "torn")) for y, d in q]
                    else:
                        uv = [wood(band, d + off, across(s[y], W, band, n)) for y, d in q]
                    pts = [at(y, d) for y, d in q] if split else [P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]]
                    out = N[i][j] + N[i + 1][j + 1]
                    if len(q) == 4:
                        a51.quad(g, pts, mat, uv, out=out, smooth=True, wear=e, dirt=dirt)
                    else:
                        g.face(pts, mat, uv, out=out, smooth=True, wear=e, dirt=dirt)
    return s, a


def columns(x0, x1, band="face", extra=()):
    """Places across a board where the band turns, and whatever else is asked for."""
    n = cells(x1 - x0, band)
    return sorted({round(x0 + (x1 - x0) * i / n, 4) for i in range(n + 1)} | {round(x, 4) for x in extra})


def plank(s, line, x0, x1, t, band="face", low="raw", side="side", split=0.0, off=0.0, seed=1, dip=True, xs=None, col=True, nose=0.0, end=True, extra=()):
    """Board that is driven on: line = [(u, z, angle, distance)] in the Y-Z plane, u along +Y. Goes down into the floor at its start."""
    L = a51.dipped(line) if dip else line
    pt = lambda x, p, d=0.0: Vector((x, p[0] + math.sin(p[2]) * d, max(p[1] - math.cos(p[2]) * d, -0.35) if d else p[1]))
    xs = xs or columns(x0, x1, band, extra)
    if col:
        a51.body(s.c, [[pt(x, p) for x in (x0, x1)] for p in L], [[pt(x, p, t) for x in (x0, x1)] for p in L])
    g = s.v
    with g.part():
        P = [[pt(x, p) for x in xs] for p in L]
        k = next((i for i, p in enumerate(L) if split and p[3] > split * 1.42), 0)          # many lines along only where it is split
        few = columns(x0, x1, band)
        if k:
            boards(g, P[:k + 1], band, off, wear=0.9, split=split, seed=seed)
        boards(g, [[pt(x, p) for x in few] for p in L[k:]], band, off + L[k][3], wear=0.9)
        Q = [[pt(x, p, t) for x in xs] for p in L]
        boards(g, [[pt(x, p, t) for x in columns(x0, x1, low)] for p in L], low, off + 5, flip=True, dirt=0.9)
        for j, sx in ((0, -1), (-1, 1)):
            for i in range(len(L) - 1):
                f = [P[i][j], P[i + 1][j], Q[i + 1][j], Q[i][j]]
                if f[0].z < -0.05 and f[1].z < 0.1:
                    continue
                o = off + sx * 3
                g.face(f, "floor_wood", [wood(side, L[i][3] + o, 0.1), wood(side, L[i + 1][3] + o, 0.1), wood(side, L[i + 1][3] + o, 0.1 + t), wood(side, L[i][3] + o, 0.1 + t)], out=(sx, 0, 0),
                       wear=[0.9, 0.9, 0.3, 0.3], smooth=True)
        if end:
            a, b = P[-1], Q[-1]
            for j in range(len(xs) - 1):
                g.face([a[j], a[j + 1], b[j + 1], b[j]], "floor_wood", [wood("raw", xs[j] * 0.4 + off, 0.2), wood("raw", xs[j + 1] * 0.4 + off, 0.2), wood("raw", xs[j + 1] * 0.4 + off, 0.2 + t),
                                                                       wood("raw", xs[j] * 0.4 + off, 0.2 + t)], out=(0, 1, 0), wear=[0.9, 0.9, 0.4, 0.4])
    return P


# ------------------------------------------------------------------------------------------------- small things

def on(p, n, up=None):
    """Matrix of a place on a surface that looks to n."""
    n = Vector(n).normalized()
    return Matrix.Translation(Vector(p)) @ kit.frame(n, up or ((0, 0, 1) if abs(n.z) < 0.9 else (0, 1, 0)))


def gum(g, p, n, r=0.9, seed=1, mat="under_gum", h=0.42, seg=9):
    """Chewing gum, pressed on with a thumb years ago."""
    if g.iscol:
        return
    q = kit.random.Random(seed)
    A = [math.tau * i / seg for i in range(seg)]
    k = [1 + 0.16 * math.sin(2 * a + seed) + 0.12 * math.sin(3 * a + 2.1 * seed) + q.uniform(-0.07, 0.07) for a in A]
    ring = lambda f, z, w=0.0: [(r * f * c * math.cos(a), r * f * c * math.sin(a) * 0.86, h * (z + w * q.uniform(-1, 1))) for a, c in zip(A, k)]
    R = [ring(1.0, 0.0), ring(0.97, 0.45, 0.10), ring(0.78, 0.92, 0.10), ring(0.44, 0.74, 0.08)]
    with g.at(m=on(p, n) @ kit.mat_rot(rz=q.uniform(0, 360))), g.part():
        for u, v in zip(R, R[1:]):
            for i in range(seg):
                j = (i + 1) % seg
                a51.quad(g, [u[i], u[j], v[j], v[i]], mat, out=(u[i][0] + u[j][0], u[i][1] + u[j][1], r * 0.8), smooth=True)
        c = (0.05 * r, 0.03 * r, h * 0.5)
        for i in range(seg):
            g.face([R[-1][i], R[-1][(i + 1) % seg], c], mat, out=(0, 0, 1), smooth=True)


def screw(g, p, n, r=0.32, mat="floor_steel", turn=None, seg=8):
    """Slotted head, a little proud of the wood."""
    if g.iscol:
        return
    t = g.rng.uniform(0, 180) if turn is None else turn
    with g.at(m=on(p, n) @ kit.mat_rot(rz=t)), g.part():
        a, b = kit.circle(r, seg), kit.circle(r * 0.8, seg)
        for i in range(seg):
            j = (i + 1) % seg
            g.face([(*a[i], -0.02), (*a[j], -0.02), (*b[j], r * 0.24), (*b[i], r * 0.24)], mat, smooth=True, wear=0.5)
        g.face([(x, y, r * 0.24) for x, y in b], mat)
        g.face([(-r * 0.74, -r * 0.09, r * 0.25), (r * 0.74, -r * 0.09, r * 0.25), (r * 0.74, r * 0.09, r * 0.25), (-r * 0.74, r * 0.09, r * 0.25)], "iron_dark", dirt=0.4)


def hook(g, p, n, r=0.75, t=0.14, mat="under_brass", turn=0.0):
    """Cup hook screwed into something that looks to n; the ring opens upwards when n points down. Returns the place a cable hangs from."""
    m = on(p, n) @ kit.mat_rot(rz=turn)
    if not g.iscol:
        with g.at(m=m):
            g.cyl(t * 2.6, 0.10, (0, 0, 0), 6, mat)
            g.tube([(0, 0, 0), (0, 0, r * 0.8)] + [(r * math.sin(rad(a)), 0, r * 1.8 - r * math.cos(rad(a))) for a in range(0, 271, 54)], t, 4, mat)
    return m @ Vector((0, 0, r * 2.8 - t))


def flex(g, pts, r=0.2, mat="floor_black", n=6, cuts=5, tight=0.5):
    """Cable through the given points in soft bends."""
    if g.iscol or len(pts) < 2:
        return
    P = [Vector(p) for p in pts]
    if len(P) > 2:
        Q, out = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]], []
        for i in range(1, len(Q) - 2):
            a, b, c, d = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
            for k in range(cuts):
                t = k / cuts
                m0, m1 = (c - a) * tight, (d - b) * tight
                out.append(b * (2 * t ** 3 - 3 * t * t + 1) + m0 * (t ** 3 - 2 * t * t + t) + c * (3 * t * t - 2 * t ** 3) + m1 * (t ** 3 - t * t))
        P = out + [P[-1]]
    g.tube(P, r, n, mat, wear=0.0)


def coil(g, a, b, r, turns, t=0.16, mat="floor_black", n=5, seg=9):
    """Cable wound round a stick from a to b, r = radius of the stick."""
    if g.iscol:
        return
    a, b = Vector(a), Vector(b)
    m = Matrix.Translation(a) @ kit.frame(b - a, (0, 0, 1) if abs((b - a).normalized().z) < 0.9 else (0, 1, 0))
    L = (b - a).length
    N = int(turns * seg)
    g.tube([m @ Vector(((r + t * 0.8) * math.cos(math.tau * i / seg), (r + t * 0.8) * math.sin(math.tau * i / seg), L * i / N)) for i in range(N + 1)], t, n, mat, wear=0.0)


def bell_lamp(s, p, d, r=1.9, kind="spot", body="under_cream", glow="lamp_warm", stem=None):
    """Clip-on lamp: a bell of thin metal that looks along d, its bulb in it. stem = where its arm is fixed."""
    g = s.v
    d = Vector(d).normalized()
    with g.at(m=Matrix.Translation(Vector(p)) @ kit.frame(d, (0, 0, 1) if abs(d.z) < 0.9 else (0, 1, 0))):
        prof = [(0.34 * r, -1.35 * r), (0.40 * r, -0.80 * r), (0.62 * r, -0.55 * r), (0.86 * r, -0.25 * r), (r, 0.10 * r)]
        g.lathe([(0.004, -1.42 * r)] + prof, 14, body, wear=0.2)
        g.lathe([(q * 0.95, z) for q, z in reversed(prof[1:])] + [(0.004, -0.78 * r)], 14, "room_enamel")
        g.lathe([(r, 0.10 * r), (0.95 * r, 0.10 * r)], 14, body, wear=0.9)
        g.lathe([(0.004, 0.02 * r), (0.26 * r, -0.10 * r), (0.34 * r, -0.36 * r), (0.18 * r, -0.80 * r)][::-1], 9, glow)
    if stem is not None:
        flex(g, [Vector(p) - d * 1.25 * r, (Vector(p) - d * 1.8 * r).lerp(Vector(stem), 0.4), stem], 0.24, "floor_steel", 7, 4)
    s.lamp(Vector(p) + d * 0.6 * r, d, kind)


def pencil(g, a, b, r=0.23, mat="plastic_red", sharp=True):
    """Hexagonal pencil from a to b, its point at b."""
    if g.iscol:
        g.bar(a, b, r * 1.8, r * 1.8)
        return
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    with g.at(m=Matrix.Translation(a) @ kit.frame(b - a)):
        c = 1.3 if sharp else 0.0
        g.lathe([(r, 0.0), (r, L - c)], 6, mat, smooth=False, wear=0.5)
        g.lathe([(0.004, 0.0), (r, 0.0)][::1], 6, "floor_steel", smooth=False)
        if sharp:
            g.lathe([(r, L - c), (r * 0.34, L - c * 0.34)], 6, "paint_white", smooth=False, dirt=0.75)
            g.lathe([(r * 0.34, L - c * 0.34), (0.004, L)], 6, "iron_dark", smooth=False)


def rug(g, sk, i0, i1, j0, j1, mat="floor_cloth_red", lift=0.05, rim=0.16, tile=1.0):
    """Runner nailed on something that is driven on: follows every fold of the Skin sk, has a hem and a little thickness."""
    if g.iscol:
        return
    I, J = sk.steps(i0, i1), sk.steps(j0, j1)
    P = [[sk.at(i, j, lift) for j in J] for i in I]
    B = [[sk.at(i, j, 0.0) for j in J] for i in I]
    s = [0.0]
    for a, b in zip(P[0], P[0][1:]):
        s.append(s[-1] + (b - a).length)
    a_ = [0.0]
    for p, q in zip(P, P[1:]):
        a_.append(a_[-1] + (q[0] - p[0]).length)
    with g.part():
        for i in range(len(I) - 1):
            for j in range(len(J) - 1):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                a51.quad(g, [P[x][y] for x, y in q], mat, [(s[y] * tile, a_[x] * tile) for x, y in q], out=sk.nor((I[i] + I[i + 1]) / 2, (J[j] + J[j + 1]) / 2), smooth=True)
            for y, sg in ((0, -1), (len(J) - 1, 1)):
                f = [P[i][y], P[i + 1][y], B[i + 1][y], B[i][y]]
                g.face(f, mat, [(0, a_[i]), (0, a_[i + 1]), (0.1, a_[i + 1]), (0.1, a_[i])], out=(P[i][-1] - P[i][0]) * sg, wear=0.8)
        for x, sg in ((0, -1), (len(I) - 1, 1)):
            for j in range(len(J) - 1):
                g.face([P[x][j], P[x][j + 1], B[x][j + 1], B[x][j]], mat, [(s[j], 0), (s[j + 1], 0), (s[j + 1], 0.1), (s[j], 0.1)], out=(P[-1][0] - P[0][0]) * sg, wear=0.8)


def post(g, c, prof, band="side", r=0.45, kr=2, off=None, wear=0.8, dirt=1.0, mat="floor_wood", step=5.0, caps=(False, True), bands=None):
    """Square leg standing at c = (x, y): prof = [(height, half its width)], as many blocks, necks and coves as one likes."""
    off = g.rng.random() * 16 if off is None else off
    if g.iscol:
        P = [[(c[0] + sx * h, c[1] + sy * h, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, h in prof]
        with g.part():
            for a, b in zip(P, P[1:]):
                for i in range(4):
                    k = (i + 1) % 4
                    g.face([a[i], a[k], b[k], b[i]], out=(a[i][0] + a[k][0] - 2 * c[0], a[i][1] + a[k][1] - 2 * c[1], 0))
            g.face(P[0], out=(0, 0, -1))
            g.face(P[-1], out=(0, 0, 1))
        return
    Z = []
    for (z0, h0), (z1, h1) in zip(prof, prof[1:]):
        n = max(1, math.ceil((z1 - z0) / step - 1e-6))
        Z += [(lerp(z0, z1, i / n), lerp(h0, h1, i / n), 1.0 if abs(h1 - h0) > 0.3 * (z1 - z0) and i == 0 else 0.0) for i in range(n)]
    Z.append((*prof[-1], 0.0))
    W = 2 * sorted(h for _, h in prof)[len(prof) // 2]
    O = outline(W, W, r, band, bands, kr)
    with g.at(c[0], c[1], 0), g.part():
        for bd, pts in O.values():
            for (x0, y0, e0, c0), (x1, y1, e1, c1) in zip(pts, pts[1:]):
                for (z0, h0, w0), (z1, h1, w1) in zip(Z, Z[1:]):
                    k0, k1 = 2 * h0 / W, 2 * h1 / W
                    p = lambda x, y, k, z: (math.copysign(max(0.0, abs(x) + (k - 1) * W / 2 * (abs(x) > W / 2 - r - 1e-6) + (k - 1) * abs(x) * (abs(x) <= W / 2 - r - 1e-6)), x),
                                            math.copysign(max(0.0, abs(y) + (k - 1) * W / 2 * (abs(y) > W / 2 - r - 1e-6) + (k - 1) * abs(y) * (abs(y) <= W / 2 - r - 1e-6)), y), z)
                    f = [p(x0, y0, k0, z0), p(x1, y1, k0, z0), p(x1, y1, k1, z1), p(x0, y0, k1, z1)]
                    a51.quad(g, f, mat, [wood(bd, z0 + off, c0), wood(bd, z0 + off, c1), wood(bd, z1 + off, c1), wood(bd, z1 + off, c0)], out=(x0 + x1, y0 + y1, 0), smooth=True,
                             wear=[max(e0, w0) * wear, max(e1, w0) * wear, max(e1, w1) * wear, max(e0, w1) * wear], dirt=dirt)
        for on_, (z, h), sg in ((caps[0], prof[0], -1), (caps[1], prof[-1], 1)):
            if on_:
                sawn(g, [(p[0] * 2 * h / W, p[1] * 2 * h / W) for _, q in O.values() for p in q[:-1]], z, sg, off, mat=mat)


def label(g, name, w, p, n, up=(0, 0, 1), roll=0.0, lift=0.015, h=None):
    """Picture from the sheet, w metres wide, its middle at p on a surface that looks to n, its top toward `up`."""
    if g.iscol:
        return
    sheet, (u0, v0, u1, v1), k = a51.shape(name)
    h = h or w / k
    with g.at(m=on(p, n, up) @ kit.mat_rot(rz=roll)):
        g.face([(-w / 2, -h / 2, lift), (w / 2, -h / 2, lift), (w / 2, h / 2, lift), (-w / 2, h / 2, lift)], "sign_" + sheet, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], out=(0, 0, 1))


def lashing(g, c, half, z, turns=3, t=0.2, mat="floor_black", gap=2.2):
    """Cable wound round a square leg."""
    if g.iscol:
        return
    k = half + t * 0.9
    b = 0.45
    loop = [(k, -k + b), (k, k - b), (k - b, k), (-k + b, k), (-k, k - b), (-k, -k + b), (-k + b, -k), (k - b, -k)]
    pts = []
    for i in range(turns * 8 + 1):
        x, y = loop[i % 8]
        pts.append((c[0] + x, c[1] + y, z + t * gap * i / 8))
    g.tube(pts, t, 4, mat, wear=0.0)


def plug(g, m, mat="floor_clip", r=0.2, pins=True, flex_mat=None):
    """British three pin plug: m is its place, pins toward +Z, the flex leaves downwards (-Y). Returns where the flex starts."""
    m = Matrix(m)
    if not g.iscol:
        with g.at(m=m):
            w, h = 1.45, 1.55
            face = [(-w, -h * 0.55), (-w * 0.62, -h), (w * 0.62, -h), (w, -h * 0.55), (w, h * 0.55), (w * 0.62, h), (-w * 0.62, h), (-w, h * 0.55)]
            with g.part():
                k = lambda f, z: [(x * f, y * f, z) for x, y in face]
                R = [k(1.0, 0.0), k(1.0, -0.55), k(0.86, -0.95), k(0.62, -1.15)]
                for a, b in zip(R, R[1:]):
                    for i in range(8):
                        j = (i + 1) % 8
                        g.face([a[i], a[j], b[j], b[i]], mat, out=(a[i][0] + a[j][0], a[i][1] + a[j][1], -0.3), wear=0.4, smooth=True)
                g.face(R[0], mat, out=(0, 0, 1))
                g.face(R[-1], mat, out=(0, 0, -1), smooth=True)
            g.cyl(0.34, 0.5, (0, -h - 0.42, -0.5), 8, mat, axis=(0, 1, 0))
            if pins:
                for x, y, a, b in ((0, 0.72, 0.26, 0.5), (-0.7, -0.62, 0.4, 0.25), (0.7, -0.62, 0.4, 0.25)):
                    g.box(a, b, 1.25 if x == 0 else 1.1, (x, y, 0.6 if x == 0 else 0.52), "under_brass", c=0.03)
    return m @ Vector((0, -1.95, -0.5))


def tape_on(g, sk, line, X, name, d, w, lift=0.075):
    """Label lying across something that is driven on: sk = its Skin, line = the line it was made from, X = its columns in metres from the
    middle, d = distance along the line of the label's lower edge. Returns the distances it covers."""
    sheet, (u0, v0, u1, v1), k = a51.shape(name)
    h = w / k
    row = lambda q: next(i + (q - a[3]) / (b[3] - a[3]) for i, (a, b) in enumerate(zip(line, line[1:])) if b[3] >= q)
    col = lambda q: next(j + (q - a) / (b - a) for j, (a, b) in enumerate(zip(X, X[1:])) if b >= q)
    dist = lambda i: lerp(line[int(i)][3], line[min(len(line) - 1, int(i) + 1)][3], i - int(i))
    x = lambda j: lerp(X[int(j)], X[min(len(X) - 1, int(j) + 1)], j - int(j))
    sk.patch(g, "sign_" + sheet, row(d), row(d + h), col(-w / 2), col(w / 2), lift, uv=lambda i, j: (lerp(u0, u1, x(j) / w + 0.5), lerp(v0, v1, (dist(i) - d) / h)))
    return d - 0.4, d + h + 0.4


def snapped(g, p, d, r, L=2.6, n=12, seed=1, band="side", off=0.0, taper=0.92):
    """End of a round stick that broke off: p = middle where the sound wood ends, d = the way it points. Splinters round a hollow."""
    if g.iscol:
        return
    q = kit.random.Random(seed)
    A = [math.tau * k / n for k in range(n)]
    ln = [L * (q.uniform(0.45, 1.0) if k % 2 else q.uniform(0.05, 0.4)) * (0.65 + 0.35 * math.cos(a - seed)) for k, a in enumerate(A)]
    with g.at(m=on(p, d)), g.part():
        a = [(r * math.cos(t), r * math.sin(t), 0.0) for t in A]
        b = [(r * taper * (0.86 if k % 2 else 0.97) * math.cos(t), r * taper * (0.86 if k % 2 else 0.97) * math.sin(t), ln[k]) for k, t in enumerate(A)]
        c = (0.1 * r, 0.1 * r, -0.12 * L)
        w = min(wide("torn"), math.tau * r / 2)
        s = lambda k: fold(k / n * 2) * w
        for k in range(n):
            j = (k + 1) % n
            out = (a[k][0] + a[j][0], a[k][1] + a[j][1], 0)
            g.face([a[k], a[j], b[j], b[k]], "floor_wood", [wood("torn", off, s(k)), wood("torn", off, s(k + 1)), wood("torn", off + b[j][2], s(k + 1)), wood("torn", off + b[k][2], s(k))], out=out, wear=[0.3, 0.3, 1.0, 1.0])
            g.face([b[k], b[j], c], "floor_wood", [wood("torn", off + b[k][2], s(k)), wood("torn", off + b[j][2], s(k + 1)), wood("torn", off, w / 2)], out=(-out[0], -out[1], 0.3 * r), wear=[1.0, 1.0, 0.0], dirt=0.8)


def rim(g, prof, n=40, band="side", off=0.0, mat="floor_wood", wear=0.5, a0=0.0, a1=360.0, dirt=1.0):
    """Edge of a round piece of wood, turned about local Z: prof = [(radius, height)], the grain runs round. Up the line, the outside is where the
    radius grows."""
    run = [0.0]
    for a, b in zip(prof, prof[1:]):
        run.append(run[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    R = max(p[0] for p in prof)
    k = min(1.0, wide(band) / run[-1])
    e = wear if isinstance(wear, (list, tuple)) else [wear] * len(prof)
    with g._auto():
        for i in range(n):
            t0, t1 = rad(lerp(a0, a1, i / n)), rad(lerp(a0, a1, (i + 1) / n))
            for j in range(len(prof) - 1):
                (r0, z0), (r1, z1) = prof[j], prof[j + 1]
                g.face([(r0 * math.cos(t0), r0 * math.sin(t0), z0), (r0 * math.cos(t1), r0 * math.sin(t1), z0), (r1 * math.cos(t1), r1 * math.sin(t1), z1), (r1 * math.cos(t0), r1 * math.sin(t0), z1)],
                       mat, None if g.iscol else [wood(band, t0 * R + off, run[j] * k), wood(band, t1 * R + off, run[j] * k), wood(band, t1 * R + off, run[j + 1] * k), wood(band, t0 * R + off, run[j + 1] * k)],
                       smooth=True, wear=[e[j], e[j], e[j + 1], e[j + 1]], dirt=dirt)


def disc(g, R, n, band, off, height=None, z=0.0, down=False, count=4, step=2.4, dirt=1.0, seed=2, lines=()):
    """Round board glued up from `count` planks that run along local Y; height(x, y) bends it. lines: places on Y with points of their own."""
    if g.iscol:
        return
    ring = kit.circle(R, n)                     # corners where rim() has them
    q = kit.random.Random(seed)
    w = 2 * R / count
    f = height or (lambda x, y: z)
    for i in range(count):
        a, b = -R + w * i, -R + w * (i + 1)
        P = clip(clip(ring, 0, a, 1), 0, b, -1)
        o, m = off + q.uniform(0, 16), q.random() < 0.5
        k = min(1.0, wide(band) / w)
        P = kit.dens(kit.ccw(P), step)
        X = lambda y: math.sqrt(max(0.0, R * R - y * y))
        L = [[(lerp(max(a, -X(y)) + 0.05, min(b, X(y)) - 0.05, t / 4), y) for t in range(5)] for y in lines if min(b, X(y)) - max(a, -X(y)) > 1.0]
        g.region(P, mat="floor_wood", step=step, height=f, down=down, smooth=True, dirt=dirt, seed=i, lines=L,
                 uv=lambda x, y, a=a, b=b, o=o, m=m: wood(band, y + o, ((b - x) if m else (x - a)) * k))


def clip(poly, axis, at, sg):
    """Part of an outline on one side of a line across: sg * (coordinate - at) >= 0."""
    out = []
    n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]
        a, b = sg * (p[axis] - at), sg * (q[axis] - at)
        if a >= -1e-9:
            out.append(p)
        if a * b < -1e-12:
            t = a / (a - b)
            out.append((lerp(p[0], q[0], t), lerp(p[1], q[1], t)))
    return out


def print_of(g, mat, box, w, h, p, n, up=(0, 0, 1), roll=0.0, lift=0.015, size=2048):
    """Piece of somebody else's sheet: box in pixels from the upper left corner."""
    if g.iscol:
        return
    x0, y0, x1, y1 = box
    uv = [(x0 / size, 1 - y1 / size), (x1 / size, 1 - y1 / size), (x1 / size, 1 - y0 / size), (x0 / size, 1 - y0 / size)]
    with g.at(m=on(p, n, up) @ kit.mat_rot(rz=roll)):
        g.face([(-w / 2, -h / 2, lift), (w / 2, -h / 2, lift), (w / 2, h / 2, lift), (-w / 2, h / 2, lift)], mat, uv, out=(0, 0, 1))


def shopwall(g, w=150.0, top=110.0):
    """For the pictures only: the wall of the shop, y = 0, with the cove the game builds in front of it."""
    A = [rad(6.0 * i) for i in range(16)]
    P = [(-16.0 - 0.5, 0.0)] + [(-16.0 + 16.0 * math.sin(a), 16.0 - 16.0 * math.cos(a)) for a in A]
    run = [0.0]
    for a, b in zip(P, P[1:]):
        run.append(run[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    xs = kit.linspace(-w, w, 16)
    with g.part():
        for i in range(len(P) - 1):
            for a, b in zip(xs, xs[1:]):
                g.face([(a, *P[i]), (b, *P[i]), (b, *P[i + 1]), (a, *P[i + 1])], "floor_earth", [(a, run[i]), (b, run[i]), (b, run[i + 1]), (a, run[i + 1])], out=(0, -1, 1), smooth=True, dirt=0.62)
        for z0, z1 in ((16.0, 45.0), (45.0, top)):
            for a, b in zip(xs, xs[1:]):
                g.face([(a, 0, z0), (b, 0, z0), (b, 0, z1), (a, 0, z1)], "room_plaster", [(p / 24.0, q / 24.0) for p, q in ((a, z0), (b, z0), (b, z1), (a, z1))], out=(0, -1, 0), dirt=0.55)
