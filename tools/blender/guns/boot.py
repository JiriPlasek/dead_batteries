"""A right work boot as a distance field: toe to +X, sole on z = 0, about 0.42 long.

boot() returns everything that belongs to it: leather with the steel showing at the toe, sole, stitching, laces.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402
import sdf  # noqa: E402

SHAFT = (-0.068, 0.0)            # middle of the opening
TOP = 0.292
WELT = 0.036
OUT = [(-0.160, 0.000), (-0.150, -0.040), (-0.115, -0.058), (-0.050, -0.053), (0.020, -0.053), (0.090, -0.067), (0.150, -0.077), (0.205, -0.068), (0.245, -0.038),
       (0.260, 0.006), (0.248, 0.040), (0.210, 0.061), (0.150, 0.067), (0.080, 0.055), (0.010, 0.045), (-0.060, 0.047), (-0.115, 0.054), (-0.150, 0.038)]


LAST = np.asarray(inset2(ccw(resample(catmull(OUT, 5, True), 0.024, True)), 0.0075))


def bump(x, a, b, w):
    """1 between a and b with soft shoulders of width w."""
    return smoothstep(a - w, a, x) * (1 - smoothstep(b, b + w, x))


def leather(p, detail=True):
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    d = sdf.ellipsoid(p, (0.170, -0.006, 0.070), (0.084, 0.068, 0.052))
    d = sdf.smin(d, sdf.flatcapsule(p, (0.140, -0.006, 0.070), (0.015, -0.001, 0.090), 0.070, 0.060, (0, 0, 1), 0.84), 0.030)
    d = sdf.smin(d, sdf.capsule(p, (0.066, -0.001, 0.104), (-0.040, 0, 0.178), 0.046, 0.060), 0.040)
    d = sdf.smin(d, sdf.ellipsoid(p, (-0.092, 0, 0.084), (0.066, 0.056, 0.074)), 0.030)
    q = p * (1, 1.12, 1)
    d = sdf.smin(d, sdf.capsule(q, (-0.060, 0, 0.130), (-0.068, 0, 0.330), 0.063, 0.067) * 0.94, 0.040)
    d = sdf.smax(d, z - TOP, 0.008)
    # padded collar
    c = q - np.array((SHAFT[0], 0, TOP - 0.014))
    d = sdf.smin(d, (np.hypot(np.hypot(c[:, 0], c[:, 1]) - 0.0585, c[:, 2] - 0.10 * c[:, 0] ** 2 / 0.06) - 0.0145) * 0.94, 0.006)
    # it is lasted onto the sole: the foot of the upper follows the welt
    d = sdf.smin(d, sdf.smax(k.sd_poly(p[:, :2], LAST), z - 0.060, 0.022), 0.030)
    d = sdf.smax(d, (WELT - 0.002) - z, 0.003)
    if not detail:
        return d
    # layers of leather: toe cap, heel counter
    cap = smoothstep(0.128, 0.133, x - 0.22 * np.maximum(z - 0.07, 0) + 1.4 * y * y)
    heel = smoothstep(-0.071, -0.076, x + 0.30 * (z - 0.10)) * (z < 0.165) * smoothstep(0.165, 0.160, z)
    d = d - 0.0024 * cap - 0.0020 * heel
    # creases where the foot bends, folds round the ankle
    m = bump(x, 0.046, 0.108, 0.025) * smoothstep(0.075, 0.105, z)
    d = d + m * 0.0030 * np.sin(x * 330 + 14 * y + 2.0 * np.sin(y * 40)) * (0.6 + 0.4 * np.sin(y * 55 + 1))
    a = bump(z, 0.150, 0.225, 0.02)
    d = d + a * 0.0034 * np.sin(z * 205 + 9 * x + 1.4 * np.sin(y * 45 + x * 30))
    return d + sdf.noise(p, 0.0016, 28, 4, 2)


def snap(p, n=6):
    """Nearest point of the leather and the way out of it."""
    p = np.atleast_2d(np.asarray(p, float)).copy()
    e = 0.0015
    for _ in range(n):
        d = leather(p, False)
        gr = unit(np.stack([leather(p + np.eye(3)[i] * e, False) - leather(p - np.eye(3)[i] * e, False) for i in range(3)], 1))
        p = p - gr * d[:, None] * 0.9
    return p, gr


def upper(tris=2000):
    g = sdf.surface(leather, (-0.19, -0.10, 0.02), (0.28, 0.10, 0.31), 0.0046, tris, "wood", 60, 0.8)
    # the steel has come through at the toe
    c = np.array([g.v[list(q)].mean(0) for q in g.f])
    j = 0.010 * np.sin(c[:, 1] * 95 + 1.0) + 0.007 * np.sin(c[:, 1] * 230 + c[:, 2] * 90) + 0.006 * np.sin(c[:, 2] * 140)
    bare = (c[:, 0] > 0.176 + j) & (c[:, 2] > 0.050 + 0.5 * j)
    hole = (np.hypot(c[:, 0] - SHAFT[0], c[:, 1]) < 0.043) & (c[:, 2] > TOP - 0.02)
    g.m = ["metal" if b else ("trim" if h else m) for b, h, m in zip(bare, hole, g.m)]
    return g


def sole():
    o = resample(catmull(OUT, 5, True), 0.034, True)
    g = [zplate(np.asarray(inset2(ccw(o), -0.004)), 0.0205, WELT, 0.0035, mat="rubber"), zplate(np.asarray(inset2(ccw(o), 0.003)), 0.012, 0.022, 0, mat="rubber")]
    # stitching along the welt
    w = np.asarray(inset2(ccw(o), -0.0012))
    g.append(gk.band(np.c_[w, np.full(len(w), WELT + 0.0014)], 0.0046, 0.0034, "yellow", True, 0, up=(0, 0, 1)))
    # lugs round the edge, none under the arch
    q = resample(catmull(OUT, 5, True), 0.0315, True)
    for i, a in enumerate(q):
        if -0.052 < a[0] < 0.030:
            continue
        t = unit(q[(i + 1) % len(q)] - q[i - 1])
        m = np.eye(4)
        m[:2, 0], m[:2, 1], m[:2, 3] = t, (-t[1], t[0]), a + np.array((-t[1], t[0])) * 0.010
        g.append(box(0.0215, 0.027, 0.0225, mat="rubber").move(0, 0, 0.0113).xf(m))
    return join(g)


def laces(mat="yellow", rows=5):
    """Criss-crossed and finished with a very neat bow."""
    cs = [(0.082 - 0.090 * t - 0.012 * math.sin(PI * t), 0.150 + 0.128 * t) for t in np.linspace(0, 1, rows)]
    ey, nr = {}, {}
    g = []
    for i, (x, z) in enumerate(cs):
        for s in (-1, 1):
            p, n = snap((x + 0.010, s * (0.0205 + 0.0016 * i), z + 0.012))
            ey[i, s], nr[i, s] = p[0], n[0]
            g.append(place(lathe([(0.0068, 0), (0.0062, 0.0030), (0.0034, 0.0034), (0.0030, 0.0008)], 6, "brass", caps=NO, ang=50), p[0] - n[0] * 0.0010, n[0]))
    lift = lambda k_, h: ey[k_] + nr[k_] * h
    g.append(tube([lift((0, -1), 0.003), (lift((0, -1), 0.0055) + lift((0, 1), 0.0055)) / 2 + nr[0, 1] * 0.001, lift((0, 1), 0.003)], 0.0040, 4, mat=mat))
    for i in range(rows - 1):
        for s in (-1, 1):
            a, b = lift((i, s), 0.0035), lift((i + 1, -s), 0.0035)
            m, n = snap((a + b) / 2)
            g.append(tube([a, m[0] + n[0] * (0.0058 if s > 0 else 0.0092), b], 0.0040, 4, mat=mat))
    # knot, two loops, two ends
    a, n = snap(((cs[-1][0] + 0.012), 0, cs[-1][1] + 0.004))
    o = a[0] + n[0] * 0.011
    g.append(ball(0.0098, 6, 4, mat).scale(0.8, 1.2, 0.9).move(*o))
    g.append(tube([lift((rows - 1, -1), 0.003), o, lift((rows - 1, 1), 0.003)], 0.0040, 4, mat=mat))
    for s in (-1, 1):
        lp = [o, o + (0.012, s * 0.026, 0.016), o + (0.016, s * 0.052, 0.010), o + (0.020, s * 0.060, -0.010), o + (0.018, s * 0.046, -0.022), o + (0.010, s * 0.022, -0.010), o]
        g.append(tube(catmull(lp, 2), 0.0037, 4, mat=mat))
        e = [o, o + (0.014, s * 0.012, -0.014), o + (0.024, s * 0.022, -0.040), o + (0.030, s * 0.020, -0.066)]
        g.append(tube(e, 0.0037, 4, mat=mat))
        g.append(rod(e[-1], e[-1] + np.array((0.002, 0, -0.012)), 0.0044, 5, "trim"))
    return join(g)


def sock():
    """Football sock folded over the collar."""
    n = 20
    z = TOP
    p = [(0.074, z - 0.034), (0.080, z - 0.030), (0.0815, z - 0.018), (0.079, z - 0.004), (0.070, z + 0.008), (0.054, z + 0.014), (0.040, z + 0.016), (0.030, z + 0.010), (0.024, z - 0.004)]
    g = lathe(p, n, "white", caps=NO, ang=70, wear=0)
    for i in range(n):
        g.m[2 * n + i] = "red"
        g.m[5 * n + i] = "red"
    # ribs
    a = np.arctan2(g.v[:, 1], g.v[:, 0])
    r = np.hypot(g.v[:, 0], g.v[:, 1])
    f = 1 + 0.030 * np.cos(np.round(a / TAU * n) * PI) + 0.02 * np.sin(3 * a + 1)
    g.v = np.stack([g.v[:, 0] * f, g.v[:, 1] * f * 0.92, g.v[:, 2] + 0.004 * np.sin(2 * a + 0.6) * (r > 0.05)], 1)
    return g.move(SHAFT[0], 0, 0)


def boot(tris=2000):
    return join(upper(tris), sole(), laces(), sock())
