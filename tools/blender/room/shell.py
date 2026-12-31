"""Floor, walls, roof and what runs along them."""
import math
import random

from common import *  # noqa: F401,F403
import common as K
import kit
import parts
import plan as L

DADO = 1.42
X, ZB, ZF = L.X, L.ZB, L.ZF


def floor(g):
    with g.part():
        g.region(rect(-X - 0.2, -ZF - 0.2, X + 0.2, -ZB + 0.2), mat="room_floor", step=0.42, jitter=0.25, seed=4)
    rng = random.Random(5)
    # joints of the slab, cracks
    for z in (-2.6, 1.3, 5.0, 8.75):
        g.box(2 * X, 0.012, 0.001, (0, -z, 0.0006), "room_black", faces="Z")
    for x in (-3.2, 3.2):
        g.box(0.012, ZF - ZB, 0.001, (x, -(ZF + ZB) / 2, 0.0006), "room_black", faces="Z")
    for a, b, n, sd in (((-6.2, 4.6), (-3.2, 6.2), 13, 1), ((0.6, 10.5), (3.2, 8.75), 12, 2), ((3.2, 5.0), (5.6, 3.7), 11, 3), ((-3.2, 8.75), (-4.7, 10.5), 9, 4), ((-1.1, 5.0), (0.8, 6.0), 9, 5), ((4.4, -4.1), (6.2, -5.0), 9, 6)):
        pts = parts.crack_line((a[0], -a[1], 0), (b[0], -b[1], 0), 0.10, n, sd)
        parts.crack(g, pts, w=0.007, lift=0.0012, mat="room_black")
    # stains
    for _ in range(46):
        x, z = rng.uniform(-X, X), rng.uniform(ZB, ZF)
        g.stain((x, -z, 0), rng.uniform(0.25, 0.9), rng.uniform(0.2, 0.55))
    for z in (4.4, 3.95, -4.2):                                      # nineteen years of people round the table
        for i in range(9):
            g.stain((-4 + i, -z, 0), 0.6, 0.18)
    # rain that finds its way under the shutter
    for k, (x, z, rx, rz) in enumerate(((-0.9, 10.38, 0.95, 0.20), (0.95, 10.42, 0.6, 0.15), (-2.35, 10.45, 0.35, 0.12), (-0.35, 9.98, 0.34, 0.10))):
        for q, mat in ((1.0, "room_damp"), (0.78, "room_wet")):
            o = kit.blob(x, -z, rx * q, rz * q, 30 + k, 44, 0.24)
            g.region([(a, max(b, -ZF + 0.01)) for a, b in o], mat=mat, step=0.3, z=0.0012 + 0.0002 * k + (0.0008 if q < 1 else 0))


def tapes(g):
    """The square where arguments are settled: tape on the floor, worn through."""
    rng = random.Random(9)
    x0, x1, z0, z1 = -2.95, 2.95, 4.95, 9.35
    for (a, b) in (((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))):
        a, b = Vector((a[0], -a[1], 0)), Vector((b[0], -b[1], 0))
        d = b - a
        n = d.length
        d.normalize()
        s = Vector((-d.y, d.x, 0))
        t = 0.0
        while t < n:
            q = min(n - t, rng.uniform(0.35, 1.3))
            if rng.random() < 0.88 and q > 0.1:
                o = rng.uniform(-0.007, 0.007)
                p0, p1 = a + d * t, a + d * (t + q - 0.01)
                pts = [p0 + s * (o - 0.024), p1 + s * (o * 0.4 - 0.024), p1 + s * (o * 0.4 + 0.024), p0 + s * (o + 0.024)]
                with g.part():
                    g.face([(*p[:2], 0.0022) for p in pts], "room_tape" if rng.random() < 0.8 else "room_yellow", out=(0, 0, 1), wear=0.5)
            t += q + (rng.uniform(0.02, 0.18) if rng.random() < 0.35 else 0.0)
    # lettering, to be read from the table
    for name, x, z, w in (("disputes", 0.0, 9.62, 2.2), ("onetime", 1.75, 5.22, 1.05)):
        a = K.ATLAS[name]
        h = w * a["h"] / a["w"]
        u = a["uv"]
        yy = -z
        f = 1 if name == "onetime" else -1                               # -1: read when looking to the front
        q = [(x - f * w / 2, yy - f * h / 2), (x + f * w / 2, yy - f * h / 2), (x + f * w / 2, yy + f * h / 2), (x - f * w / 2, yy + f * h / 2)]
        g.face([(*p, 0.0026) for p in q], "sign_room", [(u[0], u[1]), (u[2], u[1]), (u[2], u[3]), (u[0], u[3])], out=(0, 0, 1))


def rug(g):
    """The rug from the front room, 2.9 x 1.93 m, with one corner turned over."""
    W, D = 2.9, 1.93

    def f(u, v):
        x, y = (u - 0.5) * W, (v - 0.5) * D
        z = 0.007 + 0.0035 * kit.fbm((x * 2, y * 2, 3), 1.0, 2, 4)
        z += 0.022 * math.exp(-((x * 0.8 + y * 0.5 - 0.15) / 0.055) ** 2) * kit.smooth(1.25, 0.2, abs(x)) * kit.smooth(0.95, 0.3, abs(y))      # a fold to fall over
        a = (x - W / 2 + 0.24) + (y - D / 2 + 0.20)
        if a > 0:
            r = 0.05
            t = a / 1.414 / r
            q = min(t, 2.6)
            dz, back = r * (1 - math.cos(q)) + max(0, t - 2.6) * r * 0.25, (a / 1.414) - r * math.sin(q) + max(0, t - 2.6) * r * 0.9
            z = min(0.036, z + dz)
            x -= back / 1.414 * 0.9
            y -= back / 1.414 * 0.9
        return (x, y, z)
    us = [i / 44 for i in range(45)]
    vs = [i / 30 for i in range(31)]
    with g.at(0.15, -7.35, 0, rz=3.5):
        g.grid(f, us, vs, "room_rug", uv=lambda u, v: (u, v))
        for s in (0, 1):                                                 # fringe
            for i in range(120):
                v = (i + 0.5) / 120
                p = f(s, v)
                a = g.rng.uniform(-0.5, 0.5)
                e = (p[0] + (1 if s else -1) * 0.05 * math.cos(a), p[1] + 0.05 * math.sin(a), 0.003)
                if p[2] < 0.03:
                    g.face([(p[0], p[1] - 0.004, p[2]), (e[0], e[1] - 0.002, e[2]), (e[0], e[1] + 0.002, e[2]), (p[0], p[1] + 0.004, p[2])], "room_tape", out=(0, 0, 1))


