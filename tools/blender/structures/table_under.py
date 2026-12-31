"""Dale's table from below. Ways up: the cat ramp onto the bar between its legs, 72 m straight on and off its end; next to it a plank that
throws into a hammock of cables, and the hammock throws out under the far edge of the table."""
import math

import a51
import kit
import under as u
from kit import Vector, lerp, rad

IDS = ["table_under"]
LX, LY, HALF = 22.0, 36.0, 1.92             # legs
TOP0, TOP1, TX, TY = 34.6, 36.5, 25.6, 40.0
BAR, BW, BT = 9.6, 5.1, 1.6                 # height, width and thickness of the bars
OUT_ = LY + BW / 2                          # outer edge of the bars at both ends
CAT = [("a", 12.0, 19.5), ("l", (BAR - 59.0 * (1 - math.cos(rad(19.5)))) / math.sin(rad(19.5))), ("a", 47.0, -19.5)]
PX, PW, PT = 9.6, 3.2, 1.1                  # plank and hammock: middle, half the plank's width, its thickness
HA, HB, Z0, Z1, SAG, HW = -13.2, 31.0, 15.9, 18.4, 3.6, 5.3         # hammock: from, to, heights there, sag, half its width


def cat_line():
    L = a51.curve(CAT, deg=3.0, step=2.4)
    U = L[-1][0]
    return [(p[0] - OUT_ - U, *p[1:]) for p in L]


def plank_line():
    """Over the outer edge of the bar with its underside on it, then bent down so that cars do not fly over the hammock."""
    t = math.tan(rad(17.0))
    toe = -OUT_ - (10.8 / t + 14.0 * math.tan(rad(8.5)))
    crest = 47.0 * (math.sin(rad(17.0)) - math.sin(rad(5.0)))
    run = (HA - 0.8 - crest) - (toe + 14.0 * math.sin(rad(17.0)))
    return [(p[0] + toe, *p[1:]) for p in a51.curve([("a", 14.0, 17.0), ("l", run / math.cos(rad(17.0))), ("a", 47.0, -12.0)], deg=3.0, step=2.6)]


def hammock(t, w):
    """Point of the hammock: t along it, w = -1..1 across."""
    e = kit.smooth(0.0, 0.24, t) * kit.smooth(1.0, 0.76, t)
    return Vector((PX + w * HW * (1 - 0.06 * e), lerp(HA, HB, t), lerp(Z0, Z1, t) - 4 * SAG * t * (1 - t) + 2.2 * e * w * w))


def ride_report():
    """Where cars land that leave the plank at some speeds, how hard, and what the end of the hammock does with them."""
    L = plank_line()
    y0, z0, a = L[-1][:3]
    for v in (12, 20, 26, 32, 40, 55):
        y, z, vy, vz = y0, z0, v * math.cos(a), v * math.sin(a)
        while y < HB:
            y += vy * 0.004
            z += vz * 0.004
            vz -= 22 * 0.004
            t = (y - HA) / (HB - HA)
            if t >= 0 and z <= hammock(t, 0).z:
                s = hammock(min(1, t + 0.01), 0) - hammock(t, 0)
                print("RIDE plank at %d m/s lands at y %.1f, %.0f degrees against the cloth" % (v, y, math.degrees(math.atan2(s.z, s.y) - math.atan2(vz, vy))))
                break
        else:
            print("RIDE plank at %d m/s flies over the hammock, %.1f high under the far apron" % (v, z))
    d = hammock(1.0, 0) - hammock(0.985, 0)
    a = math.atan2(d.z, d.y)
    for v in (20, 28, 32):
        vz = v * math.sin(a)
        t = (vz + math.sqrt(vz * vz + 44 * Z1)) / 22
        print("RIDE hammock throws at %.0f degrees, %d m/s: top %.1f, lands %.0f m behind the table" % (math.degrees(a), v, Z1 + vz * vz / 44, HB + v * math.cos(a) * t - TY))


