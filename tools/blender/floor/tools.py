"""What slid off the workbench: a brush that was never cleaned, a craft knife, a screwdriver used as a chisel, pliers, a pencil."""
import math

import atlas
import bits
import fk
import kit
import lines
from atlas import LITTER
from fk import M, UP, Vector, lerp, linspace, rad
from kit import smooth, smoother
from power import litter, through

IDS = ["brush_paint", "knife_hobby", "screwdriver", "pliers", "pencil"]
SHOTS = {}
TAU = math.tau


def ridge(c, P, w, h, soft=0.9, caps=True):
    """Collision of a long thing on the floor that wheels must get over. P = its middle line, w = half its width, h = its height there."""
    P = [Vector((p[0], p[1], 0)) for p in P]
    m = len(P)
    fw, fh = (w if callable(w) else lambda i: w), (h if callable(h) else lambda i: h)
    fr = [fk.Fr(q, (P[min(m - 1, i + 1)] - P[max(0, i - 1)]).normalized(), UP, 0) for i, q in enumerate(P)]

    def sec(i, f):
        a, b, s = fw(i), fh(i), soft
        r = [(a + s, 0.0), (a + s * 0.62, 0.07 * b), (a + s * 0.22, 0.42 * b), (a * 0.80, 0.86 * b), (a * 0.40, b)]
        return [(-a - s, -0.08), (a + s, -0.08)] + r + [(-x, z) for x, z in reversed(r)]
    fk.loft(c, fr, sec, caps=(caps, caps))


def oval(a, b, n=12, k=2.4):
    """Half axes a, b; k = 2 is an ellipse, more is squarer. Counter-clockwise."""
    out = []
    for i in range(n):
        t = TAU * i / n
        x, y = math.cos(t), math.sin(t)
        out.append((a * math.copysign(abs(x) ** (2 / k), x), b * math.copysign(abs(y) ** (2 / k), y)))
    return out


# ---------------------------------------------------------------- brush

