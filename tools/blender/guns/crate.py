"""Loot crate: dirty planks, steel corners, real gaps between the boards so light inside leaks out.

Nodes: base (origin on the floor, middle) and lid (origin on the hinge line, back edge). The front is +Y.
The lid opens by turning about +X: rotation.x = 0 is shut, about +1.9 is thrown right back.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402

HX, HY = 0.775, 0.530            # outer face of the planks
T = 0.042                        # plank
Z0, Z1 = 0.075, 0.832            # planking of the body
ZL = 0.842                       # parting line
TOP = 0.980
GAP = 0.013
HINGE = (0.0, -0.566, ZL)


def studs(pts, d, r=0.0145, mat="metal"):
    """Forged nail heads."""
    g = lathe([(r, 0), (r * 0.72, r * 0.42), (0, r * 0.55)], 4, mat, caps=NO, ang=50)
    return join([place(g, p, d, spin=37 * i) for i, p in enumerate(pts)])


def plank(ln, h, t=T, seed=0, chips=1, cuts=2, ends=0.006):
    """Sawn board along X standing on edge: h high (Z), t thick (Y), centred."""
    rnd = random.Random(seed)
    a, b = ln / 2, h / 2
    j = lambda: rnd.uniform(-1, 1) * ends
    o = [(-a + j(), -b)]
    for s in (-1, 1):
        xs = sorted(rnd.uniform(-a * 0.75, a * 0.75) for _ in range(chips)) if rnd.random() < 0.75 else []
        if s > 0:
            xs = xs[::-1]
        for x in xs:            # splinters out of the long edge
            w, d = rnd.uniform(0.03, 0.09), rnd.uniform(0.006, 0.013)
            o += [(x + s * w * 0.6, s * b), (x + s * w * 0.1, s * (b - d)), (x - s * w * 0.4, s * (b - d * 0.7)), (x - s * w * 0.55, s * b)][::1] if s > 0 else [(x - w * 0.6, -b), (x - w * 0.1, -b + d), (x + w * 0.4, -b + d * 0.7), (x + w * 0.55, -b)]
        if s < 0:
            o += [(a + j(), -b), (a + j(), 0.0), (a + j(), b)]
        else:
            o += [(-a + j(), b), (-a + j(), 0.0)]
    g = yplate(o, -t / 2, t / 2, 0.0045, mat="wood")
    if cuts:
        g = gk.dice(g, xs=np.linspace(-a, a, cuts + 2)[1:-1] + 0.003)
    return gk.patina(g, 0.0035, 7.0, seed)


def dark(g, d):
    """Tar the faces that look towards d: the inside of the box."""
    g = g.copy()
    fn, _ = g.normals()
    d = unit(np.asarray(d, float))
    g.m = ["trim" if fn[i] @ d > 0.8 else m for i, m in enumerate(g.m)]
    return g


def rows():
    h = (Z1 - Z0 - 2 * GAP) / 3
    return h, [Z0 + h / 2 + i * (h + GAP) for i in range(3)]


def angle(leg, z0, z1, t=0.009, b=0.0025):
    """Steel angle round the corner at +x +y, its inner corner at the origin."""
    o = [(t, t), (-leg, t), (-leg, 0), (0, 0), (0, -leg), (t, -leg)]
    return zplate(o, z0, z1, b, mat="metal")


def rope(p0, p1, drop, r=0.0145, n=6):
    p = k.sag(p0, p1, drop, n)
    g = [tube(p, r, 5, mat="fabric", ang=70, wear=0.2)]
    for q in (p0, p1):
        g.append(ball(r * 1.75, 5, 3, "fabric").scale(0.8, 1.05, 1).move(*q))
    return join(g)


def arrow(w=0.12, h=0.18):
    return flat([(-w * 0.17, 0), (w * 0.17, 0), (w * 0.17, h * 0.50), (w * 0.5, h * 0.50), (0, h), (-w * 0.5, h * 0.50), (-w * 0.17, h * 0.50)], "white", 0.0015)


def body():
    g = []
    h, zs = rows()
    for i, z in enumerate(zs):
        g.append(dark(plank(2 * HX - 0.004, h, seed=10 + i).move(0, HY - T / 2, z), (0, -1, 0)))
        g.append(dark(plank(2 * HX - 0.004, h, seed=20 + i).rot("z", 180).move(0, -HY + T / 2, z), (0, 1, 0)))
        for s in (-1, 1):
            g.append(dark(plank(2 * (HY - T) - 0.004, h, seed=30 + i + 5 * s, cuts=1).rot("z", s * -90).move(s * (HX - T / 2), 0, z), (-s, 0, 0)))
    # floor and skids
    g.append(dark(box(2 * (HX - T), 2 * (HY - T), 0.030, mat="wood").move(0, 0, Z0 + 0.016), (0, 0, 1)))
    for y in (-0.400, 0.400):
        g.append(gk.patina(box(1.500, 0.110, Z0, 0.006, 1, "wood"), 0.003, 6, 4).move(0, y, Z0 / 2))
    # battens
    zm, zh = (Z0 + Z1) / 2, Z1 - Z0 - 0.004
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.append(gk.patina(bevel(box(0.112, 0.026, zh, mat="wood"), 0.005, 1), 0.003, 9, 20 + sx + 2 * sy).move(sx * 0.545, sy * (HY + 0.013), zm))
            g.append(studs([(sx * 0.545 + (0.020 if i % 2 else -0.020), sy * (HY + 0.0265), z) for i, z in enumerate(zs)], (0, sy, 0)))
            g.append(gk.patina(bevel(box(0.026, 0.100, zh, mat="wood"), 0.005, 1), 0.003, 9, 40 + sx + 2 * sy).move(sx * (HX + 0.013), sy * 0.300, zm))
            g.append(studs([(sx * (HX + 0.0265), sy * 0.300 + (0.018 if i % 2 else -0.018), z) for i, z in enumerate(zs)], (sx, 0, 0)))
            # steel angle up the corner
            a = angle(0.105, Z0 - 0.006, Z1).move(HX, HY, 0)
            a = join(a, studs([(HX - 0.070, HY + 0.009, z) for z in (Z0 + 0.06, zm, Z1 - 0.06)], (0, 1, 0)), studs([(HX + 0.009, HY - 0.070, z) for z in (Z0 + 0.06, zm, Z1 - 0.06)], (1, 0, 0)))
            if sx < 0:
                a = a.mirror("x")
            if sy < 0:
                a = a.mirror("y")
            g.append(a)
        # rope handle
        x = sx * (HX + 0.020)
        g.append(rope((x, -0.165, 0.660), (x, 0.165, 0.660), 0.115))
    # stencils
    g.append(gk.words("DO NOT", "white", STENCIL, h=0.186, thin=0.02).xf(gk.fore(0, HY + 0.0035, zs[1])))
    g.append(gk.words("OPEN", "white", STENCIL, h=0.186, thin=0.02).xf(gk.fore(0, HY + 0.0035, zs[0])))
    g.append(gk.words("I MEAN IT", "white", STENCIL, w=0.900, thin=0.02).xf(gk.back(0, -HY - 0.0035, zs[1])))
    for s in (-1, 1):
        a = [arrow(0.100, 0.170).move(x, -0.050, 0) for x in (-0.176, 0.176)] + [flat([(-0.226, -0.076), (0.226, -0.076), (0.226, -0.062), (-0.226, -0.062)], "white", 0.0015), gk.words("UP", "white", STENCIL, h=0.105).move(0, 0.008, 0)]
        g.append(join(a).xf(gk.side(s, HX + 0.0035, 0, zs[0])))
    # staple for the hasp, hinge leaves
    g.append(box(0.120, 0.008, 0.074, mat="metal").move(0, HY + 0.004, 0.735))
    for sx in (-1, 1):
        x = sx * 0.360
        g.append(bevel(box(0.060, 0.008, 0.250, mat="metal"), 0.002, 1).move(x, -HY - 0.004, ZL - 0.135))
        g.append(studs([(x, -HY - 0.008, z) for z in (ZL - 0.080, ZL - 0.215)], (0, -1, 0)))
        for u in (-0.026, 0.026):
            g.append(cyl(0.0145, 0.022, 8, mat="metal").rot("y", 90).move(x + u * 0.9, HINGE[1], ZL))
    return join(g)


def padlock():
    """Brass lock hanging from the origin, facing +Y."""
    a = np.linspace(0, PI, 5)
    p = [(0.030, 0, -0.050)] + [(0.030 * math.cos(q), 0, -0.018 + 0.030 * math.sin(q)) for q in a] + [(-0.030, 0, -0.050)]
    b = yplate(rounded([(-0.056, -0.146), (0.056, -0.146), (0.056, -0.050), (-0.056, -0.050)], 0.014, 1), -0.020, 0.020, 0.006, mat="brass")
    return join(tube(p, 0.0095, 5, mat="chrome", wear=0.4), b, lathe([(0.013, 0), (0.012, 0.003), (0, 0.003)], 8, "trim", caps=NO, ang=40).rot("x", -90).move(0, 0.020, -0.092),
                box(0.006, 0.002, 0.024, mat="trim").move(0, 0.021, -0.108))


def lid():
    g = []
    sk = TOP - 0.040 - ZL            # height of the skirt
    zs = ZL + sk / 2
    ox, oy = HX + 0.028, HY + 0.030
    for s in (-1, 1):
        g.append(dark(plank(2 * ox, sk, 0.036, 50 + s, 1, 2).rot("z", 0 if s > 0 else 180).move(0, s * (oy - 0.018), zs), (0, -s, 0)))
        g.append(dark(plank(2 * (oy - 0.036) - 0.004, sk, 0.036, 60 + s, 0, 1).rot("z", s * -90).move(s * (ox - 0.018), 0, zs), (-s, 0, 0)))
    n = 4
    w = (2 * oy - 0.006 - (n - 1) * GAP) / n
    ys = [-oy + 0.003 + w / 2 + i * (w + GAP) for i in range(n)]
    for i, y in enumerate(ys):      # boards lie flat: stand-up Z becomes Y
        b = plank(2 * ox - 0.006, w, 0.036, 70 + i, 1, 3, 0.004).rot("x", -90)
        g.append(dark(b.move(0, y, TOP - 0.019), (0, 0, -1)))
    for sx in (-1, 1):               # battens inside
        g.append(box(0.090, 2 * oy - 0.090, 0.028, mat="trim").move(sx * 0.560, 0, TOP - 0.051))
    # steel: straps over the top into the hinges, corner caps
    for sx in (-1, 1):
        x = sx * 0.360
        p = fillet([(x, oy + 0.010, ZL + 0.018), (x, oy + 0.010, TOP + 0.004), (x, -oy - 0.010, TOP + 0.004), (x, -oy - 0.010, ZL + 0.012)], 0.012, 1)
        g.append(sweep(p, [(-0.004, -0.030), (0.004, -0.030), (0.004, 0.030), (-0.004, 0.030)], normals=np.tile((1.0, 0, 0), (len(p), 1)), mat="metal", ang=35))
        g.append(cyl(0.0145, 0.026, 8, mat="metal").rot("y", 90).move(x, HINGE[1], ZL))
        g.append(studs([(x, y, TOP + 0.008) for y in (-0.430, -0.145, 0.145, 0.430)], (0, 0, 1)))
        for sy in (-1, 1):
            a = [angle(0.120, ZL + 0.002, TOP + 0.004, 0.008).move(ox, oy, 0), zplate([(ox + 0.008, oy + 0.008), (ox - 0.125, oy + 0.008), (ox + 0.008, oy - 0.125)], TOP, TOP + 0.008, 0.002, mat="metal"),
                 studs([(ox - 0.026, oy - 0.026, TOP + 0.008)], (0, 0, 1), 0.016), studs([(ox - 0.085, oy + 0.008, zs)], (0, 1, 0)), studs([(ox + 0.008, oy - 0.085, zs)], (1, 0, 0))]
            a = join(a)
            if sx < 0:
                a = a.mirror("x")
            if sy < 0:
                a = a.mirror("y")
            g.append(a)
    # hasp and padlock go with the lid
    g.append(yplate(rounded([(-0.036, 0.705), (0.036, 0.705), (0.036, 0.930), (-0.036, 0.930)], 0.018, 1), oy + 0.002, oy + 0.010, 0.002, mat="metal"))
    g.append(studs([(-0.016, oy + 0.010, 0.905), (0.016, oy + 0.010, 0.905)], (0, 1, 0), 0.010))
    g.append(tube([(-0.017, oy - 0.018, 0.750), (-0.017, oy + 0.026, 0.750), (0.017, oy + 0.026, 0.750), (0.017, oy - 0.018, 0.750)], 0.0065, 5, mat="metal", ang=40))
    g.append(padlock().rot("z", 6).move(0, oy + 0.032, 0.745))
    # inside, for whoever opens it
    z = TOP - 0.0388
    under = np.array([[-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, -1, z], [0, 0, 0, 1.0]])
    t = gk.words("OK THEN", "white", STENCIL, w=0.900, thin=0.02, z=0.0)
    cuts = [y for i in range(n - 1) for y in (ys[i] + w / 2 - 0.004, ys[i + 1] - w / 2 + 0.004)]
    t = gk.dice(t, ys=cuts).filter(lambda c, nn: not any(cuts[2 * i] < c[1] < cuts[2 * i + 1] for i in range(n - 1)))
    g.append(t.xf(under))
    # delivery note on top
    l = [zplate(rrect(0.330, 0.215), 0, 0.0025, 0, mat="paper"), flat(rrect(0.330, 0.050) + (0, 0.082), "red", 0.0032), gk.words("SIGN HERE, THEN RUN", "white", BEBAS, w=0.285, z=0.0040).move(0, 0.082, 0),
         gk.words("TO: YOU", "trim", MARKER, h=0.044, z=0.0034, thin=0.02).move(-0.055, 0.018, 0), gk.words("FROM: NOT DALE", "trim", MARKER, w=0.262, z=0.0034, thin=0.02).move(0, -0.052, 0)]
    g.append(join(l).rot("z", 7).move(0.0, ys[2] + 0.004, TOP + 0.0015))
    return join(g)


def main():
    gk.reset()
    rnd = np.random.RandomState(3)
    ph, fr = rnd.uniform(0, TAU, (3, 3)), rnd.uniform(1.5, 4.5, (3, 3))

    def grime(v, n):
        """It has been in a shed: dirt everywhere, most of it low down."""
        q = sum(np.sin(v[:, i % 3] * fr[i, 0] + v[:, (i + 1) % 3] * fr[i, 1] + ph[i, 0]) for i in range(3)) / 3
        return 0.30 + 0.14 * q + 0.30 * smoothstep(0.38, 0.0, v[:, 2])

    write_nodes("crate", {"base": (body(), (0, 0, 0), None), "lid": (lid(), HINGE, None)}, reach=0.45, grime=grime)


if __name__ == "__main__":
    main()
