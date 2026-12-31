"""What the painter of the sky left at the edge of the table, seen from the size of a car (one metre here is about 1.7 cm on the table).
Front = +Y (the game's -Z).

rim_lamp        clip-on picture lamp for the top edge of the plywood. Origin on the inner edge of the flat top; +Y = into the map, -Y = outwards
                over the board. No collision, no lamp_ empty
paint_pot_glow  tester pot on its side, mouth to the front, the glow paint has run out of it. The lid lies beside it
paint_pot_blue  the same, empty and dried up
paint_stirrer   optional, belongs to paint_pot_blue (same place, same turn): the stick leans on the pot from -X and is a jump, 4.4 m up at 30 degrees
paint_brush     12.8 m, lies flat; one can drive along its handle, from the end (-Y) up and down again over the bristles
"""
import math

import a51
import kit
from a51 import curve, flat, linspace
from base_vehicles import loft_y, sym
from kit import Vector, clamp, lerp, rad

IDS = ["rim_lamp", "paint_pot_glow", "paint_pot_blue", "paint_stirrer", "paint_brush"]
SHOTS = {
    "rim_lamp": dict(night=True, views=[(62, 6, 15, (0, 1.0, 1.4), 32), (24, -9, 13, (0, 1.6, 1.6), 32), (215, 16, 15, (0, 0.6, 1.2), 32)], cars=[(2.6, -1.2, 0, 90)]),
    "paint_pot_glow": dict(night=True, views=[(38, 11, 21, (0.4, 0.6, 1.6), 32), (96, 7, 19, (0, 0, 1.8), 30), (188, 24, 21, (0, 0.4, 1.2), 32)], cars=[(3.9, -3.4, 0, 20)]),
    "paint_pot_blue": dict(night=True, views=[(38, 11, 21, (0.4, 0.6, 1.6), 32), (262, 7, 19, (0, 0, 1.8), 30)], cars=[(3.9, -3.4, 0, 20)]),
    "paint_stirrer": dict(night=True, views=[(20, 9, 27, (-4, 0, 2.2), 32), (292, 17, 26, (-4, 0, 1.6), 32)], cars=lambda: [(-7.0, -0.9, stick_z(-7.0) + 0.02, -90, 17, 0)], also=[("paint_pot_blue", (0, 0, 0, 0))]),
    "paint_brush": dict(night=True, views=[(52, 15, 19, (0, 0, 0.4), 32), (222, 13, 19, (0, 0, 0.4), 32)], cars=lambda: [(0.0, -1.4, 0.62, 0), (3.2, 2.6, 0, 200)]),
}


# ------------------------------------------------------------------------------------------------- lamp

