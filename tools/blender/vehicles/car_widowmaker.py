"""Widowmaker: 1970s tube-frame desert buggy with an open V8."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as k  # noqa: E402
from carparts import *  # noqa: E402,F403
from kit import *  # noqa: E402,F403

AF, AR = 1.42, -1.30
RT = 0.44
XF, XR = 0.93, 0.93


def frame():
    g = []
    r = 0.027
    # main rails
    g.append(pipe([(0.15, 1.80, 0.585), (0.27, 1.15, 0.405), (0.50, 0.55, 0.375), (0.55, -0.55, 0.375), (0.36, -1.05, 0.42), (0.27, -1.74, 0.62)], r, 0.3, mirror=True))
    g.append(pipe([(0.62, 0.52, 0.925), (0.665, -0.45, 0.925), (0.46, -1.02, 0.97), (0.29, -1.74, 0.87)], r, 0.3, mirror=True))
    # hoops
    g.append(hoop([(0.55, -0.45, 0.38), (0.655, -0.45, 0.93), (0.50, -0.48, 1.565)], r + 0.003, 0.13))
    g.append(hoop([(0.62, 0.52, 0.925), (0.485, 0.10, 1.525)], r, 0.12))
    g.append(pipe([(0.455, 0.11, 1.525), (0.468, -0.18, 1.572), (0.47, -0.47, 1.563)], r, 0.4, mirror=True))
    # engine cage
    g.append(pipe([(0.47, -0.49, 1.545), (0.43, -1.12, 1.255), (0.30, -1.74, 0.88)], r, 0.25, mirror=True))
    g.append(pipe([(0.655, -0.47, 0.95), (0.44, -1.10, 1.24)], 0.022, mirror=True))
    g.append(pipe([(0.43, -1.12, 1.25), (0.40, -1.10, 0.96)], 0.022, mirror=True))
    g.append(pipe([(0.46, -1.0, 0.965), (0.36, -1.06, 0.43)], 0.022, mirror=True))
    for a in ([(0.43, -1.12, 1.255)], [(0.29, -1.74, 0.87)], [(0.27, -1.74, 0.62)], [(0.62, 0.52, 0.925)], [(0.60, -0.455, 1.10)], [(0.52, 0.55, 0.378)], [(0.55, -0.55, 0.378)]):
        x, y, z = a[0]
        g.append(pipe([(-x, y, z), (x, y, z)], 0.023))
    g.append(pipe([(0.285, -1.74, 0.62), (0.29, -1.74, 0.87)], 0.022, mirror=True))
    # doors and floor
    g.append(pipe([(0.60, 0.48, 0.42), (0.665, -0.42, 0.90)], 0.022, mirror=True))
    g.append(pipe([(0.615, 0.50, 0.90), (0.50, 0.55, 0.38)], 0.024, mirror=True))
    # roof cross
    g.append(pipe([(0.45, 0.10, 1.527), (-0.46, -0.46, 1.565)], 0.020))
    g.append(pipe([(-0.45, 0.10, 1.527), (0.46, -0.46, 1.565)], 0.020))
    # nose structure and front shock hoop
    g.append(pipe([(0.62, 0.52, 0.92), (0.33, 1.18, 0.86), (0.155, 1.80, 0.72)], 0.024, 0.3, mirror=True))
    g.append(pipe([(0.15, 1.80, 0.585), (0.155, 1.80, 0.72)], 0.022, mirror=True))
    for z in (0.585, 0.72):
        g.append(pipe([(-0.155, 1.80, z), (0.155, 1.80, z)], 0.022))
    g.append(hoop([(0.25, 1.44, 0.46), (0.36, 1.42, 1.10)], r, 0.09))
    g.append(pipe([(0.335, 1.42, 1.05), (0.47, 0.86, 0.905)], 0.021, mirror=True))
    # bumpers
    g.append(hoop([(0.15, 1.80, 0.60), (0.445, 2.045, 0.612)], 0.027, 0.085, seg=5))
    g.append(hoop([(0.155, 1.80, 0.72), (0.33, 2.01, 0.80)], 0.024, 0.075, seg=5))
    g.append(pipe([(0.29, 2.035, 0.615), (0.22, 2.01, 0.80)], 0.020, mirror=True))
    g.append(hoop([(0.27, -1.74, 0.62), (0.60, -2.01, 0.63)], 0.027, 0.10, seg=5))
    g.append(hoop([(0.29, -1.74, 0.87), (0.46, -1.985, 0.84)], 0.024, 0.085, seg=5))
    g.append(pipe([(0.33, -2.01, 0.63), (0.30, -1.985, 0.84)], 0.020, mirror=True))
    # nerf bars between the wheels
    g.append(pipe([(0.52, 0.52, 0.40), (0.88, 0.40, 0.44), (0.90, -0.40, 0.44), (0.56, -0.55, 0.40)], 0.027, 0.12, mirror=True))
    g.append(pipe([(0.53, 0.02, 0.385), (0.89, 0.0, 0.44)], 0.022, mirror=True))
    # gussets
    for p, d in (((0.60, -0.462, 1.40), 1),):
        for s in (1, -1):
            g.append(plate([(0, 0), (0.11, 0), (0, -0.13)], 0.010, 0.002, mat="accent").xf(T(s * 0.545, -0.47, 1.52), R("x", 90), S(-s, 1, 1)))
    return join(g)


def nose():
    """Fibreglass nose, seen as half sections from the centre line down the side."""
    rows = [  # y, half width, top, bottom
        (1.965, 0.14, 0.712, 0.700), (1.93, 0.175, 0.765, 0.645), (1.80, 0.21, 0.815, 0.600), (1.58, 0.262, 0.868, 0.580),
        (1.32, 0.335, 0.922, 0.572), (1.05, 0.425, 0.968, 0.566), (0.80, 0.525, 1.005, 0.562), (0.60, 0.622, 1.032, 0.560), (0.47, 0.668, 1.046, 0.560)]
    prof = [(0, 1.0, 0.0), (0.42, 1.0, -0.006), (0.74, 1.0, -0.024), (0.93, 1.0, -0.075), (1.0, 0.55, 0.0), (0.985, 0.0, 0.0)]
    v, f = [], []
    n = len(prof)
    for y, w, zt, zb in rows:
        for a, b, c in prof:
            v.append((w * a, y, lerp(zb, zt, b) + c * min(1, (zt - zb) / 0.25)))
    for j in range(len(rows) - 1):
        for i in range(n - 1):
            f.append((j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1))
    cage = Geo(v, f, "paint", 60, 0.3)
    s = shell(cage, [(j * n + 3, (j + 1) * n + 3, 0.35) for j in range(len(rows) - 1)], 2, 3)
    board, _ = s.patch(lambda p: sd_poly(p[:, :2], fillet([(-0.24, 0.70), (0.24, 0.70), (0.20, 1.03), (-0.20, 1.03)], 0.06, 4, closed=True)),
                       lambda c, n: n[2] > 0.7, 0.004, "accent", 0.002, wear=0.5)
    # slots for the shock hoop and the suspension
    slot = fillet([(0.22, 1.32), (0.60, 1.32), (0.60, 1.54), (0.22, 1.54)], 0.04, 3, closed=True)
    ins, _, cv = s.cut(lambda p: np.maximum(sd_poly(p[:, :2], slot), 0.675 - p[:, 2]), lambda c, n: c[0] > 0.1 and c[1] > 1.1)
    ch = [c for _, c in s.chains(cv, ins)]
    s.remove(ins)
    for c in ch:
        s.lip(c, [(0.004, 0.0015), (0.007, 0.006), (0.007, 0.0135), (-0.005, 0.0135)], "paint")
    # panel line behind the nose cone
    s.groove(lambda p: p[:, 1] - 1.10, w=0.010, d=0.010)
    ref = s.ref
    g = [close_shell(s, 0.014, 0.25), both(board).weld()]
    h = ref.top(0, 0.865)
    g.append(place(text("13", 0.30, 0.005, "paint", 2, 0.008), h[0] + h[1] * 0.0045, h[1], (0, 1, 0)))
    # short windscreen along the cowl
    pts = [ref.top(x, 0.52)[0] for x in np.linspace(-0.56, 0.56, 13)]
    gl = Geo([p + (0, 0, -0.01) for p in pts] + [p + (0, -0.11, 0.17 - 0.06 * abs(p[0] / 0.6) ** 2) for p in pts],
             [(i, i + 1, i + 14, i + 13) for i in range(12)], "glass", 80)
    if gl.normals()[0][5][1] < 0:
        gl.f = [q[::-1] for q in gl.f]
    g.append(thicken(gl, 0.008))
    g.append(tube([p + (0, -0.11, 0.17 - 0.06 * abs(p[0] / 0.6) ** 2) for p in pts], 0.008, 6, mat="trim"))
    for s_ in (1, -1):
        for y in (0.62, 1.02):
            h = ref.top(s_ * (0.50 if y < 1 else 0.32), y)
            g.append(place(join(lathe([(0.030, 0), (0.028, 0.006), (0.012, 0.010), (0.012, 0.045), (0, 0.048)], 10, "plastic", caps=(False, False)),
                                bodyclip(0.10).move(0, 0, 0.026)), h[0], h[1], (0, 1, 0), 30 * s_))
    return join(g), ref


def side_panels():
    fn = lambda u, v: (0.700 + 0.022 * math.sin(PI * v) - 0.030 * (2 * u - 1) ** 2, lerp(-1.0, 0.70, u), lerp(0.38, 1.0, v))
    out = fillet([(0.50, 0.90), (-0.42, 0.90), (-0.74, 0.86), (-0.80, 0.70), (-0.62, 0.445), (0.44, 0.445), (0.54, 0.56)], 0.06, 4, closed=True)
    g, ref = panel(fn, 14, 7, out, "side", 0.012)
    parts = [g]
    # number board
    bd = fillet([(-0.585, 0.495), (-0.07, 0.495), (-0.07, 0.862), (-0.43, 0.862), (-0.69, 0.828), (-0.735, 0.70)], 0.04, 3, closed=True)
    s = Surf(grid(fn, 14, 7, "accent"), ref, half=False)
    pl, _ = s.patch(lambda p: sd_poly(p[:, 1:3], bd), None, 0.006, "accent", 0.002)
    parts.append(pl)
    out = []
    for sx in (1, -1):
        q = join(parts) if sx > 0 else join(parts).mirror()
        p, n = ref.side(-0.375, 0.675)
        p, n = p * (sx, 1, 1), n * (sx, 1, 1)
        q = join(q, place(text("13", 0.40, 0.005, "paint", 2, 0.010), p + n * 0.0065, n, (0, 0, 1)))
        for y, z in ((0.44, 0.85), (0.455, 0.53), (-0.61, 0.465), (-0.765, 0.72), (0.02, 0.475), (0.02, 0.875)):
            a, b = ref.side(y, z)
            q = join(q, place(rivet(0.013, "chrome", 7), a * (sx, 1, 1), b * (sx, 1, 1)))
        out.append(q)
    return join(out)


def suspension():
    g = []
    # front, double wishbones
    hub = (XF - 0.17, AF, RT)
    lb, ub = (XF - 0.17, AF, RT - 0.115), (XF - 0.19, AF, RT + 0.125)
    for a, b in (((0.23, AF + 0.17, 0.455), lb), ((0.25, AF - 0.20, 0.445), lb), ((0.250, AF + 0.28, 0.70), ub), ((0.375, AF - 0.22, 0.715), ub)):
        g.append(rod(a, b, 0.021, 8, "metal"))
        g.append(place(ballend(0.030, "metal"), a, (0, 1, 0)))
    for y in (AF + 0.17, AF - 0.20):
        for dy in (-0.028, 0.028):
            g.append(box(0.10, 0.009, 0.06, 0.003, 1, "accent").move(0.215 + 0.02 * (y < AF), y + dy, 0.462))
    web = plate([(0.44, -0.075), (0.70, -0.018), (0.70, 0.018), (0.44, 0.060)], 0.012, 0.003, mat="metal")
    g.append(web.xf(T(0, AF, 0.405), R("y", 13), T(0, 0, 0)))
    g.append(bevel(box(0.055, 0.09, 0.27, mat="metal"), 0.014, 1).move(XF - 0.17, AF, RT + 0.005))
    g.append(cyl(0.07, 0.07, 14, 0.008, mat="metal").rot("y", 90).move(XF - 0.12, AF, RT))
    g.append(rod(hub, (XF + 0.02, AF, RT), 0.022, 8, "chrome"))
    g.append(turnbuckle((0.17, AF - 0.13, 0.54), (XF - 0.18, AF - 0.12, RT + 0.02), 0.014, 0.027, axis=(0, 0, 1)))
    g.append(coilover((0.335, AF + 0.055, 1.06), (0.60, AF + 0.055, 0.415), 0.060, "metal", "paint", 7.0, 12))
    g.append(bypass_shock((0.335, AF - 0.065, 1.06), (0.62, AF - 0.055, 0.42), 0.040))
    g.append(rod((0.30, AF + 0.10, 1.06), (0.375, AF + 0.10, 1.06), 0.012, 6, "chrome"))
    # rear trailing arm
    secs = []
    for t, w, h in ((0, 0.05, 0.07), (0.12, 0.075, 0.10), (0.55, 0.085, 0.15), (0.92, 0.07, 0.15), (1.0, 0.055, 0.12)):
        c = np.array((lerp(0.50, XR - 0.20, t), lerp(-0.58, AR - 0.02, t), lerp(0.46, RT, t) + 0.045 * math.sin(PI * t)))
        secs.append([c + (x * w / 2, 0, z * h / 2) for x, z in ((-1, -0.7), (-0.7, -1), (0.7, -1), (1, -0.7), (1, 0.7), (0.7, 1), (-0.7, 1), (-1, 0.7))])
    g.append(loft(secs, mat="accent", ang=50))
    g.append(cyl(0.042, 0.13, 10, 0.006, mat="metal").rot("y", 90).move(0.50, -0.58, 0.46))
    g.append(cyl(0.085, 0.09, 14, 0.010, mat="metal").rot("y", 90).move(XR - 0.17, AR, RT))
    g.append(rod((XR - 0.2, AR, RT), (XR + 0.02, AR, RT), 0.024, 8, "chrome"))
    g.append(cv_axle((0.17, AR, 0.545), (XR - 0.215, AR, RT)))
    for z0, z1, y in ((0.50, 0.36, -0.06), (0.62, 0.54, -0.07)):
        g.append(rod((0.24, AR + y, z0), (XR - 0.20, AR + y, z1), 0.015, 7, "metal"))
    g.append(coilover((0.455, -0.985, 1.255), (0.655, AR + 0.20, 0.545), 0.066, "metal", "paint", 7.0, 12, fwd=(0.3, 1, 0)))
    g.append(bypass_shock((0.44, -1.13, 1.185), (0.685, AR + 0.07, 0.53), 0.044, fwd=(0.3, 1, 0)))
    return both(join(g))


def cockpit():
    g = []
    floor = [(-0.50, -0.72), (0.50, -0.72), (0.50, 0.55), (0.28, 1.12), (-0.28, 1.12), (-0.50, 0.55)]
    g.append(plate(floor, 0.012, 0.002, mat="metal").move(z=0.385))
    g.append(bucket_seat(0.40).scale(1, 1, 1.12).move(-0.25, -0.20, 0.42))
    # the passenger is a battery
    pk = lipo(0.62, 0.30, 0.17, (-0.17, 0.17), "paint")
    g.append(pk.move(0.27, -0.08, 0.40))
    g.append(steering_wheel(0.135).xf(aim((0, -1, 0.42), at=(-0.25, 0.27, 0.90))))
    g.append(rod((-0.25, 0.27, 0.90), (-0.25, 0.60, 0.76), 0.017, 7, "metal"))
    dash = plate(fillet([(-0.56, 0.80), (0.56, 0.80), (0.54, 0.985), (0, 1.005), (-0.54, 0.985)], 0.04, 2, closed=True), 0.014, 0.003, mat="metal").xf(R("x", 90)).move(0, 0.50, 0)
    g.append(dash)
    for x, r in ((-0.36, 0.034), (-0.25, 0.046), (-0.14, 0.034), (0.12, 0.028), (0.20, 0.028)):
        g.append(place(join(lathe([(r, 0), (r, 0.010), (r * 0.86, 0.012), (r * 0.84, 0.006)], 12, "chrome", caps=(False, False)),
                            lathe([(r * 0.86, 0.006), (0, 0.006)], 12, "trim", caps=(False, False))), (x, 0.486, 0.915), (0, -1, 0)))
    # shifter, harness and firewall
    g.append(rod((0.02, 0.10, 0.40), (0.0, 0.02, 0.70), 0.010, 6, "chrome"))
    g.append(ball(0.026, 8, 6, "trim").move(0.0, 0.02, 0.71))
    for x in (-0.31, -0.19):
        p = [(x, -0.44, 1.105), (x, -0.33, 1.07), (x, -0.245, 0.90), (x * 1.0, -0.13, 0.66), (x * 0.9 - 0.02, -0.02, 0.56)]
        g.append(sweep(catmull(p, 2), [(-0.022, -0.003), (0.022, -0.003), (0.022, 0.003), (-0.022, 0.003)], up=(0, 1, 0.5), mat="paint"))
    fw = plate(fillet([(-0.50, 0.40), (0.50, 0.40), (0.60, 0.90), (0.54, 1.10), (-0.54, 1.10), (-0.60, 0.90)], 0.05, 2, closed=True), 0.012, 0.003, mat="metal")
    g.append(fw.xf(R("x", 90)).move(0, -0.50, 0))
    # receiver box and extinguisher
    g.append(box(0.16, 0.10, 0.07, 0.01, 1, "plastic").move(0.28, 0.36, 0.44))
    g.append(join(lathe([(0.045, 0), (0.048, 0.02), (0.048, 0.21), (0.03, 0.25), (0.014, 0.26), (0.014, 0.30), (0, 0.30)], 12, "paint"),
                  box(0.05, 0.02, 0.02, 0.004, 1, "plastic").move(0.01, 0, 0.30)).xf(T(0.02, -0.44, 0.45)))
    return join(g)


def drivetrain():
    g = []
    e = engine_v8()
    g.append(e.scale(1.04).move(0, -0.84, 0.735))
    # transaxle
    g.append(lathe([(0.0, 0.0), (0.16, 0.0), (0.17, 0.03), (0.13, 0.10), (0.11, 0.20)], 16, "metal", caps=(False, False)).xf(T(0, -1.10, 0.66), R("x", 90)))
    g.append(bevel(box(0.19, 0.42, 0.20, mat="metal"), 0.03, 1).move(0, -1.36, 0.60))
    g.append(cyl(0.105, 0.23, 16, 0.012, mat="metal").rot("y", 90).move(0, AR, 0.565))
    for i in range(5):
        g.append(box(0.205, 0.010, 0.21, 0, mat="metal").move(0, -1.24 - 0.06 * i, 0.60))
    # RC motor as the visible heart of it, hung off the tail
    g.append(motor_can(0.095, 0.25).xf(T(0.0, -1.70, 0.66)))
    g.append(cable([(0.05, -1.83, 0.71), (0.12, -1.74, 0.80), (0.16, -1.40, 0.76), (0.20, -1.10, 0.52), (0.18, -0.70, 0.43)], 0.012, 6, 6, "paint"))
    g.append(cable([(-0.05, -1.83, 0.71), (-0.10, -1.76, 0.80), (-0.10, -1.40, 0.76), (-0.18, -1.10, 0.52), (-0.10, -0.70, 0.43)], 0.012, 6, 6, "rubber"))
    # radiator / cooler with fan behind the seats, over the engine
    return join(g)


def extras():
    g = []
    # roof sheet
    zs = pchip([(0.22, 1.548), (0.10, 1.566), (-0.18, 1.612), (-0.46, 1.610), (-0.62, 1.596)])
    fn = lambda u, v: (lerp(-0.62, 0.62, u), lerp(-0.62, 0.22, v),
                       zs(lerp(-0.62, 0.22, v)) + 0.008 * (1 - (2 * u - 1) ** 2) - 0.05 * float(smoothstep(0.44, 0.62, abs(lerp(-0.62, 0.62, u)))))
    out = fillet([(-0.485, 0.145), (0.485, 0.145), (0.515, -0.525), (-0.515, -0.525)], 0.07, 4, closed=True)
    rf, ref = panel(fn, 10, 6, out, "top", 0.012)
    g.append(rf)
    for x in (-0.44, -0.15, 0.15, 0.44):
        for y in (0.10, -0.485):
            a, b = ref.top(x, y)
            g.append(place(rivet(0.012, "chrome", 6), a, b))
    zr = 1.668
    g.append(gun_plate(0.50, 0.46, 0.016, hole=0.05, drop=lambda x, y: zr - 0.016 - ref.top(x, y - 0.19)[0][2]).move(0, -0.19, zr))
    # rear deck plate on the cage
    zd = 1.075
    g.append(gun_plate(0.56, 0.42, 0.016, hole=0.06).move(0, -1.62, zd))
    for s in (1, -1):
        g.append(rod((s * 0.24, -1.79, zd - 0.01), (s * 0.29, -1.74, 0.88), 0.017, 7))
        g.append(rod((s * 0.24, -1.45, zd - 0.01), (s * 0.355, -1.48, 1.04), 0.017, 7))
    # side shelves on struts from the rail and the nerf bar
    sh, ys = 0.965, 0.175
    for s in (1, -1):
        q = gun_plate(0.26, 0.42, 0.016, corner=0.045).move(0.855, ys, sh)
        for y in (0.02, 0.33):
            q = join(q, rod((0.79, y, sh - 0.014), (0.642 - 0.03 * (y - 0.1), y, 0.925), 0.018, 7), rod((0.89, y, sh - 0.014), (0.892, y, 0.45), 0.018, 7))
        q = join(q, rod((0.89, 0.32, sh - 0.02), (0.893, 0.03, 0.46), 0.014, 6))
        g.append(q if s > 0 else q.mirror())
    # lamps: two on the bumper hoop, two on the cowl
    P = []
    for x, y, z, r in ((0.205, 1.995, 0.905, 0.088),):
        P.append(place(round_lamp(r, 0.024, 0.013, n=26), (x, y, z), (0, 1, 0.02), (0, 0, 1)))
        P.append(place(lathe([(0, -0.105), (r * 0.45, -0.098), (r * 0.85, -0.062), (r + 0.0145, -0.022), (r + 0.011, -0.018)], 26, "plastic", caps=(False, False)), (x, y, z), (0, 1, 0.02)))
        P.append(rod((x, y - 0.03, z - r - 0.005), (x, y - 0.0, 0.805), 0.016, 7))
    P.append(place(join(round_lamp(0.052, 0.016, 0.010), lathe([(0, -0.07), (0.03, -0.062), (0.0635, -0.022), (0.060, -0.018)], 18, "plastic", caps=(False, False))), (0.60, 0.60, 1.075), (0.05, 1, 0), (0, 0, 1)))
    P.append(rod((0.60, 0.58, 1.03), (0.60, 0.545, 0.94), 0.013, 6))
    lamp = join(rect_lamp(0.15, 0.068, 0.022, 0.014, 0.009, "light_rear", seg=2), box(0.152, 0.07, 0.03, 0.006, 1, "metal").move(0, 0, -0.018))
    P.append(place(lamp, (0.318, -2.052, 0.735), (0, -1, 0), (0, 0, 1)))
    # skid plate
    C = [sweep(fillet([(0, 1.86, 0.62), (0, 1.55, 0.44), (0, 1.10, 0.372), (0, 0.6, 0.350)], 0.4, 4), [(-0.20, 0), (0.20, 0), (0.20, 0.010), (-0.20, 0.010)], mat="metal"),
         sweep([(0, 0.6, 0.350), (0, -1.0, 0.350)], [(-0.42, 0), (0.42, 0), (0.42, 0.010), (-0.42, 0.010)], mat="metal")]
    C.append(place(aerial_mount(0.9), (0.445, -0.86, 1.395), (0.1, 0.35, 1)))
    # plate at the back
    pl = join(plate(rrect(0.30, 0.135, 0.012, 2), 0.008, 0.002, mat="accent"), text("W1DOW", 0.082, 0.004, "trim", 2, 0.0015).move(z=0.008))
    C.append(place(pl, (0, -2.055, 0.735), (0, -1, 0.05), (0, 0, 1)))
    C.append(box(0.32, 0.010, 0.152, 0.003, 1, "metal").move(0, -2.042, 0.735))
    for x in (-0.10, 0.10):
        C.append(box(0.03, 0.008, 0.27, 0.002, 1, "metal").move(x, -2.030, 0.735))
        for z in (0.63, 0.84):
            C.append(hexbolt(0.010, None, "metal", False).xf(T(x, -2.034, z), R("x", 90)))
    m = {"mount_roof": (0, -0.19, zr), "mount_left": (-0.855, ys, sh), "mount_right": (0.855, ys, sh), "mount_rear": (0, -1.62, zd),
         "exhaust_l": (-0.458, -1.18, 1.215), "exhaust_r": (0.458, -1.18, 1.215), "antenna": (0.457, -0.82, 1.505),
         "headlight_l": (-0.205, 2.045, 0.905), "headlight_r": (0.205, 2.045, 0.905)}
    return join(join(g), both(join(P)), join(C)), m


def wheel(front, side):
    if front:
        w = 0.30
        c = Carcass(RT, w, 0.235, 0.034)
        t = tread_pins(c, 21, 5, 0.034, 0.042)
        rim = rim_beadlock(0.235, w / 2, w / 2 * 0.30, 6, 10)
    else:
        w = 0.44
        c = Carcass(RT, w, 0.235, 0.058)
        t = tread_paddle(c, 13, 0.058)
        rim = rim_beadlock(0.235, w / 2, w / 2 * 0.42, 6, 10)
    return lay(join(c.skin(32), t, rim), side)


def main():
    k.reset()
    quick = "--quick" in sys.argv
    nz, _ = nose()
    ex, mounts = extras()
    parts = {"frame": frame(), "nose": nz, "sides": side_panels(), "susp": suspension(), "cockpit": cockpit(), "drive": drivetrain(), "extras": ex}
    for n, q in parts.items():
        print("  %-7s %6d" % (n, q.tris()))
    body = join(list(parts.values()))
    wh = {n: (wheel(y > 0, s), (x, y, RT)) for n, x, y, s in
          (("wheel_fl", -XF, AF, -1), ("wheel_fr", XF, AF, 1), ("wheel_rl", -XR, AR, -1), ("wheel_rr", XR, AR, 1))}
    write_car("widowmaker", body, wh, mounts, RT, ao_rays=16 if quick else 48, fit=4.2)


if __name__ == "__main__":
    main()
