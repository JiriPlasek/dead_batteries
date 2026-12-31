"""Toy track of Sprue & Son, faded red with grey clips. Every joint is an upright plane with the track level, so that all pieces join.

The running surface lies 0.2 above the zero of a piece, 9 m between the lips. One drives along +Y.
"""
import math

import atlas
import fk
import kit
import lines
from fk import Fr, M, UP, Vector, lerp, linspace, rad

IDS = ["track_straight", "track_curve", "track_ramp", "track_ramp_low", "track_kicker", "track_end", "track_support_low", "track_support_high", "track_loop"]
T0 = lines.CARD                 # height of the running surface on the floor
W, WO, LIP = lines.TRACK_IN, lines.TRACK_W, lines.TRACK_LIP
R, BANK = 24.0, 24.0
SHOTS = {}


def section(lip=1.0, drop=0.0, col=False, t=None):
    """Track seen along the way: floor at 0, lips to 0.8. lip = 0..1 lets them fade out. drop lowers what is on top."""
    t = t or (0.3 if col else T0)
    L = LIP * lip
    if col:
        side = [(WO, L), (4.6, L), (4.5, 0.55 * L), (4.3, 0.16 * L), (3.95, 0.0)]
        flat = [1.4, -1.4]
    else:
        side = [(WO, 0.0), (WO, 0.80 * L), (4.91, 0.94 * L), (4.82, L), (4.68, L), (4.59, 0.94 * L), (4.545, 0.80 * L), (4.50, 0.34 * L), (4.44, 0.15 * L), (4.32, 0.04 * L), (4.12, 0.0)]
        flat = [2.8, 1.4, 0.0, -1.4, -2.8]
    top = side + [(w, 0.0) for w in flat] + [(-w, h) for w, h in reversed(side)]
    # what a wheel rolls on sinks with drop, the outside stays above the underside
    top = [(w, max(h - drop, -t + 0.02)) for w, h in top]
    low = [(-WO, -t), (0.0, -t), (WO, -t)] if not col else [(-WO, -t), (WO, -t)]
    return low + top


A = atlas.TRACK


def unrolled():
    """Distance from the middle, over the lip and down outside, for every point of the full section."""
    q = section()
    k = next(i for i, (w, h) in enumerate(q) if i > 3 and abs(w - 2.8) < 1e-6) - 1          # last point of the right lip, on the floor
    out = {j: q[j][0] for j in range(k, len(q)) if abs(q[j][1]) < 1e-9 and abs(q[j][0]) < 4.2}
    d = q[k][0]
    for j in range(k - 1, 1, -1):
        d += math.dist(q[j], q[j + 1])
        out[j] = d
    n = len(q)
    for j in range(2, k + 1):          # the left side is the mirror image: point 3 is the outer foot on the right, the last one on the left
        out[n + 2 - j] = -out[j]
    return out


UN = unrolled()
NS = len(section())


def track_uv(fr):
    def uv(i, j, f):
        v = fr[i].s / A["run"]
        if f < 2:          # underside: each half squeezed into the plain column
            q = abs(section()[j][0]) / WO
            return lerp(A["under"][1] - 6, A["under"][0] + 6, q) / 2048.0, v
        return (A["mid"] + UN[j if j else NS] * A["px"]) / 2048.0, v
    return uv


def lay(p, fr, lip=lambda i: 1.0, end=False, start=True, limit=1.9, ribs=True):
    """Track over the frames: visible, collision, and a filled foot where it is too low to drive under."""
    m = len(fr)
    fk.loft(p.v, fr, lambda i, f: section(lip(i)), M("track"), wear=lambda j: 0.45 if 5 <= j <= 9 or NS - 8 <= j <= NS - 4 else 0.08, uv=track_uv(fr),
            capuv=lambda w, h: ((A["under"][0] + 20 + (w + 5) * 12) / 2048.0, 0.5 + h * 0.06))
    if end:
        fk.solid(p.c, fr, lambda i, f, d: section(lip(i), d, True))
    else:
        fk.loft(p.c, fr, lambda i, f: section(lip(i), 0.0, True))
    runs, cur = [], []
    for i, f in enumerate(fr):              # stretches that hang low over the floor
        z = min(f.at(-WO, -T0).z, f.at(WO, -T0).z)
        hi = max(f.at(-WO, -T0).z, f.at(WO, -T0).z)
        if f.n.z > 0.2 and z < limit and hi > 0.03:
            cur.append(f)
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    for q in runs:
        if len(q) > 1:
            foot(p, q)
    if ribs:
        under(p, fr, limit)
    return m


