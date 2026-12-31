"""Group 5, the corners: a pike in its case, first aid box, bin, paper balls, bin bag, extension leads, cups, darts (set corners). group_corners.py [ids] [--quick]

The first aid box and the bag are Poly Haven scans (medical_box, trashbag, both CC0); everything else is made here."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from roomkit import *       # noqa: E402,F401,F403
from roomkit import CM, M4, MM, Combo, Geo, Part, Prop, Sh, T, R, Vector, after, argv, bake, ball, bare, bounds, box, bpy, catmull, circle, cyl, dirty, fillet, flatmap, glass, grid, join, lathe, lin, lit, loft, \
    math, mm, np, painted, plastic, plate, printed, reset, rod, rrect, scan, sweep, torus, tube, wood, FRONT, PI, TAU         # noqa: E402
from group_paper import frame, screw         # noqa: E402
from mathutils import Matrix           # noqa: E402
from mathutils.bvhtree import BVHTree           # noqa: E402

rng = np.random.default_rng
MX = lambda m: Matrix([list(q) for q in np.asarray(m, float)])                  # noqa: E731


class Net:
    """Surfaces that keep a picture map of their own, seams and all: add(us, vs, fn(u, v) -> mm); du x dv faces out."""

    def __init__(self, mat):
        self.mat, self.V, self.UV, self.F, self.B = mat, [], [], [], []

    def add(self, us, vs, fn, both=False, flip=False):
        k, n = len(self.V), len(vs)
        self.V += [tuple(float(q) for q in fn(u, v)) for u in us for v in vs]
        self.UV += [(u, v) for u in us for v in vs]
        f = [(k + i * n + j, k + (i + 1) * n + j, k + (i + 1) * n + j + 1, k + i * n + j + 1) for i in range(len(us) - 1) for j in range(n - 1)]
        f = [q[::-1] for q in f] if flip else f
        self.F += f
        self.B += f if both else []
        return self

    def geo(self, ang=60, t=0.25):
        V = np.asarray(self.V, float)
        a = Geo(V, self.F, self.mat, ang)
        return join(a, Geo(V - a.vnormals() * t, [q[::-1] for q in self.B], self.mat, ang)) if self.B else a

    def map(self):
        V, UV = np.asarray(self.V, float) * MM, np.asarray(self.UV, float)
        F = np.asarray(self.F, int)
        C = V[F].mean(1)

        def fn(p, c):
            out = np.empty((len(p), 2))
            for i in range(0, len(p), 256):
                f = F[((c[i:i + 256][:, None] - C[None]) ** 2).sum(-1).argmin(1)]
                k = ((p[i:i + 256][:, None] - V[f]) ** 2).sum(-1).argmin(1)
                out[i:i + 256] = UV[f[np.arange(len(f)), k]]
            return out
        return {self.mat: fn}


# ---------------------------------------------------------------- materials

def corner_materials():
    bare("steel", "#a9a59c", 0.30, rust=0.35, dirt=0.8, dust=0.1)
    bare("pin_brass", "#a8854a", 0.34, rust=0.1, dirt=0.8, dust=0.0)
    bare("rusty", "#6d665c", 0.55, rust=0.95, dirt=1.0, dust=0.2)
    s = Sh("slot")
    s.out(lin("#0d0b09"), 0.9)
    # the case
    for nm, ax in (("frame_v", (16, 16, 1.1)), ("frame_h", (1.1, 16, 16))):
        s = Sh(nm)
        v = s.pos(ax)
        n, f = s.noise(9, 6, 0.6, vec=v, dist=0.5), s.noise(70, 3, 0.6, vec=v)
        c = s.mix(lin("#120d0a"), lin("#2a1c12"), s.ss(0.25, 0.8, s.add(s.mul(n, 0.7), s.mul(f, 0.3))))
        c = s.mix(c, lin("#6f4c2c"), s.mul(s.edge(0.0018), s.ss(0.45, 0.7, s.noise(60, 4)), 0.8))
        c, ro = dirty(s, c, s.add(0.26, s.mul(f, 0.2)), amount=0.9, dust=0.7)
        s.out(c, ro, 0.0, f, 0.12)
    glass("glass_case", "#cdd6d0", 0.045, 0.03)
    painted("gold_slip", "#a8823a", "#3a2a18", 0.38, wear=0.7, r=0.001, metal_under=0.0, dirt=0.8, dust=0.3)
    s = Sh("gilt_frame")                                                        # gold on red, most of the polish is on the corners
    X, Z = s.math("ABSOLUTE", s.local(0)), s.math("ABSOLUTE", s.local(2))
    a, b = s.sub(X, 0.089), s.sub(Z, 0.0635)
    t = s.math("MAXIMUM", a, b)
    along = s.mixf(s.local(0), s.local(2), s.math("GREATER_THAN", a, b))
    bead = s.mul(s.math("ABSOLUTE", s.math("SINE", s.mul(along, PI / 0.0052))), s.ss(0.0038, 0.0045, t), s.ss(0.0092, 0.0085, t))
    zone = s.mul(s.ss(0.0038, 0.0045, t), s.ss(0.0092, 0.0085, t))
    e = s.ss(0.40, 0.60, s.add(s.mul(s.edge(0.0016), 0.62), s.mul(s.noise(70, 6, 0.7), 0.46)))
    c = s.shade(lin("#b08a42"), s.add(0.75, s.mul(s.noise(30, 5), 0.5)))
    c = s.mix(c, lin("#5a2417"), s.mul(e, 0.85))
    c = s.mix(c, lin("#2c1c10"), s.mul(zone, s.inv(bead), 0.85))
    c, ro = dirty(s, c, s.add(0.32, s.mul(s.noise(50, 5), 0.2)), amount=1.0, dust=0.45)
    s.out(c, ro, s.mul(s.inv(e), 0.35), s.add(s.mul(bead, 1.0), s.mul(e, -0.4)), 0.6, depth=0.0014)
    s = Sh("backdrop")                                                          # painted on paper a long time ago: canal, mist, reeds
    z = s.local(2)
    n = s.noise(5, 5)
    c = s.mix(lin("#6d6440"), lin("#a99c6e"), s.ss(-0.15, -0.02, s.add(z, s.mul(s.sub(n, 0.5), 0.10))))
    c = s.mix(c, lin("#8d9f8f"), s.ss(-0.04, 0.12, s.add(z, s.mul(s.sub(n, 0.5), 0.12))))
    r = s.mul(s.ss(0.60, 0.66, s.noise(1.0, 3, 0.5, vec=s.pos((85, 85, 3.0)))), s.ss(0.05, -0.06, s.add(z, s.mul(s.sub(s.noise(1.0, 2, vec=s.pos((30, 30, 0.1))), 0.5), 0.16))))
    c = s.mix(c, lin("#5b5a32"), s.mul(r, 0.75))
    c = s.mix(c, lin("#4b3a22"), s.mul(s.ss(0.60, 0.72, s.noise(7, 6, 0.7, seed=4.0)), 0.55))                       # damp
    c, ro = dirty(s, s.shade(c, s.add(0.85, s.mul(s.noise(60, 4), 0.25))), 0.9, ao=0.06, amount=0.8)
    s.out(c, ro, 0.0, s.noise(300, 2), 0.05)
    s = Sh("gravel")
    d = s.vor(150)
    c = s.shade(s.mix(lin("#6c5f49"), lin("#a59878"), s.chan(d.outputs["Color"], 0)), s.add(0.45, s.mul(s.ss(0.75, 0.1, d.outputs["Distance"]), 0.65)))
    c, ro = dirty(s, c, 0.85, amount=0.7, dust=0.3)
    s.out(c, ro, 0.0, s.math("MULTIPLY", s.inv(d.outputs["Distance"]), 1.0), 0.8, depth=0.003)
    s = Sh("reed")
    c, ro = dirty(s, s.shade(s.mix(lin("#6f6a34"), lin("#a28a4e"), s.ss(0.35, 0.7, s.noise(20, 4))), s.add(0.75, s.mul(s.noise(200, 2, vec=s.pos((1, 1, 0.05))), 0.5))), 0.7, amount=0.4)
    s.out(c, ro)
    printed("fish_label", "fish_label.png", 0.75, dirt=0.25, wear=0.0, bump=0.05)
    # the pike: u from the snout to the tail, v round it from belly over the visible side to the back
    s = Sh("pike")
    uv = s.uv("label")
    u, v = s.chan(uv, 0), s.chan(uv, 1)
    h = s.sub(0.5, s.mul(s.math("COSINE", s.mul(v, TAU)), 0.5))                 # 0 belly, 1 back
    a = s.sub(0.5, s.math("ABSOLUTE", s.sub(v, 0.5)))                           # 0 belly, 0.25 side, 0.5 back
    n = s.noise(26, 5, 0.6)
    k = s.add(h, s.mul(s.sub(n, 0.5), 0.35))
    c = s.mix(lin("#cbb98a"), lin("#85793c"), s.ss(0.10, 0.42, k))
    c = s.mix(c, lin("#35331a"), s.ss(0.55, 0.92, k))
    q = s.n("ShaderNodeCombineXYZ")
    s.put(q.inputs[0], s.mul(u, 25.0))
    s.put(q.inputs[1], s.mul(a, 21.0))
    sp = s.vor(1.0, vec=q.outputs[0], rnd=0.85).outputs["Distance"]
    m = s.mul(s.ss(0.40, 0.26, s.add(sp, s.mul(s.sub(s.noise(120, 3), 0.5), 0.12))), s.ss(0.12, 0.24, h), s.ss(0.96, 0.80, h), s.ss(0.17, 0.25, u))
    c = s.mix(c, lin("#cdbd7c"), s.mul(m, 0.85))
    fl = s.mul(s.ss(0.58, 0.66, s.noise(70, 4, 0.6, seed=3.0)), s.ss(0.24, 0.16, u), s.ss(0.15, 0.4, h))
    c = s.mix(c, lin("#b8a662"), s.mul(fl, 0.6))
    d = s.sub(a, 0.235)
    g = s.math("ABSOLUTE", s.sub(u, s.sub(0.222, s.mul(s.mul(d, d), 1.15))))
    gill = s.mul(s.ss(0.0060, 0.0012, g), s.ss(0.42, 0.36, a), s.ss(0.05, 0.10, a))
    c = s.mix(c, lin("#15100a"), s.mul(gill, 0.85))
    c = s.mix(c, s.mix(c, lin("#a8823a"), 0.5), 0.45)                             # the varnish has gone yellow
    cr = s.mul(s.ss(0.05, 0.01, s.vor(75, "DISTANCE_TO_EDGE").outputs[0]), s.ss(0.45, 0.6, s.noise(9, 3, seed=8.0)))
    c = s.mix(c, lin("#2a1c0c"), s.mul(cr, 0.55))
    c, ro = dirty(s, c, s.add(0.20, s.mul(s.noise(35, 5), 0.15)), amount=0.7, dust=0.45)
    s.out(c, ro, 0.0, s.sub(s.mul(s.vor(420).outputs["Distance"], 0.5), s.mul(gill, 2.0)), 0.35, depth=0.0010)
    s = Sh("fin")
    uv = s.uv("label")
    u, v = s.chan(uv, 0), s.chan(uv, 1)
    ray = s.add(s.mul(s.math("SINE", s.mul(u, TAU * 15)), 0.5), 0.5)
    c = s.mix(lin("#6b4a22"), lin("#a8843f"), s.add(s.mul(ray, 0.5), s.mul(s.noise(60, 4), 0.4)))
    c = s.mix(c, lin("#2e2512"), s.mul(s.ss(0.52, 0.62, s.noise(38, 3, 0.5, seed=5.0)), 0.7))
    c = s.mix(c, lin("#c7ad72"), s.mul(s.ss(0.78, 1.0, v), 0.6))
    c, ro = dirty(s, c, 0.32, amount=0.5, dust=0.35)
    s.out(c, ro, 0.0, ray, 0.6, depth=0.0008)
    s = Sh("mouth")
    c, ro = dirty(s, s.shade(lin("#8a5a44"), s.add(0.6, s.mul(s.noise(80, 4), 0.7))), 0.35, amount=1.0)
    s.out(c, ro)
    s = Sh("teeth")
    s.out(lin("#c9bc95"), 0.35)
    s = Sh("eye_gold")
    s.out(s.mix(lin("#8a6418"), lin("#d0a43a"), s.noise(500, 3)), 0.10)
    s = Sh("eye_black")
    s.out(lin("#060504"), 0.05)
    # floor things
    def splash(s, c):                                                       # somebody painted a ceiling next to it, too
        n = s.add(s.noise(1.0, 4, 0.5, vec=s.pos((75, 75, 9)), seed=6.0), s.mul(s.sub(s.noise(260, 3), 0.5), 0.03))
        q = s.mul(s.ss(0.690, 0.705, n), s.ss(0.05, 0.12, s.local(2)), 0.9)
        sc = s.mul(s.ss(0.66, 0.70, s.noise(1.0, 6, 0.8, vec=s.pos((14, 14, 150)), seed=2.0)), 0.7)
        c = s.mix(c, lin("#7f8776"), sc)
        return s.mix(c, lin("#a39a80"), q)
    painted("bin_enamel", "#39463a", "#6b6259", 0.42, wear=1.0, r=0.0022, rust=0.9, dirt=1.2, dust=0.4, over=splash)
    s = Sh("bin_in")
    c, ro = dirty(s, s.shade(lin("#1d221c"), s.add(0.6, s.mul(s.noise(30, 5), 0.7))), 0.6, amount=1.0, dust=0.3)
    s.out(c, ro)
    for n_ in ("bill_final", "invoice_batteries", "letter_solicitor"):
        s = Sh("wad_" + n_)
        c, _ = s.img(n_ + ".png", extend="MIRROR")
        w1, w2 = s.vor(48).outputs["Distance"], s.vor(125).outputs["Distance"]
        cr = s.add(s.mul(w1, 0.8), s.mul(w2, 0.4))
        c, ro = dirty(s, s.shade(c, s.sub(1.08, s.mul(cr, 0.32))), 0.82, amount=0.5)
        s.out(c, ro, 0.0, cr, 0.9, depth=0.0075)
    bare("alu", "#b5b4b0", 0.28, rust=0.0, dirt=0.6, dust=0.05)
    s = Sh("tin_deputy")
    c, _ = s.img("tin_deputy.png", extend="REPEAT")
    c, ro = dirty(s, c, s.add(0.27, s.mul(s.noise(30, 5), 0.15)), amount=0.6, dust=0.1)
    s.out(c, ro, 0.45, s.noise(24, 3), 0.12, depth=0.0015)
    s = Sh("tin_hole")
    s.out(lin("#050404"), 0.4)
    printed("carton", "carton.png", 0.85, dirt=0.3, wear=0.4, bump=0.12)
    printed("photo_wedding", "photo_wedding.png", 0.30, dirt=0.15, wear=0.0, bump=0.02)
    s = Sh("card")
    c, ro = dirty(s, s.shade(lin("#8a6d45"), s.add(0.8, s.mul(s.noise(40, 4, vec=s.pos((1, 1, 6))), 0.4))), 0.9, amount=0.7)
    s.out(c, ro, 0.0, s.noise(260, 3, vec=s.pos((1, 1, 0.1))), 0.2)
    # leads
    plastic("cable_black", "#141312", 0.45, dirt=0.6, dust=0.5)
    plastic("cable_white", "#a89f88", 0.5, dirt=1.0, dust=0.4, yellow=0.35)
    plastic("cable_orange", "#a8421a", 0.5, dirt=0.9, dust=0.4)
    plastic("socket_white", "#b9b098", 0.42, dirt=1.1, dust=0.35, yellow=0.35, wear=0.2)
    plastic("plug_black", "#161514", 0.4, dirt=0.7, dust=0.4)
    for n_ in ("tape_leave", "tape_empty", "tape_tray"):
        printed(n_, n_ + ".png", 0.75, dirt=0.2, wear=0.0, bump=0.06)
    lit("glow_red", "#ff3a1a", 5.0, 0.3)
    # cups
    s = Sh("silver")                                                            # plated, and polished by nobody
    t = s.sat(s.add(s.mul(s.ss(0.35, 0.75, s.noise(22, 6, 0.65)), 0.8), s.mul(s.inv(s.ao(0.03)), 0.7)))
    c = s.mix(lin("#c9c3b4"), s.mix(lin("#8a6f45"), lin("#3a3128"), s.ss(0.55, 0.95, t)), s.ss(0.15, 0.8, t))
    c, ro = dirty(s, c, s.add(0.16, s.mul(t, 0.28)), amount=0.5, dust=0.35)
    s.out(c, ro, 0.95, s.noise(300, 2), 0.02)
    s = Sh("gilt")
    e = s.mul(s.edge(0.0008), s.ss(0.42, 0.62, s.noise(120, 5, 0.7)))
    c = s.mix(lin("#c99a3c"), lin("#d8d2c4"), s.mul(e, 0.8))
    c, ro = dirty(s, c, s.add(0.22, s.mul(s.noise(40, 5), 0.16)), amount=1.0, dust=0.4)
    s.out(c, ro, 0.9, s.noise(300, 2), 0.03)
    plastic("bakelite", "#17110d", 0.28, dirt=0.6, dust=0.55)
    s = Sh("marble")
    w = s.wave(9.0, vec=s.pos((1, 1, 1.6)), dist=9.0, axis="X", detail=5)
    c = s.mix(lin("#2c3a30"), lin("#a9b09c"), s.mul(s.ss(0.86, 0.99, w), 0.7))
    c, ro = dirty(s, c, 0.22, amount=0.6, dust=0.55)
    s.out(c, ro)
    for n_ in ("plate_2008", "plate_2009", "plate_2020"):
        printed(n_, n_ + ".png", 0.34, dirt=0.15, wear=0.3, metal=0.25, bump=0.03)
    # darts
    s = Sh("knurl")
    k_ = s.mul(s.math("SINE", s.mul(s.local(1), TAU / 0.0011)), 0.5)
    c, ro = dirty(s, s.shade(lin("#b8a070"), s.add(0.85, s.mul(k_, 0.3))), 0.30, amount=0.6)
    s.out(c, ro, 0.9, k_, 0.5, depth=0.0003)
    plastic("dart_red", "#7d1a12", 0.4, dirt=0.6, dust=0.2)
    plastic("dart_black", "#1a1817", 0.4, dirt=0.6, dust=0.2)


# ---------------------------------------------------------------- the pike

PT = np.array((0.0, .02, .05, .08, .11, .15, .20, .26, .34, .43, .52, .61, .70, .78, .85, .91, .96, 1.0))
PU = np.array((.008, .014, .019, .024, .031, .041, .051, .058, .064, .067, .066, .062, .055, .045, .034, .026, .023, .026))
PD = np.array((.008, .012, .016, .021, .028, .039, .052, .062, .070, .073, .072, .066, .056, .043, .031, .024, .023, .026))
PW = np.array((.012, .022, .026, .028, .031, .036, .044, .048, .050, .051, .050, .046, .039, .030, .021, .014, .009, .006))
LF = 700.0


def pike():
    up, dn, wd = (lambda t, q=q: float(np.interp(t, PT, q)) * LF for q in (PU, PD, PW))
    X = lambda t: 352 - t * LF                                                  # noqa: E731
    bend = lambda t: 16 * math.sin((t - 0.12) * PI * 1.7) * min(1.0, max(0.0, t - 0.1) * 4)                     # noqa: E731
    lift = lambda t: 10 * math.sin(t * PI) - 4                                 # noqa: E731
    pw = lambda q, e: math.copysign(abs(q) ** e, q)                             # noqa: E731

    def skin(t, v, k=1.0):
        a = TAU * v
        s, c = math.sin(a), math.cos(a)
        g = 1.0
        if 0.196 < t < 0.2225:                                                  # the gill cover stands off a little
            g = 1.05
        return X(t), bend(t) + k * wd(t) * g * pw(s, 0.82), lift(t) - k * pw(c, 0.92) * (dn(t) if c > 0 else up(t))
    body = Net("pike")
    vs = np.linspace(0, 1, 19)
    body.add([.108, .125, .15, .175, .197, .2215, .2235, .25, .29, .34, .40, .47, .54, .61, .68, .74, .80, .86, .91, .95, .98, 1.0], vs, lambda u, v: skin(u, v))
    tip = lambda t, t0: math.sqrt(min(1.0, max(0.0, (t - t0) / 0.018)))         # noqa: E731
    us = [0.0, .003, .010, .018, .035, .055, .080, .108]
    body.add(us, np.linspace(0.25, 0.75, 10), lambda u, v: skin(u, v, tip(u, 0.0)))
    tl = math.tan(math.radians(11))

    def low(u, v):                                                              # the lower jaw is longer and hangs open
        t = u - 0.012 * (1 - u / 0.108)
        x, y, z = skin(max(t, 0.0), v, tip(u, 0.0))
        return X(t), y, z - (0.108 - t) * LF * tl
    body.add(us, np.linspace(-0.25, 0.25, 10), low)
    g = [body.geo(60)]
    # inside the mouth
    for fn, f in ((lambda u, v: skin(u, v, tip(u, 0.0)), 1), (low, 0)):
        def lid(a, b, fn=fn, f=f):
            u = us[int(round(a * (len(us) - 1)))]
            p, q = np.array(fn(u, 0.25)), np.array(fn(u, 0.75 if f else -0.25))
            m = p + (q - p) * b
            return m + (0, 0, (5.0 if f else -5.0) * math.sin(PI * b) * min(1, u * 12))
        m = grid(lid, len(us) - 1, 4, "mouth", ang=60)
        n = m.normals()[0][:, 2].mean()
        if (n > 0) == bool(f):
            m.f = [q[::-1] for q in m.f]
        g.append(m)
    for u in (.012, .026, .040, .054, .068, .083):
        for v, s in ((0.24, 1), (-0.24, -1)):
            p = np.array(low(u, v)) - (0, s * 1.8, 0)
            g.append(rod(p, p + (0, 0, 7.5 if u in (.026, .054) else 5), 1.2, 3, "teeth", r2=0.1))
        p = np.array(skin(u + 0.008, 0.26, 1.0)) - (0, 1.8, 0)
        g.append(rod(p, p - (0, 0, 4.5), 1.0, 3, "teeth", r2=0.1))
    for s in (1, -1):                                                           # glass eyes
        c = np.array((X(0.124), s * (wd(0.124) - 1.0), lift(0.124) + up(0.124) * 0.56))
        e = join(ball(9.2, 12, 8, "eye_gold"), lathe([(5.2, 7.8), (4.6, 8.6), (2.4, 9.35), (0, 9.6)], 12, "eye_black", caps=(False, False), ang=180))
        g.append(e.rot("x", -90 + 14 if s > 0 else 90 - 14).move(*c))
    # fins
    fin = Net("fin")
    r = rng(3)
    jag = r.uniform(-1, 1, 40)

    def edge(u, v, i=0):
        return 1.0 + (0.07 * jag[(int(round(u * 16)) + i) % 40] if v > 0.99 else 0.0)

    def dorsal(u, v, s=1, t0=.742, t1=.868, H=58):
        t = t0 + (t1 - t0) * u
        h = H * math.sin(PI * (0.14 + 0.74 * u)) ** 0.7 * v * edge(u, v, 0 if s > 0 else 9)
        return X(t) - 30 * v ** 1.3, bend(t) + 4 * math.sin(u * 7 + s) * v, lift(t) + s * ((up if s > 0 else dn)(t) * 0.93 + h)
    fin.add(np.linspace(0, 1, 13), np.linspace(0, 1, 4), dorsal, True)
    fin.add(np.linspace(0, 1, 12), np.linspace(0, 1, 4), lambda u, v: dorsal(u, v, -1, .765, .872, 48), True)

    def tail(u, v):
        k = abs(2 * u - 1)
        ln = (52 + 46 * k ** 1.2) * edge(u, v, 5)
        z0, z1 = (0.5 - u) * 2 * 0.0245 * LF, (0.5 - u) * 2 * 0.098 * LF
        return X(0.985) - ln * v, bend(0.985) + 5 * math.sin(u * 6 + 1) * v - 9 * v, lift(1.0) + z0 + (z1 - z0) * v ** 0.85
    fin.add(np.linspace(0, 1, 17), np.linspace(0, 1, 5), tail, True)
    for s in (1, -1):
        def pelvic(u, v, s=s):
            t = 0.545 + 0.028 * u
            return X(t) - (30 + 12 * u) * v, bend(t) + s * (wd(t) * 0.62 + 16 * v), lift(t) - dn(t) * 0.84 - (34 - 14 * u) * v * edge(u, v, 11)

        def pectoral(u, v, s=s):
            a = math.radians(-28 - 46 * u)
            ln = 56 * (1 - 0.25 * u) * v * edge(u, v, 17)
            return X(0.236) + math.cos(a) * -ln, bend(0.236) + s * (wd(0.236) * 0.93 + 3 + 13 * v), lift(0.236) - dn(0.236) * (0.42 + 0.18 * u) + math.sin(a) * ln
        fin.add(np.linspace(0, 1, 6), np.linspace(0, 1, 3), pelvic, True)
        fin.add(np.linspace(0, 1, 7), np.linspace(0, 1, 4), pectoral, True)
    g.append(fin.geo(70, 0.5))
    return join(*g), {**body.map(), **fin.map()}


def fish_case():
    W, H, D, b = 950, 350, 172, 26
    r = rng(8)
    g = [box(W, D, 12, 1, 1, "frame_h").move(0, D / 2, s * (H / 2 - 6)) for s in (1, -1)]
    g += [box(12, D, H - 24, 0, 1, "frame_v").move(s * (W / 2 - 6), D / 2, 0) for s in (1, -1)]
    g.append(Geo(np.array([(-W / 2, 0.4, -H / 2), (W / 2, 0.4, -H / 2), (W / 2, 0.4, H / 2), (-W / 2, 0.4, H / 2)], float), [(0, 1, 2, 3)], "frame_h"))
    w, h = W - 2 * b, H - 2 * b
    g.append(frame(w, h, [(0, D - 10), (0, D), (3, D + 3), (12, D + 4.5), (22, D + 3), (b + 1.5, D - 1), (b + 1.5, D - 14)], "frame_v", "frame_h"))
    g.append(frame(w - 10, h - 10, [(0, D - 10), (0, D - 5), (5, D - 1.5)], "gold_slip", "gold_slip"))
    g.append(Geo(np.array([(w / 2, D - 9, -h / 2), (-w / 2, D - 9, -h / 2), (-w / 2, D - 9, h / 2), (w / 2, D - 9, h / 2)], float), [(0, 1, 2, 3)], "glass_case"))
    X, z0 = W / 2 - 12.5, -H / 2 + 12
    path = catmull([(X, D - 6), (X, 86), (X - 14, 34), (X - 70, 6), (X - 150, 3), (0, 2.5), (-X + 150, 3), (-X + 70, 6), (-X + 14, 34), (-X, 86), (-X, D - 6)], 3)
    path = np.asarray(path, float)
    g.append(grid(lambda u, v: (*path[int(round(u * (len(path) - 1)))][:2], z0 + (H - 24) * v), len(path) - 1, 1, "backdrop", ang=80))
    hill = lambda x, y: z0 + 9 + 9 * math.sin(x * 0.013 + 1) * math.sin(y * 0.03) + 5 * math.sin(x * 0.05 + y * 0.04) + 9 * max(0, (60 - y) / 60)           # noqa: E731
    bed = grid(lambda u, v: ((0.5 - u) * 2 * X, 3 + v * (D - 15), 0), 26, 5, "gravel", ang=70)
    bed.v[:, 2] = [hill(x, y) + r.uniform(-2, 2) for x, y, _ in bed.v]
    if bed.normals()[0][:, 2].mean() < 0:
        bed.f = [q[::-1] for q in bed.f]
    g.append(bed)
    for i in range(13):
        x, y, q = r.uniform(-X + 20, X - 20), r.uniform(20, D - 30), r.uniform(6, 15)
        p = ball(q, 7, 4, "gravel")
        p.v = p.v * (r.uniform(0.8, 1.3), r.uniform(0.8, 1.2), 0.62) * (1 + 0.10 * np.sin(p.v[:, :1] * 0.4 + i))
        g.append(p.move(x, y, hill(x, y) + q * 0.18))
    for i in range(24):                                                         # dead reeds, wired to a stick
        x = (r.uniform(-430, -250) if i % 3 else r.uniform(280, 430)) if i < 20 else r.uniform(-200, 250)
        y, ht, wd = r.uniform(12, 46), r.uniform(130, 285), r.uniform(5, 9)
        lean, tw = r.uniform(-0.28, 0.28), r.uniform(-0.5, 0.5)
        fn = lambda u, v, x=x, y=y, ht=ht, wd=wd, lean=lean, tw=tw: (x + (0.5 - u) * wd * (1 - v * 0.92) * math.cos(tw * 3 * v) + lean * ht * v * v, y + 4 + (0.5 - u) * wd * (1 - v) * math.sin(tw * 3 * v) + 10 * v * abs(lean),
                                                                     z0 + 4 + ht * v * (1 - 0.18 * abs(lean) * v))                                                            # noqa: E731
        q = grid(fn, 1, 4, "reed", ang=80)
        g += [q, Geo(q.v - (0, 0.3, 0), [f[::-1] for f in q.f], "reed", 80)]
    lb = plate(np.array([(-61, 0), (61, 0), (61, 46), (-61, 46)], float), 1.2, 0, mat="fish_label").rot("x", 90).rot("z", 180)
    k = [i for i, n in enumerate(lb.normals()[0]) if n[1] > 0.5]
    lb = Geo(lb.v, [lb.f[i] for i in k], "fish_label", 30)
    ml = np.asarray(M4(-318, D - 40, z0 + 14, 0, 14), float)
    mlm = ml.copy()
    mlm[:3, 3] /= MM
    g.append(lb.xf(mlm))
    fish, maps = pike()
    g.append(fish.move(0, 84, 12))
    maps = {k_: after(T(0, 84 * MM, 12 * MM), f) for k_, f in maps.items()}
    for x, t in ((150, 0), (-80, 0)):                                           # what holds it
        g.append(rod((x, 3, 12), (x, 62, 12), 3.0, 6, "rusty"))
    # and the keys
    key = [torus(9, 1.1, 12, 5, "steel"), torus(5.2, 1.3, 10, 5, "rusty").move(-13.5, 0, 0.4), rod((-18, 0, 0.6), (-42, 0, 0.6), 1.7, 6, "rusty"), box(6, 5, 1.6, 0, 1, "rusty").move(-37, 3.2, 0.6), box(3, 7, 1.6, 0, 1, "rusty").move(-31, 3.8, 0.6)]
    key2 = join(*[q.copy() for q in key[1:]]).rot("z", 52).move(0, 0, 1.8)
    kx, ky = 96, 118
    g.append(join(*key, key2).rot("z", 28).rot("x", -6).move(kx, ky, hill(kx, ky) + 5.5))
    maps["fish_label"] = after(ml, FRONT(122, 46))
    return Prop("fish_case", Part(mm(g), maps=maps, dens={None: 0.45, "pike": 1.25, "fin": 0.9, "fish_label": 3.6, "backdrop": 0.5, "frame_h": 0.4, "frame_v": 0.4, "gravel": 0.55, "eye_gold": 1.6, "eye_black": 1.2, "reed": 0.4}),
                "Pike in a glass case, taken from the canal while looking for his keys. The keys are in there too.", hang=True)


# ---------------------------------------------------------------- first aid

def first_aid():
    ob = scan("medical_box", None, m=R("z", 180))
    a, b = bounds(ob)
    k = 0.35 / (b[0] - a[0])                                                    # the scan is of a much bigger one
    ob.data.transform(MX(np.diag((k, k, k, 1.0)) @ T(-(a[0] + b[0]) / 2, -(a[1] + b[1]) / 2, -a[2])))
    a, b = bounds(ob)
    print("BOX", a.round(3), b.round(3))
    t = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
    top = lambda x, y: t.ray_cast(Vector((x * MM, y * MM, 1.0)), Vector((0, 0, -1)))[0].z / MM            # noqa: E731
    w, h = 128, 19
    m = np.asarray(M4(b[0] / MM - 92, b[1] / MM - 30, 0, -5), float)
    ln = Net("tape_empty")
    ln.add(np.linspace(0, 1, 15), np.linspace(0, 1, 4), lambda u, v: ((0.5 - u) * w, (0.5 - v) * h, 0))
    V = []
    for x, y, _ in ln.V:
        p = m @ (x * MM, y * MM, 0, 1)
        V.append((p[0] / MM, p[1] / MM, top(p[0] / MM, p[1] / MM) + 0.35))
    ln.V = V
    # a plaster over a dent, half off
    x0, y0 = a[0] / MM + 48, a[1] / MM + 34
    pl = grid(lambda u, v: ((0.5 - u) * 58, (0.5 - v) * 18, 0), 8, 2, "plaster", ang=60).rot("z", 32)
    pad = grid(lambda u, v: ((0.5 - u) * 18, (0.5 - v) * 14, 0), 2, 2, "plaster_pad", ang=60).rot("z", 32)
    for q, e in ((pl, 0.4), (pad, 0.9)):
        q.v = np.array([(x + x0, y + y0, top(x + x0, y + y0) + e + (0.022 * max(0.0, -x - 12) ** 2 if e < 0.8 else 0)) for x, y, _ in q.v])
    bk = Geo(pl.v - (0, 0, 0.2), [f[::-1] for f in pl.f], "plaster", 60)
    return Prop("first_aid_box", [Part(ob, dens=1.0), Part(mm(ln.geo(60)), maps=ln.map(), dens=2.4), Part(mm([pl, pad, bk]), dens=0.8)], "First aid tin. Empty, says the tape.")


# ---------------------------------------------------------------- bin and what is in it

def wad(seed, r=46.0):
    """A sheet of paper that somebody was angry with: flat facets, some of them pushed in."""
    g = rng(seed)
    b = ball(r, 15, 11, "x")
    d = b.v / np.maximum(np.linalg.norm(b.v, axis=1, keepdims=True), 1e-9)
    c = g.normal(0, 1, (30, 3))
    c /= np.linalg.norm(c, axis=1, keepdims=True)
    h = g.uniform(0.74, 0.98, 30)
    q = np.maximum(d @ c.T, 1e-3)
    k = np.minimum((h / q).min(1), 1.12)
    e = g.normal(0, 1, (12, 3))
    e /= np.linalg.norm(e, axis=1, keepdims=True)
    w = np.abs(d @ e.T)                                                         # creases that run all the way round
    k = k - 0.13 * np.clip(1 - w / 0.16, 0, 1).max(1) * g.uniform(0.4, 1.0, len(k))
    b.v = d * (k * r)[:, None] * (1.06, 0.95, 0.88)
    return b


def wad_map(centre, seed, high=0.5):
    """Bits of the page turn up on the ball in no order. high: how many of them come from the top of the page."""
    g = rng(seed)
    n = g.normal(0, 1, (11, 3))
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    t = np.cross(n, g.normal(0, 1, (11, 3)))
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    b = np.cross(n, t)
    o = np.stack([g.uniform(45, 165, 11), np.where(g.uniform(0, 1, 11) < high, g.uniform(235, 262, 11), g.uniform(50, 230, 11))], 1)

    def fn(p, c):
        k = ((c / MM - centre) @ n.T).argmax(1)
        q = p / MM - centre
        return np.stack([(o[k, 0] + (q * t[k]).sum(1)) / 210, (o[k, 1] + (q * b[k]).sum(1)) / 297], 1)
    return fn


def wads():
    out = []
    for i, (n, hi) in enumerate((("bill_final", 0.6), ("invoice_batteries", 0.35), ("letter_solicitor", 0.2))):
        g = wad(60 + i, 45 + 3 * i)
        g = Geo(g.v, g.f, "wad_" + n, 24)
        z = float(g.v[:, 2].min())
        g = g.move(z=-z)
        out.append(Prop("paper_wad_%d" % (i + 1), Part(mm(g), maps={"wad_" + n: wad_map(np.array((0, 0, -z)), 80 + i, hi)}, dens=1.4), "Crumpled up: %s." % ("the final demand", "the battery invoice", "the solicitor's letter")[i]))
    return out


def bin_():
    H = 305
    pr = [(0, 7), (100, 6), (103, 0), (110, 0), (112, 5), (114, 30), (116, 60), (118.5, 100), (121, 140), (123.8, 180), (127, 225), (129, 255), (131.5, 286), (133, 298), (137, 300), (139.5, 303), (138, 306), (134, 306), (131, 302)]
    g = join(lathe(pr, 30, "bin_enamel", caps=(False, False), ang=40), lathe([(131, 302), (129, 285), (124, 220), (119, 160), (0, 158)], 30, "bin_in", caps=(False, False), ang=40))

    def dent(p):
        a = np.degrees(np.arctan2(p[:, 1], p[:, 0]))
        q = np.zeros(len(p))
        for a0, z0, d, sa, sz in ((62, 215, 17, 22, 62), (150, 90, 11, 26, 45), (100, 300, 7, 16, 30)):
            q += d * np.exp(-(((a - a0 + 180) % 360 - 180) / sa) ** 2 - ((p[:, 2] - z0) / sz) ** 2)
        r = np.maximum(np.hypot(p[:, 0], p[:, 1]), 1e-6)
        k = np.where(r > 40, 1 - q / r, 1.0)
        return np.stack([p[:, 0] * k, p[:, 1] * k, p[:, 2]], 1)
    g = g.warp(dent)
    ln = Net("tape_tray")                                                       # stuck round the front
    tr = BVHTree.FromPolygons([tuple(q) for q in g.v], [tuple(q) for q in g.f])

    def tape(u, v):
        z = 196 + (0.5 - u) * 6 + (v - 0.5) * 19
        a = math.radians(98) + (u - 0.5) * 78 / 125
        d = Vector((math.cos(a), math.sin(a), 0))
        h = tr.ray_cast(d * 300 + Vector((0, 0, z)), -d)[0]
        return h.x + d.x * 0.5, h.y + d.y * 0.5, z
    ln.add(np.linspace(0, 1, 14), np.linspace(0, 1, 4), tape)
    return Prop("bin", [Part(mm(g), dens={None: 0.75, "bin_in": 0.35}), Part(mm(ln.geo(60)), maps=ln.map(), dens=3.0)], "Steel waste bin that has been kicked, empty. IN TRAY, says the tape."), H


def tin_dead():
    from group_drink import keep_uv, squeeze, tin
    a = tin("tin_deputy", rows=10, n=18)
    uv = keep_uv(a, 146.0, "tin_deputy")
    g = squeeze(a, 146.0, seed=7)
    c = (g.v.max(0) + g.v.min(0)) / 2
    return Prop("bin_tin", Part(mm(g.move(-c[0], -c[1], -float(g.v[:, 2].min()))), maps={"tin_deputy": uv}, dens={None: 0.45, "tin_deputy": 0.75}), "Crushed cider tin, as it lies in the bin.")


def flap():
    """Half a carton, folded over, the wrong way up."""
    r = rng(5)
    e = r.uniform(-7, 5, 9)

    def fn(u, v):                                                               # v runs up the page, the fold is in its middle and on top
        s = abs(v - 0.5) * 2
        b = 9 * math.sin(u * 3.0) * s
        return ((u - 0.5 if True else 0) * 150 + 5 * s * (v - 0.5), (5 + 24 * s + b) * (-1 if v < 0.5 else 1) * (0.55 if v < 0.5 else 1.0), 100 * (1 - s) + (e[int(round(u * 8))] if s > 0.99 else 0))
    n = Net("carton")
    n.add(np.linspace(0, 1, 9), [0, .25, .47, .53, .75, 1], fn)
    q = n.geo(25)
    if (q.normals()[0][:, 1] * np.array([q.v[list(f)][:, 1].mean() for f in q.f])).mean() < 0:
        n.F = [f[::-1] for f in n.F]
        q = n.geo(25)
    k = Geo(q.v - q.vnormals() * 3, [f[::-1] for f in q.f], "card", 25)
    return Prop("bin_card", Part(mm([q, k]), maps=n.map(), dens={None: 0.3, "carton": 0.9}), "Half a battery carton, folded over. This way up, it says.")


def bag():
    ob = scan("trashbag", 2600, m=R("z", 180))
    a, b = bounds(ob)
    print("BAG", a.round(3), b.round(3))
    k = 0.52 / (b[2] - a[2])
    ob.data.transform(MX(np.diag((k, k, k, 1.0)) @ T(-(a[0] + b[0]) / 2, -(a[1] + b[1]) / 2, -a[2])))
    return Prop("bin_bag", Part(ob, dens=0.42), "Black bin bag, tied, waiting for somebody to take it out since Thursday.")


# ---------------------------------------------------------------- extension leads

def strip(n=4):
    """A trailing socket, its lead leaving at +x."""
    W = 76 + 46 * n
    g = [box(W, 64, 30, 5, 1, "socket_white").move(0, 0, 17), box(W - 14, 50, 4, 0, 1, "socket_white").move(0, 0, 2)]
    xs = [(-W / 2 + 34 + 46 * i) for i in range(n)]
    for x in xs:
        for dx, dy, a, b in ((0, -11, 4.6, 9), (-11.1, 11, 7.6, 4.8), (11.1, 11, 7.6, 4.8)):                    # earth away from the reader
            g.append(Geo(np.array([(x + dx - a / 2, dy - b / 2, 32.15), (x + dx + a / 2, dy - b / 2, 32.15), (x + dx + a / 2, dy + b / 2, 32.15), (x + dx - a / 2, dy + b / 2, 32.15)], float), [(0, 1, 2, 3)], "slot"))
        g.append(sweep([(x + 22.2 * sx, 24.5 * sy, 32.0) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(-0.5, -0.4), (0.5, -0.4), (0.3, 0.35), (-0.3, 0.35)], closed=True, mat="socket_white", ang=30))
    xn = W / 2 - 16
    g.append(box(9, 14, 2.4, 0.6, 1, "glow_red").move(xn, 0, 32.4))
    g.append(cyl(7, 14, 10, 1, 1, "plug_black", r2=5).rot("y", 90).move(W / 2 + 6, 0, 15))
    for x in (-W / 2 + 9, W / 2 - 34 + 14):
        g.append(cyl(2.6, 0.8, 6, mat="steel").move(x, 24, 32.2))
    return join(*g), xs, W


def plug(m="plug_black"):
    """Seen from behind, lying on the socket: earth at -y, its lead leaves at +y, 0 is the face of the socket."""
    o = fillet([(-20, -24), (20, -24), (25, -8), (24, 20), (13, 27), (-13, 27), (-24, 20), (-25, -8)], 4, 1, closed=True)
    b = plate(np.asarray(o, float), 22, 3.5, seg=1, mat=m).move(z=11.6)
    return join(b, cyl(6.4, 16, 8, 0.8, 1, m, r2=4.8).rot("x", -90).move(0, 33, 10), box(15, 3, 1.2, 0.4, 1, m).move(0, -6, 23.2), box(15, 3, 1.2, 0.4, 1, m).move(0, 0, 23.2), box(15, 3, 1.2, 0.4, 1, m).move(0, 6, 23.2))


def slim(q, tol):
    """Points of a line that matter: nothing moves by more than tol."""
    out = [0, len(q) - 1]
    todo = [(0, len(q) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        d = q[b] - q[a]
        e = q[a + 1:b] - q[a]
        t = np.clip(e @ d / max(d @ d, 1e-9), 0, 1)
        r = np.linalg.norm(e - t[:, None] * d, axis=1)
        k = int(r.argmax())
        if r[k] > tol:
            out.append(a + 1 + k)
            todo += [(a, a + 1 + k), (a + 1 + k, b)]
    return sorted(out)


class Floor:
    """Leads thrown on the floor one after another: each lies on top of the ones already there."""

    def __init__(self):
        self.P, self.R, self.out = np.zeros((0, 3)), np.zeros(0), []

    def lead(self, pts, r, mat, z0=None, z1=None, step=9.0, sides=5, thin=1.6):
        q = np.asarray(catmull([(x, y, 0) for x, y in pts], 24), float)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
        n = max(8, int(s[-1] / step))
        t = np.linspace(0, s[-1], n + 1)
        q = np.stack([np.interp(t, s, q[:, i]) for i in range(3)], 1)
        z = np.full(len(q), r)
        for i in range(len(q)):
            P, Rr = self.P, self.R
            if i > 8:                                                           # over itself, too
                P, Rr = np.concatenate([P, np.stack([q[:i - 7, 0], q[:i - 7, 1], z[:i - 7]], 1)]), np.concatenate([Rr, np.full(i - 7, r)])
            if len(P):
                d = np.hypot(P[:, 0] - q[i, 0], P[:, 1] - q[i, 1])
                k = d < (Rr + r) * 1.7
                if k.any():
                    z[i] = max(z[i], (P[k, 2] + Rr[k] + r * 1.05).max())
        z = np.maximum(z, np.maximum(np.concatenate([z[1:], z[-1:]]) - 3.6, np.concatenate([z[:1], z[:-1]]) - 3.6))
        z = np.convolve(np.pad(z, 1, "edge"), (0.2, 0.6, 0.2), "valid")
        for zz, w in ((z0, np.exp(-t / 28)), (z1, np.exp(-(s[-1] - t) / 28))):
            if zz is not None:
                z = z * (1 - w) + zz * w
        q[:, 2] = z
        self.P, self.R = np.concatenate([self.P, q]), np.concatenate([self.R, np.full(len(q), r)])
        keep = slim(q, thin)
        self.out.append(tube([tuple(q[i]) for i in keep], r, sides, mat=mat))
        return self


def leads():
    f = Floor()
    g, parts = [], []
    st, xs, W = strip(4)

    def put(m, p):                                                              # a point of a strip or plug after m
        return (np.asarray(m, float) @ (*p, 1))[:3]
    mat = lambda x, y, rz: np.asarray(T(x, y, 0), float) @ np.asarray(R("z", rz), float)              # noqa: E731
    A, B, C = mat(215, 105, 14), mat(-60, -35, 156), mat(-330, 150, 74)
    for m in (A, B, C):
        g.append(st.copy().xf(m))
    pl = plug()

    def stick(m, i):
        q = m @ np.asarray(T(xs[i], 0, 32.2), float)
        g.append(pl.copy().xf(q))
        return put(q, (0, 41, 10)), (q[:3, :3] @ (0, 1, 0))
    start = lambda m: (put(m, (W / 2 + 13, 0, 15)), np.asarray(m, float)[:3, :3] @ (1, 0, 0))               # noqa: E731

    def run(a, b, mids, r, mt, **kw):
        (p, d), (q, e) = a, b
        f.lead([p[:2], (p + d * 40)[:2]] + mids + [(q + e * 40)[:2], q[:2]], r, mt, z0=p[2], z1=q[2], **kw)
    # B is plugged into itself, and its lamp is on
    run(start(B), stick(B, 1), [(-268, 8), (-272, -90), (-200, -205), (-70, -275), (70, -262), (118, -185), (40, -135), (-55, -190), (-105, -262), (-50, -318), (25, -285), (5, -205)], 3.7, "cable_white")
    # A hangs on C, C goes to the wall
    run(start(A), stick(C, 2), [(428, 225), (335, 312), (190, 268), (95, 165), (-15, 196), (-105, 300), (-225, 345), (-380, 335), (-468, 262), (-455, 190)], 3.7, "cable_white")
    p, d = start(C)
    f.lead([p[:2], (p + d * 40)[:2], (-205, 372), (-135, 300), (-165, 205), (-235, 130), (-262, 20), (-300, -100), (-262, -222), (-310, -340)], 4.2, "cable_orange", z0=p[2])
    # whatever else hangs on them
    for m, k, mids in ((A, 0, [(92, 205), (165, 322), (330, 345), (462, 252), (492, 120), (430, 20), (470, -120), (440, -335)]),
                       (A, 2, [(232, 235), (392, 205), (442, 80), (382, -32), (240, -22), (140, -62), (178, -172), (330, -182), (352, -262), (300, -345)]),
                       (B, 3, [(-142, -122), (-232, -152), (-302, -52), (-232, 62), (-120, 102), (0, 62), (92, -20), (132, -132), (92, -252), (130, -350)]),
                       (C, 0, [(-462, 42), (-472, -80), (-392, -172), (-430, -350)])):
        q, d = stick(m, k)
        f.lead([q[:2], (q + d * 36)[:2]] + mids, 3.0, "cable_black", z0=q[2])
    ln = Net("tape_leave")
    m = B @ np.asarray(R("z", 180), float) @ np.asarray(T(-14, 32.9, 16.5), float)
    ln.add([0, 0.33, 0.66, 1], [0, 1], lambda u, v: put(m, ((0.5 - u) * 124, 0.2, (v - 0.5) * 19)))
    parts.append(Part(mm(g + f.out), dens={None: 0.62, "cable_black": 0.35, "cable_white": 0.4, "cable_orange": 0.4, "slot": 0.2}))
    parts.append(Part(mm(ln.geo(40)), maps=ln.map(), dens=3.0))
    print("LEADS", [sum(len(q) - 2 for q in x.f) for x in g], [sum(len(q) - 2 for q in x.f) for x in f.out])
    return Prop("leads_tangle", parts, "Three trailing sockets on one another. One is plugged into itself. Its lamp is on.")


# ---------------------------------------------------------------- cups

def on_front(name, w, h, y, z):
    p = plate(rrect(w, h, 1.5, 1), 1.0, 0.25, mat=name).rot("x", 90).rot("z", 180)
    p = p.move(y=y - float(p.v[:, 1].min()), z=z)
    k = [i for i, n in enumerate(p.normals()[0]) if n[1] > -0.3]
    return Geo(p.v, [p.f[i] for i in k], name, 30), {name: FRONT(w, h, z - h / 2)}


def cups():
    out = []
    # 2008: a loving cup, silver plate, big enough to be sick in
    g = [box(92, 92, 10, 2, 1, "bakelite").move(0, 0, 5), box(80, 80, 40, 3, 2, "bakelite").move(0, 0, 29)]
    pr = [(0, 50), (30, 50), (30, 53), (22, 58), (11, 64), (7.5, 72), (8, 80), (13, 85), (13, 89), (8, 93), (9, 101), (22, 108), (40, 124), (50, 148), (53, 175), (52, 200), (55, 214), (60, 224), (61, 227), (59, 228), (56, 224), (51, 213), (48, 200), (49, 175), (46, 150), (36, 128), (0, 116)]
    g.append(lathe(pr, 28, "silver", caps=(False, False), ang=45))
    for s in (1, -1):
        h = catmull([(46, 0, 140), (70, 0, 128), (88, 0, 146), (90, 0, 178), (78, 0, 205), (64, 0, 210), (60, 0, 200), (68, 0, 196)], 3)
        k = np.linspace(0, 1, len(h))
        g.append(tube([(s * x, y, z) for x, y, z in h], 4.0, 7, mat="silver", scale=[1.0 - 0.45 * abs(2 * q - 1) for q in k]))
    p, m = on_front("plate_2008", 50, 28, 40, 29)
    g.append(p)
    out.append(Prop("cup_2008", Part(mm(g), maps=m, dens={None: 0.8, "plate_2008": 6.0}), "Loving cup, silver plate gone brown. Second place, Thursday Club 2008."))
    # 2009: plastic on marble
    g = [box(78, 60, 30, 1.2, 1, "marble").move(0, 0, 15), lathe([(0, 30), (17, 30), (17, 34), (9, 38), (9, 41), (11, 43), (11, 84), (9, 86), (9, 89), (16, 92), (16, 95), (7, 99), (5, 106), (8, 110), (19, 118), (27, 133), (29, 152), (31, 160), (29.5, 161), (27, 152), (24, 134), (0, 122)], 18, "gilt", caps=(False, False), ang=42)]
    for s in (1, -1):
        h = catmull([(24, 0, 126), (36, 0, 120), (42, 0, 134), (38, 0, 150), (28, 0, 152)], 3)
        g.append(tube([(s * x, y, z) for x, y, z in h], 2.2, 6, mat="gilt"))
    p, m = on_front("plate_2009", 50, 28, 30, 15)
    g.append(p)
    out.append(Prop("cup_2009", Part(mm(g), maps=m, at=[M4(rz=0)], dens={None: 0.8, "plate_2009": 6.0}), "Small gilt plastic cup on marble. Second place 2009, which was not held."))
    # 2020: a gilded car on a column
    from group_models import shrunk
    hi, lo = shrunk("repo", 2300)
    gl = bpy.data.materials["gilt"]
    hi.data.materials.clear()
    hi.data.materials.append(gl)
    hi.data.polygons.foreach_set("material_index", [0] * len(hi.data.polygons))
    g = [box(96, 72, 36, 1.5, 1, "marble").move(0, 0, 18), box(40, 40, 6, 1, 1, "gilt").move(0, 0, 39)]
    g.append(lathe([(14, 42), (14, 44), (11, 47), (11, 128), (14, 131), (14, 134), (0, 134)], 8, "gilt", caps=(False, False), ang=25).rot("z", 22.5))
    g.append(box(74, 40, 5, 1.2, 1, "gilt").move(0, 0, 136.5))
    p, m = on_front("plate_2020", 50, 28, 36, 18)
    g.append(p)
    out.append(Prop("cup_2020", [Part(mm(g), maps=m, dens={None: 0.8, "plate_2020": 6.0}), Part(lo, [M4(0, 0, 139, -68)], uv="keep", dens=2.4, high=hi, gap=0.0016)], "A gilded car on a column. Second place 2020, one entry."))
    return out


# ---------------------------------------------------------------- darts

def dart(m="dart_red"):
    """Points at -y, its tip at 0."""
    ax = lambda pr, n, mt, a=40: lathe([(r_, z) for r_, z in pr], n, mt, caps=(True, True), ang=a).rot("x", -90)             # noqa: E731
    g = [ax([(0.15, 0), (1.05, 6), (1.1, 34)], 6, "steel", 60), ax([(1.6, 33), (3.0, 36), (3.3, 40), (3.3, 82), (2.6, 86), (2.0, 87)], 10, "knurl"), ax([(2.0, 86), (2.2, 90), (1.7, 112), (2.0, 114), (1.4, 124)], 7, m)]
    o = np.array([(1.0, 112), (12.5, 123), (16.0, 130), (16.0, 145), (13.0, 149), (7, 150), (1.0, 145)], float)
    for i in range(4):
        f = plate(o, 0.5, 0, mat=m).rot("y", 45 + 90 * i)
        g.append(f)
    return join(*g)


def darts():
    a = dart("dart_red")
    lie = a.copy().rot("x", 4.6).rot("y", 0)
    lie = lie.move(y=-75)
    lie = lie.move(z=-float(lie.v[:, 2].min()))
    w = a.copy().move(y=-9).rot("x", 7).rot("z", -5)
    return [Prop("dart", Part(mm(lie), dens=1.6), "A dart, lying down."), Prop("dart_wall", Part(mm(w), dens=1.6), "The dart that missed. Its tip is 9 mm inside the wall.", hang=True)]


def photo():
    """Seven by five, in a stand-up frame. There was glass once."""
    w, h = 178, 127
    pr = [(-3, 9.0), (-3, 10.5), (1, 12.5), (4, 11), (9, 15), (14, 14), (16, 10), (16, 0)]
    g = [frame(w, h, pr, "gilt_frame", "gilt_frame"), Geo(np.array([(w / 2, 9, -h / 2), (-w / 2, 9, -h / 2), (-w / 2, 9, h / 2), (w / 2, 9, h / 2)], float), [(0, 1, 2, 3)], "photo_wedding"),
         box(w + 30, 2, h + 30, 0, 1, "card").move(0, 1, 0)]
    a = math.radians(13)
    low = -(h / 2 + 16)
    foot = np.array((0, -78.0, 0.0))                                             # on the table, seen from the leaning frame
    y, z = foot[1] + 15 * math.sin(a) * 0, foot[2]
    p = np.array((0, y * math.cos(a) + z * math.sin(a), -y * math.sin(a) + z * math.cos(a) + low))
    q = np.array((0, 0.0, 34.0))
    d = (p - q) / np.linalg.norm(p - q)
    n = np.cross((1, 0, 0), d)
    V = [q + (sx * wd, 0, 0) + n * t for q, wd in ((q, 13), (p, 27)) for t in (0, 2.2) for sx in (1, -1)]
    F = [(0, 1, 5, 4), (3, 2, 6, 7), (2, 0, 4, 6), (1, 3, 7, 5), (4, 5, 7, 6)]
    st = Geo(np.array(V), F, "card", 30)
    c = st.v.mean(0)
    st.f = [f if np.dot(np.cross(st.v[f[1]] - st.v[f[0]], st.v[f[2]] - st.v[f[0]]), st.v[list(f)].mean(0) - c) > 0 else f[::-1] for f in st.f]
    g.append(st)
    m = np.asarray(M4(0, 0, -low * math.cos(a), 0, 13), float)
    return Prop("photo_wedding", Part(mm(g), at=[m], maps={"photo_wedding": FRONT(w, h, -h / 2)}, dens={None: 0.5, "gilt_frame": 1.3, "photo_wedding": 2.6}), "Wedding photograph, 4 October 1998. The groom's face has been scratched out with a key.")


def props():
    b, H = bin_()
    w = wads()
    t, c = tin_dead(), flap()
    P = [fish_case(), photo(), first_aid(), b] + w + [t, c, bag(), leads()] + cups() + darts()
    r = rng(17)
    I = np.eye(4)
    inn = [(b, I), (w[0], M4(-58, 44, 226, 40, 20)), (w[1], M4(46, 62, 216, 100, -30)), (w[2], M4(70, -34, 222, 200, 25)), (w[1], M4(-10, -76, 226, 250, 160)), (w[2], M4(-78, -34, 232, 10, 80)),
           (w[2], M4(4, 58, 268, 300, 15)), (w[0], M4(48, 18, 290, 130, -20)), (w[1], M4(-44, -2, 292, 70, 40)), (t, M4(6, -40, 292, 28, 82, 14)), (c, M4(-34, -64, 270, 24, -16, 9))]
    del r
    return P, [Combo("bin_full", inn, "The same bin, full: bills, cardboard, a cider tin.")]


if __name__ == "__main__":
    ids, flags = argv()
    reset()
    corner_materials()
    s_ = Sh("plaster")
    c_, r_ = dirty(s_, s_.shade(lin("#b98a66"), s_.add(0.8, s_.mul(s_.noise(90, 4), 0.35))), 0.75, amount=0.6)
    d_ = s_.ss(0.30, 0.22, s_.vor(420, rnd=0.0).outputs["Distance"])
    s_.out(s_.mix(c_, lin("#6b4a34"), s_.mul(d_, 0.8)), r_, 0.0, s_.noise(300, 2), 0.1)
    s_ = Sh("plaster_pad")
    s_.out(s_.mix(lin("#b9987a"), lin("#6a1d12"), s_.ss(0.5, 0.62, s_.noise(110, 4))), 0.85)
    P, more = props()
    if ids:
        P = [p for p in P if p.id in ids]
        more = [c for c in more if c.id in ids]
    bake("corners", P, 2048, quick="--quick" in flags, combos=more, rects=True)
