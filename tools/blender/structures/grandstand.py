"""Five rows of planks for people who liked to watch. They look toward +Y. The left half (-X) still stands and makes a ramp from the
front up to a 2.2 m jump off the back; the right half gave way."""
import math

import kit
import parts
from kit import Vector, clamp, cuts, lerp, linspace, rad

IDS = ["grandstand"]
SHOTS = {"grandstand": dict(views=[(24, 13, 17, (0, 0.2, 1.0), 34), (-150, 10, 16.5, (0, -0.4, 1.1), 34)], cars=[(-3.2, 0.9, 1.12, 180, 26, 0), (7.6, -0.6, 0, 160)])}
X = 6.0
N, RUN, RISE, Z1, Y1 = 5, 0.84, 0.43, 0.46, 2.15       # rows, depth, height, first seat
SL = RISE / RUN
KN = (0.4, 3.21, 6.0)
YA, YB = Y1 + Z1 / SL, Y1 - RUN * (N - 1) - 0.5         # where the slope meets the ground, back edge


def sink(x, y):
    """How far the stand has gone down at a place: 1 stands, 0 is flat on the ground."""
    back = kit.smooth(YA, YB, y)
    a, b = 1 - (0.42 + 0.30 * back), 1 - (0.30 + 0.42 * back)          # at the two places where it broke; planks stay straight in between
    if x <= KN[0]:
        return 1.0
    if x <= KN[1]:
        return lerp(1.0, a, (x - KN[0]) / (KN[1] - KN[0]))
    return lerp(a, b, (x - KN[1]) / (KN[2] - KN[1]))


def top(x, y):
    """Drivable surface: touches the front edge of every row."""
    z = max(0.0, (YA - y)) * SL
    z = min(z, Z1 + RISE * (N - 1) + 0.02)
    return z * sink(x, y)


