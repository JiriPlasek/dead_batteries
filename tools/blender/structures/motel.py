"""Motel 5 1/2. L-shaped, forty metres along x and twenty-two along y; the court opens to +Y and +X (room for the pool).

The roof is one unbroken surface: flat at 4.2 m, and over the last room it has come down and makes a ramp to the ground at
the +X end. Room 6 has lost its front and back walls, so it is a tunnel. Room 5 1/2 is exactly that.
"""
import math

import kit
import parts
from kit import fbm, lerp, linspace, rect, smoother

IDS = ["motel"]
SHOTS = {"motel": dict(views=[(24, 15, 47, (0.5, -1.5, 2.6), 36), (62, 24, 40, (8, -5.0, 1.6), 34)],
                       cars=[(4.0, 3.5, 0, 172), (15.4, -6.6, 2.62, 90, 24), (-4, -7, 4.2, 100)])}

ROOF, SOFFIT, FL = 4.2, 3.72, 0.15
XA0, XA1 = -20.0, 12.0          # long wing that still stands
YB, YF, YW = -11.0, -3.8, -2.0      # its back wall, front wall, edge of the walkway
XI, XW = -12.8, -11.0           # short wing: wall and walkway edge on the court side
YE = 11.0
R0, R1 = 10.2, 22.5             # the roof bends down between these


def ramp_z(x):
    """Roof height: level, then an S-curve to the ground with even curvature changes."""
    if x <= R0:
        return ROOF
    L, a, b = R1 - R0, 0.27, 0.30
    t = min(1.0, (x - R0) / L)
    sm = (ROOF + 0.02) / (L * (1 - a / 2 - b / 2))

    def I(u):       # integral of smoother(u)
        u = max(0.0, min(1.0, u))
        return u ** 6 - 3 * u ** 5 + 2.5 * u ** 4
    s = a * I(t / a) + max(0.0, t - a)
    if t > 1 - b:
        w = (t - (1 - b)) / b
        s -= b * I(w)
    return ROOF - sm * L * s


ROOMS_A = [("3", -12.8, -8.6), ("4", -8.6, -4.4), ("5", -4.4, -0.2), ("5h", -0.2, 1.4), ("6", 1.4, 6.6), ("7", 6.6, 12.0)]
ROOMS_B = [("2", -3.8, 0.3), ("1", 0.3, 4.4), ("LINEN", 4.4, 6.6), ("OFFICE", 6.6, 11.0)]
PLATE = {n: i for i, n in enumerate(["1", "2", "3", "4", "5", "5h", "6", "7", "8", "9", "10", "11", "OFFICE", "LINEN", "ICE", "NO"])}


def plate_uv(n):
    i = PLATE[n]
    x, y = i % 4, i // 4
    e = 0.006
    return (x / 4 + e, 1 - (y + 1) / 4 + e, (x + 1) / 4 - e, 1 - y / 4 - e)


def curtain(v, w, h, y, z0, x0, x1, seed):
    """Folded cloth behind a window, from x0 to x1."""
    n = max(4, int(abs(x1 - x0) / 0.12))
    with v.part():
        for i in range(n):
            a, b = lerp(x0, x1, i / n), lerp(x0, x1, (i + 1) / n)
            ya, yb = y - (0.04 if i % 2 else 0), y - (0 if i % 2 else 0.04)
            for d in (1, -1):
                v.face([(a, ya + d * 0.003, z0), (b, yb + d * 0.003, z0), (b, yb + d * 0.003, z0 + h), (a, ya + d * 0.003, z0 + h)], "fabric", out=(0, d, 0), smooth=True)


def facade(v, vc, c, name, a0, a1, put, seed, state):
    """Door, window, lamp, number and air conditioner of one room. put(a) gives (x, y) and the outward normal."""
    w = a1 - a0
    d, side = a0 + 0.85, 1
    wc = a0 + w - 1.55
    if name == "5h":
        d = (a0 + a1) / 2
    p, n = put(d)
    dw = 0.62 if name == "5h" else 0.98
    with vc.facing((*p, FL), n):
        parts.door(v, dw, 2.12, "planks_blue", state.get("door", 0), state.get("hinge", 1), "planks_white", 0.08, knob="chrome", panels=name != "LINEN")
        if not state.get("door"):
            c.box(dw, 0.06, 2.12, (0, -0.08, 0), base=True)
        s = 0.24 if name != "OFFICE" else 0.34
        off = dw / 2 + 0.24 if name != "5h" else 0
        z = 1.55 if name != "5h" else 2.28
        with v.at(-off if n[1] > 0 else off, 0, z, ry=state.get("tilt", 0)):
            v.box(s + 0.02, 0.014, s + 0.02, (0, 0.007, s / 2), "metal_dark_rust")
            v.sign("motel_numbers", s, s, 0.0155, 0, nx=1, uv=plate_uv(name))
        if name != "5h":
            with v.at(0, 0, 2.52):
                v.box(0.12, 0.05, 0.12, (0, 0.025, 0), "metal_dark_rust", c=0.008)
                with v.at(0, 0.12, -0.03):
                    v.lathe([(0.05, -0.13), (0.075, -0.05), (0.075, 0.06), (0.03, 0.1)], 8, "lamp_warm" if state.get("lit") else "plastic_white")
                    v.lathe([(0.085, 0.07), (0.05, 0.12), (0.004, 0.13)], 8, "metal_dark_rust")
    return wc


