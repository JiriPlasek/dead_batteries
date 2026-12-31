"""The last finds under the table: a record that lay on the radiator, a poster that wants to be rolled up again, magazines that slid, a steel rule,
a torch that is still on, reading glasses, a house of cards, two sprues that lean against each other to dry."""
import math

import atlas
import fk
import kit
import lines
from atlas import FINDS, MAGS, PLAYER
from fk import M, UP, Vector, lerp, linspace, rad
from kit import np, smooth, smoother

IDS = ["record_warped", "poster_curl", "magazines", "steel_rule", "steel_rule_ramp", "torch", "glasses", "card_house", "sprue_gate"]
TAU = math.tau
N_ = M("finds")


# ---------------------------------------------------------------- things that have bent

def curl(u, much, f, R, ease=1.6, n=40):
    """Where a sheet ends up that begins to bend at the distance f from its middle: sideways, up and angle at the distance u along it.
    much = 0..1, R = its radius when it has bent all the way."""
    x = z = a = 0.0
    h = u / n
    for i in range(n):
        k = much / R * smoother(((i + 0.5) * h - f) / ease + 0.5)
        x += math.cos(a + k * h / 2) * h
        z += math.sin(a + k * h / 2) * h
        a += k * h
    return x, z, a


def shell(c, T, B, E):
    """Closed body between two nets of points, T above, B below, both [i][j] with i to the right and j forward. E(i, j) = a point that rounds the rim."""
    n, m = len(T), len(T[0])
    rim = [(i, 0) for i in range(n - 1)] + [(n - 1, j) for j in range(m - 1)] + [(i, m - 1) for i in range(n - 1, 0, -1)] + [(0, j) for j in range(m - 1, 0, -1)]

    def quad(a, b, d, e):
        c.face([a, b, d], smooth=True)
        c.face([a, d, e], smooth=True)
    with c.part():
        for i in range(n - 1):
            for j in range(m - 1):
                quad(T[i][j], T[i + 1][j], T[i + 1][j + 1], T[i][j + 1])
                quad(B[i][j], B[i][j + 1], B[i + 1][j + 1], B[i + 1][j])
        e = {k: E(*k) for k in rim}
        for a, b in zip(rim, rim[1:] + rim[:1]):
            quad(B[a[0]][a[1]], B[b[0]][b[1]], e[b], e[a])
            quad(e[a], e[b], T[b[0]][b[1]], T[a[0]][a[1]])


def onion(c, rings, top, low):
    """Closed body out of rings with the same number of points, from the middle above over the rim to the middle below."""
    n = len(rings[0])
    with c.part():
        for i in range(n):
            k = (i + 1) % n
            c.face([top, rings[0][i], rings[0][k]], smooth=True)
            c.face([low, rings[-1][k], rings[-1][i]], smooth=True)
            for a, b in zip(rings, rings[1:]):
                c.face([a[i], b[i], b[k]], smooth=True)
                c.face([a[i], b[k], a[k]], smooth=True)


# ---------------------------------------------------------------- the record: flat at the front, a bowl to the left and right, a kicker behind

KICK = lines.Line([(13.6, 0.0), (6.4, 1 / 12.0)], 2.4)
R_REC = 9.6


def rec(x, y):
    """Middle of the vinyl at a place of the flat record."""
    X, Z, _ = curl(abs(x), smoother((y + 9.2) / 6.4), *((3.0, 7.0) if x < 0 else (3.2, 8.8)))
    s = y + R_REC
    yy, zz, ph = KICK.at(s) if s > 0 else (s, 0.0, 0.0)
    r, a = math.hypot(x, y), math.atan2(y, x)
    d = abs((a + math.pi / 2 + math.pi) % TAU - math.pi)
    w = min(1.1, r / R_REC) ** 3 * (0.20 * math.sin(3 * a + 0.4) + 0.08 * math.sin(7 * a + 1.3)) * smooth(rad(38), rad(75), d)
    return Vector((math.copysign(X, x), yy - R_REC - math.sin(ph) * Z, zz + math.cos(ph) * Z + 0.06 + w))


def rec_n(x, y, e=0.04):
    return (rec(x + e, y) - rec(x - e, y)).cross(rec(x, y + e) - rec(x, y - e)).normalized()


def record_warped(p):
    v, c = p.v, p.c
    n = 96
    g0, g1 = PLAYER["groove"]
    memo = {}

    def at(r, i, h):
        k = (r, i % n)
        if k not in memo:
            a = TAU * (i % n) / n
            x, y = r * math.cos(a), r * math.sin(a)
            memo[k] = rec(x, y), rec_n(x, y)
        q, d = memo[k]
        return q + d * h
    pr = [(9.60, 0.0), (9.585, 0.05), (9.42, 0.078), (9.30, 0.06), (8.7, 0.06), (8.05, 0.06), (7.4, 0.06), (6.7, 0.06), (6.0, 0.06), (5.3, 0.06), (4.5, 0.06), (3.86, 0.06), (3.3, 0.048), (3.2, 0.06)]
    row = lambda r: g0 + 3 + (9.66 - r) / 6.46 * (g1 - g0 - 6)          # noqa: E731
    cx, cy, R = FINDS["label"]
    for sg in (1, -1):
        with v.part(b=0.5):
            for (r0, h0), (r1, h1) in zip(pr, pr[1:]):
                for i in range(n):
                    q = [at(r0, i, sg * h0), at(r0, i + 1, sg * h0), at(r1, i + 1, sg * h1), at(r1, i, sg * h1)]
                    u = [atlas.uv(j / n * 2 * 2048, row(r)) for j, r in ((i, r0), (i + 1, r0), (i + 1, r1), (i, r1))]
                    if sg < 0:
                        q.reverse()
                        u.reverse()
                    v.face(q, M("player"), u, smooth=True, wear=0.4 if r0 > 9.5 else 0.0)
        with v.part(b=0.4):
            for r0, r1 in ((3.22, 2.2), (2.2, 1.1), (1.1, 0.24)):
                for i in range(0, n, 2):
                    q = [(r0, i), (r0, i + 2), (r1, i + 2), (r1, i)]
                    if sg < 0:
                        q.reverse()
                    v.face([at(r, j, sg * 0.072) for r, j in q], N_, [atlas.uv(cx + sg * R * r / 3.22 * math.cos(TAU * j / n), cy - R * r / 3.22 * math.sin(TAU * j / n)) for r, j in q], smooth=True)
    with v.part(b=0.4):
        for i in range(0, n, 4):
            v.face([at(0.24, i, 0.072), at(0.24, i + 4, 0.072), at(0.24, i + 4, -0.072), at(0.24, i, -0.072)], M("black"), smooth=True)
    x0, y0, x1, y1 = FINDS["price"]          # Dale's price
    co, si = math.cos(rad(-11)), math.sin(rad(-11))

    def fn(a, b):
        x, y = (a - 0.5) * 2.0, (b - 0.5) * 1.24
        x, y = 2.35 + x * co - y * si, 2.55 + x * si + y * co
        return rec(x, y) + rec_n(x, y) * (0.10 + 0.10 * max(0.0, a - 0.72) ** 1.5 * 4)
    fk.sheet(v, fn, linspace(0, 1, 5), linspace(0, 1, 3), N_, lambda a, b: atlas.uv(lerp(x0 + 2, x1 - 2, a), lerp(y1 - 2, y0 + 2, b)), 0.025, lower=False)
    # collision: what one sees above; below it is filled up to where a car could crawl under it
    m = 48
    A = [TAU * i / m for i in range(m)]
    rings = [[rec(r * math.cos(a), r * math.sin(a)) + rec_n(r * math.cos(a), r * math.sin(a)) * 0.06 for a in A] for r in (1.6, 3.2, 4.6, 5.8, 7.0, 8.2, 9.0, R_REC)]
    E, C3, C2, C1 = [], [], [], []
    for a in A:
        d = Vector((math.cos(a), math.sin(a), 0))
        q, nn = rec(d.x * R_REC, d.y * R_REC), rec_n(d.x * R_REC, d.y * R_REC)
        t = (q - rec(d.x * (R_REC - 0.1), d.y * (R_REC - 0.1))).normalized()
        k = 1 - smooth(0.12, 0.45, q.z)
        E.append((q + t * 0.12).lerp(Vector((q.x, q.y, -0.05)) + d * 0.8, k))
        low = lambda r: rec(d.x * r, d.y * r) - rec_n(d.x * r, d.y * r) * 0.18          # noqa: E731
        e = low(R_REC)
        if e.z < 1.0:
            C3.append(Vector((e.x, e.y, -0.05)))
            C2.append(C3[-1])
            C1.append(C3[-1])
            continue
        r = lines.solve(lambda r: low(r).z, 1.0, 2.0, R_REC)
        f = low(r)
        C3.append(e)
        C2.append(f)
        C1.append(Vector((f.x, f.y, -0.05)))
    onion(c, rings + [E, C3, C2, C1], Vector((0, 0, 0.12)), Vector((0, 0, -0.05)))


