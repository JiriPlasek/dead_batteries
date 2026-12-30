"""Trailer homes, 13 m of aluminium siding on a steel frame.
a: somebody still cares, a little. b: broke its back; the middle lies on the ground and a car fits through."""
import math

import kit
import parts
from kit import Matrix, Vector, cuts, fbm, lerp, linspace, mat_rot, rad, rect

IDS = ["trailer_home_a", "trailer_home_b"]
SHOTS = {
    "trailer_home_a": dict(views=[(32, 9, 19.5, (0.2, 0.6, 1.7), 36), (-146, 20, 19, (0.2, 0, 1.6), 36)], cars=[(-3.6, 4.6, 0.0, 74), (4.6, 0.0, 3.2, 84)]),
    "trailer_home_b": dict(views=[(24, 11, 19.5, (0.2, 0.2, 1.8), 36), (-152, 22, 18.5, (0, 0, 1.6), 36)], cars=[(0.15, 0.6, 0.07, 6)]),
}
HW, F0, FT, EV = 1.62, 0.70, 0.84, 2.84        # half width, underside, floor, foot of the roof curve
RO = HW + 0.05


def roof_line(r=0.42, camber=0.07, n=7, m=4):
    """Cross section of the roof as (y, z), from the eave at -Y over the top to the one at +Y."""
    y1 = RO - r
    k = 2 * camber / y1
    arc = [(y1 + r * math.cos(a), EV + r * math.sin(a)) for a in linspace(0, math.pi / 2 - math.atan(k), n + 1)]
    yt, zt = arc[-1]
    k2 = k / (2 * yt)
    top = [(yt * (1 - i / m), zt + k2 * yt * yt - k2 * (yt * (1 - i / m)) ** 2) for i in range(1, m + 1)]
    half = [(RO, EV - 0.09)] + arc + top
    return [(-y, z) for y, z in half] + list(reversed(half))[1:]


RL = roof_line()
TOP = max(z for _, z in RL)


def roof(s, x0, x1, torn=None, step=1.05, seed=1):
    """Roof skin with standing seams. torn = (end, amplitude): which end has a ragged edge."""
    v = s.v
    xs = cuts(x0, x1, step)
    rng = v.rng
    n = len(RL)
    j0 = [rng.uniform(-1, 0.4) * torn[1] for _ in range(n)] if torn else None

    def P(x, i):
        i = int(i)
        if torn and abs(x - (x1 if torn[0] > 0 else x0)) < 1e-6:
            x += torn[0] * j0[i]
        dent = -0.02 * max(0.0, fbm((x, RL[i][0], seed), 0.9, 2, seed)) if 3 < i < n - 4 else 0
        return (x, RL[i][0], RL[i][1] + dent)

    def I(x, i):            # inside of the skin
        return Vector(P(x, i)) - (Vector((0, 0, 0.03)) if 2 < i < n - 3 else Vector((0, math.copysign(0.03, RL[int(i)][0]), 0)))
    with v.part():
        v.grid(P, xs, list(range(n)), "metal_white_rust", smooth=True)
        v.grid(I, xs, list(range(n)), "metal_grey", smooth=True, flip=True)
        for x, o in ((xs[0], -1), (xs[-1], 1)):
            for i in range(n - 1):
                v.face([P(x, i), P(x, i + 1), I(x, i + 1), I(x, i)], "metal_white_rust", out=(o, 0, 0), wear=0.9)
        for i in (0, n - 1):
            for a, b in zip(xs, xs[1:]):
                v.face([P(a, i), P(b, i), I(b, i), I(a, i)], "metal_white_rust", out=(0, 0, -1), wear=0.6)
    for x in xs[1:-1]:
        v.sweep([(0.016, 0.0), (0.0, 0.016), (-0.016, 0.0)], [(x, y, z) for y, z in RL[1:-1]], "metal_white_rust", open_prof=True,
                ups=[(0, y, 0.6 * (z - EV) + 0.05) for y, z in RL[1:-1]], wear=0.8)


def bulge(g, x, sx, mat):
    """The half moon between wall and roof at one end."""
    q = [(x, y, z) for y, z in RL]
    g.face(q, mat, out=(sx, 0, 0), wear=0.2)
    g.face([(x - 0.03 * sx, y, z) for y, z in RL], "plywood", out=(-sx, 0, 0), dirt=0.8)


def siding(v, p0, p1, holes, seed, ragged=(), tear=0.5):
    kw = dict(joints=False, seg=1.6, lap=0.014, loose=0.03, ragged_at=ragged, tear=tear, inside="metal_grey" if ragged else None)
    parts.clapboard(v, p0, p1, F0, F0 + 0.8, holes, mat="metal_blue", seed=seed, **kw)
    parts.clapboard(v, p0, p1, F0 + 0.8, EV - 0.04, holes, mat="metal_white_rust", seed=seed + 1, **kw)


