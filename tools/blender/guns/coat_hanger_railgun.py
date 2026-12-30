"""Coat-Hanger Railgun: two copper rails, five dry-cleaner's hangers, sixteen capacitors, no supervision."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402

ZP = 0.215
AX = 0.205
RX = 0.046              # half the rail gap
PT = 0.100              # top of the plank


def hanger(w=0.50, wire=0.0072, mat="white", hook=1):
    """Wire hanger in XY, bar along X on y = 0, hook up."""
    h = w * 0.262
    r = 0.045 * w / 0.5
    n = 5
    loop = fillet([(0.010, h, 0), (-w / 2, 0.022, 0), (-w / 2 + 0.004, 0, 0), (w / 2 - 0.004, 0, 0), (w / 2, 0.022, 0), (-0.010, h, 0)], [0, 0.020, 0.010, 0.010, 0.020, 0], 2)
    g = [tube(loop, wire, n, mat=mat, wear=0.35)]
    # twisted neck
    p = []
    for i in range(4):
        y = h - 0.004 + 0.011 * i
        p += [(wire * 1.25, y), (wire * 1.95, y + 0.0040), (wire * 1.25, y + 0.0085)]
    g.append(ylathe(p, 6, mat, ang=70, wear=0.4))
    y0 = h + 0.040
    a = np.linspace(rad(-38), rad(196), 9)
    c = np.array((0.0, y0 + 0.030 + r))
    pts = [(0, h + 0.010, 0), (0, y0, 0), (0.006 * hook, y0 + 0.012, 0)]
    arc = [(c[0] + hook * r * math.cos(t) * 1.0, c[1] + r * math.sin(t), 0) for t in a]
    pts += arc
    g.append(tube(pts, wire, n, mat=mat, wear=0.35))
    return join(g)


def peg():
    """Clothes peg pointing along +Y, jaws at the origin end, 0.13 long."""
    g = []
    for s in (-1, 1):
        o = [(0.000, 0.002), (0.030, 0.004), (0.050, 0.002), (0.130, 0.014), (0.130, 0.024), (0.050, 0.0155), (0.000, 0.0125)]
        g.append(xplate(ccw(np.array([(y, s * z) for y, z in o])), -0.0135, 0.0135, 0, mat="wood"))
    g.append(rod((-0.017, 0.050, 0), (0.017, 0.050, 0), 0.0085, 7, "metal"))
    for s in (-1, 1):
        g.append(box(0.020, 0.0045, 0.0045, mat="metal").move(0, 0.022, s * 0.0135))
    return join(g)


def pencil(ln=0.17, r=0.0095):
    """Pencil along X."""
    g = [lathe([(r, 0.030), (r, ln - 0.024)], 6, "yellow", caps=NO, ang=30, wear=0.6), lathe([(0.003, 0.008), (r * 0.98, 0.030)], 6, "wood", caps=NO, ang=30),
         lathe([(0, 0), (0.003, 0.008)], 6, "trim", caps=NO, ang=60), lathe([(r * 1.02, ln - 0.024), (r * 1.02, ln - 0.010)], 8, "metal", caps=NO, ang=60),
         lathe([(r * 0.95, ln - 0.010), (r * 0.95, ln), (r * 0.7, ln + 0.003), (0, ln + 0.003)], 8, "red", caps=NO, ang=50)]
    return join(g).move(0, 0, -ln / 2).rot("y", 90)


def rails():
    g = []
    y0, y1 = -0.180, 0.800
    for s in (-1, 1):
        # copper bar, flared at the front like a hook
        g.append(box(0.012, y1 - y0 - 0.03, 0.026, 0.0025, 1, "copper").move(s * RX, (y0 + y1) / 2 - 0.015, AX))
        p = fillet([(s * RX, y1 - 0.040, AX), (s * RX, y1 - 0.012, AX), (s * (RX + 0.050), y1 + 0.036, AX + 0.006), (s * (RX + 0.074), y1 + 0.006, AX + 0.010)], [0, 0.030, 0.022, 0], 3)
        g.append(tube(p, 0.0090, 6, mat="copper", wear=0.8))
        # hangers: bar on the rail, leaning out
        ln = 0.485
        for i, yc in enumerate((0.068, 0.556)):
            lean = 24
            m = T(s * (RX + 0.012), yc, AX + 0.004) @ R("y", s * lean) @ gk.side(s, 0, 0, 0)
            g.append(hanger(ln, hook=1).xf(m))
            if i == 0:           # paper cover from the cleaner's
                h = ln * 0.262
                tri = [(-ln / 2 + 0.040, 0.004), (ln / 2 - 0.040, 0.004), (ln / 2 - 0.044, 0.018), (0.030, h - 0.008), (-0.030, h - 0.008), (-ln / 2 + 0.044, 0.018)]
                pp = zplate(ccw(np.array(tri)), -0.0095, 0.0095, 0, mat="paper", wear=0.3)
                a = gk.words("DRY", "red", ANTON, w=0.085, h=0.036, z=0.0104).move(0, 0.078, 0)
                b = gk.words("CLEAN ONLY", "red", ANTON, w=0.215, h=0.040, z=0.0104).move(0, 0.032, 0)
                g.append(join(pp, a, b).xf(m))
        # tape at every joint
        for j, y in enumerate((-0.150, 0.300, 0.326, 0.772)):
            q = [np.array([(s * (RX + 0.005) + 0.0165 * math.cos(t), yy, AX + 0.002 + 0.0195 * math.sin(t)) for t in np.arange(8) * TAU / 8]) for yy in (y - 0.017, y, y + 0.017)]
            g.append(gk.tape(q, 0.0022, "fabric" if j % 2 else "trim", seed=j + int(s) + 4, skew=0.004))
        for y in (0.460, 0.640):      # clothes pegs, because they were there
            g.append(peg().rot("z", 90).rot("y", 90 + 4 * s).rot("z", 180).move(s * (RX + 0.006), y, AX + 0.004))
    # pencils keep the rails apart
    for i, y in enumerate((0.170, 0.400, 0.715)):
        g.append(pencil().rot("z", 180 * (i % 2)).move(0.004 * (i - 1), y, AX - 0.024))
        for s in (-1, 1):
            q = [(s * RX + dx, y, AX + dz) for dx, dz in ((-0.014, -0.036), (0.014, -0.036), (0.014, 0.016), (-0.014, 0.016))]
            g.append(gk.band([(a, b + 0.010 * (1 if k_ % 2 else -1), c) for k_, (a, b, c) in enumerate(q)], 0.007, 0.003, "red", True, 0.1, up=(0, 1, 0)))
    # the next nail
    r = 0.0125
    g.append(ylathe([(0.0, -0.130), (0.030, -0.129), (0.030, -0.120), (r, -0.112), (r, 0.120), (0, 0.160)], 8, "chrome", ang=45).move(0, 0, AX))
    return join(g)


def bank():
    """Four by four cans in a crate bottom, copper straps zig-zag over the terminals."""
    g = []
    p = 0.086
    y0 = -0.545
    r, h = 0.0385, 0.150
    g.append(box(0.366, 0.366, 0.014, 0.003, 1, "wood").move(0, y0 + 1.5 * p, PT + 0.007))
    for s in (-1, 1):
        g.append(box(0.012, 0.366, 0.046, 0.003, 1, "wood").move(s * 0.180, y0 + 1.5 * p, PT + 0.023))
        g.append(box(0.372, 0.012, 0.046, 0.003, 1, "wood").move(0, y0 + 1.5 * p + s * 0.180, PT + 0.023))
    z = PT + 0.014
    rnd = random.Random(5)
    for i in range(4):
        for j in range(4):
            x, y = (i - 1.5) * p, y0 + j * p
            can = join(lathe([(r, 0), (r, h * 0.90), (r * 0.93, h * 0.925), (r, h * 0.955), (r * 0.96, h), (r * 0.84, h), (r * 0.82, h * 0.985)], 10, "trim", caps=NO, ang=40, wear=0.5),
                       lathe([(r * 0.83, h * 0.985), (0, h * 0.985)], 10, "metal", caps=NO, wear=0))
            a = [rad(q) for q in (-17, 17)]
            v = [((r + 0.0012) * math.cos(q), (r + 0.0012) * math.sin(q), zz) for zz in (h * 0.05, h * 0.89) for q in a]
            st = Geo(v, [(0, 1, 3, 2)], "accent" if (i + j) % 2 else "white", 60, 0.3)
            g.append(join(can, st).rot("z", rnd.uniform(-35, 35) + (0 if i > 1 else 180) ).move(x, y, z))
    zt = z + h
    for j in range(4):           # straps across, then links between the rows
        y = y0 + j * p
        g.append(box(3 * p + 0.034, 0.017, 0.0045, mat="copper").move(0, y, zt + 0.004))
        for i in range(4):
            g.append(bolt(0.0105, 0.007, "metal").rot("z", 17 * (i + j)).move((i - 1.5) * p, y, zt + 0.006))
        if j < 3:
            s = 1 if j % 2 else -1
            g.append(box(0.017, p, 0.0045, mat="copper").move(s * 1.5 * p, y + p / 2, zt + 0.008))
    # tie-down
    ym = y0 + 1.5 * p
    q = fillet([(-0.189, ym, PT + 0.006), (-0.189, ym, PT + 0.050), (-0.180, ym, zt + 0.004), (0.180, ym, zt + 0.004), (0.189, ym, PT + 0.050), (0.189, ym, PT + 0.006)], 0.010, 1)
    g.append(gk.band(q, 0.026, 0.0035, "yellow", False, 0.3, up=(0, 1, 0)))
    for s in (-1, 1):
        g.append(place(rivet(0.0080, "metal", 6), (s * 0.191, ym, PT + 0.020), (s, 0, 0)))
    return join(g), zt, y0


def switch(y):
    """Open knife switch on a board at the back."""
    g = [gk.patina(box(0.190, 0.018, 0.150, 0.003, 1, "wood"), 0.002, 8, 3).move(0, y, PT + 0.075)]
    z0, z1 = PT + 0.038, PT + 0.118
    a = 26
    for s in (-1, 1):
        x = s * 0.042
        for z in (z0, z1):
            g.append(box(0.026, 0.006, 0.030, mat="copper").move(x, y - 0.012, z))
            for t in (-1, 1):
                g.append(box(0.0040, 0.026, 0.024, mat="copper").move(x + t * 0.0062, y - 0.026, z))
        b = join(box(0.0065, 0.014, 0.112, mat="copper").move(0, 0, 0.056))
        g.append(b.rot("x", a).move(x, y - 0.030, z0))
        g.append(rod((x - 0.013, y - 0.030, z0), (x + 0.013, y - 0.030, z0), 0.0052, 6, "metal"))
    c = np.array((0, -math.sin(rad(a)), math.cos(rad(a))))
    p = np.array((0, y - 0.030, z0)) + c * 0.108
    g.append(box(0.112, 0.017, 0.012, 0.002, 1, "trim").rot("x", a).move(*p))
    g.append(place(lathe([(0.010, 0), (0.012, 0.010), (0.0165, 0.046), (0.0165, 0.060), (0.010, 0.070), (0, 0.071)], 10, "red", caps=NO, ang=50), p + c * 0.005, c))
    g.append(place(lathe([(0.0115, 0), (0.0115, 0.006), (0.0085, 0.006), (0.0085, 0.010), (0.006, 0.017), (0, 0.019)], 9, "glow", caps=NO, ang=60), (0.076, y - 0.009, z1), (0, -1, 0)))
    g.append(gk.sign(0.052, "bolt").xf(gk.back(-0.076, y - 0.0092, PT + 0.082)))
    return join(g)


def rig():
    g = [tongue(0.052, 0.072, 0.058)]
    g.append(gk.patina(box(0.128, 0.980, 0.044, 0.005, 1, "wood"), 0.0025, 6, 9).move(0, -0.092, PT - 0.022))
    g.append(box(0.120, 0.150, 0.007, 0.002, 1, "metal").move(0, 0, 0.0525))
    for x in (-0.046, 0.046):
        for y in (-0.055, 0.055):
            g.append(place(bolt(0.013, 0.009, "metal"), (x, y, 0.049), (0, 0, -1)))
    # posts that carry the rails: cotton reels
    for y in (-0.120, 0.310):
        for s in (-1, 1):
            z0, z1 = PT, AX - 0.013
            h = z1 - z0
            g.append(lathe([(0.027, 0), (0.027, h * 0.10), (0.017, h * 0.24), (0.017, h * 0.76), (0.027, h * 0.90), (0.027, h)], 11, "wood", caps=(False, True), ang=35).move(s * RX, y, z0))
            g.append(lathe([(0.0225, h * 0.22), (0.0235, h * 0.50), (0.0225, h * 0.78)], 11, "red" if s > 0 else "yellow", caps=NO, ang=70, wear=0.1).move(s * RX, y, z0))
    q = [np.array([(a, y, b) for a, b in ((0.0655, PT - 0.044), (0.0655, PT + 0.001), (0.0, PT + 0.003), (-0.0655, PT + 0.001), (-0.0655, PT - 0.044), (0.0, PT - 0.0465))]) for y in (0.205, 0.226, 0.250)]
    g.append(gk.tape(q, 0.0022, "fabric", seed=6, skew=0.006))
    # wire braces under the overhang
    for s in (-1, 1):
        g.append(tube([(s * 0.052, 0.330, PT - 0.030), (s * 0.052, 0.394, PT - 0.030), (s * RX, 0.600, AX - 0.018), (s * RX, 0.622, AX - 0.014)], 0.0056, 5, mat="metal", wear=0.2))
        g.append(place(bolt(0.011, 0.007, "metal"), (s * 0.064, 0.350, PT - 0.030), (s, 0, 0)))
    return join(g)


def leads(zt, y0):
    g = []
    p = 0.086
    for s, c, y in ((-1, "red", y0 + 3 * p), (1, "trim", y0 + 3 * p)):
        a = np.array((s * 1.5 * p, y, zt + 0.012))
        b = np.array((s * (RX + 0.012), -0.186, AX))
        g.append(gk.cable([a, a + (0, 0.034, 0.022), (s * 0.120, -0.200, zt + 0.010), (s * 0.090, -0.226, AX + 0.026), b + (0, -0.030, 0.0), b], 0.0125, 6, 4, c))
        g.append(place(lathe([(0.0155, 0), (0.0155, 0.030)], 8, "copper", caps=(True, True), ang=35), b + (0, -0.004, 0), (0, 1, 0)))
        g.append(place(lathe([(0.0150, 0), (0.0150, 0.022)], 8, "copper", caps=(True, True), ang=35), a - (0, 0.012, 0.003), (0, 1, 0.45)))
    g.append(gk.cable([(0.042, y0 - 0.050, PT + 0.128), (0.050, y0 - 0.040, zt + 0.006), (0.060, y0 - 0.006, zt + 0.016)], 0.0062, 5, 3, "red"))
    g.append(gk.cable([(-0.042, y0 - 0.050, PT + 0.128), (-0.054, y0 - 0.040, zt + 0.004), (-0.080, y0 - 0.006, zt + 0.016)], 0.0062, 5, 3, "yellow"))
    return join(g)


def main():
    gk.reset()
    b, zt, y0 = bank()
    parts = [rails(), b, switch(y0 - 0.060), rig(), leads(zt, y0)]
    barrel = join(parts).move(0, 0, ZP)
    write_gun("coat_hanger_railgun", pintle(ZP, 0.115, inner=0.078), barrel, (0, 0, ZP), (0, 0.805, ZP + AX))


if __name__ == "__main__":
    main()
