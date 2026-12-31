"""Dale behind his counter: two left slippers, odd socks, corduroys with turn-ups, the hem of his apron far up. He taps his right foot to
the music: node "tap", it turns about its heel. TAP=12 in the environment builds him with that foot raised, to look whether the sock still
hides the gap."""
import math
import os

from mathutils.bvhtree import BVHTree

import a51
import kit
import under as u
from kit import Matrix, Vector, clamp, lerp, rad

IDS = ["dale_feet"]
LONG, YB, PIV = 19.0, -9.5, 1.0             # length of a slipper, its back edge on the map, how far in front of that the heel turns
FEET = ((-7.0, 5.0), (7.0, -6.0))           # where they stand, toes a little outwards
SOLE, N = 0.95, 40
RAISED = float(os.environ.get("TAP", 0))
# a left slipper from above: (y, outer edge, inner edge), from the heel to the toes
PLAN = [(0.35, -1.35, 1.35), (1.2, -2.25, 2.2), (2.6, -2.8, 2.7), (4.5, -2.95, 2.75), (7.0, -2.9, 2.45), (9.5, -3.15, 2.5), (12.0, -3.45, 2.95), (14.2, -3.4, 3.3), (16.0, -2.85, 3.3), (17.5, -1.8, 2.9), (18.5, -0.5, 2.2)]
TIP = (0.9, LONG)
RIM = [(0.55, 5.5), (2.0, 5.0), (4.0, 4.5), (6.0, 4.7), (7.6, 5.6), (8.6, 6.4), (9.3, 6.75)]           # height of its upper edge over y
# the way up from the sole to the upper edge: over the toes (share of the distance, share of the toe box, share of the rest) and at the sides
TOES = [(-0.012, 0, 0), (-0.024, 0.30, 0), (-0.018, 0.60, 0), (0.012, 0.84, 0), (0.06, 0.97, 0.02), (0.13, 1, 0.09), (0.22, 1, 0.17), (0.33, 1, 0.27), (0.45, 1, 0.38), (0.58, 1, 0.51), (0.72, 1, 0.66), (0.86, 1, 0.82), (1, 1, 1)]
SIDES = [(-0.06, 0, 0), (-0.16, 0, 0.12), (-0.22, 0, 0.25), (-0.25, 0, 0.38), (-0.25, 0, 0.50), (-0.22, 0.02, 0.61), (-0.17, 0.06, 0.71), (-0.10, 0.14, 0.79), (-0.04, 0.26, 0.86), (0, 0.42, 0.91), (0, 0.60, 0.95), (0, 0.80, 0.98), (0, 1, 1)]
BOX = 2.75


def table(T, x):
    for (a, p), (b, q) in zip(T, T[1:]):
        if x <= b:
            return lerp(p, q, clamp((x - a) / (b - a)))
    return T[-1][1]


def closed(pts, n):
    """n places at equal distances on a smooth closed line through pts."""
    P = [Vector((p[0], p[1])) for p in pts]
    m, D = len(P), []
    for i in range(m):
        a, b, c, d = P[i - 1], P[i], P[(i + 1) % m], P[(i + 2) % m]
        for k in range(16):
            t = k / 16
            D.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    run = [0.0]
    for i in range(len(D)):
        run.append(run[-1] + (D[(i + 1) % len(D)] - D[i]).length)
    out, i = [], 0
    for k in range(n):
        s = run[-1] * k / n
        while run[i + 1] < s:
            i += 1
        out.append(D[i].lerp(D[(i + 1) % len(D)], (s - run[i]) / max(1e-9, run[i + 1] - run[i])))
    return out


def outward(P):
    """Which way is out at each point of a line that runs clockwise seen from above."""
    n = len(P)
    out = []
    for i in range(n):
        d = P[(i + 1) % n] - P[i - 1]
        out.append(Vector((-d.y, d.x)).normalized())
    return out


