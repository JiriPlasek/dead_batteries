"""Everything the guns throw: one file, one node per projectile, origin in the middle, nose at +Y."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402
from coffin import coffin  # noqa: E402
from finger import finger  # noqa: E402
from fireworks import rocket  # noqa: E402
from sawblade import disc  # noqa: E402
import sdf  # noqa: E402


def centred(g, y=True):
    a, b = g.bounds()
    c = (a + b) / 2
    return g.move(-c[0], -c[1] if y else 0, -c[2])


def lettering(t, mat, fnt, w, h=None, res=1):
    g = fit(gk.text(t, 1.0, 0.001, mat, res, 0.0, "CENTER", fnt).filter(lambda c, n: n[2] > 0.5), w=w, h=h).wear(-1)
    g.v[:, 2] = 0.0
    return g


def fire_rocket():
    return rocket(0.37, 0.050, 0.33, 0, 14, True, True).move(0, -0.02, 0)


def missile():
    """Hobby rocket with a doorbell camera for an eye."""
    r, n = 0.052, 16
    g = [ylathe([(r, -0.330), (r, 0.180)], n, "white", wear=0.5)]
    for y0, y1, m in ((-0.300, -0.275, "red"), (-0.060, -0.045, "trim"), (0.140, 0.182, "red")):
        g.append(ylathe([(r * 1.012, y0), (r * 1.012, y1)], n, m, wear=0.5))
    # nose: ogive with a camera in the tip
    p = [(r * 1.02, 0.180)] + [(r * 1.02 * math.cos(t) ** 0.85, 0.180 + 0.200 * math.sin(t)) for t in np.linspace(0.2, 1.12, 5)]
    g.append(ylathe(p, n, "red", ang=50))
    y = p[-1][1]
    g.append(ylathe([(0.0285, y - 0.006), (0.0300, y + 0.004), (0.0260, y + 0.010), (0.0230, y + 0.010)], 14, "chrome", ang=35))
    g.append(ylathe([(0.0235, y + 0.006), (0.0190, y + 0.018), (0.0105, y + 0.025), (0, y + 0.027)], 14, "glass", ang=80, wear=0))
    # tail
    g.append(ylathe([(0, -0.372), (0.018, -0.372), (0.026, -0.394), (0.031, -0.394), (0.022, -0.360), (0.034, -0.345), (r, -0.330)], n, "metal", ang=35))
    fin = rounded([(r * 0.9, -0.335), (0.150, -0.385), (0.150, -0.300), (r * 0.9, -0.160)], [0.002, 0.012, 0.018, 0.002], 2)
    can = rounded([(r * 0.9, 0.055), (0.098, 0.040), (0.098, 0.075), (r * 0.9, 0.130)], [0.002, 0.006, 0.008, 0.002], 1)
    for i in range(4):
        a = 45 + 90 * i
        g.append(zplate(ccw(fin), -0.004, 0.004, 0.0015, mat="red").rot("y", a))
        g.append(zplate(ccw(can), -0.003, 0.003, 0.001, mat="metal").rot("y", a))
        g.append(box(0.012, 0.120, 0.014, 0.003, 1, "metal").move(r + 0.003, -0.245, 0).rot("y", a))
    for s in (1, -1):
        g.append(gk.wrap_y(lettering("RETURN TO SENDER", "trim", BEBAS, 0.170, 0.040).rot("z", 90 * s).move(0, 0.047, 0), r + 0.0012, 0.03, -90 * s))
    # battery taped on, with its lead
    g.append(box(0.040, 0.110, 0.026, 0.004, 1, "accent").move(0, -0.160, r + 0.012))
    g.append(gk.tape([gk.ring_y(r + 0.0015, yy, 14, 0, 0) + np.array([(0, 0, 0.026 * max(0.0, math.sin(TAU * i / 14)) ** 4) for i in range(14)]) for yy in (-0.185, -0.178)], 0.002, "trim", seed=3, skew=0.004))
    g.append(gk.cable([(0.004, -0.106, r + 0.014), (0.006, -0.080, r + 0.020), (0.010, -0.050, r + 0.006), (0.006, 0.120, r + 0.004), (0, 0.235, r * 0.92)], 0.0042, 4, 3, "yellow"))
    return join(g)


def sawblade():
    return disc(0.350, 20, 0.012, "red", True, True)


def dynamite():
    r, n = 0.046, 14
    g = [ylathe([(0.0, -0.210), (r * 0.55, -0.212), (r * 0.80, -0.222), (r * 0.95, -0.222), (r, -0.212), (r, 0.142), (r * 0.95, 0.152), (r * 0.80, 0.152), (r * 0.55, 0.142), (0.0, 0.140)], n, "red", ang=40)]
    # overlapping wrap seam and pale label
    g.append(yplate([(-0.004, r * 0.97), (0.016, r * 0.945), (0.016, r * 0.985), (-0.004, r * 1.02)], -0.210, 0.140, 0, mat="red"))
    g.append(ylathe([(r * 1.012, -0.128), (r * 1.016, -0.125), (r * 1.016, 0.062), (r * 1.012, 0.065)], n, "paper", wear=0.6))
    for s in (1, -1):
        g.append(gk.wrap_y(lettering("TNT", "trim", SLAB, 0.140, 0.064).rot("z", 90 * s).move(0, -0.032, 0), r * 1.016 + 0.0008, 0.02, -90 * s))
    for y in (-0.178, 0.088):
        g.append(gk.tape([gk.ring_y(r + 0.0004, y - 0.012, n), gk.ring_y(r + 0.0004, y + 0.012, n)], 0.0018, "trim", seed=int(abs(y) * 1000), skew=0.003))
    # crimped cap and safety fuse
    g.append(ylathe([(0.0150, 0.138), (0.0150, 0.160), (0.0105, 0.164), (0.0105, 0.170), (0.0140, 0.174), (0.0, 0.176)], 10, "copper", ang=35))
    g.append(gk.cable([(0, 0.170, 0), (0.004, 0.200, 0.004), (0.026, 0.232, 0.022), (0.016, 0.262, 0.050), (-0.016, 0.276, 0.060)], 0.0066, 6, 4, "fabric"))
    return centred(join(g))


def rock():
    """Something from the driveway: noise plus a few cleaved faces."""
    import bmesh
    rnd = np.random.RandomState(11)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.17)
    v = np.array([q.co[:] for q in bm.verts])
    d = v / np.linalg.norm(v, axis=1)[:, None]
    r = np.ones(len(v))
    for i in range(7):
        w = rnd.uniform(-1, 1, 3) * (1.2 + 0.5 * i)
        r += 0.10 / (1 + 0.45 * i) * np.sin(d @ w * 1.8 + rnd.uniform(0, TAU))
    v = v * r[:, None] * (0.98, 1.10, 0.80)
    for i in range(13):
        nn = unit(rnd.normal(size=3))
        lim = np.quantile(v @ nn, rnd.uniform(0.80, 0.95))
        o = v @ nn - lim
        v = v - np.where(o > 0, o, 0)[:, None] * nn * 0.96
    v += rnd.normal(size=v.shape) * 0.0014
    for q, p in zip(bm.verts, v):
        q.co = p
    g = k.from_bm(bm)
    g = Geo(g.v, g.f, "fabric", 24.0, 1.0)
    g = decimate(g, 0.40) if len(g.f) > 520 else g
    g = Geo(g.v, g.f, "fabric", 24.0, 1.0)
    a, b = g.bounds()
    q = 0.35 / (b - a).max()
    return centred(g.scale(q, q, q))


def glob():
    """Molten glue in flight: heavy at the front, dragging strings."""
    def fn(p):
        d = sdf.ellipsoid(p, (0, 0.085, 0), (0.105, 0.094, 0.098))
        d = sdf.smin(d, sdf.ball(p, (0.050, 0.020, 0.036), 0.056), 0.04)
        d = sdf.smin(d, sdf.ball(p, (-0.060, 0.040, -0.030), 0.050), 0.04)
        d = sdf.smin(d, sdf.capsule(p, (0.004, 0.0, 0.0), (0.014, -0.125, 0.022), 0.058, 0.013), 0.05)
        d = sdf.smin(d, sdf.ball(p, (0.013, -0.090, 0.018), 0.030), 0.03)
        d = sdf.smin(d, sdf.capsule(p, (0.014, -0.120, 0.022), (0.020, -0.185, 0.034), 0.012, 0.009), 0.02)
        d = sdf.smin(d, sdf.ball(p, (0.021, -0.196, 0.036), 0.019), 0.012)
        d = sdf.smin(d, sdf.capsule(p, (-0.066, 0.010, -0.034), (-0.076, -0.100, -0.020), 0.030, 0.009), 0.04)
        d = sdf.smin(d, sdf.ball(p, (-0.077, -0.112, -0.018), 0.017), 0.012)
        return d + sdf.noise(p, 0.006, 26.0, 5, 2)
    return centred(sdf.surface(fn, (-0.16, -0.24, -0.15), (0.16, 0.21, 0.15), 0.008, 600, "white", wear=0))


def papers():
    """Decree in triplicate, folded in three, coming open in the wind."""
    g = []
    w = 0.118
    for i in range(3):
        o = 0.0055 * i
        op = 0.050 + 0.012 * i
        prof = fillet([(-0.092 + 0.004 * i, 0.016 + o * 0.4), (w - 0.004 - o, 0.013 + o * 0.4), (w - o * 0.4, 0.0 - o), (-w + o * 0.3, 0.0 - o), (-w + o * 0.3, 0.024 + o), (0.030, 0.034 + op * 0.55 + o), (0.112 + 0.010 * i, 0.030 + op * 1.25 + o)],
                      [0, 0.005, 0.005, 0.006, 0.008, 0.10, 0], 1)
        ys = np.linspace(-0.250, 0.250, 6) + 0.009 * (i - 1)
        v = []
        m = len(prof)
        s = np.cumsum(np.r_[0, np.linalg.norm(np.diff(prof, axis=0), axis=1)])
        for y in ys:
            lift = smoothstep(s[-1] * 0.62, s[-1], s)
            z = prof[:, 1] + lift * (0.030 * math.sin(5.5 * y + 0.8 + 0.5 * i) + 0.10 * y) + 0.004 * math.sin(9 * y + i)
            v += [(prof[j, 0] + lift[j] * 0.020 * math.sin(6 * y + i), y, z[j]) for j in range(m)]
        f = [(a * m + j, a * m + j + 1, (a + 1) * m + j + 1, (a + 1) * m + j) for a in range(len(ys) - 1) for j in range(m - 1)]
        sh = Geo(v, f, "paper", 40.0, 0.3)
        g.append(thicken(sh, 0.0026))
        if i == 2:
            top, tp, tm = v, prof, m
    # print on the top panel: sample the sheet so the lines follow it
    prof = tp
    s = np.cumsum(np.r_[0, np.linalg.norm(np.diff(prof, axis=0), axis=1)])
    V = np.array(top).reshape(6, tm, 3)
    ys = V[:, 0, 1]
    s0 = s[np.argmin(np.abs(prof[:, 0] + w) + np.abs(prof[:, 1] - 0.05))]

    def on(u, y):
        """Point on the top panel: u across from the fold, y along."""
        a = np.clip(np.searchsorted(ys, y) - 1, 0, 4)
        t = (y - ys[a]) / (ys[a + 1] - ys[a])
        row = V[a] * (1 - t) + V[a + 1] * t
        q = s0 + u
        return np.array([np.interp(q, s, row[:, c]) for c in range(3)])

    def put(art, u0, y0):
        """art: flat piece, x to the reader's right (= -y), y up the page (= +u, away from the fold)."""
        q = art.copy()
        vv = []
        for x, yy, z in art.v:
            p = on(u0 + yy, y0 - x)
            e = 0.004
            nn = unit(np.cross(on(u0 + yy, y0 - x + e) - p, on(u0 + yy + e, y0 - x) - p))
            nn = nn if nn[2] > 0 else -nn
            vv.append(p + nn * (0.0026 + z))
        q.v = np.array(vv)
        fn, _ = q.normals()
        q.f = [c[::-1] if fn[i][2] < 0 else c for i, c in enumerate(q.f)]
        return q

    g.append(put(gk.slice_x(lettering("DIVORCE", "trim", OLDFACE, 0.320, 0.064), 0.08), 0.166, 0.055))
    rnd = random.Random(2)
    for i in range(4):
        x0, x1 = -0.160, 0.160 - (rnd.uniform(0.02, 0.12) if i in (1, 3) else 0.0)
        a = Geo([(x, y, 0) for y in (-0.0028, 0.0028) for x in np.linspace(x0, x1, 5)], [(j, j + 1, 6 + j, 5 + j) for j in range(4)], "trim", 30, -1)
        g.append(put(a, 0.108 - 0.024 * i, 0.055))
    # red tape and a seal
    top_ = [on(u, -0.178) + (0, 0, 0.0035) for u in (0.004, 0.060, 0.120, 0.180, 0.222)]
    loop = [tuple(q) for q in top_] + [(w + 0.004, -0.178, 0.045), (w + 0.004, -0.178, -0.013), (-w - 0.004, -0.178, -0.013), (-w - 0.004, -0.178, 0.026)]
    g.append(gk.band(loop, 0.020, 0.0018, "red", True, 0.2, up=(0, 1, 0)))
    c = on(0.150, -0.178)
    seal = join(lathe([(0.034, 0), (0.035, 0.005), (0.028, 0.009), (0.022, 0.007), (0, 0.007)], 11, "red", caps=NO, ang=40))
    seal = gk.patina(seal, 0.003, 60, 3)
    nn = unit(np.cross(on(0.150, -0.168) - c, on(0.160, -0.178) - c))
    g.append(place(seal, c + (0, 0, 0.003), nn if nn[2] > 0 else -nn))
    return centred(join(g))


