"""The good crate: a dome-top trunk in black lacquer and brass, claw feet, windows for the light, a dead king for a seal.

Nodes as in crate.py: base (origin on the floor, middle) and lid (origin on the hinge line). The front is +Y.
The lid opens by turning about +X: rotation.x = 0 is shut, about +1.9 is thrown right back.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402
from crate import studs  # noqa: E402
from pickups_small import HAIR, HEAD, relief  # noqa: E402
from pickups_more import CROWN  # noqa: E402

HOLT = gk.font("holtwoodonesc/HoltwoodOneSC-Regular.ttf") or gk.SLAB
HX, HY, T = 0.750, 0.520, 0.030         # outer faces of the panels
ZB, Z1, ZL = 0.105, 0.648, 0.660        # bottom and top of the body, parting line
OX, OY, TL = 0.764, 0.534, 0.028        # lid
ZS, TOP = 0.752, 1.035                  # where the skirt turns into the vault
SX = 0.420                              # wooden slats
RISE = TOP - ZS
RV = (OY ** 2 + RISE ** 2) / (2 * RISE)
ZC = TOP - RV
HINGE = (0.0, -0.556, ZL)
DRAFT = "C:/github/personal/dead_batteries/.cache/guns/t"      # `-- draft` builds there, out of the game's sight


def lined(g, d):
    """Faces that look towards d belong to the lining."""
    g = g.copy()
    fn, _ = g.normals()
    d = unit(np.asarray(d, float))
    g.m = ["red" if fn[i] @ d > 0.8 else m for i, m in enumerate(g.m)]
    return g


def quatrefoil(d, n=5):
    p = []
    for q in range(4):
        c = np.array((math.cos(q * PI / 2), math.sin(q * PI / 2))) * d
        for i in range(n - 1):
            a = q * PI / 2 - PI / 2 + PI * i / (n - 1)
            p.append((c[0] + d * math.cos(a), c[1] + d * math.sin(a)))
    return np.array(p)


def vault(dr=0.0, n=13, skirt=True):
    """Outline of the lid seen from the side, (y, z), front to back; dr moves it outwards."""
    r = RV + dr
    a = math.asin((OY + dr) / r)
    p = [(r * math.sin(t), ZC + r * math.cos(t)) for t in np.linspace(a, -a, n)]
    return ([(OY + dr, ZL)] if skirt else []) + p + ([(-OY - dr, ZL)] if skirt else [])


def over(x, w, t, dr, mat, n=13, z0=ZL):
    """A strip laid over the vault from front to back."""
    p = vault(dr, n)
    p = [(x, y, max(z, z0)) for y, z in p]
    return sweep(p, [(-t / 2, -w / 2), (t / 2, -w / 2), (t / 2, w / 2), (-t / 2, w / 2)], normals=np.tile((1.0, 0, 0), (len(p), 1)), mat=mat, ang=35)


def fleur(sx=1.0, sy=1.0, t=0.008):
    """Cast corner, its corner at the origin, spreading along +X and +Y, flat on XY."""
    p = np.array([(0, 0), (0.172, 0), (0.158, 0.020), (0.118, 0.026), (0.108, 0.056), (0.078, 0.066), (0.066, 0.078), (0.056, 0.108), (0.026, 0.118), (0.020, 0.158), (0, 0.172)]) * (sx, sy)
    return join(zplate(p, 0, t, 0.003, mat="brass"), studs([(0.060 * sx, 0.034 * sy, t), (0.020, 0.090 * sy, t)] if sy > 0.7 else [(0.060 * sx, 0.026, t)], (0, 0, 1), 0.011, "brass"))


def corners(g, x, y, z, sy=1.0):
    """Four of them on front and back, four on the ends. z is the lower edge."""
    for s in (-1, 1):
        for f in (-1, 1):
            a = fleur(1.0, sy)
            # front/back: local x runs inwards
            m = np.array([[-s, 0, 0, s * x], [0, 0, f, f * y], [0, 1, 0, z], [0, 0, 0, 1.0]])
            b = a.xf(m)
            if np.linalg.det(m[:3, :3]) < 0:
                b.f = [q[::-1] for q in b.f]
            g.append(b)
            m = np.array([[0, 0, s, s * x], [-f, 0, 0, f * y], [0, 1, 0, z], [0, 0, 0, 1.0]])
            b = a.xf(m)
            if np.linalg.det(m[:3, :3]) < 0:
                b.f = [q[::-1] for q in b.f]
            g.append(b)


def window(at, m, d=0.050):
    """Brass frame and cross for a pierced quatrefoil; m puts XY artwork on the wall."""
    o = quatrefoil(d + 0.004)
    p = [(x, y, 0.002) for x, y in o]
    g = [tube(p, 0.0085, 4, closed=True, mat="brass", ang=60, wear=0.6)]
    for a in (45, 135):
        g.append(box(4 * d * 0.76, 0.0085, 0.006, mat="brass").rot("z", a).move(0, 0, -0.012))
    g.append(lathe([(0.017, -0.012), (0.017, -0.004), (0.010, 0.002), (0, 0.003)], 6, "brass", caps=NO, ang=40))
    return join(g).move(at[0], at[1], 0).xf(m)


def claw(sx, sy):
    """Brass talons round a ball."""
    r = 0.041
    g = [ball(r, 8, 5, "copper").move(0, 0, r)]
    out = math.atan2(sy, sx)
    for da in (-62, 0, 62):
        a = out + rad(da)
        R_ = r + 0.005
        p = [(R_ * math.sin(rad(t)) * math.cos(a), R_ * math.sin(rad(t)) * math.sin(a), r + R_ * math.cos(rad(t))) for t in (22, 58, 94, 128)]
        g.append(tube(p, 0.0135, 5, mat="brass", up=(-math.sin(a), math.cos(a), 0), ang=60, scale=[1.15, 1.25, 0.85, 0.18]))
    g.append(lathe([(0.026, 0.070), (0.044, 0.084), (0.060, 0.094), (0.060, ZB + 0.004)], 8, "brass", caps=NO, ang=35))
    return join(g).move(sx * (HX - 0.085), sy * (HY - 0.085), 0)


def palmette(q=1.0):
    """Cast ornament standing on the origin, pointing up, flat on XY."""
    h = [(0.016, 0.0), (0.011, 0.012), (0.030, 0.008), (0.050, 0.020), (0.056, 0.040), (0.043, 0.052), (0.031, 0.045), (0.026, 0.060), (0.013, 0.080)]
    p = np.array(h + [(0, 0.104)] + [(-x, y) for x, y in h[::-1]]) * q
    g = [zplate(p, 0, 0.006, 0.0025, mat="brass")]
    for x, y, r in ((0.040, 0.034, 0.0085), (-0.040, 0.034, 0.0085), (0, 0.062, 0.0095)):
        g.append(lathe([(r * q, 0.006), (r * 0.7 * q, 0.010), (0, 0.0115)], 6, "brass", caps=NO, ang=60).move(x * q, y * q, 0))
    return join(g)


def king(q, z, mat="brass", skin="bone"):
    """The one from the big coin, eye still out."""
    P = lambda p: np.array(p) * q + (0.0, -0.055 * q)      # noqa: E731
    g = [relief(P(HEAD), z, z + 0.010, 0.022 * q, skin, 24), relief(P(HAIR), z + 0.008, z + 0.016, 0.020 * q, skin, 24), relief(P(CROWN), z + 0.007, z + 0.020, 0.018 * q, mat, 24)]
    for x, y in ((-0.236, 0.412), (-0.092, 0.468), (0.064, 0.474), (0.216, 0.392)):
        g.append(lathe([(0.030 * q, 0), (0.024 * q, 0.018 * q), (0, 0.026 * q)], 5, mat, caps=NO, ang=60).move(x * q, (y - 0.055) * q, z + 0.012))
    for a in (45, -45):
        g.append(box(0.115 * q, 0.030 * q, 0.004, mat="glow", wear=0).rot("z", a).move(-0.128 * q, -0.009 * q, z + 0.0115))
    return join(g)


def seal():
    """Lies on XY, facing +Z."""
    R_ = 0.158
    g = [lathe([(R_, 0), (R_, 0.010), (R_ - 0.006, 0.018), (R_ - 0.016, 0.020), (R_ - 0.024, 0.014), (R_ - 0.026, 0.010)], 26, "brass", caps=NO, ang=40)]
    g.append(flat(circle(R_ - 0.025, 26), "trim", 0.0102, 0))
    for i in range(13):
        a = TAU * (i + 0.5) / 13
        g.append(lathe([(0.0075, 0), (0.005, 0.004), (0, 0.0052)], 5, "brass", caps=NO, ang=60).move((R_ - 0.0125) * math.cos(a), (R_ - 0.0125) * math.sin(a), 0.0195))
    g.append(king(0.315, 0.0095))
    return join(g)


def body():
    g = []
    w = quatrefoil(0.050)
    wx, wz = 0.578, 0.372
    zm, zh = (ZB + Z1) / 2, Z1 - ZB
    # four walls with room for light
    f = yplate(np.array([(-HX, ZB), (HX, ZB), (HX, Z1), (-HX, Z1)]), HY - T, HY, 0, [w + (s * wx, wz) for s in (-1, 1)], mat="trim")
    g.append(lined(gk.dice(f, xs=(-0.36, -0.18, 0, 0.18, 0.36), zs=(0.20, 0.33, 0.52)), (0, -1, 0)))
    b = box(2 * HX, T, zh, mat="trim").move(0, -HY + T / 2, zm)
    g.append(lined(gk.dice(b, xs=(-0.58, -0.25, 0, 0.25, 0.58), zs=(zm,)), (0, 1, 0)))
    for s in (-1, 1):
        q = box(T, 2 * (HY - T), zh, mat="trim").move(s * (HX - T / 2), 0, zm)
        g.append(lined(gk.dice(q, ys=(-0.40, 0.0, 0.40), zs=(zm,)), (-s, 0, 0)))
    g.append(box(2 * HX - 0.01, 2 * HY - 0.01, 0.024, mat="trim").move(0, 0, ZB + 0.012))
    # tufted floor
    nx, ny = 9, 7
    xs, ys = np.linspace(-HX + T, HX - T, nx), np.linspace(-HY + T, HY - T, ny)
    v = [(x, y, ZB + 0.040 + (0.030 if (i + j) % 2 else 0.0)) for j, y in enumerate(ys) for i, x in enumerate(xs)]
    g.append(Geo(v, [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)], "red", 75, -1))
    # slats
    for f in (-1, 1):
        for s in (-1, 1):
            g.append(gk.patina(bevel(box(0.088, 0.022, zh - 0.090, mat="wood"), 0.006, 1), 0.002, 9, 3 + s + 2 * f).move(s * SX, f * (HY + 0.011), zm))
            g.append(gk.patina(bevel(box(0.022, 0.078, zh - 0.090, mat="wood"), 0.006, 1), 0.002, 9, 9 + s + 2 * f).move(s * (HX + 0.011), f * 0.262, zm))
            for z in (ZB + 0.068, Z1 - 0.068):
                g.append(bevel(box(0.098, 0.027, 0.036, mat="brass"), 0.004, 1).move(s * SX, f * (HY + 0.0135), z))
                g.append(box(0.027, 0.088, 0.036, mat="brass").move(s * (HX + 0.0135), f * 0.262, z))
    # bindings: angles up the corners, bands along bottom and top
    t, leg = 0.007, 0.058
    for sx in (-1, 1):
        for sy in (-1, 1):
            a = zplate([(t, t), (-leg, t), (-leg, 0), (0, 0), (0, -leg), (t, -leg)], ZB, Z1, 0.002, mat="brass").move(HX, HY, 0)
            a = join(a, studs([(HX - 0.036, HY + t, z) for z in (0.330, 0.460, 0.590)], (0, 1, 0), 0.010, "brass"), studs([(HX + t, HY - 0.036, z) for z in (0.330, 0.460, 0.590)], (1, 0, 0), 0.010, "brass"))
            if sx < 0:
                a = a.mirror("x")
            if sy < 0:
                a = a.mirror("y")
            g.append(a)
            g.append(claw(sx, sy))
    for z, h in ((ZB + 0.024, 0.048), (Z1 - 0.022, 0.044)):
        for s in (-1, 1):
            g.append(box(2 * (HX - leg), t, h, mat="brass").move(0, s * (HY + t / 2), z))
            g.append(box(t, 2 * (HY - leg), h, mat="brass").move(s * (HX + t / 2), 0, z))
        g.append(studs([(x, HY + t, z) for x in np.arange(-0.60, 0.61, 0.12) if abs(abs(x) - SX) > 0.03 and (z < 0.3 or abs(x) > 0.2)], (0, 1, 0), 0.010, "brass"))
        g.append(studs([(s * (HX + t), y, z) for s in (1,) for y in (-0.36, -0.12, 0.0, 0.12, 0.36)], (1, 0, 0), 0.010, "brass"))
    corners(g, HX + t, HY + t, ZB - 0.004)
    # windows
    for s in (-1, 1):
        g.append(window((0, 0), gk.fore(s * wx, HY, wz)))
        for u in (0, 180):
            g.append(palmette(0.92).move(0, 0.116, 0).rot("z", u).xf(gk.fore(s * wx, HY, wz)))
    # what it says
    g.append(gk.words("LAST", "accent", HOLT, h=0.112, thin=0.02).xf(gk.fore(0, HY + 0.0012, 0.402)))
    g.append(gk.words("WARNING", "accent", HOLT, w=0.660, thin=0.02).xf(gk.fore(0, HY + 0.0012, 0.248)))
    for s in (-1, 1):
        g.append(flat(rrect(0.090, 0.0085), "accent", 0.0012).xf(gk.fore(s * 0.290, HY, 0.412)))
        g.append(flat(rrect(0.060, 0.0085), "accent", 0.0012).xf(gk.fore(s * 0.275, HY, 0.390)))
    # draw bolts beside the seal
    for s in (-1, 1):
        x = s * 0.262
        g.append(yplate(rounded([(x - 0.030, 0.505), (x + 0.030, 0.505), (x + 0.030, 0.640), (x - 0.030, 0.640)], 0.012, 1), HY + t, HY + t + 0.006, 0.002, mat="brass"))
        g.append(bevel(box(0.034, 0.018, 0.090, mat="chrome"), 0.004, 1).move(x, HY + t + 0.014, 0.560))
        g.append(tube([(x - 0.021, HY + t + 0.016, 0.572), (x - 0.021, HY + t + 0.022, 0.690), (x + 0.021, HY + t + 0.022, 0.690), (x + 0.021, HY + t + 0.016, 0.572)], 0.0050, 5, mat="chrome", ang=50, up=(0, 1, 0)))
    # ends: handles, and what the shipping line thought of it
    for s in (-1, 1):
        x = HX + 0.010
        p = [(s * x, -0.205, 0.512), (s * (x + 0.020), -0.165, 0.516), (s * (x + 0.046), -0.090, 0.505), (s * (x + 0.052), 0.0, 0.498), (s * (x + 0.046), 0.090, 0.505), (s * (x + 0.020), 0.165, 0.516), (s * x, 0.205, 0.512)]
        g.append(sweep(p, [(-0.007, -0.021), (0.007, -0.021), (0.007, 0.021), (-0.007, 0.021)], normals=np.tile((0, 0, 1.0), (7, 1)), mat="fabric", ang=60))
        for y in (-0.185, 0.185):
            g.append(bevel(box(0.036, 0.046, 0.064, mat="brass"), 0.006, 1).move(s * (HX + 0.016), y, 0.513))
    lab = [zplate(rrect(0.330, 0.178), 0, 0.002, 0, mat="paper"), flat(rrect(0.306, 0.154), "red", 0.0026), flat(rrect(0.294, 0.142), "paper", 0.0032),
           gk.words("NOT WANTED", "red", ANTON, w=0.250, z=0.0040).move(0, 0.030, 0), gk.words("ON VOYAGE", "trim", ANTON, w=0.250, z=0.0040).move(0, -0.034, 0)]
    g.append(join(lab).rot("z", 5).xf(gk.side(1, HX + 0.001, -0.005, 0.290)))
    lab = [zplate(circle(0.108, 18), 0, 0.002, 0, mat="paper"), flat(circle(0.098, 18), "red", 0.0026), flat(circle(0.089, 18), "paper", 0.0032),
           gk.words("HELL", "red", HOLT, w=0.140, z=0.0040, thin=0.02).move(0, 0.014, 0), gk.words("AND BACK", "trim", BEBAS, w=0.095, z=0.0040, thin=0.02).move(0, -0.036, 0)]
    g.append(join(lab).rot("z", -9).xf(gk.side(-1, HX + 0.001, 0.010, 0.300)))
    # hinges
    for x in (-0.250, 0.250):
        g.append(yplate(rounded([(x - 0.045, ZL - 0.170), (x + 0.045, ZL - 0.170), (x + 0.045, ZL - 0.004), (x - 0.045, ZL - 0.004)], [0.03, 0.03, 0.004, 0.004], 2), -HY - t - 0.006, -HY - t, 0.002, mat="brass"))
        g.append(studs([(x + u, -HY - t - 0.006, z) for u, z in ((-0.022, ZL - 0.075), (0.022, ZL - 0.075), (0, ZL - 0.130))], (0, -1, 0), 0.010, "brass"))
        for u in (-0.030, 0.030):
            g.append(cyl(0.0135, 0.028, 8, mat="brass").rot("y", 90).move(x + u, HINGE[1], ZL))
    return join(g)


def lid():
    g = []
    n = 13
    o, i = vault(0, n), vault(-TL, n)
    shell_ = xplate(o + i[::-1], -OX, OX, 0, mat="trim")
    # the lining is what looks at the axis of the vault
    fn, _ = shell_.normals()
    c = np.array([shell_.v[list(q)].mean(0) for q in shell_.f])
    inn = [abs(fn[q][0]) < 0.5 and (fn[q] @ (np.array((0, 0, ZL)) - c[q] * (0, 1, 1))) > 0.05 and np.hypot(c[q][1], c[q][2] - ZC) < RV - TL * 0.6 and abs(c[q][1]) < OY - TL * 0.6 for q in range(len(fn))]
    shell_.m = ["red" if q else m for q, m in zip(inn, shell_.m)]
    g.append(gk.dice(shell_, xs=(-0.59, -0.21, 0.21, 0.59)))
    ends = [(y, z) for y, z in vault(-TL + 0.001, n)]
    d = 0.044
    for s in (-1, 1):
        x0, x1 = sorted((s * (OX - TL), s * (OX - 0.001)))
        g.append(lined(xplate(ends, x0, x1, 0, [quatrefoil(d) + (0, 0.856)], mat="trim"), (-s, 0, 0)))
        g.append(window((0, 0), gk.side(s, OX, 0, 0.856), d))
        # brass along the edges
        g.append(over(s * (OX - 0.026), 0.064, 0.007, 0.0035, "brass"))
        rim = [(y, z) for y, z in vault(0.007, n)] + [(y, z) for y, z in vault(-0.036, n)][::-1]
        x0, x1 = sorted((s * OX, s * (OX + 0.006)))
        g.append(xplate(rim, x0, x1, 0, mat="brass"))
        # wood over the vault, brass shoes at its ends
        g.append(gk.patina(over(s * SX, 0.088, 0.022, 0.011, "wood"), 0.002, 9, 40 + s))
        for f in (-1, 1):
            g.append(bevel(box(0.098, 0.028, 0.046, mat="brass"), 0.004, 1).move(s * SX, f * (OY + 0.013), ZL + 0.026))
    g.append(over(0, 0.070, 0.007, 0.0035, "brass"))
    # nails along the bands
    for x in (-OX + 0.026, 0.0, OX - 0.026):
        a = math.asin((OY + 0.007) / (RV + 0.007))
        ts = np.linspace(-a * 0.92, a * 0.80 if x == 0 else a * 0.92, 7)
        for t in ts:
            g.append(studs([(x, (RV + 0.007) * math.sin(t), ZC + (RV + 0.007) * math.cos(t))], (0, math.sin(t), math.cos(t)), 0.010, "brass"))
    for f in (-1, 1):
        g.append(box(2 * OX - 0.10, 0.007, 0.040, mat="brass").move(0, f * (OY + 0.0035), ZL + 0.020))
    g.append(studs([(x, OY + 0.007, ZL + 0.020) for x in (-0.58, -0.32, 0.32, 0.58)], (0, 1, 0), 0.010, "brass"))
    corners(g, OX + 0.006, OY + 0.007, ZL, 0.52)
    # hooks for the draw bolts
    for s in (-1, 1):
        g.append(bevel(box(0.034, 0.030, 0.014, mat="brass"), 0.003, 1).move(s * 0.262, OY + 0.018, ZL + 0.022))
    # hinge halves
    for x in (-0.250, 0.250):
        g.append(cyl(0.0135, 0.030, 8, mat="brass").rot("y", 90).move(x, HINGE[1], ZL))
        g.append(yplate(rounded([(x - 0.045, ZL + 0.006), (x + 0.045, ZL + 0.006), (x + 0.045, ZL + 0.092), (x - 0.045, ZL + 0.092)], [0.004, 0.004, 0.026, 0.026], 2), -OY - 0.014, -OY - 0.007, 0.002, mat="brass"))
        g.append(studs([(x + u, -OY - 0.014, z) for u, z in ((-0.022, ZL + 0.036), (0.022, ZL + 0.036), (0, ZL + 0.068))], (0, -1, 0), 0.010, "brass"))
    # the seal hangs over the gap
    g.append(seal().xf(gk.fore(0, OY + 0.008, ZL + 0.004)))
    # stitched into the lining, for afterwards
    t = gk.words("TOLD YOU", "accent", HOLT, w=1.060, thin=0.02, z=0.0)
    t = gk.dice(t, ys=(-0.05, 0.05))
    ri = RV - TL - 0.0025
    t.v[:, 2] = ZC + np.sqrt(ri ** 2 - t.v[:, 1] ** 2)
    t.v[:, 0] *= -1
    g.append(t)
    return join(g)


def main():
    gk.reset()
    rnd = np.random.RandomState(5)
    ph, fr = rnd.uniform(0, TAU, (3, 3)), rnd.uniform(1.5, 4.5, (3, 3))

    def grime(v, n):
        """Looked after, but not lately."""
        q = sum(np.sin(v[:, i % 3] * fr[i, 0] + v[:, (i + 1) % 3] * fr[i, 1] + ph[i, 0]) for i in range(3)) / 3
        return 0.10 + 0.08 * q + 0.22 * smoothstep(0.24, 0.0, v[:, 2])

    write_nodes("crate_legendary", {"base": (body(), (0, 0, 0), None), "lid": (lid(), HINGE, None)}, folder=DRAFT if "draft" in sys.argv else None, reach=0.40, grime=grime)


if __name__ == "__main__":
    main()