def mouth(p):
    """Place on the upper edge over a place on the sole."""
    cy, a, b, c = 6.4, 2.45, 2.85, 5.85
    if p.y <= cy:
        y = cy - c * (1 - max(0.0, p.y) / cy)
        x = math.copysign(a * clamp(1 - ((cy - y) / c) ** 2.6) ** (1 / 2.6), p.x) if p.y > 0.02 else 0.0
    else:
        t = math.atan2(p.y - cy, p.x - 0.15)
        x, y = a * math.cos(t), cy + b * math.sin(t)
    return Vector((x, y, table(RIM, y)))


class Last:
    """The shape of a slipper: S on the sole, M on the upper edge, P[row][column] in between."""

    def __init__(s, n=N, rows=None):
        s.S = closed([(0.0, 0.0)] + [(o, y) for y, o, _ in PLAN] + [TIP] + [(i, y) for y, _, i in reversed(PLAN)], n)
        s.O = outward(s.S)
        s.M = [mouth(p) for p in s.S]
        s.tip = max(range(n), key=lambda j: s.S[j].y)
        rows = rows or range(len(TOES))
        G = [[s.at(j, i) for j in range(n)] for i in range(len(TOES))]
        for _ in range(3):                                          # no dents where the sides turn into the toes
            G = [G[0]] + [[r_[j - 1] * 0.25 + r_[j] * 0.5 + r_[(j + 1) % n] * 0.25 for j in range(n)] if 2 < i < 12 else r_ for i, r_ in enumerate(G)][1:]
        s.P = [G[i] for i in rows]
        c = [s.at(s.tip, i) for i in range(len(TOES))]              # its middle line, for the pattern
        s.mid = sorted([(p.y, p.z, p.x) for p in c[3:]])

    def at(s, j, i):
        a, m = s.S[j], s.M[j]
        w = Vector((m.x - a.x, m.y - a.y))
        d, H = w.length, m.z - SOLE
        q = kit.smooth(1.1, 5.0, d)
        h = lerp(SIDES[i][0] + SIDES[i][1] * d, TOES[i][0] * d, q)
        z = lerp(SIDES[i][2] * H, TOES[i][1] * BOX + TOES[i][2] * (H - BOX), q)
        p = a + w / max(1e-9, d) * h
        x, y = p
        if i > 3 and y > 9.5:
            z += 0.36 * math.exp(-((x - 1.7) ** 2 + (y - 16.2) ** 2) / 1.7) * min(1, (i - 3) / 2)           # the big toe has made itself room
            z -= 0.20 * math.exp(-((y - 12.6 - 0.16 * x) / 0.55) ** 2) + 0.15 * math.exp(-((y - 14.3 - 0.10 * x) / 0.5) ** 2)
        return Vector((x, y, SOLE + z))

    def tex(s, p, side):
        """Unrolled: metres from the middle line, metres along it."""
        run, zc, xc = 0.0, table(RIM, p.y), 0.0
        if p.y > s.mid[0][0]:
            for (y0, z0, x0), (y1, z1, x1) in zip(s.mid, s.mid[1:]):
                t = clamp((p.y - y0) / max(1e-6, y1 - y0))
                zc, xc = lerp(z0, z1, t), lerp(x0, x1, t)
                run += math.hypot(y1 - y0, z1 - z0) * t
                if p.y <= y1:
                    break
        return p.x - xc + side * max(0.0, zc - p.z), min(p.y, s.mid[0][0]) + run


