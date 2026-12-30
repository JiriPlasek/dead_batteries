"""Nail Gun: a framing nailer held by the end of its handle, fed with gas from a CO2 bottle and fired by a servo."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402

AX = 0.505  # driver axis above the pivot
ZP = 0.185  # pivot above the foot
R0 = 0.122


def housing():
    g = [ylathe([(0.0, -0.392), (0.052, -0.392), (0.060, -0.384), (0.096, -0.366), (0.114, -0.336), (0.120, -0.300), (0.120, -0.272)], 22, "plastic", ang=40),
         ylathe([(0.117, -0.274), (0.117, -0.256)], 22, "rubber"),
         ylathe([(0.120, -0.258), (R0 + 0.006, -0.252), (R0 + 0.008, -0.244), (R0 + 0.008, -0.196), (R0, -0.186), (R0, 0.060), (R0 + 0.004, 0.066), (R0 + 0.004, 0.092),
                 (R0 - 0.006, 0.108), (0.098, 0.140), (0.090, 0.166)], 22, "yellow", ang=40)]
    # exhaust slots round the cap, cap screws and the swivelling deflector
    for a in range(18, 378, 36):
        g.append(box(0.026, 0.030, 0.010, 0, mat="trim").move(0, -0.322, 0.1160).xf(R("y", a), T(0, 0, 0)))
    for a in (45, 135, 225, 315):
        g.append(bolt(0.0125, 0.012, "metal").xf(R("y", a), T(0, -0.366, 0.084), R("x", 90)))
    g.append(ylathe([(0.0, -0.424), (0.032, -0.424), (0.044, -0.414), (0.046, -0.390)], 16, "metal", ang=40))
    g.append(box(0.040, 0.026, 0.020, 0.003, 1, "trim").move(0, -0.408, 0.040))
    # front flange
    s = 0.112
    g.append(yplate(rounded([(-s, -s), (s, -s), (s, s), (-s, s)], 0.038, 2), 0.160, 0.186, 0.005, mat="metal"))
    for x in (-1, 1):
        for z in (-1, 1):
            g.append(capscrew(0.0145, "metal", 6).rot("x", -90).move(x * 0.084, 0.186, z * 0.084))
            g.append(box(0.030, 0.050, 0.030, 0.006, 1, "yellow").move(x * 0.082, 0.136, z * 0.082))
    # nose: block, driver guide, claw
    sec = lambda w, h, y: [(x, y, z) for x, z in rrect(w, h, min(w, h) * 0.2, 2)]
    g.append(loft([sec(0.135, 0.150, 0.186), sec(0.125, 0.140, 0.215), sec(0.092, 0.118, 0.300), sec(0.086, 0.112, 0.360)], mat="metal", ang=30))
    g.append(loft([sec(0.066, 0.086, 0.355), sec(0.062, 0.080, 0.62), sec(0.050, 0.060, 0.66)], mat="metal", ang=30))
    for y in (0.40, 0.60):
        g.append(yplate(rrect(0.082, 0.100, 0.014, 2), y - 0.009, y + 0.009, 0.003, mat="metal"))
    for y in (0.40, 0.60):
        for x in (-1, 1):
            g.append(bolt(0.0085, None, "metal").rot("y", 90 * x).move(x * 0.041, y, 0.028))
    # work contact: toothed sleeve on two bent rods
    n = 16
    v, f = [], []
    for q, (rr, y0) in enumerate(((0.034, 0.655), (0.036, 0.745), (0.026, 0.745), (0.026, 0.655))):
        for i in range(n):
            a = TAU * i / n
            y = y0 + (0.036 if i % 4 in (0, 1) and q in (1, 2) else 0)
            v.append((rr * math.cos(a), y, rr * math.sin(a)))
    for q in range(3):
        for i in range(n):
            i2 = (i + 1) % n
            f.append((q * n + i2, q * n + i, (q + 1) * n + i, (q + 1) * n + i2))
    c = Geo(v, f, "chrome", 30)
    if (c.normals()[0][0] @ np.array(v[0])) < 0:
        c.f = [q[::-1] for q in c.f]
    g.append(c)
    g.append(ylathe([(0.022, 0.655), (0.022, 0.700), (0, 0.700)], 10, "trim"))
    g.append(ylathe([(0.034, 0.678), (0.042, 0.682), (0.042, 0.700), (0.035, 0.704)], 16, "metal", ang=30))
    for x in (-1, 1):
        p = fillet([(x * 0.040, 0.690, 0.0), (x * 0.056, 0.660, 0.012), (x * 0.056, 0.330, 0.016), (x * 0.078, 0.270, 0.030), (x * 0.078, 0.205, 0.030)], 0.03, 2)
        g.append(tube(p, 0.0085, 6, mat="chrome", wear=0.4))
    g.append(spring((0.056, 0.42, 0.0155), (0.056, 0.585, 0.0155), 0.0155, 0.0036, 6, 6, 3, "metal"))
    g.append(place(knob(0.030, 0.026, 12, "trim"), (-0.043, 0.50, 0.0), (-1, 0, 0)))
    return join(g).move(0, 0, AX)


def handle():
    """Yellow core with a rubber back, wide neck under the housing, trigger in front."""
    B = AX - R0
    neck = rounded([(0.095, B + 0.050), (0.080, B - 0.004), (0.010, B - 0.022), (-0.030, B - 0.060), (-0.040, 0.250), (-0.036, 0.190), (-0.052, 0.140), (-0.050, 0.098), (-0.172, 0.098),
                    (-0.166, 0.150), (-0.150, 0.230), (-0.150, B - 0.070), (-0.185, B - 0.030), (-0.225, B + 0.050)],
                   [0, 0.02, 0.05, 0.05, 0.06, 0.05, 0.04, 0.0, 0.0, 0.05, 0.06, 0.05, 0.05, 0], 2)
    g = [shell(neck, 0.076, 0.024, 2, "yellow")]
    back = rounded([(-0.106, B - 0.055), (-0.098, 0.250), (-0.102, 0.170), (-0.112, 0.112), (-0.183, 0.112), (-0.174, 0.155), (-0.159, 0.232), (-0.159, B - 0.055)],
                   [0.02, 0.05, 0.05, 0.01, 0.01, 0.05, 0.06, 0.02], 2)
    g.append(shell(back, 0.086, 0.023, 2, "rubber", wear=0.3))
    for i in range(5):  # moulded ribs on the palm side
        z = 0.176 + i * 0.025
        y = float(pchip([(0.11, -0.183), (0.155, -0.174), (0.232, -0.159), (0.40, -0.159)])(z))
        p = [(0.036 * math.sin(q), y + 0.020 - 0.0230 * math.cos(q), z) for q in np.linspace(-1.0, 1.0, 4)]
        g.append(tube(p, 0.0045, 4, mat="rubber", caps=False, wear=0))
    # trigger and its pin
    tr = rounded([(-0.040, B - 0.016), (0.022, B - 0.012), (0.030, B - 0.030), (0.006, B - 0.066), (0.016, B - 0.104), (0.000, B - 0.112), (-0.022, B - 0.074)], 0.008, 1)
    g.append(shell(tr, 0.036, 0.005, 1, "red"))
    g.append(rod((-0.046, 0.000, B - 0.012), (0.046, 0.000, B - 0.012), 0.008, 6, "chrome"))
    ring = lambda z, y0, y1: [(0.0395 * c, lerp(y0, y1, 0.5) + (y1 - y0) / 2 * s, z) for c, s in sup(2, 2, 3.0, 12)]
    g.append(tape([ring(0.110, -0.184, -0.048), ring(0.132, -0.182, -0.047), ring(0.152, -0.177, -0.042)], 0.004, "fabric", seed=4))
    return join(g)


def magazine():
    """Slanted strip magazine, open sides, nails lying along Y."""
    a = math.atan2(0.365, 0.520)
    u = np.array((0, math.cos(a), math.sin(a)))
    p0 = np.array((0, -0.196, 0.070))
    ln = 0.700
    g = []

    def rail(o0, o1, w, s0, s1, m, b=0.004):
        """Bar along u between offsets o0..o1 (along Y)."""
        q = [p0 + u * s0 + (0, o0, 0), p0 + u * s0 + (0, o1, 0), p0 + u * s1 + (0, o1, 0), p0 + u * s1 + (0, o0, 0)]
        return xplate([(v[1], v[2]) for v in q], -w / 2, w / 2, b, mat=m)

    g.append(rail(-0.010, 0.036, 0.056, 0.0, ln * 0.97, "metal"))
    g.append(rail(0.168, 0.208, 0.044, 0.0, ln * 1.02, "metal"))
    # throat plates that tie the strip to the nose
    th = rounded([(0.372, AX - 0.030), (0.612, AX - 0.030), (0.588, AX - 0.056), (0.500, AX - 0.112), (0.462, AX - 0.112), (0.372, AX - 0.060)], 0.012, 1)
    for x in (-1, 1):
        g.append(xplate(th, x * 0.031 - 0.0035, x * 0.031 + 0.0035, 0.0015, mat="metal"))
        for y, z in ((0.470, AX - 0.088), (0.560, AX - 0.050), (0.400, AX - 0.050)):
            g.append(bolt(0.0095, 0.007, "metal").rot("y", 90 * x).move(x * 0.0345, y, z))
    for s0, w in ((0.0, 0.075), (0.235, 0.028), (0.44, 0.028)):
        for x in (-1, 1):
            q = [p0 + u * s0 + (0, 0.004, 0), p0 + u * s0 + (0, 0.200, 0), p0 + u * (s0 + w) + (0, 0.200, 0), p0 + u * (s0 + w) + (0, 0.004, 0)]
            g.append(xplate([(v[1], v[2]) for v in q], x * 0.026 - 0.003, x * 0.026 + 0.003, 0, mat="metal"))
            for o in (0.013, 0.188):
                c = p0 + u * (s0 + w / 2) + (x * 0.029, o, 0)
                g.append(bolt(0.0085, 0.005, "metal").rot("y", 90 * x).move(*c))
    # nails
    one = join(ylathe([(0.0078, 0.0), (0.0078, 0.120), (0.0, 0.146)], 5, "brass", caps=(False, False), ang=80),
               ylathe([(0.0, -0.004), (0.0150, -0.003), (0.0150, 0.003)], 6, "brass", ang=40))
    n = 17
    for i in range(n):
        g.append(one.move(*(p0 + u * (0.150 + i * 0.0275) + (0, 0.034, 0))))
    # collating strips of paper tape
    for o in (0.092,):
        g.append(rail(o, o + 0.018, 0.0170, 0.140, 0.150 + n * 0.0275, "paper", 0))
    # follower and its rubber band
    g.append(rail(0.030, 0.172, 0.040, 0.100, 0.136, "red", 0.005))
    g.append(rail(0.060, 0.140, 0.074, 0.106, 0.128, "red", 0.004))
    for x in (-1, 1):
        q0, q1 = p0 + u * 0.117 + (x * 0.034, 0.1, 0), p0 + u * 0.625 + (x * 0.034, 0.1, 0)
        g.append(rod(q0, q1, 0.004, 5, "rubber"))
        g.append(bolt(0.012, 0.006, "metal").rot("y", 90 * x).move(*(q1 + (x * 0.002, 0, 0))))
    return join(g)


def bracket():
    """Two gusset plates that hold handle, magazine and pivot together."""
    out = rounded([(-0.032, -0.020), (0.000, -0.031), (0.032, -0.020), (0.050, 0.050), (0.080, 0.104), (0.058, 0.150), (-0.060, 0.134), (-0.182, 0.116), (-0.188, 0.080), (-0.060, 0.046)],
                  0.016, 1)
    g = []
    for x in (-1, 1):
        g.append(xplate(out, x * 0.033 - 0.0045, x * 0.033 + 0.0045, 0.002, mat="metal"))
    g.append(tongue(0.040, 0.066, 0.052).filter(lambda c, n: abs(n[0]) < 0.9))
    for y, z in ((-0.150, 0.098), (-0.024, 0.104), (0.044, 0.112)):
        g.append(through_bolt((0.0375, y, z), (-0.0375, y, z), 0.0125))
    return join(g)


def gas():
    """CO2 bottle on the left flank with a regulator, a gauge and the hose to the handle."""
    x, z = -0.172, AX - 0.010
    b = ylathe([(0.0, -0.300), (0.026, -0.300), (0.042, -0.286), (0.047, -0.262), (0.047, 0.010), (0.040, 0.038), (0.020, 0.058), (0.018, 0.074)], 14, "chrome", ang=60).move(x, 0, z)
    g = [b, ylathe([(0.0475, -0.18), (0.0478, -0.178), (0.0478, -0.062), (0.0475, -0.06)], 14, "red").move(x, 0, z)]
    g.append(ylathe([(0.020, 0.066), (0.027, 0.070), (0.027, 0.098), (0.020, 0.102), (0.020, 0.134), (0.0, 0.138)], 10, "brass", ang=35).move(x, 0, z))
    # gauge
    d = unit((-0.35, -0.55, 0.75))
    p = np.array((x - 0.006, 0.112, z + 0.040))
    g.append(rod((x, 0.112, z), p, 0.0075, 6, "brass"))
    g.append(place(lathe([(0.0, -0.004), (0.026, -0.004), (0.030, 0.002), (0.030, 0.014), (0.025, 0.014)], 12, "brass", caps=NO, ang=35), p, d))
    g.append(place(join(flat(circle(0.025, 14), "white", 0.013, 0), flat([(-0.0018, -0.004), (0.0018, -0.004), (0.0008, 0.021), (-0.0008, 0.021)], "red", 0.0145).rot("z", -50),
                        flat(np.array([(0.8, 0.0), (0.98, 0.0), (0.9, 0.42), (0.74, 0.33)]) * 0.023, "red", 0.0140)), p, d))
    # clips round bottle and body
    for y in (-0.225, 0.020):
        a0 = np.linspace(rad(248), rad(112), 9)
        left = [(x + 0.050 * math.cos(q), y, z + 0.050 * math.sin(q)) for q in np.linspace(rad(100), rad(260), 5)]
        rr = R0 + (0.0095 if y < -0.1 else 0.0015)
        right = [(rr * math.cos(q), y, AX + rr * math.sin(q)) for q in np.linspace(rad(-118), rad(118), 12)]
        g.append(gk.band(left + right, 0.024, 0.005, "chrome"))
        j = bevel(box(0.048, 0.026, 0.020, mat="chrome"), 0.004, 1).move(0, 0, 0.012)
        scr = place(lathe([(0.011, 0), (0.011, 0.015)], 6, "chrome", caps=(False, True), ang=35), (0.024, 0, 0.012), (1, 0, 0), (0, 0, 1))
        g.append(join(j, scr).xf(T(0, y, AX), R("y", 28), T(0, 0, rr + 0.002)))
    # hose down to the end of the handle
    hp = [(x, 0.132, z), (x - 0.004, 0.182, z - 0.030), (x - 0.012, 0.165, z - 0.130), (x + 0.010, 0.050, z - 0.250), (x + 0.060, -0.110, z - 0.350), (x + 0.115, -0.215, z - 0.378),
          (-0.018, -0.226, 0.120), (0.0, -0.200, 0.122)]
    g.append(gk.cable(hp, 0.0125, 6, 3, "rubber"))
    g.append(ylathe([(0.016, -0.030), (0.020, -0.028), (0.020, 0.0), (0.016, 0.014), (0.013, 0.030)], 6, "brass", ang=30).move(0, -0.194, 0.122))
    return join(g)


def trigger_servo():
    """Servo zip-tied to the neck, pushrod to the trigger, receiver taped on top."""
    B = AX - R0
    q = 0.80
    c = np.array((0.038 + 0.0525 * q, -0.100, B - 0.040))
    g = [servo("plastic", 0).scale(q).xf(R("y", 90)).move(*c)]
    e0 = c + np.array((0.077 * q + 0.004, (0.045 + 0.085) * q, 0))
    g.append(tube(fillet([e0 + (-0.012, 0, 0), e0 + (0.010, 0, 0), e0 + (0.010, 0.010, -0.010), (0.050, 0.030, B - 0.090), (-0.026, 0.016, B - 0.092)], 0.010, 2), 0.0042, 5, mat="chrome"))
    x1 = c[0] + 0.0525 * q
    for y in (-0.138, -0.076):
        p = [(-0.040, y, B - 0.030), (-0.040, y, B - 0.074), (x1 - 0.008, y, B - 0.076), (x1 + 0.002, y, B - 0.068), (x1 + 0.002, y, B - 0.012), (x1 - 0.008, y, B - 0.004), (0.040, y, B - 0.004)]
        g.append(ziptie(fillet(p, 0.006, 1, closed=True), 0.012, 0.004, "white", 0.045, 8))
    # receiver
    rx = join(bevel(box(0.074, 0.110, 0.030, mat="trim"), 0.004, 1), flat(rrect(0.058, 0.060, 0.004, 1), "accent", 0.0156, 0.2).move(0, 0.010, 0), box(0.050, 0.014, 0.020, 0, mat="plastic").move(0, -0.060, 0))
    g.append(rx.move(0.0, -0.085, AX + R0 + 0.017))
    for i, x in enumerate((-0.014, 0.0, 0.014)):
        g.append(gk.cable([(x, -0.146, AX + R0 + 0.017), (x + 0.004, -0.170, AX + R0 + 0.014), (0.080 + x * 0.3, -0.196, AX + 0.095), (0.126, -0.202 + x * 0.2, AX - 0.03), (0.106 + x * 0.2, -0.196, AX - 0.110), (0.074, -0.172, AX - R0 - 0.040)],
                          0.0050, 4, 2, ("trim", "red", "white")[i]))
    # aerial wire
    g.append(gk.cable([(0.030, -0.040, AX + R0 + 0.026), (0.034, 0.010, AX + R0 + 0.050), (0.030, 0.050, AX + R0 + 0.100), (0.022, 0.062, AX + R0 + 0.165)], 0.0040, 4, 3, "trim"))
    # strips of tape across the receiver
    for y, sd in ((-0.112, 3), (-0.056, 5)):
        pa = [(q[0], y + 0.014 * math.sin(i), q[1]) for i, q in enumerate([(R0 * math.cos(t), AX + R0 * math.sin(t)) for t in np.linspace(rad(38), rad(68), 4)])]
        pb = [(0.036, y, AX + R0 + 0.0335), (-0.036, y, AX + R0 + 0.0335)]
        pc = [(R0 * math.cos(t), y, AX + R0 * math.sin(t)) for t in np.linspace(rad(112), rad(146), 4)]
        p = np.array([(a, y, c) for a, _, c in pa] + pb + pc)
        nr = unit(p - (0, y, AX))
        nr[4], nr[5] = unit((0.35, 0, 1)), unit((-0.35, 0, 1))
        g.append(sweep(p + nr * 0.0015, [(-0.019, -0.002), (0.019, -0.002), (0.019, 0.0022), (-0.019, 0.0022)], normals=nr, mat="fabric", ang=40, wear=0.4))
    return join(g)


def lettering():
    g = []
    t = fit(gk.text("HAMMERED", 1.0, 0.001, "trim", 1, 0.0, "CENTER", ANTON).filter(lambda c, q: q[2] > 0.5), w=0.168)
    for s in (1, -1):
        # art x runs along Y; wrap over the flank
        q = t.rot("z", 90 * s)
        q = gk.wrap_y(q.wear(-1), R0 + 0.0002, 0.030, 90 * -s).move(0, -0.096, AX)
        g.append(q)
    for s in (1,):
        lab = flat(rrect(0.040, 0.046, 0.003, 1), "white", 0.001)
        bang = join(lab, flat([(-0.013, -0.006), (0.013, -0.006), (0.0, 0.017)], "red", 0.0018), flat(rrect(0.028, 0.004), "trim", 0.0018).move(0, -0.013, 0))
        g.append(gk.wrap_y(bang.rot("z", 90 * s), R0 + 0.0006, 0.03, -90).move(0, 0.048, AX + 0.004))
    return join(g)


def main():
    gk.reset()
    barrel = join([f() for f in (housing, handle, magazine, bracket, gas, trigger_servo, lettering)])
    base = pintle(ZP, 0.115, inner=0.078)
    write_gun("nail_gun", base, barrel.move(0, 0, ZP), (0, 0, ZP), (0, 0.785, ZP + AX))


if __name__ == "__main__":
    main()
