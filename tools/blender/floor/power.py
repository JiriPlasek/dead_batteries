"""Whatever has a current in it: the car battery, the power strip with its leads, a plug that failed, and the place where Dustin lives.
Leads are 0.6 m thick and join like the toy track (joints.json: the point is the middle of the lead)."""
import math

import atlas
import bits
import fk
import kit
from atlas import GOODS2, LITTER
from fk import M, UP, Vector, lerp, linspace, rad
from kit import smooth, smoother

IDS = ["car_battery", "socket_strip", "cable_straight", "cable_bend", "cable_end", "plug", "dock"]
SHOTS = {}
TAU = math.tau
RL = 0.30          # a lead


def litter(g, i0, box, k=1.0, turn=False):
    """All faces from number i0 on take their places from a patch of the small stuff (their own coordinates in metres, folded)."""
    if g.iscol:
        return
    b = LITTER[box] if isinstance(box, str) else box
    for f in range(i0, len(g.F)):
        g.FU[f] = tuple(bits.place(b, bits.fold((v if turn else u) / k), bits.fold((u if turn else v) / k)) for u, v in g.FU[f])


def lead(v, pts, r=RL, step=0.5, n=12, caps=True, mat=None):
    """A lead through the points, softly; the first and the last two give its directions."""
    P = through(pts, step)
    v.tube(P, r, n, mat or M("black"), caps=caps, wear=0.12)
    return P


def through(pts, step=0.5):
    P = [Vector(p) for p in pts]
    out = []
    for i in range(len(P) - 1):
        a, b, c, d = P[i - 1] if i else 2 * P[0] - P[1], P[i], P[i + 1], P[i + 2] if i + 2 < len(P) else 2 * P[-1] - P[-2]
        k = max(2, round((c - b).length / step))
        for j in range(k):
            t = j / k
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-1])
    return out


HUMP = [(-1.6, -0.08), (1.6, -0.08), (1.6, 0.0), (1.25, 0.055), (0.85, 0.22), (0.5, 0.45), (0.2, 0.565), (-0.2, 0.565), (-0.5, 0.45), (-0.85, 0.22), (-1.25, 0.055), (-1.6, 0.0)]


def hump(c, P, every=1, end=False):
    """Collision of a lead on the floor: a soft bump that wheels roll over, open to the next one only in looks (its ends are closed)."""
    Q = [Vector((p.x, p.y, 0)) for p in P]
    Q = [q for i, q in enumerate(Q) if i % every == 0 or i == len(Q) - 1]
    fr = []
    for i, q in enumerate(Q):
        t = (Q[min(len(Q) - 1, i + 1)] - Q[max(0, i - 1)]).normalized()
        fr.append(fk.Fr(q, t, UP, 0))
    fk.loft(c, fr, lambda i, f: HUMP if not end or i < len(fr) - 1 else [(w * 0.55, h * 0.35 if h > 0 else h) for w, h in HUMP])


def torn_end(v, y, x0, x1, z, mat, sg=1, n=12, frame=None):
    """Teeth of torn tape along x, sticking out by sg in y."""
    r = v.rng
    for k in range(n):
        a, b = lerp(x0, x1, k / n), lerp(x0, x1, (k + 1) / n)
        v.face([(a, y, z), (b, y, z), ((a + b) / 2 + r.uniform(-0.04, 0.04), y + sg * r.uniform(0.05, 0.22), z)], mat, out=UP, wear=0.5)


def gaffer(v, yc, wide=3.07, reach=3.0, x0=lambda y: 0.0, turn=0.0, r=RL):
    """Tape across a lead that runs along Y: flat on the floor, over the lead in one go."""
    a = 0.82
    d0 = math.hypot(a, r)
    rr = r + 0.02
    el = math.atan2(r, a) + math.asin(rr / d0)
    L = math.sqrt(d0 * d0 - rr * rr)
    xt = a - L * math.cos(el)

    def z(d):
        d = abs(d)
        return 0.018 if d > a - 0.02 else (a - d) * math.tan(el) + 0.018 if d > xt else r + math.sqrt(max(0.0, rr * rr - d * d))
    xs = [-reach, -2.2, -1.5, -1.05, -0.84, -0.6, -0.4, -xt, -0.12, 0.0, 0.12, xt, 0.4, 0.6, 0.84, 1.05, 1.5, 2.2, reach]
    with v.at(0, yc, 0, rz=turn):
        def fn(x, y):
            w = 0.03 * math.sin(x * 2.1 + y * 1.3) * smooth(0.9, 1.3, abs(x)) * smooth(reach, reach - 0.8, abs(x))
            return Vector((x + x0(yc + y), y + 0.05 * math.sin(x * 1.7), z(x) + max(0.0, w)))
        v.grid(fn, xs, linspace(-wide / 2, wide / 2, 4), M("tape"), smooth=True, wear=lambda x, y: 0.5 if abs(y) > wide / 2 - 0.1 else 0.0)
        for sg in (-1, 1):
            with v.at(sg * reach + x0(yc), 0, 0, rz=-90 * sg):
                torn_end(v, 0.0, -wide / 2, wide / 2, 0.018, M("tape"))


