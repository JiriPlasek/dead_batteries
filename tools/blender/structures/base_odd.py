"""The odd ones of the base. Front = +Y (the game's -Z).

quarantine_tunnel  18 m of tent, 7.6 m wide and 5.3 m high inside. Its floor is flat at both mouths; from there the corners fill up with a
                   radius of 2.6 m, so that in the middle one can drive up the wall, over the ceiling and down the other side. Milky plastic lit
                   from inside: on the outside one sees what the lamps throw on the wall
gift_shop          14 m wide. Its roof comes down to the ground at the back: foot of radius 6 m, 30 degrees, a crest, and a lip 3.7 m up over
                   the front door. The sign with the alien hangs beside it, clear of the lane
cryo_tank          loose. Kenneth
sign_<name>        fourteen boards on two posts, loose
"""
import math

import a51
import kit
from a51 import curve, flat, linspace, strip
from base_light import lamp_box
from kit import Vector, clamp, lerp, rad

# name: (picture, width, height of its lower edge, leaning over, turned round)
BOARDS = {
    "sign_not_here": ("b_not_here", 2.1, 0.75, 0, 0), "sign_incident": ("b_incident", 2.1, 0.75, 2, 0), "sign_form12b": ("b_form12b", 2.1, 0.75, 0, 0), "sign_lost": ("b_lost", 2.1, 0.75, -2, 0),
    "sign_threat": ("b_threat", 2.0, 0.75, 1, 0), "sign_photo": ("b_photo", 2.1, 0.85, -1, 0), "sign_earth": ("b_earth", 2.1, 0.85, 0, 0), "sign_classified": ("b_classified", 2.1, 0.85, 3, 0),
    "sign_queue": ("b_queue", 2.1, 0.85, 0, 0), "sign_trespass": ("b_trespass", 2.1, 0.85, -3, 0), "sign_badges": ("b_badges", 2.1, 0.85, 1, 0), "sign_lasers": ("b_lasers", 2.1, 0.85, 0, 0),
    "sign_kenneth": ("b_kenneth", 2.1, 0.85, -1, 0), "sign_crater": ("b_crater", 2.2, 0.95, 4, 0),
}
IDS = ["quarantine_tunnel", "gift_shop", "cryo_tank"] + list(BOARDS)
SHOTS = {
    "quarantine_tunnel": dict(night=True, views=[(232, 9, 27, (0, 0, 2.6), 32), (180, 6, 13.5, (0, -4, 2.3), 26), (62, 8, 24, (0, 0, 2.6), 32)], cars=[(0.0, -11.6, 0, 0), (-3.05, 0.6, 0, 0, 0, 62), (5.6, 3.0, 0, 190)]),
    "gift_shop": dict(night=True, views=[(24, 6, 24, (-1.2, 0, 3.2), 32), (205, 13, 26, (0, 0, 2.6), 32), (4, 3, 13.5, (0, 3, 1.7), 30)], cars=lambda: [(4.0, -1.6, shop_z(-1.6) + 0.02, 0, 21, 0), (4.6, 8.2, 0, 160)]),
    "cryo_tank": dict(night=True, views=[(20, 7, 6.4, (0, 0, 1.2), 32), (190, 9, 6.4, (0, 0, 1.2), 32)], cars=[(2.0, -0.6, 0, 10)]),
}
for _i in BOARDS:
    SHOTS[_i] = dict(night=True, views=[(16, 5, 6.6, (0, 0, 1.2), 32)], cars=[(2.1, -1.0, 0, 6)])


# ------------------------------------------------------------------------------------------------- quarantine

QW, QH, QR, QL = 3.8, 5.3, 2.6, 9.0             # half width, height, radius of the corners, half length
HOOPS = (-7.8, -4.8, -1.8, 1.8, 4.8, 7.8)


def q_inner(y, n):
    """Outline inside, from the toe on the right over the ceiling to the toe on the left."""
    d = QL - abs(y)
    t = clamp(d / 5.2)
    rf = lerp(0.22, QR, t * t * (3 - 2 * t))
    f = 0.32 * (1 - clamp(d / 0.9)) ** 1.6
    W, H = QW + f, QH + f
    A = [rad(90.0 * i / n) for i in range(n + 1)]
    half = [(W - rf + rf * math.sin(a), rf - rf * math.cos(a)) for a in A] + [(W - QR + QR * math.cos(a), H - QR + QR * math.sin(a)) for a in A]
    half = [(x, z - 0.05 * clamp(1 - z / 0.12)) for x, z in half]
    return half + [(-x, z) for x, z in reversed(half)]