def wall(g, W, opens, patches=(), seed=1, low="room_dado", high="room_plaster", ghosts=()):
    """Inside of a wall in the viewer's flat frame: x to the right 0..W, y up. opens: (x0, x1, y0, y1)."""
    rng = random.Random(seed)
    top = L.EAVES
    xs = sorted({0.0, W, *[o[0] for o in opens], *[o[1] for o in opens]})
    for a, b in zip(xs, xs[1:]):
        o = next((q for q in opens if q[0] <= a + 1e-6 and b <= q[1] + 1e-6), None)
        spans = [(0.0, top)] if o is None else [(0.0, o[2]), (o[3], top)]
        for y0, y1 in spans:
            if y1 - y0 < 0.01:
                continue
            if y0 < DADO:
                g.region(rect(a, y0, b, min(DADO, y1)), mat=low, step=0.40, z=0.0, seed=seed)
                g.box(b - a, 0.05, 0.006, ((a + b) / 2, DADO - 0.015, 0.003), "room_black", faces="yYZ") if y1 > DADO else None
            if y1 > DADO:
                v0 = max(y0, DADO)
                hs = []
                for (px, py, rx, ry, sd) in patches:
                    if a < px - rx * 1.5 and px + rx * 1.5 < b and v0 < py - ry * 1.5 and py + ry * 1.5 < y1:
                        hs.append(kit.ccw(kit.blob(px, py, rx, ry, sd, 34, 0.55)))
                g.region(rect(a, v0, b, y1), hs, mat=high, step=0.42, z=0.012, seed=seed + 1)
                for h in hs:
                    n = len(h)
                    for i in range(n):
                        p, q = h[i], h[(i + 1) % n]
                        g.face([(*p, 0.012), (*q, 0.012), (*q, -0.004), (*p, -0.004)], high, out=(p[1] - q[1], q[0] - p[0], 0), wear=0.9)
                    g.region(h, mat="brick_old", step=0.4, z=-0.004, seed=seed + 2)
                if y0 < DADO:
                    g.box(b - a, 0.004, 0.012, ((a + b) / 2, DADO + 0.012, 0.006), high, faces="yZ")
    for (gx, gy, gw, gh) in ghosts:                                     # where a picture kept the smoke off for years
        g.region(rect(gx - gw / 2, gy - gh / 2, gx + gw / 2, gy + gh / 2), mat="room_plaster_clean", step=0.4, z=0.0125)


def walls(g):
    Wx, Wz = 2 * X, ZF - ZB
    with stand(g, -X, ZB, "front"), g.at(rx=90, rz=180):                # back wall, x from the left end
        o, w = L.OFFICE, L.WINDOW
        wall(g, Wx, [(o[0] + X, o[1] + X, o[2], o[3]), (w[0] + X, w[1] + X, w[2], w[3])], [(11.55, 2.25, 0.34, 0.26, 3), (1.55, 2.85, 0.26, 0.2, 9)], 1)
    with stand(g, X, ZF, "back"), g.at(rx=90, rz=180):                  # front wall, seen from inside: x runs to -x
        s = L.SHUTTER
        wall(g, Wx, [(X - s[1], X - s[0], s[2], s[3])], [(2.15, 2.62, 0.42, 0.3, 5), (9.35, 2.95, 0.34, 0.24, 6), (3.6, 1.95, 0.22, 0.2, 8)], 2)
    with stand(g, -X, ZF, "right"), g.at(rx=90, rz=180):                # left wall, from the front end to the back
        wall(g, Wz, [], [(4.62, 3.16, 0.40, 0.22, 11), (6.6, 2.75, 0.36, 0.3, 12), (12.8, 3.05, 0.5, 0.26, 13)], 3, ghosts=((4.7, 2.2, 0.62, 0.86),))
    with stand(g, X, ZB, "left"), g.at(rx=90, rz=180):                  # right wall, from the back end to the front
        wall(g, Wz, [], [(8.8, 2.85, 0.46, 0.32, 14), (13.1, 2.7, 0.44, 0.34, 15), (3.9, 3.1, 0.4, 0.24, 16)], 4)
    # kerb, wall heads, smoke
    for z, s, (a, b) in ((ZB, 1, (-X, L.OFFICE[0])), (ZB, 1, (L.OFFICE[1], X)), (ZF, -1, (-X, L.SHUTTER[0])), (ZF, -1, (L.SHUTTER[1], X))):
        g.box(b - a, 0.03, 0.10, ((a + b) / 2, -(z + s * 0.015), 0.05), "room_black", c=0.006, step=0.8, faces="yYZ")
    for s in (-1, 1):
        g.box(0.03, ZF - ZB, 0.10, (s * (X - 0.015), -(ZF + ZB) / 2, 0.05), "room_black", c=0.006, step=0.8, faces="xXZ")
        g.channel((s * (X - 0.002), -ZB, 3.64), (s * (X - 0.002), -ZF, 3.64), 0.07, 0.13, 0.01, "room_metal_green", flip=(s < 0), step=2.0)
    for x in [i * 0.8 - 6 for i in range(16)]:
        for z in (ZB, ZF):
            g.stain((x, -z, 3.75), (0.9, 0.5, 0.9), 0.42)
    for z in [i * 0.8 - 6 for i in range(22)]:
        for x in (-X, X):
            g.stain((x, -z, 3.75), (0.5, 0.9, 0.9), 0.42)
    rng = random.Random(3)
    for _ in range(26):                                                 # water down the walls
        s = rng.choice((-1, 1))
        z = rng.uniform(ZB, ZF)
        for k in range(5):
            g.stain((s * X, -z, 3.6 - k * 0.3), (0.2, 0.09 + 0.02 * k, 0.24), 0.34)


