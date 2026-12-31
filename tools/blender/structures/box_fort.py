"""Fort Dale, made of boxes. On the left a long strip of cardboard leads over a shoe box and throws cars through the window of the keep, those
that are fast enough out at its back again. On the right one stays on the floor: through an open box, over the drawbridge, through the gate
and up into the third box, which stands on two dead batteries and throws as well."""
import math

import a51
import kit
import under as u
from counter_kick import cell, wallbody
from kit import Vector, clamp, lerp, rad

IDS = ["box_fort"]
T = 0.45                                            # corrugated board
XL, XR, WL, WR = -9.6, 10.0, 7.0, 7.2               # middle and half width of the two ways
KX, K0, K1, KH, KD = 19.5, 7.0, 29.0, 24.0, 2.6     # the keep: half its width, front, back, height, depth of what is cut out on top
A0, A1, TX0, TX1, TH = -27.0, -3.0, 2.2, 17.8, 8.6  # the open box: from, to, sides, height
SX0, S0, S1 = -18.4, -14.0, -3.0                    # the shoe box
UP = SH = 8.6                                       # as high as that one
GATE = [(3.0, 0.0), (2.95, 5.2), (4.1, 7.2), (6.4, 8.35), (10.0, 8.7), (13.7, 8.3), (15.9, 7.1), (17.05, 5.3), (17.0, 0.0)]
WINDOW = [(-17.4, 9.3), (-16.9, 8.8), (-2.4, 8.7), (-2.0, 9.2), (-2.1, 18.0), (-2.6, 18.5), (-16.8, 18.6), (-17.3, 18.1)]
HOLE = [(2.6, 0.0), (2.75, 11.8), (3.2, 12.3), (16.9, 12.2), (17.35, 11.7), (17.4, 0.0)]                 # for the third box
TILT, LC, CH, CW = 13.0, 22.0, 8.0, 6.7             # third box: slope, length, height inside, half its width
CARD, EDGE = "floor_card", "floor_bits"


# ------------------------------------------------------------------------------------------------- the ways

def upper():
    a = rad(18.0)
    z = UP + T
    mid = (z - 61.0 * (1 - math.cos(a))) / math.sin(a)
    L = a51.curve([("a", 14.0, 18.0), ("l", mid), ("a", 47.0, -18.0), ("l", 3.5), ("a", 26.0, 15.0), ("l", 2.6)], deg=3.3, step=3.4)
    U = 61.0 * math.sin(a) + mid * math.cos(a) + 12.5
    return a51.dipped([(p[0] - U, *p[1:]) for p in L])


def lower():
    """Cardboard lies all the way, 0.3 high, then the third box."""
    out, s = [], 0.0
    for i in range(7):
        t = i / 6
        out.append((-35.0 + 8.0 * t, -0.06 + 0.36 * t * t * (3 - 2 * t), math.atan(0.36 * 6 * t * (1 - t) / 8.0), 8.0 * t))
    for y in (-22.0, -17.0, -12.0, -7.0, -3.0, 2.0, 7.0, 11.5):
        out.append((y, 0.3, 0.0, y + 35.0))
    L = a51.curve([("a", 16.0, TILT), ("l", LC + 3.0)], deg=3.3, step=3.7, u=16.0, z=0.3)
    return out + [(p[0], p[1], p[2], p[3] + 51.0) for p in L]


U, L = upper(), lower()
FOOT = 16.0 + 16.0 * math.sin(rad(TILT)), 0.3 + 16.0 * (1 - math.cos(rad(TILT)))         # where the third box begins


def pt(x, p, d=0.0):
    """Point of a way, d metres below its surface."""
    return Vector((x, p[0] + math.sin(p[2]) * d, max(p[1] - math.cos(p[2]) * d, -0.35) if d else p[1]))


def ride_report():
    for name, line, wall in (("upper", U, (K0, K1)), ("third box", L, ())):
        y0, z0, a = line[-1][:3]
        for v in (15, 20, 26, 32, 55):
            vz, vy = v * math.sin(a), v * math.cos(a)
            t = (vz + math.sqrt(vz * vz + 44 * z0)) / 22
            at = ["%.1f high at y %.0f" % (z0 + vz * q - 11 * q * q, w) for w in wall for q in [(w - y0) / vy]]
            print("RIDE %s: lip y %.1f z %.1f; %d m/s %s, lands at y %.0f" % (name, y0, z0, v, ", ".join(at), y0 + vy * t))


# ------------------------------------------------------------------------------------------------- cardboard

def flute(along, up, wave=True):
    """Place on the strip with the cut edge of corrugated board: across the waves one sees them, along them only lines."""
    return (along if wave else 0.11 + along * 0.004) / 6.4, 1.0 - lerp(70.5, 9.5, up) / 2048.0


