"""The Repo: 1970-style fastback muscle coupe on an RC chassis."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as k  # noqa: E402
from carparts import *  # noqa: E402,F403
from kit import *  # noqa: E402,F403

AF, AR = 1.29, -1.22  # axles
RT = 0.40  # tyre radius
XF, XR = 0.835, 0.835


def lower_cage():
    W = pchip([(2.05, 0.79), (1.85, 0.838), (1.6, 0.872), (1.29, 0.888), (0.7, 0.866), (0.1, 0.842), (-0.4, 0.848),
               (-0.95, 0.893), (-1.3, 0.905), (-1.7, 0.878), (-2.08, 0.80)])
    Zs = pchip([(2.05, 1.0), (1.6, 1.034), (1.29, 1.048), (0.7, 1.05), (0.2, 1.036), (-0.3, 1.034), (-0.7, 1.060),
                (-1.1, 1.094), (-1.5, 1.088), (-2.08, 1.052)])
    Zc = pchip([(2.05, 0.83), (1.29, 0.85), (0.0, 0.825), (-0.6, 0.835), (-1.22, 0.88), (-2.08, 0.86)])
    fx = [0, 0.2, 0.4, 0.6, 0.78, 0.92, 1.0]
    nx = len(fx) - 1
    ys = np.array([1.98, 1.9, 1.76, 1.6, 1.44, 1.29, 1.14, 0.98, 0.82, 0.64, 0.44, 0.22, 0.0, -0.22, -0.42, -0.6, -0.76,
                   -0.92, -1.07, -1.22, -1.37, -1.52, -1.68, -1.84, -1.95, -2.02])
    ny = len(ys) - 1
    # ring: inset from W, height fn, front y, front z at centre, rear y, rear z at centre
    rings_def = [
        (0.13, lambda y: 0.415 + 0 * y, 1.90, 0.45, -1.90, 0.50),
        (0.050, lambda y: 0.418 + 0 * y, 1.955, 0.455, -1.965, 0.505),
        (0.024, lambda y: 0.50 + 0 * y, 1.99, 0.53, -2.02, 0.57),
        (0.010, lambda y: 0.655 + 0 * y, 2.02, 0.66, -2.055, 0.70),
        (0.0, Zc, 2.045, 0.83, -2.075, 0.86),
        (0.026, lambda y: Zs(y) - 0.09, 2.072, 0.915, -2.085, 0.96),
        (0.062, lambda y: Zs(y) - 0.014, 2.075, 0.978, -2.09, 1.042),
        (0.125, lambda y: Zs(y) + 0.004, 2.01, 1.0, -2.05, 1.060),
    ]
    rings = []
    for ins, zf, yf, zf0, yr, zr0 in rings_def:
        side = np.stack([W(ys) - ins, ys, zf(ys)], 1)
        side[:, 1] += (yf - 2.045) * smoothstep(1.5, 1.98, ys) + (yr + 2.075) * smoothstep(-1.5, -2.02, ys)
        c0, c1 = side[0], side[-1]
        fr, rr = [], []
        for u in fx[:-1]:
            bow = 1 - u ** 2.6
            fr.append((c0[0] * u, c0[1] + (yf - c0[1]) * bow, lerp(zf0, c0[2], u ** 2)))
            rr.append((c1[0] * u, c1[1] + (yr - c1[1]) * bow, lerp(zr0, c1[2], u ** 2)))
        rings.append(np.vstack([fr, side, rr[::-1]]))
    last = rings[-1]
    zmid = pchip([(2.0, 1.0), (1.7, 1.03), (1.2, 1.062), (0.6, 1.086), (0.2, 1.086), (-1.0, 1.105), (-1.5, 1.10),
                  (-2.05, 1.062)])
    bulge = lambda x: 0.032 * (1 - smoothstep(0.27, 0.36, np.abs(x)))
    bt = pchip([(2.0, 0.0), (1.8, 0.35), (1.35, 0.9), (0.9, 1.0), (0.5, 1.0), (0.3, 0.0), (-2.0, 0.0)])
    cap = np.zeros((nx + 1, ny + 1, 3))
    for j in range(ny + 1):
        e = last[nx + j]
        t = j / ny
        for i, u in enumerate(fx):
            y = e[1] + lerp(last[i][1], last[nx + ny + nx - i][1], t) - lerp(last[nx][1], last[nx + ny][1], t)
            x = e[0] * u
            cap[i, j] = (x, y, lerp(zmid(y), e[2], u ** 2.2) + bulge(x) * bt(y))
    cr = [("ring", 1, 0.7), ("ring", 4, 0.4), ("ring", 6, 0.5), ("col", nx, 0.25), ("col", nx + ny, 0.3)]
    return ringcap(rings, nx, ny, cap, cr)


def house_cage():
    fx = [0, 0.3, 0.58, 0.8, 0.93, 1.0]
    nx = len(fx) - 1
    base_y = [0.42, 0.32, 0.18, 0.02, -0.15, -0.32, -0.48, -0.64, -0.80, -0.96, -1.12, -1.28, -1.44, -1.6, -1.72]
    top_y = [-0.03, -0.08, -0.15, -0.24, -0.34, -0.45, -0.56, -0.68, -0.82, -0.97, -1.12, -1.28, -1.44, -1.6, -1.72]
    ny = len(base_y) - 1
    bx = pchip([(0.4, 0.70), (0.1, 0.722), (-0.4, 0.728), (-0.9, 0.722), (-1.4, 0.69), (-1.72, 0.66)])
    tx = pchip([(-0.03, 0.505), (-0.3, 0.534), (-0.6, 0.54), (-1.0, 0.545), (-1.72, 0.56)])
    tz = pchip([(-0.03, 1.372), (-0.2, 1.386), (-0.5, 1.383), (-0.75, 1.348), (-1.0, 1.280), (-1.35, 1.162), (-1.72, 1.025)])
    bz = 1.0
    rings = []
    for q, bul in ((0.0, 0.0), (0.35, 0.018), (0.7, 0.020), (0.95, 0.007), (1.0, -0.018)):
        side = np.array([(lerp(bx(a), tx(b), q) + bul, lerp(a, b, q), lerp(bz, tz(b), q) + (0.006 if q == 1 else 0))
                         for a, b in zip(base_y, top_y)])
        c0, c1 = side[0], side[-1]
        yf, zf, yr = lerp(0.64, 0.055, q), lerp(1.0, 1.398, q), -1.76
        fr = [(c0[0] * u, c0[1] + (yf - c0[1]) * (1 - u ** 2.2), lerp(zf, c0[2], u ** 2)) for u in fx[:-1]]
        rr = [(c1[0] * u, c1[1] + (yr - c1[1]) * (1 - u ** 2), c1[2] + (1 - u ** 2) * 0.02 * q) for u in fx[:-1]]
        rings.append(np.vstack([fr, side, rr[::-1]]))
    last = rings[-1]
    mid = pchip([(0.055, 1.398), (-0.15, 1.419), (-0.45, 1.420), (-0.75, 1.380), (-1.0, 1.310), (-1.35, 1.188), (-1.76, 1.035)])
    cap = np.zeros((nx + 1, ny + 1, 3))
    for j in range(ny + 1):
        e = last[nx + j]
        for i, u in enumerate(fx):
            y = (e[1] + (last[i][1] - last[nx][1]) * (1 - j / ny) ** 2
                 + (last[nx + ny + nx - i][1] - last[nx + ny][1]) * (j / ny) ** 3)
            cap[i, j] = (e[0] * u, y, lerp(mid(y), e[2], u ** 2.4))
    return ringcap(rings, nx, ny, cap, [("ring", 4, 0.35), ("col", nx, 0.35)])


def scoop():
    """Shaker intake: open mouth, blended tail."""
    secs = []
    for y, w, h, z in ((1.50, 0.325, 0.108, 0), (1.44, 0.345, 0.118, 0), (1.25, 0.36, 0.122, 0), (1.02, 0.345, 0.112, 0),
                       (0.82, 0.30, 0.080, 0), (0.70, 0.24, 0.030, 0)):
        a = w / 2
        r = [(-a - 0.02, -0.01), (-a, 0.012), (-a * 0.985, h * 0.55), (-a * 0.90, h * 0.86), (-a * 0.66, h * 0.985), (0, h * 1.02)]
        r = r + [(-x, zz) for x, zz in r[:-1][::-1]]
        lean = 0.05 if y > 1.45 else (0.02 if y > 1.4 else 0)
        secs.append([(x, y + lean * (zz / h), zz) for x, zz in r])
    n = len(secs[0])
    v = [p for s in secs for p in s]
    f = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(secs) - 1) for j in range(n - 1)]
    g = Geo(v, f, "paint", 60)
    if g.normals()[0][5][2] < 0:
        g.f = [q[::-1] for q in g.f]
    g = subd(g, 1)
    g = thicken(g, 0.014, "trim")
    # turn the mouth lip to paint and round it
    g = join(g, box(0.012, 0.05, 0.10, 0.003, 1, "metal").move(0, 1.485, 0.05))
    # mesh in the mouth
    for z in (0.028, 0.052, 0.076):
        g = join(g, box(0.31, 0.006, 0.005, 0, mat="metal").move(0, 1.44, z))
    for x in np.linspace(-0.13, 0.13, 8):
        g = join(g, box(0.005, 0.006, 0.10, 0, mat="metal").move(x, 1.437, 0.05))
    return g


def bumper(pts, z, h=0.092, r=0.09, mat="chrome"):
    p = np.array(pts, float)
    p = np.vstack([p, p[::-1][1:] * (-1, 1)])
    rs = [0.0] + [r] * (len(pts) - 2) + [2.0] + [r] * (len(pts) - 2) + [0.0]
    path = fillet(p, rs, 5)
    a = h / 2
    prof = [(-0.014, -a * 0.86), (0.006, -a), (0.020, -a * 0.82), (0.030, -a * 0.4), (0.033, 0), (0.030, a * 0.4), (0.020, a * 0.82),
            (0.006, a), (-0.014, a * 0.86), (-0.004, 0)]
    if p[0][1] < 0:
        prof = [(-x, zz) for x, zz in prof]
    return sweep([(x, y, z) for x, y in path], prof, mat=mat, ang=50, wear=0.7)


def number_plate(txt, at, d):
    pl = join(plate(rrect(0.30, 0.135, 0.012, 2), 0.008, 0.002, mat="accent"),
              text(txt, 0.074 if len(txt) < 7 else 0.059, 0.004, "trim", 2, 0.0012).move(z=0.008),
              [rivet(0.007, "chrome", 6).move(x, 0.052, 0.008) for x in (-0.1, 0.1)])
    return place(pl, at, d, (0, 0, 1))


def shell_and_trim():
    flare = flare_fn([(AF, 0.45, 0.475, 0.022, 0.075), (AR, 0.455, 0.485, 0.030, 0.085)])
    body = shell(*lower_cage(), warp=flare)
    house = shell(*house_cage())
    bref, href = body.ref, house.ref
    P = []  # right-hand parts, mirrored later
    C = []  # centre and one-off parts

    # door armour is taken off the untouched surface
    arm = fillet([(0.44, 0.985), (-0.36, 0.985), (-0.40, 0.90), (-0.30, 0.60), (-0.20, 0.565), (0.36, 0.565), (0.47, 0.66)], 0.03, 2, closed=True)
    pl, _ = body.patch(lambda p: sd_poly(p[:, 1:3], arm), lambda c, n: n[0] > 0.3, 0.012, "metal", 0.004)
    P.append(pl)
    for y, z in ((0.39, 0.955), (0.04, 0.955), (-0.32, 0.955), (-0.355, 0.88), (-0.26, 0.62), (0.05, 0.595), (0.33, 0.595), (0.43, 0.68)):
        q, n = on_shell(bref, y, z, 1, 0.012)
        P.append(place(hexbolt(0.014, None, "metal", False), q, n, spin=y * 500))

    for y, z, r in ((AF, 0.45, 0.475), (AR, 0.455, 0.485)):
        cut_arch(body, y, z, r, 1.0)

    belt = seat_house(body, house)
    P.append(belt.strip(flat_strip(0.018, 0.008), "chrome", wear=0.5))
    glass = []
    roofline = catmull([(0.005, 1.320), (-0.18, 1.338), (-0.40, 1.334), (-0.62, 1.297), (-0.82, 1.226), (-0.985, 1.146)], 3)
    side = np.vstack([roofline, [(-0.955, 1.110), (0.290, 1.076)]])
    side = fillet(side, [0.035] + [0.0] * (len(roofline) - 2) + [0.02, 0.03, 0.03], 4, closed=True)
    wind = fillet([(-0.610, 1.098), (0.610, 1.098), (0.460, 1.360), (-0.460, 1.360)], 0.05, 5, closed=True)
    back = fillet([(-0.435, -0.62), (-0.465, -1.38), (0.465, -1.38), (0.435, -0.62)], 0.06, 5, closed=True)
    for fn, wh in (
        (lambda p: sd_poly(p[:, 1:3], side), lambda c, n: n[0] > 0.3),
        (lambda p: sd_poly(p[:, [0, 2]], wind), lambda c, n: n[1] > 0.35 and c[1] > -0.1),
        (lambda p: sd_poly(p[:, :2], back), lambda c, n: n[2] > 0.6 and c[1] < -0.3),
    ):
        g, ch = window(house, fn, wh, reveal=0.036)
        glass.append(g)
        for c in ch:
            P.append(c.strip([(a - 0.003, b) for a, b in bead(0.02, 0.009)], "chrome", wear=0.5))
    # quarter light divider and drip rail
    p, n = href.path([(lerp(-0.485, -0.515, t), lerp(1.085, 1.330, t)) for t in np.linspace(0, 1, 5)], "side")
    P.append(moulding(p - n * 0.006, n, flat_strip(0.026, 0.012), mat="chrome", wear=0.4))
    rail = catmull([(0.0, 1.352), (-0.18, 1.365), (-0.42, 1.360), (-0.64, 1.322), (-0.85, 1.247), (-0.99, 1.178), (-1.035, 1.130), (-1.03, 1.088)], 2)
    P.append(line_on(href, rail, "side", flat_strip(0.014, 0.016), "chrome"))

    # shut lines
    door = fillet([(0.50, 1.3), (0.550, 0.515), (-0.60, 0.515), (-0.66, 1.3)], [0.0, 0.06, 0.09, 0.0], 5, closed=True)
    body.groove(lambda p: sd_poly(p[:, 1:3], door), where=lambda c, n: n[0] > 0.25 and c[2] < 1.045)
    bon = fillet([(-0.69, 0.60), (0.69, 0.60), (0.655, 1.975), (-0.655, 1.975)], [0.06, 0.06, 0.05, 0.05], 5, closed=True)
    up = lambda c, n: n[2] > 0.6 and c[1] > 0.4
    body.groove(lambda p: sd_poly(p[:, :2], bon), where=up)
    boot = fillet([(-0.60, -1.52), (-0.60, -2.035), (0.60, -2.035), (0.60, -1.52)], [0.05, 0.03, 0.03, 0.05], 5, closed=True)
    body.groove(lambda p: sd_poly(p[:, :2], boot), where=lambda c, n: n[2] > 0.6 and c[1] < -1.3)
    # blacked-out bonnet centre
    ins, _, _ = body.cut(lambda p: sd_poly(p[:, :2], fillet([(-0.33, 0.63), (0.33, 0.63), (0.27, 1.94), (-0.27, 1.94)], 0.05, 4, closed=True)), up)
    body.paint(ins, "trim", wear=0.2)

    # nose: grille recess and lower intake
    front = lambda c, n: n[1] > 0.45 and c[1] > 1.7
    gh = rrect(1.42, 0.200, 0.05, 4) + (0, 0.826)
    fl, ch = recess(body, lambda p: sd_poly(p[:, [0, 2]], gh), front, 0.095)
    P.append(fl)
    P += [c.strip([(a + 0.004, b) for a, b in bead(0.016, 0.008)], "chrome", wear=0.5) for c in ch]
    slot = rrect(0.92, 0.075, 0.03, 3) + (0, 0.535)
    fl, ch = recess(body, lambda p: sd_poly(p[:, [0, 2]], slot), front, 0.06, "trim", "plastic", 0.007, 0.4)
    P.append(fl)

    # tail: lamp panel and a notch for the motor
    rearw = lambda c, n: n[1] < -0.45 and c[1] < -1.7
    th = rrect(1.44, 0.165, 0.035, 3) + (0, 0.905)
    fl, ch = recess(body, lambda p: sd_poly(p[:, [0, 2]], th), rearw, 0.04)
    P.append(fl)
    P += [c.strip([(a + 0.004, b) for a, b in bead(0.015, 0.008)], "chrome", wear=0.5) for c in ch]
    notch = rrect(0.56, 0.46, 0.06, 3) + (0, 0.445)
    ins, _, cv = body.cut(lambda p: sd_poly(p[:, [0, 2]], notch), lambda c, n: c[1] < -1.6 and (n[1] < -0.4 or n[2] < -0.4))
    for c in [c for _, c in body.chains(cv, ins)]:
        body.lip(c, [(0.004, 0.0015), (0.008, 0.007), (0.009, 0.04)], "paint")
    body.remove(ins)

    # -------- applied parts, right-hand side
    on = lambda y, z, off=0.0: on_shell(bref, y, z, 1, off)
    pt, n = on(-0.52, 0.935)
    P.append(place(door_handle(0.14), pt, n, (0, 0, 1)))
    h = bref.top(0.795, 0.36)
    P.append(place(bullet_mirror(1.12), h[0] - (0, 0, 0.004), (0.25, 0, 1), (0, 1, 0)))
    for y, z, w, mat in ((1.86, 0.715, 0.10, "light_front"), (-1.93, 0.86, 0.10, "light_rear")):
        pt, n = on(y, z)
        P.append(place(marker_lamp(w, 0.040, mat), pt, n, (0, 0, 1)))
    for i in range(3):
        y = 0.735 - 0.048 * i
        P.append(line_on(bref, [(y - 0.012 * t, lerp(0.76, 0.90, t)) for t in (0, 0.5, 1)], "side", flat_strip(0.020, 0.005), "trim", 0.001))
    P.append(line_on(bref, [(y, 0.455) for y in np.linspace(0.80, -0.715, 10)], "side", flat_strip(0.030, 0.009), "chrome"))
    # lamps in the grille
    for x in (0.60, 0.445):
        q, n = bref.front(x, 0.826)
        P.append(place(round_lamp(0.066, 0.02, 0.013), q - n * 0.058, (n[0] * 0.5, 1, 0), (0, 0, 1)))
    q, n = bref.front(0.605, 0.535)
    P.append(place(rect_lamp(0.15, 0.05, 0.018, 0.012, 0.008, "light_front"), q - n * 0.004, n, (0, 0, 1)))
    for x in (0.605, 0.455, 0.305):
        q, n = bref.rear(x, 0.905)
        P.append(place(rect_lamp(0.138, 0.105, 0.026, 0.020, 0.010, "light_rear", seg=2), q - n * 0.034, n, (0, 0, 1)))
    # exhausts
    P.append(place(exhaust_tip(0.05, 0.42), (0.50, -2.10, 0.468), (0, -1, 0.0), (0, 0, 1)))

    # -------- centre parts
    for i in range(6):
        C.append(box(0.72, 0.022, 0.008, 0, mat="chrome").move(0, 1.985, 0.752 + 0.0295 * i))
    for x in np.linspace(-0.33, 0.33, 12):
        C.append(box(0.006, 0.03, 0.18, 0, mat="trim").move(x, 1.975, 0.826))
    C.append(place(cyl(0.040, 0.03, 16, 0.004, 2, "chrome"), (0, 1.998, 0.826), (0, 1, 0)))
    C.append(place(text("$", 0.062, 0.008, "trim", 1, 0.001), (0, 2.012, 0.826), (0, 1, 0), (0, 0, 1)))
    C.append(bumper([(0.885, 1.70), (0.878, 1.86), (0.800, 2.080), (0, 2.120)], 0.655))
    C.append(bumper([(0.892, -1.70), (0.885, -1.88), (0.805, -2.085), (0, -2.125)], 0.772, 0.085))
    # chin spoiler
    pth = fillet([(0.835, 1.80, 0.425), (0.785, 1.945, 0.425), (0, 1.975, 0.455), (-0.785, 1.945, 0.425), (-0.835, 1.80, 0.425)], [0, 0.08, 1.5, 0.08, 0], 4)
    m = len(pth)
    sc = [(1, 0.35 + 0.65 * float(smoothstep(0, 0.2, min(i, m - 1 - i) / (m - 1)))) for i in range(m)]
    C.append(sweep(pth, [(-0.03, 0.02), (-0.012, 0.02), (0.020, -0.050), (0.010, -0.054)], mat="trim", scale=sc))
    C.append(number_plate("PAY UP", (0, 2.158, 0.655), (0, 1, 0.05)))
    C.append(number_plate("OVERDUE", (0, -2.068, 0.905), (0, -1, 0.05)))
    # push bar
    for x in (-0.27, 0.27):
        up_ = fillet([(2.05, 0.475), (2.19, 0.475), (2.205, 0.52), (2.205, 0.86), (2.185, 0.905), (2.155, 0.905), (2.162, 0.60), (2.05, 0.545)], 0.02, 2, closed=True)
        C.append(plate(up_, 0.022, 0.004, mat="metal").xf(T(x - 0.011, 0, 0), R("z", 90), R("x", 90)))
        C.append(box(0.036, 0.018, 0.30, 0.005, 1, "rubber").move(x, 2.21, 0.70))
        for z in (0.58, 0.82):
            C.append(hexbolt(0.011, None, "metal", False).xf(T(x, 2.218, z), R("x", -90)))
    for z in (0.875, 0.505):
        C.append(tube([(-0.40, 2.182, z), (0.40, 2.182, z)], 0.019, 9, mat="metal"))
        for x in (-0.27, 0.27):
            C.append(torus(0.021, 0.006, 9, 4, "metal").rot("y", 90).move(x + 0.013 * np.sign(-x), 2.182, z))
    # louvres over the rear glass
    for i in range(6):
        y = -0.70 - 0.118 * i
        pts = [href.top(x, y)[0] + (0, 0, 0.036) for x in np.linspace(-0.44, 0.44, 6)]
        C.append(sweep(pts, [(-0.058, -0.004), (0.056, -0.018), (0.060, -0.010), (-0.054, 0.006)], mat="trim", up=(0, 0, 1), wear=0.7))
    for x in (-0.455, 0.455):
        C.append(line_on(href, [(x, y) for y in np.linspace(-0.63, -1.38, 6)], "top", flat_strip(0.022, 0.034), "trim"))
    # shaker scoop
    z0 = bref.top(0, 1.1)[0][2]
    sl = pchip([(0.70, bref.top(0, 0.70)[0][2] - z0), (1.1, 0.0), (1.5, bref.top(0, 1.5)[0][2] - z0)])
    C.append(scoop().warp(lambda v: v + np.stack([0 * v[:, 0], 0 * v[:, 0], sl(v[:, 1])], 1)).move(0, 0, z0 - 0.004))
    C.append(wiper(href, 0.05, 0.50, 1.112, 1.135))
    C.append(wiper(href, -0.52, -0.07, 1.135, 1.112))
    # ducktail
    xs = np.r_[-0.735, -0.70, -0.62, np.linspace(-0.48, 0.48, 5), 0.62, 0.70, 0.735]
    pts = []
    for x in xs:
        y = -2.03 + 0.050 * (abs(x) / 0.7) ** 3
        pts.append((x, y, bref.top(x, y + 0.02)[0][2] - 0.005))
    e = [(0.25, 0.1), (0.6, 0.5), (0.92, 0.88)] + [(1, 1)] * 5 + [(0.92, 0.88), (0.6, 0.5), (0.25, 0.1)]
    C.append(sweep(pts, [(-0.016, -0.012), (0.120, 0.0), (0.03, 0.020), (-0.024, 0.042), (-0.032, 0.034)], mat="paint", up=(0, 0, 1), scale=e, wear=0.7))

    g = [close_shell(body, 0.03, 0.26), close_shell(house, 0.032, 0.35)]
    g.append(both(join(glass)).weld())
    return join(g), both(join(P)), join(C), bref, href


def hardware(bref, href):
    """RC posts, gun mounts and the tow gear."""
    g = []
    for x, y, sp in ((0.50, 1.74, 25), (0.52, -1.80, 160)):
        h = bref.top(x, y)[0]
        for s in (1, -1):
            g.append(bodypost(-0.45, 0.0, 0.022, 0.13, spin=sp if s > 0 else 180 - sp).move(s * x, y, h[2]))
    roof = 1.468
    g.append(gun_plate(0.50, 0.54, 0.016, hole=0.05, drop=lambda x, y: roof - 0.016 - href.top(x, y - 0.30)[0][2]).move(0, -0.30, roof))
    # deck rack
    zr = 1.19
    g.append(gun_plate(0.62, 0.40, 0.016, hole=0.06, drop=lambda x, y: zr - 0.016 - bref.top(x, y - 1.77)[0][2]).move(0, -1.77, zr))
    for s in (1, -1):
        g.append(rod((s * 0.27, -1.62, zr - 0.02), (s * 0.27, -1.47, bref.top(0.27, -1.47)[0][2]), 0.013, 6))
    # side shelves on the door armour
    sh = 1.0
    br = side_bracket(0.40, 0.26, 0.30, 0.016).move(0.852, 0.03, sh)
    g += [br, br.mirror()]
    h = bref.top(0.735, -1.56)[0]
    g.append(place(aerial_mount(0.9), h - (0, 0, 0.003), (0.12, 0, 1)))
    # tow chain slung under the rear bumper
    hook = [(0.40, -2.135, 0.735), (0.33, -2.150, 0.665), (0.22, -2.155, 0.625), (0.08, -2.155, 0.625), (-0.05, -2.150, 0.665), (-0.12, -2.135, 0.735)]
    g.append(chain(catmull(hook, 5), 0.075, 0.0115, "metal", 6, 4))
    mounts = {
        "mount_roof": (0, -0.30, roof), "mount_left": (-1.00, 0.03, sh), "mount_right": (1.00, 0.03, sh),
        "mount_rear": (0, -1.77, zr), "exhaust_l": (-0.50, -2.10, 0.468), "exhaust_r": (0.50, -2.10, 0.468),
        "antenna": tuple(h + np.array((0.014, 0, 0.113))), "headlight_l": (-0.52, 2.0, 0.826), "headlight_r": (0.52, 2.0, 0.826),
    }
    return join(g), mounts


def wheel(w, side):
    c = Carcass(RT, w, 0.232, 0.034)
    g = join(c.skin(32), tread_chevron(c, 14, 0.034, 0.062, sweep_=0.11 * w / 0.36), rim_mag(0.232, w / 2, w / 2 * 0.42))
    t = c.d[5] * 1.01
    tx = join([ring_text("DEAD GRIP", c, t, 0.058, 0.005, "accent", a) for a in (90, 270)])
    return join(lay(g, side), tx.rot("y", 90 * side))


def main():
    k.reset()
    quick = "--quick" in sys.argv
    skin, side, mid, bref, href = shell_and_trim()
    hard, mounts = hardware(bref, href)
    wf, wr = 0.36, 0.42
    gear = running_gear(dict(af=AF, ar=AR, xf=XF, xr=XR + 0.02, zw=RT, tyre_w=0.36, z0=0.262, zt=0.90, ztr=0.93, half=0.36))
    motor = motor_can(0.085, 0.24).xf(T(0, -1.93, 0.545), R("z", 90))
    inside = cabin(dict(half=0.66, y0=0.50, y1=-0.80, floor=0.60, belt=1.02, seats=[(-0.32, -0.28), (0.32, -0.28)], wheel_x=-0.32,
                        dash_y=0.30))
    inside = join(inside, shelf([(-0.60, -1.62), (0.60, -1.62), (0.66, -0.79), (-0.66, -0.79)], 1.02))
    body = join(skin, side, mid, hard, gear, motor, inside)
    for n, q in (("skin", skin), ("side", side), ("mid", mid), ("hard", hard), ("gear", gear), ("motor", motor), ("cabin", inside)):
        print("  %-6s %6d" % (n, q.tris()))
    wh = {}
    for n, x, y, s in (("wheel_fl", -XF, AF, -1), ("wheel_fr", XF, AF, 1), ("wheel_rl", -XR - 0.02, AR, -1), ("wheel_rr", XR + 0.02, AR, 1)):
        wh[n] = (wheel(wf if y > 0 else wr, s), (x, y, RT))
    write_car("repo", body, wh, mounts, RT, ao_rays=16 if quick else 48, fit=4.2)


if __name__ == "__main__":
    main()
