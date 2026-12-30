"""Trans-Nowhere Airways, flight 13, in pieces. The nose of every piece is at +Y.

plane_body: open tube, 3.2 m inner radius, floor level with the ground: drive through it or fly out of the torn roof.
plane_nose: cockpit, open at the back. plane_tail: open in front, tail plane and fin. plane_wing: lies on its engine and makes a ramp
from -Y (tip on the ground) up to +Y."""
import math

import kit
import parts
import ride
from kit import Vector, clamp, cuts, lerp, linspace, rad

IDS = ["plane_body", "plane_nose", "plane_tail", "plane_wing"]
RI, RO, RM = 3.2, 3.36, 3.28
SHOTS = {
    "plane_body": dict(views=[(52, 11, 25, (0, 0.5, 2.7), 34), (5, 6, 19.5, (0.1, 1.5, 2.5), 28)], cars=[(0.3, 0.4, 0.04, 0), (6.8, -4.0, 0, 12)]),
    "plane_nose": dict(views=[(38, 9, 19, (0, 0, 2.7), 34), (-152, 10, 19, (0, -2.0, 2.2), 34)], cars=[(5.6, 0.5, 0, 20)]),
    "plane_tail": dict(views=[(30, 9, 26, (0, 1.0, 3.9), 34), (-128, 9, 25, (0, 0, 4.2), 34)], cars=[(6.2, 3.8, 0, 28)]),
    "plane_wing": dict(views=[(-152, 24, 18, (0, 0, 1.0), 34), (52, 8, 16.5, (0, 0.6, 1.3), 34)], cars=[(0.1, -3.4, 0.42, 0, 12.0, 0), (5.6, 3.0, 0, 20)]),
}
TOP, RED, BARE = "plaster_white", "metal_red", "steel_brushed"


# ------------------------------------------------------------------------------------------------- helpers

def curve_at(st, y):
    """Smooth line through stations (y, a, b, ...)."""
    n = len(st)
    i = 0
    while i < n - 2 and y > st[i + 1][0]:
        i += 1
    p1, p2 = st[i], st[i + 1]
    p0 = st[i - 1] if i else p1
    p3 = st[i + 2] if i + 2 < n else p2
    h = p2[0] - p1[0]
    t = clamp((y - p1[0]) / h)
    out = []
    for k in range(1, len(p1)):
        m1 = (p2[k] - p0[k]) / (p2[0] - p0[0]) * h
        m2 = (p3[k] - p1[k]) / (p3[0] - p1[0]) * h
        out.append((2 * t ** 3 - 3 * t ** 2 + 1) * p1[k] + (t ** 3 - 2 * t ** 2 + t) * m1 + (-2 * t ** 3 + 3 * t ** 2) * p2[k] + (t ** 3 - t ** 2) * m2)
    return out


def ring(st, y, n, shrink=0.0, jag=None):
    """Section of the hull; angle 0 at the crown, going round over +x."""
    zt, zb, w = curve_at(st, y)
    zc, h = (zt + zb) / 2, (zt - zb) / 2 - shrink
    w = max(0.004, w - shrink)
    h = max(0.004, h)
    return [Vector((w * math.sin(kit.TAU * k / n), y + (jag[k] if jag else 0.0), zc + h * math.cos(kit.TAU * k / n))) for k in range(n)]


def jag_col(jag, m):
    """The torn edge for a collision ring of m corners; the floor keeps its straight edge."""
    n, out = len(jag), []
    for k in range(m):
        q = k * n / m
        i = int(q)
        a = abs((360.0 * k / m + 180) % 360 - 180)
        out.append(lerp(jag[i % n], jag[(i + 1) % n], q - i) * (1 - kit.smooth(85, 110, a)))
    return out