def rim_lamp():
    s = a51.Thing("rim_lamp", seed=951, reach=1.4, rise=0.3, rays=20, grime=0.2, sharp=42.0)
    v = s.v
    M, R, L = "chrome", "paint_red", "lamp_warm"
    # clip: a jaw that lies on the board and hooks over its round edge, a lever, a spring between them
    v.box(1.15, 2.5, 0.14, (0, -1.27, 0.08), R, c=0.03)
    q = [(0.0, 0.10), (0.68, -0.30), (0.98, -1.06), (0.99, -1.62)]
    for a, b in zip(q, q[1:]):
        v.bar((0, a[0], a[1]), (0, b[0], b[1]), 1.15, 0.12, R, up=(0, 0.6, 0.8))
    v.bar((0, 0.02, 0.24), (0, -2.75, 1.26), 0.95, 0.12, R)
    v.cyl(0.25, 1.3, (-0.65, -0.72, 0.44), 9, M, axis=(1, 0, 0))
    # neck
    K = [(-0.40, 0.55), (-0.52, 1.35), (-0.36, 2.10), (0.16, 2.70), (1.05, 3.05), (2.10, 3.10), (3.05, 2.92), (3.80, 2.62), (4.28, 2.30)]
    v.tube([(0, y, z) for y, z in K], 0.085, 6, M)
    v.cyl(0.17, 0.42, (0, -0.42, 0.52), 8, M)
    # shade: looks back and down at the wall; its slits show the light from far away as well
    d = Vector((0, -0.60, -0.80))
    n = 14
    A = [rad(360.0 * (i + 0.5) / n) for i in range(n)]
    with v.at(m=kit.Matrix.Translation((0, 4.42, 2.22)) @ kit.frame(d, (1, 0, 0))):
        ring = lambda r, h: [(r * math.cos(a), r * math.sin(a), h) for a in A]
        prof = [(0.12, -0.30), (0.30, -0.22), (0.32, 0.18), (0.46, 0.44), (0.98, 1.16), (1.02, 1.26)]
        with v.part():
            for (r0, h0), (r1, h1) in zip(prof, prof[1:]):
                a, b = ring(r0, h0), ring(r1, h1)
                for i in range(n):
                    j = (i + 1) % n
                    v.face([a[i], a[j], b[j], b[i]], R, out=(a[i][0] + a[j][0], a[i][1] + a[j][1], -0.5), smooth=True, wear=0.2)
            v.face(ring(0.12, -0.30), M, out=(0, 0, -1))
        a, b = ring(1.02, 1.26), ring(0.40, 0.50)
        with v.part():
            for i in range(n):
                j = (i + 1) % n
                v.face([a[i], a[j], b[j], b[i]], L, out=(-(a[i][0] + a[j][0]), -(a[i][1] + a[j][1]), 1), smooth=True)
            v.face(b, L, out=(0, 0, 1))
        for i in range(0, n, 2):                # slits
            a0, a1 = A[i] + 0.05, A[(i + 1) % n] - 0.05 if i + 1 < n else A[0] + 2 * math.pi - 0.05
            m = (a0 + a1) / 2
            o = Vector((math.cos(m), math.sin(m), -0.7))
            k = math.cos((a1 - a0) / 2 + 0.05)
            f = [(r * k * math.cos(t), r * k * math.sin(t), h) for t, r, h in ((a0, 0.52, 0.505), (a1, 0.52, 0.505), (a1, 0.74, 0.815), (a0, 0.74, 0.815))]
            v.face([Vector(p) + o * 0.02 for p in f], L, out=o)
    v.tube([(0, -2.2, 0.2), (0.35, -3.6, 0.05), (-0.25, -5.6, 0.05), (0.2, -7.6, 0.05), (0.1, -9.0, -0.25)], 0.05, 4, M, caps=False)
    return s


# ------------------------------------------------------------------------------------------------- pots

PR, PL, PZ, PY = 2.25, 5.1, 2.0, -4.4           # radius, length, height of its axis (it has sunk in a little), where its bottom is
SKIN = 2.20                                     # radius of the label


def blob(g, c, r, mat, z, seed, n=34, stretch=(1.0, 1.0), holes=()):
    """Flat puddle."""
    rng = kit.random.Random(seed)
    ph = [rng.uniform(0, 6.28) for _ in range(5)]
    P = []
    for i in range(n):
        a = rad(360.0 * i / n)
        q = r * (1 + 0.13 * math.sin(2 * a + ph[0]) + 0.10 * math.sin(3 * a + ph[1]) + 0.07 * math.sin(5 * a + ph[2]) + 0.04 * math.sin(8 * a + ph[3]))
        P.append((c[0] + q * math.cos(a) * stretch[0], c[1] + q * math.sin(a) * stretch[1]))
    V, T = kit.triangulate(kit.ccw(P), [], None)
    for t in T:
        g.face([(V[i][0], V[i][1], z) for i in t], mat, out=(0, 0, 1))
    return P


def lid(s, at, rz, mat, seed):
    """Lid on the ground, right way up, with paint on it."""
    v, c = s.v, s.c
    with v.at(at[0], at[1], 0.0, rz=rz):
        v.lathe([(2.28, -0.05), (2.30, 0.10), (2.26, 0.30), (2.18, 0.34), (2.04, 0.32), (1.98, 0.18), (1.80, 0.16), (1.72, 0.27), (0.004, 0.28)], 28, "steel", wear=0.3)
        blob(v, (0.15, -0.2), 0.92, mat, 0.295, seed, 20)
        blob(v, (-0.95, 0.85), 0.24, mat, 0.295, seed + 1, 9)
    with c.at(at[0], at[1], 0.0, rz=rz):
        c.lathe([(2.95, -0.06), (2.22, 0.33), (0.004, 0.33)], 20)
        c.face([(2.95 * math.cos(rad(18 * i)), 2.95 * math.sin(rad(18 * i)), -0.06) for i in range(20)], out=(0, 0, -1))