def brush_paint(p):
    """Four inches of regret. The bristles have set like a ramp, and so has what ran out of them."""
    v, c = p.v, p.c
    PT, FD, ST = M("magnolia"), M("food"), M("steel")
    H = 1.06
    Y0, YF, YH, YE = -7.4, -3.7, -1.5, 7.6          # tip, ferrule, handle, end
    r = v.rng
    # bristles: strands that stick together in clumps
    ln = lines.s_curve(H - 0.05, 8.0, 5.0, 0.4, 0.1, total=6.4)
    foot = YF - ln.end[1]          # the line begins in the paint in front of the tip
    B = atlas.FOOD["bristle"]
    n = 56
    cl = [0.5 + 0.5 * kit.fbm((i * 0.33, 1.0, 0.0), 1.0, 2, 5) for i in range(n + 1)]
    tip = [Y0 + 0.75 * cl[i] + 0.25 * r.random() for i in range(n + 1)]

    def top(u, t):
        i = min(n, max(0, round((u + 1) / 2 * n)))
        y = lerp(tip[i], YF + 0.05, t)
        w = lerp(2.42, 2.05, smooth(0.0, 0.8, t))
        z = ln.at_y(y - foot)[1] + 0.05
        ribs = 0.055 * (0.5 - (i % 4) / 4.0) + 0.10 * (cl[i] - 0.5)
        z = z * (1 - 0.10 * abs(u) ** 6) + ribs * smooth(1.0, 0.75, t)
        return Vector((u * w, y, max(0.02, z if t > 0 else 0.02)))
    us, vs = linspace(-1, 1, n + 1), [0.0, 0.10, 0.22, 0.36, 0.52, 0.68, 0.84, 1.0]
    wet = [0.40 + 0.30 * cl[(i * 7) % n] + 0.10 * r.random() for i in range(n + 1)]
    m_ = lambda u, t: PT if t < wet[round((u + 1) / 2 * n - 0.5)] else FD          # noqa: E731
    uv = lambda u, t: atlas.uv(lerp(B[0] + 4, B[2] - 4, (u + 1) / 2), lerp(B[1] + 180, B[3] - 6, t))          # noqa: E731
    with v.part(b=0.5):
        v.grid(top, us, vs, FD, uv=uv, smooth=True, mats=m_)
        # sides and underside of the bundle
        for sg in (-1, 1):
            v.grid(lambda q, t: Vector((top(sg, t).x + sg * 0.10 * math.sin(q * math.pi), top(sg, t).y, top(sg, t).z * q)), [0.0, 0.5, 1.0], vs, FD, uv=lambda q, t: atlas.uv(B[0] + 10 + 60 * q, lerp(B[1] + 180, B[3] - 6, t)),
                   smooth=True, flip=sg > 0, mats=lambda q, t: PT if t < 0.5 else FD)
        for i in range(n):
            a, b = top(us[i], 0), top(us[i + 1], 0)
            v.face([Vector((a.x, a.y, 0)), Vector((b.x, b.y, 0)), b, a], PT, out=(0, -1, 0))
    # hairs that have gone their own way
    for i in range(10):
        u, t = r.uniform(-0.95, 0.95), r.uniform(0.25, 0.95)
        a = top(round((u + 1) / 2 * n) / n * 2 - 1, t)
        d = Vector((r.uniform(-0.4, 0.4), -1, 0)).normalized()
        L = r.uniform(0.8, 1.9)
        b, s = UP * r.uniform(0.05, 0.45), Vector((r.uniform(-0.5, 0.5), 0, 0))          # one soft bow, no kinks
        q = [a + d * (L * k - 0.1) + b * math.sin(k * r_ * 2.2) + s * k * k for r_ in (r.uniform(0.7, 1.4),) for k in linspace(0, 1, 9)]
        i0 = len(v.F)
        v.tube(q, 0.016, 3, FD, caps=False)
        for f in range(i0, len(v.F)):
            v.FU[f] = tuple(atlas.uv(B[0] + 60 + 20 * bits.fold(a_), B[1] + 330 + 60 * bits.fold(b_)) for a_, b_ in v.FU[f])
    # paint it was put down in
    c0 = Vector((0.1, -7.2))
    w0 = bits.wavy(12, 2, 3, 4, 6, 7)

    def spill(t, s):
        k = s * (1 + 0.36 * w0(t))
        x, y = c0.x + 3.7 * k * math.cos(t), c0.y + 2.7 * k * math.sin(t)
        z = 0.10 * math.sqrt(max(0.0, 1 - s ** 6)) * (0.8 + 0.3 * kit.fbm((x, y, 2), 0.5, 2, 3))
        if y < YF:
            z = max(z, (ln.at_y(max(0.0, y - foot))[1] if y > foot else 0.0) * smooth(2.9, 1.9, abs(x)) * smooth(Y0 + 1.3, Y0 + 0.3, y) * (1 if s < 1 else 0))
        return Vector((x, y, z if s < 1 else 0.0))
    ts, ss = linspace(0, TAU, 85), [0.0, 0.2, 0.4, 0.58, 0.75, 0.9, 0.97, 1.0]
    with v.part(b=0.5):
        for a, b in zip(ts, ts[1:]):
            for s0, s1 in zip(ss, ss[1:]):
                q = [spill(a, s0), spill(a, s1), spill(b, s1), spill(b, s0)]
                v.face([q[0], q[1], q[2]], PT, out=UP, smooth=True)
                if s0:
                    v.face([q[0], q[2], q[3]], PT, out=UP, smooth=True)
    for i in range(8):
        a, s = r.uniform(0, TAU), r.uniform(0.4, 1.0)
        fk.shade(v, [spill(a, s)], r.uniform(0.2, 0.4), r.uniform(0.5, 1.2))
    # ferrule: tin, two creases, three nails
    K = [(YF - 0.14, 2.07, 0.0), (YF - 0.10, 2.13, 0.05), (YF + 0.35, 2.13, 0.05), (YF + 0.47, 2.13, -0.01), (YF + 0.59, 2.13, 0.05), (YF + 1.25, 2.10, 0.05), (YF + 1.37, 2.09, -0.01), (YF + 1.49, 2.08, 0.05), (YH, 1.98, 0.04), (YH + 0.10, 1.95, 0.0)]
    hh = H / 2
    fr = [fk.Fr((0, y, hh + 0.02), (0, 1, 0), UP, y) for y, _, _ in K]
    fk.loft(v, fr, lambda i, f: oval(K[i][1], hh + K[i][2] * 0.6 - 0.02, 24, 5.0), ST, wear=0.35)
    for g in (v,):
        for x in (-1.35, 0.0, 1.35):
            fk.screw(g, (x, YF + 0.92, H + 0.045), 0.10, 0.05, ST, 0, False, (0, 0, 1), ST, 8)
    # handle
    ky = [YH - 0.2, YH + 0.25, YH + 0.9, YH + 1.7, YH + 2.7, YH + 3.8, YH + 5.0, YH + 6.2, YH + 7.3, YH + 8.2, YH + 8.75, YE - 0.05, YE]
    kw = [1.86, 1.84, 1.55, 1.12, 0.84, 0.76, 0.84, 1.00, 1.08, 0.98, 0.76, 0.42, 0.10]
    kt = [0.47, 0.47, 0.44, 0.38, 0.35, 0.36, 0.40, 0.44, 0.45, 0.40, 0.32, 0.20, 0.06]
    fr = [fk.Fr((0.06 * math.sin(y * 0.4), y, lerp(hh + 0.02, 0.46, smooth(YH, YE - 1.5, y))), (0, 1, 0), UP, y) for y in ky]
    i0 = len(v.F)
    fk.loft(v, fr, lambda i, f: oval(kw[i], kt[i], 16, 2.5), M("wood"), wear=lambda j: 0.25)
    for f in range(i0, len(v.F)):
        q = [Vector(v.P[k]) for k in v.F[f]]
        v.FU[f] = tuple(fk.wood("side", a.y + 3.0, 1.35 + a.x * 0.55 + (0.25 if a.z < 0.45 else 0.0)) for a in q)
    for zz, d in ((0.46 + 0.30, 1), (0.46 - 0.30, -1)):
        fk.hole(v, (0.02, YE - 1.05, zz + 0.075 * d), (0, 0, d), 0.27)
    # thumb prints of paint on it
    tree = fk.daylight([v])
    for i, (x, y, a, b) in enumerate(((0.45, 1.6, 0.30, 0.55), (-0.5, 2.3, 0.26, 0.40), (0.1, 0.3, 0.55, 0.42), (-0.9, -0.6, 0.5, 0.7), (0.3, 4.4, 0.16, 0.22))):
        O = bits.blot(x, y, a, b, 40 + i, 0.25, 14)
        q = []
        for e in O:
            t = tree.ray_cast(Vector((*e, 3)), Vector((0, 0, -1)), 5)
            q.append((t[0] + UP * 0.012) if t[0] is not None else None)
        t = tree.ray_cast(Vector((x, y, 3)), Vector((0, 0, -1)), 5)
        if t[0] is None or None in q or max(k.z for k in q) - min(k.z for k in q) > 0.5:
            continue
        m = t[0] + UP * 0.03
        for e, f in zip(q, q[1:] + q[:1]):
            v.face([m, e, f], PT, out=UP, smooth=True, dirt=0.75)
    # collision: up the paint and the bristles, over the ferrule, along the handle
    ys = [foot + 0.02] + [foot + ln.at(s)[0] for s in kit.cuts(0, ln.S, 0.7)[1:]] + [YH - 0.4]

    def hill(u, y):
        z = ln.at_y(y - foot)[1] + 0.05 * smooth(foot, foot + 1, y) if y < YF else H + 0.04
        w = 2.1
        k = abs(u)
        x = w * k / 0.7 if k < 0.7 else w + (k - 0.7) / 0.3 * lerp(1.2, 0.35, smooth(foot + 2, YF, y))
        return Vector((math.copysign(x, u), y, z if k <= 0.7 else z * smoother((1 - k) / 0.3)))
    fk.lump(c, hill, [-1, -0.9, -0.8, -0.7, -0.35, 0, 0.35, 0.7, 0.8, 0.9, 1], ys, z0=-0.06)
    ridge(c, [(0, y) for y in [YH - 0.6] + ky[1:]], lambda i: ([1.86] + kw[1:])[i] * 0.95, lambda i: min(H, ([0.99] + [2 * t for t in kt[1:]])[i] + 0.04 + lerp(0.08, 0.0, i / 12)), 0.7)
    fk.shade(v, [(0, YH, H)], 0.3, 1.6)