def BUILD(_):
    s = kit.Structure("grandstand", seed=163, reach=1.8, rise=0.5)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    bend = lambda p: Vector((p[0] + 0.2 * (1 - sink(p[0], p[1])), p[1] - 0.5 * (1 - sink(p[0], p[1])) * clamp(p[2] / 2), p[2] * sink(p[0], p[1])))
    zs = [Z1 + RISE * k for k in range(N)]
    ys = [Y1 - RUN * k for k in range(N)]
    # collision: one sloping plate over the front edges
    xs = [-X, -3.0, KN[0], (KN[0] + KN[1]) / 2, KN[1], (KN[1] + X) / 2, X]
    yy = [YA + 0.1] + linspace(YA - 0.02, ys[-1], 8) + [YB]

    def surf(x, y):
        p = bend(Vector((x, y, max(0.0, min((YA - y) * SL, zs[-1] + 0.02)))))
        if y > YA:
            p.z = -0.05
        return p
    with c.part():
        G = [[surf(x, y) for y in yy] for x in xs]
        B = [[Vector((p.x, p.y, -0.2)) for p in r] for r in G]
        for i in range(len(xs) - 1):
            for j in range(len(yy) - 1):
                c.face([G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]], out=(0, 0, 1), smooth=True)
                c.face([B[i][j], B[i + 1][j], B[i + 1][j + 1], B[i][j + 1]], out=(0, 0, -1))
        rim = [(i, 0) for i in range(len(xs))] + [(len(xs) - 1, j) for j in range(1, len(yy))] + [(i, len(yy) - 1) for i in range(len(xs) - 2, -1, -1)] + [(0, j) for j in range(len(yy) - 2, 0, -1)]
        for (a, b), (d, e) in zip(rim, rim[1:] + rim[:1]):
            c.face([G[a][b], B[a][b], B[d][e], G[d][e]])
    # ---------- visible: everything is built straight and then sinks
    with v.warp(bend):
        halves = ((-X, -2.95, 0), (-2.93, 0.35, 0), (0.45, 3.2, 1), (3.22, X, 1))
        for k, (y, z) in enumerate(zip(ys, zs)):
            for a, b, r in halves:
                for q, (dy, dz) in enumerate(((-0.145, 0.0), (-0.445, 0.0), (-0.68, -RISE + 0.12 if k else -0.33))):      # two seat planks, one for the feet of the next row
                    if q == 2 and k == N - 1:
                        continue
                    if rng.random() < (0.02, 0.2)[r] and q:
                        continue
                    zz = z + dz - 0.02
                    m = "planks_white" if (q < 2 and rng.random() < 0.55) else "planks_dark"
                    jag = (0.0 if r == 0 or a > 1 else 0.25, 0.22 if b == 0.35 else (0.0 if b == X else 0.03))
                    sk = rng.uniform(-0.05, 0.05) if r else 0.0
                    v.board((a, y + dy, zz), (b, y + dy + sk, zz + (rng.uniform(-0.03, 0.0) if r else 0)), 0.285 if q < 2 else 0.24, 0.04, m, seg=3 if not r else 1, jag=jag)
        # front apron: planks from the ground to the first row
        for a, b, r in halves:
            for q in range(3):
                t0, t1 = q / 3 + 0.01, (q + 1) / 3 - 0.01
                p0, p1 = Vector((0, YA, 0)), Vector((0, Y1 + 0.0, Z1))
                mid = p0.lerp(p1, (t0 + t1) / 2)
                if r and q == 1 and a > 3:
                    continue
                n = Vector((0, SL, 1)).normalized()
                v.board(Vector((a, mid.y, mid.z)) - n * 0.018, Vector((b, mid.y, mid.z)) - n * 0.018, (p1 - p0).length / 3 - 0.012, 0.035, "planks_dark" if q != 1 else "planks_white", up=n, seg=3 if not r else 1)
        # stringers cut like stairs, posts, braces
        px = [-X + 0.1, -4.5, -2.95, -1.4, 0.2, 1.7, 3.2, 4.6, X - 0.1]
        for x in px:
            v.bar((x, YA - 0.25, 0.02), (x, YB + 0.1, zs[-1] - 0.24), 0.05, 0.2, "planks_dark", up=(0, 0.45, 0.9), step=0.9)
            for y, z in zip(ys, zs):
                v.box(0.05, 0.55, 0.05, (x, y - 0.28, z - 0.065), "planks_dark", uvrand=True)
                v.box(0.05, 0.07, 0.36, (x, y - 0.06, z - 0.24), "planks_dark", uvrand=True)
            for k, (y, z) in enumerate(zip(ys[:-1], zs)):
                zb = max(0.0, z - (RISE - 0.08 if k else 0.36))
                v.box(0.04, 0.09, 0.02 + (YA - 0.25 - y + 0.62) * 0.4354 - zb, (x + 0.045, y - 0.62, zb), "planks_dark", base=True, uvrand=True)
            for k in (1, 3, 4):
                h = zs[k] - 0.1
                if x > 1 and rng.random() < 0.45:
                    continue
                v.box(0.09, 0.09, h + 0.1, (x + (0.06 if x < 0 else -0.06), ys[k] - 0.45, -0.1), "planks_dark" if rng.random() < 0.8 else "planks_raw", base=True, uvrand=True, grain=(0, 0, 1), step=0.8)
    yb = YB + 0.03
    for a, b in ((-X + 0.1, -4.5), (-4.5, -2.95), (-2.95, -1.4), (-1.4, 0.2)):         # braces on the back
        v.board((a, yb, 0.1), (b, yb, zs[-1] - 0.3), 0.12, 0.025, "planks_dark", up=(0, -1, 0))
        if a != -2.95:
            v.board((b, yb - 0.03, 0.1), (a, yb - 0.03, zs[-1] - 0.3), 0.12, 0.025, "planks_raw" if a < -5 else "planks_dark", up=(0, -1, 0))
    v.board((-X, yb - 0.02, zs[-1] - 0.16), (0.3, yb - 0.02, zs[-1] - 0.16), 0.2, 0.035, "planks_white", up=(0, -1, 0), jag=(0, 0.2), seg=3)
    # the closed end with what is left of the rail
    y = YA - 0.35
    while y > YB + 0.1:
        h = min((YA - y) * SL, zs[-1]) - 0.05
        if h > 0.1 and rng.random() > 0.08:
            v.board((-X - 0.03, y - 0.1, -0.04), (-X - 0.03, y - 0.1, h - 0.02), 0.19, 0.025, "planks_white" if rng.random() < 0.8 else "planks_dark", up=(-1, 0, 0))
        y -= 0.2
    for y_, h in ((Y1 - 0.1, 1.0), (0.5, 0.95), (YB + 0.12, 1.05)):
        z = min((YA - y_) * SL, zs[-1])
        v.box(0.08, 0.08, z + h, (-X - 0.09, y_, 0), "planks_white", base=True, uvrand=True)
    v.board((-X - 0.14, Y1, Z1 + 0.95), (-X - 0.14, 0.45, Z1 + 0.95 + (Y1 - 0.45) * SL), 0.13, 0.03, "planks_white", up=(-1, 0, 0))
    v.board((-X - 0.14, 0.55, Z1 + 0.9 + (Y1 - 0.55) * SL), (-X - 0.14, YB + 0.05, zs[-1] + 0.1), 0.13, 0.03, "planks_white", up=(-1, 0, 0))      # let go at one end
    c.box(0.12, YA - YB - 1.2, 0.95, (-X - 0.09, (YA + YB) / 2 - 0.6, 0.0), base=True)
    # ---------- the board that promised blood
    with v.at(3.55, YA + 0.35, 0, rz=-7):
        with v.at(rx=-11):
            v.box(4.3, 0.035, 0.86, (0, -0.02, 0.78), "planks_dark", grain=(1, 0, 0), step=0.9)
            v.sign("splash", 4.2, 0.82, 0.0, 0.37, nx=4)
            for x in (-1.75, 1.7):
                v.box(0.09, 0.07, 1.5, (x, -0.075, -0.25), "planks_dark", base=True, uvrand=True)
    with c.at(3.55, YA + 0.35, 0, rz=-7):
        with c.at(rx=-11):
            c.box(4.3, 0.12, 1.3, (0, -0.04, -0.1), base=True)
    # left behind
    for x, k, tip in ((-4.4, 1, False), (-4.15, 1, True), (-1.2, 3, False), (-5.2, 2, True), (-2.6, 4, False)):
        parts.can(v, x, ys[k] - 0.3, zs[k], 0.035, 0.11, "metal_white_rust" if k % 2 else "metal_red", tip=tip)
    with v.at(-1.75, ys[2] - 0.3, zs[2] + 0.03, rz=12):
        v.box(0.42, 0.36, 0.07, (0, 0, 0), "metal_red", c=0.03, step=0.12)
    for k in range(9):
        x, y, a, q = rng.uniform(0.6, 6.8), YB - rng.uniform(0.35, 1.4), rng.uniform(0, 3.1), rng.uniform(0.7, 2.0)
        v.board((x, y, 0.03), (x + math.cos(a) * q, y + math.sin(a) * q * 0.4, 0.05), 0.22, 0.035, "planks_dark" if k % 3 else "planks_white", jag=(0.05, 0.25))
    for x in linspace(-5.5, 5.5, 8):
        v.stain((x, YA, 0), (1.0, 0.5, 0.3), 0.3)
    return s
