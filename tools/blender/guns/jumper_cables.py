"""Jumper Cables: a car battery, both leads, and a spark gap where the other car would be."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402

ZP = 0.215
AX = 0.215
CY = 0.350                       # pin of the clamps
CX = 0.128
BY0, BY1 = -0.530, -0.075        # battery
BW, BZ0, BZ1 = 0.300, 0.064, 0.372


def croc(col):
    """Crocodile clamp along +Y, pin at the origin, slightly open."""
    g = []
    teeth = []
    for i in range(6):
        y = 0.090 + 0.024 * i
        teeth += [(y, 0.0035), (y + 0.012, 0.0125)]
    jaw = [(-0.030, 0.012), (0.052, 0.012), (0.078, 0.016)] + teeth + [(0.236, 0.002), (0.247, 0.010), (0.243, 0.030), (0.205, 0.052), (0.130, 0.062), (0.050, 0.054), (0.0, 0.050), (-0.055, 0.056), (-0.060, 0.034)]
    up = [xplate(ccw(np.array(jaw)), -0.026, 0.026, 0.0045, mat="copper")]
    st = [((0, -0.022, 0.036), 0.060, 0.040, 3.0), ((0, -0.070, 0.048), 0.064, 0.044, 3.0), ((0, -0.150, 0.068), 0.062, 0.046, 3.0), ((0, -0.222, 0.082), 0.060, 0.044, 3.0), ((0, -0.246, 0.087), 0.054, 0.036, 2.6)]
    up.append(gk.limb(gk.round_ends(st, 0.16, 1), 10, col, ang=50, wear=0.6))
    for i in range(4):       # finger ribs
        y = -0.120 - 0.026 * i
        z = 0.0605 + (y + 0.120) * -0.235 + 0.0235
        up.append(box(0.044, 0.009, 0.007, mat=col).move(0, y, z))
    # cheeks that carry the pin
    for s in (-1, 1):
        up.append(xplate(rounded([(-0.030, 0.046), (0.034, 0.046), (0.016, -0.014), (-0.016, -0.014)], 0.010, 2), s * 0.029 - 0.0025, s * 0.029 + 0.0025, 0, mat="metal"))
    up = join(up).rot("x", 3.2)
    g += [up, up.xf(S(0.92, 1, -1))]
    g.append(rod((-0.040, 0, 0), (0.040, 0, 0), 0.0085, 8, "metal"))
    for s in (-1, 1):
        g.append(place(rivet(0.0145, "metal", 8), (s * 0.036, 0, 0), (s, 0, 0)))
    pts = [(-0.022, -0.075, 0.026)] + [(-0.020 + 0.040 * i / 19, 0.0155 * math.cos(TAU * i / 7 + 1.9), 0.0155 * math.sin(TAU * i / 7 + 1.9)) for i in range(20)] + [(0.022, -0.075, -0.026)]
    g.append(tube(pts, 0.0045, 4, mat="chrome", wear=0.2))
    return join(g)


def battery():
    g = []
    cy, ln = (BY0 + BY1) / 2, BY1 - BY0
    h = BZ1 - BZ0
    g.append(bevel(box(BW, ln, h * 0.78, mat="plastic"), 0.010, 2).move(0, cy, BZ0 + h * 0.39))
    g.append(bevel(box(BW + 0.012, ln + 0.012, h * 0.17, mat="trim"), 0.010, 1).move(0, cy, BZ0 + h * 0.835))
    g.append(bevel(box(BW * 0.60, ln * 0.94, h * 0.09, mat="trim"), 0.008, 1).move(0, cy, BZ0 + h * 0.955))
    for s in (-1, 1):        # moulded ribs and foot rail
        g.append(box(0.010, ln * 0.96, 0.026, 0.003, 1, "plastic").move(s * (BW / 2 + 0.004), cy, BZ0 + 0.016))
        for i in range(2):
            for t in (-1, 1):
                g.append(box(0.010, 0.012, h * 0.66, 0.002, 1, "plastic").move(s * (BW / 2 + 0.003), cy + t * (ln * 0.455 - 0.030 * i), BZ0 + h * 0.40))
        lab = zplate(rounded([(-0.122, -0.066), (0.122, -0.066), (0.122, 0.066), (-0.122, 0.066)], 0.010, 2), 0, 0.0012, 0, mat="red", wear=0.6)
        a = gk.words("LAZARUS", "white", ANTON, w=0.215, h=0.072, z=0.0022).move(0, 0.016, 0)
        b = flat([(-0.122, -0.060), (0.122, -0.060), (0.122, -0.030), (-0.122, -0.030)], "yellow", 0.0020)
        c = gk.words("12 V", "trim", ANTON, h=0.022, z=0.0030).move(0, -0.045, 0)
        g.append(join(lab, a, b, c).xf(gk.side(s, BW / 2 + 0.0006, cy - 0.048, BZ0 + h * 0.40)))
    # posts at the front corners
    for s, c in ((-1, "red"), (1, "trim")):
        x, y, z = s * 0.108, BY1 - 0.062, BZ0 + h * 0.915
        g.append(lathe([(0.034, 0), (0.034, 0.006), (0.026, 0.010), (0.024, 0.040), (0.021, 0.044), (0, 0.044)], 14, "metal", caps=NO, ang=35).move(x, y, z))
        g.append(lathe([(0.040, 0.012), (0.040, 0.032)], 14, "brass", caps=(True, True), ang=35).move(x, y, z))
        for t in (-1, 1):
            g.append(box(0.009, 0.034, 0.020, mat="brass").move(x + t * 0.010, y + 0.046, z + 0.022))
        g.append(rod((x - 0.030, y + 0.050, z + 0.022), (x + 0.030, y + 0.050, z + 0.022), 0.0060, 6, "metal"))
        g.append(place(hexbolt(0.0105, None, "metal", False), (x + s * 0.018, y + 0.050, z + 0.022), (s, 0, 0)))
        # polarity
        b = [flat([(-0.020, -0.0055), (0.020, -0.0055), (0.020, 0.0055), (-0.020, 0.0055)], "white", 0)]
        if s < 0:
            b.append(flat([(-0.0055, -0.020), (0.0055, -0.020), (0.0055, 0.020), (-0.0055, 0.020)], "white", 0.0003))
        g.append(join(b).move(x, y - 0.072, BZ0 + h * 0.921))
    for i in range(3):       # filler caps in front of the coil
        g.append(lathe([(0.018, 0), (0.018, 0.007), (0.014, 0.010), (0, 0.010)], 10, "yellow", caps=NO, ang=35).move((i - 1) * 0.052, BY1 - 0.040, BZ1))
        g.append(box(0.024, 0.005, 0.004, mat="trim").rot("z", 25 * i).move((i - 1) * 0.052, BY1 - 0.040, BZ1 + 0.011))
    return join(g)


def spare():
    """What is left of the leads, coiled on the lid and tied."""
    g = []
    c = np.array((0.0, BY0 + 0.140, BZ1 + 0.013))
    for i, (r, z, m) in enumerate(((0.112, 0.0, "red"), (0.108, 0.026, "trim"), (0.114, 0.051, "red"), (0.105, 0.075, "trim"))):
        a = np.arange(17) * TAU / 17
        q = 1 + 0.035 * np.sin(2 * a + i * 1.3)
        p = np.stack([r * q * np.cos(a) * 1.02, r * q * np.sin(a), z + 0.003 * np.sin(3 * a + i)], 1) + c
        g.append(tube(p, 0.0145, 6, closed=True, mat=m, wear=0.1))
    for a in (20, 200):
        x, y = 0.110 * math.cos(rad(a)), 0.110 * math.sin(rad(a))
        o = np.array(((math.cos(rad(a))), math.sin(rad(a)), 0))
        q = [c + (x, y, 0) + o * dx + (0, 0, dz) for dx, dz in ((-0.020, -0.010), (0.020, -0.010), (0.023, 0.040), (0.018, 0.090), (-0.018, 0.090), (-0.023, 0.040))]
        g.append(gk.ziptie(q, 0.014, 0.004, "white", 0.045, 3))
    return join(g)


def leads():
    g = []
    z = BZ0 + (BZ1 - BZ0) * 0.915 + 0.022
    for s, c in ((-1, "red"), (1, "trim")):
        x, y = s * 0.108, BY1 - 0.062
        end = np.array((s * CX, CY - 0.246, AX + 0.100))
        p = [(x, y + 0.066, z), (x * 1.16, y + 0.112, z + 0.030), (x * 1.34, y + 0.176, z + 0.018), end + (s * 0.010, -0.034, 0.012), end + (0, 0.010, -0.004)]
        g.append(gk.cable(p, 0.0160, 8, 5, c))
        g.append(place(lathe([(0.019, 0), (0.019, 0.026)], 9, "copper", caps=(True, True), ang=35), (x, y + 0.052, z), (0, 1, 0.12)))
    return join(g)


def gap():
    """Two bent prongs and a ceramic spreader."""
    g = []
    for s in (-1, 1):
        p = fillet([(s * CX, CY + 0.110, AX), (s * CX, CY + 0.290, AX), (s * 0.030, CY + 0.400, AX + 0.004), (s * 0.046, CY + 0.456, AX + 0.040)], [0, 0.050, 0.040, 0], 4)
        g.append(tube(p, 0.0115, 8, mat="copper", wear=0.6))
        g.append(ball(0.0225, 10, 7, "brass").move(s * 0.046, CY + 0.458, AX + 0.042))
        g.append(ylathe([(0.0115, CY + 0.262), (0.019, CY + 0.264), (0.019, CY + 0.294), (0.0115, CY + 0.296)], 6, "brass", ang=30).move(s * CX, 0, AX))
    prof = [(0.0, -0.112), (0.017, -0.112), (0.017, -0.090)]
    for i in range(4):
        x = -0.060 + 0.040 * i
        prof += [(0.013, x - 0.011), (0.025, x - 0.004), (0.025, x + 0.004), (0.013, x + 0.011)]
    prof += [(0.017, 0.090), (0.017, 0.112), (0.0, 0.112)]
    g.append(ylathe(prof, 9, "white", ang=45, wear=0.3).rot("z", 90).move(0, CY + 0.280, AX))
    return join(g)


def rig():
    g = [tongue(0.054, 0.072, 0.058)]
    g.append(zplate(rounded([(-0.172, BY0 - 0.012), (0.172, BY0 - 0.012), (0.172, 0.150), (-0.172, 0.150)], 0.018, 2), 0.052, 0.063, 0.003, mat="metal"))
    # turned-up lip round the battery
    g.append(box(0.330, 0.008, 0.034, 0.002, 1, "metal").move(0, BY0 - 0.010, 0.078))
    # planks under the clamps
    for i, s in enumerate((-1, 1)):
        g.append(gk.patina(box(0.074, 0.440, 0.040, 0.004, 1, "wood"), 0.002, 8, i).move(s * CX, 0.160, 0.084))
        for y in (-0.020, 0.110):
            g.append(hexbolt(0.0125, None, "metal", True).move(s * CX, y, 0.104))
        # clamps lashed down
        q = [(s * CX + dx, 0.215, z) for dx, z in ((-0.040, 0.060), (0.040, 0.060), (0.042, 0.110), (0.036, 0.164), (-0.036, 0.164), (-0.042, 0.110))]
        g.append(gk.ziptie(q, 0.017, 0.0045, "yellow", 0.055, 3 if s > 0 else 4))
        q = [np.array([(s * CX + dx, y, z) for dx, z in ((0.041, 0.066), (0.041, 0.100), (0.036, 0.156), (0.0, 0.160), (-0.036, 0.156), (-0.041, 0.100), (-0.041, 0.066), (0.0, 0.0615))]) for y in (0.145, 0.166, 0.188)]
        g.append(gk.tape(q, 0.0022, "fabric", seed=3 + i, skew=0.004))
    g.append(box(0.330, 0.050, 0.012, 0.002, 1, "metal").move(0, 0.330, 0.058))
    for s in (-1, 1):
        g.append(place(hexbolt(0.0125, None, "metal", False), (s * CX, 0.330, 0.052), (0, 0, -1)))
    # battery hold-down
    y = BY1 - 0.128
    z = BZ1 + 0.004
    g.append(gk.band(fillet([(-0.176, y, z - 0.010), (-0.150, y, z + 0.004), (0.150, y, z + 0.004), (0.176, y, z - 0.010)], 0.02, 2), 0.030, 0.007, "metal", False, up=(0, 1, 0)))
    for s in (-1, 1):
        g.append(rod((s * 0.166, y, 0.040), (s * 0.166, y, z + 0.034), 0.0065, 6, "metal"))
        g.append(gk.wingnut(0.0150, "metal").rot("z", 20 * s + 80).move(s * 0.166, y, z + 0.000))
        g.append(place(gk.nyloc(0.0120), (s * 0.166, y, 0.052), (0, 0, -1)))
    return join(g)


def main():
    gk.reset()
    parts = [croc("red").move(-CX, CY, AX), croc("trim").move(CX, CY, AX), battery(), spare(), leads(), gap(), rig()]
    barrel = join(parts).move(0, 0, ZP)
    write_gun("jumper_cables", pintle(ZP, 0.115, inner=0.078), barrel, (0, 0, ZP), (0, CY + 0.440, ZP + AX + 0.020))


if __name__ == "__main__":
    main()