def q_outer(T, n, z0=-0.12):
    """Outline outside, T thicker, point for point like the one inside: upright walls, then round."""
    W = QW + T
    half = [(W, lerp(z0, QH - QR, i / n)) for i in range(n + 1)] + [(QW - QR + (QR + T) * math.cos(rad(90.0 * i / n)), QH - QR + (QR + T) * math.sin(rad(90.0 * i / n))) for i in range(n + 1)]
    return half + [(-x, z) for x, z in reversed(half)]


def q_flat(p):
    """Texture metres on the ring round the mouth: along the ring, and out from it."""
    xc, zc = QW - QR, QH - QR
    x, z = abs(p[0]), p[2]
    if z <= zc:
        w = (z, x - QW)
    elif x >= xc:
        w = (zc + math.atan2(z - zc, x - xc) * (QR + 0.3), math.hypot(x - xc, z - zc) - QR)
    else:
        w = (zc + math.pi / 2 * (QR + 0.3) + xc - x, z - QH)
    return w if p[0] > 0 else (2 * (zc + math.pi / 2 * (QR + 0.3) + xc) - w[0], w[1])


def skin(g, A, B, mat, centre=None, uv=None, smooth=True, wear=0.0, dirt=1.0, inward=False):
    """Faces between two rows of points. inward: they look at the middle axis."""
    with g.part(b=0.5):
        for k in range(len(A) - 1):
            f = [Vector(A[k]), Vector(A[k + 1]), Vector(B[k + 1]), Vector(B[k])]
            m = sum(f, Vector()) / 4
            o = centre if centre is not None else Vector((m.x, 0, m.z - QH / 2)) * (-1 if inward else 1)
            a51.quad(g, f, mat, [uv(k, 0), uv(k + 1, 0), uv(k + 1, 1), uv(k, 1)] if uv else None, out=o, smooth=smooth, wear=wear, dirt=dirt)