def snip(pts, seed, amp=0.10, step=2.7, keep=()):
    """An edge cut with scissors by hand; the points in keep stay."""
    q = kit.random.Random(seed)
    P = kit.dens(pts, step)
    fix = {(round(a, 3), round(b, 3)) for a, b in keep}
    return [p if (round(p[0], 3), round(p[1], 3)) in fix else (p[0] + q.uniform(-amp, amp), p[1] + q.uniform(-amp, amp)) for p in P]


def panel(g, outline, holes, at, nor, t=T, step=5.2, fold=None, bulge=0.0, seed=1, inner=True, dirt=(1.0, 0.85), mat=CARD):
    """Piece of board: at(a, b, d) = place d metres behind its front, nor = the way the front looks, fold(a, b): there it goes on round the
    corner and has no cut edge ("card": one sees that it does). Gives back front and back as functions, for stick()."""
    x0, x1 = min(p[0] for p in outline), max(p[0] for p in outline)
    y0, y1 = min(p[1] for p in outline), max(p[1] for p in outline)
    q = kit.random.Random(seed)
    o1, o2, f1, f2 = q.uniform(0, 12), q.uniform(0, 12), q.uniform(0, 6), q.uniform(0, 6)

    def b(a, c):
        s, r = clamp((a - x0) / (x1 - x0)), clamp((c - y0) / (y1 - y0))
        return bulge * math.sin(math.pi * s) * math.sin(math.pi * r) * (1 + 0.25 * math.sin(a / 2 + f1) + 0.2 * math.sin(c / 2.2 + f2))
    front, back = (lambda a, c: at(a, c, -b(a, c))), (lambda a, c: at(a, c, t - b(a, c)))
    uv = lambda a, c: (a + o1, c + o2)
    nor = Vector(nor)
    a51.wallface(g, outline, holes, front, mat, step=step, out=nor, uv=uv, smooth=True, dirt=dirt[0])
    if inner:
        a51.wallface(g, outline, holes, back, CARD, step=step, out=-nor, uv=uv, smooth=True, dirt=dirt[1])
    with g.part():
        for k, loop in enumerate([outline] + list(holes)):
            P, run = kit.dens(kit.ccw(loop), step), 0.0
            for p, r in zip(P, P[1:] + P[:1]):
                d = (r[0] - p[0], r[1] - p[1])
                m = ((p[0] + r[0]) / 2, (p[1] + r[1]) / 2)
                ln = math.hypot(*d)
                f = fold(*m) if k == 0 and fold else False
                if f != True:
                    w = abs(d[0]) > abs(d[1])
                    sg = 0.1 if k == 0 else -0.1
                    o = Vector(at(m[0] + d[1] / ln * sg, m[1] - d[0] / ln * sg, t / 2)) - Vector(at(*m, t / 2))
                    tex = [(run, 0), (run + ln, 0), (run + ln, T), (run, T)] if f else [flute(run, 1, w), flute(run + ln, 1, w), flute(run + ln, 0, w), flute(run, 0, w)]
                    g.face([front(*p), front(*r), back(*r), back(*p)], CARD if f else EDGE, tex, out=o, wear=0.4)
                run += ln
    return front, back


def stick(g, side, nor, name, w, a, c, roll=0.0, lift=0.08):
    """Picture on a panel, follows its bulges."""
    nor = Vector(nor)
    sheet, (u0, v0, u1, v1), k = a51.shape(name)
    h = w / k
    up = Vector(side(a, c + 1.0)) - Vector(side(a, c - 1.0))
    sg = 1 if (Vector(side(a + 1.0, c)) - Vector(side(a - 1.0, c))).dot(up.cross(nor)) > 0 else -1
    si, co = math.sin(rad(roll)), math.cos(rad(roll))
    P = lambda u_, v_: Vector(side(a + sg * (u_ * co - v_ * si), c + u_ * si + v_ * co)) + nor * lift
    m, n = max(1, round(w / 2.8)), max(1, round(h / 2.8))
    with g.part():
        for i in range(m):
            for j in range(n):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                g.face([P((x / m - 0.5) * w, (y / n - 0.5) * h) for x, y in q], "sign_" + sheet, [(lerp(u0, u1, x / m), lerp(v0, v1, y / n)) for x, y in q], out=nor)


def felt(c, side, nor, A, C, t=0.6):
    """What cars feel of a panel, with its bulges."""
    P = [[Vector(side(a, b)) for b in C] for a in A]
    a51.body(c, P, [[p - Vector(nor) * t for p in r] for r in P])


