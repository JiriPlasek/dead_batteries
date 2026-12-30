"""Brain Freeze: a CO2 extinguisher blowing through a waffle cone, strapped to a box that used to carry organs.

One node `base` for the rear plate, the cone points forward and a little up.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402

BW, BD, BH = 0.470, 0.330, 0.268          # box
ZF = 0.016
ZL = ZF + BH                              # parting line of the lid
ZT = ZL + 0.062                           # top of the lid
PIV = (0.0, -0.030, 0.492)                # the bottle turns round this
TILT = 9.0
RB = 0.080
C0, C1, R0, R1 = 0.262, 0.540, 0.034, 0.150   # cone: start, mouth and their radii


def tilt(g):
    return g.xf(T(*PIV), R("x", TILT))


def snowflake(r, mat):
    g = []
    for i in range(6):
        w = r * 0.075
        g.append(flat([(-w, 0), (w, 0), (w, r), (-w, r)], mat, 0.0012).rot("z", 60 * i))
        for s in (-1, 1):
            g.append(flat([(-w * 0.8, 0), (w * 0.8, 0), (w * 0.8, r * 0.34), (-w * 0.8, r * 0.34)], mat, 0.0012).rot("z", s * 50).move(0, r * 0.52, 0).rot("z", 60 * i))
    return join(g)


def organ_box():
    o = lambda d, r: rrect(BW - 2 * d, BD - 2 * d, r, 3)
    ring = lambda z, d, r: np.c_[o(d, r), np.full(len(o(d, r)), z)]
    g = [loft([ring(ZF, 0.016, 0.03), ring(ZF + 0.010, 0.010, 0.036), ring(ZL, 0.004, 0.040)], caps=(True, True), mat="white", ang=40)]
    lid = [ring(ZL - 0.018, -0.003, 0.042), ring(ZL - 0.012, -0.007, 0.046), ring(ZL + 0.030, -0.005, 0.044), ring(ZL + 0.048, 0.004, 0.038), ring(ZT - 0.004, 0.022, 0.030), ring(ZT - 0.010, 0.030, 0.026)]
    g.append(loft(lid, caps=(True, True), mat="red", ang=36))
    g = [gk.outward(q) for q in g]
    # grips moulded into the ends, snowflakes
    for s in (-1, 1):
        g.append(bevel(box(0.030, 0.150, 0.030, mat="red"), 0.009, 1).move(s * (BW / 2 + 0.014), 0, ZL + 0.010))
        g.append(snowflake(0.070, "red").xf(gk.side(s, BW / 2 - 0.0055, 0.0, 0.140)))
    g.append(snowflake(0.082, "red").xf(gk.fore(0, BD / 2 - 0.0055, 0.150)))
    # draw latches at the back
    for x in (-0.150, 0.150):
        g.append(bevel(box(0.046, 0.013, 0.066, mat="chrome"), 0.004, 1).move(x, -BD / 2 - 0.008, ZL - 0.004))
        g.append(cyl(0.0065, 0.050, 6, mat="chrome").rot("y", 90).move(x, -BD / 2 - 0.015, ZL + 0.018))
    # the label, and the correction
    l = [zplate(rrect(0.350, 0.176, 0.008, 1), 0, 0.0025, 0, mat="paper"), flat(rrect(0.350, 0.036) + (0, 0.070), "red", 0.0032), gk.words("URGENT. KEEP FROZEN.", "white", BEBAS, w=0.200, z=0.0038).move(0, 0.070, 0),
         gk.words("HUMAN ORGANS", "trim", ANTON, w=0.310, h=0.052, z=0.0034).move(0, 0.018, 0), gk.words("ICE CREAM", "red", MARKER, w=0.230, h=0.066, z=0.0034, thin=0.02).rot("z", 3).move(0.006, -0.050, 0)]
    for y0, y1, w in ((0.010, 0.030, 0.0048), (0.026, 0.008, 0.0040)):
        xs = np.linspace(-0.166, 0.168, 7)
        ys = lerp(y0, y1, (xs + 0.166) / 0.334) + 0.0022 * np.sin(xs * 60)
        th = w * (1 + 0.35 * np.sin(xs * 23 + 1))
        l.append(Geo(np.r_[np.c_[xs, ys - th / 2, np.full(7, 0.0046)], np.c_[xs, ys + th / 2, np.full(7, 0.0046)]], [(i, i + 1, 8 + i, 7 + i) for i in range(6)], "red", 30, -1))
    g.append(join(l).rot("z", -2).xf(gk.back(0, -BD / 2 + 0.0055, 0.130)))
    return join(g)


def bottle():
    """Extinguisher along Y, valve in front."""
    n = 20
    y0, y1 = -0.300, 0.085
    g = [ylathe([(RB * 0.80, y0), (RB, y0 + 0.012), (RB, y0 + 0.030), (RB * 1.015, y0 + 0.034), (RB * 1.015, y0 + 0.042), (RB, y0 + 0.046), (RB, y1), (RB * 0.94, y1 + 0.028), (RB * 0.74, y1 + 0.056), (RB * 0.44, y1 + 0.074), (RB * 0.34, y1 + 0.084)], n, "red", ang=50),
         ylathe([(0, y0 + 0.022), (RB * 0.60, y0 + 0.016), (RB * 0.80, y0)], n, "red", ang=50)]
    g.append(ylathe([(RB * 0.34, y1 + 0.078), (RB * 0.42, y1 + 0.082), (RB * 0.42, y1 + 0.098), (RB * 0.34, y1 + 0.102)], 12, "brass", ang=40))
    yv = y1 + 0.128
    g.append(bevel(box(0.050, 0.064, 0.050, mat="brass"), 0.008, 1).move(0, yv, 0))
    g.append(ylathe([(0.021, yv + 0.026), (0.021, C0 + 0.020)], 10, "copper", ang=40))
    # squeeze handle, tied shut for good
    lo = [(0, yv - 0.010, 0.030), (0, yv - 0.030, 0.052), (0, yv - 0.150, 0.098)]
    hi = [(0, yv + 0.012, 0.030), (0, yv - 0.004, 0.066), (0, yv - 0.060, 0.092), (0, yv - 0.158, 0.120)]
    for p, m in ((lo, "trim"), (hi, "metal")):
        g.append(sweep(fillet(p, 0.012, 1), [(-0.0125, -0.0045), (0.0125, -0.0045), (0.0125, 0.0045), (-0.0125, 0.0045)], normals=np.tile((0, 0.35, 0.94), (len(fillet(p, 0.012, 1)), 1)), mat=m, ang=35))
    for d in (-0.134, -0.112):
        z0, z1 = 0.0525 + 0.3833 * (-0.030 - d) - 0.0075, 0.092 + 0.2857 * (-0.060 - d) + 0.0075
        q = np.array([(-0.0155, yv + d, z0), (0.0155, yv + d, z0), (0.0155, yv + d, z1), (-0.0155, yv + d, z1)])
        g.append(gk.ziptie(q, 0.010, 0.0030, "yellow", 0.034, 2, up=(0, 1, 0)))
    # gauge
    g.append(place(gk.dial(0.030, 0.018, -38, "chrome", "white", 14), (0.025, yv, 0), (1, 0, 0), (0, 0, 1)))
    # what it says on the bottle
    for s in (1, -1):
        t = join(gk.words("BRAIN", "white", ANTON, w=0.150, h=0.048).move(0, 0.029, 0), gk.words("FREEZE", "white", ANTON, w=0.150, h=0.048).move(0, -0.029, 0))
        g.append(gk.wrap_y(t.rot("z", 90 * s), RB, 0.02, -78 * s).move(0, -0.182, 0))
    lab = [flat(rrect(0.118, 0.114, 0.006, 1), "white", 0.0010)]
    for i, (t, w) in enumerate((("1. AIM AT FACE", 0.096), ("2. SQUEEZE", 0.070), ("3. WAIT", 0.052))):
        q = gk.words(t, "trim", BEBAS, w=w, z=0.0018)
        lab.append(q.move(-0.049 - q.bounds()[0][0], 0.034 - 0.034 * i, 0))
    g.append(gk.wrap_y(gk.slice_x(join(lab), 0.026), RB, None, 0).move(0, -0.018, 0))
    # refrigeration pipe that never belonged to it
    g.append(k.helix((0, yv + 0.030, 0), (0, C0 + 0.020, 0), 0.034, 0.0075, 3.0, 10, 4, "copper"))
    return join(g)


def frost(at, r, seed, n=5):
    """Lumps of ice."""
    rnd = random.Random(seed)
    g = []
    for _ in range(n):
        q = ball(r * rnd.uniform(0.55, 1.0), 7, 4, "white").scale(rnd.uniform(0.8, 1.3), rnd.uniform(0.8, 1.3), rnd.uniform(0.6, 0.9)).rot("z", rnd.uniform(0, 90)).rot("x", rnd.uniform(0, 90))
        g.append(q.move(*(np.asarray(at, float) + np.array([rnd.uniform(-1, 1) * r * 1.1, rnd.uniform(-1, 1) * r * 1.3, rnd.uniform(-1, 1) * r * 0.9]))))
    return join(*g).ang(75).wear(0)


def cone():
    """Waffle cone for a horn: ribs both ways, rim dipped in chocolate, ice cream left in it."""
    n = 20
    rr = lambda y: lerp(R0, R1, (y - C0) / (C1 - C0))
    g = [ylathe([(R0 * 0.7, C0 - 0.012), (R0, C0), (R1, C1)], n, "bone", ang=60, wear=0), ylathe([(R1 - 0.012, C1), (0.055, C0 + 0.150)][::-1], n, "bone", ang=60, wear=0)]
    g[1].f = [q[::-1] for q in g[1].f]
    m = 11
    for i in range(m):
        for s in (-1, 1):
            p = []
            for j in range(8):
                t = j / 7
                y = lerp(C0 + 0.004, C1 - 0.030, t)
                a = TAU * i / m + s * (0.30 + 1.15 * math.log((y - C0 + 0.09) / 0.09) / math.log((C1 - C0 + 0.06) / 0.09))
                p.append((rr(y) * math.cos(a), y, rr(y) * math.sin(a)))
            g.append(tube(p, 0.0062, 3, mat="bone", caps=False, ang=80, wear=-1, scale=[0.65 + 0.45 * j / 7 for j in range(8)]))
    # rolled seam of the wafer
    a = rad(-62)
    g.append(tube([((rr(y) + 0.004) * math.cos(a + 0.5 * (y - C0)), y, (rr(y) + 0.004) * math.sin(a + 0.5 * (y - C0))) for y in np.linspace(C0, C1 - 0.02, 5)], 0.0105, 5, mat="bone", ang=80))
    # chocolate: a wavy skirt with runs
    k_ = 30
    rows = []
    for d, off in ((0.0, -0.013), (0.0, 0.004), (-0.012, 0.0125), (-0.030, 0.0130), (None, 0.0105), (None, 0.001)):
        row = []
        for i in range(k_):
            a = TAU * i / k_
            run = 0.062 + 0.011 * math.sin(3 * a + 0.6) + 0.009 * math.sin(7 * a) + 0.026 * max(0, math.sin(5 * a + 2)) ** 3
            y = C1 + 0.012 + (d if d is not None else -run + (0.004 if off > 0.005 else 0))
            r = rr(min(y, C1)) + off
            row.append((r * math.cos(a), y, r * math.sin(a)))
        rows.append(row)
    ch = loft(rows, caps=NO, mat="wood", ang=70, wear=0.2)
    g.append(gk.outward(ch, (0, C1 - 0.02, 0), (0, 1, 0)))
    # hundreds and thousands, well, thirty
    rnd = random.Random(8)
    for i in range(30):
        a = TAU * (i + rnd.uniform(-0.3, 0.3)) / 30
        y = C1 + 0.004 - rnd.uniform(0.0, 0.036)
        r = rr(min(y, C1)) + 0.0142
        q = box(0.0052, 0.0190, 0.0052, mat=("red", "yellow", "white", "glow", "accent")[i % 5]).rot("z", rnd.uniform(0, 180))
        g.append(place(q.wear(-1), (r * math.cos(a), y, r * math.sin(a)), (math.cos(a), -0.3, math.sin(a))))
    # ice cream packed round the hole the gas comes out of
    st = []
    turns = 1.9
    for i in range(23):
        t = i / 22
        a = TAU * turns * t
        rad_ = lerp(0.074, 0.092, t)
        st.append((rad_ * math.cos(a), lerp(C1 - 0.060, C1 + 0.012, t), rad_ * math.sin(a)))
    g.append(tube(st, 0.033, 8, mat="white", ang=80, wear=0, scale=[min(1.0, 0.35 + 0.25 * i) if i < 4 else (1.0 if i < 19 else max(0.15, 1.0 - 0.28 * (i - 18))) for i in range(23)]))
    g.append(ylathe([(0.070, C1 - 0.050), (0, C1 - 0.120)][::-1], 14, "trim", wear=0))
    # flake
    fl = join(*[box(0.0135, 0.150, 0.0125, 0.0035, 1, "fabric").rot("y", 30 * i).move(0.0085 * math.cos(2.1 * i), 0.006 * i, 0.0085 * math.sin(2.1 * i)) for i in range(4)])
    g.append(fl.rot("x", 24).rot("z", -20).move(0.058, C1 + 0.030, 0.090))
    # icicles
    for i, (a, ln) in enumerate(((-112, 0.070), (-97, 0.105), (-84, 0.058), (-70, 0.086), (-56, 0.044))):
        q = lathe([(0, -ln), (0.0055, -ln * 0.45), (0.0115, 0)], 5, "white", caps=NO, ang=90, wear=0)
        r = R1 + 0.004
        g.append(q.rot("x", -TILT).move(r * math.cos(rad(a)), C1 - 0.004 - 0.012 * (i % 2), r * math.sin(rad(a)) - 0.004))
    return join(g)


def straps():
    """Saddles and two ratchet straps over the whole lot."""
    g = [gk.square_foot(0.540, 0.420, ZF, 0.036, 0.0155)]
    ct, st = math.cos(rad(TILT)), math.sin(rad(TILT))
    for y, wy in ((-0.118, 0.034), (0.034, 0.034)):
        yl = (y - PIV[1]) / ct
        zc = PIV[2] + yl * st                       # axis of the bottle above this spot
        o = [(-0.105, ZT - 0.010), (0.105, ZT - 0.010), (0.092, zc - 0.034)] + [(RB * 1.01 * math.cos(q), zc + RB * 1.01 * math.sin(q)) for q in np.radians((-24, -57, -90, -123, -156))] + [(-0.092, zc - 0.034)]
        g.append(yplate(o, y - 0.022, y + 0.022, 0.003, mat="wood"))
        # strap: up the side of the box, over the bottle, down again
        xb, xl = BW / 2 - 0.001, BW / 2 + 0.010
        r = RB + 0.003
        a0 = 34.0
        half = [(xb, ZF + 0.004), (xb, ZL - 0.026), (xl, ZL - 0.012), (xl, ZL + 0.036), (xb - 0.022, ZT - 0.002)]
        arc = [(r * math.cos(q), zc + r * math.sin(q)) for q in np.radians(np.linspace(a0, 180 - a0, 6))]
        p = half + arc + [(-x, z) for x, z in half[::-1]]
        g.append(gk.band([(x, y, z) for x, z in p], wy, 0.0045, "yellow", closed=False, wear=0.3, up=(0, 1, 0)))
        # ratchet on one side
        s = 1 if y < 0 else -1
        m = np.array([[0, 0, s, s * (BW / 2 + 0.002)], [s, 0, 0, y], [0, 1, 0, 0.175], [0, 0, 0, 1.0]])
        q = [bevel(box(0.048, 0.090, 0.016, mat="metal"), 0.004, 1).move(0, 0, 0.012), cyl(0.0135, 0.056, 8, mat="chrome").rot("y", 90).move(0, -0.006, 0.026), box(0.052, 0.020, 0.012, 0.003, 1, "metal").move(0, 0.046, 0.026)]
        g.append(join(q).xf(m))
    return join(g)


def control():
    """Servo pulling the lever, for show: the lever is tied anyway."""
    x, y, z = -0.162, 0.060, ZT + 0.050
    g = [gk.servo("plastic", 0, True).move(x, y, z)]
    g.append(box(0.100, 0.190, 0.008, mat="metal").move(x, y, ZT - 0.006))
    g.append(join(flat(rrect(0.130, 0.040), "yellow", 0.0008), gk.words("CH 8: BRRR", "trim", BEBAS, w=0.108, z=0.0014)).xf(gk.side(-1, -x + 0.041, y, z - 0.008)))
    g.append(rod((x + 0.004, y + 0.045, z + 0.076), (-0.012, 0.074, 0.650), 0.0036, 4, "chrome"))
    g.append(gk.cable([(x, y + 0.084, z - 0.030), (x - 0.010, y + 0.125, z - 0.060), (x - 0.020, y + 0.104, ZL - 0.010), (x - 0.010, y + 0.098, 0.120), (x - 0.030, y + 0.116, 0.030)], 0.0060, 5, 2, "rubber"))
    return join(g)


def main():
    gk.reset()
    ice = join(frost((0.0, 0.232, -0.026), 0.026, 4, 5), frost((-0.018, C0 + 0.020, 0.030), 0.018, 9, 3))
    base = join(straps(), organ_box(), control(), tilt(join(bottle(), cone(), ice)))
    c, s = math.cos(rad(TILT)), math.sin(rad(TILT))
    write_nodes("special_freezer", {"base": (base, (0, 0, 0), None)}, folder=k.OUT_GUNS, empties=[("muzzle", (0, PIV[1] + (C1 + 0.03) * c, PIV[2] + (C1 + 0.03) * s), "base")], reach=0.28, ao_gain=0.85)


if __name__ == "__main__":
    main()
