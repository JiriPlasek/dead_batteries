"""Final Notice: the letterboxes of a block of flats, tipped back, with a rocket for every tenant.

One node `base` for the rear plate. The game fires three columns, two rows, at about 56 degrees up and forward.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402

TILT = 56.0
ZC = 0.400                              # trunnion
W, H = 0.720, 0.500                     # bank of boxes, seen from the front
Y0, Y1 = -0.255, 0.165
CW, CH = W / 3, H / 2
SPOTS = [((i - 1) * CW, s * CH / 2) for s in (-1, 1) for i in range(3)]
RR = 0.080


def tilt(g):
    return g.xf(T(0, 0, ZC), R("x", TILT))


def rocket(i):
    """What shows of a missile: nose with a doorbell camera at the front, nozzle at the back."""
    r, n = RR, 12
    y = Y1 + 0.020 + 0.012 * math.sin(i * 2.3)
    g = [ylathe([(r, Y1 - 0.150), (r, y)], n, "white", wear=0.5), ylathe([(r * 1.015, y), (r * 1.015, y + 0.030)], n, "red", wear=0.6)]
    y += 0.030
    p = [(r * 1.015, y)] + [(r * 1.015 * math.cos(t) ** 0.85, y + 0.190 * math.sin(t)) for t in (0.38, 0.72, 1.06)]
    g.append(ylathe(p, n, "red" if i % 2 == 0 else "white", ang=50))
    q = p[-1][1]
    g.append(ylathe([(0.0480, q - 0.012), (0.0500, q + 0.008), (0.0420, q + 0.016), (0.0360, q + 0.014)], n, "chrome", ang=35))
    g.append(ylathe([(0.0365, q + 0.010), (0.0290, q + 0.024), (0.0130, q + 0.032), (0, q + 0.034)], 10, "glass", ang=80, wear=0))
    b = Y0 - 0.012
    g.append(ylathe([(0, b - 0.030), (0.030, b - 0.030), (0.046, b - 0.062), (0.056, b - 0.062), (0.040, b - 0.018), (0.062, b)], n, "metal", ang=35, wear=1))
    return join(g).rot("y", 15 * i)


def tag(t, w=0.142, h=0.050):
    """Card holder with a tenant's name, flat on XY."""
    return join(zplate(rrect(w + 0.014, h + 0.014, 0.006, 1), 0, 0.004, 0.0015, mat="brass"), flat(rrect(w, h), "paper", 0.0048), gk.words(t, "trim", BEBAS, w=min(w * 0.86, 0.024 * len(t)), h=h * 0.72, z=0.0056))


def door(s, name, turn, dents):
    """Letterbox door hinged on its outer edge (s = side) and thrown open. Outer face starts at +Y."""
    w, h = CW - 0.012, CH - 0.014
    g = [bevel(box(w, 0.009, h, mat="metal"), 0.003, 1).move(-s * w / 2, 0.0045, 0)]
    g[0] = gk.patina(gk.dice(g[0], xs=(-s * w * 0.35, -s * w * 0.7), zs=(-0.02, 0.05)), dents, 16, 3 + int(turn))
    f = gk.fore(-s * w / 2, 0.0092, 0)
    g.append(tag(name).xf(f, T(0, 0.052, 0)))
    g.append(join(flat(rrect(0.150, 0.026, 0.004, 1), "trim", 0.0010), box(0.158, 0.034, 0.004, 0.0015, 1, "chrome").move(0, 0.010, 0.002)).xf(f, T(0, -0.022, 0)))
    g.append(lathe([(0.0135, 0), (0.0125, 0.006), (0, 0.006)], 9, "brass", caps=NO, ang=40).xf(f, T(s * (w / 2 - 0.022), -0.080, 0)))
    for z in (-0.070, 0.070):
        g.append(cyl(0.0080, 0.052, 6, mat="chrome").move(0, 0.004, z))
    return join(g).rot("z", -s * turn)


def bill():
    """The envelope nobody opened, flat on XY, 0.60 x 0.35."""
    w, h = 0.600, 0.352
    g = [zplate(rrect(w, h, 0.008, 1), 0, 0.004, 0.001, mat="paper")]
    # stamp and address
    g.append(join(flat(rrect(0.070, 0.082), "red", 0.0052), flat(rrect(0.054, 0.066), "paper", 0.0060), flat(circle(0.018, 10) + (0, 0.004), "red", 0.0068)).move(0.246, 0.118, 0))
    g.append(gk.words("TO THE OCCUPIER", "trim", BEBAS, w=0.200, z=0.0052).move(-0.176, 0.136, 0))
    # rubber stamp across it
    f = rrect(0.530, 0.236, 0.022, 2)
    i = rrect(0.504, 0.210, 0.014, 2)
    n = len(f)
    fr = Geo(np.r_[np.c_[f, np.full(n, 0.0056)], np.c_[i, np.full(n, 0.0056)]], [(a, (a + 1) % n, n + (a + 1) % n, n + a) for a in range(n)], "red", 30, -1)
    st = join(fr, gk.words("FINAL", "red", ANTON, w=0.330, h=0.092, z=0.0058).move(0, 0.049, 0), gk.words("NOTICE", "red", ANTON, w=0.440, h=0.092, z=0.0058).move(0, -0.050, 0))
    g.append(st.rot("z", 4).move(-0.008, -0.036, 0))
    return join(g)


