"""Open Casket: a coffin on a roller ramp, wound back against garage-door springs. The lid is no longer quite shut.

One node `base` for the rear plate. The ramp points up and forward, so its top faces the driver.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402
from coffin import coffin  # noqa: E402

TILT = 34.0
YC, ZC = 0.055, 0.430
HALF = 0.500            # half the length of the ramp
RX = 0.200              # rails
LN, HH = 0.900, 0.165   # the coffin
BED = 0.021             # its bottom above the middle of the rollers


def tilt(g):
    return g.xf(T(0, YC, ZC), R("x", TILT))


def world(x, y, z):
    c, s = math.cos(rad(TILT)), math.sin(rad(TILT))
    return np.array((x, YC + y * c - z * s, ZC + y * s + z * c))


def rail(s):
    """Channel with the open side in, a stop at the front, tired yellow end cap."""
    x = s * RX
    w, h, t = 0.030, 0.062, 0.006
    sec = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, -h / 2 + t), (-w / 2 + t, -h / 2 + t), (-w / 2 + t, h / 2 - t), (w / 2, h / 2 - t), (w / 2, h / 2), (-w / 2, h / 2)]
    if s > 0:
        sec = [(-a, b) for a, b in sec][::-1]
    g = [yplate(sec, -HALF, HALF, 0.0015, mat="metal").move(x, 0, 0)]
    g.append(bevel(box(w + 0.006, 0.030, h + 0.008, mat="yellow"), 0.004, 1).move(x, HALF - 0.004, 0))
    for y in (-0.42, -0.21, 0.0, 0.21, 0.42):
        g.append(cyl(0.0085, 0.010, 6, mat="chrome").rot("y", 90).move(x + s * (w / 2 + 0.004), y, 0))
    return join(g)


def rollers():
    g = []
    for y in (-0.42, -0.21, 0.0, 0.21, 0.42):
        g.append(lathe([(0.0195, -RX + 0.018), (0.0195, RX - 0.018)], 10, "chrome", caps=(True, True), wear=0.6).rot("y", 90).move(0, y, 0))
    return join(g)


def wall(y):
    """Outer face of the right-hand wall; the shoulders are up at the front."""
    ys = LN / 2 - 0.29 * LN
    return 0.1725 - (0.085 * (ys - y) / (LN / 2 + ys) if y < ys else 0.0775 * (y - ys) / (LN / 2 - ys))


def phalanx(p0, p1, r, kind=1):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    prof = ([(0.0, 0.60), (0.80, 0.62), (0.95, 1.05), (1.0, 0.50)],                                       # mostly in the dark
            [(0.0, 0.62), (0.10, 1.14), (0.36, 0.66), (0.66, 0.58), (0.92, 0.98), (1.0, 0.50)],
            [(0.0, 0.60), (0.12, 1.05), (0.50, 0.62), (0.80, 0.66), (1.0, 0.16)])[kind]
    return tube([tuple(p0 + (p1 - p0) * t) for t, _ in prof], r, 6, mat="bone", up=(0, 1, 0), ang=75, wear=0.8, scale=[q for _, q in prof])


def bones():
    """Four fingers over the edge of the box. Somebody has read the brochure."""
    g = []
    for i, y in enumerate((-0.088, -0.050, -0.010, 0.030)):
        x = wall(y)
        q = (0.84, 0.97, 1.0, 0.93)[i]
        r = 0.0086 * (0.6 + 0.4 * q)
        f = (-0.010, -0.004, 0.003, 0.010)[i]       # the fingers spread
        a, b = (x - 0.062, y - f, HH - 0.004), (x - 0.017, y, HH + 0.036 * q)
        c, d = (x + 0.0190, y + f * 0.7, HH + 0.013 * q), (x + 0.0185, y + f * 1.4, HH - 0.031 * q)
        g += [phalanx(a, b, r * 1.08, 0), phalanx(b, c, r, 1), phalanx(c, d, r * 0.92, 2)]
    return join(g)


def lining():
    """White satin that got caught in the gap."""
    ys = np.linspace(0.070, 0.150, 10)
    rows = []
    for x, z, w in ((-0.034, -0.030, 0.1), (-0.016, 0.007, 0.2), (0.003, 0.0085, 0.4), (0.0115, -0.010, 0.8), (0.0145, -0.052, 1.3)):
        for i, y in enumerate(ys):
            u = (1, 0.2, -1, 0.1, 0.8, -0.8, 0.0, 1, -0.6, 0.3)[i]
            rows.append((wall(y) + x + 0.0036 * u * w, y + (y - 0.110) * 0.30 * max(-z, 0) / 0.05, HH + z - (0.016 * math.sin(0.5 + i * 0.42) + 0.003 * u if w > 1 else 0)))
    n = len(ys)
    f = [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(4) for i in range(n - 1)]
    return Geo(np.array(rows), f, "white", 75, -1)


def drag():
    """What does the dragging in: a chain with a hook, hanging out of the gap."""
    y = 0.215
    x = wall(y)
    p = [(x - 0.040, y, HH - 0.004), (x - 0.004, y, HH + 0.018), (x + 0.018, y + 0.002, HH + 0.004), (x + 0.028, y + 0.010, HH - 0.050), (x + 0.032, y + 0.012, HH - 0.112)]
    g = [k.chain(catmull(p, 6), 0.038, 0.0044, "metal", 6, 3)]
    e = np.array(p[-1])
    j = [(0, 0, 0.004), (0, 0, -0.020), (0, 0.014, -0.040), (0, 0.032, -0.044), (0, 0.044, -0.030), (0, 0.044, -0.014)]
    g.append(tube([tuple(e + q) for q in np.array(j)], 0.0060, 6, mat="chrome", up=(1, 0, 0), wear=1, scale=[1, 1.15, 1.2, 1.1, 0.8, 0.12]))
    return join(g)


def casket():
    """Shoulders up, so that cross and plate are the right way round for the driver."""
    bx, lid, _ = coffin(LN, 0.190, 0.345, 0.175, HH, 0.018)
    hinge = np.array((-0.140, 0, HH))
    lid = lid.rot("z", 180).move(*(-hinge)).rot("y", -16).move(*hinge)
    return join(bx.rot("z", 180), lid, bones(), lining(), drag()).move(0, 0, BED)


def sled():
    """Padded plate that throws the coffin, pulled forward by two cables."""
    y = -LN / 2 - 0.034
    g = [yplate(rounded([(-0.176, -0.012), (0.176, -0.012), (0.150, 0.150), (-0.150, 0.150)], [0.01, 0.01, 0.045, 0.045], 3), y - 0.012, y, 0.003, mat="metal")]
    pad = rounded([(-0.115, 0.022), (0.115, 0.022), (0.098, 0.138), (-0.098, 0.138)], 0.026, 2)
    g.append(yplate(pad, y, y + 0.024, 0.009, seg=2, mat="red"))
    g.append(box(2 * RX + 0.076, 0.036, 0.020, 0.003, 1, "metal").move(0, y - 0.006, 0.047))
    for s in (-1, 1):
        g.append(bevel(box(0.012, 0.060, 0.060, mat="metal"), 0.003, 1).move(s * (RX + 0.036), y - 0.006, 0.030))
    return join(g)


def drive():
    """Cable from the sled round a pulley at the front and back to a garage-door spring."""
    g = []
    y = -LN / 2 - 0.040
    yp, r = HALF - 0.060, 0.030
    for s in (-1, 1):
        x = s * (RX + 0.036)
        g.append(lathe([(0.012, -0.007), (r, -0.007), (r - 0.007, -0.0015), (r - 0.007, 0.0015), (r, 0.007), (0.012, 0.007)], 14, "chrome", caps=(True, True), ang=30).rot("y", 90).move(x, yp, 0.012))
        g.append(box(0.024, 0.030, 0.012, mat="metal").move(x - s * 0.012, yp, 0.012))
        rr = r - 0.004
        arc = [(x, yp + rr * math.sin(rad(a)), 0.012 + rr * math.cos(rad(a))) for a in (0, 45, 90, 135, 180)]
        g.append(tube([(x, y, 0.012 + rr)] + arc + [(x, -0.045, 0.012 - rr)], 0.0042, 5, mat="chrome", caps=False, up=(1, 0, 0)))
        g.append(tube([(x, -0.040, 0.012 - rr), (x, -0.052, 0.012 - rr + 0.010), (x, -0.064, 0.012 - rr)], 0.0055, 5, mat="metal", up=(1, 0, 0)))
        g.append(spring((x, -0.058, 0.012 - rr), (x, -0.400, 0.012 - rr), 0.0205, 0.0052, 10, 7, 3, "red" if s > 0 else "metal"))
        g.append(bevel(box(0.034, 0.012, 0.052, mat="metal"), 0.003, 1).move(x - s * 0.006, -0.406, 0.012 - rr + 0.004))
    # sear: a servo holds the sled back
    g.append(gk.servo("plastic", 0, True).scale(0.80, 0.80, 0.80).rot("z", 90).move(0.070, y - 0.030, -0.030))
    g.append(tube([(0.034, y - 0.030, 0.034), (0.006, y - 0.030, 0.042), (-0.004, y - 0.016, 0.050), (-0.004, y - 0.013, 0.076)], 0.0050, 5, mat="chrome", up=(0, 0, 1)))
    return join(g)


def legs():
    """The undertaker's folding truck: hinged at the back, crossed legs at the front."""
    g = [zplate(rounded([(-0.240, -0.200), (0.240, -0.200), (0.240, 0.200), (-0.240, 0.200)], 0.045, 2), 0, 0.014, 0.004, mat="metal")]
    for x in (-0.195, 0.195):
        for y in (-0.155, 0.155):
            g.append(lathe([(0.023, 0), (0.0225, 0.0035), (0.0165, 0.0035), (0.0160, 0.016)], 6, "metal", caps=(False, True), ang=30).move(x, y, 0.014))
    # hinge at the back
    hy = -0.165
    a = (hy - YC) / math.cos(rad(TILT))
    p = world(0, a, -0.018)
    for s in (-1, 1):
        x = s * (RX - 0.028)
        g.append(xplate(rounded([(hy - 0.052, 0.012), (hy + 0.052, 0.012), (hy + 0.022, p[2] + 0.010), (hy - 0.022, p[2] + 0.010)], [0.004, 0.004, 0.02, 0.02], 2), x - 0.005, x + 0.005, 0.0015, [circle(0.022, 10) + (hy, p[2] - 0.095)], mat="metal"))
        g.append(gk.through_bolt((x - s * 0.006, hy, p[2] - 0.012), (x + s * 0.030, hy, p[2] - 0.012), 0.012, "metal"))
        g.append(box(0.036, 0.120, 0.008, mat="metal").move(x - s * 0.010, hy, 0.018))
    # crossed legs in square tube, one pair inside the other
    A0, B0 = np.array((-0.040, 0.050)), np.array((0.165, 0.050))
    A1, B1 = world(0, 0.335, -0.052)[1:], world(0, 0.045, -0.052)[1:]
    for (p0, p1), x, m in (((A0, A1), 0.168, "chrome"), ((B0, B1), 0.142, "metal")):
        v = p1 - p0
        ln = np.linalg.norm(v)
        an = math.degrees(math.atan2(v[1], v[0]))
        for s in (-1, 1):
            g.append(box(0.016, ln + 0.026, 0.030, 0.004, 1, m).move(0, ln / 2, 0).rot("x", an).move(s * x, p0[0], p0[1]))
        for q, o in ((p0, 0.032), (p1, 0.032)):
            g.append(rod((-x - o, q[0], q[1]), (x + o, q[0], q[1]), 0.0075, 7, "metal"))
    # where they cross
    da, db = A1 - A0, B1 - B0
    t = ((B0 - A0)[0] * db[1] - (B0 - A0)[1] * db[0]) / (da[0] * db[1] - da[1] * db[0])
    c = A0 + da * t
    for s in (-1, 1):
        g.append(rod((s * 0.128, c[0], c[1]), (s * 0.182, c[0], c[1]), 0.0095, 6, "metal"))
        for q in (A0, B0):      # shoes on the plate
            o = rounded([(q[0] - 0.030, 0.012), (q[0] + 0.030, 0.012), (q[0] + 0.016, 0.066), (q[0] - 0.016, 0.066)], [0.003, 0.003, 0.014, 0.014], 2)
            g.append(xplate(o, s * 0.186 - 0.005, s * 0.186 + 0.005, 0.001, mat="metal"))
            g.append(box(0.032, 0.060, 0.007, mat="metal").move(s * 0.198, q[0], 0.0175))
        for q in (0.335, 0.045):    # ears under the rails
            g.append(tilt(xplate(rounded([(q - 0.030, -0.028), (q - 0.016, -0.068), (q + 0.016, -0.068), (q + 0.030, -0.028)], [0.003, 0.014, 0.014, 0.003], 2), s * 0.192 - 0.005, s * 0.192 + 0.005, 0.001, mat="metal")))
    return join(g)


