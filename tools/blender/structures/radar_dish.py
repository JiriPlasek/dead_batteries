"""Radar dish: a bowl of 44 m across and 8 m deep, tilted 14 degrees toward +Y, where its lip is 1.4 m above the ground and a curved
apron leads up to it. The far lip is 12 m up. The bottom of the bowl is 2.1 m below the ground: the terrain needs a pit of R 15 round
(0, 6.35), 3.2 m deep; the foundation ring hides it.
"""
import math

import a51
import kit
import parts
from a51 import body, linspace, quad, rise_fixed, strip, wallface
from kit import Vector, clamp, lerp, rad

IDS = ["radar_dish"]
SHOTS = {"radar_dish": dict(night=True, views=[(24, 9, 66, (0, 4, 5.5), 28), (150, 10, 62, (0, -2, 5.5), 30), (200, 38, 60, (0, 0, 3), 32)],
                            cars=[(2.0, 30.0, 0, 172), (-9, 10.5, -1.0, 150, -12, 0)], hole=[(15 * math.sin(rad(a)), 6.35 + 15 * math.cos(rad(a))) for a in range(0, 360, 10)])}

RR, DEEP, TILT, LOW, T = 22.0, 8.0, 14.0, -2.08, 0.4
RS = (RR * RR + DEEP * DEEP) / (2 * DEEP)
BETA = math.degrees(math.asin(RR / RS))
AX = Vector((0, math.sin(rad(TILT)), math.cos(rad(TILT))))          # the way the dish looks
E1, E2 = Vector((1, 0, 0)), Vector((0, math.cos(rad(TILT)), -math.sin(rad(TILT))))
RIMC = Vector((0, 0, LOW + RS - (RS - DEEP) * math.cos(rad(TILT))))
CEN = RIMC + AX * (RS - DEEP)
VERTEX = CEN - AX * RS
NPHI, NB = 96, 11
APR = 45.0                      # the apron reaches this far to each side
RING_R, RING_C = 18.0, Vector((0, CEN.y, 0))
LEGS = (75.0, 142.0, 285.0)


def on(beta, phi, r=RS):
    """Point of the dish: beta degrees from its middle, phi degrees round it, 0 = low lip in front, 90 = +X."""
    b, p = rad(beta), rad(phi)
    return CEN + (AX * -math.cos(b) + (E1 * math.sin(p) + E2 * math.cos(p)) * math.sin(b)) * r


def look(beta, phi):
    return (CEN - on(beta, phi)).normalized()


def lip(phi):
    return on(BETA, phi)


def way(phi):
    """Out over the lip, square to it and in the surface."""
    b, p = rad(BETA), rad(phi)
    return AX * math.sin(b) + (E1 * math.sin(p) + E2 * math.cos(p)) * math.cos(b)


def under(x, y, r=RS + T):
    """Height of the back of the dish over a place on the ground."""
    q = r * r - x * x - (y - CEN.y) ** 2
    return CEN.z - math.sqrt(max(0.0, q))


def apron_line(phi):
    """[(distance out from the lip, height)] from the toe to the lip."""
    L = rise_fixed(lip(phi).z, 20.0, 10.0, 10.0, 6, 3, 6)
    U = L[-1][0]
    return [(U - u, z + a51.dip(u) * (1 - u / U)) for u, z, _ in L]