def pod():
    t = 0.012
    ym, ln = (Y0 + Y1) / 2, Y1 - Y0
    g = []
    # shell: top and bottom, sides, dividers
    for s in (-1, 1):
        g.append(gk.patina(gk.dice(box(W, ln, t, 0.004, 1, "metal"), xs=(-0.18, 0.0, 0.18), ys=(-0.08, 0.08)), 0.002, 8, 6 + s).move(0, ym, s * (H / 2 - t / 2)))
        g.append(gk.patina(gk.dice(box(t, ln, H - 2 * t, 0.003, 1, "metal"), ys=(-0.08, 0.08), zs=(-0.1, 0.1)), 0.002, 8, 8 + s).move(s * (W / 2 - t / 2), ym, 0))
        g.append(box(0.010, ln - 0.03, H - 2 * t, mat="metal").move(s * CW / 2, ym + 0.010, 0))
    g.append(box(W - 2 * t, ln - 0.03, 0.010, mat="metal").move(0, ym + 0.010, 0))
    # turned-over edge round every opening
    holes = [rrect(CW - 0.030, CH - 0.030, 0.010, 1) + c for c in SPOTS]
    g.append(yplate(rrect(W + 0.012, H + 0.012, 0.012, 1), Y1 - 0.004, Y1 + 0.008, 0.003, holes, mat="metal"))
    g.append(box(W - 0.03, 0.004, H - 0.03, mat="trim").move(0, Y1 - 0.130, 0))
    # back panel with a scorched hole per nozzle
    g.append(yplate(rrect(W - 0.004, H - 0.004), Y0 - 0.006, Y0 + 0.004, 0, [circle(0.072, 10) + c for c in SPOTS], mat="metal"))
    g.append(yplate(rrect(W - 0.03, H - 0.03), Y0 + 0.030, Y0 + 0.034, 0, mat="trim"))
    # swages pressed into the flanks, trunnions
    for s in (-1, 1):
        for y in (-0.175, 0.090):
            g.append(bevel(box(0.012, 0.030, H * 0.72, mat="metal"), 0.0055, 1).move(s * W / 2, y, 0))
    for i, (x, z) in enumerate(SPOTS):
        g.append(rocket(i).move(x, 0, z))
    # doors: the outer columns kept theirs, the middle one only has hinges
    for s, z, name, turn, d in ((1, 1, "YOU", 128, 0.002), (1, -1, "YOU TOO", 104, 0.004), (-1, 1, "HIM", 112, 0.003), (-1, -1, "DALE", 140, 0.005)):
        g.append(door(s, name, turn, d).move(s * (W / 2 + 0.004), Y1 + 0.010, z * CH / 2))
    # the bill, taped to the face that looks back at the driver
    top = np.eye(4)
    top[:3, 0], top[:3, 1], top[:3, 2] = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    top[2, 3] = H / 2 + 0.0015
    g.append(bill().rot("z", -2.5).xf(top, T(0, ym - 0.004, 0)))
    for x, y, a in ((-0.300, 0.165, 40), (0.302, 0.150, -42), (0.296, -0.180, 38), (-0.298, -0.168, -44)):
        c, s_ = math.cos(rad(a)), math.sin(rad(a))
        p = np.array((x, ym - 0.004 + y, H / 2 + 0.0064))
        g.append(gk.duct(p - (0.058 * c, 0.058 * s_, 0), p + (0.058 * c, 0.058 * s_, 0), 0.036, (0, 0, 1), 0.002, "fabric", int(abs(a)) + int(x * 100), n=2))
    return join(g)


