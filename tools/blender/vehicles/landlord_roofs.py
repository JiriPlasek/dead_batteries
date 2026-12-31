"""The Landlord's roofs: felt, tar, paint, roof lights, puddles, and what people who pay too much for all of it have carried up there.

machine_landlord.py builds with this. Whatever a car has to bump into goes into SOLID while the model is built; landlord_col.py takes it
from there, so that what can be seen and what is solid cannot drift apart.

What lies in the way of the cars lies flat: they drive over it. What stands, stands where nobody drives, or is solid.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

from kit import Geo, R, T, TAU, box, join, lathe, lerp, rad, sag, tube  # noqa: E402
from machineparts import NO, bend, flat, slab  # noqa: E402

SOLID = {"hull": [], "ring": []}

ROOF = 2.42                  # of the ring
FILLET = (21.30, 0.44, 0.27)  # of tar along the parapet: where it begins, how wide it is and how high
PARK = 21.44                 # the backs of the sheds on the ring

# On the ring: angle, width along the ring, depth, height, height of the low side. No width: a water tank, radius and height
SHEDS = ((8, 2.7, 1.30, 1.62, 1.30), (47, 3.3, 1.34, 1.45, 1.14), (69, 2.1, 1.22, 1.75, 1.40), (103, 0, 0.62, 1.15, 0), (131, 2.4, 1.30, 1.50, 1.18),
         (163, 3.0, 1.26, 1.66, 1.34), (208, 2.2, 1.34, 1.42, 1.12), (236, 0, 0.66, 1.05, 0), (262, 3.4, 1.30, 1.55, 1.24), (291, 2.0, 1.20, 1.72, 1.36),
         (333, 2.8, 1.34, 1.48, 1.20))


def solid(part, g, *m):
    SOLID[part].append(g.xf(*m) if m else g)


def crate(x0, x1, y0, y1, h0, h1=None, z=0.0):
    """Solid: a box without its underside; its top is h0 high along y0 and h1 along y1."""
    h1 = h0 if h1 is None else h1
    v = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (x0, y0, h0), (x1, y0, h0), (x1, y1, h1), (x0, y1, h1)]
    return Geo(v, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "collision")


def post(r, h, n=6, z=0.0):
    """Solid: a round thing."""
    return lathe([(r, z), (r, h)], n, "collision", caps=(False, True))


# --------------------------------------------------------------------------
# flat things; z up, none of them shades what it lies on
# --------------------------------------------------------------------------
def lay(x0, x1, y0, y1, z, mat, skew=0.0):
    return Geo([(x0, y0, z), (x1, y0, z), (x1 + skew, y1, z), (x0 + skew, y1, z)], [(0, 1, 2, 3)], mat, 40, -1.0)


def blob(rx, ry, mat, rnd, z=0.010, n=14):
    """A puddle, or a patch of something."""
    a0, b0, c0 = (rnd.uniform(0, TAU) for _ in range(3))
    q = [1 + 0.17 * math.sin(2 * t + a0) + 0.13 * math.sin(3 * t + b0) + 0.07 * math.sin(5 * t + c0) for t in (TAU * i / n for i in range(n))]
    v = [(0.0, 0.0, z)] + [(rx * q[i] * math.cos(TAU * i / n), ry * q[i] * math.sin(TAU * i / n), z) for i in range(n)]
    return Geo(v, [(0, i + 1, (i + 1) % n + 1) for i in range(n)], mat, 40, -1.0)


def rooflight(w, d, lit, frame="bone", z=0.012):
    """Glass that one can drive over, with somebody's light under it. lit: a letter for each pane, L or D"""
    g, n = [lay(-w / 2, w / 2, -d / 2, d / 2, z, frame)], len(lit)
    for i, c in enumerate(lit):
        a, b = lerp(-w / 2, w / 2, i / n), lerp(-w / 2, w / 2, (i + 1) / n)
        g.append(lay(a + 0.055, b - 0.055, -d / 2 + 0.07, d / 2 - 0.07, z + 0.010, "light_front" if c == "L" else "glass"))
    return join(g)


def on_ring(g, a, r=20.0, z=ROOF, turn=0.0):
    """Something small on the ring; its +y points outwards."""
    return g.xf(T(r * math.cos(rad(a)), r * math.sin(rad(a)), z), R("z", a - 90 + turn))


