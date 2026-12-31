"""One brown shoe, PLOD & SON, nine and a half, wide. Its heel is trodden down, its insole has crept out and its sole has let go at the toe:
up the insole, through the shoe and out of its mouth, or the other way. And a sock, not of the same person."""
import math

import atlas
import fk
import kit
import lines
from fk import M, UP, Vector, lerp, linspace, rad
from kit import smooth, smoother
from mathutils.bvhtree import BVHTree

IDS = ["shoe", "sock"]
SHOTS = {}

# stations round the shoe, from the middle of its heel along the outer side (-x) to the toe (+y) and back along the inner side:
# where the leather leaves the sole (x, y), its upper edge (x, y, z), how high and how far out it starts, a point it is pulled to
ST = [((0.10, -9.75), (0.10, -7.20, 2.05), 0.45, 0.50, (0.10, -8.90, 2.30)),
      ((-1.30, -9.50), (-1.00, -7.25, 2.05), 0.50, 0.50, (-1.15, -8.80, 2.32)),
      ((-2.00, -8.85), (-1.72, -7.60, 2.60), 0.80, 0.45, (-2.00, -8.20, 2.85)),
      ((-2.42, -7.85), (-2.18, -7.50, 3.85), 1.00, 0.30, (-2.45, -7.80, 3.20)),
      ((-2.58, -6.50), (-2.30, -6.50, 4.85), 1.20, 0.25, (-2.50, -6.50, 3.90)),
      ((-2.60, -4.90), (-2.25, -5.00, 5.35), 1.30, 0.25, (-2.55, -5.00, 4.20)),
      ((-2.70, -3.00), (-2.00, -3.40, 5.75), 1.40, 0.25, (-2.60, -3.30, 4.50)),
      ((-2.85, -1.20), (-1.55, -2.20, 5.60), 1.50, 0.28, (-2.50, -1.90, 4.90)),
      ((-3.16, 0.20), (-1.20, -1.00, 5.20), 1.60, 0.32, (-2.50, -0.60, 4.80)),
      ((-3.50, 1.70), (-0.95, 0.20, 4.85), 1.70, 0.36, (-2.50, 0.80, 4.60)),
      ((-3.72, 3.20), (-0.75, 1.30, 4.50), 1.80, 0.40, (-2.50, 2.00, 4.40)),
      ((-3.70, 4.70), (-0.52, 2.20, 4.25), 2.00, 0.45, (-2.25, 3.30, 4.20)),
      ((-3.25, 6.40), (-0.30, 2.72, 4.13), 2.25, 0.50, (-1.75, 4.60, 4.00)),
      ((-2.20, 8.20), (-0.12, 2.90, 4.10), 2.45, 0.55, (-1.05, 5.60, 3.85)),
      ((-0.75, 9.45), (0.00, 2.95, 4.10), 2.50, 0.55, (-0.35, 6.20, 3.80)),
      ((0.60, 9.70), (0.10, 2.95, 4.10), 2.50, 0.55, (0.32, 6.40, 3.80)),
      ((1.90, 9.20), (0.20, 2.90, 4.10), 2.45, 0.55, (0.98, 6.10, 3.80)),
      ((3.00, 7.70), (0.36, 2.78, 4.15), 2.30, 0.50, (1.75, 5.30, 3.95)),
      ((3.50, 5.80), (0.54, 2.35, 4.22), 2.10, 0.45, (2.20, 4.00, 4.12)),
      ((3.50, 4.00), (0.75, 1.50, 4.45), 1.90, 0.40, (2.40, 2.50, 4.35)),
      ((3.30, 2.30), (0.95, 0.40, 4.80), 1.75, 0.36, (2.40, 1.10, 4.60)),
      ((2.85, 0.40), (1.20, -0.90, 5.20), 1.60, 0.30, (2.20, -0.40, 4.85)),
      ((2.40, -1.40), (1.55, -2.10, 5.60), 1.50, 0.26, (2.20, -1.80, 4.90)),
      ((2.15, -3.30), (1.90, -3.40, 5.75), 1.40, 0.24, (2.22, -3.30, 4.50)),
      ((2.25, -5.20), (2.05, -5.00, 5.35), 1.30, 0.24, (2.35, -5.00, 4.20)),
      ((2.42, -6.80), (2.15, -6.50, 4.85), 1.20, 0.25, (2.40, -6.60, 3.90)),
      ((2.35, -8.10), (2.10, -7.60, 3.85), 1.00, 0.30, (2.35, -7.90, 3.20)),
      ((1.95, -9.00), (1.65, -7.70, 2.60), 0.80, 0.45, (1.95, -8.30, 2.85)),
      ((1.25, -9.50), (1.00, -7.30, 2.05), 0.50, 0.50, (1.10, -8.80, 2.32))]
N = len(ST)
TOE = 15.0                      # number of the station at the tip
YB, RB, AB = 2.6, 7.6, rad(31)          # behind this the leather has let go and curls up

# way over the insole: up from the floor, over the trodden heel, down to the ball of the foot. Its upper side; 0.2 thick
R0, R1, R2 = 12.0, 8.5, 13.0
A0, A1 = rad(17.5), rad(11.5)