# ---------------------------------------------------------------- the poster: flat where somebody stepped on it, farther on a wave that breaks

class Wave:
    """420 x 594 mm of paper. u = sideways on the sheet, 0 in the lane; v = 0..38 forward."""
    A, B, L = 15.5, 26.88 - 15.5, 38.016

    def __init__(s, nu=169, nv=191):
        s.us, s.vs = np.linspace(-s.A, s.B, nu), np.linspace(0, s.L, nv)
        P = np.zeros((nu, nv, 3))
        fine = 0.04
        for j, v in enumerate(s.vs):
            g = smoother((v - 2.0) / 25.0)
            for sg, far, f, R in ((-1, s.A, lerp(8.0, 2.8, g), 6.1), (1, s.B, lerp(7.0, 3.6, g), 8.4)):
                t = np.arange(0, far + fine, fine)
                q = np.clip((t + fine / 2 - f) / 2.2 + 0.5, 0, 1)
                k = g / R * q ** 3 * (q * (q * 6 - 15) + 10)
                a = np.concatenate([[0], np.cumsum(k * fine)])[:-1]
                X = np.concatenate([[0], np.cumsum(np.cos(a + k * fine / 2) * fine)])[:-1]
                Z = np.concatenate([[0], np.cumsum(np.sin(a + k * fine / 2) * fine)])[:-1]
                w = s.us * sg >= 0
                P[w, j, 0] = sg * np.interp(s.us[w] * sg, t, X)
                P[w, j, 2] = np.interp(s.us[w] * sg, t, Z)
        d = P[:, 1:] - P[:, :-1]          # paper does not stretch: where it climbs, it comes less far
        dv = s.vs[1] - s.vs[0]
        dy = np.sqrt(np.maximum(dv ** 2 - d[..., 0] ** 2 - d[..., 2] ** 2, (0.45 * dv) ** 2))
        P[:, 0, 1] = -19.0
        P[:, 1:, 1] = -19.0 + np.cumsum(dy, 1)
        s.P = P

    def at(s, u, v):
        a = (u + s.A) / (s.A + s.B) * (len(s.us) - 1)
        b = v / s.L * (len(s.vs) - 1)
        i, j = int(min(max(a, 0), len(s.us) - 2)), int(min(max(b, 0), len(s.vs) - 2))
        a, b = a - i, b - j
        P = s.P
        return Vector((P[i, j] * (1 - a) + P[i + 1, j] * a) * (1 - b) + (P[i, j + 1] * (1 - a) + P[i + 1, j + 1] * a) * b)

    def normal(s, u, v, e=0.22):
        u0, u1, v0, v1 = max(-s.A, u - e), min(s.B, u + e), max(0, v - e), min(s.L, v + e)
        return (s.at(u1, v) - s.at(u0, v)).cross(s.at(u, v1) - s.at(u, v0)).normalized()


def poster_curl(p):
    v, c = p.v, p.c
    w = Wave()

    def fn(a, b):
        q = w.at(a, b)
        flat = 1 - smooth(0.05, 0.9, q.z)          # not quite flat: air under it, a rim that has been stepped on
        lift = 0.055 + 0.040 * math.sin(a * 0.62 + 0.8 * math.sin(b * 0.35)) * math.sin(b * 0.41 + 1.1)
        lift += 0.055 * math.exp(-b / 1.1) * (1 + math.sin(a * 0.9 + 0.7)) * 0.5
        return q + UP * lift * flat + w.normal(a, b) * (1 - flat) * 0.02

    def rear(a, b):
        d, s = (a + w.A, (24.4 - (b - 19.0)) / 32.0) if a < 0 else (w.B - a, (b + 41.0) / 32.0)
        q = (d / 8.6) % 2.0
        return atlas.uv(s * 2048, FINDS["rear"][0] + 5 + (q if q <= 1 else 2 - q) * 550)
    us = linspace(-w.A, -2.8, 25) + linspace(-2.8, 3.6, 5)[1:] + linspace(3.6, w.B, 12)[1:]
    fk.sheet(v, fn, us, linspace(0, w.L, 27), M("poster2"), lambda a, b: ((a + w.A) / 26.88, b / w.L), 0.05, N_, rear, wear=0.8)
    # collision
    cu = linspace(-w.A, -2.8, 19) + linspace(-2.8, 3.6, 3)[1:] + linspace(3.6, w.B, 9)[1:]
    cv = [0.0, 3.0, 6.0] + linspace(8.0, 28.0, 13) + [31.0, 34.6, w.L]
    T = [[w.at(a, b) + UP * 0.05 for b in cv] for a in cu]
    B = [[q - w.normal(a, b) * 0.22 for q, b in zip(r, cv)] for r, a in zip(T, cu)]
    B = [[Vector((q.x, q.y, -0.05)) if q.z < 0.95 else q for q in r] for r in B]

    def E(i, j):
        q, a, b = T[i][j], cu[i], cv[j]
        nn = w.normal(a, b)
        o, f = Vector((0, 0, 0)), Vector((0, 0, 0))
        if i in (0, len(cu) - 1):
            a2 = a + (0.3 if i == 0 else -0.3)
            o += (w.at(a, b) - w.at(a2, b)).normalized()
            f += Vector((-1 if i == 0 else 1, 0, 0))
        if j in (0, len(cv) - 1):
            b2 = b + (0.3 if j == 0 else -0.3)
            o += (w.at(a, b) - w.at(a, b2)).normalized()
            f += Vector((0, -1 if j == 0 else 1, 0))
        k = 1 - smooth(0.10, 0.45, q.z)
        return (q + o * 0.10 - nn * 0.11).lerp(Vector((q.x, q.y, -0.05)) + f * 0.6, k)
    shell(c, T, B, E)


# ---------------------------------------------------------------- the magazines: the uppermost has slid down to the floor

A4 = (13.44, 19.0)
# from below: x, y, turned by, thickness, cover
HEAP = [(0.5, 8.6, 5.0, 0.44, "foot"), (-0.7, 5.5, -7.0, 0.50, "b"), (0.9, 2.6, 4.0, 0.42, "a"), (-0.5, -0.4, -4.0, 0.46, "rear"), (1.1, -3.4, 8.5, 0.50, "b"),
        (-0.6, -6.0, -6.5, 0.42, "foot"), (0.3, -9.2, 2.5, 0.46, "a")]


def soft(a, r):
    """Gaussian blur, r in cells."""
    k = np.exp(-0.5 * (np.arange(-int(3 * r) - 1, int(3 * r) + 2) / r) ** 2)
    k /= k.sum()
    n = len(k) // 2
    for ax in (0, 1):
        b = np.pad(a, [(n, n) if i == ax else (0, 0) for i in (0, 1)], mode="edge")
        a = np.apply_along_axis(lambda q: np.convolve(q, k, "valid"), ax, b)
    return a


def widest(a, n):
    """Largest value within n cells."""
    for ax in (0, 1):
        o = a.copy()
        for k in range(1, n + 1):
            for sg in (-1, 1):
                b = np.roll(a, sg * k, ax)
                o = np.maximum(o, b)
        a = o
    return a


