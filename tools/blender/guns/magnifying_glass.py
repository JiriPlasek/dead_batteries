"""The Magnifying Glass: a burning glass in a brass gimbal, a sun lamp behind it, ants on the way to it."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402

ZP = 0.215
AX = 0.350                       # optical axis above the pivot
YL = 0.340                       # plane of the lens
RL = 0.245                       # glass
R0, R1 = 0.286, 0.326            # outer gimbal ring
BZ = 0.104                       # top of the board
TIP = 0.800
C = np.array((0, YL, AX))


def lens_y(r, rl, sag):
    q = (rl * rl + sag * sag) / (2 * sag)
    return math.sqrt(q * q - r * r) - (q - sag)


def lens(rl, sag, n, edge=0.006, rows=5):
    """Biconvex glass standing across Y."""
    rs = [rl * math.sin(PI / 2 * i / (rows - 1)) for i in range(rows)]
    p = [(r, -edge - lens_y(r, rl, sag)) for r in rs] + [(r, edge + lens_y(r, rl, sag)) for r in rs[::-1]]
    return ylathe(p, n, "glass", ang=80, wear=0)


def hot(rl, sag, r0, r1, mat, n=14, edge=0.006, lift=0.0014):
    """Patch of light lying on both faces of a lens, from radius r0 to r1."""
    rs = [r0, (r0 + r1) / 2, r1]
    a = [(r, -edge - lens_y(r, rl, sag) - lift) for r in rs]
    b = [(r, edge + lens_y(r, rl, sag) + lift) for r in rs[::-1]]
    return join(ylathe(a, n, mat, ang=80, wear=0), ylathe(b, n, mat, ang=80, wear=0))


def ring(r0, r1, h, b, n, mat, plain=False):
    """Metal ring across Y; plain leaves the bevels off its outer edge."""
    p = [(r0, -h + b), (r0 + b, -h), (r1 - b, -h), (r1, -h + b), (r1, h - b), (r1 - b, h), (r0 + b, h), (r0, h - b)]
    if plain:
        p = p[:2] + [(r1, -h), (r1, h)] + p[6:]
    return ylathe(p + p[:1], n, mat, ang=35)


def ticks(r0, r1, n, skip=None, long_=4):
    g = []
    for i in range(n):
        a = 360.0 * i / n
        if skip and any(lo < a < hi for lo, hi in skip):
            continue
        c, s = math.cos(rad(a)), math.sin(rad(a))
        q = r0 if i % long_ == 0 else lerp(r0, r1, 0.5)
        w = 0.0016 if i % long_ else 0.0024
        g.append(flat([(q * c + w * s, q * s - w * c), (r1 * c + w * s, r1 * s - w * c), (r1 * c - w * s, r1 * s + w * c), (q * c - w * s, q * s + w * c)], "trim", 0.0008))
    return join(g)


def front(x, y, z):
    """XY artwork on a face looking to +Y."""
    return np.array([[-1, 0, 0, x], [0, 0, 1, y], [0, 1, 0, z], [0, 0, 0, 1.0]])


def glass():
    g = [lens(RL, 0.046, 32, rows=4), hot(RL, 0.046, 0, 0.046, "glow"), hot(RL, 0.046, 0.054, 0.060, "yellow", 18)]
    g.append(ring(0.236, 0.271, 0.024, 0.007, 32, "accent", True))
    g.append(ring(R0, R1, 0.017, 0.004, 36, "brass"))
    g.append(gk.ringwords("OBJECTS IN LENS ARE ON FIRE", "trim", BARLOW, 0.294, 0.024, 0.58).xf(gk.back(0, -0.017, 0)))
    g.append(gk.ringwords("LOOK CLOSER", "trim", BARLOW, 0.294, 0.024, 0.24).xf(front(0, 0.017, 0)))
    g.append(ticks(0.298, 0.318, 36, [(28, 152)]).xf(gk.back(0, -0.017, 0)))
    g.append(ticks(0.298, 0.318, 36, [(60, 120)]).xf(front(0, 0.017, 0)))
    for a in (90, 270):           # pins between the two rings
        d = np.array((math.cos(rad(a)), 0, math.sin(rad(a))))
        g.append(rod(d * 0.262, d * (R1 + 0.004), 0.011, 8, "chrome"))
        g.append(place(lathe([(0.020, 0), (0.020, 0.010), (0.011, 0.014), (0.011, 0.020), (0, 0.022)], 8, "chrome", caps=NO, ang=35), d * (R1 - 0.001), d))
    # handle
    a = 50.0
    d = np.array((math.cos(rad(a)), 0, math.sin(rad(a))))
    h = [lathe([(0.030, -0.006), (0.030, 0.004), (0.018, 0.014), (0.0165, 0.036), (0.024, 0.048), (0.025, 0.074), (0.022, 0.080)], 12, "brass", caps=NO, ang=40),
         lathe([(0.021, 0.079), (0.030, 0.087), (0.030, 0.095), (0.023, 0.106), (0.024, 0.120), (0.030, 0.158), (0.034, 0.210), (0.031, 0.268), (0.025, 0.306), (0.030, 0.317), (0.030, 0.327), (0.021, 0.336)],
               12, "wood", caps=NO, ang=50),
         lathe([(0.022, 0.333), (0.023, 0.341), (0.016, 0.351), (0.007, 0.356), (0, 0.357)], 12, "brass", caps=NO, ang=50)]
    g.append(place(join(h), d * R1, d))
    # three rods run to where it gets hot
    f = np.array((0, TIP - YL, 0))
    for a in (30, 150, 270):
        e = np.array((math.cos(rad(a)), 0, math.sin(rad(a))))
        p0 = e * 0.306 + (0, 0.015, 0)
        g.append(rod(p0, f + e * 0.027, 0.0068, 6, "brass", 0.0048))
        g.append(place(lathe([(0.0135, 0), (0.0135, 0.010), (0.0095, 0.019), (0, 0.020)], 8, "chrome", caps=NO, ang=40), p0, f + e * 0.027 - p0))
    q = [(0.024 + 0.0075 * math.cos(t), 0.011 * math.sin(t)) for t in np.linspace(-PI, PI, 6)]
    g.append(ylathe(q, 12, "trim", ang=60).move(*f))
    return join(g).move(*C)


def fork_():
    """Wishbone from the board to the trunnions, a knob on one side and a servo on the other."""
    g = [bevel(box(0.112, 0.120, 0.034, mat="brass"), 0.007, 1).move(0, 0.030, BZ + 0.017)]
    for s in (-1, 1):
        p = catmull([(s * 0.030, 0.012, BZ + 0.022), (s * 0.115, 0.040, 0.140), (s * 0.235, 0.105, 0.205), (s * 0.328, 0.205, 0.292), (s * 0.353, 0.290, 0.341), (s * 0.353, 0.345, AX)], 2)
        p = np.delete(p, [1, 9], 0)
        n = len(p)
        g.append(limb([(q, lerp(0.056, 0.036, i / (n - 1)), lerp(0.032, 0.020, i / (n - 1)), 2.6) for i, q in enumerate(p)], 8, "brass", up=(0, 0, 1), ang=50))
        g.append(place(lathe([(0.026, -0.013), (0.026, 0.013)], 12, "brass", ang=35), (s * 0.353, YL, AX), (1, 0, 0)))
        g.append(rod((s * 0.322, YL, AX), (s * 0.372, YL, AX), 0.0105, 8, "chrome"))
        for y in (0.000, 0.060):
            g.append(bolt(0.0095, None, "chrome").move(s * 0.042, y, BZ + 0.034))
    g.append(place(gk.knob(0.030, 0.026, 16, "brass"), (0.366, YL, AX), (1, 0, 0)))
    sv = gk.servo("plastic", lite=True).move(0, -0.045, 0).scale(0.70).xf(R("x", 62), R("y", 90)).move(-0.424, YL, AX)
    g.append(sv)
    g.append(lead([(-0.424, YL - 0.040, AX - 0.076), (-0.405, 0.235, 0.235), (-0.290, 0.140, 0.205), (-0.180, 0.070, 0.150), (-0.095, -0.020, BZ + 0.030), (-0.040, -0.180, BZ + 0.018), (-0.024, -0.300, BZ + 0.024)], 0.0065, "rubber", 4, 2))
    for q, d in (((-0.236, 0.106, 0.206), (-0.72, 0.42, 0.55)),):
        m = aim(unit(d), up=(0, 0, 1), at=q)
        e = np.array([(0.030 * math.cos(t), 0.026 * math.sin(t), 0) for t in np.arange(10) * TAU / 10])
        g.append(gk.ziptie(np.c_[e, np.ones(10)] @ m.T[:, :3], 0.009, 0.003, "trim", tail=0, head=3))
    return join(g)


def saddle(y, mat="brass"):
    """Slide that clamps on the rail."""
    return join(bevel(box(0.066, 0.044, 0.034, mat=mat), 0.004, 1).move(0, y, BZ + 0.021),
                place(lathe([(0.006, 0), (0.006, 0.012), (0.015, 0.014), (0.015, 0.024), (0, 0.025)], 9, "chrome", caps=NO, ang=35), (0.033, y, BZ + 0.021), (1, 0, 0)))


def lamp():
    g = [ylathe([(0.045, -0.425), (0.088, -0.402), (0.120, -0.362), (0.139, -0.308), (0.149, -0.302), (0.149, -0.292), (0.139, -0.290), (0.134, -0.300), (0.112, -0.358), (0.078, -0.392), (0.030, -0.408)], 22, "chrome", ang=42)]
    g[0].m = ["brass" if i < 22 * 6 else "chrome" for i in range(len(g[0].f))]
    g.append(ylathe([(0.013, -0.410), (0.016, -0.392), (0.034, -0.372), (0.037, -0.352), (0.026, -0.330), (0, -0.322)], 10, "glow", ang=80, wear=0))
    p = [(0, -0.548), (0.044, -0.548), (0.050, -0.540)]
    for i in range(4):
        y = -0.532 + i * 0.027
        p += [(0.045, y), (0.071, y + 0.004), (0.071, y + 0.011), (0.045, y + 0.015)]
    g.append(ylathe(p + [(0.052, -0.410)], 13, "metal", ang=35))
    # guard over the bulb
    for a in (45, 135):
        w = []
        for t in np.linspace(-1, 1, 5):
            w.append((0.143 * t * math.cos(rad(a)), -0.294 + 0.040 * (1 - t * t), 0.143 * t * math.sin(rad(a))))
        g.append(tube(w, 0.0036, 4, mat="chrome", wear=0.3))
    g = [q.move(0, 0, AX) for q in g]
    # stand
    g.append(saddle(-0.478))
    g.append(rod((0, -0.478, BZ + 0.036), (0, -0.478, AX - 0.040), 0.0135, 10, "chrome"))
    g.append(lathe([(0.021, 0), (0.024, 0.006), (0.024, 0.022), (0.021, 0.028)], 12, "brass", ang=40).move(0, -0.478, AX - 0.098))
    # enamel plate on the back, for whoever drives
    e = zplate(rrect(0.176, 0.112, 0.012, 1), 0, 0.006, 0.002, mat="white")
    t = [e, flat(rrect(0.164, 0.100, 0.008, 2), "red", 0.0072), flat(rrect(0.158, 0.094, 0.006, 2), "white", 0.0080)]
    for q, h, y in (("KEEP OUT OF", 0.021, 0.028), ("DIRECT", 0.026, 0.000), ("SUNLIGHT", 0.026, -0.030)):
        t.append(gk.words(q, "red", BEBAS, h=h, z=0.0088).move(0, y, 0))
    for x in (-0.075, 0.075):
        t.append(rivet(0.0048, "chrome", 6).move(x, 0, 0.006))
    g.append(join(t).xf(gk.back(0, -0.549, AX)))
    return join(g)


def condenser():
    y = -0.115
    g = [lens(0.088, 0.020, 18, 0.004, 3), hot(0.088, 0.020, 0, 0.026, "glow", 10, 0.004), ring(0.083, 0.102, 0.014, 0.004, 20, "brass")]
    g = [q.move(0, y, AX) for q in g]
    g.append(saddle(y))
    g.append(rod((0, y, BZ + 0.036), (0, y, AX - 0.100), 0.0105, 8, "chrome"))
    g.append(lathe([(0.017, 0), (0.019, 0.005), (0.019, 0.016), (0.012, 0.024)], 10, "brass", ang=40).move(0, y, AX - 0.122))
    return join(g)


def ant(seed=0, burnt=False):
    """Life size next to a toy car. Walks along +Y on z = 0."""
    rnd = random.Random(seed)
    m = "trim"
    g = []
    for c, r in (((0, -0.021, 0.015), (0.0100, 0.0150, 0.0092)), ((0, -0.001, 0.0135), (0.0048, 0.0098, 0.0050)), ((0, 0.017, 0.0150), (0.0078, 0.0086, 0.0066))):
        g.append(ball(1.0, 6, 4 if c[1] < -0.01 else 3, m).scale(*r).move(*c))
    for s in (-1, 1):
        for y, ky, fy in ((0.004, 0.012, 0.024), (0.0, 0.000, -0.003), (-0.005, -0.012, -0.028)):
            j = rnd.uniform(-0.004, 0.004)
            g.append(tube([(s * 0.002, y, 0.0135), (s * 0.015, ky + j, 0.0215), (s * 0.026, fy + j, 0.0)], 0.0013, 3, mat=m, caps=False, wear=0))
        g.append(tube([(s * 0.003, 0.023, 0.018), (s * 0.010, 0.032, 0.026), (s * 0.013, 0.044, 0.020)], 0.0009, 3, mat=m, caps=False, wear=0))
    return join(g).wear(0).scale(1.18)


def bar(p, q, w, mat, z=0.0010):
    p, q = np.asarray(p, float), np.asarray(q, float)
    n = unit(np.array((-(q - p)[1], (q - p)[0]))) * w / 2
    return flat([p - n, q - n, q + n, p + n], mat, z)


def tally():
    """Kill marks: ants, ants, ants, and then somebody."""
    g = []
    for i in range(8):
        x = (i - 3.5) * 0.0545
        if i < 7:
            q = [flat(circle(0.0068, 6) + (0, 0.0125), "white", 0.001), flat(circle(0.0045, 6) + (0, 0.0035), "white", 0.001), flat(circle(1, 8) * (0.0082, 0.0105) + (0, -0.0095), "white", 0.001)]
            for s in (-1, 1):
                for y0, fx, fy in ((0.005, 0.0165, 0.0155), (0.0035, 0.0185, 0.0015), (0.001, 0.0165, -0.0145)):
                    q.append(bar((s * 0.002, y0), (s * fx, fy), 0.0022, "white"))
            q.append(bar((-0.017, -0.017), (0.017, 0.017), 0.0036, "red", 0.0018))
        else:
            q = [flat(circle(0.0062, 8) + (0, 0.0135), "white", 0.001),
                 flat([(-0.0105, 0.0055), (-0.0105, -0.0060), (-0.0070, -0.0060), (-0.0060, -0.0195), (0.0060, -0.0195), (0.0070, -0.0060), (0.0105, -0.0060), (0.0105, 0.0055)], "white", 0.001),
                 bar((-0.017, -0.019), (0.017, 0.019), 0.0036, "red", 0.0018)]
        g.append(join(q).move(x, 0, 0))
    return join(g)


def bench():
    g = [gk.tongue(0.066, 0.072, 0.058)]
    y0, y1 = -0.525, 0.110
    o = [(-0.050, 0.058), (0.050, 0.058), (0.058, 0.064), (0.058, 0.096), (0.052, BZ), (-0.052, BZ), (-0.058, 0.096), (-0.058, 0.064)]
    g.append(gk.dice(yplate(o, y0, y1, 0.0, mat="wood"), ys=np.linspace(y0, y1, 6)[1:-1]))
    for y in (y0, y1):       # brass end caps
        s = 1 if y > 0 else -1
        g.append(yplate(np.array(o) * (1.07, 1.0) + (0, 0), min(y - s * 0.030, y + s * 0.005), max(y - s * 0.030, y + s * 0.005), 0.003, mat="brass").scale(1, 1, 1))
    g.append(box(0.034, y1 - y0 - 0.075, 0.012, mat="brass").move(0, (y0 + y1) / 2, BZ + 0.005))
    for s in (-1, 1):
        g.append(tally().xf(gk.side(s, 0.0583, -0.225, 0.080)))
    # receiver and its wires
    rx = [bevel(box(0.078, 0.108, 0.036, mat="plastic"), 0.005, 1), box(0.060, 0.070, 0.002, mat="yellow").move(0, 0, 0.0185),
          gk.words("CH 3: SUN", "trim", BEBAS, w=0.056, z=0.0202).rot("z", 90)]
    g.append(join(rx).move(0, -0.335, BZ + 0.029))
    g.append(lead([(0.020, -0.385, BZ + 0.028), (0.038, -0.425, BZ + 0.040), (0.050, -0.490, AX - 0.170), (0.044, -0.520, AX - 0.100), (0.036, -0.505, AX - 0.040)], 0.0070, "red", 5, 2))
    g.append(lead([(-0.016, -0.385, BZ + 0.028), (-0.034, -0.430, BZ + 0.036), (-0.052, -0.505, AX - 0.180), (-0.046, -0.530, AX - 0.105), (-0.038, -0.510, AX - 0.040)], 0.0070, "rubber", 5, 2))
    g.append(tube(catmull([(-0.034, -0.300, BZ + 0.040), (-0.052, -0.290, BZ + 0.090), (-0.075, -0.260, BZ + 0.190), (-0.115, -0.235, BZ + 0.280)], 2), 0.0028, 4, mat="rubber", wear=0))
    return join(g)


def main():
    gk.reset()
    parts = [bench(), lamp(), condenser(), fork_(), glass()]
    for i, (x, y, a) in enumerate(((0.031, -0.235, 8), (-0.033, -0.175, -10), (0.034, -0.050, 14))):
        parts.append(ant(i).rot("z", a).move(x, y, BZ))
    a = rad(128)                 # one is already up there
    d = np.array((math.cos(a), 0, math.sin(a)))
    parts.append(place(ant(9).rot("z", 90), C + d * R1, d, up=(0, 1, 0)))
    if "--count" in sys.argv:
        print("COUNT", [(q.tris()) for q in parts])
    barrel = join(parts).move(0, 0, ZP)
    write_gun("magnifying_glass", pintle(ZP, 0.115, inner=0.078), barrel, (0, 0, ZP), (0, TIP, ZP + AX))


if __name__ == "__main__":
    main()
