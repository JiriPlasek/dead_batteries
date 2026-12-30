"""Pickups that lie around by the hundred: coin, AA cell, D cell.

All stand on the ground, centred. Coin faces +Y (upright, so turning it about the vertical axis spins it);
cells stand on their minus end.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402

FRONT = np.array([[-1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])  # art facing +Z to art facing +Y
BACK = R("x", 90)

HEAD = [(-0.085, -0.330), (-0.060, -0.215), (-0.095, -0.170), (-0.165, -0.172), (-0.205, -0.130), (-0.185, -0.072), (-0.212, -0.030),
        (-0.200, 0.000), (-0.262, 0.028), (-0.200, 0.110), (-0.205, 0.165), (-0.165, 0.245), (-0.085, 0.300), (0.030, 0.325), (0.140, 0.290),
        (0.215, 0.205), (0.245, 0.090), (0.225, -0.020), (0.160, -0.095), (0.150, -0.185), (0.215, -0.265), (0.110, -0.325), (0.010, -0.348)]
HAIR = [(-0.185, 0.170), (-0.150, 0.235), (-0.080, 0.286), (0.030, 0.308), (0.132, 0.275), (0.202, 0.198), (0.230, 0.088), (0.210, -0.012),
        (0.140, -0.080), (0.105, 0.010), (0.040, 0.085), (-0.060, 0.125)]


def relief(poly, z0, z1, slope, mat, ang=70.0, crown=0.0, cx=0.0, cy=0.0):
    """Low relief with sloping sides standing on z0."""
    p = ccw(poly)
    q = inset2(p, slope)
    n = len(p)
    v = [(x, y, z0) for x, y in p] + [(x, y, z1) for x, y in q]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))]
    return Geo(v, f, mat, ang, 0.8)


def coin_side(N, r, field, crest, edge, mat):
    """Rim and field of one face, facing +Z."""
    M = N // 2
    v = []
    for i in range(N):
        a = TAU * i / N
        rr = r if i % 2 == 0 else r * 0.980
        v.append((rr * math.cos(a), rr * math.sin(a), edge))
    for rr, z in ((r * 0.915, crest), (r * 0.845, field)):
        for i in range(M):
            a = TAU * i / M
            v.append((rr * math.cos(a), rr * math.sin(a), z))
    f, an = [], []
    for i in range(M):
        o0, o1, o2 = 2 * i, 2 * i + 1, (2 * i + 2) % N
        c0, c1 = N + i, N + (i + 1) % M
        f += [(o0, o1, c0), (o1, o2, c1), (o1, c1, c0)]
        an += [50, 50, 50]
    for i in range(M):
        i2 = (i + 1) % M
        f.append((N + i, N + i2, N + M + i2, N + M + i))
        an.append(50)
    f.append(tuple(N + M + i for i in range(M)))
    an.append(18)
    g = Geo(v, f, mat, 50, 0.8)
    g.a = an
    return g


def coin(r=0.55, t=0.12, N=64, mat="gold"):
    h = t / 2
    crest, edge, field = h, h * 0.80, h * 0.58
    side = coin_side(N, r, field, crest, edge, mat)
    wall = []
    for i in range(N):
        a = TAU * i / N
        rr = r if i % 2 == 0 else r * 0.980
        wall.append((rr * math.cos(a), rr * math.sin(a)))
    v = [(x, y, -edge) for x, y in wall] + [(x, y, edge) for x, y in wall]
    w = Geo(v, [(i, (i + 1) % N, N + (i + 1) % N, N + i) for i in range(N)], mat, 12, 0.8)
    q = r / 0.55
    head = relief(np.array(HEAD) * q * 1.16, field, h * 0.84, 0.020 * q, mat, 24)
    hair = relief(np.array(HAIR) * q * 1.16, h * 0.78, h * 1.0, 0.018 * q, mat, 24)
    return side, w, head, hair


def dollar(q, z0, z1, mat):
    """The sign as two thick strokes, drawn by hand to stay cheap."""
    s = [(0.165, 0.115), (0.080, 0.115), (0.060, 0.160), (-0.045, 0.165), (-0.075, 0.120), (-0.060, 0.080), (0.110, 0.015), (0.175, -0.055), (0.170, -0.150),
         (0.090, -0.235), (-0.080, -0.240), (-0.170, -0.165), (-0.175, -0.105), (-0.085, -0.105), (-0.065, -0.150), (0.050, -0.158), (0.080, -0.115),
         (0.065, -0.070), (-0.105, -0.005), (-0.170, 0.065), (-0.165, 0.160), (-0.090, 0.235), (0.085, 0.235), (0.160, 0.175)]
    g = [relief(np.array(s) * q * 1.22, z0, z1, 0.020 * q, mat, 24)]
    for y in (0.27, -0.27):
        g.append(relief(np.array([(-0.034, y - 0.055), (0.034, y - 0.055), (0.034, y + 0.055), (-0.034, y + 0.055)]) * q * 1.22, z0, z1, 0.018 * q, mat, 24))
    return join(g)


def make_coin():
    r, t = 0.55, 0.12
    side, w, head, hair = coin(r, t)
    h = t / 2
    f = join(side, head, hair).xf(FRONT)
    b = join(side, dollar(1.0, h * 0.58, h * 0.92, "gold")).xf(BACK)
    g = join(f, b, w.xf(FRONT)).weld(1e-5).move(0, 0, r).wear(0.3)
    write_nodes("coin", {"coin": (g, (0, 0, 0), None)}, rays=64, reach=0.06)


def bands(prof, mats, n, ang=46.0, wear=1.0):
    g = lathe(prof, n, "metal", caps=NO, ang=ang, wear=wear)
    for j, m in enumerate(mats):
        for i in range(n):
            g.m[j * n + i] = m
    return g


def on_cell(art, r, n, at):
    """Lay flat art on the facets of an n-sided cell, cut where the facets meet."""
    import bmesh
    bm = gk.k.to_bm(art)
    step = TAU / n
    a, b = art.bounds()
    lim = int(max(-a[0], b[0]) / r / step) + 1
    for i in range(-lim, lim + 1):
        x = (i + 0.5) * step * r
        if a[0] < x < b[0]:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x, 0, 0), plane_no=(1, 0, 0), dist=1e-6)
    g = gk.k.from_bm(bm)
    v = g.v
    out = np.empty_like(v)
    ap = r * math.cos(step / 2)
    for i, (x, y, z) in enumerate(v):
        fi = round(x / r / step)
        loc = (x / r - fi * step) / (step / 2) * r * math.sin(step / 2)
        c = PI / 2 + rad(at) + fi * step
        rr = ap + z
        out[i] = (rr * math.cos(c) + loc * -math.sin(c), rr * math.sin(c) + loc * math.cos(c), y)
    g.v = out
    return g


def cell(name, L, R_, nub, nub_h, n, word, band):
    s = L / 1.6
    zt = L - nub_h
    e = 0.030 * s
    prof = [(0, 0.0), (R_ * 0.72, 0.0), (R_ * 0.90, 0.002 * s), (R_, e), (R_, band[0]), (R_, band[1]), (R_, zt - e), (R_ * 0.93, zt - e * 0.12),
            (R_ * 0.80, zt), (R_ * 0.77, zt - 0.020 * s), (nub, zt - 0.010 * s), (nub, L - 0.012 * s), (nub * 0.84, L), (0, L)]
    m = ["metal", "metal", "label_b", "label_b", "label_a", "label_b", "label_b", "label_b", "plastic", "metal", "metal", "metal", "metal"]
    g = [bands(prof, m, n, 50)]
    # facets are centred on +Y so lettering sits flat in the middle
    g[0] = g[0].rot("z", 90 + 180 / n)
    zm = (band[0] + band[1]) / 2
    t = fit(text(word, 1.0, 0.001, "label_b", 1, 0.0, "CENTER", ANTON).filter(lambda c, q: q[2] > 0.5), w=(band[1] - band[0]) * 0.86, h=R_ * 1.05)
    g.append(on_cell(t.rot("z", 90).move(0, zm, 0.003 * s).wear(-1), R_, n, 0))  # reads from the minus end upwards
    zap = np.array([(0.10, 0.50), (-0.22, -0.06), (-0.03, -0.06), (-0.12, -0.50), (0.22, 0.10), (0.03, 0.10), (0.24, 0.50)])
    g.append(on_cell(flat(zap * (band[1] - band[0]) * 0.74, "label_b", 0.003 * s).move(0, zm, 0), R_, n, 180))
    pl = [(-0.03, -0.1), (0.03, -0.1), (0.03, -0.03), (0.1, -0.03), (0.1, 0.03), (0.03, 0.03), (0.03, 0.1), (-0.03, 0.1), (-0.03, 0.03), (-0.1, 0.03), (-0.1, -0.03), (-0.03, -0.03)]
    pz = (band[1] + zt - e) / 2
    for at in (0, 180):
        g.append(on_cell(flat(np.array(pl) * min(R_ * 3.4, (zt - e - band[1]) * 3.6), "label_a", 0.003 * s).move(0, pz, 0), R_, n, at))
    write_nodes(name, {name: (join(g), (0, 0, 0), None)}, rays=48, reach=0.25, uv={name: cylinder_uv({"label_a", "label_b"}, 0, zt)})


def make_battery_aa():
    cell("battery_aa", 1.6, 0.230, 0.087, 0.050, 22, "KAPUT", (0.13, 1.17))


def make_battery_d():
    cell("battery_d", 1.9, 0.528, 0.150, 0.066, 26, "KAPUT", (0.20, 1.42))


if __name__ == "__main__":
    for i in ids(["coin", "battery_aa", "battery_d"]):
        gk.reset()
        globals()["make_" + i]()