class Field:
    def __init__(s, x0, x1, y0, y1, h):
        s.x0, s.y0, s.h = x0, y0, h
        s.X, s.Y = np.meshgrid(np.arange(x0, x1 + h / 2, h), np.arange(y0, y1 + h / 2, h), indexing="ij")

    def look(s, a, x, y):
        i, j = (x - s.x0) / s.h, (y - s.y0) / s.h
        i, j = min(max(i, 0), a.shape[0] - 1.001), min(max(j, 0), a.shape[1] - 1.001)
        p, q = int(i), int(j)
        i, j = i - p, j - q
        return float((a[p, q] * (1 - i) + a[p + 1, q] * i) * (1 - j) + (a[p, q + 1] * (1 - i) + a[p + 1, q + 1] * i) * j)


def magazines(p):
    v, c = p.v, p.c
    f = Field(-12, 12, -23, 23, 0.15)
    H = np.zeros_like(f.X)
    w, h = A4[0] / 2, A4[1] / 2
    lay = []
    for x, y, t, th, kind in HEAP:
        co, si = math.cos(rad(t)), math.sin(rad(t))
        a, b = (f.X - x) * co + (f.Y - y) * si, -(f.X - x) * si + (f.Y - y) * co
        ins = (np.abs(a) <= w) & (np.abs(b) <= h)
        D = np.maximum(soft(widest(H, 6), 6.5), H * ins)
        D = np.maximum(soft(D, 1.5), H * ins + 0.004)
        lay.append((x, y, co, si, th, kind, D))
        H = np.where(ins, D + th, H)

    def covered(i, x, y):
        for x1, y1, co, si, *_ in lay[i + 1:]:
            a, b = (x - x1) * co + (y - y1) * si, -(x - x1) * si + (y - y1) * co
            if abs(a) < w - 0.45 and abs(b) < h - 0.45:
                return True
        return False
    for i, (x, y, co, si, th, kind, D) in enumerate(lay):
        box = MAGS[{"foot": "rear"}.get(kind, kind)]
        us, vs = linspace(-w, w, 13), linspace(-h, h, 19)
        wh = lambda a, b: (x + a * co - b * si, y + a * si + b * co)          # noqa: E731

        def top(a, b, k=1.0):
            q = wh(a, b)
            r = 0.10 * max(0.0, 1 - (a + w) / 0.5) ** 2          # rounded back
            return Vector((*q, f.look(D, *q) + th * k - r * k))

        def place(a, b):
            s, t = (a + w) / A4[0], (b + h) / A4[1]
            if kind == "foot":          # the same back cover, its foot forward
                s, t = 1 - s, 1 - t
            if kind in ("rear", "foot"):          # lies on its side on the sheet, head to the left
                return atlas.uv(lerp(box[2] - 3, box[0] + 3, t), lerp(box[3] - 3, box[1] + 3, s))
            return atlas.uv(lerp(box[0] + 3, box[2] - 3, s), lerp(box[3] - 3, box[1] + 3, t))
        with v.part():
            for a0, a1 in zip(us, us[1:]):
                for b0, b1 in zip(vs, vs[1:]):
                    q = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
                    if all(covered(i, *wh(*k)) for k in q):
                        continue
                    v.face([top(*k) for k in q], M("mags"), [place(*k) for k in q], smooth=True)
        with v.part():
            rim = [(a, -h) for a in us] + [(w, b) for b in vs[1:]] + [(a, h) for a in us[-2::-1]] + [(-w, b) for b in vs[-2::-1]]
            s = 3.7 * i
            for a, b in zip(rim, rim[1:]):
                L = math.hypot(a[0] - b[0], a[1] - b[1])
                if covered(i, *wh(*a)) and covered(i, *wh(*b)):
                    s += L
                    continue
                spine = a[0] == b[0] == -w
                q = [top(*a, 0.0), top(*b, 0.0), top(*b, 0.93), top(*a, 0.93)]
                if spine:
                    u = [place(-w + 0.02, a[1]), place(-w + 0.02, b[1]), place(-w + 0.10, b[1]), place(-w + 0.10, a[1])]
                    q[2:] = [top(*b), top(*a)]
                else:
                    u = [fk.strip("pages", k, e, 16.0) for k, e in ((s, 0.2), (s + L, 0.2), (s + L, 0.2 + th / 2.5), (s, 0.2 + th / 2.5))]
                    t = [top(*a), top(*b)]
                    v.face([q[3], q[2], t[1], t[0]], M("mags"), [place(*k) for k in (a, b, b, a)], wear=0.5)
                v.face(q, M("mags") if spine else M("bits"), u, wear=0.0, smooth=spine)
                s += L
        for b in (-4.7, 4.7):          # what holds it together
            if not covered(i, *wh(-w, b)):
                e, g = top(-w, b - 0.36, 0.5), top(-w, b + 0.36, 0.5)
                o = Vector((-co, -si, 0)) * 0.02
                v.bar(e + o, g + o, 0.055, 0.055, M("steel"), up=(-co, -si, 0), wear=0.5)
    # the card that falls out of all of them
    x0, y0, x1, y1 = MAGS["card"]
    co, si = math.cos(rad(-24)), math.sin(rad(-24))

    def fn(a, b):
        x, y = (a - 0.5) * 9.47, (b - 0.5) * 6.7
        e = max(0.0, 1 - ((0.5 - abs(a - 0.5)) * 9.47 + (0.5 - abs(b - 0.5)) * 6.7) / 3.0) ** 2 * (0.30 if a > 0.5 else 0.12)
        return (-7.6 + x * co - y * si, -17.9 + x * si + y * co, 0.035 + e)
    fk.sheet(v, fn, linspace(0, 1, 8), linspace(0, 1, 6), M("mags"), lambda a, b: atlas.uv(lerp(x0 + 2, x1 - 2, a), lerp(y1 - 2, y0 + 2, b)), 0.03)
    G = soft(H, 2.6)
    fk.lump(c, lambda x, y: (x, y, f.look(G, x, y) - 0.04 * (1 - smooth(0.0, 0.25, f.look(G, x, y)))), linspace(-8.9, 8.9, 23), linspace(-20.4, 20.0, 50), z0=-0.06)
    print("HEAP %.2f m high" % float(H.max()))


# ---------------------------------------------------------------- the steel rule

RW, RT, RL = 0.96, 0.075, 20.48


def rule_ramp(up=4.25):
    """Its foot flat on the floor, its other end as high as the deck of the record player."""
    def make(a):
        return lines.Line([(1.2, 0.0), (12.6 * a, 1 / 12.6), (RL - 1.2 - 12.6 * a, 0.0)], 0.9)
    return make(lines.solve(lambda a: make(a).end[2], up, 0.05, 0.6))