def roof(g):
    L0, L1 = ZB - 0.35, ZF + 0.35
    sl = math.atan2(L.RIDGE - L.EAVES, X)
    run = (X + 0.35) / math.cos(sl)

    def sheet(s, z0, z1, u0, u1, lift, mat, seed):
        """Corrugated sheet on one side: u runs down the slope from the ridge."""
        pit = 0.1465
        n = max(2, int(round((z1 - z0) / pit * 4)))
        zs = [z0 + (z1 - z0) * i / n for i in range(n + 1)]
        c, si = math.cos(sl), math.sin(sl)
        rows = []
        for u in (u0, (u0 + u1) / 2, u1):
            rows.append([(s * (u * c), -z, L.RIDGE + 0.10 - u * si + lift + 0.018 * math.sin(z / pit * math.tau) + 0.004 * kit.fbm((u, z, seed), 0.7, 2, seed)) for z in zs])
        with g.part():
            for j in range(2):
                for i in range(n):
                    g.face([rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]], mat, [(zs[i], u0 + j * (u1 - u0) / 2), (zs[i + 1], u0 + j * (u1 - u0) / 2), (zs[i + 1], u0 + (j + 1) * (u1 - u0) / 2), (zs[i], u0 + (j + 1) * (u1 - u0) / 2)],
                           out=(0, 0, -1), smooth=True)
    rng = random.Random(21)
    m = 9
    for s in (-1, 1):
        for i in range(m):
            z0, z1 = lerp(L0, L1, i / m), lerp(L0, L1, (i + 1) / m) + 0.12
            clear = (s, i) in ((1, 2), (-1, 5))
            for j, (a, b) in enumerate(((0.05, run * 0.52), (run * 0.50, run))):
                sheet(s, z0, z1, a, b, 0.012 * (i % 2) - 0.014 * j, "room_skylight" if clear and j == 0 else rng.choice(("room_corrugated", "room_corrugated", "room_corrugated_rust")), i * 3 + j)
    for s in (-1, 1):                                                   # cap over the gap at the ridge
        for k in range(12):
            y0, y1 = -lerp(L0, L1, k / 12), -lerp(L0, L1, (k + 1) / 12)
            t = L.RIDGE + 0.10 + 0.045 - 0.004 * (k % 2)
            g.face([(0, y0, t), (0, y1, t), (s * 0.26 * math.cos(sl), y1, t - 0.26 * math.sin(sl)), (s * 0.26 * math.cos(sl), y0, t - 0.26 * math.sin(sl))], "room_corrugated_rust", out=(0, 0, -1))
    # purlins, and the trusses under them
    c, si = math.cos(sl), math.sin(sl)
    for s in (-1, 1):
        for k in range(7):
            u = 0.12 + k * (run - 0.45) / 6
            p = (s * u * c, 0, L.RIDGE + 0.015 - u * si)
            g.bar((p[0], -L0 + 0.0, p[2]), (p[0], -L1, p[2]), 0.05, 0.10, "room_boards", up=(s * si, 0, c), c=0.004, step=2.4)
    for z in L.TRUSS:
        y = -z
        for d in (-0.035, 0.035):                                       # double angles with a gap, the plates sit in it
            f = d > 0
            g.angle((-X + 0.02, y + d * 0.35, L.EAVES), (X - 0.02, y + d * 0.35, L.EAVES), 0.07, 0.008, "room_metal_green", up=(0, 1 if f else -1, 0), flip=f, step=2.4)
            for s in (-1, 1):
                g.angle((s * (X - 0.02), y + d * 0.35, L.EAVES + 0.03), (0, y + d * 0.35, L.RIDGE - 0.10), 0.07, 0.008, "room_metal_green", up=(0, 1 if f else -1, 0), flip=f if s < 0 else not f, step=2.4)
        h = lambda x: L.EAVES + (L.RIDGE - 0.10 - L.EAVES) * (1 - abs(x) / X)       # noqa: E731
        nodes = [0.0, 2.2, 4.3]
        g.bar((0, y, L.EAVES), (0, y, L.RIDGE - 0.1), 0.05, 0.02, "room_metal_green", up=(0, 1, 0))
        for s in (-1, 1):
            for a, b in ((0.0, 1.55), (1.55, 2.2), (2.2, 3.4), (3.4, 4.3), (4.3, 5.2)):
                low_a = nodes.count(a) > 0
                p0 = (s * a, y, L.EAVES) if low_a else (s * a, y, h(a))
                p1 = (s * b, y, h(b)) if low_a else (s * b, y, L.EAVES)
                g.bar(p0, p1, 0.045, 0.02, "room_metal_green", up=(0, 1, 0))
            for x, top in ((2.2, 0), (4.3, 0), (1.55, 1), (3.4, 1), (5.2, 1)):
                zc = h(x) - 0.05 if top else L.EAVES + 0.05
                with g.at(s * x, y - 0.005, zc, rx=90):
                    g.plate([(-0.13, -0.07), (0.13, -0.07), (0.08, 0.08), (-0.08, 0.08)] if not top else [(-0.13, 0.06), (-0.07, -0.09), (0.07, -0.09), (0.13, 0.06)], 0.010, "room_metal_green")
                    for bx in (-0.07, 0, 0.07):
                        for q in (0.010, 0.0):
                            g.bolt((bx, -0.03 if not top else 0.02, q), (0, 0, 1 if q else -1), 0.010, 0.008, "room_metal_green")
            g.box(0.30, 0.18, 0.02, (s * (X - 0.13), y, L.EAVES - 0.045), "room_metal_green", c=0.003)
            g.box(0.24, 0.30, 0.16, (s * (X - 0.10), y, L.EAVES - 0.135), "concrete_dirty", c=0.012)
        with g.at(0, y - 0.005, L.EAVES + 0.03, rx=90):
            g.plate([(-0.2, -0.06), (0.2, -0.06), (0.12, 0.12), (-0.12, 0.12)], 0.010, "room_metal_green")
    # gables: sheet on rails
    for z, s in ((ZB, 1), (ZF, -1)):
        n = 88
        xs = [-X + 2 * X * i / (n * 1) for i in range(n + 1)]
        with g.part():
            for a, b in zip(xs, xs[1:]):
                if min(L.RIDGE - (L.RIDGE - L.EAVES) * abs(q) / X for q in (a, b)) < L.EAVES + 0.001:
                    continue
                fa, fb = (0.016 * math.sin(q / 0.1465 * math.tau) for q in (a, b))
                ta, tb = (L.RIDGE + 0.1 - (L.RIDGE - L.EAVES) * abs(q) / X for q in (a, b))
                g.face([(a, -(z - s * 0.06) + fa, L.EAVES - 0.05), (b, -(z - s * 0.06) + fb, L.EAVES - 0.05), (b, -(z - s * 0.06) + fb, tb), (a, -(z - s * 0.06) + fa, ta)], "room_corrugated", [(a, 0), (b, 0), (b, tb), (a, ta)], out=(0, -s, 0), smooth=True)
        g.box(2 * X, 0.24, 0.06, (0, -(z - s * 0.10), L.EAVES + 0.0), "concrete_dirty", c=0.008, step=1.2)
        g.bar((-4.3, -(z - s * 0.02), 4.35), (4.3, -(z - s * 0.02), 4.35), 0.05, 0.08, "room_metal_green")