def pot(s, label, base, paint, seed):
    """Tin on its side, mouth to +Y."""
    v, c = s.v, s.c
    M = kit.Matrix.Translation((0, PY, PZ)) @ kit.frame((0, 1, 0), (0, 0, 1))
    prof = [(0.004, 0.16), (1.92, 0.16), (2.02, 0.0), (2.18, 0.0), (PR, 0.12), (SKIN, 0.30), (SKIN, PL - 0.42), (PR, PL - 0.26), (PR, PL - 0.06), (2.16, PL), (2.02, PL), (2.0, PL - 0.10), (2.09, PL - 0.30), (2.09, 0.34), (0.004, 0.32)]
    with v.at(m=M):
        v.lathe(prof, 32, mats=["steel"] * 5 + [base] + ["steel"] * 8, wear=0.25)
    with c.at(m=M):
        c.lathe([(0.004, 0.0), (2.2, 0.0), (PR, 0.12), (PR, PL - 0.05), (2.16, PL), (2.05, PL), (2.05, 0.3), (0.004, 0.3)], 24)
    # label, three times round: on both sides the writing runs along the tin, so that one can read it now that it lies
    sheet, uv, k = a51.shape(label)
    w = PL - 0.80
    h = w / k
    d = h / SKIN                                # angle it takes
    Ys = lambda a: PY + 0.36 + (PL - 0.86) * a
    on = lambda a, y, r=SKIN: Vector((r * math.cos(a), y, PZ + r * math.sin(a)))
    nn = lambda a: Vector((math.cos(a), 0, math.sin(a)))
    for sg in (1, -1):
        e0 = rad(24.0)                          # middle of the writing, up from level
        ang = lambda b, sg=sg: (e0 + (b - 0.5) * d) if sg > 0 else math.pi - (e0 + (b - 0.5) * d)
        # seen from +X the right hand is +Y
        a51.decal(v, sheet, lambda a, b, sg=sg: on(ang(b), Ys(a if sg > 0 else 1 - a)), lambda a, b, sg=sg: nn(ang(b)), 2, 8, 0.012, uv=uv)
    for i in range(14):                         # what ran down it while it still stood
        rng = kit.random.Random(seed * 50 + i)
        a = rad(360.0 * i / 14 + rng.uniform(-9, 9))
        if PZ + SKIN * math.sin(a) < 0.35:
            continue
        L, w2 = rng.uniform(0.5, 2.1) * (1.0 if math.sin(a) > 0.8 or math.sin(a) < -0.1 else 0.42), rng.uniform(0.10, 0.19)
        y1 = PY + PL - 0.04
        y0 = y1 - 0.45 - L
        pr = lambda y: (PR + 0.012) if y > PY + PL - 0.32 else SKIN + 0.026
        st = [(y1, 1.7), (PY + PL - 0.26, 1.2), (PY + PL - 0.44, 1.0), (y0 + 0.35, 0.8), (y0 + 0.12, 1.0), (y0, 0.35)]
        with v.part():
            for (ya, ka), (yb, kb) in zip(st, st[1:]):
                f = [on(a - w2 * ka / 2, ya, pr(ya)), on(a + w2 * ka / 2, ya, pr(ya)), on(a + w2 * kb / 2, yb, pr(yb)), on(a - w2 * kb / 2, yb, pr(yb))]
                a51.quad(v, f, paint, out=nn(a), smooth=True)
    with v.at(m=M), v.part():                   # round the mouth
        rng = kit.random.Random(seed + 7)
        n = 32
        r1 = [2.12 + rng.uniform(-0.05, 0.05) for _ in range(n)]
        for i in range(n):
            j = (i + 1) % n
            p = lambda r, t: (r * math.cos(rad(360 * t / n)), r * math.sin(rad(360 * t / n)), PL + 0.012)
            v.face([p(2.01, i), p(2.01, i + 1), p(r1[j], i + 1), p(r1[i], i)], paint, out=(0, 0, 1))
    return on


