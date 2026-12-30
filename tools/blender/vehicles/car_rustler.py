"""Rustler: raider buggy welded together from a chopped coupe, a cowcatcher and somebody's cattle."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as k  # noqa: E402
from carparts import *  # noqa: E402,F403
from kit import *  # noqa: E402,F403

AF, AR = 1.30, -1.24
RF, RR = 0.41, 0.52
XF, XR = 0.86, 0.90
NO = (False, False)

ROWS = [  # y, half width of roof, belt and sill, heights of top, roof edge, belt and sill
    (1.500, 0.00, 0.00, 0.00, 0.950, 0.930, 0.800, 0.560),
    (1.490, 0.17, 0.200, 0.17, 0.955, 0.932, 0.800, 0.550),
    (1.410, 0.255, 0.305, 0.255, 0.985, 0.950, 0.812, 0.530),
    (1.120, 0.300, 0.352, 0.300, 1.030, 0.990, 0.830, 0.500),
    (0.800, 0.345, 0.405, 0.360, 1.066, 1.022, 0.850, 0.460),
    (0.520, 0.405, 0.480, 0.445, 1.092, 1.040, 0.868, 0.425),
    (0.355, 0.430, 0.530, 0.505, 1.140, 1.080, 0.884, 0.405),
    (0.110, 0.420, 0.560, 0.540, 1.400, 1.330, 0.896, 0.390),
    (-0.080, 0.415, 0.568, 0.550, 1.458, 1.386, 0.900, 0.385),
    (-0.380, 0.412, 0.570, 0.552, 1.460, 1.388, 0.902, 0.385),
    (-0.640, 0.395, 0.562, 0.540, 1.405, 1.334, 0.900, 0.400),
    (-0.880, 0.360, 0.540, 0.510, 1.300, 1.230, 0.894, 0.450),
    (-1.060, 0.330, 0.515, 0.480, 1.190, 1.125, 0.884, 0.540),
]
DENTS = [
    ((0.10, 0.95, 1.05), 0.20, 0.030, (0, 0, -1)), ((-0.20, 1.25, 1.00), 0.16, 0.028, (0.2, 0, -1)), ((0.56, -0.35, 0.72), 0.22, 0.030, (-1, 0, 0)),
    ((-0.57, 0.05, 0.66), 0.20, 0.040, (1, 0, 0)), ((-0.30, -0.45, 1.44), 0.22, 0.040, (0.3, 0, -1)), ((0.25, -0.15, 1.46), 0.16, 0.022, (0, 0, -1)),
    ((0.38, 0.86, 0.70), 0.18, 0.030, (-1, 0, 0)), ((-0.36, 1.18, 0.72), 0.16, 0.030, (1, 0, 0)), ((-0.54, -0.80, 0.70), 0.20, 0.035, (1, 0, 0)),
    ((0.52, -0.90, 0.95), 0.18, 0.030, (-1, 0.2, 0)),
]


def cage():
    v, f, n = [], [], 8
    for y, wr, wb, ws, zt, zr, zb, zs in ROWS:
        v += [(0, y, zt), (wr * 0.55, y, zt - 0.012 * min(1, wr * 4)), (wr * 0.90, y, lerp(zt, zr, 0.55)), (lerp(wr, wb, 0.05), y, zr - 0.035),
              (lerp(wr, wb, 0.62), y, lerp(zr, zb, 0.56)), (wb, y, zb), (wb * 0.995, y, lerp(zb, zs, 0.5)), (ws, y, zs)]
    for j in range(len(ROWS) - 1):
        for i in range(n - 1):
            f.append((j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1))
    m = len(ROWS)
    cr = [(j * n + 5, (j + 1) * n + 5, 0.55) for j in range(1, m - 1)] + [(j * n + 3, (j + 1) * n + 3, 0.35) for j in range(5, m - 1)]
    cr += [(j * n + 2, (j + 1) * n + 2, 0.2) for j in range(1, 5)]
    cr += [(n + i, n + i + 1, 0.5) for i in range(n - 1)] + [(6 * n + i, 6 * n + i + 1, 0.5) for i in range(4)]
    return Geo(v, f, "paint", 60, 0.3), cr


def patch_on(s, poly, ax, where, mat, h=0.010, bead=0.0075, rivets=0, seed=0):
    """Scrap plate welded on the half surface, with its bead."""
    pl, ch = s.patch(lambda p: sd_poly(p[:, ax], poly), where, h, mat, 0.0035)
    g = [pl]
    for c in ch:
        q = c.thin(0.004)
        if bead:
            pts = np.vstack([q.p, q.p[:1]]) if q.closed else q.p
            nn = np.vstack([q.n, q.n[:1]]) if q.closed else q.n
            g.append(weld_bead(pts + nn * 0.004, bead, seed, "metal", 3, 5.0))
        if rivets:
            idx = np.linspace(0, len(c.p) - 1, rivets + 1).astype(int)[:-1]
            for i in idx:
                a, b = s.ref.near(c.p[i] + c.i[i] * 0.024)
                g.append(place(rivet(0.010, "metal", 6), a + b * h, b))
    return join(g)


def body():
    s = shell(*cage(), 2, 3, dents(DENTS))
    ref = s.ref
    R_, L_, B_ = [], [], []  # right only, left only (built on the right), both sides
    flank = lambda c, n: n[0] > 0.35
    # windscreen and side openings
    scr = fillet([(-0.350, 1.172), (0.350, 1.172), (0.325, 1.345), (-0.325, 1.345)], 0.03, 3, closed=True)
    win = fillet([(0.075, 0.955), (0.000, 1.300), (-0.400, 1.318), (-0.545, 1.235), (-0.600, 0.955)], 0.035, 3, closed=True)
    for fn, where in ((lambda p: sd_poly(p[:, [0, 2]], scr), lambda c, n: n[1] > 0.2 and 0.0 < c[1] < 0.46 and c[2] > 1.08),
                      (lambda p: sd_poly(p[:, 1:3], win), lambda c, n: n[0] > 0.3 and c[2] > 0.88 and -0.75 < c[1] < 0.25)):
        ins, _, cv = s.cut(fn, where)
        ch = [c for _, c in s.chains(cv, ins)]
        s.remove(ins)
        for c in ch:
            s.lip(c, [(0.004, 0.0015), (0.008, 0.008), (0.008, 0.028)], "paint")
    # rusted through
    for poly in ([(-0.02, 0.425), (0.05, 0.465), (0.10, 0.455), (0.16, 0.500), (0.13, 0.415), (0.04, 0.400)],
                 [(-0.70, 0.500), (-0.62, 0.535), (-0.60, 0.485), (-0.68, 0.465)]):
        ins, _, cv = s.cut(lambda p, q=fillet(poly, 0.010, 2, closed=True): sd_poly(p[:, 1:3], q), lambda c, n: n[0] > 0.2 and c[2] < 0.62)
        ch = [c for _, c in s.chains(cv, ins)]
        s.remove(ins)
        for c in ch:
            s.lip(c, [(0.001, 0.0005), (0.0015, 0.012)], "metal")
    # shut lines
    door = [(0.150, 1.6), (0.165, 0.515), (0.140, 0.490), (-0.600, 0.505), (-0.625, 0.530), (-0.640, 1.6)]
    s.groove(lambda p: sd_poly(p[:, 1:3], door), 0.013, 0.012, where=lambda c, n: n[0] > 0.4 and c[2] < 0.945)
    bon = fillet([(-0.335, 0.480), (0.335, 0.480), (0.225, 1.385), (-0.225, 1.385)], 0.03, 3, closed=True)
    s.groove(lambda p: sd_poly(p[:, :2], bon), 0.012, 0.012, where=lambda c, n: n[2] > 0.5 and 0.40 < c[1] < 1.46 and c[2] < 1.16)
    # grille with teeth missing
    gr = fillet([(-0.150, 0.600), (0.150, 0.600), (0.172, 0.880), (-0.172, 0.880)], 0.03, 3, closed=True)
    fl, ch = recess(s, lambda p: sd_poly(p[:, [0, 2]], gr), lambda c, n: n[1] > 0.5 and c[1] > 1.35, 0.055, along=(0, 1, 0))
    B_.append(fl)
    B_ += [c.strip(flat_strip(0.024, 0.010), "metal", wear=0.6) for c in ch]

    # welded scrap
    top = lambda c, n: n[2] > 0.45
    R_.append(patch_on(s, [(0.03, 0.70), (0.25, 0.73), (0.235, 0.98), (0.06, 1.02)], [0, 1], top, "metal", rivets=6))
    R_.append(patch_on(s, [(-0.70, 0.60), (-1.00, 0.63), (-0.99, 0.84), (-0.74, 0.87)], [1, 2], flank, "accent", seed=2))
    L_.append(patch_on(s, [(0.12, -0.36), (0.37, -0.40), (0.34, -0.74), (0.09, -0.70)], [0, 1], top, "metal", seed=3))
    L_.append(patch_on(s, [(0.86, 0.60), (0.40, 0.55), (0.42, 0.80), (0.60, 0.835), (0.84, 0.815)], [1, 2], flank, "accent", rivets=9, seed=4))
    L_.append(patch_on(s, [(0.02, 0.50), (-0.42, 0.52), (-0.36, 0.84), (0.05, 0.80)], [1, 2], flank, "metal", seed=5))
    R_.append(patch_on(s, [(0.26, 0.58), (0.52, 0.60), (0.50, 0.80), (0.28, 0.83)], [1, 2], flank, "metal", rivets=6, seed=6))
    # bars over the side window
    for y in (-0.02, -0.17, -0.32, -0.47):
        a, na = on_shell(ref, y - 0.005, 0.915)
        b, nb = on_shell(ref, y - 0.03 * (y + 0.1), 1.345 if y > -0.45 else 1.300)
        B_.append(rod(a + na * 0.010, b + nb * 0.010, 0.0125, 7, "metal"))
        B_ += [place(ball(0.021, 6, 4, "metal").scale(1.1, 1.3, 0.55), p + m_ * 0.004, m_) for p, m_ in ((a, na), (b, nb))]
    q, n = on_shell(ref, -0.545, 0.825)
    B_.append(place(door_handle(0.11), q, n, (0, 0, 1)))
    skin = close_shell(s, 0.022, 0.16)
    C = [skin, both(join(B_)), join(R_), join(L_).mirror()]
    # visor: one thick plate with a slit
    m = aim((0, 0.62, 0.785), (0, -0.785, 0.62), (0, 0.262, 1.292))
    vis = plate(fillet([(-0.415, -0.150), (0.415, -0.150), (0.395, 0.120), (0.330, 0.165), (-0.300, 0.165), (-0.390, 0.105)], 0.012, 1, closed=True), 0.014, 0.003,
                [fillet([(-0.300, 0.005), (0.300, 0.005), (0.285, 0.062), (-0.285, 0.062)], 0.012, 2, closed=True)], mat="metal", rim=0.018)
    C.append(join(vis, [bolt(0.015).move(x, y, 0.014) for x, y in ((-0.37, -0.11), (0.37, -0.11), (0.355, 0.10), (-0.345, 0.09), (0, -0.11), (0.0, 0.125))],
                  [cyl(0.014, 0.11, 7, mat="metal").move(x, y, -0.055) for x, y in ((-0.37, -0.11), (0.37, -0.11), (0.355, 0.10), (-0.345, 0.09))]).xf(m))
    # grille bars
    for i, x in enumerate(np.linspace(-0.135, 0.135, 8)):
        if i == 5:
            continue
        yf = ref.front(x, 0.74)[0][1] - 0.020
        z0 = 0.70 if i == 2 else 0.592
        C.append(rod((x, yf, z0), (x + (0.035 if i == 2 else 0), yf + (0.03 if i == 2 else 0), 0.888), 0.0085, 6, "metal"))
    # firewall behind the cab
    r = ROWS[-1]
    out = [(r[3], r[7] + 0.01), (r[2] - 0.012, lerp(r[6], r[7], 0.5)), (r[2] - 0.012, r[6]), (lerp(r[1], r[2], 0.6) - 0.012, lerp(r[5], r[6], 0.55)), (r[1], r[5] - 0.03), (r[1] * 0.85, r[4] - 0.035), (0, r[4] - 0.014)]
    out = out + [(-x, z) for x, z in out[::-1][1:]]
    C.append(plate(out, 0.012, 0, mat="metal").xf(T(0, -1.035, 0), R("x", 90)))
    C.append(cabin(dict(half=0.47, y0=0.46, y1=-0.80, floor=0.42, belt=0.88, seats=[(-0.23, -0.34)], wheel_x=-0.23, dash_y=0.26)))
    C.append(lipo(0.50, 0.20, 0.13, (-0.13, 0.13), "accent").move(0.22, -0.30, 0.56))
    C.append(box(0.24, 0.52, 0.12, 0.0, mat="plastic").move(0.22, -0.30, 0.50))
    return join(C), ref


def skull():
    """Longhorn: poll at the origin, face towards +Y, nose down -Z."""
    rows = [  # z, half width, front, side, back
        (0.036, 0.030, -0.010, -0.025, -0.045), (0.026, 0.085, 0.012, -0.022, -0.068), (0.002, 0.120, 0.042, -0.014, -0.088), (-0.060, 0.138, 0.072, 0.000, -0.100),
        (-0.125, 0.150, 0.085, 0.022, -0.100), (-0.195, 0.132, 0.088, 0.024, -0.095), (-0.270, 0.090, 0.082, 0.014, -0.075), (-0.360, 0.066, 0.074, 0.008, -0.050),
        (-0.440, 0.062, 0.062, 0.004, -0.040), (-0.500, 0.052, 0.042, 0.000, -0.030), (-0.520, 0.018, 0.026, 0.002, -0.015)]
    v, n = [], 6
    for z, w, a, b, c in rows:
        v += [(0, a, z), (w * 0.52, a - 0.006, z), (w * 0.90, lerp(a, b, 0.5), z), (w, b, z), (w * 0.80, lerp(b, c, 0.7), z), (0, c, z)]
    f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(rows) - 1) for i in range(n - 1)]
    s = shell(Geo(v, f, "bone", 60, 0.3), [], 2, 3)
    for fn, where, d in ((lambda p: sd_circle(p[:, 1:3] * (1, 0.86), (0.036, -0.158 * 0.86), 0.034), lambda c, m: m[0] > 0.2 and c[2] > -0.30 and c[1] > -0.05, 0.030),
                         (lambda p: sd_poly(p[:, [0, 2]], fillet([(-0.012, -0.355), (0.012, -0.355), (0.040, -0.430), (0.034, -0.478), (-0.034, -0.478), (-0.040, -0.430)], 0.010, 3, closed=True)),
                          lambda c, m: m[1] > 0.2 and c[2] < -0.30, 0.022)):
        fl, ch = recess(s, fn, where, d, "bone", "trim", r=0.004)
        s.extra.append(fl)
    g = [decimate(both(s.geo()).weld(), 0.46), ball(0.036, 8, 5, "bone").scale(1.15, 0.72, 0.42).move(0, -0.027, 0.031)]
    g.append(box(0.007, 0.030, 0.125, 0, mat="bone").xf(T(0, 0.046, -0.418), R("x", 10)))
    # brow ridges, molars
    for i in range(5):
        g.append(both(box(0.017, 0.022, 0.030, 0, mat="bone").move(0.058 - i * 0.0005, -0.022 - 0.004 * i, -0.300 - i * 0.026)))
    hp = catmull([(0.085, -0.028, -0.010), (0.190, -0.030, 0.010), (0.360, -0.006, 0.000), (0.560, 0.040, 0.030), (0.700, 0.085, 0.130), (0.760, 0.105, 0.265), (0.775, 0.090, 0.370)], 4)
    sc = np.interp(np.linspace(0, 1, len(hp)), [0, 0.12, 0.45, 0.75, 0.94, 1.0], [1.12, 1.0, 0.86, 0.58, 0.24, 0.06])
    horn = tube(hp, 0.043, 9, mat="bone", scale=sc, wear=0.3)
    m = int(len(hp) * 0.80) * 9
    horn.m = ["trim" if min(q) >= m else a for q, a in zip(horn.f, horn.m)]
    g.append(both(join(horn, torus(0.050, 0.012, 10, 5, "bone").xf(aim(hp[2] - hp[0], at=hp[1] * 0.75 + hp[0] * 0.25)))))
    return join(g)


def frame():
    g = []
    r = 0.030
    P = lambda pts, rr=r, bend=0.12, mat="paint", n=8: g.append(pipe(pts, rr, bend, n, mat, 3, mirror=True))
    P([(0.29, 1.56, 0.47), (0.29, 0.98, 0.42), (0.42, 0.36, 0.385), (0.44, -0.62, 0.385), (0.40, -0.94, 0.665), (0.35, -1.76, 0.665)], bend=0.25)
    for x, y, z in ((0.29, 1.55, 0.47), (0.295, 0.96, 0.42), (0.40, -0.95, 0.665), (0.35, -1.75, 0.665)):
        g.append(rod((-x, y, z), (x, y, z), 0.024, 8, "paint"))
    # exo-cage hugging the cab
    P([(0.475, 0.485, 0.42), (0.525, 0.470, 0.90), (0.470, 0.150, 1.420), (0.462, -0.06, 1.500), (0.455, -0.62, 1.470), (0.445, -1.00, 1.300), (0.36, -1.72, 0.690)], 0.025, 0.12)
    for y, z, x in ((-0.06, 1.500, 0.462), (-0.62, 1.470, 0.455)):
        g.append(rod((-x, y, z), (x, y, z), 0.022, 8, "paint"))
    g.append(hoop([(0.545, -0.80, 0.42), (0.560, -0.93, 0.92), (0.448, -0.985, 1.305)], 0.026, 0.10, 8, "paint", 3))
    P([(0.555, -0.90, 0.88), (0.37, -1.62, 0.70)], 0.020)
    # nerf bars with spikes
    P([(0.44, 0.44, 0.40), (0.80, 0.30, 0.50), (0.82, -0.46, 0.50), (0.44, -0.66, 0.40)], 0.031, 0.10)
    P([(0.44, -0.08, 0.385), (0.81, -0.08, 0.50)], 0.022)
    for i, y in enumerate((0.20, 0.03, -0.14, -0.31)):
        g.append(both(place(spike(0.024, 0.19), (0.835, y, 0.505), unit((1, 0.10, 0.10)))))
    for y in (-0.10, -0.34, -0.58):
        g.append(both(place(spike(0.017, 0.15), (0.468, y, 1.505 - 0.05 * abs(y + 0.1)), unit((0.75, -0.25, 0.8)))))
    # shock towers
    P([(0.300, AF - 0.05, 0.44), (0.420, AF - 0.05, 0.99)], 0.026)
    P([(0.415, AF - 0.05, 0.97), (0.410, 0.62, 0.62)], 0.020)
    for s in (1, -1):
        g.append(plate([(-0.06, 0), (0.07, 0), (0.05, 0.10), (-0.04, 0.10)], 0.012, 0.002, mat="metal").xf(T(s * 0.42, AF - 0.02, 0.91), R("x", 90)))
    return join(g)


def cowcatcher():
    g = []
    topL, botL = np.array([(0.64, 1.70, 0.650), (0.0, 1.86, 0.665)]), np.array([(0.86, 1.80, 0.235), (0.0, 2.13, 0.170)])
    hp = lambda q, r, mat: hoop([tuple(q[0]), tuple(q[1])], r, 0.05, 8, mat, 2)
    g.append(hp(topL, 0.034, "metal"))
    # bottom blade
    path = np.vstack([botL[0], botL[1], botL[0] * (-1, 1, 1)])
    g.append(sweep(path, [(-0.010, -0.055), (0.004, -0.055), (0.010, 0.0), (0.004, 0.075), (-0.010, 0.075)], up=(0, 0, 1), mat="metal", ang=40, wear=1.0))
    rnd = random.Random(5)
    for i, t in enumerate(np.linspace(0.05, 1.0, 7)):
        a, b = lerp(topL[0], topL[1], t), lerp(botL[0], botL[1], t)
        for s in ((1, -1) if t < 0.99 else (1,)):
            j = rnd.uniform(-0.012, 0.012)
            p, q = a * (s, 1, 1) + (0, 0.0, 0), b * (s, 1, 1) + (j, -0.014, 0)
            d = unit(p - q)
            bar = sweep([q, p + d * 0.035], [(-0.026, -0.007), (0.026, -0.007), (0.026, 0.007), (-0.026, 0.007)], normals=(0, 1, 0.3), mat="metal", ang=30, wear=1.0)
            g.append(bar)
    for x, y, z in ((0.0, 1.87, 0.68), (0.27, 1.80, 0.675), (0.52, 1.735, 0.665)):
        for s in ((1, -1) if x else (1,)):
            g.append(place(spike(0.030, 0.26), (s * x, y, z), unit((s * x * 0.7, 1, 0.30))))
    for s in (1, -1):
        g.append(rod((s * 0.29, 1.54, 0.47), (s * 0.34, 1.785, 0.655), 0.024, 8, "paint"))
        g.append(rod((s * 0.29, 1.50, 0.45), (s * 0.40, 1.965, 0.21), 0.024, 8, "paint"))
        g.append(rod((s * 0.62, 1.70, 0.64), (s * 0.80, 1.80, 0.27), 0.022, 8, "metal"))
    # barbed wire along the top rail
    g.append(barbed([(-0.60, 1.705, 0.65), (-0.02, 1.86, 0.668), (0.02, 1.86, 0.668), (0.60, 1.705, 0.65)], 0.055, 0.15, 0.0048, 0.12))
    return join(g)


def axles():
    g = []
    # front: dropped tube axle on a transverse leaf
    h = XF - 0.155
    pts = [(-h, AF, RF), (-h + 0.10, AF, RF), (-h + 0.23, AF, RF - 0.075), (h - 0.23, AF, RF - 0.075), (h - 0.10, AF, RF), (h, AF, RF)]
    g.append(pipe(pts, 0.042, 0.10, 10, "metal", 3))
    for i in range(4):
        w = 0.50 - 0.10 * i
        zz = lambda x, i=i: RF + 0.075 + 0.075 * (1 - (x / 0.52) ** 2) + 0.013 * i
        g.append(sweep([(x, AF - 0.085, zz(x)) for x in np.linspace(-w, w, 9)], [(-0.026, -0.0055), (0.026, -0.0055), (0.026, 0.0055), (-0.026, 0.0055)], mat="metal", ang=30))
    for s in (1, -1):
        g.append(rod((s * (h - 0.06), AF, RF - 0.12), (s * (h - 0.06), AF, RF + 0.12), 0.030, 9, "metal"))
        g.append(lathe([(0.150, 0.0), (0.160, 0.012), (0.160, 0.085), (0.140, 0.100), (0.03, 0.100)], 14, "metal", ang=50, caps=(True, False)).xf(T(s * (h - 0.015), AF, RF), R("y", 90 * s)))
        g.append(rod((s * h, AF, RF), (s * (XF + 0.03), AF, RF), 0.024, 7, "chrome"))
        g.append(coilover((s * 0.42, AF + 0.035, 0.975), (s * 0.555, AF + 0.035, RF + 0.045), 0.062, "metal", "accent", 5.5, 8, wire=0.011, m=3))
        for z0, z1 in ((0.46, RF + 0.05), (0.42, RF - 0.07)):
            g.append(link_bar((s * 0.36, 0.58, z0), (s * 0.545, AF - 0.045, z1), 0.018, "metal"))
        g.append(rod((s * 0.545, AF - 0.045, RF - 0.085), (s * 0.545, AF - 0.045, RF + 0.07), 0.016, 6, "metal"))
    g.append(turnbuckle((-h + 0.05, AF - 0.14, RF - 0.03), (h - 0.05, AF - 0.14, RF - 0.03), 0.015, 0.03, axis=(0, 0, 1)))
    g.append(rod((h - 0.06, AF, RF - 0.06), (h - 0.05, AF - 0.14, RF - 0.03), 0.016, 6, "metal"))
    g.append(rod((-h + 0.06, AF, RF - 0.06), (-h + 0.05, AF - 0.14, RF - 0.03), 0.016, 6, "metal"))
    # rear: live axle on coil-overs and four links
    hub = XR - 0.215
    g.append(solid_axle(AR, RR, hub, False, cover="metal"))
    for s in (1, -1):
        g.append(coilover((s * 0.462, -1.045, 1.235), (s * 0.585, AR + 0.045, RR + 0.075), 0.070, "metal", "accent", 6.0, 8, fwd=(0.3, 1, 0), wire=0.013, m=3))
        g.append(link_bar((s * 0.47, -0.60, 0.40), (s * 0.56, AR + 0.03, RR - 0.075), 0.022, "metal"))
        g.append(link_bar((s * 0.36, -0.70, 0.60), (s * 0.20, AR + 0.05, RR + 0.11), 0.018, "metal"))
    g.append(drive_shaft((0, -0.70, 0.53), (0, AR + 0.20, RR), 0.028))
    return join(g)


def powerplant():
    g = [engine_v8(None, "accent", True).scale(1.0).move(0, -1.415, 0.885)]
    g.append(bevel(box(0.22, 0.30, 0.20, mat="metal"), 0.03, 1).move(0, -1.05 - 0.02, 0.76))
    for s in (1, -1):
        c = np.array((0, -1.415, 0.885))
        for y in (0.165, 0.055, -0.055, -0.165):
            a = c + ((0.125 * s, y, 0.050))
            g.append(tube(catmull([a, a + (0.075 * s, -0.004, -0.030), (0.255 * s, c[1] + y + 0.02, 0.845)], 2), 0.021, 7, mat="metal", caps=False))
        pts = [(0.262 * s, -1.61, 0.832), (0.262 * s, -1.24, 0.850), (0.352 * s, -1.115, 0.92), (0.352 * s, -1.115, 1.10), (0.352 * s, -1.115, 1.715), (0.352 * s, -1.115, 1.825), (0.352 * s, -1.115, 1.86)]
        g.append(pipe(pts, 0.040, 0.085, 11, "metal", 4))
        # heat shield with slots, clamps and a flapper
        x, y = 0.352 * s, -1.115
        out = [(0.060 * math.cos(a), 0.060 * math.sin(a)) for a in np.linspace(-2.2, 2.2, 13)]
        inn = [(0.054 * math.cos(a), 0.054 * math.sin(a)) for a in np.linspace(2.2, -2.2, 13)]
        sh = plate(np.array(out + inn), 0.50, 0, mat="paint").xf(T(x, y, 1.18), R("z", 90 - 65 * s))
        g.append(sh)
        for z in (1.22, 1.62):
            g.append(torus(0.0625, 0.007, 14, 4, "metal").move(x, y, z))
        g.append(lathe([(0.040, 0), (0.046, 0.004), (0.046, 0.030), (0.036, 0.032), (0.034, -0.12), (0, -0.12)], 11, "metal", caps=NO, ang=40).move(x, y, 1.845))
        g.append(join(lathe([(0.0, -0.003), (0.047, -0.003), (0.047, 0.004), (0, 0.006)], 11, "metal", caps=NO, ang=40).move(0, 0.047, 0)).xf(T(x, y - 0.050, 1.880), R("x", 38)))
        g.append(rod((x, y, 1.30), (0.440 * s, -1.0, 1.30), 0.012, 6, "metal"))
    # the RC heart of it
    g.append(motor_can(0.088, 0.24, 6, 14).xf(T(0.0, -1.80, 0.660), R("z", 90)))
    g.append(cable([(0.10, -1.80, 0.72), (0.24, -1.70, 0.76), (0.28, -1.45, 0.74), (0.30, -1.05, 0.55), (0.26, -0.85, 0.50)], 0.011, 5, 4, "accent"))
    g.append(cable([(-0.12, -1.80, 0.72), (-0.22, -1.72, 0.78), (-0.27, -1.45, 0.74), (-0.30, -1.05, 0.55), (-0.26, -0.85, 0.50)], 0.011, 5, 4, "rubber"))
    # fuel cell bolted on the tail
    g.append(join(bevel(box(0.42, 0.20, 0.20, mat="metal"), 0.018, 1), [box(0.030, 0.206, 0.206, 0, mat="paint").move(x, 0, 0) for x in (-0.13, 0.13)],
                  lathe([(0.035, 0.10), (0.035, 0.125), (0, 0.128)], 10, "metal", caps=NO).move(0.05, 0, 0)).move(0, -1.69, 0.905))
    return join(g)


BULL = [(0.02, 0.62), (0.04, 0.72), (0.20, 0.745), (0.45, 0.72), (0.60, 0.78), (0.70, 0.80), (0.735, 0.83), (0.700, 0.90), (0.715, 0.97), (0.765, 0.885), (0.80, 0.865), (0.850, 0.885), (0.935, 0.70),
        (0.945, 0.63), (0.900, 0.60), (0.835, 0.635), (0.800, 0.50), (0.765, 0.40), (0.770, 0.20), (0.780, 0.03), (0.715, 0.03), (0.700, 0.20), (0.680, 0.35), (0.500, 0.315), (0.300, 0.345),
        (0.265, 0.22), (0.275, 0.03), (0.205, 0.03), (0.190, 0.20), (0.130, 0.34), (0.075, 0.50), (0.045, 0.55), (0.035, 0.26), (0.005, 0.22), (-0.015, 0.40)]


def signs():
    g = []
    # stop sign on the right door
    r = 0.262
    octo = circle(r, 8, PI / 8)
    st = [plate(octo, 0.010, 0.002, [circle(0.012, 6) + (0.05, 0.13)], mat="accent", rim=0.012),
          sweep([(x, y, 0.0105) for x, y in circle(r * 0.925, 8, PI / 8)], [(-0.006, 0), (0.006, 0), (0.006, 0.0015), (-0.006, 0.0015)], closed=True, normals=(0, 0, 1), mat="white", wear=-1),
          text("STOP", 0.178, 0.003, "white", 3, 0.006).filter(lambda c, n: n[2] > -0.5).move(0, -0.006, 0.010).wear(-1)]
    st = join(st, [bolt(0.013).move(x, y, 0.010) for x, y in ((0, 0.205), (0, -0.205))])
    g.append(st.xf(aim((1, 0.0, 0.03), at=(0.628, -0.225, 0.700)), R("z", 9)))
    g += [rod((0.55, y, z), (0.63, y, z), 0.012, 6) for y, z in ((-0.225 + 0.03, 0.90), (-0.225 - 0.03, 0.50))]
    # cattle crossing at the back
    h = 0.245
    di = join(plate(fillet([(0, -h), (h, 0), (0, h), (-h, 0)], 0.022, 2, closed=True), 0.010, 0.002, mat="yellow", rim=0.012),
              sweep([(x, y, 0.0105) for x, y in fillet([(0, -h * 0.90), (h * 0.90, 0), (0, h * 0.90), (-h * 0.90, 0)], 0.02, 2, closed=True)], [(-0.004, 0), (0.004, 0), (0.004, 0.0012), (-0.004, 0.0012)],
                    closed=True, normals=(0, 0, 1), mat="trim", wear=-1),
              plate((np.array(BULL) - (0.46, 0.50)) * 0.275, 0.0025, 0, mat="trim").filter(lambda c, n: n[2] > -0.5).move(z=0.010).wear(-1),
              [bolt(0.012).move(0, y, 0.010) for y in (0.175, -0.175)])
    g.append(di.xf(aim((0, -1, 0.10), at=(-0.17, -1.955, 0.985)), R("z", -7)))
    g.append(rod((-0.20, -1.945, 0.62), (-0.155, -1.940, 1.20), 0.013, 6))
    return join(g)


def tail():
    g = []
    g.append(hoop([(0.62, -1.86, 0.600), (0.0, -1.93, 0.600)], 0.042, 0.10, 10, "metal", 3))
    for s in (1, -1):
        g.append(rod((s * 0.35, -1.74, 0.665), (s * 0.35, -1.90, 0.605), 0.026, 8, "paint"))
        g.append(place(spike(0.030, 0.20), (s * 0.62, -1.86, 0.600), unit((s, -0.35, 0))))
    g.append(place(plate_txt("GOT BEEF", 0.32, 0.13), (0.24, -1.980, 0.612), (0, -1, 0.06), (0, 0, 1), -4))
    # odd pair of tail lamps
    g.append(place(join(round_lamp(0.052, 0.020, 0.010, "light_rear", "metal", 14, lite=True), lathe([(0, -0.06), (0.05, -0.05), (0.064, -0.02)], 14, "paint", caps=NO)), (-0.45, -1.925, 0.690), (0, -1, 0), (0, 0, 1)))
    g.append(place(join(rect_lamp(0.13, 0.060, 0.020, 0.010, 0.008, "light_rear", "metal", seg=1), box(0.132, 0.062, 0.03, 0, mat="paint").move(0, 0, -0.018)), (0.46, -1.925, 0.690), (0, -1, 0), (0, 0, 1)))
    # tow chain
    pts = sag((-0.33, -1.965, 0.585), (0.02, -1.985, 0.580), 0.17, 12)
    g.append(chain(pts, 0.072, 0.0095, "metal", 6, 3))
    # rear gun deck on two posts
    zd = 1.330
    g.append(gun_plate(0.46, 0.38, 0.014, hole=0.05).move(0, -1.50, zd))
    for s in (1, -1):
        g.append(pipe([(s * 0.445, -0.995, 1.300), (s * 0.20, -1.36, zd - 0.030), (s * 0.20, -1.68, zd - 0.030), (s * 0.335, -1.74, 0.68)], 0.020, 0.07, 7, "paint", 3))
    # pole and flag
    a = np.array((-0.43, -0.99, 1.31))
    b = a + np.array((-0.045, -0.13, 0.86))
    g.append(rod(a, b, 0.0115, 7, "metal", 0.008))
    d = unit(b - a)
    m = np.eye(4)
    m[:3, 0], m[:3, 2] = unit((-0.10, -1, -0.06)), d
    m[:3, 1] = np.cross(m[:3, 2], m[:3, 0])
    m[:3, 3] = a + d * 0.555
    g.append(banner(0.60, 0.30, "accent", 12, 11, 0.045, 4, 0.17).xf(m))
    return join(g), zd


def fittings(ref):
    g = []
    # lamps on the shoulders of the nose
    for s, gd in ((1, False), (-1, True)):
        q = np.array((s * 0.415, 1.475, 0.815))
        g.append(place(lamp_bucket(0.098, 0.026, gd), q, unit((s * 0.03, 1, -0.02)), (0, 0, 1)))
        g.append(pipe([q + (0, -0.05, -0.09), q + (-s * 0.01, -0.06, -0.19), (s * 0.29, 1.40, 0.50)], 0.015, 0.04, 7, "metal", 2))
    # the figurehead, wired on
    m = T(0, 1.285, 1.205) @ R("x", 38)
    g.append(skull().xf(m))
    for z, w, d0, d1 in ((-0.10, 0.156, 0.098, -0.17), (-0.33, 0.080, 0.088, -0.13)):
        lp = [(w * math.cos(a), lerp(d1, d0, 0.5) + (d0 - d1) / 2 * math.sin(a), z) for a in np.linspace(0, TAU, 17)[:-1]]
        g.append(tube(lp, 0.0055, 4, closed=True, mat="metal").xf(m))
    zt = 1.560
    g.append(gun_plate(0.44, 0.44, 0.016, hole=0.055).move(0, -0.335, zt))
    for x in (-0.17, 0.17):
        g.append(rod((x, -0.055, 1.518), (x, -0.625, 1.500), 0.022, 7, "paint"))
        g.append(rod((x, -0.17, 1.51), (x, -0.17, zt - 0.01), 0.016, 6))
        g.append(rod((x, -0.50, 1.50), (x, -0.50, zt - 0.01), 0.016, 6))
    # small shelves on the exo-cage for side guns
    sh = 0.985
    for s in (1, -1):
        q = gun_plate(0.24, 0.34, 0.014, corner=0.04).move(0.700, 0.215, sh)
        q = join(q, rod((0.66, 0.08, sh - 0.012), (0.535, 0.03, 0.80), 0.015, 6), rod((0.66, 0.35, sh - 0.012), (0.520, 0.40, 0.80), 0.015, 6), rod((0.59, 0.30, sh - 0.010), (0.49, 0.30, sh - 0.01), 0.015, 6))
        g.append(q if s > 0 else q.mirror())
    # wire round the roof bars
    for s in (1, -1):
        g.append(barbed([(s * 0.462, 0.10, 1.455), (s * 0.462, -0.06, 1.500), (s * 0.455, -0.62, 1.470), (s * 0.447, -0.95, 1.325)], 0.043, 0.19, 0.0045, 0.13, phase=s))
    g.append(place(aerial_mount(0.8), (0.40, -1.665, 0.710), (0.1, -0.2, 1)))
    return join(g), zt, sh


def wheel(front, side, odd=False):
    if front:
        w = 0.27
        c = Carcass(RF, w, 0.215, 0.036, square=0.78, bulge=0.022)
        t = tread_blocks(c, 15, 0.036, 2, 0.026, 0.62, 0.03)
        rim = rim_mag(0.215, w / 2, w / 2 * 0.34, 5, "rim", 5) if odd else rim_steel(0.215, w / 2, w / 2 * 0.40, 8, "paint", "metal", 24, 0.040, 0.52)
        q = [c.skin(30), t, rim]
        if not odd:
            q.append(spike(0.026, 0.13, weld=False).move(z=w / 2 * 0.40 + 0.045))
    else:
        w = 0.43
        c = Carcass(RR, w, 0.255, 0.056, square=0.80, bulge=0.030)
        t = tread_chevron(c, 13, 0.056, 0.078, 0.150, 0.022, 1.0)
        z = w / 2 * 0.46
        q = [c.skin(32), t, rim_steel(0.255, w / 2, z, 8, "paint", "metal", 26, 0.045, 0.52), spike(0.046, 0.27, weld=False).move(z=z + 0.045)]
        for i in range(6):
            a = TAU * i / 6
            q.append(spike(0.013, 0.055, weld=False, n=5).move(0.205 * math.cos(a), 0.205 * math.sin(a), w / 2 * 0.9))
    return lay(join(q), side)


def main():
    k.reset()
    quick = "--quick" in sys.argv
    shell_, ref = body()
    fit_, zt, sh = fittings(ref)
    tl, zd = tail()
    parts = {"shell": shell_, "frame": frame(), "cowc": cowcatcher(), "axles": axles(), "power": powerplant(), "signs": signs(), "tail": tl, "fit": fit_}
    for n, q in parts.items():
        print("  %-6s %6d" % (n, q.tris()))
    mounts = {"mount_roof": (0, -0.335, zt), "mount_left": (-0.70, 0.215, sh), "mount_right": (0.70, 0.215, sh), "mount_rear": (0, -1.50, zd),
              "exhaust_l": (-0.352, -1.115, 1.90), "exhaust_r": (0.352, -1.115, 1.90), "antenna": (0.41, -1.685, 0.812),
              "headlight_l": (-0.415, 1.51, 0.815), "headlight_r": (0.415, 1.51, 0.815)}
    wh = {}
    for n, x, y, r, s in (("wheel_fl", -XF, AF, RF, -1), ("wheel_fr", XF, AF, RF, 1), ("wheel_rl", -XR, AR, RR, -1), ("wheel_rr", XR, AR, RR, 1)):
        wh[n] = (wheel(y > 0, s, n == "wheel_fr"), (x, y, r))
    write_car("rustler", join(list(parts.values())), wh, mounts, {"front": RF, "rear": RR}, ao_rays=16 if quick else 48, fit=4.2, reach=0.5)


if __name__ == "__main__":
    main()
