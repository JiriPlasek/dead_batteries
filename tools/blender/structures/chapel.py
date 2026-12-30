"""Our Lady of Perpetual Parking: white clapboard chapel, steeple leaning. The front doors are open and something large has
already left through the back wall, so the aisle is a drive-through."""
import math

import kit
import parts
from kit import Vector, cuts, fbm, lerp, linspace, rad, rect

IDS = ["chapel"]
SHOTS = {"chapel": dict(views=[(33, 6, 30, (0.2, 0.8, 6.3), 34), (-141, 15, 28.5, (0, -0.6, 5.6), 34)], cars=[(0.1, 9.2, 0.0, 178), (0.2, -8.7, 0, 171)])}
W, D0, D1 = 3.5, -5.6, 5.4         # half width, back, front
EAVE, PITCH, FL = 3.6, 42.0, 0.28
TP = math.tan(rad(PITCH))
RIDGE = EAVE + W * TP


def roof_z(x, lift=0.0, r=0.55):
    """Outer face of the roof with a rounded ridge."""
    a = rad(PITCH)
    x = abs(x)
    x1 = r * math.sin(a)
    top = RIDGE + lift
    if x >= x1:
        return top - x * TP
    zc = top - x1 * TP - r * math.cos(a)
    return zc + math.sqrt(r * r - x * x)