def wrap(g, a, r, z=ROOF):
    """Something long and flat on the ring, bent along with it: x runs along the ring, y inwards, middle at the angle a and the radius r."""
    def fn(v):
        q = rad(a) + v[:, 0] / r
        return np.stack([(r - v[:, 1]) * np.cos(q), (r - v[:, 1]) * np.sin(q), z + v[:, 2]], 1)
    return g.warp(fn)


def glyph(c, w=0.62, t=0.20, u=0.17, ch=0.18, ci=0.05):
    """The capitals that wheel_clamp.py has no need for."""
    bar = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    m = w / 2
    if c == "D":
        return [bar(0, t, 0, 1), [(t, 0), (w - ch, 0), (w - t - ci, u), (t, u)], [(w - ch, 0), (w, ch), (w - t, u + ci), (w - t - ci, u)], [(w - t, u + ci), (w, ch), (w, 1 - ch), (w - t, 1 - u - ci)],
                [(w - t - ci, 1 - u), (w - t, 1 - u - ci), (w, 1 - ch), (w - ch, 1)], [(t, 1 - u), (w - t - ci, 1 - u), (w - ch, 1), (t, 1)]]
    if c == "L":
        return [bar(0, t, 0, 1), bar(t, w * 0.94, 0, u)]
    if c == "H":
        return [bar(0, t, 0, 1), bar(w - t, w, 0, 1), bar(t, w - t, 0.41, 0.41 + u)]
    if c == "K":
        return [bar(0, t, 0, 1), [(t, 0.36), (w, 1), (w - 1.15 * t, 1), (t, 0.62)], [(t + 0.02, 0.46), (w - 1.15 * t, 0), (w, 0), (t + 0.17, 0.60)]]
    if c == "M":
        q = t * 0.86
        return [bar(0, q, 0, 1), bar(w - q, w, 0, 1), [(q, 0.62), (m, 0.28), (m, 0.66), (q, 1)], [(m, 0.28), (w - q, 0.62), (w - q, 1), (m, 0.66)]]
    if c == "G":
        from wheel_clamp import glyph as other
        return other("C")[:-2] + [[(w - t, u + ci), (w, ch), (w, 0.50), (w - t, 0.50)], bar(m, w - t, 0.34, 0.50), other("C")[-1]]
    from wheel_clamp import glyph as other
    return other(c)


def words(s, cap, mat, gap=0.16, space=0.46):
    """Painted with a stencil and a roller."""
    v, f, x = [], [], 0.0
    for c in s:
        if c == " ":
            x += space - gap
            continue
        for q in glyph(c):
            f.append(tuple(range(len(v), len(v) + len(q))))
            v += [((x + a) * cap, b * cap, 0.0) for a, b in q]
        x += 0.62 + gap
    return Geo(v, f, mat, 40, -1.0).move(-(x - gap) * cap / 2, -cap / 2, 0)


# --------------------------------------------------------------------------
# things that stand
# --------------------------------------------------------------------------
def lantern(w, d, lit, frame="white"):
    """Skylight like a small greenhouse on a kerb, 0.48 high. lit: a letter for each pane along it, and after a stroke those of the other slope"""
    near, far = (lit.split("/") * 2)[:2]
    k, h, n = 0.16, 0.48, len(near)
    x, y = w / 2, d / 2
    g = [Geo([(a, b, z) for z in (0, k) for a, b in ((-x, -y), (x, -y), (x, y), (-x, y))], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], frame, 30, 0.3)]
    r = [(-x, 0, h), (x, 0, h)]
    e = [(-x, -y, k), (x, -y, k), (x, y, k), (-x, y, k)]
    g.append(Geo([e[0], e[1], r[1], r[0], e[2], e[3]], [(0, 1, 2, 3), (4, 5, 3, 2)], frame, 30, 0.3))
    g.append(Geo([e[1], e[2], r[1], e[3], e[0], r[0]], [(0, 1, 2), (3, 4, 5)], "light_front" if near[0] == "L" else "glass", 30, 0.0))
    s = np.array((h - k, y)) / math.hypot(h - k, y) * 0.012  # panes lie on the slopes
    for m in (-1, 1):
        for i, c in enumerate(near if m < 0 else far):
            a, b = lerp(-x, x, i / n) + 0.045, lerp(-x, x, (i + 1) / n) - 0.045
            P = lambda q, t: (q, m * (y * (1 - t) + s[0]), k + (h - k) * t + s[1])
            q = [P(a, 0.12), P(b, 0.12), P(b, 0.90), P(a, 0.90)]
            g.append(Geo(q if m < 0 else q[::-1], [(0, 1, 2, 3)], "light_front" if c == "L" else "glass", 30, -1.0))
    return join(g)


