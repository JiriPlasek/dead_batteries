"""Buzzard: a raider's quadcopter welded together round a gas bottle, with a skull on its nose and a machine gun under it.

Origin in the middle of the bottle. About 1.8 m across the rotor guards.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import kit as k  # noqa: E402
from kit import *  # noqa: E402,F403
from carparts import dents, recess, round_lamp, spike  # noqa: E402
from machineparts import NO, Rig, band, blade, square_tube  # noqa: E402

RB = 0.168                      # bottle radius
MX, MYF, MYR = 0.508, 0.470, -0.470  # rotor hubs
ZH = 0.300                      # hub height
RR, RG = 0.355, 0.386           # rotor and guard radius

# -- bottle ----------------------------------------------------------------
PROF = [(0.0, -0.452), (0.055, -0.448), (0.105, -0.432), (0.142, -0.402), (0.162, -0.362), (RB, -0.310), (RB, -0.17), (RB, -0.03), (RB, 0.11), (RB, 0.235)]
PROF += [(RB * math.cos(t), 0.235 + 0.205 * math.sin(t)) for t in np.radians([16, 32, 47, 61, 75, 90])]
_r, _y = np.array(PROF).T
_s = np.r_[0, np.cumsum(np.hypot(np.diff(_r), np.diff(_y)))]
FR = k.pchip(list(zip(_s, _r)))
FY = k.pchip(list(zip(_s, _y)))
TIP = _s[-1]
YS = np.linspace(0, TIP, 400)
RHO = lambda y: np.interp(y, FY(YS), TIP - YS)  # distance from the tip of the nose along the skin


def bottle_grid(n, sub, warp):
    s = np.concatenate([np.linspace(a, b, sub, endpoint=False) for a, b in zip(_s[:-1], _s[1:])] + [[TIP]])
    m = len(s) - 1

    def at(u, v):
        q = s[int(round(u * m))]
        a = v * TAU
        r = FR(q)
        return -r * math.sin(a), FY(q), r * math.cos(a)

    g = grid(at, m, n, "red", ang=60, wear=1.0)
    # seam at the top, welded shut
    return g.warp(warp).weld(1e-6).clean(1e-9)


def face_map(p):
    """Flat coordinates on the nose: (sideways, up), distances measured along the skin."""
    a = np.arctan2(p[:, 0], p[:, 2])
    r = RHO(p[:, 1])
    return np.stack([r * np.sin(a), r * np.cos(a)], 1)


def on_nose(ref, s, t):
    """Point and normal on the nose for flat coordinates."""
    r, a = math.hypot(s, t), math.atan2(s, t)
    q = TIP - r
    return ref.near((FR(q) * math.sin(a), FY(q), FR(q) * math.cos(a)))


def tile(ref, poly, mat, h=0.0022, cen=None):
    """Painted patch: a polygon in nose coordinates laid on the skin."""
    c = np.mean(poly, 0) if cen is None else np.asarray(cen, float)
    pts = [on_nose(ref, *q) for q in list(poly) + [c]]
    n = len(poly)
    g = Geo([p + m * h for p, m in pts], [(i, (i + 1) % n, n) for i in range(n)], mat, 60.0, -1)
    fn, _ = g.normals()
    if float(fn[0] @ pts[-1][1]) < 0:
        g.f = [q[::-1] for q in g.f]
    return g


def body_bottle():
    knock = dents([((0.15, -0.21, 0.09), 0.075, 0.020, (-1, 0, -0.5)), ((-0.16, 0.05, -0.04), 0.060, 0.016, (1, 0, 0.2)),
                   ((0.06, -0.40, 0.12), 0.070, 0.018, (-0.3, 0.6, -0.8)), ((-0.12, -0.28, 0.12), 0.055, 0.012, (1, 0, -1))])
    s = Surf(bottle_grid(22, 1, knock), Ref(bottle_grid(88, 4, knock)), half=False)
    half = [(0.0, 0.212), (0.060, 0.206), (0.114, 0.180), (0.150, 0.134), (0.166, 0.078), (0.160, 0.028), (0.142, -0.004), (0.150, -0.034), (0.134, -0.066),
            (0.100, -0.080), (0.092, -0.118), (0.086, -0.190), (0.056, -0.216), (0.0, -0.222)]
    skull = catmull(half + [(-a, b) for a, b in half[-2:0:-1]], 4, closed=True)
    nose = lambda c, n: c[1] > 0.10
    ins, _, _ = s.cut(lambda p: sd_poly(face_map(p), skull), nose, snap=0.24)
    s.paint(ins, "bone", 60.0, 1.0)
    out = []
    mouth = [(0.0, -0.090), (0.040, -0.088), (0.076, -0.082), (0.080, -0.130), (0.074, -0.184), (0.040, -0.199), (0.0, -0.204)]
    ms = fillet(mouth + [(-a, b) for a, b in mouth[-2:0:-1]], 0.012, 1, closed=True)
    ins, _, _ = s.cut(lambda p: sd_poly(face_map(p), ms), nose, snap=0.24)
    s.paint(ins, "trim", 60.0, 0.2)
    # eye sockets, sunk into the nose; the brows come down towards the middle
    eye = np.array([(0.024, 0.030), (0.034, 0.052), (0.078, 0.094), (0.118, 0.090), (0.126, 0.052), (0.100, 0.012), (0.052, 0.004)])
    for sx in (1, -1):
        e = fillet(eye * (sx, 1), 0.014, 2, closed=True)
        fl, _ = recess(s, lambda p, e=e: sd_poly(face_map(p), e), nose, 0.020, "trim", "trim", 0.004, wear=0.3)
        out.append(fl)
    ref = s.ref
    # nose hole and grin
    out.append(tile(ref, [(0.0, -0.012), (0.026, -0.052), (0.012, -0.060), (0.0, -0.046), (-0.012, -0.060), (-0.026, -0.052)], "trim", cen=(0, -0.034)))
    rnd = random.Random(4)
    for row, (t0, t1) in enumerate(((-0.092, -0.140), (-0.148, -0.198))):
        for i in range(7):
            x = (i - 3) * 0.0215
            if (row, i) in ((0, 5), (1, 1)):
                continue
            w = 0.0088
            c = 0.012 * (x / 0.07) ** 2
            lo, hi = t1 + c + rnd.uniform(-0.003, 0.003), t0 + c * 0.4
            sq = 0.7 if row == 0 else 1.0
            sr = 1.0 if row == 0 else 0.7
            out.append(tile(ref, [(x - w * sq, lo), (x + w * sq, lo), (x + w * sr, hi), (x - w * sr, hi)], "bone", 0.0018))
    # one eye is a camera, the other is just angry
    p, n = on_nose(ref, 0.076, 0.050)
    out.append(place(round_lamp(0.024, 0.014, 0.007, "light_rear", "metal", 12, lite=True), p - n * 0.006, n))
    p, n = on_nose(ref, -0.076, 0.050)
    out.append(place(round_lamp(0.015, 0.007, 0.008, "glass", "trim", 9, lite=True), p - n * 0.010, n))
    # seams, straps, valve
    for y in (-0.316, 0.238):
        out.append(lathe([(RB - 0.003, -0.008), (RB + 0.0045, 0.0), (RB - 0.003, 0.008)], 22, "red", caps=NO, ang=180, wear=0.6)
                   .xf(T(0, y, 0), R("x", -90)))
    for y in (-0.235, 0.150):
        out.append(lathe([(RB - 0.001, -0.017), (RB + 0.007, -0.0165), (RB + 0.007, 0.0165), (RB - 0.001, 0.017)], 22, "metal", caps=NO, wear=0.35).xf(T(0, y, 0), R("x", -90)))
    out.append(lathe([(0.034, 0), (0.034, 0.014), (0.018, 0.022), (0.018, 0.045), (0.024, 0.047), (0.024, 0.066), (0, 0.070)], 8, "brass", caps=NO)
               .xf(T(0, -0.446, 0), R("x", 90)))
    out.append(cyl(0.030, 0.012, 9, mat="red", at=(0, 0, 0)).xf(T(0, -0.530, 0), R("x", 90)))
    # five-bar gates: one stroke for every car
    rnd = random.Random(3)
    for sx, y0, z0, n in ((1, -0.085, 0.030, 2), (-1, -0.150, 0.020, 2)):
        for i in range(n * 5 - (2 if sx < 0 else 0)):
            g5, j = divmod(i, 5)
            y = y0 + sx * 0 + g5 * 0.085 + j * 0.0135
            p0, p1 = (y, z0 - 0.026), (y + rnd.uniform(-0.003, 0.003), z0 + 0.028 + rnd.uniform(-0.006, 0.004))
            if j == 4:
                p0, p1 = (y0 + g5 * 0.085 - 0.010, z0 - 0.020 + rnd.uniform(-0.004, 0.004)), (y0 + g5 * 0.085 + 0.052, z0 + 0.024)
            d = unit(np.subtract(p1, p0))
            e = np.array((-d[1], d[0])) * 0.0030
            pm = np.add(p0, p1) / 2
            q = [ref.side(*c, sx) for c in (np.subtract(p0, e), np.add(p0, e), np.subtract(pm, e), np.add(pm, e), np.subtract(p1, e), np.add(p1, e))]
            g = Geo([a + m * 0.0018 for a, m in q], [(0, 1, 3, 2), (2, 3, 5, 4)], "bone", 60.0, -1)
            if g.normals()[0][0][0] * sx < 0:
                g.f = [t[::-1] for t in g.f]
            out.append(g)
    return join(s.geo(), out), ref


# -- frame -----------------------------------------------------------------
def arm_ends(sx, sy):
    return np.array((sx * 0.085, sy * 0.185, 0.202)), np.array((sx * MX, MYF if sy > 0 else MYR, 0.208))


def frame():
    g = []
    out = [(-0.075, -0.300), (0.075, -0.300), (0.118, -0.235), (0.118, -0.120), (0.070, -0.060), (0.070, 0.060), (0.118, 0.120), (0.118, 0.235), (0.075, 0.280),
           (-0.075, 0.280), (-0.118, 0.235), (-0.118, 0.120), (-0.070, 0.060), (-0.070, -0.060), (-0.118, -0.120), (-0.118, -0.235)]
    g.append(plate(out, 0.010, 0.003, mat="metal", wear=0.4).move(z=0.180))
    for y in (-0.235, 0.150):  # saddle lugs under the straps' bolts
        for sx in (1, -1):
            g.append(box(0.012, 0.034, 0.040, 0, mat="metal", at=(sx * 0.055, y, 0.166)))
            g.append(place(bolt(0.012), (sx * 0.055, y, 0.190)))
    rnd = random.Random(2)
    for sx in (1, -1):
        for sy in (1, -1):
            a, b = arm_ends(sx, sy)
            d = unit(b - a)
            g.append(square_tube(a, b - d * 0.030, 0.034, 0.030, mat="metal"))
            # brace up from the bottle
            y = 0.150 if sy > 0 else -0.235
            foot = np.array((sx * (RB + 0.004), y, -0.030))
            g.append(rod(foot, a + (b - a) * 0.62 - (0, 0, 0.014), 0.0085, 5, "metal"))
            g.append(place(bolt(0.012), foot, (sx, 0, 0)))
            for t in (0.10,):
                g.append(place(bolt(0.009), a + (b - a) * t + (0, 0, 0.0145)))
            # motor pod: a dented food tin
            c = np.array((b[0], b[1], 0))
            tin = [(0.0, 0.181), (0.052, 0.183), (0.049, 0.206), (0.046, 0.213), (0.049, 0.220), (0.052, 0.246), (0.040, 0.250)]
            g.append(lathe(tin, 9, "metal", caps=NO, ang=60, wear=0.4).move(*c))
            # guard: flat bar round the outside, on three stays
            mid = math.degrees(math.atan2(sy, sx))
            span = 236.0 if not (sx < 0 and sy < 0) else 196.0
            arc = [math.radians(mid + q) for q in np.linspace(-span / 2, span / 2, 17)]
            wob = [1 + 0.008 * math.sin(3 * t + sx) for t in arc]
            path = [(c[0] + RG * w * math.cos(t), c[1] + RG * w * math.sin(t), ZH + 0.004 * math.sin(2 * t)) for t, w in zip(arc, wob)]
            # the ends are bent in, out of the way
            for i, q in ((0, 0.93), (-1, 0.93)):
                path[i] = (c[0] + (path[i][0] - c[0]) * q, c[1] + (path[i][1] - c[1]) * q, path[i][2])
            g.append(sweep(path, [(-0.0035, -0.021), (0.0035, -0.021), (0.0035, 0.021), (-0.0035, 0.021)], mat="rust" if (sx, sy) == (-1, 1) else "metal",
                           ang=40, wear=0.35))
            for q in (-78, 0, 78):
                t = math.radians(mid + q)
                e = np.array((math.cos(t), math.sin(t), 0))
                g.append(tube([c + e * 0.040 + (0, 0, 0.186), c + e * 0.20 + (0, 0, 0.196), c + e * 0.345 + (0, 0, 0.236), c + e * (RG - 0.004) + (0, 0, 0.292)],
                              0.0065, 4, mat="metal", caps=False))
            # wires along the arm with ties
            w = [a + (sx * -0.01, 0, 0.04), a + d * 0.10 + (0, 0, 0.021), a + d * 0.24 + (0, 0, 0.024), a + d * 0.36 + (0, 0, 0.020), b - d * 0.062 + (0, 0, 0.026),
                 b - d * 0.030 + (0, 0, 0.052)]
            g.append(cable(w, 0.0070, 3, 2, "red" if sy > 0 else "rubber"))
            for t in (0.36, 0.66):
                p = a + (b - a) * t
                g.append(lathe([(0.0275, -0.004), (0.0275, 0.004)], 4, "trim", caps=NO, start=PI / 4, wear=0.0).xf(k.aim(d, (0, 0, 1), p + (0, 0, 0.004)), S(1, 1.16, 1)))
    # teeth on the front guards
    for sx in (1, -1):
        for q in (-32, -12, 8, 28):
            t = math.radians((62 if sx > 0 else 118) + q)
            e = np.array((math.cos(t), math.sin(t), 0))
            g.append(place(lathe([(0.0085, -0.004), (0.0065, 0.022), (0, 0.062 + 0.014 * rnd.random())], 5, "metal", caps=NO, wear=0.4),
                           np.array((sx * MX, MYF, ZH)) + e * (RG + 0.001), e))
    return g


# -- rotors ----------------------------------------------------------------
def rotor(kind, at):
    """Bell, nut and blades; turns counter-clockwise seen from above."""
    g = [lathe([(0.044, 0.254), (0.044, 0.281), (0.037, 0.289), (0.014, 0.290), (0.014, ZH + 0.004)], 12, "trim", caps=NO, ang=40, wear=0.5),
         lathe([(0.030, ZH - 0.003), (0.030, ZH + 0.009), (0.0, ZH + 0.009)], 8, "metal", caps=NO),
         lathe([(0.012, ZH + 0.009), (0.012, ZH + 0.024), (0.007, ZH + 0.032), (0, ZH + 0.034)], 6, "brass", caps=NO, ang=35)]
    if kind == "wood":  # the spare: a carved two-blader
        b = blade([(0.0, 0.044, 0.026, 32, 0), (0.05, 0.046, 0.024, 32, 0), (0.12, 0.070, 0.015, 24, 0.004), (0.22, 0.074, 0.011, 16, 0.006),
                   (0.31, 0.056, 0.008, 12, 0.004), (RR - 0.004, 0.024, 0.005, 10, 0.0)], "wood", 0.15)
        n = 2
    else:
        b = blade([(0.018, 0.042, 0.008, 30, 0), (0.060, 0.048, 0.008, 29, 0), (0.110, 0.079, 0.007, 24, 0.008), (0.250, 0.068, 0.006, 15, 0.006),
                   (RR, 0.038, 0.004, 11, -0.012)], "metal", 0.35)
        n = 3
    for i in range(n):
        g.append(b.xf(T(0, 0, ZH + 0.004), R("z", 360 / n * i + 20)))
    return join(g).move(at[0], at[1], 0)


# -- battery, electronics, aerials ----------------------------------------
def top_side():
    g = []
    # pack of cells wrapped in tape
    for i, x in enumerate((-0.036, 0.036)):
        g.append(box(0.068, 0.250, 0.062, 0.010, 1, "plastic").xf(T(x, -0.095, 0.222), R("z", 1.5 * (i - 0.5))))
        g.append(box(0.0695, 0.120, 0.0635, 0, mat="yellow").xf(T(x, -0.10, 0.222), R("z", 1.5 * (i - 0.5))).filter(lambda c, n: abs(n[1]) < 0.5 and n[2] > -0.5))
    for y in (-0.185, -0.015):
        p = fillet([(0.082, 0.186), (0.080, 0.258), (-0.080, 0.258), (-0.082, 0.186)], 0.014, 2)
        g.append(sweep([(a, y, b) for a, b in p], [(-0.016, -0.003), (0.016, -0.003), (0.015, 0.003), (-0.015, 0.003)], up=(1, 0, 0), mat="fabric", wear=0.1, caps=False))
    # flight controller out of something else, with its capacitors
    g.append(box(0.120, 0.110, 0.006, 0, mat="trim", at=(0, 0.125, 0.212)))
    for x, y in ((-0.05, 0.08), (0.05, 0.08), (0.05, 0.17), (-0.05, 0.17)):
        g.append(cyl(0.005, 0.024, 5, mat="brass", at=(x, y, 0.200)))
    g.append(box(0.044, 0.044, 0.014, 0.003, 1, "plastic", at=(0.022, 0.142, 0.222)))
    for i in range(5):
        g.append(box(0.0035, 0.040, 0.016, 0, mat="metal", at=(0.022 + (i - 2) * 0.009, 0.142, 0.236)).filter(lambda c, n: n[2] > -0.5))
    for x, y, r, h in ((-0.030, 0.098, 0.013, 0.040), (-0.030, 0.130, 0.013, 0.040), (-0.032, 0.160, 0.009, 0.026)):
        g.append(lathe([(r, 0), (r, h - 0.001), (0, h)], 8, "plastic" if r > 0.01 else "copper", caps=NO).move(x, y, 0.215))
    g.append(cable([(0.030, 0.030, 0.225), (0.040, 0.055, 0.250), (0.030, 0.085, 0.245), (0.012, 0.100, 0.218)], 0.007, 4, 2, "red"))
    g.append(cable([(0.012, 0.030, 0.225), (0.006, 0.060, 0.262), (-0.006, 0.080, 0.250), (0.002, 0.095, 0.218)], 0.007, 4, 2, "rubber"))
    # rabbit ears off somebody's television
    for sx in (1, -1):
        a = np.array((sx * 0.020, -0.262, 0.196))
        d = unit((sx * 0.50, -0.52, 0.70))
        x = 0.0
        for r, ln in ((0.0060, 0.17), (0.0042, 0.15), (0.0026, 0.12)):
            g.append(rod(a + d * x, a + d * (x + ln), r, 4, "chrome", wear=0.2))
            x += ln
        g.append(ball(0.008, 5, 3, "chrome").move(*(a + d * x)))
        g.append(place(cyl(0.012, 0.020, 7, mat="plastic"), a, d))
    g.append(box(0.075, 0.036, 0.018, 0.004, 1, "plastic", at=(0, -0.262, 0.197)))
    return g


# -- gun -------------------------------------------------------------------
def gun(ref):
    zc = -0.262
    g = [box(0.056, 0.290, 0.078, 0.006, 1, "metal", at=(0, 0.060, zc)),
         box(0.050, 0.180, 0.012, 0, mat="trim", at=(0, 0.080, zc + 0.043), wear=0.3),
         box(0.040, 0.060, 0.050, 0, mat="trim", at=(0, -0.108, zc), wear=0.3)]
    # slotted jacket
    n, rows = 12, 7
    ys = [0.205, 0.235, 0.295, 0.315, 0.375, 0.395, 0.455, 0.480]
    ro, ri = 0.031, 0.027
    v = [(r * math.cos(TAU * i / n), y, zc + r * math.sin(TAU * i / n)) for r in (ro, ri) for y in ys for i in range(n)]
    ix = lambda s, j, i: s * len(ys) * n + j * n + i % n
    hole = lambda j, i: j in (1, 3, 5) and (i + (j // 2) % 2) % 2 == 0
    f = []
    for j in range(rows):
        for i in range(n):
            if hole(j, i):
                a, b, c, d = (j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)
                for p, q in ((a, b), (b, c), (c, d), (d, a)):
                    f.append((ix(0, *p), ix(0, *q), ix(1, *q), ix(1, *p)))
                continue
            f.append((ix(0, j, i), ix(0, j + 1, i), ix(0, j + 1, i + 1), ix(0, j, i + 1))[::-1])
            f.append((ix(1, j, i), ix(1, j + 1, i), ix(1, j + 1, i + 1), ix(1, j, i + 1)))
    jk = Geo(v, f, "metal", 50.0, 0.8)
    fn, _ = jk.normals()
    c0 = jk.v[list(jk.f[0])].mean(0) - (0, 0, zc)
    if fn[0][0] * c0[0] + fn[0][2] * c0[2] < 0:
        jk.f = [q[::-1] for q in jk.f]
    g.append(jk)
    Y = lambda p, n_, m, **kw: lathe(p, n_, m, caps=NO, **kw).xf(T(0, 0, zc), R("x", -90))
    g.append(Y([(0.036, 0.198), (0.036, 0.212), (0.031, 0.214)], 12, "metal"))
    g.append(Y([(0.031, 0.474), (0.035, 0.476), (0.035, 0.494), (0.012, 0.497)], 12, "metal"))
    g.append(Y([(0.012, 0.20), (0.012, 0.40), (0.012, 0.625)], 8, "trim", ang=180))
    g.append(Y([(0.012, 0.612), (0.021, 0.622), (0.021, 0.640), (0.016, 0.648), (0.021, 0.656), (0.021, 0.690), (0.0125, 0.692), (0.0125, 0.655),
                (0.0, 0.655)], 9, "metal", ang=40))
    # sights, cocking handle, spade grips nobody will ever hold
    g.append(box(0.004, 0.014, 0.034, 0, mat="metal", at=(0, 0.484, zc + 0.048)))
    g.append(rod((0.026, 0.090, zc + 0.010), (0.062, 0.090, zc + 0.010), 0.006, 6, "metal"))
    g.append(place(ball(0.010, 7, 5, "plastic"), (0.064, 0.090, zc + 0.010)))
    # yoke off the front strap
    for sx in (1, -1):
        g.append(plate([(-0.030, 0.0), (0.030, 0.0), (0.017, -0.115), (-0.017, -0.115)], 0.007, 0.002, mat="metal").xf(
            T(sx * 0.040 + (0.0 if sx > 0 else -0.007), 0.150, -0.145), R("z", 90), R("x", 90), T(0, 0, 0)))
        g.append(place(bolt(0.012), (sx * 0.047, 0.150, zc + 0.012), (sx, 0, 0)))
    g.append(rod((-0.05, 0.150, zc + 0.012), (0.05, 0.150, zc + 0.012), 0.007, 6, "metal"))
    # ammunition tin and belt
    cx, cy, cz = -0.020, -0.255, -0.255
    g.append(box(0.120, 0.170, 0.130, 0.008, 1, "yellow", at=(cx, cy, cz)))
    g.append(box(0.128, 0.178, 0.022, 0.006, 1, "yellow", at=(cx, cy, cz + 0.068)))
    g.append(box(0.122, 0.060, 0.050, 0, mat="paper", at=(cx, cy, cz - 0.012)).filter(lambda c, n: abs(n[0]) > 0.5))
    for y in (-0.300, -0.215):
        g.append(sweep([(cx - 0.066, y, cz - 0.02), (cx - 0.066, y, cz + 0.081), (cx - 0.10, y, -0.110)], [(-0.012, -0.0025), (0.012, -0.0025), (0.012, 0.0025), (-0.012, 0.0025)],
                       up=(1, 0, 0), mat="metal", caps=False))
        g.append(sweep([(cx + 0.066, y, cz - 0.02), (cx + 0.066, y, cz + 0.081), (cx + 0.12, y, -0.115)], [(-0.012, -0.0025), (0.012, -0.0025), (0.012, 0.0025), (-0.012, 0.0025)],
                       up=(-1, 0, 0), mat="metal", caps=False))
    path = resample(catmull([(cx - 0.030, cy + 0.070, cz + 0.050), (cx - 0.038, cy + 0.108, cz + 0.076), (cx - 0.045, cy + 0.155, cz + 0.060),
                             (-0.066, -0.055, zc + 0.006), (-0.062, 0.000, zc + 0.012), (-0.030, 0.045, zc + 0.012)], 8), 0.0170)
    rnd = random.Random(8)
    shell = join(lathe([(0.0074, -0.030), (0.0070, 0.014)], 5, "brass", caps=(True, False), ang=60, wear=0.2),
                 lathe([(0.0070, 0.014), (0.0, 0.040)], 5, "copper", caps=NO, ang=180, wear=0.0))
    for p, q in zip(path[:-1], path[1:]):
        d = unit(q - p)
        ax = unit(np.cross(d, (1.0, 0.15, 0.0)) if abs(d[0]) < 0.9 else np.cross(d, (0.0, 1.0, 0)))
        side = np.array((-1.0, 0.12 * rnd.uniform(-1, 1), 0.05))
        g.append(place(shell, (p + q) / 2, unit(side - (side @ d) * d), ax))
    return g


# -- tail, feet, ruff ------------------------------------------------------
def tail():
    g = [box(0.150, 0.060, 0.010, 0.003, 1, "metal", at=(0, -0.440, 0.048))]
    mats = ("metal", "rust", "red", "metal", "rust")
    rnd = random.Random(5)
    for i, a in enumerate((-44, -21, 2, 24, 46)):
        ln = 0.345 - 0.0021 * abs(a) + 0.012 * (i % 2)
        w = 0.040
        out = [(-w * 0.62, 0.0), (w * 0.62, 0.0), (w, ln * 0.45), (w * 0.86, ln * 0.88), (w * 0.10, ln), (-w * 0.05, ln * 0.93), (-w * 0.80, ln * 0.90), (-w, ln * 0.45)]
        p = plate(out, 0.005, 0, mat=mats[i], rim=0.007)
        q = p.warp(lambda v: np.stack([v[:, 0], v[:, 1], v[:, 2] - 0.30 * v[:, 1] ** 2 - 1.2 * v[:, 0] ** 2 * (1 if rnd.random() < 2 else 0)], 1))
        g.append(q.xf(T(0, -0.445, 0.052 + 0.0052 * (i % 2)), R("z", 180 + a), T(0, 0.012, 0)))
        r = math.radians(a)
        g.append(place(bolt(0.008), (math.sin(r) * 0.040, -0.445 - math.cos(r) * 0.040, 0.062)))
    # tail lamp
    g.append(place(round_lamp(0.017, 0.012, 0.005, "light_rear", "trim", 8, lite=True), (0.0, -0.424, 0.115), (0, -0.8, 0.45)))
    return g


def feet():
    """Meat-hook talons."""
    g = []
    for sx in (1, -1):
        hip = np.array((sx * 0.120, -0.060, -0.112))
        kn = np.array((sx * 0.215, -0.120, -0.235))
        an = np.array((sx * 0.190, -0.070, -0.345))
        g.append(tube(fillet([hip, kn, an], 0.03, 2), 0.0105, 5, mat="metal", caps=False))
        g.append(place(lathe([(0.024, -0.008), (0.022, 0.010), (0.011, 0.014)], 8, "metal", caps=NO), hip, unit(kn - hip)))
        g.append(place(ball(0.018, 7, 4, "metal"), an))
        g.append(place(cyl(0.013, 0.040, 7, mat="trim"), kn, (0, 1, 0)))
        for a, ln in ((-34, 1.0), (4, 1.12), (42, 1.0), (180, 0.80)):
            r = math.radians(a)
            d = np.array((math.sin(r) * sx, math.cos(r), 0.0))
            pts = [an, an + d * 0.052 * ln + (0, 0, 0.010), an + d * 0.094 * ln + (0, 0, -0.020), an + d * 0.098 * ln + (0, 0, -0.062), an + d * 0.074 * ln + (0, 0, -0.096)]
            g.append(tube(pts, 0.0100, 5, mat="metal", scale=[1.0, 0.98, 0.86, 0.60, 0.10], wear=0.3, caps=False))
    return g


def ruff():
    """Collar of rags behind the skull, like the bird has."""
    g = []
    rnd = random.Random(11)
    n = 18
    y = 0.196
    for i in range(n):
        a = TAU * (i + rnd.uniform(-0.25, 0.25)) / n
        e, s = np.array((math.sin(a), 0, math.cos(a))), np.array((math.cos(a), 0, -math.sin(a)))
        w, ln = rnd.uniform(0.026, 0.038), rnd.uniform(0.085, 0.125)
        b = np.array((0, -1, 0))
        c = np.array((0, y, 0)) + e * (RB + 0.003)
        tw = rnd.uniform(-0.3, 0.3)
        p = [c + s * w, c - s * w]
        m1 = c + e * ln * 0.42 + b * ln * 0.22 + s * tw * 0.02
        m2 = c + e * ln * 0.62 + b * ln * 0.72 + s * tw * 0.05
        p += [m1 + s * w * 0.95 + e * 0.004, m1 - s * w * 0.95 - e * 0.004, m2 + s * w * 0.50, m2 - s * w * 0.42]
        p.append(c + e * ln * 0.55 + b * ln * 1.10 + s * tw * 0.08)
        f = [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 6)]
        q = Geo(p, f, "fabric", 80.0, 0.2)
        r = q.copy()
        r.f = [t[::-1] for t in r.f]
        g += [q, r]
    g.append(tube([(RB * 1.03 * math.sin(t), y + 0.004, RB * 1.03 * math.cos(t)) for t in np.linspace(0, TAU, 16, endpoint=False)], 0.0095, 4, closed=True, mat="fabric"))
    return g


def grime(p, n):
    """Streaks run down the bottle from the straps, soot at the back and round the muzzle."""
    a = np.arctan2(p[:, 0], p[:, 2])
    on = smoothstep(RB + 0.012, RB + 0.002, np.hypot(p[:, 0], p[:, 2])) * (np.abs(p[:, 1]) < 0.47)
    st = 0.5 + 0.5 * np.sin(p[:, 1] * 61 + 1.7 * np.sin(p[:, 1] * 23)) * np.cos(a * 0.5)
    g = on * (0.16 + 0.30 * st * smoothstep(0.3, 1.6, np.abs(a)) + 0.35 * smoothstep(-0.25, -0.45, p[:, 1]))
    tip = np.linalg.norm(p - (0, 0.67, -0.262), axis=1)
    return np.maximum(g, 0.75 * smoothstep(0.16, 0.02, tip))


def main():
    k.reset()
    rig = Rig("buzzard", rays=48, reach=0.30)
    bot, ref = body_bottle()
    body = join(bot, frame(), top_side(), gun(ref), tail(), feet(), ruff())
    rig.part("body", body, grime=grime)
    hubs = [(-MX, MYF), (MX, MYF), (-MX, MYR), (MX, MYR)]
    for i, h in enumerate(hubs):
        rig.part("rotor_%d" % (i + 1), rotor("wood" if i == 2 else "steel", h), (h[0], h[1], ZH), reach=0.1)
    rig.empty("muzzle", (0, 0.695, -0.262))
    rig.write()
    for n, g in (("bottle", bot), ("frame", join(frame())), ("top", join(top_side())), ("gun", join(gun(ref))), ("tail", join(tail())), ("feet", join(feet())),
                 ("ruff", join(ruff()))):
        print("  part", n, g.tris())


main()