def BUILD(_):
    s = kit.Structure("chapel", seed=31, reach=2.6, rise=0.5)
    v, c, vc = s.v, s.c, s.vc

    # ---------- shell: dark sheathing with clapboards on it
    sides = [(D0 + 1.7, 0.95), (D0 + 5.0, 0.95), (D0 + 8.3, 0.95)]
    zs, zh = 1.35, 3.05
    lancet = lambda m, w=0.46: [(m - w, zs), (m + w, zs), (m + w, 2.35), (m + w * 0.72, 2.75), (m, zh), (m - w * 0.72, 2.75), (m - w, 2.35)]
    for sx in (1, -1):
        p0, p1 = ((W, D0), (W, D1)) if sx > 0 else ((-W, D1), (-W, D0))
        hs = [lancet(m) for m, _ in sides]
        v.wall(p0, p1, -0.1, EAVE, 0.12, "planks_dark", "planks_white", hs, step=1.5, jamb="planks_white", cham=(0, 0))
        c.wall(p0, p1, -0.3, EAVE + 0.1, 0.16, holes=[rect(m - 0.44, zs, m + 0.44, 2.7) for m, _ in sides], mit=(False, False))
        L = D1 - D0
        ho = [((m - D0) if sx > 0 else (D1 - m)) for m, _ in sides]
        parts.clapboard(v, p0, p1, 0.12, 3.52, [(a - 0.46, a + 0.46, zs, zh) for a in ho], pitch=0.2, seed=5 + sx)
        for k, (m, _) in enumerate(sides):
            with v.facing((sx * W, m, 0), (sx, 0)):
                # pointed frame and glass
                o = [(x - 0, z) for x, z in lancet(0)]
                v.sweep([(-0.02, -0.02), (0.09, -0.02), (0.09, 0.05), (-0.02, 0.04)], [(x, 0.0, z) for x, z in reversed(o)], "planks_white", up=(0, 1, 0), closed=True, wear=0.6)
                st = {(1, 0): "ok", (1, 1): "shards", (1, 2): "ok", (-1, 0): "gone", (-1, 1): "ok", (-1, 2): "broken"}[(sx, k)]
                if st == "ok":
                    with v.part():
                        v.face([(x, -0.06, z) for x, z in o], "glass_dirty", out=(0, 1, 0))
                        v.face([(x, -0.066, z) for x, z in o], "glass_dirty", out=(0, -1, 0))
                elif st != "gone":
                    parts.pane(v, -0.44, zs + 0.02, 0.44, 2.4, -0.06, st, 7 + k)
                v.box(0.035, 0.04, zh - zs, (0, -0.06, (zs + zh) / 2), "planks_white")
                for z in (1.85, 2.35):
                    v.box(0.92, 0.04, 0.035, (0, -0.06, z), "planks_white")
                if (sx, k) == (-1, 0):
                    v.board((-0.6, 0.06, 1.6), (0.62, 0.06, 2.0), 0.24, 0.025, "planks_raw", up=(0, 1, 0))
                    v.board((-0.6, 0.06, 2.5), (0.6, 0.06, 2.35), 0.2, 0.025, "planks_raw", up=(0, 1, 0))
    dw, dh = 1.6, 3.15
    front = [(-dw, dw, FL, dh)]
    hole_b = [(-2.05, FL), (2.1, FL), (2.3, 1.1), (2.0, 2.0), (2.15, 2.7), (1.5, 3.35), (0.6, 3.6), (-0.4, 3.45), (-1.3, 3.62), (-2.0, 3.0), (-1.8, 2.1), (-2.25, 1.2)]
    gable = [(-W, EAVE), (0, RIDGE), (W, EAVE)]
    half = lambda z: W if z < EAVE else max(0.0, (RIDGE - z) / TP)
    v.wall((W, D1), (-W, D1), -0.1, EAVE, 0.12, "planks_dark", "planks_white", front, gable, 1.5, jamb="planks_white", cham=(0, 0))
    v.wall((-W, D0), (W, D0), -0.1, EAVE, 0.12, "planks_dark", "planks_white", [hole_b], gable, 1.5, jamb="planks_dark", cham=(0, 0))
    c.wall((W, D1), (-W, D1), -0.3, EAVE, 0.16, holes=front, top=gable, mit=(False, False))
    c.wall((-W, D0), (W, D0), -0.3, EAVE, 0.16, holes=[hole_b], top=gable, mit=(False, False))
    parts.clapboard(v, (W, D1), (-W, D1), 0.12, RIDGE - 0.1, [(W - dw - 0.1, W + dw + 0.1, 0, dh + 0.1), (W - 0.5, W + 0.5, 4.35, 5.35)], half, seed=11, gone=0.02)
    parts.clapboard(v, (-W, D0), (W, D0), 0.12, RIDGE - 0.1, [(W - 2.15, W + 2.2, 0, 3.3), (W - 1.3, W + 1.4, 3.2, 3.6)], half, seed=12, gone=0.05, ragged_at=(0, 1))
    # studs hanging in the hole
    for x, z0 in ((-1.55, 2.5), (-0.5, 2.95), (0.75, 2.75), (1.7, 2.2)):
        v.board((x, D0 + 0.1, 4.0), (x + v.rng.uniform(-0.1, 0.1), D0 + 0.05, z0), 0.09, 0.05, "planks_raw", up=(0, 1, 0), jag=(0, 0.2))
    # round window over the door
    with v.facing((0, D1, 4.85), (0, 1)):
        o = kit.circle(0.46, 14)
        v.sweep([(-0.05, -0.02), (0.08, -0.02), (0.08, 0.06), (-0.05, 0.05)], [(x, 0.0, z) for x, z in o], "planks_white", up=(0, 1, 0), closed=True, wear=0.6)
        v.face([(x, 0.012, z) for x, z in o], "glass_dark", out=(0, 1, 0))
        for a in (0, 60, 120):
            v.bar((-0.45 * math.cos(rad(a)), 0.03, -0.45 * math.sin(rad(a))), (0.45 * math.cos(rad(a)), 0.03, 0.45 * math.sin(rad(a))), 0.03, 0.03, "planks_white", up=(0, 1, 0))
    # corner boards, door casing
    for x in (-W, W):
        for y in (D0, D1):
            v.box(0.2, 0.2, EAVE, (x - 0.06 * (1 if x > 0 else -1), y - 0.06 * (1 if y > 0 else -1), 0.0), "planks_white", base=True, c=0.01, step=1.2, uvrand=True)
    for x in (-1, 1):
        v.box(0.17, 0.2, dh - FL + 0.1, (x * (dw + 0.08), D1 - 0.03, FL - 0.05), "planks_white", base=True, c=0.01, uvrand=True, step=1.5)
    v.box(2 * dw + 0.5, 0.24, 0.2, (0, D1 - 0.03, dh + 0.1), "planks_white", c=0.012, uvrand=True, grain=(1, 0, 0), step=1.5)

    # ---------- roof: one curved plate over both slopes, driven across the ridge
    E = W + 0.42
    a = rad(PITCH)
    xe = 0.55 * math.sin(a)
    X = linspace(-E, -xe, 6) + [xe * q for q in linspace(-1, 1, 11)][1:-1] + linspace(xe, E, 6)
    Y = linspace(D0 - 0.4, D1 + 0.45, 11)
    lift = 0.2
    t = 0.11
    for g in (v, c):
        with g.part():
            acc = [0.0]
            for i in range(1, len(X)):
                acc.append(acc[-1] + math.hypot(X[i] - X[i - 1], roof_z(X[i], lift) - roof_z(X[i - 1], lift)))
            mid = acc[len(X) // 2]
            for i in range(len(X) - 1):
                for j in range(len(Y) - 1):
                    q = [(X[i], Y[j]), (X[i + 1], Y[j]), (X[i + 1], Y[j + 1]), (X[i], Y[j + 1])]
                    s_ = 1 if X[i] + X[i + 1] > 0 else -1
                    U = [(-s_ * Y[j], -abs(acc[i] - mid)), (-s_ * Y[j], -abs(acc[i + 1] - mid)), (-s_ * Y[j + 1], -abs(acc[i + 1] - mid)), (-s_ * Y[j + 1], -abs(acc[i] - mid))]
                    g.face([(x, y, roof_z(x, lift)) for x, y in q], "roof_shingle", U, smooth=True)
                    g.face([(x, y, roof_z(x, lift) - t / math.cos(a)) for x, y in reversed(q)], "planks_raw", grain=(0, 1, 0))
            for j in (0, len(Y) - 1):
                for i in range(len(X) - 1):
                    p, r = X[i], X[i + 1]
                    g.face([(p, Y[j], roof_z(p, lift) - t / math.cos(a)), (r, Y[j], roof_z(r, lift) - t / math.cos(a)), (r, Y[j], roof_z(r, lift)), (p, Y[j], roof_z(p, lift))], "planks_white",
                           out=(0, -1 if j == 0 else 1, 0), wear=0.7, grain=(0, 0, 1))
            for i in (0, len(X) - 1):
                for j in range(len(Y) - 1):
                    p = X[i]
                    z1, z0 = roof_z(p, lift), roof_z(p, lift) - t / math.cos(a)
                    g.face([(p, Y[j], z0), (p, Y[j + 1], z0), (p, Y[j + 1], z1), (p, Y[j], z1)], "planks_white", out=(-1 if i == 0 else 1, 0, 0), wear=0.7)
    # bald patches: boards show where shingles blew off
    for sx, y, z, ra, rb, sd in ((1, -2.6, 1.9, 1.0, 1.25, 3), (1, 1.2, 3.3, 0.8, 0.6, 4), (-1, -0.8, 2.4, 1.3, 1.1, 5), (-1, 3.7, 3.6, 0.6, 0.5, 6), (1, 4.4, 1.6, 0.5, 0.7, 8)):
        o = kit.dens(kit.blob(sx * z * math.cos(a), y, ra * math.cos(a), rb, sd, 18, 0.45), 0.4)
        o = [(sx * max(0.45, min(E - 0.1, sx * x)), y_) for x, y_ in o]
        with v.part():
            v.region(o, (), "planks_dark", 0.6, height=lambda x, y: roof_z(x, lift) + 0.012, grain=(0, 1, 0), wear=0.3)
            o = kit.ccw(o)
            for i in range(len(o)):
                p, q = o[i], o[(i + 1) % len(o)]
                v.face([(*p, roof_z(p[0], lift) - 0.02), (*q, roof_z(q[0], lift) - 0.02), (*q, roof_z(q[0], lift) + 0.012), (*p, roof_z(p[0], lift) + 0.012)], "roof_shingle", wear=0.9)
    # barge boards under the gables, one swinging
    for y, sy in ((D1 + 0.4, 1), (D0 - 0.35, -1)):
        for sx in (1, -1):
            z = lambda x: roof_z(x, lift) - 0.24
            if (sx, sy) == (-1, -1):
                continue
            v.board((sx * 0.1, y, z(0.4) + 0.2), (sx * (E - 0.02), y, z(E)), 0.2, 0.03, "planks_white", up=(0, 1, 0))
    parts.gutter(v, (W + 0.42, D1 + 0.3, roof_z(E, lift) - 0.12), (W + 0.42, D0 - 0.2, roof_z(E, lift) - 0.2), (1, 0))

    # ---------- floor, porch ramp in front, broken boards down to the sand at the back
    yb0, yb1, yf0, yf1 = D0 - 1.9, D0 - 0.1, D1 + 0.75, D1 + 2.6
    pr = [(yb0, -0.02), (yb1, FL), (yf0, FL), (yf1, -0.02)]

    def fz(y):
        """Level inside, smooth down to the ground on both sides."""
        if y < yb1:
            return lerp(-0.03, FL, kit.smooth(yb0, yb1, y))
        if y > yf0:
            return lerp(-0.03, FL, kit.smooth(yf1, yf0, y))
        return FL
    Yf = linspace(yb0, yb1, 8) + linspace(yb1, yf0, 10)[1:] + linspace(yf0, yf1, 8)[1:]
    with c.part():
        hw = lambda y: 3.4 if yb1 - 0.01 <= y <= D1 else 2.3
        xw = 2.3
        for i in range(len(Yf) - 1):
            a0, a1 = Yf[i], Yf[i + 1]
            c.face([(-xw, a0, fz(a0)), (xw, a0, fz(a0)), (xw, a1, fz(a1)), (-xw, a1, fz(a1))])
            c.face([(-xw, a0, -0.4), (-xw, a1, -0.4), (xw, a1, -0.4), (xw, a0, -0.4)])
            for sx in (1, -1):
                q = [(sx * xw, a0, -0.4), (sx * xw, a1, -0.4), (sx * xw, a1, fz(a1)), (sx * xw, a0, fz(a0))]
                c.face(q if sx > 0 else list(reversed(q)))
        c.face([(-xw, yb0, -0.4), (xw, yb0, -0.4), (xw, yb0, fz(yb0)), (-xw, yb0, fz(yb0))])
        c.face([(xw, yf1, -0.4), (-xw, yf1, -0.4), (-xw, yf1, fz(yf1)), (xw, yf1, fz(yf1))])
    for sx in (-1, 1):
        c.box(1.2, D1 - D0 - 0.2, 0.4, (sx * 2.85, (D0 + D1) / 2, FL - 0.2))
    n = 21
    for i in range(n):      # floor boards along the aisle
        x = lerp(-3.36, 3.36, (i + 0.5) / n)
        w = 6.72 / n
        y0 = D0 - (v.rng.uniform(-0.3, 0.5) if abs(x) < 2.2 else -0.1)
        y = y0
        while y < D1 - 0.1:
            y2 = min(D1 - 0.02, y + v.rng.uniform(3.4, 6.0))
            if D1 - y2 < 1.0:
                y2 = D1 - 0.02
            v.board((x, y, FL - 0.014), (x, y2, FL - 0.014), w - 0.01, 0.03, "planks_dark", jag=(v.rng.uniform(0.1, 0.3) if y == y0 and abs(x) < 2.2 else 0, 0), wear=0.4)
            y = y2
    for i in range(20):     # sleepers of the two ramps, laid across, following the curve
        for ya, yb in ((D1 + 0.02, yf1), (yb0, D0 - 0.32)):
            a0, a1 = lerp(ya, yb, i / 20), lerp(ya, yb, (i + 1) / 20) - 0.008
            m = (a0 + a1) / 2
            if yb < 0 and i in (3, 9, 10):
                continue
            t_ = math.degrees(math.atan2(fz(a1) - fz(a0), a1 - a0))
            hw = 2.25 + v.rng.uniform(-0.12, 0.05)
            sk = v.rng.uniform(-0.02, 0.02)
            with v.at(0, m, fz(m) - 0.014, rx=t_, rz=v.rng.uniform(-0.5, 0.5)):
                v.board((-hw, 0, 0), (hw + sk, 0, 0), a1 - a0, 0.03, "planks_dark" if yb > 0 else "planks_raw", wear=0.5, jag=(0, 0) if yb > 0 else (v.rng.uniform(0, 0.25), v.rng.uniform(0, 0.25)))
    v.region(rect(-W + 0.1, D0 + 0.1, W - 0.1, D1 - 0.1), (), "iron_dark", 3, FL - 0.05)
    for x in linspace(-3.3, 3.3, 5):        # stone piers, seen under the boards
        for y in (D0 + 0.1, D1 - 0.1):
            v.box(0.4, 0.4, 0.45, (x, y, -0.25), "concrete_cracked", base=True, c=0.03, uvrand=True)

    # ---------- doors: one open, one on the ground
    def leaf(g):
        for i in range(6):
            g.board((-(0.13 + i * 0.262), 0, 0), (-(0.13 + i * 0.262), 0, dh - FL - 0.06), 0.255, 0.035, "planks_blue", up=(0, 1, 0), wear=0.6)
        for z in (0.35, 1.4, 2.45):
            g.board((-0.04, -0.03, z), (-1.54, -0.03, z), 0.16, 0.03, "planks_blue", up=(0, 1, 0))
            g.box(0.7, 0.012, 0.05, (-0.36, 0.024, z), "iron_dark")
        g.tube([(-1.42, 0.02, 1.15), (-1.42, 0.08, 1.18), (-1.42, 0.08, 1.38), (-1.42, 0.02, 1.41)], 0.014, 5, "iron_dark")
    with vc.at(dw - 0.02, D1 + 0.06, FL + 0.02, rz=-112):
        leaf(v)
        c.box(1.58, 0.06, dh - FL - 0.05, (-0.79, 0, 0), base=True)
    with v.at(-2.6, D1 + 1.1, 0.1, rx=82, rz=24):
        leaf(v)

    # ---------- inside: what is left was pushed to the walls
    for x, y, r, tilt in ((2.72, -3.3, 88, 0), (2.75, -0.6, 93, 0), (2.7, 2.2, 84, 0), (-2.72, -2.2, -92, 0), (-2.66, 0.9, -80, 0), (-2.5, 3.5, -100, -60)):
        with vc.at(x + (0.45 if x > 0 else -0.45), y, FL + (0.0 if not tilt else 0.05), rz=r, rx=tilt):
            parts.pew(v, 1.9)
            parts.pew(c, 1.9)
    with vc.at(-2.75, -4.55, FL, rz=-68):
        vc.box(1.5, 0.65, 0.95, (0, 0, 0), "planks_dark", base=True, c=0.012)
        v.box(1.7, 0.8, 0.06, (0, 0, 0.95), "planks_white", base=True, c=0.01, grain=(1, 0, 0))
    for y in linspace(D0 + 0.8, D1 - 0.8, 5):       # tie beams and rafters
        v.bar((-W, y, EAVE - 0.05), (W, y, EAVE - 0.05), 0.14, 0.18, "planks_dark", step=2)
        for sx in (1, -1):
            v.bar((sx * W, y, EAVE + 0.02), (0, y, RIDGE), 0.1, 0.14, "planks_dark", up=(0, 1, 0))

    # ---------- steeple
    piv = kit.Matrix.Translation((0, 3.35, RIDGE - 0.75)) @ kit.mat_rot(3.0, 9.0, 4.0)
    hb, h1, h2 = 0.98, 2.55, 6.3
    with vc.at(m=piv):
        c.box(2 * hb, 2 * hb, h1 + 0.1, (0, 0, 0), base=True)
        for k, (p, q) in enumerate((((hb, -hb), (hb, hb)), ((hb, hb), (-hb, hb)), ((-hb, hb), (-hb, -hb)), ((-hb, -hb), (hb, -hb)))):
            v.wall(p, q, 0.0, h1, 0.08, "planks_dark", "planks_dark", [(0.55, 1.41, 1.45, 2.3)], step=1.3, jamb="planks_white", cham=(0, 0), rel=True)
            parts.clapboard(v, p, q, 0.0, h1 - 0.12, [(0.47, 1.49, 1.38, 2.4)], pitch=0.18, seed=40 + k, gone=0.06)
            n = ((q[1] - p[1]) / (2 * hb), -(q[0] - p[0]) / (2 * hb))
            with v.facing(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0), n):
                parts.frame_rect(v, -0.5, 1.4, 0.5, 2.36, 0.08, 0.05, "planks_white", 0.03, c=0)
                for i in range(6):
                    if (k, i) in ((1, 4), (0, 2), (2, 1)):
                        continue
                    with v.at(0, -0.03, 1.52 + i * 0.14, rx=-38 + (20 if (k, i) == (1, 2) else 0)):
                        v.box(0.86, 0.13, 0.016, (0, 0, 0), "planks_white", grain=(1, 0, 0), uvrand=True)
        for x in (-hb, hb):
            for y in (-hb, hb):
                v.box(0.13, 0.13, h1, (x, y, 0), "planks_white", base=True, uvrand=True)
        # bell
        with v.at(0, 0, 1.62):
            v.lathe([(0.3, 0), (0.27, 0.05), (0.19, 0.22), (0.17, 0.36), (0.08, 0.44), (0.004, 0.46)], 12, "metal_dark_rust", wear=[1, 0.2, 0, 0, 0])
            v.rod((0, 0, 0.45), (0, 0, 0.8), 0.03, 5, "iron_dark")
            v.bar((-hb + 0.06, 0, 0.8), (hb - 0.06, 0, 0.8), 0.12, 0.12, "planks_dark")
        # cornice and flared spire
        v.box(2 * hb + 0.4, 2 * hb + 0.4, 0.12, (0, 0, h1), "planks_white", base=True, c=0.02, grain=(1, 0, 0), step=1.2)
        prof = [(hb + 0.24, h1 + 0.12), (hb - 0.06, h1 + 0.42), (hb - 0.24, h1 + 0.95), (0.42, h1 + 2.4), (0.05, h2)]
        with vc.part():
            for g in (v, c):
                for i in range(4):
                    A = [(1, -1), (1, 1), (-1, 1), (-1, -1)]
                    p, q = A[i], A[(i + 1) % 4]
                    vv = 0.0
                    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
                        L = math.hypot(r1 - r0, z1 - z0)
                        g.face([(p[0] * r0, p[1] * r0, z0), (q[0] * r0, q[1] * r0, z0), (q[0] * r1, q[1] * r1, z1), (p[0] * r1, p[1] * r1, z1)], "roof_shingle",
                               [(-r0, vv), (r0, vv), (r1, vv + L), (-r1, vv + L)], wear=0.15)
                        vv += L
                g.face([(x * prof[0][0], y * prof[0][0], prof[0][1]) for x, y in ((1, 1), (1, -1), (-1, -1), (-1, 1))], "planks_white")
                if g is c:
                    g.face([(x * prof[-1][0], y * prof[-1][0], prof[-1][1]) for x, y in ((1, -1), (1, 1), (-1, 1), (-1, -1))])
        with v.at(0, 0, h2 - 0.1, ry=-15, rx=4):
            v.box(0.09, 0.07, 1.25, (0, 0, 0), "metal_dark_rust", base=True, c=0.012)
            v.box(0.72, 0.07, 0.09, (0, 0, 0.85), "metal_dark_rust", c=0.012)
    # patched flashing where it tore the roof
    for sx in (1, -1):
        with v.at(0, 3.35, 0, rz=0):
            v.board((sx * 1.3, -1.35, roof_z(1.3, lift) + 0.03), (sx * 1.25, 1.35, roof_z(1.25, lift) + 0.03), 0.42, 0.02, "metal_dark_rust", up=(sx * math.sin(a), 0, math.cos(a)))

    # ---------- outside: notice board and two parking meters
    with vc.at(4.9, 7.1, 0, rz=-16, ry=-2):
        c.box(1.9, 0.16, 2.3, (0, 0, 0), base=True)
        for x in (-0.86, 0.86):
            v.box(0.12, 0.12, 2.43, (x, 0, -0.1), "planks_white", base=True, c=0.012, uvrand=True)
        v.box(1.62, 0.09, 1.2, (0, 0, 1.45), "planks_dark", grain=(1, 0, 0), c=0.01)
        v.sign("chapel_notice", 1.55, 1.09, 0.0475, 0.9, nx=2)
        for sx in (1, -1):
            with v.at(0, sx * 0.1, 2.32, rx=-sx * 34):
                v.box(2.05, 0.3, 0.03, (0, 0, 0), "roof_shingle", uvrand=True, wear=0.8)
    for x, r in ((-2.55, 5), (2.62, -7)):
        with vc.at(x, D1 + 2.9, 0, rx=r, ry=-r * 0.7):
            parts.parking_meter(v)
            parts.parking_meter(c)
    parts.rubble(v, [(-2.8, -8.4, 2.8, -6.0)], (0.05, 0.16), 10, ("concrete_cracked",), 5)
    for i in range(12):
        x, y, a_ = v.rng.uniform(-3.4, 3.4), v.rng.uniform(-9.6, -6.6), v.rng.uniform(0, 3.1)
        L = v.rng.uniform(0.5, 1.5)
        v.board((x, y, 0.03), (x + math.cos(a_) * L, y + math.sin(a_) * L, 0.03 + v.rng.uniform(0, 0.12)), 0.14, 0.022, "planks_white", jag=(0.12, 0.2), twist=8)
    return s