def frame_under(v, x0, x1, gone=()):
    for y in (-0.85, 0.85):
        v.ibeam((x0, y, F0 - 0.12), (x1, y, F0 - 0.12), 0.1, 0.22, 0.015, 0.02, "metal_rust")
    for x in cuts(x0 + 0.1, x1 - 0.1, 1.5):
        v.box(0.06, 2 * HW - 0.1, 0.1, (x, 0, F0 - 0.05), "metal_dark_rust")


def blocks(v, x, y, n=2, lean=0.0):
    for i in range(n):
        v.box(0.4, 0.2 if i % 2 else 0.4, 0.2, (x + lean * i, y, i * 0.2), "concrete_dirty", base=True, c=0.012, uvrand=True)


def wheel(v, x, sy, flat=True):
    with v.at(x, sy * (HW - 0.14), 0.36 if flat else 0.4):
        parts.tyre(v, 0.4, 0.22, (0, 0, 0), (0, sy, 0), 14)
        v.cyl(0.24, 0.05, (0, 0, 0) if sy > 0 else (0, 0, 0), 12, "metal_white_rust", axis=(0, sy, 0))


def toilet(v, x, y, z, rz=0.0):
    with v.at(x, y, z, rz=rz):
        v.lathe([(0.13, 0), (0.1, 0.12), (0.12, 0.24), (0.2, 0.38), (0.2, 0.41), (0.15, 0.41), (0.08, 0.27), (0.004, 0.22)], 12, "plastic_white")
        v.box(0.42, 0.18, 0.36, (0, -0.28, 0.4), "plastic_white", base=True, c=0.02)
        with v.at(0, -0.17, 0.43, rx=82):
            v.torus(0.17, 0.02, (0, 0.18, 0), 12, 5, "plastic_white")
        v.box(0.05, 0.02, 0.02, (0.13, -0.18, 0.68), "chrome")


# ---------------------------------------------------------------- a

def awning(v, x, z, w, d=0.75, drop=0.42, n=9, mats=("metal_green", "metal_white_rust")):
    """Striped tin awning on the wall y = 0."""
    for i in range(n):
        x0 = -w / 2 + w * i / n
        with v.part():
            q = [(x + x0, 0, z), (x + x0 + w / n, 0, z), (x + x0 + w / n, d, z - drop), (x + x0, d, z - drop)]
            e = 0.02 if i % 2 else 0.0
            q = [(a, b, c + e) for a, b, c in q]
            m = mats[i % 2]
            v.face(q, m, out=(0, 0.4, 1), grain=(0, 1, 0), wear=0.2)
            v.face([(a, b, c - 0.012) for a, b, c in q], m, out=(0, -0.4, -1), grain=(0, 1, 0))
            v.face([q[3], q[2], (q[2][0], q[2][1], q[2][2] - 0.12), (q[3][0], q[3][1], q[3][2] - (0.08 if i % 3 else 0.12))], m, out=(0, 1, 0), wear=0.6)
            v.face([(a, b - 0.004, c) for a, b, c in (q[3], q[2], (q[2][0], q[2][1], q[2][2] - 0.12), (q[3][0], q[3][1], q[3][2] - (0.08 if i % 3 else 0.12)))], m, out=(0, -1, 0))
            t = Vector((0, 0, 0.032 if i % 2 else 0.012))
            for (a, b), o in (((q[0], q[3]), -1), ((q[1], q[2]), 1)):
                if i % 2 or (i == 0 and o < 0) or (i == n - 1 and o > 0):
                    v.face([a, b, Vector(b) - t, Vector(a) - t], m, out=(o, 0, 0), wear=0.6)
    for sx in (-1, 1):
        v.rod((x + sx * w * 0.46, 0.01, z - drop - 0.25), (x + sx * w * 0.46, d - 0.05, z - drop - 0.01), 0.012, 5, "metal_dark_rust")