def flap(s, of, hinge, along, away, nor, w, length, trim=0.5, curl=0.0, seed=1, solid=True):
    """Flap of a box: of = the way the outer side of its wall looks, hinge = one end of the fold, along = the way the fold runs, away = the way
    the flap stands off, nor = the way its outer side looks."""
    hinge, along, away, nor = Vector(hinge), Vector(along).normalized(), Vector(away).normalized(), Vector(nor).normalized()
    at = lambda a, c, d: hinge + along * a + away * c - nor * (d + curl * (c / length) ** 2)
    out = [(0, 0), (w, 0), (w - trim, length * 0.96), (w - trim - 0.5, length), (trim + 0.4, length), (trim, length * 0.97)]
    out = [(a, 0.0 if c < 0.2 else c) for a, c in snip(out, seed, 0.06, 3.4, keep=[(0, 0), (w, 0)])]
    sides = panel(s.v, out, [], at, nor, step=3.6, fold=lambda a, c: c < 0.12, bulge=0.10, seed=seed)
    k = Vector(of).normalized() * -T                                # the crease, from inside
    a, b, c, d = hinge + k, hinge + along * w + k, at(w, 0, T), at(0, 0, T)
    s.v.face([a, b, c, d], CARD, [(0, 0), (w, 0), (w, 0.6), (0, 0.6)], out=-nor - Vector(of), dirt=0.7)
    s.v.face([hinge, a, d], CARD, out=-along, dirt=0.8)
    s.v.face([hinge + along * w, b, c], CARD, out=along, dirt=0.8)
    if solid:
        felt(s.c, lambda a, c: at(a, c, 0.0), nor, (trim * 0.6, w - trim * 0.6), (0.0, length * 0.55, length) if curl else (0.0, length), T)
    return sides


def board(g, line, x0, x1, t=T, off=0.0, ends=(False, True), sides=(True, True), dirt=1.0, low=True):
    """Strip of board that is driven on."""
    xs = kit.linspace(x0, x1, max(2, round((x1 - x0) / 4.7)) + 1)
    P, Q = [[pt(x, p) for x in xs] for p in line], [[pt(x, p, t) for x in xs] for p in line]
    n = len(xs)
    with g.part():
        for i in range(len(line) - 1):
            for j in range(n - 1):
                c = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                tex = [(xs[b] + off, line[a][3] + off) for a, b in c]
                g.face([P[a][b] for a, b in c], CARD, tex, out=(0, 0, 1), smooth=True, dirt=dirt, wear=0.0)
                if low and P[i + 1][0].z > 0.5:
                    g.face([Q[a][b] for a, b in c], CARD, tex, out=(0, 0, -1), smooth=True, dirt=dirt * 0.85)
            for j, sx, on in ((0, -1, sides[0]), (n - 1, 1, sides[1])):
                if on:
                    f = [P[i][j], P[i + 1][j], Q[i + 1][j], Q[i][j]]
                    a, b = line[i][3], line[i + 1][3]
                    g.face(f, EDGE, [flute(a, 1, False), flute(b, 1, False), flute(b, 0, False), flute(a, 0, False)], out=(sx, 0, 0), wear=0.5, smooth=True)
        for i, sg, on in ((0, -1, ends[0]), (len(line) - 1, 1, ends[1])):
            if on:
                for j in range(n - 1):
                    g.face([P[i][j], P[i][j + 1], Q[i][j + 1], Q[i][j]], EDGE, [flute(xs[j], 1), flute(xs[j + 1], 1), flute(xs[j + 1], 0), flute(xs[j], 0)], out=(0, sg, 0), wear=0.7)
    return a51.Skin(P, flip=True)


def part(line, a, b):
    """The points of a way between two distances, with new ones at both ends."""
    def at(d):
        for p, q in zip(line, line[1:]):
            if q[3] >= d - 1e-6:
                t = clamp((d - p[3]) / (q[3] - p[3]))
                return tuple(lerp(p[k], q[k], t) for k in range(3)) + (d,)
        return line[-1]
    return [at(a)] + [p for p in line if a + 0.05 < p[3] < b - 0.05] + [at(b)]


def tape_over(g, sk, line, d0, d1, lift=0.03):
    """Parcel tape across a way."""
    row = lambda q: next(i + (q - a[3]) / (b[3] - a[3]) for i, (a, b) in enumerate(zip(line, line[1:])) if b[3] >= q)
    sk.patch(g, "room_tape", row(d0), row(d1), 0, sk.n - 1, lift, wear=0.2)


# ------------------------------------------------------------------------------------------------- left: over the shoe box

