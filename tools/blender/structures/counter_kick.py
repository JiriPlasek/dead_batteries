"""Dale's counter, seen from the floor. Its brass foot rail can be driven from one end to the other. Below it are a hole that a rat has gnawed
and a place where the kick board came off; behind them it is dark, 34 m deep and open towards Dale. From his side a shelf that gave way
is a ramp: out through the front, where somebody has kicked it, and over the rail."""
import json
import math
import os

import a51
import kit
import under as u
from kit import Vector, clamp, lerp, rad

IDS = ["counter_kick"]
HX, BACK, FT = 64.0, -34.0, 2.1             # half its length, where Dale's side begins, thickness of the front
KICK, REC, KT = 7.0, 4.5, 0.9               # the kick board: height, how far back it stands, thickness
BOT, BT = 8.6, 1.57                         # upper side of the lowest shelf, thickness
TOP0, TOP1 = 64.0, 67.2
STILES = (-32.0, 0.0, 32.0)
PANELS = [(-60.0, -34.7), (-29.3, -2.7), (2.7, 29.3), (34.7, 60.0)]
PZ = (13.0, 57.0)
PROF = [(0.0, -0.30), (0.75, -0.42), (1.2, -1.25), (3.1, -1.25), (4.2, -0.72)]              # moulding: metres from the frame, depth
HOLE = (-54.95, -39.75)                     # the ramp; the hole is a little wider
MOUSE = (-10.5, 6.5, 5.9)                   # middle, half width, height
DOOR = (33.0, 46.0)
RY, RR, RT = 5.5, 1.6, 10.0                 # foot rail: distance from the front, radius, height of its upper side
KITS = json.load(open(os.path.join(kit.HERE, "..", "room", "kits.json"), encoding="utf-8"))


# ------------------------------------------------------------------------------------------------- lines

def ramp_line():
    L = a51.curve([("a", 14.0, 14.5), ("l", (BOT - 14.0 * (1 - math.cos(rad(14.5)))) / math.sin(rad(14.5)))], deg=3.0, step=3.4)
    U = L[-1][0] - 0.4
    return [(p[0] - U, *p[1:]) for p in L]


def rail_line():
    a = rad(17.0)
    up = (RT - 61.0 * (1 - math.cos(a))) / math.sin(a)
    U = 61.0 * math.sin(a) + up * math.cos(a)
    L = a51.curve([("a", 14.0, 17.0), ("l", up), ("a", 47.0, -17.0), ("l", 75.4), ("a", 47.0, 13.0)], deg=3.0, step=4.2)
    return [(p[0] - 20.0 - U, *p[1:]) for p in L]


def ride_report():
    L = ramp_line()
    y0, z0, a = L[-1][:3]
    for v in (12, 20, 32, 55):
        vz, vy = v * math.sin(a), v * math.cos(a)
        t = (vz + math.sqrt(vz * vz + 44 * z0)) / 22
        k = (RY - RR - y0) / vy
        print("RIDE ramp: %d m/s, %.1f high over the rail (rail %.1f there), top %.1f, lands %.0f m in front" % (v, z0 + vz * k - 11 * k * k, a51.height_at(rail_line(), HOLE[1]), z0 + vz * vz / 44, y0 + vy * t))
    L = rail_line()
    x0, z0, a = L[-1][:3]
    print("RIDE rail from x %.1f to %.1f, lip %.1f high, %.0f degrees" % (L[0][0], x0, z0, math.degrees(a)))
    for v in (20, 32, 55):
        vz, vx = v * math.sin(a), v * math.cos(a)
        t = (vz + math.sqrt(vz * vz + 44 * z0)) / 22
        print("RIDE rail: %d m/s lands %.0f m beyond the end" % (v, vx * t))


# ------------------------------------------------------------------------------------------------- broken wood

def uneven(a, b, n, q, k=2.6):
    """n + 1 places from a to b, no two gaps alike."""
    w = [math.exp(q.uniform(0.0, math.log(k * k))) for _ in range(n)]
    out = [0.0]
    for v in w:
        out.append(out[-1] + v)
    return [lerp(a, b, v / out[-1]) for v in out]


def jag(x0, x1, z0, z1, seed, n=15):
    """Edge of a hole in a board whose grain runs upright: straight splits at the sides, above it teeth, some of them long."""
    q = kit.random.Random(seed)
    out = [(x0, z0), (x0 + 0.12, lerp(z0, z1, 0.32)), (x0 - 0.08, lerp(z0, z1, 0.62))]
    for i, x in enumerate(uneven(x0 + 0.1, x1 - 0.1, n, q)):
        t = (x - x0) / (x1 - x0)
        out.append((x, z1 - 2.6 * abs(2 * t - 1) ** 2.4 + (q.uniform(0.0, 1.5) if i % 2 else -0.3 - 2.4 * q.random() ** 2.2)))
    return out + [(x1 + 0.1, lerp(z0, z1, 0.58)), (x1 - 0.1, lerp(z0, z1, 0.28)), (x1, z0)]


