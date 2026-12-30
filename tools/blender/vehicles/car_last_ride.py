"""Last Ride: 1970s hearse with the customer still on board."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as k  # noqa: E402
from carparts import *  # noqa: E402,F403
from kit import *  # noqa: E402,F403

AF, AR = 1.42, -1.36
RT = 0.42
XF, XR = 0.80, 0.81

W = pchip([(2.10, 0.802), (1.8, 0.838), (1.42, 0.860), (0.8, 0.862), (0.0, 0.858), (-0.8, 0.862), (-1.36, 0.872), (-1.9, 0.858), (-2.30, 0.818)])
Zs = pchip([(2.10, 1.004), (1.6, 1.012), (1.0, 1.004), (0.4, 0.986), (-0.4, 0.982), (-1.2, 0.998), (-1.8, 1.034), (-2.30, 1.068)])


def lower_cage():
    """Slab-sided body with blade fenders."""
    fx = [0, 0.2, 0.42, 0.64, 0.82, 0.935, 1.0]
    nx = len(fx) - 1
    ys = np.array([2.04, 1.95, 1.77, 1.52, 1.25, 0.99, 0.74, 0.46, 0.12, -0.24, -0.60, -0.92, -1.20, -1.50, -1.80, -2.02, -2.18, -2.275])
    ny = len(ys) - 1
    o = lambda c: (lambda y: c + 0 * y)
    # inset, height, front corner y, front centre y, front centre z, rear corner y, rear centre y, rear centre z
    rows = [
        (0.130, o(0.405), 1.930, 1.945, 0.440, -2.160, -2.175, 0.440),
        (0.045, o(0.410), 1.985, 2.005, 0.445, -2.220, -2.240, 0.445),
        (0.018, o(0.480), 2.022, 2.048, 0.500, -2.255, -2.280, 0.500),
        (0.006, o(0.640), 2.036, 2.070, 0.650, -2.270, -2.296, 0.650),
        (0.000, o(0.786), 2.042, 2.082, 0.786, -2.276, -2.302, 0.786),
        (0.007, o(0.818), 2.044, 2.086, 0.822, -2.279, -2.304, 0.822),
        (0.036, lambda y: Zs(y) - 0.036, 2.048, 2.090, 0.925, -2.290, -2.306, 0.930),
        (0.048, Zs, 2.042, 2.082, 0.976, -2.288, -2.300, 0.975),
        (0.088, lambda y: Zs(y) + 0.001, 2.012, 2.040, 0.994, -2.262, -2.270, 0.985),
    ]
    rings = []
    for ins, zf, cf, yf, zf0, cr, yr, zr0 in rows:
        side = np.stack([W(ys) - ins, ys + (cf - 2.04) * smoothstep(1.55, 2.0, ys) + (cr + 2.275) * smoothstep(-1.8, -2.24, ys), zf(ys)], 1)
        c0, c1 = side[0], side[-1]
        fr = [(c0[0] * u, c0[1] + (yf - c0[1]) * (1 - u ** 3.0), lerp(zf0, c0[2], float(smoothstep(0.80, 1.0, u)))) for u in fx[:-1]]
        rr = [(c1[0] * u, c1[1] + (yr - c1[1]) * (1 - u ** 4.0), lerp(zr0, c1[2], float(smoothstep(0.80, 1.0, u)))) for u in fx[:-1]]
        rings.append(np.vstack([fr, side, rr[::-1]]))
    last = rings[-1]
    crown = pchip([(0, 0.030), (0.2, 0.018), (0.42, 0.004), (0.64, -0.012), (0.82, -0.026), (0.935, -0.030), (1.0, 0.0)])
    cap = np.zeros((nx + 1, ny + 1, 3))
    for j in range(ny + 1):
        e = last[nx + j]
        t = j / ny
        fade = float(smoothstep(2.0, 1.55, e[1]) * smoothstep(-2.26, -2.0, e[1]))
        for i, u in enumerate(fx):
            y = e[1] + lerp(last[i][1] - last[nx][1], last[nx + ny + nx - i][1] - last[nx + ny][1], t)
            edge_z = lerp(last[i][2], last[nx + ny + nx - i][2], 0 if e[1] > 0 else 1)
            cap[i, j] = (e[0] * u, y, lerp(edge_z, e[2] + crown(u), fade))
    cr = [("ring", 1, 0.7), ("ring", 4, 0.75, (nx, nx + ny)), ("ring", 5, 0.3), ("ring", 7, 0.7), ("ring", 8, 0.45, (nx, nx + ny)), ("col", nx, 0.55), ("col", nx + ny, 0.6)]
    return ringcap(rings, nx, ny, cap, cr)


def house_cage():
    fx = [0, 0.3, 0.58, 0.80, 0.93, 1.0]
    nx = len(fx) - 1
    base_y = np.array([0.44, 0.31, 0.13, -0.12, -0.42, -0.74, -1.06, -1.38, -1.68, -1.93, -2.10, -2.185])
    top_y = np.array([0.055, -0.005, -0.10, -0.25, -0.46, -0.74, -1.06, -1.38, -1.67, -1.89, -2.035, -2.100])
    ny = len(base_y) - 1
    bx = pchip([(0.44, 0.712), (0.0, 0.736), (-0.8, 0.740), (-1.6, 0.738), (-2.19, 0.712)])
    tx = pchip([(0.055, 0.565), (-0.3, 0.602), (-0.9, 0.612), (-1.6, 0.610), (-2.10, 0.588)])
    tz = pchip([(0.055, 1.452), (-0.3, 1.474), (-0.8, 1.484), (-1.4, 1.484), (-2.10, 1.460)])
    bz = 0.93
    rings = []
    # share of the height, bulge, share of the tumblehome
    for q, bul, w in ((0.0, 0.0, 0.0), (0.33, 0.012, 0.24), (0.66, 0.014, 0.52), (0.88, 0.006, 0.74), (0.965, -0.002, 0.86), (1.0, 0.0, 1.0)):
        side = np.array([(lerp(bx(a), tx(b), w) + bul, lerp(a, b, q), lerp(bz, tz(b), q)) for a, b in zip(base_y, top_y)])
        c0, c1 = side[0], side[-1]
        yf, zf = lerp(0.640, 0.165, q), lerp(bz, 1.474, q)
        yr, zr = lerp(-2.222, -2.135, q), lerp(bz, 1.480, q)
        fr = [(c0[0] * u, c0[1] + (yf - c0[1]) * (1 - u ** 2.4), lerp(zf, c0[2], u ** 2)) for u in fx[:-1]]
        rr = [(c1[0] * u, c1[1] + (yr - c1[1]) * (1 - u ** 5), lerp(zr, c1[2], u ** 2)) for u in fx[:-1]]
        rings.append(np.vstack([fr, side, rr[::-1]]))
    last = rings[-1]
    mid = pchip([(0.165, 1.474), (-0.05, 1.502), (-0.4, 1.526), (-0.9, 1.538), (-1.4, 1.536), (-1.9, 1.512), (-2.135, 1.480)])
    cap = np.zeros((nx + 1, ny + 1, 3))
    for j in range(ny + 1):
        e = last[nx + j]
        t = j / ny
        for i, u in enumerate(fx):
            y = e[1] + (last[i][1] - last[nx][1]) * (1 - t) ** 2 + (last[nx + ny + nx - i][1] - last[nx + ny][1]) * t ** 3
            cap[i, j] = (e[0] * u, y, lerp(mid(y), e[2], u ** 2.6))
    return ringcap(rings, nx, ny, cap, [("ring", 4, 0.25), ("col", nx, 0.35), ("col", nx + ny, 0.45)])


def coffin(ln=1.80, h=0.30):
    """Six-sided casket, foot end at y = 0, head towards +Y, bottom on z = 0. The lid does not quite shut."""
    half = [(0.175, 0.0), (0.310, ln * 0.70), (0.195, ln)]
    out = np.array(half + [(-x, y) for x, y in half[::-1]])
    ring = lambda o, z: [(x, y, z) for x, y in inset2(ccw(out), o)]
    g = [loft([ring(0.045, 0.0), ring(0.030, 0.02), ring(0.0, h)], caps=(True, False), mat="accent", ang=25),
         plate(inset2(ccw(out), -0.020), 0.026, 0.007, mat="accent").move(z=h - 0.006),
         plate(inset2(ccw(out), 0.010), 0.03, 0.006, mat="accent").move(z=-0.012)]
    lid = [loft([ring(-0.012, 0.0), ring(-0.012, 0.030), ring(0.012, 0.045), ring(0.075, 0.105)], caps=(True, True), mat="accent", ang=20)]
    # cross on the lid
    for w, l, y in ((0.045, 0.62, ln * 0.60), (0.24, 0.045, ln * 0.70)):
        lid.append(bevel(box(w, l, 0.022, mat="chrome"), 0.006, 1).move(0, y, 0.114))
    for x, y in ((0.13, 0.10), (-0.13, 0.10), (0.145, ln - 0.10), (-0.145, ln - 0.10)):
        lid.append(k.rivet(0.016, "chrome").move(x * 0.72, y, 0.104))
    lid = join(lid).xf(T(-0.31, 0, h + 0.020), R("y", -4.2), T(0.31, 0, 0), R("z", -1.2))
    g.append(lid)
    # bail handles
    e = unit(np.array((out[1] - out[0]).tolist() + [0.0]))
    nr = np.array((e[1], -e[0], 0.0))
    for t in (0.16, 0.50, 0.84):
        q = np.array((*(out[0] + (out[1] - out[0]) * t), h * 0.60)) - nr * 0.012
        hd = join(tube(fillet([(-0.085, 0, 0.0), (-0.085, 0, 0.048), (0.085, 0, 0.048), (0.085, 0, 0.0)], 0.02, 2), 0.010, 6, mat="chrome", caps=False),
                  [lathe([(0.020, 0.0), (0.018, 0.012), (0, 0.014)], 8, "chrome", caps=(False, False)).move(x, 0, 0) for x in (-0.085, 0.085)])
        hd = place(hd, q, nr, np.cross(nr, e))
        g += [hd, hd.mirror()]
    # brass plate on the foot end
    pl = join(plate(rrect(0.235, 0.085, 0.010, 1), 0.008, 0.003, mat="chrome"), text("OCCUPIED", 0.046, 0.002, "trim", 1, 0.001).filter(lambda c, n: n[2] > 0.5).move(0, 0, 0.009).wear(-1))
    g.append(place(pl, (0, 0.016, h * 0.56), (0, -1, -0.09), (0, 0, 1)))
    # somebody disagrees with the label
    for i, (y, ln_) in enumerate(((0.200, 0.9), (0.236, 1.0), (0.273, 0.97), (0.310, 0.80))):
        x = float(np.interp(y, [0, ln * 0.70], [0.175, 0.310]))
        p = [(x - 0.06, y, h + 0.034), (x + 0.018, y, h + 0.050), (x + 0.040, y + 0.002, h + 0.030), (x + 0.046, y + 0.003, h - 0.012 * ln_), (x + 0.036, y + 0.003, h - 0.050 * ln_)]
        c = resample(catmull(p, 3), 0.0125)
        sc = [1.0 + 0.35 * (abs(math.sin(PI * j / (len(c) - 1) * 3)) < 0.35) - 0.25 * j / (len(c) - 1) for j in range(len(c))]
        g.append(tube(c, 0.0098, 6, mat="accent", scale=sc, wear=0.2))
    return join(g)


def landau(href):
    """S-shaped landau iron on the blind quarter, right-hand side."""
    p = catmull([(-1.395, 1.085), (-1.372, 1.125), (-1.395, 1.170), (-1.480, 1.196), (-1.600, 1.212), (-1.720, 1.232), (-1.815, 1.262), (-1.842, 1.310), (-1.815, 1.348)], 3)
    q, n = href.path(p, "side")
    m = len(q)
    t = np.linspace(-1, 1, m)
    sc = 0.62 + 0.55 * np.exp(-(t / 0.40) ** 2)
    g = [sweep(q + n * 0.016, [(-0.019, -0.012), (0.019, -0.012), (0.017, 0.004), (0.006, 0.010), (-0.006, 0.010), (-0.017, 0.004)], normals=n, mat="chrome", scale=[(a, 1) for a in sc], ang=50, wear=0.4)]
    for i, r in ((0, 0.026), (m // 2, 0.036), (m - 1, 0.026)):
        g.append(place(lathe([(r, -0.014), (r, 0.014), (r * 0.80, 0.023), (r * 0.5, 0.019), (r * 0.42, 0.027), (0, 0.030)], 14, "chrome", caps=(False, False), ang=40, wear=0.4), q[i], n[i]))
    return join(g)


def carriage_lamp():
    """Coach lantern on a bracket: foot on z = 0, up is +Y."""
    no = (False, False)
    g = [plate(rrect(0.045, 0.10, 0.010, 1), 0.008, 0.002, mat="chrome")]
    c = 0.052
    body = [lathe([(0.012, -0.105), (0.020, -0.092), (0.026, -0.076), (0.026, -0.068)], 6, "chrome", caps=no, ang=30),
            lathe([(0.024, -0.068), (0.036, 0.040)], 6, "light_front", caps=no, ang=30, wear=0),
            lathe([(0.044, 0.038), (0.044, 0.046), (0.030, 0.062), (0.018, 0.074), (0.018, 0.086), (0.008, 0.094), (0.010, 0.104), (0, 0.112)], 6, "chrome", caps=no, ang=30)]
    for i in range(6):
        a = TAU * i / 6
        body.append(rod((0.025 * math.cos(a), 0.025 * math.sin(a), -0.070), (0.037 * math.cos(a), 0.037 * math.sin(a), 0.041), 0.0035, 4, "chrome"))
    g.append(join(body).xf(T(0, 0, c), R("x", -90)))
    g.append(tube(fillet([(0, -0.035, 0.0), (0, -0.090, 0.012), (0, -0.095, c)], 0.02, 2), 0.007, 5, mat="chrome", caps=False))
    g.append(rod((0, 0.03, 0.004), (0, 0.03, c), 0.006, 5, "chrome"))
    return join(g)


def angel():
    """Bonnet mascot with folded wings, about 14 cm tall, facing +Y."""
    no = (False, False)
    g = [lathe([(0.030, 0), (0.030, 0.006), (0.012, 0.012), (0.018, 0.018), (0.011, 0.055), (0.015, 0.075), (0.013, 0.086), (0.005, 0.092)], 10, "chrome", caps=no, ang=60, wear=0.3).xf(S(1, 0.8, 1)),
         ball(0.012, 9, 6, "chrome").move(0, 0.002, 0.102)]
    w = np.array([(0.004, 0.050), (0.022, 0.046), (0.046, 0.066), (0.060, 0.102), (0.062, 0.138), (0.044, 0.118), (0.026, 0.098), (0.006, 0.086)])
    wing = plate(w, 0.006, 0.002, mat="chrome").xf(R("x", 90))
    for s in (1, -1):
        m = wing if s > 0 else wing.mirror()
        g.append(m.xf(T(0, -0.008, 0), R("z", -38 * s)))
    return join(g).xf(R("x", 8))


def shell_and_trim():
    body, house = shell(*lower_cage()), shell(*house_cage())
    bref, href = body.ref, house.ref
    P, C, glass = [], [], []
    flank = lambda c, n: n[0] > 0.3

    # door armour off the untouched surface
    arm = fillet([(0.36, 0.945), (-0.30, 0.945), (-0.345, 0.88), (-0.27, 0.60), (-0.19, 0.565), (0.27, 0.565), (0.385, 0.65)], 0.03, 2, closed=True)
    pl, _ = body.patch(lambda p: sd_poly(p[:, 1:3], arm), flank, 0.012, "metal", 0.004)
    P.append(pl)
    for y, z in ((0.31, 0.918), (0.02, 0.918), (-0.27, 0.918), (-0.30, 0.85), (-0.235, 0.62), (0.04, 0.592), (0.24, 0.592), (0.345, 0.665)):
        q, n = on_shell(bref, y, z, 1, 0.012)
        P.append(place(bolt(0.014), q, n, spin=y * 500))

    for y, r in ((AF, 0.475), (AR, 0.475)):
        for c in cut_arch(body, y, 0.445, r, 1.0, loops=(0.035,)):
            for q in c.split(lambda p: p[2] > 0.425 and p[0] > 0.7):
                P.append(q.strip([(0.006, -0.006), (0.006, 0.008), (-0.004, 0.012), (-0.022, 0.009), (-0.026, -0.003)], "chrome", tol=0.003, wear=0.4, ang=50))
        P.append(wheel_well(y, 0.445, 0.487, 0.50, 0.845, 0.42))

    belt = seat_house(body, house)

    # glass
    fdoor = fillet([(0.262, 1.055), (-0.400, 1.055), (-0.400, 1.405), (0.010, 1.405)], [0.03, 0.03, 0.03, 0.04], 4, closed=True)
    mdoor = fillet([(-0.520, 1.055), (-1.130, 1.055), (-1.115, 1.405), (-0.520, 1.405)], 0.03, 4, closed=True)
    wind = fillet([(-0.632, 1.045), (0.632, 1.045), (0.520, 1.432), (-0.520, 1.432)], 0.05, 5, closed=True)
    for fn, wh in ((lambda p: sd_poly(p[:, 1:3], fdoor), flank), (lambda p: sd_poly(p[:, 1:3], mdoor), flank),
                   (lambda p: sd_poly(p[:, [0, 2]], wind), lambda c, n: n[1] > 0.35 and c[1] > -0.1)):
        g, ch = window(house, fn, wh, reveal=0.034)
        glass.append(g)
        for c in ch:
            P.append(c.strip([(a - 0.003, b) for a, b in bead(0.020, 0.009)], "chrome", wear=0.5))
    # loading door opening, straight through house and tail
    gate = fillet([(-0.590, 0.40), (0.590, 0.40), (0.590, 1.00), (0.520, 1.415), (-0.520, 1.415), (-0.590, 1.00)], [0, 0, 0.2, 0.05, 0.05, 0.2], 4, closed=True)
    gate_lo = np.array([(-0.590, 0.655), (0.590, 0.655), (0.590, 1.30), (-0.590, 1.30)])
    for s, poly in ((house, gate), (body, gate_lo)):
        ins, _, cv = s.cut(lambda p: sd_poly(p[:, [0, 2]], poly), lambda c, n: c[1] < -2.02 and (n[1] < -0.35 or n[2] > 0.3))
        ch = [c for _, c in s.chains(cv, ins)]
        s.remove(ins)
        for c in ch:
            s.lip(c, [(0.003, 0.001), (0.005, 0.005), (0.006, 0.05)], "trim", wear=0.3)
    # vinyl half roof behind a chrome band
    ins, _, cv = house.cut(lambda p: p[:, 1] + 1.215 - 0.05 * (p[:, 2] - 0.95), None)
    house.paint(ins, "trim", wear=0.15)
    for _, c in house.chains(cv, ins):
        P.append(c.strip(flat_strip(0.040, 0.012, 0.35), "chrome", tol=0.002, wear=0.5))
    P += [c.strip(flat_strip(0.020, 0.009), "chrome", wear=0.5) for c in belt.split(lambda p: not (p[1] < -2.05 and p[0] < 0.605))]
    rail = catmull([(0.110, 1.380), (0.035, 1.440), (-0.12, 1.446), (-0.6, 1.452), (-1.2, 1.452), (-1.8, 1.444), (-2.060, 1.430)], 3)
    P.append(line_on(href, rail, "side", flat_strip(0.015, 0.018), "chrome"))
    P.append(landau(href))
    q, n = href.side(-0.460, 1.225)
    P.append(place(carriage_lamp(), q, unit(n * (1, 0, 0.2)), (0, 0, 1)))
    # curtains tied back in the long side window
    inner = lambda y, z: (lambda h: (h[0] - h[1] * 0.062, h[1]))(href.side(y, z))
    for a, b in ((-0.500, -0.830), (-1.150, -0.820)):
        P.append(drape(inner, a, b, 1.02, 1.425, 1.16, 0.34, folds=4, m=6))
    # scalloped valance above them
    v, f = [], []
    for i in range(17):
        y = lerp(-0.49, -1.16, i / 16)
        z = 1.375 - 0.040 * abs(math.sin(PI * i / 16 * 4))
        for zz in (1.430, z):
            p, n = inner(y, zz)
            v.append(p + n * (0.030 + 0.006 * (i % 2)))
        if i:
            f.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    val = Geo(v, f, "accent", 60, 0.1)
    if val.normals()[0][0][0] < 0:
        val.f = [q[::-1] for q in val.f]
    P.append(val)

    # shut lines
    door = fillet([(0.460, 1.3), (0.490, 0.505), (-0.455, 0.505), (-0.455, 1.3)], [0, 0.05, 0.05, 0], 4, closed=True)
    side = lambda c, n: n[0] > 0.25 and c[2] < 0.972
    body.groove(lambda p: sd_poly(p[:, 1:3], door), where=side)
    arc = [(AR + 0.555 * math.cos(rad(t)), 0.445 + 0.555 * math.sin(rad(t))) for t in (8, 20, 32, 42)]
    rdoor = np.vstack([[(-0.4555, 1.3), (-0.4555, 0.505)], arc, fillet([arc[-1], (-1.035, 0.893), (-1.035, 1.3)], 0.05, 3)[1:]])
    body.groove(lambda p: sd_poly(p[:, 1:3], rdoor), where=side, split=lambda a, b: max(a[1], b[1]) < -0.470)
    bon = fillet([(-0.690, 0.70), (0.690, 0.70), (0.665, 1.985), (-0.665, 1.985)], [0.05, 0.05, 0.05, 0.05], 4, closed=True)
    body.groove(lambda p: sd_poly(p[:, :2], bon), where=lambda c, n: n[2] > 0.6 and c[1] > 0.5)

    # nose
    front = lambda c, n: n[1] > 0.45 and c[1] > 1.8
    gh = rrect(0.98, 0.285, 0.03, 3) + (0, 0.768)
    fl, ch = recess(body, lambda p: sd_poly(p[:, [0, 2]], gh), front, 0.075, along=(0, 1, 0))
    P.append(fl)
    P += [c.strip([(a + 0.004, b) for a, b in bead(0.036, 0.020)], "chrome", wear=0.5) for c in ch]
    q, n = bref.front(0.640, 0.770)
    pod = [plate(rrect(0.200, 0.375, 0.045, 3), 0.024, 0.008, mat="chrome").move(z=-0.012), plate(rrect(0.172, 0.347, 0.034, 3), 0.004, 0, mat="trim").move(z=0.0105).filter(lambda c, nn: nn[2] > 0.5)]
    for z in (0.088, -0.088):
        pod.append(round_lamp(0.070, 0.020, 0.010, n=16).move(0, z, 0.016))
    P.append(place(join(pod), q, unit(n * (0.5, 1, 0)), (0, 0, 1)))
    # tail
    q, n = bref.rear(0.712, 0.820)
    P.append(place(join(rect_lamp(0.080, 0.330, 0.026, 0.014, 0.012, "light_rear", seg=2), [box(0.058, 0.006, 0.010, 0, mat="chrome").move(0, z, 0.026) for z in (-0.08, 0, 0.08)]), q - n * 0.004, unit(n * (0.4, 1, 0)), (0, 0, 1)))
    notch = rrect(0.60, 0.17, 0.04, 2) + (0, 0.42)
    ins, _, cv = body.cut(lambda p: sd_poly(p[:, [0, 2]], notch), lambda c, n: c[1] < -1.9 and (n[1] < -0.4 or n[2] < -0.4))
    for c in [c for _, c in body.chains(cv, ins)]:
        body.lip(c, [(0.004, 0.0015), (0.008, 0.007), (0.009, 0.04)], "paint")
    body.remove(ins)

    # mouldings, handles, mirror, markers
    for a, b in ((1.985, 1.755), (1.075, -0.985), (-1.725, -2.235)):
        P.append(line_on(bref, [(y, 0.803) for y in np.linspace(a, b, 9)], "side", flat_strip(0.026, 0.012, 0.35), "chrome"))
    P.append(line_on(bref, [(y, 0.462) for y in np.linspace(0.920, -0.865, 9)], "side", flat_strip(0.050, 0.010), "chrome"))
    for y in (-0.365, -0.985):
        q, n = on_shell(bref, y, 0.905)
        P.append(place(door_handle(0.12), q, n, (0, 0, 1)))
    q, n = bref.top(0.795, 0.33)
    P.append(place(bullet_mirror(1.05), q - (0, 0, 0.004), (0.25, 0, 1), (0, 1, 0)))
    q, n = on_shell(bref, 1.955, 0.700)
    P.append(place(marker_lamp(0.075, 0.040, "light_front"), q, n, (0, 0, 1)))
    q, n = on_shell(bref, -2.10, 0.700)
    P.append(place(marker_lamp(0.10, 0.040, "light_rear"), q, n, (0, 0, 1)))

    # ------ centre line
    for i in range(19):
        x = lerp(-0.468, 0.468, i / 18)
        y = bref.front(x, 0.768)[0][1]
        C.append(box(0.011, 0.050, 0.285, 0, mat="chrome").move(x, y - 0.030, 0.768))
    for z in (0.664, 0.716, 0.768, 0.820, 0.872):
        C.append(sweep([(x, bref.front(x, 0.768)[0][1] - 0.010, z) for x in (0.488, 0.25, 0, -0.25, -0.488)], [(-0.02, -0.005), (0.004, -0.005), (0.004, 0.005), (-0.02, 0.005)], mat="chrome", wear=0.5))
    p, n = bref.path([(x, 0.944) for x in (0.66, 0.5, 0.25, 0, -0.25, -0.5, -0.66)], "front")
    C.append(moulding(p, n, bead(0.036, 0.018), mat="chrome", wear=0.5))
    p, n = bref.path([(0.0, y) for y in np.linspace(1.90, 0.78, 6)], "top")
    C.append(moulding(p, n, bead(0.022, 0.014), mat="chrome", wear=0.4))
    q, n = bref.top(0, 1.945)
    C.append(angel().scale(1.25).move(*q))
    C.append(bumper_bar([(0.874, 1.945), (0.866, 2.03), (0.785, 2.160), (0, 2.190)], 0.530, 0.125, 0.085, 0.040, seg=4))
    C.append(bumper_bar([(0.878, -1.900), (0.872, -2.06), (0.800, -2.350), (0, -2.385)], 0.545, 0.120, 0.085, 0.040, seg=4))
    for x in (-0.34, 0.34):
        C.append(bevel(box(0.072, 0.060, 0.200, mat="chrome"), 0.018, 1).move(x, -2.415, 0.560))
        C.append(box(0.030, 0.012, 0.140, 0.004, 1, "rubber").move(x, -2.447, 0.560))
    # wipers
    C.append(wiper(href, 0.05, 0.50, 1.062, 1.085))
    C.append(wiper(href, -0.52, -0.07, 1.085, 1.062))
    # door frame around the hole in the back
    ys = pchip([(0.655, -2.297), (0.90, -2.300), (1.00, -2.285), (1.09, -2.232), (1.20, -2.196), (1.415, -2.146)])
    xs = pchip([(0.655, 0.590), (1.00, 0.590), (1.10, 0.578), (1.415, 0.522)])
    zz = [0.655, 0.80, 0.92, 1.00, 1.05, 1.10, 1.20, 1.32, 1.415]
    fr = [(xs(z), ys(z) - 0.004, z) for z in zz]
    path = fillet(np.vstack([fr, [(-x, y, z) for x, y, z in fr[::-1]]]), [0.035] + [0.0] * (len(fr) - 2) + [0.05, 0.05] + [0.0] * (len(fr) - 2) + [0.035], 3, closed=True)
    C.append(sweep(path, [(-0.032, -0.055), (0.022, -0.055), (0.022, 0.012), (0.010, 0.020), (-0.018, 0.020), (-0.032, 0.010)], closed=True, normals=(0, -1, 0), mat="chrome", ang=40, wear=0.5))
    for z in (0.80, 1.28):
        C.append(cyl(0.017, 0.11, 8, mat="chrome").move(-xs(z) - 0.042, ys(z) - 0.012, z))
    # bier deck with rails and rollers
    C.append(shelf([(-0.70, -2.285), (0.70, -2.285), (0.70, -0.43), (-0.70, -0.43)], 0.700, 0.02, "trim"))
    for x in (-0.255, 0.255):
        C.append(tube([(x, -2.300, 0.722), (x, -0.55, 0.722)], 0.013, 7, mat="chrome"))
        for y in (-2.26, -1.95, -1.55, -1.15, -0.75):
            C.append(cyl(0.022, 0.03, 8, mat="chrome").rot("y", 90).move(x * 0.86, y, 0.716))
    for y in (-2.235, -1.80):
        C.append(rod((-0.24, y, 0.722), (0.24, y, 0.722), 0.017, 8, "rubber"))
    C.append(coffin().move(0, -2.475, 0.745))
    # ratchet strap over the foot end
    w = 0.228
    sp = [(w + 0.11, 0.705), (w + 0.030, 1.055), (w + 0.018, 1.115), (0.105, 1.200), (-0.105, 1.178), (-w - 0.018, 1.082), (-w - 0.028, 1.050), (-w - 0.11, 0.705)]
    C.append(sweep([(x, -2.060, z) for x, z in sp], [(-0.026, -0.003), (0.026, -0.003), (0.026, 0.004), (-0.026, 0.004)], up=(1, 0, 0), mat="rubber", caps=False, wear=0.2))
    C.append(bevel(box(0.03, 0.075, 0.11, mat="metal"), 0.008, 1).xf(T(w + 0.078, -2.060, 0.885), R("y", -13)))
    # rear drapes
    rin = lambda x, z: (np.array((x, float(ys(max(z, 1.02))) + 0.075, z)), np.array((0, -1.0, 0)))
    for s in (1, -1):
        d = drape(rin, 0.570, 0.10, 0.78, 1.400, 1.03, 0.22, folds=5, m=7, amp=0.014)
        C.append(d if s > 0 else d.mirror())
    v, f = [], []
    for i in range(25):
        x = lerp(-0.54, 0.54, i / 24)
        z = 1.352 - 0.045 * abs(math.sin(PI * i / 24 * 5))
        for q in (1.425, z):
            v.append((x, float(ys(min(q, 1.41))) + 0.050 + 0.007 * (i % 2), q))
        if i:
            f.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    val = Geo(v, f, "accent", 60, 0.1)
    if val.normals()[0][0][1] > 0:
        val.f = [q[::-1] for q in val.f]
    C.append(thicken(val, 0.004))
    # number plates
    C.append(place(plate_txt("NO RUSH"), (0, 2.300, 0.560), (0, 1, 0.0), (0, 0, 1)))
    C.append(place(plate_txt("U R NEXT"), (0, -2.440, 0.545), (0, -1, 0.08), (0, 0, 1)))

    g = [close_shell(body, 0.03, 0.22), close_shell(house, 0.032, 0.30), both(join(glass)).weld()]
    return join(g), both(join(P)), join(C), bref, href


def ironwork(bref, href):
    """Cemetery railings: a ram on the nose and a gallery round the roof."""
    g = []
    y = 2.290
    n, hw = 10, 0.505
    top = lambda x: 0.800 + 0.10 * (abs(x) / hw) ** 2
    for i in range(n):
        x = lerp(-hw, hw, i / (n - 1))
        end = i in (0, n - 1)
        g.append(spear(top(x) - 0.385 + (0.05 if end else 0), 0.013 if end else 0.0095, 0.085, "metal").move(x, y, 0.385))
    for z0, off in ((0.440, 0.0), (0.690, 0.0)):
        pts = [(x, y, z0 + (0.10 * (abs(x) / hw) ** 2 if z0 > 0.6 else 0)) for x in np.linspace(-hw - 0.022, hw + 0.022, 9)]
        g.append(sweep(pts, [(-0.006, -0.015), (0.006, -0.015), (0.006, 0.015), (-0.006, 0.015)], mat="metal", wear=0.8))
    for x in (-0.393, 0.393):
        g.append(box(0.05, 0.19, 0.030, 0.005, 1, "metal").move(x, y - 0.090, 0.440))
        g.append(rod((x, y - 0.01, 0.690), (x, 2.17, 0.560), 0.012, 6, "metal"))
        g.append(bolt(0.015, None, "metal").xf(T(x, y + 0.006, 0.440), R("x", -90)))
    # gallery
    pts = [(0.515, yy) for yy in np.linspace(-0.10, -1.93, 14)] + [(0.40, -2.045), (0.20, -2.055), (0.0, -2.060)]
    pp = np.array([href.top(a, b)[0] for a, b in pts])
    side = np.vstack([pp, (pp[::-1] * (-1, 1, 1))[1:]])
    for dz, r in ((0.028, 0.0075), (0.082, 0.0065)):
        g.append(tube(fillet(side + (0, 0, dz), [0.0] * 13 + [0.05] + [0.0] * (len(side) - 28) + [0.05] + [0.0] * 13, 2), r, 5, mat="metal"))
    for i, q in enumerate(side):
        post = i % 3 == 0
        g.append(spear(0.150 if post else 0.122, 0.0085 if post else 0.0065, 0.048, "metal", 5 if post else 4).move(q[0], q[1], q[2] - 0.006))
    return join(g)


def hardware(bref, href):
    g = []
    h = bref.top(0.47, 1.62)[0]
    for s in (1, -1):
        g.append(bodypost(-0.40, 0.0, 0.022, 0.13, spin=25 if s > 0 else 155).move(s * 0.47, 1.62, h[2]))
        q = href.top(0.36, -1.955)[0]
        g.append(bodypost(-0.06, 0.0, 0.022, 0.12, spin=70 if s > 0 else 110).move(s * 0.36, -1.955, q[2]))
    roof = 1.590
    for y, w, d in ((-0.33, 0.50, 0.54), (-1.52, 0.60, 0.48)):
        g.append(gun_plate(w, d, 0.016, hole=0.055, drop=lambda a, b: roof - 0.016 - href.top(a, b + y)[0][2]).move(0, y, roof))
    sh = 0.965
    br = side_bracket(0.40, 0.27, 0.30, 0.016).move(0.862, 0.02, sh)
    g += [br, br.mirror()]
    a = bref.top(0.752, 0.98)[0]
    g.append(place(aerial_mount(0.85), a - (0, 0, 0.003), (0.10, 0, 1)))
    for s in (1, -1):
        g.append(place(exhaust_tip(0.048, 0.42), (s * 0.53, -2.420, 0.425), (0, -1, 0.0), (0, 0, 1)))
    mounts = {
        "mount_roof": (0, -0.33, roof), "mount_left": (-1.02, 0.02, sh), "mount_right": (1.02, 0.02, sh), "mount_rear": (0, -1.52, roof),
        "exhaust_l": (-0.53, -2.420, 0.425), "exhaust_r": (0.53, -2.420, 0.425), "antenna": tuple(a + np.array((0.011, 0, 0.107))),
        "headlight_l": (-0.640, 2.10, 0.770), "headlight_r": (0.640, 2.10, 0.770),
    }
    return join(g), mounts


def wheel(w, side):
    c = Carcass(RT, w, 0.245, 0.032)
    g = join(c.skin(30, np.delete(c.d, [1, 6])), tread_blocks(c, 14, 0.032, 2, 0.026, 0.60, 0.05), rim_cover(0.245, w / 2, w / 2 * 0.40))
    tx = join([ring_text(t, c, c.d[5] * 1.0, 0.056, 0.004, "accent", a, flat=True) for t, a in (("REST IN", 90), ("PIECES", 270))]).wear(-1)
    return join(lay(g, side), tx.rot("y", 90 * side))


def main():
    k.reset()
    quick = "--quick" in sys.argv
    skin, side, mid, bref, href = shell_and_trim()
    iron = ironwork(bref, href)
    hard, mounts = hardware(bref, href)
    gear = running_gear(dict(af=AF, ar=AR, xf=XF, xr=XR, zw=RT, tyre_w=0.34, z0=0.270, zt=0.88, ztr=0.86, half=0.34, wire=3, turns=4.2, bevels=False, electronics="pack"))
    motor = motor_can(0.080, 0.24).xf(T(0, -2.10, 0.405), R("z", 90))
    inside = cabin(dict(half=0.62, y0=0.44, y1=-0.44, floor=0.60, belt=0.955, seats=[(-0.32, -0.14), (0.32, -0.14)], wheel_x=-0.32, dash_y=0.34))
    parts = {"skin": skin, "side": side, "mid": mid, "iron": iron, "hard": hard, "gear": gear, "motor": motor, "cabin": inside}
    for n, q in parts.items():
        print("  %-6s %6d" % (n, q.tris()))
    wh = {}
    for n, x, y, s in (("wheel_fl", -XF, AF, -1), ("wheel_fr", XF, AF, 1), ("wheel_rl", -XR, AR, -1), ("wheel_rr", XR, AR, 1)):
        wh[n] = (wheel(0.34 if y > 0 else 0.36, s), (x, y, RT))
    write_car("last_ride", join(list(parts.values())), wh, mounts, RT, ao_rays=16 if quick else 48, fit=4.2, reach=0.5)


if __name__ == "__main__":
    main()