def flower(mat, r=0.024):
    return join(lathe([(r * 0.55, -0.004), (r, 0.006), (r * 0.80, 0.014), (r * 0.30, 0.009)], 7, mat, caps=(False, False), ang=30), lathe([(r * 0.34, 0.007), (0, 0.016)], 5, "yellow" if mat != "yellow" else "wood", caps=NO, ang=70))


def wreath():
    """Facing the driver, standing on the back of the sled. Flat on XY here."""
    R0, r0 = 0.122, 0.030
    rnd = random.Random(4)
    g = [gk.patina(torus(R0, r0, 18, 6, "fabric"), 0.006, 38, 5).scale(1, 1, 0.75)]
    # leaves
    for i in range(22):
        a = TAU * i / 22 + rnd.uniform(-0.1, 0.1)
        o = 1 if i % 3 else -1
        c = np.array((math.cos(a), math.sin(a), 0))
        t = np.array((-c[1], c[0], 0))
        b = c * (R0 + o * r0 * 0.7)
        tip = c * (R0 + o * (r0 + 0.028)) + t * 0.020 + np.array((0, 0, rnd.uniform(-0.004, 0.014)))
        m = (b + tip) / 2
        w = t * 0.011
        g.append(Geo(np.array([b, m + w, tip, m - w + (0, 0, 0.004)]), [(0, 1, 2, 3), (3, 2, 1, 0)], "fabric" if i % 2 else "plastic", 30, -1))
    mats = ("white", "red", "white", "yellow", "white", "red")
    lean = 14
    for i in range(18):
        a = TAU * i / 18 + rnd.uniform(-0.06, 0.06)
        q = R0 + rnd.uniform(-0.012, 0.012)
        if abs(q * math.sin(a - rad(lean))) < 0.050:      # room for the sash
            continue
        n = unit(np.array((math.cos(a) * 0.25 * (1 if i % 2 else -0.6), math.sin(a) * 0.25, 1)))
        g.append(place(flower(mats[i % 6], rnd.uniform(0.022, 0.028)), (q * math.cos(a), q * math.sin(a), r0 * 0.62), n, spin=rnd.uniform(0, 60)))
    # sash in front of the flowers, tails over the edge
    w = 0.066
    xs = np.array([-0.196, -0.170, -0.150, -0.110, -0.055, 0.0, 0.055, 0.110, 0.150, 0.170, 0.196])
    zs = np.array([-0.030, 0.004, 0.030, 0.043, 0.047, 0.048, 0.047, 0.043, 0.030, 0.004, -0.030])
    m = len(xs)
    v = [(x + (0.018 if e == 1 and abs(x) > 0.19 else 0) * -np.sign(x), y, z) for x, z in zip(xs, zs) for e, y in enumerate((-w / 2, 0.0, w / 2))]
    f = [(3 * i + e, 3 * i + 3 + e, 3 * i + 4 + e, 3 * i + 1 + e) for i in range(m - 1) for e in range(2)]
    g.append(Geo(np.array(v), f + [q_[::-1] for q_ in f], "white", 60, 0).rot("z", lean))
    t = gk.words("SORRY FOR YOUR LOSS", "trim", OLDFACE, w=0.268, h=0.034, z=0.0, thin=0.015)
    t.v[:, 2] = np.interp(t.v[:, 0], xs, zs) + 0.0018
    g.append(t.rot("z", lean))
    return join(g)


