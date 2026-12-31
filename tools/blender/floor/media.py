"""Two recordings nobody will play again. Each has something lying against it that makes a way up: a receipt, a torn sleeve."""
import math

import atlas
import bits
import fk
import kit
import lines
from atlas import GOODS2, LITTER
from fk import M, UP, Vector, lerp, linspace, rad
from kit import smooth, smoother
from power import through

IDS = ["cassette", "vhs"]
SHOTS = {}
TAU = math.tau


def ribbon(v, pts, w, mat, box, up=UP, step=0.35, turn=lambda s: 0.0):
    """Magnetic tape: a strip w wide through the points, both sides. turn(share of the way) leans it, degrees (0 = on edge, 90 = flat)."""
    P = through(pts, step)
    n = len(P)
    q = []
    s = 0.0
    for i, p in enumerate(P):
        t = (P[min(n - 1, i + 1)] - P[max(0, i - 1)]).normalized()
        b = t.cross(up)
        b = b.normalized() if b.length > 1e-4 else Vector((1, 0, 0))
        a = rad(turn(i / (n - 1)))
        d = (b.cross(t) * math.cos(a) + b * math.sin(a)) * w / 2
        s += (p - P[i - 1]).length if i else 0.0
        q.append((p - d, p + d, s))
    with v.part():
        for (a, b, s0), (c, d, s1) in zip(q, q[1:]):
            uv = [bits.place(box, 0.1 + 0.8 * bits.fold(k / 1.6), h) for k, h in ((s0, 0.10), (s1, 0.10), (s1, 0.45), (s0, 0.45))]
            v.face([a, c, d, b], mat, uv, smooth=True)
            v.face([b, d, c, a], mat, uv[::-1], smooth=True)
    return P


def reel(v, at, r, R, mat, dark):
    """What one sees through the hole of a hub: six teeth."""
    with v.at(*at):
        n = 24
        v.lathe([(r, 0.0), (r, -0.30)], n, mat, wear=0.0, dirt=0.7)
        v.face([(r * math.cos(TAU * i / n), r * math.sin(TAU * i / n), -0.30) for i in range(n)], dark, out=UP, dirt=0.0)
        v.lathe([(R, 0.012), (r, 0.012)], n, mat, wear=0.3)
        for i in range(6):
            with v.at(rz=60 * i + 14):
                v.box(0.13, 0.09, 0.2, (r - 0.05, 0, -0.13), mat, faces="xXyYZ", wear=0.6)


# ---------------------------------------------------------------- cassette

