"""The Plughole: a washbasin tipped forward, a U-bend behind it, and something that lives in the drain."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402
import sdf  # noqa: E402

ZP = 0.215
AX = 0.325                       # axis of the waste above the pivot
PR = 0.044                       # pipe
RIM = 0.570                      # front face of the basin
TIP = 0.660
IN = ((0.100, 0.345), (0.135, 0.354), (0.170, 0.377), (0.202, 0.415), (0.228, 0.475), (0.243, 0.530), (0.252, 0.564))    # inside of the bowl: r, y
FY = pchip(IN)
N = 32


def outline(q, y):
    """Outer edge of the basin, scaled by q: rounder below, a deck for the taps above."""
    a = np.arange(N) * TAU / N
    c, s = np.cos(a), np.sin(a)
    e = 2 / 2.7
    return np.stack([np.sign(c) * np.abs(c) ** e * 0.302 * q, np.full(N, y), np.sign(s) * np.abs(s) ** e * np.where(s > 0, 0.322, 0.288) * q], 1)


def ring(r, y):
    a = np.arange(N) * TAU / N
    return np.stack([r * np.cos(a), np.full(N, y), r * np.sin(a)], 1)


def basin():
    o = [ring(0.092, 0.314), ring(0.155, 0.332), ring(0.215, 0.378), lerp(ring(0.258, 0.445), outline(0.88, 0.445), 0.45), outline(0.965, 0.520), outline(1.0, 0.541), outline(1.0, 0.560), outline(0.972, RIM),
         ring(0.262, RIM)]
    b = loft(o + [ring(r, y) for r, y in IN[::-1]], caps=NO, mat="white", ang=50, wear=0.35)
    return b


def body():
    b = basin()
    fn, ar = b.normals()                    # the back of the bowl looks to -Y
    if float((fn[:N, 1] * ar[:N]).sum()) > 0:
        b.f = [q[::-1] for q in b.f]
    g = [b]
    t = [gk.words("ABYSS", "trim", SLAB, h=0.052, thin=0.02).move(0, 0.206, 0), gk.words("SANITARY WARE", "trim", BEBAS, w=0.150).move(0, 0.163, 0),
         gk.words("IT LOOKS BACK", "trim", BEBAS, w=0.118).move(0, 0.137, 0)]
    g.append(gk.project(join(t), b, gk.back(0, 0.0, 0), 0.0015, 0.024))
    # hairline crack from the rim
    c = [(0.205, -0.262), (0.186, -0.226), (0.196, -0.196), (0.170, -0.170), (0.176, -0.140), (0.150, -0.118)]
    w = [0.0026, 0.0022, 0.0020, 0.0018, 0.0012, 0.0002]
    v = [(x - h, z) for (x, z), h in zip(c, w)] + [(x + h, z) for (x, z), h in zip(c, w)][::-1]
    n = len(c)
    cr = Geo([(x, z, 0) for x, z in v], [(i, i + 1, 2 * n - 2 - i, 2 * n - 1 - i) for i in range(n - 1)], "trim", 30, -1)
    fn, _ = cr.normals()
    if fn[0][2] < 0:
        cr.f = [q[::-1] for q in cr.f]
    g.append(gk.project(cr, b, gk.fore(0, 0.9, 0), 0.0012, 0.013))
    # waste: flange, cross, and the dark behind it
    g.append(ylathe([(0.080, 0.300), (0.080, 0.341), (0.086, 0.349), (0.098, 0.353), (0.107, 0.351), (0.110, 0.344)][::-1], 28, "chrome", ang=50))
    g.append(ylathe([(0.081, 0.300), (0, 0.300)][::1], 20, "glass", ang=80, wear=0))
    for a in (45, 135):
        g.append(box(0.158, 0.013, 0.011, 0.0025, 1, "chrome").rot("y", a).move(0, 0.340, 0))
    g.append(ylathe([(0.0, 0.330), (0.015, 0.334), (0.015, 0.350), (0.011, 0.354), (0.006, 0.352), (0, 0.352)], 10, "chrome", ang=40))
    for s in (-1, 1):       # it looks back
        q = np.linspace(0, TAU, 11)[:-1]
        al = [(0.0225 * math.cos(t), 0.0105 * np.sign(math.sin(t)) * abs(math.sin(t)) ** 1.3 * (1.0 if math.sin(t) < 0 else 0.62)) for t in q]
        e = [flat(al, "glow", 0.0), flat([(-0.0028, -0.0088), (0.0028, -0.0088), (0.0028, 0.0052), (-0.0028, 0.0052)], "trim", 0.0008)]
        g.append(join(e).rot("z", s * 14).xf(gk.fore(s * 0.036, 0.318, 0.004)))
    # overflow with the chain, plug hanging over the edge
    oy = float(FY(0.215))
    g.append(place(lathe([(0.021, -0.004), (0.022, 0.003), (0.016, 0.005), (0.012, 0.002)], 12, "chrome", caps=NO, ang=45), (0, oy - 0.002, 0.215), (0, 0.80, -0.60)))
    g.append(place(lathe([(0.0125, 0.0022), (0, 0.0022)], 10, "trim", caps=NO, wear=0), (0, oy - 0.002, 0.215), (0, 0.80, -0.60)))
    pl = np.array((0.098, 0.640, -0.330))
    path = catmull([(0.0, oy + 0.008, 0.212), (0.030, oy + 0.050, 0.165), (0.120, 0.580, -0.010), (0.170, 0.590, -0.170), (0.150, 0.606, -0.272), tuple(pl + (0.0, 0.0, 0.018))], 3)
    g.append(tube(path, 0.0024, 4, mat="chrome", ang=70, wear=0.3))
    for q in k.resample(path, 0.0255)[:-1]:            # ball chain
        g.append(ball(0.0072, 4, 2, "chrome").move(*q).ang(80))
    p = [lathe([(0.036, 0), (0.046, 0.022), (0.053, 0.026), (0.053, 0.033), (0.044, 0.036), (0, 0.036)], 14, "rubber", caps=(True, False), ang=40, wear=0.6),
         torus(0.010, 0.0024, 8, 4, "chrome").rot("x", 90).move(0, 0, 0.043)]
    g.append(join(p).move(0, 0, -0.050).rot("x", 14).rot("y", -10).move(*(pl + (0, 0, 0.020))))
    return join(g)


def tap(btn):
    """Pillar tap standing on z = 0, spout to -Y."""
    g = [lathe([(0.030, 0), (0.030, 0.007), (0.020, 0.014), (0.0175, 0.028), (0.0175, 0.066), (0.023, 0.072), (0.023, 0.084), (0.013, 0.092), (0.010, 0.112)], 12, "chrome", caps=NO, ang=45)]
    s = fillet([(0, 0, 0.050), (0, -0.060, 0.066), (0, -0.094, 0.066), (0, -0.096, 0.036)], 0.026, 3)
    g.append(tube(s, 0.0125, 8, mat="chrome", ang=50, wear=0.6, scale=[1.15] + [1.0] * (len(s) - 2) + [1.12]))
    g.append(lathe([(0.016, 0.108), (0.017, 0.116), (0.017, 0.128), (0.012, 0.133)], 10, "chrome", caps=(True, False), ang=40))
    g.append(lathe([(0.0125, 0.132), (0.0115, 0.136), (0, 0.138)], 10, "white", caps=NO, ang=50, wear=0.1))
    g.append(flat(circle(0.0062, 8), btn, 0.1386))
    for i in range(4):
        d = np.array((math.cos(rad(90 * i + 25)), math.sin(rad(90 * i + 25)), 0))
        c = np.array((0, 0, 0.121))
        g.append(place(lathe([(0.0062, 0.012), (0.0052, 0.028), (0.0095, 0.036), (0.0085, 0.044), (0, 0.047)], 6, "chrome", caps=NO, ang=60), c, d))
    return join(g)


def nut(r, h, mat="chrome", n=8):
    return lathe([(PR * 0.98, 0), (r * 0.93, 0), (r, h * 0.12), (r, h * 0.80), (r * 0.92, h * 0.92), (PR * 1.12, h), (PR * 0.98, h)], n, mat, caps=NO, ang=32)


def pipes():
    zl, yb, yr = 0.046, -0.196, -0.388
    zt = AX + 0.052
    p = fillet([(0, 0.288, AX), (0, yb, AX), (0, yb, zl), (0, yr, zl), (0, yr, zt), (0, -0.560, zt)], [0, 0.070, 0.0955, 0.0955, 0.070, 0], 5)
    g = [tube(p, PR, 12, mat="chrome", ang=60, wear=0.5)]
    g.append(ylathe([(PR, 0.262), (0.100, 0.262), (0.106, 0.272), (0.106, 0.300), (0.112, 0.304), (0.112, 0.318)], 16, "rubber", ang=40, wear=0.4).move(0, 0, AX))
    g.append(place(nut(0.082, 0.040, n=8), (0, 0.262, AX), (0, -1, 0)))
    g.append(place(nut(0.062, 0.042), (0, -0.078, AX), (0, -1, 0)))
    g.append(place(nut(0.062, 0.042), (0, yb, 0.212), (0, 0, -1)))
    g.append(place(nut(0.062, 0.042), (0, yr, 0.170), (0, 0, 1)))
    g.append(place(nut(0.062, 0.040), (0, -0.466, zt), (0, -1, 0)))
    # clean-out eye at the bottom of the bend
    ym = (yb + yr) / 2
    g.append(lathe([(0.026, -0.036), (0.030, -0.030), (0.030, 0.000), (0.024, 0.010)], 10, "chrome", caps=(True, False), ang=40).move(0, ym, zl - PR + 0.008))
    g.append(lathe([(0.017, 0), (0.017, 0.014)], 6, "brass", caps=(True, True), ang=30).move(0, ym, zl - PR - 0.040))
    # plunger on the far end
    yp = -0.538
    c = [(0.079, yp), (0.086, yp - 0.006), (0.085, yp - 0.022), (0.072, yp - 0.050), (0.046, yp - 0.070), (0.030, yp - 0.082), (0.028, yp - 0.108), (0.021, yp - 0.112), (0.016, yp - 0.112)]
    g.append(ylathe(c[::-1], 16, "red", ang=50, wear=0.4).move(0, 0, zt))
    g.append(ylathe([(0.079, yp), (PR, yp + 0.004)], 16, "red", wear=0.2).move(0, 0, zt))
    g.append(ylathe([(0, -0.838), (0.012, -0.836), (0.0165, -0.828), (0.0165, yp - 0.100)], 9, "wood", ang=45).move(0, 0, zt))
    # ball valve with a red lever
    v = [ylathe([(PR, 0.062), (0.060, 0.062), (0.060, 0.092), (0.052, 0.098), (0.052, 0.104)], 8, "brass", ang=30), ylathe([(0.050, 0.100), (0.066, 0.114), (0.070, 0.132), (0.066, 0.150), (0.050, 0.164)], 14, "brass", ang=50),
         ylathe([(0.052, 0.160), (0.052, 0.166), (0.060, 0.172), (0.060, 0.202), (PR, 0.202)], 8, "brass", ang=30)]
    g.append(join(v).move(0, 0, AX))
    g.append(lathe([(0.020, 0.058), (0.020, 0.082), (0.012, 0.086), (0.012, 0.100)], 8, "brass", caps=NO, ang=35).move(0, 0.132, AX))
    lv = join(sweep([(0, 0, 0.092), (0.034, 0, 0.092), (0.052, 0, 0.106), (0.150, 0, 0.108)], [(-0.0035, -0.013), (0.0035, -0.013), (0.0035, 0.013), (-0.0035, 0.013)], normals=np.tile((0, 1.0, 0), (4, 1)), mat="red", ang=30, wear=0.8),
              gk.nyloc(0.012, "chrome").move(0, 0, 0.096))
    g.append(lv.rot("z", 222).move(0, 0.132, AX))
    return join(g)


def bracket():
    """Cast bracket, the sort that holds up cisterns, with two pipe clips."""
    z1 = AX - PR - 0.004
    o = [(-0.115, 0.066), (0.115, 0.066), (0.120, 0.084), (0.066, 0.112), (0.046, 0.160), (0.052, 0.210), (0.098, z1 - 0.012), (0.100, z1), (-0.088, z1), (-0.086, z1 - 0.012), (-0.046, 0.210), (-0.042, 0.160), (-0.064, 0.112), (-0.120, 0.084)]
    o = rounded(o, [0.006, 0.006, 0.006, 0.04, 0.04, 0.03, 0.006, 0.003, 0.003, 0.006, 0.03, 0.04, 0.04, 0.006], 2)
    g = [gk.tongue(0.070, 0.072, 0.058), xplate(o, -0.015, 0.015, 0.005, [circle(0.020, 10) + (0.002, 0.150), circle(0.013, 8) + (0.004, 0.204)], mat="metal"),
         box(0.080, 0.236, 0.014, 0.003, 1, "metal").move(0, 0, 0.070)]
    for y in (-0.052, 0.036):
        r = PR + 0.0035
        w = [(r * math.cos(t), y, AX + r * math.sin(t)) for t in np.linspace(-0.55 * PI, 1.55 * PI, 15)]
        g.append(gk.band(w, 0.024, 0.005, "brass", False, 0.6, up=(0, 1, 0)))
        g.append(box(0.048, 0.026, 0.010, mat="brass").move(0, y, z1 + 0.001))
        for s in (-1, 1):
            g.append(bolt(0.0075, None, "chrome").rot("y", s * 90).move(s * 0.015, y, z1 - 0.018))
    for s in (-1, 1):
        for y in (-0.094, 0.094):
            g.append(bolt(0.0095, None, "chrome").move(s * 0.028, y, 0.077))
    return join(g)


def goo():
    """What is in the drain, let out: two long arms and two short ones, winding into the hole."""
    kk = 2.5
    # start angle and radius, end radius, weight
    arms = ((90.0, 0.045, 0.246, 1.0), (270.0, 0.045, 0.238, 1.0), (178.0, 0.122, 0.206, 0.62), (356.0, 0.122, 0.222, 0.66))
    base = pchip([(0.030, 0.306), (0.050, 0.316), (0.068, 0.338), (0.082, 0.353), (0.098, 0.356), (0.112, 0.352)] + list(IN[1:]))

    def f(p):
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        r = np.maximum(np.hypot(x, z), 1e-4)
        th = np.arctan2(z, x)
        rc = np.clip(r, 0.034, 0.250)
        sl = (base(rc + 0.002) - base(rc - 0.002)) / 0.004
        h = (y - (base(rc) + 0.0015)) / np.sqrt(1 + sl * sl)
        d = np.full(len(p), 1.0)
        for a0, r0, rm, q in arms:
            t = np.clip((r - 0.085) / (rm - 0.085), 0, 1)
            end = np.exp(-((r - rm + 0.010) / 0.010) ** 2)
            a = rad(a0) + kk * np.log(np.maximum(r, 0.085) / 0.085) + 0.09 * np.sin(30 * r + a0)
            u = ((th - a + PI) % TAU - PI) * r / np.sqrt(1 + kk * kk * (r > 0.085))
            w = q * (0.0215 * (1 - t) + 0.0070 + 0.0050 * end)
            c = q * (0.0110 * (1 - t) + 0.0060 + 0.0030 * end)
            e = (np.sqrt((u / w) ** 2 + (h / c) ** 2) - 1) * np.minimum(w, c)
            d = sdf.smin(d, np.maximum(np.maximum(e, r - rm), r0 - r), 0.007)
        # over the lip and down
        drip = ((0.052, 0.520, -0.235), (0.050, 0.572, -0.262), (0.049, 0.584, -0.292), (0.048, 0.583, -0.335))
        for (a, b), (ra, rb) in zip(zip(drip, drip[1:]), ((0.012, 0.012), (0.012, 0.009), (0.009, 0.0062))):
            d = sdf.smin(d, sdf.capsule(p, a, b, ra, rb), 0.008)
        d = sdf.smin(d, sdf.ellipsoid(p, (0.048, 0.582, -0.346), (0.0115, 0.0115, 0.017)), 0.007)
        for c, q in (((-0.196, 0.118), 0.017), ((-0.108, -0.196), 0.015)):
            d = np.minimum(d, sdf.ellipsoid(p, (c[0], float(FY(math.hypot(*c))) + 0.002, c[1]), (q, q * 0.7, q)))
        return d

    return sdf.surface(f, (-0.262, 0.296, -0.385), (0.262, 0.612, 0.262), 0.0046, 1260, "glass", 180.0, 0.0)


def gadgets():
    """Servo, receiver and the leads between them."""
    g = []
    arm = zplate(rounded([(-0.015, -0.014), (0.015, -0.014), (0.008, 0.092), (-0.008, 0.092)], 0.007, 1), 0.076, 0.084, 0, mat="white")
    sv = join(gk.servo("plastic", lite=True), arm.rot("z", 62).move(0, 0.045, 0)).scale(0.72)
    g.append(sv.move(0.0, 0.004, AX + PR + 0.040))
    e = np.array((0.0 - 0.72 * 0.082 * math.sin(rad(62)), 0.004 + 0.72 * (0.045 + 0.082 * math.cos(rad(62))), AX + PR + 0.040 + 0.72 * 0.084))
    a = rad(222)
    l = np.array((0.138 * math.cos(a), 0.132 + 0.138 * math.sin(a), AX + 0.112))
    g.append(rod(e + (0, 0, 0.004), l + (0, 0, 0.004), 0.0040, 5, "chrome"))
    for q in (e, l):
        g.append(lathe([(0.0075, -0.006), (0.0075, 0.010), (0, 0.011)], 7, "brass", caps=NO, ang=35).move(*q))
    rx = [box(0.034, 0.104, 0.066, 0.005, 1, "plastic"), box(0.0352, 0.064, 0.044, mat="accent")]
    g.append(join(rx).move(0.036, -0.004, 0.150))
    g.append(gk.words("CH 4: DOWN", "trim", BEBAS, w=0.056).xf(gk.side(1, 0.0540, -0.004, 0.150)))
    g.append(lead([(0.020, -0.066, AX + PR + 0.030), (0.052, -0.090, AX + 0.020), (0.064, -0.080, AX - 0.080), (0.046, -0.050, 0.200), (0.036, -0.030, 0.184)], 0.0062, "rubber", 5, 2))
    g.append(tube(catmull([(0.036, 0.040, 0.180), (0.060, 0.048, 0.260), (0.078, 0.040, 0.360), (0.090, 0.016, 0.500)], 2), 0.0028, 4, mat="rubber", wear=0))
    return join(g)


def main():
    gk.reset()
    up = [body(), goo()]
    for s, c in ((1, "red"), (-1, "accent")):
        up.append(tap(c).xf(gk.fore(s * 0.158, RIM - 0.001, 0.250)))
    parts = [q.move(0, 0, AX) for q in up] + [pipes(), bracket(), gadgets()]
    if "--count" in sys.argv:
        print("COUNT", [q.tris() for q in parts])
    barrel = join(parts).move(0, 0, ZP)
    write_gun("plughole", pintle(ZP, 0.115, inner=0.078), barrel, (0, 0, ZP), (0, TIP, ZP + AX))


if __name__ == "__main__":
    main()