def grave_light():
    """Red glass candle from the cemetery gate."""
    g = [lathe([(0.030, 0), (0.037, 0.006), (0.037, 0.078), (0.031, 0.090)], 12, "red", caps=NO, ang=35, wear=0.3)]
    g.append(lathe([(0.036, 0.086), (0.038, 0.092), (0.034, 0.100), (0.026, 0.114), (0.012, 0.120), (0.010, 0.130), (0.0, 0.133)], 12, "brass", caps=NO, ang=35))
    g.append(lathe([(0.040, -0.002), (0.040, 0.008), (0.036, 0.011)], 12, "brass", caps=NO, ang=35))
    for i in range(6):
        a = TAU * i / 6
        g.append(place(flat(circle(0.0045, 5), "glow", 0.0012), (0.0300 * math.cos(a), 0.0300 * math.sin(a), 0.107), (math.cos(a), math.sin(a), 0.55)))
    return join(g)


def control():
    g = []
    x = -(RX + 0.015)
    y, z = 0.170, -0.004
    g.append(bevel(box(0.036, 0.150, 0.084, mat="plastic"), 0.005, 1).move(x - 0.062, y, z))
    g.append(box(0.060, 0.060, 0.012, mat="metal").move(x - 0.028, y, z - 0.030))
    g.append(join(flat(rrect(0.130, 0.046), "yellow", 0.0008), gk.words("CH 9: REST", "trim", BEBAS, w=0.108, z=0.0014)).xf(gk.side(-1, -x + 0.080, y, z + 0.006)))
    g.append(gk.cable([(x - 0.062, y + 0.072, z), (x - 0.070, y + 0.130, z + 0.030), (x - 0.074, y + 0.170, z + 0.110), (x - 0.072, y + 0.196, z + 0.200)], 0.0034, 4, 3, "trim"))
    g.append(gk.cable([(x - 0.050, y - 0.074, z - 0.010), (x - 0.040, y - 0.200, z - 0.060), (x + 0.020, -0.300, -0.062), (0.080, -0.420, -0.052), (0.110, -0.480, -0.040)], 0.0052, 5, 3, "red"))
    return join(g)


def main():
    gk.reset()
    r_ = join(rail(-1), rail(1), rollers(), casket(), sled(), drive(), control())
    p = world(0, -LN / 2 - 0.075, 0.118)
    w = wreath().xf(gk.back(p[0], p[1] - 0.012, p[2] + 0.008), R("x", -10))
    lights = join(*[grave_light().move(s * 0.262, -0.105, 0.016) for s in (-1, 1)], *[box(0.110, 0.086, 0.010, 0.003, 1, "metal").move(s * 0.246, -0.105, 0.010) for s in (-1, 1)])
    base = join(legs(), tilt(r_), w, lights)
    tip = world(0, HALF + 0.02, 0.10)
    write_nodes("special_coffin", {"base": (base, (0, 0, 0), None)}, folder=k.OUT_GUNS, empties=[("muzzle", tuple(tip), "base")], reach=0.28, ao_gain=0.85)


if __name__ == "__main__":
    main()