def steel_rule(p, ramp=False):
    v, c = p.v, p.c
    ln = rule_ramp() if ramp else lines.Line([(RL, -0.00286)], a0=0.0293)          # it has been a lever before: a little bent
    y = (ln.end[1]) / 2
    fr = fk.frames(ln, 1.3, 2.0, y0=-y, cut=(0, RL - 0.6), z0=RT)
    fr += fk.frames(ln, 0.12, 2.0, y0=-y, cut=(RL - 0.6, RL), z0=RT)[1:]
    x0, y0, x1, y1 = FINDS["rule"]

    def half(s):
        d = RL - s
        return RW if d >= 0.6 else RW - 0.6 + math.sqrt(max(0.0, 0.36 - (0.6 - d) ** 2))

    def sec(i, f):
        h, e = half(f.s), 0.018
        return [(-h + e, -RT), (h - e, -RT), (h, -RT + e), (h, -e), (h - e, 0), (0, 0), (-h + e, 0), (-h, -e), (-h, -RT + e)]

    def uv(i, j, f):
        w, z = sec(i, fr[i])[j % 9]
        s = fr[i].s
        if f in (4, 5):
            return atlas.uv(lerp(x0 + 2, x1 - 2, s / RL), lerp(y0 + 1, y1 - 1, (w + RW) / (2 * RW)))
        return (w + z + 3.1, s + 1.7)
    fk.loft(v, fr, sec, lambda j: N_ if j in (4, 5) else M("steel"), wear=lambda j: 0.0 if j in (0, 4, 5) else 0.8, uv=uv, capmat=M("steel"), b=0.5)
    f = min(fr, key=lambda q: abs(q.s - (RL - 0.55)))
    for sg in (1, -1):
        fk.hole(v, f.at(0, 0.004 if sg > 0 else -RT - 0.004), tuple(f.n * sg), 0.19)
    fk.solid(c, fk.frames(ln, 1.3, 2.5, y0=-y, z0=RT), lambda i, f, d: [(-RW, -0.24), (RW, -0.24), (RW, -d), (-RW, -d)], 0.12)
    if ramp:
        fk.wedge(c, fr[0], RW, RT, 0.8)
        print("RULE rises to %.2f, at %.1f degrees" % (ln.end[2], math.degrees(ln.end[3])))
    else:
        for q, s in ((fr[0], 1), (fr[-1], -1)):          # both ends come down softly on whatever they lie on
            q = fk.Fr(q.p, q.t * s, q.n, q.s)
            fk.wedge(c, q, RW if s > 0 else 0.5, RT, 0.5)


# ---------------------------------------------------------------- the torch

def torch(p):
    v, c = p.v, p.c
    st, bk = M("steel"), M("black")
    ax = Vector((0, 8.5, 0.71)).normalized()
    o = Vector((0, -5.35, 1.16))
    with v.at(m=kit.Matrix.Translation(o) @ kit.frame(tuple(ax), UP)):          # local Z = the way it shines, local Y up
        rib = []
        for z in (1.32, 1.52, 1.72, 1.92, 2.12, 5.86, 6.06, 6.26, 6.46, 6.66):
            rib += [(1.15, z - 0.07), (1.205, z - 0.03), (1.205, z + 0.03), (1.15, z + 0.07)]
        v.lathe([(0.0, -0.10), (0.32, -0.10), (0.34, -0.02), (0.80, 0.0), (0.98, 0.05), (1.05, 0.16)], 32, st, wear=0.3)
        fk.ribbed(v, 1.17, 0.16, 0.96, 30, 0.05, st, cap=False, bev=0.05, foot=True)
        v.lathe([(1.03, 0.96), (1.12, 0.96), (1.07, 1.0), (1.07, 1.10), (1.15, 1.14)] + rib[:20] + rib[20:] + [(1.15, 7.05), (1.18, 7.2), (1.30, 7.5), (1.50, 7.86), (1.68, 8.14), (1.76, 8.30), (1.76, 8.42)], 36, st, wear=0.15)
        fk.ribbed(v, 1.86, 8.42, 9.72, 44, 0.05, bk, cap=False, bev=0.06, foot=True)
        v.lathe([(1.70, 9.72), (1.80, 9.72), (1.80, 9.92), (1.74, 10.02), (1.62, 10.04), (1.56, 9.98), (1.56, 9.86)], 40, st, wear=0.5)
        # mirror, lit from its middle, and bulb; the glass in front is not to be seen while it shines
        cx, cy, R = FINDS["reflector"]
        mir = [(1.56, 9.86), (1.50, 9.66), (1.34, 9.30), (1.08, 8.96), (0.78, 8.72), (0.44, 8.56)]
        for (r0, z0), (r1, z1) in zip(mir, mir[1:]):
            for i in range(28):
                q = [(r, z, TAU * j / 28) for r, z, j in ((r0, z0, i), (r0, z0, (i + 1) % 28), (r1, z1, (i + 1) % 28), (r1, z1, i))]
                v.face([(r * math.cos(a), r * math.sin(a), z) for r, z, a in q], M("halo") if r0 < 1.4 else N_, [atlas.uv(cx + R * 0.95 * r / 1.56 * math.cos(a), cy - R * 0.95 * r / 1.56 * math.sin(a)) for r, z, a in q], smooth=True)
        v.stain((0, 0, 8.7), 0.85, -4.0)          # bright round the bulb, less and less towards the rim
        v.lathe([(0.44, 8.56), (0.40, 8.66), (0.24, 8.68)], 16, bk)
        v.lathe([(0.24, 8.62), (0.25, 8.80), (0.33, 8.98), (0.34, 9.12), (0.25, 9.28), (0.0, 9.36)], 14, M("bulb"))
        # switch: pushed forward, where it has stayed
        with v.at(0, 0, 4.1):
            v.box(0.92, 0.16, 2.7, (0, 1.17, 0), bk, c=0.07)
            v.box(0.66, 0.10, 1.95, (0, 1.24, 0), st, c=0.04)
            for k in range(3):
                v.box(0.52, 0.10, 0.07, (0, 1.38, 0.46 + 0.17 * k), M("red"), c=0.02)
            v.box(0.58, 0.16, 0.62, (0, 1.30, 0.63), M("red"), c=0.06)
            for sg in (-1, 1):
                fk.screw(v, (0, 1.29, sg * 1.13), 0.10, 0.05, st, 30 * sg, d=(0, 1, 0), n=10)

        def wrap(box, z0, z1, a0, a1, r, turn, n=8, m=3):
            """Something stuck round the barrel between two angles from above (to the left positive)."""
            x0, y0, x1, y1 = box

            def fn(s, t):
                a = rad(lerp(a0, a1, t))
                q = r + 0.02 * smooth(0.06, 0.0, min(s, 1 - s) * abs(z1 - z0))
                return (math.sin(a) * q, math.cos(a) * q, lerp(z0, z1, s))

            def uv(s, t):
                return atlas.uv(lerp(x1 - 2, x0 + 2, t), lerp(y1 - 2, y0 + 2, s)) if turn else atlas.uv(lerp(x0 + 2, x1 - 2, s), lerp(y1 - 2, y0 + 2, t))
            fk.sheet(v, fn, linspace(0, 1, m), linspace(0, 1, n), N_, uv, 0.012, lower=False)
        k = math.degrees(1.9 / 1.16)
        wrap([FINDS["torch"][i] for i in (0, 1, 2, 3)], 5.72, 2.26, 90 + k / 2, 90 - k / 2, 1.17, True, 9, 3)
        k = math.degrees(1.35 / 1.17)
        wrap(FINDS["warn"], 1.98, 6.18, -72 - k / 2, -72 + k / 2, 1.225, False, 7, 4)
        # ring to hang it up by
        v.torus(0.62, 0.075, (0, -0.55, -0.16), 22, 6, st, axis=(0.10, 0.32, 1))
        v.box(0.30, 0.22, 0.12, (0, 0.02, -0.12), st, c=0.03)
    with c.at(m=kit.Matrix.Translation(o) @ kit.frame(tuple(ax), UP)):
        c.lathe([(0, -0.12), (0.95, -0.12), (1.16, 0.2), (1.16, 7.1), (1.80, 8.3), (1.86, 8.5), (1.86, 9.8), (1.70, 10.05), (0, 10.05)], 16, smooth=True)
    q = o + ax * 10.45
    p.mark("lamp_1_spot", q, tuple(ax))


# ---------------------------------------------------------------- Dale's reading glasses

LX, LW, LH, RIM = 2.45, 1.80, 1.46, 0.34          # middle of a glass, half its width and height, thickness of the frame
SINK = 0.09


def eye(k=0.0, n=32):
    """Outline of a glass, seen by somebody it looks at; k metres larger. Below in the middle first."""
    out = []
    for i in range(n):
        a = -math.pi / 2 + TAU * i / n
        c, s = math.cos(a), math.sin(a)
        q = (abs(c) ** 3.0 + abs(s) ** 3.0) ** (-1 / 3.0)
        x, y = c * q * (LW + k), s * q * (LH + k)
        x *= 1 - 0.075 * (1 - y / LH) * 0.5          # narrower below
        y += 0.10 * (x / LW) * (1 if y > 0 else 0.0) * (y / LH)
        out.append((x, y))
    return out