def splinter(g, p, d, w, L, seed=1):
    """Long thin piece of wood that stands off a broken edge."""
    if g.iscol:
        return
    with g.at(m=u.on(p, d)), g.part():
        q = kit.random.Random(seed)
        a = [(w * 0.5, 0, -0.1), (-w * 0.5, 0.05, -0.1), (0.05, w * 0.32, -0.1)]
        t = (q.uniform(-0.2, 0.2) * w, 0.1 * w, L)
        o = q.uniform(0, 16)
        for i in range(3):
            j = (i + 1) % 3
            g.face([a[i], a[j], t], "floor_wood", [u.wood("torn", o, i), u.wood("torn", o, i + w), u.wood("torn", o + L, i + w / 2)], out=(a[i][0] + a[j][0], a[i][1] + a[j][1] - 0.2 * w, 0), wear=[0.2, 0.2, 1.0])


def stub(g, x, sg, z0, z1, y0, y1, seed, n=6, L=1.25):
    """Broken end of a horizontal timber: from x on its fibres go on in direction sg, some further than others."""
    q = kit.random.Random(seed)
    Z = uneven(z0, z1, n * 2, q)
    f = [L * (0.35 + 0.95 * q.random() ** 1.6 if i % 2 else q.uniform(0.02, 0.35)) for i in range(len(Z))]
    b = [v * q.uniform(0.4, 0.8) for v in f]
    F = [(x + sg * v, y1, z) for v, z in zip(f, Z)]
    B = [(x + sg * v, y0, z) for v, z in zip(b, Z)]
    with g._auto():
        for i in range(len(Z) - 1):
            g.face([(x, y1, Z[i]), F[i], F[i + 1], (x, y1, Z[i + 1])], "under_mahogany", grain=(1, 0, 0), out=(0, 1, 0), wear=[0, 1.0, 1.0, 0])
            g.face([(x, y0, Z[i]), B[i], B[i + 1], (x, y0, Z[i + 1])], "under_ply", out=(0, -1, 0))
            w = lambda p, k: u.wood("torn", abs(p[0] - x) + seed, 0.3 + (y1 - p[1]) + 0.4 * k)
            g.face([F[i], F[i + 1], B[i + 1], B[i]], "floor_wood", [w(F[i], i), w(F[i + 1], i + 1), w(B[i + 1], i + 1), w(B[i], i)], out=(sg, 0, 0), wear=[1.0, 1.0, 0.2, 0.2])
        for i, dz in ((0, -1), (len(Z) - 1, 1)):
            g.face([(x, y0, Z[i]), (x, y1, Z[i]), F[i], B[i]], "under_mahogany", grain=(1, 0, 0), out=(0, 0, dz))


# ------------------------------------------------------------------------------------------------- the front

def relief(d):
    for (a, p), (b, q) in zip(PROF, PROF[1:]):
        if d <= b:
            return lerp(p, q, clamp((d - a) / (b - a)))
    return PROF[-1][1]


def panel(g, x0, x1, z0, z1, notch=None, step=6.6, seed=1):
    """Raised panel in its moulding, looks to +Y. notch: line of points from its lower edge and back to it, what is inside is gone."""
    dep = lambda x, z: relief(max(0.0, min(x - x0, x1 - x, z - z0, z1 - z)))
    lines = []
    for d, _ in PROF[1:]:
        r = kit.dens([(x0 + d, z0 + d), (x1 - d, z0 + d), (x1 - d, z1 - d), (x0 + d, z1 - d)], step)
        lines.append(r + [r[0]])
    D = PROF[-1][0]
    for (x, z), (i, j) in (((x0, z0), (1, 1)), ((x1, z0), (-1, 1)), ((x1, z1), (-1, -1)), ((x0, z1), (1, -1))):
        lines.append([(x, z)] + [(x + i * d, z + j * d) for d, _ in PROF[1:]])
    out = [(x0, z0)] + (notch or []) + [(x1, z0), (x1, z1), (x0, z1)]
    P, T = kit.triangulate(kit.dens(out, step), (), step, seed=seed, lines=lines)
    with g._auto():
        for t in T:
            q = [(P[i][0], dep(*P[i]), P[i][1]) for i in t]
            g.face(q, "under_mahogany", grain=(0, 0, 1), out=(0, 1, 0), wear=0.0)
    if notch:
        c = ((notch[0][0] + notch[-1][0]) / 2, z0)
        run = 0.0
        with g._auto():
            for a, b in zip(notch, notch[1:]):
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                A, B = (a[0], dep(*a), a[1]), (b[0], dep(*b), b[1])
                C, E = (b[0], -FT, b[1] - 0.25), (a[0], -FT, a[1] - 0.25)
                w = [u.wood("torn", p[2], 0.2 + abs(p[1]) + 0.3 * (run % 3)) for p in (A, B, C, E)]
                g.face([A, B, C, E], "floor_wood", w, out=(c[0] - (a[0] + b[0]) / 2, 0.2, c[1] - (a[1] + b[1]) / 2), wear=[1.0, 1.0, 0.2, 0.2])
                run += L