# ---------------------------------------------------------------- MONDAY

def car_battery(p):
    v, c = p.v, p.c
    BK, G2, PB = M("black"), M("goods2"), M("steel")
    W, D = 15.4, 11.2
    foot, body = kit.rrect(-W / 2 - 0.35, -D / 2 - 0.35, W / 2 + 0.35, D / 2 + 0.35, 0.35, 2), kit.rrect(-W / 2, -D / 2, W / 2, D / 2, 0.5, 3)
    lid = kit.rrect(-W / 2 - 0.12, -D / 2 - 0.12, W / 2 + 0.12, D / 2 + 0.12, 0.55, 3)
    deck = kit.rrect(-W / 2 + 0.5, -D / 2 + 0.45, W / 2 - 0.5, 1.35, 0.5, 3)
    ZL, ZD = 10.5, 11.35
    for g in (v, c):
        fk.tablet(g, foot, 0.0, 0.85, r=0.16, rb=0.08, seg=1, mat=BK, edge=2.0, faces="tbs")
        fk.tablet(g, body, 0.80, 8.75, r=0.0, rb=0.0, mat=BK, edge=2.6, vstep=2.7, faces="s" if g is v else "tbs")
        fk.tablet(g, lid, 8.70, ZL, r=0.22, rb=0.10, seg=2, mat=BK, edge=2.2)
        fk.tablet(g, deck, ZL - 0.02, ZD, r=0.26, rb=0.0, seg=2, mat=BK, edge=2.2, faces="ts" if g is v else "tbs")
    # ribs at the ends and at the back, so that it does not bulge. It bulges
    for sg in (-1, 1):
        for y in linspace(-4.4, 4.4, 6):
            v.box(0.30, 0.55, 7.0, (sg * (W / 2 + 0.11), y, 4.75), BK, c=0.08, faces="xXyYzZ", wear=0.8)
    for x in linspace(-6.3, 6.3, 7):
        v.box(0.55, 0.30, 7.0, (x, -D / 2 - 0.11, 4.75), BK, c=0.08, wear=0.8)
    # labels: front, and on the deck
    swell = lambda x, y: 0.05 + 0.03 * math.sin(x * 0.7 + y) + 0.55 * smooth(5.0, 6.4, x) * smooth(-2.0, -3.8, y)          # noqa: E731
    with v.at(m=kit.Matrix.Translation((0, D / 2, 4.75)) @ kit.frame((0, 1, 0))):
        fk.patch(v, G2, GOODS2["cell"], 12.8, 7.7, 0.02, 14, 8, bend=swell)
        # what one sees of its back where it has come off
        v.box(0.02, 0.02, 0.02, (0, 0, 0), BK, wear=0)
    with v.at(0, -3.45, ZD, rz=180):
        fk.patch(v, G2, GOODS2["cell_top"], 13.0, 3.2, 0.03, 8, 1, bend=lambda x, y: 0.03 + 0.02 * math.sin(x))
    # six stoppers
    for i in range(6):
        x = (i - 2.5) * 2.25
        with v.at(x, -0.55, ZD):
            if i == 4:          # one is missing
                v.face([(0.62 * math.cos(TAU * k / 14), 0.62 * math.sin(TAU * k / 14), 0.012) for k in range(14)], BK, out=UP, dirt=0.0)
                v.torus(0.70, 0.10, (0, 0, 0.0), 14, 5, BK)
                continue
            v.lathe([(0.78, 0.0), (0.78, 0.18), (0.70, 0.27), (0.0, 0.27)], 16, BK, wear=[0.0, 0.7, 0.0])
            v.box(1.25, 0.24, 0.16, (0, 0, 0.32), BK, c=0.05, wear=0.8)
    with v.at(6.2, 6.6, 0.0, rz=40):          # ... and lies in front of it
        with v.at(0, 0, 0.62, rx=62):
            v.lathe([(0.0, -0.75), (0.5, -0.75), (0.56, -0.70), (0.56, 0.0), (0.78, 0.0), (0.78, 0.18), (0.70, 0.27), (0.0, 0.27)], 16, BK, wear=0.6)
            v.box(1.25, 0.24, 0.16, (0, 0, 0.32), BK, c=0.05, wear=0.8)
    # posts, and what has grown on them
    for sg, nm in ((1, "spark_1"), (-1, "spark_2")):
        x, y = sg * 5.85, 3.3
        for g in (v, c):
            with g.at(x, y, ZL - 0.02):
                if g is v:
                    g.lathe([(1.05, 0.0), (1.02, 0.16), (0.72, 0.20), (0.62, 1.20), (0.54, 1.30), (0.0, 1.30)], 18, PB, wear=[0.4, 0.3, 0.2, 0.9, 0.2])
                else:
                    g.cyl(0.70, 1.32, (0, 0, 0), 8)
        with v.at(x, y, ZL):
            bits.pile(v, None, (0.15 * sg, 0.1), 1.75, 1.55, lambda a, b, s: 0.62 * smoother((1 - s) * 1.5) + 0.05, seed=8 + sg, name="crust", metres=1.9, amount=0.3, rough=0.35)
        p.mark(nm, (x, y, ZL + 1.45))
    for i, (x, y, r) in enumerate(((3.6, 4.5, 0.8), (-7.0, 1.7, 0.7), (-3.9, 2.4, 0.55))):
        with v.at(x, y, ZL):
            bits.pile(v, None, (0, 0), r, r * 0.7, 0.16, seed=20 + i, n=14, name="crust", metres=1.9, amount=0.35, rough=0.4, rows=(0.0, 0.5, 0.85, 1.0))
    # plus and minus: raised, for the hand in the dark
    with v.at(3.75, 2.75, ZL):
        v.box(1.0, 0.24, 0.10, (0, 0, 0.05), M("red"), c=0.03)
        v.box(0.24, 1.0, 0.10, (0, 0, 0.05), M("red"), c=0.03)
    with v.at(-3.6, 3.7, ZL):
        v.box(1.0, 0.24, 0.10, (0, 0, 0.05), BK, c=0.03)
    # clamp, still on the minus, and the rest of its lead over the edge
    x, y, z = -5.85, 3.3, ZL + 0.62
    with v.at(x, y, z):
        v.lathe([(0.66, 0.42), (0.98, 0.42), (1.04, 0.36), (1.04, -0.12), (0.98, -0.18), (0.66, -0.18)], 16, PB, a0=205, a1=515, caps=True, wear=0.6)
        for q in (-0.36, 0.36):
            with v.at(rz=0):
                v.box(0.95, 0.26, 0.60, (-1.25, q, 0.12), PB, c=0.06, wear=0.8)
        v.rod((-1.25, -0.85, 0.12), (-1.25, 0.95, 0.12), 0.13, 8, PB)
        fk.screw(v, (-1.25, 0.95, 0.12), 0.24, 0.16, PB, 0, False, (0, 1, 0), PB, 6)
        v.rod((0.75, -0.5, 0.12), (1.5, -0.95, 0.12), 0.42, 10, PB)
    P = lead(v, [(x + 1.1, y - 0.72, z + 0.12), (x + 1.9, y - 1.15, z + 0.12), (x + 2.6, y + 0.4, z + 0.62), (x + 1.7, y + 2.0, z + 0.50), (x + 0.3, y + 3.15, z - 1.6), (x - 0.4, y + 3.35, 5.0), (x - 0.8, y + 3.9, 1.3), (x - 2.0, y + 5.0, 0.44), (x - 4.4, y + 5.6, 0.44)], 0.42, 0.55, 10)
    end, d = P[-1], (P[-1] - P[-3]).normalized()
    copper(v, end, d, 0.30, 0.75)
    q = P[-1 - 7:]
    c.tube([Vector((a.x, a.y, max(0.40, a.z))) for a in P[14::3]] + [q[-1]], 0.42, 6)
    # it has leaked
    bits.pile(v, None, (7.6, -3.1), 1.5, 2.2, 0.20, seed=31, name="crust", metres=1.9, amount=0.3, rough=0.4)
    bits.pile(v, None, (4.9, 6.4), 2.1, 0.75, 0.14, seed=33, name="crust", metres=1.9, amount=0.35, rough=0.4)
    fk.shade(v, [(5.85, 3.3, ZL), (-5.85, 3.3, ZL)], 0.35, 2.4)