def paint_pot_glow():
    s = a51.Thing("paint_pot_glow", seed=961, reach=2.0, rise=0.5, rays=28, grime=0.35, sharp=40.0)
    v = s.v
    P = "glow_paint"
    pot(s, "glo_side", "paint_black", P, 961)
    ym = PY + PL
    # what is left in it, the tongue over its lip, the puddle
    v.face([(-0.72, PY + 0.33, 0.034), (0.72, PY + 0.33, 0.034), (0.72, ym - 0.32, 0.034), (-0.72, ym - 0.32, 0.034)], P, out=(0, 0, 1))
    v.face([(-0.62, ym - 0.33, 0.036), (0.62, ym - 0.33, 0.036), (1.05, ym + 1.6, 0.036), (-1.05, ym + 1.6, 0.036)], P, out=(0, 0, 1))
    blob(v, (0.25, ym + 2.95), 2.35, P, 0.030, 3, 40, (1.12, 1.0))
    for i, (x, y, r) in enumerate(((-3.3, ym + 2.0, 0.26), (3.4, ym + 4.6, 0.20), (-2.5, ym + 5.2, 0.34), (-3.0, ym + 5.7, 0.13), (2.7, ym + 0.5, 0.17), (0.6, ym + 5.9, 0.15))):
        blob(v, (x, y), r, P, 0.028, 20 + i, 10)
    lid(s, (4.55, 1.3), 25, P, 31)
    s.lamp((0.2, ym + 2.8, 1.5), (0, 0, -1), "green")
    return s


def paint_pot_blue():
    s = a51.Thing("paint_pot_blue", seed=971, reach=2.0, rise=0.5, rays=28, grime=0.45, sharp=40.0)
    v = s.v
    P = "paint_sky"
    pot(s, "sky_side", "plastic_blue", P, 972)
    blob(v, (0.0, PY + 2.3), 1.35, P, 0.034, 5, 26, (0.52, 1.35))                   # dried up on its lower side
    a51.floor_ring(v, P, 2.0, 2.24, 0.018, 40, 28.0, 322.0, c=(-0.9, PY + PL + 3.3))  # where it stood before
    for i, (x, y, r) in enumerate(((-3.4, 2.2, 0.22), (1.9, 2.0, 0.16), (2.1, 5.6, 0.28), (-3.6, 5.4, 0.12))):
        blob(v, (x, y), r, P, 0.016, 40 + i, 10)
    lid(s, (4.5, 0.6), -40, P, 51)
    return s


# ------------------------------------------------------------------------------------------------- stick

SW, ST = 0.95, 0.22                             # half its width, how thick it is


def stick_line(step=1.0):
    """[(x, z, angle)]: rises toward +X, touches the pot, goes on for another 0.8 m."""
    a1 = 30.0
    zt = PZ + (PR + 0.01 + ST) * math.cos(rad(a1)) - 0.0
    xt = -(PR + 0.01 + ST) * math.sin(rad(a1))
    z0 = 6.0 * (1 - math.cos(rad(12.0)))
    R = (zt - z0) / (math.cos(rad(12.0)) - math.cos(rad(a1)))
    L = curve([("a", 6.0, 12.0), ("a", R, a1 - 12.0), ("l", 0.8)], step=step)
    k = max(i for i, p in enumerate(L) if p[2] < rad(a1) - 1e-6) + 1
    x0 = xt - L[k][0]
    return [(u + x0, z + a51.dip(u, 1.0), a) for u, z, a, _ in L]


def stick_z(x):
    return a51.height_at([(p[0], p[1]) for p in stick_line()], x)


