"""Group 3, paper: posters (set posters), signs and notices (set notices), post and labels (set letters).
group_paper.py [posters|notices|letters ...] [--quick]

Everything on a wall has its origin in the middle of its back, everything else on the surface it lies on. Pictures: paint_paper.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from roomkit import *       # noqa: E402,F401,F403
from roomkit import M4, MM, Combo, Geo, Part, Prop, Sh, argv, bake, bare, box, cloth, cyl, dirty, flatmap, grid, join, lathe, lin, loft, math, mm, np, painted, plate, printed, reset, rrect, tube, \
    FRONT, PI, TAU         # noqa: E402

rng = np.random.default_rng


# ---------------------------------------------------------------- materials

def sheet_material(n, rough=0.8, **kw):
    printed(n, n + ".png", rough, dirt=0.12, wear=0.0, var=0.03, bump=0.04, **kw)


def paper_materials():
    s = Sh("paper_back")
    c, ro = dirty(s, s.shade(lin("#b5a98a"), s.add(0.82, s.mul(s.noise(9, 5), 0.3))), 0.88, amount=0.3)
    s.out(c, ro, 0.0, s.noise(500, 3), 0.08)
    s = Sh("masking")                                                           # tape that has been there for years
    c, ro = dirty(s, s.shade(s.mix(lin("#9a7a42"), lin("#b89a5e"), s.ss(0.3, 0.7, s.noise(30, 4))), s.add(0.85, s.mul(s.noise(260, 3, vec=s.pos((1, 1, 6))), 0.3))), 0.72, amount=0.5)
    s.out(c, ro, 0.0, s.noise(420, 3, vec=s.pos((1, 1, 5))), 0.3)
    bare("pin_brass", "#a8854a", 0.34, rust=0.1, dirt=0.8, dust=0.0)
    bare("steel", "#a5a198", 0.34, rust=0.5, dirt=0.8, dust=0.1)
    painted("pin_red", "#8c2015", "#a5a198", 0.35, wear=0.5, r=0.0006, dirt=0.4, dust=0.1)


# ---------------------------------------------------------------- sheets

class Paper:
    """Patches of a printed sheet. fn takes millimetres from the middle of the flat sheet (x to the reader's left, second axis up the page) and says where that point is now."""

    def __init__(self, w, h, front, back="paper_back"):
        self.w, self.h, self.front, self.back = w, h, front, back
        self.V, self.UV, self.F = [], [], []

    def patch(self, fn, u=(0.0, 1.0), v=(0.0, 1.0), nx=10, ny=14, skip=None):
        k = len(self.V)
        for i in range(nx + 1):
            for j in range(ny + 1):
                a, b = u[0] + (u[1] - u[0]) * i / nx, v[0] + (v[1] - v[0]) * j / ny
                self.V.append(fn((0.5 - a) * self.w, (b - 0.5) * self.h))
                self.UV.append((a, b))
        for i in range(nx):
            for j in range(ny):
                a, b = u[0] + (u[1] - u[0]) * (i + 0.5) / nx, v[0] + (v[1] - v[0]) * (j + 0.5) / ny
                if skip is None or not skip((0.5 - a) * self.w, (b - 0.5) * self.h):
                    q = k + i * (ny + 1) + j
                    self.F.append((q, q + ny + 1, q + ny + 2, q + 1))
        return self

    def geo(self, axis=1, lift=2.5, t=0.15, ang=60):
        """With the back wherever the sheet stands off by more than lift."""
        V = np.asarray(self.V, float)
        a = Geo(V, self.F, self.front, ang)
        n = a.vnormals()
        f = [q[::-1] for q in self.F if V[list(q), axis].max() > lift]
        return join(a, Geo(V - n * t, f, self.back, 60)) if f else a

    def map(self):
        V, UV = np.asarray(self.V, float) * MM, np.asarray(self.UV, float)

        def fn(p, c):
            out = np.empty((len(p), 2))
            for i in range(0, len(p), 256):
                q = p[i:i + 256]
                out[i:i + 256] = UV[((q[:, None] - V[None]) ** 2).sum(-1).argmin(1)]
            return out
        return {self.front: fn}


def curl(corner, w, h, reach, r, turn=None, lean=0.0):
    """Rolls a corner forward. corner: signs (x to the reader's left, up). Returns fn(x, z) -> (x, z, height)."""
    c = np.array((corner[0] * w / 2, corner[1] * h / 2), float)
    a = math.atan2(corner[1], corner[0]) + math.radians(lean)
    d = np.array((math.cos(a), math.sin(a)))

    def fn(x, z):
        p = np.array((x, z), float)
        s = (p - c) @ d + reach
        if s <= 0:
            return x, z, 0.0
        q = min(s / r, turn or 9.0)
        rest = s - q * r
        p = p - d * s + d * (r * math.sin(q) + rest * math.cos(q))
        return p[0], p[1], r * (1 - math.cos(q)) + rest * math.sin(q)
    return fn


def hung(w, h, pins, curls=(), wave=3.0, base=1.0, seed=0, jag=None):
    """A sheet on a wall held at the points pins (mm from the middle, x to the reader's left)."""
    g = rng(seed)
    f = [(g.uniform(0.8, 2.2), g.uniform(0.8, 2.6), g.uniform(0, 6.28), g.uniform(0.4, 1.0)) for _ in range(5)]

    def fn(x, z):
        y = 0.0
        for a, b, p, k in f:
            y += k * (1 + math.sin(a * x / w * 3 + b * z / h * 3 + p)) / 2
        hold = 1.0
        for px, pz in pins:
            hold *= 1 - math.exp(-(((x - px) / 60) ** 2 + ((z - pz) / 60) ** 2))
        y = base + wave * y / 3 * hold
        dx = dz = 0.0
        if jag:
            dx, dz = jag(x, z)
        for c in curls:
            x, z, up = c(x, z)
            y += up
        return x + dx, y, z + dz
    return fn


def pin(x, z, y=1.4, m="pin_brass", r=5.2):
    return lathe([(r, 0.0), (r * 0.96, 0.5), (r * 0.55, 1.2), (0, 1.5)], 12, m, caps=(False, False), ang=60).rot("x", -90).move(x, y, z)


def tape(x, z, ang, L=52, w=19, y=1.7, seed=0, m="masking", up=0.0):
    """A torn strip of masking tape, its length along x before turning."""
    g = rng(seed)
    e = [g.uniform(-2.2, 2.2, 5) for _ in range(2)]

    def fn(u, v):
        j = int(round(v * 4))
        k = (e[0][j] if u == 0 else 0) + (e[1][j] if u == 1 else 0)
        return ((0.5 - u) * L + k, 0.25 * math.sin(u * 9 + seed) + up * max(0.0, u - 0.6) ** 2 * 6, (v - 0.5) * w)
    q = grid(fn, 5, 4, m, ang=60)
    return q.rot("y", ang).move(x, y, z)


def screw(x, z, y, r=5.0, m="steel"):
    s = join(lathe([(r, 0.0), (r * 0.9, 1.1), (r * 0.45, 1.9), (0, 2.0)], 12, m, caps=(False, False), ang=50), box(r * 1.5, 1.1, 0.5, 0, 1, "slot").move(0, 0, 1.9))
    return s.rot("z", (x * 7 + z * 3) % 180).rot("x", -90).move(x, y, z)


def on_wall(id_, sh, about, more=(), dens=1.0, turn=0.0, lift=2.5, **extra):
    g = [sh.geo(1, lift)] + list(more)
    m = sh.map()
    return Prop(id_, Part(mm(g), at=[M4(ry=turn)], maps=m, dens={None: 0.35, sh.front: dens, "paper_back": 0.25, "masking": 0.8}), about, hang=True, **extra)


# ---------------------------------------------------------------- posters

def posters():
    out = []
    # the race: three drawing pins left out of four
    w, h = 420, 594
    pins = [(196, 284), (-196, 284), (196, -284)]
    f = hung(w, h, pins, [curl((-1, -1), w, h, 118, 62, 1.7, lean=6)], 5.0, seed=1)
    out.append(on_wall("poster_race", Paper(w, h, "poster_race").patch(f, nx=16, ny=22), "Faded poster of a race that took place once, 420 x 594 mm. One drawing pin has gone.", [pin(*p, y=1.3) for p in pins], 1.0, 0.5))
    # the desert: old tape, the upper right strip has let go
    pins = [(200, 288), (200, -288), (-200, -288), (-60, 296)]
    f = hung(w, h, pins, [curl((-1, 1), w, h, 128, 74, 1.55, lean=-6)], 6.0, seed=2)
    t = [tape(203, 290, 38, seed=1), tape(203, -290, -42, seed=2), tape(-203, -290, 44, seed=3), tape(-70, 299, 86, 46, seed=4)]
    out.append(on_wall("poster_desert", Paper(w, h, "poster_desert").patch(f, nx=16, ny=22), "Tourist poster for the desert on the Table, held by old masking tape, one corner has come down.", t, 1.0, -0.8))
    # Kaput: a corner torn off, probably with somebody behind it
    pins = [(197, 285), (-197, 285), (197, -285), (0, 288)]

    def gone(x, z):
        return (210 + x) * 0.72 + (z + 297) * 0.69 < 62

    g = rng(5)
    jit = {}

    def jag(x, z):                                                              # the torn edge: points next to it are pulled onto a ragged line
        s = (210 + x) * 0.72 + (z + 297) * 0.69
        if 30 < s < 100 and gone(x - 13, z - 13) and not gone(x + 13, z + 13):
            k = jit.setdefault((round(x), round(z)), g.uniform(-5, 5))
            return -0.72 * (s - 66 + k), -0.69 * (s - 66 + k)
        return 0.0, 0.0
    f = hung(w, h, pins, [], 5.0, seed=3, jag=jag)
    out.append(on_wall("poster_kaput", Paper(w, h, "poster_kaput").patch(f, nx=16, ny=22, skip=gone), "Advertisement for Kaput Fine Toys, a corner torn off.", [pin(*p, y=1.3, m="pin_red" if i == 3 else "pin_brass") for i, p in enumerate(pins)], 1.0, 0.3))
    # what to do when a battery swells: a stiff plastic plate with two screws
    w, h = 297, 420
    pl = plate(rrect(w, h, 9, 3), 2.0, 0.5, mat="sign_battery").rot("x", 90).rot("z", 180)
    a = join(pl).move(y=1.6 - float(pl.v[:, 1].min()) - 0.6)
    y = float(a.v[:, 1].max())
    out.append(Prop("sign_battery", Part(mm([a] + [screw(0, z, y, 5.4) for z in (203, -203)]), at=[M4(ry=-1.2)], maps={"sign_battery": FRONT(w, h, -h / 2)}, dens={None: 0.4, "sign_battery": 1.0}),
                    "What to do when a lithium battery swells up. Dale has made one correction.", hang=True))
    return out


def poster_materials():
    paper_materials()
    for n in ("poster_race", "poster_desert", "poster_kaput"):
        sheet_material(n, 0.62)
    printed("sign_battery", "sign_battery.png", 0.38, dirt=0.35, wear=0.5, var=0.04, bump=0.03, r=0.0012)
    s = Sh("slot")
    s.out(lin("#0d0b09"), 0.9)


# ---------------------------------------------------------------- signs and notices

def frame(w, h, prof, mv, mh):
    """A mitred frame round w x h: prof = [(outwards, off the wall)], first point at the opening."""
    n, out = len(prof), []
    c = ((1, -1), (-1, -1), (-1, 1), (1, 1))                                    # the reader's left is +x
    for i in range(4):
        V = [(sx * (w / 2 + t), d, sz * (h / 2 + t)) for sx, sz in (c[i], c[(i + 1) % 4]) for t, d in prof]
        g = Geo(np.array(V, float), [(n + j, n + j + 1, j + 1, j) for j in range(n - 1)], mv if i % 2 else mh, 35)
        k = max(range(n - 1), key=lambda j: abs(prof[j + 1][0] - prof[j][0]))
        if g.normals()[0][k][1] < 0:
            g.f = [q[::-1] for q in g.f]
        out.append(g)
    return join(*out)


def honours():
    w, h = 540, 780
    face = Geo(np.array([(w / 2, 14, -h / 2), (-w / 2, 14, -h / 2), (-w / 2, 14, h / 2), (w / 2, 14, h / 2)], float), [(0, 1, 2, 3)], "honours")
    p = [(0, 14), (0, 17), (5, 18.5), (8, 17), (12, 20), (22, 27), (31, 29), (36, 26), (36, 21), (40, 19), (40, 0)]
    fr = frame(w, h, p, "frame_v", "frame_h")
    g = [face, fr]
    crown = [(-318, 0), (318, 0), (318, 6), (326, 12), (326, 20), (-326, 20), (-326, 12), (-318, 6)]                # a cornice on top
    g.append(plate(np.array(crown, float), 38, 1.5, mat="frame_h").rot("x", 90).move(0, 19 + 0.5, h / 2 + 39))
    for x in (226, -226):                                                       # the plates it hangs by
        g.append(plate(rrect(26, 40, 8, 2), 1.6, 0.3, mat="pin_brass").rot("x", 90).move(x, 2.2, h / 2 + 66))
        g.append(screw(x, h / 2 + 76, 3.0, 4.2, "pin_brass"))
    return Prop("board_honours", Part(mm(g), maps={"honours": FRONT(w, h, -h / 2)}, dens={None: 0.45, "honours": 0.88}), "Honours board of the Thursday Club, nineteen years in gold leaf.", hang=True)


def bingo():
    w, h = 600, 300
    rings = []
    for inset, y, r in ((1.2, 0.0, 13), (0.0, 1.0, 14), (0.4, 2.8, 14), (2.6, 4.4, 13), (9, 5.4, 11), (34, 7.0, 6)):
        rings.append([(-x, y, z) for x, z in rrect(w - 2 * inset, h - 2 * inset, max(r, 1.0), 3)])
    g = loft(rings, caps=(False, True), mat="bingo", ang=40)
    g = Geo(g.v, g.f, "bingo", 40)                                              # without the unrolled map of its own
    n = g.normals()[0]
    if n[-1][1] < 0:
        g.f = [q[::-1] for q in g.f]
    s = [screw(x, z, 6.0, 6.5) for x in (273, -273) for z in (123, -123)]
    return Prop("sign_bingo", Part(mm([g] + s), maps={"bingo": FRONT(w, h, -h / 2)}, dens={None: 0.5, "bingo": 1.0}), "Enamelled sign from the bingo hall, chipped round the screws.", hang=True)


def lean():
    w, h = 420, 297
    a = plate(rrect(w, h, 2, 1), 3.2, 0.3, mat="card_edge")
    b = Geo(np.array([(w / 2 - 0.5, 0, -h / 2 + 0.5), (-w / 2 + 0.5, 0, -h / 2 + 0.5), (-w / 2 + 0.5, 0, h / 2 - 0.5), (w / 2 - 0.5, 0, h / 2 - 0.5)], float), [(0, 1, 2, 3)], "sign_lean").move(y=5.7)
    a = a.rot("x", 90)
    a = a.move(y=5.6 - float(a.v[:, 1].max()))
    k = [i for i, q in enumerate(a.normals()[0]) if q[1] < 0.9]                  # the print covers its front
    a = Geo(a.v, [a.f[i] for i in k], "card_edge", 30)
    top = np.array((6.0, 5.0, h / 2 + 74))
    g = [a, b]
    for x in (150, -150):
        g.append(tube([(x, 7.2, h / 2 - 13), (x * 0.995, 8.0, h / 2 - 4), (x * 0.97, 4.6, h / 2 + 3), tuple(top + (0.8 * np.sign(x), 0, 1.6))], 1.0, 5, mat="string"))
        g.append(lathe([(4.6, 0), (4.2, 0.7), (2.4, 0.7), (2.0, 0.2)], 12, "pin_brass", caps=(False, False), ang=50).rot("x", -90).move(x, 5.8, h / 2 - 13))
        g.append(tube([(x, 5.6, h / 2 - 13), (x + 2, 8.6, h / 2 - 14), (x - 2, 8.8, h / 2 - 12), (x, 5.6, h / 2 - 13)], 1.0, 4, mat="string"))
    g.append(join(cyl(1.5, 16, 8, mat="steel").rot("x", -90 + 12).move(6, 7, h / 2 + 74), cyl(3.4, 1.0, 10, mat="steel").rot("x", -90 + 12).move(6, 15.2, h / 2 + 75.6)))
    return Prop("sign_lean", Part(mm(g), at=[M4(ry=1.7)], maps={"sign_lean": FRONT(w, h, -h / 2)}, dens={None: 0.35, "card_edge": 0.2, "sign_lean": 1.0}), "Card sign on a string and a nail. It hangs slightly crooked, because somebody leaned on it.", hang=True, nail=[-0.006, round((h / 2 + 74) * MM, 3), 0.0])


def cat():
    w, h = 210, 297
    pins = [(84, 137), (-88, 139)]
    f = hung(w, h, pins, [], 6.0, seed=11)
    sh = Paper(w, h, "notice_cat")
    v0 = 57 / 297
    sh.patch(f, v=(v0, 1.0), nx=10, ny=12)
    g = rng(12)
    for k in range(10):
        gone = k in (3, 8)
        r, tw, sp = g.uniform(45, 160), g.uniform(-0.25, 0.25), g.uniform(-2.5, 2.5)
        e = g.uniform(3, 11, 5)
        xm = (0.5 - (k + 0.5) / 10) * w

        def strip(x, z, r=r, tw=tw, sp=sp, xm=xm, e=e, gone=gone):
            s = (v0 - 0.5) * h - z                                              # how far below the root
            _, y, _ = f(x, (v0 - 0.5) * h)
            if gone:                                                            # torn off, only a stub is left
                s = s / 57.0 * e[int(round((x - xm) / w * 40 + 2)) % 5]
                return x, y + s * 0.1, (v0 - 0.5) * h - s
            a = s / r
            return xm + (x - xm) * (1 - 0.05 * a) + sp * a * a * 2, y + r * (1 - math.cos(a)) * 0.9 + (x - xm) * math.sin(tw * s / 57.0 * 3), (v0 - 0.5) * h - r * math.sin(a)
        sh.patch(strip, u=(k / 10, (k + 1) / 10), v=(0.0, v0), nx=4 if gone else 2, ny=1 if gone else 5)
    return on_wall("notice_cat", sh, "Missing cat. The photograph shows a rat. Two of the strips have been taken.", [pin(*p, y=1.3, m=m) for p, m in zip(pins, ("pin_red", "pin_brass"))], 1.45, 0.9, 0.0)


def rules():
    w, h = 210, 297
    pins = [(98, 142), (-98, 142), (98, -142), (-98, -142)]
    f = hung(w, h, pins, [], 4.0, seed=13)
    t = [tape(101, 146, 40, 44, seed=11), tape(-101, 146, -46, 40, seed=12), tape(101, -146, -38, 42, seed=13), tape(-101, -146, 48, 46, seed=14, up=0.6)]
    return on_wall("sheet_rules", Paper(w, h, "sheet_rules").patch(f, nx=8, ny=11), "Rules of the Thursday Club, typed, all five of them.", t, 1.45, -0.6)


def cutting():
    w, h = 186, 200
    pins = [(86, 94), (-85, 93)]
    g = rng(21)
    cut = {k: g.uniform(-1.6, 1.6) for k in range(200)}

    def jag(x, z):                                                              # cut out with kitchen scissors
        i, j = round((x + w / 2) / w * 10), round((z + h / 2) / h * 10)
        return (cut[j] + z * 0.012 if abs(x) > w / 2 - 1 else 0.0), (cut[40 + i] - x * 0.010 if abs(z) > h / 2 - 1 else 0.0)
    f = hung(w, h, pins, [curl((1, -1), w, h, 40, 30, 1.2)], 4.0, seed=15, jag=jag)
    return on_wall("cutting_gazette", Paper(w, h, "cutting_gazette").patch(f, nx=10, ny=10), "Cut out of the Moorside Gazette of 14 March 2025, page 7.", [pin(*p, y=1.3) for p in pins], 1.55, 1.1)


def notices():
    return [honours(), bingo(), lean(), cat(), rules(), cutting()]


def notice_materials():
    paper_materials()
    for n in ("notice_cat", "sheet_rules"):
        sheet_material(n)
    sheet_material("cutting_gazette", 0.9)
    printed("sign_lean", "sign_lean.png", 0.7, dirt=0.3, wear=0.0, var=0.04)
    s = Sh("card_edge")
    c, ro = dirty(s, s.shade(lin("#8d7650"), s.add(0.8, s.mul(s.noise(50, 4), 0.4))), 0.9, amount=0.6)
    s.out(c, ro, 0.0, s.math("SINE", s.mul(s.local(1), 9000.0)), 0.2)
    s = Sh("slot")
    s.out(lin("#0d0b09"), 0.9)
    cloth("string", "#9c8a66", "#6f5f42", 2500, 0.95, dirt=0.7)
    # the honours board: dark varnished oak, gold leaf that has begun to go
    s = Sh("honours")
    _, a = s.img("board_honours.png", extend="EXTEND")
    v = s.pos((16, 16, 1.1))
    n, f = s.noise(9, 6, 0.6, vec=v, dist=0.5), s.noise(70, 3, 0.6, vec=v)
    c = s.mix(lin("#1f1108"), lin("#4a2b16"), s.ss(0.25, 0.8, s.add(s.mul(n, 0.7), s.mul(f, 0.3))))
    a = s.mul(a, s.sub(1.0, s.mul(s.ss(0.66, 0.76, s.noise(210, 5, 0.7)), 0.6)))
    c = s.mix(c, s.mix(lin("#e3b558"), lin("#b98a3a"), s.ss(0.4, 0.75, s.noise(60, 4))), a)
    c, ro = dirty(s, c, s.mixf(s.add(0.26, s.mul(f, 0.14)), 0.38, a), amount=0.5, dust=0.15)
    s.out(c, ro, s.mul(a, 0.30), s.add(s.mul(f, 0.4), a), 0.10, depth=0.0004)      # mostly paint: real gold leaf goes black in a dark room
    for nm, ax in (("frame_v", (16, 16, 1.1)), ("frame_h", (1.1, 16, 16))):
        s = Sh(nm)
        v = s.pos(ax)
        n, f = s.noise(9, 6, 0.6, vec=v, dist=0.5), s.noise(70, 3, 0.6, vec=v)
        c = s.mix(lin("#1a0e07"), lin("#432512"), s.ss(0.25, 0.8, s.add(s.mul(n, 0.7), s.mul(f, 0.3))))
        c = s.mix(c, lin("#7a5230"), s.mul(s.edge(0.0016), s.ss(0.45, 0.7, s.noise(70, 4)), 0.8))
        c, ro = dirty(s, c, s.add(0.24, s.mul(f, 0.2)), amount=0.9, dust=0.6)
        s.out(c, ro, 0.0, f, 0.12)
    # bingo: vitreous enamel, broken off where the screws were done up too tight
    s = Sh("bingo")
    c, _ = s.img("sign_bingo.png", extend="EXTEND")
    X, Z = s.math("ABSOLUTE", s.local(0)), s.local(2)
    dx, dz = s.sub(X, 0.273), s.sub(s.math("ABSOLUTE", Z), 0.123)
    d = s.math("SQRT", s.add(s.mul(dx, dx), s.mul(dz, dz)))
    n = s.noise(34, 6, 0.68)
    rim = s.max(s.sub(X, 0.292), s.sub(s.math("ABSOLUTE", Z), 0.142))
    q = s.add(n, s.mul(s.ss(0.030, 0.004, d), 0.42), s.mul(s.ss(-0.012, 0.006, rim), 0.26))
    chip, deep = s.ss(0.715, 0.728, q), s.ss(0.735, 0.80, q)
    c, ro = dirty(s, c, 0.16, amount=0.7, dust=0.25)
    run = s.mul(s.ss(0.011, 0.001, s.add(s.math("ABSOLUTE", dx), s.mul(s.sub(s.noise(40, 4, vec=s.pos((1, 1, 0.1))), 0.5), 0.02))), s.ss(-0.06, 0.12, Z), s.ss(0.124, 0.110, Z), 0.75)
    c = s.mix(c, lin("#5a2c12"), run)
    c = s.mix(c, s.mix(lin("#15110f"), s.mix(lin("#3b1c0e"), lin("#7a3b17"), s.noise(180, 4)), deep), chip)
    s.out(c, s.mixf(s.mixf(ro, 0.5, run), 0.88, chip), 0.0, s.add(s.mul(s.inv(chip), 1.0), s.mul(s.noise(12, 3), 0.25)), 0.35, depth=0.0006)


# ---------------------------------------------------------------- post, labels

def lying(id_, w, h, front, fn, about, nx=8, ny=12, back="paper_back", more=(), dens=1.0, lift=1.2, turn=0.0, **extra):
    """fn(x, y) -> height in mm of a sheet on a table, y towards the reader."""
    sh = Paper(w, h, front, back).patch(lambda x, v: (x, -v, max(0.25, fn(x, -v))), nx=nx, ny=ny)
    return Prop(id_, Part(mm([sh.geo(2, lift, ang=7)] + list(more)), at=[M4(rz=turn)], maps=sh.map(), dens={None: 0.3, front: dens, "paper_back": 0.22}), about, **extra)


def crease(y, at, up, reach):
    return up * max(0.0, 1 - abs(y - at) / reach)


def envelope(id_, front, inside, about, seed, torn=True):
    w, h = 220, 110
    g = rng(seed)
    sh = Paper(w, h, front, "env_back")
    bulge = lambda x, y: 0.9 + 2.6 * (1 - (2 * x / w) ** 4) * (1 - (2 * y / h) ** 4) + 0.7 * math.sin(x * 0.045 + seed) * math.cos(y * 0.06)          # noqa: E731
    sh.patch(lambda x, v: (x, -v, bulge(x, -v)), nx=12, ny=6)
    parts = [sh.geo(2, 99.0)]
    parts.append(grid(lambda u, v: ((0.5 - u) * w, (v - 0.5) * h, 0.2), 1, 1, "env_back"))                      # the side on the table
    rim = [(w / 2, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2), (w / 2, -h / 2)]
    for a, b in zip(rim, rim[1:] + rim[:1]):
        parts.append(grid(lambda u, v, a=a, b=b: (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, 0.2 + 0.7 * v), 1, 1, "env_back"))
    if torn:                                                                    # opened with a thumb
        n = 22
        e = 9 + 7 * np.convolve(g.uniform(0, 1, n + 3), (0.3, 0.4, 0.3), "valid")[:n + 1] + g.uniform(0, 5, n + 1)
        lip = g.uniform(1.0, 6.0, n + 1)
        parts.append(grid(lambda u, v: ((0.5 - u) * (w - 3), -h / 2 - v * e[int(round(u * n))] + 0.3, 0.7 + v * lip[int(round(u * n))]), n, 2, inside, ang=60))
    return Prop(id_, Part(mm(parts), maps=sh.map(), dens={None: 0.3, front: 0.9}), about)


def strip_label(name, w, h, about, seed):
    """Masking tape with something written on it. Hangs on whatever it is stuck to."""
    g = rng(seed)
    e = g.uniform(-1.6, 1.6, (2, 4))
    k = g.choice((0, 1))
    sh = Paper(w, h, name, "tape_back")

    def fn(x, z):
        j = int(round((z / h + 0.5) * 3))
        d = 0.0
        if abs(x) > w / 2 - 0.1:
            d = e[0 if x > 0 else 1][j]
        a = max(0.0, (x if k else -x) - (w / 2 - 14)) / 14
        return x + d, 0.35 + 0.12 * math.sin(x * 0.2 + z * 0.3 + seed) + 3.2 * a * a, z
    sh.patch(fn, nx=8, ny=3)
    return Prop(name, Part(mm([sh.geo(1, 0.9, 0.1)]), maps=sh.map(), dens={None: 0.3, name: 1.35}), about, hang=True)


LABELS = (("label_shelf", 84, 18, "not a shelf"), ("label_hot", 46, 19, "hot"), ("label_live", 96, 18, "live, ask Dale"), ("label_spare", 104, 18, "spare (broken)"), ("label_pat", 92, 18, "Pat's, ask Pat"),
          ("label_wet", 94, 18, "wet since May"), ("label_load", 78, 18, "bears load"), ("label_fuse", 118, 18, "who touched the fuse"))


def letters():
    out = []
    a = lying("letter_solicitor", 210, 297, "letter_solicitor", lambda x, y: 0.6 + crease(y, -49, 9.0, 62) + 11.0 * max(0.0, (y - 49) / 99.5) ** 1.5 + 0.8 * math.sin(x * 0.03 + y * 0.02),
              "Letter from Pyke, Hargreave & Pyke, solicitors, folded twice, with the ring of a cup.", ny=18)
    b = lying("bill_final", 210, 297, "bill_final", lambda x, y: 0.5 + crease(y, 50, 7.0, 55) + 8.0 * max(0.0, (-y - 49) / 99.5) ** 1.4 + 6.0 * max(0.0, (x + y - 170) / 80) ** 2 + 0.7 * math.sin(x * 0.04 + 1),
              "Final demand from Moorside Electricity.", ny=18)
    c = lying("invoice_batteries", 210, 297, "invoice_batteries", lambda x, y: 0.6 + crease(y, 0, 10.0, 90) + 5.0 * max(0.0, (-x - y - 180) / 70) ** 2 + 0.8 * math.sin(x * 0.035 + y * 0.03),
              "Invoice from J. Sparrow, batteries wholesale, 212 days old.", ny=14)
    d = envelope("envelope_brown", "envelope_brown", "env_inside_b", "Brown window envelope, opened with a thumb.", 3)
    e = envelope("envelope_white", "envelope_white", "env_inside_w", "Solicitor's envelope that Dale tried to send back.", 5, torn=False)
    out += [a, b, c, d, e]
    for i, (n, w, h, s) in enumerate(LABELS):
        out.append(strip_label(n, w, h, "Masking tape label: %s." % s, 30 + i))
    for i, s in enumerate(("4.50 pounds", "75 pence", "ask")):
        n = "price_%s" % "abc"[i]
        sh = Paper(38, 24, n, "tape_back")
        sh.patch(lambda x, z, i=i: (x, 0.3 + 1.6 * max(0.0, ((x if i != 1 else -x) + z - 20) / 11) ** 2, z), nx=6, ny=4, skip=None)
        out.append(Prop(n, Part(mm([sh.geo(1, 0.6, 0.1)]), maps=sh.map(), dens={None: 0.3, n: 1.7}), "Price sticker: %s." % s, hang=True))
    pile = Combo("post_pile", [(d, M4(-62, -96, 0, 17)), (d, M4(74, 58, 0, 98)), (c, M4(-34, 22, 3.6, -13, 0.4, 0.6)), (b, M4(46, -30, 13.5, 6, 0.3, 0.8)), (a, M4(-58, 14, 22.0, -8, 0.5, -1.2)), (e, M4(38, 104, 34.5, 11, -1.8, 2.0))],
                 "What has come through the letter box since November, with the solicitor on top.")
    return out, [pile]


def letter_materials():
    paper_materials()
    for n in ("letter_solicitor", "bill_final", "invoice_batteries"):
        sheet_material(n, 0.78)
    for n in ("envelope_brown", "envelope_white"):
        sheet_material(n, 0.8)
    for n, *_ in LABELS:
        sheet_material(n, 0.75)
    for n in ("price_a", "price_b", "price_c"):
        sheet_material(n, 0.5)
    s = Sh("env_back")
    c, ro = dirty(s, s.shade(lin("#8f7347"), s.add(0.82, s.mul(s.noise(30, 5), 0.35))), 0.85, amount=0.4)
    s.out(c, ro, 0.0, s.noise(600, 3), 0.08)
    s = Sh("env_inside_b")
    c, ro = dirty(s, s.shade(lin("#b09566"), s.add(0.82, s.mul(s.noise(90, 5), 0.35))), 0.9, amount=0.3)
    s.out(c, ro, 0.0, s.noise(700, 3), 0.15)
    s = Sh("tape_back")
    c, ro = dirty(s, s.shade(lin("#a98b52"), s.add(0.85, s.mul(s.noise(60, 4), 0.3))), 0.6, amount=0.3)
    s.out(c, ro, 0.0, s.noise(700, 2), 0.1)


if __name__ == "__main__":
    ids, flags = argv()
    q = "--quick" in flags
    for name, mats, make in (("posters", poster_materials, posters), ("notices", notice_materials, notices), ("letters", letter_materials, letters)):
        if ids and name not in ids:
            continue
        reset()
        mats()
        P = make()
        P, more = P if isinstance(P, tuple) else (P, [])
        bake(name, P, 2048, quick=q, combos=more, rects=True)