def front(s):
    g, M = s.v, "under_mahogany"
    x0, x1 = HOLE[0] - 0.5, HOLE[1] + 0.5
    notch = jag(x0, x1, PZ[0], 21.6, 4)
    for i, (a, b) in enumerate(PANELS):
        panel(g, a, b, *PZ, notch=notch if i == 0 else None, seed=i)
    H = PZ[1] - PZ[0]
    for x, w in [(x, 5.4) for x in STILES] + [(-62.0, 4.0), (62.0, 4.0)]:
        g.box(w, FT, H, (x, -FT / 2, PZ[0] + H / 2), M, c=0.16, step=7.4, grain=(0, 0, 1), faces="xXYzZ")
    k = 0.6
    for a, b, on in ((-HX, x0 - k, "xYzZ"), (x1 + k, HX, "XYzZ")):
        g.box(b - a, FT, 6.0, ((a + b) / 2, -FT / 2, 10.0), M, c=0.16, step=7.0, grain=(1, 0, 0), faces=on)
    stub(g, x0 - k - 0.16, 1, KICK + 0.05, 12.95, -FT + 0.02, -0.02, 3)
    stub(g, x1 + k + 0.16, -1, KICK + 0.05, 12.95, -FT + 0.02, -0.02, 8)
    g.box(2 * HX, FT, 7.0, (0, -FT / 2, 60.5), M, c=0.16, step=8.0, grain=(1, 0, 0), faces="xXYz")
    g.box(2 * HX + 1.0, 1.7, 1.5, (0, 0.25, 63.25), M, c=0.35, step=16.0, grain=(1, 0, 0), faces="xXYz")
    # its back, bare
    whole = lambda n: [(-62.3, KICK)] + [(n[0][0], KICK)] + n + [(n[-1][0], KICK)] + [(62.3, KICK), (62.3, TOP0), (-62.3, TOP0)]
    a51.wallface(g, whole([(x, z - 0.25) for x, z in notch]), [], lambda x, z: (x, -FT, z), "under_ply", step=8.0, out=(0, -1, 0), dirt=0.8)
    q = kit.random.Random(12)                                       # what sticks out of the hole
    for i, (a, b) in enumerate(zip(notch, notch[1:])):
        if i % 2 and i not in (1,):
            p = Vector(((a[0] + b[0]) / 2, -1.0, (a[1] + b[1]) / 2))
            c = Vector(((x0 + x1) / 2 - p.x, 0, 12.0 - p.z)).normalized()
            splinter(g, p, c * 0.5 + Vector((0, q.uniform(0.5, 1.3), -0.5)), q.uniform(0.35, 0.8), q.uniform(1.0, 2.3), i)
    simple = [(-HX, KICK), (x0, KICK), (x0, 19.2), (x1, 19.2), (x1, KICK), (HX, KICK), (HX, TOP0), (-HX, TOP0)]
    wallbody(s.c, simple, -FT, 0.0)
    # the sides
    for sg in (-1, 1):
        with g.facing((sg * HX, 0, 0), (sg, 0)):
            f = sg                                                  # local x runs along +Y or against it
            y = lambda v: (v * -1 if f > 0 else v)
            q0, q1 = sorted((y(-4.4), y(-29.6)))
            panel(g, q0, q1, *PZ, seed=9 + sg)
            for a, b in ((-4.4, 0.0), (BACK, -29.6)):
                m = (y(a) + y(b)) / 2
                g.box(abs(b - a), 1.8, H, (m, -0.9, PZ[0] + H / 2), M, c=0.16, step=7.4, grain=(0, 0, 1), faces="xXYzZ")
            g.box(-BACK, 1.8, 6.0, (y(BACK / 2), -0.9, 10.0), M, c=0.16, step=7.0, grain=(1, 0, 0), faces="xXYzZ")
            g.box(-BACK, 1.8, 7.0, (y(BACK / 2), -0.9, 60.5), M, c=0.16, step=8.0, grain=(1, 0, 0), faces="xXYz")
            g.box(-BACK - REC, 1.2, KICK + 0.2, (y((BACK - REC) / 2), -1.2, KICK / 2), "floor_black", step=5.0, faces="xXY")
        for y_, za, zb in ((-REC - KT, -0.1, KICK + 0.1), (-FT, KICK + 0.1, TOP0)):
            g.face([(sg * 62.2, y_, za), (sg * 62.2, BACK, za), (sg * 62.2, BACK, zb), (sg * 62.2, y_, zb)], "under_ply", out=(-sg, 0, 0), dirt=0.8)
        g.box(2.0, 0.7, TOP0 - KICK + 0.1, (sg * 63.1, BACK + 0.2, (TOP0 + KICK) / 2), M, c=0.12, step=9.0, grain=(0, 0, 1), faces="xXyz")          # lipping towards Dale
        g.box(1.6, 0.7, KICK + 0.2, (sg * 62.9, BACK + 0.2, KICK / 2), "floor_black", faces="xXy")
        s.c.box(1.8, -BACK - REC, KICK + 0.1, (sg * 63.1, (BACK - REC) / 2, KICK / 2 - 0.05))
        s.c.box(1.8, -BACK - FT, TOP0 - KICK, (sg * 63.1, (BACK - FT) / 2, (TOP0 + KICK) / 2))
    # the top
    g.box(2 * HX + 4.0, 39.8, TOP1 - TOP0, (0, -15.9, (TOP0 + TOP1) / 2), M, c=0.7, step=11.0, grain=(1, 0, 0))
    g.box(2 * HX + 4.2, 0.14, 1.2, (0, 4.05, 65.6), "under_brass", faces="xXYzZ", step=22.0)
    s.c.box(2 * HX + 4.0, 39.8, TOP1 - TOP0, (0, -15.9, (TOP0 + TOP1) / 2))