def insole_line():
    def make(m, d):
        return lines.Line([(0.9, 0.0), (R0 * A0, 1 / R0), (m, 0.0), (R1 * (A0 + A1), -1 / R1), (d, 0.0), (R2 * A1, 1 / R2), (0.8, 0.0)], 1.4)
    # its highest point lies 2.5 up; it ends 0.62 up
    def top(m):
        return max(q[2] for q in make(m, 1.0).p)
    m = lines.solve(top, 2.5 - 0.2, 0.2, 14.0)
    d = lines.solve(lambda d: -make(m, d).end[2], -(0.62 - 0.2), 0.05, 20.0)
    return make(m, d)


INS = insole_line()
_top = max(INS.p, key=lambda q: q[2])
Y0 = -8.95 - _top[1]            # where it begins on the floor


def insole_z(y):
    return INS.at_y(y - Y0)[1] + 0.2


def sole_top(y):
    """Upper side of the sole, which one drives on in front of the insole."""
    e = INS.end[1] + Y0
    z = insole_z(min(y, e)) - 0.26 if y > -8.0 else 9.0
    z = min(1.78, max(0.36, z))
    return lerp(z, 0.17, smooth(7.6, 9.9, y))


def ring(vals):
    """Closed smooth curve through numbers or tuples; the argument counts them."""
    n = len(vals)
    one = isinstance(vals[0], (int, float))
    V = [(v,) for v in vals] if one else vals

    def f(q):
        i = math.floor(q)
        t = q - i
        a, b, c, d = V[(i - 1) % n], V[i % n], V[(i + 1) % n], V[(i + 2) % n]
        r = tuple(0.5 * ((2 * y) + (z - x) * t + (2 * x - 5 * y + 4 * z - w) * t * t + (3 * y - x - 3 * z + w) * t ** 3) for x, y, z, w in zip(a, b, c, d))
        return r[0] if one else r
    return f


fB, fT, fH, fO, fC = ring([s[0] for s in ST]), ring([s[1] for s in ST]), ring([s[2] for s in ST]), ring([s[3] for s in ST]), ring([s[4] for s in ST])


def outward(q):
    a, b = fB(q - 0.05), fB(q + 0.05)
    d = Vector((b[0] - a[0], b[1] - a[1]))
    d.normalize()
    return Vector((-d.y, d.x, 0.0))          # the stations run clockwise seen from above


def curl(p):
    """Bends what is in front of the ball of the foot upwards."""
    x, y, z = p
    if y <= YB:
        return Vector(p)
    z0 = 0.36
    s = y - YB
    a = min(AB, s / RB)
    # softly into the bend
    a = AB * smoother(s / (RB * AB * 1.9)) if s < RB * AB * 1.9 else AB
    n = 12
    cy, cz, h = YB, z0, s / n
    for i in range(n):
        t = (i + 0.5) * h
        b = AB * smoother(t / (RB * AB * 1.9))
        cy += h * math.cos(b)
        cz += h * math.sin(b)
    return Vector((x, cy - math.sin(a) * (z - z0), cz + math.cos(a) * (z - z0)))


def raw(q, t):
    """Leather before it is creased and curled."""
    b, c, e, k, u = fB(q), fC(q), fT(q), fH(q), fO(q)
    o = outward(q)
    p0 = Vector((b[0], b[1], sole_top(b[1])))
    p1 = p0 + UP * k + o * u
    p2, p3 = Vector(c), Vector(e)
    s = 1 - t
    return p0 * s ** 3 + p1 * 3 * s * s * t + p2 * 3 * s * t * t + p3 * t ** 3


def normal(f, q, t, e=0.012):
    a, b = f(q + e, t) - f(q - e, t), f(q, min(1.0, t + e)) - f(q, max(0.0, t - e))
    n = b.cross(a)
    return n.normalized() if n.length > 1e-9 else UP


def creases(p):
    """Where the foot bent it, ten thousand times."""
    w = smooth(1.9, 3.0, p.y) * smooth(6.1, 4.6, p.y) * smooth(1.0, 2.6, p.z)
    if w <= 0:
        return 0.0
    y = p.y + 0.16 * p.x * p.x * 0.12 + 0.30 * kit.fbm((p.x * 0.5, p.y * 0.4, 3.0), 1.0, 2, 4)
    return -0.15 * w * (0.5 + 0.5 * math.cos(math.tau * y / 0.98)) ** 2.2


def skin(q, t):
    """Outside of the shoe."""
    p = raw(q, t)
    d = creases(p) + 0.045 * kit.fbm(p, 0.45, 2, 6) * smooth(0.0, 0.15, t)
    if d:
        p = p + normal(raw, q, t) * d
    return curl(p)


def inner(q, t, h=0.30):
    return skin(q, t) - normal(skin, q, t) * h


# ---------------------------------------------------------------- shoe