def build_a():
    s = kit.Structure("trailer_home_a", seed=51, reach=2.4, rise=0.45)
    v, c = s.v, s.c
    X0, X1 = -6.3, 6.3
    zw = 1.55
    fr = [(0.65, 1.55, FT, 2.82), (3.1, 5.0, zw, 2.5), (-2.1, -0.95, 1.7, 2.4), (-3.45, -2.95, 1.85, 2.35), (-5.7, -4.3, zw, 2.45)]
    bk = [(3.2, 4.6, zw, 2.45), (0.3, 1.5, zw, 2.45), (-2.6, -1.6, 1.7, 2.4), (-5.6, -4.4, zw, 2.45)]
    en = [(-0.75, 0.75, 1.5, 2.45)]
    for (p0, p1), hs, ax, sd in ((((X1, HW), (X0, HW)), fr, -1, 3), (((X0, -HW), (X1, -HW)), bk, 1, 5), (((X1, -HW), (X1, HW)), en, 0, 7), (((X0, HW), (X0, -HW)), [], 0, 9)):
        v.wall(p0, p1, F0, EV, 0.08, "plywood", "plywood", hs, step=1.8, jamb="metal_white_rust", cham=(0, 0))
        ho = [((X1 - h[1], X1 - h[0]) if ax < 0 else (h[0] - X0, h[1] - X0) if ax > 0 else (h[0] + HW, h[1] + HW)) + (h[2], h[3]) for h in hs]
        if sd == 5:
            ho.append((6.6, 8.6, 1.5, 1.72))       # a strip of siding blew off
        siding(v, p0, p1, ho, sd)
    for x in (X0, X1):
        bulge(v, x, 1 if x > 0 else -1, "metal_white_rust")
        for y in (-HW, HW):
            v.box(0.09, 0.09, EV - F0, (x - math.copysign(0.025, x), y - math.copysign(0.025, y), F0), "metal_grey", base=True, c=0.02, step=1.1)
    roof(s, X0 - 0.05, X1 + 0.05, seed=2)
    v.box(X1 - X0 - 0.1, 2 * HW - 0.1, FT - F0, (0, 0, (F0 + FT) / 2), "planks_dark", step=2.5, grain=(0, 1, 0))
    v.wall((X0 + 0.1, 0.2), (X0 + 4.6, 0.2), FT, EV, 0.06, "plaster_beige", step=2.2, mit=(False, False), cham=(0, 0))
    v.wall((X0 + 4.6, -HW + 0.1), (X0 + 4.6, 0.2), FT, EV, 0.06, "plaster_beige", step=2.2, mit=(False, False), cham=(0, 0))
    # closed collision with the same roof
    ring = RL + [(RO, -0.3), (-RO, -0.3)]
    with c.part():
        for x0, x1 in zip(cuts(X0 - 0.05, X1 + 0.05, 3.2), cuts(X0 - 0.05, X1 + 0.05, 3.2)[1:]):
            for i in range(len(ring)):
                a, b = ring[i], ring[(i + 1) % len(ring)]
                c.face([(x0, *a), (x1, *a), (x1, *b), (x0, *b)], smooth=True)
        c.face([(X0 - 0.05, *q) for q in ring], out=(-1, 0, 0))
        c.face([(X1 + 0.05, *q) for q in ring], out=(1, 0, 0))

    # ---------- windows
    def win(x, y, z, w, h, sy, kind, **k):
        with v.facing((x, sy * HW, z), (0, sy)):
            if kind == "louvre":
                parts.louvre_window(v, w, h, k.get("n", 7), depth=0.0, gone=k.get("gone", ()), mat="metal_grey")
                for y_, o in ((-0.074, 1), (-0.078, -1)):
                    v.face([(-w / 2, y_, 0), (w / 2, y_, 0), (w / 2, y_, h), (-w / 2, y_, h)], "fabric", out=(0, o, 0), dirt=0.6)
            else:
                parts.window(v, w, h, 2, 1, "metal_grey", 0.02, k.get("st", ("ok", "ok")), 3, None, boards=k.get("boards"))
            parts.frame_rect(v, -w / 2 - 0.05, -0.05, w / 2 + 0.05, h + 0.05, 0.05, 0.05, "metal_white_rust", 0.02)
    win(4.05, 1, zw, 1.9, 0.95, 1, "pane", st=("ok", "broken"))
    win(-1.525, 1, 1.7, 1.15, 0.7, 1, "louvre", gone=(2, 5))
    win(-3.2, 1, 1.85, 0.5, 0.5, 1, "louvre", n=4)
    win(-5.0, 1, zw, 1.4, 0.9, 1, "louvre", n=8, gone=(1,))
    win(3.9, -1, zw, 1.4, 0.9, -1, "louvre", n=8, gone=(3, 4))
    win(0.9, -1, zw, 1.2, 0.9, -1, "pane", st=("shards", "ok"), boards=[(-0.75, 0.25, 0.72, 0.52, 0.2), (-0.7, 0.72, 0.75, 0.62, 0.2)])
    win(-2.1, -1, 1.7, 1.0, 0.7, -1, "louvre", n=6)
    win(-5.0, -1, zw, 1.2, 0.9, -1, "pane", st=("ok", "shards"))
    with v.facing((X1, 0, 1.5), (1, 0)):
        parts.window(v, 1.5, 0.95, 3, 1, "metal_grey", 0.02, ("ok", "ok", "broken"), 6, None)
        parts.frame_rect(v, -0.8, -0.05, 0.8, 1.0, 0.05, 0.05, "metal_white_rust", 0.02)
    with v.facing((4.05, HW, 2.62), (0, 1)):
        awning(v, 0, 0, 2.3)
    with v.facing((1.1, HW, FT), (0, 1)):
        parts.door(v, 0.9, 1.98, "metal_white_rust", 14, -1, "metal_grey", 0.02, panes="ok")
        v.box(1.4, 0.75, 0.05, (0, 0.38, 2.12), "metal_white_rust", c=0.01)
        for sx in (-1, 1):
            v.rod((sx * 0.62, 0.0, 1.75), (sx * 0.62, 0.66, 2.1), 0.014, 5, "metal_dark_rust")
    with v.facing((0.35, HW, 2.35), (0, 1)):
        parts.lamp_gooseneck(v, 0.28, 0.1, 0.09)
    with v.facing((-5.0, -HW, zw - 0.02), (0, -1)):
        parts.aircon(v, 0.7, 0.44)
    with v.facing((5.6, -HW, 0.2), (0, -1)):
        parts.meter(v, 1.35, 1.35)

    # ---------- under it
    frame_under(v, X0 + 0.1, X1 - 0.1)
    for x in (-0.55, 0.45):
        for sy in (-1, 1):
            parts.tyre(v, 0.38, 0.22, (x, sy * (HW - 0.16), 0.36), (0, sy, 0), 14)
            v.cyl(0.23, 0.06, (x, sy * (HW - 0.12), 0.36), 10, "metal_white_rust", axis=(0, sy, 0), c=0.01)
    for x in (-5.7, -3.4, 2.6, 5.6):
        for y in (-0.85, 0.85):
            blocks(v, x, y, 3 if x != 2.6 else 2)
    sk = [(X0 + 0.02, 1.15, "metal_white_rust"), (X0 + 1.2, 1.2, "corrugated_rust"), (X0 + 3.6, 1.2, "metal_white_rust"), (2.0, 1.15, "corrugated"), (3.2, 1.25, "corrugated"),
          (4.9, 1.35, "metal_white_rust")]
    for sy in (1, -1):
        for i, (x, w, m) in enumerate(sk):
            if (sy, i) in ((1, 1), (-1, 2), (-1, 4)):
                continue
            with v.at(x, sy * (HW - 0.04), 0.0, rx=90 + sy * v.rng.uniform(1, 7), ry=0, rz=v.rng.uniform(-1.4, 1.4)):
                v.sheet(w, F0 + 0.02, m, 0.012, 2, 1)
    # tow bar with gas bottles
    for sy in (-1, 1):
        v.channel((X1 - 0.3, sy * 0.85, F0 - 0.12), (X1 + 1.25, 0, F0 - 0.16), 0.06, 0.14, 0.012, "metal_rust")
    v.cyl(0.05, 0.62, (X1 + 1.16, 0, 0), 8, "metal_dark_rust")
    v.box(0.24, 0.14, 0.1, (X1 + 1.28, 0, F0 - 0.14), "metal_dark_rust", c=0.02)
    v.box(0.5, 0.9, 0.04, (X1 + 0.42, 0, F0 - 0.02), "metal_plate")
    for y in (-0.21, 0.21):
        with v.at(X1 + 0.42, y, F0):
            v.lathe([(0.004, 0.0), (0.16, 0.02), (0.18, 0.08), (0.18, 0.72), (0.13, 0.86), (0.05, 0.92), (0.05, 1.0), (0.004, 1.0)], 12, "metal_white_rust" if y < 0 else "metal_rust")
            v.torus(0.1, 0.012, (0, 0, 1.0), 10, 4, "metal_dark_rust", a0=20, a1=340)
    c.box(1.3, 1.0, 1.7, (X1 + 0.6, 0, -0.1), base=True)

    # ---------- porch of pallets, steps, the good chair
    for g in (v, c):
        if g is c:
            with c.part():      # wedge, no steps to catch a wheel
                y0, y1, y2 = HW + 0.03, HW + 1.45, HW + 2.5
                for sx in (-0.25, 2.25):
                    c.face([(sx, y0, -0.2), (sx, y2, -0.2), (sx, y2, 0.0), (sx, y1, 0.68), (sx, y0, 0.68)], out=(-1 if sx < 0 else 1, 0, 0))
                for (ya, za), (yb, zb) in zip([(y0, 0.68), (y1, 0.68), (y2, 0.0), (y2, -0.2), (y0, -0.2)], [(y1, 0.68), (y2, 0.0), (y2, -0.2), (y0, -0.2), (y0, 0.68)]):
                    c.face([(-0.25, ya, za), (2.25, ya, za), (2.25, yb, zb), (-0.25, yb, zb)], out=(0, 0.01 if za != zb else 0, 1) if za > 0 else (0, 1 if yb == ya else 0, -1))
            continue
        for i in range(10):
            y = HW + 0.1 + i * 0.142
            if i == 6:
                continue
            v.board((-0.25 + v.rng.uniform(-0.05, 0.03), y, 0.665), (2.25 + v.rng.uniform(-0.04, 0.08), y, 0.665), 0.125, 0.028, "planks_raw", twist=v.rng.uniform(-1, 1))
        for x in (-0.18, 1.0, 2.18):
            v.board((x, HW + 0.03, 0.59), (x, HW + 1.46, 0.59), 0.05, 0.12, "planks_dark", up=(0, 0, 1))
            for y in (HW + 0.12, HW + 1.38):
                v.box(0.1, 0.1, 0.56, (x, y, 0), "planks_dark", base=True, uvrand=True, grain=(0, 0, 1))
        for i, (y, z) in enumerate(((HW + 1.7, 0.44), (HW + 2.0, 0.22))):
            v.board((0.55, y, z), (1.75, y + (0.03 if i else 0), z - (0.03 if i else 0)), 0.27, 0.035, "planks_raw")
        for x in (0.62, 1.68):
            v.board((x, HW + 1.5, 0.6), (x, HW + 2.2, 0.0), 0.2, 0.035, "planks_dark", up=(1, 0, 0))
    # chair, one leg shorter
    with v.at(1.85, HW + 0.75, 0.68, rz=200, rx=2, ry=-3):
        for sx in (-1, 1):
            v.tube([(sx * 0.26, 0.24, 0), (sx * 0.26, 0.2, 0.55), (sx * 0.26, -0.2, 0.58), (sx * 0.26, -0.3, 0.0)], 0.013, 5, "chrome")
            v.tube([(sx * 0.24, 0.22, 0.32), (sx * 0.24, -0.2, 0.3), (sx * 0.24, -0.38, 0.95)], 0.013, 5, "chrome")
        for i in range(5):
            v.box(0.48, 0.055, 0.004, (0, 0.18 - i * 0.085, 0.325), "metal_green" if i % 2 else "plastic_white")
            with v.at(0, -0.225 - i * 0.032, 0.42 + i * 0.11, rx=74):
                v.box(0.48, 0.06, 0.004, (0, 0, 0), "metal_green" if i % 2 else "plastic_white")
    parts.can(v, 1.35, HW + 1.1, 0.68)
    parts.can(v, 1.28, HW + 0.9, 0.68, tip=True)
    # fence board
    with v.at(-2.2, HW + 1.9, 0, rz=9, ry=3):
        v.box(0.08, 0.08, 1.35, (0, 0, -0.15), "planks_dark", base=True, grain=(0, 0, 1))
        v.box(0.86, 0.025, 0.6, (0, 0.055, 0.86), "metal_white_rust")
        v.sign("beware", 0.84, 0.578, 0.069, 0.571, nx=1)
    # ---------- on the roof: aerial, vent, tyres so that it stays on
    parts.antenna(v, -4.6, -0.9, TOP - 0.05, 2.4, 3)
    parts.vent_pipe(v, -2.4, -0.7, TOP - 0.03, 0.45, 0.045)
    parts.vent_pipe(v, -3.3, 0.8, TOP - 0.05, 0.3, 0.06)
    parts.tyre(v, 0.34, 0.2, (-0.8, 0.5, TOP + 0.07), (0.03, 0.05, 1))
    parts.tyre(v, 0.34, 0.2, (0.2, -0.75, TOP + 0.05), (0.0, -0.08, 1))
    v.cable((-6.3, -1.2, EV + 0.25), (-4.65, -0.9, TOP + 1.2), 0.25, 0.008, 5, 3)
    parts.rubble(v, [(-6, HW + 0.4, -3, HW + 1.6)], (0.04, 0.12), 5, ("concrete_dirty",), 3)
    v.stain((1.1, HW, FT), (0.9, 0.6, 0.5), 0.4)
    v.stain((-3.3, 0.8, TOP), (0.8, 0.8, 0.5), 0.4)
    return s