def shell(g):
    phis = [360.0 * j / NPHI for j in range(NPHI)]
    P = [[on(BETA * i / NB, f) for f in phis] for i in range(NB + 1)]
    Q = [[on(BETA * i / NB, f, RS + T) for f in phis] for i in range(NB + 1)]
    body(g, P, Q, mat="metal_panels" if a51.GREY else "plaster_white", under="metal_grey", wrap=True, edges="", panel=(2, 4), uv=lambda p, i, j: (p.x, p.y), seed=4, wear=0.05)
    # the lip: round where it is an edge, sharp where the apron joins it
    prof = a51.nose(0.25, 4)
    with g.part(b=0.5):
        for j in range(NPHI):
            f0, f1 = phis[j], phis[j] + 360.0 / NPHI
            mid = (f0 + f1) / 2
            rows = []
            for f in (f0, f1):
                p, t, n = lip(f), way(f), look(BETA, f)
                front = abs((f + 180) % 360 - 180) <= APR + 1e-6 and abs((mid + 180) % 360 - 180) < APR
                rows.append(([p] if front else [p + t * a + n * b for a, b in prof]) + [on(BETA, f, RS + T)])
            for a, b in zip(range(len(rows[0]) - 1), range(1, len(rows[0]))):
                g.face([rows[0][a], rows[0][b], rows[1][b], rows[1][a]], "metal_dark_rust", out=way(mid), smooth=True, wear=0.5)


def apron(g):
    n = int(2 * APR / 360 * NPHI)
    phis = [-APR + 2 * APR * j / n for j in range(n + 1)]
    P = []
    lines = [apron_line(f) for f in phis]
    for i in range(len(lines[0])):
        r = []
        for f, L in zip(phis, lines):
            p = lip(f)
            d = Vector((p.x, p.y, 0)).normalized()
            q = p + d * L[i][0]
            r.append(Vector((q.x, q.y, L[i][1])))
        P.append(r)
    Q = [[Vector((p.x, p.y, -0.5)) for p in r] for r in P]
    body(g, P, Q, mat="concrete_panel", side="concrete", bottom=g.iscol, edges="uUvV", panel=(4, 4), uv=lambda p, i, j: (p.x, p.y), seed=6, wear=0.1, rows=1 if g.iscol else 2)
    return P


def ring_wall(g):
    """Foundation under the dish, from one side of the apron round the back to the other."""
    f0 = 59.4
    A = [f0 + (360 - 2 * f0) * i / 48 for i in range(49)]
    R = []
    for f in A:
        r = []
        for q in (RING_R, RING_R - 1.0):
            x, y = q * math.sin(rad(f)), CEN.y + q * math.cos(rad(f))
            r.append((Vector((x, y, -0.6)), Vector((x, y, under(x, y) + 0.12))))
        R.append(r)
    with g.part():
        for i, (a, b) in enumerate(zip(R, R[1:])):
            o = Vector((math.sin(rad((A[i] + A[i + 1]) / 2)), math.cos(rad((A[i] + A[i + 1]) / 2)), 0))
            s0, s1 = i * RING_R * rad(A[1] - A[0]), (i + 1) * RING_R * rad(A[1] - A[0])
            k = 1 if g.iscol else 2
            for e in range(k):
                q = [a[0][0].lerp(a[0][1], e / k), b[0][0].lerp(b[0][1], e / k), b[0][0].lerp(b[0][1], (e + 1) / k), a[0][0].lerp(a[0][1], (e + 1) / k)]
                g.face(q, "concrete_panel", [(s0, q[0].z), (s1, q[1].z), (s1, q[2].z), (s0, q[3].z)], out=o, smooth=True)
            if g.iscol:
                g.face([a[1][0], b[1][0], b[1][1], a[1][1]], out=-o)
                g.face([a[0][1], b[0][1], b[1][1], a[1][1]], out=(0, 0, 1))
                g.face([a[0][0], b[0][0], b[1][0], a[1][0]], out=(0, 0, -1))
        if g.iscol:
            for r in (R[0], R[-1]):
                g.face([r[0][0], r[1][0], r[1][1], r[0][1]])


FOCUS = VERTEX + AX * 15.4