def table(s):
    g = s.v
    for i, (x, y) in enumerate(((-LX, -LY), (LX, -LY), (LX, LY), (-LX, LY))):
        u.post(g, (x, y), [(0.0, 1.62), (0.35, 1.80), (1.5, HALF), (5.7, HALF), (6.3, 2.02), (7.0, 2.86), (7.5, 2.95), (11.2, 2.95), (11.7, 2.86), (12.3, 2.10), (12.9, HALF), (TOP0, HALF)], off=3.7 * i, caps=(False, False), kr=1, step=8.0)
        u.post(s.c, (x, y), [(-0.1, HALF), (6.2, HALF), (7.2, 2.95), (11.5, 2.95), (12.6, HALF), (TOP0 + 0.5, HALF)])
    for y in (-LY, LY):
        u.timber(g, (-LX + 2.6, y, BAR - BT / 2), (LX - 2.6, y, BAR - BT / 2), BW, BT, band="side", ends=(False, False), r=0.28, kr=1, step=6.0)
        s.c.box(2 * LX - 4, BW, BT, (0, y, BAR - BT / 2))
    e = LY - BW / 2
    u.timber(g, (0, -e - 0.2, BAR - BT / 2), (0, e + 0.2, BAR - BT / 2), BW, BT, band="side", ends=(False, False), r=0.28, kr=1, step=6.0)
    s.c.box(BW, 2 * e + 0.4, BT, (0, 0, BAR - BT / 2))
    for x, y in ((0, -e), (0, e)):                                      # a plate and four screws hold each end of the long bar
        g.box(3.6, 3.4, 0.10, (x, y, BAR + 0.05), "floor_steel", c=0.05)
        for dx in (-1.2, 1.2):
            for dy in (-1.05, 1.05):
                u.screw(g, (x + dx, y + dy, BAR + 0.1), (0, 0, 1), 0.3)
    # the frame under the top
    for sg in (-1, 1):
        u.timber(g, (-LX + 1.7, sg * LY, 31.3), (LX - 1.7, sg * LY, 31.3), 1.7, 6.6, band="side", ends=(False, False), r=0.25, kr=1, step=7.0, skip="t")
        u.timber(g, (sg * LX, -LY + 1.7, 31.3), (sg * LX, LY - 1.7, 31.3), 1.7, 6.6, band="side", ends=(False, False), r=0.25, kr=1, step=7.0, skip="t")
        u.timber(g, (-LX + 1.7, sg * (LY + 0.95), 28.9), (LX - 1.7, sg * (LY + 0.95), 28.9), 0.5, 0.55, band="side", ends=(False, False), r=0.2, kr=1, step=20.0)
        u.timber(g, (sg * (LX + 0.95), -LY + 1.7, 28.9), (sg * (LX + 0.95), LY - 1.7, 28.9), 0.5, 0.55, band="side", ends=(False, False), r=0.2, kr=1, step=20.0)
        s.c.box(2 * LX - 3.4, 1.7, 6.6, (0, sg * LY, 31.3))
        s.c.box(1.7, 2 * LY - 3.4, 6.6, (sg * LX, 0, 31.3))
        u.timber(g, (-LX + 0.85, sg * 13.0, TOP0 - 0.6), (LX - 0.85, sg * 13.0, TOP0 - 0.6), 2.3, 1.2, band="raw", ends=(False, False), r=0.12, kr=1, step=6.0)
        for x in (-16.4, -5.2, 5.2, 16.4):
            u.screw(g, (x, sg * 13.0 + 0.3, TOP0 - 1.2), (0, 0, -1), 0.34)
        for sx in (-1, 1):                                              # braces across the corners
            a, b = Vector((sx * (LX - 6.6), sg * (LY - 0.9), 32.2)), Vector((sx * (LX - 0.9), sg * (LY - 6.6), 32.2))
            u.timber(g, a, b, 1.1, 3.8, band="raw", r=0.1, kr=1, step=6.0)
            u.screw(g, (a + b) / 2 + Vector((-sx, -sg, 0)).normalized() * 0.55 + Vector((0, 0, 0.8)), (-sx, -sg, 0), 0.4)
            u.screw(g, (a + b) / 2 + Vector((-sx, -sg, 0)).normalized() * 0.55 - Vector((0, 0, 0.8)), (-sx, -sg, 0), 0.4)
    # the top: old varnish above and round the edge, bare boards below
    u.timber(g, (0, -TY, (TOP0 + TOP1) / 2), (0, TY, (TOP0 + TOP1) / 2), 2 * TX, TOP1 - TOP0, band="side", bands={"t": "face"}, r=0.7, step=14.0)
    s.c.box(2 * TX, 2 * TY, TOP1 - TOP0, (0, 0, (TOP0 + TOP1) / 2))
    n = 8
    for i in range(n):
        a, b = -TX + 0.6 + (2 * TX - 1.2) * i / n, -TX + 0.6 + (2 * TX - 1.2) * (i + 1) / n
        X = [a, a + 0.16, (a + b) / 2, b - 0.16, b]
        P = [[(x, y, TOP0 - (0.0 if k in (0, 4) else 0.14)) for k, x in enumerate(X)] for y in kit.linspace(-TY + 0.6, TY - 0.6, 10)]
        with g.part():
            u.boards(g, P, "raw", 5.3 * i, 1, flip=True, wear=0.0, W=b - a)


