"""Quarry of Despair & Sons: the long belt (a 28 m ramp up to 9 m, drive up toward +Y) and the crusher house.

quarry_crusher: the chute in front (+Y) is a steep ramp to the first floor at 4.9 m, straight through the building and out of the back
wall; on the ground floor a truck bay (5.2 x 4.3 m) runs through from side to side (along X)."""
import math

import kit
import parts
import ride
from kit import Vector, clamp, cuts, lerp, linspace, rad

IDS = ["quarry_conveyor", "quarry_crusher"]
BELT = None


def belt_line():
    """Flat start, bend of 6 m, straight up to 9 m, 28 m long."""
    global BELT
    if BELT is None:
        lo, hi = 10.0, 30.0
        for _ in range(40):
            a = (lo + hi) / 2
            S = 28.0 / math.cos(rad(a)) * 0.997
            k = rad(a) / 3.4
            ln = ride.curve(lambda s: k * ride.window(s, 6.8, 3.4, 3.4) if s < 6.8 else 0.0, S, 0.05)
            if ln[-1][2] < 9.0:
                lo = a
            else:
                hi = a
        BELT = ride.curve(lambda s: k * ride.window(s, 6.8, 3.4, 3.4) if s < 6.8 else 0.0, S, 0.02)
    return BELT


def pose(s, x=0.0):
    _, y, z, a = ride.pick(belt_line(), s)
    return (x, y - 14.0, z + 0.05, 0, math.degrees(a), 0)


SHOTS = {
    "quarry_conveyor": dict(views=[(-146, 14, 33, (0.4, -1.0, 3.4), 34), (48, 6, 31, (0, 2.0, 4.4), 34)], cars=[pose(13.0, 0.1), (5.0, -9.5, 0, 14)]),
    "quarry_crusher": dict(views=[(36, 9, 35, (-0.2, 0.0, 5.4), 34), (-132, 12, 34, (0, -2.6, 5.6), 34)], cars=[(0.0, 4.6, 1.9, 180, 41, 0), (1.6, -2.6, 0.03, 90), (8.4, 5.6, 0, 150)]),
}