def slipper(g, hole=False, seed=1):
    """Felt, a fleece collar, a rubber sole. All of them are left ones."""
    k, T = Last(), 13.0 / 9.0
    n, m = N, len(k.P)
    P = k.P
    gone, ring = set(), []
    if hole:
        C = Vector((1.70, 17.55, 3.75))
        nor = Vector((0.10, 0.58, 0.81)).normalized()
        for i in range(m - 1):
            for j in range(n):
                q = (P[i][j] + P[i + 1][j] + P[i + 1][(j + 1) % n] + P[i][(j + 1) % n]) / 4
                if (q - C).length < 1.15:
                    gone.add((i, j))
        E = {}
        for i, j in gone:                                           # round what is left of the cells into a hole
            for a, b, o in (((i, j), (i, j + 1), (i - 1, j)), ((i, j + 1), (i + 1, j + 1), (i, j + 1)), ((i + 1, j + 1), (i + 1, j), (i + 1, j)), ((i + 1, j), (i, j), (i, j - 1))):
                if (o[0], o[1] % n) not in gone:
                    E[(a[0], a[1] % n)] = (b[0], b[1] % n)
        a = next(iter(E))
        for _ in range(len(E)):
            ring.append(a)
            a = E[a]
        q = kit.random.Random(5)
        for i, j in ring:
            w = P[i][j] - C
            f = w - nor * w.dot(nor)
            P[i][j] = C + nor * (w.dot(nor) * 0.7) + f.normalized() * q.uniform(1.22, 1.42)
    with g.part():
        for i in range(m - 1):
            for j in range(n):
                if (i, j) in gone:
                    continue
                t, sd = (j + 1) % n, -1 if j < k.tip else 1
                f = [P[i][j], P[i][t], P[i + 1][t], P[i + 1][j]]
                mid = sum(f, Vector((0, 0, 0))) / 4
                a51.quad(g, f, "under_throw", [tuple(T * v for v in k.tex(p, sd)) for p in f], out=mid - Vector((mid.x * 0.4, clamp(mid.y, 3.0, 14.0), 1.0)), smooth=True, wear=0.0, dirt=0.9 if i < 2 else 1.0)
    q = kit.random.Random(seed)                                     # collar, turned down
    O = outward([Vector((p.x, p.y)) for p in k.M])
    ROLL = [(-0.45, -1.3), (-0.50, -0.3), (-0.32, 0.42), (0.08, 0.66), (0.50, 0.50), (0.84, 0.02), (0.94, -0.62), (0.80, -1.15), (0.30, -1.35)]
    R = []
    for j in range(n):
        v = P[m - 2][j] - P[m - 1][j]
        h = math.hypot(v.x, v.y)
        fall = v.z / h if h > 0.3 else 0.0
        o = Vector((O[j].x, O[j].y, 0))
        R.append([k.M[j] + o * (a * q.uniform(0.86, 1.12) + 0.05) + Vector((0, 0, b + min(0.0, fall) * max(0.0, a) + q.uniform(-0.09, 0.09))) for a, b in ROLL])
    run = [0.0]
    for j in range(n):
        run.append(run[-1] + (k.M[(j + 1) % n] - k.M[j]).length)
    with g.part():
        for j in range(n):
            t = (j + 1) % n
            c = (R[j][1] + R[j][5] + R[t][1] + R[t][5]) / 4 - Vector((0, 0, 0.35))
            for i in range(len(ROLL) - 1):
                f = [R[j][i], R[t][i], R[t][i + 1], R[j][i + 1]]
                a51.quad(g, f, "under_fleece", [(run[j], 0.45 * i), (run[j + 1], 0.45 * i), (run[j + 1], 0.45 * i + 0.45), (run[j], 0.45 * i + 0.45)], out=sum(f, Vector((0, 0, 0))) / 4 - c, smooth=True, dirt=0.75 if i in (0, 7) else 1.0)
    # the sole
    off = lambda d, z: [Vector((p.x + o.x * d, p.y + o.y * d, z)) for p, o in zip(k.S, k.O)]
    W = [off(-0.30, SOLE), off(0.18, SOLE), off(0.36, SOLE - 0.15), off(0.36, 0.22), off(0.16, 0.02)]
    with g.part():
        for a, b in zip(W, W[1:]):
            for j in range(n):
                t = (j + 1) % n
                g.face([a[j], a[t], b[t], b[j]], "rubber", out=Vector((k.O[j].x, k.O[j].y, 0.6 if a is W[0] else 0.0)), smooth=True, wear=0.3)
        g.region([(p.x, p.y) for p in W[-1]], mat="rubber", z=0.02, down=True, step=4.0)
    # the foot in it, so that one does not look into an empty slipper
    with g.part():
        D = [[Vector((2.55 * math.cos(rad(h)) * math.sin(math.tau * j / 20), 4.75 + 4.6 * math.cos(rad(h)) * math.cos(math.tau * j / 20), 3.2 + 4.1 * math.sin(rad(h)))) for j in range(20)] for h in (0, 22, 44, 66, 90)]
        for a, b in zip(D, D[1:]):
            for j in range(20):
                t = (j + 1) % 20
                f = [a[j], a[t], b[t], b[j]]
                g.face(f, "under_sock" if hole else "under_sock_odd", [(p.x, p.y) for p in f], out=sum(f, Vector((0, 0, 0))) / 4 - Vector((0, 4.75, 3.2)), smooth=True, dirt=0.75)
    # LEFT, says the label. On both of them
    skin = BVHTree.FromPolygons([p for r_ in P for p in r_], [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)])
    a, b = P[9][k.tip], P[10][k.tip]
    sewn(g, skin, a.lerp(b, 0.4) + Vector((0, 0.4, 4)), (0, -0.12, -1), (0, -1, 0), 2.7)
    sewn(g, skin, k.at(0, 5) + Vector((0, -4, -0.25)), (0, 1, 0), (0, 0, 1), 2.4)
    if hole:
        toe(g, [P[i][j] for i, j in ring])
    return k