def BUILD(_):
    s = a51.Thing("radar_dish", seed=521, reach=5.0, rise=1.0, rays=30, grime=0.4)
    v, c, vc = s.v, s.c, s.vc
    for g in (v, c):
        shell(g)
        apron(g)
        ring_wall(g)
    # what carries the feed horn, and what holds the high side up
    for f in LEGS:
        a = on(BETA, f, RS + T * 0.5) + way(f) * 0.35
        c.bar(a - (FOCUS - a).normalized() * 0.4, FOCUS, 0.5, 0.5)
    c.bar(FOCUS - AX * 1.6, FOCUS + AX * 1.6, 1.6, 1.6)
    for sg in (-1, 1):
        for top, foot in (((sg * 8.0, -15.0), (sg * 6.0, -14.6)),):
            z = under(*top) + 0.1
            c.bar((foot[0], foot[1], -0.5), (top[0], top[1], z), 0.7, 0.7)
    print("RIDE radar_dish low lip %.2f at y %.2f, high lip %.2f at y %.2f, lowest %.2f at y %.2f, launch %.1f deg, apron toe y %.2f, focus %s, facets %.2f / %.2f deg" % (
        lip(0).z, lip(0).y, lip(180).z, lip(180).y, CEN.z - RS, CEN.y, BETA + TILT, lip(0).y + apron_line(0)[0][0], tuple(round(q, 1) for q in FOCUS), BETA / NB, 360 / NPHI))
    if a51.GREY:
        for f in LEGS:
            a = on(BETA, f, RS + T * 0.5) + way(f) * 0.35
            v.bar(a, FOCUS, 0.4, 0.4, "metal_grey")
        v.bar(FOCUS - AX * 1.6, FOCUS + AX * 1.6, 1.6, 1.6, "metal_grey")
        for sg in (-1, 1):
            v.bar((sg * 6.0, -14.6, -0.5), (sg * 8.0, -15.0, under(sg * 8.0, -15.0) + 0.1), 0.6, 0.6, "metal_grey")
        return s
    dress(s)
    return s


def on_facet(fi, fj):
    """Place on the flat pieces the bowl is made of: ring fi (0..NB), column fj (0..NPHI)."""
    i, j = min(NB - 1, int(math.floor(fi + 1e-9))), int(math.floor(fj + 1e-9))
    a, b = clamp(fi - i), clamp(fj - j)
    q = [[on(BETA * (i + di) / NB, 360.0 * (j + dj) / NPHI) for dj in (0, 1)] for di in (0, 1)]
    return q[0][0].lerp(q[0][1], b).lerp(q[1][0].lerp(q[1][1], b), a)


def nor(fi, fj):
    return look(BETA * fi / NB, 360.0 * fj / NPHI)


def ringline(fi, j0=0, j1=NPHI):
    J = range(j0, j1 + 1)
    return [on_facet(fi, j) for j in J], [nor(fi, j) for j in J]