def copper(v, at, d, r, L, seed=3, n=9):
    """Bare strands at the end of a wire, spread a little."""
    q = kit.random.Random(seed)
    up = UP if abs(d.z) < 0.9 else Vector((0, 1, 0))
    b = d.cross(up).normalized()
    n_ = b.cross(d)
    i0 = len(v.F)
    for i in range(n):
        a = TAU * i / n + q.uniform(-0.3, 0.3)
        k = 0.0 if i == 0 else r * 0.62
        o = b * math.cos(a) * k + n_ * math.sin(a) * k
        ln = L * q.uniform(0.6, 1.05)
        e = at + o * 1.7 + d * ln + Vector((q.uniform(-1, 1), q.uniform(-1, 1), q.uniform(-0.6, 0.6))) * r * 0.5
        m = at + o + d * ln * 0.5
        e.z, m.z = max(e.z, 0.04), max(m.z, 0.05)
        v.tube([at + o - d * 0.06, m, e], r * 0.24, 4, M("litter"))
    if not v.iscol:
        for f in range(i0, len(v.F)):
            v.FU[f] = tuple(bits.place(LITTER["strands"], bits.fold(b_ * 0.8), bits.fold(a_ * 0.6)) for a_, b_ in v.FU[f])


# ---------------------------------------------------------------- TEDIUM