def sewn(g, skin, p, d, up, w):
    """The label, w wide, laid on the felt: seen from p in the direction d it stands upright."""
    sheet, (u0, v0, u1, v1), k = a51.shape("left")
    d = Vector(d).normalized()
    x = Vector(d).cross(Vector(up)).normalized()
    y = x.cross(d)
    G = []
    for j in range(4):
        G.append([])
        for i in range(9):
            q = p + x * w * (i / 8 - 0.5) + y * w / k * (j / 3 - 0.5)
            hit, nor, _, _ = skin.ray_cast(q, d)
            G[-1].append((hit or q) - d * 0.10)
    with g.part():
        for j in range(3):
            for i in range(8):
                c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                a51.quad(g, [G[b][a] for a, b in c], "sign_" + sheet, [(lerp(u0, u1, a / 8), lerp(v0, v1, b / 3)) for a, b in c], out=-d, smooth=True)


def toe(g, ring):
    """His big toe has come out to look."""
    a, b = Vector((1.35, 14.7, 1.95)), Vector((1.75, 18.0, 3.75))
    d = (b - a).normalized()
    q = kit.random.Random(3)
    with g.at(m=u.on(a, d, (0, 0, 1))):
        prof = [(1.12, 0.6), (1.18, 2.0), (1.20, 3.0), (1.14, 3.6), (0.99, 4.08), (0.76, 4.42), (0.46, 4.64), (0.20, 4.73), (0.004, 4.75)]
        g.lathe(prof, 18, "under_toe")
        r = lambda z: next(lerp(p[0], q_[0], clamp((z - p[1]) / (q_[1] - p[1]))) for p, q_ in zip(prof, prof[1:]) if z <= q_[1])

        def nail(a, t, d=0.0):                                      # a = -1..1 across, t = 0..1 from its root to the edge that wants cutting
            z = 2.95 + 1.62 * t - 0.16 * abs(a) ** 2.5 * (1 if t > 0.5 else -1.6)
            h = lerp(r(z), r(min(z, 4.05)), 0.42) + 0.075 * (1 - abs(a) ** 4) - 0.015 - d
            w = rad(41.0 * a)
            return Vector((h * math.sin(w), h * math.cos(w), z))
        A, T = [-1, -0.7, -0.35, 0, 0.35, 0.7, 1], [0, 0.25, 0.5, 0.75, 1]
        with g.part():
            for t0, t1 in zip(T, T[1:]):
                for a0, a1 in zip(A, A[1:]):
                    f = [nail(a0, t0), nail(a1, t0), nail(a1, t1), nail(a0, t1)]
                    g.face(f, "room_ivory", out=(f[0].x + f[1].x, 2.0, 0.6), smooth=True, dirt=0.75 if t1 == 1 else 1.0)
            for a0, a1 in zip(A, A[1:]):
                g.face([nail(a0, 1), nail(a1, 1), nail(a1, 1, 0.12), nail(a0, 1, 0.12)], "room_ivory", out=(0, 0, 1), dirt=0.6)
                g.face([nail(a0, 1, 0.12), nail(a1, 1, 0.12), nail(a1, 0.7, 0.12), nail(a0, 0.7, 0.12)], "room_ivory", out=(0, -1, 0), dirt=0.4)
        g.lathe([(1.50, 1.6), (1.44, 3.0), (1.32, 3.38), (1.18, 3.30)], 16, "under_sock")
    n = len(ring)
    hem = [v for i in range(n) for v in (ring[i], (ring[i] + ring[(i + 1) % n]) * 0.5625 - (ring[i - 1] + ring[(i + 2) % n]) * 0.0625)]
    g.tube([p + Vector((0, 0.02, 0.03)) for p in hem], 0.15, 5, "under_fleece", closed=True, radii=[q.uniform(0.10, 0.20) for _ in hem])
    c = sum(ring, Vector((0, 0, 0))) / n
    for i in range(0, n, 2):                                        # loose threads
        p = ring[i]
        w = (p - c).normalized()
        t = p + (c - p) * q.uniform(0.1, 0.35) + Vector((q.uniform(-0.3, 0.3), 0.35, q.uniform(0.1, 0.5)))
        g.tube([p, p.lerp(t, 0.6) + w * 0.12, t], 0.045, 3, "under_fleece")


