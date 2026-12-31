"""Radiator on the wall of the shop, with the two pipes that feed it. Side by side they make a gutter that carries a car from one end to the
other, both ways. Below the radiator the cove of the wall is a warm tunnel, behind it one can ride up the wall and come out on top.

The wall is y = 0, the room lies toward -Y. The game builds the wall itself: flat floor up to y -16, then a cove of radius 16."""
import math

import a51
import kit
import under as u
from counter_kick import cell
from kit import Vector, clamp, lerp, rad

IDS = ["radiator"]
N, PITCH = 24, 3.97
HX = N * PITCH / 2
D0, D1, Z0, Z1 = 4.0, 16.0, 9.0, 50.0       # distance from the wall, height
RP, RX = 1.3, 1.44                          # half a column: from front to back, along the wall
HUB = (10.0, 12.2, 46.8)                    # the tubes that join the sections: distance from the wall, heights
PR, DP = 1.35, 19.0                         # pipes: radius, distance of the gutter from the wall
LOW, ANG, HALF = 7.0, 17.0, 45.0            # gutter: height, slope of its ends, half its level length
DEEP = 0.39                                 # how far a car sits down between the pipes
SIDE = math.sqrt(PR ** 2 - (PR - DEEP) ** 2)
PAINT = "under_cream"
TIN = 14.0 * rad(ANG) + 0.01                # the tin over their lower ends covers that much of the slope


# ------------------------------------------------------------------------------------------------- the gutter

def line():
    """From the floor up to the middle of the radiator, seen from one end."""
    a = rad(ANG)
    mid = (LOW - (14.0 + 47.0) * (1 - math.cos(a))) / math.sin(a)
    return a51.dipped(a51.curve([("a", 14.0, ANG), ("l", mid), ("a", 47.0, -ANG), ("l", HALF)], deg=3.4, step=4.6))


H = line()
X0 = H[-1][0]                               # the floor ends that far from the middle


def few(L, every):
    """The level part needs fewer points."""
    flat = [i for i, p in enumerate(L) if p[2] < 1e-6 and p[1] > 1]
    return [p for i, p in enumerate(L) if i not in flat or (i - flat[0]) % every == 0 or i == flat[-1]]


def gap(d):
    """Pipes at the distance d from the lower end: how far from the middle the one at the wall and the other one are, how high their tops lie
    over what is driven on."""
    w = 1 - kit.smooth(4.0, 30.0, d)
    return 1.45 + 0.9 * w, 1.45 + 3.6 * w, lerp(-0.35, DEEP, kit.smooth(-0.5, 4.5, d))


def place(sg, p, across, up=0.0):
    """Point beside and over the gutter; sg = -1, 1: left or right half; across: plus = into the room."""
    return Vector((sg * (X0 - p[0] + math.sin(p[2]) * up), -DP - across, p[1] + math.cos(p[2]) * up))


def section(p, foot):
    """What cars feel at one place, from the floor at the wall side round to the other: (across, up). foot: 1 = tin that comes down to the floor."""
    a, b, d = gap(p[3])
    half = [(1.35, -1.25), (0.95, -0.39), (0.45, -0.077), (0.0, 0.0), (-0.45, -0.077), (-SIDE, -DEEP)]
    z = p[1] / math.cos(p[2])
    out = []
    for sg, g in ((-1, a), (1, b)):
        q = [(sg * (g + x), max(y + d, 0.0) if i > 2 else max(y + d, -z - 0.05)) for i, (x, y) in enumerate(half)]
        q[0] = (sg * (g + lerp(1.35, 2.5, foot)), lerp(q[0][1], -z - 0.06, foot))
        low = (sg * (g + lerp(0.9, 2.3, foot)), max(d - 2.5, -z - 0.4))
        out.append([low] + q)
    return out[0] + out[1][::-1]


def tinned(d):
    return 1 - kit.smooth(TIN, TIN + 2.4, d)


def cove(y):
    """Height of the floor at y: the game's cove in front of the wall."""
    return 16.0 - math.sqrt(256.0 - min(16.0, max(0.0, y + 16.0)) ** 2)