def wedge(a, b, c, h=(0.52, 0.30, 0.34)):
    """What stands beside a shed so that nobody stops at its corner: from the corner a on the lane to b in the parapet, c is the corner behind a.
    Returns what is seen and what is solid."""
    a, b, c = (np.array(q[:3], float) for q in (a, b, c))
    n, k = np.cross(b - a, (0, 0, 1.0)), 7
    n = n if n @ (a - c) > 0 else -n
    P = lambda t, u: tuple(a + (b - a) * t + (0, 0, lerp(h[0], h[1], t) * u))
    def face(pts, m):
        r = Geo(pts, [tuple(range(len(pts)))], m, 40, 0.3)
        if r.normals()[0][0] @ n < 0:
            r.f = [f[::-1] for f in r.f]
        return r
    top = lambda m: Geo([P(0, 1), P(1, 1), tuple(c + (0, 0, h[2]))], [(0, 1, 2) if np.cross(b - a, c - a)[2] > 0 else (2, 1, 0)], m, 40, 0.0)
    g, cut = [top("metal")], lambda t: min(1.0, max(0.0, t))
    for i in range(-1, k):  # stripes
        q = [(cut(i / k), 0), (cut((i + 1) / k), 0), (cut((i + 1) / k + 0.16), 1), (cut(i / k + 0.16), 1)]
        q = [p for j, p in enumerate(q) if p != q[j - 1]]
        if len(q) > 2:
            g.append(face([P(*p) for p in q], "yellow" if i % 2 else "trim"))
    return join(g), join([face([P(0, 0), P(1, 0), P(1, 1), P(0, 1)], "collision"), top("collision")])


def cowl(h=0.5, r=0.11, mat="metal"):
    """Pipe with a hat."""
    return lathe([(r, 0), (r, h * 0.72), (r * 2.1, h * 0.72), (r * 1.7, h * 0.86), (0, h)], 7, mat, caps=NO, ang=40, wear=0.5)


def festoon(p0, p1, n, drop, rnd):
    """Coloured bulbs on a wire. One or two are dead."""
    line = sag(p0, p1, drop, 7)
    g = [tube(line, 0.013, 3, mat="trim", caps=False)]
    t7 = np.linspace(0, 1, 8)
    for i in range(n):
        p = np.array([np.interp((i + 0.5) / n, t7, line[:, j]) for j in range(3)])
        m = "glass" if rnd.random() < 0.12 else rnd.choice(("light_front", "light_front", "light_rear"))
        g.append(lathe([(0, -0.17), (0.075, -0.09), (0, 0.0)], 4, m, caps=NO, ang=180, wear=0.0).move(*p))
    return join(g)


def lamp_post(h, lean, on=True):
    """They were promised a street with lamps."""
    g = [tube([(0, 0, 0), (0, 0, h)], 0.045, 4, mat="metal", caps=False, ang=60), lathe([(0.045, h - 0.05), (0.12, h + 0.02)], 7, "trim", caps=NO, wear=0.2),
         lathe([(0.0, -0.13), (0.15, -0.04), (0.155, 0.08), (0.0, 0.18)], 7, "light_front" if on else "glass", caps=NO, ang=180, wear=0.0).move(0, 0, h + 0.10)]
    return join(g).xf(R("y", lean))


def to_let(w, h):
    """TO LET, and somebody has been up there with a brush. Faces +y, its lower edge at 0."""
    from machineparts import quad
    F = lambda x, z, y=0.075: T(x, y, z) @ R("z", 180) @ R("x", 90)
    g = [box(w, 0.13, h, 0, mat="trim", at=(0, 0, h / 2), wear=0.4)]
    for m in (-1, 1):  # bright edge
        g.append(quad(-w / 2, w / 2, -0.035, 0.035, 0.0, "bone").xf(F(0, h / 2 + m * (h / 2 - 0.07))))
    cap = h * 0.70
    for t, x in (("TO", 0.255), ("LET", -0.245)):
        g.append(words(t, cap, "light_front", 0.17).xf(F(x * w, h * 0.50, 0.082)))
    I = [[(-0.10, -0.52), (0.09, -0.55), (0.07, 0.50), (-0.08, 0.55)], [(-0.24, -0.62), (0.22, -0.66), (0.24, -0.50), (-0.22, -0.47)], [(-0.22, 0.44), (0.25, 0.47), (0.21, 0.63), (-0.24, 0.58)]]
    g += [Geo([(x * cap, y * cap, 0.0) for x, y in q], [(0, 1, 2, 3)], "light_rear", 40, -1.0).xf(F(0.052 * w, h * 0.50, 0.086 + 0.004 * i), R("z", -8)) for i, q in enumerate(I)]
    for x in (-0.3, 0.0, 0.3):  # props
        g.append(tube([(x * w, -0.05, h * 0.75), (x * w, -0.95, -0.38)], 0.045, 4, mat="metal", caps=False, ang=30))
        g.append(tube([(x * w, -0.02, 0.05), (x * w, -0.02, -0.38)], 0.05, 4, mat="metal", caps=False, ang=30))
    return join(g)