def sole(g, out, zt, zb, mat, side, step=1.7, edge=0.8, wear=0.8, z_lip=0.0, bottom=True, top=True):
    """Slab over an outline (counter-clockwise) with an uneven upper and lower side."""
    O = kit.dens(kit.ccw(out), edge)
    with g._auto():
        if top:
            g.region(O, (), mat, step, height=lambda x, y: zt(x, y), smooth=True)
        if bottom:
            g.region(O, (), side, step if not g.iscol else step * 1.5, height=lambda x, y: zb(x, y), down=True, smooth=True)
        n = len(O)
        acc = 0.0
        for i in range(n):
            a, b = O[i], O[(i + 1) % n]
            L = math.dist(a, b)
            za, zb_, ya, yb_ = zt(*a), zt(*b), zb(*a), zb(*b)
            k = 1 if g.iscol else 2
            for j in range(k):
                t0, t1 = j / k, (j + 1) / k
                q = [(*a, lerp(ya, za, t0)), (*b, lerp(yb_, zb_, t0)), (*b, lerp(yb_, zb_, t1)), (*a, lerp(ya, za, t1))]
                g.face(q, side, [(acc, q[0][2]), (acc + L, q[1][2]), (acc + L, q[2][2]), (acc, q[3][2])], smooth=True, wear=[0.0, 0.0, wear, wear] if j == k - 1 else 0.0)
            acc += L


def seam(g, pts, w=0.45, h=0.02, off=0.0, mat="goods1"):
    """Stitches along points on the leather: [(point, normal)]."""
    if g.iscol:
        return
    y0, y1 = atlas.GOODS1["stitch"]
    L = [off]
    for (a, _), (b, _) in zip(pts, pts[1:]):
        L.append(L[-1] + (b - a).length)
    E = []
    for i, (p, n) in enumerate(pts):
        d = (pts[min(len(pts) - 1, i + 1)][0] - pts[max(0, i - 1)][0]).normalized()
        s = d.cross(n).normalized()
        E.append((p + n * h - s * w / 2, p + n * (h + 0.012), p + n * h + s * w / 2))
    v0, v1, vm = 1 - (y0 + 2) / 2048, 1 - (y1 - 2) / 2048, 1 - (y0 + y1) / 4096
    with g.part():
        for i in range(len(E) - 1):
            a, b = E[i], E[i + 1]
            u0, u1 = L[i] / 16.0, L[i + 1] / 16.0
            for j, (c, d) in enumerate(((v0, vm), (vm, v1))):
                g.face([a[j + 1], b[j + 1], b[j], a[j]], M(mat), [(u0, d), (u1, d), (u1, c), (u0, c)], smooth=True, out=pts[i][1])


