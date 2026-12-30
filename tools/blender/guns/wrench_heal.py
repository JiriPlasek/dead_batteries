"""Repair pickup: an enamelled first-aid tin whose handle has been replaced by the 10 mm spanner everybody lost.

One mesh (the game puts it into a MultiMesh), stands on the floor, faces +Y. White cross on red, not the other
way round: a red cross on white is a protected emblem.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402

W, H, D = 1.12, 0.700, 0.360          # tin
ZB = 0.022                            # it stands on four pads
ZC = ZB + H / 2
RC = 0.095
ZX = ZC + 0.045                       # middle of the front cross
TOP = ZB + H
SMEAR = 0.0092                        # how far the dried blood stands off the front, so the dirt can find it
YS, ZS = -0.072, TOP + 0.176          # middle of the spanner


def ring(y, d, z=ZC):
    """Outline of the tin at depth y, pulled in by d."""
    p = rrect(W - 2 * d, H - 2 * d, max(RC - d, 0.012), 4)
    return np.stack([p[:, 0], np.full(len(p), y), z + p[:, 1]], 1)


def half(secs, mat="red"):
    g = loft([ring(y, d) for y, d in secs], caps=(False, True), mat=mat, ang=38)
    return gk.outward(g, (0, 0, ZC))


def dent(g, at, r, push):
    """Knock a dent into it."""
    at, push = np.asarray(at, float), np.asarray(push, float)
    g = g.copy()
    q = np.linalg.norm(g.v - at, axis=1)
    g.v = g.v + push * smoothstep(r, 0.0, q)[:, None]
    return g


def cross(size, arm):
    a, b = size / 2, arm / 2
    return [(-b, -a), (b, -a), (b, -b), (a, -b), (a, b), (b, b), (b, a), (-b, a), (-b, b), (-a, b), (-a, -b), (-b, -b)]


def tin():
    d = D / 2
    lid = half([(-0.004, -0.007), (0.024, -0.007), (0.030, 0.0), (d - 0.034, 0.0), (d - 0.010, 0.009), (d, 0.032), (d, 0.058), (d - 0.007, 0.068)])
    tray = half([(0.0, 0.004), (-(d - 0.034), 0.004), (-(d - 0.010), 0.013), (-d, 0.036), (-d, 0.058), (-(d - 0.007), 0.068)])
    lid = dent(lid, (-0.52, d, ZB + 0.04), 0.26, (0.012, -0.040, 0.012))
    tray = dent(tray, (0.54, -d, ZB + H - 0.02), 0.22, (-0.014, 0.034, -0.012))
    return lid, tray


def chip(cx, cy, r, seed, mat="metal"):
    """Enamel knocked off: a jagged patch of dark steel."""
    rnd = random.Random(seed)
    n = 7
    return flat([(cx + r * rnd.uniform(0.55, 1.1) * math.cos(TAU * i / n), cy + r * rnd.uniform(0.45, 1.0) * math.sin(TAU * i / n)) for i in range(n)], mat, 0.0)


def smear():
    """Somebody opened it in a hurry: three fingertips dragged down, and drops. Flat on XY."""
    g = []
    for x, y, w, ln, tilt in ((-0.052, 0.040, 0.0150, 0.105, 8), (-0.014, 0.058, 0.0165, 0.150, 4), (0.026, 0.044, 0.0155, 0.085, -2)):
        p = [(-w * 0.55, w * 0.95), (w * 0.35, w * 1.05), (w * 0.98, w * 0.30), (w * 0.92, -w * 0.9), (w * 0.72, -ln * 0.45), (w * 0.78, -ln * 0.72), (w * 0.30, -ln * 0.93), (w * 0.05, -ln * 0.66), (-w * 0.22, -ln), (-w * 0.62, -ln * 0.58), (-w * 0.98, -w * 0.7), (-w * 1.02, w * 0.25)]
        g.append(flat(p, "red", 0.0).rot("z", tilt).move(x, y, 0))
    for x, y, r in ((0.062, -0.030, 0.0085), (0.050, -0.062, 0.0050), (0.085, 0.020, 0.0045), (-0.120, -0.022, 0.0070), (-0.100, -0.048, 0.0040)):
        g.append(flat(circle(r, 7) * (1, 1.15) + (x, y), "red", 0.0))
    return join(g)


def spanner():
    """Combination spanner along X, flat sides to the front and back, middle at the origin."""
    m = "chrome"
    # open end, turned 15 degrees like the real ones
    up = [(0.112, 0.062), (0.128, 0.074), (0.127, 0.094), (0.088, 0.126), (0.030, 0.146), (-0.040, 0.142), (-0.098, 0.108), (-0.138, 0.058)]
    slot = [(-0.030, 0.062), (-0.050, 0.030)]
    o = [(x, -z) for x, z in up][::-1] + up[::-1]
    jaw = np.array([(x, -z) for x, z in slot][::1] + [(0.112, -0.062)] + [(x, -z) for x, z in up[1:]] + [(x, z) for x, z in up[::-1]] + slot)
    a = rad(15)
    jaw = np.stack([0.500 + jaw[:, 0] * math.cos(a) - jaw[:, 1] * math.sin(a), jaw[:, 0] * math.sin(a) + jaw[:, 1] * math.cos(a)], 1)
    g = [yplate(jaw, -0.030, 0.030, 0.007, mat=m)]
    # ring end
    n = 24
    bore = [((0.078 if i % 2 else 0.069) * math.cos(TAU * i / n), (0.078 if i % 2 else 0.069) * math.sin(TAU * i / n)) for i in range(n)]
    g.append(yplate(circle(0.128, 22) + (-0.520, 0), -0.034, 0.034, 0.008, [np.array(bore) + (-0.520, 0)], mat=m))
    st = [((-0.440, 0, 0), 0.118, 0.046, 3.2), ((-0.350, 0, 0), 0.090, 0.040, 3.6), ((-0.240, 0, 0), 0.080, 0.038, 4.2), ((0.230, 0, 0), 0.080, 0.038, 4.2), ((0.340, 0, 0.002), 0.094, 0.042, 3.6), ((0.430, 0, 0.006), 0.128, 0.050, 3.2)]
    g.append(limb(st, 12, m, up=(0, 0, 1), ang=50, wear=0.6, caps=False))
    for mx, s in ((gk.fore(0, 0.0194, 0), 1), (gk.back(0, -0.0194, 0), -1)):
        t = [flat(rrect(0.360, 0.048, 0.020, 2), "metal", 0.0), gk.words("10 mm", "trim", BEBAS, h=0.040, z=0.0012)]
        g.append(join(t).xf(mx))
    return join(g)


def clasp():
    """Draw latch lying across the seam: Y is across, the hook side at +Y."""
    g = [bevel(box(0.088, 0.120, 0.009, mat="chrome"), 0.003, 1).move(0, -0.010, 0.0045),
         xplate([(-0.066, 0.008), (0.040, 0.008), (0.050, 0.014), (0.030, 0.025), (-0.050, 0.022), (-0.070, 0.030), (-0.076, 0.026)], -0.034, 0.034, 0.003, mat="chrome"),
         cyl(0.0115, 0.084, 7, mat="chrome").rot("y", 90).move(0, 0.052, 0.016)]
    return join(g)


def lug():
    """What is left of the old handle: a riveted tab the spanner is tied to. Stands on z = 0, spanner side +Y."""
    h = 0.222
    p = yplate(rounded([(-0.046, 0.0), (0.046, 0.0), (0.040, h), (-0.040, h)], [0.004, 0.004, 0.022, 0.022], 2), -0.034, -0.022, 0.003, mat="metal")
    f = box(0.092, 0.080, 0.011, 0.003, 1, "metal").move(0, -0.062, 0.0055)
    return join(p, f, *[lathe([(0.013, 0.010), (0.010, 0.016), (0, 0.018)], 7, "chrome", caps=NO, ang=50).move(x, -0.066, 0) for x in (-0.024, 0.024)])


def tie(x, head, tail=0.075):
    y0, y1, a = YS - 0.040, YS + 0.024, 0.047
    p = [(x, y1, ZS - a + 0.010), (x, y1, ZS + a - 0.010), (x, y1 - 0.012, ZS + a), (x, y0 + 0.012, ZS + a), (x, y0, ZS + a - 0.010), (x, y0, ZS - a + 0.010), (x, y0 + 0.012, ZS - a), (x, y1 - 0.012, ZS - a)]
    return gk.ziptie(p, 0.022, 0.006, "trim", tail, head, up=(1, 0, 0))


def gauze(x, w=0.088):
    """Bandage caught in the lid, flopping over the front."""
    p = catmull([(0.000, TOP - 0.020), (0.004, TOP + 0.022), (0.036, TOP + 0.046), (0.100, TOP + 0.034), (0.172, TOP + 0.012), (0.206, TOP - 0.050), (0.198, TOP - 0.110), (0.216, TOP - 0.160)], 2)
    q = np.array([(x + 0.010 * math.sin(i * 0.8), y, z) for i, (y, z) in enumerate(p)])
    return gk.band(q, w, 0.005, "paper", closed=False, wear=0, up=(1, 0, 0))


def build():
    lid, tray = tin()
    d = D / 2
    f, b = d - 0.007, -(d - 0.007)
    # cable ties first: Godot leaves the first surface of a mesh without the vertex tint
    g = [tie(0.222, 1), tie(0.262, 6, 0.060), tie(-0.242, 1)]
    g += [lid, tray]
    for x in (-0.45, 0.45):
        for y in (-0.115, 0.105):
            g.append(box(0.090, 0.050, ZB + 0.012, mat="trim").move(x, y, (ZB + 0.012) / 2))
    # both faces carry the cross: it spins
    g.append(yplate(np.array(cross(0.400, 0.142)) + (0, ZX), f - 0.004, f + 0.008, 0.004, mat="white"))
    g.append(yplate(np.array(cross(0.430, 0.152)) + (0.250, ZC), b - 0.008, b + 0.004, 0.004, mat="white"))
    g.append(gk.words("FIRST", "white", BEBAS, h=0.104).xf(gk.fore(0.348, f + 0.0012, ZX)))
    g.append(gk.words("AID", "white", BEBAS, h=0.104).xf(gk.fore(-0.335, f + 0.0012, ZX)))
    g.append(gk.words("CARS ONLY. PEOPLE: WALK IT OFF.", "white", BEBAS, w=0.660).xf(gk.fore(0, f + 0.0012, ZB + 0.112)))
    g.append(smear().xf(gk.fore(0, f + SMEAR, ZX)))
    # instructions
    l = [zplate(rrect(0.420, 0.330, 0.012, 1), 0, 0.0025, 0, mat="paper"), flat(rrect(0.420, 0.062) + (0, 0.134), "trim", 0.0032), gk.words("IN AN EMERGENCY", "white", BEBAS, w=0.330, z=0.0040).move(0, 0.134, 0)]
    for i, t in enumerate(("1. FIND HOLE", "2. TAPE HOLE", "3. DENY EVERYTHING")):
        q = gk.words(t, "trim", BEBAS, h=0.045, z=0.0034)
        l.append(q.move(-0.185 - q.bounds()[0][0], 0.058 - 0.084 * i, 0))
    g.append(join(l).rot("z", -4).xf(gk.back(-0.255, b, ZC - 0.004)))
    # hardware on top
    for x in (-0.445, 0.445):
        g.append(clasp().move(x, 0, TOP + 0.006))
    for x in (-0.242, 0.242):
        g.append(lug().move(x, YS, TOP - 0.004))
    g.append(spanner().rot("y", -1.5).move(0.006, YS, ZS))
    g.append(gauze(-0.262))
    # chipped enamel
    body = join(lid, tray)
    for i, (m, x, y, r) in enumerate([(gk.fore(0, 0.6, ZC), 0.500, -0.300, 0.040), (gk.fore(0, 0.6, ZC), -0.482, -0.272, 0.052), (gk.fore(0, 0.6, ZC), -0.510, 0.250, 0.026), (gk.fore(0, 0.6, ZC), 0.280, 0.318, 0.022),
                                      (gk.back(0, -0.6, ZC), 0.496, 0.290, 0.046), (gk.back(0, -0.6, ZC), -0.505, -0.285, 0.034), (gk.side(1, 0.9, 0, ZC), 0.070, 0.180, 0.030), (gk.side(-1, -0.9, 0, ZC), 0.060, -0.200, 0.036)]):
        g.append(gk.project(chip(x, y, r, 5 + i), body, m, 0.0026, 0.02))
    return join(g)


def main():
    gk.reset()
    rnd = np.random.RandomState(5)
    ph, fr = rnd.uniform(0, TAU, (3, 3)), rnd.uniform(3.0, 8.0, (3, 3))

    def grime(v, n):
        q = sum(np.sin(v[:, i % 3] * fr[i, 0] + v[:, (i + 1) % 3] * fr[i, 1] + ph[i, 0]) for i in range(3)) / 3
        o = 0.12 + 0.12 * q + 0.42 * smoothstep(0.22, 0.0, v[:, 2])
        return np.where(np.abs(v[:, 1] - (D / 2 - 0.007 + SMEAR)) < 0.0003, 0.72, o)

    write_nodes("wrench_heal", {"wrench_heal": (build(), (0, 0, 0), None)}, rays=64, reach=0.22, grime=grime)


if __name__ == "__main__":
    main()