def mortar_shell():
    """Ball shell: papered sphere, string, lifting charge below."""
    r = 0.150
    cy = 0.075
    p = [(r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(-1.05, PI / 2, 11)]
    p[-1] = (0.0, cy + r)
    g = [ylathe(p[:4], 18, "red", ang=80), ylathe(p[3:6], 18, "yellow", ang=80), ylathe(p[5:], 18, "red", ang=80)]
    for i in range(3):       # string, three times round
        a = 60 * i + 15
        t = np.linspace(-1.0, PI + 1.0, 17)
        g.append(gk.band([((r + 0.002) * math.cos(q), cy + (r + 0.002) * math.sin(q), 0) for q in t], 0.012, 0.004, "paper", False, 0.2, up=(0, 0, 1)).rot("y", a))
    g.append(ylathe([(0.026, cy + r - 0.004), (0.025, cy + r + 0.004), (0.014, cy + r + 0.009), (0, cy + r + 0.010)], 10, "paper", ang=40))
    # lifting charge
    y0 = -0.215
    g.append(ylathe([(0, y0 + 0.006), (0.060, y0 + 0.004), (0.066, y0 - 0.002), (0.078, y0 - 0.002), (0.082, y0 + 0.004), (0.082, y0 + 0.140), (0.092, y0 + 0.158)], 16, "paper", ang=35))
    g.append(ylathe([(0.0835, y0 + 0.020), (0.0835, y0 + 0.070)], 16, "red", wear=0.4))
    star = []
    for i in range(10):
        q = 0.036 if i % 2 == 0 else 0.0155
        star.append((q * math.sin(PI * i / 5), q * math.cos(PI * i / 5)))
    for i in range(3):       # star print on the ball
        s = flat(star, "yellow", 0)
        m = place(s, (0, 0, r + 0.0022), (0, 0, 1)).rot("x", -30).rot("y", 60 * 2 * i + 45)
        g.append(m.move(0, cy, 0))
    g.append(gk.cable([(0.030, y0 + 0.004, 0.020), (0.050, y0 - 0.014, 0.050), (0.092, y0 + 0.020, 0.062), (0.108, y0 + 0.090, 0.066), (0.118, y0 + 0.150, 0.070), (0.105, y0 + 0.180, 0.066)], 0.0062, 5, 4, "fabric"))
    return centred(join(g))


def nail():
    """Round wire nail; hundreds fly at once, so it is cheap."""
    r = 0.0125
    p = [(0.0, -0.177), (0.027, -0.176), (0.029, -0.168), (r, -0.158), (r, -0.146), (r * 0.80, -0.143), (r, -0.139), (r, 0.126), (0.0, 0.172)]
    return centred(ylathe(p, 8, "metal", ang=50))


def wasp():
    """300 triangles of bad temper."""
    n = 7
    g = []
    def seg(p, m):
        return ylathe(p, n, m, ang=70, wear=0)
    # abdomen, striped, on a thread of a waist
    st = [(0.0060, 0.020), (0.0260, 0.000), (0.0400, -0.032), (0.0410, -0.066), (0.0330, -0.104), (0.0190, -0.138), (0.0030, -0.172)]
    for i in range(6):
        g.append(seg([st[i + 1], st[i]], "yellow" if i % 2 else "trim"))
    ab = join(g).rot("x", 14).move(0, 0, 0.0)
    g = [ab]
    g.append(seg([(0.0, 0.010), (0.028, 0.026), (0.037, 0.052), (0.026, 0.080), (0.0, 0.088)], "trim"))
    g.append(seg([(0.0, 0.082), (0.033, 0.094), (0.026, 0.116), (0.0, 0.124)], "yellow").scale(1.25, 1, 1.0).move(0, 0, -0.008))
    for s in (-1, 1):
        g.append(ball(0.015, 5, 3, "glass").scale(0.7, 1, 1.35).move(s * 0.034, 0.106, 0.000).wear(0))
        # wings: two each side, one-sided pairs so they show from both sides
        for (a, ln, w, y) in ((16, 0.185, 0.050, 0.050), (44, 0.130, 0.040, 0.030)):
            p = [(0.0, 0.0), (ln * 0.55, w * 0.50), (ln * 0.95, w * 0.35), (ln, -w * 0.05), (ln * 0.70, -w * 0.50)]
            f = flat(p, "accent", 0.0)
            wg = join(f, Geo(f.v - (0, 0, 0.0016), [q[::-1] for q in f.f], "accent", 30, -1))
            wg = wg.rot("z", -a).rot("y", -15).move(0.014, y, 0.036)
            g.append(wg if s > 0 else wg.mirror())
    # legs: bent slivers
        for y0, y1, z1 in ((0.066, 0.090, -0.070), (0.050, 0.010, -0.088), (0.034, -0.075, -0.086)):
            a, b, c = np.array((s * 0.024, y0, -0.022)), np.array((s * 0.074, lerp(y0, y1, 0.4), -0.020)), np.array((s * 0.092, y1, z1))
            e = np.array((0, 0.0045, 0))
            for p, q in ((a, b), (b, c)):
                u = np.array((0.0, 0, 0.0045)) if p is a else np.array((0.0045 * s, 0, 0))
                g.append(gk.outward(Geo([p + e, p - e, p + u, q + e * 0.6, q - e * 0.6, q + u * 0.6], [(0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], "trim", 60, -1), None, q - p))
        # feelers
        p, q = np.array((s * 0.012, 0.114, 0.012)), np.array((s * 0.050, 0.150, 0.040))
        e, u = np.array((0.003, 0, 0)), np.array((0, 0, 0.004))
        g.append(gk.outward(Geo([p + e, p - e, p + u, q], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], "trim", 60, -1), None, q - p))
    # sting
    g.append(ylathe([(0.0, -0.206), (0.0040, -0.166)], 4, "trim", wear=0).rot("x", 14))
    return centred(join(g))


def big_finger():
    g = finger(6.0, 5450, 420)
    a, b = g.bounds()
    return g.move(-(a[0] + b[0]) / 2, -(a[1] + b[1]) / 2, -(a[2] + b[2]) / 2)


def main():
    gk.reset()
    O = (0, 0, 0)
    bx, lid, hinge = coffin(1.6)
    zc = 0.355 / 2
    nodes = {
        "rocket": (centred(fire_rocket()), O, None), "missile": (centred(missile()), O, None), "sawblade": (sawblade(), O, None),
        "dynamite": (dynamite(), O, None), "rock_thrown": (rock(), O, None), "glob": (glob(), O, None), "papers": (papers(), O, None),
        "mortar_shell": (mortar_shell(), O, None), "nail": (nail(), O, None), "wasp": (wasp(), O, None), "finger": (big_finger(), O, None),
        "coffin": (bx.move(0, 0, -zc), O, None), "coffin_lid": (lid.move(0, 0, -zc), hinge - (0, 0, zc), "coffin"),
    }
    gk.write_nodes("projectiles", nodes, folder=k.OUT_GUNS)


if __name__ == "__main__":
    main()
