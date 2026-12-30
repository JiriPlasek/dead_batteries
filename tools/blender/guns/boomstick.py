"""Boomstick: a side-by-side shotgun that met a hacksaw at both ends. Rabbit-ear hammers, taped grip, a leather cuff of shells."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402

ZP = 0.215
AX = 0.165
XB = 0.0485   # half the distance between the bores
Y1 = 0.745


def barrels():
    g = []
    for x in (-1, 1):
        o = ylathe([(0.050, -0.020), (0.0565, -0.012), (0.0565, 0.060), (0.0530, 0.150), (0.0470, 0.40), (0.0445, Y1), (0.0355, Y1)], 20, "metal", ang=40)
        o.m = [("chrome" if i // 20 == 5 else "metal") for i in range(len(o.f))]
        inner = ylathe([(0.0355, Y1), (0.0355, 0.42), (0.0, 0.42)], 20, "trim", ang=40)
        b = join(o, inner)
        # nobody checked that the saw cut was square
        y = b.v[:, 1]
        t = smoothstep(0.60, Y1, y)
        b.v[:, 1] += t * ((b.v[:, 0] * x) * 0.10 * x + b.v[:, 2] * -0.14 + 0.0012 * np.sin(np.arctan2(b.v[:, 2], b.v[:, 0]) * 5 + x))
        g.append(b.move(x * XB, 0, AX))
    top = yplate(rounded([(-0.0135, 0.0), (0.0135, 0.0), (0.0105, 0.030), (-0.0105, 0.030)], 0.003, 1), 0.0, 0.715, 0.002, mat="metal")
    g.append(top.move(0, 0, AX + 0.026))
    g.append(yplate(rrect(0.030, 0.020), 0.38, 0.715, 0.002, mat="metal").move(0, 0, AX - 0.032))
    # foresight: a wood screw
    g.append(join(lathe([(0.0045, 0), (0.0045, 0.018), (0.0115, 0.026), (0.0105, 0.031), (0, 0.031)], 8, "brass", caps=NO, ang=40), box(0.021, 0.0035, 0.002, 0, mat="trim").move(0, 0, 0.031))
             .xf(T(0.002, 0.690, AX + 0.056), R("y", 7), R("z", 25)))
    return join(g)


def forend():
    """Wooden splinter forend with a checkered panel on both sides."""
    secs = []
    for y, w, zb, r in ((0.075, 0.150, 0.066, 0.028), (0.110, 0.176, 0.056, 0.034), (0.260, 0.180, 0.053, 0.036), (0.370, 0.168, 0.058, 0.034), (0.425, 0.120, 0.074, 0.026), (0.440, 0.080, 0.092, 0.012)):
        zt = AX + 0.010
        p = fillet([(-w / 2, zt), (-w / 2, zb), (w / 2, zb), (w / 2, zt)], r, 3)
        secs.append([(x, y, z) for x, z in p])
    g = [loft(secs, closed=True, mat="wood", ang=50)]
    if (g[0].normals()[0][3] @ (g[0].v[list(g[0].f[3])].mean(0) - (0, 0.25, 0.12))) < 0:
        g[0].f = [q[::-1] for q in g[0].f]
    # chequering: crossing ribs
    for s in (-1, 1):
        for i in range(7):
            for d in (-1, 1):
                y0 = 0.150 + i * 0.0235
                a, b = (y0, AX - 0.076), (y0 + d * 0.040, AX - 0.030)
                if not 0.125 < b[0] < 0.325:
                    continue
                g.append(rod((s * 0.0895, a[0], a[1]), (s * 0.0895, b[0], b[1]), 0.0030, 3, "wood", wear=0))
    g.append(yplate(rounded([(-0.030, 0.070), (0.030, 0.070), (0.036, AX - 0.040), (-0.036, AX - 0.040)], 0.010, 2), 0.432, 0.452, 0.003, mat="metal"))
    g.append(capscrew(0.009, "metal", 6).rot("x", -90).move(0, 0.452, 0.096))
    return join(g)


def action():
    out = rounded([(0.050, AX - 0.030), (0.000, AX - 0.030), (-0.022, AX + 0.066), (-0.070, AX + 0.062), (-0.180, AX + 0.034), (-0.262, AX + 0.030), (-0.262, AX - 0.056), (-0.200, AX - 0.080),
                   (-0.050, AX - 0.092), (0.040, AX - 0.100), (0.062, AX - 0.070)], [0.004, 0.004, 0.012, 0.03, 0.05, 0.01, 0.02, 0.04, 0.05, 0.02, 0.02], 2)
    g = [shell(out, 0.158, 0.013, 2, "metal")]
    for x in (-1, 1):
        # fences behind the barrels
        g.append(ball(0.0565, 14, 8, "metal").filter(lambda c, n: c[1] < 0.004).scale(1, 0.95, 1).move(x * XB, -0.018, AX + 0.002))
        # side lock with screws and a border
        lock = rounded([(-0.034, AX - 0.058), (-0.034, AX + 0.004), (-0.082, AX + 0.030), (-0.150, AX + 0.022), (-0.240, AX - 0.004), (-0.262, AX - 0.022), (-0.240, AX - 0.042), (-0.150, AX - 0.062)], 0.016, 2)
        q = xplate(lock, 0, 0.0075, 0.004, mat="metal")
        g.append((q if x > 0 else q.mirror("x")).move(x * 0.079, 0, 0))
        for y, z, r in ((-0.060, AX - 0.038, 0.0095), (-0.205, AX - 0.026, 0.0095), (-0.170, AX - 0.044, 0.007), (0.028, AX - 0.074, 0.012)):
            d = 0.0865 if y < 0 else 0.079
            s = join(lathe([(r, 0), (r * 0.85, r * 0.45), (0, r * 0.45)], 9, "metal", caps=NO, ang=35), box(r * 1.7, r * 0.28, 0.001, 0, mat="trim").move(0, 0, r * 0.45).rot("z", 40 * y * 100))
            g.append(s.rot("y", 90 * x).move(x * d, y, z))
        # hammer, its screw and the nipple it falls on
        h = [(-0.013, -0.016), (0.014, -0.014), (0.021, 0.028), (0.036, 0.058), (0.040, 0.080), (0.022, 0.084), (0.006, 0.080), (-0.012, 0.096), (-0.046, 0.116), (-0.060, 0.112), (-0.040, 0.090),
             (-0.020, 0.058), (-0.021, 0.020)]
        ham = xplate(rounded(h, 0.007, 1), -0.0105, 0.0105, 0.004, mat="metal").xf(T(x * 0.0955, -0.128, AX + 0.014), R("x", 20))
        g.append(ham)
        g.append(box(0.024, 0.020, 0.004, 0.001, 1, "metal").xf(T(x * 0.0955, -0.128, AX + 0.014), R("x", 20), T(0, -0.050, 0.115), R("x", 24)))
        s = join(lathe([(0.014, 0), (0.012, 0.007), (0, 0.007)], 10, "brass", caps=NO, ang=35), box(0.022, 0.0035, 0.001, 0, mat="trim").move(0, 0, 0.007))
        g.append(s.rot("y", 90 * x).move(x * 0.106, -0.128, AX + 0.014))
        g.append(rod((x * 0.080, -0.060, AX + 0.052), (x * 0.0955, -0.078, AX + 0.066), 0.0085, 8, "brass", r2=0.0065))
    # opening lever on the top strap
    lev = rounded([(-0.013, -0.090), (0.010, -0.100), (0.016, -0.180), (0.032, -0.232), (0.024, -0.246), (0.000, -0.226), (-0.012, -0.180)], 0.008, 2)
    g.append(zplate(lev, 0, 0.011, 0.004, mat="metal").xf(T(0, 0, AX + 0.053), R("x", 7.5)))
    g.append(rivet(0.011, "metal", 8).move(-0.001, -0.108, AX + 0.050))
    # triggers and guard
    for x, y in ((-0.016, -0.100), (0.016, -0.150)):
        t = [(0.012, 0.010), (0.012, -0.012), (0.004, -0.034), (0.014, -0.056), (0.008, -0.062), (-0.006, -0.040), (-0.004, -0.012), (-0.008, 0.010)]
        g.append(xplate(rounded(t, 0.004, 1), x - 0.007, x + 0.007, 0.002, mat="brass").move(0, y, AX - 0.086))
    p = fillet([(0, -0.048, AX - 0.086), (0, -0.062, AX - 0.160), (0, -0.196, AX - 0.166), (0, -0.216, AX - 0.112), (0, -0.300, AX - 0.092)], [0, 0.03, 0.04, 0.03, 0], 4)
    g.append(gk.band(p, 0.028, 0.006, "metal", False, up=(1, 0, 0)))
    return join(g)


def stock():
    """What the saw left of the stock: a pistol grip."""
    st = [((0, -0.230, AX - 0.016), 0.118, 0.090, 3.4), ((0, -0.275, AX - 0.018), 0.110, 0.092, 2.9), ((0, -0.330, AX - 0.024), 0.090, 0.088, 2.4), ((0, -0.385, AX - 0.044), 0.082, 0.094, 2.5),
          ((0, -0.440, AX - 0.084), 0.084, 0.112, 2.8), ((0, -0.492, AX - 0.140), 0.088, 0.134, 3.0), ((0, -0.534, AX - 0.204), 0.092, 0.152, 3.2), ((0, -0.562, AX - 0.262), 0.092, 0.164, 3.2)]
    g = [limb(st, 18, "wood", ang=50, wear=0.8)]
    g[0].a[-2] = g[0].a[-1] = 20.0
    # sawn end: pale wood with its rings
    end = int(np.argmin([g[0].v[list(q)].mean(0)[1] if len(q) > 4 else 9 for q in g[0].f]))
    g[0].m[end] = "bone"
    q = g[0].v[list(g[0].f[end])]
    cen, nr = q.mean(0), g[0].normals()[0][end]
    side = np.array((1.0, 0, 0))
    down = unit(np.cross(nr, side))
    for i in range(5):
        rr = 0.034 + 0.024 * i
        o = cen + down * 0.085
        arc = [o + side * rr * math.cos(t) - down * rr * math.sin(t) + nr * 0.0006 for t in np.linspace(0.12, PI - 0.12, 12)]
        arc = [a for a in arc if abs(a[0]) < 0.041 and abs(float((a - cen) @ down)) < 0.074]
        if len(arc) > 2:
            g.append(sweep(arc, [(-0.0016, -0.0004), (0.0016, -0.0004), (0.0016, 0.0004), (-0.0016, 0.0004)], normals=np.tile(nr, (len(arc), 1)), mat="wood", wear=-1))
    # tape round the wrist, frayed
    c = np.array([s[0] for s in st], float)
    _, N, B, _, _ = gk.k.frames(c, up=(1, 0, 0))

    def sec(t):
        i = min(int(t), len(st) - 2)
        f = t - i
        p = lerp(c[i], c[i + 1], f)
        w, d, e = (lerp(st[i][j], st[i + 1][j], f) for j in (1, 2, 3))
        n, b = unit(lerp(N[i], N[i + 1], f)), unit(lerp(B[i], B[i + 1], f))
        q = sup(w * 1.01, d * 1.01, e, 16, PI / 16)
        return p + q[:, :1] * n + q[:, 1:2] * b

    g.append(tape([sec(t) for t in np.linspace(3.45, 6.25, 6)], 0.0045, "fabric", seed=8, skew=0.010))
    # hose clip over the crack
    p = sec(2.35)
    g.append(gk.band(p + unit(p - p.mean(0)) * 0.003, 0.024, 0.005, "chrome", up=unit(sec(2.5).mean(0) - sec(2.2).mean(0))))
    top = p[np.argmax(p[:, 2])]
    g.append(bevel(box(0.046, 0.026, 0.020, mat="chrome"), 0.004, 1).xf(T(0.004, top[1], top[2] + 0.012), R("x", 14)))
    g.append(rod((0.027, top[1], top[2] + 0.012), (0.044, top[1], top[2] + 0.012), 0.011, 6, "chrome"))
    g.append(tube([(0.046, -0.296, AX + 0.004), (0.0470, -0.325, AX - 0.010), (0.0425, -0.352, AX - 0.012), (0.0435, -0.392, AX - 0.042)], 0.0018, 3, mat="trim", wear=0))
    # brass plate
    m = np.array([[0, 0, 1, 0.0], [1, 0, 0, 0.0], [0, 1, 0, 0], [0, 0, 0, 1.0]])
    pl = join(zplate(rrect(0.066, 0.034, 0.008, 2), 0, 0.0035, 0.001, mat="brass"),
              fit(gk.text("NAN", 1.0, 0.001, "trim", 1, 0.0, "CENTER", OLDFACE).filter(lambda q, n: n[2] > 0.5), h=0.019).wear(-1).move(0, 0, 0.0030))
    g.append(pl.xf(T(0.0880, -0.110, AX - 0.024), m).move(0, 0, 0))
    return join(g)


def shell_cuff():
    """Leather loops with four cartridges on the left of the barrels."""
    r, ln = 0.036, 0.232
    one = lathe([(0.0, 0.0), (r * 0.30, 0.0), (r * 0.30, 0.003), (r * 1.08, 0.003), (r * 1.08, 0.010), (r * 0.98, 0.012), (r * 0.98, 0.066), (r * 0.955, 0.068), (r * 0.95, ln - 0.008), (r * 0.78, ln),
                 (r * 0.55, ln - 0.006), (0.0, ln - 0.010)], 14, "red", caps=NO, ang=40)
    k_ = 14
    for j in range(11):
        for i in range(k_):
            one.m[j * k_ + i] = "copper" if j < 1 else ("brass" if j < 7 else "red")
    one = one.rot("x", 180)
    g = []
    x = -0.150
    n = 4
    ys = [0.135 + 0.080 * i for i in range(n)]
    for i, y in enumerate(ys):
        g.append(one.move(x, y, AX + 0.105 + (0.018 if i == 1 else 0)))
    rr = r + 0.004
    for z in (AX + 0.030, AX - 0.062):
        p = [(x + r + 0.006, ys[0] - 0.056, z)]
        for y in ys:
            p += [(x + rr * math.cos(q), y + rr * math.sin(q), z) for q in np.linspace(-PI * 0.52, -PI * 1.48, 6)]
        p.append((x + r + 0.006, ys[-1] + 0.056, z))
        g.append(gk.band(np.array(p), 0.036, 0.0045, "fabric", False, 0.6, up=(0, 0, 1)))
    back = rounded([(ys[0] - 0.062, AX - 0.092), (ys[-1] + 0.062, AX - 0.092), (ys[-1] + 0.062, AX + 0.060), (ys[0] - 0.062, AX + 0.060)], 0.02, 2)
    g.append(xplate(back, x + r + 0.002, x + r + 0.010, 0.002, mat="fabric"))
    for y in (ys[0] - 0.048, ys[-1] + 0.048):
        for z in (AX + 0.030, AX - 0.062):
            g.append(rivet(0.0095, "brass", 7).rot("y", -90).move(x + r - 0.001, y, z))
    return join(g)


def mount():
    g = [tongue(0.044, 0.072, 0.058)]
    g.append(zplate(rounded([(-0.112, -0.052), (0.112, -0.052), (0.112, 0.335), (-0.112, 0.335)], 0.020, 2), 0.032, 0.046, 0.003, mat="metal"))
    for y in (0.062, 0.300):
        r = 0.055
        p = [(-0.108, y, 0.046)] + [(-XB + r * math.cos(q), y, AX + r * math.sin(q)) for q in np.linspace(PI * 1.02, PI * 0.5, 6)] + \
            [(XB + r * math.cos(q), y, AX + r * math.sin(q)) for q in np.linspace(PI * 0.5, -PI * 0.02, 6)] + [(0.108, y, 0.046)]
        g.append(gk.band(np.array(p), 0.032, 0.007, "metal", False))
        for x in (-1, 1):
            g.append(box(0.030, 0.032, 0.008, 0.002, 1, "metal").move(x * 0.099, y, 0.050))
            g.append(hexbolt(0.0125, None, "metal", False).move(x * 0.096, y, 0.054))
            g.append(nyloc(0.0125).rot("x", 180).move(x * 0.096, y, 0.032))
    # solenoid that pulls both triggers
    s = join(bevel(box(0.054, 0.100, 0.050, mat="trim"), 0.004, 1), box(0.058, 0.060, 0.054, 0.003, 1, "copper"), ylathe([(0.010, 0.045), (0.010, 0.088), (0.0, 0.088)], 8, "chrome", ang=40))
    g.append(s.xf(T(0, -0.300, AX - 0.158)))
    g.append(tube(fillet([(0, -0.214, AX - 0.158), (0, -0.186, AX - 0.146), (0, -0.180, AX - 0.128), (0, -0.096, AX - 0.128)], 0.012, 2), 0.0042, 5, mat="chrome"))
    g.append(gk.band(fillet([(-0.032, -0.300, AX - 0.188), (0.032, -0.300, AX - 0.188), (0.052, -0.300, AX - 0.03), (0.034, -0.300, AX + 0.030), (-0.034, -0.300, AX + 0.030), (-0.052, -0.300, AX - 0.03)], 0.012, 2, closed=True),
                     0.018, 0.004, "metal"))
    for i, m_ in enumerate(("red", "trim")):
        d = 0.012 * (i * 2 - 1)
        g.append(gk.cable([(d, -0.348, AX - 0.150), (0.030 + d, -0.380, AX - 0.172), (0.060 + d, -0.300, AX - 0.150), (0.070, -0.180 + d, AX - 0.120), (0.076, -0.060 + d, 0.052), (0.096, 0.030 + d, 0.052)], 0.0060, 5, 3, m_))
    return join(g)


def main():
    gk.reset()
    barrel = join([f() for f in (barrels, forend, action, stock, shell_cuff, mount)]).move(0, 0, ZP)
    write_gun("boomstick", pintle(ZP, 0.115, inner=0.078), barrel, (0, 0, ZP), (0, Y1 + 0.008, ZP + AX))


if __name__ == "__main__":
    main()