def conveyor():
    s = kit.Structure("quarry_conveyor", seed=251, reach=2.2, rise=0.5)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    line = belt_line()
    n = int(math.ceil(line[-1][0] / 0.55))
    fr = ride.straight_frames(line, 0, line[-1][0] / n + 1e-6, -14.0, 0.0)
    ride.dive(fr, 0.02, 0.06, 3)
    W = [(-1.7, 0.25), (-1.45, 0.155), (-1.15, 0.06), (-0.8, 0.0), (0.0, 0.0), (0.8, 0.0), (1.15, 0.06), (1.45, 0.155), (1.7, 0.25)]
    flat = lambda i: kit.smooth(1, 9, i)                   # the trough begins behind the feeding end
    P = lambda i, j, h=0.0: fr[i].at(W[j][0], W[j][1] * flat(i) + h)
    m, k = len(fr), len(W)
    acc = [f.s for f in fr]
    bite = {(23, 7), (24, 7), (39, 0), (40, 0), (41, 0)}
    arc = [(0.25 * math.sin(rad(q)), 0.25 * math.cos(rad(q)) - 0.25) for q in range(0, 91, 15)]      # the collision rounds off at the head, see ride.deck
    E = lambda j: [P(m - 1, j, h) + fr[-1].t * q for q, h in arc]
    B = lambda i, j: E(j)[-1] if i == m - 1 else P(i, j, -0.1)
    print("RIDE quarry_conveyor", ride.facets(lambda i, j: P(i, j), m, k), "top", round(fr[-1].p.z, 2), "deg", round(math.degrees(line[-1][3]), 1))
    with v.part(b=0.5), c.part():
        for i in range(m - 1):
            for j in range(k - 1):
                q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                for t in ((0, 1, 2), (0, 2, 3)):
                    c.face([P(*q[a]) for a in t], smooth=True)
                    c.face([B(*q[a]) for a in reversed(t)])
                    if (i, j) in bite:
                        continue
                    v.face([P(*q[a]) for a in t], "roof_bitumen", [(W[q[a][1]][0], acc[q[a][0]]) for a in t], smooth=True, wear=0.05)
                    v.face([P(*q[a], -0.03) for a in reversed(t)], "rubber", smooth=True, dirt=0.8)
        for j, sg in ((0, -1), (k - 1, 1)):
            for i in range(m - 1):
                v.face([P(i, j), P(i + 1, j), P(i + 1, j, -0.03), P(i, j, -0.03)], "fabric", out=fr[i].b * sg, wear=0.6)
                c.face([P(i, j)] + (E(j) if i == m - 2 else [P(i + 1, j), P(i + 1, j, -0.1)]) + [P(i, j, -0.1)], out=fr[i].b * sg)
        for j in range(k - 1):
            c.face([P(0, j), P(0, j + 1), P(0, j + 1, -0.1), P(0, j, -0.1)], out=fr[0].t * -1)
            for a, b, a1, b1 in zip(E(j), E(j + 1), E(j)[1:], E(j + 1)[1:]):
                c.face([a, b, b1, a1], out=fr[-1].t + fr[-1].n * 0.5, smooth=True)
    for i in (11, 27, 28, 44):                       # splices
        f = fr[i]
        with v.part(b=0.5):
            for j in range(k - 1):
                a, b = P(i, j, 0.004), P(i, j + 1, 0.004)
                v.face([a - f.t * 0.03, b - f.t * 0.03, b + f.t * 0.03, a + f.t * 0.03], "metal_rust", out=f.n, wear=0.6)
    # head: the belt goes round a drum and hangs torn underneath
    e = fr[-1]
    R = 0.42
    cc = e.p - e.n * (R + 0.015)
    with v.part(b=0.5):
        A = linspace(0, rad(172), 11)
        for a0, a1 in zip(A, A[1:]):
            q = [cc + (e.n * math.cos(a) + e.t * math.sin(a)) * (R + 0.015) + e.b * w for a, w in ((a0, -1.62), (a0, 1.62), (a1, 1.62), (a1, -1.62))]
            v.face(q, "roof_bitumen", [(-1.62, a0 * R), (1.62, a0 * R), (1.62, a1 * R), (-1.62, a1 * R)], smooth=True, out=(q[0] + q[2]) / 2 - cc)
    v.cyl(R, 3.5, tuple(cc - Vector((1.75, 0, 0))), 20, "metal_rust", axis=(1, 0, 0))
    c.cyl(R, 3.5, tuple(cc - Vector((1.75, 0, 0))), 20, axis=(1, 0, 0))
    p0 = cc - e.n * (R + 0.015) - e.t * 0.1              # torn return belt
    tear = [1.55, 1.32, 1.48, 1.05, 1.2, 0.62, 0.95, 1.38, 1.3, 1.62, 1.18, 1.44, 0.9]
    us = linspace(-1.55, 1.55, len(tear))
    fall = lambda q, h: p0 + e.b * us[q] + Vector((0.05 * math.sin(q * 1.7) * h, -0.3 * h + 0.07 * math.sin(q * 0.9 + h * 3), -tear[q] * h))
    for o, m_ in ((1, "roof_bitumen"), (-1, "rubber")):
        with v.part(b=0.5):
            for q in range(len(tear) - 1):
                for h0, h1 in ((0.0, 0.25), (0.25, 0.6), (0.6, 1.0)):
                    v.face([fall(q, h0), fall(q + 1, h0), fall(q + 1, h1), fall(q, h1)], m_, smooth=True, out=Vector((0, o, 0.1)), wear=[0, 0, 0.6 * (h1 == 1), 0.6 * (h1 == 1)])
    # rollers
    for i in range(6, m - 1, 3):
        f = fr[i]
        for w0, w1, h0, h1 in ((-0.78, 0.78, 0, 0), (0.86, 1.62, 0.02, 0.235), (-1.62, -0.86, 0.235, 0.02)):
            v.tube([f.at(w0, h0 * flat(i) - 0.115), f.at(w1, h1 * flat(i) - 0.115)], 0.075, 7, "steel" if i % 2 else "metal_dark_rust")
        v.channel(f.at(-1.95, -0.3), f.at(1.95, -0.3), 0.07, 0.13, 0.012, "metal_rust", up=f.n)
        for w in (-0.82, 0.82, -1.68, 1.68):
            v.bar(f.at(w, -0.28), f.at(w, -0.07 + (0.24 * flat(i) if abs(w) > 1 else 0)), 0.03, 0.07, "metal_dark_rust", caps=False)
    # lattice girders on both sides
    i0 = next(i for i in range(m) if fr[i].p.z > 1.25)
    idx = list(range(i0, m - 1, 4))
    if m - 1 - idx[-1] > 1:
        idx.append(m - 1)
    DEP = 1.25
    for sg in (-1, 1):
        w = sg * 1.95
        hi = [fr[i].at(w, -0.12) for i in idx]
        lo = [fr[i].at(w, -0.12 - DEP * min(1.0, (n_ + 0.5) / 2.0)) for n_, i in enumerate(idx)]
        first = fr[4].at(w, -0.12)
        v.channel(first, hi[0], 0.08, 0.2, 0.014, "metal_yellow_rust", up=(0, 0, 1), flip=sg < 0)
        for a, b in zip(hi, hi[1:]):
            v.channel(a, b, 0.08, 0.2, 0.014, "metal_yellow_rust", up=(0, 0, 1), flip=sg < 0)
        for a, b in zip([first] + lo, lo):
            v.bar(a, b, 0.09, 0.12, "metal_yellow_rust")
        for q, (a, b) in enumerate(zip(hi, lo)):
            v.bar(a, b, 0.06, 0.08, "metal_rust", caps=False)
            if q + 1 < len(hi) and (sg, q) != (1, 5):
                v.bar(*((b, hi[q + 1]) if q % 2 else (a, lo[q + 1])), 0.06, 0.06, "metal_rust", caps=False)
        for q in range(1, len(lo)):
            if sg > 0:
                v.bar(lo[q], fr[idx[q]].at(-1.95, -0.12 - DEP), 0.06, 0.08, "metal_rust", caps=False)
                if q + 1 < len(lo):
                    v.rod(lo[q], fr[idx[q + 1]].at(-1.95, -0.12 - DEP), 0.022, 4, "metal_dark_rust", caps=False)
        pts = [fr[i] for i in (3, 9, 15)] + [fr[m - 1]]
        for a, b in zip(pts, pts[1:]):
            c.bar(a.at(sg * 1.98, -0.12), b.at(sg * 1.98, -0.12), 0.12, 0.24)
        c.bar(fr[idx[1]].at(w, -0.12 - DEP), fr[m - 1].at(w, -0.12 - DEP), 0.12, 0.14)
    # legs
    for y, spread in ((-3.4, 0.35), (4.6, 0.75), (11.6, 1.05)):
        i = min(range(m), key=lambda q: abs(fr[q].p.y - y))
        f = fr[i]
        top = [f.at(sg * 1.95, -0.12 - DEP * (0.9 if y > -3 else 0.35)) for sg in (-1, 1)]
        foot = [Vector((sg * (1.95 + spread), top[0].y + 0.1, 0.0)) for sg in (-1, 1)]
        for t, b, sg in zip(top, foot, (-1, 1)):
            v.ibeam(b, t, 0.2, 0.22, 0.016, 0.02, "metal_yellow_rust", up=(0, 1, 0), step=3)
            c.bar(b - Vector((0, 0, 0.3)), t, 0.22, 0.24, up=(0, 1, 0))
            parts.footing(vc, b.x, b.y, 0.8, 0.8, 0.2)
        k_ = 1 if top[0].z < 4 else (2 if top[0].z < 6 else 3)
        for q in range(k_):
            a0, a1 = 0.04 + 0.92 * q / k_, 0.04 + 0.92 * (q + 1) / k_
            v.bar(foot[0].lerp(top[0], a0), foot[1].lerp(top[1], a1), 0.07, 0.07, "metal_rust", caps=False)
            if (y, q) != (11.6, 1):
                v.bar(foot[1].lerp(top[1], a0), foot[0].lerp(top[0], a1), 0.07, 0.07, "metal_rust", caps=False)
            v.bar(foot[0].lerp(top[0], a1), foot[1].lerp(top[1], a1), 0.08, 0.1, "metal_rust", caps=False)
    # walkway with a railing on the +X side, a part of it hangs down
    a0, a1 = 12, m - 3
    seg = list(range(a0, a1, 4)) + [a1]
    for q, (i, j) in enumerate(zip(seg, seg[1:])):
        A, B = fr[i], fr[j]
        if q == 6:
            continue
        drop = 0.0 if q != 5 else -0.5
        p0, p1 = A.at(2.4, -0.05), B.at(2.4, -0.05 + drop)
        v.bar(p0, p1, 0.78, 0.035, "metal_grate", up=A.n, wear=0.5)
        v.bar(A.at(2.02, -0.12), A.at(2.82, -0.12), 0.06, 0.08, "metal_rust")
    for q, i in enumerate(seg):
        if q in (6,):
            continue
        A = fr[i]
        a = A.at(2.8, -0.05)
        v.bar(a, a + Vector((0.02, 0, 1.02)), 0.04, 0.04, "metal_yellow_rust")
    for h in (0.55, 1.02):
        for qa, qb in ((0, 5), (7, len(seg) - 1)):
            pts = [fr[i].at(2.8, -0.05) + Vector((0.02, 0, h)) for i in seg[qa:qb + 1]]
            v.tube(pts, 0.02, 5, "metal_yellow_rust", caps=True)
    # drive at the head
    h = fr[m - 4]
    with vc.at(*h.at(-2.45, 0.1), rx=math.degrees(line[-1][3])):
        vc.box(0.6, 1.1, 0.62, (0, 0, 0), "metal_green", c=0.05, step=0.5)
        v.cyl(0.27, 0.8, (0.05, -1.25, 0.05), 14, "metal_dark_rust", axis=(0, 1, 0), c=0.03)
        for q in range(5):
            v.torus(0.285, 0.012, (0.05, -1.1 + q * 0.12, 0.05), 14, 4, "metal_dark_rust", axis=(0, 1, 0))
        v.box(0.9, 1.9, 0.08, (0.05, -0.5, -0.35), "metal_rust")
    v.cable(h.at(-2.4, -0.3), (-2.9, 12.9, 0.3), 0.3, 0.02, 7, 5, "rubber")
    # what the belt has left below
    for g in (v, c):
        parts.mound(g, 0.2, 14.6, 2.3, 1.95, 1.2, 4, deep=0.45)
        parts.mound(g, -1.3, 13.2, 1.3, 1.1, 0.5, 7, n=18, m=4)
    parts.rubble(v, [(-2.6, 11.4, 3.0, 14.4)], (0.07, 0.22), 14, ("concrete_dirty",), 6)
    # sign at the start
    with vc.at(-2.95, -12.6, 0, rz=176):
        v.box(1.72, 0.04, 1.2, (0, 0.02, 2.0), "metal_dark_rust", c=0.01, step=0.9)
        v.sign("belt", 1.66, 1.14, 0.043, 1.43, nx=2)
        for x in (-0.6, 0.6):
            vc.box(0.1, 0.1, 3.0, (x, -0.06, -0.5), "planks_dark", base=True, grain=(0, 0, 1))
    v.stain((0, -13.5, 0), (2.2, 1.6, 0.6), 0.45)
    for q in range(10):
        i = rng.randrange(4, m - 1)
        v.stain(fr[i].at(rng.uniform(-1, 1)), (0.8, 1.5, 0.8), rng.uniform(0.1, 0.35))
    return s


