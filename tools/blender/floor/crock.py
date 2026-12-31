"""Vessels: the brewery's ashtray with a piece out of it, two bottles, a tin somebody stood on, a mug, a litre of magnolia, a roll of tape,
and a glass with teeth in it. Lying things have their mouths toward -Y, so one drives in toward +Y."""
import math

import atlas
import bits
import fk
import kit
import lines
from atlas import GOODS1, GOODS2, LITTER
from fk import M, UP, Vector, lerp, linspace, rad
from kit import smooth, smoother

IDS = ["ashtray", "bottle_lying", "bottle_broken", "can_crushed", "mug_lying", "paint_tin", "tape_roll", "false_teeth_glass"]
SHOTS = {}
TAU = math.tau


def band_uv(row, period=15.07):
    """Metres along a strip that repeats, share of its height (0 below)."""
    y0, y1 = GOODS1[row]
    return lambda s, t: (s / period, 1.0 - lerp(y1 - 2.0, y0 + 2.0, max(0.0, min(1.0, t))) / 2048.0)


wavy = bits.wavy


# ---------------------------------------------------------------- ashtray

RO, RI, RA = 7.19, 2.2, 6.0          # outer radius, flat floor, radius of the way up
FLOOR = 0.35


def bowl(r):
    """Height of the inside at the radius r."""
    return FLOOR if r <= RI else FLOOR + RA - math.sqrt(RA * RA - (r - RI) ** 2)


ZT = bowl(6.55)
GAP0, GAP1 = rad(270 - 35), rad(270 + 35)          # what is missing, seen from the middle
CUT = 3.0                                          # its inner end


def tray_profile():
    """(radius, height, strip, share of the strip's height) round the section, from the cut over the rim and down the outside to below."""
    P = []
    for r in linspace(CUT, 6.55, 13):
        P.append((r, bowl(r)))
    for a in (110, 80, 50, 20, -10):
        P.append((6.86 + 0.33 * math.cos(rad(a)), ZT + 0.10 + 0.24 * math.sin(rad(a))))
    P += [(RO - 0.02, 1.90), (RO - 0.06, 1.35), (RO - 0.12, 0.80), (RO - 0.20, 0.34), (RO - 0.36, 0.10), (RO - 0.62, 0.0), (RO - 1.15, 0.0), (RO - 1.35, 0.16), (CUT, 0.10)]
    return P


def rests(a, r, z):
    """Three hollows in the rim for cigarettes."""
    if r > 6.0 and z > 1.6:
        for c in (90, 218, 322):
            d = ((a - rad(c) + math.pi) % TAU - math.pi) * 6.9
            if abs(d) < 0.70:
                z = min(z, ZT + 0.36 - 0.52 * smoother(1.25 * (1 - abs(d) / 0.70)))
    return z


def jag(e, r, z, k=1.0):
    """How far (metres along the way round) the break runs beside the straight line."""
    return k * (0.34 * kit.fbm((r * 0.9, z * 1.1, e * 7.0), 1.0, 3, 11 + e) + (0.22 if e else -0.18) * math.sin(r * 1.35 + e))


def broken(g, R2, pos, out):
    """Face where it broke: grainy earth, a skin of glaze round it. R2 = (radius, height) round the section, pos(r, z) = its place."""
    if g.iscol:
        P2, T = kit.triangulate(kit.ccw(R2))
        for t in T:
            g.face([pos(*P2[k]) for k in t], out=out)
        return
    n = len(R2)
    ccw = kit.area2(R2) > 0
    In = kit.offset(R2 if ccw else R2[::-1], 0.12)
    In = In if ccw else In[::-1]
    row = band_uv("snap", 16.0)
    s = 0.0

    def deep(q, rim=False):
        r, z = q
        d = 0.05 if rim else 0.07 + 0.16 * (0.5 + 0.5 * kit.fbm((r * 1.7, z * 1.7, 3.0), 1.0, 3, 23))
        return pos(r, z) - out * d
    for i in range(n):
        j = (i + 1) % n
        L = math.dist(R2[i], R2[j])
        g.face([pos(*R2[i]), pos(*R2[j]), deep(In[j], True), deep(In[i], True)], M("goods1"), [row(s, 1.0), row(s + L, 1.0), row(s + L, 0.62), row(s, 0.62)], out=out, wear=0.4)
        s += L
    P2, T = kit.triangulate(kit.ccw(In), step=0.42, jitter=0.3)
    edge = {(round(a, 4), round(b, 4)) for a, b in In}
    with g.part():
        for t in T:
            g.face([deep(P2[k], (round(P2[k][0], 4), round(P2[k][1], 4)) in edge) for k in t], M("earth"), out=out, smooth=True)


def ring(g, A0, A1, n, fine, off0=0.0, off1=0.0, prof=None, k=1.0):
    """Part of the tray between two broken faces."""
    P = prof or tray_profile()
    Q = len(P)
    acc = [0.0]
    for i in range(1, Q):
        acc.append(acc[-1] + math.dist(P[i], P[i - 1]))
    rim = 15 if not prof else 5          # number of the point on top of the rim
    tray, band = band_uv("tray"), band_uv("band")
    us = linspace(A0, A1, n)
    if fine:
        us = sorted(set(us + [rad(a + d) for a in (90, 218, 322) for d in (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6) if A0 < rad(a + d) < A1] + [rad(a + d + 360) for a in (90, 218, 322) for d in (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6) if A0 < rad(a + d + 360) < A1]))
        us = [u for i, u in enumerate(us) if i in (0, len(us) - 1) or min(abs(u - rad(a + d + t)) for a in (90, 218, 322) for d in range(-6, 7) for t in (0, 360)) < 1e-6 or all(abs(u - rad(a + t)) > rad(6.8) for a in (90, 218, 322) for t in (0, 360))]

    def pos(i, r, z):
        a = us[i]
        if i == 0:
            a += (jag(0, r, z, k) + off0) / r
        if i == len(us) - 1:
            a += (jag(1, r, z, k) + off1) / r
        return Vector((r * math.cos(a), r * math.sin(a), z))

    def at(i, j):
        r, z = P[j]
        return pos(i, r, rests(us[i], r, z))
    with g.part(b=0.5):
        for i in range(len(us) - 1):
            for j in range(Q - 1):
                q = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)]
                if g.iscol:
                    g.face([q[0], q[1], q[2]], smooth=True)
                    g.face([q[0], q[2], q[3]], smooth=True)
                    continue
                s0, s1 = us[i] * RO, us[i + 1] * RO
                if j < rim:
                    t = [1.0 - (acc[rim] - acc[m]) / (acc[rim] + CUT - 0.6) for m in (j, j + 1)]
                    uv = [tray(s0, t[0]), tray(s1, t[0]), tray(s1, t[1]), tray(s0, t[1])]
                else:
                    t = [max(0.0, min(1.0, P[m][1] / 1.95)) if m < Q - 4 else 0.0 for m in (j, j + 1)]
                    uv = [band(s0, t[0]), band(s1, t[0]), band(s1, t[1]), band(s0, t[1])]
                q.reverse()
                uv.reverse()
                g.face(q, M("goods1"), uv, smooth=True, wear=0.35 if 13 <= j <= 17 else 0.0)
        # the wall that closes it toward the middle
        for i in range(len(us) - 1):
            q = [at(i, 0), at(i + 1, 0), at(i + 1, Q - 1), at(i, Q - 1)]
            g.face(q, M("earth"), out=(-math.cos(us[i]), -math.sin(us[i]), 0))
        for i, sg in ((0, -1), (len(us) - 1, 1)):
            broken(g, P, lambda r, z: pos(i, r, z), Vector((-math.sin(us[i]), math.cos(us[i]), 0)) * sg)