def shellac(along, across):
    """Place in the tortoiseshell: shares of its length and width, turning back where it ends."""
    x0, y0, x1, y1 = FINDS["tort"]
    fold = lambda q: q % 2.0 if q % 2.0 <= 1.0 else 2.0 - q % 2.0          # noqa: E731
    return atlas.uv(lerp(x0 + 5, x1 - 5, fold(across)), lerp(y0 + 5, y1 - 5, fold(along)))


def tort(g, i0, k=0.9):
    """Lays the tortoiseshell on what has been built since face i0, by metres, turning back where it ends."""
    if g.iscol:
        return
    x0, y0, x1, y1 = FINDS["tort"]
    fold = lambda q: q % 2.0 if q % 2.0 <= 1.0 else 2.0 - q % 2.0          # noqa: E731
    for f in range(i0, len(g.F)):
        if g.mats[g.FM[f]] != N_:
            continue
        P = [Vector(g.P[i]) for i in g.F[f]]
        n = kit.newell(P)
        a, b = (0, 1) if abs(n.z) > max(abs(n.x), abs(n.y)) else (1, 2) if abs(n.x) > abs(n.y) else (0, 2)
        g.FU[f] = tuple(atlas.uv(lerp(x0 + 4, x1 - 4, fold(q[a] * k / 2.1 + 0.3)), lerp(y0 + 4, y1 - 4, fold(q[b] * k / 4.2 + 0.1))) for q in P)


def glasses(p):
    v, c = p.v, p.c
    zc = LH + RIM - SINK
    n = 32
    lean = rad(7)          # the upper edge leans away from whoever comes
    put = lambda x, d, z: Vector((x, d * math.cos(lean) + z * math.sin(lean), z * math.cos(lean) - d * math.sin(lean)))          # noqa: E731
    # the two rims: a rounded bar round each glass
    sec = [(0.0, -0.13), (0.05, -0.20), (0.29, -0.20), (RIM, -0.12), (RIM, 0.12), (0.29, 0.20), (0.05, 0.20), (0.0, 0.13)]          # outward, depth (towards the arms)
    I = {k: eye(k, n) for k, _ in sec}
    for sx in (-1, 1):
        R = [[put(sx * LX + sx * I[k][i][0], d, zc + I[k][i][1]) for k, d in sec] for i in range(n)]
        with v.part(b=0.5):
            for i in range(n):
                for j in range(len(sec)):
                    a, b = (i + 1) % n, (j + 1) % len(sec)
                    f = [R[i][j], R[a][j], R[a][b], R[i][b]]
                    m = sum(R[i], Vector()) / 8
                    e = i + (5 if sx < 0 else 11)          # goes round without a seam: there and back twice, never in line with the shape
                    u = [shellac(s / 8, 0.12 + t / 4 * 0.55) for s, t in ((e, j), (e + 1, j), (e + 1, j + 1), (e, j + 1))]
                    v.face(f, N_, u, smooth=True, out=sum(f, Vector()) / 4 - (m + sum(R[a], Vector()) / 8) / 2, wear=0.5 if j in (0, 1, 2, 4, 5, 6) else 0.1)
    # bridge, and the plates the arms are screwed to
    i0 = len(v.F)
    q = [put(x, -0.02, zc + z) for x, z in ((-LX + LW + 0.12, 0.38), (-0.36, 0.66), (0.0, 0.74), (0.36, 0.66), (LX - LW - 0.12, 0.38))]
    v.tube(q, 0.19, 8, N_, squash=1.0)
    for sx in (-1, 1):
        x = sx * (LX + LW + RIM + 0.10)
        a = put(x - sx * 0.30, 0.0, zc + 0.92)
        v.box(0.86, 0.40, 0.66, a, N_, c=0.10)
        with v.at(*a):
            with v.at(sx * 0.36, 0.30, 0, rz=0):
                v.box(0.16, 0.42, 0.46, (0, 0, 0), M("steel"), c=0.03)
                v.cyl(0.085, 0.52, (0, 0.16, -0.26), 8, M("steel"))
    tort(v, i0)
    # arms: back, then down behind an ear that is not there
    arms = []
    for sx in (-1, 1):
        x = sx * (LX + LW + RIM + 0.16)
        a = put(x, 0.45, zc + 0.92)
        z0 = a.z
        out = 0.35 if sx > 0 else 0.10
        P = [Vector((x, a.y, z0)), Vector((x + sx * 0.10, 2.4, z0 - 0.34)), Vector((x + sx * out, 4.6, z0 - 0.78)), Vector((x + sx * out, 6.3, z0 - 1.20)),
             Vector((x + sx * (out - 0.10), 7.3, z0 - 1.72)), Vector((x + sx * (out - 0.25), 8.2, z0 - 2.36)), Vector((x + sx * (out - 0.40), 8.95, 0.16))]
        arms.append(P)
        W = [0.62, 0.46, 0.40, 0.42, 0.50, 0.54, 0.34]
        with v.part(b=0.6):
            rings = []
            for i, q in enumerate(P):
                t = (P[min(i + 1, 6)] - P[max(i - 1, 0)]).normalized()
                u = Vector((1, 0, 0))
                w = u.cross(t).normalized()
                if w.z < 0:
                    w = -w
                h, d = W[i] / 2, 0.115
                rings.append([q + u * e + w * k for e, k in ((-d, -h * 0.6), (-d * 0.6, -h), (d * 0.6, -h), (d, -h * 0.6), (d, h * 0.6), (d * 0.6, h), (-d * 0.6, h), (-d, h * 0.6))])
            way = [0.0]
            for a, b in zip(P, P[1:]):
                way.append(way[-1] + (b - a).length)
            way = [w / way[3] if i <= 3 else 1 + (w - way[3]) / (way[-1] - way[3]) for i, w in enumerate(way)]
            for i in range(6):
                for j in range(8):
                    b = (j + 1) % 8
                    f = [rings[i][j], rings[i][b], rings[i + 1][b], rings[i + 1][j]]
                    u = [shellac(s, (0.2 if sx < 0 else 1.1) + t / 4 * 0.6) for s, t in ((way[i], j), (way[i], j + 1), (way[i + 1], j + 1), (way[i + 1], j))]
                    v.face(f, N_, u, smooth=True, out=sum(f, Vector()) / 4 - (P[i] + P[i + 1]) / 2, wear=0.4)
            for k, o in ((0, P[0] - P[1]), (-1, P[-1] - P[-2])):
                m = sum(rings[k], Vector()) / 8
                v.face(rings[k], N_, [shellac(0.5 + (q - m).z * 0.2, 0.5 + (q - m).x * 0.4) for q in rings[k]], out=o, wear=0.5)
    # somebody mended the bridge
    with v.at(m=kit.Matrix.Translation(put(0.02, -0.02, zc + 0.735)) @ kit.mat_rot(0, 90, 0)):
        for k, r in ((-0.20, 0.235), (0.02, 0.25), (0.17, 0.225)):
            v.lathe([(r - 0.02, k - 0.26), (r, k - 0.24), (r + 0.012, k), (r, k + 0.24), (r - 0.02, k + 0.26)], 10, M("tape"), wear=0.3)
    # one glass is still in it, cracked
    O = eye(0.03, n)
    for d, sg in ((-0.05, -1), (0.05, 1)):
        v.face([put(-LX - x, d, zc + z) for x, z in O], M("glass"), out=put(0, sg, 0))
    # somebody's heel: knocked at the outer corner, from there it has run across
    r = kit.random.Random(9)
    x0, y0, x1, y1 = FINDS["cards"][1]
    pale = [atlas.uv(lerp(x0, x1, a), lerp(y0, y1, b)) for a, b in ((0.30, 0.20), (0.36, 0.20), (0.36, 0.26), (0.30, 0.26))]          # the empty part of an ace
    within = lambda q: kit.inside((-(q.x + LX), q.z - zc), O)          # noqa: E731

    def line(a, b, w0, w1):
        t = (b - a).normalized()
        s = Vector((-t.z, 0, t.x))
        for sg in (-1, 1):
            v.face([put(q.x, 0.057 * sg, q.z) for q in (a - s * w0, b - s * w1, b + s * w1, a + s * w0)], N_, pale, out=put(0, sg, 0), dirt=4.0)

    def crack(q, a, w, bend, forks):
        """From q in direction a until it meets the rim."""
        q, L = Vector(q), 0.0
        while True:
            a += bend + r.gauss(0, 0.07)
            step = r.uniform(0.34, 0.60)
            d = Vector((math.cos(a), 0, math.sin(a)))
            out = not within(q + d * step)
            if out:
                step = lines.solve(lambda k: 0.0 if within(q + d * k) else 1.0, 0.5, 0.0, step)
            line(q, q + d * step, w, w * 0.90)
            q, w, L = q + d * step, w * 0.90, L + step
            if out:
                return
            for at, turn in forks:
                if L - step < at <= L:
                    crack(q, a + turn, w * 0.8, r.uniform(-0.05, 0.05), ())
    hit = Vector((-LX - LW * 0.90, 0, zc + LH * 0.62))
    for a, w, bend, forks in ((4, 0.020, -0.03, ((1.6, -0.55), )), (-27, 0.030, 0.02, ((0.9, 0.42), (2.4, -0.60))), (-58, 0.026, -0.02, ((1.2, 0.50), ))):
        crack(hit, rad(a), w, bend, forks)
    P = [hit + Vector(q) for q in ((-0.16, 0, 0.20), (-0.10, 0, -0.26), (0.10, 0, -0.20), (0.16, 0, -0.04), (0.30, 0, 0.02), (0.14, 0, 0.12), (0.12, 0, 0.26))]
    for sg in (-1, 1):
        v.face([put(q.x, 0.058 * sg, q.z) for q in P], N_, [pale[i % 4] for i in range(len(P))], out=put(0, sg, 0), dirt=4.0)
    # the other one has fallen out
    with v.at(6.4, -4.6, 0.02, rz=34, rx=1.5):
        E2 = eye(0.0, 24)
        dome = lambda x, y: 0.10 * (1 - (x / LW) ** 2 * 0.5 - (y / LH) ** 2 * 0.5)          # noqa: E731
        with v.part():
            v.face([(x, y, 0.05 + dome(x, y)) for x, y in E2], M("glass"), out=UP, smooth=True)
            for i in range(24):
                a, b = E2[i], E2[(i + 1) % 24]
                v.face([(*a, 0.0), (*b, 0.0), (*b, 0.05 + dome(*b)), (*a, 0.05 + dome(*a))], M("glass"), out=(a[0] + b[0], a[1] + b[1], 0))
    # collision
    m = RIM / 2
    P = eye(m, n)
    for sx in (-1, 1):
        for i in range(0, n, 2):
            a, b = P[i], P[(i + 2) % n]
            if (a[1] + b[1]) / 2 < -LH * 0.80:          # what one drives over is a soft bump, below
                continue
            c.bar(put(sx * LX + sx * a[0], 0, zc + a[1]), put(sx * LX + sx * b[0], 0, zc + b[1]), RIM + 0.02, 0.44, up=put(0, 1, 0), ext=0.04)
    y = put(0, 0, 0.1).y
    bump = [(-1.15, -0.05), (1.15, -0.05), (0.62, 0.13), (0.24, 0.23), (-0.24, 0.23), (-0.62, 0.13)]
    with c.part():
        X = (-LX - LW - RIM + 0.15, LX + LW + RIM - 0.15)
        A, B = [Vector((X[0], y + a, z)) for a, z in bump], [Vector((X[1], y + a, z)) for a, z in bump]
        mid = (sum(A, Vector()) + sum(B, Vector())) / 12
        for i in range(6):
            j = (i + 1) % 6
            q = [A[i], A[j], B[j], B[i]]
            c.face(q, smooth=True, out=sum(q, Vector()) / 4 - mid)
        c.face(A, out=(-1, 0, 0))
        c.face(B, out=(1, 0, 0))
    c.bar(put(-LX + LW, 0, zc + 0.6), put(LX - LW, 0, zc + 0.6), 0.5, 0.5)
    O2 = [put(-LX - x, 0, zc + z) for x, z in eye(0.05, 16)]
    d = put(0, 0.10, 0)
    with c.part():
        c.face([q - d for q in O2], out=-d)
        c.face([q + d for q in O2], out=d)
        for i in range(16):
            a, b = O2[i], O2[(i + 1) % 16]
            q = [a - d, b - d, b + d, a + d]
            c.face(q, out=(a + b) / 2 - sum(O2, Vector()) / 16)
    for P in arms:
        for a, b in ((0, 2), (2, 3), (3, 5), (5, 6)):
            c.bar(P[a], P[b], 0.42 if a < 5 else 0.5, 0.5, up=(1, 0, 0), ext=0.05)