def gutter(s):
    c = s.c
    L = few(H, 99)
    S = [(-1, p) for p in L] + [(1, p) for p in reversed(L[:-1])]
    R = [[place(sg, p, *q) for q in section(p, tinned(p[3]))] for sg, p in S]
    n = len(R[0])
    for (sg, p), r in zip(S, R):
        if p[3] < 9:                                                # not to disappear in the cove
            for v in r:
                v.z = max(v.z, cove(v.y) - 0.06) if cove(v.y) > 0 else v.z
    with c.part():
        for a, b in zip(R, R[1:]):
            m = sum(a + b, Vector((0, 0, 0))) / (2 * n)
            for j in range(n):
                k = (j + 1) % n
                o = (a[j] + a[k]) / 2 - m
                a51.quad(c, [a[j], a[k], b[k], b[j]], "concrete", out=(0, 0, 1) if 0 < j < n - 1 and 2 < j < n - 4 else o)
        c.face(R[0], out=(-1, 0, 0))
        c.face(R[-1], out=(1, 0, 0))
    g = s.v
    L = few(H, 3)
    for k in (0, 1):
        def at(sg, p):
            q = gap(p[3])
            return place(sg, p, q[1] if k else -q[0], q[2] - PR)
        first = L[0]
        path = [at(-1, (first[0] - 3.0, first[1] - 0.5, first[2], 0.0))] + [at(-1, p) for p in L] + [at(1, p) for p in reversed(L[:-1])] + [at(1, (first[0] - 3.0, first[1] - 0.5, first[2], 0.0))]
        g.tube(path, PR, 12, PAINT, wear=0.0, caps=False)
        for x in (-26.0, 27.5) if k else (-27.0, 1.0, 26.0):        # sockets where two lengths are screwed together
            y, z = -DP - (1.45 if k else -1.45), LOW + DEEP - PR
            with g.at(m=u.on((x, y, z), (1, 0, 0))):
                g.lathe([(PR, -1.0), (PR + 0.17, -0.95), (PR + 0.17, 0.95), (PR, 1.0)], 12, PAINT, wear=0.7)


def tin(s, sg):
    """Sheet of tin over the lower end of the pipes, so that nobody trips."""
    g, M = s.v, "floor_steel"
    I = [p for p in H if p[3] < TIN]
    G = [[place(sg, p, x, y + 0.05) for x, y in section(p, 1.0)[1:-1]] for p in I]
    for r in G:
        r[0].z = r[-1].z = 0.03
    for v in G[0]:
        v.x += sg * 0.35
        v.z = 0.02
    for r in G:
        for v in r:
            v.z = max(v.z, cove(v.y) + 0.03)
    n = len(G[0])
    run = [0.0]
    for a, b in zip(G[2], G[2][1:]):
        run.append(run[-1] + (b - a).length)
    with g.part():
        for i in range(len(G) - 1):
            for j in range(n - 1):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                a51.quad(g, [G[x][y] for x, y in q], M, [(run[y], I[x][3]) for x, y in q], out=(0, 0, 1), smooth=True, wear=0.8 if i == 0 else 0.0)
        for j in range(n - 1):                                      # its upper edge stands off the pipes
            a, b = G[-1][j], G[-1][j + 1]
            dn = Vector((0, 0, -0.10))
            g.face([a, b, b + dn, a + dn], M, out=(-sg, 0, 0), wear=1.0)
        for a, b in ((G[-1][0], G[-1][1]), (G[-1][-1], G[-1][-2])):         # and one does not look under it
            g.face([a, b, Vector((b.x, b.y, 0.0))], M, out=(-sg, 0, 0), dirt=0.5)
    # between the pipes it goes on
    K = [p for p in H if TIN - 0.05 < p[3] < 27.0]
    A = [(-gap(p[3])[0] + SIDE + 0.02, gap(p[3])[1] - SIDE - 0.02) for p in K]
    P = [[place(sg, p, lerp(a, b, t), 0.015) for t in (0, 0.33, 0.67, 1)] for p, (a, b) in zip(K, A)]
    with g.part():
        for i in range(len(K) - 1):
            for j in range(3):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                a51.quad(g, [P[x][y] for x, y in q], M, [(lerp(*A[x], y / 3), K[x][3]) for x, y in q], out=(0, 0, 1), smooth=True)
            f = [P[i][0], P[i + 1][0], P[i + 1][3], P[i][3]]        # from below
            a51.quad(g, [p + Vector((0, 0, -0.06)) for p in f], M, [(A[x][y], K[x][3]) for x, y in ((i, 0), (i + 1, 0), (i + 1, 1), (i, 1))], out=(0, 0, -1), dirt=0.7)
        a, b = P[-1][0], P[-1][-1]
        g.face([a, b, b + Vector((0, 0, -0.3)), a + Vector((0, 0, -0.3))], M, out=(-sg, 0, 0), wear=1.0)
    # which way up
    sheet, (u0, v0, u1, v1), k = a51.shape("arrows")
    w, s0 = 3.1, 11.0
    h = w / k
    z = lambda d: next((lerp(p[0], q[0], t), lerp(p[1], q[1], t), lerp(p[2], q[2], t), d) for p, q in zip(H, H[1:]) if q[3] >= d for t in [(d - p[3]) / (q[3] - p[3])])
    c0 = 1.05
    cut = sorted({s0, s0 + h} | {p[3] for p in H if s0 < p[3] < s0 + h})
    x = lambda t: c0 + w * (t - 0.5)
    f = lambda t: t if sg < 0 else 1 - t                            # read from below, on both sides
    with g.part():
        for a, b in zip(cut, cut[1:]):
            q = [(0, a), (1, a), (1, b), (0, b)]
            g.face([place(sg, z(d), x(t), 0.05) for t, d in q], "sign_" + sheet, [(lerp(u0, u1, f(t)), lerp(v0, v1, (d - s0) / h)) for t, d in q], out=(0, 0, 1), smooth=True)
    for x_, y_ in ((-3.6, 0.6), (-1.2, 0.35), (1.4, 0.35), (4.0, 0.35), (6.6, 0.6)):
        q = place(sg, H[0], x_)
        u.screw(g, (q.x - sg * y_, q.y, cove(q.y) + 0.05), (0, 0, 1), 0.27, seg=6)