def ceiling_things(g, lamp_group=True):
    """Conduit and lamps under the roof."""
    for x, z, dead in ((-1.9, 6.1, False), (1.9, 6.1, False), (-1.9, 8.5, False), (1.9, 8.5, True)):
        batten(g, x, z, dead, "room_tube_dying" if (x, z) == (-1.9, 8.5) else "lamp_cold")       # strip_3: the game makes it flicker
    # wiring for them along the truss at z 6.6, down the right wall to the switches
    pipe(g, [(-1.9, -6.52, 3.75), (6.33, -6.52, 3.75), (6.33, -6.52, 1.52)], 0.010, "room_metal", clips=1.1, normal=(0, -1, 0))
    for x in (-1.9, 1.9):
        g.box(0.075, 0.05, 0.075, (x, -6.53, 3.75), "room_metal", c=0.006)
        for s in (-1, 1):
            wire(g, droop((x, -6.53, 3.72), (x + 0.02, -(6.6 + s * 0.95), 3.33), 0.22), 0.0045)


def batten(g, x, z, dead=False, tube="lamp_cold"):
    """Twin strip lamp of 1.5 m on chains, the tubes behind a cracked clip or without one."""
    y = 3.24
    with g.at(x, -z, y, ry=0.8 if dead else 0.0):
        g.box(0.11, 1.52, 0.045, (0, 0, 0.055), "room_metal", c=0.006)
        for s in (-1, 1):                                               # wings of the reflector
            g.face([(s * 0.05, -0.75, 0.032), (s * 0.05, 0.75, 0.032), (s * 0.125, 0.75, 0.002), (s * 0.125, -0.75, 0.002)], "room_enamel", out=(0, 0, -1))
            g.face([(s * 0.05, -0.75, 0.034), (s * 0.05, 0.75, 0.034), (s * 0.125, 0.75, 0.004), (s * 0.125, -0.75, 0.004)], "room_metal", out=(0, 0, 1))
        g.box(0.10, 1.5, 0.002, (0, 0, 0.031), "room_enamel", faces="z")
        for s in (-1, 1):
            lit = not (dead and s < 0) and not dead
            g.rod((s * 0.032, -0.72, 0.008), (s * 0.032, 0.72, 0.008), 0.0125, 8, tube if lit else "room_ivory")
            for e in (-1, 1):
                g.box(0.028, 0.02, 0.04, (s * 0.032, e * 0.735, 0.014), "room_ivory", c=0.004)
                if not lit:
                    g.rod((s * 0.032, e * 0.70, 0.008), (s * 0.032, e * 0.66, 0.008), 0.0128, 8, "room_black", caps=False)
        for e in (-0.55, 0.55):
            top = L.RIDGE - (L.RIDGE - L.EAVES) * abs(x) / X - 0.06 - y
            chain_links(g, (0, e, 0.08), (0, e, top), 0.024, 0.003, "metal_dark_rust", 4, 6)