# ---------------------------------------------------------------- the house of cards

CW, CH, CT = 4.03, 5.63, 0.045


def playing_card(g, face, m, bow=0.0):
    """One card round the local origin: X across, Y along, its face to +Z. m = where it goes."""
    O = kit.rrect(-CW / 2, -CH / 2, CW / 2, CH / 2, 0.23, 3)
    z = lambda x, y: bow * (1 - (2 * x / CW) ** 2) - bow * 0.5          # noqa: E731

    def uv(box, flip):
        x0, y0, x1, y1 = box
        s = -1 if flip else 1
        return lambda x, y: atlas.uv(lerp(x0 + 2, x1 - 2, 0.5 + s * x / CW), lerp(y1 - 2, y0 + 2, 0.5 + y / CH))
    with g.at(m=m), g.part():
        if g.iscol:
            g.box(CW, CH, 0.10, (0, 0, 0))
            return
        P, T = kit.triangulate(kit.dens(O, 2.9), step=1.45 if abs(bow) > 0.01 else None)
        for down, box in ((False, FINDS["cards"][face]), (True, FINDS["cards"][0])):
            u = uv(box, down)
            for t in T:
                q = [(P[i][0], P[i][1], z(*P[i]) + (-CT / 2 if down else CT / 2)) for i in (reversed(t) if down else t)]
                g.face(q, N_, [u(a, b) for a, b, _ in q], smooth=True)
        u = uv(FINDS["cards"][face], False)
        O = kit.dens(O, 2.9)
        for i in range(len(O)):
            a, b = O[i], O[(i + 1) % len(O)]
            g.face([(*a, z(*a) - CT / 2), (*b, z(*b) - CT / 2), (*b, z(*b) + CT / 2), (*a, z(*a) + CT / 2)], N_, [u(*a), u(*b), u(b[0] * 0.98, b[1] * 0.98), u(a[0] * 0.98, a[1] * 0.98)],
                   wear=0.6)


def card_house(p):
    """Three storeys, and the first ones that did not hold."""
    r = kit.random.Random(12)
    al = 19.5
    hb, up = CH * math.sin(rad(al)), CH * math.cos(rad(al))
    step = 2 * hb + 0.06
    k = [0]
    faces = [3, 4, 5, 2, 1, 4, 3, 5, 2, 4, 3, 1, 5, 2, 4, 3, 2, 5]

    def card(m, bow=0.0):
        at = m @ Vector((0, 0, 0))
        k[0] += 1
        v, c = p.moving("card_%d" % k[0], at, 30 + k[0])
        for g in (v, c):
            playing_card(g, faces[(k[0] - 1) % len(faces)], m, bow)
    T, Rt = kit.Matrix.Translation, kit.mat_rot

    def pair(x, z):
        for sg in (-1, 1):          # leaning against each other, the long side up; its face to the outside or to the inside
            y = r.uniform(-0.10, 0.10)
            flip = 180 if r.random() < 0.5 else 0
            m = T((x + sg * (hb / 2 + 0.055), y, z + up / 2 + 0.03)) @ Rt(0, -sg * al, 0) @ Rt(0, 90, 0) @ Rt(0, 0, 90) @ Rt(0, flip, r.uniform(-1.2, 1.2))
            card(m, r.uniform(-0.05, 0.05))
    z = 0.0
    for n in (3, 2, 1):
        for i in range(n):
            pair((i - (n - 1) / 2) * step, z)
        z += up + 0.07
        if n > 1:
            for i in range(n - 1):
                lie = z + 0.06 * (i % 2)
                x = (i - (n - 2) / 2) * (step * 1.18)
                card(T((x, r.uniform(-0.15, 0.15), lie + 0.03)) @ Rt(0, 0, 90 + r.uniform(-2.5, 2.5)) @ Rt(0, 180 * (i % 2), 0))
            z += 0.17
    for x, y, t, f in ((8.9, -3.2, 38, 0), (-9.4, 2.4, -61, 180), (7.7, 4.6, 104, 0)):
        card(T((x, y, 0.075)) @ Rt(0, f, t), 0.07 if f == 0 else -0.07)


