"""Glue Gun: a craft-shop glue gun with a motor feeding the stick, run off a model car battery, dripping all over itself."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402
from carparts import lipo, motor_can  # noqa: E402

ZP = 0.285
AX = 0.175
GLUE = "bone"
RS = 0.043


def drip(p, r, ln, n=8, mat=GLUE):
    """Hanging drop: thin neck, fat end."""
    pr = [(0.0, -ln), (r * 0.62, -ln + r * 0.25), (r, -ln + r * 0.95), (r * 0.72, -ln + r * 2.0), (r * 0.34, -ln * 0.42), (r * 0.42, -r * 0.4), (r * 1.1, 0.0)]
    return lathe(pr, n, mat, caps=NO, ang=180, wear=0).move(*p)


def body():
    st = [((0, -0.436, AX + 0.004), 0.118, 0.134, 3.0), ((0, -0.428, AX + 0.004), 0.134, 0.152, 3.0), ((0, -0.385, AX + 0.003), 0.156, 0.184, 3.3), ((0, -0.200, AX), 0.176, 0.216, 3.6),
          ((0, 0.060, AX + 0.002), 0.178, 0.220, 3.6), ((0, 0.250, AX), 0.166, 0.194, 3.4), ((0, 0.385, AX), 0.142, 0.156, 3.0), ((0, 0.428, AX), 0.128, 0.136, 2.8), ((0, 0.438, AX), 0.112, 0.118, 2.6)]
    g = [limb(st, 22, "white", ang=50)]
    w = pchip([(s[0][1], s[1] / 2) for s in st[1:-1]])
    for x in (-1, 1):
        # louvres over the heater
        base = rounded([(0.150, AX - 0.044), (0.330, AX - 0.040), (0.330, AX + 0.040), (0.150, AX + 0.048)], 0.016, 2)
        yaw = -math.degrees(math.atan2(float(w(0.33) - w(0.15)), 0.18)) * x
        pl = xplate(np.array(base) - (0.24, AX), -0.004, 0.0035, 0.0015, mat="trim")
        q = [pl if x > 0 else pl.mirror("x")]
        for i in range(6):
            y = -0.068 + i * 0.0272
            q.append(box(0.010, 0.0105, 0.082 - 0.002 * i, 0.002, 1, "white").xf(T(x * 0.003, y, 0), R("x", 18), R("z", 24 * x)))
        g.append(join(q).xf(T(x * float(w(0.24)), 0.24, AX), R("z", yaw)))
        # screw wells
        for y, z in ((-0.385, AX + 0.052), (-0.040, AX - 0.078), (0.372, AX + 0.036), (-0.240, AX - 0.250)):
            ww = 0.051 if z < 0 else float(w(y))
            s = join(lathe([(0.0150, -0.002), (0.0150, 0.0015), (0.0112, 0.0015), (0.0100, -0.003), (0.0, -0.003)], 10, "trim", caps=NO, ang=30), box(0.017, 0.003, 0.0015, 0, mat="chrome").move(0, 0, -0.0015),
                     box(0.003, 0.017, 0.0015, 0, mat="chrome").move(0, 0, -0.0015))
            g.append(s.rot("y", 90 * x).move(x * (ww - 0.001), y, z))
    # collar and black back plate
    g.append(ylathe([(0.050, -0.442), (0.062, -0.442), (0.064, -0.436), (0.064, -0.426)], 18, "trim", ang=35).move(0, 0, AX))
    g.append(ylathe([(0.0, -0.436), (0.052, -0.436)], 18, "trim").move(0, 0, AX).filter(lambda c, n: True))
    # heater light
    g.append(place(lathe([(0.017, 0), (0.017, 0.005), (0.012, 0.007)], 12, "trim", caps=NO, ang=35), (0, 0.120, AX + 0.108), (0, 0, 1)))
    g.append(place(lathe([(0.012, 0.005), (0.010, 0.011), (0, 0.013)], 10, "glow", caps=NO, ang=80), (0, 0.120, AX + 0.108), (0, 0, 1)))
    return join(g)


def handle():
    st = [((0, -0.172, AX - 0.050), 0.108, 0.215, 3.2), ((0, -0.198, AX - 0.112), 0.102, 0.170, 3.0), ((0, -0.222, AX - 0.178), 0.098, 0.138, 2.7), ((0, -0.242, AX - 0.255), 0.102, 0.142, 2.7),
          ((0, -0.258, AX - 0.325), 0.110, 0.156, 3.0), ((0, -0.263, AX - 0.348), 0.104, 0.148, 3.2), ((0, -0.264, AX - 0.354), 0.090, 0.132, 3.2)]
    g = [limb(st, 16, "white", ang=50)]
    # black palm insert with grooves
    for i in range(6):
        z = AX - 0.150 - i * 0.029
        y = float(pchip([(AX - 0.348, -0.263), (AX - 0.325, -0.258), (AX - 0.255, -0.242), (AX - 0.178, -0.222), (AX - 0.112, -0.198)])(z))
        d = float(pchip([(AX - 0.348, 0.148), (AX - 0.325, 0.156), (AX - 0.255, 0.142), (AX - 0.178, 0.138), (AX - 0.112, 0.170)])(z))
        a = np.linspace(-1.2, 1.2, 7)
        p = [(0.0515 * math.copysign(abs(math.sin(q)) ** 0.72, q), y - (d / 2 + 0.0012) * abs(math.cos(q)) ** 0.72, z) for q in a]
        g.append(sweep(p, [(-0.003, -0.0080), (0.003, -0.0080), (0.003, 0.0080), (-0.003, 0.0080)], normals=np.tile((0, 0, 1.0), (7, 1)), mat="trim", ang=60, wear=0.2, caps=False))
    # trigger
    tr = rounded([(-0.110, AX - 0.080), (-0.028, AX - 0.080), (-0.034, AX - 0.120), (-0.068, AX - 0.170), (-0.072, AX - 0.205), (-0.054, AX - 0.250), (-0.070, AX - 0.262), (-0.140, AX - 0.215), (-0.140, AX - 0.150)],
                 [0, 0.01, 0.03, 0.04, 0.03, 0.012, 0.012, 0.03, 0.02], 2)
    g.append(shell(tr, 0.066, 0.009, 2, "red"))
    # cord grip and cord up to the battery
    g.append(lathe([(0.020, 0.0), (0.017, -0.014), (0.0195, -0.018), (0.0165, -0.030), (0.018, -0.034), (0.013, -0.048)], 10, "rubber", caps=NO, ang=35).xf(T(0, -0.285, AX - 0.350), R("x", -38)))
    p = [(0, -0.302, AX - 0.375), (-0.014, -0.352, AX - 0.408), (-0.050, -0.415, AX - 0.350), (-0.090, -0.420, AX - 0.240), (-0.118, -0.372, AX - 0.120), (-0.122, -0.330, AX - 0.045), (-0.118, -0.292, AX - 0.012)]
    g.append(gk.cable(p, 0.0100, 7, 4, "rubber"))
    return join(g)


def nozzle():
    y0 = 0.434
    g = [ylathe([(0.055, y0), (0.057, y0 + 0.006), (0.057, y0 + 0.030), (0.052, y0 + 0.034), (0.036, y0 + 0.036)], 18, "trim", ang=35),
         ylathe([(0.036, y0 + 0.034), (0.036, y0 + 0.062)], 6, "brass", ang=30),
         ylathe([(0.044, y0 + 0.058), (0.046, y0 + 0.064), (0.040, y0 + 0.110), (0.030, y0 + 0.146), (0.026, y0 + 0.148), (0.022, y0 + 0.140)], 18, "red", caps=(True, False), ang=40),
         ylathe([(0.024, y0 + 0.140), (0.0195, y0 + 0.176), (0.0155, y0 + 0.205), (0.0105, y0 + 0.207), (0.009, y0 + 0.190), (0.0, y0 + 0.190)], 14, "brass", ang=35)]
    # years of glue: skirt, runs and strings
    rnd = random.Random(5)
    n = 14
    v = []
    for q, (rr, y) in enumerate(((0.0160, y0 + 0.202), (0.0235, y0 + 0.186), (0.0275, y0 + 0.165), (0.0310, y0 + 0.150))):
        for i in range(n):
            a = TAU * i / n
            w = 0.006 * math.sin(3 * a + q) + 0.010 * max(0, -math.sin(a)) * q / 3
            r_ = rr + (0.004 if q in (1, 2) else 0.0008) * (1 + 0.6 * math.sin(2 * a + 1.3))
            v.append((r_ * math.cos(a), y - w, r_ * math.sin(a)))
    f = [(q * n + (i + 1) % n, q * n + i, (q + 1) * n + i, (q + 1) * n + (i + 1) % n) for q in range(3) for i in range(n)]
    g.append(gk.outward(Geo(v, f, GLUE, 180, 0), (0, 0, 0), (0, 1, 0)))
    g.append(drip((0, y0 + 0.192, -0.014), 0.0125, 0.070))
    g.append(drip((0.004, y0 + 0.150, -0.026), 0.0095, 0.040))
    g.append(drip((-0.006, y0 + 0.060, -0.040), 0.0110, 0.052))
    g.append(tube([(0.002, y0 + 0.206, 0.0), (0.004, y0 + 0.222, -0.008), (0.006, y0 + 0.229, -0.030), (0.004, y0 + 0.231, -0.075)], 0.0030, 5, mat=GLUE, wear=0, scale=[2.4, 1.3, 0.8, 1.5]))
    return join(g).move(0, 0, AX)


def drips():
    """Runs over the casing."""
    g = []
    for x, y, z, r, ln in ((0.056, 0.360, AX - 0.050, 0.011, 0.045), (-0.050, 0.300, AX - 0.070, 0.013, 0.060), (0.020, 0.405, AX - 0.062, 0.010, 0.050), (0.040, -0.430, AX - 0.050, 0.012, 0.055)):
        g.append(drip((x, y, z), r, ln))
    for x, y, z, r, s in ((0.060, 0.345, AX - 0.045, 0.026, (0.5, 1, 1.1)), (0.030, 0.330, AX + 0.082, 0.024, (1.2, 1.3, 0.35)), (-0.018, 0.360, AX + 0.076, 0.018, (1.0, 1.5, 0.4)), (0.046, -0.424, AX - 0.040, 0.020, (0.8, 0.6, 1))):
        g.append(ball(r, 9, 5, GLUE).scale(*s).move(x, y, z).wear(0))
    return join(g)


def feed():
    """Glue stick, the motor that pushes it and three spares."""
    g = [ycyl(RS, -0.800, -0.430, 16, 0.006, 1, GLUE, wear=0).move(0, 0, AX)]
    # frame of two plates bolted to the back
    y = -0.500
    for x in (-1, 1):
        pl = rounded([(-0.395, AX - 0.052), (-0.395, AX + 0.056), (-0.470, AX + 0.110), (-0.540, AX + 0.112), (-0.552, AX + 0.030), (-0.545, AX - 0.062), (-0.470, AX - 0.076)], 0.016, 2)
        g.append(xplate(pl, x * 0.083 - 0.0045, x * 0.083 + 0.0045, 0.002, mat="metal"))
        g.append(hexbolt(0.0125, None, "metal", False).rot("y", 90 * x).move(x * 0.0875, -0.412, AX + 0.036))
        g.append(hexbolt(0.0125, None, "metal", False).rot("y", 90 * x).move(x * 0.0875, -0.412, AX - 0.036))
    wheel = place(knob(0.036, 0.040, 22, "brass", 0.16, 0.0), (-0.020, y, AX + RS + 0.032), (1, 0, 0))
    g.append(wheel)
    g.append(rod((-0.094, y, AX + RS + 0.032), (0.090, y, AX + RS + 0.032), 0.0085, 8, "chrome"))
    g.append(motor_can(0.050, 0.120, 0, 14).rot("z", 90).move(0.150, y, AX + RS + 0.032))
    g.append(place(lathe([(0.026, -0.018), (0.026, 0.018)], 14, "metal", caps=(True, True), ang=35), (0, y + 0.004, AX - RS - 0.027), (1, 0, 0)))
    g.append(rod((-0.092, y + 0.004, AX - RS - 0.027), (0.092, y + 0.004, AX - RS - 0.027), 0.0075, 6, "chrome"))
    for s in (-1, 1):
        g.append(nyloc(0.0125).rot("y", 90 * s).move(s * 0.0875, y + 0.004, AX - RS - 0.027))
    for i, m in enumerate(("red", "trim")):
        g.append(gk.cable([(0.206, y - 0.012 + 0.024 * i, AX + RS + 0.032), (0.232, y + 0.020 + 0.02 * i, AX + 0.080), (0.180, y + 0.130 + 0.02 * i, AX + 0.120), (0.080, y + 0.260, AX + 0.128 + 0.004 * i), (-0.040, y + 0.330 + 0.02 * i, AX + 0.120), (-0.090, -0.150 + 0.02 * i, AX + 0.080)],
                          0.0065, 5, 3, m))
    # spares under a rubber band, on top
    for i, (x, z) in enumerate(((-0.040, 0.0), (0.040, 0.0), (0.0, 0.066))):
        g.append(ycyl(0.0375, -0.345 + 0.018 * i, 0.035 + 0.018 * i, 14, 0.005, 1, GLUE, wear=0).move(x, 0, AX + 0.146 + z))
    return join(g)


def straps():
    g = []
    for y in (-0.270, -0.030):
        w = 0.0895
        p = fillet([(-w, y, AX - 0.086), (-w, y, AX + 0.090), (-0.082, y, AX + 0.150), (-0.030, y, AX + 0.250), (0.030, y, AX + 0.250), (0.082, y, AX + 0.150), (w, y, AX + 0.090), (w, y, AX - 0.086), (0.070, y, AX - 0.110), (-0.070, y, AX - 0.110)],
                   0.022, 2, closed=True)
        g.append(gk.band(p, 0.022, 0.0045, "red" if y > -0.1 else "rubber", True, 0.2))
    # battery on the left flank
    b = lipo(0.40, 0.150, 0.075, (-0.10, 0.10), "accent").xf(T(-0.088, -0.110, AX + 0.004), R("y", -90))
    g.append(b.filter(lambda c, n: c[1] < 0.105))
    return join(g)


def lettering():
    m = np.array([[0, 0, 1, 0.0905], [1, 0, 0, -0.150], [0, 1, 0, AX + 0.028], [0, 0, 0, 1.0]])
    t = fit(gk.text("Crafty", 1.0, 0.001, "red", 1, 0.0, "CENTER", SCRIPT).filter(lambda a, n: n[2] > 0.5), w=0.186).wear(-1)
    t.v[:, 2] = 0
    s = fit(gk.text("DO NOT LICK NOZZLE", 1.0, 0.001, "trim", 1, 0.0, "CENTER", BARLOW).filter(lambda a, n: n[2] > 0.5), w=0.150).wear(-1)
    s.v[:, 2] = 0
    return join(t.xf(m, R("z", 6)), s.xf(m, T(0.004, -0.056, 0)))


def mount():
    g = [tongue(0.052, 0.072, 0.058)]
    w = 0.099
    p = fillet([(-w, 0.075, AX - 0.010), (-w, 0.075, 0.046), (w, 0.075, 0.046), (w, 0.075, AX - 0.010)], 0.026, 3)
    g.append(gk.band(p, 0.120, 0.010, "metal", False, up=(0, 1, 0)))
    for x in (-1, 1):
        for y in (0.040, 0.110):
            g.append(hexbolt(0.0135, None, "metal").rot("y", 90 * x).move(x * (w + 0.005), y, AX - 0.030))
    for y in (0.040, 0.110):
        g.append(hexbolt(0.0135, None, "metal", False).rot("x", 180).move(-0.066 if y < 0.05 else 0.066, y, 0.041))
    g.append(weld_bead([(-0.034, 0.030, 0.040), (0.034, 0.030, 0.040)], 0.007, 1, "metal", 4))
    # wire stand, folded forwards
    q = fillet([(0.058, 0.330, AX - 0.060), (0.058, 0.400, AX - 0.118), (0.050, 0.500, AX - 0.112), (-0.050, 0.500, AX - 0.112), (-0.058, 0.400, AX - 0.118), (-0.058, 0.330, AX - 0.060)], 0.018, 2)
    g.append(tube(q, 0.0065, 6, mat="chrome", wear=0.3))
    return join(g)


def main():
    gk.reset()
    barrel = join([f() for f in (body, handle, nozzle, drips, feed, straps, lettering, mount)]).move(0, 0, ZP)
    write_gun("glue_gun", pintle(ZP, 0.115, inner=0.078, gussets=3), barrel, (0, 0, ZP), (0, 0.645, ZP + AX))


if __name__ == "__main__":
    main()
