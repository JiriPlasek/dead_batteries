"""Roadside pole sign, 15 m: the picture twice (it reads from both directions), prices below, an arrow with light bulbs."""
import math

import kit
import parts
from kit import linspace

IDS = ["price_sign"]
SHOTS = {"price_sign": dict(views=[(22, 3, 27, (0, 0, 7.4), 34), (-34, -2, 13, (0, 0, 12.4), 34)], cars=[(3.4, 2.6, 0, 160)])}


def can_sign(v, c, name, w, h, z, d=0.42, frame="metal_white_rust", ribs=5, hole=None):
    """Sheet metal box with a picture on both faces."""
    c.box(w, d, h, (0, 0, z), base=True)
    e = 0.07
    for a, b, sx, sz in ((0, z + e / 2, w, e), (0, z + h - e / 2, w, e), (-w / 2 + e / 2, z + h / 2, e, h - 2 * e), (w / 2 - e / 2, z + h / 2, e, h - 2 * e)):
        v.box(sx, d, sz, (a, 0, b), frame, c=0.015, step=1.0)
    v.sign(name, w - 2 * e, h - 2 * e, d / 2 - 0.03, z + e, nx=4, nz=3)
    with v.at(rz=180):
        v.sign(name, w - 2 * e, h - 2 * e, d / 2 - 0.03, z + e, nx=4, nz=3)


def BUILD(_):
    s = kit.Structure("price_sign", seed=9, reach=2.5, rise=0.6)
    v, c, vc = s.v, s.c, s.vc
    parts.footing(vc, 0, 0, 4.4, 1.5, 0.28)
    lean = kit.mat_rot(0.7, 1.3, 0)
    with vc.at(m=lean):
        for x in (-1.5, 1.5):
            c.box(0.34, 0.34, 14.6, (x, 0, 0.0), base=True)
            with v.at(x, 0, 0.27):
                v.box(0.62, 0.62, 0.03, (0, 0, 0.0), "metal_dark_rust", base=True, c=0.006)
                for a in (45, 135, 225, 315):
                    v.bolt((0.35 * math.cos(kit.rad(a)), 0.35 * math.sin(kit.rad(a)), 0.03), r=0.035, h=0.04)
                v.lathe([(0.165, z) for z in linspace(0.03, 8.0, 9)], 14, "metal_white_rust")
                v.lathe([(0.185, 8.0), (0.185, 8.12)], 14, "metal_dark_rust", wear=1.0)
                v.lathe([(0.15, z) for z in linspace(8.0, 14.4, 6)], 14, "metal_white_rust")
        # main board and prices
    with vc.at(m=lean @ kit.Matrix.Translation((0, 0, 1.05))):
        can_sign(v, c, "last_petrol", 5.8, 3.68, 9.75)
        can_sign(v, c, "petrol_prices", 3.9, 2.08, 7.35, 0.5)
        # one price tile hangs by a corner
        with v.at(-1.5, 0.27, 7.45, ry=-24):
            v.box(0.62, 0.02, 0.36, (0.2, 0, -0.32), "metal_white_rust", c=0.005)
        # arrow: starts over the board, turns down beside it and points at the pumps
        arrow = [(-3.45, 13.62), (2.9, 13.95), (3.75, 13.55), (4.05, 12.75), (4.0, 10.7), (4.6, 10.72), (3.6, 9.15), (2.95, 10.66), (3.38, 10.68), (3.42, 12.55),
                 (3.25, 13.0), (2.75, 13.25), (-3.45, 13.35)]
        t = 0.3
        pl = [(x, z) for x, z in arrow]
        with v.part():
            P, T = kit.triangulate(kit.dens(kit.ccw(pl), 0.8))
            for q in T:
                v.face([(P[i][0], t / 2, P[i][1]) for i in q], "metal_yellow_rust", out=(0, 1, 0))
                v.face([(P[i][0], -t / 2, P[i][1]) for i in q], "metal_yellow_rust", out=(0, -1, 0))
            D = kit.dens(kit.ccw(pl), 0.8)
            for i in range(len(D)):
                a, b = D[i], D[(i + 1) % len(D)]
                v.face([(a[0], -t / 2, a[1]), (b[0], -t / 2, b[1]), (b[0], t / 2, b[1]), (a[0], t / 2, a[1])], "metal_red", out=(b[1] - a[1], 0, a[0] - b[0]), wear=0.7)
        c.box(6.6, t, 0.4, (-0.2, 0, 13.6))
        c.box(0.9, t, 4.0, (3.75, 0, 11.4))
        line = [(-3.2 + i * 0.52, 13.5 + (i / 11) * 0.09) for i in range(12)] + [(3.05, 13.5), (3.48, 13.2), (3.7, 12.75), (3.71, 12.25), (3.71, 11.75), (3.71, 11.25), (3.71, 10.75), (3.68, 10.25), (3.62, 9.75)]
        parts.bulbs(v, [(x, t / 2, z) for x, z in line], 0.075, 6, 0.72, 4)
        with v.at(rz=180):
            parts.bulbs(v, [(-x, t / 2, z) for x, z in line[::2]], 0.075, 6, 0.6, 5)
        for x in (-2.4, 0.0, 2.4):
            v.bar((x, 0, 13.35), (x, 0, 13.6), 0.1, 0.1, "metal_dark_rust")
    with vc.at(m=lean):
        # climbing irons, conduit, switch box
        parts.ladder(v, (1.5, -0.24, 2.4), (1.5, -0.24, 10.8), 0.36, (0, -1, 0), 0.34, gone=(5, 6, 13), fix=(0.1, 0.1), pole=True)
        v.tube([(-1.5, 0.2, 0.25), (-1.5, 0.2, 8.4)], 0.03, 6, "metal_dark_rust")
        v.box(0.42, 0.2, 0.6, (-1.5, 0.27, 1.5), "metal_green", c=0.015)
        with v.at(-1.72, 0.37, 1.5, rz=-105):
            v.box(0.42, 0.015, 0.6, (-0.21, 0, 0), "metal_green", c=0.004)
        for z in (3.6, 7.9):
            v.bar((-1.5, 0, z), (1.5, 0, z), 0.09, 0.09, "metal_rust", up=(0, 0, 1))
        v.bar((-1.5, 0.0, 3.6), (1.5, 0.0, 7.9), 0.05, 0.05, "metal_rust", up=(0, 1, 0))
        c.box(3.0, 0.1, 0.12, (0, 0, 3.6))
    v.cable((-1.75, -0.1, 8.1), (-4.9, -3.4, 0.05), 0.12, 0.012, 5)
    v.cable((1.75, -0.1, 8.1), (4.9, -3.4, 0.05), 0.12, 0.012, 5)
    for x in (-4.9, 4.9):
        v.box(0.3, 0.3, 0.3, (x, -3.4, -0.1), "concrete_dirty", c=0.03)
    parts.rubble(v, [(-2.4, -1.2, 2.4, 1.2)], (0.05, 0.14), 9, ("concrete_dirty",), 6)
    return s