def foot(sx):
    """Matrix of a slipper on the map."""
    x, a = FEET[0 if sx < 0 else 1]
    m = Matrix.Translation((x, YB + PIV, 0)) @ kit.mat_rot(rz=a) @ Matrix.Translation((0, -PIV, 0))
    if sx > 0 and RAISED:
        m = Matrix.Translation((x, YB + PIV, 0)) @ kit.mat_rot(rx=RAISED) @ Matrix.Translation((-x, -YB - PIV, 0)) @ m
    return m


def body(c):
    """What cars feel of a slipper: the same shape with fewer corners, closed on top."""
    k = Last(20, (2, 4, 6, 8, 12))
    P = [[Vector((p.x + o.x * 0.34, p.y + o.y * 0.34, z)) for p, o in zip(k.S, k.O)] for z in (0.0, SOLE - 0.05)] + k.P
    n = 20
    top = Vector((0.0, 4.9, 7.3))
    P[-1] = [p + Vector((0, 0, 0.55)) for p in P[-1]]
    with c.part():
        for a, b in zip(P, P[1:]):
            for j in range(n):
                t = (j + 1) % n
                f = [a[j], a[t], b[t], b[j]]
                mid = sum(f, Vector((0, 0, 0))) / 4
                a51.quad(c, f, "concrete", out=mid - Vector((mid.x * 0.4, clamp(mid.y, 3.0, 14.0), 1.0)) if b is not P[1] else (k.O[j].x, k.O[j].y, 0))
        for j in range(n):
            t = (j + 1) % n
            c.face([P[-1][j], P[-1][t], top], out=(0, 0, 1))
            c.face([P[0][j], P[0][t], (0.0, 9.0, 0.0)], out=(0, 0, -1))


# ------------------------------------------------------------------------------------------------- above the slippers

def rings(g, R, mat, n, uv, inside=False, dirt=None, wear=None):
    """Tube over closed rings of n points."""
    with g.part():
        for i, (a, b) in enumerate(zip(R, R[1:])):
            mid = sum(a, Vector((0, 0, 0))) / n
            for j in range(n):
                t = (j + 1) % n
                f = [a[j], a[t], b[t], b[j]]
                o = (a[j] + a[t]) / 2 - mid
                w = None if g.iscol else [uv(i, j), uv(i, j + 1), uv(i + 1, j + 1), uv(i + 1, j)]
                a51.quad(g, f, mat, w, out=-o if inside else o, smooth=True, dirt=dirt[i] if dirt else 1.0, wear=wear[i] if wear else 0.0)