def window(g):
    """Steel window in the back wall, the shop's neon seen from behind, rain, and the yard."""
    x0, x1, y0, y1 = L.WINDOW
    w, h, cx = x1 - x0, y1 - y0, (x0 + x1) / 2
    t = 0.24
    for (sx, sy, sz, p) in ((t, w + 0.3, 0.05, None),):
        pass
    # reveals, sill, frame
    g.box(0.02, t, h, (x0 - 0.01, 6 + t / 2, y0 + h / 2), "room_plaster", faces="X")
    g.box(0.02, t, h, (x1 + 0.01, 6 + t / 2, y0 + h / 2), "room_plaster", faces="x")
    g.box(w, t, 0.02, (cx, 6 + t / 2, y1 + 0.01), "room_plaster", faces="z")
    g.box(w + 0.16, t + 0.06, 0.045, (cx, 6 + t / 2 - 0.07, y0 - 0.0225), "room_wood", c=0.008, step=0.4)
    fy = 6 + 0.12
    m = "room_metal_green"
    for a, b in (((x0, y0 + 0.02), (x1, y0 + 0.02)), ((x0, y1 - 0.02), (x1, y1 - 0.02))):
        g.bar((a[0], fy, a[1]), (b[0], fy, b[1]), 0.05, 0.04, m, up=(0, 0, 1), c=0.004)
    for i, x in enumerate((x0 + 0.02, x0 + w / 4, cx, x0 + 3 * w / 4, x1 - 0.02)):
        g.bar((x, fy, y0), (x, fy, y1), 0.04 if i in (0, 2, 4) else 0.026, 0.05, m, up=(0, 1, 0), c=0.004)
    g.bar((x0, fy, y0 + h * 0.62), (x1, fy, y0 + h * 0.62), 0.05, 0.026, m, up=(0, 0, 1), c=0.004)
    g.box(0.02, 0.03, 0.14, (cx + 0.05, fy - 0.045, y0 + 0.32), "room_brass", c=0.004)
    rng = random.Random(8)
    for _ in range(230):                                                # drops and runs on the outside of the glass
        x, z = rng.uniform(x0 + 0.05, x1 - 0.05), rng.uniform(y0 + 0.05, y1 - 0.05)
        r = rng.uniform(0.0025, 0.006)
        if rng.random() < 0.3:
            q = rng.uniform(0.05, 0.28)
            g.tube([(x, fy + 0.009, z), (x + rng.uniform(-0.004, 0.004), fy + 0.009, max(y0 + 0.03, z - q * 0.5)), (x + rng.uniform(-0.008, 0.008), fy + 0.009, max(y0 + 0.02, z - q))], r * 0.5, 4, "room_puddle", radii=[r * 0.25, r * 0.45, r])
        else:
            g.ball(r, (x, fy + 0.009, z), 5, 3, "room_puddle", sz=1.3)
    # neon: it looks to the street, we see tubes, blocking paint, wires and the transformer
    ny = 6 + 0.055
    with g.at(cx, ny, y0 + 0.10):                                       # facing +Y, that is outside; from here it reads backwards
        for s in (-1, 1):
            g.bar((s * 1.06, 0, -0.02), (s * 1.06, 0, 1.12), 0.018, 0.010, "iron_dark", up=(0, 1, 0))
        for z in (0.22, 0.70):
            g.bar((-1.06, 0, z), (1.06, 0, z), 0.018, 0.010, "iron_dark", up=(0, 1, 0))
        neon(g, "DALE'S", 0.27, "neon_red", -0.28, 0.76, 0.045, 0.0085, 0.24)
        neon(g, "HOBBY HOLE", 0.33, "neon_red", 0.0, 0.28, 0.045, 0.0095, 0.22, dead=(6,), sx=0.86)
        g.tube([(-1.0, 0.045, 0.12), (1.0, 0.045, 0.12)], 0.0095, 6, "neon_red")
        for x in (-0.8, -0.3, 0.25, 0.75):
            g.rod((x, 0.0, 0.12), (x, 0.045, 0.12), 0.006, 5, "room_ivory")
        wire(g, [(-0.95, 0.03, 0.12), (-1.02, -0.03, 0.02), (-0.98, -0.05, -0.08)], 0.005)
        wire(g, [(0.7, 0.02, 0.80), (0.55, -0.02, 0.62), (0.2, -0.02, 0.60), (-0.6, -0.02, 0.60), (-0.98, -0.03, 0.42), (-1.0, -0.05, -0.08)], 0.004)
        g.box(0.26, 0.09, 0.11, (-0.86, -0.07, -0.045), "room_metal_dark", c=0.008)
        g.box(0.10, 0.004, 0.05, (-0.86, -0.117, -0.045), "room_yellow", faces="y")
    # outside: a wall across the yard, wet ground, a street lamp
    g.box(16, 0.3, 5, (3.0, 6 + 5.4, 1.9), "brick_old", faces="y", step=2.0)
    g.box(16, 5.3, 0.02, (3.0, 6 + 2.75, -0.12), "asphalt", faces="Z", step=2.0)
    g.region(kit.blob(2.2, 8.3, 1.5, 0.8, 5, 22, 0.5), mat="room_puddle", step=0.5, z=-0.105)
    g.box(1.3, 0.8, 1.15, (0.9, 6 + 4.6, 0.46), "room_green", c=0.05)
    g.box(1.3, 0.85, 0.10, (0.9, 6 + 4.58, 1.08), "room_green", c=0.03)
    with g.at(4.7, 6 + 3.35, -0.1):
        g.cyl(0.06, 3.7, (0, 0, 0), 10, "room_metal_dark", r2=0.045)
        g.tube(bend_path([(0, 0, 3.68), (0, 0, 3.98), (-0.55, -0.1, 4.02)], 0.2, 5), 0.03, 7, "room_metal_dark")
        g.box(0.42, 0.16, 0.08, (-0.72, -0.12, 4.02), "room_metal_dark", c=0.02, faces="xXyYZ")
        g.box(0.34, 0.12, 0.03, (-0.72, -0.12, 3.97), "lamp_warm", c=0.012)
    for _ in range(170):                                                # rain
        x, y, z = rng.uniform(1.0, 5.4), 6 + rng.uniform(0.5, 3.6), rng.uniform(0.2, 3.6)
        q = rng.uniform(0.08, 0.2)
        g.face([(x - 0.0012, y, z), (x + 0.0012, y, z), (x + 0.0012 + 0.02 * q, y, z + q), (x - 0.0012 + 0.02 * q, y, z + q)], "room_edge", out=(0, -1, 0))


