"""Abductor: a small flying saucer, hired by the look of it, that picks cars up. 5.2 m across.

Origin in the middle of the hull. The outer ring is its own node and spins; the hull hangs in the middle of it.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import kit as k  # noqa: E402
from kit import *  # noqa: E402,F403
from carparts import dents, round_lamp  # noqa: E402
from machineparts import NO, Rig, band, on_prof, shingles, stud, studs  # noqa: E402

# profiles are (radius, height), running upwards / outside in for the top and inside out for the belly
TOP_OUT = [(1.715, 0.050), (1.722, 0.120), (1.690, 0.150), (1.560, 0.170), (1.430, 0.188), (1.290, 0.213), (1.140, 0.250)]
TOP_IN = [(1.180, 0.234), (1.020, 0.285), (0.915, 0.345), (0.870, 0.400)]
BELLY_IN = [(0.800, -0.300), (1.000, -0.276), (1.240, -0.226)]
BELLY_OUT = [(1.200, -0.243), (1.440, -0.176), (1.640, -0.108), (1.705, -0.066), (1.715, 0.050)]
RIN = [(1.770, 0.020), (1.768, 0.130), (1.800, 0.158), (2.060, 0.120), (2.330, 0.066), (2.500, 0.030)]
UNDER = [(1.770, 0.020), (1.768, -0.070), (1.800, -0.094), (2.060, -0.080), (2.330, -0.062), (2.500, -0.050)]

KNOCKS = [((1.22, 0.76, 0.20), 0.27, 0.075, (-0.3, -0.1, -1)), ((-0.98, -1.05, 0.21), 0.30, 0.070, (0.2, 0.2, -1)), ((-1.25, 0.85, -0.16), 0.30, 0.065, (0.3, -0.1, 1)),
          ((0.55, -1.25, -0.20), 0.26, 0.055, (0, 0.3, 1)), ((-0.60, 0.72, 0.45), 0.17, 0.035, (0.8, -0.8, 0)), ((-0.75, 1.24, 0.19), 0.22, 0.050, (0, -0.2, -1))]


def polar(r, a, z):
    return np.array((r * math.cos(a), r * math.sin(a), z))


def flip(g):
    g = g.copy()
    g.f = [q[::-1] for q in g.f]
    return g


def hull():
    n, st = 12, math.radians(7)
    g = [shingles(TOP_OUT, n, 4, st, 0.011, ("metal", "metal", "metal", "rust", "metal", "metal", "metal"), wear=0.5),
         shingles(TOP_IN, n, 3, st + 0.26, 0.009, ("metal",), wear=0.5),
         shingles(BELLY_OUT, n, 3, st, 0.011, ("metal", "metal", "metal", "metal", "metal", "rust", "metal"), wear=0.5),
         shingles(BELLY_IN, n, 2, st + 0.26, 0.009, ("metal",), wear=0.5)]
    pts = []
    for i in range(n):
        a = st + TAU * (i + 1) / n + 0.012
        for t in (0.30, 0.43, 0.56, 0.69, 0.82):
            pts.append(on_prof(TOP_OUT, t, a, 0.010))
        for t in (0.12, 0.34, 0.56, 0.76):
            pts.append(on_prof(BELLY_OUT, t, a, 0.010))
        for t in (0.42, 0.72):
            pts.append(on_prof(TOP_IN, t, a + 0.262, 0.009))
        for q in (0.30, 0.66):
            pts.append(on_prof(TOP_IN, 0.09, st + TAU * (i + q) / n, 0.004))
    g.append(studs(pts, 0.0165))
    # patch bolted over a hole
    c, m = on_prof(TOP_OUT, 0.62, math.radians(-52), 0.012)
    g.append(place(plate(fillet([(-0.17, -0.12), (0.16, -0.14), (0.19, 0.11), (-0.14, 0.13)], 0.02, 1, closed=True), 0.010, 0.003, mat="metal", rim=0.012), c, m, (0, 0, 1)))
    for x, y in ((-0.13, -0.09), (0.125, -0.105), (0.15, 0.08), (-0.105, 0.095)):
        q = np.r_[x, y, 0.010, 1]
        g.append(place(bolt(0.017), (aim(m, (0, 0, 1), c) @ q)[:3], m))
    # hatch with a hand wheel
    c, m = on_prof(TOP_OUT, 0.70, math.radians(168), 0.010)
    g.append(place(lathe([(0.205, -0.02), (0.200, 0.016), (0.180, 0.022), (0.0, 0.026)], 16, "metal", caps=NO, wear=0.6), c, m))
    g.append(place(join(torus(0.085, 0.011, 12, 4, "red").move(z=0.075), lathe([(0.018, 0.02), (0.018, 0.085), (0, 0.09)], 6, "metal", caps=NO),
                        [rod((0, 0, 0.074), (0.085 * math.cos(a), 0.085 * math.sin(a), 0.074), 0.008, 4, "red") for a in (0.4, 0.4 + TAU / 3, 0.4 + 2 * TAU / 3)]), c, m))
    return g


def cabin():
    """Wall with portholes under the dome."""
    z0, z1, r0, r1 = 0.385, 0.520, 0.875, 0.842
    g = [lathe([(r0 + 0.012, z0 - 0.012), (r0 + 0.012, z0 + 0.012), (r0, z0 + 0.016), (r1, z1), (r1 + 0.020, z1 + 0.006), (r1 + 0.020, z1 + 0.030), (r1 - 0.015, z1 + 0.040),
                (0.775, z1 + 0.042)], 28, "metal", caps=NO, ang=40, wear=0.5)]
    n = 11
    for i in range(n):
        a = TAU * (i + 0.35) / n
        p, d = polar((r0 + r1) / 2, a, (z0 + z1) / 2 + 0.006), np.r_[math.cos(a), math.sin(a), 0.24]
        lit = i not in (3, 7, 8)
        g.append(place(join(lathe([(0.052, -0.012), (0.052, 0.012), (0.036, 0.014), (0.036, 0.001)], 10, "metal", caps=NO, ang=40, wear=0.5),
                            lathe([(0.0365, 0.004), (0, 0.004)], 10, "light_front" if lit else "glass", caps=NO, wear=0.0)), p, d))
        g.append(place(stud(0.011), polar(r1 + 0.021, a + TAU / n / 2, z1 + 0.018), polar(1, a + TAU / n / 2, 0)))
    return g


DOME_R, DOME_Z, DOME_H = 0.755, 0.560, 0.585


def dome():
    prof = [(DOME_R * math.cos(t), DOME_Z + DOME_H * math.sin(t)) for t in np.radians([0, 13, 26, 40, 55, 72, 90])]
    g = [lathe(prof, 28, "glass_clear", caps=NO, ang=180, wear=0.0)]
    g.append(lathe([(DOME_R + 0.030, DOME_Z - 0.002), (DOME_R + 0.030, DOME_Z + 0.022), (DOME_R - 0.004, DOME_Z + 0.030), (DOME_R - 0.020, DOME_Z - 0.002)], 28, "metal", caps=NO, wear=0.5))
    # three ribs to a ball on top
    for i in range(3):
        a = math.radians(100 + 120 * i)
        path = [polar((DOME_R + 0.006) * math.cos(t), a, DOME_Z + (DOME_H + 0.006) * math.sin(t)) for t in np.radians([2, 13, 26, 40, 55, 72, 85])]
        nr = [unit((p[0], p[1], (p[2] - DOME_Z) * 2.2)) for p in path]
        g.append(moulding(path, nr, [(-0.016, -0.006), (0.016, -0.006), (0.013, 0.010), (-0.013, 0.010)], mat="metal", wear=0.4, caps=False))
    t = DOME_Z + DOME_H
    g.append(lathe([(0.105, t - 0.022), (0.100, t + 0.010), (0.045, t + 0.022), (0.020, t + 0.030), (0.016, t + 0.105)], 12, "metal", caps=NO, ang=40))
    for i in range(3):
        g.append(lathe([(0.0, 0.0), (0.040 - 0.007 * i, 0.004), (0.0, 0.009)], 8, "copper", caps=NO).move(z=t + 0.046 + 0.020 * i))
    g.append(ball(0.030, 8, 6, "chrome").move(z=t + 0.128))
    # cracked, and seen to with tape
    for rot, ln in ((38, 0.17), (-34, 0.15)):
        a0, e0 = math.radians(203), math.radians(38)
        c = np.array((DOME_R * math.cos(e0) * math.cos(a0), DOME_R * math.cos(e0) * math.sin(a0), DOME_Z + DOME_H * math.sin(e0)))
        nn = unit((c[0], c[1], (c[2] - DOME_Z) * (DOME_R / DOME_H) ** 2))
        m = aim(nn, (0, 0, 1), c) @ R("z", rot)
        path, nr = [], []
        for s in np.linspace(-ln, ln, 5):
            p = (m @ np.r_[s, 0, 0, 1])[:3]
            q = p - (0, 0, DOME_Z)
            q = q / math.sqrt((q[0] / DOME_R) ** 2 + (q[1] / DOME_R) ** 2 + (q[2] / DOME_H) ** 2) * 1.008
            path.append(q + (0, 0, DOME_Z))
            nr.append(unit((q[0], q[1], q[2] * (DOME_R / DOME_H) ** 2)))
        g.append(moulding(path, nr, [(-0.026, 0.0), (0.026, 0.0), (0.026, 0.002), (-0.026, 0.002)], mat="fabric", wear=0.0, caps=False))
    return g


def pilot():
    """A grey in a hi-vis waistcoat, both hands on the wheel, taking this seriously."""
    big = T(0, -0.02, 0.520) @ S(1.27) @ T(0, 0, -0.520)
    return [lathe([(0.780, 0.520), (0.0, 0.524)], 20, "trim", caps=NO), join(driver()).xf(big), dice()]


def driver():
    zf = 0.520
    g = []

    def skull(v):
        v = v.copy()
        lo = smoothstep(0.15, -1.0, v[:, 2])
        v[:, 0] *= 1 - 0.62 * lo
        v[:, 1] *= 1 - 0.50 * lo
        v[:, 1] += 0.16 * lo
        return v

    head = ball(1.0, 12, 9, "bone").warp(skull).scale(0.118, 0.128, 0.150)
    hz, hy = zf + 0.272, 0.045
    H = T(0, hy, hz) @ R("x", -9)
    g.append(head.xf(H))
    ref = Ref(ball(1.0, 32, 24, "bone").warp(skull).scale(0.118, 0.128, 0.150))
    for sx in (1, -1):
        p, m = ref.ray((sx * 0.058, 1.0, -0.018), (0, -1, 0))
        g.append(ball(1.0, 10, 6, "glass").scale(0.053, 0.029, 0.018).xf(H, aim(m, (sx * 0.55, 0, 1), p - m * 0.004)))
    g.append(tube([(0, 0.0, zf + 0.09), (0, 0.022, zf + 0.15)], 0.026, 7, mat="bone", caps=False))
    # waistcoat
    secs = []
    for z, w, d, y in ((0.0, 0.085, 0.060, -0.030), (0.05, 0.098, 0.068, -0.022), (0.098, 0.122, 0.066, -0.006), (0.120, 0.105, 0.052, 0.002), (0.132, 0.040, 0.034, 0.008)):
        secs.append([(w * math.cos(t), y + d * math.sin(t), zf + z) for t in np.linspace(0, TAU, 12, endpoint=False)])
    g.append(loft(secs, mat="yellow", ang=70, wear=0.1))
    band_ = [(0.103 * math.cos(t), -0.021 + 0.073 * math.sin(t), zf + 0.052) for t in np.linspace(0, TAU, 12, endpoint=False)]
    g.append(sweep(band_, [(0.0, -0.011), (0.004, -0.011), (0.004, 0.011), (0.0, 0.011)], closed=True, mat="white", wear=0.0))
    # wheel, column, arms
    wc, wn = np.array((0, 0.235, zf + 0.108)), unit((0, -0.80, 0.60))
    g.append(place(torus(0.088, 0.0095, 14, 5, "trim"), wc, wn))
    for a in (90, 210, 330):
        m = aim(wn, (0, 0, 1), wc)
        g.append(rod(wc, (m @ np.r_[0.086 * math.cos(k.rad(a)), 0.086 * math.sin(k.rad(a)), 0, 1])[:3], 0.008, 4, "metal"))
    g.append(rod(wc, wc - wn * 0.16, 0.013, 6, "metal"))
    m = aim(wn, (0, 0, 1), wc)
    for sx in (1, -1):
        h = (m @ np.r_[-sx * 0.080, 0.040, 0.004, 1])[:3]
        g.append(tube(catmull([(sx * 0.106, 0.0, zf + 0.104), (sx * 0.158, 0.070, zf + 0.060), h], 3), 0.0135, 6, mat="bone", caps=False))
        g.append(ball(0.0225, 6, 4, "bone").scale(1, 1.2, 1).move(*h))
    # dashboard with a screen, seat back, dice
    g.append(box(0.360, 0.080, 0.070, 0.010, 1, "metal", at=(0, 0.385, zf + 0.036)))
    g.append(box(0.120, 0.012, 0.070, 0, mat="trim", at=(0.10, 0.355, zf + 0.105)))
    g.append(box(0.100, 0.014, 0.052, 0, mat="glow", at=(0.10, 0.352, zf + 0.105)).filter(lambda c, n: n[1] < -0.5))
    g.append(box(0.200, 0.030, 0.230, 0.014, 1, "fabric", at=(0, -0.115, zf + 0.115)))
    return g


def dice():
    g = []
    top = np.array((0.13, 0.22, DOME_Z + DOME_H * 0.92))
    for (dx, dy, ln, s), rot in zip(((-0.030, 0.045, 0.095, 0.042), (0.034, 0.052, 0.125, 0.042)), (20, 55)):
        p = top + (dx, dy, -ln)
        g.append(rod(top, p, 0.0022, 3, "trim"))
        g.append(box(s, s, s, 0, mat="white", wear=0.2).xf(T(*(p - (0, 0, s * 0.5))), R("z", rot), R("x", 12)))
    return join(g)


def emitter():
    """Underside: a dark well with glowing rings, vanes and a lens."""
    g = [lathe([(0.690, -0.200), (0.690, -0.312), (0.712, -0.330), (0.790, -0.326), (0.812, -0.292)], 32, "metal", caps=NO, ang=50, wear=0.7)]
    up = lambda pr, n, m, **kw: lathe(pr, n, m, caps=NO, **kw)
    g.append(up([(0.0, -0.205), (0.700, -0.205)], 24, "trim"))
    g.append(up([(0.470, -0.206), (0.480, -0.232), (0.630, -0.232), (0.640, -0.206)], 32, "glow", wear=0.0))
    g.append(up([(0.270, -0.206), (0.285, -0.262), (0.330, -0.268), (0.350, -0.206)], 24, "metal", wear=0.5))
    g.append(up([(0.0, -0.312), (0.110, -0.302), (0.200, -0.278), (0.262, -0.240), (0.285, -0.206)], 20, "glow", ang=180, wear=0.0))
    for i in range(10):
        a = TAU * i / 10 + 0.2
        v = plate([(0.325, -0.205), (0.325, -0.270), (0.400, -0.292), (0.700, -0.292), (0.700, -0.205)], 0.018, 0, mat="metal", wear=0.4)
        g.append(v.xf(R("z", math.degrees(a)), R("x", 90), T(0, 0, -0.009)))
    for i in range(16):
        a = TAU * i / 16
        g.append(place(stud(0.0135), polar(0.752, a, -0.3275), (0, 0, -1)))
    return g


def gear():
    """Two landing balls and a supermarket trolley castor where the third one was."""
    g = []
    for i in range(3):
        a = math.radians(90 + 60 + 120 * i)
        c, m = on_prof(BELLY_IN, 0.86, a)
        c[:2] *= 1.03
        g.append(place(lathe([(0.262, -0.03), (0.262, 0.020), (0.236, 0.030), (0.215, 0.026)], 18, "metal", caps=NO, wear=0.6), c, m))
        if i != 2:
            g.append(place(ball(0.212, 16, 9, "metal").filter(lambda q, n: q[2] > -0.05), c, m))
            continue
        g.append(place(lathe([(0.225, 0.004), (0.0, 0.008)], 14, "trim", caps=NO), c, m))
        p = c + (0, 0, -0.02)
        g.append(lathe([(0.0, -0.075), (0.030, -0.075), (0.030, 0.03)], 8, "metal", caps=NO).move(*p))
        g.append(box(0.100, 0.070, 0.008, 0, mat="metal", at=p + (0, 0, -0.070)))
        F = T(*p) @ R("z", 38)
        for sx in (1, -1):
            f = plate([(-0.030, -0.070), (0.028, -0.070), (0.078, -0.165), (0.050, -0.175)], 0.006, 0, mat="chrome", wear=0.5)
            g.append(f.xf(F, T(sx * 0.034 + 0.003, 0, 0), R("z", 90), R("x", 90)))
        g.append(place(join(lathe([(0.030, -0.018), (0.070, -0.018), (0.076, -0.010), (0.076, 0.010), (0.070, 0.018), (0.030, 0.018)], 14, "rubber", caps=NO, wear=0.2),
                            lathe([(0.0, -0.020), (0.034, -0.020), (0.034, 0.020), (0.0, 0.020)], 8, "plastic", caps=NO)), (F @ np.r_[0, 0.064, -0.168, 1])[:3], (F @ np.r_[1, 0, 0, 0])[:3]))
        # wires nobody reconnected
        for j, (dx, mt) in enumerate(((0.10, "red"), (0.135, "rubber"), (0.12, "copper"))):
            q = c + unit((math.cos(a + 1.9 + j * 0.5), math.sin(a + 1.9 + j * 0.5), 0)) * dx
            g.append(tube([q + (0, 0, 0.02), q + (0.01, 0.01, -0.05), q + (0.03 - 0.03 * j, 0.02 * j, -0.10 - 0.02 * j)], 0.007, 4, mat=mt))
    return g


def l_plate():
    """Learner plate, tied on with string. Faces +Z, reads along +X."""
    w = 0.155
    g = [plate(rrect(w * 2, w * 2, 0.02, 1), 0.006, 0, mat="white", rim=0.012)]
    L = [(-0.070, -0.105), (0.080, -0.105), (0.080, -0.055), (-0.012, -0.055), (-0.012, 0.110), (-0.070, 0.110)]
    g.append(plate(L, 0.0085, 0, mat="red", wear=0.1))
    for x in (-0.12, 0.12):
        g.append(tube([(x, 0.128, 0.008), (x * 1.1, 0.17, 0.012), (x * 1.3, 0.24, 0.0)], 0.0045, 3, mat="fabric", caps=False))
        g.append(ball(0.009, 5, 3, "fabric").move(x, 0.128, 0.008))
    return join(g)


def plates():
    g = []
    for a, t in ((90 - 17, 0.60), (270 + 12, 0.60)):
        c, m = on_prof(TOP_OUT, t, math.radians(a), 0.026)
        # upright for somebody standing outside: the top edge points at the dome
        inward = np.array((-math.cos(k.rad(a)), -math.sin(k.rad(a)), 0.25))
        g.append(place(l_plate(), c, m, inward))
    return g


def ray_gun():
    """Little turret under the front of the hull. Returns (geo, muzzle)."""
    c = np.array((0.0, 1.38, -0.235))
    d = unit((0, 1.0, -0.13))
    g = [place(lathe([(0.150, -0.10), (0.150, 0.030), (0.110, 0.055)], 14, "metal", caps=NO, wear=0.5), c, (0, 0.10, -1)),
         ball(0.118, 14, 8, "trim").move(*(c + (0, 0.01, -0.045)))]
    b = c + (0, 0.01, -0.050)
    g.append(place(lathe([(0.062, 0.05), (0.062, 0.150), (0.044, 0.170), (0.034, 0.180), (0.030, 0.500), (0.040, 0.505), (0.040, 0.535), (0.022, 0.540), (0.0, 0.532)], 12, "metal",
                         caps=NO, wear=0.5), b, d))
    for i in range(4):
        r = 0.082 - 0.010 * i
        g.append(place(lathe([(0.028, -0.006), (r, -0.004), (r, 0.004), (0.028, 0.006)], 14, "copper", caps=NO, wear=0.5), b + d * (0.225 + 0.058 * i), d))
    g.append(place(ball(0.024, 8, 5, "glow"), b + d * 0.560, d))
    g.append(cable([b + (0.05, 0.02, 0.09), b + d * 0.10 + (0.09, 0, 0.03), b + d * 0.20 + (0.075, 0, -0.02), b + d * 0.23 + (0.03, 0, -0.03)], 0.010, 5, 2, "red"))
    return join(g), b + d * 0.60


def ring():
    n = 16
    g = [shingles(RIN[::-1], n, 4, 0.0, 0.010, ("metal",) * 9 + ("rust",), wear=0.5)]
    und = [(r, z) for r, z in UNDER]
    g.append(shingles(und, n, 3, 0.0, 0.010, ("metal",) * 6 + ("rust", "metal", "metal"), wear=0.5))
    # rolled rim
    g.append(lathe([(2.490, -0.056), (2.545, -0.060), (2.590, -0.036), (2.600, -0.008), (2.588, 0.020), (2.545, 0.042), (2.490, 0.036)], 48, "metal", caps=NO, ang=60, wear=0.4))
    pts = []
    for i in range(n):
        a = TAU * (i + 1) / n + 0.010
        for t in (0.20, 0.50, 0.76):
            pts.append(on_prof(RIN[::-1], t, a, 0.009))
        pts.append(on_prof(UNDER, 0.55, a, 0.009))
        pts.append(on_prof(UNDER, 0.88, a, 0.009))
    g.append(studs(pts, 0.0165))
    # scoops, open on the trailing side
    for i in range(n):
        a = TAU * (i + 0.5) / n
        c, m = on_prof(RIN[::-1], 0.47, a, 0.006)
        L, W, H = 0.165, 0.055, 0.052

        def at(u, v):
            x = (u - 0.5) * 2
            s = (1 - x * x) ** 0.5 if abs(x) < 1 else 0.0
            return x * L, W * (1.0 - 2.4 * v), H * s * (1 - v) ** 1.5 - 0.004

        sc = grid(lambda u, v: at(u, v), 6, 3, "metal", ang=60, wear=0.4)
        if sc.normals()[0][8][2] < 0:
            sc = flip(sc)
        mouth = Geo([(x, y - 0.004, z - 0.001) for x, y, z in [at(j / 6, 0) for j in range(7)]], [tuple(range(7))], "trim", 40, 0.0)
        if mouth.normals()[0][0][1] < 0:
            mouth = flip(mouth)
        q = join(sc, mouth).weld(1e-6).clean()
        rad_out = np.array((math.cos(a), math.sin(a), 0))
        x = unit(rad_out - (rad_out @ m) * m)
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(m, x), m, c
        g.append(q.xf(M))
        # running lights under the rim
        b, bn = on_prof(UNDER, 0.955, a + 0.10, 0.004)
        mat = ("glow", "light_front", "glow", "trim")[i % 4] if i != 5 else "trim"
        g.append(place(join(lathe([(0.042, -0.004), (0.034, 0.016)], 7, "metal", caps=NO, wear=0.4),
                            lathe([(0.034, 0.012), (0.021, 0.028), (0.0, 0.033)], 7, mat, caps=NO, ang=180, wear=0.0)), b, bn))
    knock = dents([((2.20, 0.60, 0.09), 0.26, 0.060, (0, 0, -1)), ((-1.2, -1.95, 0.08), 0.28, 0.07, (0, 0, -1)), ((-2.40, 0.95, 0.0), 0.30, 0.11, (0.9, -0.3, 0.2)),
                   ((0.95, 2.40, 0.0), 0.26, 0.09, (-0.3, -1, -0.4)), ((-0.9, 1.95, 0.10), 0.22, 0.05, (0, 0, -1))])
    return join(g).warp(knock)


def grime(p, n):
    """Streaks run outwards and down from the dome and the portholes; the belly is sooted round the emitter."""
    r, a = np.hypot(p[:, 0], p[:, 1]), np.arctan2(p[:, 1], p[:, 0])
    st = np.clip(0.5 + 0.6 * np.sin(a * 11) * np.sin(a * 17 + 1) + 0.25 * np.sin(a * 41), 0, 1)
    top = (n[:, 2] > 0.15) & (p[:, 2] < 0.40)
    g = np.where(top, 0.22 + 0.60 * st * smoothstep(1.80, 0.95, r), 0.0)
    wall = (r > 0.78) & (p[:, 2] > 0.37) & (p[:, 2] < 0.53)
    g = np.maximum(g, np.where(wall, 0.15 + 0.45 * st, 0.0))
    bel = n[:, 2] < -0.3
    return np.maximum(g, np.where(bel, 0.20 + 0.60 * smoothstep(1.45, 0.80, r) * (0.55 + 0.45 * st) * (r > 0.70), 0.0))


def main():
    k.reset()
    rig = Rig("abductor", rays=48, reach=0.55)
    gun, tip = ray_gun()
    knock = dents(KNOCKS)
    skin = join(hull(), cabin(), plates()).warp(knock)
    rest = join(dome(), pilot(), emitter(), gear(), gun)
    # dark slot between hull and ring
    gap = lathe([(1.700, -0.060), (1.700, 0.120)], 32, "trim", caps=NO)
    body = join(skin, rest, gap)
    rng = ring()
    rig.part("body", body, grime=grime)
    rig.part("rotor_ring", rng, grime=lambda p, n: 0.14 + 0.38 * smoothstep(2.35, 1.8, np.hypot(p[:, 0], p[:, 1]))
             * np.clip(0.6 + 0.6 * np.sin(np.arctan2(p[:, 1], p[:, 0]) * 13), 0, 1))
    rig.empty("beam", (0, 0, -0.33), d=(0, 0, -1), up=(0, 1, 0))
    rig.empty("muzzle", tip, d=(0, 1.0, -0.13))
    rig.write()
    for n, f in (("hull", hull), ("cabin", cabin), ("dome", dome), ("pilot", pilot), ("emitter", emitter), ("gear", gear), ("plates", plates)):
        print("  part", n, join(f()).tris())


main()
