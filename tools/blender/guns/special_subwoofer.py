"""Drop the Bass: two big woofers in a wedge that looks back over the car, an amplifier with a claim, fluffy dice.

One node `base` for the rear plate. The baffle faces back and up, towards the driver's camera.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402
from mathutils import Vector  # noqa: E402

W = 0.445                                   # half width of the box
SIDE = np.array([(-0.275, 0.052), (0.205, 0.052), (0.205, 0.600), (0.020, 0.600)])       # seen from the right, (y, z)
A, D_ = SIDE[0], SIDE[3]
FACE = float(np.linalg.norm(D_ - A))        # height of the baffle along its slope
LEAN = math.degrees(math.atan2(D_[0] - A[0], D_[1] - A[1]))
RW = 0.190                                  # basket of a woofer
CX, CY = 0.216, 0.034                       # their middle on the baffle


def slope(g, out=0.0):
    """Put a part that lies flat on XY (z = out of the baffle) on the baffle; y = 0 is its middle."""
    m = (A + D_) / 2
    c, s = math.cos(rad(LEAN)), math.sin(rad(LEAN))
    f = np.array([[1, 0, 0, 0], [0, s, -c, m[0]], [0, c, s, m[1]], [0, 0, 0, 1.0]])
    return g.xf(f, T(0, 0, out))


def lacquer(w, h, holes):
    """Front board with extra points in the open, so that the shade under a rim stays under the rim."""
    from mathutils.geometry import delaunay_2d_cdt
    pts, edges = [], []

    def ring(p):
        o = len(pts)
        pts.extend([tuple(map(float, q)) for q in p])
        edges.extend([(o + i, o + (i + 1) % len(p)) for i in range(len(p))])

    ring(rrect(2 * w, 2 * h))
    for x, y, r, n in holes:
        ring(circle(r, n) + (x, y))
    free = lambda x, y, m: abs(x) < w - m and abs(y) < h - 0.012 and all(math.hypot(x - a, y - b) > r + m for a, b, r, _ in holes)      # noqa: E731
    for x, y, r, n in holes:
        for q in circle(r + 0.036, max(10, int(n * 0.8))) + (x, y):
            if free(q[0], q[1], 0.0345):
                pts.append((float(q[0]), float(q[1])))
    for y in (-h + 0.016, h - 0.016):
        pts += [(x, y) for x in np.linspace(-w + 0.040, w - 0.040, 7)]
    v, _, f, *_ = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-5)
    v = np.array([(q[0], q[1]) for q in v])
    keep = []
    for t in f:
        c = v[list(t)].mean(0)
        if all(math.hypot(c[0] - a, c[1] - b) > r * 0.985 for a, b, r, _ in holes):
            a, b, c = v[list(t)][:3]
            keep.append(tuple(t) if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0 else tuple(t)[::-1])
    return Geo(np.column_stack([v, np.zeros(len(v))]), keep, "red", 30, 0.3)


def cabinet():
    t = 0.020
    g = []
    o = rounded(SIDE, [0.012, 0.012, 0.020, 0.012], 2)
    for s in (-1, 1):
        g.append(xplate(o, s * W - (t if s > 0 else 0), s * W + (0 if s > 0 else t), 0.004, mat="rubber"))
    # top, floor, front
    y0, z0 = D_
    g.append(box(2 * W - 2 * t, 0.205 - y0 - 0.006, t, mat="rubber").move(0, (0.205 + y0) / 2, z0 - t / 2))
    g.append(box(2 * W - 2 * t, 0.470, t, mat="rubber").move(0, -0.030, 0.052 + t / 2))
    g.append(box(2 * W - 2 * t, t, 0.530, mat="rubber").move(0, 0.205 - t / 2, 0.325))
    # dark room behind the cones
    inner = [(-0.165, 0.074), (0.180, 0.074), (0.180, 0.578), (0.100, 0.578)]
    g.append(xplate(inner, -W + t, W - t, 0, mat="trim", wear=0))
    # baffle in lacquer
    w, h = W - t - 0.001, FACE / 2 - 0.012
    g.append(slope(lacquer(w, h, [(-CX, CY, RW - 0.012, 26), (CX, CY, RW - 0.012, 26), (0, 0.236, 0.043, 14), (0, -0.168, 0.043, 14)]), -0.006))
    # button-tufted velour round the opening
    for s in (-1, 1):
        g.append(slope(gk.limb(gk.round_ends([((s * (w - 0.012), -h + 0.005, 0.000), 0.030, 0.022, 2.4), ((s * (w - 0.012), h - 0.005, 0.000), 0.030, 0.022, 2.4)], 0.3, 1), 8, "red", up=(1, 0, 0), ang=80, wear=0)))
    # chrome on the corners
    for sx in (-1, 1):
        for (y, z), a in zip(SIDE, (62, 0, 0, -28)):
            g.append(corner(sx, y, z))
    return join(g)


def corner(sx, y, z):
    """Pressed corner cap with two rivets."""
    cy, cz = SIDE.mean(0)
    dy, dz = np.sign(cy - y), np.sign(cz - z)
    x = sx * W
    pts = [(y - dy * 0.004, z - dz * 0.004), (y + dy * 0.066, z - dz * 0.004), (y + dy * 0.060, z + dz * 0.016), (y + dy * 0.016, z + dz * 0.060), (y - dy * 0.004, z + dz * 0.066)]
    if y == A[0]:       # the acute one at the bottom of the baffle
        pts = [(y - 0.006, z - 0.004), (y + 0.080, z - 0.004), (y + 0.070, z + 0.018), (y + 0.052, z + 0.055), (y + 0.030, z + 0.072)]
    elif y == D_[0]:
        pts = [(y - 0.003, z + 0.004), (y + 0.066, z + 0.004), (y + 0.058, z - 0.018), (y + 0.012, z - 0.054), (y - 0.032, z - 0.062)]
    g = [xplate(ccw(np.array(pts)), x - (0.030 if sx > 0 else 0.005), x + (0.005 if sx > 0 else 0.030), 0.002, mat="chrome")]
    c = np.mean(pts, 0)
    g.append(rivet(0.007, "metal", 6).rot("y", 90 * sx).move(x + sx * 0.0045, c[0], c[1]))
    return join(g)


def woofer(s, tear=False):
    """Basket, half-roll surround, cone and dust cap."""
    r = RW
    n = 26
    g = [lathe([(r - 0.016, -0.010), (r, -0.004), (r, 0.009), (r - 0.007, 0.014), (r - 0.020, 0.012), (r - 0.022, 0.006)], n, "metal", caps=NO, ang=35)]
    q = r - 0.020
    g.append(lathe([(q, 0.006), (q - 0.004, 0.018), (q - 0.014, 0.0245), (q - 0.026, 0.020), (q - 0.033, 0.004)], n, "rubber", caps=NO, ang=80, wear=0.4))
    q -= 0.032
    g.append(lathe([(q, 0.005), (0.100, -0.022), (0.060, -0.058)], n, "yellow", caps=NO, ang=40, wear=0.3))
    g.append(lathe([(0.064, -0.054), (0.056, -0.034), (0.038, -0.022), (0.018, -0.0165), (0, -0.015)], 18, "chrome", caps=NO, ang=80))
    for i in range(8):
        a = rad(22.5 + 45 * i)
        g.append(rivet(0.0085, "chrome", 6).move((r - 0.0085) * math.cos(a), (r - 0.0085) * math.sin(a), 0.012))
    # three chrome bars and a ring keep feet out
    zr = 0.034
    if not tear:
        g.append(torus(0.088, 0.0042, 20, 4, "chrome").move(0, 0, zr))
        for i in range(3):
            a = 90 + 120 * i
            p = [((r - 0.008), 0, 0.012), ((r - 0.014), 0, 0.028), (r - 0.034, 0, zr), (0.088, 0, zr)]
            g.append(tube(p, 0.0042, 5, mat="chrome", up=(0, 1, 0), wear=1).rot("z", a))
    else:
        # somebody's foot went in here before
        a = rad(128)
        c = np.array((0.103 * math.cos(a), 0.103 * math.sin(a), 0))
        for j, (t, l, wd) in enumerate(((172, 0.046, 0.030), (88, 0.044, 0.028))):
            d = np.array((math.cos(rad(t)), math.sin(rad(t)), 0))
            q = gk.duct(c - d * l, c + d * l, wd, (0, 0, 1), 0.0016, "metal", 5 + 4 * j, n=5)
            q.v[:, 2] += np.interp(np.hypot(q.v[:, 0], q.v[:, 1]), [0.060, 0.100, 0.137, 0.150], [-0.058, -0.022, 0.005, 0.019]) + 0.0012 + 0.0016 * j     # follows the cone
            g.append(q)
    return slope(join(g).move(s * CX, CY, 0), 0.0)


def port(y):
    return slope(lathe([(0.0555, -0.001), (0.0555, 0.005), (0.050, 0.010), (0.042, 0.005), (0.038, -0.012), (0.037, -0.070)], 16, "chrome", caps=NO, ang=70).move(0, y, 0), -0.004)


def badge():
    t = gk.text("Tinnitus", 1.0, 0.010, "chrome", 1, 0.0, "CENTER", SCRIPT)
    t = gk.fit(t, w=0.232)
    lo, hi = t.bounds()
    t.v[:, 2] = (t.v[:, 2] - lo[2]) / (hi[2] - lo[2]) * 0.009
    return slope(join(t.wear(0.6), flat(rrect(0.200, 0.003), "chrome", 0.004).move(0.006, -0.040, 0)).move(0, -0.250, 0), -0.0055)


def amplifier():
    """Too much heat sink for the truth on its label."""
    w, d, h = 0.520, 0.150, 0.062
    z = 0.600 + 0.010
    y = 0.113
    g = [bevel(box(w, d, h * 0.45, mat="metal"), 0.004, 1).move(0, 0, h * 0.225)]
    for i in range(9):
        yy = -d / 2 + 0.010 + i * (d - 0.020) / 8
        for s in (-1, 1):
            g.append(box(0.118, 0.0055, h * 0.60, mat="metal").move(s * (w / 2 - 0.066), yy, h * 0.70))
    g.append(bevel(box(0.262, d, h * 0.62, mat="chrome"), 0.005, 1).move(0, 0, h * 0.70))
    top = h * 1.01
    g.append(flat(rounded([(-0.118, -0.060), (0.118, -0.060), (0.118, 0.060), (-0.118, 0.060)], 0.010, 2), "trim", 0.0008).move(0, 0, top))
    top += 0.0010
    g.append(gk.words("1 000 000 W*", "yellow", ANTON, w=0.206, h=0.044, z=0.0006).move(0, 0.027, top))
    g.append(gk.words("*IF STRUCK BY LIGHTNING", "white", BEBAS, w=0.200, h=0.016, z=0.0006).move(0, -0.014, top))
    for i in range(6):
        g.append(box(0.026, 0.010, 0.003, mat="glow" if i < 5 else "red").move(-0.080 + 0.032 * i, -0.040, top + 0.001))
    # terminals and fuses on the end that faces the driver
    for i, m in enumerate(("red", "trim", "trim", "red")):
        g.append(lathe([(0.0095, 0), (0.0095, 0.016), (0.007, 0.019), (0, 0.019)], 7, m, caps=NO, ang=40).rot("x", 90).move((-0.105, -0.055, 0.055, 0.105)[i], -d / 2, h * 0.52))
    for x in (-w / 2 + 0.018, w / 2 - 0.018):
        for yy in (-d / 2 + 0.018, d / 2 - 0.018):
            g.append(box(0.026, 0.026, 0.018, mat="rubber").move(x, yy, -0.005))
    return join(g).move(0, y, z)


def cap():
    """Capacitor with a voltmeter that is always worried."""
    g = [gk.capacitor(0.042, 0.150, "trim", 14, "chrome", False) if False else join(
        lathe([(0.040, 0), (0.043, 0.004), (0.043, 0.128), (0.040, 0.134), (0.034, 0.134), (0.032, 0.130), (0, 0.130)], 16, "chrome", caps=NO, ang=35),
        lathe([(0.0436, 0.030), (0.0436, 0.104)], 16, "trim", caps=NO))]
    g.append(gk.wrap_y(gk.words("88.8 V", "glow", BEBAS, w=0.050, z=0.0), 0.0444, 0.02).rot("x", 90) if False else Geo())
    for s in (-1, 1):
        g.append(lathe([(0.007, 0.128), (0.007, 0.150), (0, 0.152)], 6, "brass", caps=NO).move(s * 0.016, 0, 0))
    return join(*[q for q in g if len(q.f)])


def dice():
    """Fluffy dice on a cord from the amplifier."""
    g = []
    pips = {1: [(0, 0)], 2: [(-1, 1), (1, -1)], 3: [(-1, 1), (0, 0), (1, -1)], 5: [(-1, 1), (1, 1), (0, 0), (-1, -1), (1, -1)], 6: [(-1, 1), (-1, 0), (-1, -1), (1, 1), (1, 0), (1, -1)]}
    for i, (at, rot, faces) in enumerate((((W + 0.052, 0.015, 0.420), (14, 0, 24), (6, 5, 3)), ((W + 0.058, 0.105, 0.365), (-9, 0, -16), (1, 2, 6)))):
        s = 0.086
        d = bevel(box(s, s, s, mat="white", wear=0), 0.014, 2)
        for v, m in zip(faces, (gk.side(1, s / 2 + 0.0004, 0, 0), gk.back(0, -s / 2 - 0.0004, 0), np.eye(4))):
            if v == faces[2]:
                m = T(0, 0, s / 2 + 0.0004)
            for px_, py_ in pips[v]:
                d = join(d, flat(circle(0.0075, 7) + (px_ * 0.021, py_ * 0.021), "trim", 0.0010).xf(m))
        d = d.rot("x", rot[0]).rot("z", rot[2]).move(*at)
        g.append(d)
        g.append(gk.cable([(0.262, 0.120, 0.640), (0.320, 0.100 + 0.02 * i, 0.616), (0.400, 0.070 + 0.03 * i, 0.6125), (W + 0.003, 0.050 + 0.05 * i, 0.609), (at[0] - 0.010, at[1] + 0.012, at[2] + 0.120), (at[0], at[1], at[2] + 0.040)], 0.0036, 4, 3, "red"))
    return join(g)


def lettering():
    g = []
    c, s = math.cos(rad(LEAN)), math.sin(rad(LEAN))
    for sd in (-1, 1):
        a = join(gk.words("THIS SIDE", "white", STENCIL, w=0.190, h=0.040).move(0, 0.052, 0), gk.words("LOUD", "white", STENCIL, w=0.190, h=0.070).move(0, -0.012, 0))
        ar = flat([(-0.095, -0.080), (0.035, -0.080), (0.035, -0.100), (0.095, -0.070), (0.035, -0.040), (0.035, -0.060), (-0.095, -0.060)], "white", 0.0012)
        if sd > 0:      # it has to point back to the baffle on both sides
            ar = ar.xf(R("y", 180)).move(0, 0, 0.0024)
        g.append(join(a, ar).xf(gk.side(sd, W + 0.0006, 0.030, 0.212)))
    st = join(flat(rounded([(-0.076, -0.027), (0.076, -0.027), (0.076, 0.027), (-0.076, 0.027)], 0.007, 1), "yellow", 0.0008), gk.words("NO REQUESTS", "trim", BEBAS, w=0.130, h=0.036, z=0.0014))
    g.append(st.rot("z", 7).xf(gk.side(-1, W + 0.0006, 0.098, 0.420)))
    return join(g)


def footing():
    g = [gk.square_foot(0.480, 0.400, 0.014, 0.045, 0.0165)]
    for x in (-0.165, 0.165):
        for y in (-0.110, 0.110):
            g.append(lathe([(0.030, 0.012), (0.034, 0.018), (0.034, 0.026), (0.024, 0.032), (0.024, 0.036), (0.034, 0.042), (0.034, 0.054)], 10, "rubber", caps=NO, ang=40).move(x, y, 0))
    # light from below, as the law forbids
    for s in (-1, 1):
        g.append(rod((s * (W - 0.030), -0.215, 0.042), (s * (W - 0.030), 0.175, 0.042), 0.0085, 6, "glow", wear=0))
        for y in (-0.150, 0.110):
            g.append(box(0.024, 0.012, 0.020, mat="chrome").move(s * (W - 0.030), y, 0.044))
    g.append(rod((-0.330, -0.248, 0.042), (0.330, -0.248, 0.042), 0.0085, 6, "glow", wear=0))
    # straps down to the plate
    for s in (-1, 1):
        g.append(box(0.040, 0.180, 0.006, mat="metal").rot("z", 0).move(s * 0.216, -0.020, 0.049))
    return join(g)


def wiring():
    g = []
    y, z = 0.232, 0.330
    g.append(bevel(box(0.150, 0.036, 0.092, mat="plastic"), 0.005, 1).move(0.170, y - 0.008, z))
    g.append(join(flat(rrect(0.128, 0.046), "yellow", 0.0008), gk.words("CH 10: DROP", "trim", BEBAS, w=0.112, z=0.0014)).xf(gk.fore(0.170, y + 0.0102, z + 0.010)))
    g.append(gk.cable([(0.100, y, z + 0.030), (0.060, y + 0.030, z + 0.110), (0.020, y + 0.010, z + 0.230), (0.010, 0.190, 0.640)], 0.005, 5, 3, "trim"))
    g.append(gk.cable([(0.236, y - 0.004, z + 0.040), (0.262, y + 0.012, z + 0.130), (0.258, y + 0.014, z + 0.240), (0.270, y + 0.018, z + 0.420)], 0.0034, 4, 3, "trim"))
    # fat leads from the amplifier into the box
    ye = 0.113 - 0.075 - 0.016
    zt = 0.610 + 0.062 * 0.52
    for x, x1, m in ((-0.105, -0.304, "red"), (-0.055, -0.268, "rubber"), (0.055, 0.268, "rubber"), (0.105, 0.304, "red")):
        e = slope(Geo(np.array([(x1, 0.262, 0.0)]), [], "red")).v[0]
        nr = np.array((0, -math.cos(rad(LEAN)), math.sin(rad(LEAN))))
        g.append(gk.cable([(x, ye + 0.004, zt), (x + (x1 - x) * 0.03, ye - 0.030, zt + 0.002), (x + (x1 - x) * 0.25, ye - 0.066, zt + 0.005), (x + (x1 - x) * 0.66, ye - 0.082, zt - 0.002), (x + (x1 - x) * 0.94, ye - 0.082, zt - 0.026), tuple(e + nr * 0.026), tuple(e - nr * 0.012)], 0.0085, 6, 3, m))
        g.append(slope(lathe([(0.016, -0.006), (0.016, 0.004), (0.011, 0.008)], 8, "rubber", caps=NO).move(x1, 0.262, 0), -0.004))
    return join(g)


def main():
    gk.reset()
    base = join(cabinet(), woofer(-1), woofer(1, True), port(0.236), port(-0.168), badge(), amplifier(), dice(), lettering(), footing(), wiring(),
                cap().move(-0.345, 0.110, 0.600), join(gk.band(gk.ring_y(0.046, 0, 12), 0.018, 0.003, "metal")).rot("x", 90).move(-0.345, 0.110, 0.640))
    write_nodes("special_subwoofer", {"base": (base, (0, 0, 0), None)}, folder=k.OUT_GUNS, empties=[("muzzle", (0, 0, 0.35), "base")], reach=0.28, ao_gain=0.85)


if __name__ == "__main__":
    main()