def office_door(g):
    x0, x1, y0, y1 = L.OFFICE
    w, cx = x1 - x0, (x0 + x1) / 2
    for s, x in ((1, x0), (-1, x1)):
        g.box(0.02, 0.24, y1, (x - s * 0.01, 6 + 0.12, y1 / 2), "room_plaster", faces="X" if s > 0 else "x")
    g.box(w, 0.24, 0.02, (cx, 6.12, y1 + 0.01), "room_plaster", faces="z")
    for x in (x0 - 0.035, x1 + 0.035):
        g.box(0.09, 0.03, y1 + 0.07, (x, 6 - 0.013, (y1 + 0.07) / 2), "room_mahogany", c=0.006, step=0.7)
    g.box(w + 0.16, 0.03, 0.09, (cx, 6 - 0.013, y1 + 0.045), "room_mahogany", c=0.006)
    with g.at(cx, 6 + 0.035, 0.01, rz=180):                             # leaf, facing the room
        W, H = w - 0.01, y1 - 0.02
        for x in (-W / 2 + 0.055, W / 2 - 0.055):
            g.box(0.11, 0.045, H, (x, 0, H / 2), "room_mahogany", c=0.004)
        for z, hh in ((0.11, 0.22), (0.98, 0.16), (H - 0.06, 0.12)):
            g.box(W - 0.22, 0.045, hh, (0, 0, z), "room_mahogany", c=0.004)
        g.box(W - 0.22, 0.02, 0.70, (0, 0, 0.56), "room_mahogany", c=0.0)
        g.box(W - 0.32, 0.034, 0.56, (0, 0, 0.56), "room_mahogany", c=0.012)
        z0, z1 = 1.06, H - 0.12
        g.box(W - 0.22, 0.006, z1 - z0, (0, 0, (z0 + z1) / 2), "room_frost", faces="Y")
        for x in (-W / 2 + 0.115, W / 2 - 0.115):
            g.box(0.012, 0.016, z1 - z0, (x, 0.012, (z0 + z1) / 2), "room_mahogany", c=0.003)
        pic(g, "door", 0, (z0 + z1) / 2 + 0.16, 0.0045, 0.46)
        pic(g, "smoking", 0.0, (z0 + z1) / 2 - 0.22, 0.0045, 0.17, 3)
        g.box(0.045, 0.006, 0.20, (W / 2 - 0.055, 0.026, 0.98), "room_brass", c=0.003)
        g.ball(0.026, (W / 2 - 0.055, 0.07, 1.0), 12, 8, "room_brass")
        g.cyl(0.010, 0.05, (W / 2 - 0.055, 0.02, 1.0), 8, "room_brass", axis=(0, 1, 0))
        g.box(W - 0.08, 0.003, 0.19, (0, 0.024, 0.115), "room_brass", c=0.001)