def stands(s):
    g, c = s.v, s.c
    z = LOW + DEEP - 2 * PR
    for x in (-40.0, -13.4, 40.0):
        g.cyl(2.0, 0.28, (x, -DP, 0.0), 11, "floor_steel", c=0.08)
        for a in (45, 135, 225, 315):
            u.screw(g, (x + 1.45 * math.cos(rad(a)), -DP + 1.45 * math.sin(rad(a)), 0.28), (0, 0, 1), 0.24, seg=6)
        g.rod((x, -DP, 0.2), (x, -DP, z - 0.2), 0.48, 8, "floor_steel", caps=False)
        g.box(1.1, 5.4, 0.5, (x, -DP, z - 0.33), "floor_steel", c=0.1)
        for sg in (-1, 1):
            g.tube([(x, -DP + sg * 1.45 + (PR + 0.13) * math.sin(rad(a)), z + PR - (PR + 0.13) * math.cos(rad(a))) for a in range(-80, 81, 40)], 0.24, 5, "floor_steel")
        c.box(1.2, 1.2, z + 0.1, (x, -DP, z / 2))
        c.box(1.1, 5.4, 0.5, (x, -DP, z - 0.33))
    x = 13.4                                                        # the fourth one: a dead battery and two beer mats' worth of card
    cell(g, (x, -DP + 0.2, 1.95), (0.02, 0.01, 1), 200.0, col=c)
    t = (z - 3.98) / 2
    for i, (r, k) in enumerate(((12.0, 3.4), (-25.0, 3.0))):
        with g.at(x, -DP + 0.2, 3.98 + t * (i + 0.5), rz=r):
            g.box(k, k, t - 0.02, (0, 0, 0), "floor_card", c=0.05)


# ------------------------------------------------------------------------------------------------- the radiator

def corners(r_top, r_low, k=0.0):
    """Outline of a section, k metres outside the middle line of its tube: (distance from the wall, height), counter-clockwise."""
    a0, a1, b0, b1 = D0 + RP, D1 - RP, Z0 + RP, Z1 - RP
    out = []
    for x, z, r, a, n in ((a1 - r_low, b0 + r_low, r_low, -90, 4), (a1 - r_top, b1 - r_top, r_top, 0, 4), (a0 + r_top, b1 - r_top, r_top, 90, 3), (a0 + r_low, b0 + r_low, r_low, 180, 3)):
        out += [(x + (r + k) * math.cos(rad(a + 90 * i / n)), z + (r + k) * math.sin(rad(a + 90 * i / n))) for i in range(n + 1)]
    return out


