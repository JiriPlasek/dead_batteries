"""Wasp Nest: a paper nest in Polly's old cage, laid on its side. The trigger is a servo with a stick."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402

ZP = 0.215
AX = 0.372                       # axis of nest and cage above the pivot
TIP = 0.665
RN = pchip([(-0.415, 0.090), (-0.380, 0.130), (-0.310, 0.192), (-0.190, 0.238), (-0.040, 0.247), (0.110, 0.226), (0.250, 0.172), (0.360, 0.110), (0.440, 0.074), (0.500, 0.060)])     # nest
RC = pchip([(-0.420, 0.216), (-0.340, 0.262), (-0.210, 0.289), (-0.040, 0.295), (0.110, 0.274), (0.260, 0.216), (0.380, 0.146), (0.460, 0.100), (0.530, 0.074)])                    # cage
HA, HY, HR = 111.0, -0.050, 0.262  # where the stick goes in: angle, along, radius of the comb


def skin_r(y, th):
    """Radius of the envelope, a bit lumpy."""
    return RN(y) * (1 + 0.022 * np.sin(3 * th + 1.0 + 4 * y) + 0.016 * np.sin(5 * th - 9 * y))


def flake(th0, lip, da, ln, lift, mats, seed):
    """One lobe of chewed paper, laid like a roof tile with its lip to the front."""
    rnd = random.Random(seed)
    a, b = rnd.uniform(0.34, 0.46), rnd.uniform(0.66, 0.76)
    vs = (0.0, a, a + rnd.uniform(0.045, 0.085), b, b + rnd.uniform(0.03, 0.07), 1.0)
    us = np.linspace(-1, 1, 5)
    sk = rnd.uniform(-0.10, 0.10)
    v = []
    for q in vs:
        for u in us:
            y = lip - ln * (1 - q) - (0.34 * u * u + sk * u) * ln * q ** 1.3
            t = th0 + u * da * (0.86 + 0.14 * q)
            r = float(skin_r(y, t)) + 0.003 + lift * q ** 2.2 * (1 - 0.35 * abs(u) ** 3) - 0.007 * abs(u) ** 4
            v.append((r * math.cos(t), y, r * math.sin(t)))
    n = len(us)
    for u in us:                 # the lip turns in, so the paper has an edge
        y = lip - 0.012 - (0.34 * u * u + sk * u) * ln
        t = th0 + u * da * 0.98
        r = float(skin_r(y, t)) + 0.003 + (lift - 0.0075) * (1 - 0.35 * abs(u) ** 3) - 0.007 * abs(u) ** 4
        v.append((r * math.cos(t), y, r * math.sin(t)))
    f, m = [], []
    for j in range(len(vs)):
        for i in range(n - 1):
            f.append((j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1))
            m.append(mats[j] if j < len(mats) else "bone")
    g = Geo(v, f, "paper", 38.0, 0.0)
    g.m = m
    return gk.outward(g, (0, 0, 0), (0, 1, 0))


def nest():
    rnd = random.Random(12)
    ys = np.linspace(-0.410, 0.495, 9)
    g = [ylathe([(0.0, -0.418)] + [(float(RN(y)) - 0.006, y) for y in ys], 14, "fabric", ang=60, wear=0)]
    looks = (("bone", "fabric", "paper", "wood", "bone"), ("bone", "wood", "bone", "fabric", "paper"), ("paper", "bone", "bone", "fabric", "bone"), ("paper", "fabric", "bone", "wood", "paper"), ("bone", "fabric", "bone", "paper", "bone"), ("bone", "wood", "paper", "fabric", "bone"))
    lips = (0.505, 0.425, 0.335, 0.235, 0.130, 0.020, -0.090, -0.195, -0.295)
    for i, l in enumerate(lips):
        ln = 0.150 if i > 1 else 0.120
        r = float(RN(l - ln * 0.4))
        n = max(4, int(round(TAU * r / 0.232)))
        for j in range(n):
            t = TAU * (j + (0.5 if i % 2 else 0.0)) / n + rnd.uniform(-0.10, 0.10) + PI / 2 + (0.0 if i != 6 else 0.0)
            y = l + rnd.uniform(-0.012, 0.012)
            c = y - ln * 0.45
            d = math.hypot((((t - rad(HA) + PI) % TAU) - PI) * r, c - HY)
            if d < 0.105:
                continue
            up = rnd.uniform(0.013, 0.021) + (0.014 if d < 0.20 else 0)
            g.append(flake(t, y, PI / n * 1.26, ln, up, looks[rnd.randrange(6)], rnd.randrange(999)))
    # way in, and out
    g.append(ylathe([(0.066, 0.470), (0.070, 0.500), (0.060, 0.516), (0.049, 0.510), (0.046, 0.480)], 12, "bone", ang=60, wear=0))
    g.append(ylathe([(0.047, 0.488), (0, 0.486)], 12, "trim", ang=60, wear=0))
    return join(g)


def comb():
    """Cells under the torn paper, seen from above."""
    p = 0.0420
    ro = p / math.sqrt(3)
    g = []
    cells = []
    for i in range(-3, 4):
        for j in range(-3, 4):
            x, y = p * (i + 0.5 * (j % 2)), ro * 1.5 * j
            if math.hypot(x / 1.10, y) < 0.098:
                cells.append((x, y))
    rnd = random.Random(5)
    a = rad(30) + np.arange(6) * TAU / 6
    for x, y in cells:
        z = -1.9 * (x * x) - 0.6 * y * y
        d = 0.024
        full = rnd.random() < 0.28
        o = [(x + ro * math.cos(q), y + ro * math.sin(q), z) for q in a]
        i = [(x + ro * 0.80 * math.cos(q), y + ro * 0.80 * math.sin(q), z) for q in a]
        b = [(x + ro * 0.66 * math.cos(q), y + ro * 0.66 * math.sin(q), z - d) for q in a]
        s = [(x + ro * math.cos(q), y + ro * math.sin(q), z - 0.034) for q in a]
        ring_ = [(k_, (k_ + 1) % 6, 6 + (k_ + 1) % 6, 6 + k_) for k_ in range(6)]
        if full:
            c = Geo(o + i + [(x, y, z + 0.008)], ring_ + [(6 + k_, 6 + (k_ + 1) % 6, 12) for k_ in range(6)], "bone", 30, 0.2)
            c.m = ["bone"] * 6 + ["white"] * 6
        else:
            c = Geo(o + i + b, ring_ + [(6 + k_, 6 + (k_ + 1) % 6, 12 + (k_ + 1) % 6, 12 + k_) for k_ in range(6)] + [tuple(range(12, 18))], "bone", 30, 0.2)
            c.m = ["bone"] * 12 + ["trim"]
        g.append(c)
        for k_ in range(6):         # skirt where there is no neighbour
            q = (a[k_] + a[(k_ + 1) % 6]) / 2 if k_ < 5 else a[5] + PI / 6
            nx, ny = x + p * math.cos(q), y + p * math.sin(q)
            if not any(math.hypot(nx - u, ny - v) < p * 0.3 for u, v in cells):
                k2 = (k_ + 1) % 6
                g.append(Geo([o[k_], o[k2], s[k2], s[k_]], [(3, 2, 1, 0)], "bone", 30, 0.2))
    return join(g).xf(R("y", 90 - HA), T(0, HY, HR), R("x", 1))


def cage():
    g = []
    ys = np.r_[np.linspace(-0.420, 0.230, 5), 0.340, 0.440, 0.532]
    m = 12
    for i in range(m):
        a = TAU * (i + 0.5) / m
        g.append(tube([(float(RC(y)) * math.cos(a), y, float(RC(y)) * math.sin(a)) for y in ys], 0.0056, 4, mat="brass", ang=80, wear=0.6, caps=False))
    for y, w in ((-0.330, 18), (-0.120, 20), (0.090, 20), (0.290, 16)):
        r = float(RC(y)) + 0.004
        g.append(tube(gk.ring_y(r, y, w, start=PI / w), 0.0062, 4, closed=True, mat="brass", ang=80, wear=0.6))
    # crown: what used to be the top is now the muzzle
    g.append(ylathe([(0.084, 0.518), (0.088, 0.528), (0.071, 0.548), (0.070, 0.584), (0.080, 0.622), (0.101, 0.656), (0.108, 0.662), (0.103, 0.668), (0.071, 0.620), (0.058, 0.570), (0.058, 0.520)], 18, "brass", ang=42))
    # tray
    g.append(ylathe([(0, -0.462), (0.196, -0.462), (0.204, -0.458), (0.222, -0.440), (0.232, -0.436), (0.236, -0.428), (0.230, -0.416), (0, -0.412)], 26, "brass", ang=35))
    g.append(ylathe([(0.198, -0.4635), (0.188, -0.4665), (0.184, -0.4635)][::-1], 26, "accent", ang=50))
    return join(g)


def notice():
    """Site safety board on the tray."""
    g = [zplate(rrect(0.262, 0.226, 0.014, 2), 0, 0.006, 0.002, mat="white"), flat(rrect(0.250, 0.214, 0.010, 1), "yellow", 0.0070), flat(rrect(0.238, 0.202, 0.007, 1), "white", 0.0078)]
    g.append(flat(np.array([(-0.119, 0.044), (0.119, 0.044), (0.119, 0.094), (0.112, 0.101), (-0.112, 0.101), (-0.119, 0.094)]), "trim", 0.0086))
    g.append(gk.words("SAFETY FIRST", "yellow", ANTON, w=0.196, z=0.0094).move(0, 0.073, 0))
    g.append(gk.words("DAYS SINCE", "trim", BEBAS, w=0.122, z=0.0086).move(-0.044, 0.012, 0))
    g.append(gk.words("LAST STING", "trim", BEBAS, w=0.122, z=0.0086).move(-0.044, -0.030, 0))
    g.append(gk.words("(SORRY, KEITH)", "trim", BEBAS, w=0.112, z=0.0086).move(-0.046, -0.072, 0))
    g.append(flat(rrect(0.066, 0.100, 0.006, 1), "trim", 0.0086).move(0.070, -0.026, 0))
    g.append(gk.words("0", "red", ANTON, h=0.078, z=0.0096).move(0.070, -0.026, 0))
    for x in (-0.116, 0.116):
        g.append(rivet(0.0050, "chrome", 6).move(x, -0.098, 0.006))
    return join(g).rot("z", -2).xf(gk.back(0, -0.4625, 0))


def wasp(seed=0, up=0.0):
    """Cheap wasp along +Y standing on z = 0, one unit is a metre of wasp; wings folded back by default."""
    rnd = random.Random(seed)
    n = 5
    g = []
    st = [(0.022, 0.030), (0.105, -0.030), (0.118, -0.150), (0.088, -0.290), (0.012, -0.440)]
    for i in range(4):
        g.append(ylathe([st[i + 1], st[i]], n, "trim" if i % 2 else "yellow", ang=80, wear=0))
    g.append(ylathe([(0.0, -0.560), (0.012, -0.420)], 3, "trim", wear=0))
    g = [join(g).rot("x", 9).move(0, 0, 0.0)]
    g.append(ylathe([(0.0, 0.010), (0.092, 0.070), (0.098, 0.160), (0.040, 0.235)], n, "trim", ang=80, wear=0))
    g.append(ylathe([(0.045, 0.225), (0.090, 0.265), (0.062, 0.325), (0.0, 0.345)], n, "yellow", ang=80, wear=0).scale(1.22, 1, 1.0).move(0, 0, -0.015))
    for s in (-1, 1):
        g.append(ball(0.042, 4, 2, "glass").scale(0.8, 1, 1.5).move(s * 0.090, 0.285, 0.0).wear(0))
        p = [(0.0, 0.0), (0.30, 0.10), (0.52, 0.055), (0.50, -0.055), (0.24, -0.075)]
        f = flat(p, "accent", 0.0)
        w = join(f, Geo(f.v - (0, 0, 0.004), [q[::-1] for q in f.f], "accent", 30, -1)).rot("z", -58 + 30 * up).rot("y", -18 - 40 * up).move(0.030, 0.140, 0.092)
        g.append(w if s > 0 else w.mirror())
        for y0, y1, z1 in ((0.150, 0.270, -0.20), (0.105, 0.060, -0.20), (0.060, -0.170, -0.20)):
            y1 += rnd.uniform(-0.03, 0.03)
            a, b, c = np.array((s * 0.070, y0, -0.050)), np.array((s * 0.225, lerp(y0, y1, 0.45), -0.020)), np.array((s * 0.285, y1, z1))
            g.append(tube([a, b, c], 0.013, 3, mat="trim", caps=False, wear=0))
        g.append(rod((s * 0.030, 0.320, 0.030), (s * 0.120, 0.450, 0.080), 0.009, 3, "trim", 0.004, wear=0))
    return join(g).move(0, 0, 0.20)


def on(y, deg, r, head=0.0, size=0.125, seed=0, up=0.0):
    """Wasp on a round body: at y and angle deg on radius r, looking along +Y turned by head degrees."""
    a = rad(deg)
    d = np.array((math.cos(a), 0, math.sin(a)))
    return place(wasp(seed, up).rot("z", head).scale(size), (r * d[0], y, r * d[2]), d, up=(0, 1, 0))


def poker():
    """Servo on the cage roof with a stick."""
    y, z = -0.300, 0.349
    g = [zplate(rounded([(-0.030, -0.395), (0.092, -0.395), (0.092, -0.235), (-0.030, -0.235)], 0.012, 1), 0.281, 0.289, 0.002, mat="metal")]
    for yy in (-0.372, -0.258):
        g.append(gk.band([(0.026 * math.cos(q) - 0.0, yy, 0.279 + 0.020 * math.sin(q)) for q in np.arange(8) * TAU / 8], 0.012, 0.0035, "trim", True, 0.1, up=(0, 1, 0)))
    sv = join(gk.servo("plastic", lite=True), zplate(rounded([(-0.016, -0.016), (0.016, -0.016), (0.011, 0.070), (-0.011, 0.070)], 0.008, 1), 0.074, 0.084, 0.002, mat="white").rot("z", -118).move(0, 0.045, 0))
    sv = sv.move(0, -0.045, 0).scale(0.78).rot("y", -90)       # shaft to -X
    g.append(sv.move(0.052, y, z - 0.028))
    # twig: enters the nest at the tear
    p = [(-0.024, -0.520, 0.482), (-0.022, -0.430, 0.416), (-0.020, y, 0.326), (-0.048, -0.180, 0.284), ((HR - 0.030) * math.cos(rad(HA)), HY - 0.022, (HR - 0.030) * math.sin(rad(HA)))]
    q = catmull(p, 2)
    g.append(gk.patina(tube(q, 0.0115, 6, mat="wood", ang=50, wear=0.4, scale=np.linspace(1.15, 0.62, len(q))), 0.004, 38, 2))
    g.append(rod((-0.021, -0.455, 0.434), (0.034, -0.505, 0.502), 0.0070, 5, "wood", 0.004))
    g.append(rod((-0.028, -0.246, 0.306), (-0.066, -0.250, 0.346), 0.0060, 5, "wood", 0.005))
    for (x, yy, zz), a, b in (((0.036, -0.507, 0.504), 30, 40), ((-0.024, -0.522, 0.484), -50, 25)):       # two leaves left
        l = [(0, 0), (0.022, 0.030), (0.020, 0.062), (0, 0.095), (-0.020, 0.062), (-0.022, 0.030)]
        v = [(u, w, 0.014 * math.sin(28 * w) - 0.35 * abs(u)) for u, w in l] + [(0, w, 0.014 * math.sin(28 * w)) for w in (0.030, 0.062)]
        f = [(0, 1, 6), (1, 2, 7, 6), (2, 3, 7), (3, 4, 7), (4, 5, 6, 7), (5, 0, 6)]
        g.append(thicken(Geo(v, f, "fabric", 30, 0.2), 0.0016).rot("x", b).rot("z", a + 160).move(x, yy, zz))
    for yy in (y - 0.018, y + 0.016):          # tied to the horn
        c = np.array((-0.020, yy, 0.326 - (yy - y) * 0.62))
        g.append(gk.band([(c[0] + 0.0175 * math.cos(t), yy, c[2] + 0.018 * math.sin(t)) for t in np.arange(8) * TAU / 8], 0.008, 0.003, "red", True, 0.1, up=(0, 1, 0)))
    g.append(gk.words("POKE", "yellow", ANTON, h=0.032).xf(gk.side(1, 0.0930, y - 0.035, z - 0.028)))
    return join(g)


def cradle():
    g = [gk.tongue(0.058, 0.072, 0.058)]
    y0, y1 = -0.345, 0.345
    g.append(gk.dice(box(0.064, y1 - y0, 0.018, 0.003, 1, "metal").move(0, 0, 0.060), ys=(-0.2, -0.07, 0.07, 0.2)))
    for y in (-0.240, 0.130):       # saddles
        r = float(RC(y)) + 0.0125
        w = [(r * math.cos(t), y, AX + r * math.sin(t)) for t in np.linspace(rad(-142), rad(-38), 9)]
        g.append(gk.band(w, 0.050, 0.007, "metal", False, 1.0, up=(0, 1, 0)))
        if AX - r - 0.069 > 0.004:
            g.append(box(0.046, 0.040, AX - r - 0.066, mat="metal").move(0, y, (AX - r + 0.066) / 2))
        for s in (-1, 1):
            t = rad(-90 + s * 46)
            g.append(place(bolt(0.0095, None, "chrome"), ((r + 0.003) * math.cos(t), y, AX + (r + 0.003) * math.sin(t)), (math.cos(t), 0, math.sin(t))))
            t = rad(-90 + s * 18)
            g.append(place(bolt(0.0095, None, "chrome"), ((r + 0.003) * math.cos(t), y, AX + (r + 0.003) * math.sin(t)), (math.cos(t), 0, math.sin(t))))
    # battery and receiver below the nose
    b = [box(0.078, 0.120, 0.044, 0.005, 1, "plastic"), box(0.0795, 0.074, 0.030, mat="yellow")]
    g.append(join(b).move(0, 0.270, 0.092))
    g.append(gk.words("CH 5: POKE", "trim", BEBAS, w=0.062).xf(gk.side(1, 0.0400, 0.270, 0.092)))
    for y in (0.222, 0.318):
        e = np.array([(0.046 * c, y, 0.080 + 0.038 * s_) for c, s_ in ((1, -1), (1, 1), (-1, 1), (-1, -1))])
        g.append(gk.band(e, 0.012, 0.003, "red", True, 0.1, up=(0, 1, 0)))
    g.append(lead([(0.030, 0.212, 0.088), (0.046, 0.120, 0.084), (0.050, -0.120, 0.084), (0.062, -0.360, 0.110), (0.170, -0.400, 0.300), (0.176, -0.398, 0.500), (0.130, -0.380, 0.650), (0.080, -0.390, 0.690)], 0.0068, "rubber", 5, 2))
    g.append(tube(catmull([(-0.028, 0.320, 0.100), (-0.080, 0.340, 0.100), (-0.160, 0.350, 0.140), (-0.220, 0.350, 0.230)], 2), 0.0028, 4, mat="rubber", wear=0))
    return join(g)


def main():
    gk.reset()
    up = [nest(), comb(), cage(), notice(), poker()]
    up += [on(0.020, 66, 0.262, 205, 0.130, 1, 0.3), on(-0.028, 119, 0.268, -70, 0.130, 2), on(-0.140, 14, 0.302, 80, 0.130, 3), on(0.080, 178, 0.300, -70, 0.125, 4), on(0.600, 100, 0.078, 15, 0.120, 5, 0.6)]
    w = wasp(7, 0.0).rot("z", 35).scale(0.115).xf(gk.back(0.150, -0.462, 0.128))
    up.append(w)
    parts = [q.move(0, 0, AX) for q in up] + [cradle()]
    if "--count" in sys.argv:
        print("COUNT", [q.tris() for q in parts])
    barrel = join(parts).move(0, 0, ZP)
    write_gun("wasp_nest", pintle(ZP, 0.115, inner=0.078), barrel, (0, 0, ZP), (0, TIP, ZP + AX))


if __name__ == "__main__":
    main()