def shoe(p):
    v, c = p.v, p.c
    ln = INS
    fk.check_foot("shoe insole", ln)
    # ---- the leather, outside and lining, one closed skin
    qs = linspace(0, N, 88)
    ts = [0.0, 0.03, 0.08, 0.15, 0.24, 0.33] + linspace(0.40, 0.94, 14) + [0.975, 1.0]
    i0 = len(v.P)
    f0 = len(v.F)
    v.grid(lambda q, t: skin(q % N, t), qs, ts, M("shoe"), smooth=True, flip=True, swap=False, wear=lambda q, t: 0.55 if t > 0.98 or t < 0.02 else 0.12 * (abs(creases(raw(q % N, t))) > 0.06))
    f1 = len(v.F)
    qi, ti = linspace(0, N, 53), [0.0, 0.10, 0.22, 0.34, 0.46, 0.58, 0.70, 0.82, 0.92, 1.0]
    v.grid(lambda q, t: inner(q % N, t), qi, ti, M("canvas"), smooth=True)
    # the edges: bound above, turned in and glued below
    for t, r in ((1.0, 0.17), (0.0, 0.0)):
        if r:
            v.tube([(skin(q % N, t) + inner(q % N, t)) / 2 for q in qs[:-1]], r, 6, M("shoe"), closed=True, wear=0.5)
        else:
            v.grid(lambda q, w: skin(q % N, 0.0).lerp(inner(q % N, 0.0), w), qs, [0.0, 1.0], M("shoe"), smooth=False, wear=lambda q, w: 0.6)
    assert i0 == 0
    bvh = BVHTree.FromPolygons([Vector(a) for a in v.P], [f for f in v.F[f0:f1]])
    cq, ct = linspace(0, N, 59), [0.0, 0.12, 0.26, 0.40, 0.54, 0.68, 0.80, 0.91, 1.0]
    with c.part():
        c.grid(lambda q, t: skin(q % N, t), cq, ct, flip=True)
        c.grid(lambda q, t: inner(q % N, t, 0.42), cq, ct)
        for t in (0.0, 1.0):
            c.grid(lambda q, w: skin(q % N, t).lerp(inner(q % N, t, 0.42), w), cq, [0.0, 1.0], flip=t > 0.5)

    def on(q, t):
        return skin(q, t), normal(skin, q, t)

    # ---- sole: runs along under everything, thick at the back, worn away under the ball
    rim = [Vector((*fB(q), 0)) + outward(q) * 0.34 for q in linspace(0, N, 60)[:-1]]
    rim = kit.ccw([(a.x, a.y) for a in rim])
    zt = lambda x, y: sole_top(y) - 0.012 * (abs(x) > 3.2)          # noqa: E731

    def zb(x, y):
        # heel seat, arch, ball: the toe lies on the floor
        return max(0.0, sole_top(y) - 0.42) if y < 7.6 else 0.0
    sole(v, rim, zt, zb, M("lining"), M("black"))
    sole(c, rim, zt, zb, None, None, step=2.2, edge=1.2)
    heel = [a for a in kit.dens(rim, 0.6) if a[1] < -4.7]
    heel = kit.ccw(sorted([a for a in heel if a[0] < 0], key=lambda a: -a[1]) + sorted([a for a in heel if a[0] >= 0], key=lambda a: a[1]))
    for g in (v, c):
        sole(g, heel, lambda x, y: sole_top(y) - 0.40, lambda x, y: 0.0, M("black"), M("black"), top=g is c, step=3.0, edge=0.9)
    # three layers of leather in the heel, and one nail that has worked its way out
    for z in (0.42, 0.80, 1.14):
        n = len(heel)
        for i in range(n):
            a, b = heel[i], heel[(i + 1) % n]
            if a[1] < -4.78 or b[1] < -4.78:
                d = Vector((b[1] - a[1], a[0] - b[0], 0)).normalized() * 0.025
                v.face([(a[0] + d.x, a[1] + d.y, z), (b[0] + d.x, b[1] + d.y, z), (b[0] + d.x, b[1] + d.y, z + 0.035), (a[0] + d.x, a[1] + d.y, z + 0.035)], M("lining"), out=d, wear=0.5)
    # the welt: stitches all round, in front of the heel
    w = []
    for q in linspace(3.6, 26.6, 74):
        b = Vector((*fB(q), 0)) + outward(q) * 0.17
        w.append((Vector((b.x, b.y, sole_top(b.y))), UP))
    seam(v, w, 0.36, 0.012)

    # ---- insole: the heel end lies on the floor, 9 1/2 wide
    fr = fk.frames(ln, 0.75, 4.0, y0=Y0, z0=0.2)
    S = ln.S

    def half(s):
        k = s / S
        e = math.sqrt(max(0.0, 1 - max(0.0, 1 - s / 1.9) ** 2)) if s < 1.9 else 1.0
        h = lerp(2.10, 1.98, smooth(0.05, 0.5, k)) + 0.75 * smooth(0.62, 0.98, k)
        if s > S - 1.4:
            h *= math.sqrt(max(0.05, 1 - ((s - S + 1.4) / 1.4) ** 2 * 0.55))
        return h * max(0.16, e)
    ends = [fk.frames(ln, 9.0, 90.0, y0=Y0, z0=0.2, cut=(s, s + 0.5))[0] for s in (0.0, 0.06, 0.18, 0.36, 0.60, 0.92, 1.35, 1.90)] + [f for f in fr if f.s > 2.3]
    box = atlas.GOODS2["insole"]
    X0, L0 = 1.35, 6.0

    def sec(i, f):
        return fk.band(half(f.s), 0.2, 6, r=0.09, seg=2, shape=lambda w: 0.05 * (w / 2.2) ** 2)
    K = len(fk.band(1, 0.2, 6, r=0.09, seg=2))

    def printed(i, j, f):
        s, wd = ends[i].s, sec(i, ends[i])[j % K][0]
        return atlas.uv(lerp(box[0] + 2, box[2] - 2, min(1.0, max(0.0, wd / 4.6 + 0.5))), lerp(box[3] - 2, box[1] + 2, min(1.0, max(0.0, (s - X0) / L0))))
    cutp = [i for i, f in enumerate(ends) if f.s >= X0 - 0.4][0]
    X0 = ends[cutp].s
    cute = min(range(len(ends)), key=lambda i: abs(ends[i].s - X0 - L0))
    L0 = ends[cute].s - X0
    top = range(6, K - 5)
    fk.loft(v, ends, sec, M("lining"), wear=lambda j: 0.5 if j not in top else 0.0, skip=lambda i, j: cutp <= i < cute and j in top)
    fk.loft(v, ends, sec, M("goods2"), caps=(False, False), uv=printed, skip=lambda i, j: not (cutp <= i < cute and j in top))
    fk.solid(c, ends[4:], lambda i, f, d: fk.band(half(f.s), 0.2, 2, r=0.05, seg=1, drop=d))
    fk.wedge(c, ends[4], 1.75, 0.2, 1.4)
    # inside, the floor turns up into the walls: nothing gets caught in the corner
    for sg, a, b in ((-1, 4.2, 10.4), (1, 25.4, 19.2)):
        fl = []
        for q in linspace(a, b, 11):
            w = inner(q, 0.05, 0.42)
            fl.append((w, outward(q)))
        with c.part():
            R = []
            for i, (w, o) in enumerate(fl):
                z = max(sole_top(w.y), insole_z(w.y) - 0.05 if w.y < INS.end[1] + Y0 else 0.0) - 0.02
                b0 = Vector((w.x, w.y, z)) + o * 0.3
                r = 1.05
                pts = [b0 - UP * 0.2, b0 + UP * (r + 0.05)] + [b0 - o * (0.3 + r * (1 - math.sin(rad(t)))) + UP * r * (1 - math.cos(rad(t))) for t in (90, 60, 30, 0)] + [b0 - o * (0.3 + r) - UP * 0.2]
                R.append(pts)
            m = len(R[0])
            for r0, r1 in zip(R, R[1:]):
                mid = sum(r0 + r1, Vector()) / (2 * m)
                for j in range(m):
                    k = (j + 1) % m
                    q = [r0[j], r0[k], r1[k], r1[j]]
                    c.face(q, out=sum(q, Vector()) / 4 - mid)
            for r0, sgn in ((R[0], -1), (R[-1], 1)):
                c.face(r0, out=(R[1][0] - R[0][0]) * sgn if sgn < 0 else (R[-1][0] - R[-2][0]))
    fk.wedge(c, fk.Fr((0.5, 9.95, 0.17), (0, -1, 0), UP), 1.7, 0.17, 0.9)

    # ---- facings: a second layer over the sides, with the eyelets
    for q0, q1, sg in ((5.7, 11.3, 1), (23.6, 18.1, -1)):
        us = linspace(q0, q1, 19)

        def lowest(q):
            k = (q - q0) / (q1 - q0)
            return lerp(0.52, 0.70, smooth(0.0, 0.35, k)) if k < 0.85 else lerp(0.70, 0.97, smooth(0.85, 1.0, k))

        def flap(q, w, h=0.13):
            t = lerp(lowest(q), 0.995, w)
            a, n = on(q, t)
            return a + n * h * (1 if w > 0.01 else 0.75)
        ws = [0.0, 0.05, 0.25, 0.5, 0.75, 1.0]
        v.grid(flap, us, ws, M("shoe"), smooth=True, flip=sg > 0, wear=lambda q, w: 0.7 if w < 0.06 else 0.15)
        for w, h in ((0.0, 0),):
            v.grid(lambda q, k: flap(q, w).lerp(on(q, lowest(q))[0], k), us, [0.0, 1.0], M("shoe"), smooth=False, flip=sg < 0, wear=lambda q, k: 0.7)
        v.grid(lambda w, k: flap(q1, w).lerp(on(q1, lerp(lowest(q1), 0.995, w))[0], k), ws, [0.0, 1.0], M("shoe"), smooth=False, flip=sg > 0, wear=lambda q, k: 0.7)
        for d in (0.22, 0.52):
            pts = []
            for q in linspace(q0 + sg * 0.05, q1 - sg * 0.25, 26):
                a, n = on(q, 0.7)
                Lw = (flap(q, 1.0) - flap(q, 0.0)).length
                w = min(0.9, d / max(0.5, Lw))
                pts.append((flap(q, w), n))
            seam(v, pts, 0.34, 0.012, off=d * 9)
    # ---- eyelets and what is left of the lacing
    holes = {-1: [], 1: []}
    for sg, qq in ((-1, (6.75, 7.75, 8.75, 9.75, 10.7)), (1, (22.35, 21.4, 20.5, 19.6, 18.7))):
        for q in qq:
            t = 0.90
            a, n = on(q, t)
            holes[sg].append((a + n * 0.14, n))
            with v.at(m=kit.Matrix.Translation(a + n * 0.13) @ kit.frame(n)):
                v.lathe([(0.17, -0.02), (0.19, 0.05), (0.27, 0.06), (0.33, 0.0)][::-1], 12, M("steel"), wear=0.5)
                with v.part():
                    v.face([(0.18 * math.cos(kit.TAU * i / 10), 0.18 * math.sin(kit.TAU * i / 10), 0.012) for i in range(10)], M("black"), out=UP)
    lace = M("cloth_black")
    for i in (4, 3, 2):
        a, b = holes[-1][i], holes[1][i]
        m = (a[0] + b[0]) / 2 + UP * (0.10 + 0.16 * (i == 2))
        fk.cable(v, [a[0] - a[1] * 0.1, a[0] + a[1] * 0.10, a[0].lerp(m, 0.45) + UP * 0.12, m, b[0].lerp(m, 0.45) + UP * 0.12, b[0] + b[1] * 0.10, b[0] - b[1] * 0.1], 0.13, lace, 6, 0.6)
    a = holes[-1][2]
    z = 0.10
    fk.cable(v, [a[0] - a[1] * 0.1, a[0] + a[1] * 0.16, a[0] + Vector((-0.7, 0.3, 0.05)), Vector((-3.1, 0.6, 4.1)), Vector((-3.95, 0.9, 2.6)), Vector((-4.2, 1.2, 1.0)), Vector((-4.6, 1.6, z)), Vector((-6.2, 2.4, z)),
                 Vector((-7.6, 1.2, z)), Vector((-7.0, -0.6, z)), Vector((-5.6, -0.2, z + 0.12)), Vector((-5.9, 2.2, z + 0.2)), Vector((-7.4, 4.6, z)), Vector((-9.2, 5.4, z)), Vector((-10.4, 4.7, z))], 0.12, lace, 6, 0.4)
    e = Vector((-10.4, 4.7, z))
    v.rod(e - Vector((0.05, -0.04, 0)), e + Vector((-0.85, -0.52, 0)), 0.115, 8, M("steel"))
    b = holes[1][2]
    fk.cable(v, [b[0] - b[1] * 0.1, b[0] + b[1] * 0.16, b[0] + Vector((0.6, 0.5, 0.1)), Vector((2.6, 1.4, 4.25)), Vector((3.55, 1.7, 3.0)), Vector((3.9, 1.5, 1.6)), Vector((3.9, 0.9, 0.7)), Vector((4.3, 0.2, 0.2))], 0.12, lace, 6, 0.4)
    # ---- tongue, pushed back
    def tongue(a, s):
        y = lerp(3.2, -2.9, s)
        z = 3.92 + 1.55 * smooth(0.0, 0.75, s) + 0.95 * smooth(0.45, 1.0, s)
        h = lerp(1.15, 1.5, smooth(0, 0.6, s)) * (1 if s < 0.86 else math.sqrt(max(0.02, 1 - ((s - 0.86) / 0.15) ** 2 * 0.8)))
        x = a * h
        z += 0.10 * math.sin(s * 9 + a) * s - 0.30 * abs(a) ** 2.0 * (1 - 0.6 * s)
        return Vector((x + 0.1 * math.sin(s * 5), y - 0.9 * smooth(0.7, 1.0, s) ** 2, z))
    v.shell(tongue, linspace(1, -1, 9), linspace(0, 1, 14), 0.13, M("lining"), inner=M("lining"), side=M("shoe"), wear=0.7)
    c.shell(tongue, linspace(1, -1, 5), linspace(0, 1, 8), 0.2)
    # ---- the mouth: nails in the sole and in the leather, a few threads that still hold
    r = v.rng
    for k, q in enumerate(linspace(11.4, 19.0, 21)):
        o = outward(q)
        b = Vector((*fB(q), 0)) - o * (0.22 + 0.12 * r.random())
        if abs(b.x - 0.4) < 1.5 and k % 3:
            continue
        h = r.uniform(0.14, 0.40) if abs(b.x - 0.4) > 1.4 else 0.12
        z = sole_top(b.y)
        d = (UP + o * r.uniform(-0.45, 0.5) + Vector((r.uniform(-0.3, 0.3), r.uniform(-0.3, 0.3), 0))).normalized()
        v.tube([Vector((b.x, b.y, z - 0.02)), Vector((b.x, b.y, z)) + d * h * 0.7, Vector((b.x, b.y, z)) + d * h], 0.045, 5, M("steel"), radii=[0.05, 0.045, 0.008])
    for q in linspace(11.0, 19.4, 24):
        a, i = skin(q, 0.012), inner(q, 0.012)
        m = a.lerp(i, r.uniform(0.35, 0.65))
        n = (skin(q, 0.0) - skin(q, 0.05)).normalized()
        h = r.uniform(0.18, 0.48)
        d = (n + Vector((r.uniform(-0.3, 0.3), r.uniform(-0.3, 0.3), 0))).normalized()
        v.tube([m - n * 0.05, m + d * h * 0.7, m + d * h], 0.045, 5, M("steel"), radii=[0.05, 0.045, 0.008])
    for q in (10.6, 10.95, 11.3, 19.9, 19.5, 19.15):
        a = inner(q, 0.0, 0.15)
        b = Vector((*fB(q), 0)) - outward(q) * 0.1
        b.z = sole_top(b.y)
        m = (a + b) / 2 + Vector((r.uniform(-0.12, 0.12), r.uniform(-0.12, 0.12), -0.05))
        v.tube([a, m, b], 0.028, 4, M("canvas"))
    # ---- heel: a seam where the counter is sewn on, both sides
    for q0, q1 in ((3.3, 5.0), (26.3, 24.6)):
        pts = [on(lerp(q0, q1, k), lerp(0.10, 0.86, k)) for k in linspace(0, 1, 16)]
        seam(v, pts, 0.36, 0.014, off=q0)
    # ---- cap over the toes: an edge and two rows
    for d, f in ((0.0, 0.0), (0.42, 0.0)):
        pts = []
        for q in linspace(12.15, 17.75, 40):
            t = lerp(0.24, 0.56, math.sin(math.pi * (q - 12.15) / 5.6) ** 0.7)
            a, n = on(q, min(0.9, t + d * 0.12))
            pts.append((a, n))
        seam(v, pts, 0.36, 0.014, off=d * 11)
    assert bvh
    # what lies in it: grit that has collected in the front
    for i in range(14):
        a = r.uniform(-2.2, 2.2)
        y = r.uniform(3.0, 8.6)
        v.chunk(r.uniform(0.06, 0.16), (a, y, sole_top(y)), M("black"), rest=0.6)
    p.mark("mouth", (0.5, 9.9, 0.2), (0, 1, 0))