def greenhouse(w, d, h, rnd):
    """Lit day and night. Tomatoes, they say."""
    x, y, e = w / 2, d / 2, h * 0.66
    v = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, -y, e), (x, -y, e), (x, y, e), (-x, y, e), (-x, 0, h), (x, 0, h)]
    g = [Geo(v, [(0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 9, 5), (3, 0, 4, 8, 7), (4, 5, 9, 8), (6, 7, 8, 9)], "light_front", 30, 0.0)]
    o = 0.018
    def out(r, i, q):
        if r.normals()[0][0][i] * q < 0:
            r.f = [f[::-1] for f in r.f]
        return r
    for q in (-1, 1):
        for ln, i, at in ((x, 1, lambda a, z, q=q: (a, q * (y + o), z)), (y, 0, lambda a, z, q=q: (q * (x + o), a, z))):  # green halfway up
            for z0, z1, m in ((0.0, e * 0.56, "plastic_green"), (e * 0.56, e * 0.64, "white"), (e * 0.95, e * 1.03, "white")):
                g.append(out(Geo([at(-ln, z0), at(ln, z0), at(ln, z1), at(-ln, z1)], [(0, 1, 2, 3)], m, 40, -1.0), i, q))
        for i in range(3):  # panes gone blind
            if i != (1 if q < 0 else 2):
                a, b = lerp(-x, x, i / 3), lerp(-x, x, (i + 1) / 3)
                g.append(out(Geo([(u, q * (y * (1 - t) + o), e + (h - e) * t + o) for u, t in ((a, 0), (b, 0), (b, 1), (a, 1))], [(0, 1, 2, 3)], "glass" if i else "plastic_green", 40, -1.0), 2, 1))
        for i in range(4):
            c = lerp(-x, x, i / 3)
            b = 0.028
            p = [(c - b, q * (y + 2 * o), 0), (c + b, q * (y + 2 * o), 0), (c + b, q * (y + 2 * o), e), (c - b, q * (y + 2 * o), e), (c + b, 0, h + 2 * o), (c - b, 0, h + 2 * o)]
            g.append(Geo(p, [(0, 1, 2, 3), (3, 2, 4, 5)] if q < 0 else [(3, 2, 1, 0), (5, 4, 2, 3)], "white", 30, -1.0))
    return join(g)


def pitch(w, d):
    """Artificial grass with the lines of a very small game."""
    g = [lay(-w / 2, w / 2, -d / 2, d / 2, 0.012, "plastic_green")]
    x, y, t = w / 2 - 0.16, d / 2 - 0.16, 0.045
    L = lambda a, b, c, e: lay(a, b, c, e, 0.022, "white")
    g += [L(-x, x, -y - t, -y + t), L(-x, x, y - t, y + t), L(-x - t, -x + t, -y, y), L(x - t, x + t, -y, y), L(-t, t, -y, y)]
    for m in (-1, 1):
        a, b = sorted((m * x, m * (x - 0.62)))
        g += [L(a, b, -0.75, -0.75 + 2 * t), L(a, b, 0.75 - 2 * t, 0.75), L(m * (x - 0.62) - t, m * (x - 0.62) + t, -0.75, 0.75)]
        g.append(tube([(m * x, -0.5, 0), (m * x, -0.5, 0.5), (m * x, 0.5, 0.5), (m * x, 0.5, 0)], 0.03, 3, mat="white", caps=False, ang=40))
    r, n = 0.42, 14
    p = [(q * math.cos(TAU * i / n), q * math.sin(TAU * i / n), 0.022) for q in (r - t, r + t) for i in range(n)]
    g.append(Geo(p, [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], "white", 40, -1.0))
    return join(g)


