"""Firework Mortar: a cardboard tube the size of a bin, a naval carriage out of shelving, six shells and a match."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402

ZP = 0.215
AX = 0.318              # tube axis above the pivot
EL = 20.0               # the tube is set in its carriage nose up
RO, RI = 0.158, 0.142
T0, T1 = -0.255, 0.615  # breech and mouth along the tube
SL = math.tan(rad(EL))


def star(r, mat, z=0.0):
    return flat([(r * (1.0 if i % 2 == 0 else 0.40) * math.sin(PI * i / 5), r * (1.0 if i % 2 == 0 else 0.40) * math.cos(PI * i / 5)) for i in range(10)], mat, z)


def tube_():
    """Barrel along +Y through the origin."""
    n = 26
    g = []
    # raw board, printed wrap, burnt mouth
    g.append(ylathe([(RO * 0.985, T0), (RO, T0 + 0.004), (RO, -0.185)], n, "paper", ang=40))
    for a, b, m in ((-0.185, -0.160, "yellow"), (-0.160, 0.440, "red"), (0.440, 0.465, "yellow")):
        g.append(ylathe([(RO + 0.0015, a), (RO + 0.0015, b)], n, m, wear=0.5))
    g.append(ylathe([(RO, 0.465), (RO, T1 - 0.022)], n, "paper", ang=40))
    v = []
    # mouth chewed by use
    rnd = random.Random(12)
    ring = [T1 + rnd.uniform(-0.012, 0.008) for _ in range(n)]
    rows = [(RO, T1 - 0.022, 0), (RO * 1.005, None, 0), (RI * 1.01, None, 0.003), (RI, T1 - 0.060, 0)]
    for r, y, d in rows:
        for i in range(n):
            a = TAU * i / n
            v.append((r * math.sin(a), ring[i] + d if y is None else y, r * math.cos(a)))
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(3) for i in range(n)]
    lip = Geo(v, f, "trim", 40.0, 1.0)
    fn, _ = lip.normals()
    if fn[0] @ np.array(v[0]) * 1 < 0:
        lip.f = [q[::-1] for q in lip.f]
    g.append(lip)
    g.append(ylathe([(0.0, T1 - 0.300), (RI, T1 - 0.300), (RI, T1 - 0.060)], n, "trim", ang=40, wear=0))
    inner = g[-1]
    if inner.normals()[0][-1] @ (inner.v[list(inner.f[-1])].mean(0) * (1, 0, 1)) > 0:
        inner.f = [q[::-1] for q in inner.f]
    # the shell that is up the spout
    p = [(0.136 * math.cos(t), T1 - 0.190 + 0.136 * math.sin(t)) for t in np.linspace(0.05, PI / 2, 7)]
    p[-1] = (0.0, T1 - 0.190 + 0.136)
    g.append(ylathe(p[:4], 16, "yellow", ang=80, wear=0.2))
    g.append(ylathe(p[3:], 16, "red", ang=80, wear=0.2))
    # spiral seams on the bare board
    for a, b in ((T0 + 0.004, -0.185), (0.465, T1 - 0.030)):
        for i in range(3):
            q = np.linspace(0, 1, 7)
            y = lerp(a, b, q)
            th = 120 * i + (y - a) * 620
            for j in range(6):
                pa, pb = rad(th[j]), rad(th[j + 1])
                r = RO + 0.0008
                g.append(Geo([(r * math.sin(pa), y[j], r * math.cos(pa)), (r * math.sin(pb), y[j + 1], r * math.cos(pb)), (r * math.sin(pb), y[j + 1] + 0.004, r * math.cos(pb)), (r * math.sin(pa), y[j] + 0.004, r * math.cos(pa))], [(0, 1, 2, 3)], "fabric", 60, -1))
                if (g[-1].normals()[0][0] * (1, 0, 1)) @ g[-1].v.mean(0) < 0:
                    g[-1].f = [w[::-1] for w in g[-1].f]
    # print
    for s in (1, -1):
        for t, w, h, mm, y, up in (("LIGHT FUSE", 0.430, 0.092, "yellow", 0.150, 50), ("RETIRE EARLY", 0.430, 0.066, "white", 0.150, 18)):
            a = gk.words(t, mm, SLAB if mm == "yellow" else ANTON, w=w, h=h, z=0.0)
            g.append(gk.wrap_y(a.rot("z", 90 * s).move(0, y, 0), RO + 0.0028, 0.030, -90 * s + up * s))
    g.append(gk.wrap_y(star(0.060, "yellow"), RO + 0.0028, 0.03, 0).move(0, 0.385, 0))
    # clips
    for y, a in ((-0.105, 118), (0.405, 64)):
        g.append(gk.hoseclamp(RO + 0.0025, 0.030, "metal", a, 26).move(0, y, 0))
    # breech: wooden plug, steel plate, six coach bolts
    g.append(ylathe([(0.0, T0 - 0.030), (RO * 0.99, T0 - 0.030), (RO * 1.03, T0 - 0.024), (RO * 1.03, T0 - 0.004), (RO * 0.99, T0 + 0.002)], n, "wood", ang=35))
    g.append(ylathe([(0.0, T0 - 0.040), (0.082, T0 - 0.040), (0.086, T0 - 0.036), (0.086, T0 - 0.029)], 18, "metal", ang=35))
    for i in range(6):
        a = rad(60 * i + 30)
        g.append(place(hexbolt(0.0125, None, "metal", False), (0.062 * math.cos(a), T0 - 0.040, 0.062 * math.sin(a)), (0, -1, 0)))
    t = gk.ringwords("NOT THIS END", "white", ANTON, 0.100, 0.036, 0.330, 0.0008)
    g.append(t.xf(gk.back(0, T0 - 0.030, 0)))
    return join(g)


def shell_(c0, c1, r=0.071, tail=0.0):
    """Spare ball shell standing on its lift cup."""
    p = [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(-0.95, PI / 2, 8)]
    p[-1] = (0.0, r)
    g = [lathe(p[:3], 13, c0, caps=NO, ang=80, wear=0.3), lathe(p[2:4], 13, c1, caps=NO, ang=80, wear=0.3), lathe(p[3:], 13, c0, caps=NO, ang=80, wear=0.3)]
    g.append(lathe([(r * 0.58, -r * 1.05), (r * 0.62, -r * 0.78)], 11, "paper", caps=NO, ang=40))
    q = [(0, 0, r - 0.002), (0.006, 0.004, r + 0.016), (0.026, 0.010, r + 0.028), (0.046, 0.004, r + 0.016), (0.052, -0.004, r - 0.004)]
    g.append(gk.cable(q, 0.0042, 5, 2, "paper"))
    g.append(gk.band([((r + 0.001) * math.cos(t), 0, (r + 0.001) * math.sin(t)) for t in np.linspace(-0.8, PI + 0.8, 11)], 0.007, 0.002, "paper", False, 0.1, up=(0, 1, 0)).rot("z", 35))
    return join(g)


def carriage():
    g = [tongue(0.054, 0.072, 0.058)]
    # floor board and steel shoe
    g.append(gk.patina(gk.dice(box(0.392, 0.960, 0.024, 0.004, 1, "wood"), (), (-0.24, 0.0, 0.24)), 0.002, 7, 2).move(0, -0.120, 0.070))
    g.append(box(0.130, 0.190, 0.008, 0.002, 1, "metal").move(0, 0, 0.0545))
    for x in (-0.050, 0.050):
        for y in (-0.074, 0.074):
            g.append(place(bolt(0.013, 0.009, "metal"), (x, y, 0.0505), (0, 0, -1)))
    # stepped cheeks
    def top(y):
        return AX + y * SL - 0.072
    o = [(-0.275, 0.082), (0.335, 0.082), (0.352, 0.100), (0.352, top(0.352)), (0.230, top(0.230)), (0.0, top(0.0)), (-0.160, top(-0.160)), (-0.160, top(-0.160) - 0.030), (-0.230, top(-0.160) - 0.030), (-0.230, top(-0.160) - 0.062), (-0.275, top(-0.160) - 0.062)]
    for s in (-1, 1):
        x0, x1 = sorted((s * 0.166, s * 0.194))
        g.append(gk.patina(gk.dice(xplate(ccw(np.array(o)), x0, x1, 0.004, mat="wood"), (), (-0.10, 0.05, 0.14, 0.25), (0.165, 0.245)), 0.0015, 8, 5 + s))
        for y, z in ((-0.215, 0.106), (0.010, 0.120), (0.290, 0.130), (0.290, 0.300)):
            g.append(place(join(lathe([(0.021, 0), (0.021, 0.004)], 10, "metal", caps=(False, True)), hexbolt(0.0135, None, "metal", False).move(0, 0, 0.003)), (s * 0.194, y, z), (s, 0, 0)))
        # iron strap along the top edge
        q = [(s * 0.180, y, top(y) + 0.0035) for y in (-0.150, 0.0, 0.345)]
        g.append(gk.band(q, 0.022, 0.006, "metal", False, up=(1, 0, 0)))
    # wedge that holds the elevation
    g.append(xplate(ccw(np.array([(0.120, 0.084), (0.300, 0.084), (0.300, 0.250), (0.270, 0.250)])), -0.110, 0.110, 0.003, mat="wood"))
    # ready rack
    y0, y1 = -0.600, -0.305
    for s in (-1, 1):
        g.append(box(0.016, y1 - y0, 0.070, 0.003, 1, "wood").move(s * 0.236, (y0 + y1) / 2, 0.112))
    for y in (y0 + 0.006, y1 - 0.004):
        g.append(box(0.488, 0.014, 0.062, 0.003, 1, "wood").move(0, y, 0.108))
    g.append(box(0.470, y1 - y0, 0.014, 0.002, 1, "wood").move(0, (y0 + y1) / 2, 0.084))
    cols = [("red", "yellow"), ("white", "red"), ("yellow", "red"), ("white", "accent"), ("yellow", "trim"), ("red", "white")]
    rnd = random.Random(4)
    for i in range(6):
        x, y = (i % 3 - 1) * 0.151, -0.382 - 0.143 * (i // 3)
        g.append(shell_(*cols[i]).rot("z", rnd.uniform(0, 360)).rot("x", rnd.uniform(-9, 9)).move(x, y, 0.166))
    return join(g)


def igniter():
    """Servo with a kitchen match, matchbox taped on, fuse out of the touch-hole."""
    g = []
    c, s_ = math.cos(rad(EL)), math.sin(rad(EL))

    def on(t, a, r=RO):
        """Point on the tube: t along it, a round it from the top."""
        p = np.array((r * math.sin(rad(a)), t, r * math.cos(rad(a))))
        return np.array((p[0], p[1] * c - p[2] * s_, p[1] * s_ + p[2] * c + AX))

    # touch-hole and fuse
    h = on(-0.215, 0)
    n = on(-0.215, 0, 1.0 + RO) - h
    g.append(place(lathe([(0.017, 0), (0.017, 0.007), (0.011, 0.010), (0.007, 0.010), (0.007, 0.004)], 10, "brass", caps=NO, ang=35), h, n))
    g.append(gk.cable([h, h + n * 0.036, h + n * 0.052 + (0.022, -0.016, 0), h + n * 0.036 + (0.052, -0.026, 0), h + n * 0.050 + (0.080, -0.010, 0.0), h + n * 0.078 + (0.092, 0.010, 0.0)], 0.0056, 5, 4, "white"))
    # servo on the left cheek, match in its horn
    base = np.array((-0.225, -0.075, 0.190))
    g.append(gk.band(fillet([(-0.196, -0.110, 0.146), (-0.196 - 0.062, -0.110, 0.146), (-0.196 - 0.062, -0.110, 0.232), (-0.196, -0.110, 0.232)], 0.006, 1), 0.018, 0.0035, "trim", False, 0.1, up=(0, 1, 0)))
    sh = base + np.array((-0.071, 0.042, 0))
    tip = on(-0.200, -14, RO + 0.070)
    horn = -math.degrees(math.atan2(tip[2] - sh[2], tip[1] - sh[1]))
    g.append(gk.servo("plastic", horn).scale(0.92, 0.92, 0.92).xf(T(*base), R("y", -90)))
    m0 = sh + (tip - sh) * 0.10
    g.append(rod(m0, tip - (tip - sh) * 0.06, 0.0070, 4, "wood"))
    d = unit(tip - sh)
    g.append(place(lathe([(0.0075, -0.026), (0.0115, -0.014), (0.0125, 0.000), (0.0090, 0.012), (0, 0.017)], 8, "red", caps=NO, ang=70), tip - d * 0.004, d))
    g.append(gk.ziptie([sh + (0.0, 0, 0) + d * 0.055 + q for q in (np.array((-0.012, -0.010, 0)), np.array((0.012, -0.010, 0)), np.array((0.012, 0.012, 0)), np.array((-0.012, 0.012, 0)))], 0.010, 0.003, "white", 0.03))
    # matchbox on the right cheek
    b = [box(0.044, 0.180, 0.104, 0.002, 1, "yellow"), box(0.038, 0.016, 0.094, mat="paper").move(0, 0.094, 0)]
    for s in (-1, 1):
        b.append(box(0.0445, 0.176, 0.001, mat="trim").move(0, 0, s * 0.0522))
    b.append(flat([(-0.080, -0.044), (0.080, -0.044), (0.080, 0.044), (-0.080, 0.044)], "red", 0.0).xf(gk.side(1, 0.0228, 0, 0)))
    b.append(gk.words("SAFETY", "white", ANTON, w=0.104, h=0.046, z=0).xf(gk.side(1, 0.0236, 0, 0.014)))
    b.append(gk.words("MATCHES", "yellow", ANTON, w=0.090, h=0.022, z=0).xf(gk.side(1, 0.0236, 0, -0.026)))
    g.append(join(b).move(0.217, 0.130, 0.176))
    for y in (0.058, 0.202):
        q = fillet([(0.194, y, 0.118), (0.2415, y, 0.121), (0.2415, y, 0.231), (0.194, y, 0.234)], 0.004, 1)
        g.append(gk.band(q, 0.020, 0.0025, "fabric", False, 0.4, up=(0, 1, 0)))
    # receiver lead
    g.append(gk.cable([base + (0.0, -0.090, 0.02), base + (0.0, -0.120, 0.0), base + (0.010, -0.140, -0.060), base + (0.030, -0.180, -0.094)], 0.0060, 5, 3, "red"))
    g.append(gk.cable([base + (-0.016, -0.090, 0.02), base + (-0.016, -0.124, 0.0), base + (-0.006, -0.146, -0.060), base + (0.016, -0.186, -0.094)], 0.0060, 5, 3, "yellow"))
    return join(g)


def main():
    gk.reset()
    parts = [tube_().rot("x", EL).move(0, 0, AX), carriage(), igniter()]
    barrel = join(parts).move(0, 0, ZP)
    mz = np.array((0, T1 * math.cos(rad(EL)), ZP + AX + T1 * math.sin(rad(EL))))
    write_gun("firework_mortar", pintle(ZP, 0.115, inner=0.078), barrel, (0, 0, ZP), mz)


if __name__ == "__main__":
    main()