# ---------------------------------------------------------------- sock

# middle line (x, y), half width, height: cuff in front (-y), a corner at the heel, toes to the right
SK = [((-3.2, -9.6), 2.35, 1.15), ((-3.3, -7.6), 2.30, 1.05), ((-3.5, -5.2), 2.25, 0.75), ((-3.5, -2.6), 2.35, 0.95), ((-3.0, 0.0), 2.55, 0.70), ((-1.9, 2.3), 2.75, 1.00), ((0.2, 3.9), 2.70, 0.80),
      ((2.8, 4.5), 2.50, 1.05), ((5.3, 4.4), 2.45, 0.70), ((7.8, 4.0), 2.45, 0.95), ((9.8, 3.7), 2.20, 0.75), ((11.0, 3.6), 1.55, 0.55)]


def open_curve(vals):
    n = len(vals)
    one = isinstance(vals[0], (int, float))
    V = [(q,) for q in vals] if one else vals
    G = lambda i: V[i] if 0 <= i < n else tuple(2 * a - b for a, b in zip(V[0], V[1])) if i < 0 else tuple(2 * a - b for a, b in zip(V[-1], V[-2]))          # noqa: E731

    def f(q):
        i = max(0, min(n - 2, math.floor(q)))
        t = q - i
        r = tuple(0.5 * ((2 * y) + (z - x) * t + (2 * x - 5 * y + 4 * z - w) * t * t + (3 * y - x - 3 * z + w) * t ** 3) for x, y, z, w in zip(G(i - 1), G(i), G(i + 1), G(i + 2)))
        return r[0] if one else r
    return f