# ------------------------------------------------------------------------------------------------- crusher house

XW, YB, YF, FZ, EV, RG = 4.6, -8.0, 0.4, 4.9, 10.6, 12.7          # half width, back, front, first floor, eaves, ridge
BAY = (-5.2, 0.0, 4.35)                                            # truck bay: y from, y to, height


def chute_line():
    R0, R1, ang = 4.0, 3.0, rad(43.0)
    k0, k1 = ang / (R0 / 2), ang / (R1 / 2)

    def make(M):
        S = R0 + M + R1

        def kap(q):
            if q < R0:
                return k0 * ride.window(q, R0, R0 / 2, R0 / 2)
            if q > R0 + M:
                return -k1 * ride.window(q - R0 - M, R1, R1 / 2, R1 / 2)
            return 0.0
        return kap, S
    lo, hi = 0.05, 12.0
    for _ in range(40):
        M = (lo + hi) / 2
        kap, S = make(M)
        if ride.curve(kap, S, 0.04)[-1][2] < FZ:
            lo = M
        else:
            hi = M
    line = ride.curve(kap, S, 0.005)
    q, qs = 0.0, []
    while q < S - 1e-6:
        qs.append(q)
        q += 0.17 if q < R0 else (0.135 if q >= R0 + M - 1e-6 else max(0.05, min(0.5, R0 + M - q)))
    if S - qs[-1] < 0.06:
        qs.pop()
    qs.append(S)
    F = []
    for q in qs:                         # comes from +Y, so travel is -Y; b then points to -x
        _, y, z, a = ride.pick(line, q)
        F.append(ride.Fr((0, YF + line[-1][1] - y, z), (0, -math.cos(a), math.sin(a)), (0, math.sin(a), math.cos(a)), q))
    toe, D, n = [], 1.62, 12                 # and goes on down into the ground, for places where that falls away in front
    for i in range(n):
        q = D * (1 - i / n)
        a = rad(35.0) * q / D
        toe.append(ride.Fr((0, F[0].p.y + q, -q * math.tan(a) / 2), (0, -math.cos(a), math.sin(a)), (0, math.sin(a), math.cos(a)), -q))
    F = toe + F
    for f in F:
        f.p.z += 0.012 * (1 - f.s / S) - 0.06 * (1 - kit.smooth(0, 1.2, f.s))
    return line, F