def sock(g, sx):
    """Slid down to where it cannot slide any further."""
    n, x, FOLD = 24, FEET[0 if sx < 0 else 1][0], 1.5
    T = [(4.7, 2.2, 2.85), (6.6, 2.5, 3.0), (9.0, 2.65, 2.95), (11.5, 2.6, 2.85), (13.5, 2.55, 2.75), (18.0, 2.5, 2.7)]
    Z = [4.7, 5.8] + kit.linspace(6.6, 13.2, 21) + [14.4, 18.0]
    R, D = [], []
    for z in Z:
        row, t = [], next(((a, b) for a, b in zip(T, T[1:]) if z <= b[0]), T[-2:])
        f = clamp((z - t[0][0]) / (t[1][0] - t[0][0]))
        rx, ry = lerp(t[0][1], t[1][1], f), lerp(t[0][2], t[1][2], f)
        on = kit.smooth(6.0, 7.2, z) * kit.smooth(13.6, 12.4, z)
        for j in range(n):
            a = math.tau * j / n
            ph = (z + 0.55 * math.cos(a - 0.6 * sx) + 0.28 * math.sin(2 * a + 1.0 + sx)) / FOLD + 0.2 * sx
            b = (0.5 - 0.5 * math.cos(math.tau * ph)) ** 0.75 * on          # each fold hangs over the crease below it
            b *= 0.75 + 0.25 * math.sin(3 * a + 2.0 * math.floor(ph))
            row.append(Vector((x + (rx + 0.85 * b) * math.sin(a), YB + lerp(4.4, 4.1, kit.smooth(5, 10, z)) + (ry + 0.85 * b) * math.cos(a), z - 0.50 * b)))
        R.append(row)
        D.append(1.0)
    rings(g, R, "under_sock" if sx < 0 else "under_sock_odd", n, lambda i, j: (j / n * 16.0, Z[i]), dirt=D)


LEG = [  # height, half its width and depth, middle: x (share of FEET) and y behind the toes
    (10.9, 4.75, 5.25, 7.0, 4.3), (13.0, 4.55, 5.0, 7.0, 4.35), (15.2, 4.75, 5.2, 7.0, 4.4), (17.2, 4.35, 4.8, 7.0, 4.5), (19.6, 4.85, 5.3, 6.95, 4.6), (22.0, 4.5, 4.9, 6.95, 4.75), (25.5, 4.9, 5.3, 6.9, 5.0),
    (28.6, 5.25, 5.7, 6.85, 5.3), (31.0, 5.6, 6.15, 6.8, 5.6), (33.4, 5.4, 5.75, 6.75, 5.4), (36.5, 5.9, 6.2, 6.7, 5.1), (41.0, 6.3, 6.7, 6.5, 4.9), (47.0, 6.9, 7.4, 6.3, 4.5), (54.0, 7.6, 8.3, 6.0, 3.9), (62.0, 8.2, 9.0, 5.8, 3.4), (70.0, 8.3, 9.2, 5.7, 3.2), (77.0, 8.2, 9.0, 5.7, 3.2)]