def cassette(p):
    """MURMUR C 90, side B. The receipt for its glue lies against it."""
    v, c = p.v, p.c
    BK, G2, LT, CL = M("black"), M("goods2"), M("litter"), M("clip")
    W, D, H = 6.43, 4.08, 0.77
    y0, y1 = -0.4, -0.4 + D
    O = kit.rrect(-W / 2, y0, W / 2, y1, 0.16, 2)
    HX, HY = 1.36, y0 + 2.30          # hubs
    holes = [kit.circle(0.33, 20, sg * HX, HY) for sg in (-1, 1)]
    win = kit.rrect(-0.80, HY - 0.32, 0.80, HY + 0.32, 0.10, 2)
    fk.tablet(v, O, 0.02, H, r=0.07, rb=0.07, seg=2, mat=BK, holes=holes + [win], edge=1.6)
    fk.tablet(c, O, 0.0, H, r=0.07, rb=0.0, seg=1, edge=3.0)
    fk.tablet(v, kit.offset(O, -0.01), H * 0.47, H * 0.53, r=0.0, rb=0.0, mat=CL, faces="s", dirt=0.4, wear=0.0)
    # the label is cut out round the hubs and the window
    lb = GOODS2["cassette"]
    LW, LH, ly = 5.7, 2.6, y0 + 2.42
    lab = kit.rrect(-LW / 2, ly - LH / 2, LW / 2, ly + LH / 2, 0.18, 2)
    cut = [kit.rrect(-HX - 0.52, HY - 0.50, HX + 0.52, HY + 0.50, 0.48, 5)]
    v.region(kit.dens(lab, 1.2), cut, G2, None, z=H + 0.012, uv=lambda x, y: atlas.uv(lerp(lb[0] + 2, lb[2] - 2, (x + LW / 2) / LW), lerp(lb[3] - 2, lb[1] + 2, (y - ly + LH / 2) / LH)))
    for sg in (-1, 1):
        reel(v, (sg * HX, HY, H), 0.33, 0.45, CL, BK)
    # window: what is left on the reels
    with v.part():
        z = H - 0.12
        v.face([(-0.8, HY - 0.32, z), (0.8, HY - 0.32, z), (0.8, HY + 0.32, z), (-0.8, HY + 0.32, z)], CL, out=UP, dirt=0.35)
        for a, b in zip(win, win[1:] + win[:1]):
            v.face([(*a, H), (*b, H), (*b, z), (*a, z)], BK, out=(-(a[0] + b[0]), HY * 2 - a[1] - b[1], 0), dirt=0.4)
        for sg, r in ((-1, 1.28), (1, 0.92)):          # dark packs of tape
            q = [(sg * HX + r * math.cos(t), HY + r * math.sin(t)) for t in linspace(0, TAU, 49)[:-1]]
            q = [k for k in q if abs(k[0]) < 0.8 and abs(k[1] - HY) < 0.32]
            q.sort(key=lambda k: k[1])
            e = [(sg * 0.8, HY + 0.32), (sg * 0.8, HY - 0.32)]
            top = lambda s: (sg * HX - sg * math.sqrt(max(0, r * r - 0.32 ** 2)), HY + s * 0.32)          # noqa: E731
            q = [top(-1)] + q + [top(1)] + e
            v.face([(x, y, z + 0.015) for x, y in q], BK, out=UP, dirt=0.15)
    # thicker part over the head, holes, screws
    head = [(-2.1, y0 + 0.03), (2.1, y0 + 0.03), (1.92, y0 + 0.92), (-1.92, y0 + 0.92)]
    for g in (v,):
        fk.tablet(g, head, H - 0.02, H + 0.085, r=0.03, rb=0.0, seg=1, mat=BK, edge=3.0, faces="ts")
    for x, y in ((-1.35, y0 + 0.34), (1.35, y0 + 0.34), (-0.55, y0 + 0.28), (0.55, y0 + 0.28)):
        v.face([(x + 0.14 * math.cos(TAU * i / 12), y + 0.14 * math.sin(TAU * i / 12), H + 0.09) for i in range(12)], BK, out=UP, dirt=0.0)
    for x, y in ((-W / 2 + 0.32, y0 + 0.32), (W / 2 - 0.32, y0 + 0.32), (-W / 2 + 0.32, y1 - 0.24), (W / 2 - 0.32, y1 - 0.24), (0.0, y0 + 0.58)):
        z = H + (0.085 if abs(x) < 1 else 0.0)
        fk.screw(v, (x, y, z), 0.14, 0.04, CL, 33 * x + 20 * y, True)
    # tape: it has been eaten and pulled out again
    r = v.rng
    B = LITTER["tea"]
    side = Vector((W / 2 - 1.2, y1 + 0.02, 0.40))

    def tangle(c0, R, turns, h, s):
        q = kit.random.Random(s)
        out = []
        a, w = q.uniform(0, TAU), bits.wavy(s, 1, 2, 3)
        n = int(turns * 9)
        for i in range(n):          # loops that wander: a small circle carried round a larger one
            t = TAU * i / 9
            k = R * (0.42 + 0.20 * math.sin(i * 0.61 + s))
            m = a + TAU * i / n * 1.3
            x, y = R * 0.45 * math.cos(m) + k * math.cos(t), R * 0.45 * math.sin(m) + k * math.sin(t)
            out.append(Vector((c0[0] + x, c0[1] + y * 0.85, 0.13 + h * (0.5 + 0.5 * math.sin(i * 0.83 + s)) * max(0.15, 1 - math.hypot(x, y) / R * 0.8) + 0.05 * w(t))))
        return out
    T = tangle((1.9, y1 + 2.0), 1.7, 5.4, 1.0, 5)
    ribbon(v, [side, side + Vector((0.0, 0.5, 0.05)), side + Vector((0.5, 1.0, 0.3))] + T + [Vector((-0.9, y1 + 2.6, 0.13)), Vector((-2.4, y1 + 1.7, 0.13)), Vector((-3.6, y1 + 2.3, 0.13)), Vector((-4.7, y1 + 1.2, 0.05)), Vector((-4.9, y1 - 0.9, 0.03))], 0.24, LT, B, step=0.24, turn=lambda s: 90 * smooth(0.90, 1.0, s) + 38 * math.sin(s * 23) * smooth(0.9, 0.8, s))
    T = tangle((1.6, y1 + 1.8), 1.45, 3.4, 0.75, 9)
    ribbon(v, T + [Vector((4.0, y1 + 1.4, 0.13)), Vector((4.9, y1 + 0.2, 0.13)), Vector((4.2, y1 - 1.6, 0.13)), Vector((W / 2 + 0.3, y1 - 2.9, 0.13))], 0.24, LT, B, step=0.24, turn=lambda s: 34 * math.sin(s * 17))
    # receipt: from the floor over the edge
    rw, rl = 3.6, 6.3
    HH = H + 0.085
    ln = lines.s_curve(HH + 0.025, 6.0, 5.0, 0.35, 0.3, total=5.1)
    ya = y0 + 0.62 - ln.end[1]
    turn = -0.13

    def paper(u, s, k=1.0):
        """u across, s along from its foot."""
        x = u * rw / 2
        y, z, _ = ln.at(min(s, ln.S))
        y += max(0.0, s - ln.S)
        z -= 0.075 * smooth(ln.S + 0.42, ln.S + 1.15, s)
        curl = k * (0.30 * smooth(0.55, 0.0, s) * (0.4 + 0.6 * smooth(-1, 1, u)) + 0.07 * smooth(0.6, 1.0, abs(u)) + 0.25 * smooth(rl - 0.9, rl, s) * smooth(0.2, -1, u))
        wave = k * 0.02 * math.sin(s * 2.3 + u * 1.7)
        X, Y = x - 0.5, ya + y
        return Vector((X * math.cos(turn) - (Y - y0) * math.sin(turn) + 0.0, y0 + X * math.sin(turn) + (Y - y0) * math.cos(turn), z + 0.02 + max(0.0, curl + wave)))
    bx = LITTER["receipt"]
    fk.sheet(v, paper, linspace(-1, 1, 9), linspace(0, rl, 22), LT, lambda u, s: bits.place(bx, (u + 1) / 2, s / rl), 0.025, under=LT, underuv=lambda u, s: bits.place(LITTER["puzzle_back"], (u + 1) / 2, s / rl))
    e = [0.0] + kit.cuts(0, ln.S, 0.7)[1:] + [ln.S + 0.42, ln.S + 0.8, ln.S + 1.15]
    fk.lump(c, lambda u, s: (lambda q, k: Vector((q.x, q.y, (q.z - 0.02) * k)))(paper(u * 1.25, s, 0.0), smoother((1.0 - abs(u)) / 0.2)), [-1, -0.93, -0.87, -0.8, -0.4, 0, 0.4, 0.8, 0.87, 0.93, 1], e, z0=-0.06)
    fk.shade(v, [(-2.6, y0 + 3.0, H), (2.4, y0 + 1.2, H)], 0.3, 1.0)