def drawer(s):
    """In the front apron, with a round knob; the price tag hangs from it (node "tag", turns about the knob)."""
    g = s.v
    x, y = -8.5, -LY - 0.85
    g.box(18.6, 0.06, 5.0, (x, y - 0.02, 31.4), "iron_dark", dirt=0.3)
    u.timber(g, (x - 9.1, y - 0.16, 31.4), (x + 9.1, y - 0.16, 31.4), 0.7, 4.6, band="side", r=0.22, kr=1, step=7.0)
    knob = [(0.30, 0.0), (0.34, 0.35), (0.62, 0.62), (0.95, 0.95), (1.02, 1.25), (0.86, 1.52), (0.45, 1.68), (0.004, 1.72)]
    u.turned(g, (x, y - 0.5, 31.4), (x, y - 2.2, 31.4), knob, 14)
    k = Vector((x, y - 0.92, 31.0))
    t = s.joint("tag", k, hide=(x, y + 0.6, 31.4))
    t.tube([k + Vector((0.55 * math.sin(rad(a)), 0.0, 0.42 + 0.55 * math.cos(rad(a)))) for a in range(0, 360, 45)], 0.07, 4, "room_tape", closed=True)
    hole = Vector((x + 0.1, y - 1.15, 25.0))
    for d in (-0.16, 0.16):
        t.tube([k + Vector((d, -0.05, -0.1)), k.lerp(hole, 0.55) + Vector((d * 2.2, 0, 0)), hole + Vector((d * 0.4, 0, 0))], 0.06, 4, "room_tape", caps=False)
    sheet, _, asp = a51.shape("tag_front")
    w = 6.4
    c = hole - Vector((0, 0, w / asp * (0.5 - 74 / 666)))
    u.label(t, "tag_front", w, c - Vector((0, 0.03, 0)), (0, -1, 0), roll=3.0, lift=0.03)
    u.label(t, "tag_back", w, c + Vector((0, 0.03, 0)), (0, 1, 0), roll=-3.0, lift=0.03)