# ---------------------------------------------------------------- craft knife

def knife_hobby(p):
    """The blade that takes the flash off, and whatever is in the way."""
    v, c = p.v, p.c
    ST, BK = M("steel"), M("black")
    R = 0.36
    with v.at(0, 0, R):
        with v.at(rz=90, rx=90), v.at(0, 0, -4.8):          # the knife along X, its tail at -X ... built along local Z
            pass
        m = kit.frame((1, 0, 0))
        with v.at(m=m):
            v.lathe([(0.0, -4.86), (0.20, -4.84), (0.30, -4.72), (R, -4.5), (R, -1.2)], 14, ST, wear=[0.6, 0.6, 0.4, 0.1])
            v.lathe([(R, -1.2), (R + 0.03, -1.15), (R + 0.03, -1.02), (R - 0.03, -0.98)], 14, ST, wear=0.5)
            # a milled grip, wound with tape where it hurt
            fk.ribbed(v, R + 0.03, -0.98, 0.75, 20, 0.05, BK, cap=False)
            v.lathe([(R - 0.03, 0.75), (R + 0.02, 0.80), (R + 0.02, 1.25), (R - 0.04, 1.32), (0.22, 1.75), (0.20, 1.95)], 14, ST, wear=[0.4, 0.2, 0.5, 0.3, 0.5])
            for z0, z1, k in ((-3.3, -2.5, 0.025), (-2.62, -1.85, 0.045)):
                v.lathe([(R, z0), (R + k, z0 + 0.02), (R + k, z1 - 0.02), (R, z1)], 14, M("tape"), wear=[0.6, 0.0, 0.6])
        # jaws of the chuck
        for sg in (-1, 1):
            v.box(0.85, 0.30, 0.13, (2.15, 0, sg * 0.10), ST, c=0.04, wear=0.8)
        # blade: long, with an angled point, ground from both sides; it leans to the floor
        with v.at(1.85, 0, 0, ry=7.2):
            O = [(0.0, -0.17), (0.45, -0.17), (0.62, -0.29), (2.0, -0.29), (2.95, 0.27), (0.62, 0.27), (0.45, 0.17), (0.0, 0.17)]
            t = 0.025
            g0 = [(0.62, -0.20), (1.96, -0.20), (2.55, 0.15)]          # where the grinding begins
            for sg in (-1, 1):
                f = [(0.0, -0.17), (0.45, -0.17), (0.62, -0.20), (1.96, -0.20), (2.70, 0.24), (2.66, 0.27), (0.62, 0.27), (0.45, 0.17), (0.0, 0.17)]
                v.face([(x, y, sg * t) for x, y in f], ST, out=(0, 0, sg), wear=0.2, dirt=0.75)
                for a, b, d, e in (((0.62, -0.20), (1.96, -0.20), (2.0, -0.29), (0.62, -0.29)), ((1.96, -0.20), (2.70, 0.24), (2.95, 0.27), (2.0, -0.29))):
                    v.face([(*a, sg * t), (*b, sg * t), (*d, 0.002 * sg), (*e, 0.002 * sg)], ST, out=(0, 0, sg), wear=1.0)
                v.face([(2.70, 0.24, sg * t), (2.66, 0.27, sg * t), (2.95, 0.27, 0.002 * sg)], ST, out=(0, 0, sg), wear=1.0)
            for a, b in (((2.66, 0.27), (0.62, 0.27)), ((0.62, 0.27), (0.45, 0.17)), ((0.45, 0.17), (0.0, 0.17)), ((0.0, -0.17), (0.45, -0.17)), ((0.45, -0.17), (0.62, -0.20)), ((0.62, -0.20), (0.62, -0.29))):
                v.face([(*a, -t), (*b, -t), (*b, t), (*a, t)], ST, out=((b[1] - a[1]), -(b[0] - a[0]), 0) if a[1] < 0 else (0, 1, 0), wear=0.6)
            assert g0 and O
    # what it was last used on
    r = v.rng
    for i in range(5):
        with v.at(3.9 + r.uniform(-0.8, 1.4), r.uniform(-1.2, 0.9), 0.012, rz=r.uniform(0, 180)):
            v.box(r.uniform(0.3, 0.9), 0.05, 0.02, (0, 0, 0), M("tape"), faces="xXyYZ")
    fk.shade(v, [(4.3, 0.1, 0.05)], 0.5, 0.45)
    ridge(c, [(x, 0) for x in (-4.86, -4.5, 0.0, 1.4, 2.0)], lambda i: 0.34, lambda i: (0.62, 0.74, 0.76, 0.74, 0.55)[i], 0.75)
    ridge(c, [(1.6, 0.0), (3.0, 0.0), (4.75, 0.0)], lambda i: 0.22, lambda i: (0.42, 0.26, 0.06)[i], 0.5)
    p.mark("blade", (4.75, 0.25, 0.05), (1, 0, 0))