SX = [-7.85, -3.05, 1.75, 6.55]          # middles of the sockets


def socket_strip(p):
    v, c = p.v, p.c
    BK, CL, G2 = M("black"), M("clip"), M("goods2")
    L, W, H = 11.0, 1.80, 2.56
    O = kit.rrect(-L, -W, L, W, 0.95, 5)
    F = 0.24
    cut = []
    for x in SX:
        cut.append(kit.rrect(x - 1.42, -1.42, x + 1.42, 1.42, 0.30, 2))
    fk.tablet(v, O, F, H, r=0.34, rb=0.26, seg=3, mat=CL, holes=cut, edge=1.6)
    fk.tablet(c, O, 0.0, H, r=0.30, rb=0.0, seg=2, edge=1.8)
    # joint between its two halves
    fk.tablet(v, kit.rrect(-L - 0.012, -W - 0.012, L + 0.012, W + 0.012, 0.96, 5), 1.06, 1.15, r=0.0, rb=0.0, mat=BK, faces="s", edge=1.6, wear=0.0)
    for x in (-9.4, 9.4):
        for y in (-1.0, 1.0):
            v.cyl(0.42, F + 0.04, (x, y, 0), 10, BK)
    dz = 0.10
    for i, x in enumerate(SX):
        used = i == 3
        # face of the socket, a little sunk, with three holes: earth away from the edge one stands at
        E = kit.rect(x - 0.17, 0.42, x + 0.17, 1.12)
        N_ = [kit.rect(x + s * 0.71 - 0.24, -0.79, x + s * 0.71 + 0.24, -0.45) for s in (-1, 1)]
        R = cut[i]
        with v.part():
            n = len(R)
            for a, b in zip(R, R[1:] + R[:1]):
                m = Vector((x, 0, 0)) - Vector((*a, 0))
                v.face([(*a, H), (*b, H), (*b, H - dz), (*a, H - dz)], CL, out=m, dirt=0.55)
            v.region(R, [E] + N_, CL, None, z=H - dz, dirt=0.9)
            for h, dark in ((E, 1.1), (N_[0], 0.28), (N_[1], 0.28)):
                mx, my = sum(q[0] for q in h) / 4, sum(q[1] for q in h) / 4
                for a, b in zip(h, h[1:] + h[:1]):
                    v.face([(*a, H - dz), (*b, H - dz), (*b, H - dz - dark), (*a, H - dz - dark)], CL if dark < 1 else BK, out=(mx - (a[0] + b[0]) / 2, my - (a[1] + b[1]) / 2, 0), dirt=0.5)
                v.face([(*a, H - dz - dark) for a in h], CL if dark < 1 else BK, out=UP, dirt=0.35)
            assert n
        # its switch: red and lit; the heater's is off
        with v.at(x + 2.05 if i < 3 else x + 2.35, 0.0, H):
            v.box(0.86, 1.55, 0.10, (0, 0, 0.03), BK, c=0.03, faces="xXyYZ")
            on = i != 2
            with v.at(0, 0, 0.13, rx=9 if on else -9):
                v.box(0.62, 1.25, 0.34, (0, 0, 0.0), M("lamp") if on else M("red"), c=0.06, faces="xXyYZ", wear=0.0 if on else 0.6)
        # whose it is, on a bit of tape
        t = GOODS2["tapes"][(0, 1, 2, 4)[i]]
        for sg in (1, -1):
            if sg < 0 and i in (1, 2):
                continue
            with v.at(m=kit.Matrix.Translation((x + (0.2 if i % 2 else -0.25), sg * W, 1.62 + 0.06 * (i % 3))) @ kit.frame((0, sg, 0)) @ kit.mat_rot(0, 0, (-2.5, 3.0, -1.2, 2.0)[i])):
                fk.patch(v, G2, t if sg > 0 else GOODS2["tapes"][3], 2.73, 1.09, 0.02, 5, 1, bend=lambda a, b: 0.02 + 0.12 * smooth(0.9, 1.4, a * (1 if i % 2 else -1)))
        assert used in (True, False)
    # plate on the other side
    with v.at(m=kit.Matrix.Translation((-0.6, -W, 1.42)) @ kit.frame((0, -1, 0))):
        fk.patch(v, G2, GOODS2["rating"], 3.6, 1.84, 0.02, 1, 1, bend=lambda a, b: 0.02)
    for x in (-5.45, -0.65, 4.15):
        fk.screw(v, (x - 0.02, -1.35, H), 0.17, 0.05, CL, 30 * x, True)
    # HIS plug, black, in the last one; its lead goes over the edge
    x = SX[3]
    B = [(x - 1.6, 1.28), (x - 1.6, -0.55), (x - 0.92, -1.7), (x + 0.92, -1.7), (x + 1.6, -0.55), (x + 1.6, 1.28)]
    for g in (v, c):
        fk.tablet(g, B, H - 0.02 if g is v else H - 0.3, H + 1.38, r=0.34, rb=0.04, seg=3, mat=BK, edge=1.0)
    v.box(1.5, 0.10, 0.10, (x, 0.65, H + 1.38), BK, c=0.03)
    v.box(1.5, 0.10, 0.10, (x, 0.35, H + 1.38), BK, c=0.03)
    v.tube([(x, -1.6, H + 0.62), (x, -2.05, H + 0.60), (x, -2.55, H + 0.50)], 0.44, 10, BK, radii=[0.52, 0.45, 0.36])
    P = lead(v, [(x, -2.2, H + 0.56), (x, -2.9, H + 0.36), (x + 0.05, -3.75, 1.45), (x, -4.7, 0.52), (x, -5.6, RL), (x, -6.6, RL)], caps=True)
    hump(c, [q for q in P if q.y < -4.9])
    c.tube([q for q in P if -5.2 < q.y][::2], 0.34, 6)
    p.joint("him", (x, -6.6, RL), (0, -1, 0))
    # its own lead, at the other end
    v.tube([(-L + 0.1, 0, 1.2), (-L - 0.5, 0, 1.2), (-L - 1.1, 0, 1.12)], 0.5, 10, BK, radii=[0.62, 0.5, 0.36])
    P = lead(v, [(-L - 0.7, 0, 1.18), (-L - 1.5, 0, 0.98), (-L - 2.3, 0, 0.50), (-L - 3.2, 0, RL), (-L - 4.2, 0, RL)])
    hump(c, [Vector(q) for q in P if q.x < -L - 1.4])
    c.tube([q for q in P if q.x > -L - 2.4][::2], 0.34, 6)
    p.joint("lead", (-L - 4.2, 0, RL), (-1, 0, 0))
    p.mark("lamp_1_red_steady", (0.0, 0.0, H + 1.6))
    for x, y in ((-9.8, 1.0), (4.2, -1.2), (0.0, 1.3), (9.9, -0.8)):
        fk.shade(v, [(x, y, H)], 0.28, 1.3)