def skin(g, rows, mat, sg=1, skip=None, dirt=1.0, wear=0.06, smooth=True):
    """Faces between rings; mat = name or f(i, k); sg = -1 looks inward."""
    n = len(rows[0])
    cen = [sum(r, Vector()) / n for r in rows]
    acc = [0.0]
    for a, b in zip(rows, rows[1:]):
        acc.append(acc[-1] + max((a[k] - b[k]).length for k in (0, n // 4, n // 2)))
    big = max(range(len(rows)), key=lambda i: (rows[i][0] - rows[i][n // 2]).length)
    u = [0.0]
    for k in range(n):
        u.append(u[-1] + (rows[big][(k + 1) % n] - rows[big][k]).length)
    with g.part(b=0.45):
        for i in range(len(rows) - 1):
            for k in range(n):
                if skip and skip(i, k):
                    continue
                q = (k + 1) % n
                f = [rows[i][k], rows[i][q], rows[i + 1][q], rows[i + 1][k]]
                m = mat(i, k) if callable(mat) else mat
                uv = [(u[k], acc[i]), (u[k + 1], acc[i]), (u[k + 1], acc[i + 1]), (u[k], acc[i + 1])]
                g.face(f, m, uv, smooth=smooth, out=((f[0] + f[2]) / 2 - (cen[i] + cen[i + 1]) / 2) * sg, wear=wear, dirt=dirt)


def frame_ring(v, pts, depth, w=0.045, mat="metal_green", up=None, close=False):
    """Z frame inside the hull: pts lie on the inner edge; the frame reaches `depth` outward. close: one can look at it from outside."""
    P = [Vector(p) for p in pts]
    c = up or Vector((0, P[0].y, sum(p.z for p in P) / len(P)))
    with v.part():
        for a, b in zip(P, P[1:]):
            na, nb = (a - c), (b - c)
            na.y = nb.y = 0
            na, nb = na.normalized() * depth, nb.normalized() * depth
            t = Vector((0, w / 2, 0))
            v.face([a - t, a + t, b + t, b - t], mat, smooth=False, out=-(na + nb), wear=0.5)
            v.face([a - t, b - t, b - t + nb, a - t + na], mat, out=(0, -1, 0), dirt=0.8)
            v.face([a + t, b + t, b + t + nb, a + t + na], mat, out=(0, 1, 0), dirt=0.8)
            if close:
                v.face([a - t + na, a + t + na, b + t + nb, b - t + nb], mat, out=na + nb, wear=0.5)


def seat(v, c=None, mat="fabric"):
    """Airliner seat, broken loose; front +Y."""
    v.box(0.5, 0.46, 0.13, (0, 0.05, 0.38), mat, c=0.045, step=0.25)
    with v.at(0, -0.17, 0.42, rx=-14):
        v.box(0.5, 0.13, 0.78, (0, 0, 0), mat, base=True, c=0.05, step=0.3)
        v.box(0.3, 0.05, 0.17, (0, 0.075, 0.66), "plaster_white", c=0.02)
    for x in (-0.28, 0.28):
        v.box(0.06, 0.42, 0.05, (x, 0.02, 0.62), "metal_grey", c=0.015)
        v.box(0.03, 0.03, 0.62, (x, 0.16, 0), "metal_grey", base=True)
        v.box(0.03, 0.03, 0.62, (x, -0.16, 0), "metal_grey", base=True)
    if c:
        c.box(0.55, 0.6, 1.1, (0, 0, 0), base=True)


def suitcase(v, w=0.66, d=0.2, h=0.44, mat="planks_dark"):
    v.box(w, d, h, (0, 0, 0), mat, base=True, c=0.03)
    for x in (-w * 0.3, w * 0.3):
        v.box(0.04, d + 0.012, h + 0.006, (x, 0, -0.003), "metal_dark_rust", base=True)
    v.tube([(-0.08, 0, h), (-0.07, 0, h + 0.045), (0.07, 0, h + 0.045), (0.08, 0, h)], 0.01, 5, "rubber")


def petals(v, items, mat=TOP):
    """Curled bits of skin: (corner point, direction along the edge, direction away, normal, width, length, curl)."""
    for p, e, d, n, w, L, k in items:
        e, d, n = Vector(e).normalized(), Vector(d).normalized(), Vector(n).normalized()
        M = kit.Matrix.Translation(Vector(p)) @ kit.Matrix((e, d, e.cross(d))).transposed().to_4x4()
        s = 1 if e.cross(d).dot(n) > 0 else -1
        with v.at(m=M):
            sk = 0.35 * math.sin(w * 91.0)
            v.sheet(w, L, mat, 0.01, 3, 2, bend=lambda x, y: (x + sk * y + (0.06 * math.sin(x * 23 + w * 50) if y > L * 0.9 else 0.0), y * (1 - 0.18 * abs(k) * y / L) + (0.22 * L * math.sin(x * 17 + L * 40) if y > L * 0.9 else 0.0),
                    s * k * y * y / L), back="metal_grey")


def mouth(v, c, st, M, y, n, m, **k):
    """The sheet for a piece that lies at an angle: st = its stations, M = where it lies, y = where the lining starts."""
    def low(q, y, side):
        r = [M @ p for p in ring(st, y, q, 0.16)]
        i = min(range(q), key=lambda j: r[j].z)
        return [r[(i + j) % q] for j in range(-side, side + 1)]
    return tongue(v, c, low(n, y, n // 8), low(m, 0.0, m // 8), M.to_3x3() @ Vector((0, -1, 0)), **k)


def tongue(v, c, A, Ac, ax, L=3.1, drop=0.1, seed=1, plates=0.34, marks=0.15):
    """Belly skin torn open and driven flat: a sheet from the edge of the hold floor out to the ground, so that wheels roll in without
    a bump. A, Ac = that edge in order round the bottom (visible, collision), ax = way out of the hull. The sheet leaves the hull
    along ax, runs out level and dips `drop` below the ground at its end."""
    ax = Vector(ax).normalized()
    fl = Vector((ax.x, ax.y, 0)).normalized()
    rng = kit.random.Random(seed)
    n = 28
    T = linspace(0, 1, n + 1)
    ease = lambda t: 2 * t * t if t < 0.5 else 1 - 2 * (1 - t) ** 2      # two even arcs, no hard spot

    def surf(E):
        lo = min(range(len(E)), key=lambda i: E[i].z)
        lat = Vector((-fl.y, fl.x, 0))
        lat = lat if (E[-1] - E[0]).dot(lat) > 0 else -lat
        l = [0.0]
        for a, b in zip(E, E[1:]):
            l.append(l[-1] + (b - a).length)
        l = [q - l[lo] for q in l]
        out = []
        for t in T:
            row = []
            for p, q in zip(E, l):
                k = L * (1 - 0.1 * min(1.0, abs(q) / 2.4) ** 2) * (1 + 0.03 * math.sin(q * 3.1 + seed))
                b = Vector((E[lo].x, E[lo].y, 0.014)) + lat * (q * 1.02)
                x = (p + ax * (k * t)).lerp(b + fl * (k * t), ease(t))
                row.append(x - Vector((0, 0, (drop + 0.014 + 0.012 * math.sin(q * 2.3 + seed * 2)) * ease(clamp((t - 0.55) / 0.45)))))
            out.append(row)
        return l, out
    l, S = surf(A)
    m = len(A) - 1
    acc = [0.0]
    for a, b in zip(S, S[1:]):
        acc.append(acc[-1] + (b[m // 2] - a[m // 2]).length)
    nor = [[((S[min(i + 1, n)][k] - S[max(i - 1, 0)][k]).cross(S[i][min(k + 1, m)] - S[i][max(k - 1, 0)])).normalized() for k in range(m + 1)] for i in range(n + 1)]
    nor = [[q if q.z > 0 else -q for q in r] for r in nor]
    tone = {}
    with v.part():
        for i in range(n):
            for k in range(m):
                mid = abs(l[k] + l[k + 1]) / 2
                v._b = tone.setdefault((int((l[k] + 9) / 1.1), i // 10), rng.random())
                mat = "metal_plate" if mid < 1.5 and acc[i] < plates * L else "metal_green"
                f = [S[i][k], S[i][k + 1], S[i + 1][k + 1], S[i + 1][k]]
                w = 0.75 * math.exp(-((mid - 0.85) / 0.3) ** 2) * T[i]
                v.face(f, mat, [(l[k], acc[i]), (l[k + 1], acc[i]), (l[k + 1], acc[i + 1]), (l[k], acc[i + 1])], smooth=True, out=(0, 0, 1), wear=0.12 + w)
                if mid > 1.2 and T[i] < 0.75:                    # the middle lies on the ground
                    g = [p - q * 0.014 for p, q in zip(f, (nor[i][k], nor[i][k + 1], nor[i + 1][k + 1], nor[i + 1][k]))]
                    v.face(g, BARE, smooth=True, out=(0, 0, -1), dirt=0.7)
        for k in (0, m):                    # torn sides
            for i in range(n):
                v.face([S[i][k], S[i + 1][k], S[i + 1][k] - nor[i + 1][k] * 0.014, S[i][k] - nor[i][k] * 0.014], "steel", wear=1.0, out=(S[i][k] - S[i][m // 2]))

    it = []
    for k, sg in ((0, -1), (m, 1)):         # and what is left of the seam they came from
        i = 1
        while i < n - 9:
            e = S[i + 1][k] - S[i][k]
            if rng.random() < 0.8:
                it.append((S[i][k] - nor[i][k] * 0.006, e, (S[i][k] - S[i][k - sg]), nor[i][k], rng.uniform(0.25, 0.6), rng.uniform(0.12, 0.4), rng.uniform(-0.9, 0.5)))
            i += rng.randint(2, 4)
    petals(v, it, "metal_green")

    def strip(i0, i1, k, w, h, mat):        # flattened stringers and a lap joint
        with v.part(b=0.5):
            for i in range(i0, i1):
                a, b = S[i][k] + nor[i][k] * h, S[i + 1][k] + nor[i + 1][k] * h
                s_ = (S[i][min(k + 1, m)] - S[i][max(k - 1, 0)]).normalized() * w / 2
                v.face([a - s_, a + s_, b + s_, b - s_], mat, smooth=True, out=(0, 0, 1), wear=0.5)
    for k in range(1, m, 3):
        if abs(l[k]) > 0.4:
            strip(rng.randint(0, 3), rng.randint(n - 8, n - 3), k, 0.035, 0.004, "metal_dark_rust")
    i = n // 3
    with v.part(b=0.5):
        for k in range(m):
            a, b = S[i][k] + nor[i][k] * 0.005, S[i][k + 1] + nor[i][k + 1] * 0.005
            v.face([a - ax * 0.02, b - ax * 0.02, b + ax * 0.02, a + ax * 0.02], "metal_dark_rust", smooth=True, out=(0, 0, 1))
    if marks is not None:                   # they did drive in
        ks = [k for k in range(m + 1) if abs(l[k] - marks) < 1.12]
        a0, a1 = l[ks[0]], l[ks[-1]]
        with v.part():
            for i in range(1, n - 3):
                for k in ks[:-1]:
                    f = [S[i][k] + nor[i][k] * 0.007, S[i][k + 1] + nor[i][k + 1] * 0.007, S[i + 1][k + 1] + nor[i + 1][k + 1] * 0.007, S[i + 1][k] + nor[i + 1][k] * 0.007]
                    uv = [((l[q] - a0) / (a1 - a0), (T[j] - T[1]) / (T[n - 3] - T[1])) for q, j in ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))]
                    v.face(f, "sign_skid", uv, smooth=True, out=(0, 0, 1))
    l, S = surf(Ac)
    m = len(Ac) - 1
    low = lambda p: Vector((p.x, p.y, -0.4))
    with c.part():
        for i in range(n):
            for k in range(m):
                a, b, d, e = S[i][k], S[i][k + 1], S[i + 1][k + 1], S[i + 1][k]
                for t in ((a, b, d), (a, d, e)):
                    c.face(t, smooth=True, out=(0, 0, 1))
                    c.face([low(p) for p in t], out=(0, 0, -1))
            for k, q in ((0, m // 2), (m, m // 2)):
                a, b = S[i][k], S[i + 1][k]
                c.face([a, b, low(b)], out=a - S[i][q])
                c.face([a, low(b), low(a)], out=a - S[i][q])
        for i, d in ((0, -1), (n, 1)):
            for k in range(m):
                a, b = S[i][k], S[i][k + 1]
                c.face([a, b, low(b)], out=fl * d)
                c.face([a, low(b), low(a)], out=fl * d)
    ks = [k for k in range(m + 1) if abs(l[k]) < 1.7]
    return ride.facets(lambda i, k: S[i][k], n + 1, m + 1), "in the middle", ride.facets(lambda i, k: S[i][ks[k]], n + 1, len(ks))


BELLY = 41.25                                   # half the opening angle of the sheet, seen from the axis of the hull


# ------------------------------------------------------------------------------------------------- body

def body():
    s = kit.Structure("plane_body", seed=211, reach=2.6, rise=0.45, rays=30)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    ZA = RI + 0.02
    A1, A2 = 57.0, 92.0             # bands of paint: white crown, red window line, bare below
    roll = lambda p: Vector(((RM + p[2]) * math.sin(p[0] / RM), p[1], ZA + (RM + p[2]) * math.cos(p[0] / RM)))
    deg = lambda a: rad(a) * RM
    # torn ends as a function of the way round
    edge = {}

    def torn(px, sg):
        k = (round(px, 3), sg)
        if abs(abs(px) - math.pi * RM) < 1e-3:
            k = (round(math.pi * RM, 3), sg)
        if k not in edge:
            n = kit.fbm((k[0] * 0.55, sg * 7.0, 1.3), 1.0, 3, 4) * 2 - 1
            edge[k] = sg * lerp(6.72 + 0.75 * n + rng.uniform(-0.2, 0.2), 6.8, kit.smooth(118, 180 - BELLY, abs(math.degrees(px / RM))))
        return edge[k]
    tear = kit.dens(kit.ccw(kit.blob(1.25, 1.25, 1.75, 2.75, 31, 22, 0.42)), 0.42)
    wins = [-5.05 + 1.27 * k for k in range(9)]
    wz = deg(74.5)

    def win(x, y, g=0.0):
        return [(x + px, y + py) for px, py in kit.rrect(-0.32 - g, -0.25 - g, 0.32 + g, 0.25 + g, 0.13 + g, 2)]
    bands = [(-180.0, -A2, BARE), (-A2, -A1, RED), (-A1, A1, TOP), (A1, A2, RED), (A2, 180.0, BARE)]
    for a0, a1, mat in bands:
        x0, x1 = deg(a0), deg(a1)
        n = max(3, int(round((x1 - x0) / 0.4)))
        X = linspace(x0, x1, n + 1)
        side = lambda x: linspace(torn(x, -1), torn(x, 1), 24)
        O = [(x, torn(x, -1)) for x in X] + [(x1, y) for y in side(x1)[1:-1]] + [(x, torn(x, 1)) for x in reversed(X)] + [(x0, y) for y in reversed(side(x0)[1:-1])]
        holes = []
        if mat == RED:
            q = 1 if a0 > 0 else -1
            holes = [win(q * wz, y) for y in wins if abs(y) < 6.0]
        if mat == TOP:
            holes = [tear]
        dent = lambda x, y, h: h + 0.018 * (kit.fbm((x * 0.7, y * 0.7, 2), 1.0, 2, 9) * 2 - 1) - 0.07 * kit.smooth(5.2, 7.0, abs(y)) * abs(math.sin(x * 1.9 + (1 if y > 0 else 2)))
        with v.warp(roll):
            v.region(O, holes, mat, 0.62, height=lambda x, y: dent(x, y, 0.08), smooth=True, seed=5, wear=0.04, uv=lambda x, y: (x, y))
            v.region(O, holes, "metal_green", 0.62, height=lambda x, y: dent(x, y, 0.068), down=True, smooth=True, seed=5, dirt=0.75, uv=lambda x, y: (x, y))
            for lp in [O[:len(X)], O[len(X) + 22:len(X) + 22 + len(X)]]:          # thin edges
                for a, b in zip(lp, lp[1:]):
                    v.face([(*a, dent(*a, 0.08)), (*b, dent(*b, 0.08)), (*b, dent(*b, 0.068)), (*a, dent(*a, 0.068))], "steel", wear=1.0, out=(0, a[1], 0))
            if mat == RED:
                for h_ in holes:
                    cx, cy = sum(p[0] for p in h_) / len(h_), sum(p[1] for p in h_) / len(h_)
                    big = win(cx, cy, 0.05)
                    m = len(h_)
                    with v.part(b=0.5):
                        for i in range(m):
                            j = (i + 1) % m
                            v.face([(*h_[i], 0.088), (*h_[j], 0.088), (*big[j], 0.086), (*big[i], 0.086)], "steel", out=(0, 0, 1), wear=0.6)
                            v.face([(*h_[i], 0.088), (*h_[j], 0.088), (*h_[j], 0.052), (*h_[i], 0.052)], "metal_grey", out=(cx - h_[i][0], cy - h_[i][1], 0))
                            v.face([(*h_[i], 0.052), (*h_[j], 0.052), (*big[j], 0.06), (*big[i], 0.06)], "metal_grey", out=(0, 0, -1), wear=0.4)
                        if rng.random() < 0.55:
                            v.face([(*p, 0.066) for p in kit.ccw(h_)], "glass_dirty", out=(0, 0, 1))
                            v.face([(*p, 0.06) for p in kit.ccw(h_)], "glass_dirty", out=(0, 0, -1))
            if mat == TOP:
                nor = kit.offset(tear, 1.0)
                for i in range(len(tear)):
                    j = (i + 1) % len(tear)
                    v.face([(*tear[i], dent(*tear[i], 0.08)), (*tear[j], dent(*tear[j], 0.08)), (*tear[j], dent(*tear[j], 0.068)), (*tear[i], dent(*tear[i], 0.068))], "steel", wear=1.0, out=(nor[i][0] - tear[i][0], nor[i][1] - tear[i][1], 0))
    # curled skin round the tear and at the ends
    it = []
    nor = kit.offset(tear, 1.0)
    for i in range(0, len(tear), 3):
        j = (i + 1) % len(tear)
        if rng.random() < 0.2:
            continue
        p, q = roll((*tear[i], 0.075)), roll((*tear[j], 0.075))
        inn = roll((2 * tear[i][0] - nor[i][0], 2 * tear[i][1] - nor[i][1], 0.075)) - p
        a = tear[i][0] / RM
        it.append((p, q - p, inn, (math.sin(a), 0, math.cos(a)), (q - p).length * rng.uniform(1.1, 1.9), rng.uniform(0.3, 0.75), rng.uniform(0.25, 0.95)))
    petals(v, it)
    for sg in (-1, 1):
        ks = [k for k in edge if k[1] == sg and abs(k[0]) < deg(120)]
        ks.sort()
        it = []
        for k in ks[::3]:
            p = roll((k[0], edge[k] - sg * 0.14, dent(k[0], edge[k] - sg * 0.14, 0.076)))
            a = k[0] / RM
            e = Vector((math.cos(a), 0, -math.sin(a)))
            it.append((p, e, (0, sg, 0), (math.sin(a), 0, math.cos(a)), rng.uniform(0.4, 0.95), rng.uniform(0.42, 0.85), rng.uniform(-0.8, 0.9)))
        petals(v, it, BARE)

    # frames and stringers
    def in_tear(a, y, g=0.0):
        return kit.inside((a * RM, y), tear)
    fy = linspace(-6.72, 6.72, 15)
    for y in fy:
        run = []
        for a in linspace(rad(-104), rad(104), 31):
            if in_tear(a, y):
                if len(run) > 1:
                    frame_ring(v, run, 0.112, up=Vector((0, y, ZA)), close=True)
                run = []
                continue
            run.append(Vector((RI * math.sin(a), y, ZA + RI * math.cos(a))))
        if len(run) > 1:
            frame_ring(v, run, 0.112, up=Vector((0, y, ZA)), close=abs(y) > 5.5 or len(run) < 31)
    for a_ in range(-96, 97, 12):
        a = rad(a_)
        r = RI + 0.082
        cut = [-6.7 - rng.uniform(-0.2, 0.75)]
        ins = [y for y in linspace(-2.5, 5.0, 61) if in_tear(a, y)]
        if ins:
            cut += [ins[0] + rng.uniform(0, 0.5), ins[-1] - rng.uniform(0, 0.4)]
        cut.append(6.7 + rng.uniform(-0.2, 0.75))
        for y0, y1 in zip(cut[::2], cut[1::2]):
            v.bar((r * math.sin(a), y0, ZA + r * math.cos(a)), (r * math.sin(a), y1, ZA + r * math.cos(a)), 0.03, 0.045, "metal_green", up=(math.sin(a), 0, math.cos(a)))
    for y, sg, L, k in ((fy[7], 1, 1.8, 0.5), (fy[9], -1, 1.6, -0.7), (fy[10], 1, 1.4, 0.9), (fy[8], -1, 1.2, 0.6)):       # frames broken in the tear
        ins = [a for a in linspace(rad(-70), rad(100), 171) if in_tear(a, y)]
        a = ins[0] - rad(8) if sg > 0 else ins[-1] + rad(8)
        p = Vector(((RI + 0.056) * math.sin(a), y, ZA + (RI + 0.056) * math.cos(a)))
        t = Vector((math.cos(a), 0, -math.sin(a))) * sg
        n = Vector((math.sin(a), 0, math.cos(a)))
        v.sweep([(-0.02, -0.06), (0.02, -0.06), (0.02, 0.06), (-0.02, 0.06)], [p, p + t * L * 0.5 + n * 0.02, p + t * L * 0.85 + n * 0.35 * k + Vector((0, 0.1, 0)), p + t * L + n * 0.8 * k + Vector((0, 0.2, 0))], "metal_green", up=n, wear=0.6)
    # lining of the hold: what the wheels run on
    n = 44
    A = linspace(rad(180 - 82), rad(180 + 82), n + 1)
    ys = linspace(-6.8, 6.8, 17)
    jut = lambda i, f: 0.18 * math.sin(i * f + (1 if f > 2 else 0)) * kit.smooth(BELLY, BELLY + 12, abs(math.degrees(A[i]) - 180))
    dead = {(0, 1), (0, 4), (10, 2), (10, 6), (1, 7), (9, 0), (0, 6), (10, 3)}
    tone = {}
    with v.part():
        for i in range(n):
            for j in range(16):
                key = (i // 4, j // 2)
                if key in dead:
                    continue
                v._b = tone.setdefault(key, rng.random())
                f = [(A[i], ys[j] + (jut(i, 1.7) if j == 0 else 0)), (A[i + 1], ys[j] + (jut(i + 1, 1.7) if j == 0 else 0)), (A[i + 1], ys[j + 1] + (jut(i + 1, 2.3) if j == 15 else 0)), (A[i], ys[j + 1] + (jut(i, 2.3) if j == 15 else 0))]
                mid = abs((A[i] + A[i + 1]) / 2 - math.pi)
                m = "metal_plate" if mid < rad(27) else ("metal_grey" if tone[key] < 0.12 else "metal_green")
                P = [Vector((RI * math.sin(a), y, ZA + RI * math.cos(a))) for a, y in f]
                o = Vector((0, 0, ZA)) - Vector(((P[0].x + P[2].x) / 2, 0, (P[0].z + P[2].z) / 2))
                v.face(P, m, [(a * RI, y) for a, y in f], smooth=True, out=o)
                if j in (0, 1, 14, 15):
                    v.face([p - o.normalized() * 0.008 for p in P], "metal_green", [(a * RI, y) for a, y in f], smooth=True, out=-o, dirt=0.6)
    for a in (rad(180 - 27), rad(180 + 27)):
        with v.part(b=0.5):
            for y0, y1 in zip(ys, ys[1:]):
                q = [(RI - 0.004) * math.sin(a), (RI - 0.004) * math.cos(a)]
                d = 0.02
                v.face([Vector((q[0] + sx * d, y, ZA + q[1])) for sx, y in ((-1, y0), (1, y0), (1, y1), (-1, y1))], "metal_dark_rust", out=(0, 0, 1), smooth=True)
    def end(k, sg):                 # the crown is torn further back than the floor
        a = (360.0 * k / 96 + 180) % 360 - 180          # degrees from the top
        n = kit.fbm((rad(a) * RM * 0.55, sg * 7.0, 1.3), 1.0, 3, 4) * 2 - 1
        return sg * lerp(min(6.8, 6.72 + 0.75 * n), 6.8, kit.smooth(80, 100, abs(a)))
    ride.round_shell(c, RI, RO, ZA, linspace(-6.8, 6.8, 13), 96, tear, 26, (3, 11), 0.55, trim=end)
    for sg in (-1, 1):
        at = lambda a: Vector((RI * math.sin(a), sg * 6.8, ZA + RI * math.cos(a)))
        q = tongue(v, c, [at(a) for a in A if abs(math.degrees(a) - 180) < BELLY + 0.2], [at(rad(180 + 3.75 * k)) for k in range(-11, 12)], (0, sg, 0), seed=3 + sg)
        print("RIDE plane_body sheet", sg, q)
    # oxygen: for those who still need it
    for y, a, L in ((-5.6, -22, 0.95), (-4.7, 18, 0.8), (-3.7, -16, 1.05), (-2.8, 20, 0.7), (4.9, -24, 0.9), (5.8, 14, 1.0), (-0.5, -34, 0.85)):
        p = Vector((RI * math.sin(rad(a)), y, ZA + RI * math.cos(rad(a)) + 0.03))
        v.box(0.26, 0.2, 0.05, tuple(p), "plastic_white", c=0.012)
        q = p + Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.1, 0.1), -L))
        v.tube([p, p.lerp(q, 0.5) + Vector((0.05, 0, 0.1)), q], 0.008, 4, "plastic_white", caps=False)
        with v.at(*q, rx=rng.uniform(-20, 20)):
            v.lathe([(0.03, 0.0), (0.055, -0.03), (0.062, -0.1), (0.05, -0.1), (0.02, -0.02)], 8, "plastic_orange")
    # letters and the bird
    def lay(name, a0, a1, y0, y1, na=4, ny=12):
        with v.warp(roll), v.part():
            for i in range(na):
                for j in range(ny):
                    x0, x1 = lerp(deg(a0), deg(a1), i / na), lerp(deg(a0), deg(a1), (i + 1) / na)
                    p0, p1 = lerp(y0, y1, j / ny), lerp(y0, y1, (j + 1) / ny)
                    f = [(x, y, 0.08 + 0.018 * (kit.fbm((x * 0.7, y * 0.7, 2), 1.0, 2, 9) * 2 - 1) + 0.012) for x, y in ((x0, p0), (x1, p0), (x1, p1), (x0, p1))]
                    right = a0 > 0          # right side of the plane: the text runs from the tail to the nose, on the left the other way
                    uv = [(b / ny if right else 1 - b / ny, 1 - a / na if right else a / na) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
                    v.face(f, "sign_" + name, uv, smooth=True, out=(0, 0, 1))
    lay("airline", -54, -40, -4.4, 3.0)
    lay("vulture", 24, 54, -5.6, -3.9, 5, 5)
    # stubs of the wings
    for sg in (-1, 1):
        wing_root(v, c, sg, rng)
    # seams of the skin
    for y in (-4.2, -1.4, 4.2):
        with v.warp(roll), v.part(b=0.5):
            xs = linspace(deg(-140), deg(140), 41)
            for a, b in zip(xs, xs[1:]):
                if kit.inside((a, y), tear) or kit.inside((b, y), tear):
                    continue
                h = lambda x: 0.085 + 0.018 * (kit.fbm((x * 0.7, y * 0.7, 2), 1.0, 2, 9) * 2 - 1)
                v.face([(a, y - 0.012, h(a)), (b, y - 0.012, h(b)), (b, y + 0.012, h(b)), (a, y + 0.012, h(a))], "metal_dark_rust", smooth=True, out=(0, 0, 1), dirt=0.6)
    # passengers' things
    for x, y, r, lay_ in ((4.35, -4.9, 40, 0), (4.5, -3.9, 10, 84), (-4.3, 5.6, 200, 0)):
        with vc.at(x, y, 0.02 if not lay_ else 0.3, rz=r, ry=lay_):
            seat(v, c if not lay_ else None)
    for x, y, r, m in ((4.1, 5.1, 20, "planks_dark"), (4.6, 4.5, 75, "metal_red"), (-4.4, -5.0, -30, "metal_blue"), (-4.0, 4.6, 10, "fabric")):
        with v.at(x, y, 0, rz=r, rx=0 if m != "metal_red" else 88):
            suitcase(v, rng.uniform(0.55, 0.75), 0.2, rng.uniform(0.38, 0.5), m)
    for k in range(10):
        a = rng.uniform(-0.5, 0.5)
        v.stain((RI * math.sin(a), rng.uniform(-6.5, 6.5), ZA - RI * math.cos(a)), (0.9, 1.3, 0.5), rng.uniform(0.1, 0.35))
    for y in (-6.8, 6.8):
        v.stain((0, y, ZA), (4, 0.9, 4), 0.3)
    return s


FOIL = [(0.0, 0.0), (0.03, 0.42), (0.12, 0.78), (0.3, 1.0), (0.55, 0.82), (0.8, 0.42), (1.0, 0.03), (1.0, -0.03), (0.8, -0.22), (0.5, -0.42), (0.25, -0.5), (0.08, -0.4), (0.02, -0.22)]


def foil(le, chord, th):
    """Wing section as (distance behind the leading edge, height)."""
    return [(le - chord * a, th * b) for a, b in FOIL]


def loft(g, secs, mat, caps=(True, True), wear=0.1, out=None):
    """Surface over sections that are lists of points."""
    n = len(secs[0])
    acc = [0.0]
    for a, b in zip(secs, secs[1:]):
        acc.append(acc[-1] + (a[0] - b[0]).length)
    u = [0.0]
    for k in range(n):
        u.append(u[-1] + (secs[0][(k + 1) % n] - secs[0][k]).length)
    with g.part():
        for i, (a, b) in enumerate(zip(secs, secs[1:])):
            ca, cb = sum(a, Vector()) / n, sum(b, Vector()) / n
            for k in range(n):
                q = (k + 1) % n
                f = [a[k], a[q], b[q], b[k]]
                m = mat(i, k) if callable(mat) else mat
                nn = kit.newell(f)
                d = (f[0] + f[2]) / 2 - (ca + cb) / 2
                if nn.dot(d) < 0 and abs(nn.normalized().dot(d.normalized())) < 1e-3:
                    d = nn
                g.face(f, m, [(u[k], acc[i]), (u[k + 1], acc[i]), (u[k + 1], acc[i + 1]), (u[k], acc[i + 1])], smooth=True, out=d, wear=0.6 if k in (0, 12, 6) else wear)
        for sec, d, on in ((secs[0], secs[0][0] - secs[1][0], caps[0]), (secs[-1], secs[-1][0] - secs[-2][0], caps[1])):
            if on:
                g.face(sec, mat(0, 3) if callable(mat) else mat, out=d, wear=0.5)


def wing_root(v, c, sg, rng):
    """Stump of a wing on the side of the hull."""
    y0, ch, th, z = 3.1, 4.6, 0.42, 1.55
    secs = []
    for i, x in enumerate((2.85, 3.3, 3.85, 4.35)):
        q = foil(y0 - 0.12 * i, ch - 0.12 * i, th)
        secs.append([Vector((sg * (x + (rng.uniform(-0.28, 0.3) if i == 3 else 0.0)), y, z + h - 0.05 * i)) for y, h in q])
    loft(v, secs, lambda i, k: RED if i == 2 and k < 6 else BARE, (False, False))
    inn = [[p + (Vector((sg * 3.0, y0 - ch / 2, z)) - p) * 0.02 for p in r] for r in secs[1:]]
    loft_in(v, inn)
    for f, w in ((0.24, 0.2), (0.62, 0.16)):          # spars
        y = y0 - ch * f
        L = rng.uniform(4.75, 5.05)
        v.ibeam((sg * 3.0, y, z + 0.05), (sg * L, y + rng.uniform(-0.1, 0.1), z - rng.uniform(0.0, 0.2)), 0.12, th * 1.2, 0.02, 0.025, "metal_green", up=(0, 0, 1))
    for k in range(5):
        y = y0 - ch * rng.uniform(0.1, 0.9)
        v.tube([(sg * 2.86, y, z + 0.03), (sg * 4.5, y + rng.uniform(-0.1, 0.1), z), (sg * rng.uniform(4.6, 4.95), y + rng.uniform(-0.3, 0.3), z - rng.uniform(0.1, 0.6))], 0.018, 5, ("rubber", "metal_dark_rust", "steel")[k % 3])
    c.box(1.5, ch - 0.3, 0.42, (sg * 3.7, y0 - ch / 2, z + 0.02))


def loft_in(v, secs):
    """Inside of a torn wing."""
    n = len(secs[0])
    with v.part():
        for a, b in zip(secs, secs[1:]):
            for k in range(n):
                q = (k + 1) % n
                v.face([a[k], b[k], b[q], a[q]], "metal_green", smooth=True, out=(sum(a, Vector()) / n) - (a[k] + b[q]) / 2, dirt=0.5)


# ------------------------------------------------------------------------------------------------- nose

NOSE = [(0.0, 3.36, -3.36, 3.36), (1.5, 3.36, -3.36, 3.36), (3.0, 3.35, -3.35, 3.33), (3.75, 3.22, -3.31, 3.26), (4.35, 2.62, -3.25, 3.16), (4.95, 1.98, -3.15, 3.02), (5.7, 1.62, -2.98, 2.8), (6.5, 1.24, -2.73, 2.48),
        (7.3, 0.8, -2.38, 2.06), (8.0, 0.36, -2.0, 1.6), (8.6, -0.1, -1.58, 1.08), (9.0, -0.5, -1.2, 0.58), (9.15, -0.84, -0.88, 0.03)]


def nose():
    s = kit.Structure("plane_nose", seed=221, reach=2.6, rise=0.45)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    n = 48
    # lies nose down, a little on its side, ploughed in
    tilt = kit.Matrix.Translation((0.1, -4.35, RI - 0.03)) @ kit.mat_rot(-4.0, 9.0, 0.0)
    ys = [0.0, 0.5, 1.2, 2.0, 2.8, 3.4, 3.75, 4.05, 4.35, 4.65, 4.95, 5.4, 6.0, 6.6, 7.2, 7.8, 8.3, 8.7, 8.95, 9.1]
    jag = [0.55 * (kit.fbm((k * 0.45, 3, 1), 1.0, 2, 4) * 2 - 1) + rng.uniform(-0.18, 0.18) for k in range(n)]
    deg = lambda k: (360.0 * (k + 0.5) / n + 180) % 360 - 180
    jag = [j * (1 - kit.smooth(108, 126, abs(deg(k - 0.5)))) for k, j in enumerate(jag)]

    def paint(i, k):
        a = abs(deg(k))
        y = ys[i]
        if 3.75 <= y < 4.95 and a < 84:
            return "metal_grey"
        if 4.95 <= y < 7.8 and a < 23:
            return "iron_dark"                 # against the glare
        if y >= 7.8:
            return RED
        return TOP if a < 57 else (RED if a < 92 else BARE)
    with vc.at(m=tilt):
        rows = [ring(NOSE, y, n, 0.0, jag if not i else None) for i, y in enumerate(ys)]
        skin(v, rows, paint)
        tip = sum(rows[-1], Vector()) / n + Vector((0, 0.03, 0))
        with v.part(b=0.45):
            for k in range(n):
                v.face([rows[-1][k], rows[-1][(k + 1) % n], tip], RED, smooth=True, out=(0, 1, 0))
        inn = [ring(NOSE, y, n, 0.012, jag if not i else None) for i, y in enumerate(ys[:5])]
        skin(v, inn, "metal_green", -1, dirt=0.7)
        with v.part():
            for k in range(n):
                q = (k + 1) % n
                v.face([rows[0][k], rows[0][q], inn[0][q], inn[0][k]], "steel", out=(0, -1, 0), wear=1.0)
        # collision: hull, room behind the cockpit
        m = 32
        jc = jag_col(jag, m)
        co = [ring(NOSE, y, m, 0.0, None if y else jc) for y in (0.0, 1.5, 3.0, 3.75, 4.95, 6.0, 7.2, 8.3, 8.95)]
        skin(c, co, "steel")
        c.face(co[-1], "steel", out=(0, 1, 0))
        ci = [ring(NOSE, y, m, 0.16, None if y else jc) for y in (0.0, 1.3, 2.55)]
        skin(c, ci, "steel", -1)
        c.face(ci[-1], "steel", out=(0, -1, 0))
        for k in range(m):
            q = (k + 1) % m
            c.face([co[0][k], co[0][q], ci[0][q], ci[0][k]], "steel", out=(0, -1, 0))
        # inside: lining, frames, bulkhead with the cockpit door
        lin = [ring(NOSE, y, n, 0.16) for y in (0.05, 0.9, 1.75, 2.55)]
        skin(v, lin, lambda i, k: "metal_plate" if abs(abs(deg(k)) - 180) < 27 else "metal_green", -1, skip=lambda i, k: abs(deg(k)) < 100)
        for y in (0.3, 1.2, 2.1):
            frame_ring(v, [p for k, p in enumerate(ring(NOSE, y, n, 0.16) * 2) if n * 0.71 < k < n * 1.3], 0.14)
        for a in range(-96, 97, 16):
            p = Vector((3.24 * math.sin(rad(a)), 0, 3.24 * math.cos(rad(a))))
            v.bar(p + Vector((0, -rng.uniform(-0.2, 0.6), 0)), p + Vector((0, 2.5, 0)), 0.03, 0.045, "metal_green", up=p)
        d = [(-0.5, -1.95), (0.5, -1.95), (0.5, 0.1), (-0.5, 0.1)]
        O = [(3.2 * math.cos(kit.TAU * k / 40), 3.2 * math.sin(kit.TAU * k / 40)) for k in range(40)]
        with v.at(0, 2.56, 0, rx=90):
            v.region(O, [d], "metal_green", 0.7, z=0.0, grain=(0, 1, 0))
        with v.at(0, 2.56, -1.95, rz=180):
            v.box(1.0, 0.03, 2.05, (0, -0.03, 0), "metal_grey", base=True, step=0.8)
            v.box(1.14, 0.05, 0.07, (0, 0.01, 2.08), "metal_dark_rust")
            for x in (-0.535, 0.535):
                v.box(0.07, 0.05, 2.1, (x, 0.01, 0), "metal_dark_rust", base=True)
            v.sign("occupied", 0.42, 0.18, -0.01, 1.42, nx=1)
            v.ball(0.03, (0.38, 0.02, 1.0), 8, 5, "chrome")
        # cockpit windows
        panes = [(-80, -58, 0), (-54, -31, 1), (-28, -2, 0), (2, 28, 2), (31, 54, 0), (58, 80, 0)]
        for a0, a1, st in panes:
            y0, y1 = 3.88, 4.82
            if abs(a0) + abs(a1) > 110:
                y0, y1 = 3.86, 4.6
            na, ny = 3, 4
            G = []
            for j in range(ny + 1):
                zt, zb, w = curve_at(NOSE, lerp(y0, y1, j / ny))
                zc, h = (zt + zb) / 2, (zt - zb) / 2
                r = []
                for i in range(na + 1):
                    a = rad(lerp(a0, a1, i / na))
                    nn = Vector((math.sin(a), 0.35, math.cos(a))).normalized()
                    r.append(Vector((w * math.sin(a), lerp(y0, y1, j / ny), zc + h * math.cos(a))) + nn * 0.014)
                G.append(r)
            with v.part():
                for j in range(ny):
                    for i in range(na):
                        if st == 1 and (i, j) in ((1, 1), (1, 2), (2, 2)):
                            v.face([G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]], "iron_dark", smooth=True, out=(0, 0.3, 1), dirt=0.3)
                            continue
                        v.face([G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]], "glass_dark" if st != 2 else "glass_dirty", smooth=True, out=(math.sin(rad(a0 + 10)), 0.4, math.cos(rad(a0 + 10))))
            edge = [G[0][i] for i in range(na + 1)] + [G[j][na] for j in range(1, ny + 1)] + [G[ny][i] for i in range(na - 1, -1, -1)] + [G[j][0] for j in range(ny - 1, 0, -1)]
            v.tube(edge, 0.022, 4, "metal_dark_rust", closed=True)
        for a, y in ((-76, 2.6), (76, 2.6)):         # last cabin window each side
            zt, zb, w = curve_at(NOSE, y)
            with v.facing((w * math.sin(rad(a)) * 1.002, y, 3.36 * math.cos(rad(a))), (1 if a > 0 else -1, 0), tilt=14):
                v.plate([(x, z) for x, z in kit.rrect(-0.25, -0.32, 0.25, 0.32, 0.13, 2)], 0.02, "glass_dark") if False else None
                with v.at(rx=90):
                    v.plate(kit.rrect(-0.31, -0.38, 0.31, 0.38, 0.16, 2), 0.02, "steel", z=-0.02)
                    v.plate(kit.rrect(-0.25, -0.32, 0.25, 0.32, 0.13, 2), 0.03, "glass_dark", z=-0.035)
        # aerial, pitot tubes, hatch
        v.tube([(0, 1.4, 3.34), (0, 1.15, 3.9)], 0.03, 6, "metal_grey", radii=[0.045, 0.02])
        v.cable((0, 1.15, 3.88), (0.3, -0.6, 3.36), 0.12, 0.008, 5, 4, "iron_dark")
        for x in (-1, 1):
            zt, zb, w = curve_at(NOSE, 7.0)
            v.tube([(x * w * 0.9, 7.0, -0.9), (x * (w * 0.9 + 0.22), 7.15, -0.95), (x * (w * 0.9 + 0.24), 7.7, -0.96)], 0.022, 6, "steel")
        it = []
        for k in range(0, n, 3):
            a = kit.TAU * k / n
            if abs(deg(k)) > 125 or rng.random() < 0.2:
                continue
            it.append((rows[0][k], (math.cos(a), 0, -math.sin(a)), (0, -1, 0), (math.sin(a), 0, math.cos(a)), rng.uniform(0.4, 0.95), rng.uniform(0.3, 0.75), rng.uniform(-0.8, 0.9)))
        petals(v, it, BARE)
        for y in (1.75, 5.4, 6.8):
            r = ring(NOSE, y, n, -0.005)
            r2 = ring(NOSE, y + 0.024, n, -0.005)
            with v.part(b=0.5):
                for k in range(n):
                    if abs(deg(k)) < 125:
                        v.face([r[k], r[(k + 1) % n], r2[(k + 1) % n], r2[k]], "metal_dark_rust", smooth=True, out=(r[k].x, 0, r[k].z + 0.5), dirt=0.6)
    print("RIDE plane_nose sheet", mouth(v, c, NOSE, tilt, 0.05, n, 32, L=3.2, drop=0.17, seed=5, marks=None))
    # loose bits, sunk in a little
    for x, y, r, lay_ in ((3.7, -5.0, 150, 86), (-3.7, -5.3, 30, 0)):
        with vc.at(x, y, 0.2 if lay_ else -0.08, rz=r, rx=-lay_):
            seat(v, None if lay_ else c)
    for k in range(6):
        v.stain((rng.uniform(-2.5, 2.5), rng.uniform(1, 5), rng.uniform(0, 0.8)), (0.9, 0.9, 0.5), rng.uniform(0.2, 0.45))
    return s


# ------------------------------------------------------------------------------------------------- tail

TAIL = [(0.0, 3.36, -3.36, 3.36), (1.3, 3.34, -3.28, 3.31), (2.7, 3.26, -2.96, 3.1), (4.1, 3.12, -2.42, 2.78), (5.5, 2.93, -1.78, 2.38), (6.9, 2.68, -1.1, 1.94), (8.3, 2.38, -0.42, 1.48), (9.6, 2.06, 0.2, 1.02), (10.6, 1.78, 0.68, 0.6), (11.1, 1.52, 1.0, 0.27)]


def tail():
    s = kit.Structure("plane_tail", seed=231, reach=2.8, rise=0.45)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    n = 48
    # stations run from the torn front backwards, so turn the piece round: y' -> 5.4 - y
    M = kit.Matrix.Translation((0.0, 5.3, RI + 0.01)) @ kit.mat_rot(0, 0, 180) @ kit.mat_rot(-2.0, 7.0, 0)
    ys = [0.0, 0.5, 1.3, 2.2, 3.2, 4.2, 5.2, 6.2, 7.2, 8.2, 9.1, 9.9, 10.6, 11.0]
    jag = [0.6 * (kit.fbm((k * 0.45, 8, 1), 1.0, 2, 14) * 2 - 1) + rng.uniform(-0.2, 0.2) for k in range(n)]
    deg = lambda k: (360.0 * (k + 0.5) / n + 180) % 360 - 180
    jag = [j * (1 - kit.smooth(108, 126, abs(deg(k - 0.5)))) for k, j in enumerate(jag)]

    def paint(i, k):
        a = abs(deg(k))
        return TOP if a < 57 else (RED if a < 92 and ys[i] < 8.2 else BARE)
    with vc.at(m=M):
        rows = [ring(TAIL, y, n, 0.0, jag if not i else None) for i, y in enumerate(ys)]
        skin(v, rows, paint)
        v.face(rows[-1], BARE, out=(0, 1, 0), wear=0.4)
        inn = [ring(TAIL, y, n, 0.012, jag if not i else None) for i, y in enumerate(ys[:7])]
        skin(v, inn, "metal_green", -1, dirt=0.7)
        with v.part():
            for k in range(n):
                q = (k + 1) % n
                v.face([rows[0][k], rows[0][q], inn[0][q], inn[0][k]], "steel", out=(0, -1, 0), wear=1.0)
        m = 32
        jc = jag_col(jag, m)
        co = [ring(TAIL, y, m, 0.0, None if y else jc) for y in (0.0, 1.3, 2.7, 4.1, 5.5, 7.0, 8.5, 10.0, 11.0)]
        skin(c, co, "steel")
        c.face(co[-1], "steel", out=(0, 1, 0))
        ci = [ring(TAIL, y, m, 0.16, None if y else jc) for y in (0.0, 1.3, 2.6, 4.0)]
        skin(c, ci, "steel", -1)
        c.face(ci[-1], "steel", out=(0, -1, 0))
        for k in range(m):
            q = (k + 1) % m
            c.face([co[0][k], co[0][q], ci[0][q], ci[0][k]], "steel", out=(0, -1, 0))
        lin = [ring(TAIL, y, n, 0.16) for y in (0.05, 1.0, 2.0, 3.0, 4.0)]
        skin(v, lin, lambda i, k: "metal_plate" if abs(abs(deg(k)) - 180) < 27 else "metal_green", -1, skip=lambda i, k: abs(deg(k)) < 100 or (i, k // 4) in ((0, 3), (2, 7)))
        for y in (0.35, 1.3, 2.25, 3.2):
            frame_ring(v, [p for k, p in enumerate(ring(TAIL, y, n, 0.16) * 2) if n * 0.71 < k < n * 1.3], 0.14)
        for a in range(-96, 97, 16):
            f = lambda y: (lambda z: Vector((z[2] * 0.965 * math.sin(rad(a)), y, (z[0] + z[1]) / 2 + (z[0] - z[1]) / 2 * 0.965 * math.cos(rad(a)))))(curve_at(TAIL, y))
            pts = [f(y) for y in (0.0, 2.0, 4.0)]
            pts[0].y = -rng.uniform(-0.2, 0.6)
            for p, q in zip(pts, pts[1:]):
                v.bar(p, q, 0.03, 0.045, "metal_green", up=(math.sin(rad(a)), 0, math.cos(rad(a))), caps=False)
        # pressure dome, two seats left on their rails in front of it
        z = curve_at(TAIL, 4.0)
        cz, rr = (z[0] + z[1]) / 2, (z[0] - z[1]) / 2 - 0.05
        with v.at(0, 4.0, cz, rx=90):
            v.lathe([(rr * t, 0.9 * (t * t - 1)) for t in (1.0, 0.86, 0.68, 0.48, 0.26, 0.0015)], 28, "metal_green", smooth=True)
        # fin with rudder
        def plane(y0, z0, y1, z1, c0, c1, t0, t1, rowsn=5):
            out = []
            for i in range(rowsn + 1):
                t = i / rowsn
                le, zz, ch, th = lerp(y0, y1, t), lerp(z0, z1, t), lerp(c0, c1, t), lerp(t0, t1, t)
                out.append([Vector((h * 0.75 if h > 0 else h * 1.5, le + (le - y), zz)) for y, h in foil(le, ch, th)])
            return out
        F = plane(6.1, 2.35, 9.5, 7.1, 3.5, 1.7, 0.24, 0.12)
        cap = lambda i, k: RED if i in (1, 4) else TOP
        loft(v, F, cap, (False, True))
        te = lambda z_: 9.6 + (z_ - 2.35) * 0.337
        R_ = [[Vector((x * 0.8, y, zz)) for x, y, zz in ((0.11, le, zq), (0.02, le + ch, zq), (-0.02, le + ch, zq), (-0.11, le, zq))] for le, zq, ch in ((te(2.13) + 0.05, 2.13, 1.3), (te(4.0) + 0.05, 4.0, 1.12), (te(5.75) + 0.07, 5.75, 0.9))]
        loft(v, R_, TOP, (True, True))
        for z_ in (2.9, 4.4):
            y_ = te(z_)
            v.box(0.2, 0.3, 0.1, (0, y_ + 0.03, z_), "metal_dark_rust", c=0.02)
        c.sweep([(-0.1, -0.1), (0.1, -0.1), (0.1, 0.1), (-0.1, 0.1)], [(0, 6.3, 2.4), (0, 9.5, 7.0)])
        with c.part():
            q = [(6.2, 2.2), (11.0, 1.7), (11.6, 5.6), (11.2, 7.1), (9.5, 7.1)]
            for sg in (-1, 1):
                c.face([(sg * 0.13, y, z_) for y, z_ in q], out=(sg, 0, 0))
            for a, b in zip(q, q[1:] + q[:1]):
                c.face([(-0.13, *a), (0.13, *a), (0.13, *b), (-0.13, *b)])
        for sg in (-1, 1):
            half = [(a, b * 0.75) for a, b in FOIL[:7]] if sg > 0 else [(0.0, 0.0)] + [(a, -b * 1.5) for a, b in reversed(FOIL[7:])]

            def bulge(y, z_):                 # half thickness of the fin there
                t = (z_ - 2.35) / 4.75
                a = clamp((y - lerp(6.1, 9.5, t)) / lerp(3.5, 1.7, t))
                for (a0, b0), (a1, b1) in zip(half, half[1:]):
                    if a <= a1:
                        return lerp(b0, b1, (a - a0) / (a1 - a0)) * lerp(0.24, 0.12, t)
                return 0.0
            with v.facing((0, 9.05, 4.55), (sg, 0)):
                v.sign("vulture", 1.75, 1.75, 0.014, -0.87, nx=8, nz=3, bend=lambda u, w: bulge(9.05 - sg * 1.75 * (0.5 - u), 4.55 - 0.87 + 1.75 * w))
        # tail planes: one still straight, one hanging
        def stab(sg, droop, span, torn):
            out = []
            N_ = 4
            for i in range(N_ + 1):
                t = i / N_
                x = 0.75 + span * t
                le = 7.6 + 1.0 * t
                ch, th = lerp(2.7, 1.5, t), lerp(0.2, 0.1, t)
                z_ = 1.35 + 0.1 * t - droop * max(0.0, t - 0.2) ** 1.5
                out.append([Vector((sg * (x + (rng.uniform(-0.3, 0.25) if torn and i == N_ else 0)), le + (le - y), z_ + h)) for y, h in foil(le, ch, th)])
            loft(v, out, lambda i, k: RED if i == 3 else BARE, (False, not torn))
            if torn:
                inn = [[p + (sum(r, Vector()) / len(r) - p) * 0.05 for p in r] for r in out[-3:]]
                loft_in(v, inn)
                v.face(inn[0], "metal_green", out=(sg, 0, 0), dirt=0.5)
            P = [(sg * (0.75 + span * t), 7.6 + t, 1.35 + 0.1 * t - droop * max(0.0, t - 0.2) ** 1.5) for t in (0, 0.33, 0.66, 1.0)]
            for (x0, a0, z0), (x1, a1, z1), c0, c1 in zip(P, P[1:], (2.7, 2.3, 1.9), (2.3, 1.9, 1.5)):
                with c.part():
                    T_ = [Vector((x0, a0, z0 + 0.12)), Vector((x1, a1, z1 + 0.1)), Vector((x1, a1 + c1, z1 + 0.03)), Vector((x0, a0 + c0, z0 + 0.03))]
                    B_ = [p - Vector((0, 0, 0.18)) for p in T_]
                    c.face(T_, out=(0, 0, 1))
                    c.face(B_, out=(0, 0, -1))
                    for i in range(4):
                        j = (i + 1) % 4
                        c.face([T_[i], T_[j], B_[j], B_[i]])
        stab(1, 0.0, 3.0, False)
        stab(-1, 2.3, 2.75, True)
        # name of the plane in the register
        for sg in (-1, 1):
            with v.part():
                for i in range(5):
                    for j in range(2):
                        f, uv = [], []
                        for a_, b_ in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                            y = 3.6 + 2.7 * a_ / 5
                            z = curve_at(TAIL, y)
                            a = rad(lerp(113, 96, b_ / 2))
                            f.append((sg * (z[2] + 0.014) * math.sin(a), y, (z[0] + z[1]) / 2 + ((z[0] - z[1]) / 2 + 0.014) * math.cos(a)))
                            uv.append(((1 - a_ / 5) if sg < 0 else a_ / 5, b_ / 2))
                        v.face(f, "sign_nope", uv, smooth=True, out=(sg, 0, 0))
        it = []
        for k in range(0, n, 3):
            a = kit.TAU * k / n
            if abs(deg(k)) > 125 or rng.random() < 0.2:
                continue
            it.append((rows[0][k], (math.cos(a), 0, -math.sin(a)), (0, -1, 0), (math.sin(a), 0, math.cos(a)), rng.uniform(0.4, 0.95), rng.uniform(0.3, 0.8), rng.uniform(-0.8, 0.9)))
        petals(v, it, BARE)
        for a, y0, L in ((-60, -0.2, 0.9), (30, -0.3, 1.2), (75, 0.0, 0.8), (-15, 0.0, 0.7)):          # cables
            p = Vector((3.32 * math.sin(rad(a)), y0 + 0.5, 3.32 * math.cos(rad(a))))
            v.tube([p, p + Vector((0, -0.55, -0.05)), p + Vector((0.1, -0.7, -L * 0.6)), p + Vector((0.05, -0.65, -L))], 0.02, 5, "rubber")
        for a, y in ((-74, 1.3), (-74, 2.6), (74, 1.3), (74, 2.6)):
            z = curve_at(TAIL, y)
            with v.facing((z[2] * math.sin(rad(a)) * 1.003, y, (z[0] + z[1]) / 2 + (z[0] - z[1]) / 2 * math.cos(rad(a))), (1 if a > 0 else -1, 0), tilt=15), v.at(rx=90):
                v.plate(kit.rrect(-0.31, -0.38, 0.31, 0.38, 0.16, 2), 0.02, "steel", z=-0.02)
                v.plate(kit.rrect(-0.25, -0.32, 0.25, 0.32, 0.13, 2), 0.03, "glass_dark", z=-0.035)
    print("RIDE plane_tail sheet", mouth(v, c, TAIL, M, 0.05, n, 32, L=3.2, drop=0.17, seed=8, marks=None))
    for k in range(6):
        v.stain((rng.uniform(-2.5, 2.5), rng.uniform(1, 5), rng.uniform(0, 0.8)), (0.9, 0.9, 0.5), rng.uniform(0.2, 0.45))
    return s


# ------------------------------------------------------------------------------------------------- wing

def wing():
    s = kit.Structure("plane_wing", seed=241, reach=2.2, rise=0.45)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    # span along Y, tip at -Y on the ground, leading edge toward +X; top surface nearly flat so that it can be driven on
    Y0, Y1, H = -6.2, 5.8, 2.5
    n = 25
    ys = linspace(Y0, Y1, n)
    ch = lambda y: lerp(2.7, 4.3, (y - Y0) / (Y1 - Y0))
    # a hint of a curve: flat at the tip, steady slope after 3 m
    k = 2 * H / (2 * (Y1 - Y0) - 3.0)

    def zt(y):
        d = y - Y0
        return (k * d * d / 6.0 if d < 3.0 else k * (d - 1.5)) + 0.0
    U = [-0.5, -0.47, -0.4, -0.27, -0.1, 0.1, 0.28, 0.4, 0.46, 0.49, 0.5]          # from the trailing to the leading edge
    crown = lambda u: -0.02 - 0.16 * max(0.0, u - 0.28) ** 2 / 0.0484 * 0.6 - 0.03 * max(0.0, -u - 0.1) ** 2 / 0.16      # height under the middle line
    th = lambda y, u: lerp(0.16, 0.5, (y - Y0) / (Y1 - Y0)) * (1 - (abs(u + 0.02) / 0.52) ** 3) + 0.02
    cx = lambda y: 0.12 * (y - Y0) / 12.0
    def T(y, u):
        return Vector((cx(y) + u * ch(y), y, zt(y) + crown(u) + 0.02 - 0.08 * (1 - kit.smooth(0, 1.0, y - Y0))))
    def B(y, u):
        return T(y, u) - Vector((0, 0, th(y, u)))
    jag = [rng.uniform(-0.45, 0.45) for _ in U]
    def Y(i, j):
        return ys[i] + (jag[j] if i == n - 1 else 0.0)
    ail = lambda i, j: j == 0 and i in range(3, 9) or (j <= 1 and i in (17, 18, 19))         # aileron and flap lost
    def paint(i, j):
        if j >= 8:
            return "rubber" if 2 < i < 20 else BARE
        return RED if i in (3, 4) else BARE
    for g in (v, c):
        with g.part(b=0.5):
            m = len(U) - 1
            for i in range(n - 1):
                for j in range(m):
                    if ail(i, j):
                        continue
                    q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                    uv = [(U[b] * ch(ys[a]), ys[a]) for a, b in q]
                    g.face([T(Y(a, b), U[b]) if g is v else T(ys[a], U[b]) for a, b in q], paint(i, j), uv, smooth=True, out=(0, 0, 1), wear=0.05)
                    g.face([B(Y(a, b), U[b]) if g is v else B(ys[a], U[b]) for a, b in q], BARE if i % 5 else "metal_dark_rust", uv, smooth=True, out=(0, 0, -1), dirt=0.8)
                    for (di, dj), (p_, r_) in (((0, -1), (3, 0)), ((0, 1), (1, 2)), ((-1, 0), (0, 1)), ((1, 0), (2, 3))):
                        ni, nj = i + di, j + dj
                        if 0 <= ni < n - 1 and 0 <= nj < m and not ail(ni, nj):
                            continue
                        if ni == n - 1 and g is v:
                            continue
                        a, b = q[p_], q[r_]
                        yy = (lambda t: Y(*t)) if g is v else (lambda t: ys[t[0]])
                        g.face([T(yy(a), U[a[1]]), B(yy(a), U[a[1]]), B(yy(b), U[b[1]]), T(yy(b), U[b[1]])], "metal_dark_rust" if ni != -1 else BARE, wear=0.7, out=(dj, di, 0))
    # inside of the root
    with v.part():
        for i in range(n - 3, n - 1):
            for j in range(len(U) - 1):
                q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                v.face([T(Y(a, b), U[b]) - Vector((0, 0, 0.012)) for a, b in q], "metal_green", smooth=True, out=(0, 0, -1), dirt=0.6)
                v.face([B(Y(a, b), U[b]) + Vector((0, 0, 0.012)) for a, b in q], "metal_green", smooth=True, out=(0, 0, 1), dirt=0.6)
        y = ys[n - 3]
        v.face([T(y, u) for u in U] + [B(y, u) for u in reversed(U)], "metal_green", out=(0, 1, 0), dirt=0.4)
    for u, w in ((0.2, 0.42), (-0.18, 0.36)):            # spars stick out
        a, b = T(ys[n - 3], u) - Vector((0, 0, 0.27)), T(Y1, u) - Vector((0, 0, 0.29))
        d = (b - a).normalized()
        v.ibeam(a, b + d * rng.uniform(0.5, 0.9), 0.14, w, 0.02, 0.025, "metal_green", up=(0, 0, 1))
        c.bar(a, b + d * 0.5, 0.14, w)
    for q in range(8):
        u = rng.uniform(-0.4, 0.42)
        p = T(Y1, u) - Vector((0, 0, 0.2))
        v.tube([p - Vector((0, 0.8, 0)), p, p + Vector((rng.uniform(-0.2, 0.2), rng.uniform(0.2, 0.5), -rng.uniform(0.0, 0.2))), p + Vector((rng.uniform(-0.3, 0.3), rng.uniform(0.3, 0.7), -rng.uniform(0.3, 1.1)))], rng.choice((0.014, 0.024)), 5, rng.choice(("rubber", "metal_dark_rust", "steel")))
    # joints and rivet lines on top
    for i in range(3, n - 1, 3):
        with v.part(b=0.5):
            for j in range(1, len(U) - 2):
                a, b = T(ys[i], U[j]), T(ys[i], U[j + 1])
                h, t = Vector((0, 0, 0.004)), Vector((0, 0.011, 0.002))
                v.face([a + h - t, b + h - t, b + h + t, a + h + t], "metal_dark_rust", smooth=True, out=(0, 0, 1), dirt=0.6)
    # registration painted across
    with v.part():
        yb, ye = -1.9, 3.1
        for i in range(8):
            for j in range(3):
                f, uv = [], []
                for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                    y, u = lerp(yb, ye, a / 8), lerp(0.26, -0.2, b / 3)
                    f.append(T(y, u) + Vector((0, 0, 0.007)))
                    uv.append((a / 8, b / 3))
                v.face(f, "sign_nope", uv, smooth=True, out=(0, 0, 1))
    # ---------- engine: it broke the fall
    ye = 3.0
    top = T(ye, 0.3)
    ax = Vector((top.x + 0.7, ye, 1.0))
    with vc.at(ax.x, ax.y, ax.z, rz=-90, rx=-6):             # local +Y = forward
        prof = [(0.004, -2.55), (0.44, -2.6), (0.5, -2.7), (0.72, -1.7), (0.84, -0.6), (0.88, 0.3), (0.9, 0.62), (0.84, 0.72), (0.76, 0.66), (0.79, 0.1)]
        with v.at(rx=-90):
            v.lathe(prof, 24, BARE, mats=["iron_dark", "iron_dark", BARE, BARE, RED, BARE, BARE, "metal_dark_rust", "metal_dark_rust"], wear=0.1)
            v.lathe([(0.004, 0.1), (0.78, 0.1)][::-1], 24, "iron_dark")
        with c.at(rx=-90):
            c.cyl(0.86, 3.3, (0, 0, -2.6), 12)
        for i in range(9):                              # cylinders of the radial engine
            a = kit.TAU * i / 9
            with v.at(0, 0.28, 0, ry=math.degrees(a)):
                v.lathe([(0.1, 0.2), (0.13, 0.26), (0.1, 0.32), (0.13, 0.38), (0.1, 0.44), (0.13, 0.5), (0.11, 0.62)], 7, "metal_dark_rust", wear=0.5)
        with v.at(rx=-90):
            v.lathe([(0.26, 0.1), (0.26, 0.42), (0.16, 0.6), (0.14, 0.78)], 14, "metal_grey")
            v.lathe([(0.17, 0.72), (0.17, 0.86), (0.12, 1.02), (0.004, 1.1)], 14, RED)
        for i, (a, bend) in enumerate(((20, 0.95), (140, 1.2), (262, 0.25))):          # bent propeller
            with v.at(0, 0.8, 0, ry=a):
                N_ = 6
                rowsP = []
                for q in range(N_ + 1):
                    t = q / N_
                    r = 0.12 + 1.42 * t
                    w = 0.11 + 0.09 * math.sin(math.pi * min(1, t * 1.15)) - (0.07 * t ** 6)
                    yb_ = -bend * max(0.0, t - 0.3) ** 1.6
                    tw = rad(38 - 26 * t)
                    dx, dy = w * math.cos(tw), w * math.sin(tw)
                    rowsP.append([Vector((-dx, yb_ - dy, r * (1 - 0.18 * bend * t))), Vector((0, yb_ + 0.02, r * (1 - 0.18 * bend * t))), Vector((dx, yb_ + dy, r * (1 - 0.18 * bend * t))), Vector((0, yb_ - 0.02, r * (1 - 0.18 * bend * t)))])
                loft(v, rowsP, lambda i_, k_: "metal_yellow_rust" if i_ == N_ - 1 else "metal_dark_rust", (True, True))
    # pylon between engine and wing
    for y in (ye - 0.55, ye + 0.55):
        a = Vector((ax.x - 0.5, y, ax.z + 0.45))
        v.bar(a, T(y, 0.12) - Vector((0, 0, 0.35)), 0.1, 0.3, "metal_green", up=(1, 0, 0))
        c.bar(a, T(y, 0.12) - Vector((0, 0, 0.35)), 0.12, 0.3, up=(1, 0, 0))
    # a wheel that came down on its own accord
    p = B(4.3, -0.25)
    v.tube([(p.x, 4.3, p.z + 0.1), (p.x - 0.1, 4.25, 0.5)], 0.06, 8, "steel")
    v.tube([(p.x + 0.7, 4.3, p.z + 0.1), (p.x - 0.08, 4.25, 0.75)], 0.035, 6, "metal_dark_rust")
    parts.tyre(v, 0.52, 0.32, (p.x - 0.12, 4.25, 0.5), (1, 0.05, 0.08), 18, rim="metal_grey")
    c.box(0.36, 1.0, 1.0, (p.x - 0.12, 4.25, 0.5))
    c.bar((p.x, 4.3, p.z + 0.1), (p.x - 0.1, 4.25, 0.5), 0.14, 0.14)
    v.stain((ax.x, ye, 0.0), (1.6, 1.8, 0.7), 0.6)
    for k_ in range(9):
        u, y = rng.uniform(-0.4, 0.3), rng.uniform(-5, 5)
        v.stain(T(y, u), (0.7, 1.0, 0.4), rng.uniform(0.08, 0.3))
    v.stain(T(ye, 0.1), (1.2, 1.2, 0.5), 0.4)
    return s


def BUILD(i):
    return {"plane_body": body, "plane_nose": nose, "plane_tail": tail, "plane_wing": wing}[i]()