# ---------------------------------------------------------------- screwdriver

def screwdriver(p):
    v, c = p.v, p.c
    YL, ST = M("yellow"), M("steel")
    R = 0.98
    tilt = math.degrees(math.asin((R - 0.20) / 9.4))
    n = 48

    def ring(x, r, deep):
        out = []
        for i in range(n):
            a = TAU * i / n
            k = deep * max(0.0, math.cos(a * 6)) ** 2.2
            out.append((r - k, a))
        return x, out
    prof = [(-6.35, 0.10, 0), (-6.33, 0.42, 0), (-6.18, 0.70, 0), (-5.85, 0.88, 0.0), (-5.5, 0.95, 0.03), (-5.1, R, 0.16), (-4.0, R, 0.20), (-2.6, R - 0.03, 0.20), (-1.9, R - 0.10, 0.14), (-1.45, 0.80, 0.03), (-1.1, 0.66, 0.0), (-0.8, 0.62, 0.0), (-0.55, 0.72, 0), (-0.35, 0.74, 0),
            (-0.22, 0.60, 0), (-0.20, 0.22, 0)]
    r = v.rng
    with v.at(0, 0, R + 0.0), v.at(0, 0, 0, ry=tilt), v.at(4.4, 0, 0):
        rows = []
        for x, q, d in prof:
            _, a = ring(x, q, d)
            # hammered: its end is chewed
            j = [Vector((x + (r.uniform(-0.06, 0.05) if q < 0.9 and x < -5.8 else 0.0), k * math.cos(t), k * math.sin(t))) for k, t in a]
            rows.append(j)
        with v.part():
            s = 0.0
            for (A, B, a_, b_) in zip(rows, rows[1:], prof, prof[1:]):
                L = math.hypot(b_[0] - a_[0], b_[1] - a_[1])
                for i in range(n):
                    k = (i + 1) % n
                    v.face([A[i], A[k], B[k], B[i]], YL, [(i / n * 6.2, s), ((i + 1) / n * 6.2, s), ((i + 1) / n * 6.2, s + L), (i / n * 6.2, s + L)], smooth=True, out=(0, (A[i] + A[k]).y, (A[i] + A[k]).z) if a_[1] > 0.3 and abs(b_[1] - a_[1]) < abs(b_[0] - a_[0]) * 2 else (-1 if a_[0] < -5 else 1, 0, 0),
                           wear=0.5 if a_[0] < -5.6 else 0.1, dirt=0.6 if a_[0] < -5.9 else 0.85)
                s += L
            v.face(rows[0], YL, out=(-1, 0, 0))
        # a ring of black, the shaft, the flat end
        with v.at(m=kit.frame((1, 0, 0))):
            v.lathe([(0.60, -1.12), (0.68, -1.10), (0.68, -0.80), (0.62, -0.78)], 24, M("black"), wear=0.3)
            v.lathe([(0.20, -0.25), (0.20, 5.7)], 12, ST, wear=0.2)
        a, b = 0.20, 0.05
        P = [[Vector((5.7, 0.20 * math.cos(TAU * i / 12), 0.20 * math.sin(TAU * i / 12))) for i in range(12)]]
        for x, w, t in ((6.0, 0.27, 0.15), (6.5, 0.36, 0.075), (6.92, 0.36, 0.05), (6.97, 0.33, 0.035)):
            P.append([Vector((x, w * math.copysign(min(1, abs(math.cos(TAU * i / 12)) * 1.3), math.cos(TAU * i / 12)), t * math.copysign(min(1, abs(math.sin(TAU * i / 12)) * 1.6), math.sin(TAU * i / 12)))) for i in range(12)])
        with v.part():
            for A, B in zip(P, P[1:]):
                for i in range(12):
                    k = (i + 1) % 12
                    v.face([A[i], A[k], B[k], B[i]], ST, smooth=True, out=(0, (A[i] + A[k]).y, (A[i] + A[k]).z), wear=0.6)
            v.face(P[-1], ST, out=(1, 0, 0), wear=1.0)
        assert a and b
        with c.at(m=kit.frame((1, 0, 0))):
            c.lathe([(0.0, -6.33), (0.55, -6.28), (0.92, -5.7), (R - 0.02, -5.0), (R - 0.05, -2.2), (0.66, -1.1), (0.66, -0.3), (0.0, -0.2)], 12)
    x0 = 4.4 * math.cos(rad(tilt))
    zs = lambda x: R - (x) * math.tan(rad(tilt)) + 0.20          # noqa: E731
    X = [x0 - 1.4, x0 + 0.6, x0 + 2.6, x0 + 4.6, x0 + 6.0, x0 + 6.9]
    ridge(c, [(x, 0) for x in X], lambda i: 0.22 if i < 5 else 0.34, lambda i: max(0.24, zs(X[i])), 0.95)
    fk.shade(v, [(-1.9, 0, 1.6), (x0 + 6.6, 0, 0.2)], 0.45, 0.8)
    for g in (v, c):          # the origin belongs in the middle
        g.P = [(a[0] - 4.66, a[1], a[2]) for a in g.P]
        g.stains = [((q[0] - 4.66, q[1], q[2]), k, a) for q, k, a in g.stains]


