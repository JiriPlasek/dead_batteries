"""More small pickups: 9 V block and the big bimetal coin. Same conventions as pickups_small.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402
from pickups_small import BACK, FRONT, HAIR, HEAD, relief  # noqa: E402


# --- 9 V ----------------------------------------------------------------------------------------------------------------------

def make_battery_9v():
    """48.5 x 26.5 x 17.5 mm, blown up as much as the AA cell. Stands on its bottom, label to +Y."""
    W, D, H, RC = 0.840, 0.550, 1.446, 0.080

    def ring(e, z):
        o = rrect(W - 2 * e, D - 2 * e, RC - e, 3)
        return np.column_stack([o, np.full(len(o), z)])

    prof = [(0.045, 0.0), (0.012, 0.0), (0.0, 0.014), (0.0, 0.150), (0.0, 1.080), (0.0, 1.400), (0.004, 1.428), (0.018, 1.446), (0.040, 1.446), (0.046, 1.424)]
    mats = ["metal", "metal", "label_b", "label_a", "label_b", "metal", "metal", "metal", "metal"]
    body = loft([ring(e, z) for e, z in prof], mat="metal", ang=50)
    n = len(ring(0, 0))
    for j, m in enumerate(mats):
        body.m[j * n:(j + 1) * n] = [m] * n
    body.m[-1] = "plastic"
    body.a[-1] = body.a[-2] = 20
    g = [body]
    zt = 1.424
    # plus: the small round snap
    g.append(lathe([(0.108, 0), (0.108, 0.012), (0.084, 0.016), (0.080, 0.052), (0.097, 0.070), (0.097, 0.086), (0.078, 0.098), (0, 0.098)], 11, "metal", caps=NO, ang=45).move(-0.200, 0, zt))
    # minus: the crown it snaps into, six springy petals
    sec = []
    m = 18
    a = np.arange(m) * TAU / m
    gap = (np.arange(m) % 3) == 0
    for r, z, rg, zg in ((0.152, 0.0, 0.152, 0.0), (0.150, 0.016, 0.146, 0.016), (0.146, 0.060, 0.128, 0.022), (0.128, 0.098, 0.126, 0.026), (0.108, 0.092, 0.110, 0.024), (0.100, 0.040, 0.100, 0.018), (0.090, 0.016, 0.090, 0.014)):
        rr, zz = np.where(gap, rg, r), np.where(gap, zg, z)
        sec.append(np.stack([rr * np.cos(a), rr * np.sin(a), zz], 1))
    q = loft(sec, caps=(False, True), mat="metal", ang=40)
    g.append(gk.outward(q, (0, 0, -0.5)).move(0.200, 0, zt))
    # print: word up the front, bolt on the back, signs under their terminals
    lift = 0.003
    t = gk.words("KAPUT", "label_b", ANTON, w=0.86, h=0.50, z=lift).rot("z", 90).move(0, 0.615, 0)
    g.append(t.xf(gk.fore(0, D / 2, 0)))
    zap = np.array([(0.10, 0.50), (-0.22, -0.06), (-0.03, -0.06), (-0.12, -0.50), (0.22, 0.10), (0.03, 0.10), (0.24, 0.50)])
    g.append(flat(zap * 0.72, "label_b", lift).move(0, 0.615, 0).xf(gk.back(0, -D / 2, 0)))
    pl = np.array([(-0.03, -0.1), (0.03, -0.1), (0.03, -0.03), (0.1, -0.03), (0.1, 0.03), (0.03, 0.03), (0.03, 0.1), (-0.03, 0.1), (-0.03, 0.03), (-0.1, 0.03), (-0.1, -0.03), (-0.03, -0.03)])
    for mt, y in ((gk.fore, D / 2), (gk.back, -D / 2)):
        g.append(flat(pl * 0.92, "label_a", lift).xf(mt(-0.200, y, 1.240)))
        g.append(flat(np.array([(-0.092, -0.028), (0.092, -0.028), (0.092, 0.028), (-0.092, 0.028)]), "label_a", lift).xf(mt(0.200, y, 1.240)))
    for s in (-1, 1):
        g.append(gk.words("9 V", "label_b", ANTON, w=0.330, h=0.30, z=lift).xf(gk.side(s, W / 2, 0, 0.900)))
    write_nodes("battery_9v", {"battery_9v": (join(g), (0, 0, 0), None)}, rays=48, reach=0.25)


# --- Big coin -----------------------------------------------------------------------------------------------------------------

CROWN = [(-0.190, 0.196), (-0.236, 0.402), (-0.140, 0.322), (-0.092, 0.456), (-0.012, 0.334), (0.064, 0.462), (0.112, 0.316), (0.216, 0.380), (0.226, 0.170), (0.110, 0.222), (-0.040, 0.236)]


def bimetal(N, r, field, crest, edge):
    """One face: reeded edge, gold ring, silver middle."""
    M = N // 2
    v = []
    for i in range(N):
        a = TAU * i / N
        rr = r if i % 2 == 0 else r * 0.984
        v.append((rr * math.cos(a), rr * math.sin(a), edge))
    rings = [(0.940, crest), (0.890, field), (0.655, field), (0.644, field - 0.010), (0.632, field + 0.004)]
    for q, z in rings:
        v += [(r * q * math.cos(TAU * i / M), r * q * math.sin(TAU * i / M), z) for i in range(M)]
    f, an, mt = [], [], []
    for i in range(M):
        o0, o1, o2 = 2 * i, 2 * i + 1, (2 * i + 2) % N
        c0, c1 = N + i, N + (i + 1) % M
        f += [(o0, o1, c0), (o1, o2, c1), (o1, c1, c0)]
        an += [50] * 3
        mt += ["gold"] * 3
    for j in range(len(rings) - 1):
        for i in range(M):
            i2 = (i + 1) % M
            b = N + j * M
            f.append((b + i, b + i2, b + M + i2, b + M + i))
            an.append(50 if j == 0 else 25)
            mt.append("gold" if j < 3 else "chrome")
    b = N + (len(rings) - 1) * M
    f.append(tuple(b + i for i in range(M)))
    an.append(18)
    mt.append("chrome")
    g = Geo(v, f, "gold", 50, 0.6)
    g.a, g.m = an, mt
    return g


def hoop(out, inn, z0, z1, slope, mat):
    """Raised closed stroke, such as a nought."""
    n = len(out)
    secs = [np.c_[out, np.full(n, z0)], np.c_[inset2(out, slope), np.full(n, z1)], np.c_[inset2(inn, -slope), np.full(n, z1)], np.c_[inn, np.full(n, z0)]]
    return gk.outward(loft(secs, caps=NO, mat=mat, ang=24, wear=0.8), (0, 0, z0 - 1.0))


def star(r, z, mat="chrome"):
    p = [((r if i % 2 == 0 else r * 0.45) * math.cos(PI / 2 + PI * i / 5), (r if i % 2 == 0 else r * 0.45) * math.sin(PI / 2 + PI * i / 5)) for i in range(10)]
    return flat(p, mat, z)


def make_coin_big():
    """Twice the money, three times the weight. Upright on its rim like the small one, head to +Y."""
    r, t, N = 0.95, 0.19, 72
    h = t / 2
    crest, edge, field = h, h * 0.82, h * 0.60
    face = bimetal(N, r, field, crest, edge)
    v = []
    for z in (-edge, edge):
        for i in range(N):
            a = TAU * i / N
            rr = r if i % 2 == 0 else r * 0.984
            v.append((rr * math.cos(a), rr * math.sin(a), z))
    wall = Geo(v, [(i, (i + 1) % N, N + (i + 1) % N, N + i) for i in range(N)], "gold", 12, 0.6)
    lift = field + 0.003
    rt, hh = r * 0.712, r * 0.118

    def legend(top, w0, bottom, w1):
        g = [gk.ringwords(top, "chrome", ANTON, rt, hh, w0, lift), gk.ringwords(bottom, "chrome", ANTON, rt, hh, w1, lift).rot("z", 180)]
        for s in (-1, 1):
            g.append(star(r * 0.060, lift).move(s * r * 0.772, 0, 0))
        return join(g)

    # heads: the late king
    q, dy = 1.30, -0.070
    f0 = field + 0.004
    P = lambda p: np.array(p) * q + (0, dy)      # noqa: E731
    king = [relief(P(HEAD), f0 - 0.002, h * 0.90, 0.026, "gold", 24), relief(P(HAIR), h * 0.84, h * 1.04, 0.022, "gold", 24), relief(P(CROWN), h * 0.80, h * 1.10, 0.020, "gold", 24)]
    for x, y in ((-0.236, 0.412), (-0.092, 0.468), (0.064, 0.474), (0.216, 0.392)):
        king.append(lathe([(0.030, 0), (0.024, 0.018), (0, 0.026)], 6, "gold", caps=NO, ang=60).move(x * q, y * q + dy, h * 0.80))
    for a in (45, -45):
        king.append(box(0.104, 0.024, 0.014, mat="chrome").rot("z", a).move(-0.128 * q, 0.046 * q + dy, h * 0.90 + 0.004))
    front = join(face, legend("IN DEBT WE TRUST", 1.72, "DEAD BATTERIES", 1.50), *king).xf(FRONT)
    # tails: what it says it is worth
    z0, z1 = f0 - 0.002, h * 1.02
    n = 14
    H2 = 0.255
    out, inn = gk.sup(0.330, 2 * H2, 3.0, n), gk.sup(0.120, 2 * H2 - 0.200, 3.0, n)
    num = [hoop(out + (x, 0.075), inn + (x, 0.075), z0, z1, 0.020, "gold") for x in (-0.021, 0.336)]
    one = np.array([(-0.440, -H2), (-0.180, -H2), (-0.180, -H2 + 0.090), (-0.255, -H2 + 0.090), (-0.255, H2), (-0.350, H2), (-0.445, H2 - 0.105), (-0.445, H2 - 0.200), (-0.362, H2 - 0.130), (-0.362, -H2 + 0.090), (-0.440, -H2 + 0.090)])
    num.append(relief(one + (-0.056, 0.075), z0, z1, 0.018, "gold", 24))
    zap = np.array([(0.10, 0.50), (-0.22, -0.06), (-0.03, -0.06), (-0.12, -0.50), (0.22, 0.10), (0.03, 0.10), (0.24, 0.50)])
    num.append(relief(zap * 0.33 + (0, -0.385), z0, h * 0.90, 0.007, "gold", 24))
    for s in (-1, 1):
        num.append(relief(np.array([(0.090, -0.395), (0.330, -0.395), (0.330, -0.365), (0.090, -0.365)]) * (s, 1), z0, h * 0.86, 0.008, "gold", 24))
    back = join(face, legend("NO REFUNDS", 1.12, "NO CHANGE GIVEN", 1.56), *num).xf(BACK)
    g = join(front, back, wall.xf(FRONT)).weld(1e-5).move(0, 0, r).wear(0.3)
    write_nodes("coin_big", {"coin_big": (g, (0, 0, 0), None)}, rays=64, reach=0.10)


if __name__ == "__main__":
    for i in ids(["battery_9v", "coin_big"]):
        gk.reset()
        globals()["make_" + i]()