def dress(s):
    v = s.v
    # 24 petals in three rings, screwed together
    for j in range(0, NPHI, 4):
        I = range(1 if j % 8 == 0 else 3, NB + 1)
        strip(v, [on_facet(i, j) for i in I], [nor(i, j) for i in I], 0.10, "iron_dark", lift=0.005)
    for i in (3, 6, 9):
        strip(v, *ringline(i), 0.10, "iron_dark", lift=0.005)
    ln = RS * rad(BETA / NB)
    strip(v, *ringline(NB - 0.24 / ln), 0.42, "edge_white", lift=0.012)
    a, b = 34, 62                                                              # the lip one leaves by
    strip(v, *ringline(NB - 0.95 / ln, a, b), 0.8, "hazard", lift=0.010)
    f = lambda q, t: (6.5 + 1.5 * t, 39.0 + 18.0 * q)
    a51.curved_mark(v, "please_hold", lambda q, t: on_facet(*f(q, t)), lambda q, t: nor(*f(q, t)), 18, 3, lift=0.008)
    # emblem in the middle, where the floodlight points, on a black disc: the thing has a pupil
    with v.part(b=0.5):
        for i0, i1 in ((0.0, 1.0), (1.0, 2.0), (2.0, 2.3)):
            for j in range(0, NPHI, 4):
                q = [(i0, j), (i1, j), (i1, j + 4), (i0, j + 4)]
                v.face([on_facet(x, y) + AX * 0.007 for x, y in q], "iron_dark", out=AX)
    sheet, uv, _ = a51.shape("emblem")
    R, m = [0.0, 1.0, 2.0], 24
    with v.part():
        for i in range(2):
            for j in range(m):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                P = [on_facet(R[x], y * NPHI / m) + AX * 0.012 for x, y in q]
                W = [(0.5 - 0.5 * R[x] / 2.0 * math.sin(math.tau * y / m), 0.5 - 0.5 * R[x] / 2.0 * math.cos(math.tau * y / m)) for x, y in q]
                v.face(P, "sign_" + sheet, [(lerp(uv[0], uv[2], x), lerp(uv[1], uv[3], y)) for x, y in W], out=AX)
    # the way up
    A = [apron_line(-APR + 2 * APR * j / 24) for j in range(25)]

    def ap(i, j):
        p = lip(-APR + 2 * APR * j / 24)
        q = p + Vector((p.x, p.y, 0)).normalized() * A[j][i][0]
        return Vector((q.x, q.y, A[j][i][1]))
    n = len(A[0])
    up = lambda i, j: Vector((0, 0.25, 1))
    for j in (0, 24):
        k = 1 if j == 0 else -1
        L = [ap(i, j).lerp(ap(i, j + k), 0.12) for i in range(n)]
        strip(v, L, [up(i, j) for i in range(n)], 0.3, "edge_white", lift=0.012)
    L = [ap(n - 2, j).lerp(ap(n - 1, j), 0.45) for j in range(25)]
    strip(v, L, [(0, 0.05, 1)] * 25, 0.6, "hazard", lift=0.012)
    # lights along the lip, on its outer edge
    P, N = [], []
    for f in range(52, 309, 16):
        P.append(lip(f) + way(f) * 0.245 - look(BETA, f) * 0.22)
        N.append(way(f))
    a51.bulbs(v, P, N, 0.10, "lamp_sodium")
    # ribs behind, from the foundation to the lip
    top = BETA - 0.6
    for f in range(60, 301, 15):
        b0 = next((q / 4 for q in range(8, 160) if (on(q / 4, f, RS + T) - Vector((0, CEN.y, 0))).xy.length > RING_R + 0.1), None)
        if b0 is None or b0 > top - 3:
            continue
        k = max(2, round((top - b0) / 6))
        B = [lerp(b0, top, i / k) for i in range(k + 1)]
        side = (E1 * math.cos(rad(f)) - E2 * math.sin(rad(f)))
        for i in range(k):
            d0, d1 = (lerp(0.75, 0.22, (B[i + e] - 14) / (BETA - 14)) for e in (0, 1))
            a, b = on(B[i], f, RS + T - 0.02), on(B[i + 1], f, RS + T - 0.02)
            c, d = on(B[i + 1], f, RS + T + d1), on(B[i], f, RS + T + d0)
            a51.sheet2(v, [a, b, c, d], "metal_grey", side, wear=0.3)
            a51.sheet2(v, [d - side * 0.13, c - side * 0.13, c + side * 0.13, d + side * 0.13], "metal_grey", -look(B[i], f), wear=0.5)
    for q in (BETA - 5.0,):
        F = [f for f in range(60, 301, 15)]
        for f0, f1 in zip(F, F[1:]):
            a, b = on(q, f0, RS + T + 0.3), on(q, f1, RS + T + 0.3)
            v.bar(a, b, 0.14, 0.2, "metal_grey", up=look(q, f0), caps=False)
    # what the high side stands on
    for sg in (-1, 1):
        z = under(sg * 8.0, -15.0) + 0.1
        a, b = Vector((sg * 6.0, -14.6, -0.5)), Vector((sg * 8.0, -15.0, z))
        v.bar(a, b, 0.66, 0.66, "metal_grey", c=0.03)
        v.bar(a.lerp(b, 0.09), a.lerp(b, 0.33), 0.69, 0.69, "hazard", caps=False)
        for d in (-1, 1):
            q = a.lerp(b, 0.62)
            x, y = sg * 8.0 + d * 1.9, -14.6
            v.bar(q, (x, y, under(x, y) + 0.05), 0.2, 0.2, "metal_grey", caps=False)
    # feed horn on its three legs, with the floodlight that lights the bowl
    for f in LEGS:
        a = on(BETA, f, RS + T * 0.5) + way(f) * 0.35
        d = (FOCUS - a).normalized()
        a51.lattice(v, a - d * 0.3, FOCUS - d * 0.7, 0.44, 0.44, 3, 12, 0.055, "paint_white", up=way(f))
        v.bar(a - d * 0.45, a + d * 0.35, 0.6, 0.6, "metal_grey", c=0.03)
    with v.at(m=a51.Matrix.Translation(FOCUS) @ kit.frame(AX, (0, 1, 0))):
        v.lathe([(0.0, -1.25), (0.42, -1.25), (0.74, -1.62), (0.80, -1.62), (0.80, -1.5), (0.46, -0.95), (0.46, -0.7), (0.76, -0.62), (0.76, 0.5), (0.62, 0.62), (0.62, 1.2),
                 (0.0, 1.32)], 14, "paint_white", mats=["lamp_flood", "paint_white", "paint_white", "metal_grey", "metal_grey", "metal_grey"] + ["paint_white"] * 5, smooth=False)
        v.lathe([(0.775, -0.2), (0.775, 0.2)], 14, "paint_red")
    q = FOCUS + AX * 1.28
    a51.beacon(v, q, 0.2)
    s.lamp(FOCUS - AX * 1.75, -AX, "flood")
    s.lamp(q + Vector((0, 0, 0.8)), (0, 0, -1), "red")
    # round the back: a door, a light, and a request
    y = CEN.y - RING_R
    zt = under(0, y) + 0.12
    with v.facing((0, y, 0), (0, -1)):
        v.box(1.5, 0.16, 2.3, (0, 0.0, 1.15), "metal_dark_rust")
        v.box(1.2, 0.06, 2.1, (0, 0.10, 1.07), "mil_green", c=0.02)
        v.box(1.2, 0.02, 0.3, (0, 0.135, 0.3), "hazard")
        v.rod((0.42, 0.2, 0.95), (0.42, 0.2, 1.3), 0.02, 5, "steel")
        for x in (-2.6, 2.6):                                                  # cables go in
            v.box(0.5, 0.1, 0.7, (x, 0.03, 1.5), "metal_grey", c=0.02)
            v.rod((x, 0.05, 0.0), (x, 0.05, 1.2), 0.05, 5, "metal_grey", caps=False)
    a51.caged_lamp(v, (1.25, y + 0.03, 2.0), (0, -1), "lamp_warm", 0.13)
    s.lamp((1.0, y - 1.0, 2.2), (0, -0.4, -1), "warm")
    f0, st = 59.4, (360 - 2 * 59.4) / 48

    def ringpt(k, z):
        i = min(47, int(math.floor(k + 1e-9)))
        P = [Vector((RING_R * math.sin(rad(f0 + st * (i + e))), CEN.y + RING_R * math.cos(rad(f0 + st * (i + e))), z)) for e in (0, 1)]
        return P[0].lerp(P[1], clamp(k - i))
    for k0 in (13, 28):
        g = lambda q, t, k0=k0: ringpt(k0 + 7 - 7 * q, lerp(1.0, 1.9, t))
        h = lambda q, t, k0=k0: Vector((math.sin(rad(f0 + st * (k0 + 7 - 7 * q))), math.cos(rad(f0 + st * (k0 + 7 - 7 * q))), 0))
        a51.curved_mark(v, "speak_up", g, h, 7, 1, lift=0.008)
    print("ring wall top %.2f" % zt)