# ---------------------------------------------------------------- leads

def cable_straight(p):
    v, c = p.v, p.c
    x = lambda y: 0.30 * math.sin(y * 0.62 + 0.4) * (1 - (y / 8) ** 2) ** 2          # noqa: E731
    P = [Vector((x(y), y, RL)) for y in linspace(-8, 8, 27)]
    v.tube(P, RL, 12, M("black"), wear=0.12)
    hump(c, P, 2)
    gaffer(v, 2.3, x0=x, turn=4)
    p.joint("a", (0, -8, RL), (0, -1, 0))
    p.joint("b", (0, 8, RL), (0, 1, 0))


def cable_bend(p):
    v, c = p.v, p.c
    P = [Vector((-4 + 8 * math.cos(rad(a)), -4 + 8 * math.sin(rad(a)), RL)) for a in linspace(0, 90, 21)]
    v.tube(P, RL, 12, M("black"), wear=0.12)
    hump(c, P, 2)
    p.joint("a", (4, -4, RL), (0, -1, 0))
    p.joint("b", (-4, 4, RL), (-1, 0, 0))


def cable_end(p):
    """Something has had it. Something with teeth."""
    v, c = p.v, p.c
    P = through([(0, -4, RL), (0, -2.5, RL), (0.25, -0.6, RL), (0.1, 1.0, 0.36), (-0.3, 2.1, 0.62)], 0.5)
    v.tube(P, RL, 12, M("black"), wear=0.15, caps=True)
    e, d = P[-1], (P[-1] - P[-3]).normalized()
    r = v.rng
    b = d.cross(UP).normalized()
    n = b.cross(d)
    # the sheath in rags
    with v.part():
        for i in range(12):
            a0, a1 = TAU * i / 12, TAU * (i + 1) / 12
            o = [b * math.cos(a) + n * math.sin(a) for a in (a0, a1)]
            q = r.uniform(0.12, 0.62)
            t = e + (o[0] + o[1]) / 2 * RL * r.uniform(1.0, 1.5) + d * q
            for w in (1, -1):
                v.face([e + o[0] * RL, e + o[1] * RL, t], M("black"), out=(o[0] + o[1]) * w, smooth=True, wear=0.7)
    for k, (dx, dz, L) in enumerate(((-0.75, 0.30, 1.9), (0.10, 0.62, 1.5), (0.85, 0.05, 2.1))):
        s = e + (b * (-0.13, 0.13, 0.0)[k] + n * (-0.06, -0.06, 0.12)[k])
        m = s + d * L * 0.45 + b * dx * 0.30 + UP * dz * 0.35
        t = s + d * L + b * dx + UP * (dz - 0.35)
        t.z = max(t.z, 0.12)
        i0 = len(v.F)
        Q = through([s - d * 0.3, s + d * 0.2, m, t], 0.35)
        v.tube(Q, 0.115, 10, M("litter"))
        bx = LITTER["wires"][k]
        for f in range(i0, len(v.F)):
            v.FU[f] = tuple(bits.place(bx, bits.fold(a / 0.36), bits.fold(b_ / 1.6)) for a, b_ in v.FU[f])
        copper(v, Q[-1], (Q[-1] - Q[-2]).normalized(), 0.095, 0.42, 5 + k, 6)
    hump(c, P, 2, end=True)
    p.joint("a", (0, -4, RL), (0, -1, 0))
    p.mark("spark_1", e + d * 1.9 + UP * 0.1)
    for i in range(9):          # crumbs of rubber
        v.chunk(r.uniform(0.04, 0.10), (r.uniform(-1.2, 1.0), r.uniform(1.6, 4.2), 0), M("black"), rest=0.8)