def ways_up(s):
    g = s.v
    # cat ramp: a sheet of plywood, a carpet nailed to it, over the joint and onto the bar
    L = a51.dipped(cat_line())
    X = [-5.6, -3.3, -2.8, 0.0, 2.8, 3.3, 5.6]
    pt = lambda x, p, d=0.0: Vector((x, p[0] + math.sin(p[2]) * d, max(p[1] - math.cos(p[2]) * d, -0.35) if d else p[1]))
    P = [[pt(x, p) for x in X] for p in L]
    a51.body(s.c, [[pt(x, p) for x in (-5.6, 5.6)] for p in L], [[pt(x, p, 0.55) for x in (-5.6, 5.6)] for p in L])
    a51.body(g, P, [[pt(x, p, 0.55) for x in X] for p in L], mat="under_ply", swap=False, wear=lambda i, j: 0.8 if j in (0, 6) else 0.0, side_wear=0.9)
    flat = [(-LY - 0.6, BAR), (-LY + 0.75, BAR)]
    sk = a51.Skin(P + [[Vector((x, y, z)) for x in X] for y, z in flat], flip=True)
    row = lambda d: next(i + (d - p[3]) / (q[3] - p[3]) for i, (p, q) in enumerate(zip(L, L[1:])) if q[3] >= d)
    a, b = row(3.4), len(L) + 1
    u.rug(g, sk, a, b, 2 - 0.02, 4 + 0.02)
    tapes = [u.tape_on(g, sk, L, X, "cat_ramp", 8.2, 9.4), u.tape_on(g, sk, L, X, "no_cat", 16.8, 8.6)]
    for i, d in enumerate(kit.linspace(4.2, L[-1][3] - 1.0, 11)):
        for j in (2.09, 3.91):
            e = d + (0.5 if j > 3 else 0.0)
            if not any(p < e < q for p, q in tapes):
                g.rivet(sk.at(row(e), j, 0.05), sk.nor(row(e), j), 0.26, 0.16, "under_brass")
    for x in (-4.4, 4.4):                                              # hooks over the bar
        g.box(0.9, 3.4, 0.07, (x, -OUT_ + 1.6, BAR + 0.035), "floor_steel", c=0.03)
        u.screw(g, (x, -OUT_ + 2.6, BAR + 0.07), (0, 0, 1), 0.26)
    # the plank, split at its foot
    u.plank(s, plank_line(), PX - PW, PX + PW, PT, band="raw", split=8.0, off=6.0, seed=4, extra=[PX - PW + 6.4 * q for q in (0.1, 0.24, 0.36, 0.5, 0.63, 0.77, 0.9)])


