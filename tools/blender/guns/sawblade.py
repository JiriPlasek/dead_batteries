"""Circular saw blades, lying flat in XY round the origin. Shared by the saw launcher, the blade module and the projectile."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402

TOOTH = [(1.0, 0.0), (0.957, 0.42), (0.893, 0.64), (0.900, 1.045)]      # radius, share of a tooth pitch
TOOTH_LOW = [(1.0, 0.0), (0.945, 0.50), (0.893, 1.03)]


def outline(r, n, low=False):
    st = TAU / n
    return np.array([(r * q * math.cos(st * (i + f)), r * q * math.sin(st * (i + f))) for i in range(n) for q, f in (TOOTH_LOW if low else TOOTH)])


def annulus(r0, r1, z, n, mat, up=1, wear=0.5, a0=0.0, a1=360.0):
    """Flat ring or arc facing up or down."""
    full = a1 - a0 >= 359.9
    a = np.linspace(rad(a0), rad(a1), n + 1)
    m = n if full else n + 1
    v = [(r * math.cos(q), r * math.sin(q), z) for r in (r0, r1) for q in a[:m]]
    f = []
    for i in range(n):
        j = (i + 1) % m
        q = (i, m + i, m + j, j)
        f.append(q if up > 0 else q[::-1])
    return Geo(v, f, mat, 30.0, wear)


def disc(r=0.35, n=20, t=0.010, paint="red", under=True, tips=False, slots=True, hole=0.05):
    """A whole blade with its printed ring."""
    g = [zplate(outline(r, n), -t / 2, t / 2, 0, [circle(hole, 12)], mat="chrome")]
    for s in ((1, -1) if under else (1,)):
        z = s * (t / 2 + 0.0008)
        g.append(annulus(r * 0.33, r * 0.66, z, 24, paint, s))
        g.append(annulus(r * 0.69, r * 0.705, z, 24, "trim", s, -1))
        if slots:
            for i in range(5):
                a = 360 / n * (i * n / 5 + 0.80)
                p = flat([(r * 0.74, -0.0022), (r * 0.897, -0.0022), (r * 0.897, 0.0022), (r * 0.74, 0.0022)], "trim", 0)
                q = flat(circle(0.0075, 8) + (r * 0.735, 0), "trim", 0)
                g.append(join(p, q).rot("x", 0 if s > 0 else 180).move(0, 0, z).rot("z", a))
    if tips:
        st = 360 / n
        for i in range(n):
            g.append(zplate([(r * 0.950, -0.0085), (r * 1.004, -0.003), (r * 1.004, 0.0085), (r * 0.955, 0.004)], -t * 0.78, t * 0.78, 0, mat="brass").rot("z", st * i))
    return join(g)


def ring(r=0.35, n=20, t=0.010):
    """Blade in the middle of a stack: only the rim is worth modelling."""
    return zplate(outline(r, n, True), -t / 2, t / 2, 0, [circle(r * 0.62, 12)], mat="chrome")


def arc_lathe(prof, a0, a1, n, mat, ang=35.0, wear=1.0):
    """Spin an (r, z) profile through part of a turn."""
    a = np.linspace(rad(a0), rad(a1), n + 1)
    m = len(prof)
    v = [(r * math.cos(q), r * math.sin(q), z) for q in a for r, z in prof]
    f = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n) for j in range(m - 1)]
    return Geo(v, f, mat, ang, wear)