# ---------------------------------------------------------------- video

def vhs(p):
    """VIGIL E 180. The wedding is under the snooker."""
    v, c = p.v, p.c
    BK, G2, LT, CD, CL = M("black"), M("goods2"), M("litter"), M("card"), M("clip")
    W, D, H = 11.97, 6.59, 1.60
    y0 = -0.6
    y1 = y0 + D
    O = kit.rrect(-W / 2, y0, W / 2, y1, 0.14, 2)
    WY = y0 + 3.55
    wins = [kit.rrect(sg * 3.95 - 1.15, WY - 1.35, sg * 3.95 + 1.15, WY + 1.35, 0.14, 2) for sg in (-1, 1)]
    fk.tablet(v, O, 0.03, H, r=0.08, rb=0.08, seg=2, mat=BK, holes=wins, edge=2.2)
    fk.tablet(c, O, 0.0, H, r=0.08, rb=0.0, seg=1, edge=4.0)
    fk.tablet(v, kit.offset(O, -0.012), 0.74, 0.80, r=0.0, rb=0.0, mat=CL, faces="s", dirt=0.15, wear=0.0)
    # windows with a reel under each: most of it on the left
    for w, sg in zip(wins, (-1, 1)):
        z = H - 0.22
        with v.part():
            for a, b in zip(w, w[1:] + w[:1]):
                v.face([(*a, H), (*b, H), (*b, z), (*a, z)], BK, out=(sg * 3.95 - (a[0] + b[0]) / 2, WY - (a[1] + b[1]) / 2, 0), dirt=0.5)
            v.face([(*a, z) for a in w], BK, out=UP, dirt=0.1)
            # white hub with teeth, edge of the reel
            for (r0, r1, d) in ((0.42, 0.88, 0.85), (2.05 if sg < 0 else 1.18, 2.12 if sg < 0 else 1.24, 0.6)):
                n = 40
                for i in range(n):
                    a, b = TAU * i / n, TAU * (i + 1) / n
                    q = [(sg * 3.95 + k * math.cos(t), WY + k * math.sin(t)) for k, t in ((r0, a), (r1, a), (r1, b), (r0, b))]
                    if all(abs(x - sg * 3.95) <= 1.15 and abs(y - WY) <= 1.35 for x, y in q):
                        v.face([(x, y, z + 0.02) for x, y in q], CL, out=UP, dirt=d)
        for i in range(6):
            with v.at(sg * 3.95, WY, z, rz=60 * i + 10 * sg):
                v.box(0.20, 0.12, 0.10, (0.40, 0, 0.05), CL, faces="xXyYZ", dirt=0.8)
    # labels
    with v.at(0, WY + 0.05, H):
        fk.patch(v, G2, GOODS2["video"], 5.0, 3.1, 0.02, 6, 2, bend=lambda x, y: 0.01 + 0.30 * smooth(1.6, 2.5, x) * smooth(0.3, -1.5, y))
    with v.at(m=kit.Matrix.Translation((0, y1, H / 2)) @ kit.frame((0, 1, 0))):
        fk.patch(v, G2, GOODS2["video_side"], 9.4, 1.25, 0.02, 1, 1, bend=lambda x, y: 0.02)
    # grip ribs, arrow, screws, flap
    for sg in (-1, 1):
        for i in range(5):
            v.box(0.10, 1.9, 0.06, (sg * (W / 2 - 0.30 - 0.18 * i), WY, H + 0.02), BK, faces="xXyYZ", wear=0.8)
    v.box(W - 0.7, 0.04, 0.02, (0, y0 + 0.92, H + 0.005), CL, faces="xXyYZ", dirt=0.2)
    with v.at(0, y0 + 0.55, H + 0.004):
        v.face([(-0.22, -0.12, 0), (0.22, -0.12, 0), (0.0, 0.2, 0)][::1], CL, out=UP, dirt=0.7)
    # sleeve: torn open, one side of it lies over the edge
    LW, L = 6.4, 11.4
    ln = lines.s_curve(H + 0.05, 7.0, 6.0, 0.4, 0.4, total=7.9)
    ya = y0 + 1.15 - ln.end[1]
    r0 = kit.random.Random(4)
    jag = [0.30 * kit.fbm((i * 0.8, 3, 0), 1.0, 2, 4) + r0.uniform(-0.06, 0.06) for i in range(25)]
    tilt = 0.10

    def card(u, s, k=1.0):
        i = min(24, max(0, round((u + 1) * 12)))
        s1 = s + k * (jag[i] * smooth(0.6, 0.0, s))
        y, z, _ = ln.at(max(0.0, min(s1, ln.S)))
        y += min(0.0, s1) + max(0.0, s1 - ln.S)
        x = u * LW / 2
        sag = k * (0.05 * math.sin(s * 0.9 + u) * smooth(ln.S, ln.S - 1, s) + 0.18 * smooth(0.75, 1.0, abs(u)) * smooth(1.0, 2.5, s) * smooth(ln.S + 1, ln.S - 1, s))
        X, Y = x + 0.6, ya + y - y0
        return Vector((X * math.cos(tilt) - Y * math.sin(tilt), y0 + X * math.sin(tilt) + Y * math.cos(tilt), z + 0.035 + max(0.0, sag)))
    us = linspace(-1, 1, 25)
    ss = kit.cuts(0, ln.S + 1.2, 0.5)
    fk.sheet(v, card, us, ss, CD, lambda u, s: (u * LW / 2 + 5, s + 2), 0.05, under=CD, underuv=lambda u, s: (u * LW / 2 + 5, s + 2), wear=0.7)
    assert L
    # its other side, still joined along one edge, lies on the floor
    e = [card(1, s) for s in ss if s < 6.4]

    def wing(w, j):
        a = e[j]
        d = Vector((math.cos(tilt - 0.25), math.sin(tilt - 0.25), 0))
        q = a + d * w
        q.z = lerp(a.z, 0.05, smooth(0.0, 1.6, w)) if w < 1.6 else 0.05 + 0.03 * math.sin(w * 1.7 + j) + 0.22 * smooth(2.6, 3.4, w) * smooth(5, 11, j)
        return Vector((q.x, q.y, max(0.045, q.z)))
    fk.sheet(v, lambda w, j: wing(w, int(round(j))), [0.0, 0.3, 0.7, 1.2, 1.7, 2.3, 2.9, 3.4], list(range(len(e))), CD, lambda w, j: (w + 1, j * 0.5 + 4), 0.05, under=CD, underuv=lambda w, j: (w + 1, j * 0.5 + 4), wear=0.7)
    ks = [0.0] + kit.cuts(0, ln.S, 0.8)[1:] + [ln.S + 0.8]
    fk.lump(c, lambda u, s: (lambda q, k: Vector((q.x, q.y, (q.z - 0.03) * k)))(card(u * 1.22, s, 0.0), smoother((1.0 - abs(u)) / 0.18)), [-1, -0.94, -0.88, -0.82, -0.4, 0, 0.4, 0.82, 0.88, 0.94, 1], ks, z0=-0.06)
    # a loop of tape out of the flap at the side
    ribbon(v, [Vector((-3.6, y0 + 0.1, 0.8)), Vector((-3.7, y0 - 0.5, 0.75)), Vector((-4.6, y0 - 1.7, 0.42)), Vector((-6.2, y0 - 1.9, 0.42)), Vector((-6.9, y0 - 0.6, 0.42)), Vector((-6.3, y0 + 0.4, 0.42)), Vector((-7.3, y0 + 1.6, 0.42)), Vector((-8.2, y0 + 0.5, 0.42))], 0.80, LT, LITTER["tea"], step=0.4)
    fk.shade(v, [(-4.0, y0 + 1.0, H), (4.8, y1 - 0.6, H), (1.0, y0 + 0.6, H)], 0.3, 1.2)


def BUILD(sid):
    p = fk.Piece(sid, seed=690 + IDS.index(sid), reach=2.5)
    {"cassette": cassette, "vhs": vhs}[sid](p)
    return p
