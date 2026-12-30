"""Prospector's shack. The lean-to at the back has given up, so its iron roof runs from the ground to the front eave: a ramp."""
import math

import kit
import parts
from kit import Vector, cuts, fbm, lerp, linspace, rad, rect

IDS = ["shack"]
SHOTS = {"shack": dict(views=[(36, 7, 13.5, (0.2, 0.0, 1.55), 36), (-140, 17, 14.5, (0, -0.6, 1.2), 36)], cars=[(0.3, -7.2, 0, 2), (4.6, 1.4, 0, 30)])}
W, YF, YB = 2.55, 2.1, -1.5          # half width, front wall, wall between room and lean-to
EY, GY = 2.75, -4.7                  # front eave, where the roof meets the sand


def rz_line():
    """Roof line (y, z) from the ground up: bends in gently, runs at 27 degrees, flattens out toward the front."""
    out, y, z, a = [], GY, -0.06, 0.0
    n = 48
    ds = 0.171
    for i in range(n + 1):
        out.append((y, z))
        t = i / n
        a = 4 + 23.5 * kit.smooth(0.0, 0.24, t) - 15.0 * kit.smooth(0.55, 1.0, t)
        y += ds * math.cos(rad(a))
        z += ds * math.sin(rad(a))
    k = (EY - GY) / (out[-1][0] - GY)
    return [(GY + (y - GY) * k, z * k - 0.06 * (1 - k)) for y, z in out]


LINE = rz_line()


def rz(y):
    for (a, za), (b, zb) in zip(LINE, LINE[1:]):
        if a <= y <= b:
            return lerp(za, zb, (y - a) / (b - a))
    return LINE[0][1] if y < GY else LINE[-1][1]


def sag(x, y):
    return -0.05 * math.exp(-((x + 0.5) / 1.3) ** 2 - ((y + 0.2) / 1.6) ** 2)