def shoebox(s):
    g, c = s.v, s.c
    for a, b, fr, nor, at in ((SX0, TX0, lambda x, z, d: Vector((x, S0 + d, z)), (0, -1, 0), -10.2), (SX0, TX0, lambda x, z, d: Vector((x, S1 - d, z)), (0, 1, 0), 0), (S0, S1, lambda y, z, d: Vector((SX0 + d, y, z)), (-1, 0, 0), -8.6)):
        side, _ = panel(g, [(a, 0), (b, 0), (b, SH - 0.6), (a, SH - 0.6)], [], fr, nor, fold=lambda *_: True, bulge=0.12, inner=False, seed=int(a + 40))
        if at:
            stick(g, side, nor, "slippers", 7.8, at, 3.4, roll=1.0 if at < -9 else -1.0)
    M, e, r = "room_green", 0.5, 1.75
    x0, x1, y0, y1 = SX0 - e, TX0, S0 - e, S1 + e
    P = lambda a, b: kit.linspace(a, b, 5)
    with g.part():
        for (ax, ay), (bx, by), o in (((x0, y0), (x1, y0), (0, -1, 0)), ((x1, y1), (x0, y1), (0, 1, 0)), ((x0, y1), (x0, y0), (-1, 0, 0))):
            X, Y = P(ax, bx), P(ay, by)
            for i in range(4):
                a, b = (X[i], Y[i]), (X[i + 1], Y[i + 1])
                g.face([(*a, SH - r), (*b, SH - r), (*b, SH - 0.12), (*a, SH - 0.12)], M, out=o, wear=0.2)
                k = Vector(o) * -0.12
                g.face([(*a, SH - 0.12), (*b, SH - 0.12), (b[0] + k.x, b[1] + k.y, SH), (a[0] + k.x, a[1] + k.y, SH)], M, out=(o[0], o[1], 1), wear=1.0)
                k = Vector(o) * -e
                g.face([(*a, SH - r), (*b, SH - r), (b[0] + k.x, b[1] + k.y, SH - r), (a[0] + k.x, a[1] + k.y, SH - r)], M, out=(0, 0, -1), dirt=0.4)
        g.region([(x0 + 0.12, y0 + 0.12), (x1, y0 + 0.12), (x1, y1 - 0.12), (x0 + 0.12, y1 - 0.12)], mat=M, z=SH, step=5.0)
    c.box(x1 - x0, y1 - y0, SH, ((x0 + x1) / 2, (y0 + y1) / 2, SH / 2 - 0.03))
    with g.at(0, 0, SH + 0.235):
        u.pencil(g, (-7.0, -4.35, 0), (-18.9, -4.05, 0), mat="paint_yellow")


def way_up(s):
    g, c = s.v, s.c
    x0, x1 = XL - WL, XL + WL
    joints = (0.0, 17.4, 35.4, U[-1][3])                            # three pieces taped together
    for i, (a, b) in enumerate(zip(joints, joints[1:])):
        P = part(U, a, b)
        sk = board(g, P, x0 + (0.12 if i == 1 else 0.0), x1 - (0.10 if i == 2 else 0.0), off=7.3 * i, ends=(False, i == 2))
        if i:
            tape_over(g, sk, P, a, a + 1.6)
        if i < 2:
            tape_over(g, sk, P, b - 1.6, b)
        if i == 0:
            sk.mark(g, "arrows", *[next(k + (d - p[3]) / (q[3] - p[3]) for k, (p, q) in enumerate(zip(P, P[1:])) if q[3] >= d) for d in (7.2, 12.2)], 0.86, 2.14, up="+i", lift=0.03)
    a51.body(c, [[pt(x, p) for x in (x0, x1)] for p in U], [[pt(x, p, 0.6) for x in (x0, x1)] for p in U])
    y = next(p[0] + (6.4 + 0.47 - p[1]) / (q[1] - p[1]) * (q[0] - p[0]) for p, q in zip(U, U[1:]) if q[1] >= 6.87) + 1.55
    for x in (-13.4, -5.6):                                         # two cardboard rolls hold it up
        roll(g, (x, y, 0.0), (0, 0, 1), 6.4)
        c.cyl(1.45, 6.4, (x, y, 0.0), 8)


def roll(g, p, d, h, r=1.45):
    """What is left when the paper has gone."""
    with g.at(m=u.on(p, d)):
        g.lathe([(r, 0.0), (r, h * 0.5), (r, h)], 14, CARD)
        g.lathe([(r, h), (r - 0.13, h)], 14, CARD, wear=1.0)
        g.lathe([(r - 0.13, h), (r - 0.13, 0.0)], 14, CARD, dirt=0.6)
        g.lathe([(r - 0.13, 0.0), (r, 0.0)], 14, CARD, wear=1.0)


# ------------------------------------------------------------------------------------------------- right: the open box