# ---------------------------------------------------------------- two sprues, stood up to dry

SL, SB, SR = 10.9, 12.6, 0.17
LEAN = 17.5


def wheel(g, r, mat):
    if g.iscol:
        g.cyl(r, 0.4, (0, 0, -0.2), 10)
        return
    with g.part():
        g.lathe([(0, -0.20), (r * 0.94, -0.20), (r, -0.12), (r, 0.12), (r * 0.94, 0.20), (r * 0.70, 0.20), (r * 0.66, 0.06), (r * 0.60, 0.10), (r * 0.52, 0.02), (r * 0.22, 0.02), (r * 0.20, 0.16), (0, 0.18)], 18, mat, wear=0.35)
        for k in range(5):
            with g.at(0, 0, 0, rz=72 * k):
                g.box(r * 0.17, r * 0.42, 0.10, (0, r * 0.40, 0.07), mat, faces="xXZ", wear=0.6)


def torus(g, R, r, mat, n=18, m=6):
    if not g.iscol:
        g.torus(R, r, (0, 0, 0), n, m, mat)


def part_of(g, what, mat):
    """Parts of a lorry, 1:24, lying in the plane of the sprue round the local origin."""
    col = g.iscol
    if what == "wheel":
        wheel(g, 0.98, mat)
    elif what == "steer":
        if col:
            g.box(1.5, 1.5, 0.3)
            return
        torus(g, 0.70, 0.085, mat, 20)
        g.cyl(0.17, 0.26, (0, 0, -0.13), 10, mat, c=0.04)
        for a in (90, 215, 325):
            g.bar((0, 0, 0), (0.68 * math.cos(rad(a)), 0.68 * math.sin(rad(a)), 0), 0.13, 0.08, mat, up=UP)
    elif what == "seat":
        if col:
            g.box(1.6, 3.2, 0.5)
            return
        fk.tablet(g, kit.rrect(-0.78, -0.55, 0.78, 1.35, 0.35, 3), -0.18, 0.22, 0.14, 0.08, 2, mat)
        fk.tablet(g, kit.rrect(-0.80, -1.60, 0.80, -0.62, 0.30, 3), -0.18, 0.44, 0.16, 0.08, 2, mat)
        fk.tablet(g, kit.rrect(-0.40, 1.44, 0.40, 1.92, 0.18, 3), -0.10, 0.20, 0.10, 0.05, 2, mat)
        for x in (-0.36, 0.0, 0.36):
            g.box(0.07, 1.4, 0.05, (x, 0.40, 0.235), mat, faces="xXyYZ", wear=0.8)
    elif what == "door":
        o = [(-1.55, -1.75), (1.35, -1.75), (1.55, -1.45), (1.55, 0.15), (0.95, 1.70), (-1.35, 1.70), (-1.55, 1.50)]
        if col:
            g.box(3.1, 3.5, 0.3)
            return
        g.plate(o, 0.20, mat, holes=[[(-1.20, 0.20), (1.18, 0.20), (0.72, 1.38), (-1.20, 1.38)]], c=0.05, z=-0.10)
        g.box(0.52, 0.13, 0.10, (0.95, -0.20, 0.14), mat, c=0.03)
        g.box(2.7, 0.06, 0.05, (0, -1.10, 0.115), mat, faces="xXyYZ", wear=0.8)
    elif what == "bumper":
        if col:
            g.box(5.0, 0.7, 0.6)
            return
        g.tube([(-2.5, -0.42, -0.1), (-2.42, -0.08, 0.0), (-2.1, 0.0, 0.05), (2.1, 0.0, 0.05), (2.42, -0.08, 0.0), (2.5, -0.42, -0.1)], 0.27, 8, mat, uvrand=False)
        for x in (-1.1, 1.1):
            g.box(0.34, 0.86, 0.5, (x, 0.02, 0.08), mat, c=0.09)
    elif what == "frame":          # chassis
        if col:
            g.box(6.6, 2.3, 0.4)
            return
        for y in (-0.95, 0.95):
            g.bar((-3.2, y, 0), (3.2, y, 0), 0.34, 0.30, mat, up=UP, c=0.05)
        for x in (-3.0, -1.7, -0.3, 1.2, 2.9):
            g.bar((x, -0.95, 0), (x, 0.95, 0), 0.24, 0.22, mat, up=UP, c=0.04)
        for x in (-2.35, 2.05):
            g.bar((x, -1.5, 0.12), (x, 1.5, 0.12), 0.20, 0.20, mat, up=UP, c=0.04)
        g.cyl(0.34, 1.2, (-0.95, 0, -0.1), 10, mat, c=0.06, axis=(1, 0, 0))
    elif what == "exhaust":
        if col:
            g.box(5.6, 1.4, 0.5)
            return
        g.tube([(-2.7, -0.55, 0), (-1.9, -0.55, 0), (-1.5, -0.2, 0), (-0.9, 0.1, 0), (2.0, 0.1, 0), (2.4, 0.32, 0), (2.75, 0.55, 0)], 0.13, 7, mat, uvrand=False)
        g.cyl(0.36, 1.9, (-0.6, 0.1, 0), 12, mat, c=0.09, axis=(1, 0, 0))
    elif what == "grille":
        if col:
            g.box(3.0, 1.5, 0.3)
            return
        for y in (-0.62, 0.62):
            g.box(2.9, 0.20, 0.26, (0, y, 0), mat, c=0.05)
        for x in (-1.36, 1.36):
            g.box(0.20, 1.24, 0.26, (x, 0, 0), mat, c=0.05)
        for k in range(8):
            g.box(0.09, 1.1, 0.16, (-1.05 + 0.30 * k, 0, 0), mat, wear=0.6)
    elif what == "hat":          # every kit has a driver, this one's has not been found
        if col:
            g.box(2.5, 1.9, 0.6)
            return
        up = lambda a, r: 0.16 * (r / 1.2) ** 3 * math.cos(2 * a)          # noqa: E731
        fk.spin(g, [(1.22, -0.03), (1.24, 0.02), (1.18, 0.05), (0.66, 0.02), (0.60, 0.10), (0.56, 0.62), (0.46, 0.80), (0.22, 0.74), (0.0, 0.66)], 20, mat, lambda t, j: (t * 6, j * 0.3), 0.3, z=up)
        fk.spin(g, [(0.0, 0.0), (0.66, -0.05), (1.22, -0.03)], 20, mat, lambda t, j: (t * 6, j * 0.3), 0.0, z=up)


# part, place, turned by; then where it hangs on
LAY = [[("wheel", (-9.5, 1.95), 0), ("wheel", (-7.25, 1.95), 0), ("wheel", (-9.5, 4.55), 0), ("wheel", (-7.25, 4.55), 0), ("steer", (-5.0, 5.0), 0), ("grille", (-5.45, 2.3), 90),
        ("door", (5.8, 2.75), 0), ("seat", (9.1, 3.1), 0), ("frame", (0.0, 8.9), 0), ("bumper", (0.0, 11.35), 0), ("exhaust", (-7.3, 8.0), 0), ("bumper", (-7.3, 10.9), 180),
        ("hat", (5.6, 8.7), 12), ("seat", (9.0, 9.4), 180)],
       [("frame", (-7.3, 8.6), 0), ("exhaust", (-7.3, 11.1), 0), ("door", (-7.2, 3.3), 180), ("wheel", (5.3, 1.95), 0), ("wheel", (5.3, 4.55), 0), ("wheel", (7.6, 1.95), 0), ("seat", (9.6, 3.6), 0),
        ("bumper", (0.0, 7.6), 0), ("grille", (-1.4, 9.8), 0), ("steer", (2.2, 9.9), 0), ("door", (6.0, 9.4), 0), ("hat", (9.2, 8.3), -20), ("wheel", (9.3, 11.0), 0)]]