def upright(s):
    """Side plate with a lightening hole, from the cross beams up to the trunnion."""
    o = rounded([(-0.185, 0.052), (0.185, 0.052), (0.185, 0.095), (0.052, ZC + 0.020), (0.030, ZC + 0.046), (-0.030, ZC + 0.046), (-0.052, ZC + 0.020), (-0.185, 0.095)], [0.004, 0.004, 0.02, 0.03, 0.03, 0.03, 0.03, 0.02], 2)
    h = rounded([(-0.092, 0.105), (0.092, 0.105), (0.030, 0.275), (-0.030, 0.275)], 0.018, 2)
    x = s * (W / 2 + 0.026)
    g = [xplate(o, x - 0.006, x + 0.006, 0.002, [h], mat="trim")]
    g.append(gk.through_bolt((x + s * 0.006, 0, ZC), (x - s * 0.040, 0, ZC), 0.026, "metal"))
    g.append(lathe([(0.048, 0), (0.048, 0.006), (0.040, 0.010), (0.02, 0.010)], 14, "brass", caps=NO, ang=40).rot("y", 90 * s).move(x - s * 0.018, 0, ZC))
    for y in (-0.135, 0.135):
        g.append(place(bolt(0.014, 0.011, "metal"), (x + s * 0.006, y, 0.075), (s, 0, 0)))
    return join(g)


def frame():
    g = [gk.square_foot(0.480, 0.400, 0.014, 0.045, 0.0165)]
    for y in (-0.135, 0.135):
        g.append(bevel(box(W + 0.040, 0.052, 0.046, mat="metal"), 0.006, 1).move(0, y, 0.014 + 0.023))
        for s in (-1, 1):
            g.append(place(bolt(0.012, 0.010, "metal"), (s * 0.150, y, 0.060), (0, 0, 1)))
            g.append(box(0.004, 0.046, 0.040, mat="trim").move(s * (W / 2 + 0.0205), y, 0.037))
    g += [upright(-1), upright(1)]
    # tilt drive: a servo that is far too small, and a gas strut that does the work
    a = np.array((0.0, Y0 + 0.300, -H / 2 - 0.004))
    c, s = math.cos(rad(TILT)), math.sin(rad(TILT))
    lo, hi = np.array((0.0, 0.135, 0.072)), np.array((0.0, a[1] * c - a[2] * s, ZC + a[1] * s + a[2] * c))
    d = hi - lo
    g.append(rod(lo, lo + d * 0.60, 0.020, 10, "trim"))
    g.append(rod(lo + d * 0.55, hi, 0.0095, 8, "chrome"))
    for q in (lo, hi):
        g.append(cyl(0.020, 0.030, 10, 0.004, mat="metal").rot("y", 90).move(*q))
    g.append(gk.servo("plastic", 60, True).rot("z", 90).move(0.155, -0.018, 0.014 + 0.053))
    g.append(rod((0.190, -0.020, 0.150), (0.240, 0.050, 0.250), 0.0045, 5, "chrome"))
    return join(g)


def wiring():
    """Sorting office: receiver on the left flank, one wire for every rocket motor."""
    g = []
    x = -W / 2 - 0.004
    ry, rz = -0.045, 0.158
    g.append(bevel(box(0.040, 0.150, 0.092, mat="plastic"), 0.005, 1).move(x - 0.018, ry, rz))
    g.append(join(flat(rrect(0.128, 0.046), "yellow", 0.0008), gk.words("CH 6: SEND", "trim", BEBAS, w=0.112, z=0.0014)).xf(gk.side(-1, -x + 0.038, ry, rz + 0.012)))
    g.append(gk.cable([(x - 0.018, ry + 0.070, rz), (x - 0.030, 0.060, rz + 0.022), (x - 0.062, 0.110, rz + 0.012), (x - 0.140, 0.128, rz + 0.034)], 0.0035, 4, 3, "trim"))
    cols = ("yellow", "red", "white", "yellow", "red", "white")
    b = Y0 - 0.012
    for i, (sx, sz) in enumerate(SPOTS):
        j = i % 3
        zz = sz - 0.090 + 0.010 * j
        p = [(x - 0.020, ry - 0.070, rz - 0.030 + 0.012 * i), (x - 0.014 - 0.003 * i, -0.200, rz - 0.030 + 0.006 * i), (x - 0.010, b - 0.046, lerp(rz - 0.02, zz, 0.6))]
        if j:
            p.append((sx * 0.5 + x * 0.5, b - 0.040 - 0.006 * j, zz))
        p += [(sx - 0.070, b - 0.045, zz + 0.012), (sx - 0.030, b - 0.040, sz - 0.022)]
        g.append(gk.cable(p, 0.0055, 4, 2, cols[i]))
    return join(g)


def main():
    gk.reset()
    base = join(frame(), tilt(pod()), tilt(wiring()))
    c, s = math.cos(rad(TILT)), math.sin(rad(TILT))
    tip = Y1 + 0.250
    write_nodes("special_rockets", {"base": (base, (0, 0, 0), None)}, folder=k.OUT_GUNS, empties=[("muzzle", (0, tip * c, ZC + tip * s), "base")], reach=0.30, ao_gain=0.85)


if __name__ == "__main__":
    main()
