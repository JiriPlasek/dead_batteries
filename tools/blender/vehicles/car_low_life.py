"""Low Life: 1960s lowrider convertible, hydraulics in the boot, carpet in the back."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as k  # noqa: E402
from carparts import *  # noqa: E402,F403
from kit import *  # noqa: E402,F403

AF, AR = 1.38, -1.06
RT = 0.37
XF, XR = 0.775, 0.665
RAKE = 1.1  # degrees, nose pumped up

W = pchip([(2.12, 0.806), (1.8, 0.834), (1.38, 0.850), (0.8, 0.850), (0.0, 0.847), (-0.6, 0.852), (-1.06, 0.864), (-1.6, 0.852), (-2.22, 0.806)])
Zs = pchip([(2.12, 0.900), (1.4, 0.910), (0.7, 0.904), (0.0, 0.892), (-0.45, 0.896), (-0.85, 0.930), (-1.2, 0.944), (-1.8, 0.934), (-2.22, 0.916)])


def cage():
    fx = [0, 0.2, 0.42, 0.64, 0.82, 0.935, 1.0]
    nx = len(fx) - 1
    ys = np.array([2.07, 1.97, 1.78, 1.52, 1.24, 0.96, 0.68, 0.38, 0.06, -0.26, -0.56, -0.82, -1.08, -1.36, -1.66, -1.92, -2.10, -2.18])
    ny = len(ys) - 1
    o = lambda c: (lambda y: c + 0 * y)
    # inset, height, front corner y, front centre y, centre z, rear corner y, rear centre y, centre z
    rows = [
        (0.130, o(0.335), 1.960, 1.980, 0.370, -2.060, -2.080, 0.370),
        (0.045, o(0.338), 2.015, 2.040, 0.375, -2.125, -2.145, 0.375),
        (0.016, o(0.400), 2.045, 2.075, 0.420, -2.160, -2.185, 0.420),
        (0.003, o(0.550), 2.062, 2.098, 0.555, -2.176, -2.205, 0.555),
        (0.000, o(0.696), 2.070, 2.110, 0.700, -2.180, -2.210, 0.700),
        (0.011, o(0.733), 2.074, 2.114, 0.738, -2.182, -2.212, 0.738),
        (0.004, o(0.772), 2.078, 2.118, 0.778, -2.186, -2.216, 0.778),
        (0.026, lambda y: Zs(y) - 0.044, 2.084, 2.124, 0.862, -2.192, -2.222, 0.868),
        (0.054, lambda y: Zs(y) - 0.004, 2.076, 2.114, 0.900, -2.186, -2.214, 0.906),
        (0.102, lambda y: Zs(y) + 0.005, 2.040, 2.070, 0.914, -2.150, -2.172, 0.920),
    ]
    rings = []
    for ins, zf, cf, yf, zf0, cr, yr, zr0 in rows:
        side = np.stack([W(ys) - ins, ys + (cf - 2.07) * smoothstep(1.5, 2.03, ys) + (cr + 2.18) * smoothstep(-1.65, -2.14, ys), zf(ys)], 1)
        c0, c1 = side[0], side[-1]
        fr = [(c0[0] * u, c0[1] + (yf - c0[1]) * (1 - u ** 3.2), lerp(zf0, c0[2], u ** 3)) for u in fx[:-1]]
        rr = [(c1[0] * u, c1[1] + (yr - c1[1]) * (1 - u ** 3.2), lerp(zr0, c1[2], u ** 3)) for u in fx[:-1]]
        rings.append(np.vstack([fr, side, rr[::-1]]))
    last = rings[-1]
    zmid = pchip([(2.07, 0.914), (1.75, 0.936), (1.2, 0.950), (0.6, 0.958), (0.0, 0.955), (-1.0, 0.972), (-1.5, 0.968), (-2.17, 0.920)])
    cap = np.zeros((nx + 1, ny + 1, 3))
    for j in range(ny + 1):
        e = last[nx + j]
        t = j / ny
        for i, u in enumerate(fx):
            y = e[1] + lerp(last[i][1] - last[nx][1], last[nx + ny + nx - i][1] - last[nx + ny][1], t)
            cap[i, j] = (e[0] * u, y, lerp(zmid(y), e[2], u ** 2.4))
    cr = [("ring", 1, 0.7), ("ring", 4, 0.8, (nx, nx + ny)), ("ring", 6, 0.8, (nx, nx + ny)), ("ring", 8, 0.55), ("col", nx, 0.5), ("col", nx + ny, 0.55)]
    return ringcap(rings, nx, ny, cap, cr)


COCKPIT = fillet([(-0.640, 0.400), (0.640, 0.400), (0.668, -0.10), (0.655, -1.000), (-0.655, -1.000), (-0.668, -0.10)], [0.07, 0.07, 0.6, 0.14, 0.14, 0.6], 4, closed=True)
BOOT = fillet([(-0.595, -1.235), (0.595, -1.235), (0.570, -2.055), (-0.570, -2.055)], 0.055, 4, closed=True)
SKIRT = [(AR - 0.405, 0.25), (AR + 0.405, 0.25), (AR + 0.360, 0.425), (AR - 0.360, 0.425)]


def shell_and_trim():
    s = shell(*cage())
    ref = s.ref
    P, C = [], []
    flank = lambda c, n: n[0] > 0.3
    up = lambda c, n: n[2] > 0.6

    arm = fillet([(0.36, 0.845), (-0.28, 0.845), (-0.325, 0.80), (-0.26, 0.50), (-0.18, 0.465), (0.26, 0.465), (0.375, 0.545)], 0.03, 2, closed=True)
    pl, _ = s.patch(lambda p: sd_poly(p[:, 1:3], arm), flank, 0.012, "metal", 0.004)
    P.append(pl)
    for y, z in ((0.31, 0.818), (0.02, 0.818), (-0.25, 0.818), (-0.285, 0.76), (-0.225, 0.52), (0.04, 0.492), (0.23, 0.492), (0.335, 0.560)):
        q, n = on_shell(ref, y, z, 1, 0.012)
        P.append(place(bolt(0.014), q, n, spin=y * 500))

    # two-tone spear
    s.paint([f for f in s.faces(lambda c, n: n[0] > 0.5 and 0.70 < c[2] < 0.770)], "accent", 60, 0.4)

    for c in cut_arch(s, AF, 0.395, 0.425, 0.95, loops=(0.04,)):
        for q in c.split(lambda p: p[2] > 0.355 and p[0] > 0.7):
            P.append(q.strip([(0.006, -0.006), (0.006, 0.008), (-0.004, 0.012), (-0.020, 0.009), (-0.024, -0.003)], "chrome", tol=0.003, wear=0.4, ang=50))
    P.append(wheel_well(AF, 0.395, 0.437, 0.50, 0.835, 0.36))
    # skirted rear wheel: only a low slot stays open
    ins, _, cv = s.cut(lambda p: sd_poly(p[:, 1:3], fillet(SKIRT, [0, 0, 0.07, 0.07], 4, closed=True)), lambda c, n: c[0] > 0.5 and c[2] < 0.62 and abs(c[1] - AR) < 0.8)
    ch = [c for _, c in s.chains(cv, ins)]
    s.remove(ins)
    for c in ch:
        s.lip(c, [(0.0055, 0.0018), (0.0105, 0.0085), (0.0115, 0.030)], "paint")
        for q in c.split(lambda p: p[2] > 0.352 and p[0] > 0.7):
            P.append(q.strip([(0.006, -0.006), (0.006, 0.008), (-0.004, 0.012), (-0.024, 0.009), (-0.028, -0.003)], "chrome", tol=0.003, wear=0.4, ang=50))
    P.append(wheel_well(AR, 0.38, 0.430, 0.47, 0.826, 0.352))
    pw = lambda q, e: math.copysign(abs(q) ** e, q)
    sk = [(AR + 0.452 * pw(math.cos(t), 0.74), 0.335 + 0.330 * pw(math.sin(t), 0.74)) for t in np.linspace(0, PI, 25)]
    sk = [(AR + 0.452, 0.20)] + sk + [(AR - 0.452, 0.20)]
    s.groove(lambda p: sd_poly(p[:, 1:3], sk), where=lambda c, n: n[0] > 0.3 and c[2] < 0.69 and c[2] > 0.345)

    # openings for the people and for the pumps
    for poly, lipz, trim in ((COCKPIT, 0.055, True), (BOOT, 0.075, False)):
        ins, _, cv = s.cut(lambda p: sd_poly(p[:, :2], poly), lambda c, n: n[2] > 0.5 and c[2] > 0.80)
        ch = [c for _, c in s.chains(cv, ins)]
        s.remove(ins)
        for c in ch:
            s.lip(c, [(0.004, 0.0015), (0.010, 0.010), (0.011, lipz)], "paint", wear=1.0)
            if trim:
                P.append(c.strip(flat_strip(0.022, 0.010), "chrome", tol=0.002, wear=0.5))
                q = c.thin(0.004)
                pad = q.p + q.i * 0.020 - q.n * 0.030
                P.append(sweep(pad, [(0.030 * math.cos(a), 0.026 * math.sin(a)) for a in np.linspace(0, TAU, 9)[:-1]], normals=q.n, mat="accent", ang=80, wear=0.1, caps=False))
            else:
                P.append(c.strip([(0.012, -0.006), (0.012, 0.008), (0.002, 0.014), (-0.010, 0.008), (-0.010, -0.004)], "trim", tol=0.003, wear=0.3))

    door = fillet([(0.430, 1.2), (0.460, 0.405), (-0.575, 0.405), (-0.555, 1.2)], [0, 0.05, 0.06, 0], 4, closed=True)
    s.groove(lambda p: sd_poly(p[:, 1:3], door), where=lambda c, n: n[0] > 0.25 and c[2] < 0.886)
    bon = fillet([(-0.655, 0.650), (0.655, 0.650), (0.625, 2.025), (-0.625, 2.025)], 0.05, 4, closed=True)
    s.groove(lambda p: sd_poly(p[:, :2], bon), where=lambda c, n: n[2] > 0.6 and c[1] > 0.5)

    # nose: canted lamps either side of a wide mouth
    front = lambda c, n: n[1] > 0.45 and c[1] > 1.8
    gr = fillet([(-0.500, 0.846), (-0.345, 0.625), (0.345, 0.625), (0.500, 0.846)], 0.035, 4, closed=True)
    fl, ch = recess(s, lambda p: sd_poly(p[:, [0, 2]], gr), front, 0.075, along=(0, 1, 0))
    P.append(fl)
    P += [c.strip([(a + 0.004, b) for a, b in bead(0.030, 0.018)], "chrome", wear=0.5) for c in ch]
    a, b = np.array((0.462, 0.674)), np.array((0.632, 0.782))
    m = (a + b) / 2
    q, n = ref.front(*m)
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    ln = float(np.linalg.norm(b - a))
    pod = [plate(rrect(ln + 0.170, 0.176, 0.085, 5), 0.030, 0.010, mat="chrome").move(z=-0.014)]
    for t in (-0.5, 0.5):
        pod.append(round_lamp(0.066, 0.022, 0.010, n=16).move(ln * t, 0, 0.018))
    P.append(place(join(pod).rot("z", 180 - ang), q, unit(n * (0.7, 1, 0)), (0, 0, 1)))

    # tail cove with bullet lamps
    cove = fillet([(-0.735, 0.615), (0.735, 0.615), (0.745, 0.820), (-0.745, 0.820)], 0.045, 4, closed=True)
    fl, ch = recess(s, lambda p: sd_poly(p[:, [0, 2]], cove), lambda c, n: n[1] < -0.45 and c[1] < -1.9, 0.030, "paint", "accent", along=(0, -1, 0))
    P.append(fl)
    P += [c.strip([(a_ + 0.004, b_) for a_, b_ in bead(0.022, 0.013)], "chrome", wear=0.5) for c in ch]
    for x in (0.605, 0.425):
        q, n = ref.rear(x, 0.718)
        no = (False, False)
        P.append(place(join(lathe([(0.082, -0.03), (0.082, 0.006), (0.074, 0.014), (0.064, 0.010), (0.062, -0.004)], 18, "chrome", caps=no, ang=50, wear=0.4),
                            lathe([(0.063, 0.0), (0.056, 0.030), (0.036, 0.054), (0.026, 0.060)], 18, "light_rear", caps=no, ang=60, wear=0),
                            lathe([(0.027, 0.056), (0.024, 0.070), (0, 0.080)], 10, "chrome", caps=no, ang=60)), q + (0, 0.026, 0), (0.0, -1, 0.02), (0, 0, 1)))

    # chrome lines, handle, mirror, script, markers
    for z in (0.697, 0.773):
        for a_, b_ in ((2.045, 1.700 if z < 0.74 else 1.600), (1.065 if z < 0.74 else 1.165, -2.155)):
            P.append(line_on(ref, [(y, z) for y in np.linspace(a_, b_, 11)], "side", flat_strip(0.015, 0.010, 0.35), "chrome"))
    P.append(line_on(ref, [(y, 0.388) for y in np.linspace(0.930, -0.500, 7)], "side", flat_strip(0.044, 0.010), "chrome"))
    q, n = on_shell(ref, -0.475, 0.838)
    P.append(place(door_handle(0.12), q, n, (0, 0, 1)))
    q, n = ref.top(0.775, 0.300)
    P.append(place(bullet_mirror(1.05), q - (0, 0, 0.004), (0.2, 0, 1), (0, 1, 0)))
    q, n = on_shell(ref, 0.690, 0.565)
    sc = text("LOW LIFE", 0.078, 0.006, "chrome", 1, 0.002).filter(lambda c, nn: nn[2] > -0.5).warp(lambda v: v + np.stack([v[:, 1] * 0.22, 0 * v[:, 1], 0 * v[:, 1]], 1))
    script = place(sc.wear(0.2), q + n * 0.001, n, (0, 0, 1))
    script_l = place(sc.mirror().wear(0.2), q + n * 0.001, n, (0, 0, 1))  # reads the right way round once mirrored
    q, n = on_shell(ref, 1.965, 0.600)
    P.append(place(marker_lamp(0.075, 0.036, "light_front"), q, n, (0, 0, 1)))
    q, n = on_shell(ref, -2.03, 0.600)
    P.append(place(marker_lamp(0.090, 0.036, "light_rear"), q, n, (0, 0, 1)))

    # centre line
    for i in range(7):
        z = lerp(0.648, 0.824, i / 6)
        hw = float(np.interp(z, [0.625, 0.846], [0.330, 0.482]))
        C.append(sweep([(x, ref.front(x, 0.74)[0][1] - 0.012, z) for x in (hw, 0.2, 0, -0.2, -hw)], [(-0.026, -0.006), (0.004, -0.005), (0.006, 0.0), (0.004, 0.005), (-0.026, 0.006)], mat="chrome", ang=50, wear=0.5))
    for x in np.linspace(-0.28, 0.28, 5):
        C.append(box(0.010, 0.030, 0.215, 0, mat="trim").move(x, ref.front(x, 0.74)[0][1] - 0.040, 0.736))
    y = ref.front(0, 0.74)[0][1]
    vee = [(-0.105, 0.062), (0, -0.060), (0.105, 0.062), (0.072, 0.062), (0, -0.018), (-0.072, 0.062)]
    C.append(plate(vee, 0.016, 0.005, mat="chrome").xf(T(0, y + 0.012, 0.745), R("x", 90)).filter(lambda c, n: True))
    p, n = ref.path([(x, 0.884) for x in (0.68, 0.5, 0.25, 0, -0.25, -0.5, -0.68)], "front")
    C.append(moulding(p, n, bead(0.030, 0.015), mat="chrome", wear=0.5))
    p, n = ref.path([(0.0, yy) for yy in np.linspace(1.99, 0.70, 6)], "top")
    C.append(moulding(p, n, bead(0.018, 0.012), mat="chrome", wear=0.4))
    # bumpers with bullets
    C.append(bumper_bar([(0.862, 1.88), (0.858, 1.99), (0.800, 2.165), (0, 2.205)], 0.505, 0.118, 0.085, 0.040, seg=4))
    C.append(bumper_bar([(0.862, -1.86), (0.856, -2.02), (0.796, -2.262), (0, -2.300)], 0.500, 0.118, 0.085, 0.040, seg=4))
    bul = lathe([(0.070, -0.03), (0.074, 0.0), (0.068, 0.035), (0.050, 0.075), (0.026, 0.108), (0.008, 0.122), (0, 0.124)], 16, "chrome", caps=(False, False), ang=60, wear=0.3)
    for x in (-0.330, 0.330):
        C.append(place(bul, (x, 2.222, 0.520), (0, 1, 0.04), (0, 0, 1)))
        C.append(place(bul.scale(0.85, 0.85, 0.6), (x * 1.25, -2.318, 0.512), (0, -1, 0.04), (0, 0, 1)))
    C.append(place(plate_txt("LOW BATT"), (0, 2.258, 0.500), (0, 1, 0.05), (0, 0, 1)))
    q, n = ref.rear(0, 0.718)
    C.append(place(plate_txt("2 LOW 4U"), q + (0, 0.014, 0), (0, -1, 0.05), (0, 0, 1)))

    skin = close_shell(s, 0.03, 0.22)
    side = join(P)
    return skin, join(side, script, join(side, script_l).mirror()), join(C), ref


def windscreen():
    """Curved pane in a chrome frame with quarter lights."""
    def pt(u, v):
        x = lerp(0.672, 0.560, v) * (2 * u - 1)
        t = abs(2 * u - 1)
        return np.array((x, lerp(0.600, 0.215, v) - lerp(0.205, 0.140, v) * t ** 2.6, lerp(0.930, 1.262, v) - 0.012 * t ** 2 * v))

    gl = grid(lambda u, v: pt(1 - u, v), 10, 3, "glass", ang=80)
    if gl.normals()[0][0][1] < 0:
        gl.f = [q[::-1] for q in gl.f]
    g = [thicken(gl, 0.006)]
    us, vs = np.linspace(0, 1, 11), np.linspace(0, 1, 4)
    loop = [pt(u, 0) for u in us] + [pt(1, v) for v in vs[1:]] + [pt(u, 1) for u in us[::-1][1:]] + [pt(0, v) for v in vs[::-1][1:-1]]
    g.append(tube(loop, 0.019, 7, closed=True, mat="chrome", wear=0.3))
    # header pads the top edge
    for s in (1, -1):
        a, b, c = np.array((0.668, 0.382, 0.918)), np.array((0.566, 0.085, 1.236)), np.array((0.690, 0.090, 0.905))
        tri = fillet([a + (0.004, -0.02, 0), b + (0.012, -0.012, -0.012), c], [0.02, 0.03, 0.03], 3, closed=True)
        fr = tube(tri, 0.010, 6, closed=True, mat="chrome", wear=0.3)
        pane = Geo(tri, [tuple(range(len(tri)))], "glass", 180)
        pane = join(pane, Geo(tri, [tuple(range(len(tri)))[::-1]], "glass", 180))
        q = join(fr, pane)
        g.append(q if s > 0 else q.mirror())
    # mirror and the dice
    m = pt(0.5, 1.0)
    g.append(rod(m + (0, -0.01, -0.005), m + (0, -0.055, -0.055), 0.006, 5, "chrome"))
    g.append(bevel(box(0.19, 0.020, 0.058, mat="chrome"), 0.007, 1).xf(T(0, m[1] - 0.062, m[2] - 0.066), R("x", -8)))
    rnd = random.Random(3)
    for i, (dx, dz) in enumerate(((-0.020, -0.215), (0.045, -0.250))):
        c = m + (dx, -0.075, dz)
        g.append(rod(c, m + (0.01, -0.062, -0.085), 0.0022, 3, "accent"))
        d = [bevel(box(0.062, 0.062, 0.062, mat="accent"), 0.009, 1)]
        for ax in ((0, 0), (90, 0), (-90, 0), (0, 90), (0, -90)):
            for px, py in ((-0.013, -0.013), (0.013, 0.013)) if i else ((-0.014, 0.014), (0, 0), (0.014, -0.014)):
                d.append(lathe([(0.0055, 0), (0, 0.0008)], 6, "trim", caps=(False, False)).move(px, py, 0.0312).xf(R("x", ax[0]), R("y", ax[1])))
        g.append(join(d).xf(T(*c), R("z", rnd.uniform(0, 90)), R("x", rnd.uniform(-20, 20))))
    return join(g)


def interior():
    """Tuck-and-roll everywhere, seen from above."""
    g = []
    w = 0.625
    tub = plate([(-w, -0.985), (w, -0.985), (w, 0.40), (-w, 0.40)], 0.52, 0, mat="trim").move(z=0.360).filter(lambda c, n: n[2] < 0.5)
    g.append(tub.move(z=-0.012).warp(lambda v: v + np.sign(v) * (0.012, 0.012, 0)).mat("plastic"))
    tub.f = [q[::-1] for q in tub.f]
    g.append(tub)
    # door cards with pleats
    for s in (1, -1):
        card = pleated(0.94, [(0, 0), (0.030, 0), (0.030, 0.30), (0, 0.30)], 9, 0.006).xf(R("z", 90)).move(0, -0.13, 0.52)
        g.append(card.move(0.622, 0, 0) if s > 0 else card.move(0.622, 0, 0).mirror())
    # dash
    dash = fillet([(0.02, -0.20), (-0.13, -0.17), (-0.165, -0.05), (-0.13, 0.010), (-0.03, 0.022), (0.02, 0.022)], [0, 0.03, 0.03, 0.03, 0, 0], 2, closed=True)
    g.append(sweep([(-0.63, 0.400, 0.888), (0.63, 0.400, 0.888)], [(y, z) for y, z in dash * (1, 1)], mat="accent", up=(0, 0, 1), ang=60, wear=0.2))
    g.append(box(0.62, 0.012, 0.075, 0.004, 1, "chrome").xf(T(-0.18, 0.246, 0.800), R("x", 12)))
    for x in (-0.40, -0.31, -0.22, -0.13):
        g.append(place(lathe([(0.030, 0.0), (0.030, 0.008), (0.024, 0.010), (0.0, 0.006)], 12, "trim", caps=(False, False), ang=40), (x, 0.238, 0.800), (0, -1, 0.2), (0, 0, 1)))
    # steering wheel made of chain
    wh = join([k.torus(0.0245, 0.0060, 6, 3, "chrome").xf(R("z", a), T(0.128, 0, 0), S(0.8, 1, 1), R("x", 90 if i % 2 else 25)) for i, a in enumerate(np.arange(0, 360, 360 / 20))],
              cyl(0.034, 0.03, 12, 0.006, mat="chrome"), [box(0.128, 0.018, 0.007, 0, mat="chrome").move(0.064, 0, 0).rot("z", a) for a in (-90, 30, 150)])
    g.append(place(wh, (-0.31, 0.150, 0.880), unit((0, -1, 0.55))))
    g.append(rod((-0.31, 0.150, 0.880), (-0.31, 0.32, 0.785), 0.018, 8, "chrome"))
    # benches
    seat = fillet([(-0.24, 0.0), (0.22, 0.0), (0.235, 0.115), (-0.24, 0.085)], 0.045, 3, closed=True)
    back = fillet([(-0.055, 0.0), (0.060, 0.0), (0.030, 0.43), (-0.055, 0.43)], [0.02, 0.02, 0.04, 0.04], 3, closed=True)
    for y in (-0.170, -0.700):
        g.append(pleated(1.16, seat, 9, 0.010).move(0, y, 0.480))
        g.append(pleated(1.16, back, 9, 0.010).xf(T(0, y - 0.225, 0.520), R("x", 13)))
    g.append(box(0.10, 0.36, 0.09, 0.02, 1, "trim").move(0, 0.12, 0.42))
    g.append(rod((0, 0.14, 0.45), (0.0, 0.05, 0.68), 0.008, 6, "chrome"))
    g.append(place(ball(0.026, 10, 7, "chrome"), (0.0, 0.047, 0.690)))
    return join(g)


def passenger():
    """A rolled-up carpet with somebody in it, lying along +X, centred."""
    no = (False, False)
    g = []
    r, ln = 0.118, 1.30
    prof = [(r * 0.94, -ln / 2), (r, -ln / 2 + 0.02), (r * 0.985, -0.42), (r * 0.90, -0.36), (r * 1.02, -0.28), (r * 1.04, 0.0), (r * 0.92, 0.06), (r * 1.0, 0.14), (r * 0.98, 0.34), (r * 0.88, 0.40), (r * 0.96, 0.46), (r * 0.98, ln / 2 - 0.02), (r * 0.92, ln / 2)]
    body = lathe(prof, 16, "accent", caps=no, ang=60, wear=0.1).warp(lambda v: v * (1, 0.90, 1) + np.stack([0.012 * np.sin(v[:, 2] * 5), 0.010 * np.cos(v[:, 2] * 4), 0 * v[:, 0]], 1))
    g.append(body)
    # rolled ends
    for s in (1, -1):
        pts = [(rr * math.cos(a), rr * math.sin(a) * 0.9, 0) for a, rr in zip(np.linspace(0, TAU * 2.0, 19), np.linspace(r * 0.93, r * 0.36, 19))]
        g.append(sweep(pts, [(-0.008, -0.012), (0.008, -0.012), (0.008, 0.012), (-0.008, 0.012)], normals=(0, 0, 1), mat="accent", ang=50, wear=0.3).move(z=s * (ln / 2 - 0.008)))
        g.append(lathe([(r * 0.93, 0), (0, 0)], 14, "trim", caps=no).xf(S(1, 0.9, 1 if s > 0 else -1)).move(z=s * (ln / 2 - 0.022)))
    # flap of the outer edge
    g.append(box(0.016, 0.05, ln * 0.985, 0, mat="accent").xf(R("z", 58), T(r * 1.0, -0.016, 0), R("z", 0)))
    # rope
    for z in (-0.39, 0.03, 0.37):
        for dz in (-0.010, 0.010):
            g.append(torus(r * 0.965, 0.0095, 16, 4, "trim").xf(T(0.012 * math.sin(z * 5), 0.010 * math.cos(z * 4), z + dz), S(1, 0.92, 1), R("x", 3)))
    # shoes
    for x, tw in ((-0.048, 14), (0.050, -20)):
        sole = plate(fillet([(-0.036, -0.075), (0.036, -0.075), (0.042, 0.06), (0.030, 0.15), (-0.030, 0.15), (-0.042, 0.06)], 0.022, 2, closed=True), 0.022, 0.005, mat="rubber")
        up = subd(loft([[(a * 0.036, b, 0.02) for a, b in ((-1, -0.07), (1, -0.07), (1.1, 0.06), (0.8, 0.14), (-0.8, 0.14), (-1.1, 0.06))],
                        [(a * 0.034, b, 0.055) for a, b in ((-1, -0.066), (1, -0.066), (1.0, 0.05), (0.7, 0.115), (-0.7, 0.115), (-1.0, 0.05))],
                        [(a * 0.028, b, 0.105) for a, b in ((-1, -0.062), (1, -0.062), (0.9, 0.0), (0.5, 0.02), (-0.5, 0.02), (-0.9, 0.0))]], mat="trim", ang=80), 1)
        shoe = join(sole, up, rod((0, -0.03, 0.09), (0, -0.03, 0.24), 0.026, 8, "accent"))
        g.append(shoe.xf(T(x, 0.0, ln / 2 + 0.175), R("z", tw + 180), R("x", 180)))
    return join(g).xf(R("y", 90))


def hydraulics():
    """Pumps and batteries in the open boot."""
    g = []
    out = [(-0.585, -2.045), (0.585, -2.045), (0.605, -1.240), (-0.605, -1.240)]
    tub = plate(out, 0.38, 0, mat="trim").move(z=0.510).filter(lambda c, n: n[2] < 0.5)
    g.append(tub.warp(lambda v: (v - (0, -1.64, 0)) * (1.02, 1.03, 1) + (0, -1.64, -0.012)).mat("plastic"))
    tub.f = [q[::-1] for q in tub.f]
    g.append(tub)
    no = (False, False)
    for s in (1, -1):
        for y in (-1.415, -1.745):
            b = [bevel(box(0.205, 0.285, 0.190, mat="plastic"), 0.010, 1).move(0, 0, 0.095), bevel(box(0.212, 0.292, 0.034, mat="accent"), 0.008, 1).move(0, 0, 0.198),
                 box(0.206, 0.200, 0.085, 0, mat="accent").move(0, 0, 0.100).filter(lambda c, n: abs(n[0]) > 0.5)]
            for yy, m in ((-0.095, "metal"), (0.095, "metal")):
                b.append(cyl(0.017, 0.030, 8, mat=m).move(0.045, yy, 0.228))
            for yy in (-0.05, 0, 0.05):
                b.append(cyl(0.013, 0.010, 7, mat="light_rear").move(-0.045, yy, 0.219))
            g.append(join(b).move(s * 0.465, y, 0.512))
        # heavy lead between the batteries
        g.append(cable([(s * 0.510, -1.510, 0.745), (s * 0.520, -1.550, 0.795), (s * 0.520, -1.610, 0.795), (s * 0.510, -1.650, 0.745)], 0.011, 5, 2, "light_rear" if s > 0 else "rubber"))
        # pump: motor, block, tank
        x = s * 0.165
        g += [lathe([(0.056, 0.0), (0.060, 0.006), (0.060, 0.150), (0.052, 0.165), (0.024, 0.168), (0.024, 0.180), (0, 0.182)], 14, "chrome", caps=no, ang=40, wear=0.3).move(x, -1.350, 0.690),
              bevel(box(0.150, 0.130, 0.100, mat="chrome"), 0.010, 1).move(x, -1.350, 0.640),
              lathe([(0.0, -0.150), (0.046, -0.146), (0.062, -0.130), (0.062, 0.110), (0.0, 0.110)], 14, "chrome", caps=no, ang=50, wear=0.3).xf(T(x, -1.530, 0.632), R("x", -90)),
              box(0.16, 0.40, 0.050, 0.006, 1, "metal").move(x, -1.440, 0.545)]
        for i in (-1, 1):
            g.append(bolt(0.012, 0.03, "metal").move(x + i * 0.052, -1.350, 0.690))
            g.append(cable([(x + i * 0.040, -1.300, 0.690), (x + i * 0.050, -1.262, 0.760), (s * 0.30 + i * 0.030, -1.262, 0.800), (s * 0.44 + i * 0.030, -1.258, 0.735), (s * 0.55 + i * 0.03, -1.250, 0.600)], 0.0095, 6, 3, "chrome"))
        g.append(cable([(x, -1.350, 0.872), (x + s * 0.05, -1.350, 0.905), (s * 0.36, -1.340, 0.870), (s * 0.505, -1.330, 0.745)], 0.010, 5, 3, "light_rear"))
    return join(g)


def hardware(ref):
    g = []
    h = ref.top(0.47, 1.66)[0]
    for s in (1, -1):
        g.append(bodypost(-0.36, 0.0, 0.022, 0.13, spin=25 if s > 0 else 155).move(s * 0.47, 1.66, h[2]))
        q = ref.top(0.685, -1.300)[0]
        g.append(bodypost(-0.10, 0.0, 0.020, 0.12, spin=100 if s > 0 else 80).move(s * 0.685, -1.300, q[2]))
    # show-chrome hoop with the gun plate on top
    top = 1.335
    g.append(hoop([(0.560, -0.475, 0.440), (0.560, -0.475, 1.02), (0.485, -0.440, 1.290), (0.0, -0.440, 1.290)], 0.027, 0.13, 10, "chrome", 4))
    g.append(pipe([(0.545, -0.468, 1.060), (0.500, -0.930, 0.440)], 0.020, 0.05, 8, "chrome", mirror=True))
    g.append(pipe([(0.150, -0.440, 1.290), (0.150, -0.235, 1.295), (0.150, -0.205, 1.260), (0.150, -0.440, 1.020)], 0.015, 0.05, 7, "chrome", seg=2, mirror=True))
    g.append(rod((-0.545, -0.468, 1.020), (0.545, -0.468, 1.020), 0.017, 8, "chrome"))
    g.append(gun_plate(0.46, 0.46, 0.016, hole=0.055).move(0, -0.360, top))
    for y in (-0.440, -0.270):
        for x in (-0.150, 0.150):
            g.append(cyl(0.017, 0.034, 8, mat="metal").move(x, y, top - 0.031))
    # rack over the boot
    zr = 1.050
    for y in (-1.500, -1.800):
        z0 = ref.top(0.685, y)[0][2]
        g.append(pipe([(0.690, y, z0 - 0.02), (0.690, y, zr - 0.036), (0.0, y, zr - 0.036), (-0.690, y, zr - 0.036), (-0.690, y, z0 - 0.02)], 0.018, 0.05, 8, "chrome", seg=3))
        for s in (1, -1):
            g.append(lathe([(0.046, -0.004), (0.046, 0.008), (0.022, 0.014)], 10, "chrome", caps=(False, False)).move(s * 0.690, y, z0))
    g.append(gun_plate(0.56, 0.44, 0.016, hole=0.06).move(0, -1.650, zr))
    sh = 0.870
    br = side_bracket(0.40, 0.27, 0.30, 0.016).move(0.852, 0.030, sh)
    g += [br, br.mirror()]
    a = ref.top(0.715, -1.930)[0]
    g.append(place(aerial_mount(0.85), a - (0, 0, 0.003), (0.10, 0, 1)))
    for s in (1, -1):
        g.append(place(exhaust_tip(0.046, 0.42), (s * 0.56, -2.340, 0.372), (0, -1, 0.0), (0, 0, 1)))
    mounts = {
        "mount_roof": (0, -0.360, top), "mount_left": (-1.010, 0.030, sh), "mount_right": (1.010, 0.030, sh), "mount_rear": (0, -1.650, zr),
        "exhaust_l": (-0.56, -2.340, 0.372), "exhaust_r": (0.56, -2.340, 0.372), "antenna": tuple(a + np.array((0.011, 0, 0.107))),
        "headlight_l": (-0.547, 2.14, 0.728), "headlight_r": (0.547, 2.14, 0.728),
    }
    return join(g), mounts


def wheel(w, side):
    c = Carcass(RT, w, 0.232, 0.024, square=0.80, bulge=0.014)
    g = join(c.skin(30, np.delete(c.d, [1, 6])), tread_blocks(c, 14, 0.024, 2, 0.021, 0.52, 0.03), rim_wire(0.232, w / 2, w / 2 * 0.30, n=24), whitewall(c, c.d[5] * 1.04, c.d[5] * 1.04 + 0.022, 30))
    return lay(g, side)


def main():
    k.reset()
    quick = "--quick" in sys.argv
    skin, side, mid, ref = shell_and_trim()
    hard, mounts = hardware(ref)
    seats = join(interior(), windscreen())
    dead = passenger().xf(T(-0.055, -0.800, 1.055), R("z", 5), R("y", -1.5), R("x", 20))
    pumps = hydraulics()
    tilt = T(0, AR, 0.38) @ R("x", RAKE) @ T(0, -AR, -0.38)
    parts = {"skin": skin, "side": side, "mid": mid, "seats": seats, "carpet": dead, "pumps": pumps, "hard": hard}
    parts = {n: q.xf(tilt) for n, q in parts.items()}
    mounts = {n: tuple((tilt @ np.r_[np.asarray(p, float), 1])[:3]) for n, p in mounts.items()}
    parts["gear"] = running_gear(dict(af=AF, ar=AR, xf=XF, xr=XR, zw=RT, tyre_w=0.28, z0=0.205, zt=0.76, ztr=0.74, half=0.33, wire=3, turns=4.2, xt=0.26, bevels=False, electronics="pack"))
    parts["motor"] = motor_can(0.078, 0.24).xf(T(0, -1.70, 0.330), R("z", 90))
    for n, q in parts.items():
        print("  %-6s %6d" % (n, q.tris()))
    wh = {}
    for n, x, y, s in (("wheel_fl", -XF, AF, -1), ("wheel_fr", XF, AF, 1), ("wheel_rl", -XR, AR, -1), ("wheel_rr", XR, AR, 1)):
        wh[n] = (wheel(0.28, s), (x, y, RT))
    write_car("low_life", join(list(parts.values())), wh, mounts, RT, ao_rays=16 if quick else 48, fit=4.2, reach=0.5)


if __name__ == "__main__":
    main()