def crusher():
    s = kit.Structure("quarry_crusher", seed=261, reach=3.0, rise=0.6)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    parts.CH = 0
    cy = lambda y: y + (0.16 if y == YB else (-0.16 if y == YF else 0))
    # ---------- frame
    for x in (-XW, XW):
        for y in (YB, BAY[0] - 0.1, YF):
            v.ibeam((x * 0.965, cy(y), -0.4), (x * 0.965, cy(y), EV - 0.1), 0.24, 0.26, 0.016, 0.022, "metal_rust", up=(0, 1, 0), step=3.6)
            vc.box(0.62, 0.5, 0.7, (x * 0.965, cy(y), -0.5), "concrete_dirty", base=True, c=0.03)
            c.box(0.28, 0.3, FZ, (x * 0.965, cy(y), 0), base=True)

    # ---------- cladding: sheets on girts
    def clad(p0, p1, top, holes=(), gone=(), curl=(), loose=(), seed=1):
        """Sheets on the wall from p0 to p1, outside on the right. gone / curl / loose are points (along, z) on the sheets meant."""
        r = kit.random.Random(seed)
        p0, p1 = Vector((*p0, 0)), Vector((*p1, 0))
        d = p1 - p0
        L = d.length
        d /= L
        o = Vector((d.y, -d.x, 0))
        xs = [0.0]
        for a, b in zip(sorted({0.0, L, *[x for h in holes for x in h[:2]]}), sorted({0.0, L, *[x for h in holes for x in h[:2]]})[1:]):
            n = max(1, round((b - a) / 1.02))
            xs += [lerp(a, b, k / n) for k in range(1, n + 1)]
        zz = [0.45, 2.7, FZ + 0.02, 7.95, 99]
        has = lambda pts, a, b, u, w: any(a <= q[0] < b and u <= q[1] < w for q in pts)
        with v.at(m=kit.Matrix.Translation(p0) @ kit.Matrix((d, o * -1, Vector((0, 0, 1)))).transposed().to_4x4()):
            for i, (a, b) in enumerate(zip(xs, xs[1:])):              # local: x along the wall, y inward, z up
                for q in range(4):
                    t0, t1 = top(a), top(b)
                    pieces = [(zz[q], min(zz[q + 1], max(t0, t1)))]
                    for ha, hb, h0, h1 in holes:
                        if a < hb - 0.02 and b > ha + 0.02:
                            pieces = [(u, w) for x, y in pieces for u, w in ((x, min(y, h0)), (max(x, h1), y)) if w - u > 0.12]
                    for u, w in pieces:
                        if w - u < 0.1 or has(gone, a, b, u, w):
                            continue
                        m = r.choices(("corrugated_rust", "corrugated", "metal_rust", "metal_panels"), (66, 17, 9, 0))[0]
                        dz, off = r.uniform(-0.05, 0.02), -0.02 - 0.012 * ((i + q) % 2)
                        tl = r.uniform(-0.6, 0.6) + (r.choice((-8, 7)) if has(loose, a, b, u, w) else 0)
                        cu = next((k[2] for k in curl if a <= k[0] < b and u <= k[1] < w), 0.0)
                        side = r.choice((0, 1))
                        ta, tb = (min(w, t0), min(w, t1)) if w > 8.5 else (w, w)
                        wd = b - a + 0.06
                        nx, ny = (3, 5) if cu else (1, 2 if w - u > 1.6 else 1)

                        def P(k, j):
                            x, f = wd * k / nx, j / ny
                            bend = cu * (1 - f) ** 2.2 * (0.35 + 0.65 * abs(k / nx - side))
                            return (x, -bend, lerp(0, lerp(ta, tb, k / nx) - u, f) + bend * 0.3)
                        with v.part(uvrand=True), v.at(a - 0.03, off, u + dz, ry=tl):
                            for k in range(nx):
                                for j in range(ny):
                                    f = [P(k, j), P(k + 1, j), P(k + 1, j + 1), P(k, j + 1)]
                                    we = [0.5 if j == 0 else 0, 0.5 if j == 0 else 0, 0.3 if j == ny - 1 else 0, 0.3 if j == ny - 1 else 0]
                                    v.face(f, m, out=(0, -1, 0), grain=(0, 0, 1), wear=we)
                                    v.face([(x, y + 0.008, z) for x, y, z in f], m if m == "corrugated" else "metal_dark_rust", out=(0, 1, 0), grain=(0, 0, 1), dirt=0.75)
            for z in (0.62, 2.62, 4.45, 6.0, 7.9, 9.3):               # girts
                run = [(0.0, L)]
                for ha, hb, h0, h1 in holes:
                    if h0 - 0.05 < z < h1 + 0.05:
                        run = [(u, w) for a, b in run for u, w in ((a, min(b, ha)), (max(a, hb), b)) if w - u > 0.3]
                for a, b in run:
                    v.channel((a, 0.05, z), (b, 0.05, z), 0.08, 0.14, 0.012, "metal_rust", up=(0, 0, 1), step=3.2)
            run = [(-0.1, L + 0.1)]                                  # concrete plinth
            for ha, hb, h0, h1 in holes:
                if h0 <= 0:
                    run = [(u, w) for a, b in run for u, w in ((a, min(b, ha)), (max(a, hb), b)) if w - u > 0.1]
            for a, b in run:
                v.box(b - a, 0.3, 0.86, ((a + b) / 2, 0.08, -0.36), "concrete_dirty", base=True, c=0.02, step=0.9)

    def sash(p, n, w, h, nx, nz, sd):
        with v.facing(p, n):
            parts.window(v, w, h, nx, nz, "metal_dark_rust", 0.02, None, sd, None, 0.035, 0.06)
            v.box(w + 0.1, 0.1, 0.05, (0, 0.03, 0.0), "metal_rust")
    flat = lambda a: EV
    gable = lambda a: EV + (RG - EV) * (1 - abs(a - XW) / XW)
    W0, W1 = 6.15, 7.75                                                   # window band
    clad((XW, YF), (-XW, YF), gable, [(XW - 1.95, XW + 1.95, FZ - 0.3, FZ + 3.35), (0.62, 2.02, W0, W1), (7.18, 8.58, W0, W1)],
         [(8.9, 5.5)], [(1.0, 1.0, 0.5), (8.0, 3.5, 0.3)], [(7.5, 8.6)], 5)
    clad((-XW, YB), (XW, YB), gable, [(XW - 2.1, XW + 2.1, FZ - 0.15, FZ + 3.5), (0.6, 2.0, W0, W1)],
         [(8.0, 5.9), (3.4, 1.2), (1.5, 9.2)], [(5.6, 1.0, 0.6), (8.6, 9.0, 0.35)], [(2.9, 3.6)], 7)
    clad((-XW, YF), (-XW, YB), flat, [(YF - BAY[1], YF - BAY[0], 0.0, BAY[2]), (1.1, 3.2, W0, W1), (4.4, 6.5, W0, W1)],
         [(7.6, 8.9), (3.7, 9.0)], [(7.2, 1.0, 0.45), (0.6, 8.6, 0.3)], [(6.8, 5.6)], 9)
    clad((XW, YB), (XW, YF), flat, [(BAY[0] - YB, BAY[1] - YB, 0.0, BAY[2]), (4.4, 6.5, W0, W1)],
         [(3.0, 9.2), (1.0, 6.0)], [(7.2, 5.5, 0.35), (1.6, 1.0, 0.3)], [(5.6, 8.9)], 11)
    sash((XW - 1.32, YF, W0), (0, 1), 1.4, W1 - W0, 3, 3, 3)
    sash((XW - 7.88, YF, W0), (0, 1), 1.4, W1 - W0, 3, 3, 8)
    sash((-XW + 1.3, YB, W0), (0, -1), 1.4, W1 - W0, 3, 3, 5)
    sash((-XW, YF - 2.15, W0), (-1, 0), 2.1, W1 - W0, 5, 3, 12)
    sash((-XW, YF - 5.45, W0), (-1, 0), 2.1, W1 - W0, 5, 3, 17)
    sash((XW, YB + 5.45, W0), (1, 0), 2.1, W1 - W0, 5, 3, 23)
    # frames of the openings
    for sg in (-1, 1):
        x = sg * XW
        v.ibeam((x, BAY[0] - 0.25, BAY[2] + 0.12), (x, BAY[1] + 0.3, BAY[2] + 0.12), 0.2, 0.28, 0.016, 0.022, "metal_yellow_rust", step=2)
        for y in (BAY[0] - 0.09, BAY[1] + 0.09):
            v.box(0.3, 0.18, BAY[2], (x, y, 0), "metal_yellow_rust", base=True, step=1.1)
            c.box(0.34, 0.18, BAY[2], (x, y, 0), base=True)
        with v.facing((x, (BAY[0] + BAY[1]) / 2, BAY[2] + 0.75), (sg, 0)):
            parts.lamp_gooseneck(v, 0.75, 0.3, 0.2, lit=sg > 0)
    for y, w, hh in ((YF, 1.95, 3.35), (YB, 2.1, 3.5)):
        for sx in (-1, 1):
            v.box(0.18, 0.24, hh + 0.2, (sx * (w + 0.09), y, FZ - 0.1), "metal_yellow_rust", base=True, step=1.1)
        v.box(2 * w + 0.5, 0.26, 0.24, (0, y, FZ + hh + 0.2), "metal_yellow_rust", step=1.1)

    def cwall(x0, y0, x1, y1, z0, z1):
        c.box(abs(x1 - x0) + 0.2, abs(y1 - y0) + 0.2, z1 - z0, ((x0 + x1) / 2, (y0 + y1) / 2, z0), base=True)
    for y, w, hh in ((YF, 1.95, 3.35), (YB, 2.1, 3.5)):
        cwall(-XW, y, XW, y, -0.3, FZ - 0.18)
        cwall(-XW, y, -w - 0.1, y, FZ - 0.18, EV)
        cwall(w + 0.1, y, XW, y, FZ - 0.18, EV)
        cwall(-w - 0.1, y, w + 0.1, y, FZ + hh + 0.08, EV)
    for x in (-XW, XW):
        cwall(x, YB, x, BAY[0] - 0.1, -0.3, BAY[2])
        cwall(x, BAY[1] + 0.1, x, YF, -0.3, BAY[2])
        cwall(x, YB, x, YF, BAY[2], EV)
    # ---------- first floor: plates on beams; the truck bay runs below
    out = [(-XW + 0.1, YB - 0.06), (XW - 0.1, YB - 0.06), (XW - 0.1, YF), (-XW + 0.1, YF)]
    pit = [(-4.1, -7.35), (-2.5, -7.35), (-2.5, -5.75), (-4.1, -5.75)]
    v.slab(out, 0.05, "metal_plate", side="metal_rust", bottom="metal_dark_rust", holes=[pit], step=0.95, z=FZ)
    c.slab(out, 0.16, "metal_plate", holes=[pit], z=FZ)
    for y in linspace(YB + 0.3, YF - 0.3, 6):
        v.ibeam((-XW + 0.1, y, FZ - 0.19), (XW - 0.1, y, FZ - 0.19), 0.18, 0.28, 0.014, 0.02, "metal_rust", step=3)
    vc.slab([(-XW - 0.6, YB - 0.25), (XW + 0.6, YB - 0.25), (XW + 0.6, YF + 0.25), (-XW - 0.6, YF + 0.25)], 0.45, "concrete_dirty", step=1.2, z=0.02)
    # ---------- the chute
    line, F = chute_line()
    ws = linspace(-1.72, 1.72, 7)
    rub = lambda w, q: clamp(1.25 * math.exp(-(w / 1.0) ** 2) * kit.smooth(0.25, 0.6, kit.fbm((w * 1.1, q * 0.45, 2.0), 1.0, 3, 5)), 0, 0.95)
    P = ride.deck(v, c, F, ws, 0.03, "metal_rust", "sheet", under="metal_dark_rust", side="metal_rust", panel=(8, 9), cth=0.12, wear=rub, nose=0)
    print("RIDE quarry_crusher chute", ride.facets(P, len(F), len(ws)), "from y", round(next(f for f in F if f.s >= 0).p.y, 2), "deg", round(math.degrees(max(q[3] for q in line)), 1))
    ride.seams(v, F, ws, range(8, len(F) - 1, 8), (), 0.02)
    i0 = next(i for i, f in enumerate(F) if f.p.z > 0.25)
    run = list(range(i0, len(F)))
    hgt = lambda i: 0.6 * kit.smooth(0, 1.8, F[i].s - F[i0].s) + 0.02
    for w in (-1.76, 1.76):
        sgn = 1 if w > 0 else -1
        for g, t in ((v, 0.025), (c, 0.06)):
            with g.part(b=0.4):
                for a, b in zip(run, run[1:]):
                    q = [F[a].at(w, -0.05), F[b].at(w, -0.05), F[b].at(w, hgt(b)), F[a].at(w, hgt(a))]
                    q2 = [F[a].at(w + sgn * t, -0.05), F[b].at(w + sgn * t, -0.05), F[b].at(w + sgn * t, hgt(b)), F[a].at(w + sgn * t, hgt(a))]
                    g.face(q, "metal_rust", out=F[a].b * -sgn, wear=[0, 0, 0.7, 0.7])
                    g.face(q2, "metal_yellow_rust" if g is v else None, out=F[a].b * sgn, wear=[0, 0, 0.7, 0.7])
                    g.face([q[3], q[2], q2[2], q2[3]], "metal_rust", out=F[a].n, wear=0.9)
                    g.face([q[0], q[1], q2[1], q2[0]], "metal_rust", out=F[a].n * -1)
                for a, d in ((run[0], -1), (run[-1], 1)):
                    g.face([F[a].at(w, -0.05), F[a].at(w, hgt(a)), F[a].at(w + sgn * t, hgt(a)), F[a].at(w + sgn * t, -0.05)], "metal_rust", out=F[a].t * d)
        for a in run[5::8]:
            v.bar(F[a].at(w + 0.05 * sgn, -0.1), F[a].at(w + 0.05 * sgn, hgt(a)), 0.06, 0.08, "metal_rust", up=F[a].t)
    for w in (-1.3, 1.3):                      # beams below
        pts = [F[i].at(w, -0.17) for i in range(i0 + 3, len(F), 5)] + [F[-1].at(w, -0.17)]
        for a, b in zip(pts, pts[1:]):
            v.bar(a, b, 0.12, 0.24, "metal_yellow_rust", up=(0, 0.5, 0.86), caps=False, ext=0.02)
    y = YF + 2.7
    z = F[min(range(len(F)), key=lambda q: abs(F[q].p.y - y))].p.z - 0.3
    for sx in (-1, 1):
        v.ibeam((sx * 1.8, y, -0.3), (sx * 1.35, y, z), 0.18, 0.2, 0.014, 0.02, "metal_yellow_rust", up=(0, 1, 0))
        c.bar((sx * 1.8, y, -0.3), (sx * 1.35, y, z), 0.2, 0.22, up=(0, 1, 0))
        parts.footing(vc, sx * 1.8, y, 0.7, 0.7, 0.16)
        v.bar((sx * 1.74, y, 0.35), (-sx * 1.42, y, z - 0.2), 0.07, 0.07, "metal_rust")
    # ---------- roof: two slopes of sheets, some gone
    n = 9
    pt = lambda sg, t, y, h=0.0: (sg * XW * t, y, RG - (RG - EV) * t + h)
    for sg in (-1, 1):
        for i in range(n):
            y0, y1 = lerp(YB - 0.35, YF + 0.35, i / n), lerp(YB - 0.35, YF + 0.35, (i + 1) / n)
            for q in range(2):
                if (sg, i, q) in ((1, 2, 0), (1, 3, 0), (-1, 7, 1), (1, 7, 1)):
                    continue
                a0, a1 = (0.0, 0.52) if q else (0.5, 1.07)
                h = 0.012 * (i % 2) + 0.02 * q
                f = [pt(sg, a0, y0, h), pt(sg, a1, y0, h), pt(sg, a1, y1 + 0.05, h), pt(sg, a0, y1 + 0.05, h)]
                m = "corrugated_rust" if rng.random() < 0.72 else "corrugated"
                with v.part(uvrand=True):
                    v.face(f, m, out=(0, 0, 1), grain=(sg * XW, 0, -(RG - EV)), wear=0.15)
                    v.face([(x, y, z - 0.012) for x, y, z in f], "metal_dark_rust", out=(0, 0, -1), dirt=0.7)
                    for a_, b_, o in ((0, 1, (0, -1, 0)), (1, 2, (sg, 0, 0)), (2, 3, (0, 1, 0)), (3, 0, (-sg, 0, 0))):
                        v.face([f[a_], f[b_], (f[b_][0], f[b_][1], f[b_][2] - 0.012), (f[a_][0], f[a_][1], f[a_][2] - 0.012)], m, out=o, wear=0.8)
        for t in (0.02, 0.35, 0.7, 1.0):
            v.channel(pt(sg, t, YB - 0.2, -0.1), pt(sg, t, YF + 0.2, -0.1), 0.07, 0.15, 0.012, "metal_rust", step=3)
        for y in (YB + 0.1, -5.3, -2.4, YF - 0.1):
            v.bar((0, y, RG - 0.28), (sg * XW, y, EV - 0.25), 0.12, 0.2, "metal_rust", step=2.5)
    for y in (-5.3, -2.4):
        v.bar((-XW, y, EV - 0.2), (XW, y, EV - 0.2), 0.1, 0.16, "metal_rust", step=3)
        for sg in (-1, 1):
            v.bar((sg * 2.3, y, EV - 0.2), (0, y, RG - 0.4), 0.06, 0.08, "metal_rust", caps=False)
    v.bar((0, -2.2, RG + 0.05), (0, YF + 0.4, RG + 0.05), 0.5, 0.03, "metal_rust", step=2)
    v.bar((0, YB - 0.4, RG + 0.05), (0, -6.8, RG + 0.05), 0.5, 0.03, "metal_rust", step=2)
    parts.gutter(v, (-XW * 1.08, YB - 0.3, EV - 0.2), (-XW * 1.08, YF + 0.3, EV - 0.2), (-1, 0), 0.075, "metal_rust")
    for y in linspace(YB - 0.1, YF + 0.1, 5):
        v.bar((-XW - 0.04, y, EV - 0.14), (-XW * 1.08 - 0.15, y, EV - 0.2), 0.03, 0.006, "metal_rust")
    parts.downpipe(v, (-XW, YF - 0.12), EV - 0.25, 0.5, (-1, 0), 0.05, "metal_rust")
    # ridge ventilator
    y0, y1, hw, zb, zt = -6.8, -2.2, 0.62, RG - 0.33, RG + 0.5
    for sg in (-1, 1):
        for y in linspace(y0, y1, 4):
            v.bar((sg * hw, y, zb), (sg * hw, y, zt), 0.07, 0.07, "metal_rust", caps=False)
        for k in range(5):
            if (sg, k) == (1, 2):
                continue
            z = lerp(zb + 0.1, zt - 0.08, k / 4)
            v.bar((sg * (hw + 0.01), y0, z), (sg * (hw + 0.01), y1, z - (0.09 if (sg, k) == (1, 3) else 0)), 0.17, 0.012, "metal_dark_rust", up=(sg * 0.75, 0, 0.66), wear=0.5)
        with v.part(uvrand=True):
            f = [(0, y0 - 0.15, zt + 0.32), (sg * (hw + 0.28), y0 - 0.15, zt - 0.02), (sg * (hw + 0.28), y1 + 0.15, zt - 0.02), (0, y1 + 0.15, zt + 0.32)]
            v.face(f, "corrugated_rust" if sg > 0 else "corrugated", out=(0, 0, 1), grain=(sg, 0, -0.35), wear=0.3)
            v.face([(x, y, z - 0.012) for x, y, z in f], "metal_dark_rust", out=(0, 0, -1), dirt=0.6)
    for y, o in ((y0, -1), (y1, 1)):
        for d_ in (1, -1):
            v.face([(x, y + o * 0.006 * d_, z) for x, z in ((-hw, zb), (hw, zb), (hw, zt), (0, zt + 0.3), (-hw, zt))], "metal_rust", out=(0, o * d_, 0), dirt=1.0 if d_ > 0 else 0.6)
    with c.part():
        t = [(-hw - 0.2, zt), (0, zt + 0.32), (hw + 0.2, zt), (hw + 0.2, zb - 0.1), (-hw - 0.2, zb - 0.1)]
        for a, b in zip(t, t[1:] + t[:1]):
            c.face([(a[0], y0 - 0.1, a[1]), (b[0], y0 - 0.1, b[1]), (b[0], y1 + 0.1, b[1]), (a[0], y1 + 0.1, a[1])], out=((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2 - zt + 0.2))
        for y, o in ((y0 - 0.1, -1), (y1 + 0.1, 1)):
            c.face([(x, y, z) for x, z in t], out=(0, o, 0))
    for sg in (-1, 1):                          # roof collision: two thin slabs
        with c.part():
            a, b = Vector((sg * XW * 1.07, 0, EV - (RG - EV) * 0.07)), Vector((0, 0, RG))
            nn = Vector((sg * (RG - EV), 0, XW)).normalized()
            q = [a + nn * 0.016, b + nn * 0.016, b - nn * 0.09, a - nn * 0.09]
            lo_, hi_ = [Vector((p.x, YB - 0.35, p.z)) for p in q], [Vector((p.x, YF + 0.35, p.z)) for p in q]
            c.face(lo_, out=(0, -1, 0))
            c.face(hi_, out=(0, 1, 0))
            cen = sum(lo_ + hi_, Vector()) / 8
            for i in range(4):
                j = (i + 1) % 4
                c.face([lo_[i], lo_[j], hi_[j], hi_[i]], out=(lo_[i] + hi_[j]) / 2 - cen)
    for y in (YB, YF):                          # gable ends
        with c.part():
            t = [(-XW, EV), (XW, EV), (0, RG - 0.05)]
            for sy in (-0.1, 0.1):
                c.face([(x, y + sy, z) for x, z in t], out=(0, sy, 0))
            for a, b in zip(t, t[1:] + t[:1]):
                c.face([(a[0], y - 0.1, a[1]), (b[0], y - 0.1, b[1]), (b[0], y + 0.1, b[1]), (a[0], y + 0.1, a[1])], out=((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2 - EV - 0.7))
    # ---------- machinery upstairs: jaws with a hopper over the pit, its outlet below
    with vc.at(-3.3, -6.55, FZ):
        v.box(2.0, 2.0, 0.9, (0, 0, 0.4), "metal_green", base=True, c=0.05, step=0.8)
        for a in range(4):
            with v.at(0, 0, 1.3, rz=a * 90):
                f = [(-0.72, -0.72, 0), (0.72, -0.72, 0), (1.05, -1.05, 1.5), (-1.05, -1.05, 1.5)]
                v.face(f, "metal_rust", out=(0, -1, 0), wear=0.4)
                v.face([(x, y + 0.03, z) for x, y, z in f], "metal_dark_rust", out=(0, 1, 0), dirt=0.6)
                v.bar((-1.06, -1.06, 1.5), (1.06, -1.06, 1.5), 0.08, 0.1, "metal_rust")
        for x in (-0.8, 0.8):
            for y in (-0.8, 0.8):
                v.box(0.16, 0.16, 0.42, (x, y, 0), "metal_rust", base=True)
        c.box(2.1, 2.1, 2.8, (0, 0, 0), base=True)
        v.cyl(0.75, 0.16, (1.05, 0, 0.85), 20, "metal_dark_rust", axis=(1, 0, 0), c=0.02)
        v.cyl(0.14, 0.5, (0.94, 0, 0.85), 10, "steel", axis=(1, 0, 0))
        for a in range(4):
            with v.at(0, 0, 0, rz=a * 90):
                f = [(-0.8, -0.8, 0), (0.8, -0.8, 0), (0.35, -0.35, -1.5), (-0.35, -0.35, -1.5)]
                v.face(f, "metal_rust", out=(0, -1, 0), wear=0.4)
                v.face([(x, y + 0.03, z) for x, y, z in f], "metal_dark_rust", out=(0, 1, 0), dirt=0.6)
    # dust pipe through the hall, out to the cyclone
    v.tube([(3.7, -4.3, FZ), (3.7, -4.3, 7.9), (3.95, -4.55, 8.9), (4.5, -5.0, 9.35), (5.6, -5.85, 9.7), (6.4, -6.33, 9.8), (6.82, -6.59, 9.7), (6.98, -6.69, 9.45), (7.0, -6.7, 9.15)], 0.3, 12, "metal_grey")
    c.cyl(0.32, 4.4, (3.7, -4.3, FZ), 8, axis=(0, 0, 1), caps=True)
    with vc.at(7.0, -6.7, 0):
        v.lathe([(0.22, 2.6), (0.35, 2.65), (1.35, 5.3), (1.35, 8.1), (1.28, 8.2), (0.5, 8.7), (0.5, 9.3), (0.004, 9.36)], 22, "metal_white_rust", wear=0.1)
        for z in (5.3, 6.7, 8.05):
            v.torus(1.36, 0.035, (0, 0, z), 22, 5, "metal_rust")
        c.lathe([(0.3, 2.6), (1.36, 5.3), (1.36, 8.1), (0.5, 8.8)], 14, caps=True)
        for a in (45, 135, 225, 315):
            q = lambda b, z, k=1.0: Vector((1.42 * math.cos(rad(b)) * k * lerp(1.12, 0.92, z / 5.8), 1.42 * math.sin(rad(b)) * k * lerp(1.12, 0.92, z / 5.8), z))
            v.bar(q(a, 0), q(a, 5.8), 0.14, 0.14, "metal_yellow_rust", step=2.4)
            c.bar(q(a, -0.2), q(a, 5.8), 0.16, 0.16)
            v.bar(q(a, 0.5), q(a + 90, 3.9), 0.06, 0.06, "metal_rust", caps=False)
            v.bar(q(a, 4.0), q(a + 90, 4.0), 0.08, 0.08, "metal_rust", caps=False)
        parts.ladder(v, (1.62, 0, 1.0), (1.46, 0, 8.4), 0.42, (1, 0, 0), 0.4, gone=(5, 6, 14))
        for z in (5.3, 6.7, 8.05):
            for y in (-0.21, 0.21):
                v.bar((1.33, y, z + 0.05), (lerp(1.62, 1.46, (z - 1) / 7.4) + 0.01, y, z + 0.05), 0.012, 0.05, "metal_rust")
        v.lathe([(1.15, -0.02), (0.75, 0.3), (0.25, 0.62), (0.004, 0.68)], 16, "asphalt", smooth=True)
    # ---------- caged ladder at the back, landing, hoist
    lx = 3.4
    parts.ladder(v, (lx, YB - 0.28, 0.3), (lx, YB - 0.28, EV + 0.5), 0.45, (0, -1, 0), 0.33, gone=(3, 17, 18), fix=(0.27, 0.27))
    hoop = lambda z, sq=1.0: [(lx + 0.36 * math.cos(rad(a)) * sq, YB - 0.3 - 0.62 * math.sin(rad(a)), z) for a in linspace(-4, 184, 7)]
    for k, z in enumerate((2.5, 3.6, 5.95, 7.0, 8.05, 9.1, 10.2)):
        pts = hoop(z, 1.0 if k != 4 else 1.25)
        pts = [(pts[0][0], YB - 0.02, z)] + pts + [(pts[-1][0], YB - 0.02, z)]
        for a, b in zip(pts, pts[1:]):
            v.bar(a, b, 0.006, 0.05, "metal_yellow_rust", caps=False)
    for a in (40, 90, 140):
        for z0, z1 in ((2.5, 3.6), (5.95, 10.2)):
            x, y = lx + 0.365 * math.cos(rad(a)), YB - 0.3 - 0.625 * math.sin(rad(a))
            v.bar((x, y, z0), (x, y, z1), 0.05, 0.006, "metal_yellow_rust", step=9)
    v.box(1.9, 0.95, 0.05, (lx - 0.1, YB - 0.62, FZ - 0.03), "metal_grate")
    c.box(1.9, 0.95, 0.12, (lx - 0.1, YB - 0.62, FZ - 0.06))
    for x in (lx - 1.0, lx + 0.8):
        v.bar((x, YB - 0.05, FZ - 0.95), (x, YB - 1.05, FZ - 0.08), 0.06, 0.06, "metal_yellow_rust")
        v.bar((x, YB - 1.07, FZ - 0.05), (x, YB - 1.07, FZ + 1.02), 0.04, 0.04, "metal_yellow_rust")
    for h in (0.52, 1.02):
        v.tube([(lx - 1.0, YB - 1.07, FZ + h), (lx + 0.8, YB - 1.07, FZ + h - (0.12 if h < 0.6 else 0))], 0.02, 5, "metal_yellow_rust")
    v.ibeam((0, YB + 2.4, 10.05), (0, YB - 1.9, 10.05), 0.18, 0.28, 0.014, 0.02, "metal_yellow_rust", step=2)
    v.box(0.34, 0.42, 0.26, (0, YB - 1.4, 9.83), "metal_red", c=0.03)
    parts.chain(v, (0, YB - 1.4, 9.7), (0.05, YB - 1.4, 8.35), 0.05)
    v.box(0.14, 0.1, 0.3, (0.05, YB - 1.4, 8.22), "metal_yellow_rust", c=0.02)
    v.torus(0.11, 0.028, (0.05, YB - 1.4, 7.95), 12, 5, "metal_dark_rust", axis=(0, 1, 0), a0=-40, a1=230)
    # ---------- signs
    with v.facing((0, YF, 0), (0, 1)):
        v.box(6.36, 0.07, 1.92, (0, 0.1, 9.86), "planks_dark", step=1.4, grain=(1, 0, 0))
        v.sign("quarry", 6.2, 1.816, 0.14, 8.95, nx=6)
        for x in (-2.4, 2.4):
            with v.at(x, 0.135, 10.76):
                parts.lamp_gooseneck(v, 0.9, 0.25, 0.22, lit=x < 0)
    with vc.at(3.9, 3.7, 0, rz=-14):
        v.box(1.86, 0.04, 1.3, (0, 0.02, 1.95), "metal_dark_rust", c=0.01)
        v.sign("accident", 1.8, 1.2375, 0.043, 1.33, nx=2)
        for x in (-0.7, 0.7):
            vc.box(0.1, 0.1, 3.05, (x, -0.06, -0.5), "planks_dark", base=True, grain=(0, 0, 1))
    # what it made, and what it was made with
    for px, py, r, hh, sd in ((-5.6, 4.0, 2.2, 1.6, 3), (6.6, 2.7, 1.4, 0.85, 8), (-3.3, -6.6, 1.15, 0.95, 12)):
        for g in (v, c):
            parts.mound(g, px, py, r, r * 0.9, hh, sd, n=24 if r > 2 else 18, m=6 if r > 2 else 4)
    for px, py, m in ((5.5, 1.3, "metal_red"), (6.15, 1.0, "metal_blue")):
        parts.drum(v, px, py, 0, m)
        parts.drum(c, px, py, 0)
    parts.rubble(v, [(-6.5, 1.0, 6.5, 5.5), (-7, -8, -5.6, -5.4)], (0.06, 0.2), 20, ("concrete_dirty",), 9)
    for k in range(8):
        v.stain((rng.uniform(-4.5, 4.5), YF, rng.uniform(0.2, 1.0)), (1.2, 0.5, 0.8), rng.uniform(0.2, 0.4))
    v.stain((0, F[0].p.y - 0.8, 0), (2.0, 1.4, 0.5), 0.35)
    parts.CH = 1.0
    return s


def BUILD(i):
    return conveyor() if i == "quarry_conveyor" else crusher()