def tunnel(s):
    g, c = s.v, s.c
    ym = (A0 + A1) / 2
    panel(g, [(A0, 0), (A1, 0), (A1, TH), (A0, TH)], [], lambda y, z, d: Vector((TX0 + d, y, z)), (-1, 0, 0), fold=lambda y, z: z > TH - 0.1 or z < 0.1 or y < A0 + 0.1, bulge=0.22, seed=2)
    side, _ = panel(g, [(A0, 0), (A1, 0), (A1, TH), (A0, TH)], [], lambda y, z, d: Vector((TX1 - d, y, z)), (1, 0, 0), fold=lambda y, z: z > TH - 0.1 or z < 0.1 or y < A0 + 0.1, bulge=0.18, seed=3)
    top, ceiling = panel(g, [(TX0, A0), (TX1, A0), (TX1, A1), (TX0, A1)], [], lambda x, y, d: Vector((x, y, TH - d)), (0, 0, 1), fold=lambda x, y: x < TX0 + 0.1 or x > TX1 - 0.1 or y < A0 + 0.1, bulge=-0.30, seed=4)
    for x, sg in ((TX0, 1), (TX1, -1)):
        c.box(0.8, A1 - A0, TH, (x + sg * 0.4, ym, TH / 2))
    felt(c, top, (0, 0, 1), kit.linspace(TX0, TX1, 6), kit.linspace(A0, A1, 7))
    si, co = lambda q: math.sin(rad(q)), lambda q: math.cos(rad(q))
    flap(s, (-1, 0, 0), (TX0, A0, 0.0), (0, 0, 1), (-si(26), -co(26), 0), (-co(26), si(26), 0), TH, 6.6, seed=5, curl=0.5)
    _, inside = flap(s, (1, 0, 0), (TX1, A0, 0.0), (0, 0, 1), (si(33), -co(33), 0), (co(33), si(33), 0), TH, 6.6, seed=6, curl=-0.4)
    stick(g, lambda a, b: inside(b, 6.6 - a), (-co(33), -si(33), 0), "password", 5.9, 3.4, 4.9, roll=2.0)
    flap(s, (0, 0, 1), (TX0, A0, TH), (1, 0, 0), (0, -co(9), -si(9)), (0, -si(9), co(9)), TX1 - TX0, 6.4, seed=7, curl=0.7)
    flap(s, (1, 0, 0), (TX1, A1, 0.0), (0, 0, 1), (si(18), co(18), 0), (co(18), -si(18), 0), TH, 5.0, seed=8, curl=0.3)
    stick(g, side, (1, 0, 0), "fragile", 11.5, -14.2, 4.4, roll=0.6)
    board(g, part(L, 0.0, 32.0), TX0 + T, TX1 - T, off=3.0, sides=(True, True), ends=(False, True), low=False)
    P = [[Vector((x, y, SH if x <= TX0 else top(x, y).z)) for x in (0.6, TX0, 2.9, 3.7)] for y in kit.linspace(S0 + 0.4, S1 - 0.3, 6)]
    a51.Skin(P, flip=True).patch(g, "room_tape", 0, 5, 0, 3, 0.04)      # it is tied to the shoe box
    a51.disc_lamp(g, ceiling(XR, -15.5) - Vector((0, 0, 0.05)), (0, 0, -1), 1.0, "lamp_warm", "under_cream", 12, 0.25)
    s.lamp((XR, -15.5, 6.6), None, "warm")


def way_through(s):
    """What cars feel of the lower way, all in one."""
    P, Q = [], []
    for p in L:
        k = kit.smooth(17.5, FOOT[0], p[0])                         # inside the third box it goes from wall to wall
        a, b, z = lerp(WR, CW - 0.4, k), lerp(WR + 1.0, CW - 0.35, k), lerp(0.36, 0.0, k)
        P.append([pt(XR + x, p, d) for x, d in ((-b, z), (-a, 0.0), (a, 0.0), (b, z))])
        Q.append([pt(XR + x, p, d) + Vector((0, 0, -0.5 if p[1] < 0.35 else 0.0)) for x, d in ((-b, z + 0.5), (-a, 0.55), (a, 0.55), (b, z + 0.5))])
    a51.body(s.c, P, Q)


# ------------------------------------------------------------------------------------------------- the keep

def crenels(a0, a1, n, w, q):
    """Its upper edge from a1 back to a0."""
    e = ((a1 - a0) - n * w) / (n - 1)
    out = []
    for i in reversed(range(n)):
        a = a0 + i * (w + e)
        j = lambda: q.uniform(-0.16, 0.16)
        out += [(a + w + (0 if i == n - 1 else j()), KH + (0 if i == n - 1 else j())), (a + (j() if i else 0), KH + (j() if i else 0))]
        if i:
            out += [(a + j(), KH - KD + j()), (a - e + j(), KH - KD + j())]
    return out


def slit(a, z, q):
    """A cross to shoot arrows through."""
    k = [(-0.55, -3.1), (0.55, -3.1), (0.55, 0.3), (1.9, 0.3), (1.9, 1.4), (0.55, 1.4), (0.55, 3.0), (-0.55, 3.0), (-0.55, 1.4), (-1.9, 1.4), (-1.9, 0.3), (-0.55, 0.3)]
    return [(a + x + q.uniform(-0.08, 0.08), z + y + q.uniform(-0.08, 0.08)) for x, y in k]