def leg(s, sx):
    g, n = s.v, 30
    R = []
    for i, (z, rx, ry, x, y) in enumerate(LEG):
        row = []
        for j in range(n):
            a = math.tau * j / n
            f = 1 + 0.030 * math.sin(2 * a + 1.9 * i + sx) + 0.022 * math.sin(5 * a - 1.3 * i)
            if 27 < z < 38:                                         # creases behind the knee
                f -= (0.10 if i % 2 else 0.02) * max(0.0, -math.cos(a)) ** 2
            sag = 0.7 * math.cos(a) * (1 if i in (2, 4, 6) else -0.5 if i in (3, 5) else 0.25 if i < 2 else 0)
            row.append(Vector((sx * x + rx * f * math.sin(a), YB + y + ry * f * math.cos(a), z + sag)))
        R.append(row)
    grow = lambda row, d, dz: [Vector((p.x + (p.x - sx * 7.0) / 5.0 * d, p.y + (p.y - YB - 4.3) / 5.0 * d, p.z + dz)) for p in row]
    uv = lambda i, j: (j / n * 32.0, LEG[i][0])
    rings(g, R[1:], "under_cord", n, lambda i, j: uv(i + 1, j))
    g.face(R[-1], "room_black", out=(0, 0, 1))
    # turn-up, and what one sees looking up into the leg
    T = [grow(R[0], 0.10, 0.0), grow(R[0], 0.32, 0.12), grow(R[1], 0.38, 0.25), grow(R[1], 0.22, 0.45), grow(R[1], -0.02, 0.38)]
    V = [0.0, 0.3, 2.4, 2.7, 2.9]
    rings(g, T, "under_cord", n, lambda i, j: (j / n * 32.0, V[i]), wear=[0.0] * 4)
    I = [grow(R[0], -0.05, 0.05), grow(R[1], -0.25, 0.0), grow(R[3], -0.25, 0.0), grow(R[5], -0.4, 0.0)]
    rings(g, [T[0]] + I, "under_cord", n, lambda i, j: (j / n * 32.0, 2.0 * i), inside=True, dirt=[0.8, 0.5, 0.25, 0.06])
    g.tube([R[0][4] + Vector((0, 0, 0.1)), R[0][4] + Vector((0.5 * sx, 0.3, -1.7)), R[0][4] + Vector((0.1, 0.5, -2.9)), R[0][4] + Vector((0.7, 0.2, -3.7))], 0.06, 4, "under_cord")
    c = s.c                                                         # collision: sock and leg in one, eight corners
    with c.part():
        C = [(5.6, 2.7, 3.2, 7.0, 4.3), (10.8, 2.9, 3.3, 7.0, 4.2), (11.0, 4.8, 5.3, 7.0, 4.3)] + [LEG[i] for i in (6, 8, 11, 13, 16)]
        Q = [[Vector((sx * x + rx * math.sin(math.tau * j / 10), YB + y + ry * math.cos(math.tau * j / 10), z)) for j in range(10)] for z, rx, ry, x, y in C]
        for a, b in zip(Q, Q[1:]):
            m = sum(a, Vector((0, 0, 0))) / 10
            for j in range(10):
                t = (j + 1) % 10
                o = (a[j] + a[t]) / 2 - m
                a51.quad(c, [a[j], a[t], b[t], b[j]], "concrete", out=o + Vector((0, 0, -20 if b is Q[2] else 0)))
        c.face(Q[0], out=(0, 0, -1))
        c.face(Q[-1], out=(0, 0, 1))


