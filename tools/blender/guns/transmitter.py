"""What the regulars drive with: a two-channel twin-stick transmitter that was already second-hand in 1986.

Modelled ten times too big (one unit is ten centimetres, 0.01 is a millimetre) and exported at life size.
Lies on its back: sticks to +Z, aerial and the far edge to +Y, the driver sits at -Y. Origin in the middle of the body, which is
what game/assets/characters/humans/anim_library.json ("props", "transmitter") expects. The palms of `idle_controller` cover the
two far corners, hence their large radius; the tops of the sticks are where its thumbs are.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402

PEN = font("PermanentMarker-Regular.ttf")
HULL = ccw(rounded([(-0.84, -0.56), (0.84, -0.56), (0.90, -0.06), (0.79, 0.44), (-0.79, 0.44), (-0.90, -0.06)], [0.16, 0.16, 0.40, 0.34, 0.34, 0.40], 6))
GX, GY, GZ = 0.46, 0.10, 0.03                  # middle of a gimbal, where its stick turns
MAST = np.array((0.0, 0.505, 0.085))           # where the aerial swivels
BACK = -0.180
PLATE = 0.156


def ring(d, z):
    p = inset2(HULL, d)
    return np.c_[p, np.full(len(p), z)]


def sq(w, h, r, z, at=(0, 0), seg=3):
    p = rrect(w, h, r, seg) + np.asarray(at, float)
    return np.c_[p, np.full(len(p), z)]


def under(x, y, z):
    """Matrix that puts XY artwork on the back; it reads right with the aerial up."""
    return np.array([[-1, 0, 0, x], [0, 1, 0, y], [0, 0, -1, z], [0, 0, 0, 1.0]])


def bay():
    return rrect(0.625, 0.545, 0.03, 2) + (0, -0.185)


def case():
    g = [loft([ring(0.100, BACK), ring(0.046, -0.173), ring(0.013, -0.148), ring(0, -0.108), ring(0, 0.008)], caps=NO, mat="plastic", ang=38),
         loft([ring(0.006, 0.008), ring(-0.005, 0.012), ring(-0.005, 0.030), ring(0.006, 0.034)], caps=NO, mat="chrome", ang=30, wear=0.4),
         loft([ring(0, 0.034), ring(0, 0.098), ring(0.013, 0.136), ring(0.040, 0.158), ring(0.068, 0.163), ring(0.080, 0.158), ring(0.083, 0.138)], caps=NO, mat="plastic", ang=38)]
    # back wall with the battery bay
    g.append(zplate(inset2(HULL, 0.100), BACK, BACK + 0.01, 0, [bay()], mat="plastic", wear=0.2).filter(lambda c, n: n[2] < -0.5))
    b = np.asarray(ccw(bay()))
    n = len(b)
    v = np.r_[np.c_[b, np.full(n, BACK)], np.c_[b, np.full(n, -0.045)]]
    f = [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)] + [tuple(range(n, 2 * n))[::-1]]
    w = Geo(v, f, "trim", 40, 0.3)
    fn, _ = w.normals()
    mid = np.array((0, -0.185, -0.11))
    w.f = [q[::-1] if fn[i] @ (mid - w.v[list(q)].mean(0)) < 0 else q for i, q in enumerate(w.f)]
    g.append(w)
    # face plate
    p = zplate(inset2(HULL, 0.081), PLATE - 0.016, PLATE, 0, [rrect(0.40, 0.40, 0.04, 2) + (s * GX, GY) for s in (-1, 1)], mat="accent", wear=0.6).filter(lambda c, n: n[2] > 0.5)
    g.append(dice(p, xs=(-0.225, -0.165, 0.165, 0.225), ys=(-0.45, -0.30, -0.145, -0.02, 0.09, 0.325)))
    return g


def gimbal(x):
    a = (x, GY)
    return join(loft([sq(0.436, 0.436, 0.050, PLATE - 0.004, a), sq(0.432, 0.432, 0.050, 0.174, a), sq(0.424, 0.424, 0.048, 0.180, a), sq(0.398, 0.398, 0.040, 0.180, a), sq(0.390, 0.390, 0.036, 0.174, a)],
                     caps=NO, mat="chrome", ang=30, wear=0.4),
                loft([sq(0.390, 0.390, 0.036, 0.174, a), sq(0.374, 0.374, 0.034, 0.140, a), sq(0.336, 0.336, 0.030, 0.062, a)], caps=(False, True), mat="trim", ang=35, wear=0.3))


def trims():
    g = []
    for s in (-1, 1):
        for vert in (0, 1):
            c = (s * 0.204, GY) if vert else (s * GX, -0.166)
            w, h = (0.030, 0.25) if vert else (0.25, 0.030)
            g.append(flat(rrect(w, h, 0.012, 2) + c, "trim", PLATE + 0.0015))
            q = {(-1, 0): -0.030, (-1, 1): 0.055, (1, 0): 0.062, (1, 1): -0.015}[(s, vert)]
            t = join(box(0.046, 0.034, 0.030, 0.006, 1, "trim").move(0, 0, 0.015), box(0.047, 0.006, 0.0315, 0, mat="bone", wear=0).move(0, 0, 0.016))
            g.append(t.rot("z", 0 if vert else 90).move(c[0] + (0 if vert else q), c[1] + (q if vert else 0), PLATE))
    return g


def meter():
    """Battery meter. It says what it always says."""
    x, y = 0.0, 0.205
    a = (x, y)
    g = [loft([sq(0.290, 0.206, 0.024, PLATE - 0.004, a, 2), sq(0.284, 0.200, 0.024, 0.186, a, 2), sq(0.276, 0.192, 0.022, 0.192, a, 2), sq(0.250, 0.166, 0.014, 0.192, a, 2), sq(0.244, 0.160, 0.012, 0.172, a, 2)],
              caps=NO, mat="chrome", ang=30, wear=0.4),
         flat(rrect(0.244, 0.160, 0.012, 2) + a, "bone", 0.172, 0)]
    c = np.array((x, y - 0.082))

    def arc(r0, r1, a0, a1, n, mat, z):
        t = np.radians(np.linspace(a0, a1, n + 1))
        p = [(c[0] + r1 * math.sin(q), c[1] + r1 * math.cos(q)) for q in t] + [(c[0] + r0 * math.sin(q), c[1] + r0 * math.cos(q)) for q in t[::-1]]
        v = np.array(p)
        m = len(t)
        o = Geo(np.c_[v, np.full(len(v), z)], [(2 * m - 1 - i, 2 * m - 2 - i, i + 1, i) for i in range(m - 1)], mat, 30, -1)
        fn, _ = o.normals()
        o.f = [q[::-1] if fn[i][2] < 0 else q for i, q in enumerate(o.f)]
        return o

    z = 0.1735
    g += [arc(0.118, 0.136, -40, -14, 4, "red", z), arc(0.118, 0.122, -14, 40, 6, "trim", z)]
    g += [arc(0.118, 0.140 if i % 2 == 0 else 0.132, q - 1.3, q + 1.3, 1, "trim", z + 0.0004) for i, q in enumerate((-14, 4, 22, 40))]
    g += [words("DEAD", "red", ANTON, h=0.030, z=z, thin=0.03).move(x - 0.076, y - 0.052, 0), words("FINE", "trim", ANTON, h=0.030, z=z, thin=0.03).move(x + 0.079, y - 0.052, 0)]
    g += [arc(0.018, 0.130, -34.2, -31.0, 1, "trim", z + 0.006), arc(0.0, 0.028, -90, 90, 6, "trim", z + 0.007)]
    return g


def middle():
    """Power switch and lamp."""
    g = [flat(rrect(0.066, 0.150, 0.010, 1) + (-0.022, -0.080), "trim", PLATE + 0.0015),
         box(0.050, 0.060, 0.034, 0.007, 1, "red").move(-0.022, -0.044, PLATE + 0.015), box(0.052, 0.010, 0.006, 0, mat="bone", wear=0).move(-0.022, -0.044, PLATE + 0.031),
         words("SORRY", "trim", BARLOW, h=0.031, z=PLATE + 0.0015, thin=0.03).move(-0.022, 0.022, 0), words("OFF", "trim", BARLOW, h=0.031, z=PLATE + 0.0015, thin=0.03).move(-0.022, -0.183, 0),
         lathe([(0.030, 0), (0.030, 0.010), (0.024, 0.016), (0.019, 0.016)], 10, "chrome", caps=NO, ang=40).move(0.082, -0.044, PLATE),
         lathe([(0.020, 0.010), (0.018, 0.022), (0.010, 0.031), (0, 0.034)], 8, "glow", caps=NO, ang=80).move(0.082, -0.044, PLATE)]
    return g


def print_():
    z = PLATE + 0.0015
    w = lambda t, f, h, x, y: words(t, "trim", f, h=h, z=z, thin=0.022).move(x, y, 0)      # noqa: E731
    g = [w("KAPUT", ANTON, 0.150, -0.455, -0.355), w("COMMANDER II", ANTON, 0.066, 0.150, -0.318), w("2 CHANNELS. NO SURVIVORS.", BARLOW, 0.034, 0.150, -0.404),
         w("HURRY", BARLOW, 0.032, -GX, -0.226), w("LEFT", BARLOW, 0.032, 0.345, -0.226), w("OTHER LEFT", BARLOW, 0.032, 0.555, -0.226),
         w("BLAME", BARLOW, 0.030, 0.640, -0.425)]
    q = knob(0.056, 0.058, 20, "trim", 0.10, 0.0).move(0, 0, 0)
    q = join(q, flat([(-0.005, 0.012), (0.005, 0.012), (0.005, 0.048), (-0.005, 0.048)], "bone", 0.0592))
    g.append(q.rot("z", 128).move(0.640, -0.330, PLATE))
    return g


def toggle(x, tip):
    """Bat-handle switch on the far edge, under an index finger."""
    base = join(lathe([(0.040, -0.01), (0.040, 0.016), (0.034, 0.022), (0.026, 0.022), (0.026, 0.040), (0.018, 0.046), (0, 0.046)], 8, "chrome", caps=NO, ang=35),
                lathe([(0.011, 0.030), (0.012, 0.080), (0.020, 0.140), (0.019, 0.158), (0.010, 0.170), (0, 0.172)], 8, "chrome", caps=NO, ang=60).xf(T(0, 0, 0.03), R("x", tip), T(0, 0, -0.03)))
    return place(base, (x, 0.425, 0.098), (0, 0.72, 0.69))


def edge():
    """The far edge: aerial mount, crystal, charging socket, strap eye."""
    g = [toggle(-0.300, 17), toggle(0.300, -16)]
    g.append(box(0.180, 0.110, 0.150, 0.022, 2, "trim").move(0, 0.462, 0.062))
    g += [xplate(rounded([(0.500, 0.000), (0.548, 0.030), (0.548, 0.110), (0.500, 0.130)], 0.014, 2), s * 0.062 - 0.012, s * 0.062 + 0.012, 0.004, mat="trim") for s in (-1, 1)]
    g.append(through_bolt((0.076, 0.520, 0.078), (-0.076, 0.520, 0.078), 0.014, "chrome"))
    # crystal with its pull tab
    g += [box(0.100, 0.060, 0.056, 0.008, 1, "bone").move(-0.172, 0.448, -0.045), box(0.060, 0.080, 0.006, 0, mat="red").rot("x", 16).move(-0.172, 0.500, -0.036)]
    g.append(join(lathe([(0.044, 0), (0.044, 0.016), (0.036, 0.020), (0.032, 0.010)], 12, "chrome", caps=NO, ang=40), lathe([(0.034, 0.010), (0, 0.010)], 12, "trim", caps=NO, wear=0),
                  lathe([(0.009, 0.010), (0.009, 0.018), (0, 0.018)], 6, "brass", caps=NO)).xf(T(0.172, 0.440, -0.045), R("x", -90)))
    g.append(tube([(0.034 * math.cos(t), 0, 0.034 * math.sin(t)) for t in np.linspace(0, PI, 8)], 0.0085, 6, mat="chrome").move(0, 0.362, 0.160))
    return g


def cell(x, a, b, flip=False):
    """One AA cell in the bay, only the half that shows."""
    r, y0, y1 = 0.071, -0.430, 0.040
    m = lerp(y0, y1, 0.70)
    g = join(ylathe([(r * 0.90, y0), (r, y0 + 0.012), (r, m)], 14, a, ang=40, wear=0.2), ylathe([(r, m), (r, y1 - 0.012), (r * 0.90, y1)], 14, b, ang=40, wear=0.2),
             ylathe([(r * 0.90, y1), (0.030, y1 + 0.001), (0.028, y1 + 0.022), (0, y1 + 0.024)], 14, "chrome", ang=40), ylathe([(0, y0 - 0.002), (r * 0.90, y0)], 14, "chrome", ang=40))
    g = g.filter(lambda c, n: c[2] < 0.012)
    if flip:
        g = g.rot("z", 180).move(0, y0 + y1, 0)
    return g.move(x, 0.012 if flip else 0, -0.128)


def drape(x):
    """Height of the tape over the cells and down to the case on both sides."""
    x = abs(x)
    return -0.2025 if x < 0.27 else lerp(-0.2025, BACK - 0.0025, smoothstep(0.27, 0.345, x))


def rear():
    g = [cell(-0.225, "label_a", "label_b"), cell(-0.075, "label_a", "label_b", True), cell(0.075, "red", "white"), cell(0.225, "label_a", "label_b", True)]
    for x, y in ((-0.225, -0.445), (-0.075, 0.056), (0.075, -0.445), (0.225, 0.056)):
        s = 1 if y > 0 else -1
        g.append(helix((x, y + s * 0.022, -0.128), (x, y - s * 0.012, -0.128), 0.032, 0.006, 2.5, 7, 3, "chrome"))
    # the lid has been lost for years
    t = duct((-0.52, -0.215, 0), (0.53, -0.150, 0), 0.215, (0, 0, -1), 0.003, "paper", 5)
    t = dice(t, xs=(-0.345, -0.31, -0.27, 0.27, 0.31, 0.345))
    t.v[:, 2] += [drape(x) for x in t.v[:, 0]]
    g.append(t.wear(0.3))
    a = math.degrees(math.atan2(0.065, 1.05))
    g.append(words("MINE", "trim", PEN, h=0.150, z=0.0045, thin=0.012).rot("z", -a).xf(under(0.01, -0.182, -0.2025)))
    g.append(words("KAPUT", "accent", ANTON, w=0.56, z=0.0015, thin=0.015).xf(under(0, 0.215, BACK)))
    for x, y in ((-0.60, -0.40), (0.60, -0.40), (-0.55, 0.255), (0.55, 0.255)):
        q = join(lathe([(0.030, 0), (0.028, 0.006), (0.018, 0.010), (0, 0.011)], 10, "chrome", caps=NO, ang=60), flat([(-0.018, -0.004), (0.018, -0.004), (0.018, 0.004), (-0.018, 0.004)], "trim", 0.0118),
                 flat([(-0.004, -0.018), (0.004, -0.018), (0.004, 0.018), (-0.004, 0.018)], "trim", 0.0119))
        g.append(q.rot("z", 37 + 300 * x * y).xf(under(x, y, BACK)))
    return g


def stick(x, cork=False):
    """Ball, shaft and grip round the pivot, standing straight up."""
    r = 0.156
    p = [(r * math.sin(rad(q)), r * math.cos(rad(q))) for q in (86, 74, 62, 50)]
    p += [(0.95 * q[0], 0.95 * q[1]) for q in p[-1:]] + [(0.95 * r * math.sin(rad(q)), 0.95 * r * math.cos(rad(q))) for q in (36, 18)]
    g = [lathe(p, 22, "plastic", caps=NO, ang=22, wear=0.5), lathe([(0.050, 0.138), (0.046, 0.158), (0.030, 0.176), (0.022, 0.178)], 14, "trim", caps=NO, ang=50),
         lathe([(0.0215, 0.150), (0.0215, 0.400)], 10, "chrome", caps=NO, ang=60, wear=0)]
    if cork:
        # the old grip is lost, this one came out of a bottle
        prof = [(0.060, 0.338), (0.068, 0.345), (0.064, 0.385), (0.066, 0.418), (0.086, 0.440), (0.095, 0.468), (0.093, 0.500), (0.076, 0.520), (0.040, 0.529), (0, 0.531)]
        old = [lathe(prof, 16, "wood", caps=(True, False), ang=70)]
        rnd = random.Random(11)
        z_, r_ = [q[1] for q in prof[:-2]], [q[0] for q in prof[:-2]]
        for _ in range(17):
            z, a, w, h = rnd.uniform(0.35, 0.515), rnd.uniform(0, TAU), rnd.uniform(0.004, 0.008), rnd.uniform(0.003, 0.006)
            q = []
            for i in range(5):
                t = a + w / 0.08 * math.cos(TAU * i / 5 + 1)
                y = z + h * math.sin(TAU * i / 5 + 1)
                rr = np.interp(y, z_, r_) + 0.0008
                q.append((rr * math.cos(t), rr * math.sin(t), y))
            old.append(outward(Geo(np.array(q), [(0, 1, 2, 3, 4)], "trim", 60, -1), (0, 0, z)))
        g.append(patina(join(old), 0.004, 26, 4))
        g.append(lathe([(0.034, 0.336), (0.034, 0.352)], 6, "chrome", caps=(True, False), ang=30))
    else:
        n = 20
        v, f = [], []
        rings = [(0.334, 0.030, 0), (0.340, 0.040, 1), (0.392, 0.043, 1), (0.397, 0.036, 0), (0.404, 0.036, 0), (0.409, 0.043, 1), (0.450, 0.043, 1), (0.455, 0.036, 0), (0.462, 0.036, 0), (0.467, 0.043, 1), (0.512, 0.043, 1), (0.518, 0.036, 2)]
        for z, q, tooth in rings:
            for i in range(n):
                rr = q * (0.90 if tooth == 1 and i % 2 else 1.0)
                v.append((rr * math.cos(TAU * i / n), rr * math.sin(TAU * i / n), z + (0.010 if tooth == 2 and i % 2 else 0)))
        for j in range(len(rings) - 1):
            f += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
        v.append((0, 0, 0.508))
        f += [((len(rings) - 1) * n + i, (len(rings) - 1) * n + (i + 1) % n, len(v) - 1) for i in range(n)]
        g += [Geo(v, f, "accent", 28.0, 0.5), lathe([(0.034, 0.316), (0.034, 0.333), (0.0, 0.334)], 6, "chrome", caps=(True, False), ang=30)]
    return join(g).move(x, GY, GZ)


def aerial():
    """Telescopic, half out, sat on at least once, with the ribbon that says whose frequency it is."""
    d = unit(np.array((0.10, math.cos(rad(42)), math.sin(rad(42)))))
    p = MAST.copy()
    g = [ball(0.046, 12, 8, "chrome").move(*p)]
    tie = None
    for i, (r, l, dx, dz) in enumerate(((0.034, 0.66, 0, 0), (0.028, 0.62, 0, 0), (0.0225, 0.60, 0.015, 0.0), (0.0175, 0.56, 0.10, -0.05), (0.0125, 0.52, 0.16, -0.09))):
        d = unit(d + (dx, 0, dz))
        n = (10, 10, 8, 8, 6)[i]
        s = lathe([(r * 0.8, -0.02), (r, 0.0), (r, l - 0.035), (r * 1.10, l - 0.030), (r * 1.10, l - 0.008), (r * 0.82, l)], n, "chrome", caps=(False, True), ang=50, wear=0)
        g.append(place(s, p, d))
        if i == 2:
            tie = p + d * l * 0.30, d.copy()
        p = p + d * l
    g.append(ball(0.030, 8, 6, "accent").move(*(p + d * 0.018)))
    # ribbon
    at, a = tie
    fly = unit(np.array((0.66, -0.16, -0.74)))
    nrm = unit(np.cross(a, fly))
    L, H = 0.80, 0.300

    def pos(u, v, lift=0.0):
        """u along the ribbon 0..1, v across it (along the aerial) -0.5..0.5."""
        q = at + a * (v * H * (1 - 0.10 * u)) + fly * (u * L) + np.array((0.0, 0.0, -0.10)) * u * u
        w = 0.060 * math.sin(u * 5.2 + v * 1.3) * (0.25 + u) + 0.03 * math.sin(v * 4 + 1) * u
        return q + nrm * (w + lift)

    nu, nv = 9, 4
    for s in (1, -1):
        v, f = [], []
        for i in range(nu + 1):
            for j in range(nv + 1):
                u, w = i / nu, j / nv - 0.5
                if i == nu:
                    u -= 0.17 * (1 - abs(w) * 2)      # swallow tail
                v.append(pos(u, w, s * 0.002))
        for i in range(nu):
            for j in range(nv):
                q = (i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1)
                f.append(q)
        o = Geo(np.array(v), f, "accent", 80, 0.2)
        fn, _ = o.normals()
        if (fn @ nrm).mean() * s < 0:
            o.f = [q[::-1] for q in o.f]
        g.append(o)
        t = words("13", "trim", ANTON, h=0.215, z=0, thin=0.02)
        t = dice(t, xs=[(i / nu / 2 - 0.40) * L * (-1 if s > 0 else 1) for i in range(3, 12)], ys=[(j / nv / 2 - 0.5) * H for j in range(1, 2 * nv)])
        # the figures stand on the ribbon's own axes and read from both sides
        t.v = np.array([pos(0.40 + (-q[0] if s > 0 else q[0]) / L, q[1] / H, s * 0.0065) for q in t.v])
        fn, _ = t.normals()
        t.f = [c[::-1] if (fn[i] @ nrm) * s < 0 else c for i, c in enumerate(t.f)]
        g.append(t.wear(-1))
    c, up = at, a
    e1 = unit(np.cross(up, (0, 0, 1)))
    e2 = np.cross(up, e1)
    for o in (-0.105, 0.105):
        loop = [c + up * o + (e1 * math.cos(t) + e2 * math.sin(t)) * 0.030 for t in np.linspace(0, TAU, 9)[:-1]]
        g.append(ziptie(loop, 0.022, 0.006, "trim", 0.05, 2 if o > 0 else 5, up=up))
    return join(g)


def body():
    return join(*case(), gimbal(-GX), gimbal(GX), *trims(), *meter(), *middle(), *print_(), *edge(), *rear())


if __name__ == "__main__":
    gk.reset()
    draft = "draft" in sys.argv
    write_nodes("transmitter", {"transmitter": (body(), (0, 0, 0), None), "stick_l": (stick(-GX, True), (-GX, GY, GZ), "transmitter"), "stick_r": (stick(GX), (GX, GY, GZ), "transmitter"),
                                "antenna": (aerial(), tuple(MAST), "transmitter")}, folder=k.ROOT + "/.cache/guns/t" if draft else None, reach=0.25, size=1.0 if "big" in sys.argv else 0.1)
