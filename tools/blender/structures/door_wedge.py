"""Door stop: a wedge that somebody sawed off something, with a string to hang it up by. A jump, and a cheap one."""
import math

import a51
import kit
import under as u
from kit import Vector, lerp, rad

IDS = ["door_wedge"]
HW, LONG, HIGH, ANG, FOOT = 3.5, 14.6, 3.6, 15.5, 12.0          # half its width, length, height, slope, radius at its thin end
HOLE = (5.35, 1.75, 0.46)                                       # for the string: y, z, radius


def line():
    a = rad(ANG)
    run = (HIGH - FOOT * (1 - math.cos(a))) / math.sin(a)
    L = a51.curve([("a", FOOT, ANG), ("l", run)], deg=3.2, step=1.35)
    k = L[-1][0] / 2
    return [(p[0] - k, *p[1:]) for p in L]


def BUILD(i):
    s = u.Thing(i, 78)
    g, c = s.v, s.c
    L = a51.dipped(line())
    end = L[-1]
    e = 0.10                                                    # its edges are a little worn, the lip least
    n = Vector((0, -math.sin(rad(ANG)), math.cos(rad(ANG))))
    xs = [-HW + e] + [x for x in u.columns(-HW + e, HW - e, "raw")[1:-1]] + [HW - e]
    u.boards(g, [[Vector((x, p[0], p[1])) for x in xs] for p in L], "raw", 3.0, wear=0.5)
    W = u.wide("side")
    for sg in (-1, 1):
        for p, q in zip(L, L[1:]):
            if q[1] < 0.02:
                continue
            a, b = max(p[1], 0.0), max(q[1], 0.0)
            A, B = (sg * HW, p[0], max(a - e, -0.02)), (sg * HW, q[0], max(b - e, -0.02))
            g.face([(sg * (HW - e), p[0], p[1]), (sg * (HW - e), q[0], q[1]), B, A], "floor_wood", [u.wood("side", p[3], 0.0), u.wood("side", q[3], 0.0), u.wood("side", q[3], 0.14), u.wood("side", p[3], 0.14)],
                   out=(sg, 0, 1), wear=1.0, smooth=True)
            cuts = lambda h: [h * k / 2 for k in range(3)]      # downwards: twice across the band, there and back
            za, zb = cuts(A[2] + 0.02), cuts(B[2] + 0.02)
            for k in range(2):
                v = lambda h, k: 0.14 + u.fold(k / 2 * 2) * min(W - 0.16, h / 2)
                f = [(sg * HW, p[0], A[2] - za[k]), (sg * HW, q[0], B[2] - zb[k]), (sg * HW, q[0], B[2] - zb[k + 1]), (sg * HW, p[0], A[2] - za[k + 1])]
                if za[2] < 0.03:
                    f = f[:3]
                w = [u.wood("side", p[3] + sg, v(za[2], k)), u.wood("side", q[3] + sg, v(zb[2], k)), u.wood("side", q[3] + sg, v(zb[2], k + 1)), u.wood("side", p[3] + sg, v(za[2], k + 1))][:len(f)]
                g.face(f, "floor_wood", w, out=(sg, 0, 0), smooth=True, wear=0.1, dirt=0.95)
        # the hole for its string
        with g.at(m=u.on((sg * (HW + 0.012), HOLE[0], HOLE[1]), (sg, 0, 0))):
            ring = [(math.cos(math.tau * k / 10), math.sin(math.tau * k / 10)) for k in range(10)]
            g.face([(x * HOLE[2], y * HOLE[2], 0.0) for x, y in ring], "room_black", out=(0, 0, 1))
    with g.at(m=u.on((0, end[0], 0), (0, 1, 0))):               # the sawn end
        k, h = 0.06, end[1]
        u.sawn(g, [(-HW, 0.0), (HW, 0.0), (HW, h - e), (HW - e, h - k), (-HW + e, h - k), (-HW, h - e)], 0.0, 1, off=6.0, wear=0.5)
    g.face([(-HW + e, end[0], h), (HW - e, end[0], h), (HW - e, end[0], h - k), (-HW + e, end[0], h - k)], "floor_wood", [u.wood("raw", x, y) for x, y in ((0, 0), (3, 0), (3, 0.1), (0, 0.1))], out=(0, 1, 0), wear=1.0)
    for y, a, b in ((-2.6, 0.55, 0.85), (-0.9, 0.35, 0.5), (3.9, 0.4, 0.35)):       # where doors have been
        g.stain((0.4, y, a51.height_at(L, y)), (4.6, a, 1.0), b)
    g.stain((0, -6.9, 0), (6.0, 1.6, 1.0), 0.6)
    y = 1.3
    u.label(g, "wedge_price", 4.3, (0.55, y, a51.height_at(L, y)), n, up=(0, math.cos(rad(ANG)), math.sin(rad(ANG))), roll=11.0, lift=0.02)
    # the string
    r = 0.15
    hy, hz, hr = HOLE
    P = [(-HW + 0.5, hy, hz), (-HW - 0.35, hy + 0.05, hz - 0.05), (-HW - 0.95, hy + 0.8, 0.75), (-HW - 0.9, hy + 2.3, r), (-HW + 0.6, hy + 4.4, r), (-0.7, hy + 5.4, r), (0.5, hy + 5.35, 0.42)]
    Q = [(HW - 0.5, hy, hz), (HW + 0.35, hy + 0.08, hz - 0.08), (HW + 0.9, hy + 1.1, 0.6), (HW + 0.6, hy + 2.9, r), (HW - 0.5, hy + 4.6, r), (1.6, hy + 5.1, r), (0.6, hy + 5.3, 0.42)]
    for q in (P, Q):
        u.flex(g, q, r, "under_cord", 5, 3)
    g.ball(0.42, (0.55, hy + 5.35, 0.36), 7, 5, "under_cord", sz=0.8)
    for a, b in (((1.2, hy + 6.0, 0.22), (1.5, hy + 6.7, r)), ((0.0, hy + 6.1, 0.3), (-0.5, hy + 6.6, r))):
        u.flex(g, [(0.55, hy + 5.4, 0.4), a, b], r * 0.9, "under_cord", 5, 2)
    a51.body(c, [[Vector((x, p[0], p[1])) for x in (-HW, HW)] for p in L], [[Vector((x, p[0], -0.35)) for x in (-HW, HW)] for p in L])
    for v in (15, 20, 32, 55):
        up, on = v * math.sin(rad(ANG)), v * math.cos(rad(ANG))
        t = (up + math.sqrt(up * up + 44 * HIGH)) / 22
        print("RIDE %d m/s: lands at y %.0f" % (v, end[0] + on * t))
    return s


SHOTS = {"door_wedge": dict(shop=True, sun=(-150, 40), views=[(205, 20, 27, (0, 1.5, 1.2), 32), (48, 16, 25, (0, 2.5, 1.0), 32)],
                            cars=lambda: [(-1.9, -3.4, a51.height_at(line(), -3.4), 0, ANG), (0.6, 13.5, 6.0, 0, 6.0)])}