def wallbody(c, loop, y0, y1):
    """Closed collision of an outline in the X-Z plane between y0 and y1."""
    P, T = kit.triangulate(kit.ccw(loop))
    loop = kit.ccw(loop)
    with c.part():
        for y, sg in ((y0, -1), (y1, 1)):
            for t in T:
                c.face([(P[i][0], y, P[i][1]) for i in t], out=(0, sg, 0))
        for (a, b), (d, e) in zip(loop, loop[1:] + loop[:1]):
            c.face([(a, y0, b), (d, y0, e), (d, y1, e), (a, y1, b)], out=(e - b, 0, a - d))


# ------------------------------------------------------------------------------------------------- the kick board

def gnawed(add, seed, bites=13, per=4):
    """The rat's door, from its left foot to its right one: bite beside bite."""
    c, w, h = MOUSE
    q = kit.random.Random(seed)
    size = [q.uniform(0.6, 1.25) for _ in range(bites)]
    T = [0.0]
    for v in size:
        T.append(T[-1] + v)
    out = []
    for i in range(bites):
        for k in range(per + (i == bites - 1)):
            f = k / per
            t = math.pi * (1 - (T[i] + size[i] * f) / T[-1])
            e = add * (0.72 + 0.28 * size[i]) + 0.34 * size[i] * math.sin(math.pi * f) ** 0.7
            x, z = math.cos(t), math.sin(t)
            out.append((c + math.copysign(abs(x) ** 0.86, x) * (w + e), z ** 0.80 * (h + e * 0.55) if z > 1e-6 else -0.15))
    return out


def kickboard(s):
    g, c = s.v, s.c
    y1, y0, zt = -REC, -REC - KT, KICK + 0.06
    fr, bk = gnawed(0.62, 5), gnawed(0.0, 5)
    P = lambda loop: [(-62.4, -0.15)] + loop + [(DOOR[0], -0.15), (DOOR[0], zt), (-62.4, zt)]
    a51.wallface(g, P(fr), [], lambda x, z: (x, y1, z), "floor_black", step=4.6, out=(0, 1, 0))
    a51.wallface(g, P(bk), [], lambda x, z: (x, y0, z), "under_ply", step=6.0, out=(0, -1, 0), dirt=0.7)
    run = 0.0
    with g._auto():
        for i in range(len(fr) - 1):
            a, b, d, e = fr[i], fr[i + 1], bk[i + 1], bk[i]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            uv = [u.wood("torn", run, 0.2), u.wood("torn", run + L, 0.2), u.wood("torn", run + L, 1.6), u.wood("torn", run, 1.6)]
            g.face([(a[0], y1, a[1]), (b[0], y1, b[1]), (d[0], y0, d[1]), (e[0], y0, e[1])], "floor_wood", uv, out=(MOUSE[0] - (a[0] + b[0]) / 2, 2.0, 1.0 - (a[1] + b[1]) / 2), wear=[1.0, 1.0, 0.3, 0.3], smooth=True)
            run += L
    g.box(62.4 - DOOR[1], KT, zt + 0.1, ((62.4 + DOOR[1]) / 2, y1 - KT / 2, zt / 2), "floor_black", step=4.6, faces="xyY", mats={"y": "under_ply"})
    g.face([(DOOR[0], y0, -0.1), (DOOR[0], y1, -0.1), (DOOR[0], y1, zt), (DOOR[0], y0, zt)], "floor_black", out=(1, 0, 0), wear=0.6)
    m, w, h = MOUSE
    arch = [(m + math.copysign(abs(math.cos(t)) ** 0.86, math.cos(t)) * (w + 0.12), max(-0.15, math.sin(t) ** 0.8 * (h + 0.05)) if math.sin(t) > 1e-6 else -0.15) for t in (math.pi * (1 - i / 9) for i in range(10))]
    wallbody(c, P(arch), y0, y1)
    c.box(62.4 - DOOR[1], KT, zt + 0.1, ((62.4 + DOOR[1]) / 2, y1 - KT / 2, zt / 2))
    q = kit.random.Random(21)                                       # chips in front of the hole
    for i in range(13):
        p = Vector((m + q.uniform(-7.5, 7.5), q.uniform(-4.0, 1.5), 0.05))
        a = q.uniform(0, math.pi)
        d = Vector((math.cos(a), math.sin(a), q.uniform(-0.05, 0.2))) * q.uniform(0.3, 0.75)
        u.timber(g, p - d, p + d + Vector((0, 0, 0.05)), q.uniform(0.22, 0.45), 0.10, band="torn", r=0.0, step=9.0)
    # the piece that came off hangs on by its last nails
    for v in (g, c):
        with v.at(DOOR[1] + 0.25, y1 + 0.02, 0.12, rz=-70.0):
            v.box(12.8, KT, 6.35, (-6.4, KT / 2, 3.175), "floor_black", c=0.06, step=4.4, mats={"Y": "floor_black", "y": "under_ply"})
    for z in (1.4, 5.6):
        g.rod((DOOR[1] + 0.9, y1 - 0.1, z), (DOOR[1] + 0.35, y1 + 1.3, z - 0.1), 0.09, 5, "floor_steel")
    for z in (1.3, 5.5):
        with g.at(DOOR[1] + 0.25, y1 + 0.02, 0.12, rz=-70.0):
            g.rod((-12.2, KT, z), (-12.3, -0.9, z + 0.12), 0.09, 5, "floor_steel")