def BUILD(_):
    s = kit.Structure("shack", seed=61, reach=2.2, rise=0.4)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    E = W + 0.3

    # ---------- roof: overlapping sheets, laid by somebody in a hurry
    def P(x, y):
        return (x, y, rz(y) + sag(x, y))
    ys = [q[0] for q in LINE[::2]]
    xs = linspace(-E, E, 7)
    with c.part():
        n, m = len(xs), len(ys)
        t = 0.09
        for i in range(n - 1):
            for j in range(m - 1):
                q = [P(xs[i], ys[j]), P(xs[i + 1], ys[j]), P(xs[i + 1], ys[j + 1]), P(xs[i], ys[j + 1])]
                c.face(q, smooth=True)
                c.face([(a, b, z - t) for a, b, z in reversed(q)])
        for i in range(n - 1):
            for j, o in ((0, -1), (m - 1, 1)):
                a, b = P(xs[i], ys[j]), P(xs[i + 1], ys[j])
                c.face([a, b, (b[0], b[1], b[2] - t), (a[0], a[1], a[2] - t)], out=(0, o, 0))
        for j in range(m - 1):
            for i, o in ((0, -1), (n - 1, 1)):
                a, b = P(xs[i], ys[j]), P(xs[i], ys[j + 1])
                c.face([a, b, (b[0], b[1], b[2] - t), (a[0], a[1], a[2] - t)], out=(o, 0, 0))
    rows = [(GY, -1.62), (-1.85, 0.72), (0.5, EY)]
    w = 2 * E / 6
    for r, (y0, y1) in enumerate(rows):
        for k in range(6):
            if (r, k) == (1, 4):
                continue
            x0 = -E + k * w
            m = "corrugated" if (r, k) in ((0, 1), (2, 3), (1, 0)) else "corrugated_rust"
            skew = rng.uniform(-0.03, 0.03)
            d0, d1 = rng.uniform(-0.12, 0.02) if r else 0.0, rng.uniform(-0.05, 0.12) if r == 2 else 0.0
            nx, ny = 3, 8 if r != 1 else 7
            lift = 0.006 * r + (0.004 if k % 2 else 0.0)
            curl = 0.16 if (r, k) == (2, 5) else 0.0

            def F(u, q, x0=x0, y0=y0, y1=y1, skew=skew, d0=d0, d1=d1, lift=lift, curl=curl):
                y = lerp(y0 + d0, y1 + d1, q)
                x = x0 - 0.035 + (w + 0.07) * u + skew * (q - 0.5)
                a, b, z = P(x, y)
                return (a, b, z + lift + 0.004 * math.sin(u * 9) + curl * max(0.0, q - 0.7) ** 1.5 * 6 * u * u)
            with v.part(uvrand=True):
                us, vs = linspace(0, 1, nx + 1), linspace(0, 1, ny + 1)
                g_uv = (lambda u, q, x0=x0, y0=y0, y1=y1: (x0 + w * u, y0 + (y1 - y0) * q))
                v.grid(F, us, vs, m, uv=g_uv, smooth=True, wear=lambda u, q: 0.8 if u in (0, 1) or q in (0, 1) else 0.1)
                v.grid(lambda u, q: Vector(F(u, q)) - Vector((0, 0, 0.012)), us, vs, m, uv=g_uv, smooth=True, flip=True, dirt=0.85)
                dz = Vector((0, 0, 0.012))
                for a, b, o in [((p, e), (q, e), (0, 2 * e - 1, 0)) for p, q in zip(us, us[1:]) for e in (0, 1)] + [((e, p), (e, q), (2 * e - 1, 0, 0)) for p, q in zip(vs, vs[1:]) for e in (0, 1)]:
                    a, b = Vector(F(*a)), Vector(F(*b))
                    v.face([a, b, b - dz, a - dz], m, out=o, wear=0.8)
    # boards nailed across the missing sheet
    for y in (-1.55, -0.75, 0.0, 0.6):
        v.board((-E + 3.9 * w, y, rz(y) - 0.02), (E - 0.02, y + 0.05, rz(y) - 0.02), 0.16, 0.025, "planks_dark", up=(0, -0.3, 1))
    for y in (-3.6, -2.7, -1.7, -0.7, 0.3, 1.3, 2.35):          # purlins and rafters
        v.bar((-E + 0.08, y, rz(y) - 0.115), (E - 0.08, y, rz(y) - 0.115), 0.09, 0.07, "planks_dark", up=(0, -0.4, 1), step=1.8)
    for x in (-W + 0.05, -0.85, 0.85, W - 0.05):
        pts = [(y, rz(y) - 0.21) for y in linspace(-3.4 if abs(x) < 2 else -1.5, 2.5, 5)]
        for a, b in zip(pts, pts[1:]):
            v.bar((x, *a), (x, *b), 0.07, 0.12, "planks_dark", ext=0.03)
    for i in range(9):          # what keeps the iron down
        x, y = rng.uniform(-E + 0.3, E - 0.3), rng.uniform(-0.6, 1.9)
        if i < 3:
            v.chunk(rng.uniform(0.1, 0.15), (x, y, rz(y) + sag(x, y) + 0.07), "concrete_dirty")
    parts.tyre(v, 0.34, 0.2, (-1.6, 1.5, rz(1.5) + 0.12), (0, -0.25, 1), 14)

    # ---------- walls: vertical boards with gaps, light falls through
    def fence(p0, p1, top, n_out, gaps=(), zlow=-0.05, mat="planks_dark", skip=()):
        p0, p1 = Vector((*p0, 0)), Vector((*p1, 0))
        L = (p1 - p0).length
        d = (p1 - p0) / L
        k = int(L / 0.215)
        for i in range(k):
            a = (i + 0.5) * L / k
            if i in skip or any(g0 < a < g1 and z0 <= 0 for g0, g1, z0, z1 in gaps):
                hole = next((g for g in gaps if g[0] < a < g[1] and g[2] <= 0), None)
                if hole is None:
                    continue
                q = p0 + d * a
                v.board((q.x, q.y, hole[3]), (q.x, q.y, top(q) - 0.02), L / k - 0.012, 0.025, mat, up=n_out)
                continue
            q = p0 + d * a
            z1 = top(q) - 0.02
            jag = 0.12 if rng.random() < 0.18 else 0.0
            wn = next((g for g in gaps if g[0] < a < g[1]), None)
            tw = rng.uniform(-0.012, 0.012)
            pcs = [(zlow + rng.uniform(-0.04, 0.05), wn[2]), (wn[3], z1)] if wn else [(zlow + rng.uniform(-0.04, 0.05), z1)]
            for a0, a1 in pcs:
                v.board((q.x, q.y, a0), (q.x + d.x * tw, q.y + d.y * tw, a1), L / k - rng.uniform(0.008, 0.03), 0.025, mat, up=n_out, jag=(jag if a0 < 0.1 else 0, 0))
    top = lambda q: rz(q.y) - 0.11
    fence((W, -3.9), (W, YF), top, (1, 0, 0), gaps=[(3.1, 4.2, 1.1, 1.9)], skip=(1, 9))
    fence((-W, YF), (-W, -3.9), top, (-1, 0, 0), skip=(5, 20))
    fence((W, YF), (-W, YF), top, (0, 1, 0), gaps=[(0.55, 1.75, 0.95, 1.8), (2.75, 3.95, -1, 2.05)], skip=(22,))
    for x in (-W + 0.06, W - 0.06):             # frame
        for y in (YF - 0.06, YB, 0.3):
            v.box(0.11, 0.11, rz(y) - 0.15, (x, y, 0), "planks_dark", base=True, uvrand=True, grain=(0, 0, 1))
    for z in (0.5, 1.75):
        for x, up in ((-W + 0.05, (1, 0, 0)), (W - 0.05, (1, 0, 0))):
            v.board((x, YB if z > 1 else -2.4, z), (x, YF, z), 0.1, 0.05, "planks_dark", up=up)
    v.board((-W, YF - 0.05, 2.12), (W, YF - 0.05, 2.12), 0.14, 0.05, "planks_dark", up=(0, 1, 0), seg=2)
    v.region(rect(-W + 0.05, -3.6, W - 0.05, YF - 0.05), (), "planks_dark", 1.2, 0.03, grain=(0, 1, 0), dirt=0.6)
    # window with sacking, door half off its hinges
    with v.facing((1.4, YF + 0.02, 0.95), (0, 1)):
        parts.frame_rect(v, -0.62, 0.0, 0.62, 0.86, 0.09, 0.05, "planks_white", 0.0)
        v.box(0.05, 0.04, 0.7, (0, 0, 0.43), "planks_white")
        parts.pane(v, -0.54, 0.08, -0.02, 0.78, 0, "shards", 4)
        parts.pane(v, 0.02, 0.08, 0.54, 0.78, 0, "ok", 5)
        v.board((-0.75, 0.05, 0.62), (0.72, 0.05, 0.36), 0.18, 0.024, "planks_raw", up=(0, 1, 0))
    with vc.at(-0.18, YF + 0.05, 0.05, rz=24, rx=1.5, ry=5):
        for i in range(5):
            v.board((-0.12 - i * 0.232, 0, 0), (-0.12 - i * 0.232, 0, 1.95 - (0.1 if i == 3 else 0)), 0.222, 0.028, "planks_blue", up=(0, 1, 0), jag=(0.04, 0))
        for z in (0.3, 1.6):
            v.board((-0.02, -0.03, z), (-1.14, -0.03, z), 0.13, 0.026, "planks_blue", up=(0, 1, 0))
        v.board((-0.08, -0.03, 0.38), (-1.08, -0.03, 1.5), 0.11, 0.024, "planks_blue", up=(0, 1, 0))
        c.box(1.16, 0.06, 1.95, (-0.58, 0, 0), base=True)
    # sign, lamp, horse shoe the wrong way up
    with v.at(-2.05, YF + 0.045, 1.35, ry=3):
        v.box(0.78, 0.022, 0.54, (0, 0, 0), "metal_white_rust")
        v.sign("beware", 0.76, 0.5225, 0.0125, -0.26, nx=1)
    v.torus(0.075, 0.012, (-0.62, YF + 0.05, 2.36), 9, 4, "metal_rust", axis=(0, 1, 0), a0=-215, a1=35)
    # ---------- stove, bed, barrel, crates
    vc.box(0.7, 0.5, 0.62, (1.75, -0.6, 0.25), "iron_dark", base=True, c=0.02)
    v.tube([(1.75, -0.6, 0.85), (1.75, -0.6, rz(-0.6) + 0.62)], 0.075, 9, "metal_dark_rust")
    with v.at(1.75, -0.6, rz(-0.6) + 0.66):
        v.lathe([(0.17, 0.0), (0.004, 0.11)], 9, "metal_dark_rust")
        v.lathe([(0.004, 0.02), (0.17, 0.0)], 9, "metal_dark_rust")
        v.rod((0.07, 0, -0.06), (0.07, 0, 0.03), 0.008, 3, "metal_dark_rust")
    vc.box(0.95, 1.9, 0.42, (-1.95, 0.3, 0.03), "planks_dark", base=True, c=0.01)
    v.box(0.9, 1.85, 0.14, (-1.95, 0.3, 0.45), "fabric", base=True, c=0.04, step=0.6)
    for x, y, m, t in ((-2.0, YF + 0.62, "metal_rust", 0), (3.15, 0.7, "metal_blue", 88)):
        with vc.at(x, y, 0.0 if not t else 0.3, rx=t, rz=0 if not t else 25):
            zc = 0.0 if not t else -0.44
            for g in (v, c):
                with g.at(0, 0, zc):
                    if g is c:
                        g.cyl(0.3, 0.88, n=10)
                    else:
                        g.lathe([(0.29, 0.0), (0.3, 0.02), (0.29, 0.04), (0.29, 0.28), (0.3, 0.3), (0.29, 0.32), (0.29, 0.56), (0.3, 0.58), (0.29, 0.6), (0.29, 0.84), (0.3, 0.86), (0.28, 0.88)], 16, m)
                        g.lathe([(0.28, 0.87), (0.004, 0.87)], 16, m)
                        g.lathe([(0.004, 0.01), (0.28, 0.01)], 16, m)
    for x, y, z, r in ((-2.75, 1.3, 0, 12), (-2.72, 0.7, 0, -8), (-2.78, 1.05, 0.42, 30)):
        with vc.at(x - 0.25, y, z, rz=r):
            c.box(0.5, 0.42, 0.4, (0, 0, 0), base=True)
            for i in range(4):
                for sy in (-1, 1):
                    v.board((-0.25, sy * 0.2, 0.05 + i * 0.1), (0.25, sy * 0.2, 0.05 + i * 0.1), 0.085, 0.014, "planks_raw", up=(0, 1, 0))
                for sx in (-1, 1):
                    v.board((sx * 0.243, -0.2, 0.05 + i * 0.1), (sx * 0.243, 0.2, 0.05 + i * 0.1), 0.085, 0.014, "planks_raw", up=(1, 0, 0))
                v.board((-0.25, -0.15 + i * 0.1, 0.39), (0.25, -0.15 + i * 0.1, 0.39), 0.085, 0.014, "planks_raw")
    # shovel and pickaxe that found nothing
    v.rod((2.62, 1.75, 0.0), (2.72, 1.55, 1.35), 0.018, 6, "planks_raw")
    v.box(0.24, 0.02, 0.3, (2.62, 1.76, 0.12), "metal_rust", c=0.006)
    v.rod((2.6, 1.2, 0.0), (2.68, 1.05, 1.0), 0.02, 6, "planks_raw")
    v.tube([(2.68, 0.72, 0.86), (2.69, 0.9, 0.98), (2.68, 1.05, 1.0), (2.69, 1.2, 0.98), (2.68, 1.38, 0.86)], 0.022, 5, "metal_rust", radii=[0.004, 0.02, 0.028, 0.02, 0.004])
    # collision of the room under the roof
    def wedge(x0, x1):
        yy = [q for q in ys if -3.6 < q < YF] + [YF]
        prof = [(q, rz(q) - 0.06) for q in yy]
        ring = [(yy[0], -0.3)] + [(YF, -0.3)] + list(reversed(prof))
        with c.part():
            for i in range(len(ring)):
                a, b = ring[i], ring[(i + 1) % len(ring)]
                c.face([(x0, *b), (x1, *b), (x1, *a), (x0, *a)])
            c.face([(x0, *q) for q in ring], out=(-1, 0, 0))
            c.face([(x1, *q) for q in ring], out=(1, 0, 0))
    wedge(W - 0.06, W + 0.05)
    wedge(-W - 0.05, -W + 0.06)
    c.wall((W, YF), (-W, YF), -0.3, rz(YF) - 0.06, 0.1, mit=(False, False))
    parts.rubble(v, [(-2.4, YF + 0.4, 2.6, YF + 1.6)], (0.03, 0.1), 8, ("concrete_dirty",), 6)
    v.stain((1.75, -0.6, rz(-0.6)), (0.5, 0.7, 0.4), 0.6)
    v.stain((0.3, -4.2, 0.1), (3.0, 0.7, 0.4), 0.35)
    return s
