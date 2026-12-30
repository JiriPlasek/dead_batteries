"""The Finger: a brass hand on a side altar, sunburst, candles, velvet. It only ever points."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402
import hand as hd  # noqa: E402

ZP = 0.215
Q = 0.0050                       # metres per millimetre of hand
HY = 0.330                       # knuckles
AT = 0.150                       # top of the altar
AX = AT + 0.262                  # middle of the hand


def oval(rx, rz, y, n=26):
    a = np.arange(n) * TAU / n
    return np.stack([rx * np.cos(a), np.full(n, y), rz * np.sin(a)], 1)


def cuff():
    """Engraved cuff: roped edges, a band with studs, a turned-back flare."""
    n = 24
    rows = [(0.112, 0.152, -0.330), (0.124, 0.166, -0.336), (0.128, 0.170, -0.346), (0.124, 0.166, -0.356), (0.119, 0.160, -0.362), (0.120, 0.161, -0.442),
            (0.130, 0.172, -0.456), (0.126, 0.168, -0.466), (0.121, 0.162, -0.470), (0.127, 0.169, -0.500), (0.140, 0.184, -0.532), (0.146, 0.191, -0.542), (0.124, 0.166, -0.536)]
    g = [gk.outward(loft([oval(a, b, y, n) for a, b, y in rows], caps=NO, mat="accent", ang=48), (0, -0.44, 0), (0, 1, 0))]
    g.append(yplate(oval(0.123, 0.165, 0, n)[:, [0, 2]], -0.522, -0.512, 0, mat="trim", wear=0.2))
    g.append(providence().move(0, -0.522, 0))
    for i in range(12):
        a = TAU * i / 12 + 0.13
        p = np.array((0.1195 * math.cos(a), -0.401, 0.1605 * math.sin(a)))
        nn = unit(np.array((math.cos(a) / 0.1195, 0, math.sin(a) / 0.1605)))
        g.append(place(lathe([(0.016, 0), (0.016, 0.004), (0.010, 0.010), (0, 0.012)], 4 if i % 2 else 8, "brass" if i % 2 else "red", caps=NO, ang=40), p, nn))
    return join(g)


def providence():
    """An eye in a triangle, for whoever is driving. Faces -Y."""
    tri = np.array([(math.cos(rad(a)), math.sin(rad(a))) for a in (90, 210, 330)])
    c = np.array((0, -0.022))
    o, i = tri * 0.128 + c, tri * 0.094 + c
    g = [yplate(rounded(o, 0.006, 1), -0.009, 0.0, 0.003, [rounded(i, 0.003, 1)], mat="accent")]
    for q in range(12):       # rays out of the frame
        a = rad(30 * q + 15)
        r0, r1 = 0.070, (0.118 if q % 2 else 0.104)
        d, n = np.array((math.cos(a), math.sin(a))), np.array((-math.sin(a), math.cos(a)))
        g.append(yplate(ccw(np.array([d * r0 - n * 0.007, d * r0 + n * 0.007, d * r1]) + c), -0.003, 0.0, 0, mat="brass"))
    # eyeball between two lids
    t = np.linspace(0, PI, 9)
    up = [(0.056 * math.cos(q), 0.030 * math.sin(q) ** 0.9) for q in t]
    lo = [(0.056 * math.cos(q), -0.021 * math.sin(q) ** 0.9) for q in t[1:-1][::-1]]
    alm = np.array(up + lo) + c
    b = lathe([(0.056 * math.cos(q), 0.022 * math.sin(q)) for q in np.linspace(0, PI / 2, 4)], 16, "white", caps=NO, ang=80, wear=0).scale(1, 0.50, 1)
    g.append(b.xf(gk.back(0, 0, c[1] + 0.002)).xf(T(0, -0.002, 0)))
    g.append(lathe([(0.0215, 0.019), (0.0200, 0.0225), (0.011, 0.0245)], 14, "glow", caps=NO, ang=80, wear=0).xf(gk.back(0, 0, c[1] + 0.002)))
    g.append(lathe([(0.0112, 0.0240), (0.0090, 0.0262), (0, 0.0270)], 12, "glass", caps=NO, ang=80, wear=0).xf(gk.back(0, 0, c[1] + 0.002)))
    lid = [(x, -0.012, z) for x, z in alm]
    g.append(tube(lid, 0.0062, 5, closed=True, mat="brass", wear=0.8))
    return join(g)


def halo():
    """Sunburst behind the wrist, standing across the gun."""
    y = -0.300
    r0, r1 = 0.188, 0.214
    g = [ylathe([(r0, y - 0.008), (r0 + 0.004, y - 0.014), (r1 - 0.004, y - 0.014), (r1, y - 0.008), (r1, y + 0.012), (r0, y + 0.012), (r0, y - 0.008)], 28, "brass", ang=35)]
    for a in (35, 145, 215, 325):       # stays from the cuff
        c, s = math.cos(rad(a)), math.sin(rad(a))
        g.append(rod((0.122 * c, y - 0.044, 0.164 * s), (0.192 * c, y, 0.192 * s), 0.0070, 6, "brass"))
    m = 21
    for i in range(m):
        a = rad(-32 + 244 * i / (m - 1))
        ln = (0.342, 0.268, 0.304, 0.268)[i % 4]
        w = 0.0165 if i % 2 == 0 else 0.0110
        t = 0.0075
        v = [(r1 - 0.004, 0, -w), (r1 - 0.004, -t, 0), (r1 - 0.004, 0, w), (r1 - 0.004, t, 0), (lerp(r1, ln, 0.35), 0, -w * 1.15), (lerp(r1, ln, 0.35), -t * 1.1, 0), (lerp(r1, ln, 0.35), 0, w * 1.15), (lerp(r1, ln, 0.35), t * 1.1, 0), (ln, 0, 0)]
        f = [(j, (j + 1) % 4, 4 + (j + 1) % 4, 4 + j) for j in range(4)] + [(4 + j, 4 + (j + 1) % 4, 8) for j in range(4)]
        ray = gk.outward(Geo(v, f, "accent" if i % 2 == 0 else "brass", 20.0, 1.0), None, (1, 0, 0))
        g.append(ray.rot("y", -math.degrees(a)).move(0, y, 0))
    for i in range(12):
        a = TAU * i / 12
        for s in (-1,):
            g.append(place(lathe([(0.0062, 0), (0.0045, 0.0045), (0, 0.006)], 5, "accent", caps=NO, ang=80), (0.201 * math.cos(a), y + s * 0.014, 0.201 * math.sin(a)), (0, s, 0)))
    return join(g)


def altar():
    g = [tongue(0.050, 0.072, 0.058)]
    W, L = 0.150, 0.300
    cy = -0.075

    def slab(w, l, z0, z1, m, b, c=0.012):
        return zplate(rounded([(-w, cy - l), (w, cy - l), (w, cy + l), (-w, cy + l)], c, 1), z0, z1, b, mat=m)

    g.append(slab(W + 0.022, L + 0.022, 0.048, 0.062, "wood", 0.004))
    g.append(slab(W + 0.010, L + 0.010, 0.060, 0.072, "accent", 0.005))
    g.append(slab(W - 0.004, L - 0.004, 0.070, 0.118, "wood", 0.002))
    g.append(slab(W + 0.006, L + 0.006, 0.112, 0.124, "accent", 0.004))
    g.append(slab(W + 0.022, L + 0.022, 0.122, AT, "white", 0.007))
    # pilasters
    for s in (-1, 1):
        for y in (cy - L + 0.022, cy + L - 0.022):
            g.append(lathe([(0.014, 0), (0.014, 0.006), (0.0095, 0.010), (0.0095, 0.036), (0.014, 0.040), (0.014, 0.046)], 6, "brass", caps=NO, ang=35).move(s * (W + 0.000), y, 0.070))
    # velvet runner with fringe and gold lettering
    x = W + 0.0265
    y0, y1 = cy - 0.165, cy + 0.165
    q = fillet([(-x - 0.004, 0, 0.030), (-x, 0, AT + 0.0045), (x, 0, AT + 0.0045), (x + 0.004, 0, 0.030)], 0.014, 3)
    v, f = [], []
    ys = np.linspace(y0, y1, 7)
    for y in ys:
        for i, (a, b, c) in enumerate(q):
            fall = smoothstep(AT - 0.01, 0.03, c)
            v.append((a + np.sign(a) * 0.0022 * fall * math.sin(38 * (y - y0) + 0.6 * np.sign(a)), y, c))
    m = len(q)
    f = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(6) for j in range(m - 1)]
    cloth = Geo(v, f, "red", 60.0, 0.15)
    if cloth.normals()[0][m // 2][2] < 0:
        cloth.f = [w[::-1] for w in cloth.f]
    g.append(thicken(cloth, 0.004))
    for s in (-1, 1):
        for i in range(13):
            y = lerp(y0 + 0.010, y1 - 0.010, i / 12)
            xx = s * (x + 0.004 + 0.0022 * math.sin(38 * (y - y0) + 0.6 * s) - 0.001)
            g.append(lathe([(0.0030, 0), (0.0085, -0.024)][::-1], 4, "accent", caps=NO, ang=60, wear=0.2).move(xx, y, 0.032))
        g.append(box(0.013, y1 - y0 + 0.004, 0.009, mat="accent").move(s * (x + 0.002), cy, 0.036))
        g.append(gk.words("YES, YOU", "accent", CAPS, w=0.255, h=0.050, z=0).xf(gk.side(s, x + 0.0080, cy, 0.088)))
    # cushion under the wrist
    def pillow(p):
        a = p / np.array((0.118, 0.150, 1.0))
        r = np.clip(np.maximum(np.abs(a[:, 0]), np.abs(a[:, 1])), 0, 1)
        e = np.sqrt(np.clip((1 - np.abs(a[:, 0]) ** 2.6) * (1 - np.abs(a[:, 1]) ** 2.6), 0, 1))
        dent = 0.030 * np.exp(-(p[:, 0] / 0.060) ** 2)
        return e, dent
    n = 9
    u = np.sin(np.linspace(-1, 1, n) * PI / 2)
    for sg in (1, -1):
        P = np.array([(a * 0.118 * (1 + 0.05 * abs(a * b)), b * 0.150 * (1 + 0.05 * abs(a * b)), 0) for b in u for a in u])
        e, dent = pillow(P)
        P[:, 2] = sg * (0.052 * e ** 0.8 if sg < 0 else 0.056 * e ** 0.8 - dent * e)
        f = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(n - 1) for j in range(n - 1)]
        pl = Geo(P, f if sg > 0 else [w[::-1] for w in f], "red", 80.0, 0.1)
        g.append(pl.move(0, -0.165, AT + 0.056))
    for sx in (-1, 1):
        for sy in (-1, 1):
            t = join(lathe([(0.0, 0), (0.010, 0.006), (0.010, 0.014), (0.006, 0.018), (0.012, 0.050), (0, 0.050)], 7, "accent", caps=NO, ang=50))
            g.append(place(t, (sx * 0.119, -0.165 + sy * 0.152, AT + 0.055), (sx, sy, -0.7)))
    # candles
    rnd = random.Random(3)
    for x, y, h, r in ((-0.140, cy - 0.262, 0.150, 0.0205), (0.140, cy - 0.262, 0.105, 0.0215), (0.142, cy + 0.262, 0.082, 0.0205)):
        c = [lathe([(0.031, 0), (0.033, 0.005), (0.022, 0.009), (0.014, 0.018), (0.024, 0.026), (r, 0.031)], 9, "brass", caps=NO, ang=40)]
        c.append(lathe([(r, 0.030), (r, h - 0.004), (r * 0.92, h), (r * 0.70, h - 0.005), (0, h - 0.006)], 10, "bone", caps=NO, ang=50, wear=0.1))
        for i in range(2):
            a = rad(rnd.uniform(0, 360))
            d = rnd.uniform(0.25, 0.6) * h
            c.append(limb([((r * math.cos(a), r * math.sin(a), h - 0.002), 0.010, 0.007, 2), ((r * 1.03 * math.cos(a), r * 1.03 * math.sin(a), h - d * 0.6), 0.007, 0.006, 2), ((r * 1.05 * math.cos(a), r * 1.05 * math.sin(a), h - d), 0.010, 0.009, 2)], 5, "bone", ang=80, wear=0))
        c.append(rod((0, 0, h - 0.008), (0.001, 0, h + 0.008), 0.0018, 4, "trim"))
        c.append(lathe([(0, h + 0.002), (0.0058, h + 0.010), (0.0050, h + 0.020), (0, h + 0.040)], 6, "glow", caps=NO, ang=90, wear=0))
        g.append(join(c).move(x, y, AT))
    return join(g)


def main():
    gk.reset()
    h = hd.mesh().scale(Q, Q, Q).move(-4.0 * Q, HY, AX)
    parts = [h, cuff().move(-0.4 * Q, 0, AX), halo().move(0, 0, AX), altar()]
    barrel = join(parts).move(0, 0, ZP)
    write_gun("the_finger", pintle(ZP, 0.115, inner=0.078), barrel, (0, 0, ZP), (0, HY + hd.TIP_Y * Q, ZP + AX + hd.IZ * Q))


if __name__ == "__main__":
    main()