def under(p, fr, limit):
    """Ribs below, where one can see them: two along the track and one across every other metre."""
    free = [f.n.z < 0.2 or min(f.at(-WO, -T0).z, f.at(WO, -T0).z) > limit * 0.75 for f in fr]
    v = p.v
    i0 = len(v.F)
    last = -9.0
    for f, ok in zip(fr, free):
        if ok and f.s - last > 1.75:
            last = f.s
            a, b = f.at(-4.72, -T0 - 0.10), f.at(4.72, -T0 - 0.10)
            for w0, w1 in ((-4.72, -2.5), (-2.5, 2.5), (2.5, 4.72)):
                h = 0.20 if abs(w0 + w1) < 0.1 else 0.13
                q0, q1 = f.at(w0, -T0 - h), f.at(w1, -T0 - h)
                r0, r1 = f.at(w0, -T0 + 0.02), f.at(w1, -T0 + 0.02)
                t = f.t * 0.09
                v.face([q0 - t, q1 - t, q1 + t, q0 + t], M("track"), out=-f.n, wear=0.6)
                v.face([q0 - t, q1 - t, r1 - t, r0 - t], M("track"), out=-f.t, wear=0.2)
                v.face([q0 + t, q1 + t, r1 + t, r0 + t], M("track"), out=f.t, wear=0.2)
    for w in (-2.5, 2.5):
        for f, g, a, b in zip(fr, fr[1:], free, free[1:]):
            if a and b:
                q = [(w - 0.09, -T0 + 0.02), (w - 0.09, -T0 - 0.26), (w + 0.09, -T0 - 0.26), (w + 0.09, -T0 + 0.02)]
                for (w0, h0), (w1, h1), o in ((q[0], q[1], -f.b), (q[1], q[2], -f.n), (q[2], q[3], f.b)):
                    v.face([f.at(w0, h0), f.at(w1, h1), g.at(w1, h1), g.at(w0, h0)], M("track"), out=o, wear=0.5 if o == -f.n else 0.1)
    fk.spot(v, i0, (A["under"][0] + 40, 900, A["under"][0] + 200, 1060))


def foot(p, fr, half=4.7):
    """Closes the space between a low piece of track and the floor."""
    def sec(i, f):
        a, b = f.at(-half, -T0 + 0.01), f.at(half, -T0 + 0.01)
        return [Vector((a.x, a.y, -0.02)), Vector((b.x, b.y, -0.02)), b, a]
    p.solids = getattr(p, "solids", []) + [fr]
    for g in (p.v, p.c):
        solid3(g, fr, sec, M("clip"))


def solid3(g, fr, sec, mat, wear=0.1):
    """Loft whose section is given as points in the world."""
    R_ = [sec(i, f) for i, f in enumerate(fr)]
    K = len(R_[0])
    acc = 0.0
    with g._auto():
        for i in range(len(fr) - 1):
            d = (fr[i + 1].p - fr[i].p).length
            for j in range(K):
                k = (j + 1) % K
                q = [R_[i][k], R_[i][j], R_[i + 1][j], R_[i + 1][k]]
                h0, h1 = 0.0, (q[0] - q[1]).length
                g.face(q, mat, [(h1, acc), (h0, acc), (h0, acc + d), (h1, acc + d)], wear=wear, smooth=False)
            acc += d
        g.face(R_[0], mat, wear=wear)
        g.face(list(reversed(R_[-1])), mat, wear=wear)