def iron(s):
    g, c = s.v, s.c
    O = corners(3.2, 2.8)
    d, z0, z1 = HUB
    for i in range(N):
        x = (i + 0.5) * PITCH - HX
        with g.part(uvrand=True):
            g.tube([(x, -a, b) for a, b in O], RP, 8, PAINT, closed=True, up=(1, 0, 0), squash=RX / RP, wear=0.0, uvrand=False)
            g.tube([(x, -d, z0), (x, -d, z1)], 1.2, 6, PAINT, caps=False, wear=0.0, uvrand=False)
    for z in (z0, z1):
        g.tube([(-HX - 0.35, -d, z), (HX + 0.35, -d, z)], 2.0, 10, PAINT, wear=0.8)
    Q = corners(3.2, 2.8, RP - 0.06)
    ends = [[Vector((sg * (HX - 0.02), -a, b)) for a, b in Q] for sg in (-1, 1)]
    with c.part():
        for j in range(len(Q)):
            k = (j + 1) % len(Q)
            m = Vector((0, -d, (Z0 + Z1) / 2))
            f = [ends[0][j], ends[0][k], ends[1][k], ends[1][j]]
            o = sum(f, Vector((0, 0, 0))) / 4 - m
            c.face(f, out=(0, o.y, o.z))
        c.face(ends[0], out=(-1, 0, 0))
        c.face(ends[1], out=(1, 0, 0))
    # what it hangs on
    for x in (-8 * PITCH, 8 * PITCH):
        for z, lo in ((z0 - 2.4, True), (z1 + 2.2, False)):
            g.box(0.75, d + 0.3, 0.9, (x, -(d + 0.3) / 2 + 0.2, z), "floor_steel")
            g.box(3.0, 0.45, 5.0, (x, -0.10, z - (1.0 if lo else -0.4)), "floor_steel")
            for q in (-1, 1):
                u.screw(g, (x, -0.33, z - (1.0 if lo else -0.4) + q * 1.8), (0, -1, 0), 0.34, seg=6)
            c.box(0.9, D0 + 0.6, 1.0, (x, -D0 / 2, z))


def taps(s):
    """Where the pipes go in: a valve with a wheel on the right, one without on the left."""
    g, c = s.v, s.c
    d, z0, _ = HUB
    for sg in (-1, 1):
        x = sg * (HX + 2.3)
        p = next(p for p in H if X0 - p[0] <= abs(x))
        zc = p[1] + DEEP - PR
        a = rad(90)
        bend = [(d + 2.2 - 2.2 * math.sin(a * i / 4), zc + 2.2 - 2.2 * math.cos(a * i / 4)) for i in range(5)]
        path = [(x, -DP + 1.45 + 0.6, zc)] + [(x, -q, z) for q, z in bend] + [(x, -d, z0 - 1.9)]
        g.tube(path, 0.78, 9, PAINT, caps=False, wear=0.0)
        c.tube(path, 0.78, 5)
        with g.at(m=u.on((x, -DP + 1.45 + PR - 0.35, zc), (0, 1, 0))):
            g.lathe([(1.12, -0.4), (1.12, 0.75), (0.80, 0.95)], 10, PAINT, wear=0.6)
        B = "under_brass"
        with g.at(x, -d, 0.0):
            g.lathe([(0.8, z0 - 2.35), (1.25, z0 - 2.3), (1.25, z0 - 1.3), (0.95, z0 - 1.2)], 6, B, smooth=False, wear=0.7)
            g.lathe([(0.95, z0 - 1.25), (1.32, z0 - 0.6), (1.38, z0 + 0.5), (1.05, z0 + 1.1), (1.05, z0 + 1.7), (0.62, z0 + 1.75), (0.62, z0 + 2.3)], 12, B)
            if sg > 0:                                              # wheel, black, with places for fingers
                m, w = 15, z0 + 2.2
                ring = lambda r, z, e: [Vector((r * (1 + e * math.cos(5 * math.tau * j / m)) * math.cos(math.tau * j / m), r * (1 + e * math.cos(5 * math.tau * j / m)) * math.sin(math.tau * j / m), z)) for j in range(m)]
                R = [ring(0.55, w + 0.3, 0.0), ring(1.2, w, 0.0), ring(2.0, w + 0.1, 0.05), ring(2.35, w + 0.5, 0.07), ring(2.35, w + 1.1, 0.07), ring(1.95, w + 1.5, 0.05), ring(0.9, w + 1.35, 0.0)]
                with g.part():
                    for a_, b_ in zip(R, R[1:]):
                        for j in range(m):
                            t = (j + 1) % m
                            f = [a_[j], a_[t], b_[t], b_[j]]
                            o = sum(f, Vector((0, 0, 0))) / 4 - Vector((0, 0, w + 0.7))
                            a51.quad(g, f, "floor_black", out=o, smooth=True, wear=0.2)
                    g.face(R[-1], "floor_black", out=(0, 0, 1))
                g.cyl(0.42, 0.3, (0, 0, w + 1.3), 8, B, c=0.05)
            else:
                g.lathe([(0.62, z0 + 2.2), (0.95, z0 + 2.3), (0.95, z0 + 3.2), (0.6, z0 + 3.6), (0.004, z0 + 3.65)], 10, B)
        with g.at(m=u.on((sg * (HX + 0.2), -d, z0), (sg, 0, 0))):
            g.lathe([(1.0, 0.0), (1.62, 0.02), (1.62, 0.85), (1.2, 0.95), (1.0, 1.8)], 8, B, wear=0.6)
        c.box(2.9, 2.9, 6.4, (sg * (HX + 1.6), -d, z0 + 0.6))
        # upper ends: a plug, and on the right the little square that nobody has the key for
        with g.at(m=u.on((sg * (HX + 0.3), -d, HUB[2]), (sg, 0, 0))):
            g.lathe([(2.0, 0.0), (1.55, 0.05), (1.45, 0.6), (0.004, 0.62)], 8, PAINT, wear=0.6)
            if sg > 0:
                g.lathe([(0.62, 0.6), (0.62, 1.2), (0.004, 1.2)], 6, B, smooth=False)
                g.box(0.42, 0.42, 0.7, (0, 0, 1.5), B, c=0.04)