REACH = {"wheel": (0.95, 0.95), "steer": (0.75, 0.75), "seat": (0.78, 1.6), "door": (1.55, 1.72), "bumper": (2.45, 0.25), "frame": (3.2, 1.45), "exhaust": (2.7, 0.5), "grille": (1.45, 0.7), "hat": (1.2, 1.15)}
GATE = 5.7


def sprue(g, which, mat):
    """One frame in its own plane: X along it, Y up, Z to the outside; the bay in the middle below is empty."""
    col = g.iscol
    b0, b1 = SR, SB - SR

    def run(a, b, r=SR, n=8):
        if col:
            g.bar((*a, 0), (*b, 0), 2 * r, 2 * r, up=UP)
        else:
            g.tube([(*a, 0), (*b, 0)], r, n, mat, uvrand=False, caps=r < 0.1, wear=0.3)
    q = kit.rrect(-SL, b0, SL, b1, 0.9, 3)
    if col:
        for a, b in (((-SL, b0), (-SL, b1)), ((SL, b0), (SL, b1)), ((-SL, b1), (SL, b1))):
            run(a, b)
    else:
        g.tube([(x, y, 0) for x, y in q], SR, 8, mat, closed=True, uvrand=False, wear=0.3)
    for x in (-3.75, 3.75):
        run((x, b0), (x, b1))
    run((-3.75, GATE), (3.75, GATE))
    run((-SL, 6.6), (-3.75, 6.6))
    run((3.75, 6.6), (SL, 6.6))
    for what, (x, y), turn in LAY[which]:
        with g.at(x, y, 0, rz=turn):
            part_of(g, what, mat)
        if col:
            continue
        w, h = REACH[what]
        if turn % 180 == 90:
            w, h = h, w
        # little bars to the nearest runners
        near = []
        for k in (-SL, -3.75, 3.75, SL):
            near.append((abs(k - x) - w, (x + math.copysign(w * 0.92, k - x), y), (k, y)))
        for k in (b0, 6.6 if abs(x) > 3.75 else GATE, b1):
            near.append((abs(k - y) - h, (x, y + math.copysign(h * 0.92, k - y)), (x, k)))
        near = sorted(q for q in near if q[0] > 0.05)[:2]
        for d, a, b in near:
            g.tube([(*a, 0), (*b, 0)], 0.075, 5, mat, uvrand=False, caps=False, wear=0.4, radii=[0.06, 0.10])
    if col:
        return
    r = kit.random.Random(which)
    for x, y, dx, dy in ((-3.75, 2.2, 1, 0), (3.75, 3.4, -1, 0), (-1.2, GATE, 0, -1), (1.6, GATE, 0, -1), (3.75, 1.5, -1, 0)):          # stubs of what has been cut out
        L = r.uniform(0.22, 0.42)
        g.tube([(x, y, 0), (x + dx * L, y + dy * L, 0)], 0.09, 5, mat, uvrand=False, wear=0.5)
    with g.at(-5.9 if which else 5.9, SB - 0.62, 0):          # who made it
        g.box(2.2, 0.90, 0.16, (0, 0, 0), mat, c=0.03)
        with g.at(0, 0, 0.08):
            fk.patch(g, N_, FINDS["tab"], 2.03, 0.75, 0.012)


def sprue_gate(p):
    v, c = p.v, p.c
    al = rad(LEAN)
    hb = SB * math.sin(al) + 0.20
    s, k = math.sin(al), math.cos(al)
    for i, sx in enumerate((-1, 1)):
        a, b, n = Vector((0, sx, 0)), Vector((-sx * s, 0, k)), Vector((sx * k, 0, s))
        m = kit.Matrix(((a.x, b.x, n.x, sx * hb), (a.y, b.y, n.y, 0), (a.z, b.z, n.z, 0.02), (0, 0, 0, 1)))
        for g in (v, c):
            with g.at(m=m):
                sprue(g, i, M("red") if i else M("clip"))
        # the runner on the floor: a soft bump
        x = sx * (hb - SR * s)
        bump = [(-0.95, -0.05), (0.95, -0.05), (0.50, 0.14), (0.18, 0.25), (-0.18, 0.25), (-0.50, 0.14)]
        A, B = [Vector((x + u, -SL - 0.1, z)) for u, z in bump], [Vector((x + u, SL + 0.1, z)) for u, z in bump]
        mid = (sum(A, Vector()) + sum(B, Vector())) / 12
        with c.part():
            for i_ in range(6):
                j = (i_ + 1) % 6
                q = [A[i_], A[j], B[j], B[i_]]
                c.face(q, smooth=True, out=sum(q, Vector()) / 4 - mid)
            c.face(A, out=(0, -1, 0))
            c.face(B, out=(0, 1, 0))
    # a clothes peg holds them together
    z = SB * k - 0.95
    for y in (2.4,):
        with v.at(0, y, z, rz=7):
            for sx in (-1, 1):
                i0 = len(v.F)
                O = [(0.10, 0.0), (0.62, 0.05), (0.74, 1.2), (0.70, 2.2), (0.98, 4.5), (0.66, 4.6), (0.30, 2.4), (0.30, 1.9), (0.44, 1.6), (0.44, 1.1), (0.16, 0.8)]
                P, T = kit.triangulate(O)
                with v.part(b=0.4 + 0.2 * sx):
                    for sy in (-1, 1):
                        for t in T:
                            v.face([(sx * P[i][0], sy * 0.36, P[i][1]) for i in t], M("wood"), out=(0, sy, 0))
                    for i in range(len(O)):
                        a, b = O[i], O[(i + 1) % len(O)]
                        q = [(sx * a[0], -0.36, a[1]), (sx * b[0], -0.36, b[1]), (sx * b[0], 0.36, b[1]), (sx * a[0], 0.36, a[1])]
                        v.face(q, M("wood"), out=(sx * (b[1] - a[1]), 0, a[0] - b[0]), wear=0.6)
                for f in range(i0, len(v.F)):
                    v.FU[f] = tuple(fk.wood("raw", (v.P[q][2]) + 3 * sx, 1.0 + v.P[q][0] + 0.7 * v.P[q][1]) for q in v.F[f])
            v.tube([(0.30 * math.cos(a), -0.36 + 0.72 * a / (TAU * 3), 2.05 + 0.30 * math.sin(a)) for a in linspace(0, TAU * 3, 28)], 0.055, 5, M("steel"), uvrand=False)
            for sx in (-1, 1):
                v.tube([(0.28 * sx, sx * 0.40, 2.05), (0.80 * sx, sx * 0.40, 1.55), (0.80 * sx, sx * 0.05, 1.5)], 0.055, 5, M("steel"), uvrand=False)
    c.box(1.7, 0.72, 4.4, (0, 2.4, z + 2.3))


def BUILD(sid):
    o = {"record_warped": dict(reach=4.0, sharp=60), "poster_curl": dict(reach=5.0, sharp=70), "magazines": dict(reach=2.0, sharp=50), "torch": dict(reach=2.0), "glasses": dict(reach=1.6, sharp=45),
         "card_house": dict(reach=3.0), "sprue_gate": dict(reach=2.0)}.get(sid, dict(reach=2.0))
    p = fk.Piece(sid, seed=1200 + IDS.index(sid), **o)
    fn = {"steel_rule_ramp": lambda q: steel_rule(q, True)}.get(sid) or globals()[sid]
    fn(p)
    return p