kC, kW, kH = open_curve([s[0] for s in SK]), open_curve([s[1] for s in SK]), open_curve([s[2] for s in SK])
KN = len(SK) - 1


def sock_at(q, w, rib=1.0, fold=1.0):
    """q along, w = -1 to 1 across."""
    x, y = kC(q)
    a, b = kC(max(0, q - 0.02)), kC(min(KN, q + 0.02))
    d = Vector((b[0] - a[0], b[1] - a[1])).normalized()
    n = Vector((d.y, -d.x))
    h = kW(q)
    k = abs(w)
    e = max(0.0, 1 - k ** 3.2) ** 0.62
    z = kH(q) * e
    px, py = x + n.x * w * h, y + n.y * w * h
    # soft folds across, deeper where it bends
    f = kit.fbm((px * 0.34, py * 0.34, 1.5), 1.0, 3, 9)
    z += fold * 0.42 * f * e
    z += fold * 0.16 * math.sin(q * 5.2 + 1.8 * f + w) * e * smooth(0.6, 1.6, q)
    if q < 1.45 and rib:
        z += rib * 0.055 * math.cos(w * h * math.tau / 0.42) * e * smooth(1.45, 1.2, q)
    return Vector((px, py, max(0.03, z) if k < 0.999 else 0.0))