# ---------------------------------------------------------------- b

def half(s, x0, x1, tear, m, seed, holes_f, holes_b, col=True):
    """One half of the broken trailer, tear = +1 if the open end is at x1, placed by the matrix m."""
    v, c = s.v, s.c
    xt = x1 if tear > 0 else x0
    core0, core1 = (x0, x1 - 0.35) if tear > 0 else (x0 + 0.35, x1)
    with v.at(m=m):
        far = x0 if tear > 0 else x1
        for (p0, p1), hs, ax in ((((core1, HW), (core0, HW)), holes_f, -1), (((core0, -HW), (core1, -HW)), holes_b, 1)):
            v.wall(p0, p1, F0, EV, 0.08, "plywood", "plaster_beige" if tear > 0 else "plaster_pink", hs, step=1.4, jamb="metal_white_rust", cham=(0, 0),
                   ends=(tear > 0, tear < 0) if ax < 0 else (tear < 0, tear > 0), mit=(tear < 0, tear > 0) if ax < 0 else (tear > 0, tear < 0))
        a0, a1 = x0 - 0.6 * (tear < 0), x1 + 0.6 * (tear > 0)
        for p0, p1, hs, sd in (((a1, HW), (a0, HW), holes_f, seed), ((a0, -HW), (a1, -HW), holes_b, seed + 4)):
            sg = 1 if p1[0] > p0[0] else -1
            ho = [tuple(sorted(((h[0] - p0[0]) * sg, (h[1] - p0[0]) * sg))) + (h[2], h[3]) for h in hs]
            L = abs(p1[0] - p0[0])
            tx = (xt - p0[0]) * sg
            ho.append((tx, L + 1, 0, 9) if tx > L / 2 else (-1, tx, 0, 9))
            siding(v, p0, p1, ho, sd, ragged=(len(ho) - 1,), tear=0.55)
        p0, p1 = ((far, HW), (far, -HW)) if tear > 0 else ((far, -HW), (far, HW))
        v.wall(p0, p1, F0, EV, 0.08, "plywood", "plaster_beige", (), step=1.6, cham=(0, 0))
        siding(v, p0, p1, [], seed + 8)
        bulge(v, far, -tear, "metal_white_rust")
        for y in (-HW, HW):
            v.box(0.09, 0.09, EV - F0, (far + tear * 0.025, y - math.copysign(0.025, y), F0), "metal_grey", base=True, c=0.02, step=1.1)
        roof(s, x0 - (0.05 if tear > 0 else 0), x1 + (0.05 if tear < 0 else 0), (tear, 0.5), 0.95, seed)
        # floor with broken joists
        for i in range(9):
            y = -HW + 0.25 + i * (2 * HW - 0.5) / 8
            e = xt + tear * v.rng.uniform(-0.25, 0.4)
            v.board((far + tear * 0.1, y, FT - 0.02), (e, y, FT - 0.02), 0.36, 0.03, "planks_raw", jag=(0, 0.25))
        for i in range(4):
            y = -1.2 + i * 0.8
            v.board((far + tear * 0.1, y, F0 + 0.06), (xt + tear * v.rng.uniform(-0.2, 0.2), y, F0 + 0.06), 0.05, 0.12, "planks_raw", jag=(0, 0.2))
        frame_under(v, min(far, xt), max(far, xt))
        # roof bows sticking out
        for k in range(2):
            x = xt - tear * (0.12 + 0.75 * k)
            v.sweep([(-0.02, -0.05), (0.02, -0.05), (0.02, 0.0), (-0.02, 0.0)], [(x, y * 0.965, z - 0.035) for y, z in RL[1:-1]], "planks_raw", ups=[(0, y, 1.2) for y, z in RL[1:-1]])
        for y in linspace(-HW + 0.05, HW - 0.05, 2):       # torn end studs
            for k in range(2):
                v.board((xt - tear * (0.3 + k * 0.02), y, F0), (xt - tear * 0.3, y, EV), 0.05, 0.08, "planks_raw", up=(0, 1, 0))
    with c.at(m=m):
        ring = RL + [(RO, F0 - 0.9), (-RO, F0 - 0.9)]
        xs = cuts(x0, x1, 2.0)
        with c.part():
            for xa, xb in zip(xs, xs[1:]):
                for i in range(len(ring)):
                    a, b = ring[i], ring[(i + 1) % len(ring)]
                    c.face([(xa, *a), (xb, *a), (xb, *b), (xa, *b)], smooth=True)
            c.face([(x0, *q) for q in ring], out=(-1, 0, 0))
            c.face([(x1, *q) for q in ring], out=(1, 0, 0))