def BUILD(_):
    s = kit.Structure("motel", seed=17, reach=3.2, rise=0.4, rays=30)
    parts.CH = 0.0
    v, c, vc = s.v, s.c, s.vc

    # ---------- roof: one rectilinear net, L-shaped, shared by picture and collision
    xs = linspace(-20.3, -10.7, 8) + linspace(-10.7, R0, 16)[1:] + linspace(R0, R1, 29)[1:]
    ys = linspace(-11.3, -1.7, 8) + linspace(-1.7, 11.3, 10)[1:]

    def on(i, j):
        return 0 <= i < len(xs) - 1 and 0 <= j < len(ys) - 1 and (ys[j] < -1.8 or xs[i] < -10.8)
    for g, th in ((v, 0.0), (c, 0.32)):
        with g.part():
            for i in range(len(xs) - 1):
                for j in range(len(ys) - 1):
                    if not on(i, j):
                        continue
                    q = [(xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])]
                    g.face([(x, y, ramp_z(x)) for x, y in q], "roof_bitumen", [(y, x) for x, y in q], smooth=True)
                    if th:
                        g.face([(x, y, ramp_z(x) - th) for x, y in reversed(q)])
                        for (di, dj), a, b in (((0, -1), 0, 1), ((1, 0), 1, 2), ((0, 1), 2, 3), ((-1, 0), 3, 0)):
                            if not on(i + di, j + dj):
                                (xa, ya), (xb, yb) = q[a], q[b]
                                g.face([(xa, ya, ramp_z(xa) - th), (xb, yb, ramp_z(xb) - th), (xb, yb, ramp_z(xb)), (xa, ya, ramp_z(xa))])
    with v.part():              # deck boards seen from below, and the thickness of the roof along the torn border
        ux = [x for x in xs if x >= R0 - 1e-6]
        ux = ux[::2] + ([] if len(ux) % 2 else [ux[-1]])
        uy = [-11.3, -8.1, -4.9, -1.7]
        dn = lambda x: ramp_z(x) - 0.075
        for xa, xb in zip(ux, ux[1:]):
            for ya, yb in zip(uy, uy[1:]):
                v.face([(xa, ya, dn(xa)), (xb, ya, dn(xb)), (xb, yb, dn(xb)), (xa, yb, dn(xa))], "planks_raw", [(ya, xa), (ya, xb), (yb, xb), (yb, xa)], smooth=True, out=(0, 0, -1), dirt=0.7)
        for xa, xb in zip([x for x in xs if x >= R0 - 1e-6], [x for x in xs if x > R0 + 1e-6]):
            for y, d in ((-11.3, -1), (-1.7, 1)):
                v.face([(xa, y, dn(xa)), (xb, y, dn(xb)), (xb, y, ramp_z(xb)), (xa, y, ramp_z(xa))], "roof_bitumen", wear=0.8, out=(0, d, 0))
    # felt patches and bare deck, lying on the curve
    for x, y, a, b, sd, m in ((14.6, -4.6, 1.7, 1.0, 3, "plywood"), (17.6, -8.6, 1.5, 1.3, 5, "plywood"), (13.0, -9.4, 1.2, 0.8, 8, "planks_raw"), (20.0, -5.6, 1.3, 0.9, 9, "plywood"),
                              (-2.0, -8.0, 1.6, 0.9, 12, "plywood"), (-16.0, 4.0, 1.1, 1.5, 13, "plywood")):
        o = kit.dens(kit.blob(x, y, a, b, sd, 18, 0.4), 0.5)
        with v.part():
            v.region(o, (), m, 0.45, height=lambda x, y: ramp_z(x) + 0.012, grain=(1, 0, 0), smooth=True)
            for i in range(len(o)):
                p, q = o[i], o[(i + 1) % len(o)]
                v.face([(*p, ramp_z(p[0]) - 0.02), (*q, ramp_z(q[0]) - 0.02), (*q, ramp_z(q[0]) + 0.012), (*p, ramp_z(p[0]) + 0.012)], "roof_bitumen", wear=1.0)
    for y in (-9.0, -6.0, -3.2):       # lapped seams of the roofing
        v.sweep([(-0.06, 0.002), (-0.05, 0.012), (0.05, 0.012), (0.06, 0.002)], [(x, y, ramp_z(x)) for x in [-19.9, -10.0, 0.0] + linspace(9.8, 21.6, 22)], "roof_bitumen", open_prof=True, wear=0.5, flip=True)

    # ---------- fascia and drip edge, some boards gone
    def fascia(p, q, n, skip=()):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        k = max(1, round(L / 3.0))
        for i in range(k):
            if i in skip:
                continue
            a = [lerp(p[t], q[t], i / k) for t in (0, 1)]
            b = [lerp(p[t], q[t], (i + 1) / k) for t in (0, 1)]
            sag = v.rng.uniform(-0.02, 0.0)
            v.bar((a[0] - n[0] * 0.03, a[1] - n[1] * 0.03, 4.0 + sag), (b[0] - n[0] * 0.03, b[1] - n[1] * 0.03, 4.0 + v.rng.uniform(-0.025, 0.0)), 0.36, 0.045, "planks_white", up=(n[0], n[1], 0),
                  step=1.0)
        v.box(abs(q[0] - p[0]) + 0.06, abs(q[1] - p[1]) + 0.06, 0.05, ((p[0] + q[0]) / 2 + n[0] * 0.01, (p[1] + q[1]) / 2 + n[1] * 0.01, ROOF - 0.03), "metal_white_rust", step=2.5, wear=1.4)
        v.box(abs(q[0] - p[0]) + 0.02, abs(q[1] - p[1]) + 0.02, 0.47, ((p[0] + q[0]) / 2 - n[0] * 0.09, (p[1] + q[1]) / 2 - n[1] * 0.09, 3.94), "planks_raw", step=2.5, grain=(q[0] - p[0], q[1] - p[1], 0))
    fascia((-10.7, -1.7), (R0, -1.7), (0, 1), (2, 5))
    fascia((-10.7, 11.3), (-10.7, -1.7), (1, 0), (3,))
    fascia((-20.3, 11.3), (-10.7, 11.3), (0, 1), ())
    fascia((-20.3, -11.3), (-20.3, 11.3), (-1, 0), (2, 6))
    fascia((R0, -11.3), (-20.3, -11.3), (0, -1), (1, 4, 7))
    # soffits
    v.region(rect(-20.25, YB - 0.25, R0 + 1.6, -1.75), (), "plaster_damaged", 2.0, SOFFIT, down=True)
    v.region(rect(-20.25, -1.75, -10.75, YE + 0.25), (), "plaster_damaged", 2.0, SOFFIT, down=True)

    # ---------- slab under everything, edges sloped so that wheels climb it
    o = [(-20.25, -11.25), (12.4, -11.25), (12.4, -1.95), (-10.95, -1.95), (-10.95, 11.25), (-20.25, 11.25)]
    e = kit.offset(o, -0.72)
    for g in (v, c):
        with g.part():
            if g is v:
                D = kit.dens(o, 1.6)
                E = kit.offset(D, -0.72)
                g.region(D, (), "concrete_dirty", 1.6, FL)
                for i in range(len(D)):
                    j = (i + 1) % len(D)
                    g.face([(*D[i], FL), (*E[i], -0.33), (*E[j], -0.33), (*D[j], FL)], "concrete_dirty", out=(D[j][1] - D[i][1], D[i][0] - D[j][0], 1), wear=0.55)
            else:
                P, T = kit.triangulate(o)
                for t in T:
                    g.face([(*P[i], FL) for i in t])
                P, T = kit.triangulate(e)
                for t in T:
                    g.face([(*P[i], -0.33) for i in reversed(t)])
                for i in range(6):
                    j = (i + 1) % 6
                    g.face([(*o[i], FL), (*e[i], -0.33), (*e[j], -0.33), (*o[j], FL)], out=(o[j][1] - o[i][1], o[i][0] - o[j][0], 1))
    for i in range(9):
        x = -10.4 + i * 2.6
        parts.crack(v, [(x, YF, FL), (x + 0.02, YW, FL)], w=0.03)

    # ---------- walls
    T = 0.2
    hA, hB, bA, bB = [], [], [], []
    for n, a0, a1 in ROOMS_A:
        if n == "6":
            hA.append([(a0 + 0.55, FL), (a1 - 0.45, FL), (a1 - 0.35, 1.0), (a1 - 0.62, 1.7), (a1 - 0.5, 2.5), (a1 - 1.0, 3.0), (a1 - 2.1, 3.12), (a1 - 3.0, 2.95), (a1 - 3.9, 3.1), (a0 + 0.8, 2.7),
                       (a0 + 0.4, 2.0), (a0 + 0.62, 1.2)])
            bA.append([(a0 + 0.5, FL), (a1 - 0.6, FL), (a1 - 0.35, 0.8), (a1 - 0.55, 1.9), (a1 - 0.8, 2.7), (a1 - 1.7, 3.05), (a1 - 2.7, 2.9), (a1 - 3.6, 3.15), (a0 + 0.75, 2.85), (a0 + 0.4, 2.1), (a0 + 0.66, 1.1)])
            continue
        if n == "5h":
            m = (a0 + a1) / 2
            hA.append((m - 0.31, m + 0.31, FL, FL + 2.12))
            bA.append((m - 0.2, m + 0.2, 2.0, 2.45))
            continue
        hA += [(a0 + 0.85 - 0.49, a0 + 0.85 + 0.49, FL, FL + 2.12), (a1 - 1.55 - 0.95, a1 - 1.55 + 0.95, 1.1, 2.4)]
        bA.append((a1 - 1.5, a1 - 0.8, 1.9, 2.4))
    for n, a0, a1 in ROOMS_B:
        hB.append((a0 + 0.85 - 0.49, a0 + 0.85 + 0.49, FL, FL + 2.12))
        if n != "LINEN":
            hB.append((a1 - 1.55 - 0.95, a1 - 1.55 + 0.95, 1.1 if n != "OFFICE" else 0.7, 2.4))
        bB.append((a1 - 1.5, a1 - 0.8, 1.9, 2.4))
    kw = dict(out="plaster_pink", inn="plaster_beige", jamb="plaster_pink", step=1.25)
    walls = [((XA1, YF), (XI, YF), hA, [(9.4, 3.0, 0.5, 0.4, 3), (-6.9, 0.6, 0.6, 0.35, 5), (1.7, 3.3, 0.5, 0.35, 6)], (False, False), (0, 0)),
             ((XA0, YB), (XA1, YB), bA, [(-15.5, 1.3, 1.2, 0.8, 8), (-7.0, 2.9, 0.9, 0.5, 9), (9.2, 0.9, 0.9, 0.7, 10)], (True, True), (0.03, 0.03)),
             ((XA1, YB), (XA1, YF), [], [(-7.5, 2.0, 1.0, 1.1, 14)], (True, True), (0.03, 0.03)),
             ((XI, YF), (XI, YE), hB, [(3.2, 0.7, 0.6, 0.4, 15), (-1.2, 3.1, 0.7, 0.4, 16)], (False, True), (0, 0.03)),
             ((XI, YE), (XA0, YE), [(-17.6, -15.6, 1.0, 2.4)], [(-19.2, 2.8, 0.6, 0.6, 18), (-14.6, 0.7, 0.8, 0.4, 19)], (True, True), (0.03, 0.03)),
             ((XA0, YE), (XA0, YB), bB, [(6.4, 1.2, 1.4, 0.9, 21), (-2.4, 2.8, 0.9, 0.6, 22), (-9.2, 1.0, 0.8, 0.8, 23)], (True, True), (0.03, 0.03))]
    for p0, p1, hs, dm, mt, ch in walls:
        v.wall(p0, p1, -0.3, SOFFIT, T, holes=hs, dmg=dm, mit=mt, cham=ch, **kw)
        c.wall(p0, p1, -0.3, SOFFIT + 0.2, T, holes=hs, mit=(False, False))
    # blue band along the foot of the court walls
    for a0, a1 in ((XI + 0.02, -12.45), (-11.45, -11.25), (-9.2, -8.25), (-7.25, -7.05), (-5.0, -4.05), (-3.05, -2.85), (-0.8, 0.27), (0.94, 1.7), (6.3, 6.95), (7.95, 9.4), (11.5, 12.0)):
        v.box(a1 - a0, 0.02, 0.78, ((a0 + a1) / 2, YF + 0.01, FL + 0.39), "plaster_blue", faces="xXYZ", step=1.2, wear=0.8)
    for a0, a1 in ((YF + 0.02, -3.45), (-2.45, -2.2), (0.0, 0.65), (1.65, 1.9), (3.9, 4.75), (5.75, 6.95), (7.95, 8.4), (10.5, 11.0)):
        v.box(0.02, a1 - a0, 0.78, (XI + 0.01, (a0 + a1) / 2, FL + 0.39), "plaster_blue", faces="XyYZ", step=1.2, wear=0.8)
    # cross walls
    for x in (-12.7, -8.6, -4.4, -0.2, 1.4, 6.6):
        m = "plaster_beige" if x < 1 else "plaster_blue"
        vc.box(0.16, YF - YB - 2 * T, SOFFIT, (x, (YF + YB) / 2, 0.0), m, base=True, step=1.6, faces="xX")
    for y in (0.3, 4.4, 6.6):
        vc.box(XI - XA0 - 2 * T, 0.16, SOFFIT, ((XI + XA0) / 2, y, 0.0), "plaster_beige", base=True, step=2.4, faces="yY")
    v.box(XI - XA0 - 2 * T, 0.16, SOFFIT, ((XI + XA0) / 2, YF - 0.1, 0.0), "plaster_beige", base=True, step=2.4, faces="yY")

    # ---------- room fronts
    st = {"3": dict(door=0, lit=True), "4": dict(door=64, hinge=1, tilt=8), "5": dict(door=0), "5h": dict(door=0), "7": dict(door=103, hinge=-1, tilt=-90), "2": dict(door=0, lit=True),
          "1": dict(door=0, tilt=180), "LINEN": dict(door=12, hinge=1), "OFFICE": dict(door=0, lit=True)}
    glass = {"3": ("ok", "ok"), "4": ("broken", "ok"), "5": ("ok", "shards"), "7": ("shards", "gone"), "2": ("ok", "ok"), "1": ("ok", "broken"), "OFFICE": ("ok", "broken", "ok")}
    for rooms, put, N in ((ROOMS_A, lambda a: ((a, YF), (0, 1)), (0, 1)), (ROOMS_B, lambda a: ((XI, a), (1, 0)), (1, 0))):
        for k, (n, a0, a1) in enumerate(rooms):
            if n == "6":
                continue
            wc = facade(v, vc, c, n, a0, a1, put, k, st[n])
            if n in ("5h", "LINEN"):
                continue
            p, nn = put(wc)
            z0 = 1.1 if n != "OFFICE" else 0.7
            with v.facing((*p, z0), nn):
                b = ((-1.05, 0.2, 1.08, 0.42, 0.2), (-1.02, 0.75, 1.06, 0.62, 0.22, "planks_dark"), (-1.07, 1.05, 1.03, 1.12, 0.2)) if n == "7" else None
                parts.window(v, 1.9, 2.4 - z0, 2 if n != "OFFICE" else 3, 1, "metal_white_rust", 0.09, glass[n], 7 + k, "concrete", boards=b)
                if n in ("3", "2"):
                    curtain(v, 1.8, 1.2, -0.17, 0.05, -0.9, 0.9, k)
                elif n in ("4", "5", "1"):
                    curtain(v, 1.8, 1.2, -0.17, 0.05, -0.9, -0.25 + 0.2 * k, k)
            if n != "OFFICE":
                with vc.facing((*p, 0.42), nn):
                    with vc.at(0.1, 0, 0):
                        parts.aircon(v, 0.7, 0.44, 0.36, seed=k + 3)
                        c.box(0.7, 0.36, 0.44, (0, 0.18, 0.22))
                v.stain((p[0] + nn[0] * 0.3, p[1] + nn[1] * 0.3, 0.15), (0.6, 0.6, 0.35), 0.45)
    # window of the office gable, bathroom windows at the back
    with v.facing((-16.6, YE, 1.0), (0, 1)):
        parts.window(v, 2.0, 1.4, 2, 1, "metal_white_rust", 0.09, ("ok", "broken"), 30, "concrete")
        curtain(v, 1.8, 1.3, -0.17, 0.05, 0.2, 0.95, 4)
    for q in bA:
        if len(q) == 4 and isinstance(q[0], float) and q[1] - q[0] > 0.6:
            with v.facing(((q[0] + q[1]) / 2, YB, q[2]), (0, -1)):
                parts.louvre_window(v, 0.7, 0.5, 5, seed=int(q[0] * 3) & 7, gone=(2,) if q[0] > 0 else ())
    for q in bB:
        with v.facing((XA0, (q[0] + q[1]) / 2, q[2]), (-1, 0)):
            parts.louvre_window(v, 0.7, 0.5, 5, seed=int(q[0] * 3) & 7, gone=(1, 3) if q[0] > 2 else ())
    for x in (-10.6, -2.6, 9.9):
        v.tube([(x, YB - 0.07, 0.0), (x, YB - 0.07, 3.6), (x, YB - 0.42, 3.75), (x, YB - 0.42, 4.75)], 0.05, 7, "metal_dark_rust")
    for y in (8.6, 2.0):
        v.tube([(XA0 - 0.07, y, 0.0), (XA0 - 0.07, y, 3.3)], 0.05, 7, "metal_white_rust")
    with v.facing((-18.9, YB, 0), (0, -1)):
        parts.meter(v, 1.6, 1.7)

    # ---------- walkway posts with their boomerang braces, one kicked out
    def post(x, y, d, lean=0.0):
        with vc.at(x, y, 0.0, rx=lean * d[1], ry=lean * d[0]):
            c.box(0.14, 0.14, SOFFIT, (0, 0, 0), base=True)
            v.box(0.11, 0.11, SOFFIT - FL, (0, 0, FL), "metal_white_rust", base=True, c=0.012, step=1.2, uvrand=True)
            v.box(0.26, 0.26, 0.03, (0, 0, FL), "metal_dark_rust", base=True)
            for k in (-1, 1):
                a = [(d[0] * 0.05 * k, d[1] * 0.05 * k, 2.75), (d[0] * 0.75 * k, d[1] * 0.75 * k, SOFFIT - 0.02)]
                v.bar(a[0], a[1], 0.06, 0.09, "metal_white_rust", up=(d[1], d[0], 0), c=0.008)
    for x, l in ((-7.0, 0), (-2.9, 0), (1.1, 0), (6.95, 0), (11.5, 7)):
        post(x, YW - 0.15, (1, 0), l)
    post(-11.2, YW - 0.15, (1, 0))
    for y in (2.0, 6.2, 10.7):
        post(XW - 0.15, y, (0, 1))
    for (x, y, r, lit) in ((-9.6, -2.9, 0, True), (-1.0, -2.9, 0, False), (9.0, -2.9, 0, True), (-11.9, 0.0, 90, False), (-11.9, 8.4, 90, True)):
        with v.at(x, y, SOFFIT, rz=r):
            parts.tube_light(v, 1.3, lit, 0 if x != -1.0 else 9)
    with v.facing((-11.0, 7.45, 2.75), (1, 0)):
        with v.at(0, -0.35, 0):
            v.box(1.7, 0.05, 0.68, (0, 0, 0.33), "planks_dark", grain=(1, 0, 0), c=0.008)
            v.sign("motel_office", 1.66, 0.65, 0.0265, 0.005, nx=2)
            for x in (-0.7, 0.7):
                parts.chain(v, (x, 0, 0.66), (x, 0, 0.98))

    # ---------- room 6: what the shell left of it
    v.region(rect(1.5, YB + T, 6.5, YF - T), (), "plaster_damaged", 1.6, 3.25, down=True)
    v.stain((4.0, -7.4, FL), (2.4, 2.2, 0.6), 0.5)
    v.stain((4.0, -7.4, 3.2), (2.6, 2.6, 0.7), 0.55)
    with v.at(1.95, -9.4, FL, rz=3, ry=0):
        with v.at(0.0, 0, 0.0, ry=68):
            v.box(1.9, 1.45, 0.22, (-1.05, 0, 0.16), "fabric", c=0.05, uvrand=True, step=0.6)
    v.box(0.05, 1.5, 0.95, (6.46, -6.0, FL), "planks_dark", base=True, c=0.01)
    v.box(0.5, 0.45, 0.55, (6.25, -4.75, FL), "planks_dark", base=True, c=0.012)
    with v.at(6.25, -4.75, FL + 0.55):
        v.lathe([(0.08, 0), (0.03, 0.02), (0.05, 0.16), (0.02, 0.3)], 7, "chrome")
        v.lathe([(0.17, 0.26), (0.11, 0.5)], 8, "fabric")
        v.rod((0, 0, 0.29), (0, 0, 0.45), 0.008, 3, "chrome", caps=False)
        v.bar((-0.12, 0, 0.44), (0.12, 0, 0.44), 0.012, 0.004, "chrome", caps=False)
    with v.facing((1.48, -6.3, 1.55), (1, 0)):
        with v.at(ry=11):
            v.box(0.95, 0.03, 0.66, (0, 0.015, 0), "planks_dark", c=0.01)
            v.box(0.82, 0.01, 0.53, (0, 0.034, 0), "plaster_blue")
    # ragged edge of the blown wall: studs and lath
    for x, z0, z1, l in ((2.05, 2.6, 3.6, 4), (3.3, 2.95, 3.7, -7), (4.9, 3.0, 3.7, 5), (6.05, 2.4, 3.6, -3)):
        for y in (YF - 0.1, YB + 0.1):
            with v.at(x, y, z1, ry=l):
                v.board((0, 0, 0), (0, 0, z0 - z1 - v.rng.uniform(0.0, 0.35)), 0.09, 0.05, "planks_raw", up=(0, 1, 0), jag=(0, 0.14))
    parts.rubble(v, [(1.6, -4.4, 2.1, -3.2), (5.9, -4.4, 6.5, -3.0), (1.7, -11.1, 2.2, -10.4), (5.9, -11.1, 6.5, -10.3)], (0.08, 0.26), 26, ("plaster_pink", "brick_old", "concrete_cracked"), 5, FL)

    # ---------- the room that came down: stumps of its walls under the ramp, rafters, rubble
    def under(x):
        return ramp_z(x) - 0.4
    for (p, q, y, sd) in ((12.0, 17.6, YB, 3), (12.0, 16.4, YF, 4)):
        L = [12.0 + (q - 12.0) * i / 14 for i in range(15)]
        top = [(x, max(0.15, min(SOFFIT, under(x)) - abs(fbm((x, sd, 0), 0.9, 3)) * 1.0 * (x - 12) / 4)) for x in L]
        a, b = ((12.0, y), (q, y)) if y == YB else ((q, y), (12.0, y))
        v.wall(a, b, -0.3, SOFFIT, T, "plaster_pink", "plaster_beige", (), top, 0.9, mit=(False, False), ends=(y != YB, y == YB), cham=(0, 0))
        c.wall(a, b, -0.3, SOFFIT, T, top=[top[0], top[4], top[8], top[14]], mit=(False, False))
    for i, x in enumerate((12.9, 14.1, 15.2, 16.4, 17.7, 19.0, 20.2)):
        z = ramp_z(x) - 0.17
        a = math.degrees(math.atan2(ramp_z(x + 0.1) - ramp_z(x - 0.1), 0.2))
        for y0, y1 in ((-11.3 - v.rng.uniform(0.1, 0.7), -9.5), (-1.7 + v.rng.uniform(0.1, 0.8), -3.6)):
            v.board((x, y0, z - 0.02), (x, y1, z), 0.07, 0.2, "planks_raw", up=(-math.sin(math.radians(a)), 0, math.cos(math.radians(a))), jag=(v.rng.uniform(0.08, 0.3), 0))
    # torn border of the ramp: deck boards that stick out from under the felt, below wheel height
    for i in range(30):
        x = 11.0 + i * 0.36
        for y, d in ((-1.7, 1), (-11.3, -1)):
            if v.rng.random() < 0.3:
                continue
            e = v.rng.uniform(0.02, 0.35)
            z = ramp_z(x) - 0.045
            a = math.atan2(ramp_z(x + 0.1) - ramp_z(x - 0.1), 0.2)
            v.board((x, y - d * 0.5, z), (x, y + d * e, z - 0.01), 0.3, 0.025, "planks_raw", up=(-math.sin(a), 0, math.cos(a)), jag=(0, v.rng.uniform(0.0, 0.16)))
    parts.rubble(v, [(12.4, -12.4, 21.0, -11.4), (12.6, -1.6, 21.0, -0.7), (13.0, -10.6, 16.0, -4.2)], (0.08, 0.34), 44, ("plaster_pink", "brick_old", "concrete_cracked", "roof_bitumen"), 9)
    for i in range(7):
        x, y = v.rng.uniform(13, 21), v.rng.choice((-1.1, -11.9)) + v.rng.uniform(-0.4, 0.4)
        a = v.rng.uniform(0, 3.1)
        v.board((x, y, 0.02), (x + math.cos(a) * 1.5, y + math.sin(a) * 0.4, 0.03 + v.rng.uniform(0, 0.2)), 0.16, 0.03, "planks_raw", jag=(0.2, 0.1), twist=6)

    # ---------- on the roof, out of the way
    for x, y, h in ((-18.8, -9.9, 0.7), (-9.5, -10.4, 0.5), (-1.5, -10.4, 0.6), (-19.0, 7.8, 0.6)):
        parts.vent_pipe(v, x, y, ROOF, h, lean=v.rng.uniform(-6, 6))
    parts.antenna(v, -19.4, 10.2, ROOF, 2.3, 5)
    with vc.at(-18.6, -3.4, ROOF, rz=3):
        c.box(1.4, 1.1, 0.95, base=True)
        v.box(1.35, 1.05, 0.8, (0, 0, 0.12), "metal_white_rust", base=True, c=0.03, step=0.7)
        for x in (-0.55, 0.55):
            for y in (-0.4, 0.4):
                v.box(0.08, 0.08, 0.14, (x, y, 0), "metal_dark_rust", base=True)
        for i in range(6):
            with v.at(0, 0.53, 0.26 + i * 0.1, rx=-30):
                v.box(1.1, 0.004, 0.085, (0, 0, 0), "metal_grey", wear=0.5)
        v.lathe([(0.36, 0.92), (0.36, 0.98), (0.3, 0.99)], 14, "metal_dark_rust")

    # ---------- court side clutter
    with vc.facing((XI, 6.05, FL), (1, 0)):
        with vc.at(-0.02, 0.04, 0, rz=2):
            parts.soda_machine(v, c)
    with v.at(7.45, YF + 0.62, FL, rx=17, rz=-3):
        v.box(1.5, 0.22, 1.95, (0, 0, 0), "fabric", base=True, c=0.06, step=0.6)
    v.stain((7.45, YF + 0.5, 1.4), (0.5, 0.5, 0.4), 0.4)
    with v.at(-5.9, -2.35, FL, rz=28, rx=-90):      # television, face down where it landed
        v.box(0.72, 0.5, 0.5, (0, 0, 0.25), "planks_dark", c=0.03)
        v.box(0.5, 0.02, 0.38, (0.08, 0.255, 0.27), "glass_dark", c=0.01)

    # ---------- the sign tower at the corner of the court
    tx, ty = -8.6, 9.6
    v.box(3.0, 1.1, 2.6, (tx, ty, -0.3), "brick_old", base=True, step=0.9, c=0.02)
    v.box(3.2, 1.3, 0.14, (tx, ty, 2.3), "concrete", base=True, c=0.025, step=1.2)
    c.box(3.2, 1.25, 2.74, (tx, ty, -0.3), base=True)
    with vc.at(tx, ty, 0, ry=0.8):
        for x in (-1.15, 1.15):
            c.box(0.24, 0.24, 13.2, (x, 0, 0), base=True)
            v.box(0.22, 0.22, 11.2, (x, 0, 2.4), "metal_dark_rust", base=True, c=0.02, step=1.6)
        for z in (4.2, 5.8):
            v.box(2.3, 0.1, 0.14, (0, 0, z), "metal_rust")
        v.bar((-1.1, 0, 4.2), (1.1, 0, 5.8), 0.06, 0.06, "metal_rust", up=(0, 1, 0))
        w, h, z0 = 4.4, 5.5, 7.0
        c.box(w + 0.16, 0.5, h + 0.16, (0, 0, z0 + h / 2))
        for a, b, sx, sz in ((0, z0 - 0.04, w + 0.16, 0.08), (0, z0 + h + 0.04, w + 0.16, 0.08), (-w / 2 - 0.04, z0 + h / 2, 0.08, h), (w / 2 + 0.04, z0 + h / 2, 0.08, h)):
            v.box(sx, 0.5, sz, (a, 0, b), "metal_blue", c=0.015, step=1.1)
        for r in (0, 180):
            with v.at(rz=r):
                v.sign("motel", w, h, 0.22, z0, nx=4, nz=5)
        parts.neon_on(v, "motel", "motel", w, h, z0, 0.3, "neon_pink", (), 0.028, 0.6)
        parts.neon_on(v, "motel", "no1", w, h, z0, 0.29, "neon_red", (), 0.017, 0.95, 4)
        parts.neon_on(v, "motel", "vacancy", w, h, z0, 0.29, "neon_red", (1, 5), 0.017, 0.95, 4)
        parts.neon_on(v, "motel", "no2", w, h, z0, 0.29, "neon_red", (1,), 0.017, 0.95, 4)
        parts.neon_on(v, "motel", "reason", w, h, z0, 0.29, "neon_red", (), 0.017, 0.95, 4)
        ring = kit.circle(1.0, 22)
        for x, y in ring[2::6]:
            v.rod((x * 1.24, 0.215, z0 + h * (1 - 0.452) + y), (x * 1.24, 0.29, z0 + h * (1 - 0.452) + y), 0.01, 3, "steel", caps=False)
        v.tube([(x * 1.24, 0.3, z0 + h * (1 - 0.452) + y * 1.0) for x, y in ring], 0.022, 5, "neon_blue", closed=True, up=(0, 1, 0))
        # star that nobody can switch off
        v.rod((0, 0, z0 + h), (0, 0, z0 + h + 0.8), 0.05, 6, "metal_dark_rust")
        with v.at(0, 0, z0 + h + 1.0, rx=20, rz=15):
            v.ball(0.26, (0, 0, 0), 9, 5, "metal_yellow_rust")
            G = (1 + 5 ** 0.5) / 2
            for q in [(0, a, b * G) for a in (-1, 1) for b in (-1, 1)] + [(a, b * G, 0) for a in (-1, 1) for b in (-1, 1)] + [(a * G, 0, b) for a in (-1, 1) for b in (-1, 1)]:
                d = kit.Vector(q).normalized()
                L = 1.0 if abs(q[2]) > 1.2 else 0.78
                v.rod(d * 0.2, d * L, 0.014, 4, "metal_yellow_rust", caps=False)
                parts.bulbs(v, [tuple(d * L)], 0.055, 5, 0.8, int(abs(q[0] * 7 + q[1] * 3 + q[2])), normal=tuple(d), socket=False)
    v.cable((tx - 1.2, ty, 6.6), (-12.0, 9.4, 4.3), 0.4, 0.016, 6)
    parts.CH = 1.0
    return s