def ashtray(p):
    v, c = p.v, p.c
    P = tray_profile()
    tray = band_uv("tray")
    ring(v, GAP1, GAP0 + TAU, 50, True)
    cp = [P[i] for i in (0, 3, 6, 9, 12, 14, 16, 18, 20, 22, 23, 26)]
    ring(c, GAP1, GAP0 + TAU, 34, False, prof=cp, k=0.0)
    # the middle, whole
    n = 48
    with v.part(b=0.5):
        for i in range(n):
            a, b = TAU * i / n, TAU * (i + 1) / n
            for r0, r1 in ((0.0, 1.2), (1.2, RI), (RI, CUT)):
                q = [(r0, a), (r1, a), (r1, b), (r0, b)]
                v.face([(r * math.cos(t), r * math.sin(t), bowl(r)) for r, t in q], M("goods1"), [tray(t * RO, 0.04 + 0.10 * r / CUT) for r, t in q], smooth=True, out=UP)
            if GAP0 < (a + b) / 2 < GAP1:
                q = [(a, bowl(CUT)), (b, bowl(CUT)), (b, 0.0), (a, 0.0)]
                v.face([(CUT * math.cos(t), CUT * math.sin(t), z) for t, z in q], M("earth"), out=(math.cos(a), math.sin(a), 0))
    c.lathe([(CUT, 0.0), (CUT, bowl(CUT)), (RI, FLOOR), (0.0, FLOOR)], 24, caps=False)
    with c.part():
        c.face([(CUT * math.cos(TAU * i / 24), CUT * math.sin(TAU * i / 24), 0.0) for i in range(24)], out=-UP)

    # ash: lies in the bowl ...
    def lie(x, y):
        r = math.hypot(x, y)
        k = kit.fbm((x * 0.55, y * 0.55, 2.0), 1.0, 3, 5)
        return max(FLOOR, bowl(min(r, 6.5))) - 0.02 + (0.30 + 0.12 * k) * smooth(3.7 + 0.5 * k, 1.2, r)
    n = 40
    with v.part():
        rs = [0.0, 0.7, 1.4, 2.0, 2.6, 3.1, 3.5, 3.9]
        for i in range(n):
            a, b = TAU * i / n, TAU * (i + 1) / n
            for r0, r1 in zip(rs, rs[1:]):
                q = [(r * math.cos(t), r * math.sin(t)) for r, t in ((r0, a), (r1, a), (r1, b), (r0, b))]
                if all(lie(*k) < bowl(math.hypot(*k)) for k in q):
                    continue
                q = [Vector((*k, lie(*k))) for k in q]
                bits.mosaic(v, [q[0], q[1], q[2]])
                if r0:
                    bits.mosaic(v, [q[0], q[2], q[3]])
    # ... and has run out through the gap: a way in
    w0, w1 = wavy(5, 2, 3, 5, 8), wavy(6, 2, 3, 5, 8)
    END = -12.6

    def half(y, sg, k):
        """Half width of what ran out."""
        q = -y
        w = 0.70 * q + 0.35 if q < 5.6 else lerp(4.27, 5.0, smooth(5.6, 8.4, q))
        w += k * 0.75 * (w0 if sg < 0 else w1)(q * 0.55) * smooth(6.6, 8.6, q)
        t = max(0.0, (q - 8.2) / (-END - 8.2))
        return w * math.sqrt(max(0.0, 1 - t ** 2.4))

    def flow(u, y, k=1.0):
        z = 0.60 * smoother((y - END) / 8.8) if y < -3.0 else lerp(0.60, 0.40, smooth(-3.0, -1.8, y))
        x = u * half(y, u, k)
        z *= smooth(1.0, 0.45, abs(u)) if y < -3.6 else smooth(1.05, 0.5, abs(u))
        if k and 0 < abs(u) < 1:
            z = max(0.0, z + 0.05 * k * kit.fbm((x * 0.9, y * 0.9, 1.0), 1.0, 3, 9) * smooth(1.0, 0.8, abs(u)))
        return Vector((x, y, z + (0.004 if k and abs(u) < 1 else 0.0)))
    us = [-1.0, -0.93, -0.84, -0.72, -0.56, -0.36, -0.12, 0.12, 0.36, 0.56, 0.72, 0.84, 0.93, 1.0]
    ys = [END, -12.55, -12.4, -12.15, -11.8, -11.3, -10.7, -10.0, -9.3, -8.6, -7.9, -7.2, -6.5, -5.8, -5.0, -4.2, -3.5, -2.8, -2.2, -1.8]
    with v.part():
        bits.heap(v, None, flow, us, ys)
    fk.lump(c, lambda u, y: flow(u, y, 0.0), [-1.0, -0.9, -0.78, -0.62, -0.4, 0.0, 0.4, 0.62, 0.78, 0.9, 1.0], [-12.45, -11.9, -11.2, -10.2, -9.0, -7.8, -6.6, -5.4, -4.2, -3.2, -2.4, -1.8], z0=-0.06)
    # the piece that is missing lies beside it
    q = v.__class__("piece", 5)
    ring(q, GAP0 + 0.05, GAP1 - 0.05, 16, False, 0.12, -0.12)
    qc = kit.Geo("piece_col", 5, col=True)
    ring(qc, GAP0 + 0.05, GAP1 - 0.05, 8, False, prof=cp, k=0.0)
    mv = kit.Matrix.Translation((11.4, -8.2, 0.0)) @ kit.mat_rot(0, 0, 142) @ kit.mat_rot(5.0, 0, 0) @ kit.Matrix.Translation((0, 5.2, 0))
    graft(v, q, mv)
    graft(c, qc, mv, drop=0.02)
    r = v.rng
    for i in range(7):
        a = r.uniform(0, TAU)
        d = r.uniform(3.0, 5.2)
        s = r.uniform(0.18, 0.55)
        v.chunk(s, (11.0 + d * math.cos(a) * 0.9, -8.0 + d * math.sin(a) * 0.8, 0), M("earth"), seed=30 + i, flat=0.55, rest=0.7)

    def ground(x, y):
        """What lies there: ash in the bowl, ash outside, glaze or the floor."""
        r = math.hypot(x, y)
        out = 0.0
        if END < y < -2.4:
            h = half(y, x, 1.0)
            if abs(x) < h:
                out = flow(x / h, y).z
        return max(out, lie(x, y) if r < 3.9 else bowl(r) if r < 6.5 and not (y < -2.6 and abs(x) < -y * 0.7) else 0.0)
    # butts: one laid down and forgotten, the rest put out
    a = rad(90)
    with v.at(6.95 * math.cos(a), 6.95 * math.sin(a), ZT - 0.12, rz=-90, ry=9), v.at(-1.05, 0, 0):
        bits.butt(v, 1.9, 0.0, seed=1, crush=0.05)
    for i, (x, y, a, L, b) in enumerate(((-1.6, 1.4, 40, 1.9, 0.5), (0.6, 2.3, 200, 1.75, 0.9), (2.4, 0.3, 110, 1.9, 0.3), (1.9, -1.5, 300, 1.65, 1.1), (-2.5, -0.8, 265, 1.9, 0.7), (-0.5, -0.9, 15, 1.8, 0.2), (-3.0, 2.9, 160, 1.9, 0.0),
                                         (-3.6, -8.4, 70, 1.9, 0.6), (4.2, -10.2, 205, 1.8, 0.4))):
        rr = math.hypot(x, y)
        t = math.asin(min(0.9, max(0.0, (rr - RI) / RA))) if rr > 3.4 and rr < 6.5 else 0.0
        with v.at(x, y, ground(x, y) - 0.05, rz=math.degrees(math.atan2(y, x))), v.at(ry=-math.degrees(t)), v.at(rz=a):
            bits.butt(v, L, b, seed=10 + i, crush=0.5)
    for i, (x, y, a) in enumerate(((0.9, 0.4, 70), (-6.3, -10.2, 20), (2.2, -7.6, 130))):
        with v.at(x, y, ground(x, y), rz=a):
            bits.match(v, 0.55, seed=i)
    fk.shade(v, [(0, 0, 0.5)], 0.25, 3.0)


def graft(g, q, m, drop=0.0):
    """Adds a finished Geo to another one, moved by a matrix, and sets it down on the floor."""
    P = [m @ Vector(a) for a in q.P]
    lo = min(a.z for a in P) + drop
    k = len(g.P)
    g.P += [(a.x, a.y, a.z - lo) for a in P]
    b = g.rng.random()
    for i in range(len(q.F)):
        g.F.append(tuple(j + k for j in q.F[i]))
        g.FU.append(q.FU[i])
        g.FW.append(q.FW[i])
        name = q.mats[q.FM[i]]
        if name not in g.midx:
            g.midx[name] = len(g.mats)
            g.mats.append(name)
        g.FM.append(g.midx[name])
        g.FB.append(b)
        g.FS.append(q.FS[i])
        g.FD.append(q.FD[i])


# ---------------------------------------------------------------- bottles

KB = 0.064 * 1.087
BOTTLE = [(0, 5), (18, 4), (25, 0.6), (28, 0), (29.4, 1.6), (30, 5), (30, 60), (30, 124), (29.5, 131), (27.6, 141), (23.6, 153), (19.2, 164), (16.4, 174), (14.8, 186), (13.9, 200), (13.3, 211), (13.3, 214.5),
          (14.6, 215.3), (14.8, 218.5), (13.9, 220.6), (13.9, 226.5), (13.2, 229.4), (12.0, 230)]
B_IN = [(9.8, 229.4), (9.4, 226), (9.6, 190), (12.6, 176), (16.0, 165), (20.6, 153), (24.6, 141), (26.6, 130), (27.0, 122), (27.0, 8), (24, 6.5), (12, 11.0), (0, 14.0)]
RB = 30 * KB


def wrap_label(v, box, arc, y0, y1, r, mid=0.0, t=0.03, n=(14, 5), peel=None, wear=0.6):
    """Label round a bottle that stands along local Z. arc = degrees, mid = where its middle looks (0 = local +Y)."""
    def fn(a, b):
        an = rad(90 + mid + (a - 0.5) * arc)
        q = r + t + (peel(a, b) if peel else 0.0)
        return (q * math.cos(an), q * math.sin(an), lerp(y0, y1, b))
    fk.sheet(v, fn, linspace(0, 1, n[0]), linspace(0, 1, n[1]), M("goods1"), lambda a, b: atlas.uv(lerp(box[0] + 2, box[2] - 2, a), lerp(box[3] - 2, box[1] + 2, b)), t,
             under=M("litter"), underuv=lambda a, b: bits.place(LITTER["puzzle_back"], a, b), wear=wear)