def peel_sheet(s, m, xt, tear, y0, y1, L, up, curl, seed, mat="metal_white_rust"):
    """Roof skin curling away from the tear like the lid of a sardine can."""
    v, c = s.v, s.c

    def P(t, y):
        a = up * t + curl * t * t
        n = 10
        x = z = 0.0
        for i in range(n):
            q = t * (i + 0.5) / n
            b = up * q + curl * q * q
            x += math.cos(b) * L * t / n
            z += math.sin(b) * L * t / n
        yy = y * (1 - 0.06 * t) + 0.05 * math.sin(3 * t + seed)
        base = next(z0 + (z1 - z0) * (y - ya) / (yb - ya) for (ya, z0), (yb, z1) in zip(RL, RL[1:]) if ya <= y <= yb and yb > ya)
        return (xt - tear * 0.25 + tear * x, yy, base + z + 0.02 * math.sin(yy * 4 + t * 5))
    ts, ys = linspace(0, 1, 9), linspace(y0, y1, 5)
    e = [v.rng.uniform(-0.1, 0.12) for _ in ys]
    for g in (v, c):
        with g.at(m=m), g.part():
            def Q(t, j):
                j = int(j)
                return P(t * (1 + (e[j] if t > 0.95 else 0)), ys[j])
            g.grid(Q, ts, list(range(5)), mat, smooth=True, flip=tear < 0)
            g.grid(lambda t, j: Vector(Q(t, j)) - Vector((0, 0, 0.015)), ts, list(range(5)), "metal_grey", smooth=True, flip=tear > 0)
            for t in (0.0, 1.0):
                for j in range(4):
                    a, b = Vector(Q(t, j)), Vector(Q(t, j + 1))
                    d = Vector((0, 0, 0.015))
                    g.face([a, b, b - d, a - d], "metal_grey", out=(tear * (1 if t else -1), 0, 0))
            for j in (0, 4):
                for a, b in zip(ts, ts[1:]):
                    p, q = Vector(Q(a, j)), Vector(Q(b, j))
                    d = Vector((0, 0, 0.015))
                    g.face([p, q, q - d, p - d], "metal_grey", out=(0, 1 if j else -1, 0))