def paint_stirrer():
    s = a51.Thing("paint_stirrer", seed=981, reach=1.6, rise=0.4, rays=28, grime=0.35)
    v, c = s.v, s.c
    L = stick_line()
    Y = -1.75                                   # on the middle of the tin
    for g, ys in ((v, (-SW, 0.0, SW)), (c, (-SW, SW))):
        P = [[(x, Y + y, z) for y in ys] for x, z, a in L]
        Q = [[(x + math.sin(a) * ST, Y + y, z - math.cos(a) * ST) for y in ys] for x, z, a in L]
        a51.body(g, P, Q, mat="planks_raw", wear=0.2, swap=True)
    x0 = L[0][0]
    on = lambda x, y, e=0.012: Vector((x, Y + y, stick_z(x) + e))
    rng = kit.random.Random(3)                  # so far it has been in the paint
    n = 12
    E = [x0 + 3.1 + rng.uniform(-0.45, 0.45) for _ in range(n + 1)]
    with v.part():
        xs = [p[0] for p in L if p[0] < x0 + 3.6]
        for i in range(n):
            ya, yb = lerp(-SW, SW, i / n), lerp(-SW, SW, (i + 1) / n)
            for xa, xb in zip(xs, xs[1:]):
                p, q = min(xb, E[i]), min(xb, E[i + 1])
                if p <= xa + 0.02 or q <= xa + 0.02:
                    continue
                v.face([on(xa, ya), on(xa, yb), on(q, yb), on(p, ya)], "paint_sky", out=(-0.2, 0, 1), smooth=True)
    sheet, uv, k = a51.shape("stir")
    w = 6.6
    h = w / k * 1.15
    xa = x0 + 4.4
    # to be read by somebody who stands in front of the mouth of the tin: his right hand is -X
    a51.decal(v, sheet, lambda a, b: on(xa + w * (1 - a), h * (0.5 - b), 0.0), lambda a, b: (-0.35, 0, 0.94), 10, 1, 0.012, uv=uv)
    v.face([on(L[-1][0] - 0.5, -SW), on(L[-1][0] - 0.02, -SW), on(L[-1][0] - 0.02, SW), on(L[-1][0] - 0.5, SW)], "edge_white", out=(0, 0, 1))
    blob(v, (x0 + 0.25, Y), 1.25, "paint_sky", 0.018, 61, 24, (0.8, 1.15))
    print("RIDE paint_stirrer from x %.1f to %.1f, lip %.2f high, %.1f wide" % (L[0][0], L[-1][0], L[-1][1], 2 * SW))
    return s


# ------------------------------------------------------------------------------------------------- brush