# ---------------------------------------------------------------- plug

def pin(v, c, x, y, w, h, z0, z1, sleeve=0.0):
    i0 = len(v.F)
    v.box(w, h, z1 - z0, (x, y, (z0 + z1) / 2), M("litter"), c=0.035, faces="xXyYZ", wear=0.7)
    litter(v, i0, "brass", 1.6)
    if sleeve:
        v.box(w + 0.012, h + 0.012, sleeve, (x, y, z0 + sleeve / 2), M("black"), faces="xXyYZ", wear=0.3)
    c.box(w + 0.1, h + 0.1, z1 - z0 + 0.3, (x, y, (z0 - 0.3 + z1) / 2))


def plug(p):
    """On its back, which is where they always lie. FAILED, and in use."""
    v, c = p.v, p.c
    BK = M("black")
    O = [(-1.6, 1.28), (-1.6, -0.55), (-0.92, -1.7), (0.92, -1.7), (1.6, -0.55), (1.6, 1.28)]
    H = 1.40
    fk.tablet(v, O, 0.0, H, r=0.07, rb=0.42, seg=3, mat=BK, edge=0.9)
    fk.tablet(c, O, 0.0, H, r=0.07, rb=0.42, seg=1, edge=2.0)
    pin(v, c, 0.0, 0.80, 0.26, 0.51, H, H + 1.45)
    for sg in (-1, 1):
        pin(v, c, sg * 0.71, -0.62, 0.41, 0.26, H, H + 1.13, 0.56)
    # fuse carrier with its slot, a screw, the sticker
    v.box(0.56, 1.25, 0.03, (0.0, -0.10, H + 0.012), BK, c=0.02, faces="xXyYZ")
    i0 = len(v.F)
    fk.screw(v, (1.05, 0.45, H), 0.17, 0.04, M("litter"), 20, True, dark=M("litter"))
    litter(v, i0, "tin", 1.0)
    with v.at(-0.05, -1.20, H, rz=3):
        fk.patch(v, M("goods2"), GOODS2["pat"], 1.46, 0.75, 0.015, 3, 1, bend=lambda x, y: 0.01 + 0.10 * smooth(0.45, 0.73, x))
    v.tube([(0, -1.6, 0.74), (0, -2.0, 0.72), (0, -2.55, 0.60)], 0.44, 10, BK, radii=[0.50, 0.44, 0.36])
    for y in (-1.85, -2.05, -2.25):
        v.torus(0.45 - (1.85 + y) * -0.1, 0.05, (0, y, 0.72), 10, 4, BK, axis=(0, 1, 0))
    P = lead(v, [(0, -2.2, 0.68), (0, -3.0, 0.44), (0, -3.9, RL), (0, -5.0, RL)])
    hump(c, [q for q in P if q.y < -2.7])
    p.joint("lead", (0, -5.0, RL), (0, -1, 0))
    fk.shade(v, [(1.2, 0.8, H), (-1.1, -0.2, H)], 0.25, 0.9)


# ---------------------------------------------------------------- Dustin's home

YC, RF = 7.55, 11.35          # middle and radius of the round front: he fits into it
YB, HX = -7.0, 9.5