def keep(s):
    g, c = s.v, s.c
    q = kit.random.Random(31)
    fold = lambda a0, a1: (lambda a, z: a < a0 + 0.05 or a > a1 - 0.05 or z < 0.05)
    gate = snip(GATE, 5, 0.10, 3.0, keep=[GATE[0], GATE[-1]])
    front = [(-KX, 0.0)] + kit.dens(GATE, 3.0, closed=False) + [(KX, 0.0)] + crenels(-KX, KX, 7, 3.3, q)
    side, _ = panel(g, front, [snip(WINDOW, 3), slit(0.45, 13.2, q)], lambda x, z, d: Vector((x, K0 + d, z)), (0, -1, 0), fold=fold(-KX, KX), bulge=0.25, seed=11)
    stick(g, side, (0, -1, 0), "fort_dale", 15.2, 10.3, 17.3, roll=1.6)
    stick(g, side, (0, -1, 0), "no_bosses", 10.8, 10.8, 12.0, roll=-3.0)
    left = [(-17.4, 0.0), (-17.25, 17.9), (-16.7, 18.5), (-2.6, 18.6), (-2.1, 18.1), (-2.0, 0.0)]
    back = [(-KX, 0.0)] + kit.dens(left, 3.0, closed=False) + kit.dens(HOLE, 3.0, closed=False) + [(KX, 0.0)] + crenels(-KX, KX, 7, 3.3, q)
    side, _ = panel(g, back, [], lambda x, z, d: Vector((x, K1 - d, z)), (0, 1, 0), fold=fold(-KX, KX), bulge=0.25, seed=12)
    stick(g, side, (0, 1, 0), "fragile", 11.0, 9.6, 17.0, roll=181.0)
    for sg in (-1, 1):
        o = [(K0, 0.0), (K1, 0.0)] + crenels(K0, K1, 4, 3.3, q)
        panel(g, o, [slit(12.4, 13.0, q), slit(23.4, 13.4, q)], lambda y, z, d, sg=sg: Vector((sg * (KX - d), y, z)), (sg, 0, 0), fold=fold(K0, K1), bulge=0.3 if sg < 0 else 0.2, seed=13 + sg)
        c.box(0.8, K1 - K0, KH - 0.8, (sg * (KX - 0.4), (K0 + K1) / 2, KH / 2 - 0.4))
    H = KH - 0.8
    d = 0.8
    wallbody(c, [(-2.0, 0), (3.0, 0), (3.0, 5.2), (4.1, 7.2), (6.4, 8.35), (10, 8.7), (13.7, 8.3), (15.9, 7.1), (17.0, 5.3), (17, 0), (KX, 0), (KX, H), (-2.0, H)], K0, K0 + d)
    wallbody(c, [(-KX, 0), (-2.0, 0), (-2.0, 8.75), (-17.4, 8.75), (-17.4, 18.5), (-2.0, 18.5), (-2.0, H), (-KX, H)], K0, K0 + d)
    wallbody(c, [(-KX, 0), (-17.4, 0), (-17.3, 18.5), (-2.0, 18.5), (-2.0, H), (-KX, H)], K1 - d, K1)
    wallbody(c, [(-2.0, 0), (2.6, 0), (2.7, 12.2), (17.3, 12.2), (17.4, 0), (KX, 0), (KX, H), (-2.0, H)], K1 - d, K1)
    # the drawbridge: what was cut out of the gate
    flat = lambda x, w, d: Vector((x, K0 - w, 0.30 - d))
    panel(g, gate, [], flat, (0, 0, 1), fold=lambda x, w: w < 0.1, inner=False, seed=21, step=4.4)
    u.label(g, "drawbridge", 10.4, (XR, K0 - 4.2, 0.30), (0, 0, 1), up=(0, 1, 0), roll=-2.0, lift=0.03)
    for x, sg in ((4.2, -1), (15.9, 1)):
        a, b = Vector((x, K0 - 6.6, 0.30)), Vector((x + sg * 0.9, K0 - 0.02, 12.6))
        m = a.lerp(b, 0.5) + Vector((sg * 0.25, 0.3, -0.7))
        u.flex(g, [a, m, b], 0.10, "under_cord", 4, 4)
        g.ball(0.26, (a.x, a.y, 0.38), 6, 4, "under_cord")
        g.ball(0.26, (b.x, b.y - 0.1, b.z), 6, 4, "under_cord")
    board(g, part(L, 42.0, 52.0), XR - WR + 0.25, XR + WR - 0.4, off=5.0, ends=(False, True), low=False)
    q = kit.random.Random(3)                                         # the treasure: 4p, nearly 5
    for x, y, z, ax in ((0.6, 27.2, 0.0, 0), (0.75, 27.1, 0.15, 0), (0.55, 27.25, 0.30, 0), (0.62, 27.05, 0.45, 0), (-1.0, 26.3, 0.0, 0), (1.9, 25.7, 0.0, 0), (-0.9, 28.33, 0.86, 80)):
        with g.at(x, y, z, rx=-ax, rz=q.uniform(0, 40)):
            g.cyl(0.83, 0.14, (0, 0, -0.07 if ax else 0.0), 14, "under_brass", c=0.03)
    c.cyl(1.1, 0.6, (0.6, 27.15, 0.0), 8, r2=0.7)
    # two guns
    e = (2 * KX - 7 * 3.3) / 6
    for i in (0, 5):
        x = -KX + 3.3 + e / 2 + i * (3.3 + e)
        d = Vector((0.03 if i else -0.05, -1.0, -0.07)).normalized()
        roll(g, Vector((x, K0 + 3.0, KH - KD + 1.52)), d, 6.8, 1.24)
    # and a flag
    x, y = KX - T - 0.20, K0 + T + 0.20
    u.pencil(g, (x, y, 19.6), (x, y, 31.2), mat="plastic_red")
    for z in (20.7, 22.5):
        n = Vector((-1, 1, 0)).normalized()
        a51.strip(g, [(x - 1.7, y - 0.17, z), (x - 0.25, y - 0.10, z), (x - 0.18, y + 0.18, z), (x + 0.10, y + 0.25, z), (x + 0.17, y + 1.7, z)], [Vector((0, 1, 0)), (Vector((0, 1, 0)) + n).normalized(), n, (Vector((-1, 0, 0)) + n).normalized(), Vector((-1, 0, 0))], 1.1, "room_tape", lift=0.02)
    P = []
    for i in range(8):
        t = i / 7
        P.append([Vector((x + 0.1 - 7.4 * t, y - 0.2 + 0.55 * math.sin(4.6 * t + 0.4) * t ** 0.6, 30.0 - z * 4.3 * (1 - t) - 2.15 * t - 0.8 * t * t)) for z in (0.0, 0.5, 1.0)])
    for o in (-1, 1):
        with g.part():
            for i in range(7):
                for j in range(2):
                    f = [P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]]
                    a51.quad(g, [p + Vector((0, 0.02 * o, 0)) for p in f], "floor_cloth_red", [(p.x, p.z) for p in f], out=(0, o, 0), smooth=True)
    u.bell_lamp(s, (0.4, 25.6, 18.6), (-0.42, -0.62, -0.66), 1.9, "warm", stem=(0.4, K1 - T, 20.6))