def shutter(g):
    """Roller shutter in the front wall with the frame for its small door."""
    x0, x1, _, H = L.SHUTTER
    wx0, wx1, wy0, wy1 = L.WICKET
    z = -ZF                                                            # Blender y of the wall's face
    m = "room_metal"
    pit = 0.095

    def prof(k):                                                       # one slat: a shallow curve and a lip
        return [(0.000, 0.0), (0.017, 0.018), (0.021, 0.045), (0.015, 0.074), (0.002, 0.086), (0.002, 0.095)]
    ys = z - 0.06
    rng = random.Random(6)
    n = int(H / pit)
    for i in range(n):
        y0 = 0.05 + i * pit
        if y0 + pit > H:
            break
        spans = [(x0 + 0.03, x1 - 0.03)]
        if y0 < wy1 + 0.06:
            spans = [(x0 + 0.03, wx0 - 0.05), (wx1 + 0.05, x1 - 0.03)]
        for a, b in spans:
            cc = kit.cuts(a, b, 0.45)
            pr = prof(i)
            with g.part():
                dent = [0.012 * max(0, kit.fbm((q * 1.3, y0 * 1.7, 2.0), 1.0, 2, 3)) * (1 if y0 < 1.6 else 0.2) for q in cc]
                for j in range(len(cc) - 1):
                    for (d0, h0), (d1, h1) in zip(pr, pr[1:]):
                        g.face([(cc[j], ys + d0 - dent[j], y0 + h0), (cc[j + 1], ys + d0 - dent[j + 1], y0 + h0), (cc[j + 1], ys + d1 - dent[j + 1], y0 + h1), (cc[j], ys + d1 - dent[j], y0 + h1)], m, out=(0, 1, 0), smooth=True,
                               wear=0.5 if (d0, h0) == pr[2] else 0.1)
    a = K.ATLAS["deliveries"]                                          # stencilled across the slats
    U, w = a["uv"], a["w"]
    h = a["h"]
    xl, yl = -0.68 - w / 2, 1.50
    for i in range(n):
        y0 = 0.05 + i * pit
        if y0 + pit < yl or y0 > yl + h:
            continue
        cc = kit.cuts(x0 + 0.03, wx0 - 0.05 if y0 < wy1 + 0.06 else x1 - 0.03, 0.45)
        dent = [0.012 * max(0, kit.fbm((q * 1.3, y0 * 1.7, 2.0), 1.0, 2, 3)) * (1 if y0 < 1.6 else 0.2) for q in cc]
        for j in range(len(cc) - 1):
            p, q = max(cc[j], xl), min(cc[j + 1], xl + w)
            if q - p < 1e-4:
                continue
            dp, dq = (lerp(dent[j], dent[j + 1], (v - cc[j]) / (cc[j + 1] - cc[j])) for v in (p, q))
            up, uq = (lerp(U[2], U[0], (v - xl) / w) for v in (p, q))     # read from inside: left is where x is big
            for (d0, h0), (d1, h1) in zip(prof(i), prof(i)[1:]):
                v0, v1 = (lerp(U[1], U[3], (y0 + v - yl) / h) for v in (h0, h1))
                if h1 - h0 < 1e-5 or y0 + h0 < yl or y0 + h1 > yl + h:
                    continue
                g.face([(p, ys + d0 - dp + 0.0016, y0 + h0), (q, ys + d0 - dq + 0.0016, y0 + h0), (q, ys + d1 - dq + 0.0016, y0 + h1), (p, ys + d1 - dp + 0.0016, y0 + h1)], "sign_room_c", [(up, v0), (uq, v0), (uq, v1), (up, v1)], out=(0, 1, 0), smooth=True)
    g.box(x1 - x0 - 0.06, 0.06, 0.05, ((x0 + x1) / 2, ys + 0.01, 0.03), "room_metal_dark", c=0.006)            # bottom rail
    g.box(wx0 - x0 - 0.08, 0.05, 0.025, ((x0 + wx0) / 2 - 0.02, ys + 0.01, 0.006), "rubber", c=0.004)
    for x, s in ((x0, 1), (x1, -1)):                                   # guides
        g.channel((x + s * 0.035, ys + 0.055, 0), (x + s * 0.035, ys + 0.055, H + 0.02), 0.06, 0.09, 0.006, "room_metal_dark", up=(0, 1, 0), flip=s < 0)
        g.box(0.10, 0.02, H, (x - s * 0.045, z + 0.01, H / 2), "room_metal_dark", c=0.004, step=1.0)
        for q in range(7):
            g.bolt((x - s * 0.06, z + 0.02, 0.2 + q * 0.44), (0, 1, 0), 0.012, 0.009, "iron_dark")
    # frame of the small door, warning paint on its step
    for x in (wx0 - 0.025, wx1 + 0.025):
        g.box(0.05, 0.075, wy1 + 0.05, (x, ys + 0.022, (wy1 + 0.05) / 2), "room_metal_dark", c=0.005, step=0.7)
    g.box(wx1 - wx0 + 0.1, 0.075, 0.05, ((wx0 + wx1) / 2, ys + 0.022, wy1 + 0.028), "room_metal_dark", c=0.005)
    k = 8
    for i in range(k):
        a = wx0 + (wx1 - wx0) * i / k
        g.box((wx1 - wx0) / k, 0.085, 0.05, (a + (wx1 - wx0) / k / 2, ys + 0.022, 0.028), "room_yellow" if i % 2 else "room_black", faces="yYZ", wear=0.8)
    g.box(wx1 - wx0, 0.03, wy1, ((wx0 + wx1) / 2, z - 0.20, wy1 / 2), "room_black", faces="Y")                    # the dark outside, when it opens
    # box with the roll, motor and chain
    g.box(x1 - x0 + 0.34, 0.40, 0.42, ((x0 + x1) / 2, z + 0.20, H + 0.23), "room_metal_dark", c=0.02, step=0.6)
    for x in (x0 - 0.1, (x0 + x1) / 2 - 0.4, (x0 + x1) / 2 + 0.6, x1 + 0.1):
        g.box(0.05, 0.42, 0.44, (x, z + 0.205, H + 0.23), "room_metal_dark", c=0.004)
        for q in (0.08, 0.38):
            g.bolt((x, z + 0.418, H + q), (0, 1, 0), 0.010, 0.008, "iron_dark")
    with g.at(x0 - 0.30, z + 0.02, H + 0.12):
        g.cyl(0.10, 0.10, (0, 0.05, 0.10), 18, "room_metal_dark", axis=(0, 1, 0), c=0.01)
        g.cyl(0.03, 0.15, (0, 0.03, 0.10), 10, "iron_dark", axis=(0, 1, 0))
    for s in (-1, 1):
        chain_links(g, (x0 - 0.30 + s * 0.085, z + 0.12, H + 0.22), (x0 - 0.30 + s * 0.05, z + 0.11, 1.05 if s > 0 else 0.86), 0.018, 0.0028, "metal_dark_rust", 4, 6)
    g.torus(0.05, 0.004, (x0 - 0.30, z + 0.11, 0.95), 12, 5, "iron_dark", (0, 1, 0), 180, 360)
    with stand(g, x1 + 0.42, ZF, "back", 1.30):                         # push buttons
        g.box(0.10, 0.07, 0.20, (0, 0.035, 0), "room_yellow", c=0.01, faces="xXYzZ")
        for z_, q in ((0.055, "room_green"), (0.0, "room_black"), (-0.055, "room_red")):
            g.cyl(0.017, 0.012, (0, 0.07, z_), 12, q, axis=(0, 1, 0), c=0.003)
        pipe(g, [(0, 0.012, 0.10), (0, 0.012, 2.35), (-0.30, 0.012, 2.35)], 0.009, "room_metal", clips=0.9)
        pic(g, "t_onoff", 0.13, 0.03, 0.003, 0.13, 90)
    # sign above it, and what is left of the lettering on the slats
    with stand(g, (x0 + x1) / 2, ZF - 0.41, "back", H + 0.23):
        card_pic(g, "exit", -1.13, 0.0, 0.010, 0.62, -1.5, 0.006, "room_metal_dark")          # over the small door
        card_pic(g, "refunds", 1.14, 0.0, 0.010, 0.76, 1.0, 0.004, "room_paper")


