"""Hairspray Torch: a salon-size can on its side, a servo on the button and a petrol lighter where the hair used to be."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402

ZP = 0.215
AX = 0.205                 # can axis above the pivot
R0 = 0.118                 # can radius
Y0, Y1 = -0.560, 0.190     # can body
NZ = AX + 0.020            # nozzle height


def can():
    n = 24
    g = []
    # rolled bottom seam, pushed-in base
    g.append(ylathe([(0.0, Y0 + 0.030), (R0 * 0.55, Y0 + 0.022), (R0 * 0.86, Y0 + 0.004), (R0 * 0.93, Y0 - 0.004), (R0 * 1.03, Y0 - 0.004), (R0 * 1.035, Y0 + 0.010), (R0 * 0.985, Y0 + 0.018), (R0, Y0 + 0.024)], n, "chrome", ang=40))
    ln = Y1 - Y0
    for a, b, m in ((0.024, 0.115, "red"), (0.115, 0.135, "accent"), (0.135, 0.735, "white"), (0.735, 0.760, "accent"), (0.760, ln - 0.018, "red")):
        g.append(ylathe([(R0, Y0 + a), (R0, Y0 + b)], n, m, wear=0.5))
    # shoulder seam, dome and valve cup
    p = [(R0, Y1 - 0.018), (R0 * 0.985, Y1 - 0.013), (R0 * 1.035, Y1 - 0.006), (R0 * 1.03, Y1 + 0.008), (R0 * 0.94, Y1 + 0.010), (R0 * 0.90, Y1 + 0.003)]
    for t in np.linspace(12, 74, 5):
        p.append((R0 * 0.93 * math.cos(rad(t)), Y1 + 0.003 + 0.062 * math.sin(rad(t))))
    y = Y1 + 0.063
    p += [(0.034, y + 0.002), (0.0345, y + 0.013), (0.028, y + 0.016), (0.022, y + 0.004), (0.012, y + 0.004), (0.011, y + 0.022)]
    g.append(ylathe(p, n, "chrome", ang=38))
    return join(g)


def artwork():
    """Printed label: name, promise, and a wisp of hair across the top."""
    g = []
    r = R0 + 0.0012
    for s in (1, -1):
        for t, w, h, mat, fnt, res, y, up in (("Forever", 0.350, 0.125, "red", SCRIPT, 1, -0.150, 15), ("EXTRA FIRM HOLD", 0.350, 0.052, "trim", BEBAS, 1, -0.150, -24)):
            a = fit(gk.text(t, 1.0, 0.001, mat, res, 0.0, "CENTER", fnt).filter(lambda c, n: n[2] > 0.5), w=w, h=h).wear(-1)
            a.v[:, 2] = 0
            g.append(gk.wrap_y(a.rot("z", 90 * s).move(0, y, 0), r, 0.022, -90 * s + up * s))
    for i, (off, w, m) in enumerate(((0.0, 0.016, "accent"), (0.028, 0.009, "red"), (-0.026, 0.007, "trim"))):
        t = np.linspace(0, 1, 11)
        x = off + 0.050 * np.sin(t * TAU * 0.9 + 0.4 + 0.25 * i)
        y = lerp(-0.395, 0.150, t)
        ww = w * np.sin(PI * np.clip(t * 0.94 + 0.03, 0, 1)) ** 0.6 / 2 + 0.0008
        v = [(x[j] - ww[j], y[j], 0) for j in range(11)] + [(x[j] + ww[j], y[j], 0) for j in range(11)]
        f = [(j, 11 + j, 12 + j, j + 1) for j in range(10)]
        g.append(gk.wrap_y(Geo(v, f, m, 30, -1), r + 0.0002 * (i + 1), None, 0))
    return join(g)


def actuator():
    """Fan-spray button with an extension tube, and the arm that leans on it."""
    y = Y1 + 0.063 + 0.018
    g = [ylathe([(0.030, y), (0.031, y + 0.004), (0.031, y + 0.050), (0.027, y + 0.058), (0.0, y + 0.060)], 16, "white", caps=(True, False), ang=40)]
    g.append(bevel(box(0.030, 0.034, 0.040, mat="white"), 0.005, 1).move(0, y + 0.030, 0.030))
    g = [join(g).move(0, 0, AX)]
    # jet tube: up and over, then straight ahead into the flame shroud
    p = fillet([(0, y + 0.030, AX + 0.045), (0, y + 0.030, AX + 0.082), (0, y + 0.080, AX + 0.082), (0, y + 0.150, NZ), (0, y + 0.330, NZ)], 0.026, 4)
    g.append(tube(p, 0.0105, 8, mat="copper", wear=0.4))
    g.append(place(lathe([(0.020, 0), (0.020, 0.018), (0.013, 0.024)], 6, "brass", caps=(True, True), ang=30), (0, y + 0.030, AX + 0.046), (0, 0, 1)))
    g.append(ylathe([(0.0105, y + 0.318), (0.019, y + 0.322), (0.019, y + 0.346), (0.012, y + 0.362), (0.005, y + 0.362), (0.005, y + 0.352)], 8, "brass", caps=NO, ang=30).move(0, 0, NZ))
    return join(g), y


def shroud():
    """Perforated exhaust heat shield, open at the front, held off by three rods."""
    y0, y1, r = 0.470, 0.720, 0.098
    n = 24
    g = []
    a = np.arange(n) * TAU / n
    rows = 5
    ys = np.linspace(y0, y1, rows * 2 + 1)
    v, f = [], []
    for y in ys:
        for q in a:
            v.append((r * math.cos(q), y, r * math.sin(q)))
    hole = set()
    for j in range(rows):
        for i in range(0, n, 2):
            hole.add((j * 2 + 1 if j * 2 + 1 < len(ys) - 1 else -1, (i + (j % 2)) % n))
    for j in range(len(ys) - 1):
        for i in range(n):
            if (j, i) in hole:
                continue
            f.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    s = gk.outward(Geo(v, f, "metal", 40.0, 0.7), (0, 0, 0), (0, 1, 0))
    g.append(thicken(s, 0.0035))
    for y in (y0, y1):
        g.append(torus(r + 0.001, 0.0065, n, 5, "metal").rot("x", 90).move(0, y, 0))
    return join(g).move(0, 0, NZ)


def lighter():
    """Open petrol lighter standing on the shelf, wick inside the shroud, lid thrown back."""
    y = 0.600
    w, d, h = 0.144, 0.050, 0.132            # w runs along Y here
    zi = NZ - 0.098 - 0.050                  # top edge of the case
    z0 = zi - h
    g = [bevel(box(d, w, h, mat="chrome"), 0.010, 2).move(0, y, z0 + h / 2)]
    g.append(box(d * 0.80, w * 0.90, 0.016, 0.003, 1, "metal").move(0, y, zi + 0.006))
    ch = yplate(rounded([(-0.0165, 0), (0.0165, 0), (0.0165, 0.066), (-0.0165, 0.066)], 0.005, 1), -0.032, 0.040, 0.002, mat="metal")
    g.append(ch.move(0, y, zi + 0.012))
    for s in (-1, 1):
        for i in range(4):
            g.append(flat(circle(0.0052, 6), "trim", 0.0006).rot("y", 90 * s).move(s * 0.0165, y - 0.020 + 0.016 * i, zi + 0.034 + 0.015 * (i % 2)))
    g.append(rod((0, y + 0.006, zi + 0.060), (0, y + 0.006, zi + 0.094), 0.0080, 6, "fabric"))
    g.append(gk.knob(0.0190, 0.018, 14, "metal", 0.16, 0).rot("y", 90).move(-0.009, y - 0.050, zi + 0.042))
    # lid, hinged at the back edge
    lid = bevel(box(d, w, 0.056, mat="chrome"), 0.010, 2).move(0, w / 2, 0.028)
    g.append(lid.xf(T(0, y - w / 2, zi + 0.001), R("x", 152)))
    g.append(rod((-0.020, y - w / 2 - 0.002, zi), (0.020, y - w / 2 - 0.002, zi), 0.0065, 7, "chrome"))
    b = fit(gk.text("MUM", 1.0, 0.001, "trim", 1, 0.0, "CENTER", OLDFACE).filter(lambda c, n: n[2] > 0.5), w=0.086).wear(-1)
    b.v[:, 2] = 0
    for s in (1, -1):
        m = np.array([[0, 0, s, s * (d / 2 + 0.0006)], [s, 0, 0, y], [0, 1, 0, z0 + h * 0.62], [0, 0, 0, 1.0]])
        g.append(b.xf(m))
    c = fillet([(-d / 2 - 0.002, y - w / 2 - 0.002, 0), (d / 2 + 0.002, y - w / 2 - 0.002, 0), (d / 2 + 0.002, y + w / 2 + 0.002, 0), (-d / 2 - 0.002, y + w / 2 + 0.002, 0)], 0.011, 2, closed=True)
    g.append(gk.band(np.array(c) + (0, 0, z0 + 0.026), 0.026, 0.004, "metal", True))
    return join(g), z0


def frame(z0):
    """Flat-bar spine from the mount, stepping down to a shelf for the lighter."""
    g = [tongue(0.062, 0.072, 0.058)]
    zt = AX - R0 - 0.010
    prof = rounded([(-0.006, -0.032), (0.006, -0.032), (0.006, 0.032), (-0.006, 0.032)], 0.0025, 1)
    p = fillet([(0, -0.430, zt), (0, 0.270, zt), (0, 0.385, z0 - 0.007), (0, 0.684, z0 - 0.007), (0, 0.684, z0 + 0.020)], [0, 0.040, 0.040, 0.012, 0], 3)
    g.append(sweep(p, prof, normals=np.tile((1.0, 0, 0), (len(p), 1)), mat="metal", ang=35))
    g.append(box(0.050, 0.150, zt - 0.050, 0.005, 1, "metal").move(0, 0, (zt + 0.050) / 2 - 0.002))
    # hanger from the shelf up to the shroud
    q = fillet([(-0.106, 0.496, NZ - 0.010), (-0.106, 0.496, z0 - 0.017), (0.106, 0.496, z0 - 0.017), (0.106, 0.496, NZ - 0.010)], 0.030, 3)
    g.append(sweep(q, [(-0.004, -0.016), (0.004, -0.016), (0.004, 0.016), (-0.004, 0.016)], normals=np.tile((0, 1.0, 0), (len(q), 1)), mat="metal", ang=35))
    for s in (-1, 1):
        g.append(place(bolt(0.013, 0.009, "metal"), (s * 0.110, 0.496, NZ - 0.024), (s, 0, 0)))
    g.append(hexbolt(0.012, None, "metal", False).move(0, 0.440, z0 - 0.001))
    g.append(hexbolt(0.012, None, "metal", False).rot("x", 180).move(0, 0.600, z0 - 0.013))
    # clips round the can
    for y in (-0.395, 0.105):
        g.append(gk.hoseclamp(R0 + 0.002, 0.030, "chrome", 90 + (24 if y < 0 else -52), 24).move(0, y, AX))
        g.append(box(0.070, 0.050, 0.022, 0.004, 1, "rubber").move(0, y, AX - R0 - 0.002))
    return join(g)


def trigger(ya):
    """Servo strapped on top with a bent rod that leans on the button; receiver and aerial behind it."""
    g = []
    ys, zs = -0.020, AX + R0 + 0.050
    g.append(gk.servo("plastic", -38).xf(T(0, ys, zs), R("y", 90)))
    g.append(zplate(rounded([(-0.045, -0.125), (0.045, -0.125), (0.045, 0.125), (-0.045, 0.125)], 0.010, 1), AX + R0 - 0.004, AX + R0 + 0.008, 0.0015, mat="metal").move(0, ys, 0))
    for y in (-0.072, 0.052):
        q = [(-0.0600, AX + R0 - 0.022), (-0.0580, zs + 0.036), (-0.0530, zs + 0.0425), (0.0530, zs + 0.0425), (0.0580, zs + 0.036), (0.0600, AX + R0 - 0.022)]
        g.append(gk.band([(a, ys + y, b) for a, b in q], 0.018, 0.0035, "trim", False, 0.1, up=(0, 1, 0)))
    yb = ya + 0.064
    hy, hz = ys + 0.045 + 0.080 * math.cos(rad(38)), zs - 0.080 * math.sin(rad(38))
    arm = fillet([(0.092, hy, hz), (0.092, hy + 0.060, hz - 0.030), (0.086, yb + 0.022, AX + 0.012), (0.0, yb + 0.022, AX - 0.002), (-0.022, yb + 0.018, AX - 0.002)], 0.026, 4)
    g.append(tube(arm, 0.0070, 6, mat="chrome", wear=0.4))
    g.append(rod((0.074, hy, hz), (0.100, hy, hz), 0.0085, 7, "brass"))
    g.append(place(lathe([(0.024, 0), (0.024, 0.008), (0.012, 0.012)], 12, "rubber", caps=(True, True), ang=40), (0, yb + 0.012, AX - 0.002), (0, -1, 0)))
    zr = AX + R0 + 0.020
    g.append(bevel(box(0.074, 0.110, 0.036, mat="trim"), 0.006, 1).move(0, -0.275, zr))
    g.append(rod((0.026, -0.315, zr + 0.014), (0.040, -0.430, zr + 0.180), 0.0040, 5, "trim"))
    g.append(ball(0.0075, 6, 4, "red").move(0.040, -0.430, zr + 0.182))
    g.append(place(lathe([(0.0055, 0), (0.005, 0.004), (0, 0.006)], 7, "glow", caps=NO, ang=90), (-0.022, -0.235, zr + 0.018), (0, 0, 1)))
    sec = [(-0.047, zr - 0.026), (-0.041, zr + 0.017), (-0.034, zr + 0.0215), (0.034, zr + 0.0215), (0.041, zr + 0.017), (0.047, zr - 0.026)]
    g.append(gk.band([(a, -0.292, b) for a, b in sec], 0.040, 0.003, "fabric", False, 0.4, up=(0, 1, 0)))
    for x, c in ((0.022, "red"), (0.006, "yellow")):
        g.append(gk.cable([(x, -0.222, zr), (x + 0.012, -0.180, zr + 0.012), (x + 0.006, -0.140, zs - 0.016), (x + 0.004, ys - 0.080, zs - 0.012)], 0.0062, 5, 3, c))
    return join(g)


def main():
    gk.reset()
    act, ya = actuator()
    lit, z0 = lighter()
    parts = [can().move(0, 0, AX), artwork().move(0, 0, AX), act, shroud(), lit, frame(z0), trigger(ya)]
    barrel = join(parts).move(0, 0, ZP)
    write_gun("hairspray_torch", pintle(ZP, 0.115, inner=0.078), barrel, (0, 0, ZP), (0, 0.705, ZP + NZ))


if __name__ == "__main__":
    main()
