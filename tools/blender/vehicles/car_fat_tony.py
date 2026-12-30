"""Fat Tony: lifted 1970s pickup on monster tyres."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as k  # noqa: E402
from carparts import *  # noqa: E402,F403
from kit import *  # noqa: E402,F403

AF, AR = 1.30, -1.26
RT = 0.68
XF, XR = 0.975, 0.975
ARCH = 0.725
INS = [(0.12, 0.0), (0.045, 0.005), (0.016, 0.08)]


def body_rings(ys, W, rows, yf, yr, fx, bow_f=2.6, bow_r=8.0, zf_low=0.0):
    """Boxy half body. rows: (inset, z, front offset, rear offset)."""
    rings = []
    for ins, z, df, dr in rows:
        side = np.stack([W(ys) - ins, ys, np.full(len(ys), z)], 1)
        c0, c1 = side[0].copy(), side[-1].copy()
        fr = [(c0[0] * u, c0[1] + (yf + df - c0[1]) * (1 - u ** bow_f), z) for u in fx[:-1]]
        rr = [(c1[0] * u, c1[1] + (yr + dr - c1[1]) * (1 - u ** bow_r), z) for u in fx[:-1]]
        rings.append(np.vstack([fr, side, rr[::-1]]))
    return rings


def flat_cap(last, nx, ny, fx, zmid, pw=2.4):
    cap = np.zeros((nx + 1, ny + 1, 3))
    for j in range(ny + 1):
        e = last[nx + j]
        t = j / ny
        for i, u in enumerate(fx):
            y = e[1] + lerp(last[i][1] - last[nx][1], last[nx + ny + nx - i][1] - last[nx + ny][1], t)
            cap[i, j] = (e[0] * u, y, lerp(zmid(y), e[2], u ** pw))
    return cap


def cab_cage():
    W = pchip([(1.95, 0.80), (1.7, 0.838), (1.3, 0.853), (0.6, 0.86), (-0.56, 0.86)])
    fx = [0, 0.28, 0.56, 0.80, 0.94, 1.0]
    ys = np.array([1.885, 1.75, 1.52, 1.28, 1.04, 0.82, 0.60, 0.32, 0.02, -0.28, -0.48, -0.548])
    rows = [(0.12, 1.00, -0.06, 0.03), (0.045, 1.005, -0.02, 0.006), (0.016, 1.07, 0.0, 0.0), (0.004, 1.26, 0.010, 0.0), (0.0, 1.425, 0.014, 0.0),
            (0.018, 1.452, 0.014, 0.0), (0.036, 1.615, -0.002, 0.002), (0.090, 1.660, -0.060, 0.02)]
    rings = body_rings(ys, W, rows, 1.935, -0.562, fx)
    zmid = pchip([(1.88, 1.672), (1.5, 1.695), (0.9, 1.705), (0.6, 1.705), (-0.55, 1.690)])
    nx, ny = len(fx) - 1, len(ys) - 1
    cap = flat_cap(rings[-1], nx, ny, fx, zmid)
    cr = [("ring", 1, 0.6), ("ring", 4, 0.75), ("ring", 5, 0.75), ("ring", 6, 0.35), ("col", nx, 0.3), ("col", nx + ny, 0.8)]
    return ringcap(rings, nx, ny, cap, cr)


def bed_cage():
    W = pchip([(-0.58, 0.86), (-1.5, 0.86), (-1.98, 0.848)])
    fx = [0, 0.30, 0.58, 0.80, 0.93, 1.0]
    ys = np.array([-0.602, -0.72, -0.96, -1.26, -1.56, -1.78, -1.90, -1.955])
    rows = [(0.12, 1.10, -0.03, 0.03), (0.045, 1.105, -0.005, 0.006), (0.016, 1.16, 0.0, 0.0), (0.004, 1.28, 0.0, 0.0), (0.0, 1.425, 0.0, 0.0),
            (0.018, 1.452, 0.0, 0.0), (0.030, 1.620, 0.0, 0.0), (0.050, 1.655, -0.012, 0.012), (0.100, 1.662, -0.05, 0.05)]
    rings = body_rings(ys, W, rows, -0.592, -1.972, fx, 8.0, 5.0)
    nx, ny = len(fx) - 1, len(ys) - 1
    cap = flat_cap(rings[-1], nx, ny, fx, lambda y: 1.664)
    cr = [("ring", 1, 0.6), ("ring", 4, 0.75), ("ring", 5, 0.75), ("ring", 7, 0.3), ("col", nx, 0.85), ("col", nx + ny, 0.5)]
    return ringcap(rings, nx, ny, cap, cr)


def house_cage():
    fx = [0, 0.32, 0.6, 0.82, 0.94, 1.0]
    nx = len(fx) - 1
    base_y = [0.545, 0.44, 0.30, 0.14, -0.02, -0.18, -0.32, -0.42, -0.490]
    top_y = [0.255, 0.20, 0.12, 0.02, -0.08, -0.20, -0.31, -0.40, -0.462]
    ny = len(base_y) - 1
    bx, tx = 0.795, 0.655
    tz = pchip([(0.26, 2.072), (0.1, 2.090), (-0.2, 2.094), (-0.46, 2.080)])
    bz = 1.64
    rings = []
    for q, bul in ((0.0, 0.0), (0.33, 0.016), (0.68, 0.018), (0.93, 0.010), (1.0, -0.016)):
        side = np.array([(lerp(bx, tx, q) + bul, lerp(a, b, q), lerp(bz, tz(b), q) + (0.006 if q == 1 else 0)) for a, b in zip(base_y, top_y)])
        c0, c1 = side[0], side[-1]
        yf, zf, yr = lerp(0.69, 0.335, q), lerp(bz, 2.092, q), lerp(-0.528, -0.492, q)
        fr = [(c0[0] * u, c0[1] + (yf - c0[1]) * (1 - u ** 2.4), lerp(zf, c0[2], u ** 2)) for u in fx[:-1]]
        rr = [(c1[0] * u, c1[1] + (yr - c1[1]) * (1 - u ** 3), c1[2] + (1 - u ** 2) * 0.012 * q) for u in fx[:-1]]
        rings.append(np.vstack([fr, side, rr[::-1]]))
    last = rings[-1]
    mid = pchip([(0.335, 2.092), (0.18, 2.118), (-0.05, 2.128), (-0.3, 2.122), (-0.492, 2.092)])
    cap = np.zeros((nx + 1, ny + 1, 3))
    for j in range(ny + 1):
        e = last[nx + j]
        for i, u in enumerate(fx):
            y = (e[1] + (last[i][1] - last[nx][1]) * (1 - j / ny) ** 2 + (last[nx + ny + nx - i][1] - last[nx + ny][1]) * (j / ny) ** 2)
            cap[i, j] = (e[0] * u, y, lerp(mid(y), e[2], u ** 2.6))
    return ringcap(rings, nx, ny, cap, [("ring", 4, 0.35), ("col", nx, 0.35), ("col", nx + ny, 0.55)])


def flare_strip(c):
    """Bolt-on wheel arch extension."""
    return c.strip([(0.014, -0.012), (0.014, 0.050), (0.004, 0.060), (-0.006, 0.054), (-0.048, 0.012), (-0.055, -0.004)], "plastic", tol=0.004, wear=0.5, ang=50)


def two_tone(body, P, ref, y0, y1, low):
    """Accent band between two chrome mouldings."""
    ins, _, _ = body.cut(lambda p: np.abs(p[:, 2] - 1.272) - 0.150, lambda c, n: n[0] > 0.75)
    body.paint(ins, "accent", wear=0.8)
    P.append(line_on(ref, [(y, 1.438) for y in np.linspace(y0, y1, 12)], "side", flat_strip(0.026, 0.009), "chrome"))
    for a, b in low:
        P.append(line_on(ref, [(y, 1.122) for y in np.linspace(a, b, 6)], "side", flat_strip(0.022, 0.008), "chrome"))


def shell_and_trim():
    cab = shell(*cab_cage())
    bed = shell(*bed_cage())
    house = shell(*house_cage())
    cr, br, hr = cab.ref, bed.ref, house.ref
    P, C = [], []
    # door armour from the untouched surface
    arm = fillet([(0.44, 1.60), (-0.215, 1.60), (-0.265, 1.535), (-0.405, 1.515), (-0.36, 1.21), (-0.26, 1.16), (0.36, 1.16), (0.47, 1.26)], 0.03, 2, closed=True)
    pl, _ = cab.patch(lambda p: sd_poly(p[:, 1:3], arm), lambda c, n: n[0] > 0.3, 0.014, "metal", 0.005)
    P.append(pl)
    for y, z in ((0.39, 1.565), (0.04, 1.565), (-0.175, 1.565), (-0.365, 1.485), (-0.32, 1.23), (0.05, 1.19), (0.33, 1.19), (0.43, 1.29)):
        q, n = on_shell(cr, y, z, 1, 0.014)
        P.append(place(hexbolt(0.016, None, "metal", False), q, n, spin=y * 500))

    for s, y in ((cab, AF), (bed, AR)):
        for c in cut_arch(s, y, RT, ARCH, 1.60, xmin=0.4, loops=(0.07,)):
            for q in c.split(lambda p, z=1.065 if y > 0 else 1.155: p[2] > z and p[0] > 0.70):
                P.append(flare_strip(q))
    for y in (AF, AR):
        for a in np.linspace(42, 138, 7):
            q = np.array((y + (ARCH + 0.032) * math.cos(rad(a)), RT + (ARCH + 0.032) * math.sin(rad(a))))
            h = (cr if y > 0 else br).side(*q)
            if h is not None and q[1] > 1.12:
                P.append(place(k.bolt(0.013, 0.010), h[0] + h[1] * 0.020, h[1]))

    belt = seat_house(cab, house)
    P.append(belt.strip(flat_strip(0.018, 0.008), "trim", wear=0.4))
    side = fillet([(0.262, 2.020), (-0.352, 2.020), (-0.372, 1.705), (0.478, 1.705)], [0.045, 0.05, 0.03, 0.03], 4, closed=True)
    wind = fillet([(-0.700, 1.718), (0.700, 1.718), (0.585, 2.035), (-0.585, 2.035)], 0.055, 5, closed=True)
    back = fillet([(-0.52, 1.760), (0.52, 1.760), (0.475, 2.015), (-0.475, 2.015)], 0.05, 4, closed=True)
    glass = []
    for fn, wh in (
        (lambda p: sd_poly(p[:, 1:3], side), lambda c, n: n[0] > 0.3),
        (lambda p: sd_poly(p[:, [0, 2]], wind), lambda c, n: n[1] > 0.3 and c[1] > 0.0),
        (lambda p: sd_poly(p[:, [0, 2]], back), lambda c, n: n[1] < -0.3 and c[1] < -0.3),
    ):
        g, ch = window(house, fn, wh, reveal=0.036)
        glass.append(g)
        for c in ch:
            P.append(c.strip([(a - 0.003, b) for a, b in bead(0.022, 0.009)], "chrome", wear=0.5))
    p, n = hr.path([(lerp(0.290, 0.175, t), lerp(1.712, 2.016, t)) for t in np.linspace(0, 1, 5)], "side")
    P.append(moulding(p - n * 0.006, n, flat_strip(0.024, 0.012), mat="chrome", wear=0.4))
    rail = catmull([(0.300, 2.030), (0.20, 2.056), (-0.05, 2.064), (-0.32, 2.060), (-0.43, 2.048)], 2)
    P.append(line_on(hr, rail, "side", flat_strip(0.016, 0.020), "paint"))

    # shut lines
    door = fillet([(0.535, 1.9), (0.560, 1.085), (-0.44, 1.085), (-0.445, 1.9)], [0.0, 0.05, 0.05, 0.0], 5, closed=True)
    cab.groove(lambda p: sd_poly(p[:, 1:3], door), where=lambda c, n: n[0] > 0.25 and c[2] < 1.652)
    bon = fillet([(-0.70, 0.72), (0.70, 0.72), (0.70, 1.862), (-0.70, 1.862)], [0.05, 0.05, 0.04, 0.04], 4, closed=True)
    up = lambda c, n: n[2] > 0.6 and c[1] > 0.6
    cab.groove(lambda p: sd_poly(p[:, :2], bon), where=up)
    two_tone(cab, P, cr, 1.86, -0.552, [(0.705, -0.552)])
    two_tone(bed, P, br, -0.60, -1.948, [(-1.850, -1.948)])

    # grille
    front = lambda c, n: n[1] > 0.45 and c[1] > 1.6
    gh = rrect(1.46, 0.225, 0.045, 4) + (0, 1.505)
    fl, ch = recess(cab, lambda p: sd_poly(p[:, [0, 2]], gh), front, 0.085, floor="plastic", along=(0, 1, 0))
    P.append(fl)
    P += [c.strip([(a + 0.004, b) for a, b in bead(0.026, 0.013)], "chrome", wear=0.5) for c in ch]
    slot = rrect(0.90, 0.085, 0.03, 3) + (0, 1.235)
    fl, ch = recess(cab, lambda p: sd_poly(p[:, [0, 2]], slot), front, 0.05, "trim", "plastic", 0.007, 0.4, (0, 1, 0))
    P.append(fl)

    # the bed: open top with deep walls, floor, wheel tubs
    top = fillet([(-0.765, -0.665), (0.765, -0.665), (0.765, -1.905), (-0.765, -1.905)], 0.035, 3, closed=True)
    ins, _, cv = bed.cut(lambda p: sd_poly(p[:, :2], top), lambda c, n: n[2] > 0.7 and c[2] > 1.6)
    ch = [c for _, c in bed.chains(cv, ins)]
    bed.remove(ins)
    zfl = 1.235
    for c in ch:
        bed.lip(c, [(0.004, 0.0015), (0.009, 0.008), (0.010, 0.03)], "paint")
    ot = inset2(ccw(top), 0.010)
    m = len(ot)
    C.append(Geo([(x, y, z) for z in (1.636, 1.45, zfl) for x, y in ot],
                 [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(2) for j in range(m)], "paint", 60, 0.0))
    C.append(plate(rrect(1.52, 1.235, 0.03, 2) + (0, -1.285), 0.014, 0, mat="paint").move(z=zfl - 0.012))
    for i in range(9):
        x = -0.60 + 0.15 * i
        ribs = [(-0.034, 0), (0.034, 0), (0.024, 0.012), (-0.024, 0.012)]
        if abs(x) < 0.5:
            C.append(sweep([(x, -0.69, zfl), (x, -1.88, zfl)], ribs, mat="paint", caps=False, wear=1.0))
        else:
            C.append(sweep([(x, -0.69, zfl), (x, -0.775, zfl)], ribs, mat="paint", wear=1.0))
            C.append(sweep([(x, -1.745, zfl), (x, -1.88, zfl)], ribs, mat="paint", wear=1.0))
    r = ARCH + 0.015
    a0 = math.asin((zfl - 0.02 - RT) / r)
    arc = [(AR + r * math.cos(a), RT + r * math.sin(a)) for a in np.linspace(a0, PI - a0, 13)]
    tub = plate(arc, 0.268, 0.014, seg=2, mat="paint").xf(R("z", 90), R("x", 90))
    P.append(tub.move(0.500, 0, 0))

    # tailgate
    rearw = lambda c, n: n[1] < -0.6 and c[1] < -1.8
    gate = fillet([(-0.695, 1.205), (0.695, 1.205), (0.695, 1.8), (-0.695, 1.8)], [0.03, 0.03, 0, 0], 3, closed=True)
    bed.groove(lambda p: sd_poly(p[:, [0, 2]], gate), where=lambda c, n: c[1] < -1.8 and (n[1] < -0.4 or c[2] > 1.63))
    pr, _ = bed.patch(lambda p: sd_poly(p[:, [0, 2]], rrect(1.24, 0.27, 0.03, 3) + (0, 1.415)), rearw, 0.008, "accent", 0.006, wear=0.6)
    P.append(pr)
    q, n = br.rear(0, 1.415)
    C.append(place(text("TONY", 0.27, 0.012, "paint", 4, 0.012).filter(lambda c, m: m[2] > -0.5).wear(-1), q + n * 0.008, n, (0, 0, 1)))
    q, n = br.rear(0, 1.595)
    C.append(place(join(plate(rrect(0.17, 0.05, 0.015, 2), 0.012, 0.004, mat="chrome"), box(0.11, 0.012, 0.012, 0.003, 1, "trim").move(0, -0.004, 0.014)), q, n, (0, 0, 1)))

    # ---- applied parts
    q, n = on_shell(cr, -0.345, 1.578, 1, 0.0)
    P.append(place(door_handle(0.13), q, n, (0, 0, 1)))
    P.append(truck_mirror().move(*(hr.side(0.40, 1.80)[0] - (0.010, 0.03, 0.0))))
    for ref, y, z, w, mat in ((cr, 1.76, 1.545, 0.10, "light_front"), (br, -1.86, 1.545, 0.10, "light_rear")):
        q, n = ref.side(y, z)
        P.append(place(marker_lamp(w, 0.042, mat), q, n, (0, 0, 1)))
    q, n = br.side(-0.735, 1.545)
    C.append(place(lathe([(0.045, 0), (0.043, 0.012), (0.036, 0.018), (0, 0.020)], 14, "chrome", caps=(False, False)), q * (-1, 1, 1), n * (-1, 1, 1)))
    # headlamps with stone guards, indicators, tail lamps
    q, n = cr.front(0.585, 1.505)
    P.append(place(join(round_lamp(0.083, 0.024, 0.015, n=24, guard=True), plate(rrect(0.235, 0.205, 0.02, 2), 0.012, 0.004, mat="chrome").move(z=-0.034)), q - n * 0.040, (n[0] * 0.4, 1, 0), (0, 0, 1)))
    q, n = cr.front(0.60, 1.235)
    P.append(place(rect_lamp(0.19, 0.075, 0.018, 0.014, 0.009, "light_front", seg=2), q - n * 0.004, n, (0, 0, 1)))
    q, n = br.rear(0.770, 1.375)
    P.append(place(rect_lamp(0.088, 0.27, 0.030, 0.014, 0.010, "light_rear", seg=2), q - n * 0.002, n, (0, 0, 1)))
    q2, n2 = br.rear(0.770, 1.292)
    P.append(place(rect_lamp(0.066, 0.070, 0.010, 0.008, 0.006, "light_front", seg=1), q2 + n2 * 0.0245, n2, (0, 0, 1)))

    # grille bars
    for i in range(6):
        C.append(box(0.93, 0.020, 0.009, 0, mat="chrome").move(0, 1.912, 1.414 + 0.0365 * i))
    for x in np.linspace(-0.44, 0.44, 13):
        C.append(box(0.008, 0.028, 0.205, 0, mat="chrome" if abs(x) < 0.01 else "trim").move(x, 1.902, 1.505))
    for x in (-0.462, 0.462):
        C.append(box(0.014, 0.05, 0.215, 0.003, 1, "chrome").move(x, 1.905, 1.505))
    # wipers
    C.append(wiper(hr, 0.03, 0.46, 1.732, 1.752))
    C.append(wiper(hr, -0.46, -0.03, 1.752, 1.732))
    # cowl vent
    for i in range(7):
        q = cr.top(-0.45 + 0.15 * i, 0.725 - 0.04)
        if q is not None:
            C.append(place(box(0.10, 0.012, 0.004, 0, mat="trim"), q[0] + q[1] * 0.001, q[1], (0, 1, 0)))

    g = [close_shell(cab, 0.028, 0.16), close_shell(bed, 0.028, 0.18), close_shell(house, 0.030, 0.25), both(join(glass)).weld()]
    return join(g), both(join(P)), join(C), cr, br, hr


def bull_bar():
    g = []
    r = 0.036
    g.append(hoop([(0.36, 1.86, 0.985), (0.40, 2.150, 0.985), (0.40, 2.165, 1.60)], r, 0.12, 10, "metal", 4))
    wing = pipe([(0.40, 2.150, 1.045), (0.765, 2.035, 1.075), (0.775, 2.025, 1.565), (0.40, 2.165, 1.590)], 0.028, 0.11, 8, "metal", 4)
    g += [wing, wing.mirror()]
    for z in (1.21, 1.40):
        g.append(pipe([(-0.40, 2.158, z), (0.40, 2.158, z)], 0.026, n=10, mat="metal"))
        w = pipe([(0.40, 2.155, z), (0.770, 2.030, z)], 0.020, n=8, mat="metal")
        g += [w, w.mirror()]
    for x in (-0.14, 0.14):
        g.append(pipe([(x, 2.158, 1.0), (x, 2.165, 1.60)], 0.024, n=10, mat="metal"))
    # mounting plates to the frame
    for s in (1, -1):
        g.append(plate([(1.80, 0.93), (2.17, 0.93), (2.19, 1.00), (2.17, 1.12), (2.08, 1.12), (1.98, 1.03), (1.80, 1.03)], 0.02, 0.004, mat="metal")
                 .xf(T(s * 0.40 - 0.01, 0, 0), R("z", 90), R("x", 90)))
    # skid plate and winch
    sk = sweep(fillet([(0, 2.165, 1.02), (0, 2.10, 0.90), (0, 1.86, 0.86)], 0.05, 3), [(-0.36, 0), (0.36, 0), (0.36, 0.014), (-0.36, 0.014)], mat="metal")
    g.append(sk)
    g.append(lathe([(0.074 + 0.012 * (i % 2), -0.18 + 0.36 * i / 16) for i in range(17)], 11, "metal", caps=(False, False), ang=80, wear=0.5).rot("y", 90).move(0, 2.03, 1.065))
    for s in (1, -1):
        g.append(cyl(0.10, 0.03, 18, 0.006, mat="plastic").rot("y", 90).move(s * 0.21, 2.03, 1.065))
        g.append(cyl(0.078, 0.10, 16, 0.012, mat="plastic").rot("y", 90).move(s * 0.275, 2.03, 1.065))
    # hook and shackles
    g.append(k.chain([(0.02, 2.095, 1.075), (0.02, 2.215, 1.055), (0.02, 2.222, 0.93)], 0.07, 0.011, "metal", 6, 4))
    for s in (1, -1):
        g.append(shackle(0.036, 0.015).xf(T(s * 0.40, 2.215, 0.965), R("z", 90), R("x", 90)))
    # driving lamps on the top rail
    for s in (1, -1):
        g.append(spot(0.098, 26).move(s * 0.225, 2.150, 1.735))
        g.append(rod((s * 0.225, 2.150, 1.62), (s * 0.225, 2.150, 1.655), 0.020, 8))
    return join(g)


def spot(r, n=18, lite=False):
    """Round driving lamp facing +Y, centred."""
    return join(place(round_lamp(r, 0.026, 0.014, n=n, lite=lite), (0, 0, 0), (0, 1, 0), (0, 0, 1)),
                place(lathe([(0, -0.106), (r * 0.62, -0.088), (r + 0.0155, -0.022), (r + 0.012, -0.018)], n, "plastic", caps=(False, False)), (0, 0, 0), (0, 1, 0)))


def roll_bar(br):
    g = []
    r = 0.036
    z0 = 1.24
    top = 2.185
    y0 = -0.885
    g.append(hoop([(0.625, y0, z0), (0.625, y0, 1.72), (0.555, y0, top)], r, 0.13, 10, "metal", 4))
    b = pipe([(0.572, y0, 2.06), (0.560, -1.80, z0)], 0.030, n=10, mat="metal")
    g += [b, b.mirror()]
    g.append(pipe([(-0.60, y0, 1.90), (0.60, y0, 1.90)], 0.026, n=10, mat="metal"))
    g.append(pipe([(-0.61, y0, 1.30), (0.595, y0, 1.88)], 0.024, n=8, mat="metal"))
    for s in (1, -1):
        for y in (y0, -1.80):
            g.append(plate(rrect(0.14, 0.14, 0.02, 1), 0.012, 0, mat="metal").move(s * (0.625 if y == y0 else 0.560), y, z0 + 0.012))
            for dx in (-0.05, 0.05):
                g.append(k.bolt(0.012).move(s * (0.625 if y == y0 else 0.560) + dx, y + 0.045, z0 + 0.024))
        for x in (0.265, 0.475):
            g.append(spot(0.082, 18, True).move(s * x, y0 + 0.045, top + 0.128))
            g.append(rod((s * x, y0 + 0.02, top + 0.02), (s * x, y0 + 0.02, top + 0.050), 0.018, 8))
    # stacks
    for s in (1, -1):
        x, y = s * 0.700, -0.735
        p = fillet([(x, y, 1.18), (x, y, 2.205), (x + s * 0.03, y - 0.13, 2.300)], 0.12, 6)
        g.append(tube(p, 0.047, 12, mat="chrome", caps=False))
        d = unit(p[-1] - p[-2])
        g.append(place(lathe([(0.047, -0.002), (0.049, 0.003), (0.041, 0.004), (0.040, -0.10), (0, -0.10)], 12, "chrome", caps=(False, False)), p[-1], d))
        # heat shield with slots
        sh = []
        for i in range(7):
            sh.append(lathe([(0.0655, 0), (0.0655, 0.044)], 9, "metal", caps=(False, False), arc=TAU * 0.72, start=(-0.36 if s > 0 else 0.14) * TAU, wear=0.5).move(x, y, 1.72 + 0.059 * i))
        q = join(sh)
        q2 = q.warp(lambda v, x=x, y=y: (v - (x, y, 0)) * (0.965, 0.965, 1) + (x, y, 0))
        q2.f = [t[::-1] for t in q2.f]
        g += [q, q2]
        for a in (-100, -20, 60):
            w = a if s > 0 else 180 - a
            g.append(box(0.006, 0.014, 0.41, 0, mat="metal").move(x + 0.068 * math.cos(rad(w)), y + 0.068 * math.sin(rad(w)), 1.72 + 0.2).xf(np.eye(4)))
        for z in (1.69, 2.155):
            g.append(lathe([(0.046, -0.012), (0.057, -0.010), (0.057, 0.010), (0.046, 0.012)], 14, "metal", caps=(False, False)).move(x, y, z))
    return join(g)


def bed_rack():
    """Cross beams on the bed rails that carry the rear module."""
    g = []
    zr = 1.755
    for y in (-1.22, -1.56):
        g.append(box(1.60, 0.055, 0.050, 0.008, 1, "metal").move(0, y, 1.694))
        for s in (1, -1):
            g.append(box(0.10, 0.085, 0.012, 0, mat="metal").move(s * 0.795, y, 1.672))
            for dy in (-0.028, 0.028):
                g.append(k.bolt(0.013).move(s * 0.826, y + dy, 1.678))
    g.append(gun_plate(0.62, 0.48, 0.018, legs=0.020, hole=0.06).move(0, -1.39, zr))
    return join(g), zr


def chassis():
    g = []
    # ladder frame
    rail = sweep(fillet([(0.36, 1.90, 0.970), (0.36, 0.62, 0.970), (0.36, 0.50, 0.930), (0.36, -0.50, 0.930), (0.36, -0.62, 0.970), (0.36, -1.98, 0.970)], 0.1, 3),
                 [(-0.032, -0.058), (0.032, -0.058), (0.032, 0.058), (-0.032, 0.058)], mat="metal", wear=0.8)
    g += [rail, rail.mirror()]
    for y, z in ((0.58, 0.955), (-0.60, 0.960), (-1.93, 0.970)):
        g.append(rod((-0.34, y, z), (0.34, y, z), 0.036, 12))
    for i in range(6):
        for s in (1, -1):
            g.append(k.bolt(0.012).xf(T(s * 0.392, -0.42 + 0.17 * i, 0.93), R("y", 90 * s)))
    # gearbox, transfer case and skid
    g.append(bevel(box(0.34, 0.60, 0.24, mat="metal"), 0.035, 1).move(0, 0.02, 0.92))
    for i in range(6):
        g.append(box(0.36, 0.014, 0.21, 0, mat="metal").move(0, -0.20 + 0.088 * i, 0.92))
    g.append(sweep(fillet([(0, 0.46, 0.86), (0, 0.30, 0.775), (0, -0.30, 0.775), (0, -0.46, 0.86)], 0.05, 2), [(-0.27, 0), (0.27, 0), (0.27, 0.014), (-0.27, 0.014)], mat="metal"))
    for x in (-0.20, 0.20):
        for y in (-0.24, 0.0, 0.24):
            g.append(k.bolt(0.014).xf(T(x, y, 0.775), R("x", 180)))
    g.append(motor_can(0.092, 0.25, 5, 12).xf(T(0.225, -0.42, 0.965)))
    # battery tray on the right, speed controller on the left, both under the doors
    for s in (1, -1):
        g.append(sweep([(s * 0.60, 0.42, 0.820), (s * 0.60, -0.42, 0.820)], [(-0.125, -0.012), (0.125, -0.012), (0.125, 0.045), (0.113, 0.045), (0.113, 0.0), (-0.113, 0.0), (-0.113, 0.045), (-0.125, 0.045)],
                       mat="metal"))
        for y in (-0.33, 0.33):
            g.append(rod((s * 0.36, y, 0.89), (s * 0.60, y, 0.800), 0.018, 7))
    g.append(lipo(0.64, 0.205, 0.130, (-0.20, 0.20)).move(0.60, -0.05, 0.821))
    g.append(box(0.18, 0.26, 0.075, 0.012, 1, "plastic").move(-0.60, 0.16, 0.858))
    g.append(heatsink(0.15, 0.20, 0.06).move(-0.60, 0.16, 0.895))
    g.append(box(0.17, 0.20, 0.09, 0.012, 1, "plastic").move(-0.60, -0.18, 0.866))
    g.append(cable([(-0.60, 0.02, 0.87), (-0.46, -0.02, 0.96), (-0.20, -0.10, 1.02), (0.20, -0.30, 1.03), (0.225, -0.52, 1.02)], 0.012, 6, 5, "accent"))
    # axles
    hub = 0.655
    for y, front in ((AF, True), (AR, False)):
        s = 1 if front else -1
        g.append(solid_axle(y, RT, hub, front))
        g.append(drive_shaft((0, s * 0.33, 0.875), (0, y - s * 0.235, RT + 0.004)))
        L = [link_bar((0.33, s * 0.44, 0.845), (0.44, y - s * 0.055, RT - 0.075), 0.024), link_bar((0.30, y - s * 0.66, 0.985), (0.14, y - s * 0.03, RT + 0.165), 0.020)]
        g += [L[0], L[0].mirror(), L[1], L[1].mirror()]
        for q in (1, -1):
            g.append(box(0.05, 0.12, 0.10, 0, mat="metal").move(q * 0.44, y - s * 0.03, RT - 0.075))
            # shock hoop
            g.append(pipe([(q * 0.385, y - 0.30, 0.97), (q * 0.455, y - 0.22, 1.455), (q * 0.455, y + 0.22, 1.455), (q * 0.385, y + 0.30, 0.97)], 0.024, 0.09, 6, "metal", 2))
            g.append(coilover((q * 0.470, y - s * 0.11, 1.425), (q * 0.560, y - s * 0.07, RT + 0.085), 0.070, "metal", "paint", 4.8, 9, m=3))
            g.append(rod((q * 0.470, y + s * 0.13, 1.44), (q * 0.555, y + s * 0.09, 1.07), 0.038, 9, "metal"))
            g.append(rod((q * 0.555, y + s * 0.09, 1.07), (q * 0.560, y + s * 0.08, RT + 0.085), 0.016, 6, "chrome"))
            g.append(rod((q * 0.555, y - 0.13, RT + 0.085), (q * 0.555, y + 0.13, RT + 0.085), 0.016, 7, "chrome"))
            g.append(box(0.07, 0.11, 0.09, 0, mat="metal").move(q * 0.555, y, RT + 0.055))
    # steering ram
    g.append(rod((-0.36, AF + 0.13, 0.95), (0.30, AF + 0.17, RT + 0.02), 0.020, 8))
    g.append(rod((-0.36, AF + 0.13, 0.95), (-0.02, AF + 0.150, 0.82), 0.032, 10, "accent"))
    return join(g)


def wheel(side):
    w = 0.60
    c = Carcass(RT, w, 0.315, 0.070, square=0.78, bulge=0.03)
    g = join(c.skin(30, np.delete(c.d, [1, 6])), tread_chevron(c, 13, 0.070, 0.105, sweep_=0.17, inner=0.022, reach=0.95),
             rim_beadlock(0.315, w / 2, w / 2 * 0.22, 8, 14, "chrome", "rim", "metal", 24))
    t = c.d[5] * 1.03
    tx = join([ring_text("MEAT EATER", c, t, 0.090, 0.007, "accent", a, res=2, flat=True) for a in (90, 270)])
    return join(lay(g, side), tx.rot("y", 90 * side))


def main():
    k.reset()
    quick = "--quick" in sys.argv
    skin, side, mid, cr, br, hr = shell_and_trim()
    H = []
    zh = cr.top(0, 1.24)[0][2]
    H.append(blower().scale(1.05).move(0, 1.235, zh - 0.004))
    H.append(plate(rrect(0.40, 0.62, 0.05, 3), 0.012, 0.005, mat="trim").move(0, 1.27, zh - 0.002))
    # body posts with clips
    for x, y, sp in ((0.60, 1.70, 25), (0.62, 0.86, 200)):
        h = cr.top(x, y)[0]
        for s in (1, -1):
            H.append(bodypost(-0.45, 0.0, 0.024, 0.14, spin=sp if s > 0 else 180 - sp).move(s * x, y, h[2]))
    roof = 2.185
    H.append(gun_plate(0.52, 0.50, 0.016, hole=0.05, drop=lambda x, y: roof - 0.016 - hr.top(x, y - 0.08)[0][2]).move(0, -0.08, roof))
    rk, zr = bed_rack()
    H.append(rk)
    sh = 1.575
    b = side_bracket(0.42, 0.30, 0.34, 0.018).move(0.868, 0.02, sh)
    H += [b, b.mirror()]
    h = br.top(0.81, -1.02)[0]
    H.append(place(aerial_mount(1.0), h - (0, 0, 0.003), (0.10, 0, 1)))
    H.append(bumper_bar([(0.850, -1.88), (0.842, -2.04), (0.780, -2.125), (0, -2.150)], 1.085, 0.125, 0.06, 0.036, seg=3))
    H.append(box(1.50, 0.13, 0.014, 0.003, 1, "metal").move(0, -2.065, 1.148))
    for s in (1, -1):
        H.append(box(0.05, 0.26, 0.09, 0.008, 1, "metal").move(s * 0.36, -2.03, 1.02))
    H.append(place(plate_txt("NO ESC4PE"), (0, -2.190, 1.085), (0, -1, 0.03), (0, 0, 1)))
    H.append(place(plate_txt("FAT T"), (0, 2.196, 1.305), (0, 1, 0.03), (0, 0, 1)))
    inside = cabin(dict(half=0.735, y0=0.52, y1=-0.475, floor=1.10, belt=1.665, seats=[], bench=-0.16, wheel_x=-0.34, dash_y=0.40))
    parts = {"skin": skin, "side": side, "mid": mid, "hard": join(H), "bull": bull_bar(), "roll": roll_bar(br), "chassis": chassis(), "cabin": inside}
    for n, q in parts.items():
        print("  %-8s %6d" % (n, q.tris()))
    body = join(list(parts.values()))
    mounts = {"mount_roof": (0, -0.08, roof), "mount_left": (-1.035, 0.02, sh), "mount_right": (1.035, 0.02, sh), "mount_rear": (0, -1.39, zr),
              "exhaust_l": (-0.730, -0.865, 2.300), "exhaust_r": (0.730, -0.865, 2.300), "antenna": tuple(h + np.array((0.013, 0, 0.127))),
              "headlight_l": (-0.585, 1.93, 1.505), "headlight_r": (0.585, 1.93, 1.505)}
    wh = {n: (wheel(s), (x, y, RT)) for n, x, y, s in (("wheel_fl", -XF, AF, -1), ("wheel_fr", XF, AF, 1), ("wheel_rl", -XR, AR, -1), ("wheel_rr", XR, AR, 1))}
    write_car("fat_tony", body, wh, mounts, RT, ao_rays=16 if quick else 48, fit=4.4)


if __name__ == "__main__":
    main()