# ------------------------------------------------------------------------------------------------- the third box

def third(s):
    g, c = s.v, s.c
    t = rad(TILT)
    D, N = Vector((0, math.cos(t), math.sin(t))), Vector((0, -math.sin(t), math.cos(t)))
    B = lambda x, a, h: Vector((XR + x, FOOT[0], FOOT[1])) + D * a + N * h
    for sg in (-1, 1):
        side, _ = panel(g, [(0, -T), (LC, -T), (LC, CH + T), (0, CH + T)], [], lambda a, h, d, sg=sg: B(sg * (CW - d), a, h), (sg, 0, 0), fold=lambda a, h: "card" if h < 0.1 - T else h > CH + T - 0.1 or a < 0.1 or a > LC - 0.1, bulge=0.22, seed=41 + sg)
        stick(g, side, (sg, 0, 0), *(("contents", 9.0, 15.4, 4.3, -1.0) if sg < 0 else ("arrows", 4.6, 14.4, 4.2, -89.0)))
        c.bar(B(sg * (CW - 0.3), 0, CH / 2), B(sg * (CW - 0.3), LC, CH / 2), 0.6, CH + 0.8, up=N)
        si, co = math.sin(rad(24)), math.cos(rad(24))
        flap(s, (sg, 0, 0), B(sg * CW, 0, -T), N, Vector((sg * si, 0, 0)) - D * co, Vector((sg * co, 0, 0)) + D * si, CH + 2 * T, 4.4, seed=44 + sg, curl=0.2)
        si, co = math.sin(rad(15)), math.cos(rad(15))
        flap(s, (sg, 0, 0), B(sg * CW, LC, -T), N, Vector((sg * si, 0, 0)) + D * co, Vector((sg * co, 0, 0)) - D * si, CH + 2 * T, 4.0, seed=47 + sg, curl=-0.3, solid=False)
    top, ceiling = panel(g, [(-CW, 0), (CW, 0), (CW, LC), (-CW, LC)], [], lambda x, a, d: B(x, a, CH + T - d), N, fold=lambda x, a: abs(x) > CW - 0.1 or a < 0.1 or a > LC - 0.1, bulge=-0.25, seed=43)
    felt(c, top, N, kit.linspace(-CW, CW, 5), kit.linspace(0, LC, 7))
    flap(s, N, B(-CW, 0, CH + T), (1, 0, 0), Vector((0, -0.55, 0.835)), Vector((0, -0.835, -0.55)) * -1, 2 * CW, 4.6, seed=50, curl=-0.5, solid=False)
    flap(s, N, B(-CW, LC, CH + T), (1, 0, 0), D * 0.90 + N * 0.44, N * 0.90 - D * 0.44, 2 * CW, 4.2, seed=51, curl=0.6, solid=False)
    a51.strip(g, [top(0, a) for a in kit.linspace(0.3, LC - 0.2, 9)], [N] * 9, 3.0, "room_tape", lift=0.08, sides=[(1, 0, 0)] * 9)
    P = part(L, 50.2, L[-1][3])
    P[0] = (P[0][0], P[0][1] + 0.05, P[0][2], P[0][3])
    board(g, P, XR - CW + T, XR + CW - T, off=9.0, ends=(True, True), sides=(True, True))
    y = FOOT[0] + 16.0
    z = FOOT[1] + 16.0 * math.tan(t) - T / math.cos(t)
    for x, k in ((-4.4, 30.0), (4.6, 160.0)):                       # what it stands on
        cell(g, (XR + x, y, 1.95), (0, 0, 1), k, col=c)
        with g.at(XR + x, y, (z + 4.05) / 2, rz=k):
            g.box(2.6, 2.6, z - 4.05 + 0.3, (0, 0, -0.1), CARD, c=0.03)
    a51.disc_lamp(g, ceiling(0, 11.0) - N * 0.05, -N, 0.9, "lamp_warm", "under_cream", 12, 0.25)
    s.lamp(B(0, 11.0, CH - 1.6), None, "warm")