# ------------------------------------------------------------------------------------------------- what people put on radiators

def towel(s):
    """A present from Dreary-on-Sea, drying."""
    g = s.v
    x0, x1, k = -6 * PITCH - PITCH / 2, 2 * PITCH - PITCH / 2, 16
    top = corners(3.2, 2.8, RP + 0.12)[5:14]                        # the upper corners, from the front to the back
    W = [(D1 + 0.12, z, 1.0) for z in (27.0, 28.1, 29.3, 32.5, 36.0, 40.0, 43.6)] + [(a, z, 0.4) for a, z in top] + [(D0 - 0.12, z, 1.0) for z in (43.0, 39.5, 36.5)]
    F = 7                                                           # rows that hang in front
    P = []
    for i, (d, z, f) in enumerate(W):
        row = []
        for j in range(k + 1):
            t = j / k
            x = lerp(x0, x1, t)
            fall = clamp((46 - z) / 19)
            o = (0.16 if j % 2 == 0 else -0.10) + fall ** 1.4 * f * (0.42 + 0.40 * math.sin(0.46 * x + 0.8) + 0.16 * math.sin(1.1 * x))
            sg = 1 if i < F else -1 if i >= F + len(top) else 0
            lean = (1.1 * t if i < F else -0.6 * t) * fall
            p = Vector((x + 0.25 * fall * math.sin(z * 0.4), -d - sg * o, z + lean + (0 if sg else o * 0.5)))
            row.append(p)
        P.append(row)
    blue = {1: "floor_cloth_blue", len(W) - 3: "floor_cloth_blue"}
    run = [0.0]
    for a, b in zip(P, P[1:]):
        run.append(run[-1] + (b[8] - a[8]).length)
    c = Vector((0, -10.0, 40.0))
    with g.part():
        for i in range(len(P) - 1):
            for j in range(k):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                f = [P[a][b] for a, b in q]
                o = sum(f, Vector((0, 0, 0))) / 4 - c
                a51.quad(g, f, blue.get(i, "under_fleece"), [(P[a][b].x, run[a]) for a, b in q], out=(0, o.y, o.z if F - 1 <= i < F + len(top) else 0), smooth=True)
        for i, dz in ((0, -1), (len(P) - 1, -1)):                   # hems
            back = Vector((0, 0.35 if i == 0 else -0.35, 0.05))
            for j in range(k):
                a, b = P[i][j], P[i][j + 1]
                g.face([a, b, b + back, a + back], "under_fleece", out=(0, 0, dz), wear=0.6)
        for j, sx in ((0, -1), (k, 1)):
            for i in range(len(P) - 1):
                a, b = P[i][j], P[i + 1][j]
                m = lambda p: p + (Vector((p.x, c.y, clamp(p.z, 44.0, 45.0))) - p).normalized() * 0.4
                g.face([a, b, m(b), m(a)], "under_fleece", out=(sx, 0, 0), wear=0.6)
    sk = a51.Skin(P)
    if sk.nor(3, 8).y > 0:
        sk = a51.Skin(P, flip=True)
    sk.mark(g, "souvenir", 2.2, 6.5, 1.0, 15.0, up="+i", lift=0.06)


