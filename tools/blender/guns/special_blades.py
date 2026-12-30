"""Sand Devil: the ceiling fan from a seaside hotel, upside down, with a saw blade under every paddle.

One node `base` for the rear plate. The paddles stand diagonally so the module stays short on small cars.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402
from sawblade import annulus, disc  # noqa: E402

ZR = 0.555                       # plane of the paddles
RS, YS = 0.168, 0.375            # saw blade, distance of its bolt from the shaft
WORDS = ("MIND", "YOUR", "HEAD", "OFF")


def paddle(i):
    """One arm along +Y, its middle plane at z = 0."""
    o = rounded([(-0.058, 0.150), (0.058, 0.150), (0.076, 0.460), (-0.076, 0.460)], [0.014, 0.014, 0.046, 0.046], 3)
    g = [gk.patina(gk.dice(zplate(o, -0.006, 0.006, 0.0035, mat="wood"), ys=(0.25, 0.35)), 0.0014, 12, i)]
    g.append(disc(RS, 18, 0.0085, "red" if i % 2 else "yellow", True, False, False, 0.02).rot("z", 7 * i).move(0, YS, -0.0125))
    # wrought bracket with three screws
    b = rounded([(-0.026, 0.070), (0.026, 0.070), (0.017, 0.122), (0.050, 0.152), (0.045, 0.196), (0.016, 0.204), (0, 0.236), (-0.016, 0.204), (-0.045, 0.196), (-0.050, 0.152), (-0.017, 0.122)],
                [0.004, 0.004, 0.016, 0.014, 0.010, 0.006, 0.004, 0.006, 0.010, 0.014, 0.016], 1)
    g.append(zplate(b, 0.0055, 0.0125, 0.0025, mat="brass"))
    g += [lathe([(0.0085, 0), (0.0060, 0.004), (0, 0.005)], 6, "chrome", caps=NO, ang=50).move(x, y, 0.0125) for x, y in ((-0.032, 0.176), (0.032, 0.176), (0, 0.214))]
    # through bolt with big washers
    g.append(lathe([(0.034, 0), (0.034, 0.004), (0.031, 0.005), (0.012, 0.005)], 12, "metal", caps=NO, ang=35).move(0, YS, 0.0058))
    g.append(hexbolt(0.0165, None, "metal", False).move(0, YS, 0.0105))
    g.append(gk.nyloc(0.0155, "metal").rot("x", 180).move(0, YS, -0.0175))
    g.append(gk.words(WORDS[i], "white", STENCIL, w=0.116, h=0.052, z=0.0068, thin=0.02).rot("z", 180).move(0, 0.292, 0))
    return join(g).xf(R("y", -9))


def rotor():
    g = [paddle(i).rot("z", 135 - 90 * i) for i in range(4)]
    g.append(lathe([(0.060, -0.018), (0.110, -0.016), (0.114, -0.010), (0.114, 0.004), (0.106, 0.009), (0.080, 0.012)], 24, "brass", caps=NO, ang=40))
    # light kit: used to hang under it, now it is the top
    g.append(lathe([(0.084, 0.010), (0.088, 0.016), (0.088, 0.030), (0.080, 0.038), (0.072, 0.036)], 20, "brass", caps=NO, ang=40))
    g.append(lathe([(0.074, 0.034), (0.086, 0.050), (0.088, 0.066), (0.078, 0.088), (0.056, 0.106), (0.028, 0.116), (0, 0.119)], 18, "white", caps=NO, ang=80, wear=0))
    for i in range(3):
        g.append(place(lathe([(0.0075, 0), (0.0075, 0.010), (0, 0.012)], 6, "brass", caps=NO, ang=50), (0.086 * math.cos(rad(30 + 120 * i)), 0.086 * math.sin(rad(30 + 120 * i)), 0.023), (math.cos(rad(30 + 120 * i)), math.sin(rad(30 + 120 * i)), 0)))
    return join(g).move(0, 0, ZR)


def motor():
    """Fan motor and its down rod, standing on what used to be the ceiling rose."""
    z = ZR - 0.182
    n = 26
    p = [(0.026, z), (0.052, z + 0.003), (0.066, z + 0.016), (0.069, z + 0.034), (0.116, z + 0.058), (0.136, z + 0.072), (0.142, z + 0.080), (0.142, z + 0.090), (0.138, z + 0.094)]
    q = [(0.138, z + 0.126), (0.142, z + 0.130), (0.142, z + 0.140), (0.134, z + 0.150), (0.112, z + 0.158), (0.104, z + 0.164), (0.060, z + 0.166)]
    g = [lathe(p, n, "brass", caps=NO, ang=38), lathe([(0.136, z + 0.093), (0.136, z + 0.127)], n, "trim", caps=NO, wear=0), lathe(q, n, "brass", caps=NO, ang=38)]
    for i in range(13):        # bars of the vent
        g.append(box(0.007, 0.011, 0.036, mat="brass").move(0.1375, 0, z + 0.110).rot("z", 360 / 13 * i))
    g.append(lathe([(0.0215, 0.050), (0.0215, z + 0.004)], 12, "brass", caps=NO, wear=0.4))
    g.append(lathe([(0.086, 0.014), (0.086, 0.022), (0.078, 0.036), (0.048, 0.056), (0.030, 0.062), (0.030, 0.072), (0.021, 0.074)], 20, "brass", caps=NO, ang=45))
    # pull chain, still the only switch that works
    a = np.array((0.118, -0.074, z + 0.066))
    pts = [a + (0.012 * math.sin(i * 0.5), -0.004 * i ** 0.5, -0.0165 * i) for i in range(8)]
    g += [ball(0.0066, 5, 3, "brass").move(*p_) for p_ in pts]
    g.append(lathe([(0, -0.052), (0.013, -0.046), (0.015, -0.034), (0.008, -0.010), (0.004, 0)], 8, "wood", caps=NO, ang=60).move(*(pts[-1] - (0, 0, 0.006))))
    return join(g)


def struts():
    """The rose was never meant to stand on: four bars take the load."""
    g = [gk.square_foot(0.460, 0.400, 0.014, 0.045, 0.0165)]
    zt = ZR - 0.182 + 0.046
    for sx in (-1, 1):
        for sy in (-1, 1):
            p0, p1 = np.array((sx * 0.150, sy * 0.118, 0.030)), np.array((sx * 0.070, sy * 0.058, zt))
            g.append(rod(p0, p1, 0.0125, 8, "metal"))
            g.append(bevel(box(0.046, 0.040, 0.034, mat="metal"), 0.004, 1).move(sx * 0.152, sy * 0.120, 0.029))
            g.append(place(bolt(0.011, 0.009, "metal"), (sx * 0.175, sy * 0.120, 0.031), (sx, 0, 0)))
    g.append(gk.band(gk.ring_y(0.0905, 0, 16)[:, [0, 2, 1]] * (1, 1, 0) + (0, 0, zt), 0.026, 0.007, "metal", True, 0.8, up=(0, 0, 1)))
    # cross tie half way up
    zm = 0.170
    f = (zm - 0.030) / (zt - 0.030)
    x, y = lerp(0.150, 0.070, f), lerp(0.118, 0.058, f)
    g.append(gk.band([(-x, -y, zm), (x, -y, zm), (x, y, zm), (-x, y, zm)], 0.020, 0.006, "metal", True, 0.8, up=(0, 0, 1)))
    return join(g)


def controls():
    """Hotel wall switch on the back and the power that makes it dangerous."""
    g = [box(0.170, 0.008, 0.135, 0.003, 1, "white"), bevel(box(0.120, 0.044, 0.090, mat="plastic"), 0.005, 1).move(0, 0.026, 0)]
    kn = place(gk.knob(0.026, 0.020, 14, "brass", 0.10, 0.1), (-0.046, -0.004, -0.008), (0, -1, 0))
    g += [kn, flat([(-0.003, 0.004), (0.003, 0.004), (0.0015, 0.024), (-0.0015, 0.024)], "trim", 0).rot("z", -124).xf(gk.back(-0.046, -0.0275, -0.008))]
    t = [gk.words("BREEZE", "trim", BEBAS, h=0.019, z=0.0012), gk.words("GALE", "trim", BEBAS, h=0.019, z=0.0012), gk.words("DEVIL", "red", BEBAS, h=0.026, z=0.0012), gk.words("CH 3: ALL YEAR ROUND", "trim", BEBAS, w=0.140, z=0.0012)]
    for q, (x, y) in zip(t, ((0.002, 0.026), (0.002, -0.001), (0.002, -0.031))):
        g.append(q.move(x - q.bounds()[0][0], y, 0).xf(gk.back(0, -0.004, 0)))
    g.append(t[3].xf(gk.back(0, -0.004, 0.052)))
    for x in (-0.074, 0.074):
        g.append(place(lathe([(0.0055, 0), (0.0045, 0.002), (0, 0.002)], 6, "chrome", caps=NO), (x, -0.004, -0.054), (0, -1, 0)))
    g = [join(g).xf(T(0, -0.158, 0.150), R("x", -14))]
    g.append(gk.cable([(0.045, -0.122, 0.200), (0.052, -0.080, 0.250), (0.030, -0.036, 0.300), (0.026, -0.022, 0.360)], 0.0075, 5, 3, "rubber"))
    # battery pack in front, strapped to the struts
    b = [bevel(box(0.250, 0.086, 0.100, mat="plastic"), 0.008, 1), box(0.236, 0.088, 0.060, mat="accent").move(0, 0, 0)]
    for x in (-0.078, 0.078):
        b.append(gk.band([(x, 0.047, -0.052), (x, 0.047, 0.052), (x, -0.047, 0.052), (x, -0.047, -0.052)], 0.022, 0.004, "fabric", True, 0.3, up=(1, 0, 0)))
    b.append(gk.words("LAZARUS 12 V", "trim", ANTON, w=0.118, h=0.046).xf(gk.fore(0, 0.0445, 0)))
    g.append(join(b).move(0, 0.158, 0.068))
    for s, m in ((-1, "red"), (1, "trim")):
        g.append(gk.cable([(s * 0.020, 0.150, 0.118), (s * 0.024, 0.128, 0.190), (s * 0.018, 0.070, 0.270), (s * 0.014, 0.024, 0.350)], 0.0080, 5, 3, m))
    return join(g)


def main():
    gk.reset()
    base = join(struts(), motor(), rotor(), controls())
    write_nodes("special_blades", {"base": (base, (0, 0, 0), None)}, folder=k.OUT_GUNS, empties=[("muzzle", (0, 0.420, ZR), "base")], reach=0.28, ao_gain=0.85)


if __name__ == "__main__":
    main()