# ------------------------------------------------------------------------------------------------- the foot rail

def rail(s):
    g, N = s.v, 12
    L = a51.dipped(rail_line())
    k = 1 / math.cos(math.pi / N)
    R, S, C = [], [], []
    for x, z, a, d in L:
        h = clamp((z + 0.12) / (2 * math.cos(a)), 0.09, RR)
        w = RR + (RR - h) * 0.62                                    # beaten flat where it comes down
        n = Vector((-math.sin(a), 0, math.cos(a)))
        c = Vector((x, RY, z)) - n * h
        R.append([c + Vector((0, 1, 0)) * w * math.sin(t) + n * h * k * math.cos(t) for t in (math.tau * (j + 0.5) / N for j in range(N))])
        S.append(d)
        C.append([Vector((x, RY, z)) + Vector((0, 1, 0)) * p * w + n * q * h for p, q in ((0.53, -0.02), (0.80, -0.38), (1.0, -1.0), (0.80, -1.62), (0.3, -1.98), (-0.3, -1.98), (-0.80, -1.62), (-1.0, -1.0), (-0.80, -0.38), (-0.53, -0.02))])
    B = [math.tau * RR * j / N for j in range(N + 1)]
    with g.part():
        for i in range(len(L) - 1):
            for j in range(N):
                m = (j + 1) % N
                mid = (R[i][0] + R[i][N // 2]) / 2
                g.face([R[i][j], R[i][m], R[i + 1][m], R[i + 1][j]], "under_brass", [(B[j], S[i]), (B[j + 1], S[i]), (B[j + 1], S[i + 1]), (B[j], S[i + 1])], out=(R[i][j] + R[i][m]) / 2 - mid, smooth=True)
        e, d = R[-1], Vector((math.cos(L[-1][2]), 0, math.sin(L[-1][2])))            # open end
        m = sum(e, Vector((0, 0, 0))) / N
        i_ = [m + (p - m) * 0.86 for p in e]
        o_ = [p - d * 3.4 for p in i_]
        for j in range(N):
            t = (j + 1) % N
            g.face([e[j], e[t], i_[t], i_[j]], "under_brass", out=d, wear=1.0)
            g.face([i_[j], i_[t], o_[t], o_[j]], "under_brass", out=m - (e[j] + e[t]) / 2, dirt=0.4, smooth=True)
        g.face(o_, "room_black", out=d)
    with s.c.part():
        n = len(C[0])
        for i in range(len(L) - 1):
            mid = sum(C[i], Vector((0, 0, 0))) / n
            for j in range(n):
                m = (j + 1) % n
                s.c.face([C[i][j], C[i][m], C[i + 1][m], C[i + 1][j]], out=(C[i][j] + C[i][m]) / 2 - mid, smooth=True)
        s.c.face(C[0], out=(-1, 0, 0))
        s.c.face(C[-1], out=(1, 0, 0))
    z = RT - RR
    for x in (-14.0, 9.0, 31.0, 50.0):                              # what holds it, from below, so that nothing is in the way on top
        g.cyl(1.7, 0.28, (x, 0.0, z), 12, "under_brass", c=0.1, axis=(0, 1, 0))
        for a in (90, 210, 330):
            u.screw(g, (x + 1.2 * math.cos(rad(a)), 0.28, z + 1.2 * math.sin(rad(a))), (0, 1, 0), 0.24)
        g.tube([(x, 0.2, z), (x, RY - RR - 0.05, z)], 0.55, 8, "under_brass")
        g.tube([(x, RY + (RR + 0.16) * math.cos(rad(a)), z + (RR + 0.16) * math.sin(rad(a))) for a in range(168, 373, 24)], 0.34, 6, "under_brass")
        s.c.box(1.0, RY - RR + 0.2, 1.0, (x, (RY - RR) / 2, z))


# ------------------------------------------------------------------------------------------------- Dale's side

def inside(s):
    g, c = s.v, s.c
    ym, W = (-FT + BACK) / 2, -BACK - FT
    # lowest shelf: boards from front to back, two of them came down
    edges = [(-62.2, HOLE[0] - 0.05), (HOLE[1] + 0.05, -32.0)] + [(a, b) for x0, x1, n in ((-32.0, 0.0, 4), (0.0, 32.0, 4), (32.0, 62.2, 4)) for a, b in zip(kit.linspace(x0, x1, n), kit.linspace(x0, x1, n)[1:])]
    for i, (a, b) in enumerate(edges):
        u.timber(g, ((a + b) / 2, BACK, BOT - BT / 2), ((a + b) / 2, -FT + 0.5, BOT - BT / 2), b - a - 0.09, BT, band="raw", bands={"t": "face"}, r=0.0, step=8.0, off=3.3 * i, ends=(True, False), dirt=0.95, end="raw")
    for a, b in ((-62.2, HOLE[0]), (HOLE[1], 62.2)):
        c.box(b - a, W, BT, ((a + b) / 2, ym, BOT - BT / 2))
    L = ramp_line()
    m = (HOLE[0] + HOLE[1]) / 2
    for i, (a, b) in enumerate(((HOLE[0], m - 0.05), (m + 0.05, HOLE[1]))):
        u.plank(s, L, a, b, BT - 0.1, band="face", low="raw", off=5.0 + 7 * i, seed=3 + i, col=False)
    D = a51.dipped(L)
    pt = lambda x, p, d=0.0: Vector((x, p[0] + math.sin(p[2]) * d, max(p[1] - math.cos(p[2]) * d, -0.35) if d else p[1]))
    a51.body(c, [[pt(x, p) for x in HOLE] for p in D], [[pt(x, p, BT - 0.1) for x in HOLE] for p in D])
    for x in STILES:                                                # legs at the back, walls between the bays
        u.timber(g, (x, BACK + 1.2, -0.1), (x, BACK + 1.2, TOP0), 2.4, 2.4, up=(0, -1, 0), band="side", r=0.25, kr=1, step=8.0, ends=(False, False))
        g.box(1.2, W - 2.4, TOP0 - BOT, (x, ym + 1.2, (TOP0 + BOT) / 2), "under_ply", step=9.0, faces="xX", dirt=0.85)
        c.box(2.4, 2.4, TOP0 + 0.1, (x, BACK + 1.2, TOP0 / 2 - 0.05))
        c.box(1.2, W - 2.4, TOP0 - BOT, (x, ym + 1.2, (TOP0 + BOT) / 2))
    bays = [(-62.2, -32.6), (-31.4, -0.6), (0.6, 31.4), (32.6, 62.2)]
    for i, z in enumerate((27.2, 45.7)):
        for j, (a, b) in enumerate(bays):
            u.timber(g, (a, ym + 0.5, z), (b, ym + 0.5, z), W - 1.0, 1.5, band="raw", bands={"t": "face", "l": "side", "r": "side"}, r=0.0, step=9.0, off=5.1 * i + 3 * j, ends=(False, False), dirt=0.9)
            c.box(b - a, W - 1.0, 1.5, ((a + b) / 2, ym + 0.5, z))
    goods(s)


def kits(g, x, y, z, first, n, show="long", seed=1, col=None):
    """Pile of model kits, their names towards Dale."""
    q = kit.random.Random(seed)
    W, D, H = (24.3, 16.0, 3.5) if show == "long" else (16.0, 24.3, 3.5)
    for i in range(n):
        e = KITS[(first + i * 5) % len(KITS)]
        fr, sd = (e["long"], e["short"]) if show == "long" else (e["short"], e["long"])
        with g.at(x + q.uniform(-0.5, 0.5), y + D / 2 + q.uniform(-0.4, 0.4), z + i * (H + 0.03), rz=180 + q.uniform(-2.5, 2.5)), g.part():
            a, b = W / 2, D / 2
            f = lambda p, t, out: g.face(p, "room_kits", [(t[0], t[1]), (t[2], t[1]), (t[2], t[3]), (t[0], t[3])], out=out, wear=0.25)
            f([(a, b, 0), (-a, b, 0), (-a, b, H), (a, b, H)], fr, (0, 1, 0))
            f([(a, -b, 0), (a, b, 0), (a, b, H), (a, -b, H)], sd, (1, 0, 0))
            f([(-a, b, 0), (-a, -b, 0), (-a, -b, H), (-a, b, H)], sd, (-1, 0, 0))
            g.face([(-a, -b, 0), (a, -b, 0), (a, b, 0), (-a, b, 0)], "floor_card", out=(0, 0, -1), dirt=0.6)
            f([(a, b, H), (-a, b, H), (-a, -b, H), (a, -b, H)] if show == "long" else [(-a, b, H), (-a, -b, H), (a, -b, H), (a, b, H)], e["lid"], (0, 0, 1))
    if col:
        col.box(W, D, n * H, (x, y + D / 2, z + n * H / 2))


def carton(g, x, y, z, w, d, h, rz=0.0, name=None, lw=0.0, col=None):
    """Open cardboard box, its writing towards Dale."""
    with g.at(x, y + d / 2, z, rz=rz):
        g.box(w, d, h, (0, 0, h / 2), "floor_card", step=6.0, faces="xXyY", wear=0.7)
        g.box(w - 0.5, d - 0.5, 0.1, (0, 0, h * 0.72), "floor_card", faces="Z", dirt=0.45)
        g.box(w - 0.5, d - 0.5, h * 0.3, (0, 0, h * 0.86), "floor_card", faces="", dirt=0.6)
        for sg in (-1, 1):                                          # inside of its walls, seen above what is in it
            g.face([(sg * (w / 2 - 0.25), -d / 2, h * 0.7), (sg * (w / 2 - 0.25), d / 2, h * 0.7), (sg * (w / 2 - 0.02), d / 2, h), (sg * (w / 2 - 0.02), -d / 2, h)], "floor_card", out=(-sg, 0, 0.1), dirt=0.7)
            g.face([(-w / 2, sg * (d / 2 - 0.25), h * 0.7), (w / 2, sg * (d / 2 - 0.25), h * 0.7), (w / 2, sg * (d / 2 - 0.02), h), (-w / 2, sg * (d / 2 - 0.02), h)], "floor_card", out=(0, -sg, 0.1), dirt=0.7)
        if name:                                                    # written on the sheet of paper that is glued to it
            _, _, k = a51.shape(name)
            with g.at(0, -d / 2, h * 0.5, ry=1.5):
                g.box(lw + 1.2, 0.06, lw / k + 1.2, (0, -0.02, 0), "room_paper", wear=0.6)
            u.label(g, name, lw, (0, -d / 2 - 0.05, h * 0.5), (0, -1, 0), roll=-1.5, lift=0.03)
    if col:
        col.box(w, d, h, (x, y + d / 2, z + h / 2))


def tin(g, x, y, z, r, h, mat, lid="floor_steel"):
    with g.at(x, y, z):
        g.lathe([(r, 0.0), (r, h * 0.84)], 14, mat, wear=0.2)
        g.lathe([(r * 1.04, h * 0.84), (r * 1.04, h * 0.97), (r * 0.96, h), (0.004, h)], 14, lid, wear=0.4)


def cell(g, p, d, spin=0.0, stand=False, col=None):
    """D cell: 3.9 long, 2.2 thick. p = middle, d = the way its + looks."""
    R, L = 1.1, 3.9
    if col:
        a = Vector(d).normalized() * (L / 2)
        col.tube([Vector(p) - a, Vector(p) + a], R, 8)
    sheet, (u0, v0, u1, v1), _ = a51.shape("cell")
    n = 14
    with g.at(m=u.on(p, d) @ kit.mat_rot(rz=spin)), g.part():
        at = lambda j, r, z: (r * math.cos(math.tau * j / n), r * math.sin(math.tau * j / n), z)
        for j in range(n):
            q = [(j / n, -L / 2 + 0.12), ((j + 1) / n, -L / 2 + 0.12), ((j + 1) / n, L / 2 - 0.12), (j / n, L / 2 - 0.12)]
            g.face([at(j, R, q[0][1]), at(j + 1, R, q[0][1]), at(j + 1, R, q[2][1]), at(j, R, q[2][1])], "sign_" + sheet, [(lerp(u0, u1, a), v0 if b < 0 else v1) for a, b in q], smooth=True)
        g.lathe([(R, L / 2 - 0.12), (R * 0.93, L / 2), (R * 0.42, L / 2 - 0.02), (R * 0.40, L / 2 + 0.13), (0.004, L / 2 + 0.15)], n, "floor_steel", wear=0.3)
        g.lathe([(0.004, -L / 2 - 0.02), (R * 0.70, -L / 2), (R * 0.93, -L / 2), (R, -L / 2 + 0.12)], n, "floor_steel", wear=0.3, dirt=0.7)


def goods(s):
    """What Dale keeps under the counter."""
    g, c = s.v, s.c
    y = BACK + 1.6
    carton(g, -17.5, y, BOT, 20.0, 15.0, 12.0, 2.0, "dead_ones", 15.0, col=c)
    cell(g, (-29.0, y + 3.0, BOT + 1.95), (0, 0, 1), 200.0)
    cell(g, (-29.1, y + 6.2, BOT + 1.95), (0, 0, 1), 60.0)
    cell(g, (-4.6, y + 3.4, BOT + 1.1), (1.0, 0.35, 0), 100.0)
    c.box(3.0, 6.0, 3.9, (-29.0, y + 4.6, BOT + 1.95))
    kits(g, 17.0, y, BOT, 0, 4, "long", 2, col=c)
    tin(g, 3.9, y + 3.6, BOT, 2.5, 8.6, "under_cream")
    kits(g, 41.5, y, BOT, 9, 3, "short", 5, col=c)
    kits(g, 41.0, y + 0.8, BOT + 10.7, 24, 1, "long", 8)
    tin(g, 56.8, y + 4.6, BOT, 3.6, 6.4, "floor_pan")
    tin(g, 56.6, y + 4.6, BOT + 6.4, 3.0, 5.0, "under_cream")
    c.box(8.0, 8.0, 6.0, (56.8, y + 4.6, BOT + 3.0))
    z = 27.95
    kits(g, -47.0, y + 1.0, z, 3, 3, "long", 11)
    kits(g, -16.0, y + 1.0, z, 12, 4, "long", 12)
    carton(g, 15.0, y + 1.0, z, 19.0, 14.0, 11.0, -3.0, "came_off", 14.0)
    with g.at(19.0, y + 6.5, z + 10.0, rx=24, ry=12):               # one of the things
        g.torus(3.0, 1.1, (0, 0, 0), 14, 7, "floor_black")
        g.cyl(2.2, 1.0, (0, 0, -0.5), 12, "floor_steel")
    kits(g, 48.0, y + 1.0, z, 17, 2, "long", 13)
    z = 46.45
    kits(g, -46.0, y + 1.0, z, 21, 2, "long", 14)
    kits(g, -20.0, y + 1.0, z, 26, 3, "short", 15)
    tin(g, -6.0, y + 5.0, z, 3.3, 7.0, "floor_pan")
    kits(g, 14.0, y + 1.0, z, 30, 3, "long", 16)
    carton(g, 47.0, y + 1.0, z, 22.0, 15.0, 9.0, 1.0)
    u.label(g, "smile", 6.6, (0.0, BACK, 17.5), (0, -1, 0), roll=88.0, lift=0.03)


def dark(s):
    """What rolled under it."""
    g, c = s.v, s.c
    a, b = Vector((17.0, -20.5, 1.9)), Vector((5.2, -18.2, 2.25))               # a torch that has been on since it fell
    d = (b - a).normalized()
    with g.at(m=u.on(a, d)):
        g.lathe([(0.004, -0.2), (1.35, -0.1), (1.45, 0.2), (1.45, 1.4), (1.25, 1.6), (1.25, 7.6), (1.35, 7.9), (1.95, 9.6), (2.2, 10.0), (2.2, 11.6)], 14, "floor_black", wear=0.3)
        g.lathe([(2.2, 11.6), (2.25, 11.75), (2.05, 11.95), (1.9, 11.7)], 14, "floor_steel", wear=0.6)
        g.lathe([(1.9, 11.7), (0.004, 11.55)], 14, "lamp_warm")
        for t in kit.linspace(2.4, 6.8, 5):
            g.torus(1.27, 0.09, (0, 0, t), 14, 4, "floor_black")
        g.box(0.8, 0.4, 1.7, (0, 1.35, 6.0), "paint_red", c=0.08)
    c.tube([a, a + d * 8.6], 1.35, 8)
    c.tube([a + d * 8.6, a + d * 11.8], 2.15, 8)
    s.lamp(b + Vector((-0.6, 0.1, 0.4)), (-1.0, 0.16, -0.06), "spot")
    for p, d, k in (((-25.6, -12.0, 1.1), (1, 0.5, 0), 10), ((-29.0, -15.8, 1.1), (0.2, 1, 0), 140), ((-22.4, -21.0, 1.1), (-0.8, 0.45, 0), 250), ((-34.8, -10.4, 1.95), (0, 0, 1), 0)):
        cell(g, p, d, k, col=c)
    for x, y, r, m, z in ((-26.6, -16.2, 3.6, "room_crust", 0.03), (-27.0, -15.6, 2.3, "room_glow_green", 0.06), (-22.0, -18.6, 1.5, "room_crust", 0.04)):
        q = kit.random.Random(int(r * 10))
        p = [(x + r * q.uniform(0.75, 1.15) * math.cos(t), y + r * q.uniform(0.75, 1.15) * math.sin(t) * 0.8, z) for t in (math.tau * i / 13 for i in range(13))]
        with g.part():
            for i in range(13):
                g.face([(x, y, z + 0.05), p[i], p[(i + 1) % 13]], m, out=(0, 0, 1), smooth=True)
    s.lamp((-26.8, -15.6, 2.6), None, "green")
    for x, y in ((-1.8, -9.5), (1.4, -12.2), (24.0, -7.4), (52.0, -13.0), (-19.4, -7.6), (58.6, -24.0)):         # small change
        g.cyl(0.83, 0.12, (x, y, 0.0), 12, "room_copper", c=0.03)
    a51.disc_lamp(g, (40.0, -15.0, KICK), (0, 0, -1), 1.15, "lamp_warm", "floor_steel", 12, 0.18)
    s.lamp((40.0, -15.0, 5.6), None, "warm")
    # a bulb over the ramp
    p = Vector((-47.2, -13.0, 21.0))
    u.bell_lamp(s, p, (0.05, 0.25, -1.0), 2.5, "warm", stem=(-47.4, -14.5, 26.45))


def BUILD(i):
    s = u.Thing(i, 73)
    front(s)
    kickboard(s)
    rail(s)
    inside(s)
    dark(s)
    g = s.v
    g.box(13.4, 0.22, 6.9, (-47.3, relief(9) + 0.11, 32.0), "under_cream", c=0.05)
    u.label(g, "no_kicking", 13.0, (-47.3, relief(9) + 0.22, 32.0), (0, 1, 0), roll=1.2)
    u.label(g, "staff_only", 10.6, (40.6, relief(9), 22.4), (0, 1, 0), roll=-2.0, lift=0.03)
    for x, z in ((35.7, 25.3), (45.6, 25.6)):
        u.label(g, "smile", 2.6, (x, relief(9), z), (0, 1, 0), roll=40.0 if x > 40 else -40.0, lift=0.05, h=0.9)
    for x, r in ((-40.0, 7.0), (24.0, 9.0), (56.0, 8.0)):
        g.stain((x, 0.0, KICK + 1), (r, 1.5, 5.0), 0.35)
    ride_report()
    return s


def cars():
    L, R = ramp_line(), rail_line()
    z = lambda y: a51.height_at(L, y)
    on = lambda x: (x, RY, a51.height_at(R, x), -90.0, 0.0)
    return [(-46.5, -22.0, z(-22.0), 0, 14.5), (-48.8, 11.0, 10.4, 0, 9), (-9.4, -2.0, 0.0, 180), on(-2.0), (-35.0, RY, a51.height_at(R, -35.0), -90.0, 14), (39.0, 12.0, 0.0, 172)]


SHOTS = {"counter_kick": dict(shop=True, sun=(-28, 38), views=[(-16, 8, 100, (-8, 0, 15), 27), (190, 7, 84, (-22, -34, 15), 27)], cars=cars)}