# ------------------------------------------------------------------------------------------------- the moat

def moat(s):
    """A blue scarf. There are sharks in it."""
    g = s.v
    X = kit.linspace(-19.4, 19.0, 16)
    q = kit.random.Random(6)
    z = lambda x, k: 0.05 + 0.09 * (1 + math.sin(1.9 * x + 2.1 * k)) * (0.35 if k in (0, 3) else 1.0)
    Y = lambda x, k: lerp(-2.3 + 0.35 * math.sin(0.5 * x), 5.3 + 0.45 * math.sin(0.43 * x + 2), k / 3)
    with g.part():
        for a, b in zip(X, X[1:]):
            for k in range(3):
                f = [(a, k), (b, k), (b, k + 1), (a, k + 1)]
                a51.quad(g, [(x, Y(x, i), z(x, i)) for x, i in f], "floor_cloth_blue", [(Y(x, i), x) for x, i in f], out=(0, 0, 1), smooth=True)
    for x, sg in ((X[0], -1), (X[-1], 1)):                          # its fringe
        for k in range(9):
            y = lerp(Y(x, 0) + 0.2, Y(x, 3) - 0.2, k / 8)
            g.face([(x, y - 0.16, 0.08), (x, y + 0.16, 0.08), (x + sg * 1.1, y + q.uniform(-0.3, 0.3), 0.04)], "floor_cloth_blue", out=(0, 0, 1))
    fin = [(-1.05, 0.0), (1.05, 0.0), (1.28, 0.35), (0.62, 1.3), (0.42, 2.25), (-0.15, 1.75), (-0.62, 1.0)]
    for x, y, a, k in ((-15.6, 2.4, 12.0, 1.0), (-10.4, 0.6, -20.0, 0.85), (-5.2, 3.6, 25.0, 1.1)):
        with g.at(x, y, 0.05, rz=a, ry=q.uniform(-6, 6)), g.part():
            P = [(p[0] * k, p[1] * k) for p in fin]
            for sg in (-1, 1):
                g.face([(p[0], sg * 0.09, p[1]) for p in P], "room_paper", out=(0, sg, 0), dirt=0.8)
            for p, r in zip(P, P[1:] + P[:1]):
                g.face([(p[0], -0.09, p[1]), (r[0], -0.09, r[1]), (r[0], 0.09, r[1]), (p[0], 0.09, p[1])], "room_paper", out=(r[1] - p[1], 0, p[0] - r[0]), wear=0.6)
    with g.at(-18.6, 4.4, 0.0, rx=-6, ry=4):
        g.rod((0, 0, -0.1), (0, 0, 5.2), 0.09, 5, "room_pine")
        g.box(4.6, 0.10, 2.9, (0, -0.12, 3.7), "room_paper")
        u.label(g, "moat", 4.5, (0, -0.17, 3.7), (0, -1, 0), lift=0.02)


def BUILD(i):
    s = u.Thing(i, 76)
    shoebox(s)
    way_up(s)
    tunnel(s)
    way_through(s)
    keep(s)
    third(s)
    moat(s)
    ride_report()
    return s


def cars():
    z = lambda line, y: a51.height_at(line, y)
    return [(XL + 0.6, -34.0, z(U, -34.0), 0, 18.0), (XL - 1.0, 3.2, 11.4, 2, 8.0), (XR - 1.0, -31.5, z(L, -31.5), 0, 2.0), (XR + 1.5, 45.5, 7.1, 0, 10.0), (-26.0, -20.0, 0.0, -25.0)]


SHOTS = {"box_fort": dict(shop=True, sun=(-150, 42), views=[(196, 13, 92, (0, -8, 9), 30), (28, 12, 84, (0, 16, 9), 30)], cars=cars)}