def build_b():
    s = kit.Structure("trailer_home_b", seed=57, reach=2.6, rise=0.4)
    v, c, vc = s.v, s.c, s.vc
    zw = 1.55
    # left half: its far end still on the blocks, the torn end on the ground
    ML = Matrix.Translation((-6.45, 0.12, -0.06)) @ mat_rot(0, 10.5, 1.5) @ Matrix.Translation((6.3, 0, 0))
    MR = Matrix.Translation((6.5, -0.1, -0.02)) @ mat_rot(1.5, -11.5, -4.0) @ Matrix.Translation((-6.3, 0, 0))
    half(s, -6.3, -2.55, 1, ML, 21, [(-5.4, -4.2, zw, 2.45)], [(-5.0, -3.9, zw, 2.45)])
    half(s, 2.6, 6.3, -1, MR, 31, [(4.2, 5.6, zw, 2.45)], [(3.9, 5.1, 1.7, 2.4)])
    with v.at(m=ML):
        with v.facing((-4.8, HW, zw), (0, 1)):
            parts.window(v, 1.2, 0.9, 2, 1, "metal_grey", 0.02, ("shards", "ok"), 3, None)
            awning(v, 0, 1.05, 1.5, n=7, mats=("metal_red", "metal_white_rust"))
        with v.facing((-4.45, -HW, zw), (0, -1)):
            parts.window(v, 1.1, 0.9, 2, 1, "metal_grey", 0.02, ("ok", "broken"), 8, None)
        # kitchen along the back wall and across the end
        v.box(2.4, 0.55, 0.88, (-4.4, -HW + 0.38, FT), "plywood", base=True, c=0.01, grain=(0, 0, 1))
        v.box(2.46, 0.6, 0.04, (-4.4, -HW + 0.39, FT + 0.88), "metal_red", base=True, c=0.008)
        for i in range(4):
            v.box(0.52, 0.02, 0.66, (-5.3 + i * 0.59, -HW + 0.665, FT + 0.12), "planks_white", base=True, uvrand=True)
            v.box(0.02, 0.02, 0.1, (-5.1 + i * 0.59, -HW + 0.69, FT + 0.62), "chrome")
        v.box(0.5, 0.36, 0.02, (-4.7, -HW + 0.4, FT + 0.93), "steel_brushed")
        v.tube([(-4.7, -HW + 0.16, FT + 0.92), (-4.7, -HW + 0.16, FT + 1.2), (-4.7, -HW + 0.34, FT + 1.22), (-4.7, -HW + 0.36, FT + 1.14)], 0.014, 5, "chrome")
        for i in range(2):
            v.box(0.75, 0.32, 0.55, (-3.55 + i * 0.0 - i * 1.6, -HW + 0.27, 2.0), "planks_white", base=True, c=0.01, uvrand=True)
        v.box(0.72, 0.66, 1.55, (-5.8, 0.9, FT), "plastic_white", base=True, c=0.05)         # fridge
        v.box(0.03, 0.04, 0.4, (-5.42, 0.68, FT + 0.85), "chrome", base=True)
        with v.at(-3.7, 0.75, FT, rz=20):
            v.box(0.8, 0.8, 0.03, (0, 0, 0.72), "metal_yellow_rust", c=0.008)
            v.lathe([(0.24, 0), (0.22, 0.03), (0.03, 0.06), (0.03, 0.71)], 9, "chrome")
        parts.can(v, -3.6, 0.7, FT + 0.735)
        v.cable((-3.2, 0, TOP - 0.03), (-2.3, 0.3, 1.9), 0.12, 0.008, 6, 3)
        v.ball(0.05, (-2.3, 0.3, 1.87), 7, 5, "glass_dark")
    with v.at(m=MR):
        with v.facing((4.9, HW, zw), (0, 1)):
            parts.window(v, 1.4, 0.9, 2, 1, "metal_grey", 0.02, ("ok", "shards"), 5, None, boards=[(-0.9, 0.3, 0.2, 0.55, 0.2)])
        with v.facing((4.5, -HW, 1.7), (0, -1)):
            parts.louvre_window(v, 1.2, 0.7, 6, depth=0.0, gone=(1, 4), mat="metal_grey")
        # bedroom and what used to be the bathroom
        v.box(1.45, 1.95, 0.34, (5.4, -0.45, FT), "planks_dark", base=True, c=0.01)
        with v.at(5.38, -0.42, FT + 0.34, rz=3):
            v.box(1.4, 1.9, 0.2, (0, 0, 0), "fabric", base=True, c=0.05, step=0.5)
            v.box(0.5, 0.34, 0.12, (0.35, -0.72, 0.2), "plastic_white", base=True, c=0.05)
        v.wall((3.55, -HW + 0.08), (3.55, 0.15), FT, EV, 0.06, "plaster_pink", "plaster_blue", step=1.2, mit=(False, False), cham=(0, 0), ends=(True, True))
        toilet(v, 3.0, -1.05, FT, 0)
        v.box(0.06, 0.5, 0.7, (3.5, -0.95, 1.6), "glass_dark", base=True)
        v.cyl(0.05, 0.12, (2.9, -1.45, FT + 0.5), 8, "plastic_white", axis=(1, 0, 0))
        v.box(0.55, 0.42, 0.4, (3.9, 1.2, FT + 0.5), "planks_dark", base=True, c=0.02)        # television
        v.box(0.02, 0.34, 0.3, (3.62, 1.2, FT + 0.55), "glass_dark", base=True, c=0.006)
        v.box(0.5, 0.4, 0.5, (3.9, 1.2, FT), "planks_dark", base=True)
        for sx in (-1, 1):
            v.rod((3.9, 1.2, FT + 0.9), (3.9 + sx * 0.1, 1.2 + sx * 0.24, FT + 1.3), 0.006, 3, "chrome")
    # the lid
    peel_sheet(s, ML, -2.55, 1, -1.15, 0.85, 2.7, 0.35, 1.15, 1)
    peel_sheet(s, MR, 2.6, -1, -0.4, 1.2, 1.9, 0.15, 1.5, 2)
    # ---------- the middle: floor and lining on the sand, a car drives across
    xs, ys = linspace(-2.75, 2.8, 8), [-2.35, -1.95, -1.5, -0.8, 0.0, 0.8, 1.5, 1.95, 2.35]

    def fz(x, y):
        return lerp(0.055, -0.07, kit.smooth(1.5, 2.35, abs(y)))
    with c.part():
        n, m = len(xs), len(ys)
        for i in range(n - 1):
            for j in range(m - 1):
                q = [(xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])]
                c.face([(x, y, fz(x, y)) for x, y in q], smooth=True)
                c.face([(x, y, -0.4) for x, y in reversed(q)])
        for i in range(n - 1):
            for j, o in ((0, -1), (m - 1, 1)):
                c.face([(xs[i], ys[j], -0.4), (xs[i + 1], ys[j], -0.4), (xs[i + 1], ys[j], fz(0, ys[j])), (xs[i], ys[j], fz(0, ys[j]))], out=(0, o, 0))
        for j in range(m - 1):
            for i, o in ((0, -1), (n - 1, 1)):
                c.face([(xs[i], ys[j], -0.4), (xs[i], ys[j + 1], -0.4), (xs[i], ys[j + 1], fz(0, ys[j + 1])), (xs[i], ys[j], fz(0, ys[j]))], out=(o, 0, 0))
    for i in range(11):
        x = -2.7 + (i + 0.5) * 0.5
        if i in (4,):
            continue
        a, b = -1.62 + v.rng.uniform(-0.5, 0.15), 1.62 + v.rng.uniform(-0.15, 0.5)
        v.board((x, a, 0.042), (x + v.rng.uniform(-0.03, 0.03), b, 0.042), 0.47, 0.022, "planks_raw", jag=(0.25, 0.25), seg=2)
    with v.at(0.7, 0.3, 0.056, rz=8):         # a rag of linoleum, squares still visible
        o = kit.blob(0, 0, 1.5, 1.1, 4, 18, 0.35)
        v.region(o, (), "fabric", 0.8, 0.004)
    for x, y, rz, w, h, m_ in ((-1.6, 3.0, 24, 1.9, 0.9, "metal_blue"), (2.7, 3.1, -38, 1.5, 1.0, "metal_white_rust"), (-2.2, -3.0, 70, 1.7, 0.8, "metal_white_rust")):
        with v.at(x, y, 0.0, rz=rz, rx=2):
            v.sheet(w, h, m_, 0.01, 5, 2, bend=lambda a, b, w=w: 0.05 + 0.12 * math.sin(a / w * 5 + b) * math.sin(b / 0.9 * 3))
    with v.at(2.9, 2.35, 0.0, rz=35):          # hob
        v.box(0.6, 0.6, 0.85, (0, 0, 0), "plastic_white", base=True, c=0.02)
        for i in range(4):
            v.torus(0.07, 0.012, (0.14 * (1 if i % 2 else -1), 0.14 * (1 if i > 1 else -1), 0.86), 9, 4, "iron_dark")
        v.box(0.44, 0.02, 0.34, (0, 0.305, 0.35), "glass_dark", base=True)
    c.box(0.6, 0.6, 0.85, (2.9, 2.35, 0), base=True)
    for i in range(5):                          # lining boards leaning about
        x, y, a = v.rng.uniform(-3.4, 3.4), v.rng.choice((-1, 1)) * v.rng.uniform(2.3, 3.3), v.rng.uniform(0, 3)
        v.board((x, y, 0.03), (x + math.cos(a) * 1.1, y + math.sin(a) * 1.1, 0.05), 0.12, 0.02, "planks_raw", jag=(0.1, 0.2))
    for x, y in ((-6.0, 0.85), (-6.0, -0.75), (6.0, 0.8), (6.05, -0.95)):
        blocks(v, x, y, 3 if x < 0 else 2, 0.02)
    for x, sy in ((-3.4, 1), (3.9, -1)):
        parts.tyre(v, 0.38, 0.22, (x, sy * (HW + 0.35), 0.12), (0.05 * sy, 0.1, 1), 14)
    parts.rubble(v, [(-3, -3.2, 3, -2.3), (-3, 2.4, 1.6, 3.2)], (0.04, 0.1), 10, ("concrete_dirty",), 9)
    return s


def BUILD(i):
    parts.CH = 0.0
    try:
        return build_a() if i.endswith("a") else build_b()
    finally:
        parts.CH = 1.0