def clip(p, f, sg):
    """Half of the grey clip that holds two pieces together; f = frame of the joint, sg = +1 when the piece lies ahead of it."""
    v = p.v
    for side in (-1, 1):
        with v.part():
            a, b = f.at(0, 0), f.at(0, 0) + f.t * 0.62 * sg
            sec = [(4.96, -T0), (5.22, -T0), (5.26, -T0 + 0.05), (5.26, 0.48), (5.21, 0.56), (5.02, 0.56), (4.96, 0.50)]
            ring = []
            for q, k in ((a, 0.0), (b - f.t * 0.05 * sg, 0.0), (b, 0.05)):
                mid = (5.11, 0.18)
                ring.append([q + f.b * side * lerp(w, mid[0], k * 2) + f.n * lerp(h, mid[1], k * 2) for w, h in sec])
            for r0, r1 in zip(ring, ring[1:]):
                for i in range(len(sec)):
                    j = (i + 1) % len(sec)
                    m = (r0[i] + r0[j]) / 2 - (a + f.b * side * 5.11 + f.n * 0.18)
                    v.face([r0[i], r0[j], r1[j], r1[i]], M("clip"), out=m - f.t * m.dot(f.t), wear=0.5)
            v.face(ring[-1], M("clip"), out=f.t * sg, wear=0.5)
            v.face(ring[0], M("clip"), out=f.t * -sg, wear=0.2)
        o = f.at(side * 5.26, 0.16) + f.t * 0.33 * sg          # pin
        v.cyl(0.13, 0.05, o, 10, M("clip"), c=0.02, axis=tuple(f.b * side), wear=0.8)


def ends(p, fr, first=True, last=True):
    if first:
        clip(p, fr[0], 1)
        p.joint("in", fr[0].p, -fr[0].t)
    if last:
        clip(p, fr[-1], -1)
        p.joint("out", fr[-1].p, fr[-1].t)


def straight(L):
    n = int(round(L))
    return [Fr((0, -L / 2 + L * i / n, T0), (0, 1, 0), (0, 0, 1), L * i / n) for i in range(n + 1)]


def curve(n=44):
    """Quarter circle about the origin from (24, 0) to (0, 24), the bank comes and goes without a kink."""
    L = R * math.pi / 2
    fine = 2000

    def pt(s):
        a, q = s / R, rad(BANK) * (1 - math.cos(math.tau * s / L)) / 2
        return Vector((R * math.cos(a), R * math.sin(a), WO * math.sin(q) + T0 * math.cos(q))), a, q
    fr = []
    for i in range(n + 1):
        s = L * i / n
        p, a, q = pt(s)
        e = L / fine
        d = pt(min(L, s + e))[0] - pt(max(0.0, s - e))[0]
        if i in (0, n):
            d = Vector((-math.sin(a), math.cos(a), 0))
        out = Vector((math.cos(a), math.sin(a), 0))
        fr.append(Fr(p, d, UP * math.cos(q) - out * math.sin(q), s))
    # both ends to the millimetre
    fr[0].p, fr[-1].p = Vector((R, 0, T0)), Vector((0, R, T0))
    fr[0].t, fr[-1].t = Vector((0, 1, 0)), Vector((-1, 0, 0))
    for f in (fr[0], fr[-1]):
        f.n = Vector(UP)
        f.b = f.t.cross(f.n)
    return fr


def rise(H, L):
    ln = lines.track_rise(H, L)
    fr = fk.frames(ln, 1.0, 1.6, y0=-L / 2, z0=T0)
    fr[-1].p = Vector((0, L / 2, H + T0))
    fr[0].t = fr[-1].t = Vector((0, 1, 0))
    fr[0].n = fr[-1].n = Vector(UP)
    return fr