def card(s):
    """When it is on."""
    g = s.v
    x, z, w = 5 * PITCH + PITCH / 2, 24.0, 10.6
    _, _, k = a51.shape("heating")
    h = w / k
    p, n = Vector((x, -D1 - 0.22, z)), (0.0, -1.0, 0.0)
    with g.at(p.x, p.y, p.z, ry=-3.0):
        g.box(w - 0.1, 0.12, h - 0.1, (0, 0.08, 0), "room_paper", c=0.0)
        u.label(g, "heating", w, (0, 0, 0), n, lift=0.03)
        hole = Vector((0, -0.05, h / 2 - h * 0.115))
        for sx in (-1, 1):
            g.tube([hole, hole + Vector((sx * 0.3, -0.1, 1.2)), Vector((sx * 1.5, 0.0, 13.2)), Vector((sx * 1.6, 1.5, 14.0))], 0.09, 4, "under_cord")
        g.tube([(1.5, -0.03, 13.2), (0.0, -0.30, 13.6), (-1.5, -0.03, 13.2)], 0.09, 4, "under_cord")
    with g.at(9 * PITCH, -D1, 42.6):                                # what it is
        g.box(11.2, 0.3, 3.55, (0, 0.0, 0), "under_brass", c=0.06)
        u.label(g, "tepid", 11.0, (0, -0.15, 0), n, lift=0.02)


# ------------------------------------------------------------------------------------------------- behind it

LIGHTS = [(46.5, 9.5), (43.0, 21.0), (33.0, 41.0), (24.5, 34.0), (15.0, 43.0), (4.5, 30.0), (-6.0, 40.5), (-15.5, 28.5), (-24.0, 36.0), (-32.6, 44.0), (-39.0, 27.0), (-45.5, 16.5), (-44.0, 7.6)]


def lights(s):
    """A string of fairy lights that fell behind it one Christmas. Still on."""
    g = s.v
    q = kit.random.Random(9)
    pts = []
    for i, ((xa, za), (xb, zb)) in enumerate(zip(LIGHTS, LIGHTS[1:])):
        m = 5
        sag = min(7.0, 0.30 * abs(xb - xa) + 1.0)
        for t in range(m):
            f = t / m
            pts.append(Vector((lerp(xa, xb, f), -2.9 + 0.35 * math.sin(i * 1.9 + t), lerp(za, zb, f) - sag * 4 * f * (1 - f) * (1 if za > 10 or zb > 10 else 0.2))))
    pts.append(Vector((LIGHTS[-1][0], -2.9, LIGHTS[-1][1])))
    g.tube(pts, 0.14, 3, "floor_black", wear=0.0, caps=False)
    run, nxt, i = 0.0, 2.0, 0
    for a, b in zip(pts, pts[1:]):
        L = (b - a).length
        while nxt < run + L:
            p = a.lerp(b, (nxt - run) / L)
            mat = ("lamp_warm", "room_glow_red", "lamp_warm", "room_glow_green", "lamp_warm")[i % 5]
            d = Vector((q.uniform(-0.6, 0.6), q.uniform(-0.3, 0.5), -1.0 if i % 3 else 0.5)).normalized()
            with g.at(m=u.on(p, d)):
                g.lathe([(0.25, -0.12), (0.30, 0.42)], 5, "floor_black", smooth=True)
                g.lathe([(0.30, 0.42), (0.47, 0.90), (0.33, 1.42), (0.004, 1.72)], 5, mat)
            nxt += 6.1
            i += 1
        run += L
    for x, z in ((-30.0, 9.6), (0.0, 9.6), (30.0, 9.6), (-3.0, 33.0)):
        s.lamp((x, -2.7, z), None, "warm")