def cables(s):
    """The hammock: a net of flex between two pencils, a blanket in it, held by the legs and by hooks under the top."""
    g = s.v
    N = 26
    T = [i / N for i in range(N + 1)]
    W = [-1.0, -0.66, -0.33, 0.0, 0.33, 0.66, 1.0]
    P = [[hammock(t, w) for w in W] for t in T]
    a51.body(s.c, P, t=0.35, flip=True)
    up = lambda t: ((hammock(min(1, t + 0.01), 0) - hammock(max(0, t - 0.01), 0)).cross(Vector((-1, 0, 0)))).normalized()
    rope = lambda w, d, ts: [hammock(t, w) - up(t) * d for t in ts]
    colours = ["floor_clip", "floor_black", "plastic_blue", "floor_clip", "floor_black", "paint_red", "floor_clip"]
    for i, w in enumerate(kit.linspace(-0.76, 0.76, 7)):
        g.tube(rope(w, 0.15, T[::2]), 0.15, 4, colours[i], wear=0.0)
    for sg in (-1, 1):
        g.tube(rope(sg, 0.0, T[::2]), 0.27, 6, "plastic_orange", wear=0.0)
    for i in range(1, N):
        t = i / N + 0.004 * math.sin(i * 2.4)
        g.tube([hammock(t, w) - up(t) * (0.27 if abs(w) < 0.99 else 0.0) for w in (-1.0, -0.62, 0.0, 0.62, 1.0)], 0.13, 4, "floor_black" if i % 3 else "floor_clip", wear=0.0, caps=False)
    rng = kit.random.Random(5)                                          # the blanket
    A = kit.linspace(0.115, 0.875, 20)
    B = kit.linspace(-0.70, 0.70, 8)
    q = lambda i, j, d: hammock(A[i] + (0.012 * math.sin(j * 1.9) if i in (0, 19) else 0), B[j] * (1 + 0.05 * math.sin(i * 1.3) * (j in (0, 7)))) + up(A[i]) * (0.05 + 0.05 * math.sin(i * 1.7 + j * 2.2) + d)
    for d, sg in ((0.0, 1), (-0.05, -1)):
        with g.part(b=0.5):
            for i in range(len(A) - 1):
                for j in range(len(B) - 1):
                    k = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                    a51.quad(g, [q(a, b, d) for a, b in k], "under_throw", [(A[a] * (HB - HA), B[b] * HW) for a, b in k], out=up(A[i]) * sg, smooth=True, wear=0.0)
    for t, y0 in ((0.0, -1), (1.0, 1)):
        c = hammock(t, 0) - Vector((0, 0, 0.23))
        u.pencil(g, c - Vector((5.75, 0, 0)), c + Vector((5.75, 0, 0)), mat="paint_yellow" if y0 < 0 else "plastic_red")
        for sx in (-1, 1):
            e = c + Vector((sx * HW, 0, 0))
            u.coil(g, e - Vector((0.55, 0, 0)), e + Vector((0.55, 0, 0)), 0.23, 2.5, 0.17, "plastic_orange", 4, 7)
            top = Vector((e.x + sx * 0.5, y0 * (LY - 4.4) if y0 > 0 else -13.0, TOP0))
            if y0 < 0:
                top = Vector((e.x + sx * 0.4, -21.0, TOP0))
            h = u.hook(g, top, (0, 0, -1), turn=20.0 * sx)
            u.flex(g, [e, h], 0.19, "floor_black" if sx > 0 else "floor_clip")
            leg = Vector((sx * (LX - HALF - 0.1), y0 * (LY - HALF - 0.1), 19.5 + 0.8 * sx))
            u.flex(g, [e, e.lerp(leg, 0.5) - Vector((0, 0, 0.5 + 0.02 * (leg - e).length)), leg], 0.2, "plastic_orange", cuts=4)
            u.lashing(g, (sx * LX, y0 * LY), HALF, leg.z - 0.5, 3, 0.2, "plastic_orange")
    # little lamps along both sides, their flex goes to an adapter tied to a leg
    pts, nor = [], []
    for sg in (-1, 1):
        for i in range(1, 13):
            t = i / 13
            pts.append(hammock(t, sg) + Vector((sg * 0.12, 0, 0.2)))
            nor.append((sg * 0.5, 0, 1))
    a51.bulbs(g, pts, nor, 0.30)
    x, y, z = LX - HALF, LY - HALF - 0.55, 24.0
    with g.at(LX, LY - HALF, z):
        g.box(2.7, 1.5, 3.4, (0, -0.75, 0), "floor_black", c=0.2)
        g.box(2.0, 0.03, 0.9, (0, -1.51, 0.7), "room_paper")
        g.box(0.34, 0.12, 0.34, (0.7, -1.52, -0.9), "room_glow_red")
    u.lashing(g, (LX, LY), HALF, z + 0.6, 2, 0.12, "floor_clip")
    e = hammock(1.0, 1)
    u.flex(g, [e, (e.x + 3, 33.0, 19.0), (LX - 0.4, LY - HALF - 0.7, 21.0), (LX - 0.4, LY - HALF - 0.7, 22.4)], 0.14, "floor_black", 5)
    # a plug nobody needed
    e = hammock(0.30, -1)
    f = u.plug(g, kit.Matrix.Translation((e.x - 0.5, e.y, 8.2)) @ kit.mat_rot(rx=90, rz=35) @ kit.mat_rot(rz=180), "floor_clip")
    u.flex(g, [e, (e.x - 0.55, e.y, 12.6), f], 0.17, "floor_clip", 5)
    s.lamp((PX, lerp(HA, HB, 0.45), 19.0), None, "warm")
    s.lamp((LX - 0.7, LY - HALF - 2.2, z - 0.9), None, "red")


