"""Ground Rules: a workshop press with a work boot where the ram should be. The previous owner is still in it.

One node `base` for the rear plate. The boot stands across the car, so its side is what the driver sees.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402
import boot as bt  # noqa: E402

X0 = -0.085                       # axis of the ram
ANVIL = 0.074
ZB = ANVIL + 0.060                # underside of the raised boot
Z1, Z2 = 0.690, 0.790             # crosshead
PX = 0.300                        # middle of the uprights
YP = 0.062                        # half the distance between front and rear bars


def stripes(w, h, n, lean=1.0):
    """Hazard tape, flat on XY, centred."""
    g = [flat(rrect(w, h), "yellow", 0.0006)]
    p = w / n
    for i in range(n):
        x = -w / 2 + p * i
        q = np.array([(x, -h / 2), (x + p * 0.5, -h / 2), (x + p * 0.5 + h * lean, h / 2), (x + h * lean, h / 2)])
        q[:, 0] = np.clip(q[:, 0], -w / 2, w / 2)
        if np.ptp(q[:, 0]) > 0.004:
            g.append(flat(q, "trim", 0.0012))
    return join(g)


def frame():
    g = [gk.square_foot(0.560, 0.420, 0.016, 0.040, 0.0165)]
    # anvil
    g.append(gk.patina(bevel(box(0.500, 0.230, ANVIL - 0.016, mat="metal"), 0.007, 1), 0.0016, 14, 3).move(0, 0, 0.016 + (ANVIL - 0.016) / 2))
    for m in (gk.back(0, -0.1155, 0.048), gk.fore(0, 0.1155, 0.048)):
        g.append(stripes(0.470, 0.040, 9).xf(m))
    # uprights: two bars each, drilled for the pins
    holes = [circle(0.0125, 6) + (0, z) for z in np.linspace(0.200, 0.620, 6)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            o = rounded([(-0.026, 0.016), (0.026, 0.016), (0.026, Z2 - 0.004), (-0.026, Z2 - 0.004)], 0.006, 1)
            g.append(yplate(o, sy * YP - 0.005, sy * YP + 0.005, 0.002, holes, mat="red").move(sx * PX, 0, 0))
            for z in (Z1 + 0.026, Z2 - 0.026):
                g.append(place(hexbolt(0.0125, None, "metal"), (sx * PX, sy * (YP + 0.017), z), (0, sy, 0)))
            # welded gussets at the foot
            g.append(yplate([(0.026, 0.016), (0.092, 0.016), (0.026, 0.110)], sy * YP - 0.004, sy * YP + 0.004, 0.001, mat="red").scale(-sx, 1, 1).move(sx * PX, 0, 0) if sx > 0 else
                     yplate([(0.026, 0.016), (0.092, 0.016), (0.026, 0.110)], sy * YP - 0.004, sy * YP + 0.004, 0.001, mat="red").move(sx * PX, 0, 0))
        for z in (0.110, 0.400):
            g.append(box(0.040, 2 * YP - 0.010, 0.030, mat="red").move(sx * PX, 0, z))
        # spare pin through one of the holes
        if sx > 0:
            g.append(rod((sx * PX, -YP - 0.034, 0.284), (sx * PX, YP + 0.020, 0.284), 0.0115, 8, "chrome"))
            g.append(tube([(sx * PX, -YP - 0.030, 0.284), (sx * PX + 0.004, -YP - 0.046, 0.292), (sx * PX + 0.012, -YP - 0.046, 0.316), (sx * PX - 0.012, -YP - 0.046, 0.316), (sx * PX - 0.004, -YP - 0.046, 0.292), (sx * PX, -YP - 0.030, 0.284)], 0.0032, 4, mat="metal"))
    # crosshead
    for sy in (-1, 1):
        g.append(yplate(rounded([(-PX - 0.036, Z1), (PX + 0.036, Z1), (PX + 0.036, Z2), (-PX - 0.036, Z2)], 0.008, 1), sy * (YP + 0.005), sy * (YP + 0.005) + sy * 0.012, 0.003, mat="red") if sy > 0 else
                 yplate(rounded([(-PX - 0.036, Z1), (PX + 0.036, Z1), (PX + 0.036, Z2), (-PX - 0.036, Z2)], 0.008, 1), -YP - 0.017, -YP - 0.005, 0.003, mat="red"))
    for x in (X0 - 0.096, X0 + 0.096, 0.170):
        g.append(box(0.012, 2 * YP + 0.010, 0.074, mat="metal").move(x, 0, (Z1 + Z2) / 2))
    g.append(box(0.180, 2 * YP + 0.006, 0.012, mat="metal").move(X0, 0, Z1 + 0.006))
    return join(g)


def jack():
    """Bottle jack hung upside down through the crosshead."""
    n = 16
    z0, z1 = Z1 - 0.040, 0.930
    g = [lathe([(0.030, z0 - 0.004), (0.036, z0), (0.047, z0 + 0.008), (0.050, z0 + 0.020), (0.050, z1 - 0.050), (0.054, z1 - 0.046), (0.054, z1 - 0.030)], n, "yellow", caps=NO, ang=40),
         lathe([(0.056, z1 - 0.034), (0.062, z1 - 0.030), (0.062, z1 - 0.008), (0.056, z1), (0.022, z1), (0.020, z1 - 0.003), (0, z1 - 0.003)], n, "metal", caps=NO, ang=40)]
    g.append(lathe([(0.027, z0 - 0.090), (0.027, z0)], 14, "chrome", caps=NO, wear=0.2))
    # pump socket with the wrong handle in it
    g.append(bevel(box(0.050, 0.046, 0.036, mat="yellow"), 0.006, 1).move(0.066, 0, z1 - 0.070))
    g.append(rod((0.078, 0, z1 - 0.064), (0.186, 0, z1 - 0.018), 0.0095, 8, "metal"))
    g.append(gk.limb(gk.round_ends([((0.176, 0, z1 - 0.022), 0.026, 0.026, 2), ((0.262, 0, z1 + 0.014), 0.030, 0.030, 2)], 0.3, 1), 8, "wood", up=(0, 1, 0), ang=70))
    g.append(gk.wrap_z(gk.words("20 TON", "trim", ANTON, w=0.062).move(0, 0, 0.0008), 0.050, 0.012, 180).move(0, 0, 0.836))
    g.append(gk.wrap_z(gk.words("20 TON", "trim", ANTON, w=0.062).move(0, 0, 0.0008), 0.050, 0.012, 0).move(0, 0, 0.836))
    return join(g).move(X0, 0, 0)


def leg():
    """Ram, two hose clips, and the reason they are needed."""
    zc = Z1 - 0.118
    g = [lathe([(0.030, zc - 0.034), (0.034, zc - 0.030), (0.034, zc + 0.024), (0.028, zc + 0.030)], 14, "metal", caps=NO, ang=40)]
    top = ZB + bt.TOP
    st = [((0, 0, top - 0.010), 0.040, 0.036, 2.2), ((0.002, 0, top + 0.036), 0.036, 0.033, 2.2), ((0.002, 0, zc - 0.078), 0.040, 0.036, 2.1), ((0.001, 0, zc - 0.054), 0.060, 0.050, 2.0), ((0, 0, zc - 0.036), 0.064, 0.054, 2.0), ((0, 0, zc - 0.028), 0.054, 0.046, 2.0)]
    g.append(gk.limb(st, 10, "bone", up=(1, 0, 0), ang=80, wear=0.6))
    # the thin one next to it
    g.append(tube([(-0.022, 0.004, top - 0.010), (-0.0345, 0.006, top + 0.030), (-0.034, 0.005, zc - 0.076), (-0.027, 0.003, zc - 0.046)], 0.0085, 6, mat="bone", wear=0.4))
    for z in (zc - 0.016, zc + 0.014):
        g.append(gk.hoseclamp(0.0355, 0.014, "chrome", 90, 12).rot("x", 90).rot("z", 200 if z < zc else 150).move(0, 0, z))
    # yoke and return springs
    zy = zc + 0.036
    g.append(zplate(rounded([(-0.104, -0.017), (0.104, -0.017), (0.104, 0.017), (-0.104, 0.017)], 0.015, 2), zy, zy + 0.010, 0.002, mat="metal"))
    for s in (-1, 1):
        g.append(k.helix((s * 0.086, 0, zy + 0.016), (s * 0.086, 0, Z1 - 0.010), 0.0155, 0.0038, 5.0, 7, 3, "chrome"))
        g.append(place(bolt(0.0095, 0.008, "metal"), (s * 0.086, 0, zy + 0.010), (0, 0, 1)))
    return join(g).move(X0, 0, 0)


def rules():
    """Swimming-bath notice on the crosshead."""
    zm = (Z1 + Z2) / 2
    g = [zplate(rrect(0.440, 0.128, 0.010, 2), 0, 0.006, 0.002, mat="white"), gk.words("GROUND RULES", "red", ANTON, w=0.330, h=0.050, z=0.0070).move(0, 0.024, 0),
         gk.words("1. SIT DOWN.   2. STAY DOWN.", "trim", BEBAS, w=0.390, z=0.0070).move(0, -0.034, 0)]
    g += [lathe([(0.0085, 0.006), (0.0070, 0.010), (0, 0.011)], 6, "chrome", caps=NO, ang=50).move(x, y, 0) for x in (-0.206, 0.206) for y in (-0.050, 0.050)]
    s = join(g)
    return join(s.xf(gk.back(0.030, -YP - 0.017, zm)), s.xf(gk.fore(0.030, YP + 0.017, zm)))


def control():
    """The servo that opens the valve, with its receiver, on top of the crosshead."""
    g = [box(0.150, 0.110, 0.008, mat="metal").move(0.190, 0, Z2 + 0.002), gk.servo("plastic", 20, True).rot("z", 90).move(0.196, -0.012, Z2 + 0.060)]
    g.append(join(flat(rrect(0.120, 0.034), "yellow", 0.0008), gk.words("CH 7: SIT", "trim", BEBAS, w=0.096, h=0.028, z=0.0014)).xf(gk.back(0.196, -0.053, Z2 + 0.042)))
    g.append(gk.cable([(0.270, 0.010, Z2 + 0.040), (0.318, 0.020, Z2 + 0.020), (0.338, 0.020, 0.700), (0.336, 0.010, 0.420), (0.334, 0.030, 0.140), (0.300, 0.110, 0.030), (0.220, 0.168, 0.026)], 0.0070, 5, 2, "rubber"))
    for z in (0.560, 0.250):
        g.append(gk.ziptie([(PX - 0.030, YP - 0.008, z), (PX + 0.044, YP - 0.052, z), (PX + 0.044, YP - 0.020, z), (PX + 0.028, YP + 0.008, z), (PX - 0.030, YP + 0.008, z)], 0.011, 0.0035, "trim", 0.035, 3))
    return join(g)


def flat_can():
    """Somebody tested it."""
    n = 14
    p = []
    rnd = random.Random(2)
    for i in range(n):
        a = TAU * i / n
        r = 0.050 * (1 + 0.16 * math.sin(3 * a) + rnd.uniform(-0.08, 0.08))
        p.append((r * math.cos(a) * 1.25, r * math.sin(a)))
    g = [zplate(p, 0, 0.0075, 0.002, mat="red"), lathe([(0.031, 0.007), (0.033, 0.011), (0.029, 0.012), (0.027, 0.009), (0, 0.009)], 12, "chrome", caps=NO, ang=40).move(0.010, 0.004, 0)]
    return join(g).move(0.165, -0.060, ANVIL)


def main():
    gk.reset()
    b = bt.boot(1760).move(-bt.SHAFT[0], 0, 0).rot("y", -3.5).move(X0, 0, ZB + 0.004)
    base = join(frame(), jack(), leg(), rules(), control(), flat_can(), b)
    write_nodes("special_stomper", {"base": (base, (0, 0, 0), None)}, folder=k.OUT_GUNS, empties=[("muzzle", (0, 0.200, ANVIL + 0.050), "base")], reach=0.28, ao_gain=0.85)


if __name__ == "__main__":
    main()