def services(g):
    """Pipes, conduit, sockets, fuse board, alarm bell, fan."""
    m = "room_cream"
    # heating: two pipes round the back and left wall
    for k, y in enumerate((0.17, 0.27)):
        pipe(g, [(-X + 0.05, 2.62, y), (-X + 0.05, -10.5, y)], 0.017, m, clips=1.6, normal=(1, 0, 0), n=8)
        pipe(g, [(1.42, 5.95, y), (6.30, 5.95, y), (6.30, 5.95, 3.55 - 0.1 * k)], 0.017, m, clips=1.6, normal=(0, -1, 0), n=8)
        pipe(g, [(-X + 0.05 + 0.06 * k, -10.50, y), (-X + 0.05 + 0.06 * k, -10.50, 3.58)], 0.017, m, clips=1.4, normal=(0, 1, 0), n=8)
    pipe(g, [(6.18, 5.93, 0.0), (6.18, 5.93, 3.6)], 0.05, "room_metal_dark", n=12, clips=1.5, normal=(0, -1, 0))        # soil pipe
    pipe(g, [(6.33, -10.2, 0.0), (6.33, -10.2, 3.6)], 0.028, "room_copper", clips=1.2, normal=(-1, 0, 0), n=9, joints=True)
    # conduit along the head of the left and right wall with drops to everything that needs power
    for s, drops in ((-1, (-4.9, -3.3, -0.4, 1.75, 4.7, 7.3)), (1, (-3.9, -2.2, 0.0, 4.75, 5.8))):
        n = (-s, 0, 0)
        x = s * (X - 0.012)
        pipe(g, [(x, 5.9, 3.30), (x, -10.5, 3.30)], 0.0105, "room_metal", clips=1.25, normal=n)
        for z in drops:
            g.box(0.05, 0.08, 0.08, (s * (X - 0.025), -z, 3.30), "room_metal", c=0.005)
            pipe(g, [(x, -z, 3.27), (x, -z, 1.18)], 0.009, "room_metal", clips=0.9, normal=n)
            with stand(g, s * X, z, "left" if s > 0 else "right", 1.12):
                socket(g, 0, 0, gang=2, on=(1, 1))
    # fuse boards by the shutter
    with on_front(g, 2.58, 0):
        g.box(0.92, 0.03, 0.95, (0.10, 0.015, 1.83), "room_osb", c=0.003)
        switchbox(g, 0.26, 0.38, 0.13, "room_metal_dark", 1, "switch", -0.18, 1.52, 0.03)
        switchbox(g, 0.20, 0.30, 0.11, "room_metal", -1, "danger", 0.16, 1.60, 0.03)
        jbox(g, 0.42, 1.62, 0.16, 0.24, 0.09, "room_cream", 0.03)
        pic(g, "fusecard", 0.42, 1.62, 0.122, 0.15)
        for a, b in ((-0.18, 1.90), (0.16, 1.90), (0.42, 1.74)):
            pipe(g, [(a, 0.055, b), (a, 0.055, 2.3), (a, 0.055, 3.28)], 0.011, "room_metal", clips=0.6)
        for a, b in ((-0.10, 0.16), (0.24, 0.40)):
            wire(g, [(a, 0.06, 1.53), (a, 0.07, 1.44), (b, 0.07, 1.44), (b, 0.06, 1.56)], 0.007)
        card_pic(g, "danger", 0.44, 2.10, 0.03, 0.15)
        pic(g, "t_what", 0.18, 1.43, 0.0315, 0.05, 5)
    # bell and red lamp above the shutter door
    with on_front(g, 2.35, 2.72):
        g.cyl(0.085, 0.035, (0, 0.05, 0), 20, "room_red", axis=(0, 1, 0), c=0.014)
        g.cyl(0.05, 0.05, (0, 0, 0), 14, "room_metal_dark", axis=(0, 1, 0))
    # fan in the back wall
    fx, fy, r = L.FAN
    with on_back(g, fx, fy):
        g.box(2 * r + 0.16, 0.05, 2 * r + 0.10, (0, 0.025, 0), "room_metal_dark", c=0.008)
        g.torus(r, 0.022, (0, 0.05, 0), 28, 6, "room_metal_dark", (0, 1, 0))
        g.cyl(r - 0.01, 0.004, (0, 0.051, 0), 28, "room_black", axis=(0, 1, 0))
        for k in range(4):
            with g.at(0, 0.075, 0, ry=k * 90 + 20):
                g.face([(0.03, 0.012, 0.02), (r * 0.9, 0.02, 0.09), (r * 0.9, -0.012, -0.06), (0.03, -0.01, -0.03)], "room_metal", out=(0, 1, 0), wear=0.7)
        g.cyl(0.055, 0.07, (0, 0.05, 0), 14, "room_metal_dark", axis=(0, 1, 0), c=0.012)
        for k in range(5):
            g.torus(r * (0.25 + 0.18 * k), 0.0026, (0, 0.128, 0), 26, 4, "iron_dark", (0, 1, 0))
        for k in range(8):
            a = math.tau * k / 8
            g.tube([(0.05 * math.cos(a), 0.13, 0.05 * math.sin(a)), (r * math.cos(a), 0.128, r * math.sin(a)), (r * 1.06 * math.cos(a), 0.05, r * 1.06 * math.sin(a))], 0.0032, 4, "iron_dark")
        for k in range(9):
            g.stain((0, 0, -r - k * 0.12), 0.3, 0.3)


def build(g, zone):
    if zone == "shell":
        floor(g)
        walls(g)
    elif zone == "roof":
        roof(g)
        ceiling_things(g)
    elif zone == "fit":
        tapes(g)
        rug(g)
        window(g)
        office_door(g)
        shutter(g)
        services(g)
