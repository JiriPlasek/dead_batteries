"""Saw Launcher: a circular saw on its side with the lower guard gone and five spare blades queueing behind it."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402
from sawblade import annulus, arc_lathe, disc, ring  # noqa: E402

ZP = 0.215
AX = 0.165                  # height of the blade above the pivot
FY, MY = 0.385, -0.345      # spindle of the live blade, spindle of the magazine
R = 0.345


def saw():
    """Blade, guard and motor. Origin at the arbor, axis up."""
    g = [disc(R, 20, 0.011, "yellow", True, True).rot("z", 7)]
    # upper guard: covers the rear, cut off square at the front
    prof = [(0.080, 0.052), (R * 0.99, 0.052), (R * 1.055, 0.046), (R * 1.090, 0.030), (R * 1.090, -0.030), (R * 1.055, -0.040), (R * 0.93, -0.042)]
    sh = arc_lathe(prof, 176, 364, 22, "red", 40)
    g.append(thicken(gk.outward(sh, (0, 0, 0), (0, 0, 1)), 0.007))
    for a in (178.5, 361.5):   # rolled edges at the cut
        q = [(r * math.cos(rad(a)), r * math.sin(rad(a)), z) for r, z in prof[1:]]
        g.append(tube(q, 0.0065, 5, mat="metal"))
    # painted arrow and pinch-point sign
    g.append(annulus(R * 0.76, R * 0.84, 0.0535, 8, "white", 1, -1, 194, 218))
    a = rad(194)
    c, d = np.array((math.cos(a), math.sin(a))), np.array((math.sin(a), -math.cos(a)))
    g.append(flat([c * R * 0.70, c * R * 0.90, c * R * 0.80 + d * 0.062], "white", 0.0535))
    tri = [np.array((math.cos(rad(q)), math.sin(rad(q)))) for q in (90, 210, 330)]
    at = np.array((0.215, -0.120))
    g.append(flat([at + q * 0.068 for q in tri], "trim", 0.0535))
    g.append(flat([at + q * 0.053 for q in tri], "yellow", 0.0542))
    g.append(flat([at + (-0.006, 0.026), at + (0.006, 0.026), at + (0.0035, -0.004), at + (-0.0035, -0.004)][::-1], "trim", 0.0548))
    g.append(flat(circle(0.0055, 6) + at + (0, -0.014), "trim", 0.0548))
    # gearbox
    g.append(lathe([(0.150, 0.050), (0.150, 0.064), (0.142, 0.072), (0.118, 0.078), (0.112, 0.118), (0.106, 0.124), (0.090, 0.124)], 20, "metal", caps=NO, ang=35))
    for i in range(6):
        a = 30 + 60 * i
        g.append(bolt(0.0125, 0.008, "metal").move(0.133 * math.cos(rad(a)), 0.133 * math.sin(rad(a)), 0.073))
    for i in range(10):
        g.append(box(0.030, 0.007, 0.038, mat="metal").move(0.124, 0, 0.096).rot("z", 36 * i + 18))
    # motor housing
    g.append(lathe([(0.098, 0.122), (0.104, 0.128), (0.104, 0.262), (0.100, 0.268)], 22, "red", caps=NO, ang=35))
    g.append(lathe([(0.100, 0.266), (0.107, 0.268), (0.107, 0.306), (0.098, 0.326), (0.070, 0.338), (0.0, 0.340)], 22, "plastic", caps=NO, ang=35))
    for i in range(12):
        g.append(box(0.006, 0.010, 0.030, mat="trim").move(0.1065, 0, 0.287).rot("z", 30 * i + 15))
    for i in range(7):
        w = 0.070 * math.sqrt(1 - ((i - 3) / 3.6) ** 2)
        g.append(flat([(-w, -0.0035), (w, -0.0035), (w, 0.0035), (-w, 0.0035)], "trim", 0.3405).move(0, (i - 3) * 0.017, 0))
    for s in (-1, 1):
        g.append(place(lathe([(0.019, 0), (0.019, 0.006), (0.015, 0.009), (0, 0.009)], 10, "trim", caps=NO, ang=35), (0, s * 0.103, 0.215), (0, s, 0)))
        t = fit(gk.text("LEFTY", 1.0, 0.001, "white", 1, 0.0, "CENTER", ANTON).filter(lambda c_, n: n[2] > 0.5), w=0.150, h=0.080).wear(-1)
        t.v[:, 2] = 0.0009
        g.append(gk.wrap_z(t, 0.104, 0.024, -90 * s).move(0, 0, 0.196))
    # nose: outer flange and bolt under the blade
    g.append(lathe([(0.0, -0.040), (0.016, -0.040), (0.018, -0.030), (0.018, -0.018), (0.058, -0.016), (0.062, -0.012), (0.062, -0.005)], 14, "metal", caps=NO, ang=35))
    return join(g)


def handle():
    """D-handle behind the motor. y measured from the arbor."""
    out = rounded([(-0.070, 0.056), (-0.310, 0.056), (-0.405, 0.170), (-0.412, 0.262), (-0.330, 0.306), (-0.070, 0.262)], [0.004, 0.045, 0.040, 0.050, 0.050, 0.004], 3)
    hole = rounded([(-0.128, 0.102), (-0.128, 0.208), (-0.318, 0.242), (-0.352, 0.220), (-0.346, 0.182), (-0.284, 0.102)], [0.018, 0.022, 0.030, 0.016, 0.030, 0.030], 2)
    g = [gk.shell(out, 0.060, 0.013, 2, "red", 1.0, [hole])]
    # rubber over the grip
    st = [((0, -0.150, 0.2395), 0.066, 0.056, 3), ((0, -0.200, 0.2500), 0.069, 0.058, 3), ((0, -0.270, 0.2625), 0.068, 0.058, 3), ((0, -0.330, 0.2700), 0.066, 0.060, 3)]
    g.append(gk.limb(gk.round_ends(st, 0.12, 1), 12, "rubber", ang=50))
    g.append(gk.shell(rounded([(-0.150, 0.216), (-0.206, 0.226), (-0.198, 0.196), (-0.176, 0.186), (-0.160, 0.196)], 0.008, 2), 0.026, 0.005, 1, "yellow"))
    for y, z in ((-0.105, 0.080), (-0.250, 0.080), (-0.378, 0.205), (-0.105, 0.236)):
        for s in (-1, 1):
            g.append(place(bolt(0.008, 0.003, "metal"), (s * 0.0302, y, z), (s, 0, 0)))
    # cord with strain relief
    g.append(gk.limb([((0, -0.405, 0.235), 0.034, 0.034, 2), ((0, -0.440, 0.232), 0.026, 0.026, 2), ((0, -0.468, 0.226), 0.020, 0.020, 2)], 8, "rubber", ang=50))
    return join(g)


def magazine():
    """Five blades on a spindle, pushed down by a spring under a wing nut."""
    g = []
    rnd = random.Random(8)
    for i in range(4):
        g.append(ring(R, 20, 0.011).rot("z", rnd.uniform(0, 18)).move(rnd.uniform(-1, 1) * 0.004, rnd.uniform(-1, 1) * 0.004, 0.027 * i))
    for i in range(4):   # paper between the blades
        g.append(lathe([(R * 0.70, -0.0075), (R * 0.70, 0.0075)], 20, "paper", caps=NO, wear=0.2).move(0, 0, 0.0135 + 0.027 * i))
    zt = 0.108
    g.append(disc(R, 20, 0.011, "red", False, False).rot("z", 4).move(0, 0, zt))
    for s in (0, 180):
        t = fit(gk.text("SPARE" if s else "FINGERS", 1.0, 0.001, "white", 1, 0.0, "CENTER", ANTON).filter(lambda c, n: n[2] > 0.5), w=0.150 if not s else 0.120, h=0.060).wear(-1)
        t.v[:, 2] = 0
        # bend the word round the ring
        rr = R * 0.445
        a = PI / 2 - t.v[:, 0] / (rr + 0.03)
        q = rr + 0.012 + t.v[:, 1]
        t.v = np.stack([q * np.cos(a), q * np.sin(a), np.full(len(a), zt + 0.0072)], 1)
        g.append(t.rot("z", 180 if not s else 0))
    g.append(rod((0, 0, -0.075), (0, 0, 0.292), 0.0135, 8, "metal"))
    g.append(lathe([(0.072, zt + 0.006), (0.072, zt + 0.014), (0.030, zt + 0.018), (0.014, zt + 0.018)], 16, "metal", caps=NO, ang=30))
    g.append(gk.spring((0, 0, zt + 0.018), (0, 0, zt + 0.120), 0.030, 0.0055, 4, 10, 5, "chrome"))
    g.append(lathe([(0.0, zt + 0.120), (0.050, zt + 0.120), (0.050, zt + 0.127), (0.0, zt + 0.127)], 14, "metal", caps=NO, ang=30))
    g.append(gk.wingnut(0.028, "brass").rot("z", 28).move(0, 0, zt + 0.127))
    g.append(lathe([(0.150, -0.030), (0.150, -0.018), (0.060, -0.016), (0.060, -0.006)], 18, "metal", caps=(True, False), ang=30))
    # corner posts with rubber sleeves
    for a in (215, 325):
        x, y = (R + 0.022) * math.cos(rad(a)), (R + 0.022) * math.sin(rad(a))
        g.append(rod((x, y, -0.072), (x, y, 0.158), 0.0095, 7, "metal"))
        g.append(lathe([(0.017, 0.010), (0.017, 0.138), (0.012, 0.144)], 8, "rubber", caps=(True, True), ang=40).move(x, y, 0))
        g.append(place(gk.nyloc(0.0165), (x, y, 0.146), (0, 0, 1)))
    return join(g)


def chassis():
    """Two slotted steel angles carry everything."""
    g = [tongue(AX - 0.072, 0.072, 0.058)]
    z = AX - 0.066
    for s in (-1, 1):
        o = [(s * 0.165, z), (s * 0.115, z), (s * 0.115, z + 0.0065), (s * 0.1585, z + 0.0065), (s * 0.1585, z + 0.042), (s * 0.165, z + 0.042)]
        g.append(yplate(ccw(np.array(o)), MY - 0.300, FY + 0.020, 0, mat="metal"))
        for i in range(9):
            y = MY - 0.255 + 0.112 * i
            c = np.array([(0.010 * math.cos(q) + (0.012 if math.cos(q) > 0 else -0.012), 0.0055 * math.sin(q)) for q in np.linspace(0, TAU, 9)[:-1] + 0.2])
            g.append(flat(c, "trim", 0.0008).rot("z", 90).rot("y", 90 * s).move(s * 0.165, y, z + 0.024))
    for y, w in ((MY, 0.060), (0.0, 0.110), (FY - 0.080, 0.050)):
        g.append(box(0.300, w, 0.010, 0.002, 1, "metal").move(0, y, z - 0.005))
        for s in (-1, 1):
            g.append(place(bolt(0.0125, 0.008, "metal"), (s * 0.137, y, z - 0.010), (0, 0, -1)))
    # outriggers for the corner posts
    x = (R + 0.022) * math.cos(rad(325))
    y = MY + (R + 0.022) * math.sin(rad(325))
    g.append(box(2 * x + 0.040, 0.034, 0.010, 0.002, 1, "metal").move(0, y, z - 0.005))
    # stand-offs up to the guard
    for s in (-1, 1):
        for yy in (FY - 0.180, FY - 0.020):
            g.append(box(0.024, 0.030, 0.034, mat="metal").move(s * 0.140, yy, z + 0.020))
    return join(g)


def controls():
    """Servo on the trigger, battery on the flank, and the leads between."""
    g = []
    zt = AX + 0.052
    g.append(gk.servo("plastic", 62).scale(0.86, 0.86, 0.86).move(0.108, 0.150, zt + 0.046))
    g.append(rod((0.108 - 0.072, 0.150 + 0.039 + 0.038, zt + 0.112), (0.006, FY - 0.178, AX + 0.198), 0.0050, 5, "chrome"))
    for y in (0.108, 0.186):
        q = [(0.066, zt + 0.002), (0.066, zt + 0.092), (0.150, zt + 0.092), (0.150, zt + 0.002)]
        g.append(gk.band(fillet([(a, y, b) for a, b in q], 0.006, 1), 0.014, 0.0035, "yellow", False, 0.1, up=(0, 1, 0)))
    # drill battery on the other side
    b = [bevel(box(0.085, 0.150, 0.070, mat="plastic"), 0.010, 1), bevel(box(0.088, 0.110, 0.030, mat="yellow"), 0.006, 1).move(0, 0, 0.004), box(0.060, 0.130, 0.020, 0.004, 1, "trim").move(0, 0, 0.042)]
    for i in range(4):
        b.append(box(0.0045, 0.0085, 0.010, mat="glow" if i < 3 else "trim").move(-0.0440, -0.026 + 0.017 * i, 0.004))
    g.append(join(b).move(-0.118, 0.145, zt + 0.037))
    g.append(gk.band(fillet([(-0.164, 0.145, zt), (-0.164, 0.145, zt + 0.092), (-0.070, 0.145, zt + 0.092), (-0.070, 0.145, zt)], 0.010, 1), 0.026, 0.0035, "fabric", False, 0.4, up=(0, 1, 0)))
    # cord round to the battery
    g.append(gk.cable([(0, FY - 0.468, AX + 0.226), (-0.012, FY - 0.505, AX + 0.214), (-0.055, FY - 0.500, AX + 0.180), (-0.105, FY - 0.420, AX + 0.150), (-0.124, FY - 0.345, AX + 0.112), (-0.122, FY - 0.312, AX + 0.098)], 0.0100, 6, 4, "rubber"))
    g.append(gk.cable([(0.108, 0.075, zt + 0.030), (0.100, 0.050, zt + 0.026), (0.040, 0.030, zt + 0.030), (-0.070, 0.036, zt + 0.026), (-0.108, 0.072, zt + 0.030)], 0.0060, 5, 3, "red"))
    return join(g)


def main():
    gk.reset()
    parts = [saw().move(0, FY, AX), handle().move(0, FY, AX), magazine().move(0, MY, AX), chassis(), controls()]
    barrel = join(parts).move(0, 0, ZP)
    write_gun("saw_launcher", pintle(ZP, 0.115, inner=0.078), barrel, (0, 0, ZP), (0, FY + R - 0.02, ZP + AX))


if __name__ == "__main__":
    main()