def litter(s):
    """What people leave under a table."""
    g = s.v
    dn, z = (0, 0, -1), TOP0 - 0.14
    u.label(g, "table_label", 11.0, (-9.5, 5.0, z), dn, (0, -1, 0), roll=-2.0)
    u.label(g, "no_gum", 11.5, (-9.0, -22.0, z), dn, (0, -1, 0), roll=1.5)
    u.label(g, "go_home", 17.0, (-9.0, 18.5, z), dn, (0, -1, 0), roll=-3.0)
    u.label(g, "was_here", 8.0, (6.5, 3.0, z), dn, (0, -1, 0), roll=7.0)
    spots = [(-12.2, -22.6, 1.0, 0), (-5.4, -20.8, 1.1, 1), (-8.4, -24.0, 0.85, 2), (-1.0, -28.0, 1.0, 1), (4.0, -9.0, 0.9, 0), (-16.8, -3.5, 1.05, 0), (12.6, 21.0, 1.1, 1), (17.0, -28.2, 0.9, 2), (-3.2, 27.0, 1.0, 0)]
    for i, (x, y, r, k) in enumerate(spots):
        u.gum(g, (x, y, z), dn, r, 11 + i, ("under_gum", "floor_mint", "floor_clip")[k])
    for i, (p, n, k) in enumerate((((-3.0, LY - 0.85, 30.2), (0, -1, 0), 0), ((LX - 0.85, -6.0, 31.0), (-1, 0, 0), 1), ((-LX + 0.85, 10.0, 30.0), (1, 0, 0), 0), ((-LX + HALF, -LY + 0.3, 16.4), (1, 0, 0), 0), ((LX - 0.4, -LY - HALF, 15.2), (0, -1, 0), 1))):
        u.gum(g, p, n, 0.95, 31 + i, ("under_gum", "floor_mint", "floor_clip")[k])
    u.label(g, "leg_three", 9.0, (LX, -LY - HALF, 20.6), (0, -1, 0), roll=90.0, lift=0.03)
    # beer mats under leg 3
    for i, a in enumerate((4.0, -11.0, 17.0)):
        with g.at(LX + 0.2 * i, -LY - 0.15 * i, 0.11 * i, rz=a):
            g.box(6.0, 6.0, 0.11, (0, 0, 0.055), "floor_card", wear=0.8)
    k = [(LX - 4.2, -LY - 4.2), (LX + 4.4, -LY - 4.2), (LX + 4.4, -LY + 4.2), (LX - 4.2, -LY + 4.2)]
    t = [(LX - 3.1, -LY - 3.2), (LX + 3.3, -LY - 3.2), (LX + 3.3, -LY + 3.0), (LX - 3.1, -LY + 3.0)]
    with s.c.part():
        for i in range(4):
            j = (i + 1) % 4
            s.c.face([(*k[i], -0.02), (*k[j], -0.02), (*t[j], 0.33), (*t[i], 0.33)], out=(k[i][0] + k[j][0] - 2 * LX, k[i][1] + k[j][1] + 2 * LY, 3))
        s.c.face([(*p, 0.33) for p in t], out=(0, 0, 1))
        s.c.face([(*p, -0.02) for p in k], out=(0, 0, -1))
    # clip-on lamps: one for the ways up, one for the far end
    g.box(2.4, 2.6, 1.0, (4.8, -LY - 0.2, 27.7), "floor_black", c=0.15)
    u.bell_lamp(s, (4.8, -LY - 3.6, 25.2), (0.0, -24.0, -21.0), stem=(4.8, -LY - 1.0, 27.4))
    g.box(2.4, 2.6, 1.0, (-3.0, LY + 0.2, 27.7), "floor_black", c=0.15)
    u.bell_lamp(s, (-3.0, LY - 3.4, 25.4), (4.0, -11.0, -14.0), stem=(-3.0, LY - 0.8, 27.4))


def BUILD(i):
    s = u.Thing(i, 71)
    table(s)
    if not a51.GREY:
        drawer(s)
    ways_up(s)
    cables(s)
    litter(s)
    ride_report()
    return s


def _on(line, y, x):
    """A car for the picture, standing on one of the ways up."""
    a, b = next((p, q) for p, q in zip(line, line[1:]) if q[0] >= y)
    t = (y - a[0]) / (b[0] - a[0])
    return x, y, lerp(a[1], b[1], t), 0.0, math.degrees(lerp(a[2], b[2], t))


SHOTS = {"table_under": dict(shop=True, sun=(-150, 40), views=[(196, 14, 74, (2, -30, 14), 30), (150, 5, 42, (6, -44, 12), 26)],
                             cars=lambda: [_on(cat_line(), -50, 1.0), _on(plank_line(), -34, 9.2), (9.6, 6, hammock(0.434, 0).z, 0, 0), (0.6, -12, BAR, 0), (-9, -58, 0, 12)])}