def sock(p):
    v, c = p.v, p.c
    qs = linspace(0, KN, 78)
    ws = [-1.0, -0.97, -0.92, -0.84] + linspace(-0.74, 0.74, 23) + [0.84, 0.92, 0.97, 1.0]
    red = lambda q, w: (3.75 < q + 0.25 * math.cos(w * 1.6) * 0 < 5.55 and w < 0.62 - 0.55 * abs(q - 4.65)) or q > 9.35          # noqa: E731
    gone = [(8.35, 0.30, 0.42, 0.30), (9.9, -0.35, 0.30, 0.22)]          # holes: along, across, half lengths

    def torn(q, w):
        return any(((q - a) / ra) ** 2 + ((w - b) / rb) ** 2 < 1 + 0.35 * kit.fbm((q * 5, w * 9, 2), 1.0, 2, 3) for a, b, ra, rb in gone)
    # the edge of a hole is round: grid points that lie on it move there
    moved, kinds = {}, {}
    for i in range(len(qs) - 1):
        for j in range(len(ws) - 1):
            t = torn((qs[i] + qs[i + 1]) / 2, (ws[j] + ws[j + 1]) / 2)
            for k in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                kinds.setdefault(k, set()).add(t)
    for (i, j), t in kinds.items():
        if len(t) == 2:
            a, b, ra, rb = min(gone, key=lambda g: ((qs[i] - g[0]) / g[2]) ** 2 + ((ws[j] - g[1]) / g[3]) ** 2)
            x, y = (qs[i] - a) / ra, (ws[j] - b) / rb
            k = (1 + 0.10 * kit.fbm((x * 2, y * 2, a), 1.0, 2, 3)) / math.hypot(x, y)
            moved[(qs[i], ws[j])] = (a + x * k * ra, b + y * k * rb)
    v.grid(lambda q, w: sock_at(*moved.get((q, w), (q, w))), qs, ws, M("knit"), smooth=True, flip=True, mats=lambda q, w: M("knit_red") if red(q, w) else M("knit"), skip=torn,
           wear=lambda q, w: 0.25 if red(q, w) else 0.0)
    # lower layer, seen through the holes
    for a, b, ra, rb in gone:
        us, vs = linspace(a - ra * 1.5, a + ra * 1.5, 7), linspace(b - rb * 1.5, b + rb * 1.5, 6)
        v.grid(lambda q, w: sock_at(q, w) - UP * 0.34, us, vs, M("knit"), smooth=True, flip=True, dirt=0.35)
        # threads round the edge
        for i in range(16):
            t = kit.TAU * i / 16 + v.rng.uniform(-0.1, 0.1)
            e = sock_at(a + ra * 1.05 * math.cos(t), b + rb * 1.05 * math.sin(t))
            m = sock_at(a + ra * 0.62 * math.cos(t + 0.2), b + rb * 0.62 * math.sin(t + 0.2)) - UP * v.rng.uniform(0.0, 0.25)
            v.tube([e, (e + m) / 2 + UP * 0.04, m], 0.035, 4, M("knit"))
    # the cuff stands open a little: its edge comes round, dark behind
    x, y = kC(0)
    lip = []
    for w in linspace(-1, 1, 41):
        a = sock_at(0, w)
        lip.append((a, w))
    lo = []
    for a, w in lip:
        e = max(0.0, 1 - abs(w) ** 3.2) ** 0.62
        lo.append(Vector((a.x, a.y - 0.10 * e, 0.10 * e)))
    fr = [a for a, _ in lip]
    with v.part():
        for i in range(len(fr) - 1):
            a, b = fr[i], fr[i + 1]
            ia, ib = a - UP * min(0.26, a.z * 0.4) + Vector((0, 0.5, 0)), b - UP * min(0.26, b.z * 0.4) + Vector((0, 0.5, 0))
            r0, r1 = a + Vector((0, -0.10, -0.06 * (a.z > 0.1))), b + Vector((0, -0.10, -0.06 * (b.z > 0.1)))
            v.face([a, r0, r1, b], M("knit"), smooth=True, out=(0, -1, 1), wear=0.3)
            v.face([r0, ia, ib, r1], M("knit"), smooth=True, out=(0, -1, -1), dirt=0.6)
            # lower lip and the dark between
            v.face([lo[i], lo[i + 1], lo[i + 1] + Vector((0, 1.4, 0.05)), lo[i] + Vector((0, 1.4, 0.05))], M("knit"), smooth=True, out=UP, dirt=0.5)
            v.face([ia, ib, ib + Vector((0, 1.0, -0.3 * ib.z)), ia + Vector((0, 1.0, -0.3 * ia.z))], M("knit"), smooth=True, out=(0, 0, -1), dirt=0.25)
            v.face([ia + Vector((0, 1.0, -0.3 * ia.z)), ib + Vector((0, 1.0, -0.3 * ib.z)), lo[i + 1] + Vector((0, 1.4, 0.05)), lo[i] + Vector((0, 1.4, 0.05))], M("black"), out=(0, -1, 0), dirt=0.2)
    # collision: a soft hill, wider than the sock so that its edge is no step
    def hill(q, w):
        k = abs(w)
        a = sock_at(max(0.0, min(KN, q)), max(-0.86, min(0.86, w * 0.90)), 0.0, 0.8)
        o = sock_at(max(0.0, min(KN, q)), 1.0 if w > 0 else -1.0)
        m = Vector((*kC(max(0.0, min(KN, q))), 0))
        out = (o - m).normalized()
        d = kC(0.02), kC(0)
        if k > 0.80:
            t = (k - 0.80) / 0.20
            base = sock_at(max(0.0, min(KN, q)), 0.72 * (1 if w > 0 else -1), 0.0, 0.8)
            foot = Vector((o.x, o.y, 0)) + out * 0.75
            s = smoother(t)
            a = Vector((lerp(base.x, foot.x, t), lerp(base.y, foot.y, t), lerp(base.z, 0.0, s)))
        else:
            a = sock_at(max(0.0, min(KN, q)), w / 0.80 * 0.72, 0.0, 0.8)
        if q < 0:
            v2 = Vector((d[1][0] - d[0][0], d[1][1] - d[0][1], 0)).normalized()
            a = a + v2 * (-q) * 1.5
            a.z *= 1 - smoother(min(1.0, -q))
        if q > KN:
            e = q - KN
            v2 = Vector((kC(KN)[0] - kC(KN - 0.02)[0], kC(KN)[1] - kC(KN - 0.02)[1], 0)).normalized()
            a = a + v2 * e * 2.0
            a.z *= 1 - smoother(min(1.0, e))
        return a
    qq = [-1.0, -0.66, -0.33] + linspace(0, KN, 34) + [KN + 0.33, KN + 0.66, KN + 1.0]
    ww = [-1.0, -0.93, -0.86, -0.80, -0.55, -0.28, 0.0, 0.28, 0.55, 0.80, 0.86, 0.93, 1.0]
    fk.lump(c, hill, qq, ww, z0=-0.1)


def BUILD(sid):
    p = fk.Piece(sid, seed=610 + IDS.index(sid), **(dict(rays=40, reach=6.0) if sid == "shoe" else {}))
    (shoe if sid == "shoe" else sock)(p)
    return p