def loop():
    off, run = 5.2, 18.0
    p, A = lines.loop(10.0, 10.0, off)
    out = []
    n = len(p) - 1
    k = int(round((2 * math.pi * 10 + 10) / 0.62))
    for i in range(k + 1):
        x, y, z, a = p[int(round(n * i / k))]
        out.append(Fr((x, y, z + T0), (A * (1 - math.cos(a)), math.cos(a), math.sin(a)), (A * math.sin(a), -math.sin(a), math.cos(a))))
    m = 12
    a, b = out[0], out[-1]
    a.t, a.n, b.t, b.n = Vector((0, 1, 0)), Vector(UP), Vector((0, 1, 0)), Vector(UP)
    a.p.x, b.p.x, a.p.z, b.p.z = -off, off, T0, T0
    a.b = b.b = Vector((1, 0, 0))
    pre = [Fr((-off, lerp(-run, a.p.y, i / m), T0), (0, 1, 0), UP) for i in range(m)]
    post = [Fr((off, lerp(b.p.y, run, i / m), T0), (0, 1, 0), UP) for i in range(1, m + 1)]
    fr = pre + out + post
    for f, g in zip(fr, fr[1:]):
        g.s = f.s + (g.p - f.p).length
    return fr, len(pre), len(pre) + len(out) - 1


def support(p, H):
    """Trestle: feet, two columns, a beam with a saddle for the track."""
    vc = p.vc
    v, c = p.v, p.c
    b = 0.5
    for sg in (-1, 1):
        # column: tapers towards the top
        zs = linspace(0.35, H - b, 5)
        for g in (v, c):
            with g._auto():
                rings = []
                for z in ([0.0, 0.35] + zs[1:]) if g is v else (0.0, 0.35, H - b):
                    q = (z - 0.35) / (H - b - 0.35)
                    if z < 0.36:
                        x0, x1, y = 4.2 if z < 0.01 else 4.25, 6.2 if z < 0.01 else 6.1, 1.5 if z < 0.01 else 1.42
                    else:
                        x0, x1, y = 4.35, lerp(5.6, 5.3, q), lerp(1.05, 0.75, q)
                    rings.append([(sg * x0, -y, z), (sg * x1, -y, z), (sg * x1, y, z), (sg * x0, y, z)])
                    if abs(z - 0.35) < 1e-6:
                        rings.append([(sg * 4.35, -1.05, z + 0.02), (sg * 5.6, -1.05, z + 0.02), (sg * 5.6, 1.05, z + 0.02), (sg * 4.35, 1.05, z + 0.02)])
                for r0, r1 in zip(rings, rings[1:]):
                    ctr = Vector((sg * 5.0, 0, (r0[0][2] + r1[0][2]) / 2))
                    for i in range(4):
                        j = (i + 1) % 4
                        m = (Vector(r0[i]) + Vector(r0[j])) / 2 - ctr
                        up = r1[0][2] - r0[0][2] < 0.03
                        g.face([r0[i], r0[j], r1[j], r1[i]], M("clip"), out=(0, 0, 1) if up else (m.x, m.y, 0), wear=0.35)
                g.face(rings[0], M("clip"), out=(0, 0, -1))
                g.face(rings[-1], M("clip"), out=(0, 0, 1))
        for i in range(1, int(H / 1.15)):          # ledges of the moulded blocks
            z = 0.35 + 1.15 * i
            if z < H - b - 0.3:
                q = (z - 0.35) / (H - b - 0.35)
                x1, y = lerp(5.6, 5.3, q), lerp(1.05, 0.75, q)
                v.box(x1 - 4.35 + 0.12, 2 * y + 0.12, 0.13, (sg * (4.35 + x1) / 2, 0, z), M("clip"), c=0.03, wear=0.7)
        # cheeks that hold the lips
        vc.box(0.22, 1.5, b + 0.5, (sg * 5.12, 0, H + 0.0), M("clip"), c=0.05)
    vc.box(10.4, 1.5, b, (0, 0, H - b / 2), M("clip"), c=0.06, step=1.6)