def apron(s):
    """Leather, with paint on it that has been dry since before the war. Which war, he does not say."""
    g = s.v
    Z = [39.5, 42.0, 46.0, 52.0, 59.0, 67.0, 77.0]
    A = [math.copysign(abs(i / 9 - 1) ** 1.25, i - 9) * 87 for i in range(19)]          # more of them in front, where he is flat

    def pt(i, a, d=0.0):
        z = Z[i]
        w = 14.5 + 0.045 * (z - 40) + d
        e = 11.2 + 0.055 * (z - 40) + d
        k = 0.45 * math.sin(rad(a) * 4.3 + 0.8) * (1 - i / 6)
        sn = math.sin(rad(a))
        return Vector((math.copysign(abs(sn) ** 0.8, sn) * w, YB + 2.0 + (e + k) * math.cos(rad(a)) ** 0.5, z + (0.9 * math.sin(rad(a) * 2.2 + 1.0) if i == 0 else 0)))
    run = lambda j: 15.0 * math.copysign(abs(math.sin(rad(A[j]))) ** 0.8, A[j]) if abs(A[j]) < 50 else math.copysign(12.1 + 0.2 * (abs(A[j]) - 50), A[j])
    with g.part():
        for i in range(len(Z) - 1):
            for j in range(18):
                q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                m = (A[j] + A[j + 1]) / 2
                for d, sg in ((0.15, 1), (-0.15, -1)):
                    a51.quad(g, [pt(x, A[y], d) for x, y in q], "under_leather", [(run(y), Z[x]) for x, y in q], out=(sg * math.sin(rad(m)), sg * math.cos(rad(m)), 0), smooth=True, dirt=1.0 if sg > 0 else 0.5,
                             wear=0.7 if i == 0 and sg > 0 else 0.0)
        for j in range(18):
            g.face([pt(0, A[j], 0.15), pt(0, A[j + 1], 0.15), pt(0, A[j + 1], -0.15), pt(0, A[j], -0.15)], "under_leather", out=(0, 0, -1), wear=1.0)
        for j, sg in ((0, -1), (18, 1)):
            for i in range(len(Z) - 1):
                g.face([pt(i, A[j], 0.15), pt(i + 1, A[j], 0.15), pt(i + 1, A[j], -0.15), pt(i, A[j], -0.15)], "under_leather", out=(0, -1, 0), wear=0.6)
    q = kit.random.Random(8)
    for a, z, r, m in ((-34, 44.0, 1.5, "under_cream"), (12, 42.4, 0.9, "paint_red"), (25, 47.5, 1.2, "under_cream"), (-8, 49.0, 0.7, "paint_yellow"), (48, 43.2, 0.8, "under_cream"), (-60, 45.5, 0.7, "paint_red"), (3, 45.0, 0.6, "under_cream")):
        i = next(i for i in range(6) if Z[i + 1] >= z)
        t = (z - Z[i]) / (Z[i + 1] - Z[i])
        p = pt(i, a, 0.22).lerp(pt(i + 1, a, 0.22), t)
        with g.at(m=u.on(p, (math.sin(rad(a)), math.cos(rad(a)), 0.0))), g.part():
            c = [(r * q.uniform(0.7, 1.15) * math.cos(w), r * q.uniform(0.8, 1.5) * math.sin(w), 0.0) for w in (math.tau * k / 9 for k in range(9))]
            for k in range(9):
                g.face([(0, 0, 0.03), c[k], c[(k + 1) % 9]], m, out=(0, 0, 1))


def BUILD(i):
    s = u.Thing(i, 74, floor=0.10)
    s.v.stain((0, YB + 4, 95.0), (80.0, 80.0, 45.0), 1.0)           # it gets dark up there
    o = (FEET[1][0], YB + PIV, 0.0)
    g = s.node("tap", o)
    c = kit.Geo("tap_col", col=True)
    s.extra.append((c, o))
    for sx, v, b in ((-1, s.v, s.c), (1, g, c)):
        with v.at(m=foot(sx)):
            slipper(v, sx < 0, 3 + sx)
            if sx > 0:                                              # what one sees when it is up
                u.label(v, "wedge_price", 3.6, (0.4, 13.6, 0.02), (0, 0, -1), (0, 1, 0), roll=14.0, lift=0.03)
                u.gum(v, (-1.2, 10.2, 0.02), (0, 0, -1), 1.1, 4)
                u.gum(v, (0.5, 3.2, 0.02), (0, 0, -1), 0.8, 9, "floor_mint")
        with b.at(m=foot(sx)):
            body(b)
        sock(s.v, sx)
        leg(s, sx)
    apron(s)
    p = foot(1) @ Vector((0, 13.5, 0))
    s.mark("stomp_1", (p.x, p.y, 0.0))
    print("RIDE tap: pivot (Blender) %.2f %.2f, toes %.1f in front of it, %.1f up at 12 degrees" % (o[0], o[1], LONG - PIV, (LONG - PIV) * math.sin(rad(12))))
    return s


SHOTS = {"dale_feet": dict(shop=True, sun=(-40, 38), views=[(20, 8, 62, (0, 0, 12), 30), (214, 9, 58, (0, 0, 11), 30)], cars=[(-1.0, 8.0, 0.0, 170), (12.5, 12.0, 0.0, -160), (-15, -14, 0, -30)])}
