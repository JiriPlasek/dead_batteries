"""Mr Drippy: 1970s step van that sells ice cream, among other things."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as k  # noqa: E402
from carparts import *  # noqa: E402,F403
from kit import *  # noqa: E402,F403

AF, AR = 1.25, -1.17
RT = 0.42
XF, XR = 0.80, 0.81
HATCH = (-1.44, -0.26, 1.085, 1.625)  # starts far enough back for the gun beside the door


def cage():
    W = pchip([(1.89, 0.795), (1.6, 0.822), (1.2, 0.83), (-1.6, 0.83), (-1.98, 0.818)])
    fx = [0, 0.26, 0.50, 0.72, 0.87, 0.955, 1.0]
    ys = np.array([1.89, 1.76, 1.54, 1.28, 1.02, 0.74, 0.40, 0.05, -0.30, -0.64, -0.90, -1.17, -1.44, -1.70, -1.88, -1.985])
    nx, ny = len(fx) - 1, len(ys) - 1
    # inset, height, front corner, front centre, rear corner, rear centre
    rows = [(0.110, 0.360, 1.80, 1.905, -1.93, -1.935), (0.045, 0.365, 1.855, 1.965, -1.97, -1.978), (0.014, 0.440, 1.880, 1.995, -1.982, -1.995),
            (0.002, 0.680, 1.890, 2.020, -1.985, -2.000), (0.0, 0.900, 1.888, 2.020, -1.985, -2.000), (0.001, 1.000, 1.862, 1.992, -1.985, -2.000),
            (0.004, 1.056, 1.795, 1.915, -1.985, -2.000), (0.006, 1.112, 1.670, 1.775, -1.985, -2.000), (0.008, 1.168, 1.548, 1.640, -1.985, -2.000),
            (0.012, 1.460, 1.472, 1.556, -1.985, -2.000), (0.018, 1.750, 1.394, 1.472, -1.982, -1.997), (0.034, 1.862, 1.334, 1.408, -1.965, -1.980),
            (0.090, 1.938, 1.225, 1.290, -1.910, -1.920)]
    rings = []
    y0 = 0.55
    for ins, z, cf, yf, cr, yr in rows:
        y = ys + (cf - ys[0]) * np.clip((ys - y0) / (ys[0] - y0), 0, 1) + (cr - ys[-1]) * np.clip((-1.5 - ys) / (-1.5 - ys[-1]), 0, 1)
        side = np.stack([W(ys) - ins, y, np.full(len(ys), z)], 1)
        c0, c1 = side[0], side[-1]
        fr = [(c0[0] * u, c0[1] + (yf - c0[1]) * (1 - u ** 3.0), z) for u in fx[:-1]]
        rr = [(c1[0] * u, c1[1] + (yr - c1[1]) * (1 - u ** 6.0), z) for u in fx[:-1]]
        rings.append(np.vstack([fr, side, rr[::-1]]))
    last = rings[-1]
    zmid = pchip([(1.30, 1.945), (1.0, 1.968), (0.0, 1.985), (-1.4, 1.980), (-1.92, 1.948)])
    cap = np.zeros((nx + 1, ny + 1, 3))
    for j in range(ny + 1):
        e = last[nx + j]
        t = j / ny
        for i, u in enumerate(fx):
            y = e[1] + lerp(last[i][1] - last[nx][1], last[nx + ny + nx - i][1] - last[nx + ny][1], t)
            cap[i, j] = (e[0] * u, y, lerp(zmid(y), e[2], u ** 2.6))
    cr = [("ring", 1, 0.6), ("ring", 8, 0.7, (0, nx)), ("ring", 11, 0.2), ("col", nx, 0.25), ("col", nx + ny, 0.55)]
    return ringcap(rings, nx, ny, cap, cr)


# runs of melted icing: position along the edge, length, radius
DRIPS_REAR = [(0.045, 0.05, 0.036), (0.165, 0.13, 0.030), (0.285, 0.04, 0.036), (0.415, 0.10, 0.030), (0.545, 0.05, 0.036), (0.690, 0.22, 0.030)]
DRIPS_FRONT = [(0.06, 0.03, 0.030), (0.175, 0.055, 0.026), (0.300, 0.02, 0.032), (0.430, 0.060, 0.026), (0.560, 0.03, 0.030)]
DRIPS_COMMON = [(1.180, 0.04, 0.032), (1.040, 0.02, 0.036), (0.895, 0.055, 0.028), (0.745, 0.03, 0.036), (0.600, 0.125, 0.029), (0.465, 0.035, 0.036), (0.330, 0.085, 0.029), (0.190, 0.045, 0.036),
                (0.045, 0.19, 0.030), (-1.600, 0.40, 0.034), (-1.735, 0.12, 0.036), (-1.860, 0.27, 0.030)]
DRIPS_LEFT = [(-0.095, 0.06, 0.034), (-0.240, 0.17, 0.030), (-0.385, 0.05, 0.036), (-0.520, 0.12, 0.030), (-0.660, 0.03, 0.036), (-0.800, 0.165, 0.030), (-0.945, 0.07, 0.036), (-1.085, 0.18, 0.031),
              (-1.225, 0.05, 0.034), (-1.350, 0.14, 0.029), (-1.475, 0.06, 0.034)]


def edge(p):
    """Height at which the icing ends."""
    y = p[:, 1]
    return 1.805 + 0.037 * smoothstep(1.24, 1.36, y) + 0.010 * smoothstep(-1.90, -1.965, y)


def half_shell(right):
    """One side of the van, always built as the right-hand half. Returns (surf, parts, centre-safe extras)."""
    s = shell(*cage())
    ref = s.ref
    P = []
    ice, ch = s.patch(lambda p: edge(p) - p[:, 2], lambda c, n: c[2] > 1.6, 0.012, "accent", 0.007, wear=0.5)
    P.append(ice)
    for y, ln, r in DRIPS_COMMON + ([] if right else DRIPS_LEFT):
        P.append(drip(ref, "side", y, 1.805, ln, r))
    for x, ln, r in DRIPS_FRONT:
        P.append(drip(ref, "front", x, 1.842, ln, r))
    for x, ln, r in DRIPS_REAR:
        P.append(drip(ref, "rear", x, 1.815, ln, r))
    for y in (AF, AR):
        P.append(wheel_well(y, RT + 0.03, 0.512, 0.50, 0.800, 0.42))
    # door armour with the gun shelf
    arm = fillet([(0.62, 1.10), (0.16, 1.10), (0.12, 1.04), (0.16, 0.66), (0.24, 0.58), (0.60, 0.58), (0.665, 0.66), (0.665, 1.04)], 0.03, 2, closed=True)
    pl, _ = s.patch(lambda p: sd_poly(p[:, 1:3], arm), lambda c, n: n[0] > 0.5, 0.012, "metal", 0.004)
    P.append(pl)
    for y, z in ((0.60, 1.065), (0.39, 1.065), (0.185, 1.065), (0.175, 0.84), (0.21, 0.63), (0.42, 0.61), (0.60, 0.62), (0.63, 0.84)):
        q, n = on_shell(ref, y, z, 1, 0.012)
        P.append(place(k.bolt(0.014), q, n, spin=y * 500))

    for y, r in ((AF, 0.50), (AR, 0.505)):
        for c in cut_arch(s, y, RT + 0.03, r, 1.02, xmin=0.4, loops=(0.06,)):
            for q in c.split(lambda p: p[2] > 0.43 and p[0] > 0.7):
                P.append(q.strip([(0.010, -0.010), (0.010, 0.016), (0.0, 0.022), (-0.030, 0.012), (-0.036, -0.004)], "trim", tol=0.003, wear=0.4, ang=50))

    glass = []
    flank = lambda c, n: n[0] > 0.6
    wind = fillet([(0.026, 1.222), (0.690, 1.222), (0.655, 1.772), (0.026, 1.772)], [0.03, 0.05, 0.05, 0.03], 4, closed=True)
    quarter = fillet([(0.795, 1.215), (1.440, 1.215), (1.325, 1.700), (0.795, 1.700)], [0.035, 0.03, 0.045, 0.045], 4, closed=True)
    doorw = fillet([(0.175, 1.190), (0.625, 1.190), (0.625, 1.690), (0.175, 1.690)], 0.045, 4, closed=True)
    rearw = fillet([(0.115, 1.270), (0.560, 1.270), (0.560, 1.660), (0.115, 1.660)], 0.05, 4, closed=True)
    for fn, wh in ((lambda p: sd_poly(p[:, [0, 2]], wind), lambda c, n: n[1] > 0.4 and c[2] > 1.15),
                   (lambda p: sd_poly(p[:, 1:3], quarter), flank), (lambda p: sd_poly(p[:, 1:3], doorw), flank),
                   (lambda p: sd_poly(p[:, [0, 2]], rearw), lambda c, n: n[1] < -0.6)):
        g, ch = window(s, fn, wh, reveal=0.034)
        glass.append(g)
        for c in ch:
            P.append(c.strip([(a - 0.004, b) for a, b in bead(0.026, 0.010)], "trim", wear=0.4))
    # sliding door, engine cover, rear doors
    door = fillet([(0.085, 0.425), (0.715, 0.425), (0.715, 1.765), (0.085, 1.765)], 0.05, 4, closed=True)
    s.groove(lambda p: sd_poly(p[:, 1:3], door), where=flank)
    hood = fillet([(-0.62, 1.60), (0.62, 1.60), (0.68, 2.2), (-0.68, 2.2)], [0.05, 0.05, 0, 0], 4, closed=True)
    s.groove(lambda p: np.maximum(sd_poly(p[:, :2], hood), 0.945 - p[:, 2]), where=lambda c, n: c[1] > 1.45 and c[2] < 1.163 and c[2] > 0.85,
             split=lambda a, b: max(a[2], b[2]) < 1.095)
    rd = fillet([(-0.690, 0.560), (0.690, 0.560), (0.690, 1.775), (-0.690, 1.775)], 0.045, 4, closed=True)
    s.groove(lambda p: sd_poly(p[:, [0, 2]], rd), where=lambda c, n: n[1] < -0.6)

    # the grin
    front = lambda c, n: n[1] > 0.5 and c[1] > 1.6
    gr = fillet([(-0.455, 0.885), (-0.420, 0.715), (-0.235, 0.612), (0.0, 0.578), (0.235, 0.612), (0.420, 0.715), (0.455, 0.885), (0.225, 0.838), (0.0, 0.824), (-0.225, 0.838)],
                [0.02, 0.05, 0.2, 0.3, 0.2, 0.05, 0.02, 0.2, 0.3, 0.2], 4, closed=True)
    fl, ch = recess(s, lambda p: sd_poly(p[:, [0, 2]], gr), front, 0.055, floor="plastic", along=(0, 1, 0))
    P.append(fl)
    P += [c.strip([(a + 0.003, b) for a, b in bead(0.022, 0.012)], "chrome", wear=0.5) for c in ch]
    # rear notch for the motor
    notch = rrect(0.56, 0.36, 0.05, 3) + (0, 0.36)
    ins, _, cv = s.cut(lambda p: sd_poly(p[:, [0, 2]], notch), lambda c, n: c[1] < -1.6 and (n[1] < -0.4 or n[2] < -0.4))
    for c in [c for _, c in s.chains(cv, ins)]:
        s.lip(c, [(0.004, 0.0015), (0.008, 0.007), (0.009, 0.04)], "paint")
    s.remove(ins)
    if right:
        y0, y1, z0, z1 = HATCH
        hp = fillet([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], 0.035, 3, closed=True)
        ins, _, cv = s.cut(lambda p: sd_poly(p[:, 1:3], hp), flank)
        ch = [c for _, c in s.chains(cv, ins)]
        s.remove(ins)
        for c in ch:
            s.lip(c, [(0.003, 0.001), (0.006, 0.006), (0.006, 0.05)], "trim", wear=0.4)
            P.append(c.strip([(a - 0.006, b) for a, b in bead(0.034, 0.014)], "chrome", wear=0.5))
    # rub rails
    for z, m, seg in ((0.985, "chrome", [(1.86, 0.10), (0.06, -1.975)]),):
        for a, b in ([(1.84, 0.735), (0.065, -1.970)]):
            P.append(line_on(ref, [(y, z) for y in np.linspace(a, b, 10)], "side", flat_strip(0.030, 0.014, 0.35), m))
    P.append(line_on(ref, [(y, 0.425) for y in np.linspace(0.70, -0.62, 8)], "side", flat_strip(0.030, 0.012), "trim"))
    # lamps
    q, n = ref.front(0.598, 0.775)
    P.append(place(join(round_lamp(0.092, 0.026, 0.018, n=22), lathe([(0.128, -0.03), (0.124, 0.007), (0.113, 0.008), (0.110, -0.02)], 22, "trim", caps=(False, False))), q + n * 0.012, unit(n * (0.4, 1, 0)), (0, 0, 1)))
    q, n = ref.front(0.600, 0.950)
    P.append(place(rect_lamp(0.125, 0.042, 0.020, 0.012, 0.008, "light_front"), q - n * 0.002, n, (0, 0, 1)))
    for z in (0.965, 0.845):
        q, n = ref.rear(0.752, z)
        P.append(place(round_lamp(0.046, 0.020, 0.010, "light_rear", n=16, lite=True), q + n * 0.004, n, (0, 0, 1)))
    for y, z, m in ((1.70, 0.86, "light_front"), (-1.86, 0.86, "light_rear")):
        q, n = on_shell(ref, y, z)
        P.append(place(marker_lamp(0.09, 0.036, m), q, n, (0, 0, 1)))
    # roof edge clearance lamps
    for x in (0.18, 0.40):
        q, n = ref.front(x, 1.885)
        P.append(place(lathe([(0.026, -0.004), (0.026, 0.012), (0.018, 0.024), (0, 0.028)], 10, "light_rear", caps=(False, False), ang=60, wear=0), q + n * 0.012, n))
    # hinges and grab handle on the rear doors
    for z in (0.70, 1.17, 1.70):
        q, n = ref.rear(0.690, z)
        P.append(place(join(cyl(0.013, 0.09, 8, mat="metal"), box(0.075, 0.006, 0.07, 0, mat="metal").move(-0.035, -0.006, 0)).xf(R("x", -90)), q + n * 0.010, n, (0, 0, 1)))
    q, n = ref.rear(0.050, 1.05)
    P.append(tube(fillet([q + (0, 0, 0.13), q + n * 0.04 + (0, 0, 0.13), q + n * 0.04 - (0, 0, 0.13), q - (0, 0, 0.13)], 0.018, 2), 0.009, 6, mat="chrome", caps=False))
    # door handle and rail
    q, n = on_shell(ref, 0.655, 1.135)
    P.append(place(door_handle(0.11), q, n, (0, 1, 0)))
    # inside first, then drop the sheet metal nobody can see under the icing
    s.hem(0.03)
    inner = s.skin(0.03, 0.12)
    ins, _, _ = s.cut(lambda p: edge(p) + 0.014 - p[:, 2], lambda c, n: c[2] > 1.6)
    s.remove(ins)
    return join(s.geo(), inner), ref, P, join(glass)


def awning():
    """Striped canvas over the serving hatch, right-hand side."""
    y0, y1, z0, z1 = HATCH
    a, b = y0 - 0.05, y1 + 0.05
    n = 9
    w = (b - a) / n
    g = []
    prof = [(0.835, 1.725), (0.95, 1.700), (1.06, 1.655), (1.145, 1.590)]
    for i in range(n):
        ya, yb = a + i * w, a + (i + 1) * w
        mat = "paint" if i % 2 == 0 else "accent"
        v = [(x, y, z - 0.010 * math.sin(PI * t)) for x, z in prof for t, y in ((0, ya), (0.5, (ya + yb) / 2), (1, yb))]  # sagging cloth
        f = [(j * 3 + q, (j + 1) * 3 + q, (j + 1) * 3 + q + 1, j * 3 + q + 1) for j in range(len(prof) - 1) for q in range(2)]
        # scalloped valance
        o = len(v)
        x, z = prof[-1]
        m = 6
        v += [(x + 0.001, lerp(ya, yb, t), z - 0.010 * (1 - abs(2 * t - 1))) for t in np.linspace(0, 1, m + 1)]
        v += [(x + 0.010, lerp(ya, yb, t), z - 0.035 - 0.055 * math.sqrt(max(0.0, 1 - (2 * t - 1) ** 2))) for t in np.linspace(0, 1, m + 1)]
        f += [(o + q, o + m + 1 + q, o + m + 2 + q, o + q + 1) for q in range(m)]
        c = Geo(v, f, mat, 50, 0.5)
        if c.normals()[0][0][2] < 0:
            c.f = [q[::-1] for q in c.f]
        g.append(thicken(c, 0.006).wear(-1))
    # end gussets, frame and stays
    for y, s in ((a, 1), (b, -1)):
        g.append(tube([(x - 0.004, y + 0.012 * s, z - 0.018) for x, z in prof], 0.010, 6, mat="metal"))
        g.append(rod((0.835, y + 0.012 * s, 1.36), (1.10, y + 0.012 * s, 1.600), 0.009, 6, "metal"))
        g.append(box(0.012, 0.05, 0.07, 0.003, 1, "metal").move(0.834, y + 0.012 * s, 1.36))
    g.append(rod((prof[-1][0] - 0.004, a, prof[-1][1] - 0.016), (prof[-1][0] - 0.004, b, prof[-1][1] - 0.016), 0.010, 6, "metal"))
    g.append(box(0.022, b - a, 0.03, 0.004, 1, "metal").move(0.838, (a + b) / 2, 1.728))
    return join(g)


def kitchen():
    """What the customers see through the hatch."""
    y0, y1, z0, z1 = HATCH
    g = []
    # room with walls facing inwards
    r = box(1.52, 1.62, 1.28, 0, mat="metal").move(0.02, -0.80, 1.20)
    r = r.filter(lambda c, n: not (n[0] > 0.5))
    out = r.copy()
    out.f = [q[::-1] for q in r.f]
    g += [out.wear(0), r.warp(lambda v: (v - (0.02, -0.80, 1.20)) * 1.012 + (0.02, -0.80, 1.20)).mat("plastic").wear(0)]
    # counter, inside and out
    g.append(box(0.66, y1 - y0 + 0.02, 0.022, 0.006, 1, "chrome").move(0.625, (y0 + y1) / 2, z0 - 0.012))
    for y in (y0 + 0.10, y1 - 0.10, (y0 + y1) / 2):
        g.append(plate([(0, 0), (0.11, 0), (0, -0.10)], 0.012, 0.002, mat="metal").xf(T(0.832, y + 0.006, z0 - 0.024), R("x", 90)))
    # soft-serve machine
    m = [bevel(box(0.34, 0.46, 0.46, mat="chrome"), 0.02, 1).move(0, 0, 0.23), box(0.30, 0.40, 0.012, 0, mat="trim").move(0.03, 0, 0.012), box(0.02, 0.38, 0.15, 0, mat="accent").move(0.172, 0, 0.36)]
    for y in (-0.12, 0.12):
        m += [cyl(0.034, 0.09, 10, mat="metal").move(0.20, y, 0.235), cyl(0.018, 0.05, 6, mat="metal", r2=0.026).move(0.20, y, 0.170), rod((0.21, y, 0.26), (0.285, y, 0.33), 0.008, 5, "chrome"),
              ball(0.022, 7, 5, "light_rear").move(0.288, y, 0.334)]
    g.append(join(m).move(0.30, -0.53, z0 - 0.02))
    # stacks of wafer cones and a cleaver on the counter
    for y, nn in ((-0.86, 3), (-0.955, 2), (-0.91, 4)):
        for i in range(nn):
            g.append(lathe([(0.012, 0), (0.042, 0.085)], 9, "paint", caps=(True, False), ang=50).xf(T(0.72 if y != -0.91 else 0.63, y, z0 + 0.095 + 0.028 * i), R("x", 180), T(0, 0, 0)))
    cl = join(plate(fillet([(0, 0), (0.17, 0), (0.17, 0.095), (0.0, 0.085)], 0.010, 2, closed=True), 0.006, 0.002, [circle(0.009, 8) + (0.15, 0.075)], mat="chrome"),
              rod((0.0, 0.055, 0.003), (-0.13, 0.05, 0.003), 0.013, 8, "trim"))
    g.append(cl.xf(T(0.86, -1.24, z0 + 0.001), R("z", 60), R("x", 78)))
    g.append(join(cyl(0.004, 0.10, 5, mat="trim").move(0, 0, 0.09), cyl(0.016, 0.03, 7, mat="trim").move(0, 0, 0.03), ball(0.028, 8, 5, "light_front")).move(0.48, -0.80, z1 - 0.075))
    return join(g)


def cone():
    """The fibreglass mascot: a soft-serve that has seen things. Base on z = 0, face to +Y."""
    g = []
    # waffle cone, quilted by pushing every other corner in
    rows, n = 7, 22
    r0, r1, h = 0.105, 0.255, 0.40
    v, f = [], []
    for j in range(rows + 1):
        t = j / rows
        for i in range(n):
            a = TAU * (i + 0.5 * (j % 2)) / n
            r = lerp(r0, r1, t ** 0.9)
            v.append((r * math.cos(a), r * math.sin(a), h * t))
    wv = len(v)
    for j in range(rows):
        t = (j + 0.5) / rows
        for i in range(n):
            a = TAU * (i + 0.5 * (j % 2)) / n
    # diamonds: each has a sunken middle
    for j in range(1, rows):
        for i in range(n):
            a = TAU * (i + 0.5 * (j % 2)) / n + TAU * 0.5 / n
            r = lerp(r0, r1, (j / rows) ** 0.9) - 0.013
            v.append((r * math.cos(a), r * math.sin(a), h * j / rows))
            c = len(v) - 1
            i2 = (i + 1) % n
            up = i if j % 2 == 0 else i2
            q = [j * n + i, (j - 1) * n + up, j * n + i2, (j + 1) * n + up]
            f += [(q[0], q[1], c), (q[1], q[2], c), (q[2], q[3], c), (q[3], q[0], c)]
    for j, up in ((0, 1), (rows, 0)):
        for i in range(n):
            i2 = (i + 1) % n
            if j == 0:
                f.append((i, i2, n + i))
            else:
                pj = rows - 1
                k0 = i if pj % 2 == 1 else i
                a_, b_ = rows * n + i, rows * n + i2
                lo = pj * n + (i2 if rows % 2 == 1 else i)
                f.append((lo, b_, a_))
    w = Geo(v, f, "paint", 14, 0.7)
    fn, _ = w.normals()
    c = np.array([w.v[list(q)].mean(0) for q in w.f])
    w.f = [q if (cc[:2] @ nn[:2]) > 0 else q[::-1] for q, cc, nn in zip(w.f, c, fn)]
    g.append(w)
    g.append(lathe([(r1 * 0.98, h - 0.030), (r1 + 0.022, h - 0.022), (r1 + 0.026, h + 0.015), (r1 + 0.006, h + 0.022), (r1 * 0.7, h + 0.02)], 26, "paint", caps=(False, False), ang=50, wear=0.6))
    # swirl
    turns, per = 3.6, 16
    m = int(turns * per)
    pts, sc = [], []
    for i in range(m + 1):
        t = i / m
        a = -t * turns * TAU - 1.9
        rr = lerp(0.158, 0.0, t ** 1.15)
        pts.append((rr * math.cos(a), rr * math.sin(a), h + 0.055 + 0.43 * t ** 0.92))
        sc.append(lerp(1.0, 0.34, t ** 1.1) * (0.25 + 0.75 * min(1, i / 4)))
    pts.append((0.012, 0.02, h + 0.055 + 0.475))
    sc.append(0.10)
    P0, P1 = np.array(pts), np.array(sc)
    cut = int(m * 0.60)
    g.append(tube(P0[:cut + 1], 0.118, 11, mat="accent", scale=P1[:cut + 1], caps=True, ang=180, wear=0.1))
    g.append(tube(P0[cut:], 0.122, 10, mat="paint", scale=P1[cut:], caps=True, ang=180, wear=0.1))
    g.append(lathe([(0.236, h + 0.015), (0.225, h + 0.045), (0.165, h + 0.075), (0.10, h + 0.20), (0.05, h + 0.36)], 16, "accent", caps=(False, False), ang=180, wear=0.1))
    # sauce running down over the coils
    sw = Ref(join(g[2:]))
    for a, z0, ln in ((22, 0.285, 0.20), (90, 0.275, 0.12), (150, 0.285, 0.21), (222, 0.275, 0.15), (300, 0.285, 0.20)):
        d = np.array((math.cos(rad(a)), math.sin(rad(a)), 0))
        q = []
        for t in np.linspace(0, 1, 7):
            hit = sw.ray(d + (0, 0, h + z0 - ln * t), -d)
            q.append(hit[0] + d * 0.004)
        q = np.array(q)
        q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4 + d * 0.004
        g.append(tube(q, 0.017, 6, mat="paint", scale=[1.0, 0.8, 0.75, 0.75, 0.85, 1.1, 1.0], ang=180, wear=0.1))
    # beacon for a cherry
    g.append(join(lathe([(0.050, 0), (0.050, 0.022), (0.044, 0.026)], 14, "chrome", caps=(False, False)),
                  lathe([(0.044, 0.02), (0.046, 0.05), (0.036, 0.085), (0.016, 0.102), (0, 0.105)], 14, "light_rear", caps=(False, False), ang=180, wear=0)).move(0.004, 0.006, h + 0.510))
    # face: sockets with little red bulbs, and a stitched grin
    R0 = lambda z: 0.245 if z < h + 0.12 else 0.215
    for s in (1, -1):
        d = unit((s * 0.40, 1.0, 0.08))
        at = np.array((0, 0, h + 0.130)) + d * 0.296
        g.append(place(lathe([(0.050, -0.09), (0.066, 0.004), (0.056, 0.010), (0.046, -0.008), (0, -0.016)], 14, "trim", caps=(True, False), ang=50), at, d, (0, 0, 1)))
        g.append(place(ball(0.017, 8, 6, "light_rear"), at + d * 0.002, d))
        # angry brow
        g.append(place(box(0.125, 0.022, 0.022, 0.006, 1, "trim").rot("z", -24 * s), at + np.array((0, 0.006, 0.070)) + d * 0.004, d, (0, 0, 1)))
    ms = []
    for u in np.linspace(-0.95, 0.95, 13):
        z = h - 0.105 + 0.085 * u * u
        r = lerp(r0, r1, (z / h) ** 0.9) + 0.010
        ms.append((r * math.sin(u), r * math.cos(u), z))
    ms = np.array(ms)
    nr = unit(ms * (1, 1, 0) + (0, 0, -0.02))
    g.append(sweep(ms, [(-0.020, -0.004), (0.020, -0.004), (0.016, 0.006), (-0.016, 0.006)], normals=nr, mat="trim", ang=50, wear=0.0))
    for i in range(1, 12):
        d = nr[i]
        g.append(place(box(0.011, 0.072, 0.008, 0.002, 1, "accent").rot("z", 14 * (-1) ** i), ms[i] + d * 0.008, d, (0, 0, 1)))
    # a bone where the flake should be
    g.append(bone(0.44, 0.024).xf(T(-0.12, -0.10, h + 0.36), R("y", -32), R("x", 24)))
    # foot
    g.append(lathe([(0.20, 0.0), (0.20, 0.018), (0.13, 0.026), (0.118, 0.07), (0.108, 0.07)], 18, "metal", caps=(False, False), ang=40))
    for i in range(6):
        a = TAU * i / 6
        g.append(k.bolt(0.014).move(0.165 * math.cos(a), 0.165 * math.sin(a), 0.022))
    return join(g)


def wheel(w, side):
    c = Carcass(RT, w, 0.225, 0.032)
    g = join(c.skin(28, np.delete(c.d, [1, 6])), tread_blocks(c, 14, 0.032, 2, 0.026, 0.72, 0.02), rim_steel(0.225, w / 2, w / 2 * 0.52, 9, n=24))
    return lay(g, side)


def main():
    k.reset()
    quick = "--quick" in sys.argv
    sr, ref, PR, gr = half_shell(True)
    sl, _, PL, gl = half_shell(False)
    skin = join(sr, sl.mirror(), gr, gl.mirror()).weld()
    side = join(join(PR), join(PL).mirror())
    C = [awning(), kitchen()]
    # teeth in the grille, top row and bottom row
    top = pchip([(0, 0.822), (0.225, 0.836), (0.46, 0.884)])
    bot = pchip([(0, 0.582), (0.235, 0.614), (0.40, 0.690), (0.46, 0.80)])
    for i in range(-5, 6):
        x = i * 0.074
        q = ref.front(x, 0.72)[0][1] - 0.030
        zt, zb = top(abs(x)), bot(abs(x))
        ln = (zt - zb) * 0.56
        for z, d, xx in ((zt + 0.006, -1, x), (zb - 0.006, 1, x + 0.037)):
            if abs(xx) > 0.41:
                continue
            tooth = plate([(-0.031, 0), (0.031, 0), (0.026, ln * 0.6), (0.0, ln), (-0.026, ln * 0.6)], 0.020, 0.007, mat="chrome")
            C.append(tooth.xf(T(xx, q, z), R("x", 90 if d > 0 else -90), S(1, 1, 1 if d > 0 else 1), T(0, 0, -0.010)))
    # bumper, plate, overriders
    C.append(bumper_bar([(0.842, 1.70), (0.838, 1.90), (0.770, 2.075), (0, 2.125)], 0.475, 0.105, 0.10, seg=3))
    for x in (-0.36, 0.36):
        C.append(bevel(box(0.055, 0.05, 0.155, mat="rubber"), 0.014, 1).move(x, 2.140, 0.478))
    C.append(place(plate_txt("I SCRE4M"), (0, 2.166, 0.470), (0, 1, 0.04), (0, 0, 1)))
    C.append(box(1.58, 0.17, 0.045, 0.008, 1, "metal").move(0, -2.065, 0.455))
    C.append(box(1.54, 0.10, 0.006, 0, mat="trim").move(0, -2.075, 0.481))
    for x in (-0.60, 0.60):
        C.append(bevel(box(0.09, 0.05, 0.14, mat="rubber"), 0.012, 1).move(x, -2.150, 0.455))
        C.append(box(0.05, 0.18, 0.05, 0, mat="metal").move(x * 0.8, -1.98, 0.42))
    # windscreen pillar, wipers and rear door meeting strip
    zs = np.linspace(1.200, 1.790, 6)
    p, n = ref.path([(0.0, z) for z in zs], "front")
    C.append(moulding(p, n, flat_strip(0.048, 0.012), mat="paint", wear=0.8))
    p, n = ref.path([(0.0, z) for z in np.linspace(0.565, 1.770, 5)], "rear")
    C.append(moulding(p, n, flat_strip(0.040, 0.010), mat="trim", wear=0.4))
    C.append(wiper(ref, 0.10, 0.56, 1.245, 1.300))
    C.append(wiper(ref, -0.56, -0.10, 1.300, 1.245))
    # bonnet badge and vents
    for i in range(5):
        for s in (1, -1):
            h = ref.top(s * 0.36, 1.70 + 0.045 * i)
            C.append(place(box(0.24, 0.016, 0.008, 0, mat="trim"), h[0] + h[1] * 0.002, h[1], (0, 1, 0)))
    # writing
    q, n = ref.side(-0.72, 1.40)
    mir = lambda v: v * (-1, 1, 1)
    board = fillet([(-1.46, 1.075), (-0.08, 1.075), (-0.08, 1.600), (-1.46, 1.600)], 0.06, 4, closed=True)
    bs = shell(*cage())
    bd, _ = bs.patch(lambda p: sd_poly(p[:, 1:3], board), lambda c, n: n[0] > 0.6, 0.007, "accent", 0.004, wear=0.6)
    C.append(bd.mirror())
    lt = lambda t, sz, m, res=2, b=0.0: text(t, sz, 0.002, m, res, b).filter(lambda c, nn: nn[2] > 0.5).wear(-1)
    C.append(place(lt("MR DRIPPY", 0.225, "paint", 3, 0.008), mir(ref.side(-0.77, 1.390)[0] + (0.0075, 0, 0)), mir(n), (0, 0, 1)))
    C.append(place(lt("ICE  SCREAMS", 0.125, "trim", 2, 0.002), mir(ref.side(-0.77, 1.180)[0] + (0.0075, 0, 0)), mir(n), (0, 0, 1)))
    q, n = ref.rear(0, 0.80)
    bd = plate(rrect(0.86, 0.30, 0.03, 2), 0.008, 0.003, mat="accent")
    C.append(place(join(bd, lt("WATCH  FOR", 0.115, "trim", 1, 0.002).move(0, 0.066, 0.008), lt("CHILDREN", 0.150, "light_rear", 2, 0.004).move(0, -0.060, 0.008)), q + n * 0.012, n, (0, 0, 1)))
    # roof furniture
    H = []
    roof = 2.045
    H.append(gun_plate(0.52, 0.54, 0.016, hole=0.05, drop=lambda x, y: roof - 0.016 - ref.top(x, y + 0.72)[0][2] - 0.012).move(0, 0.72, roof))
    H.append(gun_plate(0.62, 0.48, 0.016, hole=0.06, drop=lambda x, y: roof - 0.016 - ref.top(x, y - 1.52)[0][2] - 0.012).move(0, -1.52, roof))
    zc = ref.top(0, -0.45)[0][2] + 0.010
    H.append(cone().xf(T(0, -0.47, zc), R("y", 4), R("x", 2)))
    for a in (40, 140, 220, 320):
        e = np.array((0.62 * math.cos(rad(a)), -0.47 + 0.62 * math.sin(rad(a))))
        h = ref.top(*e)[0]
        d = unit((math.cos(rad(a)), math.sin(rad(a)), 0))
        H.append(rod(h + (0, 0, 0.02), (d[0] * 0.27, -0.47 + d[1] * 0.27, zc + 0.385), 0.006, 5, "metal"))
        H.append(k.bolt(0.020, 0.028).move(*h))
    for s in (1, -1):
        h = ref.top(s * 0.56, 1.00)[0]
        H.append(join(stepvan_horn(0.105, 0.26).move(0, 0, 0.145), box(0.05, 0.05, 0.10, 0.008, 1, "metal").move(0, -0.045, 0.06)).move(h[0], h[1], h[2] + 0.010))
    h = ref.top(0.66, -1.05)[0]
    H.append(place(aerial_mount(0.9), h + (0, 0, 0.008), (0.05, 0, 1)))
    ant = tuple(h + np.array((0.006, 0, 0.126)))
    for x, y, sp in ((0.55, 1.70, 25),):
        h = ref.top(x, y)
        for s in (1, -1):
            H.append(bodypost(-0.35, 0.0, 0.022, 0.13, spin=sp if s > 0 else 180 - sp).move(s * x, y, h[0][2]))
    for s in (1, -1):
        h = ref.top(s * 0.60, -1.80)
        H.append(bodypost(-0.10, 0.0, 0.022, 0.13, spin=160 if s > 0 else 20).move(s * 0.60, -1.80, h[0][2] + 0.010))
    sh = 0.965
    b = side_bracket(0.40, 0.27, 0.30, 0.016).move(0.842, 0.40, sh)
    H += [b, b.mirror()]
    m = truck_mirror(0.21, 0.11).move(0.815, 1.50, 1.085)  # at the front corner, below the line of the guns
    H += [m, m.mirror()]
    for s in (1, -1):
        H.append(place(exhaust_tip(0.045, 0.40), (s * 0.44, -2.12, 0.395), (0, -1, 0.0), (0, 0, 1)))
    gear = running_gear(dict(af=AF, ar=AR, xf=XF, xr=XR, zw=RT, tyre_w=0.34, z0=0.265, zt=0.88, ztr=0.90, half=0.36, wire=3, bevels=False, turns=3.8, electronics="pack"))
    motor = motor_can(0.085, 0.24).xf(T(0, -1.86, 0.50), R("z", 90))
    inside = cabin(dict(half=0.72, y0=1.36, y1=0.05, floor=0.56, belt=1.17, seats=[(-0.36, 0.55)], wheel_x=-0.36, dash_y=1.24))
    parts = {"skin": skin, "side": side, "mid": join(C), "roof": join(H), "gear": gear, "motor": motor, "cabin": inside}
    for q, g in parts.items():
        print("  %-7s %6d" % (q, g.tris()))
    body = join(list(parts.values()))
    mounts = {"mount_roof": (0, 0.72, roof), "mount_left": (-0.995, 0.40, sh), "mount_right": (0.995, 0.40, sh), "mount_rear": (0, -1.52, roof),
              "exhaust_l": (-0.44, -2.12, 0.395), "exhaust_r": (0.44, -2.12, 0.395), "antenna": ant, "headlight_l": (-0.598, 2.03, 0.775), "headlight_r": (0.598, 2.03, 0.775)}
    wh = {q: (wheel(0.34 if y > 0 else 0.38, s), (x, y, RT)) for q, x, y, s in (("wheel_fl", -XF, AF, -1), ("wheel_fr", XF, AF, 1), ("wheel_rl", -XR, AR, -1), ("wheel_rr", XR, AR, 1))}
    write_car("mr_drippy", body, wh, mounts, RT, ao_rays=16 if quick else 48, fit=4.2, reach=0.5)


if __name__ == "__main__":
    main()