def paint_brush():
    s = a51.Thing("paint_brush", seed=991, reach=1.4, rise=0.3, rays=28, grime=0.35, sharp=36.0)
    v, c = s.v, s.c
    O = lambda w, h: sym([(0.0, -0.06), (w * 0.80, -0.06), (w, h * 0.30), (w * 0.95, h * 0.66), (w * 0.74, h * 0.96), (0.0, h)])
    # handle: from its end up to the tin
    H = [(-6.40, 0.34, 0.05), (-6.15, 0.50, 0.12), (-5.60, 0.62, 0.26), (-4.90, 0.72, 0.42), (-4.20, 0.79, 0.53), (-3.20, 0.83, 0.59), (-2.00, 0.80, 0.61), (-0.80, 0.74, 0.61), (0.40, 0.70, 0.61), (1.40, 0.72, 0.61), (2.10, 0.79, 0.61), (2.40, 0.82, 0.61)]
    loft_y(v, [(y, O(w, h)) for y, w, h in H], "paint_red", caps=(True, False), wear=0.35)
    F = [(2.40, 0.87, 0.655), (2.52, 0.90, 0.675), (2.64, 0.87, 0.655), (3.62, 0.87, 0.655), (3.74, 0.90, 0.675), (3.86, 0.87, 0.655)]
    loft_y(v, [(y, O(w, h)) for y, w, h in F], "steel", caps=(True, True), wear=0.3)
    for sg in (-1, 1):
        for x in (0.18, 0.5):
            with v.at(sg * x, 3.13, 0.655):
                v.lathe([(0.055, 0.0), (0.04, 0.022), (0.004, 0.026)], 6, "steel")
    # bristles: ridges all along, the paint has crept up between them
    n = 40
    T = [(3.86, 0.83, 0.62), (4.50, 0.86, 0.60), (5.10, 0.85, 0.50), (5.70, 0.82, 0.33), (6.15, 0.79, 0.16), (6.40, 0.74, 0.04)]
    rng = kit.random.Random(9)
    ridge = [(1.0 if i % 2 else 0.955) + rng.uniform(-0.012, 0.012) for i in range(n)]

    def R(w, h, k=1.0):
        Q = []
        for i in range(n):
            a = 2 * math.pi * i / n
            x, z = math.cos(a), math.sin(a)
            r = 1 / (abs(x) ** 3.2 + abs(z) ** 3.2) ** (1 / 3.2)
            Q.append((w * x * r * ridge[i], -0.04 + (h / 2 + 0.02) * (1 + z * r * ridge[i])))
        return Q
    loft_y(v, [(y, R(w, h)) for y, w, h in T], "canvas_tan", caps=(True, True), smooth=False, wear=0.4)
    cut = [4.95 + 0.35 * math.sin(i * 1.7) + rng.uniform(-0.28, 0.28) for i in range(n)]
    ats = lambda y: next((tuple(lerp(a[k], b[k], (y - a[0]) / (b[0] - a[0])) for k in (1, 2)) for a, b in zip(T, T[1:]) if a[0] <= y <= b[0] + 1e-9), T[-1][1:])
    with v.part():
        for i in range(n):
            j = (i + 1) % n
            ys = [None] + [t[0] for t in T if t[0] > 5.45]
            for a, b in zip(ys, ys[1:]):
                pa = R(*ats(cut[i] if a is None else a))[i], R(*ats(cut[j] if a is None else a))[j]
                pb = R(*ats(b))[i], R(*ats(b))[j]
                f = [Vector((pa[0][0], cut[i] if a is None else a, pa[0][1])), Vector((pa[1][0], cut[j] if a is None else a, pa[1][1])), Vector((pb[1][0], b, pb[1][1])), Vector((pb[0][0], b, pb[0][1]))]
                m = sum(f, Vector()) / 4
                o = Vector((m.x, 0, (m.z - ats(m.y)[1] / 2) * 2.2)).normalized()
                a51.quad(v, [p + o * 0.012 for p in f], "paint_sky", out=o, smooth=False)
    blob(v, (0.15, 6.35), 1.45, "paint_sky", 0.018, 8, 30, (0.95, 0.75))
    for i, (x, y, r) in enumerate(((1.7, 5.3, 0.16), (-1.6, 6.9, 0.22), (1.3, 7.7, 0.13))):
        blob(v, (x, y), r, "paint_sky", 0.016, 70 + i, 9)
    # writing along the handle, hole at its end
    sheet, uv, k = a51.shape("sky_dept")
    zt = lambda y: a51.height_at([(a[0], a[2]) for a in H], y)
    w = 5.4
    h = w / k * 1.12
    a51.decal(v, sheet, lambda a, b: Vector((h * (0.5 - b), -3.9 + w * a, zt(-3.9 + w * a) + 0.002)), lambda a, b: (0, 0, 1), 10, 1, 0.012, uv=uv)
    v.face([(0.16 * math.cos(rad(30 * i)), -5.35 + 0.16 * math.sin(rad(30 * i)), zt(-5.35 + 0.16 * math.sin(rad(30 * i))) + 0.012) for i in range(12)], "paint_black", out=(0, -0.2, 1))
    # collision: one smooth body
    K = [(-6.40, 0.40, -0.02)] + [(y, w, h) for y, w, h in H[1:-1]] + [(2.52, 0.88, 0.665), (3.74, 0.88, 0.665)] + [(y, w, h + 0.01) for y, w, h in T[1:-1]] + [(6.40, 0.74, -0.02)]
    P = lambda w, h: sym([(0.0, -0.12), (w * 1.12, -0.12), (w * 1.0, h * 0.45), (w * 0.76, h), (0.0, h)])
    loft_y(c, [(y, P(w, h)) for y, w, h in K], "concrete")
    return s


def BUILD(i):
    return globals()[i]()
