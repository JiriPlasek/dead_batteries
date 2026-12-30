"""Soldering Beam: grandad's iron, a mains transformer and a coil it was never meant to have."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402

ZP = 0.215
AX = 0.325          # axis of the iron above the pivot
TZ = 0.052          # underside of the tray


def iron():
    """Turned handle, ferrule, vented tube, copper bit. Along Y."""
    n = 18
    g = [ylathe([(0.0, -0.410), (0.024, -0.410), (0.040, -0.400), (0.050, -0.375), (0.053, -0.330), (0.050, -0.270), (0.045, -0.215), (0.046, -0.165), (0.054, -0.120), (0.060, -0.090), (0.058, -0.068), (0.050, -0.058)], n, "wood", ang=60, wear=0.8)]
    for y in (-0.350, -0.338):
        g.append(ylathe([(0.0535, y - 0.0025), (0.0545, y), (0.0530, y + 0.0025)], n, "trim", ang=60, wear=0))
    # ferrule and heat shield
    g.append(ylathe([(0.050, -0.060), (0.054, -0.058), (0.054, -0.020), (0.050, -0.012), (0.044, -0.008)], n, "brass", ang=35))
    g.append(ylathe([(0.044, -0.010), (0.092, -0.004), (0.096, 0.000), (0.092, 0.004), (0.040, 0.002)], n, "metal", ang=35))
    # tube with vent holes
    g.append(ylathe([(0.038, 0.000), (0.038, 0.420), (0.045, 0.424), (0.045, 0.468), (0.040, 0.474), (0.027, 0.474)], n, "metal", ang=35))
    for j in range(3):
        for i in range(6):
            p = np.array([(0.0085 * math.cos(q), 0.016 * math.sin(q)) for q in np.arange(8) * TAU / 8])
            g.append(gk.wrap_y(flat(p, "trim", 0.0008), 0.038, None, 60 * i + 30 * (j % 2)).move(0, 0.050 + 0.046 * j, 0))
    for a in (90, 200, 320):
        g.append(place(gk.lathe([(0.009, 0), (0.009, 0.012), (0.005, 0.012), (0.0, 0.007)], 7, "chrome", caps=NO, ang=35), (0.044 * math.cos(rad(a)), 0.446, 0.044 * math.sin(rad(a))), (math.cos(rad(a)), 0, math.sin(rad(a)))))
    # bit: round shank forged down to a wedge
    sec = []
    for y, w, h, e in ((0.470, 0.056, 0.056, 2.0), (0.640, 0.056, 0.056, 2.0), (0.672, 0.056, 0.052, 2.4), (0.764, 0.046, 0.017, 4.0)):
        q = gk.sup(w, h, e, 14, PI / 14)
        sec.append(np.c_[q[:, 0], np.full(14, y), q[:, 1]])
    g.append(loft(sec, caps=(True, True), mat="copper", ang=40))
    sec = []
    for y, w, h, e in ((0.757, 0.0480, 0.0215, 4.0), (0.768, 0.0468, 0.0180, 4.0), (0.786, 0.0430, 0.0080, 4.0)):
        q = gk.sup(w, h, e, 14, PI / 14)
        sec.append(np.c_[q[:, 0], np.full(14, y), q[:, 1]])
    g.append(loft(sec, caps=(True, True), mat="glow", ang=50, wear=0))
    # cord grommet
    g.append(ylathe([(0.013, -0.470), (0.016, -0.466), (0.016, -0.452), (0.013, -0.450), (0.018, -0.446), (0.018, -0.432), (0.015, -0.430), (0.021, -0.426), (0.021, -0.408)], 10, "rubber", ang=35))
    return join(g).move(0, 0, AX)


def coil(i0, i1):
    """Work coil of copper pipe round the bit, both ends led back to the insulators."""
    r, t = 0.080, 5
    a, b = np.array(i0), np.array(i1)
    p = [a, a + (0.002, 0.012, 0.030), (0.088, 0.190, AX - 0.046), (0.088, 0.330, AX - 0.018), (0.084, 0.440, AX - 0.004)]
    m = 13 * t
    for i in range(1, m + 7):
        q = TAU * i / 13
        p.append((r * math.cos(q), 0.468 + 0.200 * i / (m + 6), AX + r * math.sin(q)))
    p += [(-0.094, 0.688, AX - 0.010), (-0.112, 0.670, AX - 0.018), (-0.112, 0.560, AX - 0.020), (-0.108, 0.420, AX - 0.024), (-0.098, 0.190, AX - 0.050), b + (-0.002, 0.012, 0.030), b]
    g = [tube(p, 0.0115, 7, mat="copper", wear=0.5)]
    # compression fittings on the leads
    for s, y in ((1, 0.300), (-1, 0.300)):
        x = s * (0.0868 if s > 0 else 0.1000)
        z = AX - 0.017 if s > 0 else AX - 0.030
        g.append(ylathe([(0.015, y - 0.030), (0.021, y - 0.028), (0.021, y - 0.012), (0.015, y - 0.010), (0.015, y + 0.010), (0.021, y + 0.012), (0.021, y + 0.028), (0.015, y + 0.030)], 6, "brass", ang=30).move(x, 0, z))
    # ceramic spider that keeps the coil off the bit
    g.append(ylathe([(0.027, 0.500), (0.040, 0.500), (0.040, 0.520), (0.027, 0.520)], 12, "white", ang=35).move(0, 0, AX))
    for q in (90, 210, 330):
        c, s = math.cos(rad(q)), math.sin(rad(q))
        g.append(rod((0.038 * c, 0.510, AX + 0.038 * s), (0.088 * c, 0.510, AX + 0.088 * s), 0.0085, 6, "white"))
    return join(g)


def transformer():
    """E-I core on its feet, winding taped yellow, two insulators on top."""
    cy, z0 = -0.105, TZ + 0.012
    W, H, D = 0.250, 0.190, 0.112                     # along Y, Z, X
    g = []
    n = 9
    for i in range(n):
        x = -D / 2 + D * (i + 0.5) / n
        q = 0.0 if i % 2 else 0.0022
        g.append(box(D / n * 0.80, W - q * 2, H - q * 2, mat="metal").move(x, cy, z0 + 0.012 + H / 2))
    g.append(box(D * 0.96, W - 0.010, H - 0.010, mat="trim").move(0, cy, z0 + 0.012 + H / 2))
    zc = z0 + 0.012 + H / 2
    # winding bulges out of both faces
    for s in (-1, 1):
        o = rounded([(-0.082, -0.060), (0.082, -0.060), (0.082, 0.060), (-0.082, 0.060)], 0.020, 3)
        g.append(xplate(o + (cy, zc), min(0, s * (D / 2 + 0.034)), max(0, s * (D / 2 + 0.034)), 0.012, mat="copper", seg=2))
        o = rounded([(-0.048, -0.0622), (0.048, -0.0622), (0.048, 0.0622), (-0.048, 0.0622)], 0.0125, 2)
        g.append(xplate(o + (cy, zc), min(0, s * (D / 2 + 0.036)), max(0, s * (D / 2 + 0.036)), 0.0085, mat="yellow", seg=1, wear=0.4))
        for y in (-0.110, 0.110):
            for z in (-0.078, 0.078):
                g.append(place(hexbolt(0.011, None, "metal", False), (s * D / 2, cy + y, zc + z), (s, 0, 0)))
        g.append(gk.words("240", "trim", BEBAS, h=0.050).xf(gk.side(s, D / 2 + 0.0362, cy, zc)))
    # angle feet
    for s in (-1, 1):
        g.append(yplate(ccw(np.array([(s * D / 2, z0), (s * (D / 2 + 0.036), z0), (s * (D / 2 + 0.036), z0 + 0.006), (s * (D / 2 + 0.006), z0 + 0.006), (s * (D / 2 + 0.006), z0 + 0.034), (s * D / 2, z0 + 0.034)])), cy - W / 2, cy + W / 2, 0, mat="metal"))
        for y in (-0.090, 0.090):
            g.append(bolt(0.012, 0.008, "metal").move(s * (D / 2 + 0.022), cy + y, z0 + 0.006))
    return join(g)


def rig():
    """Tray, supports, solder reel, meter, capacitor."""
    g = [tongue(TZ + 0.002, 0.072, 0.058)]
    g.append(zplate(rounded([(-0.118, -0.430), (0.118, -0.430), (0.118, 0.105), (-0.118, 0.105)], 0.020, 2), TZ, TZ + 0.012, 0.003, mat="metal"))
    # front pedestal: two cheeks and a wooden block split round the tube
    zt = TZ + 0.012
    for s in (-1, 1):
        g.append(xplate(rounded([(0.026, zt), (0.082, zt), (0.072, AX - 0.050), (0.036, AX - 0.050)], 0.004, 1), s * 0.034 - 0.005, s * 0.034 + 0.005, 0.0015, mat="metal"))
    blk = [yplate(rounded([(-0.062, AX - 0.060), (0.062, AX - 0.060), (0.062, AX - 0.003), (-0.062, AX - 0.003)], 0.004, 1), 0.026, 0.082, 0.002, mat="wood"),
           yplate(rounded([(-0.062, AX + 0.003), (0.062, AX + 0.003), (0.062, AX + 0.052), (-0.062, AX + 0.052)], 0.004, 1), 0.026, 0.082, 0.002, mat="wood")]
    g += blk
    for x in (-0.050, 0.050):
        g.append(gk.nyloc(0.0135).move(x, 0.054, AX + 0.052))
    # rear saddle under the handle
    g.append(yplate(rounded([(-0.052, zt), (0.052, zt), (0.044, AX - 0.030), (0.030, AX - 0.044), (-0.030, AX - 0.044), (-0.044, AX - 0.030)], 0.005, 1), -0.334, -0.322, 0.002, mat="metal"))
    g.append(gk.hoseclamp(0.0545, 0.026, "chrome", 90, 18).move(0, -0.300, AX))
    g.append(box(0.050, 0.060, 0.012, 0.002, 1, "metal").move(0, -0.306, AX - 0.056))
    # reservoir capacitor and meter behind the transformer, facing whoever drives
    g.append(gk.capacitor(0.044, 0.150, "red", 13).rot("z", 200).move(0.062, -0.375, zt))
    g.append(yplate(rounded([(-0.112, zt), (0.004, zt), (0.004, zt + 0.112), (-0.112, zt + 0.112)], 0.012, 2), -0.420, -0.412, 0.002, mat="plastic"))
    g.append(gk.dial(0.042, 0.022, 48, n=14).xf(gk.back(-0.054, -0.420, zt + 0.060)))
    for x in (-0.098, -0.010):
        g.append(place(bolt(0.007, 0.004, "chrome"), (x, -0.420, zt + 0.014), (0, -1, 0)))
    # solder on a reel, fed over the top
    c = np.array((0.0, 0.054, AX + 0.150))
    g.append(rod(c - (0.056, 0, 0), c + (0.056, 0, 0), 0.010, 8, "metal"))
    for s in (-1, 1):
        g.append(xplate(rounded([(0.034, AX + 0.050), (0.074, AX + 0.050), (0.066, AX + 0.162), (0.042, AX + 0.162)], 0.010, 2), s * 0.052 - 0.003, s * 0.052 + 0.003, 0.001, mat="metal"))
        g.append(place(gk.nyloc(0.0125), c + (s * 0.055, 0, 0), (s, 0, 0)))
        fl = lathe([(0.082, 0), (0.085, 0.003), (0.082, 0.006), (0.034, 0.006), (0.030, 0.002)], 20, "red", caps=(True, False), ang=35)
        if s > 0:
            fl = join(fl, gk.ringwords("EXTRA  LEAD", "white", ANTON, 0.048, 0.024, 0.150, 0.0068).rot("z", 90))
        g.append(place(fl, c + (s * 0.034, 0, 0), (s, 0, 0)))
    w = [(0.066, -0.034)]
    for i in range(6):
        x = -0.034 + 0.068 * (i + 0.5) / 6
        w += [(0.0650, x - 0.0052), (0.0685, x)]
    g.append(ylathe(w + [(0.066, 0.034)], 15, "chrome", ang=70, wear=0.2).rot("z", 90).move(*c))
    g.append(tube(gk.catmull([(0.012, 0.070, AX + 0.216), (0.012, 0.200, AX + 0.208), (0.010, 0.360, AX + 0.150), (0.008, 0.460, AX + 0.106), (0.004, 0.640, AX + 0.100), (0.002, 0.722, AX + 0.058), (0.0, 0.752, AX + 0.026)], per=3), 0.0050, 5, mat="chrome", wear=0.2))
    g.append(rod((0.010, 0.446, AX + 0.040), (0.010, 0.446, AX + 0.098), 0.0055, 6, "metal"))
    g.append(torus(0.0125, 0.0040, 10, 5, "metal").rot("x", 90).move(0.010, 0.446, AX + 0.108))
    return join(g)


def leads(i0, i1):
    g = []
    zt = TZ + 0.012
    # cloth cord out of the handle and down to the capacitor
    g.append(gk.cable([(0, -0.466, AX), (0.004, -0.505, AX - 0.006), (0.030, -0.520, AX - 0.060), (0.058, -0.490, AX - 0.092), (0.064, -0.420, AX - 0.094), (0.066, -0.380, AX - 0.103)], 0.0105, 7, 4, "fabric"))
    for x0, y0, x1, y1, c in ((0.042, -0.375, 0.050, -0.232, "red"), (0.082, -0.375, 0.068, -0.232, "trim")):
        g.append(gk.cable([(x0, y0, zt + 0.160), (x0 + 0.004, y0 + 0.030, zt + 0.190), (x1, -0.280, zt + 0.150), (x1, y1, zt + 0.120)], 0.0075, 6, 4, c))
    g.append(gk.cable([(-0.054, -0.410, zt + 0.030), (-0.060, -0.360, zt + 0.018), (-0.080, -0.280, zt + 0.012), (-0.084, -0.180, zt + 0.018)], 0.0060, 5, 3, "yellow"))
    g.append(gk.cable([(-0.040, -0.410, zt + 0.030), (-0.040, -0.350, zt + 0.018), (-0.066, -0.270, zt + 0.010), (-0.092, -0.170, zt + 0.018)], 0.0060, 5, 3, "red"))
    for q in (i0, i1):
        g.append(gk.insulator(0.105, 0.031).move(q[0], q[1], q[2] - 0.126))
    return join(g)


def main():
    gk.reset()
    zt = TZ + 0.012 + 0.126
    i0, i1 = (0.084, 0.062, zt), (-0.084, 0.062, zt)
    parts = [iron(), coil(i0, i1), transformer(), rig(), leads(i0, i1)]
    barrel = join(parts).move(0, 0, ZP)
    write_gun("soldering_beam", pintle(ZP, 0.115, inner=0.078), barrel, (0, 0, ZP), (0, 0.775, ZP + AX))


if __name__ == "__main__":
    main()