# ---------------------------------------------------------------- pliers

def pliers(p):
    """Open, on their side, with grips somebody has dipped himself."""
    v, c = p.v, p.c
    ST, RD = M("steel"), M("red")
    T = 0.72
    J = Vector((0, 2.35, 0))          # the joint
    # one half: middle line from the tip of its jaw over the joint into the grip on the other side; half width, half thickness
    A = [((0.33, 5.45), 0.27, 0.27), ((0.42, 4.9), 0.38, 0.31), ((0.52, 4.0), 0.50, 0.34), ((0.50, 3.25), 0.56, 0.36), ((0.12, 2.5), 0.62, 0.36), ((-0.55, 1.65), 0.48, 0.34), ((-1.02, 0.9), 0.36, 0.31),
         ((-1.34, 0.1), 0.31, 0.29), ((-1.62, -1.0), 0.30, 0.28), ((-1.78, -2.4), 0.30, 0.28), ((-1.70, -3.8), 0.29, 0.28), ((-1.42, -5.0), 0.27, 0.27), ((-1.22, -5.5), 0.22, 0.22)]
    for sg, dz in ((1, 0.0), (-1, 0.012)):
        q = kit.Matrix.Translation(J) @ kit.mat_rot(0, 0, -11 * sg) @ kit.Matrix.Translation(-J)

        def line(a, b, k, mat, g=v, grow=0.0, cap=True):
            P = through([Vector((sg * x, y, 0)) for (x, y), _, _ in A[a:b]], 0.9 if g is v else 1.8)
            # sizes along it
            S = []
            for (_, w0, t0), (_, w1, t1), e0, e1 in zip(A[a:b], A[a + 1:b], A[a:b], A[a + 1:b]):
                m = max(2, round((Vector(e1[0]) - Vector(e0[0])).length / (0.9 if g is v else 1.8)))
                S += [(lerp(w0, w1, i / m), lerp(t0, t1, i / m)) for i in range(m)]
            S.append(A[b - 1][1:])
            P = [q @ a_ for a_ in P]
            M_ = len(P)
            fr = [fk.Fr(Vector((e.x, e.y, T / 2 + dz + 0.02)), (P[min(M_ - 1, i + 1)] - P[max(0, i - 1)]).normalized(), UP, 0) for i, e in enumerate(P)]
            acc = 0.0
            for i, f in enumerate(fr):
                acc += (f.p - fr[i - 1].p).length if i else 0
                f.s = acc
            if g is v:
                fk.loft(v, fr, lambda i, f: oval(S[i][0] + grow, S[i][1] + grow, 14, k), mat, wear=0.35, dirt=0.95)
            return P, S
        line(0, 9, 4.0, ST)
        P, S = line(8, 13, 2.6, RD, grow=0.10)
        # a collar where the grip ends, and a run of the red stuff that dried there
        e, d = P[0], (P[0] - P[1]).normalized()
        with v.at(m=kit.Matrix.Translation((e.x, e.y, T / 2 + dz + 0.02)) @ kit.frame(d)):
            v.ball(0.40, (0, 0, 0.0), 12, 6, RD, sz=0.5)
        P, S = line(0, 13, 3.0, ST, g=c)
        ridge(c, P, lambda i: S[i][0] + 0.02, lambda i: T / 2 + S[i][1] + 0.08, 0.85)
        # teeth of the jaw
        for i in range(9):
            y = 3.15 + i * 0.24
            a = q @ Vector((sg * (0.02 + 0.05 * smooth(5.2, 4.2, y) * 0), y, T / 2 + dz + 0.02))
            with v.at(a.x, a.y, a.z, rz=-11 * sg):
                v.box(0.10, 0.10, 0.50, (sg * 0.05, 0, 0), ST, faces="xXyYzZ", wear=0.9)
    with v.at(J.x, J.y, 0):
        fk.disc(v, 0.86, 0.02, T + 0.09, n=24, bev=0.07, mat=ST, seg=1)
        v.lathe([(0.46, T + 0.08), (0.44, T + 0.15), (0.30, T + 0.17), (0.0, T + 0.17)], 18, ST, wear=[0.8, 0.8, 0.2])
        v.box(0.62, 0.09, 0.04, (0, 0, T + 0.17), M("black"), faces="xXyYZ")
    ridge(c, [(0, 1.3), (0, 2.0), (0, 2.7), (0, 3.4)], lambda i: (0.5, 0.86, 0.86, 0.5)[i], lambda i: T + 0.10, 0.8)
    fk.shade(v, [(J.x, J.y, T)], 0.35, 1.3)