def bottle_lying(p):
    """OLD REGRET, empty, on its side; its neck is off the floor by a car's height and a bit."""
    v, c = p.v, p.c
    GL = M("glass_amber")
    # its axis along Y, neck toward -Y, turned so that the label looks up and to one side
    m = kit.Matrix.Translation((0, 8.0, RB)) @ kit.mat_rot(90, 0, 0)
    out = [(r * KB, h * KB) for r, h in BOTTLE]
    inn = [(r * KB, h * KB) for r, h in B_IN]
    with v.at(m=m), v.at(rz=-24):
        v.lathe(out[:-1] + [out[-1]], 40, GL, wear=0.2)
        v.lathe([out[-1]] + inn, 28, GL)
        wrap_label(v, GOODS1["label"], 165, 40 * KB, 101 * KB, RB, 0.0, peel=lambda a, b: 0.45 * smooth(0.80, 1.0, a) * smooth(0.55, 1.0, b) + 0.02 * math.sin(a * 22 + b * 5) * (0.5 + b))
        wrap_label(v, GOODS1["back"], 98, 48 * KB, 88 * KB, RB, 180.0, n=(9, 4))
        wrap_label(v, GOODS1["neck"], 178, 178 * KB, 197 * KB, 15.3 * KB, 0.0, n=(14, 3), peel=lambda a, b: 0.10 * (1 - b))
    with c.at(m=m):
        k = [out[i] for i in (3, 5, 7, 9, 11, 13, 15, 22)]
        c.lathe([(0.0, k[0][1])] + k + [(0.0, k[-1][1])], 20)
    # the last of it, long dry
    L = 230 * KB
    y = 8.0 - L
    bits.pool(v, bits.blot(0.5, y - 1.3, 2.7, 1.7, 5, turn=20, n=44), GL)
    bits.pool(v, bits.blot(-2.9, y - 3.2, 0.8, 0.55, 6, n=16), GL, soft=0.15)
    bits.pool(v, bits.blot(-1.4, y - 3.9, 0.35, 0.26, 7, n=12), GL, soft=0.1)
    fk.shade(v, [(0, 2, 0)], 0.3, 2.5)
    p.mark("neck", (0, y, RB))


def bottle_broken(p):
    """The body of another one: bottom out, neck off. A tunnel of brown light."""
    v, c = p.v, p.c
    GL = M("glass_amber")
    R, T = 2.30, 0.17          # a size larger than its brother, so that a car and the eye behind it fit in
    Y0, Y1 = -5.2, 5.0
    f0, f1 = wavy(3, 2, 3, 5, 7, 11), wavy(9, 2, 3, 4, 7, 9, 13)

    def low(a):
        """1 at the bottom, where one drives."""
        return smooth(0.45, 0.95, -math.sin(a))

    def shoulder(y):
        """The bottle begins to narrow toward its neck."""
        k = max(0.0, (Y0 + 3.4 - y) / 3.4)
        return 1 - 0.16 * k * k

    def ends(a):
        q = 1 - low(a)
        s = abs((a * 5.3 + 1.1) % 2.0 - 1.0)
        y0 = Y0 + (1.0 * f0(a) + 0.7 * (s - 0.5)) * q + 0.8 * low(a) + 0.15 * f0(a * 3) * low(a)
        y1 = Y1 + (0.9 * f1(a) + 0.6 * abs((a * 4.1) % 2.0 - 1.0)) * q - 0.3 * low(a)
        return y0, y1

    def wall(r):
        def fn(a, t):
            y0, y1 = ends(a)
            y = lerp(y0, y1, t)
            q = r * shoulder(y)
            z = R + q * math.sin(a)
            # its whole length lies on the floor: the narrow end has sunk
            return Vector((q * math.cos(a), y, z - (R - R * shoulder(y))))
        return fn
    us, vs = linspace(-math.pi / 2, 3 * math.pi / 2, 73), linspace(0, 1, 9)
    with v.part(b=0.4):
        v.grid(wall(R), us, vs, GL, flip=True, smooth=True)
        v.grid(wall(R - T), us, vs, GL, smooth=True)
        for t in (0.0, 1.0):
            v.grid(lambda a, w: wall(R)(a, t).lerp(wall(R - T)(a, t), w), us, [0.0, 1.0], GL, smooth=False, flip=t > 0.5, wear=lambda a, w: 1.0)
    cu = linspace(-math.pi / 2, 3 * math.pi / 2, 29)

    def cw(r):
        def fn(a, t):
            y = lerp(Y0 + 0.75, Y1 - 0.25, t)
            q = r * shoulder(y)
            return Vector((q * math.cos(a), y, R + q * math.sin(a) - (R - R * shoulder(y))))
        return fn
    cv = linspace(0, 1, 6)
    with c.part():
        c.grid(cw(R), cu, cv, flip=True)
        c.grid(cw(R - T), cu, cv)
        for t in (0.0, 1.0):
            c.grid(lambda a, w: cw(R)(a, t).lerp(cw(R - T)(a, t), w), cu, [0.0, 1.0], flip=t > 0.5)
    # over the edge of the glass: ground glass and dust, for the wheels a slope
    for y, sg in ((Y0 + 0.75, 1), (Y1 - 0.25, -1)):
        in_ = R - T
        fk.lump(c, lambda x, s: Vector((x, y - sg * s, (R - math.sqrt(in_ * in_ - x * x) + 0.01) * min(1.0, 1.02 * smoother((1.75 - s) / 1.75)))), linspace(-1.35, 1.35, 9), linspace(-0.45, 1.75, 9), z0=-0.06)
        bits.pile(v, None, (0.1 * sg, y - sg * 0.25), 2.0, 1.75, lambda x, yy, s: (T + 0.09) * smoother((1 - s) * 1.9), seed=3 + sg, amount=0.16, rough=0.05, rows=(0.0, 0.25, 0.45, 0.62, 0.78, 0.92, 1.0))
    # label, still holding on to two pieces that would have gone
    box = GOODS1["label"]

    def lab(a, b):
        an = rad(52) + (0.5 - a) * rad(140)
        y = lerp(-4.9, 0.2, a * 0 + b)
        an2 = an
        q = R * shoulder(y) + 0.03 + 0.34 * smooth(0.86, 1.0, a) * smooth(0.35, 0.0, b) + 0.02 * math.sin(a * 17 + b * 7)
        return (q * math.cos(an2), y, R + q * math.sin(an2) - (R - R * shoulder(y)))
    # its writing runs round the bottle: the neck is toward -Y, so that side is up
    fk.sheet(v, lambda a, b: lab(1 - a, 1 - b), linspace(0, 1, 15), linspace(0, 1, 6), M("goods1"), lambda a, b: atlas.uv(lerp(box[0] + 2, box[2] - 2, a), lerp(box[3] - 2, box[1] + 2, b)), 0.03,
             under=M("litter"), underuv=lambda a, b: bits.place(LITTER["puzzle_back"], a, b))
    # neck
    fn = wavy(21, 2, 3, 5, 8)
    m = kit.Matrix.Translation((7.4, -8.6, 0)) @ kit.mat_rot(0, 0, 118) @ kit.mat_rot(-90 + 7.4, 0, 0)
    out = [(r * KB, h * KB) for r, h in BOTTLE if h >= 150]
    zz = out[0][1]
    nk = [(q, h - zz) for q, h in out]
    with v.at(m=kit.Matrix.Translation((0, 0, nk[0][0])) @ m):
        i0 = len(v.P)
        v.lathe(nk, 30, GL, wear=0.2)
        v.lathe([nk[-1]] + [(r * KB, h * KB - zz) for r, h in B_IN if h > 150] + [(nk[0][0] - 0.2, 0.0), nk[0]], 24, GL)
        inv = v.M.inverted()
        for i in range(i0, len(v.P)):          # the lower edge runs in points
            q = inv @ Vector(v.P[i])
            if q.z < 0.75:
                a = math.atan2(q.y, q.x)
                e = 0.95 * fn(a) + 0.5 * abs((a * 3.4) % 2 - 1) - 0.2
                q.z = lerp(e, 0.75, max(0.0, q.z) / 0.75) if q.z > 1e-4 else e
                v.P[i] = tuple(v.M @ q)
        wrap_label(v, GOODS1["neck"], 178, 178 * KB - zz, 197 * KB - zz, 15.3 * KB, 180.0, n=(12, 3))
    with c.at(m=kit.Matrix.Translation((0, 0, nk[0][0])) @ m):
        c.lathe([(0.0, 0.1), (nk[0][0], 0.1), nk[3], nk[6], nk[-1], (0.0, nk[-1][1])], 12)
    # shards
    r = v.rng
    for i, (x, y, s) in enumerate(((-3.8, -6.6, 1.15), (3.2, -6.2, 0.8), (-2.2, -8.4, 0.62), (1.6, -8.8, 0.95), (-5.4, -3.4, 0.7), (3.9, 6.6, 1.05), (-3.4, 7.3, 0.85), (0.9, 8.2, 0.55), (-4.6, 4.4, 0.45), (4.8, 2.6, 0.5))):
        with v.at(x, y, 0.004, rz=r.uniform(0, 360)):
            bits.shard(v, R, s, T, 40 + i, GL)
    for i in range(16):
        with v.at(r.uniform(-4.5, 4.5), r.choice((-1, 1)) * r.uniform(6.0, 9.0), 0.004, rz=r.uniform(0, 360)):
            bits.shard(v, R, r.uniform(0.10, 0.26), 0.12, 80 + i, GL, False, 4)
    p.mark("in", (0, Y0, 0))
    p.mark("out", (0, Y1, 0))