def quarantine_tunnel():
    s = a51.Thing("quarantine_tunnel", seed=901, reach=2.6, rise=0.5, rays=28, grime=0.25, sharp=40.0)
    v, c = s.v, s.c
    P = lambda O, y: [(x, y, z) for x, z in O]
    half = [8.8, 8.55, 8.2, 7.8, 7.3, 6.8, 6.3, 5.8, 5.3, 4.8, 4.3, 3.75, 1.8]
    ys = [-QL] + [-y for y in half] + half[::-1] + [QL]
    for g, n in ((v, 9), (c, 18)):
        rows = [P(q_inner(y, n), y) for y in ys]
        for a, b in zip(rows, rows[1:]):
            skin(g, a, b, "tent_lit", inward=True, dirt=0.5)
        OY = [(-QL, 0.62), (-8.1, 0.62), (-8.08, 0.24)] + ([(y, 0.24) for y in (-4.8, -1.8, 1.8, 4.8)] if not g.iscol else []) + [(8.08, 0.24), (8.1, 0.62), (QL, 0.62)]
        out = [P(q_outer(T, n), y) for y, T in OY]
        for i, (a, b) in enumerate(zip(out, out[1:])):
            if i in (0, len(out) - 2):              # the frame of the mouth is painted
                L = [0.0]
                for p, q in zip(a, a[1:]):
                    L.append(L[-1] + math.dist(p, q))
                skin(g, a, b, "hazard", uv=lambda k, e: (L[k], 0.9 * e), wear=0.2)
            else:
                skin(g, a, b, "iron_dark" if i in (1, len(out) - 3) else "tent_lit", centre=Vector((0, 1 if i == 1 else -1, 0)) if i in (1, len(out) - 3) else None, dirt=0.8)
        for q, r, d in ((rows[0], out[0], -1), (rows[-1], out[-1], 1)):
            with g.part(b=0.5):
                for k in range(len(q) - 1):
                    f = [Vector(p) for p in (q[k], q[k + 1], r[k + 1], r[k])]
                    a51.quad(g, f, "hazard", [q_flat(p) for p in f], out=(0, d, 0), wear=0.4)
        if g.iscol:                                 # closed underneath
            Y2 = [y for y, _ in OY]
            for k in (0, -1):
                a = [r[k] for r in rows]
                b = [r[k] for r in out]
                pts = [(p[0], p[1]) for p in a] + [(p[0], p[1]) for p in reversed(b)]
                T_ = kit.triangulate(kit.ccw(pts), [], None)
                z = lambda x: lerp(a[0][2], b[0][2], clamp((abs(x) - abs(a[len(a) // 2][0])) / (abs(b[0][0]) - abs(a[len(a) // 2][0]))))
                for t in T_[1]:
                    g.face([(T_[0][i][0], T_[0][i][1], z(T_[0][i][0])) for i in t], out=(0, 0, -1))
    # inside: ribs, two rows of tubes, a line along each wall
    for y in HOOPS:
        O = q_inner(y, 9)
        q = P(O, y)
        nn = []
        for i in range(len(O)):
            a, b = O[max(0, i - 1)], O[min(len(O) - 1, i + 1)]
            nn.append(Vector((-(b[1] - a[1]), 0, b[0] - a[0])).normalized())
        strip(v, q, nn, 0.11, "iron_dark", 0.007, sides=[(0, 1, 0)] * len(q))
        v.tube([(p[0], y, p[1]) for p in [w for i, w in enumerate(q_outer(0.29, 6, 0.0)) if i not in (1, 2, 4, 5, 22, 23, 25, 26)]], 0.055, 4, "iron_dark", caps=False)
    for y in linspace(-6.3, 6.3, 5):
        for x in (-0.72, 0.72):
            for w, l, h, m in ((0.30, 2.5, 0.006, "metal_grey"), (0.16, 2.3, 0.012, "lamp_cool")):
                v.face([(x - w / 2, y - l / 2, QH - h), (x + w / 2, y - l / 2, QH - h), (x + w / 2, y + l / 2, QH - h), (x - w / 2, y + l / 2, QH - h)], m, out=(0, 0, -1))
    for sg in (-1, 1):
        for a, b in zip(ys[2:-2], ys[3:-2]):
            v.face([(sg * (QW - 0.006), a, 2.61), (sg * (QW - 0.006), b, 2.61), (sg * (QW - 0.006), b, 2.69), (sg * (QW - 0.006), a, 2.69)], "paint_red", out=(-sg, 0, 0))
        # outside: the shadows. First he looks at it, then it looks at him
        n = (sg, 0)
        for name, y in (("shade_1", -3.3 * sg), ("shade_2", 3.3 * sg)):
            a51.wall_mark(v, name, 2.76, (sg * (QW + 0.24), y, 1.08), n, y=0.012)
        a51.wall_mark(v, "quarantine", 3.3, (sg * (QW + 0.24), 0, 1.75), n, y=0.012)
        for y in (-6.3, 6.3):
            a51.wall_mark(v, "quarantine", 2.7, (sg * (QW + 0.24), y, 1.75), n, y=0.012)
    # curtains of strips, short enough to pass under
    rng = kit.random.Random(12)
    for e in (-1, 1):
        for i in range(17):
            x = -2.4 + 0.3 * i
            z = 3.65 + rng.uniform(-0.2, 0.25) + 0.05 * abs(x)
            y0 = e * 8.55
            dx, dy = rng.uniform(-0.04, 0.04), rng.uniform(-0.10, 0.10)
            top = QH - max(0.0, abs(x) - 1.2) ** 2 / 5.0
            a51.sheet2(v, [(x - 0.12 + dx, y0 + dy, z), (x + 0.12 + dx, y0 + dy, z), (x + 0.12, y0, top), (x - 0.12, y0, top)], "tent_lit", (0, 1, 0))
        # board over the mouth and its lamps
        v.box(5.16, 0.10, 1.06, (0, e * (QL - 0.02), 6.52), "iron_dark")
        a51.wall_mark(v, "b_again" if e > 0 else "b_decon", 5.0, (0, e * (QL + 0.03), 6.52), (0, e), y=0.01)
        for x in (-1.9, 1.9):
            v.box(0.12, 0.12, 0.5, (x, e * (QL - 0.16), 6.1), "iron_dark")
            flat(v, (x * 0.7, e * (QL - 0.05), 7.05), (x * 0.7, e * (QL + 0.62), 7.22), 0.06, "iron_dark")
            lamp_box(v, (x * 0.7, e * (QL + 0.62), 7.22), (0, -e * 0.75, -1), 0.8, 0.26, 0.14, "lamp_cool", "iron_dark", visor=False)
    a51.floor_mark(v, "wipe_tyres", 5.0, (0, -QL + 1.0, 0.0), 0.0, z=0.035)       # inside, where the light is and the ground is level
    s.lamp((0, -4.6, 4.75), (0, 0, -1), "cool")
    s.lamp((0, 4.6, 4.75), (0, 0, -1), "cool")
    print("RIDE quarantine_tunnel %.1f wide, %.1f high, wall radius %.1f, mouths flat to x %.2f" % (2 * QW, QH, QR, QW - 0.22))
    return s


# ------------------------------------------------------------------------------------------------- souvenirs

SY = -6.95


def shop_line(step=1.5):
    L = curve([("a", 6.0, 30.0), ("l", 3.4), ("a", 6.0, -24.0), ("l", 4.55)], u=SY, step=step)
    return [(u, z + a51.dip(u - SY), a) for u, z, a, _ in L]


def shop_z(y):
    return a51.height_at([(p[0], p[1]) for p in shop_line()], y)


def neon(g, pts, frame, r, mat, closed=False, n=4):
    """Glass tube along points (x, z) of a panel."""
    g.tube([frame(*p) for p in pts], r, n, mat, closed=closed, caps=not closed)


def gift_shop():
    s = a51.Thing("gift_shop", seed=911, reach=3.0, rise=0.6, rays=28, grime=0.4)
    v, c = s.v, s.c
    L = shop_line()
    W, T, YF = 7.0, 0.24, 4.4                   # half width, thickness of the roof, where the front wall stands
    yl, zl = L[-1][0], L[-1][1]
    for g, xs in ((v, linspace(-W, W, 6)), (c, (-W, 0.0, W))):
        P = [[(x, y, z) for x in xs] for y, z, a in L]
        Q = [[(x, y + math.sin(a) * T, z - math.cos(a) * T) for x in xs] for y, z, a in L]
        a51.body(g, P, Q, mat="corrugated", side="paint_red", under="planks_dark", wear=0.15, swap=True)
    # walls
    YC = 5.2                                    # collision in front stands off so far that nothing on the porch gets hit
    prof = lambda y1: [(y, z - 0.05) for y, z, a in L if y < y1 - 0.02] + [(y1, shop_z(y1) - T * 0.6), (y1, -0.3), (SY, -0.3)]
    for g, y1 in ((v, YF), (c, YC)):
        for sg in (-1, 1):
            a51.wallface(g, prof(y1), [], lambda u, w, sg=sg: (sg * (W - 0.10), u, w), "planks_blue", 1.8, (sg, 0, 0))
    zt = shop_z(YF) - T * 0.6
    c.face([(-W + 0.1, YC, -0.3), (W - 0.1, YC, -0.3), (W - 0.1, YC, shop_z(YC) - T * 0.6), (-W + 0.1, YC, shop_z(YC) - T * 0.6)], out=(0, 1, 0))
    c.face([(-W + 0.1, SY, -0.3), (W - 0.1, SY, -0.3), (W - 0.1, YC, -0.3), (-W + 0.1, YC, -0.3)], out=(0, 0, -1))
    rect = lambda x0, x1, z0, z1: [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    HO = [rect(-6.1, -1.7, 0.75, 2.45), rect(-0.95, 0.95, 0.0, 2.25), rect(1.7, 6.1, 0.75, 2.45)]
    a51.wallface(v, rect(-W + 0.1, W - 0.1, -0.02, zt), HO, lambda u, w: (u, YF, w), "planks_white", 1.6, (0, 1, 0))
    # the room behind the windows
    X, Y0, ZC = 6.5, 1.7, 2.82
    for f, m, o in ((rect(-X, X, 0.0, ZC), "planks_raw", (0, 1, 0)),):
        v.face([(x, Y0, z) for x, z in f], m, out=o)
    v.face([(-X, Y0, 0.02), (X, Y0, 0.02), (X, YF, 0.02), (-X, YF, 0.02)], "planks_dark", out=(0, 0, 1))
    v.face([(-X, Y0, ZC), (X, Y0, ZC), (X, YF, ZC), (-X, YF, ZC)], "planks_white", out=(0, 0, -1))
    for sg in (-1, 1):
        v.face([(sg * X, Y0, 0), (sg * X, YF, 0), (sg * X, YF, ZC), (sg * X, Y0, ZC)], "planks_raw", out=(-sg, 0, 0))
        v.box(3.6, 0.2, 0.04, (sg * 3.9, 3.3, ZC - 0.04), "lamp_warm")
    v.box(1.2, 0.2, 0.04, (0, 3.5, ZC - 0.04), "lamp_warm")
    for x0, x1, z0, z1 in ((-6.1, -1.7, 0.75, 2.45), (1.7, 6.1, 0.75, 2.45), (-0.95, 0.95, 0.0, 2.25)):
        w = 0.12
        for a, b in (((x0 - w / 2, z0), (x0 - w / 2, z1 + w)), ((x1 + w / 2, z0), (x1 + w / 2, z1 + w)), ((x0 - w, z1 + w / 2), (x1 + w, z1 + w / 2)), ((x0 - w, z0 - w / 2), (x1 + w, z0 - w / 2))):
            if a[1] == b[1] < 0:
                continue
            v.bar((a[0], YF, a[1]), (b[0], YF, b[1]), 0.12, 0.16, "paint_red", up=(0, 1, 0))
        if z0 > 0:
            v.box(x1 - x0 + 0.3, 0.34, 0.07, ((x0 + x1) / 2, YF + 0.05, z0 - 0.04), "paint_red")
            v.box(0.06, 0.08, z1 - z0, ((x0 + x1) / 2, YF, (z0 + z1) / 2), "paint_red")
    # left window: shirts on a line, saucers that do not fly
    v.bar((-6.2, 3.1, 2.42), (-1.6, 3.1, 2.42), 0.03, 0.03, "steel", caps=False)
    for i, x in enumerate(linspace(-5.55, -2.25, 4)):
        a51.wall_mark(v, "tee_%d" % (1 + i % 2), 0.95, (x, 3.12 + 0.04 * (i % 2), 1.94), (0, 1), y=0.0)

    def saucer(x, y, z, r, mat="chrome"):
        with v.at(x, y, z):
            v.lathe([(0.004, 0.0), (r * 0.5, 0.02), (r, r * 0.28), (r * 0.5, r * 0.46), (r * 0.36, r * 0.72), (0.004, r * 0.86)], 9, mat)

    def doll(x, y, z, h, mat="alien_dim"):
        with v.at(x, y, z):
            v.lathe([(0.004, 0.0), (h * 0.16, 0.0), (h * 0.12, h * 0.36), (h * 0.05, h * 0.42)], 6, mat)
            v.lathe([(0.004, h * 0.40), (h * 0.10, h * 0.48), (h * 0.24, h * 0.74), (h * 0.20, h * 0.92), (0.004, h)], 7, mat)
            for sg in (-1, 1):
                v.box(h * 0.12, h * 0.05, h * 0.17, (sg * h * 0.10, h * 0.20, h * 0.72), "plastic_black")
    for sg in (-1, 1):
        v.box(4.3, 0.6, 0.06, (sg * 3.9, 3.95, 0.72), "planks_white")
    for x, r in ((-5.5, 0.26), (-4.7, 0.19), (-3.2, 0.26), (-2.3, 0.19)):
        saucer(x, 3.95, 0.76, r)
    # right window: a family, and stones
    for x, h in ((2.1, 0.66), (2.65, 0.52), (3.1, 0.40), (4.6, 0.60)):
        doll(x, 3.95, 0.75, h)
    v.box(1.0, 0.5, 0.26, (5.5, 3.95, 0.88), "planks_raw")
    for x, y, r in ((5.2, 3.9, 0.17), (5.5, 4.02, 0.20), (5.8, 3.92, 0.16)):
        with v.at(x, y, 0.98):
            v.lathe([(0.004, -0.1), (r, 0.0), (r * 0.8, r * 0.7), (0.004, r)], 6, "concrete", smooth=False)
    a51.wall_mark(v, "b_rock", 1.9, (4.6, 3.0, 2.0), (0, 1), y=0.01)
    v.box(1.96, 0.04, 0.78, (4.6, 2.985, 2.0), "iron_dark")
    for x in (3.8, 5.4):
        v.rod((x, 2.985, 2.38), (x, 2.985, ZC), 0.014, 4, "steel", caps=False)
    # behind the counter somebody who is entirely human
    v.box(2.0, 0.55, 1.0, (0.0, 3.0, 0.5), "planks_blue")
    v.box(2.1, 0.65, 0.05, (0.0, 3.0, 1.02), "planks_raw")
    a51.grey(v, (0.0, 2.35, 0.0), 0.0, 1.62, False)
    k = 1.62 / 1.75
    with v.at(0.0, 2.35, 1.74 * k):
        v.box(0.17, 0.05, 0.05, (0, 0.165, -0.065), "plastic_black")                        # moustache
        v.lathe([(0.27 * k, 0.20), (0.25 * k, 0.22), (0.20 * k, 0.24), (0.19 * k, 0.37), (0.004, 0.40)], 9, "paint_red")
    v.box(0.34, 0.30, 0.24, (0.62, 3.0, 1.17), "metal_grey", c=0.03)
    a51.wall_mark(v, "l_open", 0.84, (-1.32, YF, 1.72), (0, 1), y=0.05)
    v.box(0.90, 0.05, 0.48, (-1.32, YF + 0.02, 1.72), "iron_dark")
    # what stands on the porch
    with v.at(6.1, YF + 0.42, 0.0, rz=-14):
        for d in (-1, 1):
            a51.wall_mark(v, "cutout", 1.18, (0, 0.022 * d, 0.98), (0, d), y=0.0)
        flat(v, (0.36, -0.02, 1.3), (0.36, -0.42, 0.0), 0.06, "planks_raw", (0, -1, 0))
        flat(v, (-0.36, -0.02, 1.3), (-0.36, -0.42, 0.0), 0.06, "planks_raw", (0, -1, 0))
    with v.at(-6.15, YF + 0.36, 0.0, rz=10):
        v.box(0.86, 0.34, 1.36, (0, 0, 0.98), "iron_dark")
        v.box(0.10, 0.10, 0.4, (0, 0, 0.2), "steel")
        a51.wall_mark(v, "b_postcards", 0.82, (0, 0.17, 0.98), (0, 1), y=0.008)
    # roof: writing on the slope, lines, the lip, lamps
    on = lambda x, y, e=0.012: Vector((x, y, shop_z(y) + e))
    ys = [p[0] for p in L]
    for sg in (-1, 1):
        for (y0, z0, _), (y1, z1, _) in zip(L, L[1:]):
            v.face([(sg * (W - 0.03), y0, z0 + 0.014), (sg * (W - 0.18), y0, z0 + 0.014), (sg * (W - 0.18), y1, z1 + 0.014), (sg * (W - 0.03), y1, z1 + 0.014)], "edge_white", out=(0, 0, 1))
        for x in (sg * 5.2, sg * 2.0):          # brackets under the porch roof
            v.bar((x, YF + 0.05, 2.75), (x, yl - 0.25, zl - 0.36), 0.08, 0.10, "paint_red", caps=False)
    a, b = SY + 2.75, SY + 4.45
    sheet, uv, kk = a51.shape("deliveries")
    a51.decal(v, sheet, lambda q, r: on((q - 0.5) * 7.4, lerp(a, b, r), 0.0), lambda q, r: (0, -0.5, 0.87), 4, 4, 0.014, uv=uv)
    v.face([on(-W, yl - 0.75), on(W, yl - 0.75), on(W, yl - 0.05), on(-W, yl - 0.05)], "hazard", [(0, 0), (14, 0), (14, 0.72), (0, 0.72)], out=(0, 0, 1))
    n = Vector((0, 1, 0))
    v.face([(-W, yl + 0.03, zl - 0.02), (W, yl + 0.03, zl - 0.02), (W, yl + 0.03, zl - 0.2), (-W, yl + 0.03, zl - 0.2)], "edge_yellow", out=n)
    a51.bulbs(v, [(x, yl + 0.03, zl - 0.11) for x in linspace(-6.7, 6.7, 18)], [n] * 18, 0.055, "lamp_warm")
    v.box(4.5, 0.08, 1.12, (0, yl - 0.10, zl - 0.86), "iron_dark")
    a51.wall_mark(v, "b_gift", 4.4, (0, yl - 0.05, zl - 0.86), (0, 1), y=0.01)
    a51.wall_mark(v, "b_witnesses", 3.0, (W - 0.10, 2.3, 1.75), (1, 0), y=0.02)
    a51.wall_mark(v, "b_cattle", 3.0, (-W + 0.10, 0.2, 1.45), (-1, 0), y=0.02)
    # the sign: hangs at a pole beside the house, away from the lane
    px, py = -W - 0.28, 2.9
    PC = Vector((px - 1.98, py, 6.95))
    v.box(0.30, 0.30, 9.6, (px, py, 4.8), "metal_grey")
    c.box(0.34, 0.34, 9.6, (px, py, 4.8))
    v.box(3.5, 0.22, 3.72, PC + Vector((0, 0, 0.55)), "iron_dark", c=0.05)
    v.box(3.3, 0.18, 1.94, PC + Vector((0, 0, -2.36)), "iron_dark")
    c.box(3.5, 0.30, 5.9, PC + Vector((0, 0, -0.50)))
    for e in (-1, 1):
        fr = lambda x, z, e=e: PC + Vector((x * e, 0.15 * e, z + 0.55))
        a51.wall_mark(v, "b_half_price", 3.2, PC + Vector((0, 0.09 * e, -2.36)), (0, e), y=0.012)
        head = [(0.98 * math.cos(rad(t)) * (1 + 0.36 * math.sin(rad(t))) - 0.35, 1.02 * math.sin(rad(t)) + 0.62) for t in range(-90, 270, 20)]
        neon(v, head, fr, 0.04, "neon_green", True)
        for sg in (-1, 1):
            c0 = Vector((sg * 0.43 - 0.35, 0.62))
            q = [c0 + Vector((0.34 * math.cos(rad(t)) * math.cos(rad(sg * 32)) - 0.17 * math.sin(rad(t)) * math.sin(rad(sg * 32)), 0.34 * math.cos(rad(t)) * math.sin(rad(sg * 32)) + 0.17 * math.sin(rad(t)) * math.cos(rad(sg * 32)))) for t in range(0, 360, 40)]
            neon(v, q, fr, 0.032, "neon_green", True)
        neon(v, [(-0.55, -0.02), (-0.35, -0.10), (-0.13, -0.02), (-0.02, 0.10)], fr, 0.026, "neon_green")
        neon(v, [(-0.50, -0.42), (-0.52, -0.62), (-0.95, -0.80), (-1.12, -1.60)], fr, 0.034, "neon_green")          # shoulders, one arm down with a bag
        neon(v, [(-0.20, -0.42), (-0.18, -0.62), (0.30, -0.76), (1.02, -0.42), (1.18, 0.35)], fr, 0.034, "neon_green")  # the other one waves
        for d in ((0.92, 0.72), (1.18, 0.86), (1.44, 0.72)):
            neon(v, [(1.18, 0.35), d], fr, 0.026, "neon_green")
        neon(v, [(0.10, -0.74), (0.02, -1.62)], fr, 0.034, "neon_green")
        neon(v, [(-0.74, -0.74), (-0.70, -1.62)], fr, 0.034, "neon_green")
        neon(v, [(-1.52, -1.02), (-1.48, -1.62), (-0.86, -1.62), (-0.82, -1.02)], fr, 0.03, "neon_pink", True)
        rim = [(-1.66, -1.76), (1.66, -1.76), (1.66, 1.76), (-1.66, 1.76)]
        neon(v, rim, fr, 0.03, "neon_pink", True)
    s.lamp((0, YF - 0.35, 2.6), (0, 0, -1), "warm")
    s.lamp((PC.x - 2.3, PC.y, PC.z - 1.6), (0, 0, -1), "green")
    print("RIDE gift_shop toe %.2f, lip %.2f high at y %.2f, 14 m wide" % (SY, zl, yl))
    return s


# ------------------------------------------------------------------------------------------------- Kenneth

def cryo_tank():
    s = a51.Thing("cryo_tank", seed=921, reach=1.2, rise=0.3, rays=28, grime=0.3)
    v, c = s.v, s.c
    N, R = 12, 0.52
    v.lathe([(0.66, 0.0), (0.66, 0.26), (0.58, 0.36), (R + 0.02, 0.36), (R + 0.02, 0.42)], N, "metal_grey", mats=None)
    v.lathe([(R + 0.02, 2.08), (0.60, 2.08), (0.60, 2.30), (0.46, 2.42), (0.004, 2.46)], N, "metal_grey")
    A = [rad(360.0 * i / N) for i in range(N)]
    ring = lambda r, z: [(r * math.cos(a), r * math.sin(a), z) for a in A]
    # only the far side of the glass is there: it looks inwards, so one always sees through the near one
    Z = [0.42, 0.62, 1.9, 2.08]
    with v.part():
        for (z0, z1), m in zip(zip(Z, Z[1:]), ("alien_glow", "liquid_green", "alien_glow")):
            a, b = ring(R, z0), ring(R, z1)
            for i in range(N):
                j = (i + 1) % N
                v.face([a[i], a[j], b[j], b[i]], m, out=(-(a[i][0] + a[j][0]), -(a[i][1] + a[j][1]), 0), smooth=True)
    v.face(ring(R, 0.42), "alien_glow", out=(0, 0, 1))
    for t in (32, 146, 212, 326):               # light on the glass: a long stroke and a short one, aslant, never across his face
        for t0, w, z0, z1 in ((0, 0.020, 1.30, 1.84), (7, 0.014, 1.52, 1.84)):
            f = []
            for e, z in ((-1, z0), (1, z0), (1, z1), (-1, z1)):
                a = rad(t + t0 - (z - z0) * 9) + e * w / R
                f.append((math.cos(a) * (R + 0.012), math.sin(a) * (R + 0.012), z))
            v.face(f, "edge_white", out=(math.cos(rad(t)), math.sin(rad(t)), 0))
    for t in (45, 135, 225, 315):
        a = rad(t)
        v.bar((0.56 * math.cos(a), 0.56 * math.sin(a), 0.36), (0.56 * math.cos(a), 0.56 * math.sin(a), 2.1), 0.05, 0.05, "metal_grey", caps=False)
    with v.at(0.02, -0.03, 0.56, rx=5.0, ry=-7.0):
        a51.grey(v, (0, 0, 0), 6.0, 1.22, False, "tent_lit", ((0.40, 0.14, -0.34), (-0.42, 0.10, -0.22)))
    with v.at(0.27, 0.22, 1.90, rz=-60):        # not alone
        v.lathe([(0.004, -0.05), (0.09, -0.02), (0.10, 0.03), (0.05, 0.07), (0.004, 0.075)], 7, "edge_yellow")
        v.box(0.09, 0.09, 0.09, (0, 0.06, 0.12), "edge_yellow", c=0.02)
        v.box(0.05, 0.06, 0.025, (0, 0.125, 0.11), "beacon_red")
    for d in (1, -1):
        with v.facing((0, 0.66 * d, 0.21), (0, d)):
            v.box(0.86, 0.05, 0.28, (0, 0.0, 0), "iron_dark")
        a51.wall_mark(v, "kenneth", 0.76, (0, (0.66 + 0.025) * d, 0.21), (0, d), y=0.008)
        with v.facing((0, 0.60 * d, 2.19), (0, d)):
            v.box(0.92, 0.05, 0.17, (0, 0.0, 0), "iron_dark")
        a51.wall_mark(v, "tap_glass", 0.86, (0, (0.60 + 0.025) * d, 2.19), (0, d), y=0.008)
    for sg in (-1, 1):
        v.tube([(sg * 0.60, -0.16, 0.2), (sg * 0.74, -0.18, 0.5), (sg * 0.72, -0.18, 1.9), (sg * 0.56, -0.14, 2.2)], 0.035, 5, "rubber")
    a51.beacon(v, (0, 0, 2.44), 0.06, "beacon_red", "iron_dark")
    c.lathe([(0.66, 0.0), (0.66, 0.4), (0.60, 2.3), (0.4, 2.46)], 8, caps=True)
    return s


# ------------------------------------------------------------------------------------------------- signs

def board(i):
    name, w, z0, lean, _ = BOARDS[i]
    s = a51.Thing(i, seed=931 + list(BOARDS).index(i), reach=1.0, rise=0.3, rays=20, grime=0.3)
    v, c = s.v, s.c
    sheet, uv, k = a51.shape(name)
    h = w / k
    with v.at(0, 0, 0, ry=lean):
        for sg in (-1, 1):
            v.box(0.07, 0.05, z0 + h - 0.06, (sg * w * 0.32, -0.045, (z0 + h - 0.06) / 2), "metal_grey")
            v.box(0.12, 0.62, 0.07, (sg * w * 0.32, -0.045, 0.045), "metal_grey")
        v.box(w, 0.035, h, (0, 0, z0 + h / 2), "metal_grey")
        a51.wall_mark(v, name, w - 0.02, (0, 0.0175, z0 + h / 2), (0, 1), y=0.004, h=h - 0.02)
    a51.box(c, (-w / 2, -0.3, 0.0), (w / 2, 0.3, z0 + h))
    return s


def BUILD(i):
    return board(i) if i in BOARDS else globals()[i]()
