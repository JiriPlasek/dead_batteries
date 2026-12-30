"""Bottle Rockets: half a beer crate with six empties in it, a rocket in every neck and one button."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402
from fireworks import rocket  # noqa: E402

ZP = 0.215
AX = 0.265
PX, PZ = 0.176, 0.090
SPOTS = [(x * PX, s * PZ) for s in (-1, 1) for x in (-1, 0, 1)]


def bottle(label):
    n = 12
    p = [(0.079, 0.03), (0.079, 0.335), (0.072, 0.380), (0.049, 0.425), (0.034, 0.468), (0.0285, 0.552), (0.0340, 0.556), (0.0340, 0.582), (0.0285, 0.590), (0.0200, 0.588)]
    g = [ylathe(p, n, "glass", ang=50, wear=0.2)]
    g.append(ylathe([(0.0797, 0.165), (0.0797, 0.315)], n, label, wear=0.3))
    g.append(ylathe([(0.0360, 0.470), (0.0302, 0.545)], n, label, wear=0.3))
    return join(g)


def neck_board(x0, x1, z0, z1, cx, cz, r, y0, y1, n=12):
    """Piece of board with a hole in it, meshed as a ring so the shading stays even."""
    ci, co = [], []
    for i in range(n):
        a = PI / 4 + TAU * i / n
        ci.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    cor = [(x1, z1), (x0, z1), (x0, z0), (x1, z0)]
    m = n // 4
    for j in range(4):
        p, q = np.array(cor[j]), np.array(cor[(j + 1) % 4])
        co += [tuple(p + (q - p) * i / m) for i in range(m)]
    v = [(x, y, z) for y in (y0, y1) for ring in (ci, co) for x, z in ring]
    f = []
    for i in range(n):
        k_ = (i + 1) % n
        a, b, c, d = i, k_, n + k_, n + i          # back face
        f.append((d, c, b, a)[::-1])
        f.append((2 * n + d, 2 * n + c, 2 * n + b, 2 * n + a))
        f.append((a, b, 2 * n + b, 2 * n + a))      # hole
        f.append((c, d, 2 * n + d, 2 * n + c))      # rim
    g = Geo(v, f, "wood", 30.0, 1.0)
    fn, _ = g.normals()
    for i, q in enumerate(g.f):
        c = g.v[list(q)].mean(0)
        want = {0: (0, -1, 0), 1: (0, 1, 0), 2: (cx - c[0], 0, cz - c[2]), 3: (c[0] - cx, 0, c[2] - cz)}[i % 4]
        if float(fn[i] @ np.asarray(want, float)) < 0:
            g.f[i] = q[::-1]
    return g


def slat(w, d, t, seed, mat="wood"):
    """Rough board, w along X, d along Y."""
    return patina(box(w, d, t, 0.0035, 1, mat), 0.0022, 7.0, seed)


def crate():
    W, H = 0.572, 0.392
    y0, y1 = -0.520, -0.165
    g = []
    ym, ln = (y0 + y1) / 2, y1 - y0
    # floor of the crate is now its back wall
    g.append(box(W - 0.02, 0.006, H - 0.02, mat="trim").move(0, y0 + 0.006, AX))
    for i, z in enumerate((-0.130, 0.0, 0.130)):
        b = box(W + 0.006 * (i % 2), 0.018, 0.122, 0.0035, 1, "wood")
        g.append(patina(b, 0.0022, 7.0, 40 + i).move(0, y0 - 0.006 - 0.002 * (i % 2), AX + z))
    for s in (-1, 1):
        g.append(box(0.050, 0.014, H - 0.03, 0.003, 1, "wood").move(s * (W / 2 - 0.055), y0 - 0.0215, AX))
        for z in (-0.130, 0.0, 0.130):
            g.append(rivet(0.0065, "metal", 5).rot("x", 90).move(s * (W / 2 - 0.055), y0 - 0.0282, AX + z))
    sd = 0
    for s in (-1, 1):
        for i, z in enumerate((-0.128, 0.0, 0.128)):  # flanks
            sd += 1
            g.append(slat(0.018, ln + 0.012 * (i % 2), 0.108, sd).move(s * (W / 2 + 0.009), ym + 0.004 * i, AX + z))
        for i, x in enumerate((-0.194, 0.0, 0.194)):  # top and bottom
            sd += 1
            g.append(slat(0.166, ln - 0.010 * i, 0.018, sd).move(x, ym - 0.006 * i, AX + s * (H / 2 + 0.009)))
        for t in (-1, 1):  # corner posts
            g.append(box(0.030, ln - 0.02, 0.030, mat="wood").move(s * (W / 2 - 0.016), ym, AX + t * (H / 2 - 0.016)))
        # steel corner straps with nails
        for y in (y0 + 0.045, y1 - 0.045):
            for t in (-1, 1):
                p = fillet([(s * (W / 2 - 0.085), y, AX + t * (H / 2 + 0.0195)), (s * (W / 2 + 0.0195), y, AX + t * (H / 2 + 0.0195)), (s * (W / 2 + 0.0195), y, AX + t * (H / 2 - 0.070))], 0.006, 1)
                g.append(gk.band(p, 0.026, 0.003, "metal", False))
                g.append(rivet(0.006, "metal", 5).rot("y", 90 * s).move(s * (W / 2 + 0.021), y, AX + t * (H / 2 - 0.045)))
                g.append(rivet(0.006, "metal", 5).rot("x", 0 if t > 0 else 180).move(s * (W / 2 - 0.060), y, AX + t * (H / 2 + 0.021)))
    # front board with a hole for every neck
    for i, (x, z) in enumerate(SPOTS):
        cx = (i % 3 - 1) * W / 3
        q = 0.005 * (i % 3 % 2)
        z0, z1 = (-H / 2 - q, 0) if z < 0 else (0, H / 2 + q)
        g.append(neck_board(cx - W / 6 + 0.0009, cx + W / 6 - 0.0009, z0, z1, x, z, 0.0385, 0.020, 0.042).move(0, 0, AX))
    # threaded rods tie it to the crate
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * (W / 2 - 0.030), AX + sz * (H / 2 - 0.030)
            g.append(rod((x, y1 - 0.04, z), (x, 0.075, z), 0.0095, 7, "metal"))
            for y, d in ((0.042, 1), (0.020, -1)):
                g.append(place(bolt(0.0185, 0.013, "metal"), (x, y, z), (0, d, 0)))
                g.append(place(lathe([(0.026, 0), (0.026, 0.003)], 9, "metal", caps=(False, True)), (x, y, z), (0, d, 0)))
    return join(g)


def load():
    g = []
    lab = ["accent", "paper", "accent", "paper", "accent", "paper"]
    order = [0, 1, 5, 3, 2, 4]
    for i, (x, z) in enumerate(SPOTS):
        g.append(bottle(lab[i]).xf(T(x, -0.505, AX + z), R("y", 23 * i)))
        d = 0.020 * math.sin(i * 2.1)
        rk = rocket(0.350, 0.0465, 0.16, order[i], 12, False, True, -90 + 9 * i)
        g.append(rk.xf(T(x, 0.205 + d, AX + z + 0.040), R("x", -1.5 + (i % 3)), R("z", 1.6 * math.sin(i * 3.3))))
    return join(g)


def wiring():
    """Electric matches from a doorbell box to every rocket."""
    g = []
    bz = AX + 0.196 + 0.018 + 0.034
    g.append(bevel(box(0.150, 0.110, 0.064, mat="trim"), 0.006, 1).move(0.120, -0.330, bz))
    g.append(place(lathe([(0.036, 0), (0.036, 0.008), (0.031, 0.012), (0.026, 0.012)], 14, "chrome", caps=NO, ang=35), (0.120, -0.330, bz + 0.032), (0, 0, 1)))
    g.append(place(lathe([(0.026, 0.004), (0.026, 0.020), (0.018, 0.027), (0, 0.028)], 14, "red", caps=NO, ang=45), (0.120, -0.330, bz + 0.032), (0, 0, 1)))
    g.append(place(lathe([(0.009, 0), (0.008, 0.007), (0, 0.009)], 8, "glow", caps=NO, ang=90), (0.066, -0.302, bz + 0.032), (0, 0, 1)))
    g.append(gk.band([(0.046, -0.360, bz + 0.0335), (0.194, -0.360, bz + 0.0335), (0.198, -0.360, bz + 0.028), (0.198, -0.360, bz - 0.038), (0.042, -0.360, bz - 0.038), (0.042, -0.360, bz + 0.028)], 0.034, 0.003, "fabric", True, 0.4, up=(0, 1, 0)))
    rnd = random.Random(3)
    cols = ("red", "yellow", "white", "red", "yellow", "white")
    for i, (x, z) in enumerate(SPOTS):
        up = z > 0
        p1 = np.array((x + (0.0 if up else 0.076), 0.196 + 0.02 * math.sin(i * 2.1), AX + z + 0.030))
        x2 = x + rnd.uniform(-0.02, 0.02) if up else x + 0.088
        pts = [(0.120 + 0.012 * (i - 2.5), -0.276, bz - 0.010), (lerp(0.12, x2, 0.5), -0.180, AX + 0.234 + 0.006 * i), (x2, -0.030, AX + 0.224), (x2, 0.060, AX + 0.205 if up else AX + 0.120)]
        if not up:
            pts += [(x2, 0.090, AX + 0.040)]
        pts += [(p1[0] * 0.5 + x * 0.5, 0.150, AX + z + 0.075), (x, 0.205, AX + z + 0.040)]
        g.append(gk.cable(pts, 0.0058, 4, 2, cols[i]))
    return join(g)


def lettering():
    g = []
    W = 0.572 / 2 + 0.0185
    for s in (1, -1):
        m = np.array([[0, 0, s, s * W], [s, 0, 0, -0.300], [0, 1, 0, AX], [0, 0, 0, 1.0]])
        a = fit(gk.text("OLD REGRET", 1.0, 0.001, "trim", 1, 0.0, "CENTER", STENCIL).filter(lambda c, n: n[2] > 0.5), w=0.205, h=0.085).wear(-1)
        a.v[:, 2] = 0.0022
        g.append(a.xf(m, T(0, 0.004, 0)))
    m = np.array([[1, 0, 0, 0], [0, 0, -1, -0.520 - 0.0172], [0, 1, 0, AX], [0, 0, 0, 1.0]])
    for t, w, h, z in (("OLD REGRET", 0.340, 0.080, 0.130), ("THIS WAY UP", 0.350, 0.074, -0.002), ("BITTER  1974", 0.300, 0.060, -0.130)):
        a = fit(gk.text(t, 1.0, 0.001, "trim", 1, 0.0, "CENTER", STENCIL).filter(lambda c, n: n[2] > 0.5), w=w, h=h).wear(-1)
        a.v[:, 2] = 0.0035
        if t == "THIS WAY UP":
            a = a.rot("z", 180)
        g.append(a.xf(m, T(0, z, 0)))
    return join(g)


def mount():
    zb = AX - 0.196 - 0.018
    g = [tongue(zb - 0.006, 0.072, 0.058).move(0, -0.06, 0)]
    g.append(zplate(rounded([(-0.150, -0.330), (0.150, -0.330), (0.150, 0.050), (-0.150, 0.050)], 0.024, 2), zb - 0.016, zb - 0.002, 0.003, mat="metal"))
    for x in (-0.115, 0.115):
        for y in (-0.300, -0.190):
            g.append(hexbolt(0.014, None, "metal", False).rot("x", 180).move(x, y, zb - 0.016))
    # angle iron up to the front board
    for x in (-0.110, 0.110):
        g.append(xplate(rounded([(-0.020, zb - 0.014), (0.050, zb - 0.014), (0.050, zb + 0.090), (0.043, zb + 0.090), (0.043, zb - 0.006), (-0.020, zb - 0.006)], 0.0015, 1), x - 0.022, x + 0.022, 0, mat="metal"))
        g.append(place(hexbolt(0.0135, None, "metal", False), (x, 0.050, zb + 0.066), (0, 1, 0)))
    # webbing strap with its ratchet
    y = -0.4365
    a, b = 0.572 / 2 + 0.0235, 0.196 + 0.0235
    p = fillet([(-a, y, AX - b), (a, y, AX - b), (a, y, AX + b), (-a, y, AX + b)], 0.012, 2, closed=True)
    g.append(gk.band(p, 0.044, 0.0035, "yellow", True, 0.3))
    r = [box(0.110, 0.050, 0.010, 0.003, 1, "metal").move(0, 0, 0.004), box(0.012, 0.062, 0.034, 0.003, 1, "metal").move(0.050, 0, 0.016),
         rod((-0.030, -0.032, 0.022), (-0.030, 0.032, 0.022), 0.013, 8, "chrome"), box(0.090, 0.044, 0.007, 0.002, 1, "metal").xf(T(-0.010, 0, 0.040), R("y", -8))]
    for s in (-1, 1):
        r.append(yplate(rounded([(-0.052, 0.004), (0.056, 0.004), (0.050, 0.034), (-0.030, 0.050), (-0.052, 0.034)], 0.008, 1), s * 0.028 - 0.002, s * 0.028 + 0.002, 0, mat="metal"))
    g.append(join(r).move(-0.130, y, AX + b))
    return join(g)


def main():
    gk.reset()
    parts = [f() for f in (crate, load, wiring, lettering, mount)]
    barrel = join(parts).move(0, 0.06, ZP)
    write_gun("bottle_rockets", pintle(ZP, 0.115, inner=0.078), barrel, (0, 0, ZP), (0, 0.635, ZP + AX + 0.04))


if __name__ == "__main__":
    main()