# ---------------------------------------------------------------- DEPUTY, stood on

def can_crushed(p):
    v, c = p.v, p.c
    RC, H = 2.11, 9.34
    per = TAU * RC
    A = H / 2

    def oval(h):
        """Half width of a flattened tube whose way round is still the same."""
        def around(w):
            a, b = w, h
            k = ((a - b) / (a + b)) ** 2
            return math.pi * (a + b) * (1 + 3 * k / (10 + math.sqrt(4 - 3 * k)))
        return lines.solve(around, per, 0.1, 5.0)

    def half(t):
        k = smoother((abs(t) - 0.55) / 3.5)
        return lerp(0.33, 2.02 if t > 0 else 2.09, k)
    # it has got shorter where it is bent: the ends lean in
    N, Mm = 48, 27
    ts = linspace(-A, A, Mm)
    W = {t: oval(half(t)) for t in ts}
    sec = [math.pi * 2 * i / N for i in range(N + 1)]

    def at(i, t, wr=1.0, grow=0.0):
        a = sec[i % N]
        h, w = half(t) + grow, oval(half(t)) + grow
        x = t * 0.94
        y, z = w * math.cos(a), h * math.sin(a)
        if wr:
            k = smooth(4.4, 3.2, abs(t))
            # sharp folds that run toward the ends
            f = abs(((a * 3.5 + 0.35 * t + 0.6 * math.sin(t * 2 + a)) / math.pi) % 1.0 - 0.5) * 2 - 0.5
            g = abs(((t * 0.62 + 0.55 * math.sin(a * 2.0 + 0.8)) % 1.0) - 0.5) * 2 - 0.5
            d = (0.24 * f * smooth(0.5, 1.7, abs(t)) + 0.15 * g) * k
            y += d * math.cos(a) * 1.0
            z += d * math.sin(a) * (0.6 if z < 0 else 1.0) * smooth(0.0, 0.8, h)
            z += 0.05 * kit.fbm((y * 0.8, t * 0.9, 1.0), 1.0, 2, 3) * k
        # the ends stand on the floor and so does the middle; pushed over a little
        z += half(t)
        lean = 0.22 * (1 if t > 0 else -1) * smooth(2.0, A, abs(t))
        return Vector((x - lean * (z - 1.0) * 0.55, y + 0.10 * t * 0.5, max(0.012, z)))
    box = GOODS1["can"]
    with v.part(b=0.5):
        for i in range(N):
            for j in range(Mm - 1):
                q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                pt = [at(a, ts[b]) for a, b in q]
                uv = [atlas.uv(lerp(box[0], box[2], ((a / N) * 1.0)), lerp(box[3] - 1, box[1] + 1, b / (Mm - 1))) for a, b in q]
                for t in ((0, 1, 2), (0, 2, 3)):
                    v.face([pt[k] for k in reversed(t)], M("goods1"), [uv[k] for k in reversed(t)], smooth=True, wear=0.15)
        # lids: rolled rim, sunk disc; the top one has its hole
        for sg, j in ((-1, 0), (1, Mm - 1)):
            ring = [at(i, ts[j], 0) for i in range(N)]
            mid = sum(ring, Vector()) / N
            nx = Vector((sg, 0, 0.22 * 0.55)).normalized()

            def r_(k, d):
                return [mid + (q - mid) * k + nx * d for q in ring]
            i0 = len(v.F)
            rows = [ring, r_(0.965, 0.16), r_(0.94, 0.20), r_(0.90, 0.14), r_(0.87, -0.10), r_(0.82, -0.12)] if sg > 0 else [ring, r_(0.95, 0.10), r_(0.90, 0.12), r_(0.82, 0.02), r_(0.5, -0.42), r_(0.2, -0.52)]
            for a, b in zip(rows, rows[1:]):
                for i in range(N):
                    k = (i + 1) % N
                    v.face([a[i], a[k], b[k], b[i]], M("steel"), smooth=True, out=nx + ((a[i] - mid) * 0.2 if a is ring else Vector()), wear=0.5 if a is ring else 0.2)
            last = rows[-1]
            if sg < 0:
                v.face(last, M("steel"), out=nx)
                fk.planar(v, i0, kit.frame(nx, (0, 0, 1)))
                continue
            e1 = (last[0] - mid)
            e2 = (last[N // 4] - mid)
            flat = lambda x, y, d=-0.12: mid + e1 * x + e2 * y + nx * d          # noqa: E731
            hole = [(0.52 + 0.30 * math.cos(TAU * k / 14), 0.27 * math.sin(TAU * k / 14)) for k in range(14)]
            P, T = kit.triangulate([(math.cos(TAU * k / N), math.sin(TAU * k / N)) for k in range(N)], [hole])
            for t in T:
                v.face([flat(*P[k]) for k in t], M("steel"), out=nx)
            v.face([flat(x, y, -0.45) for x, y in hole], M("black"), out=nx, dirt=0.2)
            for k in range(14):
                a, b = hole[k], hole[(k + 1) % 14]
                v.face([flat(*a), flat(*b), flat(*b, -0.45), flat(*a, -0.45)], M("steel"), out=flat(0.52, 0) - flat((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), dirt=0.5)
            fk.planar(v, i0, kit.frame(nx, (0, 0, 1)))
            # ring pull, bent up
            with v.at(m=kit.Matrix.Translation(flat(-0.18, 0, 0.0)) @ kit.frame(nx, e1)):
                v.torus(0.46, 0.075, (0, -0.30, 0.05), 16, 6, M("steel"))
                v.box(0.62, 0.40, 0.07, (0, 0.30, 0.02), M("steel"), c=0.02)
                fk.screw(v, (0, 0.34, 0.06), 0.13, 0.05, M("steel"), 0, False, (0, 0, 1), M("steel"), 9)
    # collision: the two ends as they are, the middle a smooth hump between them
    for s0, s1 in ((-A, -1.9), (1.9, A)):
        tt = linspace(s0, s1, 7)
        n = 16
        with c.part():
            R = [[Vector(at(round(N * k / n), t, 0, 0.0)) for k in range(n)] for t in tt]
            for a, b in zip(R, R[1:]):
                for k in range(n):
                    j = (k + 1) % n
                    c.face([a[k], b[k], b[j]], smooth=True)
                    c.face([a[k], b[j], a[j]], smooth=True)
            c.face(R[0], out=(-1, 0, 0))
            c.face(R[-1], out=(1, 0, 0))

    def hump(x, y):
        t = x / 0.94
        h = 2 * half(t) + 0.02
        w = oval(half(t))
        k = smoother((w + 1.5 - abs(y - 0.05 * t)) / 2.9)
        return Vector((x, y, h * k))
    fk.lump(c, hump, linspace(-2.1, 2.1, 9), linspace(-5.2, 5.2, 19), z0=-0.06)
    bits.pool(v, bits.blot(6.3, 0.9, 1.7, 1.0, 15, turn=30, n=22), M("glass_amber"))
    fk.shade(v, [(0, 0, 0)], 0.25, 2.5)


# ---------------------------------------------------------------- mug

PLAIN = (568, 880, 808, 1150)          # of the mug's glaze: nothing printed


def mug_lying(p):
    """MOORSIDE LADIES' BOWLS CLUB, on its side, its handle on the floor; a teabag over the edge makes a way in."""
    v, c = p.v, p.c
    R, H, W = 2.62, 6.10, 0.27
    m = kit.Matrix.Translation((0, 3.05, R)) @ kit.mat_rot(90, 0, 0)          # its bottom at +Y, mouth toward -Y
    box = GOODS1["mug"]
    out = [(0.0, 0.10), (R - 0.55, 0.10), (R - 0.42, 0.0), (R - 0.22, 0.02), (R - 0.06, 0.16), (R, 0.45)] + [(R, h) for h in linspace(1.2, H - 0.30, 7)] + [(R + 0.02, H - 0.14), (R - 0.03, H - 0.03), (R - W / 2, H + 0.02)]
    inn = [(R - W / 2, H + 0.02), (R - W + 0.03, H - 0.03), (R - W, H - 0.14), (R - W, 1.3), (R - W - 0.12, 0.75), (R - W - 0.45, 0.42), (R - W - 0.95, 0.32), (0.0, 0.30)]
    n = 48
    TH = rad(-31.7)
    with v.at(m=m):
        def side(i, j):
            r, z = out[j]
            return atlas.uv(lerp(box[0], box[2], (i + 0.10) % 1.0001), lerp(box[3] - 2, box[1] + 2, max(0.0, min(1.0, (z - 0.35) / (H - 0.45)))))

        def plain(i, j):
            r, z = inn[j]
            return atlas.uv(box[0] + 560 + 200 * bits.fold(i * 4.0), lerp(box[3] - 40, box[1] + 60, max(0.0, min(1.0, z / H))))
        def flat(prof, wear, dirt, up):
            """Round and level: glaze seen from above."""
            for (r0, z0), (r1, z1), w in zip(prof, prof[1:], wear):
                for i in range(n):
                    a, b = TAU * i / n, TAU * (i + 1) / n
                    q = [(r0 * math.cos(a), r0 * math.sin(a), z0), (r1 * math.cos(a), r1 * math.sin(a), z1), (r1 * math.cos(b), r1 * math.sin(b), z1), (r0 * math.cos(b), r0 * math.sin(b), z0)]
                    bits.mosaic(v, [k for k in q if True][:4] if min(r0, r1) > 0 else [q[0], q[1], q[2]] if r0 == 0 else [q[0], q[1], q[3]], PLAIN, 3.2, M("goods1"), dirt=dirt, wear=w, out=(0, 0, 1 if up else -1), off=(0.9, 1.3))
        with v.part(b=0.5):
            flat(out[:4], (0.0, 0.5, 0.6), 0.75, False)
            for j in range(3, len(out) - 1):
                for i in range(n):
                    a, b = TAU * i / n, TAU * (i + 1) / n
                    (r0, z0), (r1, z1) = out[j], out[j + 1]
                    u0, u1 = i / n + 0.10, (i + 1) / n + 0.10
                    k = math.floor(u0 + 1e-9)
                    u0, u1 = u0 - k, u1 - k
                    pu = lambda u, z: atlas.uv(lerp(box[0] + 1, box[2] - 1, u), lerp(box[3] - 2, box[1] + 2, max(0.0, min(1.0, (z - 0.35) / (H - 0.45)))))          # noqa: E731
                    v.face([(r0 * math.cos(a), r0 * math.sin(a), z0), (r0 * math.cos(b), r0 * math.sin(b), z0), (r1 * math.cos(b), r1 * math.sin(b), z1), (r1 * math.cos(a), r1 * math.sin(a), z1)],
                           M("goods1"), [pu(u0, z0), pu(u1, z0), pu(u1, z1), pu(u0, z1)], smooth=True, wear=0.3 if j > 11 or j in (2, 3) else 0.0)
            # inside: a brown ring where the tea used to stand
            fk.spin(v, inn[:3], n, M("goods1"), plain, wear=0.3)
            zz = linspace(H - 0.14, 1.3, 12)
            for z0, z1 in zip(zz, zz[1:]):
                d = 0.42 if 4.1 < (z0 + z1) / 2 < 4.6 else 0.62 if (z0 + z1) / 2 < 4.1 else 0.86
                v.lathe([(R - W, z0), (R - W, z1)], n, M("goods1"), smooth=True, dirt=d)
                f0 = len(v.F) - n
                for f in range(f0, len(v.F)):
                    i = f - f0
                    v.FU[f] = tuple(atlas.uv(box[0] + 560 + 200 * bits.fold(u * 4.0 + 1e-6), lerp(box[3] - 40, box[1] + 60, z / H)) for u, z in ((i / n, z0), ((i + 1) / n, z0), ((i + 1) / n, z1), (i / n, z1)))
            flat(inn[3:], (0, 0, 0, 0, 0), 0.5, True)
        # handle: a flattened ring of clay, stuck on
        q = kit.mat_rot(0, 0, math.degrees(TH))
        with v.at(m=q):
            path = [(R - 0.10, 0, 5.05), (R + 0.70, 0, 5.18), (R + 1.45, 0, 4.90), (R + 1.88, 0, 4.15), (R + 1.95, 0, 3.25), (R + 1.70, 0, 2.35), (R + 1.05, 0, 1.70), (R + 0.35, 0, 1.45), (R - 0.10, 0, 1.40)]
            rad_ = [0.62, 0.46, 0.42, 0.41, 0.41, 0.41, 0.42, 0.46, 0.62]
            i0 = len(v.F)
            v.tube(smoothed(path, 3), 0.42, 12, M("goods1"), radii=[r for r in resample(rad_, 3)], up=(0, 1, 0), squash=1.0, caps=False)
            for f in range(i0, len(v.F)):
                v.FU[f] = tuple(atlas.uv(box[0] + 560 + 200 * bits.fold(a * 0.45), box[1] + 60 + 280 * bits.fold(b * 0.22)) for a, b in v.FU[f])
    with c.at(m=m):
        with c.part():
            c.lathe([(0.0, 0.05), (R, 0.05), (R, H), (R - W, H), (R - W, 1.35), (R - W - 0.35, 0.60), (0.0, 0.42)], 32)
        with c.at(m=kit.mat_rot(0, 0, math.degrees(TH))):
            c.tube(smoothed([(R - 0.10, 0, 5.05), (R + 1.2, 0, 5.05), (R + 1.92, 0, 4.1), (R + 1.92, 0, 2.6), (R + 1.1, 0, 1.70), (R - 0.10, 0, 1.40)], 1), 0.45, 8)
    # teabag over the edge
    y0 = 3.05 - H
    s = 3.8

    def hang(x, y):
        """Surface of the bag, its middle on the edge of the mug."""
        inz = R - math.sqrt(max(0.0, (R - W) ** 2 - min(abs(x), 2.2) ** 2))
        under = 0.0 if y < -0.35 else lerp(0.0, W + 0.02, smooth(-0.35, 0.05, y)) if y < 0.05 else max(W, inz)
        # it bridges the step
        soft = lerp(0.0, max(W, inz), smoother((y + 1.95) / 2.05))
        return max(under, soft)
    fat = lambda x, y: 0.05 + 0.27 * (max(0.0, 1 - (abs(x) / 1.62) ** 4) * max(0.0, 1 - (abs(y) / 1.62) ** 4)) ** 0.5 * (0.8 + 0.4 * kit.fbm((x * 0.7, y * 0.7, 3), 1.0, 2, 5))          # noqa: E731
    with v.at(0.25, y0 - 0.25, 0, rz=6):
        for g in (v,):
            us = linspace(-s / 2, s / 2, 15)
            g.grid(lambda x, y: Vector((x, y, hang(x, y) + fat(x, y))), us, us, M("litter"), uv=lambda x, y: bits.place(LITTER["teabag"], x / s + 0.5, y / s + 0.5), smooth=True)
            for a, b in zip(us, us[1:]):
                for q in ([(a, -s / 2), (b, -s / 2)], [(b, s / 2), (a, s / 2)], [(-s / 2, b), (-s / 2, a)], [(s / 2, a), (s / 2, b)]):
                    P = [Vector((*k, hang(*k) + fat(*k))) for k in q]
                    g.face([P[0] - UP * 0.05, P[1] - UP * 0.05, P[1], P[0]], M("litter"), [bits.place(LITTER["teabag"], 0.02, 0.1), bits.place(LITTER["teabag"], 0.02, 0.2), bits.place(LITTER["teabag"], 0.05, 0.2), bits.place(LITTER["teabag"], 0.05, 0.1)],
                           out=Vector((q[0][0] + q[1][0], q[0][1] + q[1][1], 0)))
        # its string and its label
        v.tube(smoothed([(-1.7, -1.7, 0.10), (-2.4, -2.2, 0.04), (-3.2, -1.6, 0.04), (-3.7, -2.6, 0.04), (-4.7, -3.1, 0.05)], 4), 0.035, 4, M("canvas"))
        with v.at(-5.4, -3.3, 0.0, rz=-14):
            fk.patch(v, M("litter"), LITTER["tag"], 1.45, 1.25, 0.04, 3, 2, bend=lambda x, y: 0.05 * smooth(0.2, 0.72, x))

    def ramp(x, y):
        return Vector((x, y0 + y, max(0.0, (W + 0.14) * smoother((y + 2.3) / 2.3) - (0.12 * smoother((y - 0.2) / 1.5)) if abs(x) < 9 else 0.0)))
    fk.lump(c, ramp, linspace(-1.55, 1.55, 3), linspace(-2.4, 1.7, 13), z0=-0.06)
    # tea has run out and dried
    bits.pool(v, bits.blot(-0.7, y0 - 1.4, 4.2, 2.3, 25, turn=12, n=64), M("glass_amber"))
    bits.pool(v, bits.blot(3.4, y0 - 2.6, 0.7, 0.5, 26, n=16), M("glass_amber"), soft=0.14)
    fk.shade(v, [(0, 0, 0)], 0.3, 2.5)
    p.mark("in", (0, y0, W))


def smoothed(path, k):
    """Catmull-Rom through points, k points between two."""
    P = [Vector(a) for a in path]
    out = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for j in range(k + 1):
            t = j / (k + 1)
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-1])
    return out


def resample(vals, k):
    out = []
    for a, b in zip(vals, vals[1:]):
        out += [lerp(a, b, j / (k + 1)) for j in range(k + 1)]
    return out + [vals[-1]]


# ---------------------------------------------------------------- magnolia

def paint_tin(p):
    """A litre of emulsion on its side. The paint has dried as it ran; its lid lies in it and is the way in."""
    v, c = p.v, p.c
    R, H = 3.46, 8.3
    RM = 2.72                         # radius of the mouth
    zc = R + 0.10                     # it rests on its rolled rims
    LV = zc - math.sqrt(RM * RM - 1.25 ** 2)          # thick paint: it stands a hand's breadth over the mouth's lower edge
    YB, YM = 4.4, 4.4 - H             # bottom at the back, mouth toward -Y
    m = kit.Matrix.Translation((0, YB, zc)) @ kit.mat_rot(90, 0, 0)
    ST, PT = M("steel"), M("magnolia")
    with v.at(m=m):
        n = 56
        i0 = len(v.F)
        v.lathe([(0.0, 0.16), (R - 0.35, 0.16), (R - 0.12, 0.02), (R + 0.02, 0.0), (R + 0.10, 0.06), (R + 0.10, 0.14), (R, 0.22), (R, 0.60)], n, ST, wear=0.4)
        fk.planar(v, i0)
        body = [(R, h) for h in linspace(0.60, H - 0.35, 5)]
        v.lathe(body, n, ST)
        v.lathe([(R, H - 0.35), (R, H - 0.18), (R + 0.10, H - 0.10), (R + 0.10, H - 0.02), (R + 0.02, H + 0.04), (R - 0.10, H)], n, ST, wear=0.4)
        v.lathe([(R - 0.10, H), (R - 0.18, H - 0.16), (RM + 0.32, H - 0.14), (RM + 0.26, H - 0.02), (RM + 0.10, H + 0.03), (RM, H - 0.06), (RM, H - 0.36), (RM + 0.16, H - 0.40)], n, ST, wear=0.4)
        v.lathe([(RM + 0.16, H - 0.40), (R - 0.10, H - 0.44), (R - 0.10, 0.30), (0.0, 0.28)], 40, PT, smooth=True, dirt=0.72)
        # the label, front upward
        w, h = 7.85, 4.41
        box = GOODS1["tin"]

        def lab(a, b):
            an = rad(90 + 26) + (a - 0.5) * w / R
            q = R + 0.03
            return (q * math.cos(an), q * math.sin(an), lerp(1.75, 1.75 + h, b))
        fk.sheet(v, lab, linspace(0, 1, 17), linspace(0, 1, 4), M("goods1"), lambda a, b: atlas.uv(lerp(box[0] + 2, box[2] - 2, a), lerp(box[3] - 2, box[1] + 2, b)), 0.03, lower=False)
        # ears for the handle
        for sg in (-1, 1):
            a = rad(90 + 26 + sg * 90)
            with v.at(R * math.cos(a), R * math.sin(a), H - 1.35), v.at(m=kit.frame((math.cos(a), math.sin(a), 0))):
                v.lathe([(0.42, -0.02), (0.40, 0.14), (0.22, 0.20), (0.18, 0.05), (0.0, 0.05)], 14, ST, wear=0.5)
    with c.at(m=m), c.part():
        c.lathe([(0.0, 0.0), (R + 0.10, 0.0), (R + 0.10, H), (RM, H), (RM, H - 0.38), (R - 0.12, H - 0.42), (R - 0.12, 0.3), (0.0, 0.3)], 32)
    # handle of wire, thrown back over the label
    ye = YB - (H - 1.35)
    E, D = Vector((math.cos(rad(26)), 0, math.sin(rad(26)))), Vector((-math.sin(rad(26)) * math.cos(rad(31)), math.sin(rad(31)), math.cos(rad(26)) * math.cos(rad(31))))
    P = [Vector((0, ye, zc)) + (E * math.cos(t) + D * math.sin(t)) * lerp(R + 0.10, 4.18, smooth(0.0, 0.42, math.sin(t))) for t in linspace(0, math.pi, 30)]
    v.tube([Vector((0, ye, zc)) + E * (R - 0.05)] + P + [Vector((0, ye, zc)) - E * (R - 0.05)], 0.10, 7, ST, wear=0.4)
    # paint: level inside, over the edge, down across the lid and out over the floor
    y0 = YM - 6.6                     # foot of the slope
    ln = lines.s_curve(LV, 8.0, 7.0, 0.3, 0.4, total=6.9)
    top = lambda q: ln.at_y(q - y0)[1] if q < YM + 0.3 else LV          # noqa: E731
    seeds = wavy(33, 2, 3, 4, 6, 7)

    def edge(t):
        """Outline of what ran out, from the left side of the mouth round to the right."""
        k = 1 + 0.27 * seeds(t)
        return Vector((6.1 * k * math.cos(t), YM - 0.2 - (8.0 if math.sin(t) > 0 else 1.9) * k * math.sin(t)))

    def paint(x, y):
        """Height of the paint in front of the tin."""
        b = 8.0 if y < YM - 0.2 else 1.9
        t = math.atan2(-(y - YM + 0.2) / b, x / 6.1)
        e = edge(t)
        d = math.hypot(x / 6.1, (y - YM + 0.2) / b) / max(0.1, math.hypot(e.x / 6.1, (e.y - YM + 0.2) / b))
        skin = 0.15 * (max(0.0, 1 - max(0.0, d) ** 7) ** 0.5) + 0.03 * kit.fbm((x * 0.4, y * 0.4, 4), 1.0, 2, 6) * smooth(1.0, 0.8, d)
        side = smooth(4.2, 1.9, abs(x) - 0.25 * kit.fbm((y * 0.4, 1, 2), 1.0, 2, 4))
        z = max(0.0, skin) if d < 1 else 0.0
        return max(z, top(y) * side * (1 if d < 1 else 0)) if y < YM + 0.25 else z * 0.7
    ts = linspace(0.0, math.pi, 45) + linspace(math.pi, TAU, 21)[1:]
    rs = [0.0, 0.18, 0.34, 0.50, 0.64, 0.76, 0.86, 0.93, 0.97, 0.99, 1.0]
    c0 = Vector((0, YM - 0.2, 0))
    with v.part(b=0.5):
        for t0, t1 in zip(ts, ts[1:]):
            for r0, r1 in zip(rs, rs[1:]):
                q = []
                for r_, t in ((r0, t0), (r1, t0), (r1, t1), (r0, t1)):
                    e = edge(t)
                    x, y = c0.x + (e.x - c0.x) * r_, c0.y + (e.y - c0.y) * r_
                    q.append(Vector((x, y, paint(x, y) if r_ < 1 else 0.0)))
                v.face([q[0], q[1], q[2]], PT, smooth=True, out=UP)
                v.face([q[0], q[2], q[3]], PT, smooth=True, out=UP)
        # inside: the dry lake
        wi = math.sqrt((R - 0.12) ** 2 - (zc - LV) ** 2)
        xs = linspace(-wi, wi, 7)
        ys = linspace(YM - 0.25, YB - 0.28, 9)
        for a, b in zip(xs, xs[1:]):
            for d, e in zip(ys, ys[1:]):
                v.face([(a, d, LV), (b, d, LV), (b, e, LV), (a, e, LV)], PT, smooth=True, out=UP)
    # somebody has been through it before it was dry: tyre marks in the paint, then paint on the floor
    tree = fk.daylight([v])
    r = v.rng
    q, h, k = Vector((0.15, YM - 0.35, 0)), rad(-90), 0
    while k < 150:
        k += 1
        h += rad(0.42) * smooth(20, 60, k)
        q = q + Vector((math.cos(h), math.sin(h), 0)) * 0.112
        o, d = Vector((-math.sin(h), math.cos(h), 0)), Vector((math.cos(h), math.sin(h), 0))
        for sg in (-0.42, 0.42):
            for e in (-1, 1):
                a_, b_ = q + o * sg, q + o * (sg + e * 0.125) - d * 0.055
                hit = tree.ray_cast(Vector((*((a_ + b_) / 2).to_2d(), 1.6)), Vector((0, 0, -1)), 3.0)
                wet = hit[0] is not None
                if not wet and r.random() < (k - 74) / 80:
                    continue
                pts = [a_, b_, b_ + d * 0.062, a_ + d * 0.062]
                if wet:
                    zz = []
                    for w_ in pts:
                        f_ = tree.ray_cast(Vector((w_.x, w_.y, 1.6)), Vector((0, 0, -1)), 3.0)
                        zz.append(f_[0].z if f_[0] is not None else 0.0)
                    pts = [Vector((w_.x, w_.y, z_ + 0.012)) for w_, z_ in zip(pts, zz)]
                else:
                    pts = [Vector((w_.x, w_.y, 0.008)) for w_ in pts]
                v.face(pts, PT, out=UP, dirt=0.42 if wet else 0.8)
    # collision of the paint: slope and lake in one, wide enough for the mouth
    fr = [y0 + 0.02] + [ln.at(s)[0] + y0 for s in kit.cuts(0, ln.S, 0.8)[1:]] + [YM + 1.5, YB - 0.35]

    def hill(x, y):
        z = top(y) if y < YM + 0.3 else LV
        w = lerp(2.5, 2.05, smooth(y0, YM, y)) if y < YM + 0.4 else wi - 0.05
        k = abs(x)
        q = w + (k - 0.7) / 0.3 * 1.9 if k > 0.7 and y < YM - 0.2 else w * min(1.0, k / 0.7)
        h = z if k <= 0.7 or y >= YM - 0.2 else z * smoother((1 - k) / 0.3)
        return Vector((math.copysign(q, x), y, h))
    fk.lump(c, hill, [-1.0, -0.9, -0.8, -0.7, -0.35, 0.0, 0.35, 0.7, 0.8, 0.9, 1.0], fr, z0=-0.06)
    # the edge of the skin is a step of 15 cm: a soft one for the wheels
    def skin(t, r_):
        e = edge(t)
        o = Vector((e.x, e.y - c0.y)).normalized()
        k = min(1.0, r_)
        x, y = c0.x + (e.x - c0.x) * k + o.x * max(0.0, r_ - 1) * 6, c0.y + (e.y - c0.y) * k + o.y * max(0.0, r_ - 1) * 6
        return Vector((x, y, 0.13 * smoother((1.10 - r_) / 0.16)))
    with c.part():
        us, vs = linspace(0.0, math.pi, 25) + linspace(math.pi, TAU, 11)[1:], [0.35, 0.94, 1.0, 1.05, 1.10]
        for a, b in zip(us, us[1:]):
            for d, e in zip(vs, vs[1:]):
                q = [skin(a, d), skin(a, e), skin(b, e), skin(b, d)]
                for t in ((0, 1, 2), (0, 2, 3)):
                    c.face([q[k] for k in t], out=UP, smooth=True)
                lo = [Vector((k.x, k.y, -0.08)) for k in q]
                for t in ((0, 1, 2), (0, 2, 3)):
                    c.face([lo[k] for k in t], out=-UP)
            for d, sg in ((vs[0], -1), (vs[-1], 1)):
                q = [skin(a, d), skin(b, d)]
                o = (q[0] + q[1]) / 2 - c0
                c.face([q[0], q[1], Vector((q[1].x, q[1].y, -0.08)), Vector((q[0].x, q[0].y, -0.08))], out=Vector((o.x, o.y, 0)) * sg)
    # what the floor has given to it in the meantime
    for i in range(16):
        t = r.uniform(0.15, math.pi - 0.15)
        e = edge(t)
        w = r.uniform(0.25, 1.02)
        fk.shade(v, [(c0.x + (e.x - c0.x) * w, c0.y + (e.y - c0.y) * w, 0.1)], r.uniform(0.18, 0.42), r.uniform(0.6, 1.7))
    with v.at(3.4, YM - 4.6, 0.10, rz=205, ry=-4):
        bits.butt(v, 1.9, 0.4, seed=7, crush=0.4)
    with v.at(-4.0, YM - 3.4, 0.13, rz=60):
        bits.match(v, 0.4, seed=5)
    p.mark("in", (0, YM, LV))
    fk.shade(v, [(0, 1, 0)], 0.3, 3.0)


# ---------------------------------------------------------------- tape

def tape_roll(p):
    """GRIPE gaffer on its edge, held to the floor by a length of itself: one drives over that and through the roll."""
    v, c = p.v, p.c
    RO_, RC, W = 3.40, 2.45, 3.10
    h = W / 2
    z0 = RO_
    n = 72
    TP = M("tape")
    m = kit.Matrix.Translation((0, h, z0)) @ kit.mat_rot(90, 0, 0)
    core, lay = GOODS2["core"], GOODS2["layers"]
    r = v.rng
    with v.at(m=m), v.part(b=0.5):
        # outside: the cloth of the last turn; its end stands off
        v.lathe([(RO_ - 0.02, 0.0), (RO_, 0.03), (RO_, W - 0.03), (RO_ - 0.02, W)], n, TP, wear=[0.6, 0.0, 0.6])
        for z, sg in ((0.0, -1), (W, 1)):
            for r0, r1, a0, a1 in ((RC + 0.16, RO_ - 0.02, 0.0, 1.0),):
                for i in range(n):
                    a, b = TAU * i / n, TAU * (i + 1) / n
                    L0, L1 = bits.fold(i * 6 / n), bits.fold((i + 1) * 6 / n)
                    if (i * 6) % n == 0:
                        L0 = round(L0)
                    q = [(r0, a, L0, 1.0), (r0, b, L1, 1.0), (r1, b, L1, 0.0), (r1, a, L0, 0.0)]
                    v.face([(x * math.cos(t), x * math.sin(t), z + sg * 0.012 * math.sin(7 * t + x * 5)) for x, t, _, _ in q], M("goods2"),
                           [atlas.uv(lerp(lay[0] + 2, lay[2] - 2, s), lerp(lay[1] + 2, lay[3] - 2, 1 - w)) for _, _, s, w in q], smooth=True, out=(0, 0, sg))
        # core of grey board, its print to be read by whoever drives through
        for i in range(n):
            a, b = TAU * i / n, TAU * (i + 1) / n
            for z, zz in zip(linspace(0, W, 3), linspace(0, W, 3)[1:]):
                q = [(a, z), (a, zz), (b, zz), (b, z)]
                v.face([(RC * math.cos(t), RC * math.sin(t), k) for t, k in q], M("goods2"),
                       [atlas.uv(lerp(core[0], core[2], 1 - t / TAU), lerp(core[3] - 2, core[1] + 2, k / W)) for t, k in q], smooth=True, out=(-math.cos(a), -math.sin(a), 0))
        for z, sg in ((-0.02, -1), (W + 0.02, 1)):
            for i in range(n):
                a, b = TAU * i / n, TAU * (i + 1) / n
                q = [(RC, a, 0.0), (RC + 0.17, a, 1.0), (RC + 0.17, b, 1.0), (RC, b, 0.0)]
                v.face([(x * math.cos(t), x * math.sin(t), z) for x, t, _ in q], M("goods2"), [atlas.uv(lerp(core[0], core[2], t / TAU), core[1] + 3 + 14 * w) for _, t, w in q], out=(0, 0, sg), wear=0.6)
        # the free end
        for g in (v,):
            def tail(a, z):
                t = rad(150) - a / RO_
                q = RO_ + 0.03 + 0.30 * smooth(0.5, 2.3, a) ** 1.3
                return (q * math.cos(t), q * math.sin(t), z)
            g.shell(tail, linspace(0, 2.3, 8), [0.0, W / 2, W], 0.025, TP, inner=TP, wear=0.6)
    with c.at(m=m), c.part():
        c.lathe([(RC, 0.0), (RO_, 0.0), (RO_, W), (RC, W), (RC, 0.0)], 36)
    # the strip that holds it: over a hump, through the core, down again
    top = z0 - RC + 0.03
    ln = lines.s_curve(top - 0.04, 9.0, 8.0, 0.6, 0.5, total=8.6)
    S = ln.S
    ya = -h - ln.end[1] + 0.75
    fr = fk.frames(ln, 0.6, 3.0, y0=ya, z0=0.04)
    back = []
    for f in reversed(fr[:-1]):
        back.append(fk.Fr((0, -f.p.y, f.p.z), (0, f.t.y, -f.t.z), (0, f.t.z, f.t.y), 0))
    mid = [fk.Fr((0, q, top), (0, 1, 0), UP) for q in linspace(fr[-1].p.y, -fr[-1].p.y, 5)[1:]]
    al = fr + mid + back[0:]
    s = 0.0
    for i, f in enumerate(al):
        if i:
            s += (f.p - al[i - 1].p).length
        f.s = s
    hw = 1.5

    def sec(i, f):
        # inside the roll it lies in the round of the core
        k = smooth(h + 0.9, h - 0.1, abs(f.p.y))
        return fk.band(hw - 0.05 * math.sin(f.s * 1.7), 0.04, 8, r=0.015, seg=1, under=8, shape=lambda w: k * (RC - math.sqrt(RC * RC - w * w)) + 0.02 * math.sin(f.s * 2.2 + w * 2) * (1 - k) * (0.3 if f.p.z < 0.1 else 1))
    fk.loft(v, al, sec, TP, wear=lambda j: 0.5 if j < 4 else 0.0)
    fk.loft(c, al, lambda i, f: [(-1.75, -0.12), (1.75, -0.12)] + [(w, smooth(h + 0.9, h - 0.1, abs(f.p.y)) * (RC - math.sqrt(RC * RC - w * w))) for w in (1.6, 1.1, 0.55, 0.0, -0.55, -1.1, -1.6)], caps=(True, True))
    e = al[0]
    fk.wedge(c, e, 1.6, 0.05, 0.6)
    fk.wedge(c, fk.back(al[-1]), 1.6, 0.05, 0.6)
    # its ends, torn off with teeth
    for f, sg in ((al[0], -1), (al[-1], 1)):
        for k in range(12):
            w = lerp(-hw, hw, (k + 0.5) / 12)
            d = r.uniform(0.04, 0.22)
            q = [f.at(w - hw / 12, 0.0), f.at(w + hw / 12, 0.0), f.at(w + r.uniform(-0.05, 0.05), 0.0) + Vector((0, sg * d, 0))]
            v.face(q, TP, out=UP, wear=0.5)
    p.mark("in", (0, -h, top))
    fk.shade(v, [(0, 0, 0)], 0.3, 2.0)


# ---------------------------------------------------------------- teeth

def false_teeth_glass(p):
    v, c = p.v, p.c
    R, H, T = 2.30, 6.2, 0.16
    GL = M("glass")
    n = 40
    # thick bottom, a slight taper
    out = [(0.0, 0.0), (R - 0.45, 0.0), (R - 0.30, 0.08), (R - 0.24, 0.30), (R, H - 0.12), (R - 0.04, H - 0.02), (R - T / 2, H)]
    inn = [(R - T / 2, H), (R - T, H - 0.05), (R - T - 0.02, H - 0.14), (R - T - 0.24, 0.62), (R - T - 0.42, 0.46), (0.0, 0.42)]
    v.lathe(out, n, GL, wear=0.2)
    v.lathe(inn, n, GL)
    # water, not new, with a skin
    lv = 4.55
    rr = lerp(R - T - 0.24, R - T - 0.02, (lv - 0.62) / (H - 0.76)) - 0.01
    v.face([(rr * math.cos(TAU * i / n), rr * math.sin(TAU * i / n), lv) for i in range(n)], GL, out=UP)
    v.lathe([(rr - 0.01, lv - 0.05), (rr + 0.012, lv - 0.02), (rr + 0.012, lv + 0.05), (rr - 0.01, lv + 0.07)], n, M("litter"), smooth=True)
    f0 = len(v.F) - 3 * n
    for f in range(f0, len(v.F)):
        v.FU[f] = tuple(bits.place(LITTER["crust"], 0.2 + 0.1 * k, 0.4) for k in range(4))
    r = v.rng

    def jaw(upper, m):
        """One half of a set: a horseshoe of gum with fourteen teeth."""
        N = 14

        def arch(t, k=1.0):
            """t = -1..1 along the row, seen from above, front toward -Y."""
            a = t * rad(100)
            return Vector((1.34 * k * math.sin(a), 0.55 - 1.62 * k * math.cos(a) + 0.35 * (abs(t) ** 3), 0))
        sg = -1 if upper else 1
        with v.at(m=m):
            i0 = len(v.F)
            P = [arch(t) for t in linspace(-1.04, 1.04, 23)]
            prof = [(-0.25, 0.30), (-0.33, 0.12), (-0.31, -0.08), (-0.20, -0.24), (0.0, -0.30), (0.20, -0.24), (0.29, -0.08), (0.30, 0.12), (0.21, 0.30), (0.0, 0.34)]
            R = []
            for i, q in enumerate(P):
                d = (P[min(len(P) - 1, i + 1)] - P[max(0, i - 1)]).normalized()
                e = min(i, len(P) - 1 - i)
                k = {0: 0.30, 1: 0.86}.get(e, 1.0)
                q = q - d * 0.10 * (1 if i == 0 else -1 if i == len(P) - 1 else 0)
                R.append([q + Vector((d.y, -d.x, 0)) * -a * k + UP * (b * k + 0.02) for a, b in prof])
            with v.part():
                m_ = len(prof)
                for i in range(len(R) - 1):
                    for j in range(m_):
                        k = (j + 1) % m_
                        v.face([R[i][j], R[i][k], R[i + 1][k], R[i + 1][j]], M("litter"), [(i * 0.22, j * 0.2), (i * 0.22, j * 0.2 + 0.2), (i * 0.22 + 0.22, j * 0.2 + 0.2), (i * 0.22 + 0.22, j * 0.2)], smooth=True,
                               out=(R[i][j] + R[i + 1][k]) / 2 - (P[i] + P[i + 1]) / 2 - UP * 0.02)
                for q, d in ((R[0], P[0] - P[1]), (R[-1], P[-1] - P[-2])):
                    v.face(q, M("litter"), [(0.1 * a, 0.1 * b) for a, b in prof], smooth=True, out=d)
            if upper:          # the plate across the roof
                us, vs = linspace(0, 1, 7), linspace(-1, 1, 13)
                def roof(k, t):
                    a, b = arch(t, 0.86), Vector((0, 0.75, 0))
                    q = a.lerp(b, k)
                    q.z = -0.05 - 0.75 * math.sin(k * math.pi / 2) ** 0.8
                    return q
                v.grid(roof, us, vs, M("litter"), smooth=True)
                v.grid(lambda k, t: roof(k, t) + UP * 0.06, us, vs, M("litter"), smooth=True, flip=True)
            for f in range(i0, len(v.F)):
                v.FU[f] = tuple(bits.place(LITTER["gum"], bits.fold(a * 0.5), bits.fold(b * 0.5)) for a, b in v.FU[f])
            for k in range(N):
                t = (k + 0.5) / N * 2 - 1
                j = abs(t)
                a, b = arch(t - 0.9 / N), arch(t + 0.9 / N)
                d = (b - a)
                w = d.length * 0.5
                d.normalize()
                o = Vector((d.y, -d.x, 0))
                c_ = arch(t)
                hh = lerp(0.62, 0.40, smooth(0.35, 0.65, j)) + (0.05 if 0.22 < j < 0.36 else 0) + r.uniform(-0.02, 0.02)
                th = lerp(0.12, 0.24, smooth(0.3, 0.7, j))
                rows = [(0.16, 0.80, th * 0.9), (0.30, 1.0, th), (0.55, 1.02, th * 0.95), (0.85, 0.96, th * 0.7), (1.0, 0.80, th * 0.42)]
                O = [(math.copysign(abs(math.cos(q)) ** 0.6, math.cos(q)), math.copysign(abs(math.sin(q)) ** 0.8, math.sin(q))) for q in [TAU * (i + 0.5) / 8 for i in range(8)]]
                rings = [[c_ + d * (x * w * 0.94 * kx) + o * (y * ky + 0.04 * (1 - z)) + UP * (0.10 + hh * z) for x, y in O] for z, kx, ky in rows]
                u0 = r.random() * 0.4
                with v.part():
                    for A, B, (za, _, _), (zb, _, _) in zip(rings, rings[1:], rows, rows[1:]):
                        for i in range(8):
                            q = (i + 1) % 8
                            v.face([A[i], A[q], B[q], B[i]], M("litter"), [bits.place(LITTER["tooth"], u0 + 0.5 * x_, z_) for x_, z_ in ((i / 8, 1 - za * 0 - (1 - za)), ((i + 1) / 8, za), ((i + 1) / 8, zb), (i / 8, zb))],
                                   smooth=True, out=(A[i] + A[q]) / 2 - c_ - UP * ((A[i] + A[q]) / 2 - c_).z)
                    v.face(rings[-1], M("litter"), [bits.place(LITTER["tooth"], u0 + 0.2, 0.97)] * 8, out=UP, smooth=True)
        assert sg
    # lower one on the bottom, upper one askew on it, upside down as they are put in
    jaw(False, kit.Matrix.Translation((0.05, 0.05, 0.80)) @ kit.mat_rot(4, 0, 24))
    jaw(True, kit.Matrix.Translation((-0.05, -0.02, 2.45)) @ kit.mat_rot(196, 9, 40))
    with c.part():
        c.lathe([(0.0, 0.0), (R - 0.24, 0.0), (R, H), (0.0, H)], 20)
    fk.shade(v, [(0, 0, 0)], 0.25, 2.5)


def BUILD(sid):
    p = fk.Piece(sid, seed=640 + IDS.index(sid), **{"mug_lying": dict(rays=40, reach=5.0), "paint_tin": dict(rays=40, reach=3.0), "tape_roll": dict(reach=1.5)}.get(sid, {}))
    {"ashtray": ashtray, "bottle_lying": bottle_lying, "bottle_broken": bottle_broken, "can_crushed": can_crushed, "mug_lying": mug_lying, "paint_tin": paint_tin, "tape_roll": tape_roll,
     "false_teeth_glass": false_teeth_glass}[sid](p)
    return p