def BUILD(sid):
    p = fk.Piece(sid, seed=501 + IDS.index(sid))
    if sid == "track_straight":
        fr = straight(16.0)
        lay(p, fr)
        ends(p, fr)
    elif sid == "track_curve":
        fr = curve()
        lay(p, fr)
        ends(p, fr)
    elif sid in ("track_ramp", "track_ramp_low"):
        fr = rise(7.0, 32.0) if sid == "track_ramp" else rise(3.5, 24.0)
        lay(p, fr)
        ends(p, fr)
        if sid == "track_ramp":
            carry(p, fr, 0.72)
    elif sid == "track_kicker":
        ln = lines.KICKER
        fr = fk.frames(ln, 1.0, 2.0, y0=-7.5, z0=T0)
        lay(p, fr, end=True, limit=9.0)
        ends(p, fr, last=False)
        fk.check_foot(sid, ln)
    elif sid == "track_end":
        ln = lines.LEAD
        y1 = ln.end[1]
        fr = fk.frames(ln, 0.4, 3.0, y0=-2.0, z0=0.0)
        for f in fr:                        # begins in the floor
            f.p.z -= 0.05 * (1 - kit.smooth(0.0, 0.7, f.s))
        fr = fr[:-1] + [Fr((0, lerp(-2 + y1, 2.0, q), T0), (0, 1, 0), UP) for q in (0.0, 0.5, 1.0)]
        lay(p, fr, lip=lambda i: max(0.02, kit.smooth(0.2, 3.4, fr[i].p.y + 2)))
        ends(p, fr, first=False)
    elif sid.startswith("track_support"):
        support(p, 3.5 if sid.endswith("low") else 7.0)
    elif sid == "track_loop":
        fr, i0, i1 = loop()
        lay(p, fr)
        ends(p, fr)
        pylons(p, fr, i0, i1)
        top = max(f.p.z for f in fr)
        print("LOOP top of track %.2f, bank %.1f deg" % (top, max(math.degrees(math.asin(min(1, abs(f.b.z)))) for f in fr)))
        kit.write_json("track_loop", {"about": "Centre line of the running surface, every other frame: point, surface normal, travel direction. Godot axes.",
                                      "width": 2 * W, "entry": kit.godot(fr[0].p), "exit": kit.godot(fr[-1].p),
                                      "line": [[*kit.godot(f.p), *kit.godot(f.n), *kit.godot(f.t)] for f in fr[::2]]})
    return p


def carry(p, fr, at):
    """A grey post under a long way up, where one can still pass on both sides."""
    f = min(fr, key=lambda q: abs(q.s / fr[-1].s - at))
    for sg in (-1, 1):
        a = f.at(sg * 4.2, -T0)
        p.vc.box(1.0, 1.0, a.z + 0.05, (a.x, a.y, 0), M("clip"), c=0.08, base=True)
    p.vc.box(9.4, 1.0, 0.4, (0, f.p.y, f.at(0, -T0).z - 0.18), M("clip"), c=0.06, step=2.0)


def pylons(p, fr, i0, i1):
    """Two grey posts outside hold the loop at the height of its middle."""
    v, c = p.v, p.c
    for half in (True, False):
        best = min((f for f in fr[i0:i1] if (f.p.y > 0) == half), key=lambda f: abs(f.p.z - 10.0) + (0 if abs(f.n.y) > 0.5 else 50))
        k = 1 if half else -1
        for w in (-3.4, 3.4):
            a = best.at(w, -T0)
            y = a.y + k * 1.0
            for g in (v, c):
                g.box(0.9, 1.3, a.z + 1.1, (a.x, y - k * 0.1, 0), M("clip"), c=0.1, base=True, step=2.0)
            p.vc.box(1.6, 3.4, 0.4, (a.x, y, 0), M("clip"), c=0.08, base=True)
        a = best.at(0, -T0)
        p.vc.box(8.6, 0.7, 1.4, (a.x, a.y + k * 0.62, a.z), M("clip"), c=0.1, step=2.0)
