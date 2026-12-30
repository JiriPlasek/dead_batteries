"""Divorce Papers: a solicitor's filing cabinet. The drawer hangs open at the back, the letterbox at the front serves the papers."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402

ZP = 0.215
W = 0.198                        # half width of the cabinet
Z0, Z1 = 0.070, 0.366            # bottom and top
Y0, Y1 = -0.290, 0.215           # rear opening and front face
AX = (Z0 + Z1) / 2               # where the paper leaves
YD = -0.575                      # drawer front
YW, XW, RW = 0.352, 0.172, 0.080  # pitching wheels
TIP = 0.665


def rect(w, h, r=0.0, seg=2, at=(0, 0)):
    return rrect(w, h, r, seg) + np.asarray(at, float)


def loop(p, w, mat, z=0.0010):
    """Painted line just inside a closed outline."""
    p = ccw(np.asarray(p, float))
    q = inset2(p, w)
    n = len(p)
    return Geo(np.c_[np.r_[p, q], np.full(2 * n, z)], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat, 30, -1)


def safe_line(w, h, r=0.022, t=0.0036):
    """Gold line with bitten corners, as on an old safe."""
    p = []
    for sx, sy, a in ((1, 1, 270), (-1, 1, 0), (-1, -1, 90), (1, -1, 180)):
        for i in range(4):
            b = rad(a - 30 * i)
            p.append((sx * w / 2 + r * math.cos(b), sy * h / 2 + r * math.sin(b)))
    return loop(p, t, "accent")


def cabinet():
    h = Z1 - Z0
    o, i = rect(2 * W, h, 0.016, 2), rect(2 * W - 0.022, h - 0.022, 0.008, 1)
    g = [gk.dice(yplate(o, Y0, Y1, 0, [i], mat="trim").move(0, 0, AX), ys=np.linspace(Y0, Y1, 6)[1:-1])]
    slot = rect(0.226, 0.066, 0.010, 1)
    g.append(yplate(rect(2 * W - 0.020, h - 0.020), Y1 - 0.016, Y1 - 0.004, 0, [slot], mat="trim").move(0, 0, AX))
    for y in (Y0, Y1):             # brass frames at both ends
        g.append(yplate(rect(2 * W + 0.012, h + 0.012, 0.020, 2), y - 0.009, y + 0.009, 0.004, [rect(2 * W - 0.030, h - 0.030, 0.010, 1)], mat="brass").move(0, 0, AX))
    # letter plate with its flap held open
    g.append(yplate(rect(0.290, 0.118, 0.016, 2), Y1 - 0.004, Y1 + 0.007, 0.003, [slot], mat="brass").move(0, 0, AX))
    f = join(zplate(rect(0.216, 0.060, 0.008, 1), -0.003, 0.003, 0.0015, mat="brass"), gk.words("LETTERS", "trim", SLAB, h=0.022, z=0.0040, thin=0.02))
    g.append(f.move(0, 0.032, 0).rot("x", 24).move(0, Y1 + 0.008, AX + 0.040))
    g.append(rod((-0.106, Y1 + 0.009, AX + 0.040), (0.106, Y1 + 0.009, AX + 0.040), 0.0055, 6, "brass"))
    for s in (-1, 1):
        t = [safe_line(0.372, 0.236)]
        t.append(gk.words("SPLITT, DOWNE", "accent", OLDFACE, w=0.316, thin=0.02).move(0, 0.062, 0))
        t.append(gk.words("& MIDDLE", "accent", OLDFACE, w=0.196, thin=0.02).move(0, 0.014, 0))
        t.append(gk.words("SOLICITORS", "accent", BEBAS, w=0.166).move(0, -0.030, 0))
        t.append(flat(rect(0.236, 0.0030), "accent", 0.0010).move(0, -0.053, 0))
        t.append(gk.words("NO WIN. STILL A FEE.", "accent", BEBAS, w=0.236).move(0, -0.076, 0))
        g.append(join(t).xf(gk.side(s, W, -0.078, AX)))
    # red tape, literally: it holds the battery on
    y = 0.150
    p = [(-W - 0.003, y, Z0 - 0.003), (W + 0.003, y, Z0 - 0.003), (W + 0.003, y, Z1 + 0.003), (0.062, y, Z1 + 0.003), (0.055, y, Z1 + 0.055), (-0.055, y, Z1 + 0.055), (-0.062, y, Z1 + 0.003), (-W - 0.003, y, Z1 + 0.003)]
    g.append(gk.band(p, 0.030, 0.003, "red", True, 0.15, up=(0, 1, 0)))
    b = [box(0.104, 0.100, 0.050, 0.006, 1, "plastic"), box(0.1055, 0.060, 0.034, mat="yellow")]
    g.append(join(b).move(0, y - 0.005, Z1 + 0.026))
    for s, a in ((-1, 24), (1, -20)):       # bow
        q = [(0, 0, 0), (0.026, 0, 0.026), (0.056, 0, 0.030), (0.062, 0, 0.012), (0.036, 0, 0.004), (0, 0, 0.002)]
        g.append(gk.band([(s * x, 0, z) for x, _, z in q], 0.024, 0.0025, "red", False, 0.15, up=(0, 1, 0)).rot("z", a).move(0, y, Z1 + 0.057))
        q = [(0, 0, 0.004), (0.030, 0, 0.006), (0.062, 0, -0.008), (0.078, 0, -0.030)]
        g.append(gk.band([(s * x, 0, z) for x, _, z in q], 0.022, 0.0025, "red", False, 0.15, up=(0, 1, 0)).rot("z", a - s * 60).move(0, y, Z1 + 0.055))
    g.append(box(0.022, 0.026, 0.014, 0.004, 1, "red").move(0, y, Z1 + 0.061))
    # wax seal with ribbon ends, both flanks
    for s in (-1, 1):
        a = [flat([(-0.022, 0.0), (-0.002, 0.0), (-0.010, -0.070), (-0.020, -0.060), (-0.032, -0.066)], "red", 0.0016), flat([(0.002, 0.0), (0.022, 0.0), (0.034, -0.058), (0.022, -0.055), (0.014, -0.066)], "red", 0.0022),
             gk.patina(lathe([(0.030, 0), (0.031, 0.006), (0.025, 0.010), (0.019, 0.0075), (0, 0.0075)], 11, "red", caps=NO, ang=40), 0.004, 60, 3)]
        g.append(join(a).xf(gk.side(s, W, y, AX - 0.030)).move(s * 0.003, 0, 0))
    return join(g)


def tab(txt, mat):
    """Index tab facing whoever is behind the gun."""
    t = gk.words(txt, "trim" if mat != "red" else "white", BEBAS, h=0.019, z=0.0022)
    w = max(0.056, gk.span(t)[0] + 0.016)
    return join(zplate([(-w / 2, -0.016), (w / 2, -0.016), (w / 2 - 0.005, 0.015), (-w / 2 + 0.005, 0.015)], -0.0014, 0.0014, 0, mat=mat), t).xf(gk.back(0, 0, 0))


def drawer():
    g = []
    zc = 0.203
    # front: panel, line, label frame, cup pull
    fw, fh = 0.372, 0.236
    g.append(yplate(rect(fw, fh, 0.012, 2), YD - 0.022, YD, 0.005, mat="trim").move(0, 0, zc))
    a = [safe_line(0.318, 0.182, 0.018, 0.0034)]
    a.append(zplate(rect(0.224, 0.088, 0.008, 1), 0, 0.008, 0.0025, [rect(0.204, 0.068, 0.004, 1)], mat="brass").move(0, 0.046, 0))
    a.append(flat(rect(0.206, 0.070), "paper", 0.0024).move(0, 0.046, 0))
    a.append(gk.words("HALF OF", "trim", MARKER, h=0.021, z=0.0036, thin=0.018).move(0, 0.063, 0))
    a.append(gk.words("EVERYTHING", "trim", MARKER, w=0.178, z=0.0036, thin=0.018).move(0, 0.032, 0))
    for z in (0.0052, -0.0022):
        a.append(flat([(-0.052, z - 0.002), (0.050, z - 0.0045), (0.052, z - 0.001), (-0.050, z + 0.0018)], "red", 0.0044).move(0, 0.062, 0))
    for x in (-0.106, 0.106):
        a.append(rivet(0.0048, "brass", 6).move(x, 0.046, 0.007))
    n, m = 9, 4
    v = []
    for j in range(m + 1):
        for i in range(n):
            u, w = PI * i / (n - 1), PI / 2 * j / m
            v.append((0.066 * math.cos(u), 0.046 * math.sin(u) * math.sin(w), 0.004 + 0.036 * math.sin(u) ** 0.7 * math.cos(w)))
    cup = Geo(v, [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(m) for i in range(n - 1)], "brass", 60, 1)
    cup = gk.outward(cup, (0, 0, 0))
    a.append(join(thicken(cup.clean(), 0.0035), zplate(rect(0.152, 0.016, 0.006, 1), 0, 0.004, 0.0012, mat="brass").move(0, 0.048, 0)).move(0, -0.066, 0))
    g.append(join(a).xf(gk.back(0, YD - 0.022, zc)))
    # box and runners
    yi = Y0 + 0.10
    for s in (-1, 1):
        g.append(box(0.010, yi - YD, 0.168, mat="metal").move(s * 0.163, (YD + yi) / 2, 0.172))
        g.append(box(0.012, 0.300, 0.026, mat="chrome").move(s * 0.176, YD + 0.165, 0.176))
        g.append(rod((s * 0.163, YD, 0.258), (s * 0.163, yi, 0.258), 0.0065, 5, "metal"))
    g.append(box(0.330, yi - YD, 0.008, mat="metal").move(0, (YD + yi) / 2, 0.090))
    # hanging files, too many of them
    rnd = random.Random(8)
    names = [("HOUSE", "yellow", -0.098), ("CAR", "white", -0.018), ("DOG", "red", 0.052), ("KNIVES", "yellow", 0.104), ("KIDS (YOURS)", "white", -0.070)]
    n = 8
    for i in range(n):
        y = YD + 0.024 + i * 0.0325
        lean = rnd.uniform(-6, 7)
        up = rnd.uniform(-0.006, 0.010)
        f = [box(0.306, 0.0035, 0.176, mat=("fabric", "accent")[i % 2]).move(0, 0, 0.088),
             box(0.282, 0.0130, 0.176, mat="paper").move(rnd.uniform(-0.006, 0.006), 0.0105, 0.088 + rnd.uniform(0.008, 0.020)),
             box(0.328, 0.0050, 0.007, mat="chrome").move(0, 0, 0.174)]
        if i % 2 == 0 or i == 7:
            t, mt, x = names[(i // 2) if i < 7 else 4]
            f.append(tab(t, mt).move(x, -0.001, 0.192))
        g.append(join(f).rot("x", lean).move(0, y, 0.096 + up))
    # sheets trying to leave
    for x, y, a, b, c in ((-0.080, YD + 0.075, 12, -8, 0.054), (0.070, YD + 0.140, -16, 10, 0.066), (0.020, YD + 0.205, 8, -14, 0.048)):
        g.append(sheet(0.150, 0.210, 0.020, 3).rot("x", 90).rot("y", a).rot("x", b).move(x, y, 0.262 + c))
    return join(g)


def sheet(w, ln, curl, n=4, mat="paper", t=0.0016):
    """Loose sheet in XY, curling up towards +Y."""
    v, f = [], []
    for j in range(n + 1):
        q = j / n
        for x in (-0.5, 0.0, 0.5):
            v.append((x * w, (q - 0.5) * ln, curl * (q * q - 0.25) + 0.05 * curl * math.cos(3 * x)))
    for j in range(n):
        for i in range(2):
            f.append((j * 3 + i, j * 3 + i + 1, (j + 1) * 3 + i + 1, (j + 1) * 3 + i))
    return thicken(Geo(v, f, mat, 50, 0.2), t)


def launcher():
    """Two wheels and a tray: a tennis ball machine for bad news."""
    g = []
    lo, hi = AX - 0.046, AX + 0.036
    half = [(0.186, Y1 - 0.002), (0.222, YW - 0.020), (0.216, YW + 0.034), (0.186, YW + 0.054), (0.128, YW + 0.072), (0.106, YW + 0.092), (0.102, 0.520)]
    out = [(x, y) for x, y in half] + [(-x, y) for x, y in half[::-1]]
    g.append(zplate(rounded(out, [0, 0.03, 0.02, 0.02, 0.01, 0.01, 0.012, 0.012, 0.01, 0.01, 0.02, 0.02, 0.03, 0], 1), lo - 0.010, lo, 0.0025, mat="metal"))
    for s in (-1, 1):
        g.append(box(0.006, 0.050, 0.040, mat="metal").move(s * 0.104, Y1 + 0.028, lo + 0.018))
        g.append(box(0.006, 0.064, 0.030, mat="metal").move(s * 0.099, 0.486, lo + 0.013))
        # arm over the wheel
        a = [(math.cos(q) * 0.036 + XW, math.sin(q) * 0.036 + YW) for q in np.linspace(0, PI, 7)]
        q = [(0.128, Y1 + 0.004), (0.198, Y1 + 0.004)] + a
        if s < 0:
            q = [(-x, y) for x, y in q[::-1]]
        g.append(zplate(q, hi, hi + 0.009, 0.002, mat="metal"))
        g.append(xplate([(Y1 + 0.005, hi), (Y1 + 0.005, hi - 0.034), (Y1 + 0.011, hi - 0.034), (Y1 + 0.050, hi)], -0.004, 0.004, mat="metal").move(s * 0.163, 0, 0))
        g.append(bolt(0.0085, None, "chrome").move(s * 0.148, Y1 + 0.024, hi + 0.009))
        g.append(bolt(0.0085, None, "chrome").move(s * 0.182, Y1 + 0.024, hi + 0.009))
        # wheel
        w = [lathe([(0.044, -0.022), (0.060, -0.028), (0.075, -0.024), (RW, -0.012), (RW, 0.012), (0.075, 0.024), (0.060, 0.028), (0.044, 0.022)], 16, "rubber", caps=NO, ang=42, wear=0.6),
             lathe([(0.012, -0.030), (0.020, -0.026), (0.030, -0.014), (0.046, -0.018), (0.046, 0.018), (0.030, 0.014), (0.020, 0.026), (0.012, 0.030)], 10, "brass", caps=NO, ang=40)]
        g.append(join(w).move(s * XW, YW, (lo + hi) / 2))
        g.append(rod((s * XW, YW, lo - 0.022), (s * XW, YW, hi + 0.012), 0.0095, 7, "chrome"))
        g.append(place(gk.nyloc(0.014, "chrome"), (s * XW, YW, lo - 0.010), (0, 0, -1)))
        # motor with its bell on top
        m = [lathe([(0.026, 0), (0.030, 0.006), (0.030, 0.018)], 12, "trim", caps=NO, ang=40),
             lathe([(0.036, 0.018), (0.041, 0.021), (0.041, 0.030)], 14, "red", caps=(True, False), ang=40),
             lathe([(0.041, 0.030), (0.041, 0.056), (0.036, 0.064), (0.012, 0.067), (0.012, 0.075), (0, 0.076)], 14, "metal", caps=NO, ang=40)]
        g.append(join(m).move(s * XW, YW, hi + 0.009))
        for i, c in enumerate(("red", "rubber", "yellow")):
            x = s * (0.145 + 0.013 * i)
            g.append(lead([(s * (XW - 0.012 + 0.012 * i), YW - 0.026, hi + 0.016), (x, YW - 0.070, hi + 0.026), (x, Y1 + 0.012, hi + 0.070), (x * 0.96, Y1 - 0.012, Z1 + 0.020), (s * (0.090 + 0.008 * i), 0.160 + 0.004 * i, Z1 + 0.012), (s * 0.050, 0.150, Z1 + 0.018)], 0.0052, c, 4, 1))
    return join(g)


def bundle():
    """The next set of papers, on its way out."""
    y0 = 0.255
    ln = TIP - y0 - 0.010
    g = []
    rnd = random.Random(4)
    for i in range(5):
        s = sheet(0.186 - 0.003 * i, ln - 0.010 * (4 - i), 0.004 + 0.010 * i, 4, t=0.0085 if i < 4 else 0.0030)
        s = s.rot("z", rnd.uniform(-1.6, 1.6)).move(0, (y0 + TIP) / 2 + 0.004 * i, AX - 0.032 + 0.0105 * i)
        g.append(s)
    zt = AX - 0.032 + 0.042 + 0.0022
    t = [gk.words("DIVORCE", "trim", OLDFACE, w=0.150, z=0, thin=0.02).move(0, 0.066, 0)]
    for i in range(5):
        w = (0.150, 0.138, 0.150, 0.146, 0.090)[i]
        t.append(flat([(-0.075, -0.0022), (-0.075 + w, -0.0022), (-0.075 + w, 0.0022), (-0.075, 0.0022)], "trim", 0).move(0, 0.034 - 0.015 * i, 0))
    t = gk.dice(join(t), ys=(-0.04, 0.0, 0.05, 0.07, 0.09))
    c = (y0 + TIP) / 2 + 0.016
    q = (t.v[:, 1] + c - 0.008 - (y0 + TIP) / 2 - 0.0) / ln + 0.5
    t.v = np.c_[t.v[:, 0], t.v[:, 1] + c, zt + 0.044 * (q * q - 0.25) + 0.0022]
    g.append(t)
    # ribbon and seal
    y = TIP - 0.052
    z1 = zt + 0.044 * (0.90 ** 2 - 0.25) + 0.002
    zb = AX - 0.040
    p = [(-0.096, y, zb + 0.006), (0.096, y, zb + 0.006), (0.097, y, z1 - 0.002), (0, y, z1 + 0.001), (-0.097, y, z1 - 0.002)]
    g.append(gk.band(p, 0.020, 0.002, "red", True, 0.15, up=(0, 1, 0)))
    g.append(gk.patina(lathe([(0.025, 0), (0.026, 0.005), (0.021, 0.008), (0.016, 0.006), (0, 0.006)], 11, "red", caps=NO, ang=40), 0.003, 60, 5).rot("x", 8).move(0.040, y - 0.004, z1 + 0.000))
    return join(g)


def scales():
    """Justice, weighed."""
    y = -0.070
    zb = Z1 + 0.262
    tilt = 13.0
    g = [lathe([(0.058, 0), (0.060, 0.008), (0.044, 0.017), (0.026, 0.026), (0.014, 0.046), (0.012, 0.070), (0.018, 0.078), (0.018, 0.086), (0.0105, 0.094), (0.0095, 0.225), (0.017, 0.236), (0.017, 0.284), (0.010, 0.290), (0.012, 0.302), (0, 0.330)], 10, "brass", caps=NO, ang=45).move(0, y, Z1)]
    n = 9
    xs = np.linspace(-0.196, 0.196, n)
    path = [(x, 0, 0.016 * math.cos(PI * x / 0.196)) for x in xs]
    beam = [tube(path, 0.0085, 6, mat="brass", ang=60, wear=1, scale=[lerp(1.45, 0.62, abs(x) / 0.196) for x in xs])]
    for s in (-1, 1):
        beam.append(torus(0.010, 0.0032, 8, 4, "brass").rot("x", 90).move(s * 0.198, 0, -0.022))
    beam.append(xplate([(-0.004, -0.004), (0.004, -0.004), (0.0015, -0.070), (-0.0015, -0.070)], -0.0015, 0.0015, mat="red").rot("z", 90).move(0, -0.020, 0))
    beam.append(rod((0, -0.022, 0.002), (0, 0.022, 0.002), 0.008, 8, "chrome"))
    g.append(join(beam).rot("y", -tilt).move(0, y, zb))
    for s, load in ((-1, 1), (1, 0)):
        m = R("y", -tilt)
        e = (m @ np.array((s * 0.198, 0, -0.032, 1)))[:3] + (0, y, zb)
        zp = e[2] - 0.142
        pan = [lathe([(0, -0.016), (0.040, -0.013), (0.070, -0.001), (0.077, 0.001), (0.077, 0.004), (0.069, 0.004), (0.040, -0.008), (0, -0.011)], 14, "brass", caps=NO, ang=50)]
        for a in (90, 210, 330):
            q = np.array((0.074 * math.cos(rad(a)), 0.074 * math.sin(rad(a)), 0.003))
            pan.append(rod(q, (0.004 * math.cos(rad(a)), 0.004 * math.sin(rad(a)), 0.140), 0.0021, 3, "brass", wear=0))
        if load:
            h = [box(0.052, 0.046, 0.034, mat="white").move(0, 0, 0.017), yplate([(-0.033, 0.032), (0.033, 0.032), (0, 0.058)], -0.028, 0.028, mat="red"), box(0.010, 0.010, 0.022, mat="red").move(0.015, 0.008, 0.052),
                 box(0.011, 0.002, 0.020, mat="trim").move(0, -0.024, 0.010), box(0.010, 0.002, 0.009, mat="glass").move(-0.016, -0.024, 0.022), box(0.010, 0.002, 0.009, mat="glass").move(0.016, -0.024, 0.022)]
            pan.append(join(h).rot("z", 14).move(-0.004, 0.012, -0.010))
            for x, yy, k_ in ((0.030, -0.034, 5), (-0.018, -0.044, 3), (0.050, 0.004, 4)):
                pan.append(lathe([(0.013, 0), (0.013, 0.0055 * k_), (0, 0.0055 * k_)], 9, "accent", caps=NO, ang=40).move(x, yy, -0.008))
        else:
            o = rounded([(-0.016, 0.050), (-0.016, -0.004), (0.026, -0.022), (0.044, -0.010), (0.040, 0.010), (0.016, 0.016), (0.016, 0.050)], [0.002, 0.016, 0.012, 0.012, 0.010, 0.008, 0.002], 2)
            k_ = [zplate(o, -0.007, 0.007, 0.003, mat="red"), box(0.0335, 0.012, 0.0155, mat="white").move(0, 0.045, 0), box(0.034, 0.005, 0.0150, mat="white").move(0, 0.028, 0), zplate(rounded([(0.028, -0.0225), (0.0455, -0.012), (0.041, 0.008), (0.026, 0.000)], 0.003, 1), -0.0078, 0.0078, 0, mat="white")]
            pan.append(join(k_).rot("z", 65).rot("y", 10).move(-0.004, -0.004, 0.004))
        g.append(join(pan).move(e[0], e[1], zp))
    return join(g)


def main():
    gk.reset()
    parts = [gk.tongue(Z0 + 0.002, 0.072, 0.058), box(0.150, 0.200, 0.012, 0.003, 1, "metal").move(0, 0, Z0 - 0.006), cabinet(), drawer(), launcher(), bundle(), scales()]
    barrel = join(parts).move(0, 0, ZP)
    write_gun("divorce_papers", pintle(ZP, 0.115, inner=0.078), barrel, (0, 0, ZP), (0, TIP, ZP + AX))


if __name__ == "__main__":
    main()