SOCK = [  # along its middle: x, height, half its width; the other one of the pair lies on the floor somewhere
    (21.6, 35.6, 2.9), (21.7, 34.9, 3.0), (21.5, 32.0, 2.95), (21.3, 29.0, 3.0), (21.2, 26.0, 3.1), (21.3, 23.0, 3.3), (21.1, 21.0, 3.65), (20.5, 19.0, 3.8), (19.6, 17.2, 3.45), (18.8, 15.4, 3.05), (18.1, 13.2, 2.95), (17.5, 11.2, 2.9), (17.1, 9.9, 2.5), (16.8, 9.0, 1.7), (16.7, 8.6, 0.6)]


def sock(s):
    g, n = s.v, 12
    C = [Vector((x, 0, z)) for x, z, _ in SOCK]
    run, R = [0.0], []
    for a, b in zip(C, C[1:]):
        run.append(run[-1] + (b - a).length)
    for i, (x, z, w) in enumerate(SOCK):
        t = (C[min(len(C) - 1, i + 1)] - C[max(0, i - 1)]).normalized()
        e = Vector((-t.z, 0, t.x))                                  # to the right, seen from the wall
        y = -2.35 + 0.35 * math.sin(i * 0.8)
        row = []
        for j in range(n):
            a = math.tau * j / n
            th = 0.42 * (0.4 if w < 1 else 1.0) * (1.25 if i in (5, 6, 7) else 1.0)
            row.append(C[i] + e * (w * math.copysign(abs(math.cos(a)) ** 0.8, math.cos(a))) + Vector((0, y + th * math.sin(a) + 0.10 * math.sin(i * 1.7 + j), 0)))
        R.append(row)
    heel = lambda i, j: 5 <= i <= 7 and j in (0, 1, n - 2, n - 1) and (R[i][0].x > C[i].x) or i >= 11
    with g.part():
        for i in range(len(R) - 1):
            m = (C[i] + C[i + 1]) / 2 + Vector((0, -2.35 + 0.35 * math.sin(i * 0.8 + 0.4), 0))
            for j in range(n):
                k = (j + 1) % n
                f = [R[i][j], R[i][k], R[i + 1][k], R[i + 1][j]]
                o = sum(f, Vector((0, 0, 0))) / 4 - m
                w = SOCK[i][2]
                tex = [((j if j <= n // 2 else j) / n * 4 * 3.0, run[i]), ((j + 1) / n * 4 * 3.0, run[i]), ((j + 1) / n * 4 * 3.0, run[i + 1]), (j / n * 4 * 3.0, run[i + 1])]
                a51.quad(g, f, "floor_knit_red" if heel(i, j) else "floor_knit", tex, out=(o.x, o.y * 6, o.z), smooth=True)
        g.face(R[-1], "floor_knit_red", out=(0, 0, -1))
        inn = [p.lerp(C[0] + Vector((0, p.y, 0)), 0.12) + Vector((0, 0, -1.6)) for p in R[0]]
        for j in range(n):
            k = (j + 1) % n
            g.face([R[0][j], R[0][k], inn[k], inn[j]], "floor_knit", out=C[0] + Vector((0, -2.35, 0)) - (R[0][j] + R[0][k]) / 2 + Vector((0, 0, 0.1)), dirt=0.4)


def BUILD(i):
    s = u.Thing(i, 75)
    iron(s)
    gutter(s)
    for sg in (-1, 1):
        tin(s, sg)
    stands(s)
    taps(s)
    towel(s)
    card(s)
    lights(s)
    sock(s)
    g = s.v
    g.stain((HX + 2, -10, 9.0), (4, 5, 5), 0.5)
    print("RIDE gutter x +-%.1f, driven on at %.1f, %.1f free below the pipes; %d m level" % (X0, LOW, LOW + DEEP - 2 * PR, 2 * HALF))
    return s


def cars():
    z = lambda x: a51.height_at(H, X0 - abs(x))
    return [(4.0, -DP, z(4.0), 90.0), (62.0, -DP - 0.4, z(62.0), 90.0, 15.5), (-26.0, -8.0, 2.14, 0.0, 30.0), (30.0, -36.0, 0.0, 20.0)]


SHOTS = {"radiator": dict(shop=True, sun=(-160, 40), stage=u.shopwall, views=[(206, 9, 104, (4, -14, 19), 27), (262, 8, 60, (34, -16, 12), 27)], cars=cars)}
