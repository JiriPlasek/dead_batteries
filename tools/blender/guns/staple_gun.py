"""Staple Gun: the all-steel hand tacker everybody's dad owned. A motor and crank now work the lever, a welded-on snout turns the staples forwards."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402
from carparts import motor_can  # noqa: E402

ZP = 0.21
W = 0.088


def staples(n=9, w=0.058, h=0.046, pitch=0.013, mat="chrome"):
    """Strip of staples: an upturned U with a groove between every two."""
    t = 0.0055
    pr = np.array([(-w / 2, -h), (-w / 2, 0), (w / 2, 0), (w / 2, -h), (w / 2 - t, -h), (w / 2 - t, -t), (-w / 2 + t, -t), (-w / 2 + t, -h)])
    one = yplate(pr[::-1], 0, pitch * 0.72, 0, mat=mat)
    return join([one.move(0, i * pitch, 0) for i in range(n)])


def body():
    out = rounded([(0.420, 0.082), (0.420, 0.418), (0.350, 0.470), (0.215, 0.470), (0.085, 0.366), (-0.500, 0.312), (-0.612, 0.262), (-0.612, 0.128), (-0.566, 0.082)],
                  [0.012, 0.05, 0.05, 0.05, 0.10, 0.10, 0.05, 0.03, 0.02], 3)
    hole = rounded([(0.082, 0.166), (-0.505, 0.166), (-0.545, 0.206), (-0.505, 0.246), (0.030, 0.296), (0.112, 0.262)], [0.04, 0.035, 0.03, 0.035, 0.05, 0.04], 3)
    g = [xplate(out, -W / 2, W / 2, 0.011, [hole], 2, "chrome")]
    # rolled lip round the finger opening
    for x in (-1, 1):
        g.append(tube([(x * W / 2, y, z) for y, z in hole], 0.0075, 6, closed=True, mat="chrome", wear=0.5))
    # pressed panels and rivets on the housing
    for x in (-1, 1):
        p = rounded([(0.150, 0.150), (0.392, 0.150), (0.392, 0.404), (0.338, 0.446), (0.228, 0.446), (0.150, 0.380)], 0.022, 2)
        q = xplate(p, 0, 0.006, 0.004, mat="chrome")
        g.append((q if x > 0 else q.mirror("x")).move(x * W / 2, 0, 0))
        for y, z in ((0.130, 0.118), (0.390, 0.118), (-0.560, 0.150), (-0.560, 0.262), (0.150, 0.420)):
            g.append(rivet(0.0135, "metal", 8).rot("y", 90 * x).move(x * W / 2, y, z))
    # magazine channel below, follower rod with its knob, staples showing at the back
    g.append(yplate(rrect(0.078, 0.052, 0.008, 1), -0.640, 0.400, 0.003, mat="metal").move(0, 0, 0.064))
    g.append(staples(9).move(0, -0.768, 0.090))
    g.append(rod((0, -0.840, 0.062), (0, -0.560, 0.062), 0.008, 6, "metal"))
    g.append(spring((0, -0.808, 0.062), (0, -0.645, 0.062), 0.0165, 0.0032, 6, 7, 3, "metal"))
    g.append(place(knob(0.030, 0.034, 14, "red"), (0, -0.836, 0.062), (0, -1, 0)))
    return join(g)


def snout():
    """Square steel duct welded over the nose, ends in the slot."""
    s = lambda y, w, h, z, r=0.010: [(a, y, b + z) for a, b in rrect(w, h, r, 2)]
    g = [loft([s(0.415, 0.100, 0.130, 0.160), s(0.470, 0.096, 0.112, 0.156), s(0.560, 0.086, 0.074, 0.150), s(0.650, 0.082, 0.060, 0.150)], mat="metal", ang=30)]
    g.append(yplate(rrect(0.100, 0.082, 0.010, 2), 0.640, 0.690, 0.006, [rrect(0.068, 0.030, 0.004, 1)], mat="chrome").move(0, 0, 0.150))
    g.append(yplate(rrect(0.070, 0.032), 0.645, 0.650, 0, mat="trim").move(0, 0, 0.150))
    g.append(staples(3, 0.056, 0.020, 0.012).move(0, 0.652, 0.160))
    q = rrect(0.106, 0.136, 0.012, 2)
    g.append(weld_bead([(a, 0.422, b + 0.160) for a, b in np.vstack([q, q[:1]])], 0.0085, 2, "metal", 4, 2.4))
    for x in (-1, 1):
        g.append(xplate(rounded([(0.330, 0.112), (0.520, 0.128), (0.520, 0.170), (0.330, 0.205)], 0.012, 1), 0, 0.008, 0.002, mat="metal").move(x * (W / 2 + 0.003) - (0.008 if x < 0 else 0), 0, 0))
        for y, z in ((0.352, 0.158), (0.400, 0.158)):
            g.append(hexbolt(0.011, None, "metal", False).rot("y", 90 * x).move(x * (W / 2 + 0.011), y, z))
    return join(g)


def lever():
    a = [(0.372, 0.452), (0.372, 0.505), (0.318, 0.548), (0.120, 0.560), (-0.250, 0.640), (-0.560, 0.692), (-0.640, 0.690), (-0.640, 0.655), (-0.560, 0.648), (-0.260, 0.590),
         (0.040, 0.488), (0.150, 0.440), (0.250, 0.420)]
    out = rounded(a, [0.02, 0.03, 0.05, 0.2, 0.3, 0.1, 0.016, 0.016, 0.1, 0.3, 0.15, 0.08, 0.05], 3)
    g = [xplate(out, -0.056, 0.056, 0.012, seg=2, mat="chrome")]
    g.append(gk.through_bolt((0.060, 0.300, 0.482), (-0.060, 0.300, 0.482), 0.020))
    # dipped grip with moulded ridges
    zc = pchip([(-0.64, 0.6725), (-0.56, 0.6695), (-0.42, 0.6455), (-0.30, 0.6235)])
    st = []
    for i in range(12):
        y = lerp(-0.300, -0.636, i / 11)
        q = 1.0 if i % 2 == 0 or i > 9 else 0.93
        st.append(((0, y, float(zc(y))), 0.124 * q, lerp(0.062, 0.052, i / 11) * q, 5))
    st += round_ends(st[-2:], 0.4, 2)[-2:]
    g.append(limb(st, 14, "red", ang=30, wear=0.6))
    return join(g)


def drive():
    """RC motor lying across the grip bar, crank disc and rod to the lever."""
    y, z = -0.250, 0.420
    m = motor_can(0.062, 0.150, 0, 16).rot("z", -90).move(-0.012, y, z)
    g = [m]
    # saddle that holds it to the bar
    s = 0.064
    p = [(-s - 0.030, z - 0.074), (-s, z - 0.074)] + [(s * math.cos(q), z + s * math.sin(q)) for q in np.linspace(PI, 0, 8)] + [(s, z - 0.074), (s + 0.030, z - 0.074)]
    for x in (-0.050, 0.020):
        g.append(gk.band([(x, y + a, b) for a, b in p], 0.026, 0.006, "metal", False, up=(1, 0, 0)))
    g.append(gk.box(0.094, 0.215, 0.012, 0.003, 1, "metal").xf(T(0, y, z - 0.082), R("x", 5)))
    for x in (-0.030, 0.030):
        for q in (-s - 0.016, s + 0.016):
            g.append(hexbolt(0.0095, None, "metal", False).move(x, y + q, z - 0.076 + q * 0.09))
    # crank, pin, rod
    xd = 0.086
    disc = lathe([(0.0, 0.0), (0.050, 0.0), (0.054, 0.004), (0.054, 0.014), (0.050, 0.018), (0.022, 0.018), (0.020, 0.026), (0, 0.026)], 18, "brass", caps=NO, ang=35)
    g.append(disc.rot("y", 90).move(xd, y, z))
    for k_ in range(4):
        a = rad(45 + 90 * k_)
        g.append(lathe([(0.009, 0.0185), (0, 0.0185)], 8, "trim", caps=NO).rot("y", 90).move(xd, y + 0.033 * math.cos(a), z + 0.033 * math.sin(a)))
    pin = np.array((xd + 0.030, y - 0.026, z + 0.030))
    top = np.array((xd + 0.030, -0.215, 0.6040))
    g.append(rod(pin - (0.014, 0, 0), pin + (0.014, 0, 0), 0.009, 8, "chrome"))
    g.append(rod((0.050, top[1], top[2]), top + (0.014, 0, 0), 0.010, 8, "chrome"))
    g.append(rod(pin, top, 0.0085, 6, "metal"))
    for e in (pin, top):
        g.append(place(lathe([(0.019, -0.009), (0.019, 0.009)], 10, "metal", caps=(True, True), ang=35), e, (1, 0, 0)))
        g.append(place(bolt(0.012, 0.007, "metal"), e + (0.014, 0, 0), (1, 0, 0)))
    # speed controller with fins on the left of the housing
    f = [box(0.034, 0.135, 0.100, 0.005, 1, "trim")]
    for i in range(6):
        f.append(box(0.016, 0.006, 0.088, 0, mat="accent").move(-0.024, -0.050 + i * 0.020, 0))
    g.append(join(f).move(-0.070, 0.272, 0.226))
    for i, (m_, dz) in enumerate((("red", 0.026), ("trim", -0.004), ("yellow", -0.030))):
        g.append(gk.cable([(-0.072, 0.205, 0.226 + dz), (-0.080, 0.130, 0.290 + dz), (-0.094, -0.060, 0.400 + dz * 0.4), (-0.108, y + 0.050, z + dz * 0.8), (-0.098, y + 0.012 * (i - 1), z + dz * 0.6)], 0.0075, 5, 3, m_))
    pth = [(-0.098, 0.272, 0.279), (0.0525, 0.272, 0.279), (0.0525, 0.272, 0.173), (-0.098, 0.272, 0.173)]
    g.append(ziptie(fillet(pth, 0.006, 1, closed=True), 0.014, 0.004, "white", 0.05, 0))
    return join(g)


def ammo():
    """Box of staples taped to the rear left."""
    c = np.array((-0.092, -0.440, 0.196))
    g = [box(0.092, 0.200, 0.128, 0.004, 1, "paper").move(*c)]
    g.append(flat(rrect(0.176, 0.052), "red", 0.0012).xf(T(c[0] - 0.046, c[1], c[2] + 0.018), R("z", 90), R("x", 90), R("y", 180)).filter(lambda a, n: True))
    t = fit(gk.text("STAPLES", 1.0, 0.001, "paper", 1, 0.0, "CENTER", ANTON).filter(lambda a, n: n[2] > 0.5), w=0.150).wear(-1)
    t.v[:, 2] = 0
    m = np.array([[0, 0, -1, c[0] - 0.0485], [-1, 0, 0, c[1]], [0, 1, 0, c[2] + 0.018], [0, 0, 0, 1.0]])
    g[1] = flat(rrect(0.176, 0.056), "red", 0.0).xf(T(0.0012, 0, 0), m)
    g.append(t.xf(m))
    g.append(flat(rrect(0.120, 0.010), "trim", 0.0).xf(T(0.001, 0, -0.045), m))
    for i, x in enumerate((-0.024, 0.0, 0.024)):
        g.append(staples(7, 0.022, 0.050, 0.0135).xf(T(c[0] + x, c[1] - 0.030 + 0.03 * i, c[2] + 0.078 + 0.006 * i), R("x", 6 * (i - 1))))
    # tape round box and body
    y0 = c[1] - 0.076
    p = [(0.049, y0, 0.150), (0.049, y0, 0.100), (-0.139, y0, 0.130), (-0.1395, y0, 0.262), (-0.044, y0, 0.263), (0.046, y0, 0.332), (0.049, y0, 0.320)]
    g.append(gk.band(p, 0.050, 0.004, "fabric", True, 0.5))
    return join(g)


def lettering():
    g = []
    for s in (1,):
        m = np.array([[0, 0, 1, W / 2 + 0.0065], [1, 0, 0, 0.268], [0, 1, 0, 0.300], [0, 0, 0, 1.0]])
        g.append(xplate(rrect(0.206, 0.066, 0.010, 2), 0, 0.004, 0.0015, mat="red").move(W / 2 + 0.004, 0.268, 0.336))
        t = fit(gk.text("STAPLETON", 1.0, 0.001, "white", 1, 0.0, "CENTER", ANTON).filter(lambda a, n: n[2] > 0.5), w=0.182).wear(-1)
        t.v[:, 2] = 0
        g.append(t.xf(T(0.0032, 0, 0.036), m))
    # punched label tape on the bar
    a = math.atan2(0.054, 0.585)
    lab = join(zplate(rrect(0.300, 0.036), 0, 0.002, 0, mat="trim"),
               fit(gk.text("OFFICE USE ONLY", 1.0, 0.001, "white", 1, 0.0, "CENTER", BEBAS).filter(lambda c, n: n[2] > 0.5), w=0.268).wear(-1).move(0, 0, 0.0012))
    m = np.array([[0, 0, 1, W / 2 + 0.0005], [1, 0, 0, -0.150], [0, 1, 0, 0.304], [0, 0, 0, 1.0]])
    g.append(lab.xf(m, R("z", math.degrees(a))))
    return join(g)


def mount():
    g = [tongue(0.034, 0.072, 0.056).move(0, -0.06, 0)]
    g.append(zplate(rounded([(-0.050, -0.170), (0.050, -0.170), (0.050, 0.170), (-0.050, 0.170)], 0.014, 2), 0.024, 0.038, 0.003, mat="metal"))
    for y in (-0.125, 0.125):
        top = 0.170 if y < 0 else 0.0
        if y < 0:
            p = fillet([(-0.054, y, 0.026), (0.054, y, 0.026), (0.054, y, 0.166), (-0.054, y, 0.166)], 0.010, 2, closed=True)
            g.append(gk.band(p, 0.034, 0.006, "metal"))
        else:
            for x in (-1, 1):
                g.append(xplate(rounded([(y - 0.030, 0.026), (y + 0.030, 0.026), (y + 0.022, 0.138), (y - 0.022, 0.138)], 0.010, 1), x * 0.0475 - 0.0035, x * 0.0475 + 0.0035, 0.0015, mat="metal"))
            g.append(gk.through_bolt((0.051, y, 0.114), (-0.051, y, 0.114), 0.013))
        for x in (-1, 1):
            g.append(hexbolt(0.011, None, "metal", False).rot("x", 180).move(x * 0.036, y * 0.62, 0.024))
    return join(g)


def main():
    gk.reset()
    barrel = join([f() for f in (body, snout, lever, drive, ammo, lettering, mount)]).move(0, 0.06, ZP)
    write_gun("staple_gun", pintle(ZP, 0.115, inner=0.078), barrel, (0, 0, ZP), (0, 0.752, ZP + 0.150))


if __name__ == "__main__":
    main()