def tub(r=0.95, h=0.52):
    """Hot, they say."""
    n = 16
    g = [lathe([(r, 0), (r * 1.03, h), (r * 0.86, h), (r * 0.84, h - 0.10)], n, "wood", caps=NO, ang=40, wear=0.6),
         lathe([(r * 0.845, h - 0.09), (r * 0.70, h - 0.09)], n, "light_front", caps=NO, wear=0.0), lathe([(r * 0.70, h - 0.09), (0, h - 0.085)], n, "glass", caps=NO, wear=0.0)]
    return join(g)


# --------------------------------------------------------------------------
# the roof of the ring
# --------------------------------------------------------------------------
FELT = ("rubber", "fabric", "trim", "rubber", "bone", "plastic", "fabric", "trim", "rubber", "fabric", "plastic", "paper")


def ring_roof(rnd):
    """Felt in sheets of whatever was going, seams of tar, paint, puddles and light from below."""
    g, n = [], 48
    P = lambda r, i, z=ROOF: (r * math.cos(TAU * i / n), r * math.sin(TAU * i / n), z)
    wet = ((14, 19.7, 1.7, 0.55), (62, 20.0, 1.3, 0.6), (75, 19.5, 0.8, 0.35), (139, 19.9, 1.9, 0.62), (200, 19.6, 1.2, 0.45), (229, 20.2, 1.5, 0.6), (272, 19.5, 1.0, 0.4), (309, 20.0, 1.8, 0.6), (355, 20.4, 1.1, 0.5))
    under = {int((a / 360 + q * x * 1.25 / 20 / TAU) * n) % n for a, _, x, _ in wet for q in (-1, 0, 1)}
    for i in range(n):
        m = FELT[(i * 5 + i // 7) % len(FELT)]
        if i in under and m in ("bone", "paper"):
            m = "fabric"
        rows = (18.95, 20.1 + rnd.uniform(-0.5, 0.5), 21.95)
        other = rnd.choice(("rubber", "fabric", "trim")) if rnd.random() < 0.35 else m
        for r0, r1, q in ((rows[0], rows[1], m), (rows[1], rows[2], other)):
            g.append(Geo([P(r0, i), P(r1, i), P(r1, i + 1), P(r0, i + 1)], [(0, 1, 2, 3)], q, 40, 0.0))
        w = rnd.uniform(0.05, 0.10) / 20 / TAU * n  # the seam
        k = rnd.uniform(-0.05, 0.05)
        g.append(Geo([P(18.98, i - w, ROOF + 0.008), P(21.4, i - w + k, ROOF + 0.008), P(21.4, i + w * 1.4 + k, ROOF + 0.008), P(18.98, i + w, ROOF + 0.008)], [(0, 1, 2, 3)], "plastic", 40, -1.0))
    # steel along the gap
    m = 64
    for i in range(m):
        a, b = TAU * i / m, TAU * (i + 1) / m
        g.append(Geo([(r * math.cos(t), r * math.sin(t), ROOF + 0.009) for r, t in ((18.94, a), (19.03, a), (19.03, b), (18.94, b))], [(0, 1, 2, 3)], "bone" if i % 2 else "metal", 40, -1.0))
    for s, a, cap in (("RESIDENTS ONLY", 92, 1.05), ("MIND THE GAP", 172, 0.92), ("CLAMPING IN FORCE", 252, 1.05), ("KEEP OFF THE ROOF", 338, 1.05)):
        g.append(wrap(words(s, cap, "white" if cap > 1 else "yellow"), a, 19.72 if cap > 1 else 19.58, ROOF + 0.024))
    # bays, with their numbers rubbed out by somebody who parks here
    for a0, k in ((26, 6), (118, 5), (206, 5), (290, 5)):
        for i in range(k):
            g.append(on_ring(lay(-0.045, 0.045, -1.0, 1.05, 0.024, "white", rnd.uniform(-0.02, 0.02)), a0 + 4.75 * i, 20.20))
    for a, r, w, l in ((19, 20.75, 1.9, "LLL"), (58, 20.65, 1.5, "LD"), (80, 20.75, 1.9, "LLD"), (99.5 - 13, 20.75, 1.0, "L"), (112, 20.7, 1.2, "LL"), (148, 20.75, 2.2, "LLL"),
                       (180, 20.7, 1.6, "DLL"), (194, 20.75, 1.9, "LLL"), (222, 20.7, 1.2, "LL"), (246, 20.7, 1.5, "LD"), (276, 20.75, 1.9, "LLL"), (316, 20.75, 2.0, "LLD"), (347, 20.7, 1.5, "LL")):
        g.append(on_ring(rooflight(w, 0.86, l, "bone" if rnd.random() < 0.7 else "metal"), a, r, ROOF + 0.004, rnd.uniform(-3, 3)))
    for a, r, x, y in wet:
        g.append(on_ring(blob(x, y, "glass", rnd, 0.014), a, r, ROOF, rnd.uniform(-12, 12)))
    # lamps, and pipes with hats, in the tar along the parapet
    for i, a in enumerate((2, 40, 77, 122, 155, 187, 217, 254, 283, 325)):
        g.append(on_ring(lamp_post(rnd.uniform(2.3, 2.6), rnd.uniform(-7, 7), i != 6), a, 21.58, ROOF + 0.05, rnd.uniform(-10, 10)))
    for a in (16, 31, 55, 87, 110, 143, 176, 200, 228, 270, 301, 318, 350):
        g.append(on_ring(cowl(rnd.uniform(0.42, 0.62), rnd.uniform(0.09, 0.13), rnd.choice(("metal", "rust", "bone"))), a, 21.46, ROOF))
    return join(g)


def gap_plates():
    """Steel over the gap between the house and the ring, in the stripes of something that turns."""
    n, g = 56, []
    P = lambda r, i, z: (r * math.cos(TAU * i / n), r * math.sin(TAU * i / n), z)
    for i in range(n):
        g.append(Geo([P(17.9, i, 2.285), P(18.93, i + 0.45, 2.362), P(18.93, i + 1.45, 2.362), P(17.9, i + 1, 2.285)], [(0, 1, 2, 3)], "yellow" if i % 2 else "trim", 40, 0.3))
    return join(g)


# --------------------------------------------------------------------------
# the roofs of the inner row, laid out flat: x along the house, y inwards from its front, z up
# --------------------------------------------------------------------------
#: The houses whose roof can be seen: where the glass is, and which panes are lit. A line is tied to the roof 2.9 along houses 2 and 8
LIGHTS = {0: ((2.0, "LL"), (6.3, "LLD")), 2: ((1.35, "LLL"), (6.6, "LD")), 3: ((2.4, "LL"), (6.2, "LLL")), 8: ((1.35, "LLL"), (6.9, "LL")), 10: ((2.4, "DLL"), (6.2, "LL"))}


def row_roof(i, w, rnd):
    """Felt patches, roof lights, a puddle and arrows for whoever wants to get out."""
    g = []
    wet = w * rnd.uniform(0.42, 0.56)
    for k in range(4):
        x, y = w * (k + rnd.uniform(0.1, 0.6)) / 4, rnd.uniform(0.9, 2.2)
        pale = abs(x + 0.6 - wet) > 1.9
        g.append(lay(x, x + rnd.uniform(0.7, 1.7), y, y + rnd.uniform(0.6, 1.1), 0.006, rnd.choice(("fabric", "bone", "trim", "paper", "fabric", "metal") if pale else ("fabric", "trim", "rubber")), rnd.uniform(-0.1, 0.1)))
    for x in (w * 0.25, w * 0.5, w * 0.75):
        g.append(lay(x - 0.06, x + 0.06, 0.62, 3.28, 0.009, "plastic", rnd.uniform(-0.08, 0.08)))
    for x, l in LIGHTS.get(i, ()):
        g.append(rooflight(0.62 * len(l) + 0.1, 0.95, l).move(x, rnd.uniform(1.2, 1.5), 0))
    g.append(blob(rnd.uniform(0.7, 1.2), rnd.uniform(0.35, 0.6), "glass", rnd, 0.012).move(wet, rnd.uniform(2.1, 2.6), 0))
    for x in (w * 0.10, w * 0.88):
        s = 1 if i % 2 else -1
        g.append(Geo([(-0.55, -0.09, 0), (0.10, -0.09, 0), (0.10, 0.09, 0), (-0.55, 0.09, 0), (0.10, -0.26, 0), (0.55, 0.0, 0), (0.10, 0.26, 0)], [(0, 1, 2, 3), (4, 5, 6)], "white", 40, -1.0)
                 .xf(T(x, 2.45, 0.014), R("z", 0 if s > 0 else 180)))
    return join(g)


def crown(w, d, rnd):
    """The flat top of the pitched roofs: lead, planks and light. x along the house, y inwards, z up."""
    g, x = [], 0.12
    while x < w - 0.2:
        q = rnd.uniform(0.34, 0.46)
        g.append(lay(x, x + q, rnd.uniform(-0.02, 0.05), d + rnd.uniform(-0.05, 0.02), 0.012, rnd.choices(("wood", "metal", "bone"), (0.8, 0.12, 0.08))[0], rnd.uniform(-0.03, 0.03)))
        x += q + rnd.uniform(0.03, 0.09)
    return join(g)


def boards(a0, a1, z0, z1, low, rnd, r=(13.35, 14.6, 15.85), n=6):
    """A ramp of boards round part of the inner row: from the angle a0, where it is z0 high at the radii r, to a1. low: what is under its
    inner and its outer edge. The same slope as in landlord_col.py, where two houses are not of one height."""
    P = lambda t, q, k, up=0.022: (*(q * f(rad(lerp(a0, a1, t))) for f in (math.cos, math.sin)), lerp(z0[k], z1[k], t) + up)
    def up_or_out(p, m, way):
        q = Geo(p, [tuple(range(len(p)))], m, 40, 0.3)
        if q.normals()[0][0] @ np.array(way, float) < 0:
            q.f = [f[::-1] for f in q.f]
        return q
    g = []
    for i in range(n):
        t0, t1, d = i / n, (i + 0.87) / n, rnd.uniform(-0.05, 0.05)
        m = "metal" if i == 2 else "wood"
        for k in (0, 1):
            e = [r[k] + (d if k == 0 else 0), r[k + 1] + (d if k == 1 else 0)]
            g.append(up_or_out([P(t0, e[0], k), P(t0, e[1], k + 1), P(t1, e[1], k + 1), P(t1, e[0], k)], m, (0, 0, 1)))
    for k, sg, l in ((0, -1, low[0]), (2, 1, low[1])):
        a, b = P(0, r[k], k, 0.0), P(1, r[k], k, 0.0)
        g.append(up_or_out([a, b, (b[0], b[1], min(l, b[2])), (a[0], a[1], l)], "wood", (sg * (a[0] + b[0]), sg * (a[1] + b[1]), 0)))
    return join(g)


def slope_lights(w, a, b, rnd, which=(0, 1, 2, 3)):
    """Roof windows in a slope from the line a up to the line b, both (up, out), x along the house."""
    a, b = np.array(a, float), np.array(b, float)
    u = (b - a) / np.linalg.norm(b - a)
    nr = np.array((-u[1], u[0]))
    if nr[0] < 0:
        nr = -nr
    g = []
    ln = float(np.linalg.norm(b - a))
    for k in range(4):  # between the chimneys
        x = w * (k + 0.5) / 4 + rnd.uniform(-0.12, 0.12)
        if k not in which:
            continue
        P = lambda q, t, o: (q, *(a + u * t * ln + nr * o))
        for h, t0, t1, o, m in ((0.32, 0.26, 0.86, 0.020, "bone"), (0.26, 0.31, 0.81, 0.034, "light_front" if rnd.random() < 0.72 else "glass")):
            q = Geo([P(x - h, t0, o), P(x + h, t0, o), P(x + h, t1, o), P(x - h, t1, o)], [(0, 1, 2, 3)], m, 40, -1.0)
            if q.normals()[0][0][1:] @ nr < 0:
                q.f = [f[::-1] for f in q.f]
            g.append(q)
    return join(g)


# --------------------------------------------------------------------------
# solid parapets of the tower blocks
# --------------------------------------------------------------------------
def solid_parapet(w, d, h=0.42, t=0.18, foot=0.40):
    """Round a flat roof at z = 0: a slope up to it from inside, its top falling outwards, so that nobody is left sitting on it."""
    v = []
    for x, y, z in ((w / 2 - t - foot, d / 2 - t - foot, 0.0), (w / 2 - t, d / 2 - t, h), (w / 2, d / 2, h - 0.05), (w / 2, d / 2, -0.2)):
        v += [(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    return Geo(v, [(4 * r + i, 4 * r + 4 + i, 4 * r + 4 + (i + 1) % 4, 4 * r + (i + 1) % 4) for r in range(3) for i in range(4)], "collision")