# ---------------------------------------------------------------- pencil

def pencil(p):
    v, c = p.v, p.c
    R, L = 0.262, 11.2
    z = R * math.cos(rad(30))
    PB, LB = LITTER["pencil"], LITTER["lead"]

    def hexa(r, turn=0.0):
        return [Vector((0, r * math.cos(rad(60 * i + turn)), r * math.sin(rad(60 * i + turn)))) for i in range(6)]
    xs = [0.0, 0.05, 0.4, 0.9, 1.4, 3.5, 6.5, L - 1.0, L]
    r = v.rng
    O = Vector((-L / 2 - 0.6, 0, z))
    with v.part():
        rows = []
        for i, x in enumerate(xs):
            k = 0.93 if i == 0 else 1.0
            chew = 0.035 if 0 < i < 5 else 0.0
            rows.append([O + Vector((x, 0, 0)) + q * (k - r.uniform(0, chew) * 3) for q in hexa(R)])
        for a, b, x0, x1 in zip(rows, rows[1:], xs, xs[1:]):
            for i in range(6):
                j = (i + 1) % 6
                v.face([a[i], b[i], b[j], a[j]], M("litter"), [bits.place(PB, x0 / L, 1 - i / 6), bits.place(PB, x1 / L, 1 - i / 6), bits.place(PB, x1 / L, 1 - (i + 1) / 6), bits.place(PB, x0 / L, 1 - (i + 1) / 6)],
                       out=(a[i] + a[j]) / 2 - O - Vector((((a[i] + a[j]) / 2 - O).x, 0, 0)), wear=0.35)
        v.face(rows[0], M("litter"), [bits.place(LITTER["match"], 0.2 + 0.1 * math.cos(rad(60 * i)), 0.5 + 0.4 * math.sin(rad(60 * i))) for i in range(6)], out=(-1, 0, 0))
        # cone and lead, 12 sides that begin on the six
        n = 12
        ring = []
        for i in range(n):
            a = rad(30 * i)
            k = R if i % 2 == 0 else R * math.cos(rad(30))
            ring.append((k, a))
        C = [(0.0, 1.0), (0.72, 0.52), (1.02, 0.28), (1.38, 0.06)]
        for (x0, k0), (x1, k1) in zip(C, C[1:]):
            for i in range(n):
                j = (i + 1) % n
                q = [O + Vector((L + x, k * ring[e][0] * math.cos(ring[e][1]), k * ring[e][0] * math.sin(ring[e][1]))) for x, k, e in ((x0, k0, i), (x1, k1, i), (x1, k1, j), (x0, k0, j))]
                v.face(q, M("litter"), [bits.place(LB, 0.03 + 0.95 * x0 / 1.38, i / n), bits.place(LB, 0.03 + 0.95 * x1 / 1.38, i / n), bits.place(LB, 0.03 + 0.95 * x1 / 1.38, (i + 1) / n), bits.place(LB, 0.03 + 0.95 * x0 / 1.38, (i + 1) / n)],
                       smooth=True, out=sum(q, Vector()) / 4 - O - Vector((L + x0, 0, 0)))
        v.face([O + Vector((L + 1.38, 0.06 * k * math.cos(a), 0.06 * k * math.sin(a))) for k, a in ring], M("litter"), [bits.place(LB, 0.98, 0.5)] * n, out=(1, 0, 0))
    ridge(c, [(-L / 2 - 0.6, 0), (0, 0), (L / 2 - 0.6, 0), (L / 2 + 0.72, 0)], lambda i: 0.22 if i < 3 else 0.05, lambda i: 0.47 if i < 3 else 0.28, 0.75)


def BUILD(sid):
    p = fk.Piece(sid, seed=680 + IDS.index(sid), reach=2.5)
    {"brush_paint": brush_paint, "knife_hobby": knife_hobby, "screwdriver": screwdriver, "pliers": pliers, "pencil": pencil}[sid](p)
    return p


assert litter