def dock(p):
    v, c = p.v, p.c
    BK, CL, G2 = M("black"), M("clip"), M("goods2")
    front = lambda x: YC - math.sqrt(RF * RF - x * x)          # noqa: E731
    X = 7.7
    ya = front(X)

    def plan(n):
        O = [(-HX + 0.7, YB), (HX - 0.7, YB), (HX - 0.2, YB + 0.2), (HX, YB + 0.7), (HX, ya - 0.7), (HX - 0.18, ya + 0.05), (HX - 0.62, ya + 0.42), (HX - 1.18, ya + 0.36)]
        O += [(x, front(x)) for x in linspace(X, -X, n)]
        return O + [(-HX + 1.18, ya + 0.36), (-HX + 0.62, ya + 0.42), (-HX + 0.18, ya + 0.05), (-HX, ya - 0.7), (-HX, YB + 0.7), (-HX + 0.2, YB + 0.2)]
    ZT = 9.8
    slope = lambda x, y: 1.5 * smooth(-1.5, -6.6, y)          # noqa: E731
    fk.tablet(v, plan(21), 0.0, ZT, r=0.55, rb=0.10, seg=3, mat=BK, step=1.3, z=slope, vstep=2.6, edge=2.2)
    fk.tablet(c, plan(11), 0.0, ZT, r=0.5, rb=0.0, seg=1, step=2.6, z=slope, edge=4.0)
    # shell in two halves: the joint runs round it; feet of dust
    fk.tablet(v, kit.offset(plan(21), -0.012), 5.85, 5.97, r=0.0, rb=0.0, mat=CL, faces="s", edge=2.2, wear=0.0, dirt=0.5)

    def bent(x0, z0, box, w, h, turn=0.0, n=10, lift=0.03, curl=None):
        """Something flat on the round front, its middle at x0 and height z0."""
        t, s = math.cos(rad(turn)), math.sin(rad(turn))
        bx = (box[0] + 1, box[1] + 1, box[2] - 1, box[3] - 1)

        def P(a, b):
            q, u = (a - 0.5) * w, (b - 0.5) * h
            x, z = x0 - (q * t - u * s), z0 + q * s + u * t          # one looks at it from the front: right is -X
            y = front(x) + lift + (curl(a, b) if curl else 0.0)
            return Vector((x, y, z))
        fk.sheet(v, P, linspace(0, 1, n + 1), linspace(0, 1, 4), G2, lambda a, b: atlas.uv(lerp(bx[0], bx[2], a), lerp(bx[3], bx[1], b)), 0.025, lower=False)
    bent(0.0, 8.05, GOODS2["name"], 9.9, 2.28)
    bent(-5.35, 3.2, GOODS2["warn"], 4.0, 3.0, 0.0, 6)
    bent(1.75, 3.25, GOODS2["note"], 9.9, 2.2, 2.2, 14, 0.05, lambda a, b: 0.02 * math.sin(a * 21) + 0.42 * smooth(0.93, 1.0, a) * (1 - 0.4 * b))
    # window for the eyes that look for each other, and a light that says no
    win = [(x, front(x)) for x in linspace(3.1, -3.1, 9)]
    with v.part():
        for (x0, y0), (x1, y1) in zip(win, win[1:]):
            for z0, z1, d0, d1, m in ((4.74, 4.84, 0.0, 0.09, BK), (4.84, 5.42, 0.09, 0.09, BK), (5.42, 5.52, 0.09, 0.0, BK)):
                q = [Vector((x0, y0 + d0, z0)), Vector((x1, y1 + d0, z0)), Vector((x1, y1 + d1, z1)), Vector((x0, y0 + d1, z1))]
                v.face(q, m, out=(0, 1, 0), smooth=True, wear=0.0)
    with v.at(m=kit.Matrix.Translation((4.05, front(4.05) + 0.02, 5.13)) @ kit.frame(Vector((-4.05, YC - front(4.05), 0)))):
        v.lathe([(0.30, 0.0), (0.27, 0.10), (0.20, 0.10)], 12, BK, wear=0.5)
        v.lathe([(0.20, 0.08), (0.14, 0.19), (0.0, 0.23)], 10, M("lamp"))
    p.mark("lamp_1_red_steady", (3.9, front(4.05) + 0.9, 5.2))
    # he has come home with his knives on: he does not get in any more
    r = v.rng
    for i in range(17):
        x, z = -0.5 + r.gauss(0, 0.85), r.uniform(1.35, 2.35)
        h, w, t = r.uniform(0.28, 0.62), r.uniform(0.025, 0.045), rad(r.gauss(0, 13))

        def on(e, f, d):
            q = x + e * math.cos(t) - f * math.sin(t)
            return Vector((q, front(q) + d, z + e * math.sin(t) + f * math.cos(t)))
        sg = r.choice((-1, 1))
        v.face([on(-w, 0, 0.028), on(0, -h, 0.02), on(w, 0, 0.028), on(0, h, 0.02)], BK, out=(0, 1, 0), dirt=0.0)
        v.face([on(sg * w, 0, 0.028), on(0, -h, 0.02), on(sg * w * 3.4, -0.05, 0.05), on(0, h, 0.02)], CL, out=(0, 1, 0), dirt=0.8, smooth=True)
    # plate he rolls onto, with the two contacts
    YF = 6.5

    def plate(u, y, soft=False):
        a = abs(u)
        k = max(0.0, (y - (YF - 1.3)) / 1.3)
        w = 8.3 - 1.3 * (1 - math.sqrt(max(0.0, 1 - k * k)))
        h = 0.45 * smoother((YF + 0.02 - y) / 3.2)
        e = (0.9 if soft else 0.22)
        x = u * w
        h *= min(1.0, smooth(0.0, 1.0, (1 - a) * w / e))
        return Vector((x, y, h))
    us = [-1, -0.988, -0.973, -0.8, -0.5, -0.2, 0.2, 0.5, 0.8, 0.973, 0.988, 1]
    ys = [front(X) + 0.0 - 3.2] + linspace(-2.6, 3.0, 5) + [3.6, 4.2, 4.8, 5.3, 5.7, 6.0, 6.25, 6.42, YF]
    v.grid(lambda u, y: plate(u, y), us, ys, BK, smooth=True, wear=lambda u, y: 0.5 if abs(u) > 0.96 else 0.0)
    fk.lump(c, lambda u, y: plate(u, y, True), [-1, -0.95, -0.9, -0.5, 0.0, 0.5, 0.9, 0.95, 1], [-4.0, 0.0, 3.0, 4.2, 5.2, 5.9, YF], z0=-0.06)
    for y in (4.05, 4.45, 4.85, 5.25):
        z = plate(0.2, y).z
        for sg in (-1, 1):
            v.box(4.6, 0.16, 0.10, (sg * 4.6, y, z + 0.01), BK, c=0.03, faces="xXyYZ", wear=1.0)
    for sg in (-1, 1):
        i0 = len(v.F)
        with v.at(sg * 1.75, 1.3, plate(0, 1.3).z):
            v.box(1.15, 3.0, 0.16, (0, 0, 0.05), M("litter"), c=0.06, faces="xXyYZ", wear=0.8)
        litter(v, i0, "brass", 1.7)
        with v.at(sg * 1.75, 1.3, plate(0, 1.3).z):
            v.box(1.5, 3.35, 0.08, (0, 0, 0.01), CL, c=0.03, faces="xXyYZ")
    # screws, slots at the sides, dirt of nineteen years
    for x, z in ((8.35, 1.2), (8.35, 9.0), (-8.35, 1.2), (-8.35, 9.0)):
        fk.screw(v, (x, ya + 0.38, z), 0.19, 0.06, CL, 40 * x, True, (0, 1, 0))
    for sg in (-1, 1):
        for i in range(7):
            v.box(0.06, 2.6, 0.22, (sg * (HX + 0.0), -4.0, 1.6 + 0.52 * i), BK, faces="xXyYzZ", wear=0.6, dirt=0.15)
    bits.pile(v, None, (6.5, 0.4), 1.7, 1.2, lambda x, y, s: 0.44 + 0.17 * smoother(1.3 * (1 - s)), seed=51, name="dust", metres=3.4, amount=0.3, rough=0.10)
    bits.pile(v, None, (-3.6, 7.0), 1.9, 0.7, 0.12, seed=52, name="dust", metres=3.4, amount=0.3, rough=0.15)
    bits.pile(v, None, (8.8, 2.4), 1.5, 1.1, 0.16, seed=53, name="dust", metres=3.4, amount=0.3, rough=0.15)
    for i, (x, y) in enumerate(((-5.6, 5.1), (4.7, 6.9), (-8.8, 3.0), (2.6, -0.9), (0.4, 7.6))):
        k = max(0.0, plate(max(-1, min(1, x / 8.3)), y).z) if y < YF else 0.0
        bits.crumb(v, 0.18 + 0.07 * (i % 3), ("crumb", "crust", "popcorn")[i % 3] if i % 3 != 1 else "crumb", 70 + i, at=(x, y, k))
    # lead out of the back, down to the floor
    v.tube([(-6, YB + 0.1, 0.9), (-6, YB - 0.4, 0.9), (-6, YB - 1.0, 0.82)], 0.5, 10, BK, radii=[0.62, 0.5, 0.36])
    P = lead(v, [(-6, YB - 0.6, 0.88), (-6, YB - 1.4, 0.66), (-6, YB - 2.3, 0.36), (-6, YB - 3.2, RL), (-6, YB - 4.0, RL)])
    hump(c, [q for q in P if q.y < YB - 0.9])
    p.joint("lead", (-6, YB - 4.0, RL), (0, -1, 0))
    p.mark("park", (0, YC + 2.35, 0), (0, 1, 0))
    fk.shade(v, [(0, front(0), 1.5), (3, front(3), 1.0), (-3, front(3), 1.0)], 0.3, 2.2)


def BUILD(sid):
    p = fk.Piece(sid, seed=660 + IDS.index(sid), **{"dock": dict(reach=5.0)}.get(sid, {}))
    {"car_battery": car_battery, "socket_strip": socket_strip, "cable_straight": cable_straight, "cable_bend": cable_bend, "cable_end": cable_end, "plug": plug, "dock": dock}[sid](p)
    return p
